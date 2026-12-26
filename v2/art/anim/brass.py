"""BRASS only: a boiler with a round belly, short legs and a steam cylinder on the right forearm. Hooked into
clips.solved (keys) and export_clips (the bones of his gauges, flywheel, lids and chimneys). No other robot reads this."""
import math
import numpy as np
import solver as S

NAME = 'brass'


def _near(keys, f):
    return min(keys, key=lambda q: abs(q[0] - f))


def keys(c):
    """After the common keys, before the solver."""
    if S.BODY != NAME or not hasattr(c, 'ch') or c.info.get('additive'):
        return c
    n = c.name
    if n in OWN:                                                    # his own way to stand, to walk and to be hit: written for a boiler, not for a boxer
        return OWN[n](c)
    # the belly leads: no brawler's hunch over a round boiler. What the common clips lean forward is taken back in part
    if not c.info.get('air') and not c.info.get('body') and n[:5] not in ('throw', 'tripp', 'ko', 'ko_tr') and n[:7] not in ('no_legs', 'one_leg') and not n.startswith(('ko', 'hit_launch', 'sweep')):
        STC, STP = S.STANCE['chest'][1], S.STANCE['pel'][1]
        for ch, ref, k in (('chest', STC, .34), ('pel', STP, .25)):
            c.ch[ch] = [(f, (v[0], v[1] - k * max(0, min(v[1], 60) - max(ref, 0)), *v[2:]), m) for f, v, m in c.ch[ch]]
    # 260 kg of boiler arrive after the bones: belly and shoulders run on and swing back, slower than on a wiry frame
    for a in c.contacts[:1]:
        f = a['frame']; y = [q for q in c.ch['chest'] if q[0] <= f + .01]; back = [q for q in y if q[0] <= f - 3]
        turn = np.clip((y[-1][1][0] - back[-1][1][0]) / 60, -1, 1) if back else 0
        c.ring(f + 2, 'chest', (3.6 * turn, 2.4, 1.6 * turn), 4.6, .13).ring(f + 1, 'pel', (1.6 * turn, 1.2, 1.0 * turn), 4.2, .15)
    for f, e, v in [q for q in c.events if q[1].startswith('step_') and q[2] >= .5][:4]:
        if not c.loop:
            c.ring(f + .6, 'chest', (0, 2.0 * v, 0), 5.0, .17)
    # two buckets of 30 cm hide a small head: until the blow lands no fist passes in front of his face
    if c.contacts and not c.info.get('air') and not n.startswith(('throw', 'low_', 'sweep')):
        t0 = c.contacts[0]['frame']; e_ = c.contacts[0]['effector']
        for q in 'LR':
            stop = t0 - 1.5 if e_ == 'fist' + q else c.n
            c.ch['h' + q] = [(f, ((v[0], max(v[1], .24), min(v[2], -.13), *v[3:]) if 0 < f < stop and len(v) > 3 and v[0] > .16 and abs(v[1]) < .34 and v[2] > -.13 else v), m) for f, v, m in c.ch['h' + q]]
    if n.startswith(('low_', 'block_low')):                         # his boots are long: a heel that high drives the toe into the floor
        c.foot['R'] = [(f, (*v[:4], min(v[4], 34), *v[5:]), m) for f, v, m in c.foot['R']]
    if n == 'sig_boiler_punch':                                     # the left arm is a gunsight: straight at him, one finger out
        for ch in ('hL', 'eL', 'gL', 'tL', 'uL'):
            c.ch[ch] = [q for q in c.ch[ch] if not 2 < q[0] < 17]
        c.k(3, hL=(.42, .22, -.16), eL=(-.1, .9, -.7), gL=.9, tL=20); c.k(6.5, hL=(.86, .02, -.10), eL=(-.05, .8, -.8), gL=1, tL=60, uL=(16, 6)); c.k(8, hL=(.84, .02, -.13), gL=1, tL=60, uL=(15, 5))
        c.k(10, hL=(.87, .0, -.09), gL=1, tL=60); c.k(14, hL=(.86, .0, -.10), gL=1, tL=60, uL=(16, 6)); c.point = {'L': [(3.4, 0), (5.4, 1), (14.2, 1), (16, 0)]}
        c.ch['head'] = [(f, (v[0] + 2, v[1], v[2]) if 5 <= f <= 14 else v, m) for f, v, m in c.ch['head']]
    if n in ('select', 'win_b'):
        (_knock if n == 'select' else _drum)(c)
    return c


