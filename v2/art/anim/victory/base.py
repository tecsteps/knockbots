"""Helpers for victory moves. A move is a solver.Clip like every other clip (see ../solver.py for the
channels), plus an eye channel and a living hold. Stage yaw: 0 looks at the loser, -90 into the camera.
KB_ANIM_SRC: another copy of v2/art/anim to solve with (default: the folder above)."""
import math
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.environ.get('KB_ANIM_SRC', os.path.dirname(HERE))
sys.path[:0] = [HERE, SRC, os.path.join(SRC, 'tools')]
import clips as CL
import solver as S
from solver import SOLE, STANCE, Clip

MOVES = {}                         # name -> builder of the move
HOLDS = {}                         # name -> (heave amplitude, period, extra(c, end pose))
OPEN, FIST = 0.12, 1.0
EASY = dict(hip=(.0, -.02, -.035), pel=(-58, 0, 0), chest=(-62, -3, 0), head=(-56, 2, 0), hL=(.13, .39, -.462, 1), hR=(.13, .39, -.462, 1), eL=(-.7, .8, -.5), eR=(-.7, .8, -.5),
            tL=20, tR=20, bL=(0, 0), bR=(0, 0), gL=1, gR=1, uL=(3, 0), uR=(3, 0))       # guard down, chest to the camera
HIPS = dict(hL=(.07, .40, -.44, 1), hR=(.07, .40, -.44, 1), eL=(-.6, 1, .1), eR=(-.6, 1, .1), tL=30, tR=30, uL=(-6, 3), uR=(-6, 3))      # fists on the hips
add = CL._add


def move(name, frames, hold=None):
    """hold: (amplitude, period in frames that divides 120, looks) of the endless loop after the move.
    looks: head keys [(frame, dyaw, dpitch, droll)] relative to the last pose."""
    def reg(fn):
        def build():
            c = Clip(name, frames, end=False, cells=12, cz=1.1); c.eye = [(0, .12, .05, 0)]; fn(c)
            for s in 'LR':
                if c.last(s, frames)[0] < frames:
                    c.hold(s, frames)
            q = BEATS.get(name, {})
            for i in range(2):
                for f, what, v in q.get('ev', []): c.event(frames + f + i * q.get('n', 240), what, v)
            return c
        MOVES[name] = build; FRAMES[name] = frames; HOLDS[name] = hold or (1, 60, [])
        return build
    return reg


def lids(c, f, up, low=.05, tilt=0):
    """Outer shutters of the lens: 0 wide open, 1 shut; tilt > 0 frowns, < 0 worried."""
    p = c.eye[-1]
    if f - p[0] > 7:
        c.eye.append((f - 5, *p[1:]))                       # a lid snaps, it does not drift
    c.eye.append((f, up, low, tilt))


def front(c, f=10, xL=.24, yL=-.03, wL=-42, xR=-.24, yR=-.10, wR=-88):
    """Two short steps out of the fighting stance: both boots under him, chest to the camera."""
    c.step('R', f, f + 9, x=xR, y=yR, yaw=wR, ref=0, lift=.05, heel=0, land='heel', peel=24)
    c.step('L', f + 11, f + 20, x=xL, y=yL, yaw=wL, ref=0, lift=.05, heel=0, land='heel', peel=22)
    c.k(f + 4, hip=(.02, .0, -.125)); c.k(f + 10, hip=(-.05, -.02, -.10)); c.k(f + 14, hip=(-.07, -.02, -.075)); c.k(f + 21, hip=(.0, -.02, -.060))


BEATS, FRAMES = {}, {}
"""A second beat in the end pose, so that it goes on living: move -> dict(n=240 frames of the loop, head / chest / pel / hip / hL / hR=[(frame, offset)] on top of the breathing, any other channel=[(frame, value)],
pointR / pointL=[(frame, 0..1)], ev=[(frame, sound, strength)], air=[(kind, from, to, strength, bone, x, y, z, dx, dy, dz)]). Frames of the loop; the first and the last key are the rest pose (offset 0, value None)."""


