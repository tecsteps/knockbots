"""Opens the fire of the finished model a little wider, without a new bake: the tear in the chest and the two eye slits.

    python3 wider.py EXPORT/onyx.glb           writes it in place, once (refuses a second run)

Only positions move, and only round the openings: plates, staples and the coals behind them go apart together, so nothing is cut open
and every picture still fits. After it: cook.sh (or kbcook and lodcut), tools/sharp.py, ui/tool/bodies.py."""
import json
import struct
import sys
import numpy as np

s = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))


def apart(q, reach, soft, open_):
    """How far a point at distance q from the middle line goes outwards."""
    return open_ * np.tanh(q / soft) * np.exp(-(q / reach) ** 2)


def tear(P):
    x, y, z = P.T
    P[:, 2] += apart(z + .022, .115, .020, .026) * s(1.335, 1.42, y) * (1 - s(1.565, 1.64, y)) * s(.03, .08, x)


def eyes(P):
    x, y, z = P.T
    P[:, 1] += apart(y - (1.730 - .10 * (np.abs(z) - .030)), .032, .008, .0075) * s(.135, .165, x) * s(.004, .012, np.abs(z)) * (1 - s(.050, .068, np.abs(z)))


def main(path):
    raw = open(path, 'rb').read()
    n = struct.unpack('<I', raw[12:16])[0]
    j, b = json.loads(raw[20:20 + n]), bytearray(raw[28 + n:])
    if j['asset'].get('extras', {}).get('wider'):
        sys.exit('wider.py has already run on this model')
    for m in j['meshes']:
        f = {'onyx_core': tear, 'onyx_core_glow': tear, 'onyx_head': eyes, 'onyx_head_glow': eyes}.get(m['name'])
        for p in m['primitives'] if f else ():
            a = j['accessors'][p['attributes']['POSITION']]
            v = j['bufferViews'][a['bufferView']]
            P = np.frombuffer(b, '<f4', a['count'] * 3, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3)
            Q = P.copy().astype(float)
            f(Q)
            print(m['name'], int((np.abs(Q - P).max(1) > 1e-4).sum()), 'points, at most', round(float(np.abs(Q - P).max()) * 1000, 1), 'mm')
            P[:] = Q
            a['min'], a['max'] = P.min(0).tolist(), P.max(0).tolist()
    j['asset'].setdefault('extras', {})['wider'] = 1
    js = json.dumps(j, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(b)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(b), 0x004E4942) + b)


if __name__ == '__main__':
    main(sys.argv[1])
