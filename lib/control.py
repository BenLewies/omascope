#!/usr/bin/env python3
"""Bar UI adapter for the existing recording controls."""
import fcntl,json,os,runpy,subprocess,sys,tempfile
from pathlib import Path
BIN=Path('/usr/lib/omascope/bin')
CONFIG=Path.home()/'.config/omarchy/omascope.json'
DEFAULT={'capture':'fullscreen','desktop_audio':True,'microphone':True,'webcam':True,'folder':str(Path.home()/'Videos/Screen Recordings')}

def settings():
    try:stored=json.loads(CONFIG.read_text())
    except (OSError,ValueError):stored={}
    return {k:stored.get(k,v) if valid(k,stored.get(k,v)) else v for k,v in DEFAULT.items()}

def valid(k,v):
    if k=='folder':
        return isinstance(v,str) and bool(v.strip()) and not any(c in v for c in ('\n','\r','\0')) and Path(v).expanduser().is_absolute()
    return v in ('fullscreen','region') if k=='capture' else type(v) is bool

def controls():return runpy.run_path(str(BIN/'omascope-controls'))

def status():
    c=controls();state=c['current']();phase=state.get('phase','idle')
    clients=json.loads(subprocess.check_output(['hyprctl','clients','-j'],text=True))
    webcam=next((w for w in clients if w.get('title')=='Omascope Webcam'),None)
    seconds=0
    if state.get('session'):
        seconds=max(0,int(float(Path('/proc/uptime').read_text().split()[0])-int(state['session']['ticks'])/os.sysconf('SC_CLK_TCK')))
    return {'phase':phase,'seconds':seconds,'webcam':bool(webcam),'size':webcam['size'][0] if webcam else 0,'settings':settings()}

def start_args(s):
    args=['--fullscreen'] if s['capture']=='fullscreen' else []
    for key,flag in [('desktop_audio','--with-desktop-audio'),('microphone','--with-microphone-audio'),('webcam','--with-webcam')]:
        if s[key]:args.append(flag)
    return args

def main(args):
    action=args[0] if args else 'status'
    if action=='output-dir':print(str(Path(settings()['folder']).expanduser()));return
    if action=='status':print(json.dumps(status()));return
    if action=='set':
        key,value=args[1:3];value=json.loads(value)
        if key not in DEFAULT or not valid(key,value):raise ValueError('Invalid setting')
        if key=='folder':
            folder=Path(value).expanduser().resolve()
            folder.mkdir(parents=True,exist_ok=True)
            with tempfile.TemporaryFile(dir=folder):pass
            value=str(folder)
        CONFIG.parent.mkdir(parents=True,exist_ok=True)
        with CONFIG.with_suffix('.lock').open('w') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            s=settings();s[key]=value
            temp=CONFIG.with_suffix('.tmp');temp.write_text(json.dumps(s,indent=2)+'\n');temp.replace(CONFIG)
        return
    if action=='folder':
        folder=Path(settings()['folder']).expanduser();folder.mkdir(parents=True,exist_ok=True)
        subprocess.run(['xdg-open',str(folder)]);return
    if action in ('smaller','larger'):
        subprocess.run([str(BIN/'omascope-webcam-resize'),action],check=True);return
    if action=='position' and args[1] in [str(n) for n in range(1,10)]:
        subprocess.run([str(BIN/'omascope-webcam-position'),args[1]],check=True);return
    c=controls()
    if action=='start':c['start'](start_args(settings()))
    elif action=='stop':
        if c['current']().get('phase')=='recording':c['menu']()
    elif action=='discard':c['discard']()
    elif action=='webcam':c['toggle_webcam']()
    else:raise ValueError('Unknown action')

if __name__=='__main__':
    try:main(sys.argv[1:])
    except Exception as e:
        print(str(e),file=sys.stderr)
        if len(sys.argv)>1 and sys.argv[1]!='status':
            subprocess.run(['omarchy-notification-send','-t','5000','Omascope Control failed',str(e)])
        sys.exit(1)
