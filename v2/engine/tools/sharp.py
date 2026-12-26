#!/usr/bin/env python3
"""Two-stage textures of the robots: small maps for the start of a fight, the full-size ones for later.

    tools/sharp.py [ROBOT ...] [--dry]        run it again whenever pictures of a robot have changed; without names all ten
    tools/sharp.py --check                    only tells whether assets/fighters fits together

For every robot: colour, normal and occlusion/roughness/metal maps are cooked at full size (2040) with the settings Volt was made with, from the
pictures inside ../art/robots/<robot>/export/<robot>.glb (the same as export/textures). Each cooked file is then cut in two, without coding anything
again:
    <robot>_<k>_<hash>.ktx2         1020 and everything below. The model names it; the fight starts with it.
    <robot>_late_<k>_<hash>.ktx2    only the 2040 level. web/late.js fetches it in the background, the engine puts it on top.
manifest.json lists the pairs under "late". Mesh, bones and materials of <robot>.kbm stay byte for byte; only the texture names in it change.
The hash is the one of the file itself, so a browser may keep both for ever. Cooked files stay in build/sharp: only new pictures cost time.
"""
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT, CACHE, ART = f'{ROOT}/assets/fighters', f'{ROOT}/build/sharp', f'{ROOT}/../art/robots'
ROBOTS = ['volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx']
QUALITY = 60                                            # as Volt
OWN = dict(halo=48)                                     # her feathers and inlays are all edges: the same picture in a smaller file
CUT = 'cno'                                             # the kinds that come in two stages: colour, normal, occlusion/roughness/metal
FULL = 2040


def names(blob, robot):
    """Texture names in a cooked model, in its order: {'ronin_n_0123456789ab.ktx2': offset}"""
    return {m.group().decode(): m.start() for m in re.finditer(rb'%s_[cnoew]_[0-9a-f]{12}\.ktx2' % robot.encode(), blob[:1 << 16])}


def size(ktx):
    return struct.unpack_from('<II', ktx, 20)


def cut(ktx):
    """One KTX2 file -> (levels 1.., level 0). The coded blocks are copied, nothing is lost."""
    w, h, depth, layers, faces, count, scheme, dfd, dfdn, kvd, kvdn, sgd, sgdn = struct.unpack_from('<9I2I2Q', ktx, 20)
    levels = [struct.unpack_from('<3Q', ktx, 80 + 24 * i) for i in range(count)]
    assert ktx[:12] == b'\xabKTX 20\xbb\r\n\x1a\n' and layers <= 1 and faces == 1 and not depth and sgdn % count == 0
    one = sgdn // count

    def pack(first, last):
        n = last - first
        out = bytearray(ktx[:80]) + bytes(24 * n)
        at = {}
        for key, o, l, align in (('dfd', dfd, dfdn, 4), ('kvd', kvd, kvdn, 4)):
            out += b'\0' * (-len(out) % align if l else 0)
            at[key] = len(out) if l else 0
            out += ktx[o:o + l]
        out += b'\0' * (-len(out) % 8)
        at['sgd'] = len(out) if sgdn else 0
        out += ktx[sgd + one * first:sgd + one * last]
        for i in reversed(range(first, last)):          # smallest first, as KTX2 wants it
            o, l, raw = levels[i]
            struct.pack_into('<3Q', out, 80 + 24 * (i - first), len(out), l, raw)
            out += ktx[o:o + l]
        struct.pack_into('<II', out, 20, max(1, w >> first), max(1, h >> first))
        struct.pack_into('<I', out, 40, n)
        struct.pack_into('<4I2Q', out, 48, at['dfd'], dfdn, at['kvd'], kvdn, at['sgd'], one * n)
        return bytes(out)
    return pack(1, count), pack(0, 1)


