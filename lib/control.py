#!/usr/bin/env python3
"""Bar UI adapter for the existing recording controls."""
import fcntl,json,os,runpy,subprocess,sys,tempfile,time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import encoding
BIN=Path('/usr/lib/omascope/bin')
CONFIG=Path.home()/'.config/omarchy/omascope.json'
DEFAULT={'capture':'fullscreen','desktop_audio':True,'microphone':True,'webcam':True,'folder':str(Path.home()/'Videos/Screen Recordings'),'encoding':dict(encoding.DEFAULT)}

def settings():
    try:stored=json.loads(CONFIG.read_text())
    except (OSError,ValueError):stored={}
    if not isinstance(stored,dict):stored={}
    return {k:stored.get(k,v) if valid(k,stored.get(k,v)) else v for k,v in DEFAULT.items()}

def valid(k,v):
    if k=='encoding':
        try:encoding.validate(v);return True
        except ValueError:return False
    if k=='folder':
        return isinstance(v,str) and bool(v.strip()) and not any(c in v for c in ('\n','\r','\0')) and Path(v).expanduser().is_absolute()
    return v in ('fullscreen','region') if k=='capture' else type(v) is bool

def controls():return runpy.run_path(str(BIN/'omascope-controls'))

def status():
    c=controls();state=c['current']();phase=state.get('phase','idle')
    clients=json.loads(subprocess.check_output(['hyprctl','clients','-j'],text=True))
    webcam=next((w for w in clients if w.get('title')=='Omascope Webcam'),None)
    seconds=c['elapsed'](state)
    test=read_test(c)
    if test.get('phase')=='running' and phase=='idle':phase='testing'
    return {'encoding':encoding.read_state(), 'test':test, 'phase':phase,'seconds':seconds,'webcam':bool(webcam),'size':webcam['size'][0] if webcam else 0,'settings':settings()}

def start_args(s):
    args=['--fullscreen'] if s['capture']=='fullscreen' else []
    for key,flag in [('desktop_audio','--with-desktop-audio'),('microphone','--with-microphone-audio'),('webcam','--with-webcam')]:
        if s[key]:args.append(flag)
    if 'encoding' in s:args.append('--encoding='+json.dumps(s['encoding'],separators=(',',':')))
    return args

def read_test(c=None):
    result=encoding.read_state('test.json')
    if result.get('phase')=='running' and not (c or controls())['process'](result.get('owner',0)):
        return dict(result,phase='error',error='Test was interrupted. Run it again.')
    return result


def test_recording(options):
    options=encoding.validate(options)
    c=controls()
    encoding.ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (encoding.ROOT/'test.lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError('An encoding test is already running')
        with c['locked']():
            if c['current']():raise RuntimeError('Finish the current recording first')
            result={'phase':'running','owner':os.getpid(),'settings':options}
            encoding.write_state(result,'test.json')
        token=None
        try:
            sample_settings=dict(settings(),encoding=options)
            token=c['start'](start_args(sample_settings))
            if not token:
                raise RuntimeError(encoding.read_state().get('error','Test cancelled or capture could not start'))
            state=c['current']()
            if state.get('token')!=token:raise RuntimeError('Test recording ended early')
            filename=state['session']['filename']
            selected=encoding.read_state()
            # Count captured time, excluding pauses. Only this session may be stopped.
            while c['elapsed'](state)<15:
                time.sleep(.2)
                state=c['current']()
                if state.get('token')!=token:raise RuntimeError('Test stopped early; run a new test')
            if not c['menu'](expected_token=token):raise RuntimeError('Test could not be saved')
            report=encoding.inspect_sample(filename)
            if report['codec']!=selected.get('codec'):
                raise RuntimeError('Saved codec differs from the selected encoder')
            if report['seconds']<10:raise RuntimeError('Test output is too short to evaluate')
            warning='Constant frame rate can hide duplicated frames; check motion and sound in playback.'
            if selected.get('device')=='cpu':warning='Software encoding uses CPU time. '+warning
            encoding.write_state(dict(result,phase='ready',filename=filename,report=report,
                                      selected=selected,warning=warning),'test.json')
            c['notify']('Encoding test ready','Open Omascope to play the sample and use or revert its settings.')
        except BaseException as exc:
            if token:c['menu'](expected_token=token)
            encoding.write_state(dict(result,phase='error',error=str(exc)),'test.json')
            raise


def test_result():
    result=encoding.read_state('test.json')
    if result.get('phase')!='ready':raise RuntimeError('Record a successful test first')
    return result


def main(args):
    action=args[0] if args else 'status'
    if action=='output-dir':print(str(Path(settings()['folder']).expanduser()));return
    if action=='status':print(json.dumps(status()));return
    if action=='test':test_recording(json.loads(args[1]));return
    if action=='play-test':
        subprocess.run(['xdg-open',test_result()['filename']],check=True);return
    if action=='apply-test':
        main(['set','encoding',json.dumps(test_result()['settings'])])
        (encoding.ROOT/'test.json').unlink(missing_ok=True);return
    if action=='revert-test':
        if read_test().get('phase')=='running':raise RuntimeError('Wait for the test to finish')
        (encoding.ROOT/'test.json').unlink(missing_ok=True);return
    if action=='set':
        key,value=args[1:3];value=json.loads(value)
        if key not in DEFAULT or not valid(key,value):raise ValueError('Invalid setting')
        if key=='encoding':
            c=controls()
            if c['current']() or read_test(c).get('phase')=='running':
                raise RuntimeError('Finish the recording or test before changing encoding')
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
        if c['current']().get('phase') in ('recording','paused'):c['menu']()
    elif action=='pause':c['toggle_pause']()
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
