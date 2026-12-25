"""What a robot with its own body needs around the common solver: its own stance before (`own`), its own moving
parts after (`halo`, `viper`). A robot module calls `own` in its first line and names its layer in `post`."""
import hashlib
import importlib.util
import math
import os
import pickle
import sys
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.environ.get('KB_ANIM_SRC', os.path.dirname(HERE)); ROBOTS = os.path.normpath(HERE + '/../../robots')


def own(path):
    """Runs robots/<path>: it patches stance and clips of the solver in memory."""
    os.environ['KB_ANIM_DIR'] = SRC; sys.path.append(os.path.dirname(f'{ROBOTS}/{path}')); a = sys.argv; sys.argv = ['own.py', SRC]
    try:
        sp = importlib.util.spec_from_file_location('own', f'{ROBOTS}/{path}'); m = importlib.util.module_from_spec(sp); sys.modules['own'] = m; sp.loader.exec_module(m)
    finally:
        sys.argv = a
    return m


def halo(glb, wings, ring={}):
    """robots/halo/wingclips.py on the moves. wings: move -> keys [(frame, fold, splay or None)] or dict(L=keys, R=keys); fold -1 shut .. 1 open,
    splay in degrees: 24 trails behind her, 90 spreads to the sides, over 90 comes forward (then nothing but the keys counts, no search). ring: move -> keys [(frame, degrees round, tilt)]; full thirds look the same."""
    import numpy as np
    src = open(ROBOTS + '/halo/wingclips.py').read(); assert src.rstrip().endswith('\nmain()'); src = src.rstrip()[:-7]; e = ROBOTS + '/halo/export/halo'; out = glb[:-4] + '_wings.glb'
    a, cwd = sys.argv, os.getcwd(); sys.argv = ['wingclips.py', SRC, e + '.glb', e + '.json', glb, out]; W = {'__name__': 'wingclips', '__file__': ROBOTS + '/halo/wingclips.py'}; exec(compile(src, 'wingclips.py', 'exec'), W); sys.argv = a

    def track(keys, m, i, rest):
        x = [k[0] for k in keys]; y = [k[i] if len(k) > i and k[i] is not None else rest(k) for k in keys]; f = np.arange(m + 1); o = np.full(m + 1, float(y[-1]))
        for j in range(len(x) - 1):
            q = (f >= x[j]) & (f <= x[j + 1]); u = np.clip((f[q] - x[j]) / max(x[j + 1] - x[j], 1e-6), 0, 1); o[q] = y[j] + (y[j + 1] - y[j]) * (u * u * u * (10 + u * (6 * u - 15)))
        o[:int(x[0])] = y[0]; return o
    solve = W['solve']; F = W['splay_of']

    def mine(n):
        base = n[:-5] if n.endswith('_hold') else n; K = wings[base]; m = W['clips'].solved(n)[0].n; S_ = {}
        for q in 'LR':
            k = K[q] if isinstance(K, dict) else K; k = [(0, *k[-1][1:])] if n.endswith('_hold') else k
            S_[q] = track(k, m, 1, lambda _: 0), track(k, m, 2, lambda z: F(z[1]))
        W['wish'] = lambda *_: (S_['L'][0], None); W['spread'] = lambda *_: S_['L'][1]
        w = W['clips'].solved(n)[1]; key = hashlib.md5(b''.join(np.ascontiguousarray(v).tobytes() for v in (w['X'], *S_['L'], *S_['R']))).hexdigest(); keep = f"{os.environ.get('KB_ANIM_WORK', '/nowhere')}/wings/{key}.pkl"; os.makedirs(os.path.dirname(keep), exist_ok=True)
        if os.path.exists(keep):
            both, rep = pickle.load(open(keep, 'rb')); W['report'][n] = rep
        else:
            both = [solve(n)]
        if len(both) == 1 and isinstance(K, dict) and not os.path.exists(keep):
            W['wish'] = lambda *_: (S_['R'][0], None); W['spread'] = lambda *_: S_['R'][1]; both.append(solve(n)); both[0][1]['R'] = both[1][1]['R']
        if not os.path.exists(keep): pickle.dump((both[:1], W['report'][n]), open(keep, 'wb'))      # the search is slow
        o = both[0][1]
        for q in 'LR':
            if S_[q][1].max() > 92:                               # she brings the wing forward on purpose: the search knows only wings behind her
                z = np.zeros(m + 1); o[q] = (S_[q][0], S_[q][1], z, z, np.zeros((m + 1, 6)))
        if base in ring:
            k = ring[base]; k = [(0, *k[-1][1:])] if n.endswith('_hold') else k; o['turn'] = np.radians(track(k, m, 1, None)); o['brace'] = np.radians(track(k, m, 2, None))
        elif n.endswith('_hold'): o['turn'] = o['turn'] + 2 * np.pi / 3 * max(1, round(W['clips'].solved(base)[0].n / 72))      # the hold takes the ring where the move left it
        return m, o
    W['solve'] = mine; W['main'](); os.chdir(cwd); os.replace(out, glb)