def beaten(c, name, full):
    q = BEATS.get(name, {}); smooth = lambda u: u * u * (3 - 2 * u)
    for ch, ks in q.items():
        if ch in ('n', 'ev', 'air'): continue
        if ch.startswith('point'): c.point = dict(getattr(c, 'point', {})); c.point[ch[-1]] = ks; continue
        rest = full.get(ch) or c.ch[ch][0][1]; a, b = ks[0][0], ks[-1][0]
        if ch in full:                                        # an offset: ride on the breathing
            def off(f):
                if f <= a or f >= b: return (0, 0, 0)
                i = next(i for i in range(len(ks) - 1) if ks[i][0] <= f <= ks[i + 1][0]); (f0, u), (f1, v) = ks[i], ks[i + 1]; k = smooth((f - f0) / (f1 - f0)); return tuple(x + (y - x) * k for x, y in zip(u or (0, 0, 0), v or (0, 0, 0)))
            keys = {round(k[0]): k for k in c.ch[ch]}; have = sorted(keys)
            for f in sorted({*have, *(k[0] for k in ks), *range(a, b, 3)}):
                i = max(j for j in have if j <= f); j = min((j for j in have if j >= f), default=i); w = 0 if i == j else (f - i) / (j - i); base = [x + (y - x) * w for x, y in zip(keys[i][1][:3], keys[j][1][:3])]
                keys[f] = (f, tuple(x + d for x, d in zip(base, off(f))) + tuple(keys[i][1][3:]), '')
            c.ch[ch] = [keys[f] for f in sorted(keys)]
        else:
            c.ch[ch] = [(f, rest if v is None else v if isinstance(v, tuple) else (v,), '') for f, v in ([(0, None)] if a else []) + ks]


def living(air, fire={}, glow=0):
    """Last line of a robot's file: vapour of the end pose, and its fire that breathes with period 40 (glow: how much)."""
    for m, q in BEATS.items():
        for kind, a, b, *rest in q.get('air', []): air.setdefault(m, []).append((kind, FRAMES[m] + a, FRAMES[m] + b, q.get('n', 240), *rest))
    for m, k in fire.items():
        v = k[-1][1]; k += [(FRAMES[m] + 10 + 20 * i, round(v * (1 + glow * (1 if i % 2 == 0 else -.6)), 3)) for i in range(48)] if glow else []


def hold_of(name, src):
    amp, per, looks = HOLDS[name]; N = BEATS[name].get('n', 240) if name in BEATS else 120; c = Clip(name + '_hold', N, loop=True, start=False, end=False, cells=6, cz=1.1); c.eye = [(0, *src.eye[-1][1:])]
    for ch in c.ch:
        c.ch[ch] = [(0, max(src.ch[ch], key=lambda q: q[0])[1], '')]
    for s in 'LR':
        c.foot[s] = [(0, max(src.foot[s], key=lambda q: q[0])[1], '')]; c.leg[s] = [(0, max(src.leg[s], key=lambda q: q[0])[1], '')] if src.leg[s] else []
    c.point = {s: [(0, k[-1][1])] for s, k in src.point.items()}
    full = {k: c.ch[k][0][1] for k in ('hip', 'pel', 'chest', 'head', 'hL', 'hR', 'uL', 'uR')}
    CL._heave(c, 0, N - 6, full, per=per, amp=amp); y, p, r = full['head']
    if 'head' in BEATS.get(name, {}): looks = []
    for f, dy, dp, dr in [(0, 0, 0, 0), *looks]:
        c.k(f, head=(y + dy, p + dp, r + dr))
    beaten(c, name, full); return c


_done = {}


def solved(name):
    if name not in _done:
        c = hold_of(name[:-5], solved(name[:-5])[0]) if name.endswith('_hold') else MOVES[name]()
        s = S.solve(c); c, s = CL.off_floor(c, s)
        if not c.loop:
            s = CL.falls.arms_clear(c, s, 0, c.n)
        _done[name] = c, s
    return _done[name]


def names():
    return [n for m in MOVES for n in (m, m + '_hold')]
