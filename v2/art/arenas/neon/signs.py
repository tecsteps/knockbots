"""City sign atlas: neon, light boxes, LED walls, plain light swatches. All names are invented.

    python3 signs.py OUT_DIR

signs_e.png (emission, sRGB, times "strength"), signs_bc.png (housing colour), signs.json: cells
{name: [u0, v0, u1, v1, width/height]}, v up. Swatches are flat colours for tubes, lamps and LEDs.
"""
import json
import math
import os
import subprocess
import sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

OUT = sys.argv[1]
PLAN = '--plan' in sys.argv                               # dry run on a large sheet: collects the sizes, so that the real run can pack big cells first
N, STRENGTH = 5120 if PLAN else 2048, 9.0
F = '/System/Library/Fonts/'
JP = lambda s, w=8: ImageFont.truetype(F + f'ヒラギノ角ゴシック W{w}.ttc', s)
MIN = lambda s: ImageFont.truetype(F + 'ヒラギノ明朝 ProN.ttc', s, index=1)
COND = lambda s, i=0: ImageFont.truetype(F + 'Avenir Next Condensed.ttc', s, index=i)
WIDE = lambda s: ImageFont.truetype(F + 'Avenir Next.ttc', s, index=8)
E = np.zeros((N, N, 3), 'f4')                              # linear, 1 = STRENGTH
C = np.full((N, N, 3), .03, 'f4')
cells = {}
free = [(0, 0, N, N)]
sizes, slots = {}, {}
G = 6                                                      # gutter


def place(name, w, h):
    sizes[name] = w, h
    x, y = slots.get(name) or fit(name, w, h)
    cells[name] = [round(q, 6) for q in ((x + .5) / N, 1 - (y + h - .5) / N, (x + w - .5) / N, 1 - (y + .5) / N, w / h)]
    return slice(y, y + h), slice(x, x + w)


def fit(name, w, h):
    """Free rectangle with the tightest fit (max-rects)."""
    W, H = w + G, h + G
    best = min(((min(fw - W, fh - H), fy, fx) for fx, fy, fw, fh in free if fw >= W and fh >= H), default=None)
    assert best, name + ' does not fit'
    x, y = best[2], best[1]
    out = []
    for fx, fy, fw, fh in free:
        if x >= fx + fw or x + W <= fx or y >= fy + fh or y + H <= fy:
            out.append((fx, fy, fw, fh))
            continue
        out += [(fx, fy, x - fx, fh)] if x > fx else []
        out += [(x + W, fy, fx + fw - x - W, fh)] if x + W < fx + fw else []
        out += [(fx, fy, fw, y - fy)] if y > fy else []
        out += [(fx, y + H, fw, fy + fh - y - H)] if y + H < fy + fh else []
    free[:] = [a for i, a in enumerate(out) if a not in out[:i] and not any(b != a and b[0] <= a[0] and b[1] <= a[1] and b[0] + b[2] >= a[0] + a[2] and b[1] + b[3] >= a[1] + a[3] for b in out)]
    return x, y


if not PLAN:
    subprocess.run([sys.executable, __file__, OUT, '--plan'], check=True)
    todo = json.load(open(f'{OUT}/_plan.json'))
    os.remove(f'{OUT}/_plan.json')
    print('atlas fill', round(sum((w + G) * (h + G) for w, h in todo.values()) / N ** 2, 3))
    for t in range(400):                                   # shuffle the order a little until everything fits
        r = np.random.default_rng(t)
        free[:] = [(0, 0, N, N)]
        slots.clear()
        try:
            for k, (w, h) in sorted(todo.items(), key=lambda q: -max(q[1]) * r.uniform(1 - .002 * t, 1)):
                slots[k] = fit(k, w, h)
            break
        except AssertionError as e:
            if t == 399:
                raise


def mask(w, h, draw):
    im = Image.new('L', (w * 2, h * 2))
    draw(ImageDraw.Draw(im), 2)
    return im.resize((w, h), Image.LANCZOS)


def arr(im):
    return np.asarray(im, 'f4')[..., None] / 255


def col(*c):
    return np.array(c, 'f4')


def neon(name, w, h, layers, back=(.02, .021, .024), frame=True, k0=1.0):
    """layers: [(draw function(d, s, width), colour, tube px)]. White-hot core, coloured skin, spill on the backing."""
    w, h = round(w * k0), round(h * k0)
    s = place(name, w, h)
    e, c = np.zeros((h, w, 3), 'f4'), np.zeros((h, w, 3), 'f4') + col(*back)
    for draw, tint, t in layers:
        t = col(*tint)
        fat = mask(w, h, lambda d, s: draw(d, s * k0, 1.0))
        skin = fat.filter(ImageFilter.GaussianBlur(.8))
        core = fat.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.7))
        g1, g2 = fat.filter(ImageFilter.GaussianBlur(5)), fat.filter(ImageFilter.GaussianBlur(20))
        e += arr(skin) * t * .34 + arr(core) * (t * .5 + .10) * .34 + arr(g1) * t * .050 + arr(g2) * t * .035
    if frame:
        d = mask(w, h, lambda d, s: d.rectangle([0, 0, w * s - 1, h * s - 1], outline=255, width=int(5 * s)))
        c = c * (1 - arr(d)) + .10 * arr(d)
        e *= 1 - arr(d)
    E[s], C[s] = e, c