def _clear(c, a, b, chs):
    for ch in chs:
        c.ch[ch] = [q for q in c.ch[ch] if not a < q[0] < b]


def _knock(c):
    """He does not trust the needle: bends his neck, raps the glass three times, listens, is content."""
    _clear(c, 54, 122, ('hL', 'eL', 'gL', 'tL', 'uL')); _clear(c, 50, 126, ('head',)); full = lambda x, y, z: (x, y, z, 1)
    c.k(54, hL=(.174, .42, -.44, 1), eL=(-.7, .9, -.5), gL=.72); c.k(66, hL=full(.56, .30, -.10), eL=(-.05, 1, -.55), gL=1, tL=10, uL=(6, 2))
    for f in (72, 78, 86):
        c.k(f - 2.4, hL=full(.49, .29, -.05)); c.k(f, hL=full(.375, .255, -.055), m='hit'); c.k(f + 1.6, hL=full(.42, .27, -.05)); c.event(f, 'gauge_knock', .5)
        c.ring(f, 'chest', (0, .8, 0), 9, .3)
    c.k(104, hL=full(.52, .33, -.10), gL=1); c.k(122, hL=(.174, .42, -.44, 1), eL=(-.7, .9, -.5), gL=.72, tL=18, uL=(3, 1))
    _clear(c, 72, 144, ('hR', 'gR')); r = [q for q in c.ch['hR'] if q[0] == 72][0][1]                # the big fist waits below, the dials stay in sight
    c.k(108, hR=r, gR=.75); c.ch['tR'] = [(q[0], (min(q[1][0], 24),), q[2]) for q in c.ch['tR']]
    for f, *v in ((50, 24, 6, 3), (62, 2, 34, 6), (84, 0, 36, 6), (92, 6, 30, 16), (108, 8, 26, 18), (118, -20, 8, -2), (126, -28, 14, -3)):
        c.k(f, head=tuple(v))


def _drum(c):
    """Win: drums a march on his own belly, throws the head back and blows the whistle."""
    n = c.n
    for ch in c.ch:
        c.ch[ch] = [q for q in c.ch[ch] if q[0] == 0]
    c.w = {'L': [], 'R': []}; c.add, c.events = [], []
    for s in 'LR':
        c.foot[s] = [q for q in c.foot[s] if q[0] == 0]
    base = dict(hip=(.0, -.02, -.075), pel=(-56, -5, 0), chest=(-58, -12, 0), head=(-48, 4, 0), eL=(-.25, 1, -.35), eR=(-.25, 1, -.35), gL=.25, gR=.35, tL=24, tR=24, uL=(4, 2), uR=(4, 2))
    c.step('R', 6, 15, x=-.24, y=-.17, yaw=-86, ref=0, lift=.05, heel=0, land='heel', peel=22); c.step('L', 16, 24, x=.27, y=.02, yaw=-34, ref=0, lift=.05, heel=0, land='heel', peel=22)
    up, dn = (.60, .34, -.10, 1), (.437, .245, -.21, 1); c.k(26, **base, hL=up, hR=up)
    beats = [(34, 'L'), (42, 'R'), (50, 'L'), (54, 'R'), (58, 'L'), (66, 'R'), (74, 'L'), (78, 'R'), (82, 'L'), (90, 'R')]
    for i, (f, s) in enumerate(beats):
        o = 1 if s == 'L' else -1; h = 'h' + s
        c.k(f - 4, **{h: up}); c.k(f, 'hit', **{h: dn}); c.k(f + 2, **{h: (.545, .27, -.16, 1)}); c.event(f, 'belly', .5 + .05 * i); c.ring(f, 'chest', (1.6 * o, -1.2, 1.4 * o), 7, .22)
        c.k(f, hip=(.0, -.02 + .018 * o, -.095), pel=(-56, -5, 3 * o), chest=(-58, -12, -3 * o), head=(-46 + 4 * o, 3, 5 * o)); c.k(f + (3 if i in (2, 3, 6, 7) else 5), hip=(.0, -.02, -.070))
    c.k(100, hip=(-.01, -.02, -.170), pel=(-58, 6, 0), chest=(-60, 10, 0), head=(-52, 18, 0), hL=(.40, .44, -.32, 1), hR=(.40, .44, -.32, 1), gL=.8, gR=.8)
    P = dict(hip=(.03, -.02, -.040), pel=(-58, -6, 0), chest=(-60, -16, 0), head=(-52, -20, 0), hL=(.20, .66, .02, 1), hR=(.20, .66, .02, 1), eL=(-.3, 1, -.5), eR=(-.3, 1, -.5), tL=-40, tR=-40, gL=.15, gR=.15, uL=(-4, 10), uR=(-4, 10))
    c.k(110, 'hit', **P); c.event(110, 'whistle', 1.0); c.k(122, hip=(.03, -.02, -.055), chest=(-60, -13, 0)); c.k(132, hip=(.03, -.02, -.038), chest=(-60, -17, 0)); c.k(n, **{**P, 'head': (-50, -12, 0)})
    c.hold('L', n); c.hold('R', n); c.ring(110, 'chest', (0, -2.4, 0), 6, .16)


