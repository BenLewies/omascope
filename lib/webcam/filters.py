"""Local BGR webcam effects; bounded per-camera motion history."""
import math
import numpy as np
from creator_effects import CreatorEffects, KINDS


def _edges(image):
    gray = image @ np.array([.114, .587, .299], dtype=np.float32)
    dx = np.abs(gray - np.roll(gray, 1, axis=1))
    dy = np.abs(gray - np.roll(gray, 1, axis=0))
    dx[:, 0] = 0
    dy[0, :] = 0
    return np.clip((dx + dy) / 65, 0, 1)


class FilterEngine:
    def __init__(self):
        self.creator = CreatorEffects()
        self.history = None
        self.last_time = None
        self.last_kind = None

    def apply(self, frame, settings, now, animated, accent):
        kind = settings['filter']
        strength = settings['intensity'] / 100
        if kind != self.last_kind or kind != 'neon' or not animated or strength == 0:
            self.history = None
            self.last_time = None
        self.last_kind = kind
        if kind not in KINDS or strength == 0:
            self.creator.reset()
        if kind == 'original' or strength == 0:
            return frame
        image = frame.astype(np.float32)
        height, width = frame.shape[:2]
        if kind in KINDS:
            effect = self.creator.apply(image, kind, now, animated, accent)
        elif kind == 'natural':
            effect = (image - 128) * 1.08 + 134
        elif kind == 'mono':
            gray = image @ np.array([.114, .587, .299], dtype=np.float32)
            effect = np.repeat(gray[:, :, None], 3, axis=2)
        elif kind in ('warm', 'cool'):
            effect = image + np.array([-14, 2, 16] if kind == 'warm' else [16, 2, -14])
        elif kind == 'shimmer':
            x = np.arange(width)[None, :, None] / width
            position = (now % 6) / 6 * 1.6 - .3 if animated else .5
            effect = image + 45 * np.exp(-((x-position)/.13)**2)
        elif kind == 'hologram':
            y = np.arange(height)[:, None, None]
            phase = now * 24 if animated else 0
            scan = .85 + .15 * np.sin((y-phase) * math.tau / 9)
            gray = image.mean(axis=2, keepdims=True)
            effect = (gray * np.array([1.25, 1.1, .65]) + 10) * scan
        elif kind == 'drift':
            mix = .5 + .5 * math.sin(now * math.tau / 8) if animated else .5
            effect = image * .75 + np.asarray(accent[::-1]) * (.15 + .2*mix)
        elif kind == 'comic':
            edges = _edges(image)
            effect = np.floor(image / 51) * 51 + 20
            y, x = np.ogrid[:height, :width]
            dots = ((x % 6 - 2.5)**2 + (y % 6 - 2.5)**2) < 1.8
            shadows = image.mean(axis=2) < 160
            ink = np.maximum(edges > .36, dots & shadows)
            effect *= (1 - .87 * ink[:, :, None])
        elif kind == 'vhs':
            y = np.arange(height)[:, None]
            phase = now * 1.8 if animated else 0
            shift = np.rint(2 * np.sin(y / 13 + phase)).astype(int)
            # One travelling tape crease; no full-frame flashes or random state.
            crease = (y - int((now % 8) / 8 * height)) % height < max(1, height // 30) if animated else y < height // 30
            shift = shift + crease * max(2, width // 55)
            x = np.clip(np.arange(width)[None, :] + shift, 0, width - 1)
            effect = image[np.arange(height)[:, None], x].copy()
            offset = max(1, width // 120)
            effect[:, :, 2] = effect[:, np.clip(np.arange(width) - offset, 0, width - 1), 2]
            effect[:, :, 0] = effect[:, np.clip(np.arange(width) + offset, 0, width - 1), 0]
            scan = np.where(y % 3 == 0, .72, 1)[:, :, None]
            grain = 5 * np.sin(np.arange(width)[None, :] * 1.7 + y * 2.3 + phase * 11)
            effect = effect * scan * .9 + 12 + grain[:, :, None]
        elif kind == 'pixel':
            block = max(2, min(height, width) // 40)
            # Average each block before enlarging to prevent pixel shimmer.
            padded = np.pad(image, ((0, (-height) % block), (0, (-width) % block), (0, 0)), mode='edge')
            small = padded.reshape(padded.shape[0] // block, block, padded.shape[1] // block, block, 3).mean(axis=(1, 3))
            small = np.rint(small / 51) * 51
            effect = np.repeat(np.repeat(small, block, axis=0), block, axis=1)[:height, :width]
        elif kind == 'neon':
            edges = _edges(image)
            glow = edges * 255
            neon = np.stack((glow, np.roll(glow, 2, axis=1) * .7, np.roll(glow, -2, axis=1)), axis=2)
            if animated:
                elapsed = now - self.last_time if self.last_time is not None else 0
                if self.history is not None and self.history.shape == neon.shape and 0 <= elapsed <= .5:
                    neon = np.maximum(neon, self.history * math.exp(-elapsed / .22))
                self.history = neon.copy()
                self.last_time = now
            effect = image * .32 + neon
        elif kind == 'deepfried':
            gray = image.mean(axis=2, keepdims=True)
            saturated = gray + (image - gray) * 2.8
            blur = (image + np.roll(image, 1, 0) + np.roll(image, -1, 0) + np.roll(image, 1, 1) + np.roll(image, -1, 1)) / 5
            y, x = np.ogrid[:height, :width]
            grain = 10 * np.sin(x * 2.7 + y * 1.9)
            effect = (saturated - 110) * 1.65 + 125 + (image - blur) * 2 + grain[:, :, None]
        else:
            return frame
        return np.clip(np.rint(image*(1-strength) + effect*strength), 0, 255).astype(np.uint8)


def apply(frame, settings, now, animated, accent):
    """Single-frame compatibility API. Use FilterEngine for temporal trails."""
    return FilterEngine().apply(frame, settings, now, animated, accent)
