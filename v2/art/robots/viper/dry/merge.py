"""Puts newly made clips into the finished set, all others stay byte for byte: merge.py SET.glb NEW.glb [clip ...]   (without names: all clips of NEW). compare: only says how far the shared bones differ."""
import json, struct, sys
import numpy as np


def read(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n]), b[28 + n:]


def run(old, new, want, compare=False):
    J, B = read(old); j, b = read(new); at = {n['name']: i for i, n in enumerate(J['nodes'])}; A = {a['name']: k for k, a in enumerate(J['animations'])}; K = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}
    data = lambda j, b, i: (lambda a, v: b[v.get('byteOffset', 0) + a.get('byteOffset', 0):][:a['count'] * K[a['type']] * 4])(j['accessors'][i], j['bufferViews'][j['accessors'][i]['bufferView']])
    B = bytearray(B)
    for a in j['animations']:
        n = a['name']
        if want and n not in want: continue
        if compare:
            o = J['animations'][A[n]]; F = {(J['nodes'][c['target']['node']]['name'], c['target']['path']): o['samplers'][c['sampler']]['output'] for c in o['channels']}; w = []
            for c in a['channels']:
                k = (j['nodes'][c['target']['node']]['name'], c['target']['path']); x = np.frombuffer(data(j, b, a['samplers'][c['sampler']]['output']), '<f4'); y = np.frombuffer(data(J, B, F[k]), '<f4') if k in F else None
                w.append((9. if y is None or len(x) != len(y) else float(np.abs(np.abs(x) - np.abs(y)).max()), k[0]))
            print(n, sorted(w)[-3:]); continue
        moved = {}

        def take(i):
            if i not in moved:
                q = dict(j['accessors'][i]); d = data(j, b, i); J['bufferViews'].append(dict(buffer=0, byteOffset=len(B), byteLength=len(d))); B.extend(d); q.update(bufferView=len(J['bufferViews']) - 1); q.pop('byteOffset', None); J['accessors'].append(q); moved[i] = len(J['accessors']) - 1
            return moved[i]
        q = dict(a, samplers=[dict(s, input=take(s['input']), output=take(s['output'])) for s in a['samplers']], channels=[dict(c, target=dict(c['target'], node=at[j['nodes'][c['target']['node']]['name']])) for c in a['channels']])
        if n in A: J['animations'][A[n]] = q
        else: J['animations'].append(q)
    if compare: return
    # only what is still used is written
    acc = [i for a in J['animations'] for s in a['samplers'] for i in (s['input'], s['output'])] + [s['inverseBindMatrices'] for s in J.get('skins', []) if 'inverseBindMatrices' in s]; acc = sorted(set(acc)); K['MAT4'] = 16
    out, V, N, new_ = bytearray(), [], [], {}
    for i in acc: q = dict(J['accessors'][i]); d = data(J, B, i); V.append(dict(buffer=0, byteOffset=len(out), byteLength=len(d))); out += d; q['bufferView'] = len(V) - 1; q.pop('byteOffset', None); new_[i] = len(N); N.append(q)
    for a in J['animations']:
        a['samplers'] = [dict(s, input=new_[s['input']], output=new_[s['output']]) for s in a['samplers']]
    for s in J.get('skins', []): s['inverseBindMatrices'] = new_[s['inverseBindMatrices']]
    J.update(bufferViews=V, accessors=N, buffers=[dict(byteLength=len(out))]); js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    open(old, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(out)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(out), b'BIN\0') + out); print(old, len(J['animations']), 'clips', len(out))


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x != 'compare']; run(a[0], a[1], a[2:], 'compare' in sys.argv)