# ---------------------------------------------------------------- his own way to stand, walk, and take a blow
A3 = lambda b, d, a=1.0: tuple(x + a * y for x, y in zip(b, d))
HAND = lambda q: (*S.STYLE['h' + q], 1)                             # the hands of the stance, seen from the chest
IDLE = 480                                                          # 16 s: eight slow rocks, three habits. A fight that waits two seconds sees the first one
DRUMS, KNOCKS = (90, 100, 114), (238, 248, 262)


def _over(c, ch, keys):
    """Replaces what a channel does between the first and the last key."""
    a, b = keys[0][0], keys[-1][0]; c.ch[ch] = [q for q in c.ch[ch] if not a < q[0] < b] + [(f, v, m[0] if m else '') for f, v, *m in keys[1:-1]]


def idle(_):
    """700 kg of water that never lies still: the boiler rolls from boot to boot once in two seconds, the belly goes first, shoulders
    and fists come late, and at every end the load settles once more. In between he drums on his belly (here, hit here), raps
    the glass of his gauge until the needle jumps, and takes a deep breath of steam that lifts his shoulders."""
    b = S.STANCE; c = S.Clip('idle', IDLE, loop=True, cells=12, note='loop, eight rocks of 60 frames, habits at 71, 220 and 366')
    for ch in c.ch:
        c.ch[ch] = []
    c.k(0, **b); per = 60; bump = lambda f, a, z, e: float(S.smooth((f - a) / e) * (1 - S.smooth((f - z + e) / e)))
    for f in range(0, IDLE, 3):
        p = 2 * math.pi * f / per; w = lambda ph, m=1: math.sin(m * p - ph) + math.sin(ph)                                             # zero at frame 0
        slosh = (1 - math.cos(2 * p)) + .35 * (1 - math.cos(4 * p)); br = bump(f, 366, 440, 26); k = 1 - .45 * max(bump(f, 74, 134, 14), bump(f, 224, 282, 14))
        c.k(f, hip=A3(b['hip'], (.040 * w(.2) * k + .020 * br, .040 * w(0) * k, -.020 * slosh * k + .055 * br)),
            pel=A3(b['pel'], (3.5 * w(.4) * k, 3.2 * w(.5) * k - 5 * br, 5.2 * w(0) * k)),
            chest=A3(b['chest'], (-5.0 * w(.9) * k, 4.2 * w(1.15) * k + 1.2 * w(.8, 2) - 12 * br, -4.6 * w(.7) * k)),
            head=A3(b['head'], (1.2 * w(1.2), .8 * w(1.4, 2) - 5 * br, 3.0 * w(1.1))),
            hL=(*A3(HAND('L')[:3], (.034 * w(1.5) - .20 * br, .012 * w(1.2) + .16 * br, .036 * w(1.3, 2) - .16 * br)), 1),
            hR=(*A3(HAND('R')[:3], (.026 * w(1.7) - .06 * br, .014 * w(1.4) + .10 * br, .030 * w(1.6, 2) + .04 * br)), 1),
            uL=A3(b['uL'], (1.5 * w(1.2), 2.4 * w(1.3, 2) + 11 * br)), uR=A3(b['uR'], (1.5 * w(1.4), 2.2 * w(1.6, 2) + 11 * br)), jaw=7 * bump(f, 404, 452, 9))
    # he does not trust the needle: two raps, a look, one more
    full = lambda x, y, z: (x, y, z, 1); at = lambda ch, f: tuple(min(c.ch[ch], key=lambda q: abs(q[0] - f))[1])
    r = [(220, at('hL', 220)), (231, full(.56, .30, -.10))]
    for f in KNOCKS:
        r += [(f - 2.6, full(.50, .29, -.045)), (f, full(.375, .255, -.055), 'hit'), (f + 2, full(.43, .27, -.05))]; c.event(f, 'gauge_knock', .5); c.ring(f, 'chest', (0, .9, 0), 9, .3)
    _over(c, 'hL', r + [(269, full(.53, .31, -.09)), (286, at('hL', 286))]); c.k(220, eL=b['eL'], tL=b['tL']); c.k(231, eL=(-.05, 1, -.55), tL=10); c.k(269, eL=(-.05, 1, -.55), tL=10); c.k(286, eL=b['eL'], tL=b['tL'])
    # here, hit here
    r = [(71, at('hR', 71)), (82, full(.60, .34, -.12))]
    for i, f in enumerate(DRUMS):
        r += [(f - 3.2, full(.63, .34, -.09)), (f, full(.437, .245, -.21), 'hit'), (f + 2.4, full(.53, .28, -.16))]; c.event(f, 'belly', .5 + .1 * i); c.ring(f, 'chest', (-1.4, -1.5, -1.2), 7, .22); c.ring(f, 'pel', (0, 1.0, .8), 6, .2)
    _over(c, 'hR', r + [(122, full(.54, .36, -.20)), (142, at('hR', 142))]); c.k(71, eR=b['eR'], tR=b['tR']); c.k(82, eR=(-.25, 1, -.35), tR=24); c.k(122, eR=(-.25, 1, -.35), tR=24); c.k(142, eR=b['eR'], tR=b['tR'])
    for ch, ks in (('gR', ((160, 1), (165, .72), (173, 1), (366, 1), (384, .70), (430, .70), (444, 1))), ('gL', ((184, 1), (189, .74), (197, 1), (366, 1), (384, .66), (430, .66), (444, 1)))):
        for f, g in ks:
            c.k(f, **{ch: g * b[ch][0]})
    for s in 'LR':                                                  # the boot without the load comes up at the heel, wide boots tip on their edge
        c.foot[s] = []
    for f in range(0, IDLE, 6):
        w = math.sin(2 * math.pi * f / per); c.place('L', f, heel=S.HEELUP['L'] + 5 * max(0, -w)); c.place('R', f, heel=S.HEELUP['R'] + 7 * max(0, w))
    return c