def pictures(robot, work):
    """The materials and pictures of the export under one small triangle: cooking the mesh again would only cost time."""
    d = open(f'{ART}/{robot}/export/{robot}.glb', 'rb').read()
    n = struct.unpack_from('<I', d, 12)[0]
    j, blob, buf = json.loads(d[20:20 + n]), d[28 + n:], bytearray(struct.pack('<24f', *(0, 0, 0, 1, 0, 0, 0, 1, 0), *(0, 0, 1) * 3, *(0, 0, 1, 0, 0, 1)))
    views = [{'buffer': 0, 'byteOffset': o, 'byteLength': n} for o, n in ((0, 36), (36, 36), (72, 24))]
    for im in j['images']:
        v = j['bufferViews'][im['bufferView']]
        o = v.get('byteOffset', 0)
        im['bufferView'] = len(views)
        views.append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': v['byteLength']})
        buf += blob[o:o + v['byteLength']] + b'\0' * (-v['byteLength'] % 4)
    keep = {k: j[k] for k in ('asset', 'images', 'textures', 'samplers', 'materials', 'extensionsUsed') if k in j}
    keep |= {'buffers': [{'byteLength': len(buf)}], 'bufferViews': views, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0}],
             'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': 3, 'type': 'VEC3', 'min': [0, 0, 0], 'max': [1, 1, 0]}, {'bufferView': 1, 'componentType': 5126, 'count': 3, 'type': 'VEC3'}, {'bufferView': 2, 'componentType': 5126, 'count': 3, 'type': 'VEC2'}],
             'meshes': [{'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2}, 'material': i} for i in range(len(j['materials']))]}]}
    s = json.dumps(keep, separators=(',', ':')).encode()
    s += b' ' * (-len(s) % 4)
    os.makedirs(f'{work}/textures', exist_ok=True)
    for f in os.listdir(f'{ART}/{robot}/export/textures'):
        if f.endswith('_wm.png'):
            shutil.copy2(f'{ART}/{robot}/export/textures/{f}', f'{work}/textures/{f}')
    open(f'{work}/{robot}.glb', 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(buf)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(buf), b'BIN\0') + buf)


def source(robot):
    """The model as the robot's own cook made it, or as it lies in assets when that is newer or the only one."""
    p = [f for f in (f'{ART}/{robot}/export/runtime/{robot}.kbm', f'{ART}/{robot}/runtime/{robot}.kbm', f'{OUT}/{robot}.kbm') if os.path.exists(f)]
    return max(p, key=lambda f: (os.path.getmtime(f), f.startswith(OUT)))


def full(robot):
    """{kind: [files at full size, in the order of the model]}, cooked when they are not there yet."""
    work = f'{CACHE}/{robot}'
    os.makedirs(work, exist_ok=True)
    for f in os.listdir(OUT):                           # Volt and Viper were cooked like this from the start: nothing to do again
        if re.fullmatch(robot + r'_[cnoew]_[0-9a-f]{12}\.ktx2', f) and not os.path.exists(f'{work}/{f}'):
            b = open(f'{OUT}/{f}', 'rb').read()
            if f[len(robot) + 1] not in CUT or max(size(b)) == FULL:
                open(f'{work}/{f}', 'wb').write(b)
    pictures(robot, work)
    subprocess.run([f'{ROOT}/build/kbcook', 'model', f'{work}/{robot}.glb', f'{work}/{robot}.kbm', '--mode', 'xuastc6', '--quality', str(OWN.get(robot, QUALITY))], check=True, stdout=subprocess.DEVNULL)
    now = names(open(f'{work}/{robot}.kbm', 'rb').read(), robot)
    for f in os.listdir(work):                          # what no picture needs any more
        if f.endswith('.ktx2') and f not in now:
            os.remove(f'{work}/{f}')
    os.remove(f'{work}/{robot}.glb')
    return [f'{work}/{f}' for f in now]


def make(robot):
    src = source(robot)
    kbm = open(src, 'rb').read()
    was, new, files, late = names(kbm, robot), full(robot), {}, []
    kinds = lambda l: [os.path.basename(f)[len(robot) + 1] for f in l]
    if kinds(was) != kinds(new):
        sys.exit(f'{robot}: the model wants {kinds(was)}, the export has {kinds(new)}. Cook the robot itself first (its README).')
    for (old, at), path in zip(was.items(), new):
        ktx, kind = open(path, 'rb').read(), old[len(robot) + 1]
        name = lambda b, k: f'{robot}_{k}_{hashlib.sha256(b).hexdigest()[:12]}.ktx2'
        if kind in CUT and max(size(ktx)) == FULL:
            small, rest = cut(ktx)
            files[name(rest, f'late_{kind}')] = rest
            late.append([f'fighters/{name(small, kind)}', f'fighters/{name(rest, f"late_{kind}")}', len(rest)])
            ktx = small
        files[name(ktx, kind)] = ktx
        kbm = kbm[:at] + name(ktx, kind).encode() + kbm[at + len(old):]
    files[f'{robot}.kbm'] = kbm
    return files, late


def check(manifest, robots):
    bad = []
    for r in robots:
        if not os.path.exists(f'{OUT}/{r}.kbm'):
            continue
        used, late = set(names(open(f'{OUT}/{r}.kbm', 'rb').read(), r)), manifest.get('late', {}).get(r, [])
        there = {f for f in os.listdir(OUT) if re.fullmatch(r + r'(_late)?_[cnoew]_[0-9a-f]{12}\.ktx2', f)}
        want = used | {b.split('/')[1] for _, b, _ in late}
        bad += [f'{r}: {f} is missing' for f in want - there] + [f'{r}: nobody uses {f}' for f in there - want]
        bad += [f'{r}: {a} is not in the model' for a, _, _ in late if a.split('/')[1] not in used]
        for a, b, n in late:
            if {a.split('/')[1], b.split('/')[1]} <= there:
                s, l = (open(f'{ROOT}/assets/{x}', 'rb').read() for x in (a, b))
                if size(l) != tuple(2 * x for x in size(s)) or len(l) != n:
                    bad.append(f'{r}: {b} does not fit on {a}')
        if sorted(a.split('_')[-2] for a, _, _ in late) != sorted(CUT * 2):
            bad.append(f'{r}: {len(late)} full-size maps, expected {2 * len(CUT)}')
    return bad


def main(want, dry=False):
    path = f'{ROOT}/assets/manifest.json'
    manifest = json.load(open(path))
    for r in want:
        files, late = make(r)
        first = sum(len(b) for f, b in files.items() if '_late_' not in f)
        print(f'{r}: first {first / 1e6:.2f} MB, later {sum(n for *_, n in late) / 1e6:.2f} MB', flush=True)
        if dry:
            continue
        stamp = os.path.getmtime(source(r))
        for f, b in files.items():
            if not os.path.exists(f'{OUT}/{f}') or open(f'{OUT}/{f}', 'rb').read() != b:
                open(f'{OUT}/{f}', 'wb').write(b)
        os.utime(f'{OUT}/{r}.kbm', (stamp, stamp))      # as old as its source: tools/content.py then knows that nothing is new
        for f in os.listdir(OUT):
            if re.fullmatch(r + r'(_late)?_[cnoew]_[0-9a-f]{12}\.ktx2', f) and f not in files:
                os.remove(f'{OUT}/{f}')
        manifest.setdefault('late', {})[r] = late
        json.dump(manifest, open(path, 'w'), indent=1)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    if unknown := set(args) - set(ROBOTS):
        sys.exit(f'no such robot: {" ".join(unknown)}')
    if '--check' not in sys.argv:
        main(args or ROBOTS, '--dry' in sys.argv)
    bad = check(json.load(open(f'{ROOT}/assets/manifest.json')), args or ROBOTS) if '--dry' not in sys.argv else []
    print('\n'.join(bad) or 'assets/fighters: all maps fit')
    sys.exit(bool(bad))
