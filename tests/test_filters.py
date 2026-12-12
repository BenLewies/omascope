import importlib.util
from pathlib import Path
import unittest
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lib/webcam"))
spec = importlib.util.spec_from_file_location('webcam_filters', ROOT / 'lib/webcam/filters.py')
filters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(filters)
from creator_catalog import KINDS
NEW = ('comic', 'vhs', 'pixel', 'neon', 'deepfried') + KINDS

class CreatorFilters(unittest.TestCase):
    def setUp(self):
        y, x = np.mgrid[:67, :83]
        self.frame = np.stack((x * 3 % 256, y * 4 % 256, (x+y) * 2 % 256), axis=2).astype(np.uint8)

    def render(self, engine, kind, frame=None, now=1, animated=True, intensity=100):
        return engine.apply(self.frame if frame is None else frame,
                            {'filter':kind, 'intensity':intensity}, now, animated, (20, 200, 255))

    def test_effect_contract_and_input_preserved(self):
        original = self.frame.copy()
        for kind in NEW:
            with self.subTest(kind=kind):
                result = self.render(filters.FilterEngine(), kind)
                self.assertEqual(result.shape, self.frame.shape)
                self.assertEqual(result.dtype, np.uint8)
                self.assertFalse(np.array_equal(result, self.frame))
                np.testing.assert_array_equal(self.frame, original)
                np.testing.assert_array_equal(self.render(filters.FilterEngine(), kind, intensity=0), original)

    def test_reduced_motion_is_time_independent(self):
        for kind in NEW:
            engine = filters.FilterEngine()
            np.testing.assert_array_equal(self.render(engine, kind, now=1, animated=False),
                                          self.render(engine, kind, now=20, animated=False))
            self.assertIsNone(engine.history)

    def test_neon_trail_decays_and_resets(self):
        frame = np.zeros_like(self.frame); frame[20:40, 20:40] = 255
        black = np.zeros_like(frame)
        engine = filters.FilterEngine()
        self.render(engine, 'neon', frame, now=1)
        trail = self.render(engine, 'neon', black, now=1.03)
        later = self.render(engine, 'neon', black, now=1.2)
        self.assertGreater(trail.sum(), later.sum())
        self.assertGreater(later.sum(), 0)
        self.render(engine, 'original', black, now=1.21)
        self.assertIsNone(engine.history)
        self.assertEqual(self.render(engine, 'neon', black, now=1.22).sum(), 0)

    def test_history_resets_on_shape_change_or_long_pause(self):
        engine = filters.FilterEngine()
        self.render(engine, 'neon')
        result = self.render(engine, 'neon', np.zeros((4, 5, 3), dtype=np.uint8), now=1.1)
        self.assertEqual(result.sum(), 0)
        self.render(engine, 'neon', now=2)
        result = self.render(engine, 'neon', np.zeros_like(self.frame), now=4)
        self.assertEqual(result.sum(), 0)

    def test_small_frames_are_supported(self):
        for kind in NEW:
            result = self.render(filters.FilterEngine(), kind, np.zeros((1, 1, 3), dtype=np.uint8))
            self.assertEqual(result.shape, (1, 1, 3))

    def test_vhs_animates_only_when_enabled(self):
        engine = filters.FilterEngine()
        self.assertFalse(np.array_equal(self.render(engine, 'vhs', now=1), self.render(engine, 'vhs', now=2)))


class TemporalCollections(unittest.TestCase):
    setUp = CreatorFilters.setUp
    render = CreatorFilters.render
    def test_temporal_buffers_are_bounded_and_cleared(self):
        from creator_catalog import TEMPORAL
        for kind in TEMPORAL:
            engine = filters.FilterEngine()
            for i in range(40):
                self.render(engine, kind, np.roll(self.frame, i, axis=1), now=i*.06)
            self.assertLessEqual(len(engine.creator.frames), 12)
            self.assertLessEqual(sum(f.nbytes for f in engine.creator.frames), 12*self.frame.nbytes)
            self.render(engine, 'original', now=3)
            self.assertEqual(len(engine.creator.frames), 0)
            self.assertIsNone(engine.creator.previous)

    def test_slitscan_contains_earlier_and_current_rows(self):
        engine = filters.FilterEngine()
        self.render(engine, 'slitscan', np.full_like(self.frame, 30), now=0)
        result = self.render(engine, 'slitscan', np.full_like(self.frame, 200), now=.06)
        self.assertLess(result[0].mean(), 40)
        self.assertGreater(result[-1].mean(), 180)

    def test_temporal_buffers_reset_after_pause_shape_or_zero_strength(self):
        from creator_catalog import TEMPORAL
        for kind in TEMPORAL:
            engine = filters.FilterEngine()
            self.render(engine, kind, now=1)
            self.render(engine, kind, np.zeros((3, 4, 3), dtype=np.uint8), now=1.1)
            self.assertTrue(all(f.shape == (3, 4, 3) for f in engine.creator.frames))
            if engine.creator.previous is not None:
                self.assertEqual(engine.creator.previous.shape, (3, 4, 3))
            self.render(engine, kind, now=3)
            self.assertLessEqual(len(engine.creator.frames), 1)
            self.render(engine, kind, now=3.1, intensity=0)
            self.assertEqual(len(engine.creator.frames), 0)
            self.assertIsNone(engine.creator.previous)

    def test_all_filter_choices_have_labels_and_renderers(self):
        import json, re
        import overlay_settings
        ui = (ROOT/'plugins/omascope.controls/OverlaySettings.qml').read_text()
        groups = json.JSONDecoder().raw_decode(re.search(r'readonly property var families:\s*([\s\S]*)', ui)[1])[0]
        listed = [kind for group in groups.values() for kind in group]
        self.assertEqual(set(listed), set(overlay_settings.CHOICES['filter']))
        self.assertEqual(len(listed), len(set(listed)))
        labels = json.loads((ROOT/'plugins/omascope.controls/i18n/en.json').read_text())
        for kind in listed:
            self.assertIn('filter.'+kind, labels)
            self.assertIn('filter.description.'+kind, labels)
            self.assertEqual(overlay_settings.validate({'filter':kind})['filter'], kind)

    def test_numpy_sampling_fallback_matches_integer_coordinates(self):
        from unittest.mock import patch
        import creator_effects
        image = self.frame.astype(np.float32)
        y, x = np.mgrid[:image.shape[0], :image.shape[1]].astype(np.float32)
        with patch.object(creator_effects, 'cv2', None):
            np.testing.assert_array_equal(creator_effects.sample(image, x, y), image)
            output = self.render(filters.FilterEngine(), 'swirl')
            self.assertEqual(output.shape, image.shape)