def _march(c, d):
    """A locomotive on legs. The boiler rolls over the standing boot, the belly runs ahead, and both fists turn like coupling rods:
    round once with every double step, half a turn apart. Backwards he only shuffles, and leans the other way."""
    n = c.n; b = S.STANCE; foot = {s: list(c.foot[s]) for s in 'LR'}; ev = list(c.events)
    for ch in ('hip', 'pel', 'chest', 'head', 'hL', 'hR', 'uL', 'uR', 'eL', 'eR'):
        c.ch[ch] = []
    c.add = []; g = 1.0 if d > 0 else .55
    for s in 'LR':                                                  # higher off the floor, and down flat with all he has
        c.foot[s] = [(f, (v[0], v[1], v[2] + (.035 * g if v[2] > S.SOLE + .05 else 0), *v[3:]), m) for f, v, m in foot[s]]
    for f in range(0, n, 1):
        p = 2 * math.pi * f / n; q = 2 * p; stamp = max(0, math.cos(q - .55)) ** 3                                                        # p = 0: the left boot lands
        r = lambda ph: (.36 + .115 * g * d * math.cos(p - ph), .45, -.255 - .095 * g * math.sin(p - ph), 1)
        c.k(f, hip=((.045 if d > 0 else -.02) + .018 * math.cos(q), .070 * g * math.sin(p - .15), -.150 - .050 * g * stamp + .012 * g * math.cos(q - 2.6)),
            pel=(-28 - 11 * d * math.cos(p), (-7 if d > 0 else 5) + 2.5 * g * math.cos(q), 9.0 * g * math.sin(p - .1)),
            chest=(-27 + 9 * d * math.cos(p - .5), (-9 if d > 0 else 9) + 4.5 * g * math.cos(q - 1.4), -6.5 * g * math.sin(p - .55)),
            head=(-6 + 1.5 * math.cos(p - .6), 10 + 2.6 * g * math.cos(q - 2.0), -3.0 * g * math.sin(p - .9)),
            hL=r(0), hR=r(math.pi), eL=(-.35, 1, -.5), eR=(-.45, 1, -.5), uL=(4 + 4 * math.cos(p), 3 + 5 * g * math.cos(q - 1.6)), uR=(3 - 4 * math.cos(p), 3 + 5 * g * math.cos(q - 1.8)))
    c.events = [(f, e, .85 * g + .1) for f, e, v in ev]
    for f in (0, 13):
        c.ring(f + 1, 'chest', (0, 2.0 * g, 1.2 if f else -1.2), 9, .24)
    return c


