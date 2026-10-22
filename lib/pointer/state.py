#!/usr/bin/env python3
"""Stream read-only compositor pointer state only for one recording process."""
import json, os, socket, sys, time
from pathlib import Path

def alive(pid,ticks):
    try:
        fields=Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()
        return fields[0]!='Z' and fields[19]==ticks
    except (OSError,IndexError):
        return False

def query(command):
    path=Path(os.environ['XDG_RUNTIME_DIR'])/'hypr'/os.environ['HYPRLAND_INSTANCE_SIGNATURE']/'.socket.sock'
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
        s.settimeout(.5);s.connect(str(path));s.sendall(('j/'+command).encode())
        data=b''
        while True:
            part=s.recv(65536)
            if not part:break
            data+=part
        return json.loads(data)

def main():
    pid,ticks=sys.argv[1:3]
    monitors=[];refresh=0
    while alive(pid,ticks):
        started=time.monotonic()
        try:
            if started>=refresh:
                monitors=query('monitors');refresh=started+2
            state=query('omascope-pointer');state['monitors']=monitors
            print(json.dumps(state,separators=(',',':')),flush=True)
        except (OSError,ValueError):
            print('{"visible":false,"clicks":[],"monitors":[]}',flush=True)
        time.sleep(max(0,1/60-(time.monotonic()-started)))
if __name__=='__main__':
    try:main()
    except BrokenPipeError:pass
