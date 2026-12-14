"""Encoding policy and bounded recorder startup, shared by every capture entry point."""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

import recording_session

DEFAULT = {'codec': 'auto', 'quality': 'high', 'fps': 60}
CHOICES = {'codec': ('auto', 'h264', 'hevc', 'av1'),
           'quality': ('high', 'maximum', 'small'), 'fps': (30, 60)}
# These are GSR's per-codec quality presets, not interchangeable numeric QPs.
QUALITY = {'high': 'very_high', 'maximum': 'ultra', 'small': 'high'}
ROOT = Path(os.environ.get('XDG_RUNTIME_DIR', f'/tmp/recording-{os.getuid()}')) / 'omascope-recording'
CONFIG = Path.home() / '.config/omarchy/omascope.json'


def validate(value):
    if not isinstance(value, dict) or set(value) != set(DEFAULT):
        raise ValueError('Encoding needs codec, quality and fps')
    for key, choices in CHOICES.items():
        if type(value[key]) is not type(DEFAULT[key]) or value[key] not in choices:
            raise ValueError(f'Invalid encoding {key}')
    return dict(value)


def preferences():
    try:
        stored = json.loads(CONFIG.read_text()).get('encoding', DEFAULT)
        return validate(stored)
    except (OSError, ValueError, TypeError, AttributeError):
        return dict(DEFAULT)


def read_state(name='encoding.json'):
    try:
        return json.loads((ROOT / name).read_text())
    except (OSError, ValueError):
        return {}


def write_state(value, name='encoding.json'):
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    p = ROOT / f'{name}.{os.getpid()}.tmp'
    p.write_text(json.dumps(value))
    p.replace(ROOT / name)


def candidates(codec):
    if codec == 'auto':
        return [('av1', 'gpu'), ('hevc', 'gpu'), ('h264', 'gpu'), ('h264', 'cpu')]
    return [(codec, 'gpu')] + ([('h264', 'cpu')] if codec == 'h264' else [])


def stop_child(proc):
    if proc.poll() is None:
        proc.send_signal(signal.SIGINT)
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def launch(options, args):
    """Try actual capture/encoder initialization, leaving the successful process running."""
    options = validate(options)
    filename = Path(args[args.index('-o') + 1])
    if filename.exists():
        raise RuntimeError('Recording output already exists; it was not overwritten.')
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    attempts = []
    write_state({'phase': 'starting', 'requested': options, 'filename': str(filename)})
    for codec, device in candidates(options['codec']):
        log = ROOT / f'encoder-{codec}-{device}.log'
        command = ['gpu-screen-recorder', *args, '-k', codec, '-encoder', device,
                   '-fallback-cpu-encoding', 'no', '-q', QUALITY[options['quality']],
                   '-f', str(options['fps']), '-fm', 'cfr', '-bm', 'qp']
        proc = None
        try:
            with log.open('w') as err:
                proc = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=err,
                                        start_new_session=True)
                deadline = time.monotonic() + 8
                ready_since = None
                while time.monotonic() < deadline and proc.poll() is None:
                    if filename.exists() and filename.stat().st_size > 0:
                        if ready_since is None:
                            ready_since = time.monotonic()
                        if time.monotonic() - ready_since >= 1:
                            recording_session.remember(proc.pid, filename)
                            write_state({'phase': 'recording', 'requested': options, 'codec': codec,
                                         'device': device, 'pid': proc.pid, 'filename': str(filename),
                                         'attempts': attempts, 'log': str(log)})
                            return proc.pid
                    time.sleep(.1)
                stop_child(proc)
            detail = log.read_text(errors='replace')[-2000:].strip()
            attempts.append({'codec': codec, 'device': device,
                             'error': detail or 'Encoder did not produce output within 8 seconds'})
        except BaseException:
            if proc is not None:
                stop_child(proc)
            raise
        # Only an output owned by this unsuccessful attempt is removed.
        filename.unlink(missing_ok=True)
    message = ('No working encoder found.' if options['codec'] == 'auto' else
               f"{options['codec'].upper()} could not start. Try Auto or H.264.")
    write_state({'phase': 'error', 'error': message, 'attempts': attempts, 'requested': options})
    raise RuntimeError(message + f' Details: {ROOT}/encoder-*.log')


def inspect_sample(filename):
    result = subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                             'format=duration,size:stream=codec_type,codec_name,width,height,avg_frame_rate',
                             '-of', 'json', str(filename)], capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    video = next(s for s in data['streams'] if s['codec_type'] == 'video')
    duration = float(data['format']['duration'])
    size = int(data['format']['size'])
    numerator, denominator = map(int, video['avg_frame_rate'].split('/'))
    return {'codec': video['codec_name'], 'width': video['width'], 'height': video['height'],
            'fps': round(numerator / denominator, 2) if denominator else 0,
            'seconds': round(duration, 2), 'mb': round(size / 1e6, 2),
            'mb_per_minute': round(size / 1e6 * 60 / duration, 1) if duration else 0,
            'audio': [s['codec_name'] for s in data['streams'] if s['codec_type'] == 'audio']}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--settings')
    parser.add_argument('args', nargs=argparse.REMAINDER)
    parsed = parser.parse_args()
    options = validate(json.loads(parsed.settings)) if parsed.settings else preferences()
    print(launch(options, parsed.args[1:] if parsed.args[:1] == ['--'] else parsed.args))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        state=read_state()
        write_state(dict(state, phase='error', error=str(exc)))
        print(str(exc), file=sys.stderr)
        sys.exit(1)