def _redo(c, chs):
    for ch in chs:
        c.ch[ch] = []
    c.add = []


def _bell(c, a, hz, f0=1, dec=.105):
    """The blow rings the boiler: it rocks on the hips, back first, slower and longer than a frame of beams would."""
    c.ring(f0, 'chest', (0, -a, .35 * a), hz, dec); c.ring(f0 + .8, 'pel', (0, .55 * a, -.2 * a), hz, dec); c.ring(f0 + 1.6, 'head', (0, -1.2 * a, .5 * a), hz * 1.25, dec)
    return c


def hit_high(c):
    """A jab at the helmet. The head is small and sits on a boiler: it is knocked askew, the belly does not care and rolls on."""
    _redo(c, ('hip', 'pel', 'chest', 'head', 'hL', 'hR', 'eL', 'eR', 'uL', 'uR', 'jaw')); b = S.STANCE; k = lambda x, y, z: (x, y, z, 1)
    c.k(0, hip=(-.02, -.012, -.185), pel=(-26, -7, -2), chest=(-15, -15, 5), head=(26, -8, 22), hL=k(.55, .44, -.16), hR=k(.28, .58, -.36), jaw=13, eL=(-.2, 1, -.75), eR=(-.4, 1, -.6), uL=(6, 4), uR=(4, 4))
    c.k(2.6, head=(40, -22, 30)); c.k(4, hip=(-.085, .010, -.195), chest=(-8, -21, 8), pel=(-22, -12, -4), hL=k(.52, .56, -.06), hR=k(.30, .66, -.26), uL=(4, 10), uR=(2, 10), jaw=15)
    c.k(8, head=(20, 6, 6)); c.k(9.5, hip=(-.07, -.03, -.225), chest=(-22, -2, -3), pel=(-28, 1, 2), hL=k(.53, .48, -.24), hR=k(.28, .60, -.42), jaw=8)
    c.k(13, head=(-14, 18, -9), chest=(-28, -13, -2)); c.k(17, head=(2, 6, 4), hip=(-.01, .006, -.180), pel=(-28, -8, 0), jaw=11); c.k(21, head=(-8, 13, -1), chest=(-24, -10, 0), hL=HAND('L'), hR=HAND('R'), eL=b['eL'], eR=b['eR'], uL=b['uL'], uR=b['uR'], jaw=3)
    c.k(30, **{q: b[q] for q in ('hip', 'pel', 'chest', 'head', 'jaw')}, hL=HAND('L'), hR=HAND('R')); return _bell(c, 4.5, 4.6)


def hit_mid(c):
    """Into the belly. That is what it is there for: the fist stops on the plate, the whole barrel is pushed back and swings in again,
    both arms fly out to the sides, and the shoulders shake with laughing before it hangs still."""
    _redo(c, ('hip', 'pel', 'chest', 'head', 'hL', 'hR', 'eL', 'eR', 'uL', 'uR', 'jaw')); b = S.STANCE; k = lambda x, y, z: (x, y, z, 1)
    c.k(0, hip=(-.075, -.012, -.200), pel=(-28, 9, 0), chest=(-24, 7, 2), head=(-6, 22, 3), hL=k(.60, .46, -.10), hR=k(.40, .60, -.24), jaw=14, eL=(-.2, 1, -.6), eR=(-.3, 1, -.5), uL=(10, 4), uR=(10, 4))
    c.k(3.5, hip=(-.150, -.02, -.215), pel=(-27, 15, 0), chest=(-22, 14, 3), head=(-4, 30, 4)); c.k(5, hL=k(.46, .70, .02), hR=k(.34, .74, -.06), uL=(4, 14), uR=(4, 14), gL=.55, gR=.6)
    c.k(9, hip=(-.02, -.02, -.180), pel=(-30, -14, 0), chest=(-26, -20, -2), head=(-6, -4, -3), jaw=16); c.k(11, hL=k(.42, .66, -.16), hR=k(.26, .72, -.24))
    for i, f in enumerate((13, 16.5, 20)):                          # ha, ha, ha
        c.k(f, chest=(-24, -9 + i, 0), hip=(-.01, -.01, -.205 + .012 * i), jaw=4, uL=(3, 0), uR=(3, 0)); c.k(f + 1.7, chest=(-24, -15 + 2 * i, 0), hip=(.0, -.01, -.180 + .005 * i), jaw=15 - 3 * i, uL=(4, 11 - 3 * i), uR=(4, 11 - 3 * i))
    c.k(15, head=(-8, 2, 3)); c.k(21, head=(-6, 8, -1)); c.k(23, hL=HAND('L'), hR=HAND('R'), eL=b['eL'], eR=b['eR'], gL=1, gR=1, pel=(-28, -7, 0))
    c.k(30, **{q: b[q] for q in ('hip', 'pel', 'chest', 'head', 'uL', 'uR', 'jaw')}, hL=HAND('L'), hR=HAND('R')); return _bell(c, 3.0, 3.6)


