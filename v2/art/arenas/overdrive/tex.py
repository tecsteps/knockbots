#!/usr/bin/env python3
"""Surfaces of the hall, all by numpy: the fight slab (unique, 18 x 15.6 m), formwork concrete (tile 2.4 m), sheet metal of the crowd (tile .8 m),
speaker cabinet (tile 1 m).     tex.py OUT_DIR"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter as blur, distance_transform_edt as dist
out = sys.argv[1]; os.makedirs(out, exist_ok=True); R = np.random.default_rng(55); FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../ui/app/fonts/archivo.woff2')
def fbm(h, w, beta=1.8, lo=1, wrap=True):      # tileable cloud noise, 0..1
    fy, fx = np.fft.fftfreq(h) * h, np.fft.rfftfreq(w) * w; f = np.hypot(fy[:, None], fx[None]); a = np.where(f >= lo, 1 / np.maximum(f, 1) ** beta, 0); x = np.fft.irfft2(a * np.exp(2j * np.pi * R.random(a.shape)), (h, w)); lo_, hi = np.percentile(x, (1, 99)); return np.clip((x - lo_) / (hi - lo_), 0, 1)
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def save(n, base, rough, metal, height, px, ao=None):      # height in metres, px metres per pixel
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / (2 * px); dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / (2 * px); N = np.stack([-dx, dy, np.ones_like(dx)], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True)
    ao = np.clip(1 - np.maximum(blur(height, 6, mode='wrap') - height, 0) * 60, .3, 1) if ao is None else ao; b = np.clip(base, 0, 1); srgb = np.where(b < .0031308, b * 12.92, 1.055 * np.maximum(b, 1e-6) ** (1 / 2.4) - .055); s8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype('u1')
    Image.fromarray(s8(srgb)).save(f'{out}/{n}_base.png'); Image.fromarray(s8(N * .5 + .5)).save(f'{out}/{n}_normal.png'); Image.fromarray(s8(np.stack([ao, np.broadcast_to(rough, ao.shape), np.broadcast_to(metal, ao.shape)], -1))).save(f'{out}/{n}_orm.png'); print(n, base.shape[:2], 'mean', b.mean().round(3))
def cracks(h, w, n, long=.35):
    im = Image.new('L', (w, h)); d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y, a = R.random() * w, R.random() * h, R.random() * 6.28
        for _ in range(int(long * w / 9 * R.uniform(.3, 1))): a += R.normal() * .35; q = (x + 9 * np.cos(a), y + 9 * np.sin(a)); d.line([(x, y), q], fill=255, width=1 + (R.random() < .2)); x, y = q
    return np.asarray(im) / 255.
# --------------------------------------------------------------------- the slab: poured fields, joints, tyre marks, a worn stencil, hazard edge
W, H = 2304, 2048; px = 18 / W; X, Z = np.meshgrid((np.arange(W) + .5) * px - 9, (np.arange(H) + .5) / H * 15.6 - 3.6); c = fbm(H, W, 1.5, 2); f = fbm(H, W, .8, 20); big = fbm(H, W, 2.4, 1)
g = .066 + .034 * c + .018 * (f - .5) + .03 * (big - .5); rough = .40 + .20 * f - .14 * big; ht = .0009 * f + .0016 * c
jx = np.abs((X + 1.5) % 3 - 1.5); jz = np.abs((Z + 3.6) % 3.12 - 1.56); jx = 1.5 - jx; jz = 1.56 - jz; j = np.minimum(jx, jz); joint = 1 - step(.004, .011, j); ht -= .005 * joint; g *= 1 - .6 * joint; g *= 1 - .22 * (1 - step(.0, .09, j)) * f; field = np.floor((X + 1.5) / 3) * 7.13 + np.floor((Z + 3.6) / 3.12) * 3.77; g *= .90 + .2 * ((np.sin(field * 12.9) * 43758.5) % 1)
cr = blur(cracks(H, W, 26), .7); ht -= .002 * cr; g *= 1 - .55 * np.clip(cr * 1.6, 0, 1)
for _ in range(26):          # curved black tracks of heavy machines
    x0, z0, r = R.uniform(-8, 8), R.uniform(-3, 9), R.uniform(1.5, 9); d = np.abs(np.hypot(X - x0, Z - z0) - r); a = np.arctan2(Z - z0, X - x0); a0 = R.uniform(-3, 3); arc = step(1.1 * R.uniform(.3, 1), 0, np.abs((a - a0 + np.pi) % (2 * np.pi) - np.pi)); m = (1 - step(.05, .085, d)) * arc * step(.25, .7, f + .3 * (np.sin(a * r * 60) > 0)); g *= 1 - .42 * m; rough = rough - .10 * m
oil = step(.58, .70, fbm(H, W, 2.0, 5) * .75 + .25 * c); g *= 1 - .45 * oil; rough = rough * (1 - .72 * oil)
im = Image.new('L', (W, H)); d = ImageDraw.Draw(im); font = ImageFont.truetype(FONT, 330)
try: font.set_variation_by_axes([900, 100])
except Exception: pass
d.text((W / 2, (-1.35 + 3.6) / 15.6 * H), 'OVERDRIVE', font=font, fill=255, anchor='mm'); ink = np.asarray(im) / 255.; ink = ink * step(.36, .56, f * .55 + c * .6); base = np.repeat(g[..., None], 3, 2); base = base * (1 - .32 * ink[..., None]) + np.array((.30, .295, .27)) * .32 * ink[..., None]
edge = (Z < -3.0) & (Z > -3.42); st = (((X + Z) / .42) % 1 < .5); worn = step(.28, .48, f * .6 + c * .55); hz = np.where(st[..., None], (.52, .27, .018), (.016, .016, .017)); k = (edge * worn * .9)[..., None]; base = base * (1 - k) + hz * k; rough = rough * (1 - k[..., 0]) + .45 * k[..., 0]
save('floor', base * .72, np.clip(rough, .08, .9), 0., ht, px)
# --------------------------------------------------------------------- formwork: 1.2 x 2.4 m boards, tie holes, drips
N = 1024; px = 2.4 / N; U, Y = np.meshgrid((np.arange(N) + .5) * px, (np.arange(N) + .5) * px); c, f, big = fbm(N, N, 1.6, 2), fbm(N, N, .8, 16), fbm(N, N, 2.2, 1); j = np.minimum(np.minimum(U % 1.2, 1.2 - U % 1.2), np.minimum(Y, 2.4 - Y)); joint = 1 - step(.003, .010, j)
hole = np.minimum.reduce([np.hypot((U % 1.2) - a, (Y % 1.2) - b) for a in (.3, .9) for b in (.3, .9)]); h_ = 1 - step(.012, .017, hole); ht = .0006 * f + .0012 * c - .004 * joint - .02 * h_; drip = blur(np.repeat(R.random((1, N)) ** 6, N, 0) * fbm(N, N, 2., 2), (30, 1.2), mode='wrap'); drip /= drip.max()
g = (.115 + .05 * c + .03 * (big - .5)) * (1 - .45 * joint) * (1 - .8 * h_) * (1 - .45 * drip); g *= np.where((U < 1.2), 1, .90); save('concrete', np.repeat(g[..., None], 3, 2) * (1.02, 1, .97), .66 + .2 * f, 0., ht, px)
# --------------------------------------------------------------------- sheet metal for the crowd (takes the paint of the machine). Every box of a body has the corner of the tile in the
# middle of its faces: there sits the chest plate with vents and a number. The hall is dark, so seams, rubbed edges and stencils carry far more contrast than real paint has.
N = 1024; px = .8 / N; U, Y = np.meshgrid((np.arange(N) + .5) * px, (np.arange(N) + .5) * px); c, f = fbm(N, N, 1.6, 3), fbm(N, N, .7, 20); ht = np.zeros((N, N)); dark = np.zeros((N, N)); bare = np.zeros((N, N)); tone = np.full((N, N), .20)
off = lambda a, m: (a - m + .4) % .8 - .4
def rect(x, y, w, h): return np.maximum(np.abs(off(U, x)) - w / 2, np.abs(off(Y, y)) - h / 2)
def stencil(x, y, t, size, k=1.):
    im = Image.new('L', (N, N)); d = ImageDraw.Draw(im); fo = ImageFont.truetype(FONT, int(size / px))
    try: fo.set_variation_by_axes([900, 100])
    except Exception: pass
    d.text((N / 2, N / 2), t, font=fo, fill=255, anchor='mm'); return k * np.roll(np.asarray(im) / 255., (int(y / px) - N // 2, int(x / px) - N // 2), (0, 1))
for x, y, w, h, t in ((0, 0, .32, .28, .50), (.4, 0, .44, .28, .36), (0, .4, .32, .48, .38), (.30, .4, .22, .48, .55), (.52, .4, .18, .48, .30)):
    q = rect(x, y, w, h); tone = np.where(q < 0, t, tone); a = np.abs(q); s = 1 - step(.0016, .0036, a); ht -= .0030 * s; dark = np.maximum(dark, s * .92); bare = np.maximum(bare, step(.0115, .0035, -q) * (q < -.003) * step(.46, .66, f * .5 + c * .6))      # rubbed down to the metal along the edges
    for b in (-1, 1):
        for d_ in (-1, 0, 1):
            r = np.hypot(off(U, x + b * (w / 2 - .022)), off(Y, y + d_ * (h / 2 - .022))); ht += .0022 * (1 - step(.0050, .0078, r)); bare = np.maximum(bare, .8 * (1 - step(.0052, .0066, r))); dark = np.maximum(dark, .75 * ((r > .0068) & (r < .0115)))
for x, y, w, h in ((0, .062, .20, .090), (.30, .53, .13, .12), (.44, -.045, .22, .06)):      # vents
    q = rect(x, y, w, h); v = (q < 0) * ((off(Y, y) / .020) % 1 < .52); v = blur(v.astype(float), .9, mode='wrap'); ht -= .005 * v; dark = np.maximum(dark, .95 * v); lip = blur(((q < 0) * ((off(Y, y) / .020) % 1 > .84)).astype(float), .7, mode='wrap'); bare = np.maximum(bare, .7 * lip)
q = rect(.52, .30, .10, .16); dark = np.maximum(dark, .8 * (1 - step(.0014, .0032, np.abs(q)))); q = rect(.52, .30, .012, .09); ht += .004 * (1 - step(0, .003, q)); bare = np.maximum(bare, .8 * (q < 0))      # hatch with a grip
chip = step(.755, .79, f * .50 + c * .60); scratch = blur(cracks(N, N, 60, .10), .6, mode='wrap'); scratch = np.clip(scratch * 2.2, 0, 1) * step(.35, .6, c); worn = step(.30, .46, f * .6 + c * .55)
white = np.maximum.reduce([stencil(-.055, -.062, '07', .105), stencil(.30, .22, 'KB', .075), stencil(.40, .070, 'LOUD', .060), stencil(.52, .50, 'IV', .075)]) * worn; band = ((np.abs(off(Y, -.105)) < .016) & (np.abs(off(U, .4)) < .20)) * worn; chev = (rect(0, .585, .26, .035) < 0) * worn; stripe = ((off(U, 0) + off(Y, 0)) / .040) % 1 < .5
g = tone * (.66 + .62 * c) * (1 - .5 * blur(dark, 5, mode='wrap')); b = np.repeat(g[..., None], 3, 2); b = b * (1 - white[..., None]) + np.array((1., .97, .90)) * white[..., None]; b = b * (1 - band[..., None]) + np.array((1., .42, .06)) * band[..., None]; b = np.where((chev > .5)[..., None], np.where(stripe[..., None], (1., .62, .08), (.05, .05, .05)), b)
metal = np.clip(np.maximum.reduce([bare, chip * .9, scratch * .8]), 0, 1); b = b * (1 - metal[..., None]) + np.array((1., .97, .92)) * metal[..., None]; b *= (1 - dark)[..., None]
save('mob', b, .52 + .22 * f - .30 * metal, .10 + .85 * metal, ht - .0004 * chip, px)
# --------------------------------------------------------------------- eyes of the crowd, light only: left a round lamp behind glass, right a lit window. Bright in the middle, fading to the rim.
n = 128; v, u = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1; r = np.hypot(u, v); k = .95 * np.exp(-(r / .42) ** 2) + .30 * step(.86, .60, r) + .22 * np.exp(-((r - .80) / .05) ** 2); k *= step(1., .90, r) * (.90 + .10 * np.cos(r * 34)); k = np.maximum(k, .5 * np.exp(-(((u + .36) / .16) ** 2 + ((v + .44) / .10) ** 2)))
q = np.maximum(np.abs(u), np.abs(v)); w = (.16 + .84 * np.exp(-(np.abs(u) / .85) ** 3 - (np.abs(v) / .62) ** 2)) * step(1., .86, q); e = np.clip(np.concatenate([k, w], 1), 0, 1); Image.fromarray((np.repeat(np.where(e < .0031308, e * 12.92, 1.055 * np.maximum(e, 1e-6) ** (1 / 2.4) - .055)[..., None], 3, 2) * 255 + .5).astype('u1')).save(f'{out}/eye_emissive.png')
# --------------------------------------------------------------------- paper on the walls: seven posters, a hazard band, a hall sign, a rust stain (cells: CELL in hall.py)
W, H = 1024, 1024; im = Image.new('RGB', (W, H), (40, 40, 42)); d = ImageDraw.Draw(im)
def fnt(s, w=900):
    f = ImageFont.truetype(FONT, s)
    try: f.set_variation_by_axes([w, 100])
    except Exception: pass
    return f
def text(x, y, t, s, c, w=236):          # as large as the width allows
    while s > 8 and d.textlength(t, font=fnt(s)) > w: s -= 2
    d.text((x, y), t, font=fnt(s), fill=c, anchor='mm')
def cell(i, bg): x, y = (i % 4) * 256, i // 4 * 512; d.rectangle((x, y, x + 255, y + 511), fill=bg); return x, y
INK, PAPER = (18, 18, 20), (226, 218, 200)
x, y = cell(0, (232, 74, 34)); [d.ellipse((x + 128 - r, y + 230 - r, x + 128 + r, y + 230 + r), outline=INK, width=9) for r in range(20, 118, 19)]; text(x + 128, y + 62, 'OVERDRIVE', 80, PAPER); text(x + 128, y + 400, '132 BPM', 80, INK); text(x + 128, y + 462, 'ALL NIGHT  HALL 5', 30, PAPER)
x, y = cell(1, PAPER); d.rounded_rectangle((x + 58, y + 130, x + 198, y + 270), 26, fill=INK); d.ellipse((x + 84, y + 172, x + 118, y + 206), fill=(240, 190, 30)); d.ellipse((x + 138, y + 172, x + 172, y + 206), fill=(240, 190, 30)); d.rectangle((x + 92, y + 232, x + 164, y + 242), fill=PAPER); d.line((x + 128, y + 130, x + 128, y + 96), fill=INK, width=8); d.ellipse((x + 116, y + 80, x + 140, y + 104), fill=(210, 50, 30)); text(x + 128, y + 44, 'MACHINES', 60, INK); text(x + 128, y + 330, 'DANCE', 90, (210, 50, 30)); text(x + 128, y + 408, 'TOO', 90, INK); text(x + 128, y + 474, 'DOORS 23:00', 28, INK)
x, y = cell(2, (24, 60, 128)); [d.rectangle((x, y + 90 + 26 * k, x + 40 + int(200 * abs(np.sin(k * 1.3))), y + 104 + 26 * k), fill=(240, 196, 40) if k % 3 else PAPER) for k in range(11)]; text(x + 128, y + 48, 'LOUDER', 80, PAPER); text(x + 128, y + 428, 'SOUND SYSTEM', 60, PAPER); text(x + 128, y + 474, '96 000 WATT', 30, (240, 196, 40))
x, y = cell(3, (240, 190, 34)); [d.polygon([(x + a, y + 120), (x + a + 34, y + 120), (x + a - 46, y + 330), (x + a - 80, y + 330)], fill=INK) for a in range(60, 330, 68)]; d.rectangle((x, y, x + 255, y + 110), fill=(240, 190, 34)); text(x + 128, y + 58, 'NO BRAKES', 70, INK); text(x + 128, y + 390, 'KNOCKBOTS', 70, INK); text(x + 128, y + 452, 'LIVE IN THE PIT', 34, INK)
x, y = cell(4, (20, 20, 24)); [d.arc((x + 30, y + 110 + 14 * k, x + 226, y + 306 + 14 * k), 200, 340, fill=(226, 40, 120), width=6) for k in range(12)]; text(x + 128, y + 60, 'BASS', 110, PAPER); text(x + 128, y + 420, 'FEEDS US', 70, (226, 40, 120)); text(x + 128, y + 478, 'EVERY FRIDAY', 28, PAPER)
x, y = cell(5, (20, 110, 104)); d.ellipse((x + 38, y + 118, x + 218, y + 298), fill=PAPER); d.pieslice((x + 38, y + 118, x + 218, y + 298), 300, 60, fill=INK); d.ellipse((x + 104, y + 184, x + 152, y + 232), fill=(232, 74, 34)); text(x + 128, y + 60, 'SPIN', 100, PAPER); text(x + 128, y + 370, 'FOUR ARMS', 60, PAPER); text(x + 128, y + 428, 'ONE DESK', 60, INK); text(x + 128, y + 478, 'HOUSE DJ: UNIT 4', 26, PAPER)
x, y = cell(6, (196, 34, 28)); d.polygon([(x + 150, y + 96), (x + 66, y + 250), (x + 122, y + 250), (x + 96, y + 372), (x + 194, y + 200), (x + 134, y + 200)], fill=PAPER); text(x + 128, y + 50, 'RECHARGE', 70, PAPER); text(x + 128, y + 420, 'AT THE BAR', 50, INK); text(x + 128, y + 470, 'FREE VOLTS TILL 1', 28, PAPER)
im = np.asarray(im).astype(float) / 255; im = np.where(im < .04045, im / 12.92, ((im + .055) / 1.055) ** 2.4)
g, f2 = fbm(H, W, 1.5, 3), fbm(H, W, .8, 24); V_, U_ = np.mgrid[0:H, 0:W]; fold = 1 - .35 * np.exp(-((U_ % 256 - 128) / 1.6) ** 2) - .35 * np.exp(-((V_ % 512 - 256) / 1.6) ** 2); lost = step(.70, .76, g * .7 + f2 * .3 + .16 * np.exp(-np.minimum(U_ % 256, 255 - U_ % 256) / 14.)); im = im * (fold * (.62 + .5 * g))[..., None]; im = im * (1 - lost[..., None]) + (.10 * (.7 + .6 * f2))[..., None] * lost[..., None]
sub = np.s_[512:640, 768:1024]; s_ = ((U_ + V_) / 64) % 1 < .5; wear = step(.40, .56, f2 * .5 + g * .6); im[sub] = np.where(s_[sub][..., None], (.62, .33, .02), (.018, .018, .02)) * wear[sub][..., None] + .09 * (1 - wear[sub][..., None])
b = Image.new('L', (256, 128)); q = ImageDraw.Draw(b); q.text((128, 64), 'HALL 5', font=fnt(74), fill=255, anchor='mm'); q.rectangle((3, 3, 252, 124), outline=255, width=4); k = (np.asarray(b) / 255. * wear[640:768, 768:1024])[..., None]; im[640:768, 768:1024] = .085 * (1 - k) + np.array((.62, .60, .54)) * k
yy, xx = np.mgrid[0:256, 0:256] / 256.; r_ = np.clip((1 - yy) * (.4 + .9 * f2[768:, 768:]) * np.sin(np.pi * xx) ** .7 * 1.3, 0, 1)[..., None]; im[768:, 768:] = .10 * (1 - r_) + np.array((.16, .062, .022)) * r_
save('poster', im, .62 + .3 * f2, 0., -.0006 * lost, .002)
print('done')
