"""All finished robots as black shapes at fight size, same scale, to see whether each one is known by its outline.
    python3 silhouettes.py OUT.jpg PIXELS_PER_VOLT ROBOTS_DIR name...      (rest pose, three-quarter and side)"""
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw
import sheet
out, px, root, names = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4:]
SS, W = 4, 1.24
sc = px / 1.80 * SS; rows = []
for az in (-38, -90):
    a = math.radians(az); r = np.array([-math.sin(a), math.cos(a), 0]); f = np.array([-math.cos(a), -math.sin(a), 0]); r = np.cross(f, (0, 0, 1.)); row = []
    for n in names:
        J, parts = sheet.load(f'{root}/{n}/export/{n}.glb'); w, h = int(px * W * SS), int(px * 1.42 * SS); im = Image.new('L', (w, h), 235); d = ImageDraw.Draw(im)
        for P, N, ji, wt, t, c, nm in parts:
            if 'wound' in nm or 'cap_' in nm: continue
            x = P @ r * sc + w / 2; y = h - 14 * SS - P[:, 2] * sc
            for i in np.asarray(t).reshape(-1, 3):
                d.polygon([(x[k], y[k]) for k in i], fill=18)
        row.append(im.resize((w // SS, h // SS), Image.LANCZOS))
    rows.append(row)
w, h = rows[0][0].size; S = Image.new('L', (w * len(names), h * 2), 235)
for j, row in enumerate(rows):
    for i, im in enumerate(row): S.paste(im, (i * w, j * h))
S.save(out, quality=92); print(S.size)
