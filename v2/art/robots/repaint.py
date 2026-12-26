"""Second pass over the finished maps of four robots, without Blender: values and marks that read from the fight camera. Same UVs, same sizes, normals untouched.

    python3 repaint.py halo|frost|ronin|viper          changes <robot>/export/textures and the pictures in <robot>/export/<robot>.glb; refuses to run twice (textures/repaint.txt)
    python3 repaint.py cook ROBOT WORK 30,24,20        cooks the textures into engine/assets/fighters (and export/runtime where it exists). The mesh in the .kbm stays byte for byte, only the names of
                                                       its textures change. A file that came out larger than the one it replaces is taken from the next quality; if one is still larger nothing is written
    python3 repaint.py menu ROBOT                      puts the new maps into the body the menus show (ui/app/assets/<robot>.glb)

halo   porcelain: calm gloss with a few hand marks, warm and cool white, dark gaps at the seams. Its damage is drawn by mesh.wgsl from the cracks and shards in the wear map
frost  ice: deep blue where it is thick, white only at the root, smooth. Marked for the shader in the wear map: order 1 without paint, green = how thick
ronin  the mask from near black to gunmetal with bright brows, nose and cheek edges
viper  bottle green on back and limbs, light jade on the inner sides, a dark band on every scale, bare steel at scale tips, shin edges and knuckles
Reads parts, edges and creases with titan/atlas.py."""
import os
import re
import shutil
import subprocess
import sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.normpath(HERE + '/../..')
sys.path.insert(0, HERE + '/titan')
from atlas import Atlas, noise, step  # noqa: E402
from rust import swap  # noqa: E402
LUM = np.array([.2126, .7152, .0722])


def mix(a, b, t):
    a, b, t = np.asarray(a), np.asarray(b), np.asarray(t)
    return a + (b - a) * (t[..., None] if 3 in (a.shape[-1:] + b.shape[-1:]) else t)


part = lambda q, f, none=False: np.array([f(p) for p in q.P] + [none])[q.part]


def halo(A, t):
    q = A[t]; p = q.pos; bc, orm, wm = q.bc.copy(), q.orm.copy(), q.wm.copy()
    broad, mid = noise(p, 7, 3, 2), noise(p, 34, 5, 3)
    white = wm[..., 2] * step(bc[..., 1], .35, .5)
    tint = mix(np.array([1.03, .985, .93]), np.array([.93, .985, 1.05]), step(broad, .38, .62))
    bc = mix(bc, bc * tint, white)
    gap = np.maximum(.75 * np.exp(-(q.crease / .0035) ** 2), .55 * np.exp(-(q.rim / .0016) ** 2)) + .22 * np.exp(-q.crease / .014)
    bc = mix(bc, bc * np.array([.34, .31, .30]), np.clip(gap, 0, 1) * white)
    hand = step(mid * .55 + broad * .45, .56, .66)                              # wiped with a cloth: a few duller fields, their edge is what one sees
    gloss = .075 + .05 * mid + .17 * hand
    orm[..., 1] = mix(orm[..., 1], np.maximum(gloss, .42 * np.clip(gap, 0, 1)), white)
    A.save(t, bc=bc, orm=orm)


