"""Exercise the installed CLI as an ordinary user, without a graphical session."""
import hashlib,json,os,subprocess
from pathlib import Path
home=Path.home()
config=home/'.config'
def run(*args):
    result=subprocess.run(args,capture_output=True,text=True)
    if result.returncode:
        print(result.stdout,flush=True)
        print(result.stderr,flush=True)
        result.check_returncode()
    return result.stdout

def snapshot():
    return {str(p.relative_to(config)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in config.rglob('*') if p.is_file()}

before=snapshot()
assert 'Omascope 0.1.2' in run('omascope','--help')
print(run('omascope','setup','--no-reload'),flush=True)
journal=home/'.local/state/omascope/installation.json'
assert journal.is_file(), 'setup must actually execute'
main=config/'hypr/hyprland.lua'
assert main.read_text().count('require("hypr.omascope")')==1
shell=json.loads((config/'omarchy/shell.json').read_text())
assert any(e['id']=='omascope.controls' for e in shell['bar']['layout']['right'])
assert not any(e['id']=='omascope.notifications' for e in shell['plugins'])
assert (config/'toasty/ActionProvider.qml').is_file()
installed=snapshot()
print(run('omascope','setup','--no-reload'),flush=True)
assert snapshot()==installed, 'repeated setup must be idempotent'
venv=home/'.local/share/omascope/venv/bin/python'
print(run(str(venv),'-c', '''import cv2,numpy as np
assert cv2.__version__ == '4.12.0'
detector=cv2.FaceDetectorYN.create('/usr/lib/omascope/webcam/yunet.onnx','',(320,192))
_,faces=detector.detect(np.zeros((192,320,3),dtype=np.uint8))
assert faces is None
print('PASS: pinned OpenCV and bundled YuNet inference')'''),flush=True)
# Protect later user edits from an incomplete rollback.
original=main.read_text()
main.write_text(original+'\n-- user edit\n')
assert 'left enabled' in run('omascope','disable','--no-reload')
assert journal.exists() and 'user edit' in main.read_text()
main.write_text(original)
print(run('omascope','disable','--no-reload'),flush=True)
assert not journal.exists()
assert snapshot()==before, 'rollback must restore original file contents'
assert venv.exists(), 'rollback must retain runtime'
folder=home/'Recordings with spaces'
run('python','/usr/lib/omascope/control.py','set','folder',json.dumps(str(folder)))
assert folder.is_dir()
assert json.loads((config/'omarchy/omascope.json').read_text())['folder']==str(folder)
print('PASS: CLI, runtime, setup, repeat setup, conflict protection, rollback, folder setting',flush=True)
