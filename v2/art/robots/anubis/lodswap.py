"""Copy of a .kbm that draws LOD n as the camera model, to compare the LODs in the running engine at fight distance.
    python3 lodswap.py IN.kbm OUT.kbm 1|2"""
import struct
import sys
a, b, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
d = bytearray(open(a, 'rb').read())
off, size, count, raw = struct.unpack_from('<4I', d, 92)                         # ModelHeader.prims
st = size // count
t = [0, 0, 0]
for i in range(count):
    o = off + i * st + 20                                                         # Prim.lod
    l = [struct.unpack_from('<2I', d, o + 8 * k) for k in range(3)]
    t = [x + y[1] // 3 for x, y in zip(t, l)]
    struct.pack_into('<2I', d, o, *l[n])
open(b, 'wb').write(d)
print('prims', count, 'stride', st, 'triangles per LOD', t)
