"""Standard-library catalog shared by the renderer and preferences helper."""
GROUPS = {
    'elemental': ('inferno', 'phoenix', 'ghostfire', 'plasma', 'solar', 'aurora', 'frost', 'thunder', 'lava'),
    'cosmic': ('blackhole', 'eventhorizon', 'celestial', 'prismatic'),
    'arcane': ('runes', 'symbiote', 'dragon', 'bioluminescent', 'ink', 'spectral'),
    'crafted': ('chrome', 'glitch', 'comet', 'shattered', 'reactor', 'blossom', 'relic', 'paper'),
}
KINDS = tuple(kind for group in GROUPS.values() for kind in group)
# RGB pairs; custom and live-theme palettes can replace these colors.
PALETTES = {
    'inferno': ('#ff4508','#ffdc62'), 'phoenix': ('#d91543','#ffdc75'),
    'ghostfire': ('#713dff','#51ffd5'), 'plasma': ('#6840ff','#a2f5ff'),
    'solar': ('#ff7b00','#ffed94'), 'aurora': ('#20e3a0','#9c64ff'),
    'frost': ('#57b6ff','#ecffff'), 'thunder': ('#52638a','#d7e6ff'),
    'lava': ('#ed2904','#ffbc35'), 'blackhole': ('#ff6800','#ffe0a0'),
    'eventhorizon': ('#7f5bff','#e2e6ff'), 'celestial': ('#587ee8','#ffe4a0'),
    'prismatic': ('#ff63d2','#65f1f7'), 'runes': ('#a874ff','#ffe9a0'),
    'symbiote': ('#191527','#9756b8'), 'dragon': ('#7eac58','#ffbd53'),
    'bioluminescent': ('#16cfcb','#975eff'), 'ink': ('#291e45','#c166a1'),
    'spectral': ('#83baa8','#d7ffe7'), 'chrome': ('#65748c','#f5f9ff'),
    'glitch': ('#ff3864','#29edff'), 'comet': ('#69bfff','#f7efff'),
    'shattered': ('#78becb','#dcefff'), 'reactor': ('#278995','#81fff4'),
    'blossom': ('#995474','#ffd4e5'), 'relic': ('#a26721','#ffe29a'),
    'paper': ('#528db0','#f6c49e'),
}
