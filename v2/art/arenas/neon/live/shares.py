"""Packs what bake.py measured per sign: <NAME>_share.png (up to four signs per lightmap layer, layers below each other,
square root coded) and <NAME>_share.bin (probe volume). Fills slot and color of the light groups."""
import json, sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from develop import read
SIZE = 704

def small(a, n):
    k = a.shape[0] // n if a.shape[0] % n == 0 else 0
    if k: return a.reshape(n, k, n, k, -1).mean((1, 3))
    return np.stack([np.asarray(Image.fromarray(a[..., c].astype('f4')).resize((n, n), Image.BOX)) for c in range(a.shape[-1])], -1)

def pack(out, name, groups, raw=None):
    raw = raw or out; s = json.load(open(f'{raw}/shares.json')); by = {g['name']: g for g in groups}
    for n, c in s['colour'].items():
        if n in by: by[n]['color'] = [round(v / max(c), 4) for v in c]
    layers = []
    for l in range(2):
        pics = {n: small(read(f"{raw}/{s['lightmaps'][p][l]}"), SIZE)[..., i] for p, trio in enumerate(s['order']) for i, n in enumerate(trio)}
        lm = small(read(f'{raw}/{name}_lm{l}.exr'), SIZE); y = lm.max(-1)
        if l == 1: q = np.maximum(y - 1, 0); cut = np.where(y > 1, (1 + q / (1 + q / 1.6)) / np.maximum(y, 1e-6), 1)   # pack.py rolls bright city walls off: so must their shares
        else: cut = np.minimum(1, 12 / np.maximum(y, 1e-6))
        pics = {n: np.clip(a * cut, 0, 12) for n, a in pics.items()}
        best = sorted(pics, key=lambda n: -pics[n].mean())[:4]; print('share layer', l, {n: round(float(pics[n].mean()), 4) for n in sorted(pics, key=lambda n: -pics[n].mean())}, 'light', round(float(lm.mean()), 4))
        for k, n in enumerate(best): by[n]['slot'][l] = k
        layers.append(np.stack([pics[n] for n in best], -1))
    a = np.concatenate(layers, 0); scale = float(np.percentile(a, 99.95)); Image.fromarray((np.sqrt(np.clip(a / scale, 0, 1)) * 255 + .5).astype('u1'), 'RGBA').save(f'{out}/{name}_share.png')
    where = {n: (p, i) for p, trio in enumerate(s['order']) for i, n in enumerate(trio)}; sh = [np.fromfile(f'{raw}/{f}', '<f4').reshape(-1, 4, 3) for f in s['probes']]
    np.concatenate([sh[where[g['name']][0]][:, :, where[g['name']][1]].ravel() for g in groups]).astype('<f4').tofile(f'{out}/{name}_share.bin')
    return dict(map=f'{name}_share.png', scale=round(scale, 4), probes=f'{name}_share.bin')
