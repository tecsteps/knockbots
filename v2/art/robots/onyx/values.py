"""Second pass over ONYX's baked maps: separates the values so that it reads from the fight camera. Same sizes, same UVs.

    python3 values.py EXPORT            changes EXPORT/textures (colour, ORM, ember picture) and the pictures in EXPORT/onyx.glb
Run it once after make.py, before cook.sh; it refuses to run twice on the same pictures (textures/values.txt).

It stays a black machine. Worn grey steel only on the head, the forearms, the shins and the feet, where it strikes; the trunk,
the upper arms and the thighs keep their blackened plates, the inner frame between them goes darker, every plate has a ground
edge. The embers burn wider in the chest tear, the shoulder grate and the mouth."""
import os
import sys
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from atlas import Atlas, lin, mix, noise, srgb, step

L = np.array([.30, .59, .11])
WORN = np.array([.262, .256, .250])
BLUED = np.array([.046, .048, .054])
GROUND = np.array([.52, .50, .475])


def kind(p):
    b, m, c, r = p['bone'], p['mesh'], (p['lo'] + p['hi']) / 2, p['rgb']
    if 'wound' in m or 'cap_' in m:
        return 'keep'
    if p['cov'] > .4 and r[0] > 1.25 * r[1]:
        return 'red'
    if p['cov'] > .4 and p['metal'] > .5 and p['texels'] > 1500:
        if m.endswith('head') or b == 'jaw':
            return 'face'
        if 'shin' in m or b in ('forearm_L', 'kneecap_L', 'foot_L', 'toe_L') or b == 'hand_L':
            return 'worn'
        return 'black'
    if p['cov'] < .05 and p['metal'] > .4 and p['rough'] > .52 and r.max() < .2:
        return 'frame'
    if p['cov'] < .05 and p['metal'] < .1 and p['rough'] > .5:
        return 'frame'
    return 'other'                                      # horns, claws, pins: bright already


def main(export):
    mark = f'{export}/textures/values.txt'
    if os.path.exists(mark):
        sys.exit('values.py has already run on these pictures')
    A = Atlas('onyx', export)
    for t in 'ab':
        q = A[t]
        K = np.array([kind(p) for p in q.P] + ['none'])[q.part]
        is_ = lambda *k: np.isin(K, k) * 1.
        p, ao = q.pos, q.orm[..., 0]
        bc, orm = q.bc.copy(), q.orm.copy()
        lum = bc @ L
        grain = np.clip(lum / np.maximum(np.array([x['rgb'] @ L for x in q.P] + [1])[q.part], 1e-3), .35, 2.2)
        broad, mid = noise(p, 8, 3, 2), noise(p, 34, 4, 3)
        run = noise(p * np.array([1, .22, 1]), 60, 5, 2)        # hand marks along the limb
        steel = step(q.orm[..., 2], .35, .7) * (1 - step(bc[..., 0] / np.maximum(bc[..., 1], 1e-3), 1.3, 1.7))
        dirt = step(ao, .06, .50) * step(q.crease, .000, .010)

        # --- worn steel: grey in the middle of the plate, the old black still in the corners and in islands
        rub = (.42 + .58 * step(.5 * broad + .28 * run + .22 * mid, .36, .58)) * dirt
        w = is_('face', 'worn') * steel * rub
        high = np.where(K == 'face', 1.60, .90 + .60 * step(p[..., 1], .5, .9))        # head and arms carry more grey than the feet, which stand in the light
        bc = mix(bc, WORN * (grain[..., None] ** .35) * (.82 + .36 * run[..., None]) * high[..., None], w * .86)
        orm[..., 1] = mix(orm[..., 1], np.clip(orm[..., 1] * .92 + .06, .36, .72), w)

        # --- black plates: a cold black, a little apart from the warm soot of the frame
        bc = mix(bc, BLUED * grain[..., None], is_('black') * steel * .55)
        bc = mix(bc, bc * .42, is_('frame'))
        orm[..., 1] = mix(orm[..., 1], np.maximum(orm[..., 1], .70), is_('frame'))
        bc = mix(bc, bc * np.array([1.25, 1.0, 1.0]), is_('red') * (1 - orm[..., 2]))

        # --- ground edges
        e = np.exp(-(q.rim / .0036) ** 2) * (.30 + .70 * step(broad * .5 + mid * .5, .38, .55)) * step(ao, .05, .30)
        e = e * is_('face', 'worn', 'black', 'red') * np.where(K == 'black', .80, np.where(K == 'red', .60, .95))
        bc = mix(bc, GROUND, e)
        orm[..., 2] = mix(orm[..., 2], .96, e)
        orm[..., 1] = mix(orm[..., 1], .27 + .10 * mid, e)

        # --- the steel round every fire is tempered: straw and red, darkening outwards. It carries the glow past the opening
        d = np.full(q.part.shape, 1., 'f4')
        d[q.ok] = cKDTree(A.lights).query(q.pos[q.ok], distance_upper_bound=.06)[0].clip(0, 1)
        hot = np.exp(-(np.maximum(d - .004, 0) / .026) ** 2) * (.55 + .45 * mid) * (1 - is_('keep')) * (d < .06)
        bc = mix(bc, np.array([.30, .050, .010]) + np.array([.32, .150, .025]) * np.exp(-(d / .010) ** 2)[..., None], hot * .90)
        orm[..., 1] = mix(orm[..., 1], np.full(d.shape, .50), hot * .6)
        A.save(t, bc=bc, orm=orm)
        print(t, {str(k): int((K == k).sum()) for k in np.unique(K)}, 'worn', round(float(w[q.ok].mean()), 3), 'edges', round(float(e[q.ok].mean()), 3))
    embers(f'{export}/textures/onyx_em.png')
    open(mark, 'w').write('values.py\n')
    swap(f'{export}/onyx.glb', f'{export}/textures')


