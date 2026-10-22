#!/usr/bin/env python3
"""Start the recording-only pointer indicator, rebuilding its bridge after upgrades."""
import fcntl,json,os,shlex,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from state import alive,query

def main():
    pid=sys.argv[1]
    ticks=Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()[19]
    if not alive(pid,ticks):return
    runtime=Path(os.environ['XDG_RUNTIME_DIR'])/'omascope-pointer'
    runtime.mkdir(exist_ok=True,mode=0o700)
    with (runtime/'lock').open('w') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        version=query('version')['commit']
        cache=Path(os.environ.get('XDG_CACHE_HOME',str(Path.home()/'.cache')))/'omascope/pointer'/version
        cache.mkdir(parents=True,exist_ok=True)
        stamp=cache/'build-version'
        if not stamp.exists() or stamp.read_text().strip()!=version:
            flags=shlex.split(subprocess.check_output(['pkg-config','--cflags','hyprland'],text=True))
            subprocess.run(['clang++','-std=c++23','-shared','-fPIC','-O2','-Wno-return-type-c-linkage',*flags,str(HERE/'bridge.cpp'),'-o',str(cache/'bridge.next.so')],check=True)
            (cache/'bridge.next.so').replace(cache/'bridge.so');stamp.write_text(version)
        try:query('omascope-pointer')
        except (ValueError,OSError):
            result=subprocess.run(['hyprctl','plugin','load',str(cache/'bridge.so')],capture_output=True,text=True,check=True)
            if result.stdout.strip()!='ok':raise RuntimeError(result.stdout.strip())
        env=dict(os.environ,OMASCOPE_POINTER_PID=pid,OMASCOPE_POINTER_TICKS=ticks)
        subprocess.run(['quickshell','-p',str(HERE/'shell.qml')],env=env,check=True)
if __name__=='__main__':
    try:main()
    except Exception as exc:
        print(f'Recording pointer indicator: {exc}',file=sys.stderr)
        subprocess.run(['omarchy-notification-send','-t','5000','Omascope Pointer highlight unavailable','Recording continues. Check the pointer-highlight log.'])
