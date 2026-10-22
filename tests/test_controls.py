import importlib.machinery
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from subprocess import CompletedProcess

loader = importlib.machinery.SourceFileLoader('controls', str(Path(__file__).resolve().parents[1]/'lib/bin/omascope-controls'))
spec = importlib.util.spec_from_loader(loader.name, loader)
c = importlib.util.module_from_spec(spec)
loader.exec_module(c)

class Controls(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        c.ROOT = Path(self.tmp.name) / 'state'
        c.MARKER = Path(self.tmp.name) / 'marker'
        self.file = Path(self.tmp.name) / 'current.mp4'
        self.file.write_text('recording')
        self.other = Path(self.tmp.name) / 'older.mp4'
        self.other.write_text('keep')
        c.MARKER.write_text(str(self.file))
        self.session = {'pid': 999999, 'ticks': '123', 'filename': str(self.file)}
        self.state = {'token': 'test', 'phase': 'recording', 'session': self.session}
        self.run = patch.object(c, 'run', return_value=CompletedProcess([], 0, 'Keep recording\n', '')).start()
        self.notify = patch.object(c, 'notify').start()
        self.addCleanup(patch.stopall)

    def test_decline_preserves_recording(self):
        with patch.object(c, 'current', return_value=self.state), patch.object(c.os, 'kill') as kill:
            c.discard()
            kill.assert_not_called()
        self.assertTrue(self.file.exists())

    def test_confirm_deletes_only_confirmed_recording(self):
        self.run.return_value.stdout = 'Discard recording\n'
        with patch.object(c, 'current', return_value=self.state), patch.object(c, 'same_process', side_effect=[True, False, False]), patch.object(c.os, 'kill') as kill:
            c.discard()
            kill.assert_called_once_with(999999, c.signal.SIGINT)
        self.assertFalse(self.file.exists())
        self.assertTrue(self.other.exists())
        self.assertFalse(c.MARKER.exists())

    def test_changed_recording_not_discarded(self):
        self.run.return_value.stdout = 'Discard recording\n'
        with patch.object(c, 'current', side_effect=[self.state, dict(self.state, token='new')]), patch.object(c.os, 'kill') as kill:
            c.discard()
            kill.assert_not_called()
        self.assertTrue(self.file.exists())

    def test_cancel_pending_countdown(self):
        self.run.return_value.stdout = 'Discard recording\n'
        pending = {'token': 'test', 'phase': 'countdown', 'owner': 999999}
        with c.locked(): c.save(pending)
        with patch.object(c, 'current', return_value=pending), patch.object(c.os, 'kill') as kill:
            c.discard()
            kill.assert_not_called()
        self.assertEqual(c.load(), {})
        self.assertTrue(self.file.exists())

    def test_three_second_countdown_then_start(self):
        self.run.return_value.stdout = '42\n'
        with patch.object(c, 'current', return_value={}), patch.object(c, 'active', return_value=self.session), patch.object(c.time, 'sleep') as sleep:
            c.start(['--fullscreen'])
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [1, 1, 1])
        titles = [call.args[6] for call in self.run.call_args_list if call.args[0] == 'omarchy-notification-send']
        self.assertEqual(titles, ['Omascope starts in 3…', 'Omascope starts in 2…', 'Omascope starts in 1…'])
        self.assertEqual(c.load()['phase'], 'recording')

    def test_cancel_during_countdown_prevents_start(self):
        with patch.object(c, 'current', return_value={}), patch.object(c.time, 'sleep', side_effect=lambda _: c.clear()):
            c.start(['--fullscreen'])
        self.assertFalse(any(call.args[0] == c.RECORDER for call in self.run.call_args_list))

    def test_toggle_off_and_on(self):
        for clients, flag in [('[{"title":"Omascope Webcam"}]', '--webcam-off'), ('[]', '--webcam-only')]:
            self.run.reset_mock()
            self.run.return_value.stdout = clients
            with patch.object(c, 'active', return_value=self.session): c.toggle_webcam()
            self.assertEqual(self.run.call_args.args, (c.RECORDER, flag))

    def test_camera_ready_before_countdown_and_reused(self):
        with patch.object(c, 'current', return_value={}), patch.object(c, 'active', return_value=self.session), patch.object(c.time, 'sleep'):
            c.start(['--fullscreen', '--with-webcam'])
        calls = [call.args for call in self.run.call_args_list]
        self.assertEqual(calls[0], (c.RECORDER, '--prepare-webcam', '--fullscreen', '--with-webcam'))
        self.assertEqual(calls[1][0], 'omarchy-notification-send')
        self.assertEqual(calls[-1], (c.RECORDER, '--fullscreen', '--with-webcam', '--webcam-prepared'))

    def test_failed_camera_does_not_count_down_or_record(self):
        self.run.return_value.returncode = 1
        with patch.object(c, 'current', return_value={}), patch.object(c.time, 'sleep') as sleep:
            c.start(['--fullscreen', '--with-webcam'])
            sleep.assert_not_called()
        self.assertEqual(self.run.call_count, 1)
        self.assertEqual(c.load(), {})

    def test_cancel_countdown_closes_preview(self):
        self.run.return_value.stdout = 'Discard recording\n'
        pending = {'token': 'test', 'phase': 'countdown', 'webcam_preview': True}
        with c.locked(): c.save(pending)
        with patch.object(c, 'current', return_value=pending): c.discard()
        self.assertTrue(any(call.args == (c.RECORDER, '--webcam-off') for call in self.run.call_args_list))
        self.assertEqual(c.load(), {})

    def test_no_active_recording_never_deletes_stale_file(self):
        with patch.object(c, 'current', return_value={}): c.discard()
        self.run.assert_not_called()
        self.assertTrue(self.file.exists())

if __name__ == '__main__': unittest.main()
