"""Live Omarchy palette and restrained animation for the webcam outline."""
import math
import os
from pathlib import Path
import re
import tomllib
import overlay_settings


def rgb(value):
    if isinstance(value, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', value):
        return tuple(int(value[i:i+2], 16) for i in (1, 3, 5))
    return None


class Outline:
    def __init__(self, state_home=None):
        self.state = Path(state_home or os.environ.get('XDG_STATE_HOME', Path.home()/'.local/state'))
        self.theme = self.state/'omarchy/current/theme/colors.toml'
        self.no_animation = self.state/'omarchy/toggles/hypr/no-animations.lua'
        self.accent = (239, 188, 153)
        self.secondary = (153, 188, 239)
        self.animated = True
        self.next_check = -math.inf
        self.settings = dict(overlay_settings.DEFAULT)

    def refresh(self, now):
        if now >= self.next_check:
            self.next_check = now + 1
            self.settings = overlay_settings.read()
            self.animated = not self.no_animation.exists()
            try:
                with self.theme.open('rb') as stream:
                    palette = tomllib.load(stream)
                accent = next((color for key in ('active_border_color', 'accent', 'color4', 'foreground')
                               if (color := rgb(palette.get(key)))), None)
                if accent is not None:
                    self.accent = accent
                    self.secondary = next((color for key in ('color5', 'color6', 'foreground')
                                           if (color := rgb(palette.get(key)))), accent)
            except (OSError, ValueError):
                pass  # Retain the last palette during a theme's atomic replacement.

    def colors(self, now, angles):
        """Return BGR colors for ring pixels; angles follow screen coordinates."""
        import numpy as np
        self.refresh(now)
        options = self.settings
        first_rgb = self.accent if options['theme'] else rgb(options['primary'])
        second_rgb = self.secondary if options['theme'] else rgb(options['secondary'])
        if not self.animated or options['outline'] in ('static', 'none'):
            return np.broadcast_to(np.asarray(first_rgb[::-1], dtype=np.float32),
                                   (len(angles), 3))
        phase = (now % options['period']) * math.tau / options['period']
        wave = np.cos(angles - phase)
        blend = ((1 - wave) / 2)[:, None]
        first = np.asarray(first_rgb[::-1], dtype=np.float32)
        second = np.asarray(second_rgb[::-1], dtype=np.float32)
        if options['outline'] == 'pulse':
            return np.broadcast_to(first * (1 - (.15 + .15*math.sin(phase))) + 255*(.15 + .15*math.sin(phase)), (len(angles), 3))
        gradient = first * (1 - blend) + second * blend if options['outline'] == 'flow' else np.broadcast_to(first, (len(angles), 3))
        # A narrow, brighter crest makes the clockwise orbit easy to follow.
        highlight = (0.45 * np.maximum(wave, 0) ** 12)[:, None]
        return gradient * (1 - highlight) + 255 * highlight