def hit_heavy(c):
    """A boot in the boiler. He does not fold: he tips back on his heels like a barrel, rows with both arms to stay up, hangs there,
    and drops back onto flat soles with everything he weighs."""
    _redo(c, ('hip', 'pel', 'chest', 'head', 'hL', 'hR', 'eL', 'eR', 'uL', 'uR', 'jaw')); b = S.STANCE; k = lambda x, y, z: (x, y, z, 1)
    c.k(0, hip=(-.085, -.01, -.185), pel=(-27, -4, 0), chest=(-23, -2, 3), head=(-6, 24, 4), hL=k(.64, .36, -.12), hR=k(.50, .48, -.20), eL=(-.1, 1, -.8), eR=(-.3, 1, -.7), jaw=14, uL=(12, 2), uR=(12, 2))
    c.k(3, hip=(-.20, -.02, -.150), chest=(-20, -18, 4), pel=(-26, -16, -2), head=(-4, 30, 4)); c.k(5, hL=k(.52, .58, .14), hR=k(.46, .62, .10), eL=(-.2, 1, -.4), eR=(-.2, 1, -.4), uL=(8, 12), uR=(8, 12), gL=.45, gR=.45)
    c.k(8, hip=(-.27, -.02, -.170), pel=(-27, -24, -1), chest=(-18, -34, 5), head=(0, -14, 8), hL=k(.10, .72, .20), hR=k(.40, .66, .22)); c.k(10.5, hL=k(-.02, .74, -.06), hR=k(.02, .76, .16), chest=(-24, -33, 2))
    c.k(13, hip=(-.20, -.02, -.300), pel=(-28, 6, 1), hL=k(.34, .62, -.34), hR=k(-.04, .74, -.12), head=(-4, 10, 2)); c.k(15.5, chest=(-26, 20, -2), hip=(-.13, -.015, -.335), pel=(-29, 12, 0), head=(-8, 34, -3), hR=k(.24, .62, -.48), jaw=3, uL=(3, -6), uR=(3, -6))
    c.k(19, hip=(-.04, -.012, -.235), chest=(-25, 8, 0), pel=(-28, 2, 0), head=(-6, 14, 2), hL=k(.54, .44, -.26), hR=k(.27, .57, -.42), gL=1, gR=1); c.k(22.5, hip=(.02, -.01, -.150), chest=(-24, -13, 0), pel=(-28, -8, 0), jaw=6)
    c.k(30, **{q: b[q] for q in ('hip', 'pel', 'chest', 'head', 'eL', 'eR', 'uL', 'uR', 'jaw')}, hL=HAND('L'), hR=HAND('R')); c.ring(14, 'chest', (0, 3.4, 0), 5, .16); c.ring(14.5, 'pel', (0, -1.6, 0), 5, .16); return c


