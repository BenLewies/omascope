"""Filter identifiers shared by the standard-library settings helper and renderer."""
GROUPS = {
    'clean': ('studio', 'golden', 'cinema', 'matte', 'highkey'),
    'stylized': ('rotoscope', 'blueprint', 'risograph', 'pencil', 'popart'),
    'retro': ('gameboy', 'crt', 'super8', 'earlycam', 'dither'),
    'chaos': ('thermal', 'datamosh', 'fisheye', 'bulge', 'pinch', 'swirl', 'slitscan', 'echo', 'photocopier'),
}
KINDS = tuple(kind for group in GROUPS.values() for kind in group)
TEMPORAL = ('datamosh', 'slitscan', 'echo')

