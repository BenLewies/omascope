"""Validated, atomic preferences shared by the bar panel and webcam renderer."""
import json
import os
from pathlib import Path
import sys
import tempfile
from creator_catalog import KINDS
from outline_catalog import KINDS as OUTLINE_KINDS

CONFIG = Path(os.environ.get('XDG_CONFIG_HOME', Path.home()/'.config'))/'omarchy/omascope-overlay.json'
DEFAULT = dict(outline='flow', theme=True, primary='#3fc4de', secondary='#ee64ac',
               width=4, period=6, filter='original', intensity=50, outline_palette='style')
CHOICES = {'outline': ('none', 'static', 'pulse', 'orbit', 'flow') + OUTLINE_KINDS,
           'outline_palette': ('style', 'theme', 'custom'),
           'filter': ('original', 'natural', 'mono', 'warm', 'cool', 'shimmer', 'hologram', 'drift', 'comic', 'vhs', 'pixel', 'neon', 'deepfried') + KINDS}


def validate(value):
    import re
    if not isinstance(value, dict) or set(value) - set(DEFAULT):
        raise ValueError('Invalid overlay settings')
    result = dict(DEFAULT, **value)
    for key, choices in CHOICES.items():
        if result[key] not in choices:
            raise ValueError('Invalid ' + key)
    if type(result['theme']) is not bool:
        raise ValueError('Theme colors must be on or off')
    for key in ('primary', 'secondary'):
        if not isinstance(result[key], str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', result[key]):
            raise ValueError('Colors must use #RRGGBB')
    for key, low, high in (('width', 1, 10), ('period', 2, 20), ('intensity', 0, 100)):
        if type(result[key]) is not int or not low <= result[key] <= high:
            raise ValueError(f'{key} must be between {low} and {high}')
    # Migrate values saved by the former continuous slider to the nearest preset.
    result["intensity"] = min((25, 50, 75, 100), key=lambda value: abs(value-result["intensity"]))
    return result


def read(path=CONFIG):
    try:
        return validate(json.loads(path.read_text()))
    except (OSError, ValueError, TypeError):
        return dict(DEFAULT)


def save(value, path=CONFIG):
    value = validate(value)
    path.parent.mkdir(parents=True, exist_ok=True)
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as stream:
            name = stream.name
            json.dump(value, stream, indent=2)
            stream.write('\n')
        os.replace(name, path)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)
    return value


if __name__ == '__main__':
    try:
        action = sys.argv[1] if len(sys.argv) > 1 else 'read'
        if action == 'read': result = read()
        elif action == 'save': result = save(json.loads(sys.argv[2]))
        elif action == 'reset': result = save(DEFAULT)
        else: raise ValueError('Unknown overlay action')
        print(json.dumps(result))
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
