"""Contact points of every loose part, measured on the finished models: python3 tools/hulls.py [ROBOTS_DIR]
Writes src/physics/hulls.h. A shell lies on its real rim or dome, a limb on its real plates, not on a box around them.
Per bone the vertices furthest out in many directions, thinned to a few that keep the outline. Stored as a share
of the module's box (0..255), so a small change of a model does not need a new table."""
import json, os, struct, sys
import numpy as np
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
ROOT = sys.argv[1] if len(sys.argv) > 1 else '../art/robots'
ROBOTS = ['volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx']
ARM, LEG = ['upperarm', 'forearm', 'hand'], ['thigh', 'shin', 'foot', 'toe']
PARTS = [('arm_L', [b + '_L' for b in ARM]), ('arm_R', [b + '_R' for b in ARM]), ('leg_L', [b + '_L' for b in LEG]), ('leg_R', [b + '_R' for b in LEG]), ('head', ['head']),
         ('pauldron_L', ['pauldron_L']), ('pauldron_R', ['pauldron_R']), ('shin_L', ['shin_L']), ('shin_R', ['shin_R'])]
K = {5120: ('i1', 1), 5121: ('u1', 1), 5122: ('i2', 2), 5123: ('u2', 2), 5125: ('u4', 4), 5126: ('f4', 4)}
N = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
rng = np.random.default_rng(4)
DIRS = rng.normal(size=(400, 3)); DIRS /= np.linalg.norm(DIRS, axis=1)[:, None]
DIRS = np.vstack([np.eye(3), -np.eye(3), DIRS])


class Glb:
    def __init__(self, path):
        d = open(path, 'rb').read(); n = struct.unpack_from('<I', d, 12)[0]; self.g = json.loads(d[20:20 + n]); self.b = d[28 + n:]

    def read(self, i):
        a = self.g['accessors'][i]; v = self.g['bufferViews'][a['bufferView']]; t, w = K[a['componentType']]; n = N[a['type']]; s = v.get('byteStride', n * w); at = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        r = np.ndarray((a['count'], n), '<' + t, self.b, at, (s, w)).copy()
        return r / {'i1': 127, 'u1': 255, 'i2': 32767, 'u2': 65535}[t] if a.get('normalized') else r

    def module(self, name):
        """Vertices, their strongest joint (name), corner indices of the triangles."""
        g = self.g; P, J, T = [], [], []; base = 0; up = {c: i for i, x in enumerate(g['nodes']) for c in x.get('children', [])}
        for x in g['nodes']:
            if 'mesh' not in x: continue
            mesh = g['meshes'][x['mesh']]; mod = x.get('extras', {}).get('kb_module') or mesh.get('extras', {}).get('kb_module')
            if mod != name: continue
            joints = [g['nodes'][i]['name'] for i in g['skins'][x['skin']]['joints']]; ids = g['skins'][x['skin']]['joints']
            for p in mesh['primitives']:
                a = p['attributes']; v = self.read(a['POSITION']); j = self.read(a['JOINTS_0']); w = self.read(a['WEIGHTS_0']); best = j[np.arange(len(j)), w.argmax(1)]
                P.append(v); J += [ids[k] for k in best]; T.append(self.read(p['indices']).reshape(-1, 3).astype(int) + base); base += len(v)
        self.up = up
        return (np.vstack(P), J, np.vstack(T)) if P else None

    def home(self, node, bones):
        while node is not None:
            n = self.g['nodes'][node].get('name')
            if n in bones: return bones.index(n)
            node = self.up.get(node)
        return 0


def outline(v, n):
    """The n vertices whose hull stays closest to the hull of all: always the one next that reaches furthest beyond the ones taken."""
    h = v[np.unique((v @ DIRS.T).argmax(0))]; far = h @ DIRS.T; keep = [int(h[:, 1].argmin()), int(h[:, 1].argmax())]; reach = far[keep].max(0)
    while len(keep) < min(n, len(h)):
        miss = far.max(0) - reach; d = int(miss.argmax())
        if miss[d] < .003: break
        k = int(far[:, d].argmax()); keep.append(k); reach = np.maximum(reach, far[k])
    return h[keep]


