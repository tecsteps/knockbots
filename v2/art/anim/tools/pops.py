"""Finds single-frame rotation spikes that contact sheets cannot show.
   python3 tools/pops.py [clip ...]"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import solver as S

BONES = [b + '_' + s for b in ('upperarm', 'forearm', 'hand', 'thigh', 'shin', 'foot') for s in 'LR'] + ['spine_03', 'head', 'hips']


def spikes(G, cut=None, loop=False):
    """(largest spike, frame, bone, largest step): how much one frame step (degrees)
    exceeds the larger of its two neighbours, and the largest step itself."""
    Q = S.m2q(G); a = np.degrees(2 * np.arccos(np.abs(np.einsum('fbi,fbi->fb', Q[1:], Q[:-1])).clip(0, 1)))
    if cut:
        a[cut - 1] = 0
    p = np.concatenate([a[-1:], a, a[:1]]) if loop else np.pad(a, ((1, 1), (0, 0)), 'edge')
    sp = a - np.maximum(p[:-2], p[2:])
    if cut:
        sp[cut - 2:cut + 1] = 0
    b = [S.RIG.i[q] for q in BONES]; k = np.unravel_index(sp[:, b].argmax(), sp[:, b].shape); m = np.unravel_index(a[:, b].argmax(), a[:, b].shape)
    return round(float(sp[:, b].max()), 1), int(k[0]) + 1, BONES[k[1]], round(float(a[:, b].max()), 1), int(m[0]) + 1, BONES[m[1]]


if __name__ == '__main__':
    import clips
    r = []
    for n in sys.argv[1:] or clips.CLIPS:
        c, s = clips.solved(n); r.append((*spikes(s['G'], c.info.get('cut'), c.loop), n))
    for q in sorted(r, reverse=True)[:30]:
        print(q)
