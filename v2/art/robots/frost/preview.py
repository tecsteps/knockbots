"""Quick source previews: preview.py OUT quality pose view[,view] [size] [samples] [loss=a,b]
views: front34 side back34 front back far34 game, or shots head fist torso hip boot shoulder back_close"""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import *
import pose as PO
from kit import render as R
import glow

SHOT = {   # bone, camera offset, target offset, lens
    'head': ('head', (1.05, -.62, .22), (.02, 0, .13), 85), 'headfront': ('head', (1.2, -.05, .16), (.0, 0, .12), 85),
    'fistR': ('hand_R', (.62, -.72, .22), (.02, 0, .04), 70), 'fistL': ('hand_L', (.75, -.60, .10), (.02, .0, .04), 70), 'fistback': ('hand_R', (-.35, -.95, .15), (.0, 0, .0), 70),
    'torso': ('spine_03', (1.35, -1.05, .10), (.04, 0, .06), 60), 'hip': ('hips', (1.15, -1.10, .05), (0, 0, .02), 60),
    'boot': ('foot_L', (.95, -.80, .35), (.04, 0, .06), 60), 'knee': ('shin_R', (.6, -1.1, .15), (0, 0, 0), 60),
    'under': ('upperarm_R', (.75, -.55, -.95), (.0, .0, -.03), 60), 'underL': ('upperarm_L', (.75, .35, -.95), (.0, .0, -.03), 60), 'crest': ('head', (.35, -1.5, .25), (-.02, 0, .25), 85), 'fore': ('forearm_R', (.10, -1.1, .2), (0, 0, -.05), 60), 'waist': ('spine_01', (1.7, -.35, .0), (0, 0, .06), 55),
    'shoulder': ('upperarm_R', (.50, -1.15, .30), (0, 0, 0), 60), 'backclose': ('spine_03', (-1.5, -.9, .35), (-.05, 0, .20), 60)}


def shoot(arm, H, out, stem, views, size, samples):
    for v in views:
        if v in SHOT:
            b, c, t, lens = SHOT[v]
            p = arm.pose.bones[b].matrix.translation
            R.cycles(samples, (size, int(size * .8)))
            R.camera(p + Vector(c), p + Vector(t), lens)
        else:
            R.cycles(samples, (int(size * .8), size))
            R.orbit(R.VIEWS[v], H)
        R.shot(f'{out}/{stem}_{v}.png')


if __name__ == '__main__':
    a = args()
    out, q, poses, views = a[0], a[1], a[2].split(','), a[3].split(',')
    size, samples = int(a[4]) if len(a) > 4 else 800, int(a[5]) if len(a) > 5 else 48
    loss = a[6].split('=')[1].split(',') if len(a) > 6 else []
    reset()
    MT.palette('frost', **PALETTE)
    t = time.time()
    S = skeleton()
    with quality(q):
        r = build(S)
    st = r.stats()
    print('TRIS', q, sum(v for k, v in st.items() if not k.startswith(('wound', 'cap', 'decal_flip'))), {k: v for k, v in st.items() if not k.endswith('_R')}, 'height', round(S.height, 3), round(time.time() - t, 1), 's', flush=True)
    tab = {}
    for g, m, b, mod in r.items:
        if not mod.startswith(('wound', 'cap')) and not mod.endswith('_R') or mod == 'arm_R':
            k = (mod, b if isinstance(b, str) else 'flex', m)
            tab[k] = tab.get(k, 0) + g.tris
    print('TOP', sorted(((v, *k) for k, v in tab.items()), reverse=True)[:44], flush=True)
    bad = {m for _, m, _, _ in r.items} - set(PALETTE)
    if bad:
        sys.exit(f'unknown materials {bad}')
    arm, objs = r.build()
    glow.preview(objs.values())
    print('OBJ', round(time.time() - t, 1), 's', flush=True)
    H = S.height + .08
    R.studio(H)
    for p in poses:
        PO.POSES[p](arm)
        if loss:
            show_loss(objs, *loss)
        shoot(arm, H, out, p, views, size, samples)
