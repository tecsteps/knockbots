"""Reads exported GLB clip sets: rotations of the keyed
bones, translation of the hips."""
import json
import struct
import numpy as np

SIZE = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def read(path):
    b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]
    j = json.loads(b[20:20 + n]); o = 20 + n + 8
    return j, b[o:]


def accessor(j, blob, i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; k = SIZE[a['type']]
    assert a['componentType'] == 5126 and 'byteStride' not in v
    return np.frombuffer(blob, '<f4', a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)


def mul(a, b):
    x1, y1, z1, w1 = np.moveaxis(np.asarray(a, float), -1, 0); x2, y2, z2, w2 = np.moveaxis(np.asarray(b, float), -1, 0)
    return np.stack([w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2], -1)


def clips(path, rig):
    """Read the clips back as pose-basis quaternions (wxyz, solver order) and hips
    positions in stage axes. {name: (Q, hips, extras)}"""
    j, blob = read(path); N = j['nodes']; names = [x['name'] for x in N]; o = {}
    rest = {x['name']: (np.array(x.get('rotation', [0, 0, 0, 1])), np.array(x.get('translation', [0, 0, 0]))) for x in N}
    par = {names[c]: x['name'] for x in N for c in x.get('children', [])}
    # chain above the hips (armature object, root bone)
    up, q = [], par.get('hips')
    while q:
        up.append(q); q = par.get(q)

    def rotv(q, v):
        q = np.asarray(q, float); t = 2 * np.cross(q[:3], v); return v + q[3] * t + np.cross(q[:3], t)
    for an in j['animations']:
        n = max(j['accessors'][s['input']]['count'] for s in an['samplers'])
        Q = np.zeros((n, len(rig.names), 4)); Q[..., 0] = 1; H = np.repeat(rest['hips'][1][None], n, 0).astype(float)
        for c in an['channels']:
            if names[c['target']['node']] not in rig.i:      # his own needles, hoods and stacks are not on the common skeleton
                continue
            nm = names[c['target']['node']]; v = accessor(j, blob, an['samplers'][c['sampler']]['output'])
            if c['target']['path'] == 'rotation':
                b = mul(rest[nm][0] * [-1, -1, -1, 1], v); Q[:, rig.i[nm]] = b[:, [3, 0, 1, 2]]
            else:
                H = v.astype(float)
        for u in up:
            H = rotv(rest[u][0], H) + rest[u][1]
        o[an['name']] = (Q, np.stack([H[:, 0], -H[:, 2], H[:, 1]], -1), an.get('extras', {}))
    return o
