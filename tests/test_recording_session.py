import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('owned_recorder', Path(__file__).resolve().parents[1] / 'lib/recording_session.py')
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


class RecordingSessionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root_patch = patch.object(r, 'ROOT', self.base / 'runtime')
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)

    def recorder(self, name, ignore=False):
        filename = self.base / (name + '.mp4')
        script = ('import signal,time,sys; from pathlib import Path; '
                  'signal.signal(signal.SIGINT, signal.SIG_IGN if sys.argv[1] == "ignore" else lambda *_: sys.exit(0)); '
                  'Path(sys.argv[-1]).write_text("ready"); time.sleep(60)')
        proc = subprocess.Popen(['gpu-screen-recorder', '-c', script, 'ignore' if ignore else 'exit', '-o', str(filename)], executable=sys.executable)
        def cleanup():
            if proc.poll() is None:
                proc.kill()
            proc.wait()
        self.addCleanup(cleanup)
        deadline = time.monotonic() + 5
        while not filename.exists() and time.monotonic() < deadline:
            time.sleep(.01)
        self.assertTrue(filename.exists())
        return proc, filename

    def test_graceful_stop_leaves_unrelated_recorder_running(self):
        owned, filename = self.recorder('owned')
        other, _ = self.recorder('unrelated')
        r.remember(owned.pid, filename)
        self.assertEqual(r.stop(timeout=1), (str(filename), False))
        owned.wait(timeout=2)
        self.assertIsNone(other.poll())
        self.assertIsNone(r.active())

    def test_timeout_kills_only_owned_process(self):
        owned, filename = self.recorder('owned', ignore=True)
        other, _ = self.recorder('unrelated', ignore=True)
        r.remember(owned.pid, filename)
        self.assertEqual(r.stop(timeout=.05), (str(filename), True))
        owned.wait(timeout=2)
        self.assertEqual(owned.returncode, -9)
        self.assertIsNone(other.poll())

    def test_missing_state_does_not_adopt_another_recorder(self):
        other, _ = self.recorder('unrelated')
        self.assertIsNone(r.stop())
        self.assertIsNone(other.poll())

    def test_reused_pid_and_previous_boot_are_rejected(self):
        proc, filename = self.recorder('owned')
        r.remember(proc.pid, filename)
        path = r.ROOT / 'recorder.json'
        original = json.loads(path.read_text())
        for change in ({'ticks': '0'}, {'boot_id': 'previous-boot'}, {'filename': '/other.mp4'}):
            path.write_text(json.dumps(dict(original, **change)))
            self.assertIsNone(r.stop())
            self.assertIsNone(proc.poll())

    def test_identity_rechecked_after_pidfd_open(self):
        session = {'pid': 42, 'ticks': '7', 'filename': '/owned.mp4'}
        with patch.object(r, 'active', return_value=session), patch.object(r, 'matches', return_value=False), patch.object(r.os, 'pidfd_open', return_value=77), patch.object(r.os, 'close') as close, patch.object(r.signal, 'pidfd_send_signal') as send:
            self.assertIsNone(r.stop())
            send.assert_not_called()
            close.assert_called_once_with(77)

    def test_discard_timeout_preserves_file_and_process(self):
        proc, filename = self.recorder('owned', ignore=True)
        session = r.remember(proc.pid, filename)
        with self.assertRaises(RuntimeError):
            r.stop(session, timeout=.05, force=False)
        self.assertTrue(filename.exists())
        self.assertIsNone(proc.poll())

    def test_wrong_expected_session_does_not_signal(self):
        proc, filename = self.recorder('owned')
        session = r.remember(proc.pid, filename)
        self.assertIsNone(r.stop(dict(session, ticks='wrong')))
        self.assertIsNone(proc.poll())
