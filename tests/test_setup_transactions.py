import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('transaction_setup', ROOT / 'lib/setup.py')
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


class SetupTransactions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.state = self.base / 'state'
        self.state.mkdir()
        self.patch = patch.object(s, 'STATE', self.state)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.first = self.base / 'shell.json'
        self.first.write_bytes(b'old shell')
        self.first.chmod(0o640)
        self.second = self.base / 'hyprland.lua'
        self.second.write_bytes(b'old hyprland')
        self.journal = self.state / 'installation.json'
        self.journal.write_bytes(b'{}\n')
        self.changes = {self.first: b'new shell', self.second: b'new hyprland', self.journal: b'{"new": true}'}

    def assert_restored(self):
        self.assertEqual(self.first.read_bytes(), b'old shell')
        self.assertEqual(self.second.read_bytes(), b'old hyprland')
        self.assertEqual(self.journal.read_bytes(), b'{}\n')
        self.assertEqual(self.first.stat().st_mode & 0o777, 0o640)
        self.assertFalse((self.state / 'pending.json').exists())

    def test_failed_replace_keeps_complete_original_and_rolls_back(self):
        replace = s.os.replace
        def fail(source, target):
            if Path(target) == self.second:
                self.assertTrue((self.state / 'pending.json').exists())
                self.assertEqual(self.second.read_bytes(), b'old hyprland')
                raise OSError('simulated rename failure')
            return replace(source, target)
        with patch.object(s.os, 'replace', side_effect=fail):
            with self.assertRaises(OSError):
                s.apply_transaction(self.changes, reload=False)
        self.assert_restored()

    def test_reload_failure_restores_files_and_install_journal(self):
        with patch.object(s, 'reload_shell', side_effect=[RuntimeError('reload failed'), None]) as reload:
            with self.assertRaises(RuntimeError):
                s.apply_transaction(self.changes)
            self.assertEqual(reload.call_count, 2)
        self.assert_restored()

    def crash_after_first_write(self):
        script = '''import importlib.util, os, sys
from pathlib import Path
spec=importlib.util.spec_from_file_location('s',sys.argv[1]);s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
s.STATE=Path(sys.argv[2]);first=Path(sys.argv[3]);second=Path(sys.argv[4]);journal=s.STATE/'installation.json'
real=s.atomic_write
def crash(path,data,mode=None):
    real(path,data,mode)
    if path == first: os._exit(88)
s.atomic_write=crash
s.apply_transaction({first:b'new shell',second:b'new hyprland',journal:b'{"new": true}'},reload=False)
'''
        result = subprocess.run([sys.executable, '-c', script, str(ROOT / 'lib/setup.py'), str(self.state), str(self.first), str(self.second)])
        self.assertEqual(result.returncode, 88)
        self.assertTrue((self.state / 'pending.json').exists())
        self.assertEqual(self.first.read_bytes(), b'new shell')

    def test_process_interruption_is_recoverable_on_next_setup(self):
        self.crash_after_first_write()
        args = argparse.Namespace(replace_shell_plugins=False, skip_runtime=True, no_reload=True)
        def plan(_):
            self.assert_restored()
            return {}
        with patch.object(s, 'plan', side_effect=plan):
            s.setup(args)
        self.assertEqual(self.first.read_bytes(), b'old shell')

    def test_process_interruption_is_recoverable_on_next_disable(self):
        self.crash_after_first_write()
        s.disable(argparse.Namespace(no_reload=True))
        self.assertEqual(self.first.read_bytes(), b'old shell')
        self.assertEqual(self.second.read_bytes(), b'old hyprland')
        self.assertFalse((self.state / 'pending.json').exists())

    def test_recovery_preserves_newer_user_edits_and_undo_data(self):
        self.crash_after_first_write()
        self.first.write_bytes(b'user edited after crash')
        with self.assertRaises(RuntimeError):
            s.recover_pending()
        self.assertEqual(self.first.read_bytes(), b'user edited after crash')
        self.assertTrue((self.state / 'pending.json').exists())
        self.assertEqual(self.second.read_bytes(), b'old hyprland')

    def test_symlink_and_new_file_restored_on_failure(self):
        target = self.base / 'actual'
        target.write_bytes(b'original target')
        link = self.base / 'linked'
        link.symlink_to(target)
        created = self.base / 'new-file'
        with patch.object(s, 'reload_shell', side_effect=RuntimeError('reload failed')):
            with self.assertRaises(RuntimeError):
                s.apply_transaction({link: b'changed', created: b'created'})
        self.assertTrue(link.is_symlink())
        self.assertEqual(target.read_bytes(), b'original target')
        self.assertFalse(created.exists())

    def test_success_persists_files_and_removes_pending_record(self):
        s.apply_transaction(self.changes, reload=False)
        for path, content in self.changes.items():
            self.assertEqual(path.read_bytes(), content)
        self.assertEqual(self.first.stat().st_mode & 0o777, 0o640)
        self.assertFalse((self.state / 'pending.json').exists())