def stroke_text(xy, text, font, width, anchor='mm', spacing=4):
    """Outline lettering, as bent tube."""
    def f(d, s, k):
        ft = font.font_variant(size=int(font.size * s))
        d.multiline_text((xy[0] * s, xy[1] * s), text, 0, ft, anchor=anchor, stroke_width=int(width * s), stroke_fill=255, align='center', spacing=spacing * s)
        im = Image.new('L', d.im.size)
        ImageDraw.Draw(im).multiline_text((xy[0] * s, xy[1] * s), text, 255, ft, anchor=anchor, align='center', spacing=spacing * s)
        d.bitmap((0, 0), im, 0)
    return f


def fill_text(xy, text, font, anchor='mm', spacing=4):
    return lambda d, s, k: d.multiline_text((xy[0] * s, xy[1] * s), text, 255, font.font_variant(size=int(font.size * s)), anchor=anchor, align='center', spacing=spacing * s)


def box(name, w, h, bg, items, uneven=.56, seed=0, frame=.07, level=1.0, k0=1.0):      # k0: drawn smaller than designed, for signs far away
    """Back-lit acrylic in a folded frame: fluorescent tubes burn through as soft bands, one is tired,
    the light falls off to the rim and dirt sits along the lower edge."""
    w, h = round(w * k0), round(h * k0)
    s = place(name, w, h)
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype('f4')
    long = h > w
    p, L, t = (x, w, y / h) if long else (y, h, x / w)                 # tubes run along the long side
    k = max(2, round(L / 62))
    tubes = sum(np.exp(-((p / L - (i + .5) / k) * k / .30) ** 2) * (r.uniform(.80, 1.12) if i != seed % k else .62) * (1 - .35 * step01(t, r.uniform(.86, .97), 1) - .35 * step01(1 - t, r.uniform(.86, .97), 1)) for i in range(k))
    e0 = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    rim = 1 - .70 * np.exp(-e0 / 10) - .30 * np.exp(-e0 / 36)
    grime = 1 - .30 * step01(y / h, .80, 1) * (.6 + .4 * np.sin(x * .21 + 3 * np.sin(x * .07))) - .10 * step01(np.sin(x * .33) * np.sin(x * .049 + seed), .5, 1)
    v = (1 - uneven + uneven * 1.7 * tubes) * rim * grime * level
    e = col(*bg) * v[..., None] ** np.array([1, 1.08, 1.16], 'f4')      # thicker light runs warmer
    for draw, tint in items:
        m = arr(mask(w, h, lambda d, s: draw(d, s * k0, 1)))
        halo = arr(mask(w, h, lambda d, s: draw(d, s * k0, 1)).filter(ImageFilter.GaussianBlur(4 * k0)))
        e = e * (1 - .35 * halo) * (1 - m) + col(*tint) * (.35 + .65 * v[..., None]) * m
    d = arr(mask(w, h, lambda d, s: d.rectangle([0, 0, w * s - 1, h * s - 1], outline=255, width=int(6 * s))))
    E[s] = e * (1 - d)
    C[s] = np.minimum(e / max(level, .05) * 1.6, .45) * (1 - d) + frame * d


