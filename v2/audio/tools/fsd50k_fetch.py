#!/usr/bin/env python3
"""Fetch single FSD50K clips from Zenodo without downloading the 24 GB archives.

The audio lives in split zip archives (z01..z05 + zip). A split zip is one byte
stream cut into equal volumes, so the central directory (in the last volume)
gives the volume and offset of every member, and HTTP Range reads get only the
bytes needed. Neighbouring members are read in one request.
robots.txt of zenodo.org allows /api/records/*/files and asks for a 10 s delay.

Faster: `mirror` takes the single wav files from the Hugging Face copy of the
data set and accepts a file only if size and CRC32 equal the entry in the central
directory of the Zenodo original, so every byte is proven to be the original.

usage: fsd50k_fetch.py WORKDIR index               read both central directories
       fsd50k_fetch.py WORKDIR mirror PICKS_FILE   fetch from the mirror, verified
       fsd50k_fetch.py WORKDIR get PICKS_FILE      fetch from Zenodo by range
"""
import json, os, struct, sys, time, urllib.request, zlib

REC = 'https://zenodo.org/api/records/4060432/files/%s/content'
VOL = 3221225472
SETS = {'dev': (['z01', 'z02', 'z03', 'z04', 'z05', 'zip'], 2306663327),
        'eval': (['z01', 'zip'], 3037675767)}
UA = {'User-Agent': 'Mozilla/5.0 (compatible; audio-library-builder/1.0)'}
DELAY = 10
_last = [0.0]


def rng(name, a, b):
    """Bytes a..b-1 of one volume."""
    for attempt in range(6):
        w = DELAY - (time.time() - _last[0])
        if w > 0:
            time.sleep(w)
        _last[0] = time.time()
        try:
            r = urllib.request.Request(REC % name, headers={**UA, 'Range': f'bytes={a}-{b - 1}'})
            with urllib.request.urlopen(r, timeout=180) as f:
                if f.status != 206:
                    raise IOError(f'status {f.status}, range ignored')
                d = f.read()
            if len(d) == b - a:
                return d
            raise IOError('short read')
        except Exception as e:
            print('retry', name, a, e, file=sys.stderr, flush=True)
            time.sleep(30 * (attempt + 1))
    raise SystemExit('giving up on ' + name)


def vname(s, i):
    return f'FSD50K.{s}_audio.{SETS[s][0][i]}'


def index(work):
    out = {}
    for s, (vols, last) in SETS.items():
        tail = rng(vname(s, len(vols) - 1), last - 70000, last)
        p = tail.rfind(b'PK\x05\x06')
        disk, cd_disk, n_here, n, size, off = struct.unpack('<HHHHII', tail[p + 4:p + 20])
        q = tail.rfind(b'PK\x06\x06')
        if q >= 0:                                   # zip64
            _, _, _, disk, cd_disk, n_here, n, size, off = struct.unpack('<QHHIIQQQQ', tail[q + 4:q + 56])
        if cd_disk != len(vols) - 1:
            raise SystemExit('central directory spans volumes')
        cd = rng(vname(s, cd_disk), off, off + size)
        i = 0
        while cd[i:i + 4] == b'PK\x01\x02':
            meth, = struct.unpack('<H', cd[i + 10:i + 12])
            crc, cs, us, nl, xl, cl, dk = struct.unpack('<IIIHHHH', cd[i + 16:i + 36])
            lo, = struct.unpack('<I', cd[i + 42:i + 46])
            name = cd[i + 46:i + 46 + nl].decode()
            x = cd[i + 46 + nl:i + 46 + nl + xl]
            while len(x) >= 4:                       # zip64 extra field
                t, l = struct.unpack('<HH', x[:4]); v = x[4:4 + l]; x = x[4 + l:]
                if t == 1:
                    if us == 0xffffffff: us, = struct.unpack('<Q', v[:8]); v = v[8:]
                    if cs == 0xffffffff: cs, = struct.unpack('<Q', v[:8]); v = v[8:]
                    if lo == 0xffffffff: lo, = struct.unpack('<Q', v[:8]); v = v[8:]
                    if dk == 0xffff: dk, = struct.unpack('<I', v[:4])
            if name.endswith('.wav'):
                out[os.path.basename(name)[:-4]] = [s, dk, lo, cs, us, meth, crc]
            i += 46 + nl + xl + cl
    json.dump(out, open(os.path.join(work, 'index.json'), 'w'))
    print(len(out), 'members')


