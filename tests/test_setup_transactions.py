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
        replace = s.rename_guarded
        def fail(source, target, exchange=False):
            if Path(target) == self.second:
                self.assertTrue((self.state / 'pending.json').exists())
                self.assertEqual(self.second.read_bytes(), b'old hyprland')
                raise OSError('simulated rename failure')
            return replace(source, target, exchange)
        with patch.object(s, 'rename_guarded', side_effect=fail):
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
real=s.apply_entry
def crash(entry):
    real(entry)
    if entry['path'] == str(first): os._exit(88)
s.apply_entry=crash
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

    def test_plan_retains_exact_shared_file_snapshots(self):
        config = self.base / 'config'
        (config / 'omarchy/extensions').mkdir(parents=True)
        (config / 'hypr').mkdir()
        shell = config / 'omarchy/shell.json'
        shell.write_text('{"bar":{"layout":{"left":[],"right":[]}},"user":1}')
        main = config / 'hypr/hyprland.lua'
        main.write_text('-- original\n')
        menu = config / 'omarchy/extensions/omarchy-menu.jsonc'
        menu.write_text('{"personal":{"label":"original"}}')
        with patch.object(s, 'CONFIG', config), patch.object(s, 'SHARE', ROOT):
            changes = s.plan()
        for path in (shell, main, menu):
            original = path.read_bytes()
            path.write_bytes(original + b'\nconcurrent save')
            with self.assertRaises(s.ConcurrentEdit):
                s.apply_transaction(changes, reload=False)
            self.assertEqual(path.read_bytes(), original + b'\nconcurrent save')
            path.write_bytes(original)
        self.assertFalse((self.state / 'pending.json').exists())

    def test_setup_rejects_save_during_runtime_setup(self):
        changes = s.ChangePlan(self.changes)
        args = argparse.Namespace(replace_shell_plugins=False, skip_runtime=False, no_reload=True)
        with patch.object(s, 'plan', return_value=changes), patch.object(s, 'setup_runtime', side_effect=lambda: self.first.write_bytes(b'new user settings')):
            with self.assertRaises(s.ConcurrentEdit):
                s.setup(args)
        self.assertEqual(self.first.read_bytes(), b'new user settings')
        self.assertEqual(self.second.read_bytes(), b'old hyprland')
        self.assertEqual(self.journal.read_bytes(), b'{}\n')

    def test_save_between_transaction_steps_rolls_back_other_files(self):
        apply = s.apply_entry
        def concurrent(entry):
            apply(entry)
            if entry['path'] == str(self.first):
                self.second.write_bytes(b'concurrent hyprland save')
        with patch.object(s, 'apply_entry', side_effect=concurrent):
            with self.assertRaises(s.ConcurrentEdit):
                s.apply_transaction(self.changes, reload=False)
        self.assertEqual(self.first.read_bytes(), b'old shell')
        self.assertEqual(self.second.read_bytes(), b'concurrent hyprland save')
        self.assertEqual(self.journal.read_bytes(), b'{}\n')
        self.assertFalse((self.state / 'pending.json').exists())

    def test_save_in_check_to_rename_gap_is_restored(self):
        rename = s.rename_guarded
        raced = False
        def concurrent(source, destination, exchange=False):
            nonlocal raced
            if destination == self.first and exchange and not raced:
                raced = True
                self.first.write_bytes(b'last-moment save')
            rename(source, destination, exchange)
        with patch.object(s, 'rename_guarded', side_effect=concurrent):
            with self.assertRaises(s.ConcurrentEdit):
                s.apply_transaction(self.changes, reload=False)
        self.assertEqual(self.first.read_bytes(), b'last-moment save')
        self.assertEqual(self.second.read_bytes(), b'old hyprland')
        self.assertEqual(self.journal.read_bytes(), b'{}\n')
        self.assertFalse((self.state / 'pending.json').exists())

    def test_file_created_during_missing_destination_commit_is_preserved(self):
        created = self.base / 'previously-absent'
        rename = s.rename_guarded
        def concurrent(source, destination, exchange=False):
            if destination == created:
                created.write_bytes(b'created by user')
            rename(source, destination, exchange)
        with patch.object(s, 'rename_guarded', side_effect=concurrent):
            with self.assertRaises(FileExistsError):
                s.apply_transaction({created: b'omascope'}, reload=False)
        self.assertEqual(created.read_bytes(), b'created by user')
        self.assertFalse((self.state / 'pending.json').exists())

    def test_deleted_destination_is_not_recreated_by_stale_plan(self):
        changes = s.ChangePlan(self.changes)
        self.first.unlink()
        with self.assertRaises(s.ConcurrentEdit):
            s.apply_transaction(changes, reload=False)
        self.assertFalse(self.first.exists())
        self.assertEqual(self.second.read_bytes(), b'old hyprland')

    def test_concurrent_edit_during_rollback_is_not_overwritten(self):
        rename = s.rename_guarded
        def concurrent(source, destination, exchange=False):
            # A shell save after rollback's identity check, before the rescue move.
            if source == self.first and not exchange:
                other = self.base / 'writer.tmp'
                other.write_bytes(b'user save during rollback')
                os.replace(other, self.first)
            rename(source, destination, exchange)
        with patch.object(s, 'rename_guarded', side_effect=concurrent), patch.object(s, 'reload_shell', side_effect=RuntimeError('reload failure')):
            with self.assertRaises(s.ConcurrentEdit):
                s.apply_transaction(self.changes)
        self.assertEqual(self.first.read_bytes(), b'user save during rollback')
        self.assertTrue((self.state / 'pending.json').exists())
        self.assertEqual(self.second.read_bytes(), b'old hyprland')

    def test_newer_destination_wins_during_recovery_restore(self):
        rename = s.rename_guarded
        def concurrent(source, destination, exchange=False):
            if destination == self.first and not exchange:
                self.first.write_bytes(b'new save before recovery rename')
            rename(source, destination, exchange)
        with patch.object(s, 'rename_guarded', side_effect=concurrent), patch.object(s, 'reload_shell', side_effect=RuntimeError('reload failure')):
            with self.assertRaises(s.ConcurrentEdit):
                s.apply_transaction(self.changes)
        self.assertEqual(self.first.read_bytes(), b'new save before recovery rename')
        self.assertTrue((self.state / 'pending.json').exists())

    def test_crash_after_exchange_preserves_racing_save_on_recovery(self):
        script = '''import importlib.util, os, sys
from pathlib import Path
spec=importlib.util.spec_from_file_location('s',sys.argv[1]);s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
s.STATE=Path(sys.argv[2]);first=Path(sys.argv[3]);real=s.rename_guarded
def crash(source,destination,exchange=False):
    if destination == first and exchange:
        first.write_bytes(b'concurrent save before crash')
        real(source,destination,exchange)
        os._exit(88)
    real(source,destination,exchange)
s.rename_guarded=crash
s.apply_transaction({first:b'new shell'},reload=False)
'''
        result = subprocess.run([sys.executable, '-c', script, str(ROOT / 'lib/setup.py'), str(self.state), str(self.first)])
        self.assertEqual(result.returncode, 88)
        self.assertEqual(self.first.read_bytes(), b'new shell')
        s.recover_pending()
        self.assertEqual(self.first.read_bytes(), b'concurrent save before crash')
        self.assertFalse((self.state / 'pending.json').exists())

    def test_changed_symlink_target_is_detected(self):
        target = self.base / 'target'
        target.write_bytes(b'old target')
        link = self.base / 'link'
        link.symlink_to(target)
        changes = s.ChangePlan({link: b'planned'})
        target.write_bytes(b'user target edit')
        with self.assertRaises(s.ConcurrentEdit):
            s.apply_transaction(changes, reload=False)
        self.assertTrue(link.is_symlink())
        self.assertEqual(target.read_bytes(), b'user target edit')

    def test_concurrent_deletion_during_reload_is_not_recreated(self):
        def fail():
            self.first.unlink()
            raise RuntimeError('reload failed')
        with patch.object(s, 'reload_shell', side_effect=fail):
            with self.assertRaises(s.ConcurrentEdit):
                s.apply_transaction(self.changes)
        self.assertFalse(self.first.exists())
        self.assertEqual(self.second.read_bytes(), b'old hyprland')
        self.assertTrue((self.state / 'pending.json').exists())

    def test_in_place_save_finishing_during_reload_is_recoverable(self):
        with self.first.open('r+b') as writer:
            def finish_save():
                writer.seek(0)
                writer.write(b'user save completed during reload')
                writer.truncate()
                writer.flush()
                os.fsync(writer.fileno())
            with patch.object(s, 'reload_shell', side_effect=finish_save):
                s.apply_transaction(self.changes)
        self.assertEqual(self.first.read_bytes(), b'new shell')
        self.assertFalse((self.state / 'pending.json').exists())
        recovery = [item for item in s.settings_recovery() if item['original'] == str(self.first)]
        self.assertEqual(len(recovery), 1)
        self.assertTrue(recovery[0]['changed'])
        self.assertEqual(Path(recovery[0]['retained']).read_bytes(), b'user save completed during reload')
        exported = s.settings_recovery(self.base / 'export')
        saved = next(item for item in exported if item['original'] == str(self.first))
        self.assertEqual(Path(saved['exported']).read_bytes(), b'user save completed during reload')
        self.assertEqual(self.first.read_bytes(), b'new shell')

    def test_open_writer_can_finish_after_successful_commit(self):
        with self.first.open('r+b') as writer:
            s.apply_transaction(self.changes, reload=False)
            before = next(item for item in s.settings_recovery() if item['original'] == str(self.first))
            self.assertFalse(before['changed'])
            writer.seek(0)
            writer.write(b'save completed after commit')
            writer.truncate()
            writer.flush()
            os.fsync(writer.fileno())
        after = next(item for item in s.settings_recovery() if item['original'] == str(self.first))
        self.assertTrue(after['changed'])
        self.assertEqual(Path(after['retained']).read_bytes(), b'save completed after commit')
        # A subsequent setup must not purge the retained inode either.
        s.apply_transaction({self.first: b'next setup'}, reload=False)
        self.assertEqual(Path(after['retained']).read_bytes(), b'save completed after commit')

    def test_retained_save_is_not_lost_when_reload_fails(self):
        with self.first.open('r+b') as writer:
            def finish_save():
                writer.seek(0)
                writer.write(b'user save during failed reload')
                writer.truncate()
                writer.flush()
                raise RuntimeError('reload failed')
            with patch.object(s, 'reload_shell', side_effect=finish_save):
                with self.assertRaises(RuntimeError):
                    s.apply_transaction(self.changes)
        self.assertEqual(self.first.read_bytes(), b'user save during failed reload')

    def test_export_refuses_to_overwrite_existing_directory(self):
        s.apply_transaction(self.changes, reload=False)
        destination = self.base / 'existing-export'
        destination.mkdir()
        sentinel = destination / 'manifest.json'
        sentinel.write_bytes(b'keep')
        with self.assertRaises(FileExistsError):
            s.settings_recovery(destination)
        self.assertEqual(sentinel.read_bytes(), b'keep')

    def test_completion_record_survives_interrupted_pending_cleanup(self):
        remove = s.remove_file
        def interrupted(path):
            if path == self.state / 'pending.json':
                raise OSError('interrupted pending cleanup')
            remove(path)
        with patch.object(s, 'remove_file', side_effect=interrupted):
            with self.assertRaises(OSError):
                s.apply_transaction(self.changes, reload=False)
        self.assertEqual(self.first.read_bytes(), b'new shell')
        self.assertTrue((self.state / 'pending.json').exists())
        s.recover_pending()
        self.assertEqual(self.first.read_bytes(), b'new shell')
        self.assertFalse((self.state / 'pending.json').exists())
        self.assertTrue(s.settings_recovery())
