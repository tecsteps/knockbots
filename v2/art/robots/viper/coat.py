"""VIPER's third coat, painted over the finished maps (after ../repaint.py viper). No Blender, same UVs and sizes.

    python3 coat.py            changes export/textures and the pictures in export/viper.glb; refuses to run twice (textures/coat.txt)
Then: engine/tools/sharp.py viper, engine/tools/sharp.py --check, engine/tools/firstfight.py, and the menu bodies (ui/tool/bodies.py viper, pick.mjs, faces.mjs, stills.mjs).

What it does, and why it is there:
  the green  one colour in three values, by the job of the plate: forearms, shins, shoulder caps and head light, trunk and tail dark, so that limbs part from body and wall
  the slide  she goes on one hip and both shins: there the coat is gone, long scratches run down to bright steel, fresh ones over old ones
  the guard  forearm shells and the backs of the hands meet boots: bare at the ridge, dents dark, the coat left only in the roots
  tail       the links that lie on the floor are ground bright from below, the last one is plain steel
  grease     black and brown where scales turn against each other, thin runs downwards out of the joints
  edges      the broad chalky halo of the second coat becomes a narrow bright line of metal
  belly      worn bone grey with a brown root to every scute, so that the rows can be counted
  hood       oiled olive cloth, stained at the ribs"""
import os
import sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE + '/../titan')
from atlas import Atlas, noise, step                                              # noqa: E402
from rust import swap                                                            # noqa: E402
LUM = np.array([.2126, .7152, .0722])
D = HERE + '/export'


def mix(a, b, t):
    a, b, t = np.asarray(a, 'f4'), np.asarray(b, 'f4'), np.asarray(t, 'f4')
    return a + (b - a) * (t[..., None] if 3 in (a.shape[-1:] + b.shape[-1:]) else t)


