#!/usr/bin/env python3
"""Stream small hover snapshots to the webcam shortcut panel; no video access."""
import json
import os
from pathlib import Path
import subprocess
import time

def snapshot(clients, cursor, monitors):
    window = next((c for c in clients if c.get('title') == 'Omascope Webcam'
                   and c.get('mapped', True) and not c.get('hidden', False)
                   and c.get('visible', True)), None)
    if not window:
        return {'hovered': False, 'present': False}
    monitor = next((m for m in monitors if m['id'] == window['monitor']), None)
    if not monitor:
        return {'hovered': False, 'present': False}
    x, y = window['at']
    w, h = window['size']
    px, py = cursor['x'], cursor['y']
    hovered = w > 0 and h > 0 and ((px-x-w/2)/(w/2))**2 + ((py-y-h/2)/(h/2))**2 <= 1
    sw, sh = monitor['width'], monitor['height']
    if monitor.get('transform', 0) % 2:
        sw, sh = sh, sw
    return {'hovered': hovered, 'present': True, 'screen': monitor['name'],
            'x': x-monitor['x'], 'y': y-monitor['y'], 'w': w, 'h': h,
            'sw': int(sw/monitor['scale']), 'sh': int(sh/monitor['scale'])}

def parent_alive():
    pid = os.environ.get("OMASCOPE_WEBCAM_PID")
    ticks = os.environ.get("OMASCOPE_WEBCAM_TICKS")
    if not pid:
        return True
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19] == ticks
    except (OSError, IndexError):
        return False

def main():
    decoder = json.JSONDecoder()
    previous = None
    while parent_alive():
        try:
            raw = subprocess.check_output(['hyprctl', '-j', '--batch', 'clients;cursorpos;monitors'],
                                          text=True, stderr=subprocess.DEVNULL, timeout=1)
            parts = []
            while raw.strip():
                raw = raw.lstrip()
                value, end = decoder.raw_decode(raw)
                parts.append(value)
                raw = raw[end:]
            result = snapshot(*parts)
        except (subprocess.SubprocessError, OSError, ValueError, KeyError, TypeError):
            result = {'hovered': False, 'present': False}
        encoded = json.dumps(result, separators=(',', ':'))
        if encoded != previous:
            print(encoded, flush=True)
            previous = encoded
        time.sleep(.15)

if __name__ == '__main__':
    try:
        main()
    except BrokenPipeError:
        pass