def loose(glb, name, bone, world):
    """Table lines that move one bone of the finished clip freely: world(frame, X, R) -> (X, R) in glTF axes, from where the clip has it."""
    import numpy as np
    sys.path.insert(0, SRC); import pack; import solver as S
    J, blob = pack.read(glb); an = next(a for a in J['animations'] if a['name'] == name); N = J['nodes']; par = {c: i for i, x in enumerate(N) for c in x.get('children', [])}; K = {}
    for c in an['channels']:
        a = J['accessors'][an['samplers'][c['sampler']]['output']]; v = J['bufferViews'][a['bufferView']]; w = 4 if a['type'] == 'VEC4' else 3
        K[c['target']['node'], c['target']['path']] = np.frombuffer(blob, '<f4', a['count'] * w, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, w)
    m = max(len(v) for v in K.values()); M = lambda q: S.q2m(np.asarray(q, float)[:, [3, 0, 1, 2]])

    def fk(i):
        x = N[i]; r = K.get((i, 'rotation')); r = np.tile(x.get('rotation', [0, 0, 0, 1]), (m, 1)) if r is None else r; t = K.get((i, 'translation')); t = np.tile(x.get('translation', [0, 0, 0]), (m, 1)) if t is None else t
        if i not in par: return M(r), np.asarray(t, float)
        R, X = fk(par[i]); return R @ M(r), X + np.einsum('fij,fj->fi', R, t)
    i = next(i for i, x in enumerate(N) if x.get('name') == bone); R, X = fk(i); Rp = fk(par[i])[0]; o = []; near = None
    for f in range(m):
        w = world(f, X[f], R[f])
        if w is None: continue
        d = Rp[f].T @ (w[0] - X[f]); T = R[f].T @ w[1]; e = np.array([math.atan2(T[2, 1], T[2, 2]), math.asin(max(-1, min(1, -T[2, 0]))), math.atan2(T[1, 0], T[0, 0])]); alt = np.array([e[0] + math.pi, math.pi - e[1], e[2] + math.pi]); near = e * 0 if near is None else near
        e = min((v + 2 * math.pi * np.round((near - v) / (2 * math.pi)) for v in (e, alt)), key=lambda v: np.abs(v - near).sum()); near = e      # glm: about z, y, x
        o.append((f, *d, *np.degrees(e)))
    return ['bone %s %d %.4f %.4f %.4f %.2f %.2f %.2f' % (bone, *k) for k in o]


