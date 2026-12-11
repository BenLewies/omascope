#!/usr/bin/env python3
"""Local YuNet tracker -> circular BGRA frames -> existing mpv Wayland overlay."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from framing import Framer
from outline import Outline, rgb
from outline_effects import OutlineRenderer, CANVAS_SIZE, PADDING
from outline_catalog import KINDS as OUTLINE_KINDS
from filters import FilterEngine

HERE = Path(__file__).resolve().parent
RUNTIME = Path(os.environ.get('XDG_RUNTIME_DIR', f'/tmp/webcam-{os.getuid()}')) / 'omascope-webcam'

def identity(pid):
    try:
        p = Path('/proc') / str(pid)
        argv = (p/'cmdline').read_bytes().split(b'\0')
        ticks = (p/'stat').read_text().rsplit(')', 1)[1].split()[19]
        return ticks if str(HERE/'tracker.py').encode() in argv else None
    except (OSError, IndexError):
        return None

def stop():
    try:
        state = json.loads((RUNTIME/'pid.json').read_text())
        pid, ticks = state['pid'], state['ticks']
        if identity(pid) != ticks:
            return
        os.kill(pid, signal.SIGTERM)
        for _ in range(40):
            if identity(pid) != ticks:
                return
            time.sleep(.05)
        if identity(pid) == ticks:
            os.kill(pid, signal.SIGKILL)
    except (OSError, ValueError, KeyError):
        pass

def player(size):
    return subprocess.Popen([
        'mpv', '--no-config', '--profile=low-latency', '--untimed', '--no-cache',
        '--demuxer=rawvideo', f'--demuxer-rawvideo-w={CANVAS_SIZE}', f'--demuxer-rawvideo-h={CANVAS_SIZE}',
        '--demuxer-rawvideo-mp-format=bgra', '--demuxer-rawvideo-fps=30',
        '--vo=gpu', '--gpu-context=wayland', '--background=none', '--border-background=none',
        '--title=Omascope Webcam', f'--wayland-app-id=Omascope-Webcam-{size}',
        '--no-border', '--no-audio', '--no-osc', '--osd-level=0', '--really-quiet', '-'
    ], stdin=subprocess.PIPE, bufsize=0)

def track(args):
    import cv2
    import numpy as np
    cv2.setNumThreads(2)
    model = str(HERE/'yunet.onnx')
    detector = cv2.FaceDetectorYN.create(model, '', (320, 192), .75, .3, 5000)
    cap = cv2.VideoCapture(args.device, cv2.CAP_V4L2)
    if not cap.isOpened():
        raise RuntimeError('Cannot open webcam; it may be disconnected or in use.')
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
    cap.set(cv2.CAP_PROP_FPS, 30)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    overlay = None
    hover = None
    framer = None
    frames = detections = matched = 0
    last_detection = 0
    started = time.monotonic()
    yy, xx = np.mgrid[:480, :480]
    distance = np.hypot(xx-239.5, yy-239.5)
    alpha = np.clip(239.5 - distance, 0, 1)
    # Draw the circular outline in the image, independent of window decorations.
    outline = Outline()
    outline_renderer = OutlineRenderer()
    filters = FilterEngine()
    rim_width = None
    angles = np.arctan2(yy - 239.5, xx - 239.5)
    alpha = np.asarray(alpha * 255, dtype=np.uint8)
    try:
        while True:
            ok, frame = cap.read()
            now = time.monotonic()
            if not ok:
                raise RuntimeError('The webcam stopped delivering frames.')
            height, width = frame.shape[:2]
            if framer is None:
                framer = Framer(width, height)
                print(f'Camera: {width}x{height}; detector: YuNet; all processing local', flush=True)
            if now-last_detection >= .08:
                small = cv2.resize(frame, (320,192), interpolation=cv2.INTER_AREA)
                _, faces = detector.detect(small)
                found = []
                if faces is not None:
                    for f in faces:
                        found.append([float(f[0])*width/320, float(f[1])*height/192,
                                      float(f[2])*width/320, float(f[3])*height/192])
                framer.observe(found, now)
                detections += 1
                matched += bool(found)
                last_detection = now
            x, y, side = framer.step(now)
            crop = cv2.resize(frame[y:y+side, x:x+side], (480,480), interpolation=cv2.INTER_AREA)
            # Mirror the displayed crop after tracking so face coordinates stay consistent.
            crop = cv2.flip(crop, 1)
            outline.refresh(now)
            options = outline.settings
            crop = filters.apply(crop, options, now, outline.animated, outline.accent)
            pixels = cv2.cvtColor(crop, cv2.COLOR_BGR2BGRA)
            if options['outline'] not in OUTLINE_KINDS and options['outline'] != 'none':
                if rim_width != options['width']:
                    rim_width = options['width']
                    rim = np.clip(distance - (239.5 - rim_width), 0, 1)[:, :, None]
                    rim_mask = (rim[:, :, 0] > 0) & (alpha > 0)
                    rim_weights = rim[rim_mask]
                    rim_angles = angles[rim_mask]
                rim_bgr = outline.colors(now, rim_angles)
                pixels[rim_mask, :3] = np.rint(
                    pixels[rim_mask, :3] * (1 - rim_weights) + rim_bgr * rim_weights
                ).astype(np.uint8)
            pixels[:,:,3] = alpha
            if options['outline'] in OUTLINE_KINDS:
                palette = None
                if options['outline_palette'] == 'theme':
                    palette = (outline.accent[::-1], outline.secondary[::-1])
                elif options['outline_palette'] == 'custom':
                    palette = (rgb(options['primary'])[::-1], rgb(options['secondary'])[::-1])
                layer = outline_renderer.layer(options['outline'], now, options['period'],
                                               options['width'], outline.animated, palette)
                pixels = outline_renderer.compose(crop, layer)
            else:
                pixels = np.pad(pixels, ((PADDING,PADDING),(PADDING,PADDING),(0,0)))
            frames += 1
            if args.probe:
                if now-started >= args.probe:
                    break
            else:
                if overlay is None:
                    overlay = player(args.size)
                    try:
                        env = dict(os.environ, OMASCOPE_WEBCAM_PID=str(os.getpid()),
                                   OMASCOPE_WEBCAM_TICKS=identity(os.getpid()))
                        hover = subprocess.Popen(['quickshell', '-n', '-p', str(HERE/'hover.qml')], env=env)
                    except OSError as exc:
                        print(f'Webcam shortcut reference unavailable: {exc}', file=sys.stderr)
                if overlay.poll() is not None:
                    break
                # Raw streams require complete frames; never drop partial writes.
                data = memoryview(pixels).cast('B')
                while data:
                    sent = overlay.stdin.write(data)
                    if not sent:
                        raise BrokenPipeError
                    data = data[sent:]
    except BrokenPipeError:
        pass  # Closing/toggling the bubble off also releases the webcam.
    finally:
        if hover is not None and hover.poll() is None:
            hover.terminate()
        if overlay is not None:
            try:
                overlay.terminate()
                overlay.wait(timeout=2)
            except subprocess.TimeoutExpired:
                overlay.kill()
                overlay.wait()
            if overlay.stdin:
                overlay.stdin.close()
        cap.release()
        elapsed = time.monotonic()-started
        print(json.dumps({'frames':frames, 'fps':round(frames/max(elapsed,.001),1),
                          'detections':detections,'face_found':matched,
                          'crop':framer.step(time.monotonic()) if framer else None}), flush=True)

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--device', default='/dev/video0')
    p.add_argument('--size', choices=['small','medium','large'], default='medium')
    p.add_argument('--stop', action='store_true')
    p.add_argument('--probe', type=float, default=0, help='Seconds to test without opening a window or saving video')
    args = p.parse_args()
    if args.stop:
        stop()
        return
    RUNTIME.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (RUNTIME/'lock').open('w') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('Webcam tracker already running.')
        (RUNTIME/'pid.json').write_text(json.dumps({'pid':os.getpid(),'ticks':identity(os.getpid())}))
        def terminate(*_):
            raise SystemExit(0)
        signal.signal(signal.SIGTERM, terminate)
        signal.signal(signal.SIGINT, terminate)
        try:
            track(args)
        finally:
            (RUNTIME/'pid.json').unlink(missing_ok=True)

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'Webcam tracking failed: {exc}', file=sys.stderr, flush=True)
        subprocess.run(['omarchy-notification-send', '-u', 'critical', '-t', '5000',
                        'Omascope Omascope Webcam unavailable', str(exc)], check=False)
        raise SystemExit(1)