def frost(A, t):
    q = A[t]; p = q.pos; bc, orm, wm = q.bc.copy(), q.orm.copy(), q.wm.copy()
    r = lambda P: 'wound' not in P['mesh'] and 'decal' not in P['mesh'] and 'cap_' not in P['mesh'] and P['cov'] < .1 and P['metal'] < .06 and P['rgb'][1] > P['rgb'][0] * 1.06 and P['rgb'] @ LUM > .13
    clear = lambda P: r(P) and P['rough'] < .60                                  # crystals
    lump = lambda P: r(P) and .60 <= P['rough'] and P['rgb'] @ LUM > .30 and P['tris'] > 60 and 'quilt' not in P['mesh']
    ice = part(q, lambda P: clear(P)) & q.ok
    for P in q.P:
        if r(P) and P['texels'] > 1500: print(t, P['mesh'], P['bone'], P['tris'], P['texels'], P['lo'].round(2), P['hi'].round(2), 'rough %.2f' % P['rough'], P['rgb'].round(2), 'ICE' if clear(P) else 'lump' if lump(P) else '')
    lo, hi = part(q, lambda P: P['lo'][1], 0.), part(q, lambda P: P['hi'][1], 1.)
    up = np.clip((p[..., 1] - lo) / np.maximum(hi - lo, .01), 0, 1)
    mid, fine = noise(p, 45, 2, 3), noise(p, 260, 3, 2)
    foot = ice * step((1 - up) + (mid - .5) * .45 + (fine - .5) * .18, .74, .98)
    thick = np.clip(step(q.rim, .0015, .017) * (.55 + .45 * (1 - up)) + (mid - .5) * .35, 0, 1)
    vein = step(bc @ LUM, .30, .50) * (1 - foot)                                 # the breaks and bubbles inside stay, thinner
    deep = mix(np.array([.20, .40, .47]), np.array([.020, .105, .165]), thick)
    c = mix(deep, np.array([.42, .60, .66]), vein * .45)
    c = mix(c, np.array([.60, .70, .74]), foot * .9)
    bc = mix(bc, c, ice)
    orm[..., 1] = mix(orm[..., 1], .065 + .05 * mid + .47 * foot, ice)
    orm[..., 2] = orm[..., 2] * (1 - ice)
    wm[..., 0], wm[..., 1], wm[..., 2] = mix(wm[..., 0], 1., ice), mix(wm[..., 1], thick * (1 - foot), ice), wm[..., 2] * (1 - ice)
    A.save(t, bc=bc, orm=orm, wm=wm)


def ronin(A, t):
    if t != 'a': return
    q = A[t]; p = q.pos; bc, orm = q.bc.copy(), q.orm.copy()
    mask = part(q, lambda P: P['mesh'] == 'ronin_head' and P['bone'] == 'head' and P['cov'] < .1 and P['metal'] > .55 and P['lo'][0] > -.10 and P['rgb'][0] < .3 and P['rgb'][0] < 3 * P['rgb'][1]) & q.ok      # not the red lacquer of the cheeks
    mid = noise(p, 60, 4, 3)
    grain = np.clip((bc @ LUM) / .10, .55, 1.6)[..., None] ** .5
    edge = np.exp(-(q.rim / .0045) ** 2)
    gun = mix(np.array([.300, .305, .320]), np.array([.62, .61, .58]), edge * (.55 + .45 * mid)) * grain
    shut = np.exp(-(q.crease / .003) ** 2)
    bc = mix(bc, mix(gun, gun * .30, shut), mask * .92)
    orm[..., 2] = mix(orm[..., 2], .80, mask * (1 - .5 * shut))
    orm[..., 1] = mix(orm[..., 1], .27 + .16 * mid + .2 * shut, mask)
    A.save(t, bc=bc, orm=orm)


