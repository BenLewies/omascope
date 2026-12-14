"""Identity-bound ownership and shutdown of the recorder launched by Omascope."""
import json
import os
from pathlib import Path
import select
import signal
import sys
import tempfile

ROOT = Path(os.environ.get('XDG_RUNTIME_DIR', f'/tmp/recording-{os.getuid()}')) / 'omascope-recording'


def process(pid):
    try:
        path = Path('/proc') / str(int(pid))
        fields = (path / 'stat').read_text().rsplit(')', 1)[1].split()
        if fields[0] == 'Z' or path.stat().st_uid != os.getuid():
            return None
        args = (path / 'cmdline').read_bytes().decode().rstrip('\0').split('\0')
        return {'pid': int(pid), 'ticks': fields[19], 'args': args}
    except (OSError, ValueError, IndexError):
        return None


def matches(session):
    proc = process(session.get('pid', 0))
    if not proc or proc['ticks'] != session.get('ticks'):
        return False
    args = proc['args']
    return (bool(args) and Path(args[0]).name == 'gpu-screen-recorder'
            and '-o' in args and args.index('-o') + 1 < len(args)
            and args[args.index('-o') + 1] == session.get('filename'))


def remember(pid, filename):
    proc = process(pid)
    if not proc:
        raise RuntimeError('Recorder exited before its identity could be saved')
    session = {'pid': proc['pid'], 'ticks': proc['ticks'], 'filename': str(filename)}
    if not Path(filename).is_absolute() or not matches(session):
        raise RuntimeError('Recorder identity does not match its output')
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    record = dict(session, boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', dir=ROOT, delete=False) as stream:
            name = stream.name
            json.dump(record, stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, ROOT / 'recorder.json')
    finally:
        if name:
            Path(name).unlink(missing_ok=True)
    return session


def active():
    try:
        record = json.loads((ROOT / 'recorder.json').read_text())
        if record['boot_id'] != Path('/proc/sys/kernel/random/boot_id').read_text().strip():
            return None
        session = {key: record[key] for key in ('pid', 'ticks', 'filename')}
        return session if matches(session) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def stop(session=None, timeout=5, force=True):
    """Return (filename, forced), or None for a missing/stale owned session.

    A pidfd pins the process through both signals, including the timeout fallback;
    even PID reuse between identity validation and signaling cannot hit a new task.
    """
    owned = active()
    if not owned or (session is not None and session != owned):
        return None
    try:
        fd = os.pidfd_open(owned['pid'])
    except ProcessLookupError:
        return None
    try:
        # Validate again after opening the handle to close the PID reuse race.
        if not matches(owned):
            return None
        poll = select.poll()
        poll.register(fd, select.POLLIN)
        try:
            signal.pidfd_send_signal(fd, signal.SIGINT)
            forced = False
            if not poll.poll(int(timeout * 1000)):
                if not force:
                    raise RuntimeError('Recording is still stopping; the file was kept')
                signal.pidfd_send_signal(fd, signal.SIGKILL)
                forced = True
                if not poll.poll(5000):
                    raise RuntimeError('Recorder did not exit; the file was kept')
        except ProcessLookupError:
            forced = False
        return owned['filename'], forced
    finally:
        os.close(fd)


def main():
    if sys.argv[1:] == ['active']:
        return 0 if active() else 1
    if sys.argv[1:] == ['stop']:
        result = stop()
        if result is None:
            return 1
        print(result[0])
        return 2 if result[1] else 0
    raise ValueError('Expected active or stop')


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
