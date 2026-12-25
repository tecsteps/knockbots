"""Second pass over TITAN's painted maps: separates the values so that he reads from the fight camera. Same sizes, same UVs.

    python3 values.py EXPORT            changes EXPORT/textures/titan_[ab]_{bc,orm,wm}.png and the pictures in EXPORT/titan.glb
Run it once after make.py or rust.py, before cook.sh; it refuses to run twice on the same pictures (textures/values.txt).

Light to dark: chalky olive on head and hull, bare steel where he strikes or grinds (knuckles, knee discs, sole edges, rods),
olive on the limbs, brown scale on the plates with orange at some of their edges, black grease on joints and inner frame.
The engine multiplies everything without paint by .56 (his finish in own.h), so bare steel is brighter here than it looks there."""
import os
import sys
import numpy as np
from atlas import Atlas, fill, mix, noise, srgb, step
from rust import swap

FINGER = ('index', 'middle', 'ring', 'pinky', 'thumb')
KNEE = {'thigh_L': (.10, .55)}
STEEL = np.array([.52, .475, .42])
HOT = np.array([.300, .088, .020])
GREASE = np.array([.0125, .0105, .0095])


def kind(p):
    b, m, c, s = p['bone'], p['mesh'], (p['lo'] + p['hi']) / 2, p['hi'] - p['lo']
    r, g, bl = p['rgb']
    if 'wound' in m or 'cap_' in m or 'decal' in m or p['rough'] < .7:
        return 'keep'
    if bl > g * .75 and g > r * .9 and p['cov'] > .1:
        return 'teal'
    if p['cov'] > .3 and r > 2.3 * g:
        return 'red'
    if b.startswith(FINGER):
        return 'knuckle' if p['tris'] == 70 else 'finger'
    if b == 'hand_L':
        return 'knuckle' if s[1] < .07 and c[1] < .87 and p['tris'] > 120 else 'paint' if p['cov'] > .1 else 'finger'
    if b.startswith('act_') and b.endswith('_b'):
        return 'rod'
    if 'leg' in m and .42 < c[1] < .50 and (p['tris'] == 264 or b == 'kneecap_L' and p['metal'] > .1):
        return 'disc'
    if b in ('foot_L', 'toe_L') and p['hi'][1] < .055:
        return 'sole'
    if p['cov'] > .02:
        return 'paint'
    if b in ('foot_L', 'toe_L'):
        return 'boot'
    if b.startswith(('x_exhaust', 'x_flap', 'x_beacon', 'x_hatch', 'x_visor')) or b == 'jaw':
        return 'plate'
    if m.endswith(('core', 'pauldron_L', 'pauldron_R')) and b in ('spine_03', 'pauldron_L', 'pauldron_R', 'head') and s.max() > .2 and p['tris'] < 160:
        return 'plate'
    return 'keep' if p['metal'] > .2 and p['texels'] > 20000 else 'joint'      # the chain wheel at the hip is worn bright by its chain