def ids(f):
    """All numbers of a picks file ("category: id id ...") or of a plain id list."""
    out = []
    for l in open(f):
        if l.strip() and l[0] != '#':
            out += l.split(':')[-1].split()
    return list(dict.fromkeys(out))


MIRROR = 'https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/main/clips/%s/%s.wav'


def mirror(work, idsfile):
    ix = json.load(open(os.path.join(work, 'index.json')))
    os.makedirs(os.path.join(work, 'wav'), exist_ok=True)
    for k in ids(idsfile):
        out = os.path.join(work, 'wav', k + '.wav')
        if os.path.exists(out):
            continue
        if k not in ix:
            print('not in archive', k); continue
        s, _, _, _, us, _, crc = ix[k]
        for attempt in range(5):
            try:
                r = urllib.request.Request(MIRROR % (s, k), headers=UA)
                d = urllib.request.urlopen(r, timeout=60).read()
                break
            except Exception as e:
                print('retry', k, e, flush=True); time.sleep(15 * (attempt + 1))
        else:
            continue
        if len(d) != us or zlib.crc32(d) != crc:
            print('CRC mismatch', k); continue
        open(out, 'wb').write(d)
        print('ok', k, us, flush=True)
        time.sleep(0.4)


def get(work, idsfile):
    ix = json.load(open(os.path.join(work, 'index.json')))
    os.makedirs(os.path.join(work, 'wav'), exist_ok=True)
    want = [k for k in ids(idsfile) if not os.path.exists(os.path.join(work, 'wav', k + '.wav'))]
    miss = [k for k in want if k not in ix]
    if miss:
        print('not in archive:', miss)
    items = sorted((ix[k][0], ix[k][1] * VOL + ix[k][2], k) for k in want if k in ix)
    groups = []
    for s, pos, k in items:                          # merge when the gap is under 4 MB
        end = pos + 30 + 400 + ix[k][3]
        if groups and groups[-1][0] == s and pos - groups[-1][2] < 4 << 20 and end - groups[-1][1] < 64 << 20:
            groups[-1][2] = max(end, groups[-1][2]); groups[-1][3].append((pos, k))
        else:
            groups.append([s, pos, end, [(pos, k)]])
    print(len(items), 'clips in', len(groups), 'requests,', sum(g[2] - g[1] for g in groups) >> 20, 'MB', flush=True)
    for s, a, b, ks in groups:
        nv, last = len(SETS[s][0]), SETS[s][1]
        b = min(b, (nv - 1) * VOL + last)
        buf = b''
        p = a
        while p < b:
            v = p // VOL
            e = min(b, (v + 1) * VOL)
            buf += rng(vname(s, v), p - v * VOL, e - v * VOL)
            p = e
        for pos, k in ks:
            h = buf[pos - a:]
            if h[:4] != b'PK\x03\x04':
                print('bad header', k); continue
            nl, xl = struct.unpack('<HH', h[26:30])
            _, _, _, cs, us, meth, crc = ix[k]
            raw = h[30 + nl + xl:30 + nl + xl + cs]
            d = zlib.decompress(raw, -15) if meth == 8 else raw
            if len(d) != us or zlib.crc32(d) != crc:
                print('CRC mismatch', k); continue
            open(os.path.join(work, 'wav', k + '.wav'), 'wb').write(d)
            print('ok', k, us, flush=True)


if __name__ == '__main__':
    if sys.argv[2] == 'index':
        index(sys.argv[1])
    elif sys.argv[2] == 'mirror':
        mirror(sys.argv[1], sys.argv[3])
    else:
        get(sys.argv[1], sys.argv[3])
