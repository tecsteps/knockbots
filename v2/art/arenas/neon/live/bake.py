"""Bake of Neon Heights for the living version. Runs ../build.py unchanged in memory, with three differences:

    * no parked cars and no standing crowd: the runtime drives them, so neither their mirror images on the
      wet road nor their lamps on the asphalt may be baked;
    * after the lightmaps it bakes what single signs add to them ("shares"): one scalar per sign and texel.
      The runtime subtracts (1 - gain) * share * colour when that sign dims or fails;
    * the same shares for the probe volume, so that the robots lose the light too.

    v2/tools/blender.sh v2/art/arenas/neon/live/bake.py TEX_DIR OUT_DIR bake spp=... size=... probespp=... reflspp=...
Three signs fit into one bake: one lamp is pure red, one green, one blue.
"""
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, '../build.py')).read()


def swap(a, b, need=True):
    global src
    if src.count(a) != 1:
        if need:
            sys.exit(f'live/bake.py: build.py changed, cannot find once: {a[:70]!r}')
        return
    src = src.replace(a, b)


if 'LIVING' not in src:                                      # build.py may know the switch itself one day
    swap('    for x in (-8.25, -4.95, -1.75, 1.75, 4.95, 8.25):\n        z, d =', '    for x in ():\n        z, d =')
    swap('    for _ in range(150): ', '    for _ in range(0): ')
    swap('\n    for _ in range(26):\n        person(', '\n    for _ in range(0):\n        person(')
SIGNS_LIT = json.load(open(os.path.join(HERE, 'life.json')))['share']   # name -> lamp positions and the frame they are given in
hook = '''
def shares(size):
    """What each listed sign adds to lightmaps and probes: channel i of picture p is sign order[p][i]."""
    lights = {o.name: o for o in bpy.data.objects if o.type == 'LIGHT'}
    names, own = list(SIGNS_LIT), {}
    for n, g in SIGNS_LIT.items():
        F = avenue_frame() if g.get('street') else None
        for q in g['lamps']:
            p = Vector(q)
            if F:
                F.__enter__(); p = TURN @ p; F.__exit__()
            k = min(range(len(LAMPS)), key=lambda i: (LAMPS[i][1] - p).length)
            d = (LAMPS[k][1] - p).length
            assert d < 2.5, (n, q, d)
            own.setdefault(n, []).append(k)
            print('share', n, 'lamp', k, 'at', [round(v, 2) for v in LAMPS[k][1]], 'colour', LAMPS[k][5], 'radiance', LAMPS[k][6], flush=True)
    out = dict(order=[names[i:i + 3] for i in range(0, len(names), 3)], colour={n: list(LAMPS[own[n][0]][5]) for n in names}, lightmaps=[], probes=[])
    A._others(False)
    A.keylight.hide_render = True
    keep = A.d.get('probes')
    for p, trio in enumerate(out['order']):
        for i, n in enumerate(trio):
            for k in own[n]:
                l = lights[f'lamp{k}']
                l.hide_render = False
                m = max(LAMPS[k][5])
                l.data.color = [m * (c == i) for c in range(3)]
        row = []
        for k, obs in enumerate(A.layers):
            for o in obs:
                o.data.uv_layers['lm'].active = True
            A.city = k == 1
            a = _arena.Arena._bake(A, obs, size, max(32, SPP), {'DIRECT', 'INDIRECT'}, 0)
            A.cover = a.sum(-1) > 0
            a = grow(_arena.Arena._denoise(A, a), a.sum(-1) > 0, 8)
            f = f'{NAME}_share{p}_{k}.exr'
            _arena.save_exr(os.path.join(OUT, f), a)
            row.append(f)
            A.log('share', p, k, 'mean', a.mean((0, 1)))
            for o in obs:
                o.data.uv_layers[0].active = True
        out['lightmaps'].append(row)
        others, A._others = A._others, lambda on: None       # the probe bake must not switch the rest back on
        light, A._light = A._light, lambda obs, s_, spp, margin=0: _arena.Arena._bake(A, obs, s_, spp, {'DIRECT', 'INDIRECT'}, margin)
        A.probes((-15, .1, -7.2), (15, 6.1, 7.8), (21, 7, 11), int(OPT.get('probespp', SPP * 2)))
        A._others, A._light = others, light
        os.replace(f'{OUT}/{NAME}_sh.bin', f'{OUT}/{NAME}_share{p}_sh.bin')
        out['probes'].append(f'{NAME}_share{p}_sh.bin')
        for n in trio:
            for k in own[n]:
                lights[f'lamp{k}'].hide_render = True
                lights[f'lamp{k}'].data.color = LAMPS[k][5]
    A.d.pop('probes', None)
    if keep:
        A.d['probes'] = keep
    A.keylight.hide_render = False
    A._others(True)
    json.dump(out, open(f'{OUT}/shares.json', 'w'), indent=1)


'''
swap("if 'look' in MODES:\n", hook + "if 'look' in MODES:\n")
swap("    # the flood lamp is aimed at the pad;", "    shares(int(OPT.get('sharesize', 1024)))\n    # the flood lamp is aimed at the pad;")
g = dict(__name__='__main__', __file__=os.path.join(HERE, '../build.py'), SIGNS_LIT=SIGNS_LIT)
exec(compile(src, os.path.join(HERE, '../build.py'), 'exec'), g)