def viper(A, t):
    q = A[t]; p, n = q.pos, q.nrm; bc, orm, wm = q.bc.copy(), q.orm.copy(), q.wm.copy()
    name = lambda f: part(q, f) & q.ok
    limb = ('thigh', 'shin', 'foot', 'toe', 'kneecap', 'upperarm', 'forearm', 'hand', 'pauldron', 'index', 'middle', 'ring', 'pinky', 'thumb')
    keep = name(lambda P: 'wound' in P['mesh'] or 'cap_' in P['mesh'] or 'decal' in P['mesh'])
    scale = (~keep) * wm[..., 2] * step(bc[..., 1] - bc[..., 0], .02, .07)          # green coat
    light = (~keep) * wm[..., 2] * step(bc[..., 0], .22, .34) * step(orm[..., 2], .3, .1)      # belly
    arm = name(lambda P: P['bone'].startswith(limb)); hands = name(lambda P: P['bone'].startswith(limb[6:8] + limb[9:]))
    side = np.where(p[..., 2] == 0, 1, np.sign(p[..., 2])); inner = step(-n[..., 2] * side, .15, .75) * arm
    back = step(-n[..., 0] + .35 * n[..., 1], .05, .70)
    mid, fine = noise(p, 40, 6, 3), noise(p, 150, 7, 2)
    # along its longest side every plate goes from a dark root to a light tip; roots lie under the next plate
    lo, hi = np.stack([part(q, lambda P, k=k: P['lo'][k], 0.) for k in range(3)], -1), np.stack([part(q, lambda P, k=k: P['hi'][k], 1.) for k in range(3)], -1)
    d = np.maximum(hi - lo, 1e-3); down = 1 - (p[..., 1] - lo[..., 1]) / d[..., 1]; rear = 1 - (p[..., 0] - lo[..., 0]) / d[..., 0]
    along = np.where(name(lambda P: P['bone'].startswith(('x_tail', 'head', 'jaw', 'x_hood', 'neck'))), rear, down)
    lum = np.clip((bc @ LUM) / .15, .35, 1.7)
    bottle, emerald, jade = np.array([.0045, .052, .034]), np.array([.014, .165, .092]), np.array([.105, .330, .185])
    v = np.clip(.18 + .62 * step(along + (mid - .5) * .25, .25, .95) - .55 * back, 0, 1)
    c = mix(mix(bottle, emerald, v), jade, inner * .85) * lum[..., None] ** .45
    bc = mix(bc, c, scale)
    bc = mix(bc, np.array([.50, .47, .355]) * (.82 + .30 * mid[..., None]) * np.where(q.crease < .004, .6, 1.)[..., None], light * .9)
    steel = np.array([.56, .55, .52])
    tip = np.exp(-(q.rim / np.where(hands, .0036, .0048)) ** 2) * step(along + (fine - .5) * .5, .42, .72) * (.45 + .55 * step(mid, .38, .55))
    knuckle = hands * step(along, .72, .92) * .8
    shin = name(lambda P: P['bone'].startswith(('shin', 'kneecap'))) * np.exp(-(q.rim / .0065) ** 2) * step(n[..., 0], .0, .5) * step(mid, .36, .5)
    m = np.clip(np.maximum(np.maximum(tip, knuckle), shin), 0, 1) * np.maximum(scale, wm[..., 2] * arm * (~keep)) * step(q.orm[..., 0], .05, .3)
    bc = mix(bc, steel * (.75 + .4 * fine[..., None]), m)
    orm[..., 2] = mix(orm[..., 2], .95, m); orm[..., 1] = mix(orm[..., 1], .30 + .12 * mid, m); wm[..., 2] = wm[..., 2] * (1 - m)
    claw = name(lambda P: P['cov'] < .05 and P['metal'] > .8 and P['rgb'][0] > .42)
    bc = mix(bc, steel * 1.12, claw * .7); orm[..., 1] = mix(orm[..., 1], .24, claw * .6)
    A.save(t, bc=bc, orm=orm, wm=wm)


def paint(name):
    d = f'{HERE}/{name}/export'; mark = f'{d}/textures/repaint.txt'
    if os.path.exists(mark): sys.exit('repaint.py has already run on these pictures')
    A = Atlas(name, d)
    for t in 'ab': globals()[name](A, t)
    open(mark, 'w').write('repaint.py\n'); swap(f'{d}/{name}.glb', f'{d}/textures')


