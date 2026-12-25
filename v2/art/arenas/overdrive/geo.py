"""Small numpy mesh kit for the Overdrive hall: boxes with chamfers, turned parts, tubes, and a GLB writer.
Engine axes: x right, y up, z to the camera. A part belongs to a module, a material and (for moving things) a node."""
import json, struct
import numpy as np
V = lambda *a: np.array(a, 'f8')
def norm(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)
def rot(axis, deg):
    a = np.radians(deg); x, y, z = norm(np.array(axis, 'f8')); c, s = np.cos(a), np.sin(a); C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])
def toward(d):       # turns +y into d
    d = norm(np.array(d, 'f8')); y = V(0, 1, 0); c = d @ y
    if c > .99999: return np.eye(3)
    if c < -.99999: return rot((1, 0, 0), 180)
    a = np.cross(y, d); return rot(a, np.degrees(np.arccos(c)))
class Part:
    """Triangle soup with normals and uv in metres."""
    def __init__(s, P, N, U, I): s.P, s.N, s.U, s.I = np.asarray(P, 'f8'), np.asarray(N, 'f8'), np.asarray(U, 'f8'), np.asarray(I, 'i8').reshape(-1, 3)
    def move(s, *t): s.P = s.P + V(*t); return s
    def turn(s, R): s.P, s.N = s.P @ R.T, s.N @ R.T; return s
    def scale(s, *k): k = V(*k) if len(k) == 3 else V(k[0], k[0], k[0]); s.P = s.P * k; s.N = norm(s.N / k); return s
    def uv(s, f): s.U = f(s.P, s.N, s.U); return s
    def copy(s): return Part(s.P.copy(), s.N.copy(), s.U.copy(), s.I.copy())
def join(parts):
    P, N, U, I, n = [], [], [], [], 0
    for p in parts: P.append(p.P); N.append(p.N); U.append(p.U); I.append(p.I + n); n += len(p.P)
    return Part(np.concatenate(P), np.concatenate(N), np.concatenate(U), np.concatenate(I))
def boxuv(P, N, U=None, k=1.):
    a = np.abs(N).argmax(1); u = np.where(a == 0, P[:, 2], P[:, 0]); v = np.where(a == 1, P[:, 2], P[:, 1]); return np.stack([u, -v], 1) * k
def quad(a, b, c, d, uv=None):
    P = np.array([a, b, c, d], 'f8'); n = norm(np.cross(P[1] - P[0], P[3] - P[0])); p = Part(P, np.repeat(n[None], 4, 0), np.zeros((4, 2)), [[0, 1, 2], [0, 2, 3]]); p.U = np.array(uv, 'f8') if uv is not None else boxuv(p.P, p.N); return p
def box(sx, sy, sz, b=0., skip=''):
    """Centred box; b: chamfer. skip: faces to leave out, of 'xXyYzZ' (small = negative side)."""
    h = V(sx, sy, sz) / 2; out = []; names = ['x', 'X', 'y', 'Y', 'z', 'Z']; b = min(b, h.min() * .9)
    for ax in range(3):
        for s in (-1, 1):
            if names[ax * 2 + (s > 0)] in skip: continue
            u, v = (ax + 1) % 3, (ax + 2) % 3; q = np.zeros((4, 3)); q[:, ax] = s * h[ax]
            for k, (i, j) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))): q[k, u], q[k, v] = i * (h[u] - b), j * (h[v] - b)
            if s < 0: q = q[::-1]
            out.append(quad(*q))
    if b > 0:
        for ax in range(3):          # twelve edges
            u, v = (ax + 1) % 3, (ax + 2) % 3
            for i in (-1, 1):
                for j in (-1, 1):
                    a0, a1 = np.zeros(3), np.zeros(3); a0[u], a0[v] = i * h[u], j * (h[v] - b); a1[u], a1[v] = i * (h[u] - b), j * h[v]; e = np.zeros(3); e[ax] = h[ax] - b
                    q = [a0 - e, a0 + e, a1 + e, a1 - e]; p = quad(*q); mid = np.zeros(3); mid[u], mid[v] = i, j
                    if p.N[0] @ mid < 0: p = quad(*q[::-1])
                    out.append(p)
        for i in (-1, 1):            # eight corners
            for j in (-1, 1):
                for k in (-1, 1):
                    s = V(i, j, k); t = np.array([s * (h - V(0, b, b)), s * (h - V(b, 0, b)), s * (h - V(b, b, 0))]); n = norm(np.cross(t[1] - t[0], t[2] - t[0]))
                    if n @ s < 0: t = t[[0, 2, 1]]; n = -n
                    out.append(Part(t, np.repeat(n[None], 3, 0), boxuv(t, np.repeat(n[None], 3, 0)), [[0, 1, 2]]))
    return join(out)