out, count, far = [], 0, []
for r in ROBOTS:
    g = Glb(f'{ROOT}/{r}/export/{r}.glb')
    for name, bones in PARTS:
        m = g.module(name)
        if m is None: print('no', r, name); out.append((r, name, [], (128, 128, 128))); continue
        P, J, T = m; lo, hi = P.min(0), P.max(0); q = lambda v: tuple(int(round(x)) for x in np.clip((v - lo) / np.maximum(hi - lo, 1e-6) * 255, 0, 255)); at = {j: g.home(j, bones) for j in set(J)}; home = np.array([at[j] for j in J])
        a = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1); c = (P[T].mean(1) * a[:, None]).sum(0) / a.sum()      # sheet metal: the weight follows the surface
        pts = []
        for b in range(len(bones)):
            v = P[home == b]
            if len(v) > 8: pts += [(b, *q(p)) for p in outline(v, 22 if len(bones) == 1 else 12 if len(bones) == 3 else 9)]
        out.append((r, name, pts, q(c))); count += len(pts)
        print(r, name, len(pts), 'box', (hi - lo).round(2), 'bones', {b: int((home == i).sum()) for i, b in enumerate(bones)})
for i, r in enumerate(ROBOTS):       # what the trunk carries and how far it reaches from its joint: chimneys, feathers, ring, antenna, shoulders
    g = Glb(f'{ROOT}/{r}/export/{r}.glb'); skin = g.g['skins'][0]; ibm = g.read(skin['inverseBindMatrices']).reshape(-1, 4, 4); home = {j: np.linalg.inv(ibm[k].T)[:3, 3] for k, j in enumerate(skin['joints'])}
    P, J, _ = g.module('core'); J = np.array(J)
    for j in sorted(set(J)):
        v = P[J == j] - home[j]
        if len(v) > 3 and np.linalg.norm(v, axis=1).max() > .15: q = np.clip((outline(v, 5) * 100).round(), -127, 127).astype(int); far.append((i, g.g['nodes'][j]['name'], [*q.tolist(), *[q[0].tolist()] * (5 - len(q))]))
s = ['// Generated by tools/hulls.py from the finished models: contact points of the loose parts.', '#pragma once', '#include <cstdint>', 'namespace kb::phys {',
     '// Per robot (order of kFighterNames) and part (enum Part): first point, number of points, centre of the surface. A point: bone of the part, then its place in the module\'s box, 0..255.',
     'struct HullPart { uint16_t first; uint8_t count, centre[3]; };', 'inline constexpr HullPart kHullParts[] = {']
at = 0; body = []
for r, name, pts, c in out:
    s.append(f'  {{{at}, {len(pts)}, {{{c[0]}, {c[1]}, {c[2]}}}}},  // {r} {name}'); at += len(pts); body += pts
s += ['};', 'inline constexpr uint8_t kHullPoints[][4] = {']
for i in range(0, len(body), 12): s.append('  ' + ' '.join('{%d, %d, %d, %d},' % p for p in body[i:i + 12]))
s += ['};', '// The trunk, for the camera: joint and up to five points in centimetres from it, in the bind pose.', 'struct Far { uint8_t robot; const char* bone; int8_t p[5][3]; };', 'inline constexpr Far kFar[] = {']
s += ['  {%d, "%s", {%s}},' % (i, n, ', '.join('{%d, %d, %d}' % tuple(p) for p in q)) for i, n, q in far] + ['};', '}  // namespace kb::phys', '']
open('src/physics/hulls.h', 'w').write('\n'.join(s)); print(count, 'points', len(far), 'joints of the trunk')