def embers(path):
    """The fire reaches further out: the cool part of every picture is lifted, the hot part keeps its value."""
    im = Image.open(path).convert('RGB')
    a = lin(np.asarray(im, 'f4') / 255)
    h, w = a.shape[:2]
    heat = a[..., 0]
    for k, box in ((.55, (slice(0, h), slice(0, w // 2))), (.38, (slice(0, h // 2), slice(w // 2, w))), (.62, (slice(int(h * .82), h), slice(w // 2, w)))):      # shoulder grate, tear and mouth, eyes
        r = heat[box]
        m = max(float(r.max()), 1e-3)
        u = np.clip(r / m, 0, 1)
        v = u ** k                                    # wider, not brighter than its own middle
        c = np.stack([v * m, np.maximum(a[box][..., 1], (v ** 1.75) * m * .30), a[box][..., 2]], -1)
        a[box] = np.where(r[..., None] > .002, c, a[box])
    Image.fromarray((np.clip(srgb(a), 0, 1) * 255 + .5).astype('u1')).save(path)


def swap(glb, tex):
    """Replace the pictures of a GLB by name (from TITAN's rust.py)."""
    import json
    import struct
    raw = open(glb, 'rb').read()
    n = struct.unpack('<I', raw[12:16])[0]
    j, blob = json.loads(raw[20:20 + n]), raw[28 + n:]
    bv = [blob[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in j['bufferViews']]
    for im in j['images']:
        p = os.path.join(tex, im['name'].split('.')[0] + '.png')
        if os.path.exists(p):
            bv[im['bufferView']], im['mimeType'] = open(p, 'rb').read(), 'image/png'
    out = bytearray()
    for v, b in zip(j['bufferViews'], bv):
        v['byteOffset'], v['byteLength'] = len(out), len(b)
        out += b + b'\0' * (-len(b) % 4)
    j['buffers'][0]['byteLength'] = len(out)
    js = json.dumps(j, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    open(glb, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(out)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(out), 0x004E4942) + out)


if __name__ == '__main__':
    main(sys.argv[1])