def main(export):
    mark = f'{export}/textures/values.txt'
    if os.path.exists(mark):
        sys.exit('values.py has already run on these pictures')
    A = Atlas('titan', export)
    for t in 'ab':
        q = A[t]
        K = np.array([kind(p) for p in q.P] + ['none'])[q.part]
        is_ = lambda *k: np.isin(K, k)
        big = np.array([p['mesh'] in ('titan_core', 'titan_head') for p in q.P] + [0], bool)[q.part]
        head = np.array([p['mesh'] == 'titan_head' for p in q.P] + [0], bool)[q.part]
        p, ao = q.pos, q.orm[..., 0]
        bc, orm, wm = q.bc.copy(), q.orm.copy(), q.wm.copy()
        cov, lum = wm[..., 2], bc @ np.array([.30, .59, .11])
        broad, mid = noise(p, 9, 1, 2), noise(p, 38, 2, 3)
        grain = np.clip(lum / np.maximum(np.array([p_['rgb'] @ np.array([.30, .59, .11]) for p_ in q.P] + [1])[q.part], 1e-3), .45, 1.7)

        # --- what is left of the coat: larger islands on head and hull, never at a rim, with the red primer round them
        paint = is_('paint') & (bc[..., 2] < bc[..., 1] * 1.05)
        away = step(q.rim, .004, .022)
        f = .55 * broad + .45 * mid + .10 * away - .10
        grow = np.where(head, .055, np.where(big, .015, 0.)) + .02 * step(p[..., 1], 1.2, 1.5)
        isle = np.where(paint & big, step(f - (.545 - grow), 0, .012), 0) * (1 - cov) * step(q.rim, .002, .005)
        prime = np.where(paint & big, step(f - (.532 - grow), 0, .012), 0) * (1 - cov) * (1 - isle)
        bc = mix(bc, np.array([.105, .030, .018]) * grain[..., None] ** .5, prime * .8)
        chalk = np.array([.083, .096, .034]) * (.80 + .35 * mid[..., None]) * grain[..., None] ** .35
        bc = mix(bc, chalk, isle)
        cov = np.maximum(cov, isle)
        wm[..., 2] = cov
        wm[..., 0] = np.maximum(wm[..., 0], isle * (.06 + .50 * np.exp(-q.rim / .010) * (mid > .5)))
        green = cov * paint * step(bc[..., 1] / np.maximum(bc[..., 0], 1e-3), .85, 1.05)
        gain = np.where(big, 1.90, np.where(is_('paint') & (p[..., 1] > 1.2), 1.60, 1.30)) + .22 * step(q.nrm[..., 1], .2, .9)
        faded = bc * gain[..., None]
        faded = mix(faded, (faded @ np.array([.30, .59, .11]))[..., None] * np.array([.98, 1.06, .62]), np.full(cov.shape, .22))
        bc = mix(bc, faded, green)
        orm[..., 1] = mix(orm[..., 1], np.full(cov.shape, .85), green * .6)
        bc = mix(bc, bc * 1.18, cov * is_('red', 'teal') * .8)

        # --- rust: the open plate calm and brown, orange where the wet stays at an edge, black in the joints
        rust = 1 - cov
        plate = is_('paint', 'plate', 'boot', 'red', 'teal') * rust * (1 - step(orm[..., 2], .1, .4))
        bc = mix(bc, bc * np.where(is_('boot'), 1.05, 1.45)[..., None], plate)
        wet = np.exp(-q.rim / .0085) * step(broad + .35 * (mid - .5), .40, .58) + .55 * np.exp(-q.crease / .006) * step(mid, .45, .62)
        bc = mix(bc, HOT * (.55 + .55 * mid[..., None]) * grain[..., None] ** .4, np.clip(wet, 0, 1) * plate * .72)
        joint = is_('joint') * 1.
        dark = mix(bc * .42, GREASE * grain[..., None], np.full(cov.shape, .50))
        bc = mix(bc, dark, joint)
        orm[..., 1] = mix(orm[..., 1], np.full(cov.shape, .72), joint * .6)      # old grease shines a little
        fing = is_('finger') * 1.
        bc = mix(bc, bc * .85, fing)

        # --- bare steel: only where he strikes, grinds or slides
        def bare(m, base=1.):
            nonlocal bc
            m = np.clip(m, 0, 1) * step(ao, .02, .22)
            bc = mix(bc, STEEL * base * (.66 + .50 * mid[..., None]) * grain[..., None] ** .25, m)
            orm[..., 2] = mix(orm[..., 2], .93, m)
            orm[..., 1] = mix(orm[..., 1], .36 + .22 * mid, m)
            wm[..., 2] = wm[..., 2] * (1 - m)
        edge = lambda w, lo=.40, hi=.56: np.exp(-(q.rim / w) ** 2) * (.25 + .75 * step(broad * .6 + mid * .4, lo, hi))
        worn = step(.5 * broad + .5 * mid, .40, .54)
        bare(is_('knuckle') * (.35 + .65 * worn))
        bare(fing * edge(.0075) * .95)
        bare(is_('disc') * (.50 + .50 * worn), .95)
        bare(is_('rod') * (.70 + .30 * worn), 1.05)
        bare(is_('sole') * np.maximum(edge(.007, .30, .45), .30 * worn), .85)
        bare(is_('boot') * edge(.005) * .75, .85)
        bare(is_('paint') * np.isin(np.array([p_['bone'] for p_ in q.P] + [''])[q.part], ('foot_L', 'toe_L')) * edge(.0055, .36, .50) * .85, .85)
        A.save(t, bc=bc, orm=orm, wm=wm)
        n = {k: int((K == k).sum()) for k in np.unique(K)}
        print(t, n, 'green', round(float(green[q.ok].mean()), 3), 'metal', round(float((orm[..., 2] > .5)[q.ok].mean()), 3))
    open(mark, 'w').write('values.py\n')
    swap(f'{export}/titan.glb', f'{export}/textures')


if __name__ == '__main__':
    main(sys.argv[1])
