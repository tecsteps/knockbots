"""Atlas of rooftop hardware: 8 x 8 m of fans, louvres, doors, cabinets, gratings at 256 px/m.
Built as geometry, rendered from the front by ortho.py ("kit")."""
import math
import numpy as np

S = 8.0
cells = {}                                                 # name -> metres x, y, w, h


def build(env):
    Mesh, mat, bake, SIZE = env['Mesh'], env['mat'], env['bake'], env['SIZE']
    R = np.random.default_rng(9)
    mat('off', (.235, .25, .25), .45)                      # faded light enamel
    mat('off2', (.19, .21, .22), .47)
    mat('edge', (.30, .31, .31), .38)
    mat('dark', (.016, .017, .019), .55)
    mat('black', (.010, .010, .011), .35)
    mat('rubber', (.018, .018, .019), .75)
    mat('zinc', (.46, .47, .48), .38, 1.)
    mat('gun', (.13, .135, .145), .38, 1.)
    mat('blade', (.10, .105, .11), .4, .6)
    mat('bolt', (.50, .49, .46), .32, 1.)
    mat('yellow', (.52, .30, .025), .45)
    mat('red', (.38, .035, .022), .45)
    mat('orange', (.55, .17, .02), .5)
    mat('white', (.62, .62, .60), .45)
    mat('blue', (.035, .10, .19), .45)
    mat('green', (.050, .085, .072), .45)
    mat('conc', (.23, .225, .215), .8)
    mat('copper', (.42, .20, .11), .4, 1.)
    mat('frp', (.46, .47, .42), .5)
    mat('door', (.13, .185, .20), .42)
    mat('lampw', (.8, .8, .8), .4, 0, (9, 7.4, 5.2))
    mat('lampc', (.8, .8, .8), .4, 0, (5, 6.2, 7))
    mat('ledg', (.1, .1, .1), .4, 0, (.4, 6, 1.6))
    mat('ledr', (.1, .1, .1), .4, 0, (7, .4, .2))
    mat('roomw', (.55, .50, .42), .9)
    mat('glass', (.02, .022, .024), .08, .02)             # .02 marks glass, see ortho.py
    m = Mesh({})
    B = lambda mt, x, y, z, a, b, c, bv=0.: m.box('g', mt, (x, y, z), (a, b, c), bv)
    T = lambda mt, x, y, z, r, d, seg=20: m.tube('g', mt, [(x, y, z), (x, y, z + d)], r, seg, caps=True)

    def cell(name, x, y, w, h):
        cells[name] = (x, y, w, h)
        return m.at((x, y, 0))

    def bolts(x0, y0, x1, y1, n, k, z=.0, r=.010):
        for i in range(n):
            for j in range(k):
                if 0 < i < n - 1 and 0 < j < k - 1:
                    continue
                T('bolt', x0 + (x1 - x0) * i / max(1, n - 1), y0 + (y1 - y0) * j / max(1, k - 1), z, r, .008, 6)

    B('dark', 4, 4, -3.4, 8.4, 8.4, .02)
    with cell('fan', 0, 0, 1.2, 1.2):
        B('off', .6, .6, -.05, 1.2, 1.2, .06)
        T('dark', .6, .6, -.02, .53, .012, 48)
        for i in range(7):                                 # blades below the guard
            a = i / 7 * 2 * math.pi
            c, s = math.cos(a), math.sin(a)
            p = lambda r, t, z: (.6 + r * math.cos(a + t), .6 + r * math.sin(a + t), z)
            m.quad('g', 'blade', p(.10, 0, .0), p(.48, -.10, -.002), p(.48, .52, .03), p(.10, .75, .03))
        T('gun', .6, .6, -.01, .115, .05, 24)
        for r in np.arange(.14, .55, .042):
            m.tube('g', 'zinc', [(.6 + r * math.cos(q), .6 + r * math.sin(q), .055) for q in np.linspace(0, 2 * math.pi, 40)[:-1]], .0045, 5, closed=True)
        for i in range(6):
            a = i / 6 * math.pi
            B('zinc', .6, .6, .064, 1.10 * abs(math.cos(a)) + .01, .01, .008) if i == 0 else m.bar('g', 'zinc', (.6 - .55 * math.cos(a), .6 - .55 * math.sin(a), .064), (.6 + .55 * math.cos(a), .6 + .55 * math.sin(a), .064), .008, .008, (0, 0, 1))
        m.tube('g', 'edge', [(.6 + .55 * math.cos(q), .6 + .55 * math.sin(q), .03) for q in np.linspace(0, 2 * math.pi, 56)[:-1]], .022, 8, closed=True)
        bolts(.06, .06, 1.14, 1.14, 2, 2, -.02, .014)
    with cell('louvre', 1.25, 0, 1.6, 1.2):
        B('off', .8, .6, -.12, 1.6, 1.2, .02)
        for x in (.03, .80, 1.57):
            B('off', x, .6, -.03, .06, 1.2, .08)
        for y in (.03, 1.17):
            B('off', .8, y, -.03, 1.6, .06, .08)
        for i in range(15):
            y = .10 + i * .072
            m.quad('g', 'off2', (.06, y - .03, .0), (1.54, y - .03, .0), (1.54, y + .028, -.085), (.06, y + .028, -.085))
            B('edge', .8, y - .03, .0, 1.48, .008, .006)
    with cell('panel', 2.9, 0, 1.6, 1.2):
        B('off', .8, .6, -.05, 1.6, 1.2, .06)
        for x, w in ((.41, .76), (1.19, .76)):
            B('off', x, .6, .0, w, 1.12, .03, .008)
            bolts(x - w / 2 + .04, .08, x + w / 2 - .04, 1.12, 2, 4, .014)
            B('dark', x + w * .32, .6, .017, .035, .16, .006)
            B('zinc', x + w * .32, .6, .026, .018, .13, .012)
        B('white', .30, .92, .017, .30, .17, .003)
        for i in range(5):
            B('dark', .30, .98 - i * .028, .0195, .24 - .03 * (i % 3), .009, .002)
        B('yellow', 1.02, .95, .017, .13, .13, .003)
        B('dark', 1.02, .95, .0195, .035, .07, .002)
        for i in range(6):
            B('dark', 1.19, .16 + i * .034, .017, .46, .013, .004)
    with cell('door', 4.55, 0, 1.1, 2.2):
        B('door', .55, 1.1, -.05, 1.1, 2.2, .06)
        B('gun', .035, 1.1, .0, .07, 2.2, .08)
        B('gun', 1.065, 1.1, .0, .07, 2.2, .08)
        B('gun', .55, 2.165, .0, 1.1, .07, .08)
        B('door', .55, 1.06, -.005, .92, 2.06, .02, .006)
        B('zinc', .55, .17, .008, .86, .26, .006)
        B('gun', .55, 1.62, .008, .30, .62, .012)
        B('lampw', .55, 1.62, .010, .22, .54, .012)
        for i in range(4):
            B('gun', .55 - .083 + i * .055, 1.62, .018, .004, .54, .003)
        for i in range(9):
            B('gun', .55, 1.38 + i * .06, .018, .22, .004, .003)
        B('zinc', .92, 1.02, .012, .055, .22, .01)
        m.tube('g', 'zinc', [(.92, 1.03, .015), (.92, 1.03, .06), (.80, 1.03, .06)], .011, 8)
        for y in (.35, 1.05, 1.85):
            B('zinc', .085, y, .02, .03, .14, .03)
        B('white', .30, 1.92, .008, .22, .09, .003)
        B('red', .30, 1.935, .0105, .18, .02, .002)
    with cell('cabinet', 5.7, 0, .9, 1.4):
        B('off2', .45, .7, -.05, .9, 1.4, .06)
        for x in (.235, .665):
            B('off', x, .72, .0, .41, 1.26, .03, .008)
            for i in range(7):
                B('dark', x, .16 + i * .03, .017, .26, .012, .004)
        B('gun', .475, .74, .022, .03, .16, .02, .004)
        T('gun', .475, .92, .015, .018, .01, 12)
        B('yellow', .235, 1.12, .017, .15, .13, .003)
        B('dark', .235, 1.12, .0195, .04, .08, .002)
        B('white', .665, 1.14, .017, .22, .10, .003)
        for i in range(3):
            T('ledg' if i < 2 else 'ledr', .60 + i * .06, 1.02, .014, .010, .006, 12)
        for x in (.05, .85):
            for y in (.25, 1.2):
                B('zinc', x, y, .02, .02, .10, .02)
    with cell('jbox', 6.65, 0, .5, .5):
        B('off2', .25, .25, -.04, .5, .5, .05)
        B('off', .25, .25, .0, .44, .44, .04, .01)
        bolts(.06, .06, .44, .44, 2, 2, .02)
        B('red', .25, .33, .022, .24, .06, .003)
    with cell('lampbar', 6.65, .55, 1.3, .16):
        B('gun', .65, .08, -.03, 1.3, .16, .05)
        B('lampc', .65, .08, .0, 1.18, .07, .02)
    with cell('flood', 6.65, .76, .9, .6):
        B('gun', .45, .3, -.08, .9, .6, .04)
        for x in (.02, .88):
            B('gun', x, .3, -.01, .04, .6, .12)
        for y in (.02, .58):
            B('gun', .45, y, -.01, .9, .04, .12)
        for i in range(6):
            for j in range(4):
                T('zinc', .10 + i * .14, .09 + j * .14, -.06, .062, .010, 20)
                T('lampw', .10 + i * .14, .09 + j * .14, -.048, .040, .012, 14)
    with cell('grate', 0, 1.25, 2.0, .5):
        B('dark', 1, .25, -.12, 2, .5, .02)
        for i in range(41):
            B('zinc', i * .05, .25, -.02, .008, .5, .05)
        for j in range(3):
            B('zinc', 1, .02 + j * .23, .0, 2, .012, .01)
        for y in (.008, .492):
            B('zinc', 1, y, .0, 2, .016, .02)
    with cell('mesh', 2.05, 1.25, 1.0, 1.0):               # expanded metal
        B('dark', .5, .5, -.1, 1, 1, .02)
        for i in range(-9, 10):
            a, b = max(0, i * .1), min(1, 1 + i * .1)
            m.bar('g', 'zinc', (a, a - i * .1, 0), (b, b - i * .1, 0), .012, .008, (0, 0, 1))
            m.bar('g', 'zinc', (1 - a, a - i * .1, .006), (1 - b, b - i * .1, .006), .012, .008, (0, 0, 1))
    with cell('frp', 3.1, 1.25, 1.0, 1.0):                 # pressed tank panel
        B('frp', .5, .5, -.03, 1, 1, .04)
        for k, a in enumerate((.86, .62, .38)):
            B('frp', .5, .5, .0 + k * .014, a, a, .03, .012)
        for a, b in (((.08, .08), (.92, .92)), ((.08, .92), (.92, .08))):
            m.bar('g', 'frp', (*a, .012), (*b, .012), .045, .05, (0, 0, 1))
        B('edge', .5, .0, .02, 1, .05, .07)
        B('edge', .5, 1., .02, 1, .05, .07)
        B('edge', .0, .5, .02, .05, 1, .07)
        B('edge', 1., .5, .02, .05, 1, .07)
        for i in range(6):
            for q in (.0, 1.):
                T('bolt', .1 + i * .16, q, .05, .012, .012, 6)
                T('bolt', q, .1 + i * .16, .05, .012, .012, 6)
    for name, x, mt, on in (('winwarm', 0, 'lampw', 1), ('wincool', 2.45, 'lampc', 1), ('windark', 4.9, 'lampw', 0)):
        with cell(name, x, 2.35, 2.4, 1.5):
            k = .15
            q = lambda a, b, z: (a, b + k * z, z)
            for v in (((0, 0, -3), (2.4, 0, -3), (2.4, 1.5, -3), (0, 1.5, -3)), ((0, 0, 0), (0, 0, -3), (0, 1.5, -3), (0, 1.5, 0)), ((2.4, 0, -3), (2.4, 0, 0), (2.4, 1.5, 0), (2.4, 1.5, -3)), ((0, 1.5, -3), (2.4, 1.5, -3), (2.4, 1.5, 0), (0, 1.5, 0)), ((0, 0, 0), (2.4, 0, 0), (2.4, 0, -3), (0, 0, -3))):
                m.quad('g', 'roomw', *[q(*p) for p in v])
            if on:
                for z in (-.9, -2.1):
                    B(mt, 1.2, 1.47 + k * z, z, 1.6, .03, .22)
            for i in range(5):                             # shelves, lockers, a cable drum
                B(('off2', 'dark', 'blue', 'orange', 'gun')[i], .3 + i * .45, .45 + .1 * (i % 3) + k * -2.6, -2.6, .38, .9 + .2 * (i % 3), .4)
            B('dark', .75, .32 + k * -1.3, -1.3, 1.0, .06, .5)
            B('gun', 1.75, .55 + k * -1.0, -1.0, .30, 1.1, .3)
            for i in range(int(16 if name == 'windark' else 7)):
                B('off', 1.2, 1.44 - i * .06, -.16, 2.3, .05, .012)
            for a, b, w, h in ((1.2, .04, 2.4, .08), (1.2, 1.46, 2.4, .08), (.04, .75, .08, 1.5), (2.36, .75, .08, 1.5), (1.2, .75, .06, 1.5), (.62, .75, .035, 1.5), (1.78, .75, .035, 1.5)):
                B('gun', a, b, .02, w, h, .10)
            m.quad('g', 'glass', (0, 0, -.01), (2.4, 0, -.01), (2.4, 1.5, -.01), (0, 1.5, -.01))
    with cell('corr', 0, 3.9, 2.0, 2.0):
        n = 26
        for i in range(n):
            x0, x1 = 2 * i / n, 2 * (i + 1) / n
            z = lambda i: .028 if i % 2 else 0.
            m.quad('g', 'off2', (x0, 0, z(i // 2 + i % 2)), (x1, 0, z((i + 1) // 2 + (i + 1) % 2)), (x1, 2, z((i + 1) // 2 + (i + 1) % 2)), (x0, 2, z(i // 2 + i % 2)))
        for y in (.3, 1.0, 1.7):
            for i in range(0, n, 4):
                T('bolt', 2 * (i + 2.5) / n, y, .02, .010, .012, 6)
    with cell('shutter', 2.05, 3.9, 2.0, 2.0):
        for i in range(20):
            B('off2', 1, .05 + i * .1, .0 + .006 * (i % 2), 2, .088, .03, .010)
        B('yellow', 1, .05, .02, 2, .10, .03)
    with cell('conduit', 4.1, 3.9, 2.0, .6):               # clipped pipe bundle on a wall plate
        B('off2', 1, .3, -.06, 2, .6, .02)
        for i, (r, mt) in enumerate(((.045, 'zinc'), (.030, 'off'), (.030, 'black'), (.055, 'zinc'), (.022, 'copper'), (.022, 'black'))):
            m.tube('g', mt, [(0, .08 + i * .088, .0), (2, .08 + i * .088, .0)], r, 12)
        for x in (.3, 1.0, 1.7):
            B('zinc', x, .3, .045, .05, .58, .03)
    with cell('baffle', 4.1, 4.55, 2.0, 1.35):             # acoustic panels: perforated look by ribs
        for i in range(4):
            B('off', .25 + i * .5, .675, .0, .485, 1.33, .05, .010)
            for j in range(16):
                B('dark', .25 + i * .5, .10 + j * .075, .026, .40, .028, .004)
    with cell('hatch', 6.15, 3.9, 1.0, 1.0):
        B('gun', .5, .5, -.02, 1, 1, .04)
        B('gun', .5, .5, .01, .86, .86, .04, .012)
        for i in range(9):
            for j in range(9):
                m.bar('g', 'gun', (.12 + i * .094 - .02, .12 + j * .094 - (.02 if (i + j) % 2 else -.02), .031), (.12 + i * .094 + .02, .12 + j * .094 + (.02 if (i + j) % 2 else -.02), .031), .010, .006, (0, 0, 1))
        m.tube('g', 'zinc', [(.38, .20, .03), (.38, .20, .07), (.62, .20, .07), (.62, .20, .03)], .010, 8)
    with cell('slats', 6.15, 4.95, 1.8, .95):              # cooling tower fill
        B('dark', .9, .475, -.1, 1.8, .95, .02)
        for i in range(12):
            m.quad('g', 'green', (0, .02 + i * .079, .02), (1.8, .02 + i * .079, .02), (1.8, .085 + i * .079, -.07), (0, .085 + i * .079, -.07))
        for x in (.02, .6, 1.2, 1.78):
            B('zinc', x, .475, .02, .04, .95, .03)
    # flat paint and metal swatches, .3 m each
    sw = ('dark', 'black', 'rubber', 'zinc', 'gun', 'bolt', 'yellow', 'red', 'orange', 'white', 'blue', 'green', 'conc', 'copper', 'off', 'off2', 'frp', 'door', 'glass')
    for i, n in enumerate(sw):
        x, y = (i % 26) * .3, 7.65
        cells['c_' + n] = (x + .06, y + .06, .18, .18)
        B('black' if n == 'glass' else n, x + .15, y + .15, .0, .3, .3, .02)
    # second row: painted things that were flat swatches before. sc: atlas scale, geometry stays in metres
    mat('card', (.30, .19, .105), .85)
    mat('card2', (.24, .15, .08), .9)
    mat('tape', (.42, .31, .17), .35)
    mat('ink', (.05, .035, .03), .8)
    mat('primer', (.16, .11, .085), .7)
    mat('bare', (.34, .33, .32), .42, .8)
    mat('redp', (.33, .028, .018), .38)
    mat('bluep', (.030, .085, .165), .42)
    mat('greenp', (.055, .105, .075), .42)
    mat('ochre', (.36, .20, .03), .5)
    mat('cloth0', (.36, .05, .035), .9)
    mat('cloth1', (.42, .40, .36), .9)
    mat('cloth2', (.035, .12, .10), .9)
    mat('cloth3', (.05, .07, .16), .9)
    W = np.random.default_rng(31)

    def chips(x, y, w, h, n, z=.02):                       # paint gone along the edges and round the handles: primer first, then steel
        for _ in range(n):
            e = W.integers(4)
            a, b = W.random(), abs(W.normal(0, .018)) + .002
            px, py = (x + a * w, y + b) if e == 0 else (x + a * w, y + h - b) if e == 1 else (x + b, y + a * h) if e == 2 else (x + w - b, y + a * h)
            q = W.uniform(.003, .012) * W.uniform(.4, 1)
            for _ in range(int(W.integers(1, 5))):         # ragged: a few small flakes side by side
                ox, oy, k = W.normal(0, q), W.normal(0, q), W.uniform(.5, 1.1)
                m.tube('g', 'primer', [(px + ox, py + oy, z), (px + ox, py + oy, z + .001)], q * k, 5, caps=True)
                if q > .008:
                    m.tube('g', 'bare', [(px + ox, py + oy, z + .001), (px + ox, py + oy, z + .002)], q * k * .55, 5, caps=True)

    def streaks(x, y, w, h, n, z=.02):                     # runs and scuffs
        for _ in range(n):
            a, L = W.random(), W.uniform(.05, .35) * h
            B('primer' if W.random() < .5 else 'dark', x + a * w, y + h * W.uniform(.3, 1) - L / 2, z, W.uniform(.002, .006), L, .001)
    y0 = 5.98
    with cell('locker', 0, y0, .42, 1.28):                 # 1.9 m high, drawn at two thirds
        B('greenp', .21, .64, -.03, .42, 1.28, .04)
        B('greenp', .21, .64, .0, .385, 1.24, .03, .006)
        for i in range(5):
            B('dark', .21, 1.06 + i * .028, .016, .22, .009, .003)
            B('dark', .21, .10 + i * .024, .016, .22, .007, .003)
        B('zinc', .345, .66, .022, .022, .10, .02)
        B('white', .21, .95, .017, .10, .045, .002)
        B('ink', .21, .95, .0185, .07, .008, .001)
        chips(.02, .02, .38, 1.24, 60)
        streaks(.03, .03, .36, 1.2, 9)
    for k, (nm, a, b) in enumerate((('carton', .62, .42), ('carton2', .50, .42))):
        with cell(nm, .46 + k * .66, y0, a, b):
            B('card', a / 2, b / 2, -.03, a, b, .05)
            B('tape', a / 2, b / 2, -.002, .052, b, .004)
            B('card2', a / 2, b * .985, -.002, a, .012, .004)
            if k == 0:
                B('white', a * .24, b * .62, .0, .19, .13, .003)
                for i in range(5):
                    B('ink', a * .24, b * .62 + .045 - i * .02, .002, .15 - .04 * (i % 3), .007, .001)
                for i in (0, 1):                           # this way up
                    B('ink', a * .80 + i * .06, b * .30, .0, .010, .10, .002)
                    m.quad('g', 'ink', (a * .80 + i * .06 - .02, b * .30 + .05, .002), (a * .80 + i * .06 + .02, b * .30 + .05, .002), (a * .80 + i * .06, b * .30 + .085, .002), (a * .80 + i * .06, b * .30 + .085, .002))
            else:
                B('redp', a * .5, b * .30, .0, a * .72, .05, .002)
                B('ink', a * .22, b * .72, .0, .12, .06, .002)
            for _ in range(7):
                B('card2', W.uniform(.05, a - .05), W.uniform(.03, b - .03), .0, W.uniform(.02, .16), .004, .001)
    for k, (nm, mt) in enumerate((('crate', 'bluep'), ('crate2', 'redp'))):
        with cell(nm, .46 + k * .66, y0 + .46, .60, .36):
            B('dark', .3, .18, -.06, .6, .36, .02)
            for y in (.02, .13, .24, .34):
                B(mt, .3, y, .0, .6, .036 if y < .3 else .05, .04)
            for i in range(9):
                B(mt, .02 + i * .07, .18, -.005, .016, .36, .03)
            B('dark', .3, .285, .021, .16, .028, .004)
            chips(0, 0, .6, .36, 14, .022)
    with cell('binders', .46, y0 + .86, 1.26, .36):        # shelf front: files, manuals
        B('dark', .63, .18, -.10, 1.26, .36, .02)
        x = .005
        while x < 1.22:
            w, h = W.uniform(.030, .075), W.uniform(.27, .335)
            if W.random() < .10:
                x += w
                continue
            mt = ('bluep', 'cloth1', 'redp', 'greenp', 'off', 'ochre', 'white', 'dark')[int(W.integers(8))]
            B(mt, x + w / 2, h / 2, W.uniform(-.03, .0), w - .004, h, .06, .003)
            B('white', x + w / 2, h * .68, .032, w * .62, .07, .002)
            B('ink', x + w / 2, h * .68, .034, w * .3, .045, .001)
            x += w
    with cell('hosebox', 1.86, y0, .86, 1.0):              # fire hose cabinet: door with frame, wired glass, stencil, handle
        B('redp', .43, .5, -.04, .86, 1.0, .05)
        B('redp', .43, .5, .0, .80, .94, .03, .008)
        B('gun', .43, .70, .014, .56, .36, .012)
        B('glass', .43, .70, .018, .50, .30, .012)
        B('zinc', .74, .40, .026, .03, .12, .03)
        with m.at((.43, .30, .018)):
            import bpy as _b
            f = _b.data.fonts.load('/System/Library/Fonts/ヒラギノ角ゴシック W7.ttc')
            m.text('g', 'white', '消火栓', f, .15, .002)
        B('white', .43, .13, .016, .52, .03, .002)
        B('yellow', .12, .13, .016, .09, .09, .002)
        bolts(.05, .05, .81, .95, 2, 3, .014)
        chips(.03, .03, .80, .94, 80, .017)
        streaks(.05, .05, .76, .9, 12, .017)
    with cell('toolbox', 1.86, y0 + 1.04, .56, .26):
        B('redp', .28, .13, -.02, .56, .26, .05)
        for y in (.045, .115, .185):
            B('redp', .28, y, .005, .53, .062, .03, .004)
            B('zinc', .28, y + .012, .024, .30, .010, .012)
        chips(0, 0, .56, .26, 26, .022)
    with cell('skirt', 2.80, y0, 2.0, .50):                # base of the cooling tower: ribbed panel, drain plugs, rust line
        B('greenp', 1, .25, -.02, 2, .5, .04)
        for i in range(9):
            B('greenp', .06 + i * .235, .25, .015, .035, .5, .03, .006)
        for y in (.03, .47):
            B('bare', 1, y, .02, 2, .035, .02)
            for i in range(20):
                T('bolt', .05 + i * .1, y, .028, .009, .008, 6)
        chips(0, .05, 2, .4, 90, .003)
        streaks(0, .06, 2, .4, 60, .003)
        for x in (.5, 1.5):
            T('gun', x, .10, .0, .032, .05, 14)
    for k in range(4):                                     # awnings: striped or plain cloth with a lettered valance
        with cell(f'awn{k}', 2.80 + k * .62, y0 + .56, .58, .44):
            for i in range(8):
                B(f'cloth{k}' if i % 2 or k in (1, 3) else 'cloth1', .036 + i * .0725, .22, .0, .0725, .44, .02)
            B('cloth1' if k != 1 else 'cloth2', .29, .035, .012, .58, .06, .01)
            for i in range(6):
                B('ink' if k != 1 else 'cloth1', .09 + i * .08, .037, .018, .045, .030, .002)
    with cell('counter', 5.32, y0, 1.6, .50):              # desk front, plywood edge, cable holes, notes
        B('off2', .8, .25, -.02, 1.6, .5, .04)
        for i in range(3):
            B('off', .27 + i * .53, .24, .0, .50, .43, .03, .006)
            B('zinc', .27 + i * .53, .40, .02, .20, .014, .014)
        B('ochre', .8, .485, .01, 1.6, .03, .05)
        for i in range(4):
            B(('yellow', 'white', 'cloth1', 'yellow')[i], .2 + i * .37, .28 - .05 * (i % 2), .017, .07, .07, .002)
        chips(0, 0, 1.6, .46, 40, .017)
    with cell('board', 5.32, y0 + .56, 1.6, .72):          # planning board: grid, magnets, sheets
        B('white', .8, .36, .0, 1.6, .72, .02)
        for i in range(17):
            B('off2', .05 + i * .094, .40, .011, .003, .56, .001)
        for j in range(8):
            B('off2', .8, .12 + j * .08, .011, 1.52, .003, .001)
        for _ in range(46):
            B(('redp', 'bluep', 'greenp', 'ochre')[int(W.integers(4))], .10 + .094 * W.integers(16), .16 + .08 * W.integers(7), .013, .094 * W.uniform(.6, .95), .045, .002)
        for i in range(3):
            B('card2', .3 + i * .5, .05, .012, .20, .06, .002)
        for a, b, w, h in ((.8, 0, 1.6, .03), (.8, .72, 1.6, .03), (0, .36, .03, .72), (1.6, .36, .03, .72)):
            B('zinc', a, b, .015, w, h, .02)
    # hazard tape, danger plate
    with cell('hazard', 0, 7.3, 4.0, .3):
        B('yellow', 2, .15, .0, 4, .3, .02)
        for i in range(-1, 14):
            m.quad('g', 'dark', (i * .3 + .0, 0, .012), (i * .3 + .15, 0, .012), (i * .3 + .45, .3, .012), (i * .3 + .30, .3, .012))
    B('dark', 8.2, 4, .05, .4, 8.4, .1)
    B('dark', -.2, 4, .05, .4, 8.4, .1)
    uv = {k: [round(q, 6) for q in ((x + .004) / S, (y + .004) / S, (x + w - .004) / S, (y + h - .004) / S, w, h)] for k, (x, y, w, h) in cells.items()}
    bake('kit', m, S, S, SIZE, extra=dict(cells=uv), dirt=1.0)
