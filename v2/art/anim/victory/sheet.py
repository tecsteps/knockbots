"""Contact sheets of victory moves, straight from the solver, on Volt's real model (tools/look.py).
   python3 sheet.py OUT.jpg MOVE [--every 6] [--from 0] [--to N] [--yaw 0] [--zoom 1] [--cols 8] [--lost L|R]
--yaw turns the camera round him (degrees, as the game does after a win); --close: only the upper body."""
import argparse
import math
import sys
import importlib
import os
importlib.import_module(os.environ.get('KB_BODY', 'volt'))            # KB_BODY=<robot>: his moves
import base as B
import numpy as np
import look
import preview as PV
from PIL import Image, ImageDraw, ImageFont

a = argparse.ArgumentParser(); a.add_argument('out'); a.add_argument('move'); a.add_argument('--every', type=int, default=8); a.add_argument('--frames', default=''); a.add_argument('--to', type=int, default=0); a.add_argument('--start', type=int, default=0)
a.add_argument('--yaw', type=float, default=0); a.add_argument('--cols', type=int, default=8); a.add_argument('--close', action='store_true'); a.add_argument('--foe', action='store_true'); a.add_argument('--w', type=int, default=230)
a = a.parse_args(); c, s = B.solved(a.move); N = a.to or c.n; F = [int(x) for x in a.frames.split(',')] if a.frames else [*range(a.start, N, a.every), N]
w, h = a.w, round(a.w * (1.0 if a.close else 1.45)); ppm = a.w / (1.15 if a.close else 1.75); eye, pitch = PV.gamecam(-.9, .9); y = math.radians(a.yaw); D = B.S.rz(a.yaw)
eye = (0, -7.0, eye[2] if not a.close else 2.0); pitch = pitch if not a.close else -.08; cells = []
for f in F:
    M = PV.skin(s['G'][f], s['X'][f]).reshape(-1, 3, 4).astype(float); M = np.einsum('ij,njk->nik', B.S.rz(-a.yaw), M).reshape(-1, 12); cells.append((eye, pitch, (0, 0, 1.42 if a.close else 1.16), ppm, [('volt', M.astype('f4'), None, '')]))
r = look.render(cells, w, h); C = min(a.cols, len(F)); R = -(-len(F) // C); im = Image.new('RGB', (C * (w + 2), R * (h + 2)), (12, 13, 16)); d = ImageDraw.Draw(im); ft = ImageFont.truetype(PV.FONT, 14)
for i, f in enumerate(F):
    x, y = i % C * (w + 2), i // C * (h + 2); im.paste(Image.fromarray(r[i]), (x, y)); d.rectangle((x, y, x + 46, y + 18), fill=(12, 13, 16)); d.text((x + 4, y + 1), f'{f / 30:.1f}s', fill=(255, 255, 255), font=ft)
im.save(a.out, quality=90)