def getup(c, t0):
    """14 frames from the back to the stance. He cannot sit up over that belly: he rocks. Boots up, back over the round boiler, and
    with the swing forward onto two flat soles, both fists on the floor beside him; then the legs lift 700 kg, the belly first."""
    k = lambda f, **kw: c.k(t0 + f, **kw); n = t0 + 14; b = S.STANCE; h = lambda x, y, z: (x, y, z, 1)
    k(2.4, pel=(-16, -112, 0), chest=(-16, -100, 0), head=(-8, -66, 0), hip=(-.10, 0, -.735), hL=h(.30, .72, .10), hR=h(.24, .76, .06), jaw=10, eL=(-.4, 1, .1), eR=(-.4, 1, .1))
    k(5.2, pel=(-24, -52, 2), chest=(-22, -36, 2), head=(-8, 0, 0), hip=(-.10, 0, -.700), hL=h(.12, .70, -.42), hR=h(.06, .74, -.44), gL=1, gR=1, jaw=14)
    k(7.8, pel=(-28, 10, 2), chest=(-24, 30, 0), head=(-8, 32, 0), hip=(-.10, 0, -.450), hL=h(.34, .60, -.50), hR=h(.26, .62, -.52), jaw=4)
    k(10.4, pel=(-28, 18, 0), chest=(-26, 30, -2), head=(-8, 32, 0), hip=(-.03, .01, -.300), hL=h(.50, .46, -.42), hR=h(.36, .56, -.46), uL=(3, 9), uR=(3, 9))
    k(12.4, pel=(-28, -10, 0), chest=(-24, -8, 0), head=(-7, 12, 0), hip=(.035, 0, -.180), hL=h(.54, .42, -.24), hR=h(.30, .58, -.40))
    k(14, **b)
    for s, K in (('L', ((2.4, .60, .14, -.16, 10), (4.6, .56, .14, -.34, 0))), ('R', ((2.4, .56, .18, -.12, 14), (5.4, .50, .18, -.36, 0)))):
        for f, *q in K:
            c.legkey(s, t0 + f, *q)
        c.foot[s] = [q for q in c.foot[s] if q[0] < t0]
    c.k(t0 + 3.6, kfL=1); c.k(t0 + 6, kfL=0); c.k(t0 + 4.2, kfR=1); c.k(t0 + 6.8, kfR=0)
    F = {'L': (*S.FEET['L'][:2], S.SOLE, S.FEET['L'][2], 0), 'R': (*S.FEET['R'][:2], S.SOLE, S.FEET['R'][2], 0)}
    for s, f in (('L', 6), ('R', 6.8)):
        c.fk(s, t0 + f, *F[s], ref=n, m='hit'); c.hold(s, n)
    c.kpole['L'] = [(0, (1, .2, .2), ''), (n, (1, .2, .2), '')]; c.kpole['R'] = [(0, (1, .3, .2), ''), (n, (1, .3, .2), '')]
    c.events += [(t0 + 5, 'hand_R', .6), (t0 + 6, 'step_L', .8), (t0 + 6.8, 'step_R', .9)]


OWN = dict(idle=idle, walk_f=lambda c: _march(c, 1), walk_b=lambda c: _march(c, -1), hit_high=hit_high, hit_mid=hit_mid, hit_heavy=hit_heavy)


# ---------------------------------------------------------------- the small bones
def _env(n, pts):
    f, v = zip(*sorted(pts)); t = np.arange(n + 1.0); i = np.clip(np.searchsorted(f, t, 'right') - 1, 0, len(f) - 2) if len(f) > 1 else None
    if i is None:
        return np.full(n + 1, v[0])
    f, v = np.array(f, float), np.array(v, float); u = np.clip((t - f[i]) / np.maximum(f[i + 1] - f[i], 1e-6), 0, 1); return v[i] + (v[i + 1] - v[i]) * u * u * (3 - 2 * u)