def viper(glb, parts):
    """robots/viper/dry/moves.py on the moves. parts: move -> dict(hood=[(frame, ribs 0..1 or 3 values)], flare, jaw, fang=[(frame, L, R)], tail=fn(frame, link) -> (yaw, pitch) degrees on top, wave)."""
    import numpy as np
    for n in ('moves', 'sheet', 'clear', 'dry', 'pose'): sys.modules.pop(n, None)      # names that the solver's tools use too
    sys.path[:0] = [ROBOTS + '/viper/dry', ROBOTS + '/viper', os.path.dirname(ROBOTS)]; import moves as V; import clear; import sheet; import dry as D; from mathutils import Quaternion
    S, body = sheet.model(); V.CLEARED = clear.Body(body); C = V.Clips(glb, D.Arm(S)); layer, tail = V.layer, V.tail; now = {}

    def mine(name, m, ex):
        b = name[:-5] if name.endswith('_hold') else name; now['n'] = name; p = parts[b]; H, fl, fa, jaw, wave = layer('win_b_hold' if name.endswith('_hold') else 'idle', m, ex)
        def tr(k, w, d):
            ks = p.get(k, d); n = np.array([np.broadcast_to(np.asarray(v[1:] if len(v) > 2 else v[1], float), (w,)) for v in ks]); x = [v[0] for v in ks]
            if name.endswith('_hold') or len(ks) == 1: return np.tile(n[-1], (m, 1))
            if x[-1] < m - 1: x, n = x + [m - 1], np.vstack([n, n[-1]])
            return np.stack([V.track(m, list(zip(x, n[:, i]))) for i in range(w)], 1)
        H = tr('hood', 3, [(0, .95)]); t = np.arange(m) / (m - 1)
        if name.endswith('_hold'): H = H + p.get('breath', .03) * np.sin(2 * np.pi * t[:, None] * 2 - np.arange(3) * .8)
        return H, tr('flare', 1, [(0, 0)])[:, 0], tr('fang', 2, [(0, 0, 0)]), tr('jaw', 1, [(0, 3)])[:, 0], wave * p.get('wave', 1)

    def swing(arm, frames, m, loop, wave, hang):
        o = tail(arm, frames, m, loop, wave, hang); n = now['n']; h = n.endswith('_hold'); p = parts[n[:-5] if h else n]; fn = p.get('tail_hold' if h else 'tail')
        if fn is None and h and p.get('tail'): fn = lambda f, i: p['tail'](10 ** 6, i)
        if fn:
            for i, k in enumerate(sorted(o)):
                for f in range(m):
                    y, z = fn(f, i); o[k][f] = o[k][f] @ Quaternion((1, 0, 0), math.radians(z)) @ Quaternion((0, 0, 1), math.radians(y))
        return o
    V.layer, V.tail = mine, swing; V.LOOPS = tuple(n for n in C.anim if n.endswith('_hold')); V.FINGERS = tuple(p for p in parts if parts[p].get('claws')); V.write(C, glb); print('left deeper than 15 mm', V.LEFT)


def keyed(keys, m, width=1):
    """[(frame, value ...)] as smooth curves, (m + 1, width)."""
    import numpy as np
    f = np.arange(m + 1); x = [k[0] for k in keys]; y = np.array([k[1:] for k in keys], float); o = np.repeat(y[-1:], m + 1, 0)
    for j in range(len(x) - 1):
        q = (f >= x[j]) & (f <= x[j + 1]); u = np.clip((f[q] - x[j]) / max(x[j + 1] - x[j], 1e-6), 0, 1)[:, None]; o[q] = y[j] + (y[j + 1] - y[j]) * (u * u * (3 - 2 * u))
    o[f < x[0]] = y[0]; return o[:, 0] if width == 1 else o


def titan(glb, parts):
    """robots/titan/gears.py on the moves. parts: move -> dict(rev=[(frame, 0..1)], brow=[(frame, degrees down, tilt)] (below 0 raised), lid=[(frame, strength)] jumps of the hatches, spade=[(frame, 0..1)], beacon=turns). The hold keeps the last keys."""
    import numpy as np
    src = open(ROBOTS + '/titan/gears.py').read(); G = {'__name__': 'gears', '__file__': ROBOTS + '/titan/gears.py'}; sys.path.insert(0, SRC); exec(compile(src, 'gears.py', 'exec'), G); C = G['clips']; out = glb[:-4] + '_gears.glb'

    def solve(n):
        hold = n.endswith('_hold'); p = parts[n[:-5] if hold else n]; m = len(C.solved(n)[1]['Q']) - 1; t = np.arange(m + 1.); at = lambda k, w=1, d=((0, 0, 0),): keyed([(0, *p.get(k, d)[-1][1:])] if hold else p.get(k, d), m, w)
        beat = np.sin(2 * np.pi * t * round(m / 9) / m); rev = at('rev', 1, ((0, 0),)); o = {'x_flap_' + z: 7 + 5 * np.abs(np.roll(beat, d)) + rev * (34 + 9 * np.abs(beat)) for z, d in (('L', 0), ('R', 2))}
        lid = np.zeros(m + 1)
        for f, v in () if hold else p.get('lid', ()): lid = np.maximum(lid, G['bump'](t, f, 52 * v))
        b = at('brow', 2); blink = sum(26 * np.exp(-((t - f) / 2.) ** 4) for f in (.35 * m, .80 * m)) if hold else 0
        o['x_hatch_L'], o['x_hatch_R'] = lid, np.interp(t - 1.5, t, lid) * .72; o['x_visor_L'], o['x_visor_R'] = np.clip(b[:, 0] + b[:, 1] + blink, -20, 30), np.clip(b[:, 0] * .85 - b[:, 1] + blink, -20, 30)
        o['x_brace_L'] = o['x_brace_R'] = 128 * at('spade', 1, ((0, 0),)); q = p.get('beacon', 0); o['x_beacon_01'] = 360. * (max(1, round(abs(q) * 120 / C.solved(n[:-5])[0].n)) if q and hold else q) * t / m
        for v in o.values() if hold else (): v[-1] = v[0]
        return m, o
    G['solve'] = solve; a = sys.argv; sys.argv = ['gears.py', SRC, ROBOTS + '/titan/export/titan.glb', glb, out]; G['main'](); sys.argv = a; os.replace(out, glb)