def cook(name, work, quality):
    d, to = f'{HERE}/{name}/export', f'{V2}/engine/assets/fighters'; os.makedirs(work, exist_ok=True); slim = f'{HERE}/{name}/slim.py'
    if os.path.exists(slim): subprocess.run([sys.executable, slim, f'{d}/{name}.glb', f'{work}/{name}.glb'], check=True, stdout=subprocess.DEVNULL)
    else: shutil.copy(f'{d}/{name}.glb', f'{work}/{name}.glb'); shutil.copytree(f'{d}/textures', f'{work}/textures', dirs_exist_ok=True)
    pick = lambda b: [x.decode() for x in re.findall(rb'%s_[a-z]_[0-9a-f]{12}\.ktx2' % name.encode(), b[:8192])]
    old = open(f'{to}/{name}.kbm', 'rb').read(); was, new = pick(old), {}; size = os.path.getsize
    for q in quality.split(','):
        if len(new) == len(was): break
        o = f'{work}/q{q}'; shutil.rmtree(o, ignore_errors=True); os.makedirs(o)
        subprocess.run([f'{V2}/engine/build/kbcook', 'model', f'{work}/{name}.glb', f'{o}/{name}.kbm', '--quality', q, '--mode', 'xuastc6', '--tex', '2048', '--force'], check=True, stdout=subprocess.DEVNULL)
        now = pick(open(f'{o}/{name}.kbm', 'rb').read()); assert [a.split('_')[1] for a in was] == [b.split('_')[1] for b in now], (was, now)
        for i, (a, b) in enumerate(zip(was, now)):
            if a.split('_')[1] in 'ne': shutil.copy(f'{to}/{a}', f'{o}/{b}')      # not repainted: the old file, under the name the new ORM gives it
            if i not in new and size(f'{o}/{b}') <= size(f'{to}/{a}'): new[i] = b, f'{o}/{b}'; print(q, a, size(f'{to}/{a}'), '->', b, size(f'{o}/{b}'), flush=True)
    if len(new) < len(was): sys.exit(f'{[was[i] for i in range(len(was)) if i not in new]} are still larger, nothing written')
    out = old
    for i, (b, _) in new.items(): out = out.replace(was[i].encode(), b.encode())
    places = [to] + [f'{d}/runtime'] * os.path.isdir(f'{d}/runtime') + [f'{HERE}/{name}/runtime'] * os.path.exists(f'{HERE}/{name}/runtime/{name}.kbm')
    for r in places:
        for a in was:
            if a not in [b for b, _ in new.values()] and os.path.exists(f'{r}/{a}'): os.remove(f'{r}/{a}')
        for b, f in new.values(): shutil.copy(f, r)
        open(f'{r}/{name}.kbm', 'wb').write(out)
    print('total', sum(size(f'{to}/{a}') for a, _ in new.values()), places)


def menu(name):
    import tempfile
    argv, sys.argv = sys.argv, ['bodies.py']; src = open(f'{V2}/ui/tool/bodies.py').read().split('\nfor name in sys.argv')[0]; g = {'__file__': f'{V2}/ui/tool/bodies.py'}; exec(compile(src, 'bodies.py', 'exec'), g); sys.argv = argv
    glb = f'{V2}/ui/app/assets/{name}.glb'; before = os.path.getsize(glb)
    import json, struct
    raw = open(glb, 'rb').read(); n = struct.unpack('<I', raw[12:16])[0]; j, blob = json.loads(raw[20:20 + n]), raw[28 + n:]
    at = [v.get('extensions', {}).get('EXT_meshopt_compression', v) for v in j['bufferViews']]      # packed views: the data the file holds is described in the extension
    assert all(v.get('buffer', 0) == 0 for v in at); bv = [blob[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in at]
    with tempfile.TemporaryDirectory() as tmp:
        for k in 'ab':
            for m, b in g['maps'](name, k, f'{HERE}/{name}/export').items():
                kind = m.split('_')[-1]
                if kind == 'nm': continue
                im = [x for x in j['images'] if x.get('name') == m]; assert len(im) == 1, (m, [x.get('name') for x in j['images']]); i = im[0]['bufferView']
                open(f'{tmp}/x.png', 'wb').write(b); q = {'bc': 88, 'orm': 78}[kind]
                while True:
                    subprocess.run(['cwebp', '-quiet', '-m', '6', '-q', str(q), '-alpha_q', '80', '-exact', '-sharp_yuv', f'{tmp}/x.png', '-o', f'{tmp}/x.webp'], check=True); w = open(f'{tmp}/x.webp', 'rb').read()
                    if len(w) <= len(bv[i]) or q < 60: break
                    q -= 2
                print(m, len(bv[i]), '->', len(w), 'q', q); bv[i] = w
    out = b''
    for v, b in zip(at, bv):
        v['byteOffset'], v['byteLength'] = len(out), len(b); out += b + b'\0' * (-len(b) % 4)
    j['buffers'][0]['byteLength'] = len(out); js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    open(glb, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(out)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(out), 0x004E4942) + out); print('menu body', before, '->', os.path.getsize(glb))


if __name__ == '__main__':
    a = sys.argv[1:]
    paint(a[0]) if a[0] in ('halo', 'frost', 'ronin', 'viper') else {'cook': cook, 'menu': menu}[a[0]](*a[1:])
