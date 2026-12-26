"""Clips solved singly by art/anim/choice.sh, put into the export as well, so that clips.sh, cook_clips.py and ui/tool/bodies.py find them.
    python3 keep.py EXPORT/ronin_clips.glb EXPORT/ronin_clips.json WORK/ronin/ronin.glb WORK/ronin/raw.json      a clip of the same name is replaced, all others stay"""
import json
import struct
import sys


def read(p):
    d = open(p, 'rb').read(); n = struct.unpack_from('<I', d, 12)[0]
    return json.loads(d[20:20 + n]), bytearray(d[28 + n:])


def main(out, side, new, newside):
    (a, ab), (b, bb) = read(out), read(new); at = {q['name']: i for i, q in enumerate(a['nodes'])}; base = len(ab); ab += bb
    views = len(a['bufferViews']); accs = len(a['accessors'])
    a['bufferViews'] += [{**v, 'byteOffset': v.get('byteOffset', 0) + base} for v in b['bufferViews']]
    a['accessors'] += [{**v, 'bufferView': v['bufferView'] + views} for v in b['accessors']]
    names = [q['name'] for q in a['animations']]
    for an in b['animations']:
        an = {**an, 'samplers': [{**s, 'input': s['input'] + accs, 'output': s['output'] + accs} for s in an['samplers']],
              'channels': [{**c, 'target': {**c['target'], 'node': at[b['nodes'][c['target']['node']]['name']]}} for c in an['channels'] if b['nodes'][c['target']['node']]['name'] in at]}
        if an['name'] in names:
            a['animations'][names.index(an['name'])] = an
        else:
            a['animations'].append(an)
    # what nobody reads any more goes
    used = sorted({s[k] for an in a['animations'] for s in an['samplers'] for k in ('input', 'output')} | {v for m in a.get('meshes', []) for p in m['primitives'] for v in [*p['attributes'].values(), *([p['indices']] if 'indices' in p else [])]} | {s['inverseBindMatrices'] for s in a.get('skins', []) if 'inverseBindMatrices' in s})
    vs = sorted({a['accessors'][i]['bufferView'] for i in used} | {im['bufferView'] for im in a.get('images', []) if 'bufferView' in im}); blob = bytearray(); V = []
    for i in vs:
        v = a['bufferViews'][i]; o = v.get('byteOffset', 0); V.append({**v, 'byteOffset': len(blob)}); blob += ab[o:o + v['byteLength']]; blob += b'\0' * (-len(blob) % 4)
    A = {i: k for k, i in enumerate(used)}; W = {i: k for k, i in enumerate(vs)}
    a['accessors'] = [{**a['accessors'][i], 'bufferView': W[a['accessors'][i]['bufferView']]} for i in used]; a['bufferViews'] = V; a['buffers'] = [{'byteLength': len(blob)}]
    for an in a['animations']:
        for s in an['samplers']:
            s['input'], s['output'] = A[s['input']], A[s['output']]
    for m in a.get('meshes', []):
        for p in m['primitives']:
            p['attributes'] = {k: A[v] for k, v in p['attributes'].items()}
            if 'indices' in p:
                p['indices'] = A[p['indices']]
    for s in a.get('skins', []):
        if 'inverseBindMatrices' in s:
            s['inverseBindMatrices'] = A[s['inverseBindMatrices']]
    for im in a.get('images', []):
        if 'bufferView' in im:
            im['bufferView'] = W[im['bufferView']]
    s = json.dumps(a, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    open(out, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(blob)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    j, k = json.load(open(side)), json.load(open(newside)); c, d = (j['clips'], k['clips']) if 'clips' in j else (j, k)
    if isinstance(c, dict):
        c.update(d)
    else:
        by = {q['name']: q for q in d}; c[:] = [by.pop(q['name'], q) for q in c] + list(by.values())
    json.dump(j, open(side, 'w'), separators=(',', ':')); print(len(a['animations']), 'clips,', len(blob), 'bytes')


main(*sys.argv[1:5])
