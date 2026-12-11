"""Exercise the settings contracts consumed by the recording panel."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lib/webcam"))

def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

encoding = load('encoding_preferences', 'lib/encoding.py')
overlay = load('overlay_preferences', 'lib/webcam/overlay_settings.py')

class RecordingPreferences(unittest.TestCase):
    def test_encoding_rejects_invalid_or_extra_fields(self):
        for changes in ({'fps': True}, {'fps': 144}, {'codec': 'unknown'}, {'quality': 'low'}, {'extra': 1}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                encoding.validate(dict(encoding.DEFAULT, **changes))

    def test_invalid_encoding_file_uses_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'settings.json'
            path.write_text(json.dumps({'encoding': {'codec': 'unknown'}}))
            with patch.object(encoding, 'CONFIG', path):
                self.assertEqual(encoding.preferences(), encoding.DEFAULT)

    def test_overlay_roundtrip_and_rejected_edit_preserves_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'overlay.json'
            value = dict(overlay.DEFAULT, outline='static', theme=False, primary='#123456', filter='mono')
            overlay.save(value, path)
            self.assertEqual(overlay.read(path), value)
            for changes in ({'primary': '<img src=x>'}, {'period': 0}, {'intensity': 101}, {'theme': 'yes'}, {'filter': 'unknown'}):
                with self.subTest(changes=changes), self.assertRaises(ValueError):
                    overlay.save(dict(value, **changes), path)
                self.assertEqual(overlay.read(path), value)

    def test_bad_overlay_file_recovers_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'overlay.json'
            path.write_text('{broken')
            self.assertEqual(overlay.read(path), overlay.DEFAULT)

    def test_legacy_slider_strength_snaps_to_nearest_preset(self):
        for legacy, preset in ((0,25),(25,25),(38,50),(50,50),(74,75),(94,100),(100,100)):
            with self.subTest(legacy=legacy):
                self.assertEqual(overlay.validate({'intensity': legacy})['intensity'], preset)
