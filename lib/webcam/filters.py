"""Lightweight webcam filters. No camera pixels leave the device."""
import math
import numpy as np


def apply(frame, settings, now, animated, accent):
    kind = settings['filter']
    strength = settings['intensity'] / 100
    if kind == 'original' or strength == 0:
        return frame
    image = frame.astype(np.float32)
    if kind == 'natural':
        effect = (image - 128) * 1.08 + 134
    elif kind == 'mono':
        gray = image @ np.array([.114, .587, .299], dtype=np.float32)
        effect = np.repeat(gray[:, :, None], 3, axis=2)
    elif kind in ('warm', 'cool'):
        effect = image + np.array([-14, 2, 16] if kind == 'warm' else [16, 2, -14])
    elif kind == 'shimmer':
        x = np.arange(frame.shape[1])[None, :, None] / frame.shape[1]
        position = (now % 6) / 6 * 1.6 - .3 if animated else .5
        effect = image + 45 * np.exp(-((x-position)/.13)**2)
    elif kind == 'hologram':
        y = np.arange(frame.shape[0])[:, None, None]
        phase = now * 24 if animated else 0
        scan = .85 + .15 * np.sin((y-phase) * math.tau / 9)
        gray = image.mean(axis=2, keepdims=True)
        effect = (gray * np.array([1.25, 1.1, .65]) + 10) * scan
    elif kind == 'drift':
        mix = .5 + .5 * math.sin(now * math.tau / 8) if animated else .5
        effect = image * .75 + np.asarray(accent[::-1]) * (.15 + .2*mix)
    else:
        return frame
    return np.clip(np.rint(image*(1-strength) + effect*strength), 0, 255).astype(np.uint8)