def echo(glb, ears):
    """robots/echo/earclips.py on the moves. ears: move -> dict(L=[(frame, turn, fork, hinge)], R=..., lid=[(frame, shut 0..40)]); without R both ears do the same. Upright (34, -8, -4), flat (45, 74, 14), sad (20, 46, 52), folded over: hinge above 90."""
    import numpy as np
    src = open(ROBOTS + '/echo/earclips.py').read().rstrip(); assert src.endswith('\nmain()'); e = ROBOTS + '/echo/export/echo'; out = glb[:-4] + '_ears.glb'; a, cwd = sys.argv, os.getcwd(); sys.path.insert(0, ROBOTS + '/echo'); sys.argv = ['earclips.py', SRC, e + '.glb', e + '.json', glb, out]
    E = {'__name__': 'earclips', '__file__': ROBOTS + '/echo/earclips.py'}; exec(compile(src[:-7], 'earclips.py', 'exec'), E); sys.argv = a

    def mood(n, c, m):
        hold = n.endswith('_hold'); p = ears[n[:-5] if hold else n]; f = np.arange(m + 1.); at = lambda k: keyed([(0, *k[-1][1:])] if hold else k, m, 3); L = at(p['L']); R = at(p.get('R', p['L']))
        if hold:                                               # they breathe, and one listens for a moment
            w = 2 * np.pi * f / m; L = L + np.stack([0 * w, 2 * np.sin(2 * w), 3 * np.sin(2 * w - .9)], 1); z = np.exp(-((f - .62 * m) / 11) ** 4)[:, None]; R = R + np.stack([0 * w, 2 * np.sin(2 * w - .4), 3 * np.sin(2 * w - 1.3)], 1) + z * np.array((-10, 8, 20)); lid = sum(40 * np.exp(-((f - q * m) / 2.) ** 4) for q in (.30, .78))
        else: lid = keyed(p.get('lid', ((0, 0),)), m)
        return np.stack([L, R], 1), np.clip(np.stack([lid, lid], 1), 0, 40)
    E['mood'] = mood; E['main'](); os.chdir(cwd); os.replace(out, glb)


def ronin(glb, blade, brim):
    """robots/ronin/layer.py on the moves: hat, forearm blade, skirt, scarf and the thumb (events 'pat'). blade: move -> [(frame, degrees)], 0 folded, 172 drawn. brim: move -> [(frame, degrees up)]. The hold keeps the last keys."""
    src = open(ROBOTS + '/ronin/layer.py').read(); e = ROBOTS + '/ronin/export/ronin'; out = glb[:-4] + '_hat.glb'; a, cwd = sys.argv, os.getcwd(); sys.argv = ['layer.py', SRC, e + '.glb', e + '.json', glb, out]
    W = {'__name__': 'ronin_layer', '__file__': ROBOTS + '/ronin/layer.py'}; exec(compile(src, 'layer.py', 'exec'), W); W['BLADE'].clear(); W['WISH'].clear()
    for n, k in blade.items(): W['BLADE'][n] = k; W['BLADE'][n + '_hold'] = [(0, k[-1][1])]
    for n, k in brim.items(): W['WISH'][n] = k; W['WISH'][n + '_hold'] = [(0, k[-1][1])]
    W['main'](); sys.argv = a; os.chdir(cwd); os.replace(out, glb)