def gears(c, s):
    """name -> (local axis, degrees per frame). Pressure, flywheel, lids, chimneys, weather valves. In an additive
    clip the angles come on top of whatever runs below."""
    n = len(s['Q']) - 1; t = np.arange(n + 1.0); nm = c.name; X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); w = 2 * math.pi * t / max(n, 1); o = {}
    lo, wa, turns, lid = .42, .42, max(1, round(n / 60 * .9)), np.zeros(n + 1)
    p = lo + .020 * np.sin(2 * w) + .008 * (np.sin(7 * w)); q = wa + .012 * np.sin(w)
    if nm.startswith('sig_'):
        p = _env(n, [(0, .42), (5, .55), (13.8, .97), (17, .99), (20, .30), (27, .24), (n, .42)]) + .012 * np.sin(t * 2.3) * _env(n, [(0, 0), (12, 1.6), (18, 0), (n, 0)]); turns = 3; lid = _env(n, [(0, 0), (6, 13), (18, 15), (24, -14), (32, -6), (n, 0)])
    elif c.contacts:
        f = c.contacts[0]['frame']; p = _env(n, [(0, .42), (max(1, f - 1), .66), (f + 5, .34), (n, .42)]); lid = _env(n, [(0, 0), (max(1, f - 1), 11), (f + 5, 6), (n, 0)]); turns = max(1, turns + 1)
    elif nm.startswith(('hit', 'guard_b', 'tripped', 'thrown')):
        p = np.clip(.42 + _env(n, [(0, 0), (3, .30), (12, .10), (n, 0)]) + .16 * np.exp(-t / 7) * np.sin(t * 1.7), 0, 1); lid = _env(n, [(0, 0), (2, -20), (10, 10), (n, 0)])
    elif nm.startswith('ko'):
        p = _env(n, [(0, .42), (4, .92), (max(8, n * .8), .03), (n, .02)]) if not c.loop and n > 10 else np.full(n + 1, .02); turns = 0; lid = _env(n, [(0, 0), (6, -16), (max(10, n * .7), 24), (n, 24)]) if not c.loop and n > 10 else np.full(n + 1, 24.)
    elif nm.startswith('block'):
        p = p + .05; lid = np.full(n + 1, 8.)
    elif nm == 'select':
        p = _env(n, [(0, .42), (66, .42), (71, .42), (73, .58), (77, .55), (79, .70), (85, .66), (87, .44), (93, .47), (n, .42)]); q = q + .02 * np.sin(5 * w)
    elif nm == 'win_b':
        p = _env(n, [(0, .42), (30, .5), (96, .93), (108, .96), (118, .35), (n, .42)]) + .02 * np.sin(t * .8); turns = 4; lid = _env(n, [(0, 0), (100, 6), (112, -16), (n, -6)])
    elif nm == 'idle':                                                # the needle jumps with every rap; it swings with the breath
        turns = 7; p = lo + .020 * np.sin(2 * np.pi * t / 60) + .010 * np.sin(2 * np.pi * t / 20) + .15 * _env(n, [(0, 0), (372, 0), (404, 1), (412, -.2), (450, 0), (n, 0)])
        for i, f in enumerate(DRUMS + KNOCKS):
            u = np.clip(t - f, 0, None); p = p + (.13, .15, .18, .19, .22, .26)[i] * (t >= f) * np.exp(-u / 2.6) * np.cos(u * 1.15)
        lid = _env(n, [(0, 0), (76, 0), (82, -13), (118, -13), (126, 4), (134, 0), (226, 0), (232, 12), (266, 12), (278, 0), (372, 0), (392, 16), (430, 20), (446, 0), (n, 0)])
    if nm == 'hurt_add':
        p = lo + .33 + .03 * np.sin(3 * w) + .02 * np.sin(11 * w); q = wa - .22 + 0 * t; turns = 0; lid = np.full(n + 1, 7.)
    if nm == 'limp_add':
        p, q, turns, lid = lo + 0 * t, wa + 0 * t, 0, 0 * t
    if c.loop and nm in ('idle', 'hurt_idle', 'select'):                  # blinks, once with one eye only
        for f, k in ((.24 * n, 1), (.71 * n, 1)) if nm != 'idle' else ((40, 1), (150, 1), (208, 1), (306, 1), (346, 1), (351, 1), (462, 1)):
            lid = lid + 46 * np.exp(-((t - f) / 1.9) ** 2)
    o['x_gauge_L'] = Y, -(p - lo) * 264; o['x_gauge_R'] = Y, -(q - wa) * 264
    if turns:
        e = t / n if c.loop else _env(n, [(0, 0), (n, 1)]) * .35 + .65 * t / n
        o['x_flywheel'] = Y, 360 * turns * e
        o['x_valve_01'] = Y, 60 * np.sin(w) * (1 if c.loop else 0)
    o['x_lid_L'] = X, lid; o['x_lid_R'] = X, lid * (1 if nm != 'select' else .55)
    if nm not in ('hurt_add', 'limp_add'):                               # chimneys rattle on their elbows
        G, P = s['G'][:, S.RIG.i['spine_03']], s['X'][:, S.RIG.i['neck']]; D = G @ S.RIG.R[S.RIG.i['spine_03']].T
        a = np.zeros_like(P); a[1:-1] = np.diff(P, 2, axis=0); a = S.mv(S.T(D), a)
        if c.loop:
            a[0] = a[-1] = (a[1] + a[-2]) / 2; a3 = np.concatenate([a[:-1]] * 3 + [a[-1:]])
        else:
            a3 = a
        for b, hz, sg in (('x_stack_L', 5.4, 1), ('x_stack_R', 4.3, -1)):
            y = S.spring(np.stack([a3[:, 1] * 150, a3[:, 0] * 150], -1), hz, .12); y = y[n:2 * n + 1] if c.loop else y; y = 2.6 * np.tanh(y / 2.6)
            if not c.loop:
                y = y * np.clip((n - t) / 6, 0, 1)[:, None]
            o[b] = Z, y[:, 0]; o[b + '.x'] = X, y[:, 1]
    return o