def rbox(sx, sy, sz, r=.06, seg=2):
    """Box with truly round edges and corners. seg: steps of the quarter round."""
    h = V(sx, sy, sz) / 2; r = min(r, h.min() * .98); out = []; a = np.sin(np.linspace(0, np.pi / 2, seg + 1)[:-1] / 2) / np.sin(np.pi / 4) * r
    def line(e): return np.concatenate([-e + a, [-e + r, e - r], (e - a)[::-1]])      # finer where it bends
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3; A, B = np.meshgrid(line(h[u]), line(h[v]), indexing='ij'); n0, n1 = A.shape
        for s in (-1, 1):
            q = np.zeros((A.size, 3)); q[:, ax] = s * h[ax]; q[:, u], q[:, v] = A.ravel(), B.ravel(); core = np.clip(q, -(h - r), h - r); N = norm(q - core); P = core + N * r; face = np.zeros_like(P); face[:, ax] = s
            i = np.arange(A.size).reshape(n0, n1); k = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); I = np.concatenate([k[:, [0, 1, 2]], k[:, [0, 2, 3]]]); out.append(Part(P, N, boxuv(P, face), I if s > 0 else I[:, ::-1]))
    return join(out)
def hose(pts, r, n=6, step=4):
    """Cable along a smooth line through the points."""
    p = np.array(pts, 'f8'); q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); C = []
    for i in range(1, len(q) - 2):
        for t in np.linspace(0, 1, step, False): C.append(.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t ** 2 + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * t ** 3))
    C = np.array(C + [p[-1]]); T = norm(np.gradient(C, axis=0)); up = V(0, 1, 0) if abs(T[0] @ V(0, 1, 0)) < .9 else V(1, 0, 0); a = np.linspace(0, 2 * np.pi, n + 1); P, N, U = [], [], []; L = 0
    for i in range(len(C)):
        u = norm(np.cross(up, T[i])); up = np.cross(T[i], u); d = np.cos(a)[:, None] * u + np.sin(a)[:, None] * up; P.append(C[i] + d * r); N.append(d); L += np.linalg.norm(C[i] - C[i - 1]) if i else 0; U.append(np.stack([a * r, np.full(n + 1, L)], 1))
    I = [t for i in range(len(C) - 1) for k in range(n) for t in ([i * (n + 1) + k, i * (n + 1) + k + 1, (i + 1) * (n + 1) + k + 1], [i * (n + 1) + k, (i + 1) * (n + 1) + k + 1, (i + 1) * (n + 1) + k])]
    return Part(np.concatenate(P), np.concatenate(N), np.concatenate(U), I)
