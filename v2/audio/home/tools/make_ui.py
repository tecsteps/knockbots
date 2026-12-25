#!/usr/bin/env python3
"""make_ui.py: the menus: detents, latches, clamps. The same clips as in the fights (../../design/world, ui/), so that one hand seems to have built all switches -> ../dist/ui.json and ui.bin"""
from cut import *
W = me + '/../../design/world/'; SRC = json.load(open(W + 'clips-made-from.json')); made = {}
for name, was in (('uimove', 'detent'), ('uislide', 'pawl'), ('uitab', 'selector'), ('uiok', 'latch'), ('uiback', 'release'), ('uipick', 'choose'), ('uistart', 'clamp'), ('uion', 'switch_on'), ('uioff', 'switch_off'), ('uino', 'blocked'), ('uiopen', 'drawer_out'), ('uishut', 'drawer_in')):
    for f in sorted(glob.glob(f'{W}content/clips/world/ui/{was}_[0-9].flac')):
        x, sr = sf.read(f); x = x.mean(1) if x.ndim > 1 else x; n = f'{name}_{f[-6]}'; assert sr == SR; x = x / np.abs(x).max() * amp(-6); sf.write(f'{OUT}/{n}.flac', x, SR, subtype='PCM_16'); made[n] = SRC[f'ui/{was}_{f[-6]}']
pack(made, 'ui', '56k')
