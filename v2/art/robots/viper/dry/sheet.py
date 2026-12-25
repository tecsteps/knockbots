"""Contact sheets of clips on the source model, no Blender: sheet.py CLIPS.glb OUT.jpg view clip[:f,f,..] ... [size=WxH] [raw]
raw: the file already has VIPER's own tracks (written by moves.py)."""
import sys, os, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dry as D, moves as M
from PIL import Image
import numpy as np


def model():
    """Build once, keep the parts: the build takes 15 s."""
    S = D.skeleton()
    p = os.path.join(os.path.dirname(D.exe()), 'parts.pkl')
    src = max(os.path.getmtime(os.path.join(D.HERE, '..', f)) for f in ('build.py', 'trunk.py', 'limbs.py', 'scales.py', 'forms.py'))
    if os.path.exists(p) and os.path.getmtime(p) > src:
        return S, pickle.load(open(p, 'rb'))
    with D.quality('game'):
        r = D.build(S)
    parts = D.mesh(r)
    for i, q in enumerate(parts):
        if isinstance(q[4], tuple):
            w = q[4].weights(q[0])
            parts[i] = q[:4] + (Pair(q[4][0], q[4][1], w),) + q[5:]
    pickle.dump(parts, open(p, 'wb'))
    return S, parts


class Pair(tuple):
    def __new__(cls, a, b, w):
        t = tuple.__new__(cls, (a, b))
        t.w = w
        return t

    def __reduce__(self):
        return Pair, (self[0], self[1], self.w)

    def weights(self, V):
        return self.w


if __name__ == '__main__':
    from sheet import model as mk
    a = [x for x in sys.argv[1:] if '=' not in x and x != 'raw']
    w, h = next((tuple(int(q) for q in x[5:].split('x')) for x in sys.argv if x.startswith('size=')), (420, 520))
    S, parts = mk()
    arm = D.Arm(S)
    C = M.Clips(a[0], arm)
    rows = []
    for it in a[3:]:
        n, _, fr = it.partition(':')
        c = C.get(n) if 'raw' in sys.argv else M.add(C, n)
        m = len(c['@hips'])
        fr = [min(m - 1, int(x)) for x in fr.split(',')] if fr else [int(x) for x in np.linspace(0, m - 1, 8)]
        ims = []
        for f in fr:
            C.pose(c, f)
            M.driven(arm)
            t = a[1] + '.t.png'
            D.view(parts, arm, a[2], t, (w, h))
            ims.append(Image.open(t).copy())
            os.remove(t)
        rows.append(ims)
    o = Image.new('RGB', (w * max(map(len, rows)), h * len(rows)))
    for y, r in enumerate(rows):
        for x, i in enumerate(r):
            o.paste(i, (x * w, y * h))
    o.save(a[1], quality=90)
