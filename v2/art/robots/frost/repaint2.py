"""The third coat over the finished maps, without Blender: wear that has a cause. Same UVs, same sizes, normals untouched.

    python3 repaint2.py            changes export/textures and the pictures in export/frost.glb; refuses to run twice (textures/repaint2.txt)
    then: engine/tools/sharp.py frost, engine/tools/sharp.py --check, engine/tools/firstfight.py

quilts   off-white canvas, not grey: tide marks where meltwater dried, oil from the joint above, floor dirt at the bottom, dark in the seams
blue     bleached where light and gloves reach it, dark in the corners, meltwater runs down from under the ice: lime below, rust where it passed a bolt
steel    rust in the corners where water stands
knuckles rubbed bright where they strike
boots    dirt from the hall, thick at the sole, gone at the ankle
ice      clear and blue instead of green, white only at the root"""
import os
import sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE + '/..', HERE + '/../titan']
from atlas import Atlas, noise, step  # noqa: E402
from repaint import mix, part, LUM  # noqa: E402
from rust import swap  # noqa: E402
RUST, LIME, OIL, DIRT = (np.array(c) for c in ((.200, .075, .026), (.50, .58, .60), (.030, .026, .022), (.120, .100, .078)))


def coat(A, t):
    q = A[t]; p, n = q.pos, q.nrm; bc, orm, wm = q.bc.copy(), q.orm.copy(), q.wm.copy(); lum = bc @ LUM
    sound = part(q, lambda P: 'wound' not in P['mesh'] and 'cap_' not in P['mesh'] and 'decal' not in P['mesh']) & q.ok
    lo, hi = part(q, lambda P: P['lo'][1], 0.), part(q, lambda P: P['hi'][1], 1.); down = np.clip((hi - p[..., 1]) / np.maximum(hi - lo, .01), 0, 1)      # 0 at the top of the part
    big, mid, fine = noise(p, 9, 21, 3), noise(p, 42, 22, 3), noise(p, 230, 23, 2)
    is_ice = sound & (wm[..., 0] > .85) & (wm[..., 2] < .15) & (orm[..., 2] < .1) & (orm[..., 1] < .60)
    quilt = sound & part(q, lambda P: P['cov'] > .5 and P['rough'] > .76 and abs(P['rgb'][0] - P['rgb'][2]) < .04 and P['rgb'][1] > .15) & (wm[..., 2] > .3)
    blue = sound * step(bc[..., 2] - bc[..., 0], .03, .10) * (wm[..., 2] > .3) * (~is_ice) * (~quilt)
    steel = sound * step(orm[..., 2], .35, .6) * (wm[..., 2] < .3) * (~is_ice)
    corner = np.exp(-(q.crease / .010) ** 2); seam = np.exp(-(q.crease / .004) ** 2); wall = step(np.abs(n[..., 1]), .75, .35)
    # runs: narrow in the horizontal, long in the vertical, each with its own length
    flat = p.copy(); flat[..., 1] *= .05; col = noise(flat, 95, 31, 2); length = noise(flat, 60, 32); wob = noise(p, 14, 33, 2)
    run = step(col + (wob - .5) * .12, .60, .72) * step(length * 1.15 - down, 0, .28) * wall; rusty = step(noise(flat, 24, 34), .50, .62)
    # blue
    c = bc * (1 + .34 * (big - .5))[..., None]; c = mix(c, c @ LUM[:, None] * np.array([.86, 1.02, 1.12]) * 1.22, blue * step(1 - down + (big - .5) * .9, .55, 1.1) * .40)
    c = mix(c, c * np.array([.46, .43, .40]), corner * (.55 + .45 * mid)); c = mix(c, LIME * (.55 + .4 * mid)[..., None], run * (1 - rusty) * .30); c = mix(c, RUST * (.7 + .8 * fine)[..., None], run * rusty * .74)
    bc = mix(bc, c, blue); orm[..., 1] = mix(orm[..., 1], np.clip(orm[..., 1] + .20 * run + .16 * corner + .16 * (big - .5), .2, .95), blue)
    # quilts
    v = np.clip(lum / np.maximum(part(q, lambda P: P['rgb'] @ LUM, .3), .05), .25, 1.35)[..., None]; tide = noise(p, 13, 41, 3); line = np.exp(-((tide - .56) / .014) ** 2) + .7 * np.exp(-((tide - .63) / .010) ** 2); wet = step(tide, .55, .60)
    c = np.array([.430, .412, .365]) * v * (.88 + .24 * mid)[..., None]; c = mix(c, c * np.array([.86, .77, .62]), wet * .40); c = mix(c, np.array([.150, .105, .060]), np.clip(line, 0, 1) * .38)
    c = mix(c, OIL, step(.20 - down + (mid - .5) * .30, 0, .16) * .62); c = mix(c, OIL, run * (1 - rusty) * step(down, .75, .1) * .55); c = mix(c, RUST * 1.2, run * rusty * .55)
    c = mix(c, DIRT, step(down + (mid - .5) * .45, .72, 1.08) * .62); c = mix(c, c * .42, seam * .8); bc = mix(bc, c, quilt); orm[..., 1] = mix(orm[..., 1], .90 - .22 * step(.20 - down + (mid - .5) * .30, 0, .16), quilt)
    # steel: rust where water stands
    r = steel * step(corner * .8 + (mid - .5) * 1.5, .42, .95); bc = mix(bc, RUST * (.8 + .9 * fine)[..., None], r * .72); orm[..., 1] = mix(orm[..., 1], .82, r); orm[..., 2] = mix(orm[..., 2], .15, r)
    # knuckles: rubbed bright where they strike, dark between the fingers
    hand = part(q, lambda P: any(k in P['bone'] for k in ('hand', 'index', 'middle', 'ring', 'pinky', 'thumb')) and P['metal'] > .3, False) & sound; k = hand * np.exp(-(q.rim / .0045) ** 2) * step(mid, .25, .55)
    bc = mix(bc, np.array([.56, .55, .52]), k * .8); orm[..., 1] = mix(orm[..., 1], .28, k); bc = mix(bc, bc * .5, hand * corner * .6)
    # the hall on his boots and shins
    leg = part(q, lambda P: any(k in P['bone'] for k in ('foot', 'toe', 'shin', 'calf')), False) & sound & (~is_ice)
    d = leg * step(.40 - p[..., 1] + (mid - .5) * .30, .05, .36); bc = mix(bc, DIRT * (.75 + .5 * fine)[..., None], d * .46); orm[..., 1] = mix(orm[..., 1], .90, d * .7); orm[..., 2] = orm[..., 2] * (1 - .6 * d)
    # ice
    thick, root = wm[..., 1], step(orm[..., 1], .22, .50); c = mix(np.array([.215, .420, .560]), np.array([.010, .085, .200]), thick); c = mix(c, np.array([.40, .58, .70]), step(lum, .26, .46) * (1 - root) * .22); c = mix(c, np.array([.66, .76, .82]), root * .85)
    bc = mix(bc, c, is_ice); orm[..., 1] = mix(orm[..., 1], np.where(root > .3, orm[..., 1], .06 + .03 * mid), is_ice)
    print(t, 'share of the sheet: blue %.2f quilt %.2f steel %.2f ice %.2f boots %.2f' % tuple(float(np.mean(m)) for m in (blue, quilt, steel, is_ice, leg)))
    A.save(t, bc=np.clip(bc, 0, 1), orm=np.clip(orm, 0, 1), wm=wm)


if __name__ == '__main__':
    d = f'{HERE}/export'; mark = f'{d}/textures/repaint2.txt'
    if os.path.exists(mark): sys.exit('repaint2.py has already run on these pictures')
    A = Atlas('frost', d)
    for t in 'ab': coat(A, t)
    open(mark, 'w').write('repaint2.py\n'); swap(f'{d}/frost.glb', f'{d}/textures')