def step01(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


V = lambda t: '\n'.join(t)


def column(text, font, w, h, pad, width=0):
    """Letters one below the other, evenly spread; width: outline tube, 0 = solid."""
    f = [(stroke_text if width else fill_text)((w / 2, pad + (h - 2 * pad) * (i + .5) / len(text)), c, font, *((width,) if width else ())) for i, c in enumerate(text)]

    def draw(d, s, k):
        for g in f:
            g(d, s, k)
    return draw


MAG, CYA, AMB, RED, GRN, WHT, ICE = (1, .06, .42), (.05, .72, 1), (1, .42, .06), (1, .05, .035), (.10, 1, .35), (1, .88, .72), (.55, .82, 1)

# tall blades
ROAD = place('road', 300, 1100)
neon('noktura', 190, 850, [(column('NOKTURA', WIDE(106), 190, 850, 28, 5), MAG, 5), (lambda d, s, k: d.rounded_rectangle([13 * s, 13 * s, 177 * s, 837 * s], 20 * s, outline=255, width=int(5 * s)), (.35, .10, 1), 5)])
neon('kazemi', 170, 700, [(column('風見劇場', JP(122, 6), 170, 700, 26), CYA, 5), (lambda d, s, k: d.rectangle([12 * s, 12 * s, 158 * s, 688 * s], outline=255, width=int(4 * s)), CYA, 4)])
box('hotel', 170, 700, (.13, .030, .022), [(fill_text((85, 350), V('ホテル月白'), JP(112, 7), spacing=22), (.52, .42, .30))], seed=1)
box('karaoke', 150, 620, (.15, .115, .062), [(fill_text((75, 310), V('カラオケ'), JP(112, 8), spacing=26), (.15, .008, .014))], seed=2)
box('kusuri', 150, 460, (.05, .22, .10), [(fill_text((75, 230), V('薬局'), JP(120, 8), spacing=30), (.42, .46, .40))], seed=3)
box('yu', 150, 340, (.035, .07, .19), [(fill_text((75, 170), 'ゆ', JP(130, 8)), (.42, .44, .45))], seed=4)
neon('men', 150, 460, [(column('雷麺', JP(124, 5), 150, 460, 50), AMB, 5)])
neon('aoi', 170, 760, [(column('アオイ座', JP(126, 6), 170, 760, 26), CYA, 5), (lambda d, s, k: d.rounded_rectangle([12 * s, 12 * s, 158 * s, 748 * s], 26 * s, outline=255, width=int(4 * s)), (.10, .30, 1), 4)])
neon('yakou', 150, 460, [(column('夜光虫', JP(118, 5), 150, 460, 18), MAG, 5)])
box('izumi', 120, 420, (.16, .125, .075), [(fill_text((60, 210), V('居酒屋泉'), JP(82, 7), spacing=14), (.012, .010, .012))], seed=11)
box('denki', 120, 420, (.17, .10, .010), [(fill_text((60, 210), V('音音堂'), JP(92, 8), spacing=24), (.10, .006, .012))], seed=12)
box('sora', 120, 420, (.020, .075, .20), [(fill_text((60, 210), V('そら歯科'), JP(82, 7), spacing=14), (.44, .46, .48))], seed=13)
# wide boxes
neon('halcyra', 680, 196, [(stroke_text((340, 92), 'HALCYRA', WIDE(128), 5), ICE, 5), (lambda d, s, k: d.line([46 * s, 170 * s, 634 * s, 170 * s], 255, int(5 * s)), MAG, 5)])
box('velquin', 540, 142, (.30, .27, .23), [(fill_text((270, 69), 'VELQUIN FREIGHT', COND(72, 2)), (.012, .02, .05))], seed=5, k0=.6)
box('oro', 460, 190, (.012, .016, .03), [(fill_text((230, 92), 'oro∙nami', WIDE(92)), (.50, .28, .07))], seed=6, k0=.6)
box('tetsu', 520, 190, (.19, .016, .012), [(fill_text((260, 95), '鉄工組合', JP(108, 8)), (.50, .46, .40))], seed=7, k0=.6)
neon('bar', 330, 190, [(stroke_text((165, 88), 'Bar 9', WIDE(104), 5), RED, 5)])
box('park', 190, 190, (.02, .07, .30), [(fill_text((95, 92), 'P', WIDE(150)), (.50, .50, .50))], seed=8)
box('exit', 260, 100, (.02, .20, .075), [(fill_text((130, 48), '非常口 EXIT', JP(38, 7)), (.46, .5, .46))], seed=9)



# ---------------- second set: other shapes, other ages, other levels of brightness
def board(name, w, h, bg, items, seed):
    """Painted sheet or dead light box: no light of its own, faded, rust below the screws."""
    s = place(name, w, h)
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype('f4')
    c = col(*bg) * (1 + .10 * np.sin(x * .05 + seed) * np.sin(y * .021))[..., None]
    for draw, tint in items:
        m = arr(mask(w, h, lambda d, s: draw(d, s, 1)))
        c = c * (1 - .85 * m) + col(*tint) * .85 * m
    run = np.zeros((h, w), 'f4')
    for _ in range(9):
        a, b, L = r.uniform(0, w), r.uniform(0, h * .6), r.uniform(30, h * .5)
        run += np.exp(-((x - a) / r.uniform(2, 7)) ** 2) * (y > b) * np.exp(-(y - b) / L)
    c = c * (1 - np.minimum(run, 1)[..., None] * col(.45, .60, .72))
    d = arr(mask(w, h, lambda d, s: d.rectangle([0, 0, w * s - 1, h * s - 1], outline=255, width=int(5 * s))))
    E[s], C[s] = c * .010, c * (1 - d) + .05 * d


def poly(pts, w, close=True):
    return lambda d, s, k: d.line([(a * s, b * s) for a, b in (pts + pts[:2] if close else pts)], 255, int(w * s), joint='curve')


def ring(cx, cy, r, w, a=0, b=360):
    return lambda d, s, k: d.arc([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], a, b, 255, int(w * s))


arcp = lambda cx, cy, rx, ry, a, b, n=30: [(cx + rx * math.cos(math.radians(a + (b - a) * i / n)), cy + ry * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]
star = lambda cx, cy, r: [(cx + (r if i % 2 == 0 else r * .42) * math.sin(i * math.pi / 5), cy - (r if i % 2 == 0 else r * .42) * math.cos(i * math.pi / 5)) for i in range(10)]
TEA, GLD = (.10, 1, .62), (1, .66, .22)
neon('tsuki', 280, 280, [(ring(140, 140, 126, 6), MAG, 5), (poly(arcp(140, 140, 92, 92, 40, 320) + arcp(172, 140, 70, 74, 308, 52), 6), GLD, 5), (fill_text((176, 142), '月', JP(74, 6)), WHT, 5)], frame=False)
fish = arcp(150, 82, 112, 58, 158, -158) + [(18, 122), (30, 82), (18, 42)]
neon('sakana', 300, 216, [(poly(fish, 5), CYA, 5), (ring(214, 70, 9, 5), WHT, 5), (poly(arcp(176, 82, 26, 44, -70, 70), 4, False), TEA, 4), (fill_text((150, 180), 'うお善', JP(50, 6)), TEA, 4)])
neon('neko', 220, 220, [(poly([(42, 34), (78, 68), (142, 68), (178, 34)] + arcp(110, 120, 82, 72, -38, 218), 6), GLD, 5), (ring(82, 114, 9, 6), TEA, 5), (ring(138, 114, 9, 6), TEA, 5), (poly([(98, 142), (110, 152), (122, 142)], 5, False), MAG, 4), (poly([(20, 128), (58, 134)], 4, False), GLD, 4), (poly([(200, 128), (162, 134)], 4, False), GLD, 4)], frame=False)
neon('jan', 124, 330, [(column('麻雀', JP(98, 5), 124, 330, 24), RED, 5), (lambda d, s, k: d.rounded_rectangle([9 * s, 9 * s, 115 * s, 321 * s], 14 * s, outline=255, width=int(4 * s)), GRN, 4)])
neon('vesper', 430, 170, [(fill_text((190, 92), 'Vesper', ImageFont.truetype(F + 'Supplemental/SnellRoundhand.ttc', 118, index=1)), MAG, 5), (poly(star(376, 52, 30), 5), GLD, 4), (fill_text((62, 30), 'HOTEL', COND(34, 0)), WHT, 4)])
s0 = None
neon('kaikan', 150, 560, [(column('大衆酒場', JP(112, 5), 150, 560, 22), AMB, 5)])
a = cells['kaikan']                                        # two letters of the old sign are dead
y0, y1, x0, x1 = round((1 - a[3]) * N), round((1 - a[1]) * N), round(a[0] * N), round(a[2] * N)
h1 = (y1 - y0) // 4
dead = E[y0 + 2 * h1:y1, x0:x1].copy()
C[y0 + 2 * h1:y1, x0:x1] += np.minimum(dead.sum(-1, keepdims=True), .3) * .5
E[y0 + 2 * h1:y1, x0:x1] = dead * np.where(np.arange(y1 - y0 - 2 * h1)[:, None, None] < h1, .05, .0)
neon('cross', 160, 160, [(poly([(56, 14), (104, 14), (104, 56), (146, 56), (146, 104), (104, 104), (104, 146), (56, 146), (56, 104), (14, 104), (14, 56), (56, 56)], 6), GRN, 5), (poly([(68, 44), (92, 44), (92, 68), (116, 68), (116, 92), (92, 92), (92, 116), (68, 116), (68, 92), (44, 92), (44, 68), (68, 68)], 5), GRN, 5)], frame=False)
box('kissa', 130, 470, (.060, .030, .014), [(fill_text((65, 235), V('喫茶ミモザ'), JP(76, 7), spacing=12), (.50, .36, .18))], seed=21)
box('sushi', 120, 400, (.26, .25, .22), [(fill_text((60, 200), V('寿し磯波'), MIN(84), spacing=10), (.012, .020, .085))], seed=22)
box('flora', 120, 360, (.26, .10, .13), [(fill_text((60, 180), V('花すみれ'), MIN(76), spacing=6), (.46, .44, .40))], seed=23, level=.7)
box('capsule', 400, 120, (.05, .14, .26), [(fill_text((200, 58), 'カプセル 24H', JP(56, 8)), (.48, .48, .46))], seed=24)
box('rotorix', 480, 116, (.012, .013, .016), [(fill_text((240, 57), 'ROTORIX', WIDE(82)), (.34, .40, .46))], seed=25)
box('zeiri', 104, 310, (.16, .165, .16), [(fill_text((52, 155), V('税理士'), JP(80, 6), spacing=12), (.02, .03, .03))], seed=26, level=.42)
box('gym', 340, 130, (.20, .045, .008), [(fill_text((170, 63), 'IRON KOALA', COND(56, 0)), (.50, .46, .38))], seed=27, level=.8)
box('atm', 140, 140, (.015, .16, .20), [(fill_text((70, 68), 'ATM', COND(70, 0)), (.50, .50, .50))], seed=28)
board('dojo', 124, 440, (.20, .18, .14), [(fill_text((62, 220), V('空手道場'), MIN(92), spacing=8), (.015, .012, .010))], 29)
board('soba', 120, 400, (.17, .19, .19), [(fill_text((60, 200), V('そば処駒'), JP(82, 7), spacing=12), (.20, .035, .025))], 30)
board('rent', 300, 170, (.24, .20, .035), [(fill_text((150, 60), 'テナント募集', JP(44, 8)), (.16, .012, .010)), (fill_text((150, 122), '7F  120 m²', COND(52, 0)), (.02, .02, .02))], 31)


# ---------------- third set: signs of the far half of the street, so that no name stands twice in one view
VIO, ORG = (.42, .12, 1), (1, .24, .03)
vb = lambda name, t, bg, fg, f=None, k0=.62, h=360, s=82, **k: box(name, 120, h, bg, [(fill_text((60, h / 2), V(t), f or JP(s, 8), spacing=14), fg)], k0=k0, **k)
box('nimotsu', 150, 150, (.30, .11, .012), [(fill_text((75, 72), '荷物', JP(58, 8)), (.50, .46, .38))], seed=41, k0=.8)
neon('yunohana', 130, 440, [(column('湯の花', JP(104, 5), 130, 440, 26), TEA, 6), (lambda d, s, k: d.rounded_rectangle([9 * s, 9 * s, 121 * s, 431 * s], 24 * s, outline=255, width=int(5 * s)), (.05, .55, .50), 5)], k0=.74)
vb('manga', '漫画館', (.30, .24, .05), (.02, .015, .05), k0=.7, seed=42)
vb('yakitori', '焼鳥雲雀', (.24, .018, .012), (.50, .44, .32), k0=.74, h=420, seed=43)
neon('hoshi', 140, 520, [(column('星月夜', JP(118, 5), 140, 520, 30), VIO, 6), (poly(star(70, 26, 18), 4), GLD, 4)], k0=.78)
neon('bowl', 380, 150, [(stroke_text((146, 74), 'BOWL', WIDE(82), 6), CYA, 6), (ring(326, 74, 38, 8), ORG, 6), (ring(316, 64, 5, 5), ORG, 6)], k0=.66)
vb('coffee', '珈琲浪漫', (.17, .075, .020), (.50, .42, .26), MIN(86), k0=.66, h=430, seed=44)
vb('jizake', '地酒', (.26, .25, .22), (.24, .010, .012), k0=.6, h=260, s=100, seed=45)
neon('tama', 130, 300, [(column('玉突', JP(100, 5), 130, 300, 26), GRN, 7)], k0=.62)
vb('curry', 'カレー', (.32, .20, .010), (.20, .010, .008), k0=.6, s=96, seed=46)
box('arc', 400, 130, (.24, .25, .26), [(fill_text((200, 63), 'CINE ARC', WIDE(70)), (.03, .012, .10))], seed=47, k0=.5)
vb('sauna', 'サウナ', (.018, .12, .15), (.50, .50, .46), k0=.58, h=400, s=98, seed=48)
neon('hoshi2', 170, 170, [(poly(star(85, 90, 66), 8), GLD, 6), (poly(star(85, 90, 30), 6), ORG, 5)], frame=False, k0=.6)
box('moto', 400, 120, (.012, .17, .12), [(fill_text((200, 58), 'MOTO LAB', WIDE(66)), (.50, .50, .46))], seed=49, k0=.5)
box('umi', 130, 280, (.020, .16, .22), [(fill_text((65, 140), V('海蔵'), JP(100, 7), spacing=16), (.50, .50, .48))], seed=50, k0=.58)
vb('dance', 'ダンス', (.26, .030, .15), (.50, .46, .48), k0=.6, s=98, seed=51)
vb('ryokan', '旅館松風', (.23, .16, .085), (.015, .012, .010), MIN(88), k0=.56, h=440, seed=52)
vb('oden', 'おでん', (.30, .10, .020), (.50, .46, .36), k0=.56, s=98, seed=53)
box('koi', 170, 170, (.19, .020, .016), [(fill_text((85, 82), '鯉', MIN(118)), (.50, .44, .34))], seed=54, k0=.6)
board('shogi', 88, 230, (.21, .17, .10), [(fill_text((44, 115), V('将棋'), MIN(66), spacing=10), (.015, .012, .010))], 55)
board('tatami', 88, 230, (.12, .17, .13), [(fill_text((44, 115), V('畳店'), JP(62, 7), spacing=12), (.30, .28, .22))], 56)
neon('pier', 420, 110, [(stroke_text((210, 54), 'PIER 9', WIDE(84), 6), ICE, 6)], frame=False, k0=.62)


def ginga():
    """Parlour sign: chasing bulbs round a stack of coloured fields."""
    w, h = 180, 560
    s = place('ginga', w, h)
    e = np.zeros((h, w, 3), 'f4')
    for i, (ch, bg, fg) in enumerate((('銀', (.30, .012, .05), (.5, .46, .30)), ('河', (.03, .05, .30), (.5, .48, .40)), ('会', (.30, .17, .012), (.30, .01, .02)), ('館', (.02, .20, .13), (.5, .48, .40)))):
        a, b = 26 + i * 127, 26 + (i + 1) * 127 - 6
        yy = np.linspace(-1, 1, b - a)[:, None, None]
        xx = np.linspace(-1, 1, w - 52)[None, :, None]
        e[a:b, 26:w - 26] = col(*bg) * (1.15 - .75 * np.maximum(abs(xx), abs(yy)) ** 3)
        m = arr(mask(w - 52, b - a, lambda d, q: d.text(((w - 52) / 2 * q, (b - a) / 2 * q), ch, 255, JP(int(100 * q), 8), anchor='mm')))
        e[a:b, 26:w - 26] = e[a:b, 26:w - 26] * (1 - m) + col(*fg) * m
    y, x = np.mgrid[0:h, 0:w].astype('f4')
    P = [(13 + i * 22, q) for i in range(8) for q in (13, h - 13)] + [(q, 13 + i * 22.2) for i in range(1, 24) for q in (13, w - 13)]
    for i, (a, b) in enumerate(P):
        d2 = (x - a) ** 2 + (y - b) ** 2
        on = 1 if (int(a + b) // 22) % 3 else .12
        e += (np.exp(-d2 / 14) * .62 + np.exp(-d2 / 90) * .05)[..., None] * col(1, .74, .36) * on
    E[s], C[s] = e, .04


def ticker():
    w, h = 64, 560
    s = place('ticker', w, h)
    m = np.asarray(mask(w // 4, h // 4, lambda d, q: [d.text((8 * q, (9 + i * 14) * q), c, 255, JP(int(13 * q), 6), anchor='mm') for i, c in enumerate('本日雨明日晴ﾚ北風')]), 'f4') / 255
    e = (m > .42).repeat(4, 0).repeat(4, 1).astype('f4')
    y, x = np.mgrid[0:h, 0:w]
    dot = np.exp(-(((x % 4) - 1.5) ** 2 + ((y % 4) - 1.5) ** 2) / 1.6)
    E[s], C[s] = ((e * .85 + .012) * dot)[..., None] * col(1, .30, .03), .02


ginga()
ticker()


# LED walls: broadcast of this very fight, abstract advert, both with visible pixel pitch
def led(name, w, h, paint, gain):
    s = place(name, w, h)
    im = Image.new('RGB', (w * 2, h * 2))
    paint(ImageDraw.Draw(im), im, 2)
    a = np.asarray(im.resize((w, h), Image.LANCZOS), 'f4') / 255
    a = a ** 2.2
    y, x = np.mgrid[0:h, 0:w]
    grid = .80 + .20 * ((x % 4 < 3) & (y % 4 < 3))
    seam = np.where((x % 128 < 1) | (y % 96 < 1), .82, 1)
    E[s], C[s] = a * (grid * seam)[..., None] * gain, .012


def live(d, im, s):
    w, h = im.size
    for i in range(h):
        k = i / h
        d.line([0, i, w, i], (int(20 + 34 * k), int(10 + 8 * k), int(44 + 30 * k)))
    d.polygon([(0, h * .60), (w, h * .36), (w, h * .52), (0, h * .80)], (150, 20, 80))
    d.polygon([(0, h * .82), (w, h * .54), (w, h * .565), (0, h * .85)], (236, 146, 56))
    d.text((w * .5, h * .13), 'KNOCK', (250, 244, 235), WIDE(int(w * .235)), anchor='mm')
    d.text((w * .5, h * .275), 'BOTS', (250, 244, 235), WIDE(int(w * .30)), anchor='mm')
    d.text((w * .07, h * .905), 'ROOFTOP SERIES', (255, 190, 110), COND(int(w * .098), 2), anchor='lm')
    d.rounded_rectangle([w * .74, h * .865, w * .94, h * .945], int(h * .012), (220, 24, 40))
    d.text((w * .84, h * .904), 'LIVE', (255, 255, 255), COND(int(w * .085), 0), anchor='mm')


def calm(d, im, s):
    w, h = im.size
    r = np.random.default_rng(4)
    y, x = np.mgrid[0:h, 0:w].astype('f4') / h
    f = .5 + .5 * np.sin(6 * x + 2.2 * np.sin(3.1 * y + 1.7 * x) + 3 * y)
    g = .5 + .5 * np.sin(4 * y - 2.4 * np.sin(2.3 * x))
    a = np.stack([.34 + .56 * f * g, .30 + .34 * g, .46 + .28 * (1 - f)], -1)
    im.paste(Image.fromarray((np.clip(a, 0, 1) * 235).astype('u1')))
    d = ImageDraw.Draw(im)
    d.text((w * .5, h * .5), 'mirai∙9', (255, 255, 255), WIDE(int(w * .20)), anchor='mm')
    del r


led('live', 330, 486, live, .24)
led('calm', 244, 360, calm, .15)


# street level, seen from 150 m and more: a row of shop windows, the wet avenue, a commuter train
def shops():
    w, h = 1536, 96
    s = place('shops', w, h)
    r = np.random.default_rng(21)
    e = np.zeros((h, w, 3), 'f4')
    x = 0
    tones = ((1, .62, .30), (1, .80, .56), (.72, .88, 1), (1, .50, .20), (.60, 1, .80), (1, .30, .42), (.45, .72, 1))
    while x < w:
        q = int(r.integers(46, 130))
        t = np.array(tones[int(r.integers(len(tones)))], 'f4')
        on = r.random() < .86
        x1 = min(w, x + q)
        if on:
            yy = np.linspace(0, 1, h)[:, None, None]
            e[:, x:x1] = t * r.uniform(.10, .26) * (.45 + .75 * yy) * r.uniform(.8, 1.2, (1, x1 - x, 1))
            for _ in range(int(r.integers(3, 9))):                     # goods, people, posters
                a, b = int(r.integers(x, x1)), int(r.integers(3, 12))
                e[int(h * r.uniform(.45, .8)):, a:a + b] *= r.uniform(.1, .5)
        f = int(h * .30)
        e[:f, x + 2:x1 - 2] = np.array(tones[int(r.integers(len(tones)))], 'f4') * (r.uniform(.12, .42) if r.random() < .75 else .01)      # fascia sign
        e[f - 3:f] = 0
        e[:, x:x + 2] = 0
        x = x1
    E[s], C[s] = e, .05


ROAD_Z = (50.0, 262.0)                                     # metres from the pivot of the avenue; rows are spaced evenly in log z


def road():
    """34 m wide. Asphalt, lanes, arrows, crossings, kerbs, paving. The light of the street on the wet surface is
    path traced from the stage into the emission of this cell (build.py, wet_road)."""
    w, h = 300, 1100
    s = ROAD
    r = np.random.default_rng(22)
    y, x = np.mgrid[0:h, 0:w].astype('f4')
    X = ((x + .5) / w - .5) * 34
    Z = ROAD_Z[0] * (ROAD_Z[1] / ROAD_Z[0]) ** (1 - (y + .5) / h)
    c = np.full((h, w, 3), .028, 'f4')
    im = Image.fromarray(r.random((60, 34)).astype('f4')).resize((w, h), Image.BICUBIC)
    c *= (.75 + .5 * np.asarray(im))[..., None]
    white = np.zeros((h, w), 'f4')
    for lane in (-10.0, -6.55, -3.35, 3.35, 6.55, 10.0):
        solid = abs(lane) > 9
        white = np.maximum(white, (abs(X - lane) < .11) * (1. if solid else (Z % 7.0 < 3.6)))
    yellow = (np.abs(np.abs(X) - .16) < .08).astype('f4')
    for z in (74., 186.):                                  # zebra crossings with stop lines
        q = abs(Z - z) < 2.3
        white = np.where(q & (abs(X) < 11.6), (X % 1.0 < .52), white)
        yellow = np.where(abs(Z - z) < 5, 0, yellow)
        white = np.maximum(white, (abs(Z - z + np.sign(X) * 4.6) < .28) & (abs(X) < 10))
    worn = np.asarray(Image.fromarray(r.random((400, 170)).astype('f4')).resize((w, h), Image.BICUBIC))
    k = np.clip(.45 + worn * .9, 0, 1)[..., None]
    c = c * (1 - white[..., None] * k) + white[..., None] * k * .40
    c = c * (1 - yellow[..., None] * k) + yellow[..., None] * k * np.array([.36, .20, .02], 'f4')
    kerb, walk = (abs(X) > 11.85) & (abs(X) < 12.15), abs(X) >= 12.15
    tile = .085 + .02 * ((np.floor(X / .9) + np.floor(Z / .9)) % 2) - .04 * ((X % .9 < .08) | (Z % .9 < .08))
    c = np.where(walk[..., None], tile[..., None] * np.array([1, .96, .90], 'f4'), c)
    c = np.where(kerb[..., None], .16, c)
    c = np.where((abs(abs(X) - 13.4) < .16)[..., None], np.array([.22, .15, .02], 'f4'), c)      # tactile strip
    E[s], C[s] = 0, c


def train():
    w, h = 720, 54
    s = place('train', w, h)
    y, x = np.mgrid[0:h, 0:w].astype('f4')
    win = (y > 12) & (y < 32) & (x % 40 > 5) & (x % 180 > 8)
    door = (x % 90 < 12)
    e = np.where(win[..., None], np.array([.42, .40, .34], 'f4') * (.8 + .2 * np.sin(x * .7))[..., None], .004)
    e = np.where((door & (y > 12) & (y < 46))[..., None], e * .55, e)
    r = np.random.default_rng(23)
    for a in r.integers(0, w, 70):
        e[18:32, a:a + 5] *= .35
    E[s] = e
    C[s] = np.where(((y > 36) & (y < 42))[..., None], np.array([.03, .22, .20], 'f4'), .32)



def monitor(name, seed):
    w, h = 184, 112
    s = place(name, w, h)
    im = Image.new('RGB', (w * 2, h * 2), (3, 8, 14))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(seed)
    W, H = w * 2, h * 2
    if seed == 1:                                             # approach radar
        for q in (30, 62, 94):
            d.ellipse([W * .33 - q, H * .5 - q, W * .33 + q, H * .5 + q], outline=(20, 110, 90), width=2)
        d.pieslice([W * .33 - 94, H * .5 - 94, W * .33 + 94, H * .5 + 94], -60, -25, (10, 70, 56))
        for _ in range(6):
            x, y = W * .33 + r.uniform(-70, 70), H * .5 + r.uniform(-70, 70)
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(170, 255, 190))
        for i in range(9):
            d.rectangle([W * .68, 22 + i * 20, W * .68 + r.uniform(30, 96), 30 + i * 20], fill=(40, 150, 130))
    elif seed == 2:                                           # wind and load curves
        for i in range(5):
            d.line([10, 30 + i * 40, W - 10, 30 + i * 40], (18, 40, 60), 2)
        for c in ((255, 150, 50), (70, 190, 255)):
            y = np.cumsum(r.normal(0, 7, 60)) + H * .5
            d.line([(10 + i * 6, float(np.clip(y[i], 12, H - 12))) for i in range(60)], c, 4)
    else:                                                     # camera wall
        for i in range(6):
            x, y = 8 + (i % 3) * 120, 8 + (i // 3) * 106
            c = int(r.integers(20, 60))
            d.rectangle([x, y, x + 112, y + 98], fill=(c, c + 8, c + 14))
            for _ in range(5):
                a, b = r.uniform(0, 80), r.uniform(20, 70)
                d.rectangle([x + a, y + b, x + a + r.uniform(8, 30), y + 98], fill=(c * 2, c * 2 + 10, c * 2 + 18))
    E[s], C[s] = (np.asarray(im.resize((w, h), Image.LANCZOS), 'f4') / 255) ** 2.2 * .34, .02


shops()
road()
train()
for i in (1, 2, 3):
    monitor(f'mon{i}', i)

# swatches: [colour, level relative to STRENGTH]
SW = dict(off=((0, 0, 0), 0), magenta=(MAG, .62), cyan=(CYA, .50), amber=((1, .40, .07), .40), sodium=((1, .50, .16), .55), white=((1, .86, .68), .70), cool=((.80, .91, 1), .50), red=(RED, .85), green=(GRN, .30),
          violet=((.42, .12, 1), .60), tail=((1, .07, .03), .28), head=((1, .90, .74), .36), dimwarm=((1, .60, .30), .10), dimcool=((.62, .80, 1), .08), lamp=((1, .84, .64), 1.0), flood=((1, .92, .78), .34), tubew=((1, .86, .66), .30), carw=((1, .90, .74), .95), carr=((1, .07, .03), .80), haze=((.5, .6, .9), .02))
for k, (c, l) in SW.items():
    s = place('sw_' + k, 40, 40)
    m = max(max(c), 1e-6)
    E[s], C[s] = col(*c) / m * l, .10
for k in SW:                                               # sample the middle only
    a = cells['sw_' + k]
    w = (a[2] - a[0]) * .3
    cells['sw_' + k] = [a[0] + w, a[1] + w, a[2] - w, a[3] - w, 1]

if PLAN:
    json.dump(sizes, open(f'{OUT}/_plan.json', 'w'))
    sys.exit()
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-9, 1) ** (1 / 2.4) - .055)
d = (np.random.default_rng(2).random((N, N, 1)) - .5) * .8
for n, a in (('e', E), ('bc', C)):
    Image.fromarray(np.clip(srgb(np.clip(a, 0, 1)) * 255 + .5 + d * (a.max(-1, keepdims=True) > 0), 0, 255).astype('u1')).save(f'{OUT}/signs_{n}.png')
json.dump(dict(strength=STRENGTH, cells=cells, road_z=ROAD_Z), open(f'{OUT}/signs.json', 'w'), indent=1)
print('signs', len(cells), 'cells, largest free', sorted(((c, d) for a, b, c, d in free), key=lambda q: -q[0] * q[1])[:4])
