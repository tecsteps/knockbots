#!/usr/bin/env python3
"""Light of the hall by formula, for the grey-box version: probe volume, four light groups, one painted reflection picture, arena.json.
The final version replaces these files with a bake (bake.py); names and meaning stay the same.     draft_light.py OUT_DIR"""
import json, sys
import numpy as np
from exr import write
out = sys.argv[1]; LO, HI, DIM = (-18, -1.0, -23), (18, 9.0, 8.5), (19, 7, 17)
g = np.stack(np.meshgrid(*[np.linspace(a, b, n) for a, b, n in zip(LO, HI, DIM)], indexing='ij'), -1).transpose(2, 1, 0, 3).reshape(-1, 3)      # z, y, x
def rect(pos, target, w, h, color):
    p, t = np.array(pos, 'f8'), np.array(target, 'f8'); f = (t - p) / np.linalg.norm(t - p); up = np.array((0, 1., 0)); r = np.cross(up, f); r /= np.linalg.norm(r); up = np.cross(f, r); return dict(pos=list(pos), right=r.round(5).tolist(), up=up.round(5).tolist(), w=w / 2, h=h / 2, color=color, softness=1., shadow=1.)       # shines along right x up
def arena(): return dict(model='overdrive.kbm', reflections=[dict(pos=[0, 1.4, 1], min=[-18, -1.1, -23], max=[18, 12.5, 12], blend=2., file='overdrive_refl0.exr')], reflectionSize=256, lightmaps=[], keymasks=[], floorY=0,
     key=rect((-4.4, 7.2, 6.2), (0, .9, 0), 1.0, .8, [560, 575, 600]), rim=rect((0, 5.2, -7.5), (0, 1.2, 0), 11, 2.4, [40, 42, 46]), probes=dict(min=LO, max=HI, dim=DIM, file='overdrive_sh.bin'), fog=dict(color=[.02, .021, .024], density=.022, height=2., falloff=.05),
     grade=dict(exposure=1.15, contrast=1.22, saturation=1.08, vignette=.24, bloom=.07, bloomRadius=.8, sharpen=.14), points=[dict(pos=[-6, 5, -6], radius=26, color=[0, 0, 0]), dict(pos=[6, 5, -6], radius=26, color=[0, 0, 0])], life='life.json')
if __name__ == '__main__':
    def panel(c, u, v, nu, nv):       # lamps on a rectangle: centre, half edges; normal = u x v
        c, u, v = (np.array(q, 'f8') for q in (c, u, v)); n = np.cross(u, v); A = 4 * np.linalg.norm(n) / (nu * nv); n /= np.linalg.norm(n); a, b = np.meshgrid((np.arange(nu) + .5) / nu * 2 - 1, (np.arange(nv) + .5) / nv * 2 - 1); return c + a.reshape(-1, 1) * u + b.reshape(-1, 1) * v, np.repeat(n[None], nu * nv, 0), np.full(nu * nv, A)
    def sh(lamps, bounce=.16):
        s = np.zeros((len(g), 4))
        for p, n, A in lamps:
            d = p[None] - g[:, None]; r2 = (d ** 2).sum(-1) + .6; w = d / np.sqrt(r2)[..., None]; cos = np.clip(-(w * n[None]).sum(-1), 0, 1); f = cos * A / r2 / (4 * np.pi); s[:, 0] += f.sum(1); s[:, 1:] += (f[..., None] * w).sum(1)
        s[:, 0] += bounce * s[:, 0].mean() + .10 * s[:, 0]; return s
    G = dict(back=[panel((0, 4.2, -21.2), (6, 0, 0), (0, 3.2, 0), 8, 5), panel((-9.2, 6.9, -19.4), (1.3, 0, 0), (0, .3, 0), 2, 1), panel((9.2, 6.9, -19.4), (1.3, 0, 0), (0, .3, 0), 2, 1)],
             top=[panel((0, 6.4, z), (8.6, 0, 0), (0, 0, .35), 8, 1) for z in (-5.4, -9.2, -12.8, -16.2)],
             left=[panel((-13.2, 3, z), (0, 0, -.7), (0, 2.8, 0), 1, 4) for z in (-3.6, -5.2, -10.4, -15.6)], right=[panel((13.2, 3, z), (0, 0, .7), (0, 2.8, 0), 1, 4) for z in (-3.6, -5.2, -10.4, -15.6)])
    S = {k: sh(v) for k, v in G.items()}
    for k, v in S.items(): v /= v[:, 0].mean(); print(k, 'max', v[:, 0].max().round(2), 'at the fighters', v[np.linalg.norm(g - (0, 1.2, 0), axis=1).argmin()].round(3))
    base = np.zeros((len(g), 4, 3)); base[:, 0] = (.010, .011, .0125); base[:, 2] = (.003, .0033, .004); # the groups are not in it: the show adds them
    base.astype('<f4').tofile(f'{out}/overdrive_sh.bin'); np.concatenate([S[k].ravel() for k in G]).astype('<f4').tofile(f'{out}/overdrive_share.bin')
    # what polished metal sees: a dark hall with a few hard-edged bright fields
    H, W = 256, 512; v, u = np.mgrid[0:H, 0:W]; az = ((u + .5) / W - .5) * 360; el = 90 - (v + .5) / H * 180; pic = np.zeros((H, W, 3)); pic += np.where(el > 0, .05, .035)[..., None]
    def field(a0, a1, e0, e1, c, soft=1.5): k = np.clip((az - a0) / soft, 0, 1) * np.clip((a1 - az) / soft, 0, 1) * np.clip((el - e0) / soft, 0, 1) * np.clip((e1 - el) / soft, 0, 1); pic[:] += k[..., None] * np.array(c)
    field(-15, 15, -1, 17, (.9, .95, 1.)); 
    for e in (24, 36, 54): field(-55, 55, e, e + 2.4, (3.2, 3.3, 3.4), .6)
    for a in (-78, -62, -44, 42, 60, 76): field(a, a + 2.4, -6, 26, (3.0, 3.1, 3.3), .6)
    field(-150, -112, 18, 48, (2.6, 2.6, 2.6), 3); field(118, 152, 10, 40, (.8, .85, .95), 4); field(-176, -160, -5, 60, (.7, .7, .7), 2)
    write(f'{out}/overdrive_refl0.exr', pic.astype('f4'))
    life = json.load(open(f'{out}/life.json'))
    life['groups'] = [dict(name=k, channel='steady', color=[1, 1, 1], scale=1, slot=[-1, -1]) for k in G]; life['shares'] = dict(scale=1, probes='overdrive_share.bin'); json.dump(life, open(f'{out}/life.json', 'w'), indent=1)
    json.dump(arena(), open(f'{out}/arena.json', 'w'), indent=1)