def lathe(prof, n=16, smooth=35., cap=True):
    """Turns a profile [(radius, y), ...] around y. Edges sharper than `smooth` degrees stay hard."""
    p = np.array(prof, 'f8'); seg = p[1:] - p[:-1]; nn = norm(np.stack([seg[:, 1], -seg[:, 0]], 1)); out = []; a = np.linspace(0, 2 * np.pi, n + 1); c, s = np.cos(a), np.sin(a); L = np.concatenate([[0], np.cumsum(np.linalg.norm(seg, axis=1))])
    for i in range(len(seg)):
        if np.linalg.norm(seg[i]) < 1e-9: continue
        n0 = n1 = nn[i]
        if i and nn[i] @ nn[i - 1] > np.cos(np.radians(smooth)): n0 = norm(nn[i] + nn[i - 1])
        if i + 1 < len(seg) and nn[i] @ nn[i + 1] > np.cos(np.radians(smooth)): n1 = norm(nn[i] + nn[i + 1])
        P = np.concatenate([np.stack([p[k, 0] * c, np.full(n + 1, p[k, 1]), -p[k, 0] * s], 1) for k in (i, i + 1)]); N = np.concatenate([np.stack([q[0] * c, np.full(n + 1, q[1]), -q[0] * s], 1) for q in (n0, n1)])
        r = max(p[:, 0].max(), .01); U = np.concatenate([np.stack([a * r, np.full(n + 1, L[k])], 1) for k in (i, i + 1)]); I = []
        for k in range(n): I += [[k, k + 1, n + 2 + k], [k, n + 2 + k, n + 1 + k]]
        out.append(Part(P, N, U, I))
    return join(out)
def cyl(r, h, n=16, b=0.): b = min(b, r * .9, h * .45); return lathe([(0, 0), (r - b, 0), (r, b), (r, h - b), (r - b, h), (0, h)] if b else [(0, 0), (r, 0), (r, h), (0, h)], n)
def rod(a, b, r, n=8):
    a, b = V(*a), V(*b); return lathe([(r, 0), (r, np.linalg.norm(b - a))], n).turn(toward(b - a)).move(*a)
def beam(a, b, w, h, bev=0.):        # box from a to b
    a, b = V(*a), V(*b); return box(w, np.linalg.norm(b - a), h, bev).turn(toward(b - a)).move(*((a + b) / 2))
def truss(a, b, s=.35, r=.024, step=.5, n=6):
    """Square lattice girder from a to b."""
    a, b = V(*a), V(*b); L = np.linalg.norm(b - a); k = max(1, int(round(L / step))); out = []; q = s / 2; C = [V(-q, 0, -q), V(q, 0, -q), V(q, 0, q), V(-q, 0, q)]
    for c in C: out.append(rod(c, c + V(0, L, 0), r, n))
    for i in range(k):
        y0, y1 = i * L / k, (i + 1) * L / k
        for j in range(4):
            c, d = C[j], C[(j + 1) % 4]; f = (i + j) % 2; out.append(rod(c + V(0, y0 if f else y1, 0), d + V(0, y1 if f else y0, 0), r * .55, 4))
            if not i % 2: out.append(rod(c + V(0, y0, 0), d + V(0, y0, 0), r * .55, 4))
    return join(out).turn(toward(b - a)).move(*a)
