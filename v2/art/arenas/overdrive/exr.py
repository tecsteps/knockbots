"""Uncompressed float EXR, just enough for the cooker."""
import struct, numpy as np
def write(path, a):
    h, w = a.shape[:2]; at = lambda n, t, d: n.encode() + b'\0' + t.encode() + b'\0' + struct.pack('<i', len(d)) + d
    ch = b''.join(c.encode() + b'\0' + struct.pack('<iiii', 2, 0, 1, 1) for c in 'BGR') + b'\0'; box = struct.pack('<iiii', 0, 0, w - 1, h - 1)
    H = struct.pack('<ii', 20000630, 2) + at('channels', 'chlist', ch) + at('compression', 'compression', b'\0') + at('dataWindow', 'box2i', box) + at('displayWindow', 'box2i', box) + at('lineOrder', 'lineOrder', b'\0') + at('pixelAspectRatio', 'float', struct.pack('<f', 1)) + at('screenWindowCenter', 'v2f', struct.pack('<ff', 0, 0)) + at('screenWindowWidth', 'float', struct.pack('<f', 1)) + b'\0'
    n = w * 12; off = len(H) + 8 * h; rows = a[..., :3][..., ::-1].astype('<f4').transpose(0, 2, 1)
    with open(path, 'wb') as f:
        f.write(H); f.write(struct.pack(f'<{h}Q', *[off + y * (n + 8) for y in range(h)]))
        for y in range(h): f.write(struct.pack('<ii', y, n)); f.write(rows[y].tobytes())