def coat(A, t):
    q = A[t]; p, n = q.pos, q.nrm; bc, orm, wm = q.bc.copy(), q.orm.copy(), q.wm.copy()
    part = lambda f, none=0.: np.array([f(P) for P in q.P] + [none])[q.part]
    name = lambda f: part(f, False).astype(bool) & q.ok
    keep = name(lambda P: 'wound' in P['mesh'] or 'cap_' in P['mesh'] or 'decal' in P['mesh'])
    bone = lambda *s: name(lambda P: P['bone'].startswith(s)) & ~keep
    green = step(bc[..., 1] - bc[..., 0], .008, .035) * step(bc[..., 1] - bc[..., 2], .0, .02) * (bc[..., 1] < 1.7 * (bc[..., 1] - bc[..., 0]) + .5) * (~keep)
    web = name(lambda P: P['rgb'][1] > .32 and P['rgb'][2] < .12 and P['rgb'][0] > .12); green = green * (~web)
    plate = name(lambda P: P['cov'] > .28 and P['rgb'][1] > P['rgb'][0] * 1.25 and P['texels'] > 700) & ~keep & ~web
    halo = plate * np.clip(1 - green, 0, 1)                                        # chalk of the second coat
    ivory = name(lambda P: P['rgb'][0] > .24 and P['rgb'][0] > P['rgb'][2] * 1.12 and P['metal'] < .35 and P['texels'] > 500) & ~keep & ~web
    mid, fine, big = noise(p, 42, 21, 3), noise(p, 170, 22, 2), noise(p, 11, 23, 2)
    lo, hi = np.stack([part(lambda P, k=k: P['lo'][k]) for k in range(3)], -1), np.stack([part(lambda P, k=k: P['hi'][k], 1.) for k in range(3)], -1)
    d = np.maximum(hi - lo, 1e-3); u = (p - lo) / d
    rear = bone('x_tail', 'head', 'jaw', 'x_hood', 'neck'); along = np.where(rear, 1 - u[..., 0], 1 - u[..., 1])      # 0 at the root of a scale, 1 at its tip
    wide = np.where(rear, 2, np.where(d[..., 0] > d[..., 2], 0, 2)); across = np.abs(np.take_along_axis(u, wide[..., None], -1)[..., 0] * 2 - 1)
    limb = bone('thigh', 'shin', 'kneecap', 'upperarm', 'forearm', 'pauldron', 'foot', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb', 'toe')
    lum = np.clip((bc @ LUM) / .10, .4, 1.8)

    cloth = step(bc[..., 1], .10, .16) * step(bc[..., 0], .055, .10) * step(bc[..., 1] - bc[..., 2] * 2.2, .02, .06) * step(bc[..., 1] / np.maximum(bc[..., 0], 1e-3), 1.05, 1.25) * q.ok * (~keep) * (~plate) * (~ivory)

    # ---- the green itself. One colour, three values, set by the job of the plate: what strikes and guards is light, trunk, tail and the inside of the limbs are dark. No pattern on the limbs:
    # diamonds with a line round them looked like a snake close up and like dazzle paint in a fight (judged, thrown out); only the back carries dark saddles, soft ones
    bottle, emerald, jade = np.array([.0075, .082, .052]), np.array([.017, .172, .092]), np.array([.075, .335, .165])
    sgn = np.where(np.abs(p[..., 2]) < 1e-4, 1, np.sign(p[..., 2])); outer = np.clip(.5 + .9 * n[..., 2] * sgn + .35 * n[..., 0], 0, 1)
    job = np.full(p.shape[:2], .40, 'f4')
    for names, v in ((('forearm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb'), .92), (('shin', 'kneecap', 'foot', 'toe'), .88), (('pauldron',), .85), (('head',), .80), (('upperarm', 'thigh'), .52), (('x_tail',), .30), (('spine', 'hips', 'neck'), .30)): job = np.where(bone(*names), v, job)
    v = np.clip(job * (.55 + .45 * outer) + .34 * (step(along + (mid - .5) * .3, .15, .95) - .5) + .10 * (big - .5), 0, 1)
    body = np.where((v < .5)[..., None], mix(bottle, emerald, np.clip(v * 2, 0, 1)), mix(emerald, jade, np.clip(v * 2 - 1, 0, 1))) * (lum ** .5)[..., None]
    back = step(-n[..., 0] + .4 * n[..., 1], .10, .60) * bone('spine', 'hips', 'neck', 'x_tail', 'head'); dark = back * step(np.sin(p[..., 1] * 46 + p[..., 0] * 40) + (mid - .5) * .7, -.25, .45) * .62
    c = mix(body, np.array([.0045, .030, .022]) * (.7 + .6 * lum[..., None]), dark)
    bc = mix(bc, c, plate * np.clip(green + halo, 0, 1)); orm[..., 1] = mix(orm[..., 1], .30 + .10 * mid - .08 * dark, plate); orm[..., 2] = mix(orm[..., 2], .92, plate)
    wm[..., 2] = np.maximum(wm[..., 2], halo * .9)

    # ---- where the coat is gone
    steel = np.array([.60, .585, .555])
    thin = np.exp(-(q.rim / .0021) ** 2) * step(mid, .30, .48)                      # edges: a line, not a halo
    side = np.where(np.abs(p[..., 2]) < 1e-4, 1, np.sign(p[..., 2])); out = step(n[..., 2] * side, .25, .85)
    long_ = noise(p * np.array([1.0, .055, 1.0], 'f4'), 260, 41, 2); fresh = noise(p * np.array([1.0, .04, 1.0], 'f4'), 520, 42, 1)      # scratches along the limb
    shin = bone('shin', 'kneecap') * np.clip(step(n[..., 0], .1, .75) + .7 * out, 0, 1); hip = bone('thigh', 'hips') * out * step(big, .38, .55)
    slide = np.clip(shin * step(long_ + (big - .5) * .55 + .16 * (along - .5), .56, .64) + hip * step(long_ + (big - .5) * .4, .66, .74), 0, 1) + (shin + .5 * hip) * step(fresh, .80, .87) * .7
    arm = bone('forearm') * (step(n[..., 0], .15, .8) + out * .75) + bone('hand', 'index', 'middle', 'ring', 'pinky', 'thumb') * step(n[..., 0] + n[..., 1] * .5, .1, .7)
    guard = np.clip(arm, 0, 1) * step(mid * .55 + big * .45 + .10 * (along - .5), .56, .62)
    floor = bone('x_tail') * step(-n[..., 1], .1, .7) * step(long_ * .4 + mid * .6, .48, .60); tip = bone('x_tail_08') * 1.0
    gone = np.clip(np.maximum.reduce([thin, np.clip(slide, 0, 1), guard, floor, tip]), 0, 1) * plate
    dent = np.clip(4 * gone * (1 - gone), 0, 1)
    metal = steel * (.62 + .50 * np.where(limb, long_, fine) + .12 * (fresh - .5))[..., None] * .86
    bc = mix(bc, metal, gone); bc = mix(bc, bc * .35, dent * .7)
    orm[..., 1] = mix(orm[..., 1], .24 + .22 * long_, gone); orm[..., 2] = mix(orm[..., 2], 1., gone); wm[..., 2] = wm[..., 2] * (1 - gone)

    # ---- belly
    bc = mix(bc, np.array([.40, .365, .275]) * (.62 + .60 * mid[..., None] - .22 * step(fine, .5, .7)[..., None]), ivory * .92); root = ivory * step(along + (mid - .5) * .35, .55, .06)
    bc = mix(bc, np.array([.075, .048, .026]), root * .85); bc = mix(bc, np.array([.16, .30, .13]), ivory * step(across, .72, .95) * .55); orm[..., 1] = mix(orm[..., 1], .34 + .25 * mid, ivory)

    # ---- grease in the gaps, and what runs out of them
    run = noise(p * np.array([1.0, .07, 1.0], 'f4'), 150, 44, 2)
    grime = np.clip(1.0 * np.exp(-(q.crease / .0045) ** 2) + .45 * np.exp(-q.crease / .012) * step(run, .42, .62) + .30 * np.exp(-q.crease / .035) * step(run, .60, .72), 0, .92) * (~keep) * (~web)
    bc = mix(bc, np.array([.016, .011, .007]), grime * np.where(plate | ivory, 1, .55)); orm[..., 1] = mix(orm[..., 1], .30 + .35 * mid, grime * .8)

    # ---- bearings, rods and bare frames: warm brass bushings against blue black steel, so the machine under the scales is seen
    bare = name(lambda P: P['metal'] > .6 and P['cov'] < .12 and P['texels'] < 60000) & ~keep & ~web & ~plate
    disc = name(lambda P: P['metal'] > .6 and P['cov'] < .12 and P['rgb'] @ LUM > .22 and (P['hi'] - P['lo']).max() < .09) & bare
    bc = mix(bc, np.array([.72, .43, .155]) * (.6 + .6 * mid[..., None]), disc * step(1 - np.exp(-(q.rim / .004) ** 2), .15, .6) * .8 * (~bone('head', 'jaw', 'index', 'middle', 'ring', 'pinky', 'thumb', 'toe', 'foot')))
    # ---- the hood is oiled cloth over ribs, not neon rubber: olive, stained at the ribs and at the root
    stain = np.clip(.55 * step(mid, .42, .66) + .8 * np.exp(-q.rim / .010) + .35 * step(big, .5, .7), 0, 1)
    bc = mix(bc, bc * np.array([.60, .52, .55]) * (1 - .62 * stain[..., None]), cloth); orm[..., 1] = mix(orm[..., 1], .52 + .25 * stain, cloth)
    A.save(t, bc=bc, orm=orm, wm=wm)
    print(t, 'plates %.2f' % plate.mean(), 'bare %.3f' % (gone.sum() / max(1, plate.sum())), 'dark %.2f' % ((dark * plate).sum() / max(1, plate.sum())), 'ivory %.3f' % ivory.mean(), 'brass %.3f' % disc.mean())


if __name__ == '__main__':
    mark = D + '/textures/coat.txt'
    if os.path.exists(mark): sys.exit('coat.py has already run on these pictures')
    A = Atlas('viper', D)
    for t in 'ab': coat(A, t)
    open(mark, 'w').write('coat.py\n'); swap(D + '/viper.glb', D + '/textures')