class Scene:
    def __init__(s): s.mats, s.id, s.parts, s.nodes, s.node_id, s.lm = [], {}, {}, [], {}, {}
    def material(s, name, color=(1, 1, 1), rough=.5, metal=0., emissive=None, strength=1., maps=None, extras=None, double=False, blend=False):
        m = dict(name=name, pbrMetallicRoughness=dict(baseColorFactor=[*color, 1.], roughnessFactor=rough, metallicFactor=metal))
        if emissive: m['emissiveFactor'] = list(emissive); m['extensions'] = dict(KHR_materials_emissive_strength=dict(emissiveStrength=strength))
        if double: m['doubleSided'] = True
        if blend: m['alphaMode'] = 'BLEND'
        if extras: m['extras'] = extras
        s.id[name] = len(s.mats); s.mats.append((m, maps or {})); return name
    def node(s, name, parent='', pivot=(0, 0, 0), **k): s.node_id[name] = len(s.nodes) + 1; s.nodes.append(dict(name=name, kind='fixed', pivot=[round(float(v), 4) for v in pivot], **(dict(parent=parent) if parent else {}), **k)); return name
    def add(s, mat, part, module='static', node='', channel=0, amount=0, sway=0, lightmap=-1):
        life = np.zeros((len(part.P), 4), 'u1'); life[:, 0] = s.node_id[node] if node else 0; life[:, 1] = channel; life[:, 2] = amount; life[:, 3] = sway
        s.parts.setdefault((module, lightmap, mat), []).append((part, life))
    def triangles(s): return {k[0] + '/' + k[2]: sum(len(p.I) for p, _ in v) for k, v in s.parts.items()}
    def write(s, file, uv1=None):
        out, views, accs, meshes, nodes, images, textures, seen = bytearray(), [], [], [], [], [], [], {}
        def view(b):
            while len(out) % 4: out.append(0)
            views.append(dict(buffer=0, byteOffset=len(out), byteLength=len(b))); out.extend(b); return len(views) - 1
        def acc(x, ty, ct, nrm=False, bb=False):
            a = dict(bufferView=view(x.tobytes()), componentType=ct, count=len(x), type=ty)
            if nrm: a['normalized'] = True
            if bb: a['min'], a['max'] = x.min(0).astype(float).tolist(), x.max(0).astype(float).tolist()
            accs.append(a); return len(accs) - 1
        def tex(f):
            if f not in seen: images.append(dict(bufferView=view(open(f, 'rb').read()), mimeType='image/png')); textures.append(dict(source=len(images) - 1)); seen[f] = len(textures) - 1
            return dict(index=seen[f])
        mats = []
        for m, maps in s.mats:
            m = json.loads(json.dumps(m))
            if 'base' in maps: m['pbrMetallicRoughness']['baseColorTexture'] = tex(maps['base'])
            if 'orm' in maps: m['pbrMetallicRoughness']['metallicRoughnessTexture'] = tex(maps['orm']); m['occlusionTexture'] = tex(maps['orm'])
            if 'normal' in maps: m['normalTexture'] = tex(maps['normal'])
            if 'emissive' in maps: m['emissiveTexture'] = tex(maps['emissive'])
            mats.append(m)
        for (mod, lm, mat), ps in s.parts.items():
            q = join([p for p, _ in ps]); life = np.concatenate([l for _, l in ps]); at = dict(POSITION=acc(q.P.astype('<f4'), 'VEC3', 5126, bb=True), NORMAL=acc(q.N.astype('<f4'), 'VEC3', 5126), TEXCOORD_0=acc(q.U.astype('<f4'), 'VEC2', 5126), COLOR_0=acc(life, 'VEC4', 5121, True))
            if uv1 and (mod, lm, mat) in uv1: at['TEXCOORD_1'] = acc(uv1[(mod, lm, mat)].astype('<f4'), 'VEC2', 5126)
            meshes.append(dict(name=f'{mod}_{mat}', primitives=[dict(attributes=at, indices=acc(q.I.astype('<u4').reshape(-1, 1), 'SCALAR', 5125), material=s.id[mat])]))
            nodes.append(dict(name=f'overdrive_{mod}_{mat}' + (f'_{lm}' if lm >= 0 else ''), mesh=len(meshes) - 1, extras=dict(kb_module=mod, kb_life=1, **(dict(kb_lightmap=lm) if lm >= 0 else {}))))
        j = dict(asset=dict(version='2.0', generator='knockbots overdrive'), extensionsUsed=['KHR_materials_emissive_strength'], scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, materials=mats, accessors=accs, bufferViews=views, buffers=[dict(byteLength=len(out))])
        if images: j['images'], j['textures'] = images, textures
        t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); out.extend(b'\0' * (-len(out) % 4))
        open(file, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(out)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out))
