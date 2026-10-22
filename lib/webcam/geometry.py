#!/usr/bin/env python3
"""Remember the webcam's latest logical geometry across toggles and recordings."""
import json
import os
from pathlib import Path
import subprocess
import sys

STATE = Path(os.environ.get('XDG_STATE_HOME', str(Path.home()/'.local/state'))) / 'omascope-webcam/geometry.json'

def query(name):
    return json.loads(subprocess.check_output(['hyprctl',name,'-j'],text=True))

def extent(m):
    w,h=m['width'],m['height']
    if m.get('transform',0)%2:w,h=h,w
    return int(w/m['scale']),int(h/m['scale'])

def saved_geometry(client,monitor):
    return {'version':1,'monitor':monitor['name'],
            'x':client['at'][0]-monitor['x'],'y':client['at'][1]-monitor['y'],
            'width':client['size'][0],'height':client['size'][1]}

def restored_geometry(saved,monitors):
    if saved.get('version')!=1 or not monitors:raise ValueError('Unsupported geometry')
    for key in ('x','y','width','height'):
        if type(saved.get(key)) is not int:raise ValueError('Invalid geometry')
    if saved['width']<=0 or saved['height']<=0:raise ValueError('Invalid size')
    monitor=next((m for m in monitors if m['name']==saved.get('monitor')),None)
    if monitor is None:monitor=next((m for m in monitors if m.get('focused')),monitors[0])
    sw,sh=extent(monitor)
    factor=min(1,sw/saved['width'],sh/saved['height'])
    w,h=max(1,int(saved['width']*factor)),max(1,int(saved['height']*factor))
    x=monitor['x']+max(0,min(saved['x'],sw-w))
    y=monitor['y']+max(0,min(saved['y'],sh-h))
    return x,y,w,h

def main(action):
    client=next((c for c in query('clients') if c.get('title')=='Omascope Webcam' and c.get('mapped',True)),None)
    if not client:return 1 if action=='restore' else 0
    monitors=query('monitors')
    if action=='save':
        monitor=next((m for m in monitors if m['id']==client['monitor']),None)
        if not monitor:return 0
        STATE.parent.mkdir(parents=True,exist_ok=True)
        temporary=STATE.with_suffix('.tmp')
        temporary.write_text(json.dumps(saved_geometry(client,monitor))+'\n')
        temporary.replace(STATE)
        return 0
    if action!='restore':raise ValueError('Expected save or restore')
    x,y,w,h=restored_geometry(json.loads(STATE.read_text()),monitors)
    window='address:'+client['address']
    # Resize first, then place at the saved top-left corner.
    for verb,a,b in [('resize',w,h),('move',x,y)]:
        cmd=f'hl.dsp.window.{verb}({{ window = {json.dumps(window)}, x = {a}, y = {b} }})'
        result=subprocess.run(['hyprctl','dispatch',cmd],capture_output=True,text=True,check=True)
        if result.stdout.strip()!='ok':raise RuntimeError(result.stdout.strip())
    return 0

if __name__=='__main__':
    try:sys.exit(main(sys.argv[1]))
    except (OSError,ValueError,KeyError,IndexError,subprocess.SubprocessError,RuntimeError) as exc:
        print(f'Webcam geometry: {exc}',file=sys.stderr)
        sys.exit(1)
