"""Solves the victory moves of every robot that has a module here and cooks them for the engine.
   python3 cook.py [ENGINE] [robot ...]       ENGINE defaults to v2/engine; its build/clipcook must exist (src/anim/cook_clips.py)
Writes ENGINE/assets/fighters/clips/victory_<robot>.kba and victory.txt (the table, see engine/src/anim/victory.h).
A robot module <robot>.py: moves with @move, TABLE = {move: dict(mood, weight, without, only, more, variant)}, CAMERA = {move: keys}, extra(eye keys) -> bone lines;
for a robot with its own stance and moving parts also a first line from layers.py and post(glb).
AIR = {move: [(kind, from, to, again, strength, bone, x, y, z, dx, dy, dz)]}: steam and dust, kinds in engine/src/anim/breath.h. FIRE = {move: [(frame, gain)]}: the robot's own fire."""
import importlib
import json
import os
import re
import subprocess
import sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROSTER = ['volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx']


def short(t):
    """The same numbers with fewer letters: 0.0500 is 0.05, -0.00 is 0."""
    def one(w):
        if not re.fullmatch(r'-?\d+\.\d+', w): return w
        w = w.rstrip('0').rstrip('.'); return '0' if w == '-0' else w
    return '\n'.join(' '.join(map(one, x.split(' '))) for x in t.split('\n'))


def settle(glb, moves, last=14):
    """The searches for belly, hood, tail and wings may end a move a few degrees off the first frame of its hold: the last frames lean over to it."""
    import numpy as np
    d = bytearray(open(glb, 'rb').read()); n = int.from_bytes(d[12:16], 'little'); J = json.loads(d[20:20 + n]); at = 20 + n + 8; A = {a['name']: a for a in J['animations']}

    def keys(an):
        for c in an['channels']:
            if c['target']['path'] == 'rotation':
                a = J['accessors'][an['samplers'][c['sampler']]['output']]; v = J['bufferViews'][a['bufferView']]
                yield c['target']['node'], np.frombuffer(d, '<f4', a['count'] * 4, at + v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 4)
    for m in moves:
        H = dict(keys(A[m + '_hold']))
        for i, q in keys(A[m]):
            if i not in H: continue
            z = H[i][0].astype(float); e = q[-1].astype(float); w = float(z @ e); z = z if w >= 0 else -z; g = np.degrees(2 * np.arccos(min(1, abs(w))))
            cloth = '_scarf_' in J['nodes'][i]['name']            # hangs where the simulation left it: any angle, but slowly
            if 1.5 < g < 30 or cloth and g > 1.5:                 # more is no rest of a search but a mistake in the move: the engine test tells
                k = min(30 if cloth else last, len(q) - 1); u = np.arange(1, k + 1) / k; u = (u * u * (3 - 2 * u))[:, None]; s = q[-k:].astype(float); t = z * np.where(s @ z < 0, -1, 1)[:, None]
                x = s * (1 - u) + t * u; q[-k:] = x / np.linalg.norm(x, axis=1, keepdims=True)
    open(glb, 'wb').write(d)


def one(robot, engine, tmp):
    os.environ['KB_BODY'] = robot; sys.path.insert(0, f'{HERE}/../../kit'); mod = importlib.import_module(robot); import base as B      # the module first: it may bring its own stance
    import clips, export_clips as X, measure as M                # noqa: E401
    N = B.names(); clips.solved = B.solved; X.names = lambda body: N; X.timing = lambda n: {}
    glb = f'{tmp}/victory_{robot}.glb'; X.main(glb); side = {}
    if hasattr(mod, 'post'):
        mod.post(glb)
    settle(glb, B.MOVES)
    for n in N:
        c, s = B.solved(n); side[n] = dict(planted={q: M.planted(c, q) for q in 'LR'}, skid=[dict(foot=q, frames=[a, b]) for q, a, b in c.info.get('skid', [])], loop=int(c.loop), hold_last=int(not c.loop))
    json.dump(dict(clips=side), open(glb[:-4] + '.json', 'w'))
    subprocess.run([f'{engine}/build/clipcook', f'{engine}/assets/fighters/clips/victory_{robot}.kba', glb, glb[:-4] + '.json'], check=True)
    h = B.S.HULL['hips'] - B.S.RIG.h[B.S.RIG.i['hips']]; low = [h[(h @ d).argmin()] for d in ((x, y, 1) for x in (-1, -.4, 0, .4, 1) for y in (-1, 0, 1))]      # underside of the pelvis
    o = [f'robot {robot}'] + sorted({f'seat {x:.3f} {z:.3f} {-y:.3f}' for x, y, z in low})
    for n in B.MOVES:
        c = B.solved(n)[0]; t = mod.TABLE[n]; o.append(f"move {n} {t['mood']} {t.get('weight', 1)}")
        o += [f'without {t["without"]}'] if t.get('without') else []; o += [f'only {t["only"]}'] if t.get('only') else []
        o += [f'more {k} {v}' for k, v in t.get('more', {}).items()] + [f'variant {k} {v}' for k, v in t.get('variant', {}).items()]
        o += [f'beat {f} {e} {v}' for f, e, v in sorted((e['frame'], e['name'], e['strength']) if isinstance(e, dict) else (e[0], e[1], e[2]) for e in c.events)] + [f'cam {" ".join(map(str, k))}' for k in mod.CAMERA[n]] + mod.extra(c.eye) + getattr(mod, 'BONES', {}).get(n, []) \
            + ['air ' + ' '.join(map(str, k)) for k in getattr(mod, 'AIR', {}).get(n, [])] + [f'fire {f} {v}' for f, v in getattr(mod, 'FIRE', {}).get(n, [])]
    open(f'{HERE}/{robot}.table', 'w').write('\n'.join(o) + '\n')


if __name__ == '__main__':
    a = sys.argv[1:]; engine = os.path.abspath(a.pop(0)) if a and a[0] not in ROSTER else os.path.abspath(HERE + '/../../../engine'); tmp = os.environ.get('KB_VICTORY_TMP', engine + '/build'); os.makedirs(engine + '/assets/fighters/clips', exist_ok=True)
    have = [r for r in ROSTER if os.path.exists(f'{HERE}/{r}.py')]
    for r in a or have:
        subprocess.run([sys.executable, '-c', f'import sys; sys.path.insert(0, {HERE!r}); import cook; cook.one({r!r}, {engine!r}, {tmp!r})'], check=True)
    open(engine + '/assets/fighters/clips/victory.txt', 'w').write('# written by v2/art/anim/victory/cook.py\n' + ''.join(short(open(f'{HERE}/{r}.table').read()) for r in have if os.path.exists(f'{HERE}/{r}.table')))
