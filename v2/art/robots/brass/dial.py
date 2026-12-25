"""Prints the scale of the pressure gauge into dial.npy (ink, red zone). System python with Pillow: python3 dial.py"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
N, R = 1160, 512
c = N / 2
ink, red = Image.new('L', (N, N), 0), Image.new('L', (N, N), 0)
d, e = ImageDraw.Draw(ink), ImageDraw.Draw(red)
P = lambda a, q: (c - q * R * math.sin(math.radians(a)), c - q * R * math.cos(math.radians(a)))
for i in range(41):
    a, m = 132 - 264 * i / 40, i % 8 == 0
    d.line([P(a, .90), P(a, .73 if m else .81)], fill=255, width=17 if m else 8)
font = lambda s: ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Narrow Bold.ttf', s)
for i, s in enumerate(('0', '4', '8', '12', '16')):
    d.text(P(132 - 66 * i, .565), s, font=font(118), fill=255, anchor='mm')
d.text((c, c + .40 * R), 'ATM', font=font(62), fill=200, anchor='mm')
e.arc([c - .965 * R] * 2 + [c + .965 * R] * 2, start=-90 - 132 + 264 * .74, end=-90 + 132, fill=255, width=36)
np.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dial.npy'), np.asarray(Image.merge('RGB', (ink, red, red)).resize((464, 464), Image.LANCZOS))[..., :2])
