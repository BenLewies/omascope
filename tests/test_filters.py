import importlib.util
from pathlib import Path
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('webcam_filters', ROOT / 'lib/webcam/filters.py')
filters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(filters)
NEW = ('comic', 'vhs', 'pixel', 'neon', 'deepfried')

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