def anubis(glb, ears, leaves):
    """robots/anubis/layer.py on the moves: ears, collar, loin panel, cape. ears: move -> [(frame, left, right)] degrees outwards; leaves: move -> [(frame, degrees)] how far the collar stands open. The hold keeps the last keys."""
    src = open(ROBOTS + '/anubis/layer.py').read(); e = ROBOTS + '/anubis/export/anubis'; out = glb[:-4] + '_ears.glb'; a, cwd = sys.argv, os.getcwd(); sys.argv = ['layer.py', SRC, e + '.glb', glb, out]
    W = {'__name__': 'anubis_layer', '__file__': ROBOTS + '/anubis/layer.py'}; exec(compile(src, 'layer.py', 'exec'), W); W['HEARD'].clear(); W['SPREAD'].clear()
    for n, k in ears.items(): W['HEARD'][n] = k; W['HEARD'].setdefault(n + '_hold', [(0, *k[-1][1:]), (120, *k[-1][1:])])
    for n, k in ears.items(): W['HEARD'][n] = k
    for n, k in leaves.items(): W['SPREAD'][n] = k; W['SPREAD'][n + '_hold'] = [(0, k[-1][1]), (120, k[-1][1])]
    sp = importlib.util.spec_from_file_location('sheet', ROBOTS + '/anubis/sheet.py'); was = sys.modules.get('sheet'); sys.modules['sheet'] = importlib.util.module_from_spec(sp); sp.loader.exec_module(sys.modules['sheet'])      # his own sheet.py, not the one next to this file
    W['main'](); sys.modules.pop('sheet'); sys.argv = a; os.chdir(cwd); os.replace(out, glb)
    if was: sys.modules['sheet'] = was


def frost(glb, lid):
    """robots/frost/gears.py on the moves: handwheel, ice ridge, and the eyelid by keys: move -> [(frame, degrees)], 0 open, 24 shut. The hold keeps the last key."""
    import numpy as np
    src = open(ROBOTS + '/frost/gears.py').read(); out = glb[:-4] + '_gears.glb'; a, cwd = sys.argv, os.getcwd(); sys.argv = ['gears.py', SRC, ROBOTS + '/frost/export/frost.glb', glb, out]
    W = {'__name__': 'frost_gears', '__file__': ROBOTS + '/frost/gears.py'}; exec(compile(src, 'gears.py', 'exec'), W); was = W['solve']

    def solve(n):
        m, o = was(n); k = lid[n] if n in lid else [(0, lid[n[:-5]][-1][1])]; x, y = zip(*k); o['x_shutter_01'] = np.interp(np.arange(m + 1), x, y); return m, o
    W['solve'] = solve; W['main'](); sys.argv = a; os.chdir(cwd); os.replace(out, glb)


def onyx(glb, lids):
    """robots/onyx/bellows.py on the moves. lids: move -> (period, [(frame, middle, swing)]) in degrees. Starts at the stance's value; the hold pumps on, and ends where it began."""
    import numpy as np
    src = open(ROBOTS + '/onyx/bellows.py').read(); out = glb[:-4] + '_lids.glb'; a, cwd = sys.argv, os.getcwd(); sys.argv = ['bellows.py', SRC, ROBOTS + '/onyx/export/onyx.glb', glb, out]
    W = {'__name__': 'onyx_bellows', '__file__': ROBOTS + '/onyx/bellows.py'}; exec(compile(src, 'bellows.py', 'exec'), W); was = W['solve']; r0 = 7 + 6 * math.sin(-.8)

    def solve(n):
        m, o = was(n); t = np.arange(m + 1.); hold = n.endswith('_hold'); per, k = lids[n[:-5] if hold else n]; f, mid, amp = zip(*k); f = np.array(f)
        if hold: y = mid[-1] + amp[-1] * np.sin(2 * np.pi * t / 40)
        else:
            y = np.interp(t, f, mid) + np.interp(t, f, amp) * np.sin(2 * np.pi * t / per); u = np.clip(t / 6, 0, 1); y = r0 + (y - r0) * u * u * (3 - 2 * u); u = np.clip((m - t) / 10, 0, 1); y = mid[-1] + (y - mid[-1]) * u * u * (3 - 2 * u)
        y = np.clip(y, 0, 26); o['x_vent_L'], o['x_vent_R'] = y, y * .85; return m, o
    W['solve'] = solve; W['main'](); sys.argv = a; os.chdir(cwd); os.replace(out, glb)
