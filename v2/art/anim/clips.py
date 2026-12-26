"""The shared fight clips. Each function returns a solver.Clip; see solver.py for
the channel conventions. Angles are degrees: pel/chest/head = (yaw, pitch, roll),
yaw negative turns the chest to the camera, pitch positive leans forward."""
import math
import os
import sys
import numpy as np
import solver as S
import falls
from solver import Clip, STANCE, FEET, HEELUP, SOLE, FIST

CLIPS = {}


def clip(fn):
    CLIPS[fn.__name__] = fn
    return fn


# ------------------------------------------------------------------- partners
_cache = {}


def solved(name):
    if name not in _cache:
        c = (CLIPS.get(name) or PREVIEW[name])()
        if S.BODY == 'brass' and not isinstance(c, tuple):
            import brass; c = brass.keys(c)
        if not isinstance(c, tuple):
            c, s = meet(struck(c) if 'knock' in c.info or c.name in ('block_hit', 'block_low_hit', 'block_perfect') else c)
            c, s = off_floor(c, s)
            if not c.info.get('air') and not c.info.get('additive') and not c.loop and 'cut' not in c.info:      # gloves and forearms of a heavy frame stay above the floor
                s = falls.arms_clear(c, s, 0, c.n)
        else:
            c, s = c
        _cache[name] = c, _seat(c, s)
    return _cache[name]


SEAT = dict(throw_lift=(None, 'idle'), thrown=(None, 'idle'), throw_lift_shoulder=(None, 'idle'), throw_lift_vault=(None, 'idle'), thrown_shoulder=(None, 'idle'), thrown_vault=(None, 'idle'), low_L=('duck', 'duck'), low_R=('duck', 'duck'), duck_in=('idle', 'duck'))


def _seat(c, s, n=4):
    """Springs and elbow filtering leave a few millimetres at the ends of a clip. Blend
    the upper body into the exact start and end pose over n frames, so that clips
    chain without a visible step."""
    a, b = SEAT.get(c.name, ('idle' if c.has['start'] else None, 'idle' if c.has['end'] else None))
    if c.loop or c.info.get('additive') or not (a or b):
        return s
    r = S.RIG; up = [k for k, q in enumerate(r.names) if q not in ('root', 'hips') and not q.startswith(('thigh', 'shin', 'foot', 'toe', 'kneecap', 'act_'))]
    Q = s['Q'].copy(); N = len(Q); worst = 0
    for name, f, w in ((a, 0, 1 - S.smooth(np.arange(N) / n)), (b, N - 1, 1 - S.smooth((N - 1 - np.arange(N)) / n))):
        if name:
            ref = solved(name)[1]['Q'][0][up]; d = S.T(S.q2m(Q[f][up])) @ S.q2m(ref); on = np.nonzero(w > 0)[0]
            worst = max(worst, float(np.degrees(np.arccos(np.clip((np.trace(d, axis1=1, axis2=2) - 1) / 2, -1, 1))).max()))
            for k in on:
                Q[k][up] = S.m2q(S.q2m(Q[k][up]) @ S.part(d, np.full(len(up), w[k])))
    for k in range(1, N):
        Q[k] *= np.where(np.sum(Q[k] * Q[k - 1], -1, keepdims=True) < 0, -1, 1)
    G, X = S.fk(r, Q, s['hips']); s = dict(s); s['Q'], s['G'], s['X'] = Q, G, X + s['root'][:, None]; s['seat_deg'] = worst
    s['info'] = dict(s['info'])
    for q in 'LR':
        s['info']['knuckle' + q] = s['X'][:, r.i['hand_' + q]] + G[:, r.i['hand_' + q]][:, :, 1] * S.FISTS[q] * c.info.get('hold', 1.0)
    return s


def dummy(c):
    """The opponent for contact checks: idle, then the matching hit clip."""
    import preview as PV
    d = c.info.get('dist'); hit = c.info.get('react')
    if d is None:
        return None
    ic, is_ = solved('idle')
    c0 = c.info['marks'][0] if c.info.get('marks') else 0
    x0 = c.R(c0) + d

    def at(f):
        if f < c0 or hit is None or hit not in CLIPS:
            return PV.skin(is_['G'][0], is_['X'][0], (x0, 0, 0), -1), x0
        hc, hs = solved(hit); stun = c.info.get('stun', 20)
        k = min(hc.n, int(round((f - c0) / stun * hc.n)))
        r = hs['root'][k]
        return PV.skin(hs['G'][k], hs['X'][k] - r, (x0 - r[0], 0, r[2]), -1), x0 - r[0]
    return (None, None, at)


def pair(name):
    c, s = solved(name)
    q = c.info.get('partner')
    return c, s, (None, None, q) if q else dummy(c)


def quick(c, s):
    i = s['info']; o = {}
    for k in ('missL', 'missR', 'lmissL', 'lmissR'):
        if i[k].max() > .002:
            o[k] = (round(float(i[k].max()), 3), int(i[k].argmax()))
    for a in c.contacts:
        f, eff, p = a['frame'], a['effector'], a['point']
        o['ext'] = round(float(i[('ext' if eff.startswith('fist') else 'lext') + eff[-1]][f]), 3) if eff[-1] in 'LR' else None
        o['contact_' + eff] = [round(float(x), 3) for x in effector(c, s, eff)[f] - s['root'][f] - np.array(p)]
    return o


def effector(c, s, name):
    side = name[-1]
    if name.startswith('fist'):
        return s['info']['knuckle' + side]
    if name.startswith('sole'):              # middle of the front sole
        i = S.RIG.i['toe_' + side]; D = s['foot'][side][1]
        return s['X'][:, i] + S.mv(D, np.array([-.03, 0, -SOLE]))
    if name.startswith('instep'):
        i = S.RIG.i['toe_' + side]; D = s['foot'][side][1]
        return s['X'][:, i] + S.mv(D, np.array([-.06, 0, .035]))
    if name.startswith('brow'):
        i = S.RIG.i['head']
        return s['X'][:, i] + S.mv(s['G'][:, i] @ S.T(S.RIG.R[i]), np.array([.120, 0, .165]))


def contact(c, frame, eff, point, end=None):
    c.contacts.append(dict(frame=frame, effector=eff, point=tuple(point), end=end if end is not None else frame))



def solved_contact(build, rounds=4):
    """Contact made by the trunk, not by a pinned limb: shift the hip keys until the effector is on its point."""
    d = np.zeros(3)
    for _ in range(rounds):
        c = build(d); s = S.solve(c); a = c.contacts[0]; e = np.array(a['point']) - (effector(c, s, a['effector'])[a['frame']] - s['root'][a['frame']])
        if os.environ.get('KB_DEBUG'): print(c.name, d.round(3), e.round(3), s['hips'][a['frame']].round(3), 'ankles', [(s['X'][a['frame'], S.RIG.i['foot_' + q]] - s['root'][a['frame']]).round(2) for q in 'LR'])
        if np.linalg.norm(e) < 5e-4:
            break
        d = np.clip(d + e * (1, 1, .8), -.24, .24)
    return build(d)


def struck(c):
    """The blow has all its speed on frame 0: whatever it moves leaves that frame at full speed,
    there is no easing into being hit."""
    for k in ('hip', 'pel', 'chest', 'head', 'hL', 'hR', 'uL', 'uR'):
        c.ch[k] = [(q[0], q[1], 'go') if q[0] == 0 else q for q in c.ch[k]]
    return c


def off_floor(c, s, rounds=4):
    """Knees, shins and seat of a stocky robot may reach the floor before the pose does: lift the hips
    there, with an ease in and out, and make the contact again."""
    if c.info.get('air') or c.info.get('additive') or 'cut' in c.info or 'sim' in c.info:
        return c, s
    import sys; sys.path[:0] = [S.HERE + '/tools']; import measure as M
    m = M.mesh(); keep = ~m['rod'] & np.array([g.startswith(('shin', 'thigh', 'kneecap', 'hips', 'spine')) for g in m['group']]); N = c.n + 1; t = np.arange(N)
    for q in M.missing(c.name):
        keep &= ~m['leg'][q]
    miss = lambda s: float(np.linalg.norm(effector(c, s, c.contacts[0]['effector'])[c.contacts[0]['frame']] - s['root'][c.contacts[0]['frame']] - np.array(c.contacts[0]['point']))) if c.contacts else 0.
    for _ in range(rounds):
        need = np.maximum(0, .001 - M.heights(s['G'], s['X'], keep).min(1))
        if need.max() < .0025:
            break
        w = np.abs(t[:, None] - t[None]); w = np.minimum(w, c.n - w) if c.loop else w
        up = (need[None] * (1 - S.smooth(np.maximum(w - 1, 0) / 6.0))).max(1)
        if not c.loop:
            up = up * (S.smooth(t / 4) if c.has['start'] else 1) * (S.smooth((c.n - t) / 4) if c.has['end'] else 1)
        was = c.fit, c.nudge_limb, c.nudge_hip, s; off = miss(s); c.fit = (0 if c.fit is None else c.fit) + np.outer(up * 1.1, (0, 0, 1)); c, s = meet(c)
        if miss(s) > off + .004:                            # the blow comes first: leave the contact frame alone
            c.fit = (0 if was[0] is None else was[0]) + np.outer(up * 1.1 * S.smooth(np.abs(t - c.contacts[0]['frame']) / 3), (0, 0, 1)); c, s = meet(c)
            if miss(s) > off + .004:
                c.fit, c.nudge_limb, c.nudge_hip, s = was; break
    return c, s


def meet(c, rounds=9):
    """Solve, look where the striking part really is on the contact frame, move its path there, solve
    again. What the limb cannot reach on this body is given by the hips: a short-armed robot leans in."""
    c.nudge_limb = c.nudge_hip = None; s = S.solve(c)
    if not c.contacts or 'cut' in c.info:
        return c, s
    a = c.contacts[0]; f0 = a['frame']; b = lambda w: (1 - S.smooth(np.abs(np.arange(c.n + 1.0) - f0) / w))[:, None] * (np.arange(c.n + 1.0) > .5)[:, None]
    limb, hip = np.zeros(3), np.zeros(3); best = None
    for k in range(rounds):
        e = np.array(a['point']) - (effector(c, s, a['effector'])[f0] - s['root'][f0]); g = float(np.linalg.norm(e))
        if best is None or g < best[0]:
            best = g, c.nudge_limb, c.nudge_hip, s
        if g < 1e-3:
            break
        q = a['effector'][-1]; short = 0 if a['effector'] == 'brow' else float(s['info'][('miss' if a['effector'][:4] == 'fist' else 'lmiss') + q][f0])
        if a['effector'] != 'brow' and (k < 1 or short < 2e-3):
            limb = limb + e * (1 if k < 3 else .6)
        else:
            hip = np.clip(hip + e * (1, 1, .6), -.29, .29)
        c.nudge_limb = limb * b(5.0); c.nudge_hip = hip * b(8.0); s = S.solve(c)
    c.nudge_limb, c.nudge_hip, s = best[1:]; return c, s


def D_(yaw, pitch, roll=0):
    return S.ypr(np.array([yaw, pitch, roll], float))


def sole_at(p, yaw, pitch, roll=0):
    """Ball joint position that puts the middle of the sole on p."""
    return tuple(np.array(p) - D_(yaw, pitch, roll) @ np.array([-.03, 0, -SOLE]))


def instep_at(p, yaw, pitch, roll=0):
    return tuple(np.array(p) - D_(yaw, pitch, roll) @ np.array([-.06, 0, .035]))


def settle(c, f, hip=(-.028, -.012, -.150), chest=(-36, 16, 0), pel=(-41, 7, 0)):
    """Slightly past the stance: the last overshoot before the clip ends."""
    c.k(f, hip=hip, chest=chest, pel=pel)


def ease(a, b, u):
    return a + (b - a) * u


# ------------------------------------------------------------------- standing
def _breathe(c, n, step=6, amp=1.0, **base):
    """Loop body: weight rolls slowly between the feet, waist bellows breathe, the
    chest answers a quarter later. base: stance channels to oscillate around."""
    b = {**STANCE, **base}
    A = lambda ch, *d: tuple(x + amp * y for x, y in zip(b[ch], d)) + tuple(b[ch][3:])
    for f in range(0, n, step):
        p = 2 * math.pi * f / n; q = 2 * p
        s_ = lambda ph, w=p: math.sin(w - ph) + math.sin(ph)          # zero at frame 0
        c.k(f, hip=A('hip', .013 * s_(0), .009 * s_(-.6), -.0045 * s_(0, q)),
            pel=A('pel', 1.5 * s_(0), .6 * s_(0, q), .8 * s_(0)),
            chest=A('chest', 2.0 * s_(.7), 1.0 * s_(.8, q), -.9 * s_(.5)),
            hL=A('hL', .012 * s_(.9), .008 * s_(0, q), .010 * s_(1.1, q)),
            hR=A('hR', .010 * s_(1.2), .005 * s_(0), .009 * s_(1.4, q)))


@clip
def idle():
    """Three slow rocks of 48 frames: the pelvis travels from the rear foot over the
    lead foot and back, sinking into each side. Chest, shoulders and gloves answer
    one after the other. Beat two reaches deeper, beat three feints with the lead."""
    n = 144; b = STANCE
    c = Clip('idle', n, loop=True, cells=12, note='loop, three rocks of 48 frames')
    for ch in c.ch:
        c.ch[ch] = []
    c.k(0, **b)
    per, sway = S.STYLE.get('beat', 48), S.STYLE.get('sway', 1.0); beat = lambda f: sway * (1.0 + .30 * math.exp(-((f - 66) / 26) ** 2))
    for f in range(0, n, 3):
        p = 2 * math.pi * f / per; a = beat(f)
        w = lambda ph, m=1: (math.sin(m * p - ph) + math.sin(ph)) * a             # zero at frame 0
        add = lambda ch, *d: tuple(x + y for x, y in zip(b[ch], d))
        c.k(f, hip=add('hip', .034 * w(0), .016 * w(.5), -.019 * (1 - math.cos(2 * p)) * a),
            pel=add('pel', 2.6 * w(.2), 1.0 * w(.4), 2.2 * w(0)),
            chest=add('chest', -5.0 * w(.8), 3.0 * w(.9), -3.4 * w(.6)),
            hL=add('hL', .030 * w(1.5), .012 * w(1.2), .034 * w(1.3, 2)),
            hR=add('hR', .020 * w(1.7), .014 * w(1.4), .026 * w(1.6, 2)),
            uL=add('uL', 1.5 * w(1.2), 2.2 * w(1.3, 2)), uR=add('uR', 1.5 * w(1.4), 2.0 * w(1.6, 2)))
    # lead shoulder feint: the glove paws out and is pulled back to the guard
    for ch, ds in (('hL', ((100, (.0, 0, 0)), (106, (.115, -.035, .030)), (111, (.03, 0, -.045)))), ('chest', ((99, (0, 0, 0)), (105, (-7, 2, -1)), (112, (2, 1, 0))))):
        K = {q[0]: q for q in c.ch[ch]}
        base = dict(c.ch[ch] and [(q[0], np.array(q[1])) for q in c.ch[ch]])
        c.ch[ch] = [q for q in c.ch[ch] if not 98 < q[0] < 114]
        at = lambda f: np.array([np.interp(f, sorted(base), [base[k][i] for k in sorted(base)]) for i in range(3)])
        c.ch[ch] += [(f, tuple(at(f) + np.array(d)), '') for f, d in ds]
    # optics: hold, then small quick corrections
    hy, hp, hr = b['head']
    for f, *v in [(0, 0, 0, 0), (20, 0, 0, 0), (24, -4, -1, 0), (52, -4, -.6, 0), (55, 2.5, 1, 2), (90, 2.5, 1, 2), (94, -2, -2, 0), (126, -2, -1.6, 0), (131, 0, 0, 0)]:
        c.k(f, head=(hy + v[0], hp + v[1], hr + v[2]))
    for f, g in ((0, 1), (66, 1), (71, .74), (78, 1.0)):          # gloves re-grip
        c.k(f, gR=g * b['gR'][0])
    for f, g in ((0, 1), (112, 1), (116, .80), (123, 1.0)):
        c.k(f, gL=g * b['gL'][0])
    # heels: the unloaded one comes up
    for s in 'LR':
        c.foot[s] = []
    for f in range(0, n, 6):
        w = math.sin(2 * math.pi * f / per) * beat(f)
        c.place('L', f, heel=HEELUP['L'] + 4.5 * max(0, -w)); c.place('R', f, heel=HEELUP['R'] + 8 * w)
    return c


def _walk(name, d):
    """13 frames per step. The pelvis carries the stride; ribs and shoulders turn
    against it, the gloves swing late and low, the head stays on the target."""
    n = 26; v = .054 if d > 0 else -.051
    c = Clip(name, n, lambda f: v * f, loop=True, start=False, end=False, cells=12, track=True, note='loop, root ' + f'{v:+.3f} m per frame', speed=abs(v))
    w = {'L': .095, 'R': -.105}
    a0, a1 = (.40, -.34) if d > 0 else (-.40, .30)          # touch down, lift off, root-relative
    up, roll = S.STYLE.get('swing', (1.35, 1.5) if S.BODY == 'volt' else (1, 1))      # how high the swinging boot comes, how far it rolls from heel to toe
    wide = .75 if up > 1 else 0          # the higher boot passes the standing leg a little further out
    for s, ph in (('L', 0), ('R', 13)):
        yaw = -8 if s == 'L' else -34

        def key(f, x, z, pit, m=''):
            g = f % n
            c.foot[s].append((g, (x + v * g, w[s] * (1 + wide * (z > SOLE + .05)), z, yaw, pit, 0), m))
        plant = lambda t: a0 - v * t                         # root-relative x of a fixed point
        if d > 0:
            key(ph, a0, SOLE, -14 * roll, 'hit'); key(ph + 2.5, plant(2.5), SOLE, 0); key(ph + 9, plant(9), SOLE, 8)
            key(ph + 13, plant(13), SOLE, 38, 'go')
            key(ph + 16.5, ease(plant(13), a0, .16), SOLE + .085 * up, 48 + 12 * (roll - 1)); key(ph + 20.5, ease(plant(13), a0, .62), SOLE + .10 * up, 14 - 14 * (roll - 1))
            key(ph + 24, a0 + .02, SOLE + .04 * up, -14 * roll)
        else:
            key(ph, a0, SOLE, 30, 'hit'); key(ph + 3, plant(3), SOLE, 8); key(ph + 9, plant(9), SOLE, 0)
            key(ph + 13, plant(13), SOLE, -10, 'go')
            key(ph + 16.5, ease(plant(13), a0, .2), SOLE + .055 * up ** 1.3, 6 - 10 * (roll - 1)); key(ph + 20.5, ease(plant(13), a0, .66), SOLE + .07 * up ** 1.3, 26 + 10 * (roll - 1))
            key(ph + 24, a0 - .01, SOLE + .03 * up ** 1.3, 32 + 8 * (roll - 1))
        c.foot[s].sort(key=lambda k: k[0])
        c.events += [(ph % n, f'step_{s}', .6)]
    lean = 8 if d > 0 else -7
    B = STANCE; wp, wc = S.STYLE.get('walk', (7 + lean * .5, 17 + lean)); hv = S.STYLE.get('tread', 1.0)      # own posture on the move; tread: how far he sinks into every step
    for f in range(0, n, 2):
        p = 2 * math.pi * f / n; q = 2 * p                    # p = 0: left foot lands
        c.k(f, hip=((.03 if d > 0 else -.03) + .016 * math.cos(q), .034 * hv * math.sin(p - .3), -.152 - .036 * hv * math.cos(q - .9)),
            pel=(-30 - 15 * d * math.cos(p), wp + 2 * hv * math.cos(q), 5.0 * hv * math.sin(p - .2)),
            chest=(-33 + 13 * d * math.cos(p - .45), wc + 3.5 * hv * math.cos(q - 1.3), -5.5 * hv * math.sin(p - .7)),
            hL=(B['hL'][0] - .015 + .050 * d * math.cos(p - 1.1), B['hL'][1], B['hL'][2] - .015 + .034 * math.cos(q - 2.0)),
            hR=(B['hR'][0] + .015 - .050 * d * math.cos(p - 1.2), B['hR'][1], B['hR'][2] - .015 + .030 * math.cos(q - 2.2)),
            uL=(4 + 5 * d * math.cos(p - .7), 2 + 4 * math.cos(q - 1.7)), uR=(3 - 5 * d * math.cos(p - .8), 2 + 4 * math.cos(q - 1.9)),
            head=(-7 + 2.0 * math.cos(p - .6), 12 + 1.6 * math.cos(q - 1.9), 1.2 * math.sin(p)))
    for ch in ('eL', 'eR', 'tL', 'tR', 'bL', 'bR', 'gL', 'gR', 'kL', 'kR', 'kfL', 'kfR', 'nL', 'nR', 'jaw', 'loose'):
        c.k(0, **{ch: STANCE[ch]})
    for q in (0, 13):
        c.ring(q + 1, 'chest', (0, 1.6, .8 if q else -.8), 10, .28)
    return c


@clip
def walk_f(): return _walk('walk_f', 1)


@clip
def walk_b(): return _walk('walk_b', -1)


# ------------------------------------------------------------------- crouch
DUCK = dict(hip=(-.045, -.015, -.430), pel=(-34, 20, 0), chest=(-30, 36, 0), head=(-7, 10, 0),
            hL=(.33, .21, -.47), hR=(.13, -.32, -.46), eL=(-.5, .5, -1), eR=(-.6, .5, -1))   # fists low beside the front knee: a crouch without a guard


@clip
def duck_in():
    c = Clip('duck_in', 6, end=False, cells=6, note='idle to duck, body drops before the feet settle')
    c.k(2.5, hip=(-.03, -.012, -.270), pel=(-37, 11, 0), chest=(-32, 20, 0), hL=(.44, .18, -.36), hR=(.22, -.31, -.37))
    c.k(6, **DUCK)
    c.hold('L', 6, yaw=-10); c.hold('R', 6, heel=38)
    return c


@clip
def duck():
    n = 96
    c = Clip('duck', n, loop=True, cells=6, note='loop')
    c.k(0, **{**STANCE, **DUCK})
    _breathe(c, n, amp=1.5, **DUCK)
    for s in 'LR':
        c.foot[s] = []
    c.place('L', 0); c.place('R', 0, heel=38)
    return c


# ------------------------------------------------------------------- guard
# Both forearms closed in front of the face, chin down, shoulders up, weight on the rear leg: nobody may take it for the stance, which leaves the face open.
GUARD = dict(hip=(-.080, -.012, -.205), pel=(-30, 4, 0), chest=(-22, 11, 0), head=(-6, 24, 0),
             hL=(.37, .145, .23, 1), hR=(.29, .115, .22, 1), eL=(.6, -.1, -1), eR=(.6, -.1, -1), tL=(30,), tR=(30,), uL=(14, 14), uR=(14, 14))
GUARD.update(S.STYLE.get('guard', {}))
GUARD_LOW = {**DUCK, **dict(hip=(-.065, -.015, -.420), chest=(-22, 30, 0), pel=(-30, 16, 0), hL=(.42, .145, .04, 1), hR=(.35, .115, .02, 1),   # a wall of both forearms in front of belly and chest
                            eL=(.6, -.1, -1), eR=(.6, -.1, -1), tL=(30,), tR=(30,), bL=(0, 0), uL=(10, -4), uR=(11, 4), head=(-6, 8, 0))}


def _guard(name, G, heel):
    n = 72
    c = Clip(name, n, loop=True, cells=6, note='loop')
    c.k(0, **{**STANCE, **G})
    _breathe(c, n, amp=1.2, **G)
    for s in 'LR':
        c.foot[s] = []
    c.place('L', 0); c.place('R', 0, heel=heel)
    return c


@clip
def block(): return _guard('block', GUARD, 14)


@clip
def block_in():
    """The guard slams shut: the forearms arrive a little too high and too close, the shoulders bump into them, a short stop, then it settles."""
    c = Clip('block_in', 10, start=False, end=False, cells=6, base='block', note='first frames of a guard, blended in over the arms on their way up')
    B = {**STANCE, **GUARD}; off = lambda ch, *d: _add(B[ch], d)
    shut = {**B, 'hip': off('hip', -.018, 0, -.030), 'pel': off('pel', 1, 1, 0), 'chest': off('chest', 2, 4, 0), 'head': off('head', 0, 4, 0), 'hL': off('hL', -.020, -.012, .042), 'hR': off('hR', -.016, -.010, .046), 'uL': off('uL', 2, 7), 'uR': off('uR', 2, 7)}
    c.k(0, **shut); c.k(3, **shut)
    c.k(6.5, hip=off('hip', .004, 0, .005), chest=off('chest', 0, -1.5, 0), head=off('head', 0, -1, 0), hL=off('hL', .010, .004, -.014), hR=off('hR', .008, .004, -.014))
    c.k(10, **B)
    c.place('L', 0).hold('L', 10); c.place('R', 0, heel=14); c.hold('R', 10, heel=14)
    return c


@clip
def block_low(): return _guard('block_low', GUARD_LOW, 38)


def _guard_hit(name, G, heel, low):
    """The blow stops on the forearms, the frame gives and the rear leg takes it."""
    c = Clip(name, 8, start=False, end=False, cells=6, base='block_low' if low else 'block', note='frame 0 is the impact')
    B = {**STANCE, **G}
    off = lambda ch, *d: _add(B[ch], d)
    c.k(0, **{**B, 'hip': off('hip', -.040, 0, -.022), 'chest': off('chest', 8, -7, 1), 'head': off('head', 2, -7, 1),
              'hL': off('hL', -.065, .012, .020), 'hR': off('hR', -.060, .012, .022)})
    c.k(2, hip=off('hip', -.150 if low else -.110, 0, -.045 if low else -.075), pel=off('pel', 8, -10, 0), chest=off('chest', 20, -20, 3), head=off('head', 5, -4, 2),
        hL=off('hL', -.085, .07, .055), hR=off('hR', -.075, .07, .06), uL=off('uL', -15, 10), uR=off('uR', -15, 10))
    c.k(5.5, hip=off('hip', -.040, 0, -.022), pel=off('pel', -1, 1, 0), chest=off('chest', -2, 2, 0), head=off('head', 0, 2, 0),
        hL=off('hL', .012, 0, .0), hR=off('hR', .010, 0, 0))
    c.k(8, **B)
    c.place('L', 0).hold('L', 8); c.place('R', 0, heel=heel); c.hold('R', 1.6, heel=heel - 8); c.hold('R', 8, heel=heel)
    return c


@clip
def block_hit(): return _guard_hit('block_hit', GUARD, 14, False)


@clip
def block_low_hit(): return _guard_hit('block_low_hit', GUARD_LOW, 38, True)


@clip
def block_perfect():
    """Parry: the lead forearm snaps out and throws the limb off line."""
    c = Clip('block_perfect', 12, start=False, end=False, cells=6, base='block', note='frame 0 is the impact')
    B = {**STANCE, **GUARD}
    c.k(0, **{**B, 'hL': (.46, .16, .02, 1), 'chest': (-26, 18, 0)})
    c.k(2, hip=(.010, -.012, -.185), pel=(-42, 7, 0), chest=(-52, 19, -3), head=(-4, 14, -3), hL=(.52, .345, .035), eL=(-.1, .7, -1), tL=50, uL=(14, 8), hR=(.27, -.23, .01), m='hit')
    c.k(4, hip=(.014, -.012, -.187), pel=(-42, 7, 0), chest=(-54, 19, -3), head=(-4, 14, -3), hL=(.51, .365, .025), tL=54, hR=(.27, -.23, .01))
    c.k(12, **B)
    c.place('L', 0).hold('L', 12); c.place('R', 0, heel=14); c.hold('R', 2, heel=30); c.hold('R', 5, heel=30); c.hold('R', 12, heel=14)
    c.ring(2, 'chest', (-2.0, 0, 0), 11, .3)
    return c


# ------------------------------------------------------------------- jabs
def _jab(name, side, style='straight', dist=1.53):
    """straight: snaps from the shoulder line. hook: the ribs carry a bent arm around,
    the forearm lies flat across the target. over: the elbow goes over the top and the
    whole trunk drops behind the knuckles. Frames 1 to 3 load: the striking shoulder
    turns back, the weight sinks over the rear boot. The pelvis turns first, the ribs one
    frame later, the fist last. Afterwards each one ends its own way: the straight is
    snapped back, the hook spins through and unwinds, the overhand buries itself."""
    c = Clip(name, 21, 'jab', marks=[5], active=(5, 8), dist=dist, react='hit_high', stun=11, cx=.42, cells=12)
    x = min(dist, 1.53) - .23; q = (x - .91) / .39                # 0 at body contact, 1 at full reach
    L = side == 'L'; o = 1 if L else -1; h, e, t_, u, h2 = ('h' + side, 'e' + side, 't' + side, 'u' + side, 'hR' if L else 'hL')
    z = 1.44; pt = (x, .0, z); cs = lambda a, b, cc: (a, b, cc, 1)
    # hip, pelvis, chest keys. Yaw: negative opens the chest to the camera
    K = dict(
        straightL=dict(hip=[(2.2, (-.105, -.03, -.225)), (5, (.128, .005, -.175)), (7, (.140, .005, -.185)), (10, (.07, 0, -.170))],
                       pel=[(1.6, (-16, 7, 2)), (4, (-58, 9, -3)), (6.5, (-64, 9, -3)), (10, (-50, 8, -1))],
                       chest=[(2.3, (-2, 9, 6)), (5, (-80, 22, -7), 'hit'), (7, (-86, 24, -8)), (10, (-58, 19, -3)), (13, (-24, 14, 2))]),
        straightR=dict(hip=[(2.2, (-.110, -.04, -.215)), (5, (.150, -.01, -.195)), (7, (.170, -.01, -.205)), (10, (.09, -.01, -.180))],
                       pel=[(1.6, (-58, 7, -2)), (4, (6, 10, 3)), (6.5, (16, 12, 3)), (10, (-6, 9, 1))],
                       chest=[(2.3, (-68, 8, -6)), (5, (44, 24, 8), 'hit'), (7, (52, 27, 9)), (10, (18, 21, 3)), (13, (-34, 14, -2))]),
        hookL=dict(hip=[(2.3, (-.05, .05, -.260)), (5, (.285, .05, -.190)), (7.5, (.300, .02, -.200)), (11.5, (.16, .0, -.205))],
                   pel=[(1.8, (-2, 8, 6)), (4, (-48, 9, -4)), (7.4, (-88, 9, -7)), (11.5, (-70, 9, -3))],
                   chest=[(2.5, (32, 18, 12)), (5, (-52, 20, -12), 'lin'), (7.6, (-116, 17, -17)), (11.5, (-96, 20, -6)), (15, (-46, 16, 0))]),
        hookR=dict(hip=[(2.3, (-.06, -.06, -.255)), (5, (.300, -.06, -.200)), (7.5, (.315, -.02, -.215)), (11.5, (.17, .0, -.215))],
                   pel=[(1.8, (-72, 8, -6)), (4, (8, 10, 5)), (7.4, (50, 10, 9)), (11.5, (30, 10, 4))],
                   chest=[(2.5, (-104, 16, -12)), (5, (40, 22, 12), 'lin'), (7.6, (104, 18, 19)), (11.5, (74, 22, 8)), (15, (-10, 17, 0))]),
        overL=dict(hip=[(2.4, (-.09, -.02, -.095)), (5, (.235, .02, -.270)), (7.4, (.265, .02, -.300)), (11, (.15, 0, -.240))],
                   pel=[(1.8, (-18, 0, 4)), (4.2, (-54, 15, -4)), (7, (-60, 21, -6)), (11, (-46, 14, -2))],
                   chest=[(2.6, (6, -6, 12)), (5, (-66, 34, -16), 'lin'), (7.6, (-80, 53, -20)), (11, (-56, 42, -8)), (15, (-30, 21, 1))]),
        overR=dict(hip=[(2.4, (-.10, -.03, -.095)), (5, (.245, -.03, -.275)), (7.4, (.275, -.02, -.305)), (11, (.15, -.02, -.245))],
                   pel=[(1.8, (-60, 0, -4)), (4.2, (0, 16, 5)), (7, (10, 21, 7)), (11, (-10, 15, 2))],
                   chest=[(2.6, (-80, -5, -12)), (5, (34, 36, 17), 'lin'), (7.6, (50, 54, 21)), (11, (18, 43, 8)), (15, (-28, 22, 0))]))[style + side]
    for ch, ks in K.items():
        for i, (f, v, *m) in enumerate(ks):
            if ch == 'hip' and i:
                v = (ease(v[0] * .25 - .02, v[0], q), *v[1:])
            c.k(f, m[0] if m else '', **{ch: v})
    c.settle({'straight': 14.2, 'hook': 16.2, 'over': 15.6}[style], {'straight': .7, 'hook': 1.0, 'over': 1.1}[style], {'straight': 4, 'hook': -6, 'over': 3}[style] * -o)
    # the head stays on the target and tucks behind the striking shoulder
    d_ = dict(straight=(0, 0), hook=(3, 5), over=(9, 9))[style]
    for f, v in ((2, (-10, 4 - d_[0], 2 * o)), (5, (-2, 11 + d_[1], -5 * o)), (8, (-2, 12 + d_[1], -6 * o)), (12.5, (-8, 9, 0))):
        c.k(f, head=v)
    # the other glove: counterweight, back to its own shoulder
    if L:
        c.k(2.4, hR=cs(.40, .13, -.14)); c.k(5, hR=cs(.33, .21, -.07)); c.k(8.5, hR=cs(.34, .21, -.09)); c.k(13, hR=cs(.40, .14, -.17))
    else:
        c.k(2.4, hL=cs(.52, .02, -.08)); c.k(5, hL=cs(.33, .22, -.05)); c.k(8.5, hL=cs(.34, .22, -.07)); c.k(13, hL=cs(.44, .10, -.15))
    # striking fist: chest space for the wind-up, stage space from there to the end of the blow
    if style == 'straight':
        c.k(1.7, **{h: cs(.36, .17, -.13) if L else cs(.31, .19, -.12), t_: 12, e: (-.5, .7, -1)}); c.k(5, **{e: (0, .52, -1), t_: (88, 'hit'), u: (17, 4)}); c.k(7.5, **{t_: 88, u: (16, 4)})
        c.k(11.5, **{h: cs(.42, .10, -.20), e: (-.1, .75, -1), t_: 34, u: (3, 0)})
        c.strike(side, [(0, (x - 1.0, .30 * o, z - .24)), (2.6, (x - (.62 if L else .86), (.18 if L else .32) * o, z - .16)), (3.8, (x - (.30 if L else .42), (.08 if L else .16) * o, z - .07)), (5, pt), (7, (x + .004, 0, z)), (8.6, (x - .13, .03 * o, z - .03)), (11.5, (x - .42, .10 * o, z - .13))], [(1.6, 0), (3.4, 1), (5, 1), (7.2, 1), (11.2, 0)])
    elif style == 'hook':
        c.k(2.4, **{h: cs(.24, .32, -.30), e: (-.7, 1, -.7), t_: 20, u: (-12, -4)}); c.k(3.8, **{e: (-.6, 1, -.05)}); c.k(5, **{e: (-.45, 1, .22), t_: 40, u: (14, 14)}); c.k(8, **{e: (-.3, 1, .15), t_: 40, u: (14, 12)})
        c.k(12, **{h: cs(.40, -.08, -.10), e: (-.1, .9, -.5), t_: 34, u: (4, 3)})
        y = .30 if L else .34
        c.strike(side, [(0, (x - .7, .5 * o, z - .4)), (3, (x - (.62 if L else .74), (.62 if L else .66) * o, z - .20)), (4, (x - (.22 if L else .28), (.44 if L else .50) * o, z - .06)), (5, pt), (6, (x - .03, -y * o, z + .05)), (7.4, (x - .22, -y * 1.75 * o, z + .08)), (10, (x - .48, -y * 1.75 * o, z + .02)), (13, (x - .62, -y * .8 * o, z - .06))],
                 [(1.8, 0), (3.4, 1), (5, 1), (7.8, 1), (12, 0)])
    else:
        c.k(2.5, **{h: cs(.05, .40, .26), e: (-.7, .9, .35), t_: 20, u: (-8, 20)}); c.k(3.8, **{e: (-.35, .8, 1)}); c.k(5, **{e: (-.30, .60, 1), t_: 82, u: (16, 20)}); c.k(8, **{e: (-.35, .55, .9), t_: 82, u: (14, 10)})
        c.k(12.5, **{h: cs(.42, .05, -.22), e: (-.2, .9, -.6), t_: 34, u: (3, 0)})
        c.strike(side, [(0, (x - .8, .4 * o, z + .3)), (3.1, (x - (.74 if L else .80), .30 * o, z + .42)), (4.1, (x - (.32 if L else .38), .14 * o, z + .33)), (5, pt), (6, (x + .015, -.05 * o, z - .22)), (7.4, (x - .06, -.10 * o, z - .42)), (10, (x - .28, -.08 * o, z - .46)), (13, (x - .45, .04 * o, z - .32))],
                 [(1.8, 0), (3.3, 1), (5, 1), (7.8, 1), (12.4, 0)])
    # feet: the lead boot steps in and lands with the blow, the rear one drives and follows
    dx = {'straight': 0, 'hook': .11, 'over': .08}[style]; fl, fr = FEET['L'], FEET['R']
    c.step('L', .8, 4.8, lift=.04, land='heel', peel=8, yaw=(-18 if style != 'hook' else -40) if L else -2, x=fl[0] + (.06 + dx) * q)
    if L:
        c.hold('L', 8, yaw=-22 if style != 'hook' else -66, heel=0 if style != 'hook' else 24)
        c.hold('R', 1.2, heel=18); c.step('R', 1.5, 5.4, x=fr[0] + (.08 + dx) * q, lift=.014, heel=34, yaw=-46, peel=30, ref=5); c.hold('R', 9, heel=38, yaw=-46)
    else:
        c.hold('R', 1.0, heel=20); c.step('R', 1.3, 5.2, x=fr[0] + (.16 + dx * .6) * q, lift=.014, heel=48, yaw=-12, peel=40, ref=5); c.hold('R', 9, heel=54 if style != 'hook' else 58, yaw=-2 if style != 'hook' else 14)
    lag = {'straight': 0, 'hook': 1.4, 'over': 1.2}[style]
    c.step('R', 9 + lag, 14.6 + lag, lift=.034, peel=40 if L else 50, land='ball')
    c.step('L', 12 + lag, 17 + lag, lift=.028, land='ball', peel=12)
    if style == 'straight':
        c.ring(5, 'chest', (2.4 * o, 0, 1 * o), 11, .30)
    c.ring(5, 'head', (0, 2.2, 0), 9, .3)
    contact(c, 5, 'fist' + side, pt, 7 if style == 'straight' else 5)
    return c


for _s in 'LR':
    CLIPS['jab_' + _s] = (lambda s=_s: _jab('jab_' + s, s))
    CLIPS['jab_hook_' + _s] = (lambda s=_s: _jab('jab_hook_' + s, s, 'hook'))
    CLIPS['jab_over_' + _s] = (lambda s=_s: _jab('jab_over_' + s, s, 'over'))


# ------------------------------------------------------------------- front kick
@clip
def boot_R(dist=1.89):
    """Thrust kick with the rear leg. The frame drops onto the lead leg and coils, the
    lead boot stamps in and turns out, the folded knee is pulled up in front of the
    chest, then the pelvis rolls through and drives the sole into the target. The
    trunk pays for it by falling back. The knee folds first, then the boot reaches
    back past the standing one and catches him while the hips sink; the lead boot follows into the
    stance. One catch, no shuffle: the boots never stand side by side."""
    c = Clip('boot_R', 36, 'boot', marks=[12], active=(12, 17), dist=dist, react='hit_heavy', stun=19, cx=.55, cells=12, zoom=.95)
    x = min(dist, 1.89) - .23; q = (x - .91) / .75; z = S.STYLE.get('boot_z', 1.42); lg = S.STYLE.get('lunge', 0); cs = lambda a, b, cc: (a, b, cc, 1)
    hx = ease(.12, .755, q) + lg
    c.k(3.4, hip=(-.02, -.02, -.300), pel=(-46, 16, 0), chest=(-66, 34, 4), head=(-8, 2, 0))
    c.k(6, hip=(hx * .42, .03, -.235), pel=(-30, 10, -2), chest=(-54, 28, 1), head=(-6, 4, 0))
    c.k(9, hip=(hx * .74, .06, -.090), pel=(-4, -12, -6), chest=(-24, 14, -5), head=(-4, 6, 0))
    c.k(12, hip=(hx, .07, -.040), pel=(38, -30, -12), chest=(14, -22, -8), head=(-2, 0, -4), m='hit')
    c.k(14, hip=(hx + .035, .07, -.030), pel=(46, -34, -13), chest=(22, -31, -10), head=(-2, 2, -4))
    c.k(17.5, hip=(hx - .02, .06, -.055), pel=(34, -22, -9), chest=(12, -18, -7), head=(-4, 8, -3))
    c.k(20.5, hip=(hx * .84, .045, -.085), pel=(12, -10, -6), chest=(-2, -2, -4), head=(-6, 10, -1))
    c.k(25, hip=(hx * .43, .01, -.235), pel=(-18, 12, 0), chest=(-22, 26, 1), head=(-8, 8, 0))
    c.k(28.6, hip=(hx * .18, -.01, -.205), pel=(-30, 9, 0), chest=(-32, 20, 0))
    c.settle(31, .9, 5)
    c.step('L', 2.6, 6.4, x=ease(.34, .66, q) + lg, y=.09, yaw=12, ref=12, lift=.075, land='heel', peel=10, heel=0)
    c.hold('L', 9, yaw=26, heel=4).hold('L', 12, yaw=58, heel=14).hold('L', 15, yaw=64, heel=16).hold('L', 22, yaw=20, heel=2)
    c.step('L', 25.8, 30.8, lift=.060, land='ball', peel=22)
    c.hold('R', 3.4, heel=26); c.hold('R', 5.4, heel=62)
    P = sole_at((x, 0, z), 8, -108)
    c.fk('R', 7.4, hx * .42 - .16, -.22, .56, -14, 44)
    c.fk('R', 9.6, hx * .78 + .12, -.16, .90, 2, -34)
    c.fk('R', 12, *P, 8, -108, m='hit'); P2 = sole_at((x + .012, 0, z + .004), 8, -106); c.fk('R', 14, *P2, 8, -106)
    P3 = sole_at((x - .10, -.02, z - .04), 6, -98); c.fk('R', 16.6, *P3, 6, -98)
    c.fk('R', 19, hx * .84 + .40, -.12, .93, -4, -50)
    c.fk('R', 22, hx * .55 + .0, -.19, .40, -16, 8)
    c.fk('R', 25.2, FEET['R'][0] + .07, -.205, SOLE, -44, 28, ref=36, m='hit'); c.hold('R', 27.4, heel=6, yaw=-46); c.hold('R', 30.8, heel=18, yaw=-47)
    c.step('R', 31.2, 34.8, lift=.025, land='ball', peel=28)
    c.events.append((25.2, 'step_R', .9)); c.events.append((6.4, 'step_L', .7))
    for f, v in ((0, (1, .3, .1)), (5, (1, .3, .3)), (9, (.6, .25, 1)), (14, (.5, .15, 1)), (20, (.9, .22, .8)), (25, (1, .3, .1)), (36, (1, .3, .1))):
        c.kpole['R'].append((f, v, ''))
    # arms: wound up with the crouch, then the lead glove opens the way and the rear arm is thrown down behind
    c.k(3.6, hR=cs(.22, .42, -.20), hL=cs(.44, -.08, -.10), eR=(-.7, .9, -.5)); c.k(8, hR=cs(.34, .36, -.06), eR=(-.4, 1, -.5), hL=cs(.50, .06, .02))
    c.k(12.4, hR=cs(-.12, .52, -.34), eR=(-1, .6, .1), tR=20, hL=cs(.46, .26, .04), eL=(-.1, .9, -.7)); c.k(16.5, hR=cs(-.16, .50, -.36), hL=cs(.44, .30, .0))
    c.k(22, hR=cs(.30, .36, -.16), eR=(-.4, .9, -1), tR=30, hL=cs(.50, .14, -.10))
    c.ring(12, 'pel', (0, 1.8, 0), 9, .28).ring(12, 'chest', (0, -2.6, 1.2), 9, .26).ring(24, 'chest', (0, 2.2, 0), 8, .24)
    contact(c, 12, 'soleR', (x, 0, z), 14)
    return c


@clip
def boot_L(dist=1.71):
    """Substitute with the lead leg: a hop kick that needs no second leg on the floor.
    The engine shortens the reach by .18 m, so it is authored for 1.71 m."""
    c = Clip('boot_L', 36, 'boot', marks=[12], active=(12, 17), dist=dist, react='hit_heavy', stun=19, cx=.55, cells=12, zoom=.95,
             note='for a lost right leg; airborne frames 6 to 20')
    x = dist - .23; z = 1.42
    c.k(3.1, hip=(.05, -.01, -.375), pel=(-35, 21, 0)); c.k(3.8, chest=(-31, 44, 0), head=(-6, 8, 0)); c.k(5.2, hip=(.16, -.01, -.240), pel=(-32, 10, 2))
    c.k(7.6, hip=(.32, -.01, .030), pel=(-32, -8, 5), chest=(-28, 6, 3))
    c.k(12, hip=(.52, -.01, .160), pel=(-62, -26, 14), chest=(-48, -26, 10), head=(-6, 0, 4), m='hit')
    c.k(14, hip=(.545, -.01, .165), pel=(-64, -28, 14), chest=(-50, -29, 10), head=(-6, 0, 4))
    c.k(18, hip=(.44, -.01, .030), pel=(-50, -8, 6), chest=(-38, 0, 4), head=(-6, 8, 0))
    c.k(21.5, hip=(.26, -.01, -.200), pel=(-42, 12, 0), chest=(-32, 24, 0))
    c.k(23.5, hip=(.18, -.01, -.265), pel=(-41, 16, 0), chest=(-31, 33, 0))
    c.hold('L', 3.6, heel=6); c.hold('L', 5.9, heel=50)
    c.fk('L', 8.3, .42, .10, .62, -6, 10)
    P = sole_at((x, 0, z), -8, -108); c.fk('L', 12, *P, -8, -108, m='hit')
    P = sole_at((x + .01, 0, z), -8, -106); c.fk('L', 14, *P, -8, -106)
    P = sole_at((x - .2, .02, z - .12), -8, -80); c.fk('L', 17, *P, -8, -80)
    c.fk('L', 20.5, .55, .10, SOLE, -8, -10, ref=20, m='hit'); c.hold('L', 26, heel=4)
    c.step('L', 27, 32, lift=.04, land='ball', peel=16)
    c.hold('R', 3.4, heel=26); c.hold('R', 6.4, heel=58); c.fk('R', 8.8, .02, -.17, .46, -40, 60); c.fk('R', 13, .22, -.14, .56, -40, 74); c.fk('R', 18, .02, -.16, .30, -46, 50)
    c.fk('R', 21.5, -.22, -.14, SOLE, -50, 40, ref=21, m='hit'); c.hold('R', 27, heel=26); c.step('R', 27.5, 32, lift=.025, peel=36)
    c.kpole['L'] = [(0, (1, .2, .1), ''), (8, (.7, .1, 1), ''), (14, (.5, .1, 1), ''), (20, (1, .2, .3), ''), (36, (1, .2, .1), '')]
    c.k(3.4, hL=(.02, .46, -.44, 1), hR=(-.16, .46, -.42, 1), eL=(-.7, .8, -.3), eR=(-.8, .8, -.1)); c.k(7.8, hL=(.38, .38, .10), hR=(.24, -.40, .08), eL=(-.2, .8, -1), eR=(-.3, .8, -1))
    c.k(13, hL=(.04, .47, -.11), eL=(-.6, .8, -.6), hR=(.27, -.28, -.03)); c.k(19, hL=(.28, .38, -.03)); c.k(24, hL=(.43, .26, -.21), eL=(-.05, .42, -1), hR=(.24, -.3, -.19))
    c.settle(28, .9, -5)
    c.ring(12, 'chest', (0, -2, 0), 9, .28).ring(21, 'chest', (0, 2.2, 0), 9, .3)
    contact(c, 12, 'soleL', (x, 0, z), 14)
    c.events += [(20.5, 'step_L', 1.0)]
    return c


# ------------------------------------------------------------------- roundhouse
@clip
def roundhouse(dist=1.98):
    """Full circle. The trunk winds up against the hips, the lead boot steps across and
    turns out, the hips let go. The knee is lifted out to the side, towards the camera,
    and only then the shin whips round it: the boot travels on a wide level circle,
    cuts through the head and is still travelling 55 degrees later. The turn is never
    braked: the leg sinks on the far side and carries the body around into the stance.
    The engine moves the root .35 m in frames 10 to 17: that is the drive hop."""
    c = Clip('roundhouse', 46, 'roundhouse', marks=[17], active=(17, 21), dist=dist, react='hit_turn_out', stun=23, cx=.62, cells=12, zoom=.92)
    x = min(dist, 1.98) - .23; q = (x - .91) / .84; z = S.STYLE.get('round_z', 1.60); lg = S.STYLE.get('lunge', 0); T0 = 360
    hx = ease(.20, .965, q) + lg
    c.k(4, hip=(-.10, -.03, -.230), pel=(-62, 10, 0), chest=(-84, 19, 5), head=(-8, 8, 0))
    c.k(8, hip=(.0, .0, -.300), pel=(-78, 13, 2), chest=(-122, 25, 11), head=(-6, 6, 0))
    c.k(11, hip=(hx * .42, .05, -.200), pel=(-50, 6, -8), chest=(-108, 16, 2), head=(-5, 8, 0))
    c.k(13.6, hip=(hx * .72, .09, -.075), pel=(-8, 0, -30), chest=(-62, 4, -18), head=(-6, 8, -8))
    c.k(15.4, hip=(hx * .90, .10, -.015), pel=(38, 2, -46), chest=(-8, 0, -34), head=(-4, 8, -16))
    c.k(17, hip=(hx, .095, .005), pel=(80, 5, -52), chest=(48, 2, -46), head=(2, 8, -24), m='lin')
    c.k(19, hip=(hx + .01, .09, -.005), pel=(112, 7, -50), chest=(96, 4, -44), head=(16, 9, -22))
    c.k(21.4, hip=(hx - .02, .08, -.040), pel=(144, 9, -38), chest=(136, 9, -32), head=(52, 11, -15))
    c.k(26, hip=(hx * .62, .045, -.190), pel=(212, 13, -8), chest=(214, 24, -4), head=(186, 14, -2))
    c.k(30.5, hip=(hx * .28, .0, -.270), pel=(280, 15, 3), chest=(296, 32, 4), head=(330, 10, 0))
    c.settle(35, 1.25, 10, yaw=T0)
    c.ch['pel'][-1:] = []; S_ = STANCE; up = lambda v: (v[0] + T0, *v[1:]); c.k(46, pel=up(S_['pel']), chest=up(S_['chest']), head=up(S_['head']), hip=S_['hip'])
    sx = ease(.38, .72, q) + lg
    c.step('L', 2.5, 7.6, x=.44, y=.12, yaw=36, ref=8, lift=.06, land='heel', peel=14, heel=0)
    c.hold('L', 9.4, yaw=46, heel=12)
    c.step('L', 9.6, 13.4, x=sx, y=.03, yaw=84, ref=17, lift=.035, land='ball', peel=30, heel=20)
    c.hold('L', 17, yaw=126, heel=28).hold('L', 21, yaw=172, heel=28).hold('L', 26, yaw=244, heel=30).hold('L', 30.5, yaw=314, heel=16)
    c.step('L', 32, 38, yaw=T0 + FEET['L'][2], lift=.045, land='ball', peel=24)
    # kicking leg: knee out to the camera side, boot folded behind it, then the shin comes round
    c.hold('R', 4, heel=22).hold('R', 8, heel=34, yaw=-50).hold('R', 10, heel=62, yaw=-36)
    c.fk('R', 11.8, hx * .34 - .30, -.56, .40, -26, 58, -30)
    k_ = 0 if z > 1.5 else 1          # short legs: the boot stays on the circle the leg can draw
    c.fk('R', 13.6, hx * .72 - .28 + .10 * k_, -.86 + .22 * k_, .92 - .10 * k_, -8, 34, -74)
    c.fk('R', 15.0, hx * .90 + .06 + .04 * k_, -.84 + .22 * k_, 1.30 - (1.60 - z) * .75, 12, 6, -88)
    c.fk('R', 16.0, hx + .52 - .10 * k_, -.56 + .08 * k_, 1.50 - (1.60 - z) * .9, 38, -16, -90)
    P = instep_at((x, .0, z), 72, -22, -92); c.fk('R', 17, *P, 72, -22, -92, m='lin')
    P = instep_at((x - .035 - .07 * k_, .38 - .05 * k_, z), 98, -20, -92); c.fk('R', 18.6, *P, 98, -20, -92)
    P = instep_at((x - .24 - .16 * k_, .70 - .14 * k_, z - .13), 126, -14, -84); c.fk('R', 21, *P, 126, -14, -84)
    c.fk('R', 24, hx + .02, .88 - .26 * k_, .86 - .14 * k_, 172, 4, -52)
    c.fk('R', 27, hx * .36, .60, .36, 226, 18, -20)
    c.fk('R', 30.4, FEET['R'][0] - .05, -.05, SOLE, 296, 30, ref=46, m='hit'); c.hold('R', 33, heel=4, yaw=T0 - 54); c.hold('R', 38.6, heel=20, yaw=T0 - 54)
    c.step('R', 38.8, 42.6, yaw=T0 + FEET['R'][2], lift=.018, land='ball', peel=28)
    c.events.append((30.4, 'step_R', .9))
    for f, v in ((0, (1, .3, .1)), (8, (1, .5, .2)), (11.5, (.5, 1.0, .3)), (14, (.55, 1, .35)), (15.6, (.8, .8, .3)), (17, (1, .25, .15)), (21, (1, .15, .1)), (25, (1, .5, .2)), (32, (1, .3, .1)), (46, (1, .3, .1))):
        c.kpole['R'].append((f, v, ''))
    # arms wind with the shoulders; the rear arm is thrown down and back against the leg, the lead one opens
    cs = lambda a, b, cc: (a, b, cc, 1)
    c.k(4.2, hL=cs(.50, -.10, .0), hR=cs(.20, .42, -.12), eR=(-.6, .9, -.5)); c.k(8.5, hL=cs(.46, -.20, .06), hR=cs(.0, .52, -.10), eR=(-.8, .9, -.3))
    c.k(12.5, hL=cs(.52, .0, .08), hR=cs(.18, .56, .02), eR=(-.5, 1, -.2)); c.k(17, hR=cs(-.22, .50, -.36), eR=(-1, .5, .2), tR=20, hL=cs(.44, .18, .06), eL=(-.1, .8, -.9))
    c.k(21.5, hR=cs(.0, .54, -.26), hL=cs(.36, .34, .02)); c.k(26, hR=cs(.36, .30, -.12), hL=cs(.42, .30, -.02), eR=(-.4, .8, -1), tR=30); c.k(31, hR=cs(.42, .12, -.14), hL=cs(.54, .06, -.12), eR=S_['eR'], eL=S_['eL'])
    c.ring(17, 'pel', (2.4, 0, 1.4), 9, .30).ring(30.4, 'chest', (0, 2.4, 0), 8, .22)
    contact(c, 17, 'instepR', (x, 0, z), 17)
    return c


# ------------------------------------------------------------------- sweep
@clip
def sweep(dist=1.75):
    """Spinning floor sweep. He drops beside his own lead leg, the near glove slaps
    the floor behind him and carries the trunk, which leans AWAY from the target, so
    the whole length of the leg is seen. The hip opens first, the boot arrives last,
    cuts through both ankles and keeps circling; the momentum turns the body once
    around and up out of the floor."""
    c = Clip('sweep', 37, 'sweep', marks=[13], active=(13, 17), dist=dist, react='tripped', stun=36, cx=.42, cells=12)
    x = dist - .23; z = .20; cs = lambda a, b, cc: (a, b, cc, 1)
    T0 = 360; lg = S.STYLE.get('lunge', 0)      # short legs step in closer
    c.k(3.2, hip=(-.07, -.02, -.250), pel=(-66, 12, 0), chest=(-96, 26, 6), head=(-10, 12, 0))
    c.k(7.5, hip=(.10 + lg * .5, .03, -.490), pel=(-62, 14, -4), chest=(-88, 44, 0), head=(-10, 18, 0))
    c.k(10, hip=(.34 + lg, .03, -.500), pel=(-22, -4, -12), chest=(-46, 24, -10), head=(-6, 16, -4))
    c.k(13, hip=(.625 + lg * 1.4, .02, -.505), pel=(34, -16, -20), chest=(8, 4, -26), head=(-2, 14, -10), m='lin')
    c.k(17, hip=(.575 + lg * 1.4, .01, -.490), pel=(72, -10, -20), chest=(48, 16, -22), head=(16, 20, -8))
    c.k(20, hip=(.47 + lg, .02, -.470), pel=(140, 6, -10), chest=(112, 38, -10), head=(84, 24, -2), m='lin')
    c.k(24, hip=(.27 + lg * .5, .01, -.460), pel=(246, 18, 0), chest=(232, 46, 2), head=(296, 22, 0))
    c.k(28, hip=(.03, -.01, -.300), pel=(312, 17, 0), chest=(322, 38, 4), head=(352, 10, 0))
    c.settle(31, 1.2, 8, yaw=T0)
    S_ = STANCE; up = lambda v: (v[0] + T0, *v[1:]); c.ch['pel'][-1:] = []; c.k(37, hip=S_['hip'], pel=up(S_['pel']), chest=up(S_['chest']), head=up(S_['head']))
    sx = .40 + lg
    c.step('L', 1, 6, x=.38 + lg, y=.19, yaw=16, ref=13, lift=.04, land='ball', peel=14, heel=20)
    c.hold('L', 10, yaw=44, heel=24).hold('L', 13, yaw=86, heel=30, m='lin').hold('L', 17, yaw=114, heel=30).hold('L', 20, yaw=182, heel=34, m='lin').hold('L', 24, yaw=290, heel=30).hold('L', 27, yaw=340, heel=12)
    c.step('L', 27.5, 32, yaw=350, lift=.03, land='flat', peel=14)
    c.hold('R', 4, heel=40)

    def arc(f, ang, rad, zz, pit=-20, roll=-80, m='', cx=None):
        a = math.radians(ang); cx = sx if cx is None else cx
        c.fk('R', f, cx + rad * math.cos(a), .04 + rad * math.sin(a), zz, ang, pit, roll, m)
    arc(8.2, -118, .74, .16, 10, -50); arc(10.4, -66, .94, .15, -8, -76); arc(11.8, -30, 1.0, .16, -12, -86)
    P = instep_at((x, 0, z), 4, -14, -88); c.fk('R', 13, *P, 4, -14, -88, m='lin')
    P = instep_at((x - .050, .22, z), 20, -14, -88); c.fk('R', 15, *P, 20, -14, -88)
    P = instep_at((x - .16, .46, z + .01), 40, -14, -86); c.fk('R', 17, *P, 40, -14, -86)
    arc(19, 98, .84, .17, -10, -78, 'lin', .52 + lg * .7); arc(21.5, 176, .74, .16, 10, -50, '', .42 + lg * .4)
    c.fk('R', 24.5, -.22, -.04, .12, 268, 30, -10)
    c.fk('R', 27.5, FEET['R'][0] - .05, -.20, SOLE, 306, 40, ref=37, m='hit'); c.hold('R', 30, heel=8, yaw=307); c.hold('R', 32, heel=22, yaw=310)
    c.step('R', 32.2, 35.4, yaw=310, lift=.015, land='ball', peel=28)
    c.events.append((27.5, 'step_R', .7)); c.events.append((9, 'hand_R', .7))
    c.k(4, hL=cs(.44, .10, -.20), hR=cs(.30, .30, -.30), loose=.6)
    # near palm on the floor behind the pivot, the other arm is flung over as a counterweight
    c.k(9, hR=cs(-.06, .46, -.55), eR=(-.6, 1, .2), gR=.25, hL=cs(.44, .20, -.05), eL=(-.2, 1, -.5)); c.k(13, hR=cs(-.12, .52, -.55), hL=cs(.20, .56, .02), eL=(-.4, 1, -.2)); c.k(17, hR=cs(-.10, .50, -.55), hL=cs(.10, .60, .06))
    c.k(20.5, hR=cs(.20, .46, -.40), hL=cs(.24, .50, -.10)); c.k(24, hR=cs(.36, .30, -.26), hL=cs(.36, .34, -.22), eR=(-.3, .9, -.9)); c.k(28, hL=cs(.50, .08, -.12), hR=cs(.40, .14, -.16), eL=S_['eL'], eR=S_['eR'], gL=1, gR=.9)
    c.k(33, gL=1, gR=1, loose=1)
    c.kpole['L'] = [(0, (1, .3, .2), ''), (4, (.8, .8, .4), ''), (7, (.3, 1, .8), ''), (10, (.1, 1, .9), ''), (13, (.6, .8, 1), ''), (17, (.9, .4, 1), ''), (23, (1, .3, .5), ''), (37, (1, .3, .2), '')]
    contact(c, 13, 'instepR', (x, 0, z), 13)
    return c


# ------------------------------------------------------------------- uppercut
def _upper(name, side, dist=1.32):
    """The body drops off the target line onto the rear leg and the fist sinks to the
    knee; hips, ribs and shoulder unwind one after the other and the whole leg chain
    opens under the fist. The fist carries the body up onto its toes, past the target
    line, hangs a moment, and the mass falls back into the knees."""
    c = Clip(name, 34, 'upper', marks=[9], active=(9, 14), dist=dist, react='hit_launch', stun=21, cx=.42, cells=12, cz=1.08)
    x = dist - .23; z = 1.64; R = side == 'R'; o = -1 if R else 1; cs = lambda a, b, cc: (a, b, cc, 1)
    if R:
        c.k(3.6, hip=(-.07, -.06, -.370), pel=(-70, 18, -8)); c.k(4.4, chest=(-104, 36, -18), head=(-10, 2, -2))
        c.k(6.6, hip=(.06, -.03, -.330), pel=(-28, 14, -2), chest=(-78, 32, -14))
        c.k(9, hip=(.27, .02, -.075), pel=(22, -2, 8), chest=(24, 0, 14, 'hit'), head=(-2, -2, 5))
        c.k(12, hip=(.31, .03, .035), pel=(44, -10, 12), chest=(74, -18, 22), head=(4, -20, 9))
        c.k(15.5, hip=(.29, .02, .0), pel=(38, -6, 8), chest=(64, -12, 16), head=(0, -12, 5))
        c.k(20.5, hip=(.15, -.01, -.205), pel=(-6, 10, 1), chest=(18, 18, 4), head=(-7, 8, 0))
    else:
        c.k(3.6, hip=(-.05, .06, -.360), pel=(-6, 18, 8)); c.k(4.4, chest=(34, 34, 18), head=(-6, 2, 2))
        c.k(6.6, hip=(.07, .03, -.320), pel=(-36, 14, 2), chest=(8, 30, 14))
        c.k(9, hip=(.205, .0, -.075), pel=(-70, -2, -6), chest=(-74, 0, -14, 'hit'), head=(-4, -2, -5))
        c.k(12, hip=(.31, -.01, .030), pel=(-88, -10, -10), chest=(-118, -16, -21), head=(-6, -20, -8))
        c.k(15.5, hip=(.29, -.01, .0), pel=(-80, -6, -7), chest=(-108, -11, -15), head=(-4, -12, -5))
        c.k(20.5, hip=(.15, -.01, -.205), pel=(-58, 10, 0), chest=(-74, 18, -4), head=(-7, 8, 0))
    c.settle(25, 1.45, -9 * o)
    c.step('L', 1.5, 6, x=.42, y=.13, yaw=2, ref=9, lift=.03, land='flat', peel=8, heel=0)
    c.hold('L', 9.5, heel=14 if R else 28, yaw=12 if R else -28).hold('L', 13.5, heel=30 if R else 46).hold('L', 20, heel=0, yaw=-4)
    c.step('L', 23.5, 29.5, lift=.035, land='ball', peel=16)
    c.hold('R', 4, heel=26)
    c.step('R', 5, 9.4, x=-.16, y=-.17, yaw=-10 if R else -44, ref=9, lift=.018, heel=54, peel=44)
    c.hold('R', 13, heel=70, yaw=4 if R else -44).hold('R', 17.5, heel=52)
    c.step('R', 18, 24.5, lift=.05, peel=50)
    h, e, g, t_, u = 'h' + side, 'e' + side, 'g' + side, 't' + side, 'u' + side
    c.k(4.4, **{h: cs(.10, .34, -.50), e: (-1, .5, -.2), t_: 50, u: (-8, -8)})
    c.k(9, **{e: (.05, .75, -1), t_: (-60, 'hit'), u: (10, 14)}); c.k(16, **{t_: -60, u: (6, 18)}); c.k(22, **{h: cs(.40, .08, -.02), e: (-.1, .75, -1), t_: 10, u: (3, 2)})
    path = [(0, (.30, .30 * o, .95)), (4.8, (.18, .40 * o, .62)), (6.8, (.62, .24 * o, .90)), (9, (x, .0, z), 'lin'), (10.6, (x - .03, -.05 * o, z + .22)), (13.5, (x - .16, -.12 * o, z + .40)), (17, (x - .30, -.10 * o, z + .24)), (22, (x - .5, .0 * o, z - .22))]
    c.strike(side, path, [(2.4, 0), (4.8, 1), (9, 1), (15.5, 1), (22, 0)])
    q = 'L' if R else 'R'
    c.k(4.4, **{'h' + q: cs(.44, .10, .02)}); c.k(9.5, **{'h' + q: cs(.18, .44, -.26), 'e' + q: (-.7, .9, -.6)}); c.k(14.5, **{'h' + q: cs(.10, .48, -.34)})
    c.k(22, **{'h' + q: cs(.40, .24, -.24), 'e' + q: STANCE['e' + q]})
    c.ring(9, 'chest', (0, -2.4, 0), 9, .26)
    contact(c, 9, 'fist' + side, (x, 0, z), 9)
    return c


CLIPS['upper'] = lambda: _upper('upper', 'R')
CLIPS['upper_L'] = lambda: _upper('upper_L', 'L')


# ------------------------------------------------------------------- headbutt
@clip
def headbutt(dist=1.34):
    """The gloves are thrown open and forward while the trunk rocks back over the rear
    leg, which has stepped up under him; it stays on the floor and pushes until the lead boot
    has gone a long way forward and stamps in, the arms are ripped behind and the whole frame,
    chest first, skull last, drops through the target. Reads without arms: spine and
    hips do all the work. The hips are solved so that the brow meets the point."""
    def build(d):
        c = Clip('headbutt', 36, 'headbutt', marks=[12], active=(12, 15), dist=dist, react='hit_snap', stun=16, cx=.45, cells=12)
        x = dist - .23; S_ = STANCE; cs = lambda a, b, cc: (a, b, cc, 1); at = lambda a, b, cc: (a + d[0], b + d[1], cc + d[2])
        c.k(3, hip=(-.06, -.02, -.235), pel=(-38, 6, 0), chest=(-38, 10, 0), head=(-8, 6, 0))
        c.k(6.8, hip=(.015, -.03, -.195), pel=(-42, -8, 0), chest=(-48, -26, 2), head=(-10, -22, 2))
        c.k(9, hip=(.25, -.01, -.190), pel=(-34, 4, 0), chest=(-42, -14, 1), head=(-8, -26, 1))
        c.k(12, hip=at(.50, .02, -.085), pel=(-24, 14, 0), chest=(-26, 29, -3), head=(-4, 26, -2), m='hit')
        c.k(14.5, hip=at(.53, .02, -.120), pel=(-24, 20, 0), chest=(-26, 42, -4), head=(-4, 44, -2))
        c.k(18, hip=(.44, .01, -.215), pel=(-30, 22, 0), chest=(-30, 42, -1), head=(-6, 34, 0))
        c.k(22.5, hip=(.26, -.01, -.200), pel=(-36, 6, 0), chest=(-34, 8, 0), head=(-10, -4, 0))
        c.settle(27, 1.3, 6)
        c.step('R', .8, 5.2, x=.0, y=-.19, yaw=-44, ref=5, lift=.075, heel=6, peel=36)      # the rear boot comes up under him
        c.hold('L', 4, heel=0); c.hold('L', 5.6, heel=-6)
        c.step('L', 5.6, 10.4, x=.80, y=.19, yaw=-6, ref=12, lift=.125, land='heel', peel=20, heel=0)      # and pushes while the lead boot strides out
        c.hold('L', 22)
        c.step('L', 22.5, 28.5, lift=.045, land='ball', peel=18)
        c.hold('R', 7.4, heel=10, yaw=-44); c.hold('R', 10.3, heel=58, yaw=-42)
        far = .50 + d[0]                                      # only when the lead boot stands is the rear one dragged after him, on its toes
        c.fk('R', 12, far - (.28 if S.BODY == 'titan' else .38), -.18, SOLE + .02, -40, 56); c.fk('R', 14, far - .30, -.17, SOLE, -38, 50); c.hold('R', 17, heel=50, yaw=-38)
        c.step('R', 17.5, 23, lift=.05, peel=50)
        c.k(3.4, hL=cs(.50, .16, -.22), hR=cs(.42, .22, -.26), eL=(-.3, 1, -.7), eR=(-.4, 1, -.7))
        c.k(7, hL=cs(.44, .46, .02), hR=cs(.40, .48, .0), eL=(-.4, 1, -.3), eR=(-.4, 1, -.3), uL=(-4, 8), uR=(-4, 8), gL=.5, gR=.5)
        c.k(12.2, hL=cs(-.20, .42, -.40), hR=cs(-.20, .42, -.40), eL=(-1, .7, .3), eR=(-1, .7, .3), uL=(-18, 6), uR=(-18, 6), gL=1, gR=1)
        c.k(16.5, hL=cs(-.14, .44, -.42), hR=cs(-.14, .44, -.42))
        c.k(23, hL=cs(.46, .22, -.20), hR=cs(.40, .22, -.22), eL=(-.1, .8, -1), eR=(-.3, .8, -1), uL=(4, 1), uR=(3, 1))
        c.ring(12, 'chest', (0, -2.8, 0), 10, .28).event(10.4, 'step_L', .9)
        contact(c, 12, 'brow', (x, 0, 1.60), 13)
        return c
    return solved_contact(build)


# ------------------------------------------------------------------- spinning backfist
def _backfist(name, side, dist=1.76):
    """Full turn. Right hand: the lead boot steps in and stays the pivot, one ball joint
    on one spot; the rear boot is swung around it in one long step and stamps down
    under the blow. Left hand: the rear boot steps through and becomes the pivot. The
    head leaves last and arrives first, the arm trails folded, then overtakes the
    shoulders, slaps through the target and carries the trunk with it."""
    c = Clip(name, 39, 'backfist', marks=[14], active=(14, 17), dist=dist, react='hit_turn_in' if side == 'R' else 'hit_turn_out', stun=17, cx=.40, cells=12)
    x = dist - .23; z = 1.42; R = side == 'R'; g = -1 if R else 1      # turn direction
    end = 360 * g; S_ = STANCE; fl, fr = FEET['L'], FEET['R']
    if R:
        P = [(3.5, -10, 10, 17), (7, -96, -66, 17), (10.5, -186, -168, 11), (14, -246, -252, 8), (17.4, -284, -304, 10), (22, -326, -340, 20), (26.5, -384, -394, 21)]
        H = {3.5: (-.06, -.02, -.245), 7: (.14, .03, -.150), 10.5: (.36, .05, -.120), 14: (.55, .0, -.205), 17.4: (.585, .0, -.230), 22: (.36, -.03, -.195), 26.5: (.06, -.02, -.235)}
    else:
        P = [(3.5, -66, -92, 17), (7, 38, 6, 17), (10.5, 142, 116, 11), (14, 232, 246, 8), (17.4, 262, 298, 10), (22, 292, 318, 18), (26.5, 316, 322, 20)]
        H = {3.5: (-.05, -.02, -.245), 7: (.26, .0, -.170), 10.5: (.46, .02, -.130), 14: (.55, .0, -.205), 17.4: (.58, .0, -.230), 22: (.38, .0, -.225), 26.5: (.13, -.01, -.235)}
    for f, p, ch, pit in P:
        m = 'hit' if f == 14 else 'lin' if f in (7, 10.5) else ''
        c.k(f, hip=H[f], pel=(p, 7, (3 * g) if 6 < f < 18 else 0), chest=(ch, pit, (7 * g) if 9 < f < 19 else 0, m or ''))
    if R:
        for f, y in ((3.5, -4), (6, -40), (10, -292), (12.6, -352), (17, -360), (24, -368)):
            c.k(f, head=(y, 8, 0))
    else:
        for f, y in ((3.5, -14), (6, 8), (10, 214), (13, 326), (17, 350), (24, 352)):
            c.k(f, head=(y, 8, 0))
    c.settle(30, 1.25, 8 * g, yaw=end)
    up = lambda v: (v[0] + end, *v[1:]); c.ch['pel'][-1:] = []; c.k(39, hip=S_['hip'], pel=up(S_['pel']), chest=up(S_['chest']), head=up(S_['head']))
    if R:
        c.step('L', .6, 4.4, x=.44, y=.06, yaw=-34, ref=4, lift=.04, land='ball', peel=10, heel=16)
        c.hold('L', 7, yaw=-96, heel=20).hold('L', 14, yaw=-222, heel=22).hold('L', 18, yaw=-262, heel=22).hold('L', 26, yaw=end - 30, heel=16)
        c.step('L', 29.5, 34.5, yaw=end + fl[2], lift=.035, land='ball', peel=18)
        c.hold('R', 3, heel=30)
        c.fk('R', 5.6, -.24, .06, .20, -66, 34); c.fk('R', 8, .12, .52, .24, -128, 22); c.fk('R', 10.4, .66, .48, .20, -196, 10)
        c.fk('R', 12.8, .98, -.02, SOLE, -250, 8, ref=14, m='hit'); c.hold('R', 14, heel=0, yaw=-256); c.hold('R', 17.4, heel=20, yaw=-272)
        c.fk('R', 20.4, .66, -.50, .17, -310, 34); c.fk('R', 23.4, .04, -.58, .17, -366, 26)
        c.fk('R', 27, fr[0] - .07, -.22, SOLE, end - 52, 26, ref=39, m='hit'); c.hold('R', 30, heel=2, yaw=end - 52); c.hold('R', 34, heel=18, yaw=end - 51)
        c.step('R', 34.2, 37, yaw=end + fr[2], lift=.015, land='ball', peel=26); c.events += [(12.8, 'step_R', 1.0), (27, 'step_R', .7)]
    else:
        c.hold('R', 1.5, heel=30)
        c.fk('R', 4, .06, -.42, .16, 2, 18); c.fk('R', 6.8, .54, -.12, SOLE, 58, 6, ref=11, m='hit')
        c.hold('R', 9, yaw=110, heel=18).hold('R', 14, yaw=204, heel=22).hold('R', 18, yaw=236, heel=24)
        c.fk('R', 19.8, .42, -.14, .10, 262, 36); c.fk('R', 22.6, .0, -.20, SOLE, 296, 22, ref=22, m='hit'); c.hold('R', 27, heel=24, yaw=302)
        c.step('R', 27.5, 32, yaw=end + fr[2], lift=.04, land='ball', peel=32)
        c.hold('L', 3, yaw=8, heel=8).hold('L', 6.8, yaw=40, heel=38)
        k_ = S.STYLE.get('lunge', 0) * 10; c.fk('L', 9.2, .30, .44 - .10 * k_, .22, 128, 34); c.fk('L', 11.2, .84 - .12 * k_, .36 - .16 * k_, .18, 222, 14)          # k_: short legs swing round close to the body
        c.fk('L', 13.2, 1.0, .0, SOLE, 288, 8, ref=14, m='hit'); c.hold('L', 14, heel=0, yaw=294); c.hold('L', 18, heel=0, yaw=304); c.hold('L', 21, heel=22, yaw=316)
        c.step('L', 21.3, 27, yaw=end + fl[2], lift=.05, land='ball', peel=28); c.events += [(6.8, 'step_R', .8), (13.2, 'step_L', 1.0), (22.6, 'step_R', .7)]
    o = -1 if R else 1; h, e, t_, u = 'h' + side, 'e' + side, 't' + side, 'u' + side; s = 1 if R else -1
    cs = lambda a, b, cc: (a, b, cc, 1); q0 = 'L' if R else 'R'
    c.k(5, **{h: cs(.40, .0, -.10), e: (.0, 1, -.6), t_: 30}); c.k(10, **{h: cs(.38, .10, -.02), e: (.2, 1, -.2)})
    c.k(14, **{e: (-.3, .7, -.7), t_: (16, 'hit'), u: (-16, 6)}); c.k(18, **{t_: 16, u: (-16, 6)})
    c.k(24, **{h: cs(.34, .34, -.18), e: (-.2, .8, -.9), t_: 28, u: (3, 1)})
    path = [(0, (.4, .3 * o, z)), (10.5, (.50, .72 * s, z - .10)), (12.4, (1.10, .72 * s, z - .04)), (14, (x + (.006 if R else 0), .022 if R else 0, z), "lin"), (15.5, (x - .04, -.26 * s, z + .02)), (17.2, (x - .20, -.52 * s, z + .02)), (20, (x - .56, -.78 * s, z - .10)), (24, (.5, -.7 * s, z - .24))]
    c.strike(side, path, [(7.6, 0), (12.4, 1), (17.6, 1), (23, 0)])
    c.k(5, **{'h' + q0: cs(.42, .14, -.06)}); c.k(13, **{'h' + q0: cs(.36, .10, -.02)}); c.k(17.4, **{'h' + q0: cs(.30, .40, -.16)}); c.k(25, **{'h' + q0: cs(.44, .16, -.14)})
    c.ring(14, 'chest', (3 * g, 0, 0), 9, .25).ring(27, 'chest', (0, 2, 0), 8, .24)
    contact(c, 14, 'fist' + side, (x, 0, z), 14)
    return c


CLIPS['backfist_R'] = lambda: _backfist('backfist_R', 'R')
CLIPS['backfist_L'] = lambda: _backfist('backfist_L', 'L')


# ------------------------------------------------------------------- crouching jab
def _low(name, side, dist=1.42):
    """From the crouch. L: a stiff shovel hook into the belt. R: a straight that starts
    at the floor and rises along the thigh. The hips slide under the fist, never up."""
    c = Clip(name, 22, 'low', start=False, end=False, marks=[5], active=(5, 8), dist=dist, react='hit_mid', stun=11, cx=.42, cells=12, base='duck',
             note='starts and ends in duck')
    x = dist - .165; z = .84; L = side == 'L'; o = 1 if L else -1; cs = lambda a, b, cc: (a, b, cc, 1)          # the waist is narrower than the chest
    B = {**STANCE, **DUCK}; h, e, t_, u = 'h' + side, 'e' + side, 't' + side, 'u' + side; q = 'R' if L else 'L'
    off = lambda ch, *d: tuple(a + b for a, b in zip(B[ch], d))
    c.k(0, **B); c.k(22, **B)
    c.place('L', 0); c.place('R', 0, heel=38)
    if L:
        c.k(2, hip=off('hip', -.07, .01, -.045), pel=off('pel', 18, 0, 3)); c.k(2.6, chest=off('chest', 34, 4, 7))
        c.k(4.4, hip=off('hip', .10, .0, .0), pel=(-60, 18, -2)); c.k(5, hip=off('hip', .12, 0, .01), chest=(-78, 38, -8, 'hit'))
        c.k(7.5, hip=off('hip', .135, 0, .0), pel=(-64, 19, -3), chest=(-88, 41, -9))
    else:
        c.k(2, hip=off('hip', -.055, -.01, -.012), pel=off('pel', -20, 0, -3)); c.k(2.6, chest=off('chest', -40, 6, -8))
        c.k(4.4, hip=off('hip', .08, .0, .01), pel=(6, 20, 3)); c.k(5, hip=off('hip', .10, 0, .015), chest=(42, 41, 9, 'hit'))
        c.k(7.5, hip=off('hip', .118, 0, .01), pel=(12, 21, 4), chest=(52, 45, 10))
    c.k(11, hip=off('hip', .06, 0, -.03), pel=(-34, 21, 0), chest=(-54 if L else 2, 43, -1 * o))
    c.k(14, hip=off('hip', -.03, 0, -.045), pel=(-33, 22, 0), chest=(-30 if L else -30, 43, 0))
    c.k(17.5, chest=(-27 if L else -35, 38, 0), hip=off('hip', -.012, 0, -.018))
    c.k(2, head=(-10, 6, 0)); c.k(5, head=(-3, 13, -3 * o)); c.k(8, head=(-3, 14, -3 * o)); c.k(14, head=(-9, 11, 0))
    c.k(2.6, **{h: cs(.30, .30, -.34) if L else cs(.22, .32, -.30), e: (-.8, .9, -.4), t_: 10, u: (-10, 0)})
    c.k(5, **{e: (-.2, .8, -.8), t_: (70, 'hit'), u: (15, 0)}); c.k(7.5, **{t_: 70, u: (15, 0)}); c.k(13, **{h: cs(.44, .12, -.20), t_: 30, e: B[e], u: B[u]}); c.k(17, **{h: B[h]})
    c.k(2.6, **{'h' + q: cs(.42, .16, -.04)}); c.k(5.5, **{'h' + q: cs(.36, .20, .02)}); c.k(9, **{'h' + q: cs(.36, .20, .0)}); c.k(15, **{'h' + q: off('h' + q, 0, -.03 if L else .02, -.05)})
    c.strike(side, [(0, (x - .5, .3 * o, z - .10)), (2.6, (x - .62, .34 * o, z - .24)), (3.9, (x - .30, .20 * o, z - .12)), (5, (x, 0, z)), (7, (x + .006, -.02 * o, z + .02)), (9, (x - .12, .02 * o, z + .0)), (13, (x - .4, .1 * o, z))], [(1.4, 0), (3.2, 1), (5, 1), (7.2, 1), (12, 0)] if L else [(1.6, 0), (4.3, 1), (5, 1), (7.2, 1), (12, 0)])
    c.step('L', .6, 4.6, x=.46, ref=5, lift=.03, land='heel', peel=8)
    c.step('L', 11.5, 16.5, lift=.024, land='ball', peel=10)
    c.hold('R', 1, heel=44); c.step('R', 1.2, 5.2, x=-.22, yaw=-24 if not L else -46, ref=5, lift=.02, heel=50, peel=48)
    c.hold('R', 7.4, heel=48); c.hold('R', 9.7, heel=26); c.step('R', 9.8, 15.5, heel=38, lift=.085, peel=26)
    c.ring(5, 'chest', (1.6 * o, 0, 0), 11, .3)
    contact(c, 5, 'fist' + side, (x, 0, z), 7)
    return c


CLIPS['low_L'] = lambda: _low('low_L', 'L')
CLIPS['low_R'] = lambda: _low('low_R', 'R')


# ------------------------------------------------------------------- air
RISE = dict(hL=(.44, .25, .07), hR=(.23, -.29, .03))
FALL = dict(hL=(.30, .56, .02, 1), hR=(.16, .62, -.02, 1), eL=(-.3, 1, -.5), eR=(-.5, 1, -.5))


def _airbase(name, n, **info):
    c = Clip(name, n, start=False, end=False, air=True, cz=.95, track=True, **info)
    c.k(0, **STANCE); c.k(0, kfL=1, kfR=1, loose=1)
    c.place('L', 0); c.place('R', 0)
    return c


def _jumppose(name, note, hip, pel, chest, head, hL, hR, L, R, eL=(-.2, .7, -1), eR=(-.2, .7, -1), sway=1.0):
    """A living pose: the airborne body keeps turning over its hips, the legs hang on
    their dampers and answer late. 24 frames, so no two frames of a jump look alike."""
    n = 24
    c = _airbase(name, n, loop=True, cells=4, note=note)
    for f in range(0, n, 2):
        p = 2 * math.pi * f / n; w = lambda ph: (math.sin(p - ph) + math.sin(ph)) * sway
        c.k(f, hip=(hip[0], hip[1] + .006 * w(0), hip[2] + .006 * w(1)), pel=(pel[0] + 1.5 * w(.4), pel[1] + 3.0 * w(0), pel[2] + 2.0 * w(.7)),
            chest=(chest[0] - 2.0 * w(1.0), chest[1] - 3.0 * w(.9), chest[2] - 2.0 * w(1.3)), head=(head[0], head[1] + 1.2 * w(1.6), head[2]),
            hL=_add(hL, (.012 * w(1.4), 0, .034 * w(1.2))), hR=_add(hR, (.012 * w(1.7), 0, .034 * w(1.6))))
        c.legkey('L', f, *(np.array(L) + (.030 * w(.8), 0, .020 * w(1.1), 7 * w(1.5)))); c.legkey('R', f, *(np.array(R) + (-.034 * w(1.0), 0, .022 * w(1.5), 8 * w(1.9))))
    c.k(0, eL=eL, eR=eR)
    return c


# Hip height over a standing robot, tick by tick. The engine leaves the floor at once, so the picture dips while the
# boots are still down and is up with the engine's root by the middle of the rise: a hard push, then plain gravity.
PUSH = (-.150, -.250, -.318, -.200, .020, .212, .385, .545, .692, .828, .948, 1.052, 1.142, 1.216, 1.276, 1.322, 1.358, 1.384)
FEEL = {'n': 0, 'f': 1, 'b': -1}
# the pose on the tick of touch-down: last frame of the flight and first frame of the landing
TOUCH = dict(n=dict(hip=(-.020, -.010, -.050), pel=(-34, 3, 0), chest=(-28, 9, 0), first='L'),
             f=dict(hip=(-.045, -.010, -.050), pel=(-38, -1, 0), chest=(-34, 3, 0), first='L'),
             b=dict(hip=(.030, -.015, -.050), pel=(-32, 10, 0), chest=(-26, 22, 0), first='R'))
OPEN = dict(hL=(.27, .57, .09, 1), hR=(.10, .63, .06, 1), eL=(-.3, .9, -.7), eR=(-.45, .9, -.6), uL=(0, 8), uR=(0, 8))


def _jump(name, k):
    """A whole jump on the engine's own rise, frame 37 is the touch-down. The knees give first, the trunk follows
    and the fists swing back; the legs fire, the fists are thrown up and the boots peel off the toes. Over the top
    the knees come up under a folding trunk and the arms press down against them; on the way down the legs reach
    for the floor one after the other while the arms float up and out. Nothing stands still on the way."""
    d = FEEL[k]; n = 37; r = S.ROOTS['jump']; y = np.array(r['y'] + [0.]); v = .054 if d >= 0 else .051; tq = TOUCH[k]; cs = lambda a, b, cc: (a, b, cc, 1)
    c = Clip(name, n, lambda f: d * v * f, ry=y, start=False, end=False, cells=12, track=True, cz=1.2, note='frame = tick of a standard jump, 18 = top, 37 = touch-down; root height applied' + (', root moves' if d else ''))
    c.k(0, **STANCE); hx = S.curve([(0, (STANCE['hip'][0],)), (2, (d * .05,)), (4.5, (d * .10,)), (9, (d * .05,)), (18, (0,)), (37, (tq['hip'][0],))], np.arange(n + 1.))[:, 0]
    tail = S.curve([(17, (PUSH[17] - y[17],)), (21, (.030,)), (28, (.012,)), (34, (-.018,)), (37, (tq['hip'][2],))], np.arange(n + 1.))[:, 0]
    c.ch['hip'] = [(f, (float(hx[f]), -.012, float(PUSH[f] - y[f] if f < 18 else tail[f])), '') for f in range(n + 1)]
    L = lambda n_, f_, b_: (b_, n_, f_)[d + 1]                # straight, forward, backward
    # trunk: a beat behind the hips on the way down, thrown open by the push, folded over the knees, open again for the floor
    c.k(1.6, pel=L((-37, 16, 0), (-38, 20, 0), (-35, 10, 0))); c.k(2.6, chest=L((-34, 40, 0), (-36, 46, 0), (-30, 26, 0)))
    c.k(5, pel=L((-33, -4, 1), (-38, 8, 2), (-28, -14, 1))); c.k(6.4, chest=L((-26, -8, 2), (-36, 9, 3), (-20, -20, 2)))
    c.k(12, pel=L((-28, 9, 4), (-24, 10, 5), (-26, -3, 3))); c.k(13, chest=L((-34, 14, -3), (-42, 22, -4), (-34, 0, -3)))
    c.k(18.5, pel=L((-32, 21, 1), (-32, 14, 1), (-34, 15, -1))); c.k(20, chest=L((-30, 38, -1), (-34, 34, 0), (-32, 33, 1)))
    c.k(29, pel=L((-41, 9, -4), (-44, 3, -4), (-40, 14, -4))); c.k(30.5, chest=L((-24, 21, 4), (-26, 15, 4), (-22, 31, 4)))
    c.k(n, pel=tq['pel'], chest=tq['chest'])
    # skull: eyes on the target, chin in on the way down
    c.k(2, head=(-7, 14, 0)); c.k(5.5, head=(-6, -6, 0)); c.k(12, head=(-7, 6, -2)); c.k(20, head=(-7, 20, 0)); c.k(30, head=(-7, 24, 2)); c.k(n, head=(-7, 20, 0))
    # fists: back and down with the dip, thrown up past the shoulders, pressed down over the top, floating out in the fall
    c.k(2.7, hL=cs(.20, .45, -.36), hR=cs(.05, .50, -.38), eL=(-.7, .8, -.3), eR=(-.8, .8, -.1), uL=(-8, -4), uR=(-10, -4))
    c.k(5.2, hL=cs(.44, .30, .10), hR=cs(.30, .42, -.10), eL=(-.2, .9, -.8), eR=(-.3, .9, -.7), uL=(8, 12), uR=(8, 12))
    c.k(7.6, hL=cs(.46, .42, .20), hR=cs(.34, .52, -.20)); c.k(12.5, hL=cs(.47, .36, .06), hR=cs(.27, .52, -.24), uL=(5, 6), uR=(5, 6))
    c.k(18, hL=cs(.45, .34, -.24), hR=cs(.10, .50, -.32), eL=(-.3, .9, -.6), eR=(-.6, .9, -.4), uL=(2, -2), uR=(0, -2)); c.k(24.5, hL=cs(.36, .50, -.10), hR=cs(.08, .60, -.16))
    c.k(33, hL=cs(.22, .62, .19), hR=cs(-.02, .70, .16), uL=(0, 10), uR=(0, 10)); c.k(n, **OPEN)
    for q in 'LR':
        g = STANCE['g' + q][0]; c.k(2, **{'g' + q: g}); c.k(9, **{'g' + q: .80 * g}); c.k(18, **{'g' + q: g}); c.k(30, **{'g' + q: .66 * g}); c.k(n, **{'g' + q: .72 * g})
    # boots: on the floor while the legs push, heel first off, toes last
    late = tq['first'] == 'L'
    for q in 'LR':
        a = FEET[q]; h = HEELUP[q]; e = .25 if q == 'L' else 0; c.foot[q] = []
        for f, p in ((0, h), (1.6, h * .5 if d < 0 else h + 2), (2.8, h + 16), (3.7 + e, 52)):
            c.fk(q, f, a[0], a[1], SOLE, a[2], p, ref=0)
        c.fk(q, 5.4 + e, a[0] * .8, a[1], SOLE + .20, a[2], 70, ref=0); c.fk(q, 30, a[0], a[1], SOLE - .02, a[2], 20, air=True)
        one = q == tq['first']
        c.fk(q, 34, a[0] + .02 * d, a[1], SOLE + (.0 if one else .10), a[2], (-10 if q == 'L' and d >= 0 else 24) if one else (4 if q == 'L' else 40), air=True)
        c.fk(q, n, a[0], a[1], SOLE + (.0 if one else .115), a[2], (-7 if q == 'L' and d >= 0 else 30) if one else (6 if q == 'L' else 44), m='lin')
        c.k(3.7 + e, **{'kf' + q: 0}); c.k(6.4 + e, **{'kf' + q: 1}); c.k(31, **{'kf' + q: 1}); c.k(35.4, **{'kf' + q: 0})
        c.k(0, **{'kf' + q: 0}); c.k(n, **{'kf' + q: 0})
    G = dict(L=L(((4, .05, .02, -.76, 62), (7, .07, .02, -.73, 66), (12.5, .30, .05, -.46, 40), (17, .37, .06, -.285, 14), (23, .36, .05, -.33, 4), (29, .30, .03, -.57, 2), (33, .25, .02, -.68, -4)),
                 ((4, .08, .02, -.75, 58), (6.6, .20, .03, -.62, 46), (10.5, .41, .06, -.33, 18), (16, .40, .06, -.31, 10), (22.5, .37, .05, -.40, -2), (29, .37, .03, -.60, -12), (33, .34, .02, -.665, -12)),
                 ((4, .12, .02, -.74, 40), (7, .27, .02, -.68, 30), (12, .40, .05, -.48, 12), (17.5, .36, .06, -.30, 16), (23.5, .28, .05, -.36, 26), (29.5, .20, .03, -.58, 22), (33, .22, .02, -.68, 8))),
             R=L(((4, -.16, .02, -.73, 66), (7, -.22, .02, -.70, 78), (12.5, -.10, .06, -.52, 78), (17.8, .05, .07, -.34, 58), (23.8, .02, .06, -.37, 46), (30, -.14, .04, -.56, 42), (33.4, -.21, .03, -.655, 40)),
                 ((4, -.22, .02, -.71, 70), (7.4, -.38, .02, -.62, 86), (12.5, -.36, .05, -.50, 100), (17.8, -.04, .08, -.38, 84), (23.8, .05, .07, -.39, 52), (30, -.08, .04, -.58, 40), (33.4, -.18, .03, -.655, 40)),
                 ((4, -.05, .02, -.75, 60), (7, .02, .03, -.70, 60), (12, .12, .07, -.46, 50), (17, .06, .08, -.33, 56), (23, -.10, .06, -.41, 66), (29, -.27, .04, -.58, 58), (33, -.29, .03, -.635, 44))))
    for q in 'LR':
        for f, *w in G[q]:
            c.legkey(q, f, *w)
    c.gain.update(pauldron=1.5, head=1.2); c.ring(5.5, 'chest', (0, -1.6, .8), 6, .20)
    return c


@clip
def jump(): return _jump('jump', 'n')


@clip
def jump_f(): return _jump('jump_f', 'f')


@clip
def jump_b(): return _jump('jump_b', 'b')


@clip
def jump_start():
    """The first 8 ticks of a jump, on the engine's own rise: the frame is already deep
    in the legs, they fire, the boots roll off the toes while the root climbs."""
    r = S.ROOTS['jump']; n = 8
    c = Clip('jump_start', n, ry=r['y'][:n + 1], start=False, end=False, cells=6, track=True, note='first 8 ticks after take-off, then jump_rise; engine root height applied')
    y = np.array(r['y'])
    c.k(0, **STANCE)
    c.k(0, hip=(.0, -.01, -.340 - y[0]), pel=(-38, 22, 0), chest=(-32, 42, 0), head=(-7, 2, 0), hL=(.28, .35, -.336), hR=(-.04, -.41, -.336), eL=(-.5, .7, -.8), eR=(-.6, .7, -.7), uL=(0, -4), uR=(0, -4), loose=.5)
    c.k(2, hip=(.0, -.01, -.235 - y[2] * .5), pel=(-37, 14, 0), chest=(-31, 28, 0), head=(-7, -2, 0), hL=(.42, .35, -.23), hR=(.18, -.41, -.25))
    c.k(4.5, hip=(-.01, -.01, -.075), pel=(-36, 6, 0), chest=(-30, 8, 0), head=(-7, -4, 0), hL=(.46, .29, .05), hR=(.26, -.33, .03), eL=(-.2, .7, -1), eR=(-.2, .7, -1), uL=(4, 10), uR=(4, 10))
    c.k(8, hip=(-.02, -.01, -.02), pel=(-36, 6, 0), chest=(-30, 10, 0), head=(-7, 2, 0), hL=(.44, .25, .07), hR=(.23, -.29, .03), uL=(4, 6), uR=(4, 6), loose=1)
    for s, k in (('L', FEET['L']), ('R', FEET['R'])):       # stage space: the boots stay on the floor while they push
        c.fk(s, 0, k[0], k[1], SOLE + (.0 if s == 'L' else .02), k[2], 4 if s == 'L' else 30); c.fk(s, 1.6, k[0], k[1], SOLE + .03, k[2], 40 if s == 'L' else 56)
        c.fk(s, 3.4, k[0] * .8, k[1], SOLE + .16, k[2], 66 if s == 'L' else 76); c.fk(s, 8, k[0] * .5, k[1], .9, k[2], 60)
        c.k(2, **{'kf' + s: 0}); c.k(5, **{'kf' + s: 1})
    c.legkey('L', 0, .10, .02, -.76, 60); c.legkey('L', 5, .08, .02, -.75, 62); c.legkey('L', 8, .19, .02, -.60, 48); c.legkey('R', 0, -.24, .02, -.72, 70); c.legkey('R', 5, -.28, .02, -.70, 74); c.legkey('R', 8, -.30, .02, -.62, 68)
    return c


@clip
def jump_rise():
    return _jumppose('jump_rise', 'vy above +.05', (-.02, -.01, -.02), (-36, 6, 0), (-30, 10, 0), (-7, 2, 0), RISE['hL'], RISE['hR'],
                     (.20, .02, -.560, 44), (-.30, .02, -.60, 66))


@clip
def jump_apex():
    return _jumppose('jump_apex', 'vy around 0: knees up, body folded over them', (-.01, -.01, .05), (-34, 20, 0), (-28, 34, 0), (-7, 18, 0), (.50, .33, -.11), (.20, -.43, -.15),
                     (.36, .05, -.28, 16), (.04, .06, -.36, 58))


@clip
def jump_fall():
    return _jumppose('jump_fall', 'vy below -.05: legs reach for the floor', (-.02, -.01, .0), (-36, 4, 0), (-30, 14, 0), (-7, 24, 0), FALL['hL'], FALL['hR'],
                     (.24, .03, -.655, -2), (-.22, .04, -.65, 40), eL=(-.3, .9, -.7), eR=(-.4, .9, -.7))




def _touch(name, k):
    """Half a ton comes down. One boot hits, the other a beat later; ankles, knees and hips give one after the
    other, the chest is the last to arrive and folds over them, the fists drop past the guard. Then the legs push
    the frame up, a little too far, and it sinks into the stance."""
    d = FEEL[k]; n = 18; q0 = TOUCH[k]; B = STANCE; cs = lambda a, b, cc: (a, b, cc, 1)
    c = Clip(name, n, start=False, cells=12, note='frame 0 touches down after ' + dict(n='a jump on the spot', f='a jump forward', b='a jump backward')[k] + '; the engine stops the root, the body runs on')
    x = d * .085
    c.k(0, hip=(*q0['hip'], 'go'), pel=q0['pel'], chest=q0['chest'], head=(-7, 20, 0), **OPEN)
    for f, z, w in ((1, -.168, .35), (2, -.268, .70), (3, -.338, .92), (4, -.372, 1), (5, -.376, .98), (6.5, -.348, .80), (8.5, -.262, .42), (10.5, -.184, .10), (12.5, -.136, -.12), (15, -.146, -.03)):
        c.k(f, hip=(ease(q0['hip'][0], B['hip'][0], min(1, f / 5)) + x * w, -.012, z))
    c.k(3.4, pel=(-39, 17 + 3 * d, 0)); c.k(5.6, chest=(-33, 44 + 6 * d, 1)); c.k(9, pel=(-38, 12, 0)); c.k(12.6, pel=(-35, 5, 0), chest=(-31, 9, 0)); c.k(15.4, chest=(-32.4, 17, 0))
    c.k(2.6, head=(-7, 4, 0)); c.k(6.8, head=(-7, 24, 0)); c.k(11, head=(-8, 0, 0)); c.k(14.6, head=(-8, 8, 0))
    c.k(3.2, hL=cs(.34, .50, -.18), hR=cs(.10, .56, -.24)); c.k(6.4, hL=cs(.44, .32, -.44), hR=cs(.18, .42, -.46), eL=(-.3, .9, -.5), eR=(-.5, .9, -.4), uL=(-2, -6), uR=(-2, -6))
    c.k(11.6, hL=(.575, .215, -.085), hR=(.265, -.345, -.125), eL=B['eL'], eR=B['eR'], uL=(6, 4), uR=(5, 4)); c.k(14.8, hL=(.553, .20, -.145), hR=(.238, -.345, -.185), uL=B['uL'], uR=B['uR'])
    for q in 'LR':
        g = B['g' + q][0]; c.k(0, **{'g' + q: .72 * g}); c.k(4.5, **{'g' + q: 1.04 * g}); c.k(9, **{'g' + q: g})
        a = FEET[q]; h = HEELUP[q]; one = q == q0['first']; c.foot[q] = []; t = 0 if one else 1.9
        if one:
            c.fk(q, 0, a[0], a[1], SOLE, a[2], -7 if q == 'L' and d >= 0 else 30); c.fk(q, 1.3, a[0], a[1], SOLE, a[2], 0 if q == 'L' else 10, m='hit')
        else:
            c.fk(q, 0, a[0], a[1], SOLE + .115, a[2], 6 if q == 'L' else 44); c.fk(q, 1.9, a[0], a[1], SOLE, a[2], 4 if q == 'L' else 26, m='hit'); c.fk(q, 3.2, a[0], a[1], SOLE, a[2], 0 if q == 'L' else 8, m='hit')
        if q == 'R':
            c.hold(q, 6, heel=24); c.hold(q, 12, heel=h - 3)
        c.hold(q, n, heel=h); c.events += [(t, 'step_' + q, 1.0)]
    c.gain.update(pauldron=1.6, head=1.3, arms=1.2); c.ring(1, 'chest', (0, 1.8, .8), 8, .22)
    return c


@clip
def land(): return _touch('land', 'n')


@clip
def land_f(): return _touch('land_f', 'f')


@clip
def land_b(): return _touch('land_b', 'b')


def _land(name, n, deep, note):
    c = Clip(name, n, start=False, cells=6 if n < 10 else 7, note=note)
    c.k(0, **STANCE)
    c.k(0, hip=(-.02, -.01, -.120), pel=(-36, 8, 0), chest=(-30, 14, 0), head=(-7, 22, 0), m='go', **FALL)
    if n < 10:
        c.k(2.6, hip=(-.02, -.012, -.320), pel=(-39, 17, 0), chest=(-32, 36, 0), head=(-7, 10, 0), hL=(.46, .26, -.26), hR=(.23, -.32, -.24), eL=(-.1, .6, -1), eR=(-.3, .6, -1))
        c.k(5.6, hip=(-.02, -.01, -.165), chest=(-33.5, 19, 0), pel=(-40, 9, 0)); c.k(5, hL=(.5, .23, -.175), hR=(.22, -.285, -.12))
    else:
        # the frame bottoms out, one glove slaps the floor, then the legs push up
        c.k(3.2, hip=(.02, -.012, -.480), pel=(-36, 30, 0), chest=(-28, 62, 3), head=(-8, 14, 0), hL=(.42, .35, -.456), hR=(.16, -.49, -.336), eL=(-.4, .9, -.2), eR=(-.8, .9, -.2), m='hit')
        c.k(5.0, hip=(.02, -.012, -.470), pel=(-36, 31, 0), chest=(-28, 65, 3), head=(-8, 6, 0), hL=(.42, .35, -.476), hR=(.16, -.49, -.356))
        c.settle(9.2, 1.1, 3)
    c.place('L', 0, heel=-6); c.hold('L', 1.2, heel=0); c.hold('L', n, heel=0)
    c.place('R', 0, heel=38); c.hold('R', 2, heel=20 if n < 10 else 40)
    if n > 10:
        c.hold('R', 5, heel=44); c.hold('R', 10, heel=18)
    c.hold('R', n, heel=12)
    c.gain.update(pauldron=1.4)
    c.events += [(0, 'step_L', 1.0), (0, 'step_R', 1.0)]
    return c


@clip
def land_hard(): return _land('land_hard', 14, True, 'after a missed air attack (Idle with duration 14) or a launch')


def _dive(name, side, dist=1.61):
    """Flying spear kick. The body folds over the chambered knee, then hip, knee and
    heel open into one descending line; the other leg is locked under the pelvis, the
    arms are thrown back. It never freezes: from contact to the floor the pelvis keeps
    rolling over the heel, the free leg unfolds towards the ground and the trunk comes
    forward over it."""
    c = _airbase(name, 30, cells=12, marks=[13], active=(13, 21), dist=dist, react='hit_heavy', stun=16, cx=.45, note='root height belongs to the engine; may enter at frame 8')
    x = dist - .20; z = .70; R = side == 'R'; o = -1 if R else 1; q = 'L' if R else 'R'; cs = lambda a, b, cc: (a, b, cc, 1)
    y = 1 if R else -1
    c.k(0, hip=(-.02, -.01, -.02), pel=(-36, 6, 0), chest=(-30, 10, 0), head=(-7, 2, 0), hL=RISE['hL'], hR=RISE['hR'])
    c.k(5, hip=(-.02, -.01, .06), pel=(-20 if R else -54, 26, 0), chest=(-40 if R else -24, 48, 0), head=(-6, 24, 0))
    c.k(9.5, hip=(.10, .0, .13), pel=(10 if R else -60, 4, -6 * y), chest=(-20 if R else -36, 32, 0), head=(-4, 26, 0))
    c.k(13, hip=(.44 if R else .39, .0, .130), pel=(42 if R else -78, -30, -12 * y), chest=(30 if R else -68, -14, -9 * y), head=(-3, 22, 0), m='hit')
    c.k(16, hip=(.46 if R else .42, .0, .10), pel=(48 if R else -84, -22, -9 * y), chest=(40 if R else -78, 4, -7 * y), head=(-3, 26, 0))
    c.k(21, hip=(.36 if R else .34, .0, .03), pel=(24 if R else -62, -4, -5 * y), chest=(12 if R else -54, 30, -3 * y), head=(-4, 26, 0))
    c.k(26, hip=(.08, -.01, .0), pel=(-26 if R else -44, 8, 0), chest=(-26 if R else -36, 34, 0))
    c.k(30, hip=(-.02, -.01, .0), pel=(-36, 4, 0), chest=(-30, 14, 0), head=(-7, 24, 0), **FALL)
    c.k(0, kfL=1, kfR=1); c.k(9, **{'kf' + side: 1}); c.k(13, **{'kf' + side: (0, 'hit')}); c.k(18, **{'kf' + side: 0}); c.k(24, **{'kf' + side: 1}); c.k(30, kfL=1, kfR=1)
    P = sole_at((x, 0, z), 4 * -o, -52)
    c.foot[side] = []
    c.fk(side, 0, *P, 4 * -o, -52); c.fk(side, 13, *P, 4 * -o, -52); P2 = sole_at((x + .010, 0, z - .03), 4 * -o, -48); c.fk(side, 15, *P2, 4 * -o, -48)
    P3 = sole_at((x - .10, .0, z - .12), 4 * -o, -40); c.fk(side, 21, *P3, 4 * -o, -40)
    rise = ((.20, .02, -.560, 44), (-.30, .02, -.60, 66)); fall = ((.24, .03, -.655, -2), (-.22, .04, -.65, 40))
    a, b = (rise[1], rise[0]) if R else rise; a1, b1 = (fall[1], fall[0]) if R else fall
    c.legkey(side, 0, *a); c.legkey(side, 5, .24, .05, -.42, 34); c.legkey(side, 9.5, .40, .04, -.20, 6); c.legkey(side, 21, .52, .02, -.52, -8); c.legkey(side, 26, .30 if R else .40, .02, -.66, 0); c.legkey(side, 30, *a1)
    c.legkey(q, 0, *b); c.legkey(q, 5, .24, .05, -.44, 34); c.legkey(q, 10, .10, .09, -.36, 80); c.legkey(q, 14, *((-.08, .10, -.36, 108) if R else (-.20, .08, -.32, 118))); c.legkey(q, 18, *((-.10, .08, -.46, 92) if R else (-.24, .08, -.44, 100))); c.legkey(q, 23, -.04, .06, -.66, 44); c.legkey(q, 30, *b1)
    c.kpole[side] = [(0, (1, .2, .1), ''), (9, (.7, .1, 1), ''), (14, (.6, .1, .8), ''), (30, (1, .2, .1), '')]
    c.kpole[q] = [(0, (1, .2, .1), ''), (14, (1, .30, .35), ''), (30, (1, .2, .1), '')]
    h, g = 'h' + side, 'h' + q
    c.k(6, **{h: cs(.40, .22, -.10), g: cs(.36, .26, -.14)})
    c.k(13, **{h: cs(-.26, .50, -.34), g: cs(.40, .20, .06), 'e' + side: (-.8, .9, .1), 'e' + q: (-.2, .8, -.9), 'u' + side: (-14, 4)}); c.k(17, **{h: cs(-.22, .54, -.20), g: cs(.34, .34, .04), 'u' + side: (-12, 8)})
    c.k(22.5, **{h: cs(.12, .60, .02), g: cs(.22, .54, .06), 'e' + side: (-.4, 1, -.3), 'e' + q: (-.4, 1, -.4), 'u' + side: (0, 4)})
    c.ring(13, 'chest', (0, -2.4, 0), 9, .28)
    contact(c, 13, 'sole' + side, (x, 0, z), 15)
    return c


CLIPS['dive_R'] = lambda: _dive('dive_R', 'R')
CLIPS['dive_L'] = lambda: _dive('dive_L', 'L')


def _airjab(name, side, dist=1.41):
    """Flying hammer straight: the fist is cocked behind the ear, then hips, shoulder, elbow
    and knuckles open along one falling line. The legs stay as the jump left them, lead knee
    up, rear leg behind, whichever fist flies: they only open a little against the punch and
    swing under for the landing. Changing legs in four ticks was a snap."""
    c = _airbase(name, 27, cells=12, marks=[11], active=(11, 19), dist=dist, react='hit_mid', stun=15, cx=.40, note='root height belongs to the engine; may enter at frame 7')
    x = dist - .21; z = 1.00; R = side == 'R'; o = -1 if R else 1; q = 'L' if R else 'R'; y = 1 if R else -1
    c.k(0, hip=(-.02, -.01, -.02), pel=(-36, 6, 0), chest=(-30, 10, 0), head=(-7, 2, 0), hL=RISE['hL'], hR=RISE['hR'])
    c.k(6.5, hip=(-.05, -.01, .05), pel=(-50 if R else -22, 2, 0), chest=(-96 if R else 38, -2, -8 * y), head=(-6, 18, 0))
    c.k(9, pel=(-31 if R else -38, 12, 2 * y))
    c.k(11, hip=(.10 if R else .15, .0, .055), pel=(-10 if R else -54, 24, 5 * y), chest=(38 if R else -86, 42, 10 * y), head=(-2, 22, 0), m='hit')
    c.k(14, hip=(.14 if R else .23, .0, .04), pel=(0 if R else -62, 29, 5 * y), chest=(56 if R else -104, 52, 11 * y), head=(-2, 28, 2 * y))
    c.k(19, hip=(.10, .0, .02), pel=(-8 if R else -54, 22, 3 * y), chest=(32 if R else -80, 44, 7 * y), head=(-4, 26, 0))
    c.k(27, hip=(-.02, -.01, .0), pel=(-36, 4, 0), chest=(-30, 14, 0), head=(-7, 24, 0), **FALL)
    c.legkey('L', 0, .20, .02, -.560, 44); c.legkey('R', 0, -.30, .02, -.60, 66)
    for f, l, r_ in ((6, (.39, .05, -.36, 22), (-.36, .04, -.53, 90)), (11, (.35, .06, -.33, 26), (-.43, .05, -.47, 94)), (15, (.33, .06, -.40, 24), (-.42, .06, -.48, 88)), (20, (.27, .05, -.56, 12), (-.32, .05, -.58, 62))):
        c.legkey('L', f, *l); c.legkey('R', f, *r_)
    c.legkey('L', 27, .24, .03, -.655, -2); c.legkey('R', 27, -.22, .04, -.65, 40)
    h, e, t_ = 'h' + side, 'e' + side, 't' + side; cs = lambda a, b, cc: (a, b, cc, 1)
    c.k(6.5, **{h: cs(-.02, .50, .32), e: (-.8, 1, .3), t_: 10, 'u' + side: (-16, 14)}); c.k(8.5, **{h: cs(.12, .48, .30), e: (-.6, 1, .3)}); c.k(11, **{e: (-.3, .9, -.3), t_: (78, 'hit'), 'u' + side: (16, 6)}); c.k(19, **{t_: 70, e: (-.4, .9, -.35), 'u' + side: (10, 0)}); c.k(23, **{h: cs(.30, .50, -.14), t_: 24, e: (-.2, .9, -.8), 'u' + side: (3, 2)})
    path = [(0, (.2, .4 * o, 1.6)), (7.5, (.05, .52 * o, 1.74)), (9.4, (.56, .30 * o, 1.46)), (11, (x, 0, z), 'lin'), (13, (x + .006, -.05 * o, z - .10)), (16, (x - .10, -.14 * o, z - .24)), (19, (x - .26, -.12 * o, z - .30)), (24, (x - .5, .2 * o, z + .0))]
    c.strike(side, path, [(6.6, 0), (9.0, .8), (11, 1), (17, 1), (23, 0)])
    c.k(6.5, **{'h' + q: cs(.56, .14, .06), 'u' + q: (8, 4)}); c.k(11.4, **{'h' + q: cs(-.06, .54, -.24), 'e' + q: (-1, .8, -.2), 'u' + q: (-10, 4)}); c.k(17, **{'h' + q: cs(.04, .60, -.10), 'e' + q: (-.6, 1, -.3), 'u' + q: (0, 6)})
    c.ring(11, 'chest', (0, 2.0, 0), 9, .28)
    contact(c, 11, 'fist' + side, (x, 0, z), 13)
    return c


CLIPS['airjab_L'] = lambda: _airjab('airjab_L', 'L')
CLIPS['airjab_R'] = lambda: _airjab('airjab_R', 'R')


# ------------------------------------------------------------------- hit reactions
def _scaled(key, stun, n=30):
    """The engine's knockback path on the 30-frame clock of a reaction clip."""
    x = np.array(S.ROOTS[key]['x']); y = np.array(S.ROOTS[key]['y'])
    t = np.arange(n + 1) / n * stun
    last = len(x) - 1
    return np.interp(t, np.arange(last + 1), x), np.interp(t, np.arange(last + 1), y)


def _react(name, key, stun, n=30, **kw):
    x, y = _scaled(key, stun, n)
    c = Clip(name, n, x, start=False, cells=12, note=f'frame 0 is the impact (held in hit stop); authored for {key}, {stun} ticks', knock=key, stun_ref=stun, cx=.0, **kw)
    c.k(0, **{**STANCE, 'loose': .5})
    c.place('L', 0); c.place('R', 0)
    return c


@clip
def hit_high():
    """Light blow to the jaw. Frame 0, the one hit stop holds, is a third of the way in:
    skull turned off the target, chest caved, rear knee giving. Skull, neck, shoulders
    and hips run after each other; the rear boot catches, the head shakes it off."""
    c = _react('hit_high', 'hit_by_jab', 11); cs = lambda a, b, cc: (a, b, cc, 1)
    c.k(0, hip=(-.045, -.012, -.195), pel=(-32, 1, -2), chest=(-15, 3, 7), head=(24, -16, 18), hL=cs(.52, .06, -.18), hR=cs(.36, .20, -.16), jaw=11, eL=(-.2, .8, -1), eR=(-.3, .9, -1))
    c.k(2.2, head=(42, -30, 26)); c.k(3.4, chest=(4, -16, 12), hip=(-.13, -.02, -.180)); c.k(4.4, pel=(-22, -8, -4))
    c.k(4, hL=cs(.46, .20, -.30), hR=cs(.26, .36, -.28), jaw=13, eL=(-.2, .9, -1), eR=(-.3, 1, -1), uL=(-8, 6), uR=(-10, 6), gL=.7, gR=.7)
    c.k(6, head=(34, -34, 22), hip=(-.17, -.03, -.200)); c.k(8.6, hip=(-.15, -.03, -.260), chest=(-12, 14, 5), pel=(-28, 8, 1))
    c.k(10.5, head=(4, 24, 4), hL=cs(.40, .16, -.36), hR=cs(.32, .28, -.36), jaw=2, gL=1, gR=1)
    c.k(14, hip=(-.07, -.02, -.235), pel=(-37, 12, 0), chest=(-34, 29, -2), head=(-22, 18, -5)); c.k(17, head=(-2, 12, 2), hL=cs(.50, .05, -.18), hR=cs(.38, .20, -.20), jaw=0, eL=(-.05, .7, -1), eR=(-.3, .8, -1), uL=(3, 2), uR=(3, 2))
    c.settle(20, .8, 3)
    c.hold('R', 1.5, heel=-2)
    c.step('R', 2, 8, lift=.055, peel=20, heel=2, x=FEET['R'][0] - .04, ref=12); c.hold('R', 15, heel=16); c.step('R', 19, 24, lift=.016, peel=24)
    c.hold('L', 4, heel=-14).hold('L', 7.5, heel=-12)
    c.step('L', 8, 13.5, lift=.035, land='ball', peel=6)
    c.k(26, loose=1); c.ring(1, 'head', (3, -5, 5), 9, .20)
    return c


@clip
def hit_snap():
    """Skull on skull: the face is driven straight back, the neck bends first, the
    collar follows, both arms are thrown up loose; he rocks back on his heels, takes
    one stamp backwards and folds forward over it."""
    c = _react('hit_snap', 'hit_by_headbutt', 16); cs = lambda a, b, cc: (a, b, cc, 1)
    c.k(0, hip=(-.05, -.012, -.185), pel=(-34, 2, 0), chest=(-26, 0, 2), head=(-2, -30, 6), hL=cs(.50, .20, -.12), hR=cs(.36, .30, -.12), jaw=13, eL=(-.2, .9, -1), eR=(-.3, .9, -1))
    c.k(2.4, head=(4, -58, 9)); c.k(3.6, chest=(-20, -28, 5), hip=(-.16, -.02, -.150)); c.k(5, pel=(-28, -18, 1), hL=cs(.44, .44, .12), hR=cs(.36, .48, .10), eL=(-.2, 1, -.4), eR=(-.2, 1, -.4), uL=(8, 10), uR=(8, 10), gL=.35, gR=.35)
    c.k(7, head=(2, -50, 8), chest=(-20, -34, 4), hip=(-.24, -.02, -.175)); c.k(9, pel=(-32, -4, 0), hL=cs(.36, .56, .16), hR=cs(.26, .60, .14))
    c.k(11.5, hip=(-.22, -.02, -.300), chest=(-32, 14, 0), pel=(-38, 14, 0), jaw=3); c.k(13.5, head=(-8, 36, -4), hL=cs(.42, .30, -.34), hR=cs(.32, .36, -.40), eL=(-.2, .8, -1), eR=(-.4, .8, -1), uL=(2, -4), uR=(2, -4), gL=.8, gR=.8)
    c.k(15.5, chest=(-38, 40, -2), hip=(-.13, -.02, -.290)); c.k(19, hip=(-.06, -.015, -.215), pel=(-39, 12, 0), chest=(-35, 27, 0), head=(-16, 14, 3), jaw=0, gL=1, gR=1)
    c.settle(22, 1.0, -4)
    a = FEET
    c.fk('L', 0, a['L'][0], a['L'][1], SOLE, -10, -8); c.fk('L', 4, .42, .15, SOLE + .02, -6, -28); c.fk('L', 9, .44, .15, SOLE, -8, -20); c.fk('L', 12.5, .46, .15, SOLE, -10, 0, ref=12.5); c.hold('L', 16)
    c.step('L', 16.5, 22, lift=.035, land='ball', peel=10); c.info['skid'] = [('L', 0, 12)]; c.events += [(1, 'skid_L', .7)]
    c.hold('R', 2, heel=-8); c.step('R', 3, 10, x=-.46, y=-.22, yaw=-58, ref=13, lift=.08, peel=16, heel=4, land='heel'); c.hold('R', 16, heel=14); c.step('R', 20, 25.5, lift=.03, peel=28)
    c.events += [(10, 'step_R', 1.0)]; c.k(26, loose=1)
    c.ring(2, 'head', (0, -5, 3), 8, .2).ring(10.5, 'chest', (0, 3, 0), 9, .25)
    return c


def _turned(name, g):
    """Kick or backfist across the head: the skull goes first, wraps the neck and pulls
    shoulders and hips round after it; the outer arm is flung off by the spin, one boot
    has to cross over to catch him, and he unwinds hips first. g: +1 away from the
    camera, -1 towards it."""
    c = _react(name, 'hit_by_roundhouse' if g > 0 else 'hit_by_backfist', 20); cs = lambda a, b, cc: (a, b, cc, 1); S_ = STANCE
    y = lambda base, d: base + g * d; A, B = ('L', 'R') if g > 0 else ('R', 'L')
    c.k(0, hip=(-.05, g * .01, -.190), pel=(y(-36, 4), 3, 3 * -g), chest=(y(-32, 18), 4, 9 * -g), head=(y(-8, 36), -4, 22 * -g), hL=cs(.48, .16, -.16), hR=cs(.36, .28, -.14), jaw=13, eL=(-.2, .9, -1), eR=(-.3, .9, -1))
    c.k(2.6, head=(y(-8, 88), 6, 34 * -g)); c.k(4.4, chest=(y(-32, 66), 14, 20 * -g), hip=(-.13, g * .05, -.205)); c.k(6.4, pel=(y(-36, 44), 8, 9 * -g))
    c.k(5, **{'h' + B: cs(.52, .30, .10), 'h' + A: cs(.06, .54, -.10), 'e' + B: (-.1, 1, -.4), 'e' + A: (-.7, 1, .0), 'u' + B: (14, 8), 'u' + A: (-12, 6), 'g' + A: .4, 'g' + B: .4})
    c.k(7.4, head=(y(-8, 104), 24, 26 * -g), chest=(y(-32, 88), 28, 16 * -g), hip=(-.18, g * .08, -.260), jaw=6)
    c.k(9.5, pel=(y(-36, 58), 16, 4 * -g), **{'h' + B: cs(.54, -.02, .02), 'h' + A: cs(-.04, .58, -.20)})
    c.k(12, hip=(-.15, g * .06, -.330), chest=(y(-32, 74), 46, 8 * -g), head=(y(-8, 78), 44, 10 * -g))
    c.k(15.5, pel=(y(-36, 26), 18, 0), hip=(-.09, g * .02, -.280), chest=(y(-32, 40), 42, 2 * -g), head=(y(-8, 26), 26, -6 * -g), **{'h' + B: cs(.46, .12, -.30), 'h' + A: cs(.24, .40, -.36), 'u' + B: (3, 0), 'u' + A: (0, -4), 'g' + A: .9, 'g' + B: .9})
    c.k(19.5, pel=(y(-36, 2), 12, 0), hip=(-.04, 0, -.215), chest=(y(-32, 6), 28, 0), head=(-14, 14, -3), jaw=0, gL=1, gR=1)
    c.settle(22.5, 1.1, -6 * g)
    if g > 0:      # spun away from the camera: the rear boot crosses in front
        c.fk('L', 4, .40, .16, SOLE, 8, 14); c.fk('L', 9, .34, .17, SOLE, 34, 26); c.fk('L', 12.5, .30, .17, SOLE, 46, 30, ref=12.5); c.hold('L', 15.5, yaw=30, heel=24); c.step('L', 16, 22, lift=.05, land='ball', peel=26); c.info['skid'] = [('L', 0, 12)]
        c.hold('R', 2.5, heel=26); c.step('R', 3, 10, x=-.12, y=-.34, yaw=10, ref=12, lift=.09, peel=36, heel=2, land='heel'); c.hold('R', 14.5, heel=10); c.step('R', 15, 21, lift=.05, peel=30)
    else:          # spun open: the lead boot is dragged round behind the hip
        c.fk('R', 4, -.32, -.20, SOLE, -74, 4); c.fk('R', 9, -.34, -.18, SOLE, -100, 0); c.fk('R', 12.5, -.36, -.18, SOLE, -108, 0, ref=12.5); c.hold('R', 16.5, yaw=-96); c.step('R', 20, 25.5, lift=.03, peel=26); c.info['skid'] = [('R', 0, 12)]
        c.hold('L', 2.5, heel=20); c.step('L', 3, 10, x=.26, y=.30, yaw=-74, ref=12, lift=.09, peel=34, heel=2, land='heel'); c.hold('L', 14.5, heel=8); c.step('L', 15, 21, lift=.05, land='ball', peel=24)
    c.k(26, loose=1); c.gain.update(pauldron=1.3)
    c.ring(1, 'head', (4 * g, 0, 5), 8, .2).ring(10, 'chest', (0, 3, 0), 9, .25)
    return c


@clip
def hit_turn_out(): return _turned('hit_turn_out', 1)


@clip
def hit_turn_in(): return _turned('hit_turn_in', -1)


@clip
def hit_mid():
    """Blow to the body: the belly is hollow around the fist on frame 0, the hips are
    carried away under the trunk, both elbows clamp down, he coughs his weight out
    onto the lead leg and comes up slowly, chest first, gloves last."""
    c = _react('hit_mid', 'hit_by_low', 11); cs = lambda a, b, cc: (a, b, cc, 1)
    c.k(0, hip=(-.07, -.012, -.195), pel=(-41, 25, 0), chest=(-30, 40, 2), head=(-7, 14, 0), hL=cs(.50, .10, -.22), hR=cs(.38, .18, -.22), jaw=9)
    c.k(3, hip=(-.21, -.02, -.215), pel=(-44, 36, 0)); c.k(4, chest=(-26, 66, 4)); c.k(5, head=(-4, 50, 5), hL=cs(.40, .10, -.36), hR=cs(.36, .12, -.40), eL=(-.3, .8, -.9), eR=(-.4, .9, -.9), uL=(14, -8), uR=(14, -8), jaw=12)
    c.k(8, hip=(-.17, -.02, -.290), pel=(-42, 32, 0)); c.k(9.5, chest=(-34, 60, 0), head=(-8, 40, 0), jaw=4, hL=cs(.42, .10, -.40), hR=cs(.36, .14, -.44))
    c.k(12.5, chest=(-36, 63, -1), head=(-10, 46, -1), hip=(-.11, -.02, -.300), jaw=9)            # the cough
    c.k(17.5, hip=(-.04, -.015, -.225), pel=(-40, 15, 0), chest=(-36, 34, 0), jaw=0); c.k(18.5, head=(-7, 14, 0), hL=cs(.48, .06, -.26), hR=cs(.38, .20, -.28), uL=(4, 0), uR=(3, 0))
    c.settle(21, .9, 0)
    c.hold('R', 2, heel=20)
    c.step('R', 2.5, 9, lift=.045, peel=26, heel=8, x=FEET['R'][0] - .04, ref=12); c.hold('R', 16, heel=18); c.step('R', 18, 23.5, lift=.016, peel=24); c.hold('L', 6, heel=-4)
    c.step('L', 6.5, 13, lift=.035, land='ball', peel=10)
    c.k(26, loose=1); c.ring(1, 'chest', (0, 3.5, 0), 8, .22)
    return c


@clip
def hit_low():
    """The lead knee is knocked out from under the body: the hip on that side drops,
    the trunk swings over it, one glove reaches for the floor, the rear leg takes the
    whole weight and pushes it up again."""
    c = _react('hit_low', 'hit_by_low', 11); cs = lambda a, b, cc: (a, b, cc, 1)
    c.k(0, hip=(-.02, .02, -.235), pel=(-46, 12, 12), chest=(-32, 24, 4), head=(-6, 22, 0), hL=cs(.52, .14, -.16), hR=cs(.34, .28, -.12), jaw=6)
    c.k(3.4, hip=(-.05, .05, -.360), pel=(-54, 18, 18)); c.k(4.6, chest=(-42, 42, 16), head=(-12, 34, 12), hL=cs(.40, .26, -.48), hR=cs(.20, .54, -.02), eL=(-.4, .9, -.7), eR=(-.4, 1, -.3), uL=(6, -10), uR=(-4, 10), gL=.5, jaw=8)
    c.k(8, hip=(-.09, .04, -.405), pel=(-51, 21, 15), chest=(-40, 50, 13), head=(-16, 26, 8), hL=cs(.38, .28, -.52), hR=cs(.16, .58, .02), jaw=1)
    c.k(13, hip=(-.09, .0, -.330), pel=(-44, 17, 6), chest=(-38, 44, 4), head=(-10, 14, 0), hR=cs(.28, .42, -.24))
    c.k(18, hip=(-.04, -.012, -.225), pel=(-40, 12, 1), chest=(-35, 28, -1), hL=cs(.46, .10, -.30), hR=cs(.38, .22, -.24), uL=(3, 0), uR=(3, 2), gL=1, eL=(-.1, .75, -1), eR=(-.35, .8, -1), jaw=0)
    c.settle(21, .9, 3)
    a = FEET['L']
    c.fk('L', 0, a[0] - .07, a[1] + .07, SOLE + .04, 8, -10, 10)
    c.fk('L', 4, .16, .30, SOLE + .06, 30, -16, 16); c.fk('L', 7.5, .24, .26, SOLE, 20, 0, 0, ref=9, m='hit'); c.hold('L', 14)
    c.step('L', 14.5, 20, lift=.035, land='ball', peel=12)
    c.hold('R', 3, heel=24); c.step('R', 3.5, 9, x=-.42, lift=.03, peel=30, heel=24, ref=10); c.step('R', 19, 24.5, lift=.02, peel=28)
    c.k(26, loose=1); c.ring(1, 'pel', (0, 0, 3), 9, .25)
    return c


@clip
def hit_heavy():
    """Boot or signature in the breastplate. The plate goes first: skull and both arms
    are left behind and whip forward, then the bend runs back through chest, belly and
    pelvis in turn, the lead boot skids on its heel, the rear boot stamps, the mass
    piles up over it, sinks deep, and is carried forward again."""
    c = _react('hit_heavy', 'hit_by_boot', 19); cs = lambda a, b, cc: (a, b, cc, 1)
    c.k(0, hip=(-.09, -.01, -.185), pel=(-34, 4, 0), chest=(-26, -6, 3), head=(-6, 24, 4), hL=cs(.62, .24, -.12), hR=cs(.50, .28, -.14), eL=(-.1, .9, -.9), eR=(-.2, .9, -.9), jaw=11, uL=(12, 2), uR=(12, 2))
    c.k(2.4, chest=(-20, -26, 5), head=(-4, 34, 5), hL=cs(.64, .24, .02), hR=cs(.58, .28, .0), gL=.4, gR=.4); c.k(3.4, hip=(-.24, -.02, -.140)); c.k(4.6, pel=(-28, -22, -2))
    c.k(6, chest=(-14, -40, 6), head=(2, -20, 8), hL=cs(.54, .42, .16), hR=cs(.46, .46, .14), eL=(-.2, 1, -.4), eR=(-.2, 1, -.4), uL=(8, 10), uR=(8, 10))
    c.k(8.2, head=(6, -50, 8), hip=(-.29, -.02, -.175), pel=(-30, -14, -1)); c.k(9.5, chest=(-20, -26, 3), hL=cs(.34, .60, .14), hR=cs(.24, .64, .10), gL=.6, gR=.6)
    c.k(12, hip=(-.21, -.02, -.345), pel=(-40, 14, 1), head=(-2, 6, 2)); c.k(14, chest=(-40, 40, -3), hL=cs(.40, .36, -.40), hR=cs(.30, .42, -.46), eL=(-.2, .8, -.9), eR=(-.4, .8, -.9), uL=(3, -6), uR=(3, -6), jaw=2)
    c.k(15.5, head=(-14, 44, -4), hip=(-.13, -.02, -.350), pel=(-43, 20, 0)); c.k(18, chest=(-38, 44, -1), gL=1, gR=1)
    c.k(20.5, hip=(-.04, -.014, -.235), pel=(-40, 13, 0), chest=(-34, 28, 0), head=(-7, 12, 0), jaw=0)
    c.settle(23.4, 1.2, 5)
    a = FEET
    c.fk('L', 0, a['L'][0], a['L'][1], SOLE, -10, -8); c.fk('L', 4, .44, .14, SOLE + .02, -6, -26); c.fk('L', 9, .42, .14, SOLE, -8, -16)
    c.fk('L', 13, .47, .14, SOLE, -10, 0, ref=13); c.hold('L', 16)
    c.step('L', 16.5, 22.5, lift=.04, land='ball', peel=10)
    c.fk('R', 0, a['R'][0], a['R'][1], SOLE, -52, 6); c.fk('R', 3, -.24, -.19, SOLE + .07, -48, 30); c.fk('R', 7, -.46, -.20, SOLE + .08, -56, -8)
    c.fk('R', 10.5, -.52, -.21, SOLE, -60, -10, ref=12.5, m='hit'); c.hold('R', 12, heel=0); c.hold('R', 19, heel=20)
    c.step('R', 20, 26, lift=.022, peel=26)
    c.events += [(1, 'skid_L', 1.0), (10.5, 'step_R', 1.0)]; c.k(27, loose=1)
    c.ring(10.5, 'chest', (0, 3, 0), 9, .25)
    c.info['skid'] = [('L', 0, 13)]
    return c


@clip
def hit_launch():
    """Uppercut. The chin is driven up, the spine follows it link by link, the hips are
    pulled out of the boots and swing up in front: the blow has put the whole machine
    into a backward turn that nobody can stop in the air. It turns about its centre of
    mass, arms and shins trail; past the half turn he pulls the knees in and it spins
    faster, then he opens again and reaches for the floor with his boots, because the
    engine puts him on the floor soon after the stun."""
    c = _react('hit_launch', 'hit_by_upper', 21, end=False); cs = lambda a, b, cc: (a, b, cc, 1); K = .24
    def body(f, pel, chest, head, dx=0, dz=0, roll=0, m='', yaw=-34):
        a = math.radians(pel); w = min(1, f / 5)
        c.k(f, m, hip=(-.02 + dx - K * math.sin(a) * w, -.01, -.09 + dz + K * (1 - math.cos(a)) * w), pel=(yaw, pel, roll), chest=(yaw + 6, chest, roll * 1.3), head=(yaw + 28 if f < 3 or f > 27 else yaw + 12, head, roll))
    body(0, -4, -10, -40, dz=-.02, roll=1); body(2.4, -20, -40, -78, dx=.05, dz=.02, roll=2); body(5, -52, -78, -112, dx=.03, dz=.02, roll=4)
    body(9, -112, -128, -146, roll=6); body(13, -178, -174, -176, roll=5); body(17, -250, -232, -222, roll=3); body(21, -314, -290, -286, roll=1); body(25, -350, -334, -340); body(30, -362, -346, -344, dz=.04)
    c.k(0, jaw=13, hL=cs(.44, .14, -.30), hR=cs(.34, .24, -.30), gL=.6, gR=.6)
    c.k(3, hL=cs(.34, .44, -.42), hR=cs(.26, .50, -.44), eL=(-.4, 1, -.5), eR=(-.4, 1, -.5), uL=(10, -6), uR=(10, -6), gL=.3, gR=.3)
    c.k(7.5, hL=cs(.44, .62, -.06), hR=cs(.36, .66, -.10), eL=(-.2, 1, -.4), eR=(-.2, 1, -.4), uL=(8, 6), uR=(8, 6), jaw=5)
    c.k(12, hL=cs(.30, .66, .26), hR=cs(.22, .70, .22), eL=(-.3, 1, .0), eR=(-.3, 1, .0), uL=(2, 14), uR=(2, 14))
    c.k(17, hL=cs(.46, .34, -.10), hR=cs(.42, .40, -.16), eL=(-.2, 1, -.6), eR=(-.2, 1, -.6), uL=(8, 0), uR=(8, 0), gL=.7, gR=.7, jaw=0)
    c.k(22, hL=cs(.44, .44, -.16), hR=cs(.38, .50, -.20)); c.k(26, **FALL); c.k(30, **FALL); c.k(24, gL=1, gR=1)
    for s, k in (('L', ((0, .34, .03, -.66, 10), (3, .20, .04, -.76, 40), (6.5, .30, .06, -.72, 46), (10, .44, .09, -.58, 40), (14, .40, .11, -.36, 34), (18, .38, .10, -.30, 24), (22, .40, .07, -.46, 6), (26, .30, .04, -.66, -4), (30, .24, .03, -.72, -4))),
                 ('R', ((0, -.24, .03, -.66, 44), (3, -.12, .05, -.76, 56), (6.5, .06, .09, -.74, 60), (10, .28, .12, -.64, 50), (14, .38, .13, -.42, 44), (18, .30, .12, -.36, 40), (22, .12, .09, -.52, 34), (26, -.12, .05, -.68, 38), (30, -.20, .04, -.72, 38)))):
        for q in k:
            c.legkey(s, *q)
        c.k(0, **{'kf' + s: 0}); c.k(2, **{'kf' + s: 1}); c.k(30, **{'kf' + s: 1})
        c.hold(s, 1, heel=36); c.hold(s, 30)
    c.ring(1, 'head', (0, -7, 0), 8, .18)
    return c


@clip
def guard_break():
    """The guard is blown open: both forearms fly out, the chest is exposed, a deep
    stagger before the hands come up again."""
    c = _react('guard_break', 'hit_by_jab', 28, n=30)
    c.rx = np.interp(np.arange(31) * 28 / 30, np.arange(29), -np.array([.068 * (1 - .84 ** k) / .16 for k in range(29)]))
    c.k(0, **{**STANCE, **GUARD}); c.k(0, hip=(-.09, -.012, -.165), chest=(-14, -4, 0), pel=(-28, -2, 0), head=(-4, -6, 2), hL=(.34, .49, .09), hR=(.28, -.49, .11), eL=(-.4, .5, -1), eR=(-.4, .5, -1), loose=.4)
    c.k(3, hip=(-.17, -.02, -.140), pel=(-26, -12, 0), chest=(-10, -26, 0), head=(-2, -20, 2), hL=(.28, .698, .07), hR=(.16, -.698, .11), eL=(-.6, .6, -1), eR=(-.6, .6, -1), tL=10, tR=10, uL=(-14, 12), uR=(-14, 12), gL=.45, gR=.45, m='hit')
    c.k(7, hip=(-.15, -.02, -.205), pel=(-28, -8, 0), chest=(-14, -20, 0), head=(-2, -8, 2), hL=(.2, .718, -.07), hR=(0, -.698, -.03), gL=.5, gR=.5)
    c.k(14, hip=(-.12, -.02, -.290), pel=(-38, 16, 3), chest=(-32, 32, 3), head=(-9, 26, 2), hL=(.32, .45, -.376), hR=(.06, -.49, -.416), eL=(-.5, .6, -.8), eR=(-.5, .6, -.8), uL=(2, -4), uR=(2, -4), gL=.7, gR=.7)
    c.k(20, hip=(-.07, -.015, -.245), pel=(-40, 14, 0), chest=(-34, 30, 0), head=(-8, 18, 0), hL=(.46, .29, -.29), hR=(.21, -.34, -.27))
    c.k(26.5, hip=(-.02, -.01, -.140), pel=(-40, 8, 0), chest=(-34, 17, 0), head=(-7, 11, 0), hL=(.53, .235, -.125), hR=(.212, -.278, -.068), eL=(-.05, .42, -1), eR=(-.15, .5, -1), tL=18, tR=18, uL=(4, 2), uR=(3, 2), gL=1, gR=1, loose=1)
    c.hold('L', 2, heel=-14).hold('L', 6, heel=-10); c.step('L', 7.5, 13, lift=.03, land='flat', peel=6)
    c.hold('R', 1.5, heel=4); c.step('R', 2, 7.5, x=-.36, lift=.05, peel=20, heel=4, ref=12); c.hold('R', 14, heel=20); c.step('R', 19, 24.5, lift=.02, peel=26)
    c.ring(1, 'head', (0, -5, 0), 8, .2).ring(7.5, 'chest', (0, 2, 0), 9, .25)
    return c


# ------------------------------------------------------------------- swept off the feet
def _getup(c, t0):
    """14 frames from flat on the back to the stance. He rolls onto the camera-side hip,
    plants that glove behind him, pushes the hips off the floor between glove and lead
    boot, threads the rear leg back under and stands up into the guard."""
    if S.BODY == 'brass' and c.name == 'tripped':                 # a barrel does not roll over its hip: it rocks (brass.py)
        import brass; return brass.getup(c, t0)
    k = lambda f, **kw: c.k(t0 + f, **kw); n = t0 + 14; x = c.R(t0) - c.R(n) * 0
    k(1, pel=(-14, -92, 8), chest=(-18, -74, 10), head=(-8, -44, 0), hip=(.05, .0, -.762), hL=(.28, .53, .01), hR=(-.18, -.598, -.25), lie=(-4, -8, -4), eL=(-.4, 1, .2), eR=(-.8, .7, .1))
    k(4, pel=(-30, -56, 22), chest=(-46, -26, 18), head=(-12, -2, 4), hip=(.03, -.06, -.715), hL=(.48, .37, -.05), hR=(-.22, -.49, -.436), eR=(-.9, .5, .0), lie=(0, 0, 0), gL=.8, jaw=0)
    k(7, pel=(-42, -8, 24), chest=(-52, 18, 16), head=(-12, 10, 4), hip=(.02, -.07, -.520), hL=(.52, .25, -.11), hR=(-.14, -.49, -.476), eL=(-.05, .42, -1), eR=(-.9, .5, -.1), gL=1)
    k(9.6, pel=(-42, 17, 8), chest=(-40, 45, 6), head=(-9, 10, 0), hip=(-.03, -.03, -.310), hL=(.5, .25, -.17), hR=(.04, -.39, -.336), eR=(-.4, .7, -.8), gR=1)
    k(12, pel=(-40, 10, 0), chest=(-35, 24, 1), head=(-7, 9, 0), hip=(-.03, -.012, -.185), hL=(.5, .24, -.18), hR=(.21, -.3, -.16))
    k(14, **STANCE)
    c.w['R'] = [q for q in c.w['R'] if q[0] < t0] + [(t0 + f, (c.R(n) - .30, -.46, .035), '') for f in (2, 6.4)] + [(t0 + 10.5, (c.R(n) + .16, -.34, .84), '')]
    for f, w in ((1.5, 0), (3.5, 1), (6.6, 1), (10.2, 0)):
        c.k(t0 + f, kR=w)
    for s, K in (('L', ((1.5, .20, .08, -.58, 24), (3, .12, .06, -.44, 44), (4.2, .06, .05, -.34, 56), (6, .06, .05, -.34, 40))), ('R', ((2, .44, .06, -.38, 6), (5, .38, .14, -.32, 6), (7, .20, .26, -.24, 20), (9, .02, .30, -.24, 20)))):
        for f, *q in K:
            c.legkey(s, t0 + f, *q)
        c.foot[s] = [q for q in c.foot[s] if q[0] < t0]
    c.k(t0 + 1.6, kfL=1); c.k(t0 + 4.4, kfL=0); c.k(t0 + 6, kfR=1); c.k(t0 + 9, kfR=0)
    c.fk('L', t0 + 4.4, *FEET['L'][:2], SOLE, FEET['L'][2], 0, ref=n); c.hold('L', n)
    c.fk('R', t0 + 7, .02, -.46, .24, -56, 24, ref=n); c.fk('R', t0 + 9, -.19, -.40, .17, -58, 26, ref=n)
    c.fk('R', t0 + 11.2, FEET['R'][0], FEET['R'][1], SOLE, -52, 34, ref=n, m='hit'); c.hold('R', n, heel=12)
    c.kpole['L'] = [(0, (1, .2, .2), ''), (n, (1, .2, .2), '')]; c.kpole['R'] = [(0, (1, .3, .2), ''), (n, (1, .3, .2), '')]
    c.events += [(t0 + 3.5, 'hand_R', .6), (t0 + 4.6, 'step_L', .6), (t0 + 11.2, 'step_R', .6)]


@clip
def tripped():
    """Swept. Frames 0 and 1 are keyed: the struck boot is already leaving in the kick's
    direction, the other knee buckles, the shoulders start to go. From there to 21 he is a
    falling machine (falls.py): 14 parts under the engine's gravity, muscles that first
    grab for balance, then go limp with the impact. Upper back, hips, arms, then one heel
    after the other hit the floor. From 22 he rolls onto the near fist, loads it, brings
    both boots under the hips and stands up."""
    c = Clip('tripped', 36, 'tripped', start=False, cells=12, note='frame 0 is the impact; frames 2 to 20 are a rigid body fall', cx=-.05, cz=.8, body=True); cs = lambda a, b, cc: (a, b, cc, 1)
    c.k(0, **STANCE)
    c.k(0, hip=(-.03, .01, -.185), pel=(-38, 3, 9), chest=(-30, 6, 2), head=(-8, 16, 0), hL=cs(.50, .24, -.14), hR=cs(.36, .34, -.12), jaw=8, loose=.7)
    # what the muscles want while he falls: arms thrown wide, chin in, legs apart and bent unevenly
    c.k(5, hip=(-.04, .0, -.240), pel=(-34, -28, 6), chest=(-28, -16, 4), head=(-10, 4, 0), hL=cs(.34, .66, .14), hR=cs(.18, .74, .10), eL=(-.3, 1, -.2), eR=(-.3, 1, -.2), gL=.3, gR=.3)
    c.k(11, hip=(.0, .0, -.560), pel=(-24, -72, 2), chest=(-22, -56, 3), head=(-10, -26, 0), hL=cs(.26, .72, .22), hR=cs(.12, .78, .16))
    c.k(15.5, hip=(.05, .0, -.740), pel=(-14, -92, 0), chest=(-12, -86, 0), head=(-8, -62, 0), hL=cs(.10, .74, .10), hR=cs(.06, .76, .06), jaw=0)
    c.k(20, hip=(.05, .0, -.740), pel=(-14, -92, 0), chest=(-12, -86, 0), head=(-8, -70, 0), hL=cs(.16, .72, .0), hR=cs(.10, .74, -.04))
    _getup(c, 22)
    for s, k in (('L', ((0, .42, .06, -.62, -4), (5, .52, .10, -.50, -6), (10, .46, .12, -.58, 4), (15.5, .40, .12, -.58, 10), (20.5, .36, .12, -.60, 6))),
                 ('R', ((0, -.24, .04, -.62, 30), (5, .10, .10, -.60, 30), (10, .34, .14, -.52, 20), (15.5, .30, .16, -.54, 16), (21, .36, .14, -.46, 10)))):
        for q in k:
            c.legkey(s, *q)
        c.k(0, **{'kf' + s: 0}); c.k(2, **{'kf' + s: 1})
    c.fk('L', 0, .43, .19, SOLE + .05, -2, -14, 12); c.fk('L', 2, .52, .24, SOLE + .16, 4, -20, 16); c.fk('R', 0, *FEET['R'][:2], SOLE, -50, 24)
    s = S.solve(c); r = S.ROOTS['tripped']['x']
    sim = falls.aimed(s, 1, 28, 21, (r[21] + .06, -.02), TRIP[0], spin=TRIP[1], kicks=TRIP[2],
                      tone={1: {'': .4, 'shin': .02, 'thigh': .05, 'foot': .05}, 6: {'': .3, 'shin': .05, 'thigh': .12, 'upperarm': .45}, 10: {'': .3, 'thigh': .25, 'shin': .2}, 13: .10, 15: .03, 23: .5, 28: .8, **({17.5: {'': .05, 'upperarm': .22, 'forearm': .10}, 20: {'': .10, 'upperarm': .5, 'forearm': .3}} if S.BODY == 'volt' else {19: .06})})      # Volt's long arm starts back early, or it whips round when he gets up
    s = falls.replace(c, s, 1, 28, sim, 1, 7)
    if S.BODY == 'volt':                                     # the rear boot does not dig into the floor when the back arrives
        i = S.RIG.i['thigh_R']; f = np.arange(len(s['Q'])); a = np.radians(TRIPUP) * np.where(f < 8, S.smooth((f - 4) / 4), 1 - S.smooth((f - 9) / 5)); co, si = np.cos(a), np.sin(a); o, l = np.zeros(len(a)), np.ones(len(a))
        W = np.array([[co, o, si], [o, l, o], [-si, o, co]]).transpose(2, 0, 1); G = s['G'][:, i]; Q = s['Q'].copy(); Q[:, i] = S.m2q(S.q2m(Q[:, i]) @ np.swapaxes(G, 1, 2) @ W @ G); s = falls.finish(c, s, Q, s['hips'])
    return c, falls.on_floor(c, s, 9, 33)


TRIPUP = -14          # degrees
TRIP = ((-.055, 0, -.004), (0, -4.5, 0), [(1, 'foot_L', (.16, .06, .08), None), (1, 'shin_L', (.11, .04, .05), None), (1.5, 'foot_R', (.22, .03, .09), None), (1.5, 'shin_R', (.15, .02, .06), None), (1.5, 'thigh_R', (.05, .0, .02), None)])


# ------------------------------------------------------------------- throw
@clip
def throw(dist=1.36):
    """The attempt: sink, lunge, both hands clamp the opponent's shoulders at 7. A hit
    continues in throw_lift; a miss closes on air and stumbles half a step."""
    c = Clip('throw', 37, 'throw', marks=[7], active=(7, 11), dist=dist, react=None, cx=.42, cells=12, note='attempt and whiff; a hit switches to throw_lift')
    x = dist - .23; z = 1.26
    c.k(3, hip=(.0, -.01, -.250), pel=(-34, 14, 0), chest=(-26, 30, 0), head=(-6, 8, 0), hL=(.34, .47, -.25), hR=(.26, -.49, -.27), eL=(-.4, .9, -.6), eR=(-.4, .9, -.6), gL=.1, gR=.1, tL=30, tR=30)
    c.k(7, hip=(.27, .0, -.215), pel=(-14, 16, 0), chest=(-6, 34, 0), head=(-3, 6, 0), eL=(-.1, 1, -.5), eR=(-.1, 1, -.5), tL=30, tR=30, uL=(12, 2), uR=(12, 2), m='hit')
    c.k(9.5, hip=(.29, .0, -.220), pel=(-13, 17, 0), chest=(-5, 36, 0), head=(-3, 6, 0), gL=.62, gR=.62)
    c.k(14, hip=(.24, .0, -.240), pel=(-16, 18, 0), chest=(-8, 40, 0), head=(-4, 10, 0), hL=(.5, .23, -.15), hR=(.46, -.23, -.17), gL=.9, gR=.9, uL=(8, 0), uR=(8, 0))
    c.k(21, hip=(.10, -.01, -.215), pel=(-30, 13, 0), chest=(-24, 28, 0), head=(-7, 12, 0), hL=(.4, .25, -.15), hR=(.27, -.28, -.19), eL=(-.1, .6, -1), eR=(-.2, .6, -1), gL=1, gR=1, tL=18, tR=18)
    c.settle(26, 1.0, -5)
    for s, o in (('L', 1), ('R', -1)):
        c.strike(s, [(0, (.6, .5 * o, 1.0)), (4, (x - .40, .42 * o, 1.05)), (7, (x, .19 * o, z), 'lin'), (9.5, (x - .02, .15 * o, z)), (14, (x - .18, .10 * o, z - .06)), (20, (x - .4, .1 * o, z))],
                 [(2, 0), (4, .7), (7, 1), (11, 1), (17, 0)])
    c.step('L', 1, 6, x=.50, y=.12, ref=7, lift=.05, land='heel', peel=12)
    c.hold('L', 22); c.step('L', 22.5, 28, lift=.03, land='ball', peel=14)
    c.hold('R', 3, heel=30); c.step('R', 3.5, 8, x=-.20, y=-.16, yaw=-36, ref=8, lift=.02, heel=40, peel=44)
    c.hold('R', 17, heel=36); c.step('R', 17.5, 23.5, lift=.03, peel=38)
    for s in 'LR':
        contact(c, 7, 'fist' + s, (x, .19 * (1 if s == 'L' else -1), z), 9)
    return c


THROW_D = 1.25                   # authored distance between the roots at the grab


THROWS = dict(hoist=(2.03, 10, 15, 9), vault=(2.14, 11, 13, 11), shoulder=(1.89, 11, 13, 11))    # peak, rise ticks, drop from, drop ticks


def victim_root(f, d=THROW_D, style='hoist'):
    """The engine's arc, thrower at the origin, in the thrower's world."""
    pk, r, f0, dr = THROWS[style]; f = np.asarray(f, float)
    u = np.clip(f / 24, 0, 1); b = u * u * (3 - 2 * u)
    l = np.clip((f - 2) / r, 0, 1); q = np.clip((f - f0) / dr, 0, 1)
    return d + b * (-1.94 - d), pk * l * l * (3 - 2 * l) * (1 - q * q)


def flipped(p, turn=0):
    """The same world pose drawn with the other face. The engine mirrors the model, so
    a reflected body with left and right exchanged is the identical picture: this is
    what lets a throw run straight through the engine's face flip at tick 12."""
    o = {}
    for k, v in p.items():
        if k in ('pel', 'chest', 'head'):
            o[k] = (180 - v[0] + turn, v[1], -v[2])
        elif k == 'hip':
            o[k] = (-v[0], v[1], v[2])
        elif k == 'lie':
            o[k] = tuple(-q for q in v)
        else:
            q = k[:-1] + {'L': 'R', 'R': 'L'}.get(k[-1], k[-1])
            o[q] = (-v[0], *v[1:]) if k in ('hL', 'hR') and len(v) == 3 else v
    return o


@clip
def thrown():
    """Victim of the press throw, 44 frames: scooped at chest and hip, tipped over the
    thrower's head until he lies flat on two hands, then hurled. He rolls once about
    his long axis and comes down on his back at 24. Frames 0 to 11 use the old face."""
    x_, y = victim_root(np.arange(45))
    a = Clip('thrown', 12, ry=y[:13], start=False, end=False)
    a.k(0, **STANCE)
    a.k(0, hip=(-.02, -.01, -.150), pel=(-34, 6, 0), chest=(-20, 12, 0), head=(-4, 6, 0), hL=(.4, .39, -.07), hR=(.34, -.39, -.09), eL=(-.4, 1, -.3), eR=(-.4, 1, -.3), gL=.6, gR=.6, loose=.5, jaw=8)
    a.k(3, hip=(.01, -.01, -.10), pel=(-22, 26, 0), chest=(-12, 44, 0), head=(-2, 14, 0), hL=(.46, .43, -.19), hR=(.4, -.43, -.21), gL=.4, gR=.4)
    a.k(5.5, hip=(-.08, .0, -.42), pel=(-14, 50, 0), chest=(-8, 60, 0), head=(-4, 30, 0), hL=(.35, .47, .105, 1), hR=(.306, .49, .042, 1), lie=(-4, -6, 0))
    a.k(7.2, hip=(-.18, .0, -.625), pel=(-6, 68, 0), chest=(-4, 76, 0), head=(-2, 44, 0), lie=(-10, -14, -8))
    a.k(9, hip=(-.28, .0, -.755), pel=(-2, 84, 0), chest=(-2, 86, 0), head=(0, 60, 0), hL=(.306, .55, .21, 1), hR=(.35, .51, .168, 1), lie=(-16, -22, -20))
    T = dict(hip=(-.585, .0, -.840), pel=(0, 92, 0), chest=(0, 84, 0), head=(0, 60, 0), hL=(.394, .49, .231, 1), hR=(.328, .55, .273, 1), eL=(-.3, 1, .0), eR=(-.3, 1, .0), gL=.3, gR=.3, lie=(-20, -26, -30), jaw=(4,))
    a.k(12, m='lin', **T)
    LA = {'L': ((0, .30, .02, -.60, 10), (3, .16, .02, -.72, 40), (6, .06, .05, -.74, 60), (9, .16, .10, -.62, 50), (12, -.02, .12, -.72, 60)),
          'R': ((0, -.26, .02, -.60, 40), (3, -.12, .04, -.70, 56), (6, .12, .06, -.60, 50), (9, -.06, .10, -.72, 62), (12, .26, .10, -.52, 40))}
    for s, k in LA.items():
        for q in k:
            a.legkey(s, *q)
        a.k(0, **{'kf' + s: 0}); a.k(3, **{'kf' + s: 1}); a.k(12, **{'kf' + s: 1})
        a.place(s, 0); a.hold(s, 1.5, heel=30); a.hold(s, 12, heel=40)
    b = Clip('thrown', 12, ry=y[12:25], start=False, end=False)
    b.k(0, **STANCE); b.k(0, m='lin', **flipped(T)); b.k(0, loose=.6, kfL=1, kfR=1)
    b.k(2.2, hip=(1.01, .0, -.905), pel=(180, 84, 0), chest=(180, 80, 0), head=(180, 66, 0), lie=(16, 20, 26), hL=(.24, .59, .252, 1), hR=(.284, .53, .21, 1))
    b.k(4, hip=(1.00, .0, -.780), pel=(179, 86, 0), chest=(179, 92, 0), head=(179, 84, 0), lie=(30, 44, 40), hL=(.042, .61, .21, 1), hR=(.02, .61, .252, 1))
    b.k(6, hip=(.76, .0, -.690), pel=(177, 98, 0), chest=(177, 104, 0), head=(177, 110, 0), lie=(76, 92, 92), hL=(.064, .65, .105, 1), hR=(-.024, .65, .252, 1))
    b.k(8, hip=(.52, .0, -.690), pel=(175, 108, 0), chest=(175, 110, 0), head=(175, 122, 0), lie=(132, 144, 150), hL=(.24, .63, .126, 1), hR=(.152, .65, .21, 1))
    b.k(10, hip=(.28, .0, -.700), pel=(173, 104, 0), chest=(173, 104, 0), head=(173, 100, 0), lie=(166, 172, 176), hL=(.372, .55, .21, 1), hR=(.306, .59, .21, 1))
    b.k(12, hip=(.05, .0, -.760), pel=(172, 92, 0), chest=(171, 86, 0), head=(172, 58, 0), lie=(178, 178, 176), hL=(.24, .63, .168, 1), hR=(.174, .65, .105, 1), gL=.5, gR=.5, jaw=(9, 'hit'), m='lin')
    b.k(9, loose=.4); b.k(11.5, loose=0)
    for s, k in (('L', ((0, *LA['R'][-1][1:]), (3, .20, .10, -.56, 40), (5.5, -.10, .10, -.74, 60), (8, .02, .10, -.76, 44), (12, .46, .08, -.56, 2))),
                 ('R', ((0, *LA['L'][-1][1:]), (3, .02, .12, -.70, 56), (5.5, .06, .10, -.74, 56), (8, .22, .10, -.70, 30), (12, .54, .10, -.48, 4)))):
        for q in k:
            b.legkey(s, *q)
        b.place(s, 0)
    d = Clip('thrown', 20, start=False, end=True)
    d.k(0, **STANCE); d.k(0, kfL=1, kfR=1, loose=.6)
    d.k(0, hip=(.05, .0, -.760), pel=(-8, -92, 0), chest=(-9, -86, 0), head=(-8, -58, 0), lie=(-2, -2, -4), hL=(.24, .63, .168, 1), hR=(.174, .65, .105, 1), eL=(-.3, 1, .0), eR=(-.3, 1, .0), gL=.5, gR=.5, jaw=9, m='go')
    d.k(1.8, hip=(.05, .0, -.700), pel=(-9, -101, 0), chest=(-9, -92, 0), head=(-7, -86, 0), hL=(.196, .65, .105, 1), hR=(.152, .67, .042, 1))
    d.k(4.2, hip=(.05, .0, -.766), pel=(-10, -92, 0), chest=(-9, -87, 0), head=(-6, -82, 0), gL=.95, gR=.95, hL=(-.08, .658, -.125), hR=(-.1, -.658, -.15), jaw=0)
    for s, k in (('L', ((0, .46, .08, -.56, 2), (3, .20, .10, -.72, 10), (5, .10, .10, -.75, 14))), ('R', ((0, .54, .10, -.48, 4), (3.5, .28, .10, -.62, 14), (5.5, .18, .09, -.68, 16)))):
        for q in k:
            d.legkey(s, *q)
        d.place(s, 0)
    _getup(d, 6)
    return _thrown_clip('thrown', 'throw_lift', 'hoist', y, a, b, d)


def _thrown_clip(name, other, style, y, a, b, d):
    c = Clip(name, 44, ry=y, start=False, end=False, cells=12, note=f'victim, {style} throw; frame 24 is the impact', cut=12, style=style, base='idle', body=True, cz=1.55, zoom=.62)
    c.events = [(24 + f, n, v) for f, n, v in d.events] + [(24, 'body', 1.0)]
    c.parts = [(a, 0, 12), (b, 12, 24), (d, 24, 44)]
    c.info['partner'] = lambda f: _pairview(other, f)
    c.info['faces'] = lambda f: -1 if f < 12 else 1
    c.info['worldx'] = lambda f: float(victim_root(f, THROW_D, style)[0])
    s = falls.carried_victim(c, S.join(S.join(S.solve(a), S.solve(b), 12), S.solve(d), 24), 12, 24, c.info['worldx'])
    return c, falls.on_floor(c, s, 24, 41)


def _pairview(other, f):
    import preview as PV
    c, s = solved(other); f = min(f, c.n)
    return PV.skin(s['G'][f], s['X'][f], (c.info['worldx'](f), 0, 0), c.info['faces'](f)), c.info['worldx'](f)


def _on(name, f, bone, p):
    """World position of a rest-space point on a bone of the other fighter."""
    c, s = solved(name); i = S.RIG.i[bone]; k = min(int(round(f)), c.n)
    q = s['X'][k, i] + s['G'][k, i] @ S.RIG.R[i].T @ (np.asarray(p, float) - S.RIG.h[i])
    return np.array([c.info['worldx'](k) + c.info['faces'](k) * q[0], q[1], q[2]])


def _grip(f, side):
    """Where the thrower's glove holds the victim: first both shoulders, then the rear
    glove under the breastplate and the lead glove under the belt. side: thrower's
    glove before the flip."""
    o = 1 if side == 'L' else -1; z = S.RIG.h[S.RIG.i['spine_03']][2]; hz = S.RIG.hipz
    a = _on('thrown', f, 'spine_03', (.115, .185 * o, z + .18))
    if side == 'R':
        b = _on('thrown', f, 'spine_03', (.135, -.03, z + .06)); w = float(S.smooth(f / 5.5))
        return a * (1 - w) + b * w
    b = _on('thrown', f, 'hips', (.10, .01, hz - .03 - .17 * float(S.smooth(f / 4) * (1 - S.smooth((f - 8.5) / 4))))); w = float(S.smooth((f - .3) / 4.2))
    return a * (1 - w) + b * w + np.array([-.10, 0, 0]) * 4 * w * (1 - w)


@clip
def throw_lift():
    """Press throw of the heavy frames. Clamp, sink under the load with a scoop at the
    belt, drive; the knees give under the weight at 9 and at 14 before the arms lock;
    a foot shifts to stay under it; then the whole body turns and hurls it away."""
    a = Clip('throw_lift', 12, start=False, end=False)
    a.k(0, **STANCE)
    G = dict(gL=.55, gR=.55)
    a.k(0, hip=(.24, .0, -.225), pel=(-14, 17, 0), chest=(-6, 35, 0), head=(-3, 6, 0), eL=(-.1, 1, -.5), eR=(-.1, 1, -.5), tL=30, tR=30, uL=(12, 2), uR=(12, 2), loose=0, **G)
    a.k(3.4, hip=(.34, .0, -.400), pel=(-36, 20, 0), chest=(-34, 34, 0), head=(-14, 0, 0), eL=(-.2, 1, -.7), eR=(-.2, 1, -.7), uL=(12, 0), uR=(10, 4))
    a.k(6.6, hip=(.20, .0, -.215), pel=(-66, 4, 0), chest=(-68, -4, 0), head=(-44, -22, 0), eL=(.3, 1, -.7), eR=(.3, 1, -.7), uL=(6, 14), uR=(6, 16))
    a.k(9.0, hip=(.07, .0, -.250), pel=(-82, 2, 0), chest=(-84, -6, 0), head=(-66, -30, 0), eL=(.4, 1, -.5), eR=(.4, 1, -.5), uL=(2, 20), uR=(2, 20))
    T = dict(hip=(.0, .0, -.060), pel=(-90, 0, 2), chest=(-90, -7, 0), head=(-84, -34, 0), eL=(.4, 1, -.4), eR=(.4, 1, -.4), uL=(0, 22), uR=(0, 22), tL=(0,), tR=(0,))
    a.k(12, m='lin', **T)
    for s in 'LR':
        a.strike(s, [(f, tuple(_grip(f if f < 12 else 11.99, s))) for f in range(0, 12)] + [(12, tuple(_grip(12, s)))], [(0, 1), (12, 1)])
    a.fk('L', 0, .50, .12, SOLE, -10, 0); a.hold('L', 4.4); a.step('L', 4.6, 8.4, x=.34, y=-.02, yaw=-60, ref=0, lift=.03, land='flat', peel=10, heel=0); a.hold('L', 12, yaw=-62)
    a.fk('R', 0, -.20, -.16, SOLE, -36, 40); a.hold('R', 5, heel=26); a.step('R', 7.2, 10.8, x=-.32, y=.02, yaw=-116, ref=0, lift=.03, heel=0, land='flat', peel=24); a.hold('R', 12, yaw=-116)
    b = Clip('throw_lift', 29, start=False, end=True)
    b.k(0, **STANCE)
    b.k(0, m='lin', **flipped(T, -360)); b.k(0, loose=0, **G)
    b.k(2.2, hip=(-.07, .0, -.205), pel=(-94, 0, 7), chest=(-98, -6, 14), head=(-80, -30, 10), uL=(0, 20), uR=(0, 20))      # load: knees give away from the throw
    b.k(4.4, hip=(.22, .0, -.075), pel=(-66, 8, 0), chest=(-52, 12, -4), head=(-36, 0, 0), uL=(6, 14), uR=(8, 14), eL=(-.1, 1, -.4), eR=(-.1, 1, -.4), gL=.3, gR=.3)
    b.k(7, hip=(.40, .0, -.150), pel=(-26, 20, 0), chest=(4, 38, 0), head=(-4, 10, 0), hL=(.54, .37, .01), hR=(.62, -.29, -.03), uL=(14, 2), uR=(16, 2), gL=.05, gR=.05)
    b.k(10.5, hip=(.42, -.005, -.270), pel=(-16, 32, 0), chest=(14, 60, 0), head=(-4, 26, 0), hL=(.38, .43, -.336), hR=(.42, -.41, -.436), eL=(-.4, 1, -.2), eR=(-.4, 1, -.2), uL=(8, -4), uR=(8, -4), gL=.3, gR=.3)
    b.k(14.5, hip=(.38, -.005, -.300), pel=(-20, 30, 0), chest=(6, 56, 0), head=(-4, 28, 0), hL=(.32, .45, -.396), hR=(.3, -.45, -.456), loose=1, gL=.8, gR=.8, tL=18, tR=18)
    b.k(18, hip=(.31, -.01, -.250), pel=(-28, 20, 0), chest=(-14, 38, 0), head=(-6, 14, 0), hL=(.42, .35, -.27), hR=(.26, -.37, -.31), eL=(-.1, .6, -1), eR=(-.25, .6, -1), gL=1, gR=1)
    b.settle(22.3, 1.0, 5)
    for s, q in (('L', 'R'), ('R', 'L')):
        b.strike(s, [(f, tuple(_grip(12 + f, q) * np.array([-1, 1, 1]))) for f in range(0, 7)], [(0, 1), (3.8, 1), (6, 0)])
    b.fk('L', 0, .32, .02, SOLE, -64, 0); b.hold('L', 3); b.step('L', 3.2, 6.6, x=.70, y=.11, yaw=-12, ref=0, lift=.07, land='heel', peel=22, heel=0); b.hold('L', 17); b.step('L', 17.4, 23, lift=.045, land='ball', peel=16)
    b.fk('R', 0, -.34, -.02, SOLE, -118, 0); b.step('R', .4, 2.6, x=-.42, y=-.05, yaw=-112, ref=0, lift=.02, land='flat', peel=6, heel=0); b.hold('R', 3.2, yaw=-104, heel=12); b.hold('R', 6.8, yaw=-52, heel=54); b.step('R', 7, 11.4, x=-.10, y=-.16, yaw=-44, ref=0, lift=.05, heel=42, peel=60); b.hold('R', 17, heel=38); b.step('R', 23.2, 27, lift=.03, peel=40)
    b.ring(11, 'chest', (0, 2.4, 0), 8, .22)
    return _lift_clip('throw_lift', 'thrown', 'hoist', 'hoist group (volt, titan, brass); frame 0 is the hit frame, release at 16, slam at 24', a, b, 16)


HOLD = .62


def _lift_clip(name, other, style, note, a, b, release):
    for p in (a, b):
        p.info['hold'] = HOLD
    c = Clip(name, 41, start=False, end=False, hold=HOLD, cells=12, note=note + '; hold f11 until the flip at 12', cut=12, style=style, dist=THROW_D, cx=-.1, cz=1.55, zoom=.62, body=True)
    c.events = [(12 + f, n, v) for f, n, v in b.events] + a.events + [(release, 'release', 1.0), (24, 'slam', 1.0)]
    c.parts = [(a, 0, 12), (b, 12, 41)]
    c.info['partner'] = lambda f: _pairview(other, f); c.info['other'] = other
    c.info['faces'] = lambda f: 1 if f < 12 else -1
    c.info['worldx'] = lambda f: 0.0
    s = S.join(off_floor(a, S.solve(a))[1], off_floor(b, S.solve(b))[1], 12)
    return c, falls.arms_clear(c, falls.on_floor(c, s, 9 if style == 'vault' else 14, 34), 16, 36)


def gripgap(name, o):
    """Gap in mm between the posed knuckles and the grip points, for every frame in which a
    glove is fully closed on the victim, and those points. o: pose with info.knuckleL/R."""
    c, _ = solved(name); gap, pts = [], {'L': [], 'R': []}
    for p, a, e in c.parts:
        for q in 'LR':
            if not p.w[q] or not p.ch['k' + q]:
                continue
            t = np.arange(p.n + 1.0); w = S.curve(p.ch['k' + q], t)[:, 0]; W = S.curve(p.w[q], t)
            for f in range(p.n + (a > 0)):
                if w[f] > .999 and not 1 <= a + f <= 4:
                    gap.append(round(float(np.linalg.norm(o['info']['knuckle' + q][a + f] - W[f])) * 1000, 1)); pts[q].append((a + f, W[f]))
    return gap, pts


# clips made to follow each other without a fade
THEN = dict(jump='land', jump_f='land_f', jump_b='land_b', land_f='idle', land_b='idle', jump_start='jump_rise', hit_launch='land_hard', land_hard='idle', land='idle', win_a='win_a_hold', win_b='win_b_hold', duck_in='duck')


# ------------------------------------------------------------------- VOLT: Circuit Breaker
@clip
def sig_circuit_breaker(dist=1.51):
    """Volt's piston punch. Two frames: the lead glove is thrown out like a sight, the
    right fist is racked back past the hip, the trunk coils a full quarter turn over
    the rear leg. The engine rushes the root from 4 to 10: the body is fired like a
    ram, both boots leave the floor, the lead boot lands with the fist at 10. The
    recoil cylinder drives the arm a second time at 12: the shoulder is knocked back,
    then punched through further than the first time. Boots grind, he folds over the
    spent arm, rips it out sideways and vents standing tall before the guard."""
    c = Clip('sig_circuit_breaker', 36, 'signature', marks=[10], active=(10, 15), dist=dist, react='hit_heavy', stun=24, cx=.42, cells=12)
    x = dist - .23; z = 1.42; cs = lambda a, b, cc: (a, b, cc, 1)
    c.k(1.6, hip=(-.06, -.03, -.230), pel=(-66, 8, -3)); c.k(2.2, chest=(-90, 16, -8), head=(-8, 8, 0))
    c.k(4, hip=(-.12, -.04, -.330), pel=(-80, 10, -4), chest=(-118, 20, -14), head=(-10, 6, -2))
    c.k(7, hip=(-.02, -.02, -.250), pel=(-52, 20, -2), chest=(-104, 34, -10), head=(-6, 8, 0))
    c.k(9, pel=(2, 22, 2))
    c.k(10, hip=(.115, .0, -.205), pel=(14, 21, 3), chest=(40, 28, 9), head=(-1, 12, 4), m='hit')
    c.k(11.4, hip=(.095, .0, -.195), pel=(8, 17, 2), chest=(22, 22, 5), head=(-1, 6, 2))
    c.k(12.6, hip=(.175, .0, -.235), pel=(24, 24, 5), chest=(64, 38, 14), head=(1, 20, 6), m='hit')
    c.k(15.5, hip=(.190, .0, -.265), pel=(27, 26, 6), chest=(72, 46, 15), head=(1, 26, 6))
    c.k(19.5, hip=(.15, .0, -.245), pel=(18, 22, 3), chest=(50, 40, 8), head=(-3, 18, 3))
    c.k(24.5, hip=(.05, -.01, -.120), pel=(-30, 2, 0), chest=(-36, -2, -4), head=(-9, -4, 0))
    c.settle(29, 1.5, 6)
    # racked fist: elbow high behind, forearm level with the target
    c.k(2, hR=cs(.08, .44, -.30), eR=(-1, .5, .3), tR=20); c.k(4.2, hR=cs(-.06, .46, -.30), eR=(-1, .5, .5), tR=10, uR=(-18, 6)); c.k(7.2, hR=cs(.0, .44, -.26), uR=(-18, 6))
    c.k(10, eR=(-.1, .7, -1), tR=(88, 'hit'), uR=(14, 3)); c.k(12.6, uR=(24, 4)); c.k(17, tR=88, uR=(20, 2)); c.k(23, hR=cs(.36, .40, -.30), eR=(-.4, 1, -.7), tR=20, uR=(-4, 6))
    c.strike('R', [(0, (.3, -.3, 1.25)), (7, (.42, -.34, 1.18)), (10, (x, 0, z), 'hit'), (11.4, (x - .055, -.01, z - .005)), (12.6, (x + .060, 0, z + .004), 'hit'), (15, (x + .050, .01, z - .02)), (18.5, (x - .05, -.03, z - .10)), (22, (x - .4, -.3, z - .22))],
             [(7, 0), (10, 1, 'hit'), (17, 1), (22, 0)])
    # lead hand measures the target, then rips back to the ribs
    c.k(3.4, hL=cs(.60, .16, .04), eL=(-.1, .8, -.7), tL=50, gL=.30, uL=(10, 2)); c.k(7, hL=cs(.60, .14, .02), tL=50, gL=.40, uL=(10, 2)); c.k(10, hL=cs(.04, .48, -.30), eL=(-1, .6, .0), tL=10, gL=1, uL=(-10, 2)); c.k(17, hL=cs(.10, .48, -.32), eL=(-1, .6, -.2), tL=10, uL=(-6, 0))
    c.k(25, hL=cs(.38, .34, -.30), eL=(-.3, .9, -.9), tL=26, uL=(2, 2))
    c.hold('L', 3.6, heel=-6, yaw=-14)
    c.fk('L', 5.2, .16, .13, SOLE + .07, -10, 24); c.fk('L', 7.6, .40, .13, SOLE + .12, -8, -14)
    c.fk('L', 9.6, .55, .13, SOLE, -6, -16, m='hit'); c.fk('L', 11, .55, .13, SOLE, -6, 0); c.fk('L', 14, .57, .13, SOLE, -6, 0)
    c.fk('L', 18, .57, .13, SOLE, -6, 0); c.hold('L', 23)
    c.step('L', 23.5, 29.5, lift=.05, land='ball', peel=14)
    c.hold('R', 3, heel=10).hold('R', 5, heel=58, yaw=-34)
    c.fk('R', 7, -.64, -.18, SOLE + .06, -26, 72); c.fk('R', 9.6, -.36, -.17, SOLE + .015, -14, 58); c.fk('R', 12, -.27, -.17, SOLE, -6, 58); c.fk('R', 14, -.25, -.17, SOLE, -4, 62)
    c.fk('R', 18, -.25, -.17, SOLE, -4, 60); c.hold('R', 20.5, heel=50); c.step('R', 21, 26.5, lift=.035, peel=48)
    c.ring(10, 'chest', (-3.0, 0, -1), 11, .30).ring(12.6, 'chest', (-3.5, 1.2, -1), 11, .22)
    c.events += [(1.5, 'rack', 1.0), (4, 'launch', 1.0), (9.6, 'step_L', 1.0), (12, 'recoil', 1.0), (24, 'vent', 1.0)]
    c.info['skid'] = [('L', 10, 18), ('R', 10, 18)]
    contact(c, 10, 'fistR', (x, 0, z), 11)
    return c


# ------------------------------------------------------------------- knockout
@clip
def ko():
    """The last blow. It snaps the skull back and drives him onto his heels; one stamp
    backwards almost saves him; then the current fails from the top down and the machine
    simply collapses under its own weight: from frame 9 on nothing is keyed but the
    dying strength of the muscles (falls.py). Two failed restarts jerk through the
    wreck, the last frame is held."""
    c = Clip('ko', 60, start=False, end=False, cells=12, note='frame 0 is the impact; frames 9 to 60 are a rigid body collapse; holds the last frame', cx=-.75, cz=.85, body=True); cs = lambda a, b, cc: (a, b, cc, 1)
    c.k(0, **STANCE); c.place('L', 0); c.place('R', 0)
    c.k(0, hip=(-.06, -.01, -.175), pel=(-32, 0, 0), chest=(-20, -4, 5), head=(14, -30, 13), hL=cs(.50, .18, -.16), hR=cs(.36, .30, -.14), jaw=12, loose=.6)
    c.k(3.6, hip=(-.17, -.02, -.130), pel=(-24, -14, -3), chest=(-2, -36, 9), head=(28, -58, 18), hL=cs(.50, .40, -.02), hR=cs(.38, .46, -.06), eL=(-.3, 1, -.5), eR=(-.3, 1, -.5), gL=.4, gR=.4)
    c.k(8, hip=(-.36, -.03, -.205), pel=(-28, -10, 1), chest=(-12, -22, 7), head=(12, -20, 14), hL=cs(.40, .54, -.10), hR=cs(.28, .60, -.14), jaw=4)
    c.k(12, hip=(-.52, -.03, -.300), pel=(-28, -12, 1), chest=(-14, -20, 7), head=(8, 0, 12), hL=cs(.36, .60, -.16), hR=cs(.24, .66, -.20))
    # wishes of the dying muscles: nothing but a slight curl, then two kicks of current
    lie = dict(hip=(-.7, -.02, -.74), pel=(-14, -90, 0), chest=(-12, -82, 0), head=(-14, -66, 4), hL=cs(.20, .70, -.06), hR=cs(.14, .74, -.10), gL=.35, gR=.35)
    c.k(20, **lie); c.k(37, **lie); c.k(39.5, **{**lie, 'chest': (-14, -58, 4), 'head': (-10, -34, 0), 'hR': cs(.44, .40, .10), 'hL': cs(.36, .58, .06), 'gR': 1.0}); c.k(43, **lie)
    c.k(49, **lie); c.k(51, **{**lie, 'head': (-20, -52, 8), 'hL': cs(.40, .50, .10), 'gL': .9}); c.k(54, **lie); c.k(60, **{**lie, 'gL': .22, 'gR': .28})
    c.hold('L', 3, heel=-14); c.hold('L', 12, heel=-10)
    c.hold('R', 2, heel=10); c.step('R', 2.4, 8, x=-.56, y=-.25, lift=.07, peel=22, heel=4, ref=0, land='heel'); c.hold('R', 12, heel=10)
    for s in 'LR':
        c.k(13, **{'kf' + s: 0}); c.k(15, **{'kf' + s: 1}); q = (.40, .12, -.58, 10) if s == 'L' else (.24, .16, -.66, 20)
        c.legkey(s, 0, *q); c.legkey(s, 38, *q); c.legkey(s, 40, q[0] + .06, q[1], q[2] + .14, q[3]); c.legkey(s, 44, *q); c.legkey(s, 60, *q); c.hold(s, 60)
    c.ring(1, 'head', (2, -6, 4), 8, .16)
    s = S.solve(struck(c))
    sim = falls.simulate(s, 8, 60, {8: {'': .4, 'thigh': .06, 'shin': .02, 'foot': .10, 'upperarm': .10}, 13: {'': .14, 'thigh': .03, 'shin': .01, 'upperarm': .04}, 18: .04, 22: .03, 30: .012, 37.5: .012, 39: .13, 40.5: .02, 49.5: .008, 50.6: .09, 52: .010, 60: .004},
                         v0=(-.022, .0, -.006), spin=(0, -1.0, 0))
    s = falls.on_floor(c, falls.replace(c, s, 8, 60, sim, 3, 0), 12, 60); z = s['X'][:, S.RIG.i['spine_03'], 2]; d = np.diff(z)
    k = next((i for i in range(12, 59) if z[i] < .55 and d[i] > -.02), 24)
    c.events += [(8, 'step_R', .9), (k, 'body', 1.0), (k + 5, 'arms', .5), (39, 'spark', .7), (51, 'spark', .4), (54, 'power_down', 1.0)]
    return c, s


@clip
def ko_floor():
    """Knockout by the throw: thrown frame 24 with the same speed, then no strength at all."""
    c = Clip('ko_floor', 60, start=False, end=False, cells=12, note='after a throw; frame 0 is the slam; a rigid body from the first frame; holds the last frame', cx=-.2, cz=.6, body=True); cs = lambda a, b, cc: (a, b, cc, 1)
    c.k(0, **STANCE); c.place('L', 0); c.place('R', 0); c.k(0, loose=0, kfL=1, kfR=1); c.k(0, **SLAM)
    lie = dict(hip=(.05, .0, -.74), pel=(-10, -92, 0), chest=(-9, -84, 0), head=(-20, -66, 6), hL=cs(.18, .70, -.04), hR=cs(.12, .74, -.10), gL=.35, gR=.35)
    c.k(12, **lie); c.k(27, **lie); c.k(29.5, **{**lie, 'chest': (-14, -58, 4), 'head': (-10, -34, 0), 'hR': cs(.44, .40, .10), 'gR': 1.0}); c.k(33, **lie); c.k(44, **lie); c.k(46, **{**lie, 'head': (-24, -50, 8), 'hL': cs(.40, .50, .10), 'gL': .9}); c.k(49, **lie); c.k(60, **{**lie, 'gL': .22, 'gR': .28})
    for s in 'LR':
        c.legkey(s, 0, *SLAM_LEG[s]); q = (.36, .12, -.60, 14) if s == 'L' else (.24, .14, -.66, 20); c.legkey(s, 12, *q); c.legkey(s, 60, *q)
    s = S.solve(c); t = solved('thrown')[1]; s['G'][0], s['X'][0] = t['G'][24], t['X'][24]                     # the limbs are where the flight left them
    sim = falls.simulate(s, 0, 60, {0: .10, 6: .02, 27.5: .010, 29: .12, 30.5: .02, 44.5: .008, 45.6: .08, 47: .01, 60: .004}, v0=SLAM_V, spin=SLAM_W)
    c.events += [(0, 'body', 1.0), (5, 'arms', .5), (9, 'heel', .5), (29, 'spark', .7), (46, 'spark', .4), (49, 'power_down', 1.0)]
    return c, falls.on_floor(c, falls.replace(c, s, 0, 60, sim, 0, 0), 0, 60)


@clip
def ko_floor_over():
    """Knockout by the shoulder or the sacrifice throw: these bodies land with the head the
    other way, thrown_shoulder frame 24 with the same speed, then no strength at all."""
    c = Clip('ko_floor_over', 60, start=False, end=False, cells=12, note='after a shoulder or sacrifice throw; frame 0 is the slam; a rigid body from the first frame; holds the last frame', cx=.1, cz=.6, body=True)
    t = solved('thrown_shoulder')[1]; c.k(0, **STANCE); c.place('L', 0); c.place('R', 0); c.k(0, loose=0, kfL=1, kfR=1)
    p = dict(pel=(180, 270, 0), chest=(180, 273, 0), head=(180, 270, 0), hL=(.10, .58, .10, 1), hR=(.10, .62, .12, 1), gL=.4, gR=.4, hip=tuple(t['hips'][24] - [0, 0, S.RIG.hipz]))
    c.k(0, **p); lie = {**p, 'hip': (*p['hip'][:2], -.74), 'head': (180, 292, 5)}
    c.k(12, **lie); c.k(27, **lie); c.k(29.5, **{**lie, 'chest': (180, 304, 4), 'head': (180, 326, 0), 'hR': (.44, .40, .10, 1), 'gR': 1.0}); c.k(33, **lie); c.k(60, **{**lie, 'gL': .22, 'gR': .28})
    for s in 'LR':
        c.legkey(s, 0, .46, .10, -.52, 4); q = (.36, .12, -.60, 14) if s == 'L' else (.24, .14, -.66, 20); c.legkey(s, 12, *q); c.legkey(s, 60, *q)
    s = S.solve(c); s['G'][0], s['X'][0], s['Q'][0], s['hips'][0] = t['G'][24], t['X'][24], t['Q'][24], t['hips'][24]
    sim = falls.simulate(s, 0, 60, {0: .08, 6: .02, 27.5: .010, 29: .12, 30.5: .02, 60: .004}, v0=(-.03, 0, -.12), spin=(0, 1.0, 0))
    c.events += [(0, 'body', 1.0), (5, 'arms', .5), (9, 'heel', .5), (29, 'spark', .7), (49, 'power_down', 1.0)]
    return c, falls.on_floor(c, falls.replace(c, s, 0, 60, sim, 0, 0), 0, 60)


@clip
def ko_trip():
    """Knockout by the sweep: the fall of `tripped` with nobody left to get up."""
    c0, _ = solved('tripped'); r = S.ROOTS['tripped']; y = np.concatenate([r['y'], np.zeros(80)])[:61]
    c = Clip('ko_trip', 60, ry=y, start=False, end=False, cells=12, note='frame 0 is the impact, back on the floor at 15.5; a rigid body from frame 1; holds the last frame', cx=-.05, cz=.7, body=True)
    for k, v in c0.ch.items():
        c.ch[k] = [q for q in v if q[0] <= 20]
    c.foot = {q: [k for k in v if k[0] <= 2] for q, v in c0.foot.items()}; c.leg = {q: [k for k in v if k[0] <= 20.5] for q, v in c0.leg.items()}
    lie = dict(pel=(-14, -90, 0), chest=(-12, -84, 0), head=(-20, -66, 6), hL=(.18, .70, -.04, 1), hR=(.12, .74, -.10, 1), gL=.35, gR=.35)
    c.k(24, **lie); c.k(36, **lie); c.k(38.5, **{**lie, 'chest': (-14, -58, 4), 'head': (-10, -34, 0), 'hL': (.42, .40, .10, 1), 'gL': 1.0}); c.k(42, **lie); c.k(60, **{**lie, 'gL': .22, 'gR': .28})
    sim = falls.simulate(S.solve(c), 1, 60, {1: {'': .3, 'shin': .02, 'thigh': .05, 'foot': .05}, 6: {'': .14, 'shin': .04, 'thigh': .10}, 12: .05, 16: .02, 36: .010, 38: .12, 39.5: .02, 60: .004}, v0=TRIP[0], spin=TRIP[1], kicks=TRIP[2], stiff=3.0)
    s = falls.replace(c, S.solve(c), 1, 60, sim, 1, 0)
    c.events += [(16, 'body', 1.0), (21, 'heel', .5), (38, 'spark', .7), (49, 'power_down', 1.0)]
    return c, falls.on_floor(c, s, 14, 60)


@clip
def ko_air():
    """Knockout in the air: the first three frames of hit_launch, then the current is gone.
    The dead weight turns over backwards, limbs trailing, and falls flat on its back."""
    c0, _ = solved('hit_launch'); t = np.arange(85.0); y = np.maximum(0, .11725 * t - .00425 * t * t); y[28:] = 0
    c = Clip('ko_air', 84, ry=y, start=False, end=False, cells=12, note='frame 0 is the impact, back on the floor at 28; a rigid body from frame 3; holds the last frame', cx=-.05, cz=1.2, body=True)
    for k, v in c0.ch.items():
        c.ch[k] = [q for q in v if q[0] <= 5]
    c.foot = {q: [k for k in v if k[0] <= 1] for q, v in c0.foot.items()}; c.leg = {q: [k for k in v if k[0] <= 6.5] for q, v in c0.leg.items()}
    lie = dict(pel=(-24, -88, 0), chest=(-20, -86, 0), head=(-16, -70, 6), hL=(.26, .68, .10, 1), hR=(.18, .72, .06, 1), gL=.3, gR=.3)
    c.k(16, **lie); c.k(48, **lie); c.k(50.5, **{**lie, 'chest': (-14, -58, 4), 'head': (-10, -34, 0), 'hR': (.44, .40, .10, 1), 'gR': 1.0}); c.k(54, **lie); c.k(84, **{**lie, 'gL': .22, 'gR': .28})
    s = S.solve(c); vz = float(y[4] - y[3])
    sim = falls.simulate(s, 3, 84, {3: .12, 8: .06, 20: .03, 28: .03, 32: .015, 48: .010, 50: .12, 51.5: .02, 84: .004}, v0=(-.004, 0, vz), spin=(.3, -2.1, .2), stiff=3.0)
    s = falls.replace(c, s, 3, 84, sim, 2, 0)
    c.events += [(28, 'body', 1.0), (32, 'arms', .5), (34, 'heel', .5), (50, 'spark', .7), (62, 'power_down', 1.0)]
    return c, falls.on_floor(c, s, 26, 84)


# the pose, speed (m per tick) and turn (deg per tick) in which a thrown body meets the floor
SLAM = dict(hip=(.05, .0, -.700), pel=(-8, -88, 0), chest=(-9, -80, 0), head=(-8, -44, 0), lie=(-2, -2, -4), hL=(.30, .66, .14, 1), hR=(.22, .70, .08, 1), eL=(-.3, 1, .0), eR=(-.3, 1, .0), gL=.5, gR=.5, jaw=9)
SLAM_LEG = dict(L=(.50, .10, -.50, 2), R=(.44, .14, -.58, 8))
SLAM_V, SLAM_W = (-.035, 0, -.13), (0, -1.0, 0)


# ------------------------------------------------------------------- scenes
def _add(b, d):
    return tuple(x + y for x, y in zip(b, (*d, 0)[:len(b)]))


WIN_A = dict(hip=(.02, -.02, -.032), pel=(-53, -2, 3), chest=(-48, -6, 8), head=(-52, -6, 2), hR=(.152, .33, .614, 1), hL=(.092, .425, -.378, 1), uR=(2, 22), uL=(4, 0))
WIN_B = dict(hip=(.03, -.02, -.060), pel=(-50, 2, 2), chest=(-52, 2, 5), head=(-56, 2, 0), hL=(.36, .47, -.03, 1), hR=(.06, .37, -.43, 1), uL=(8, 6), uR=(-6, 2))


def _pump(c, f, b):
    """The raised fist is pulled down to the shoulder and driven up again."""
    c.k(f, **{k: b[k] for k in ('hip', 'pel', 'chest', 'hR', 'hL', 'uR')})
    c.k(f + 7, hip=_add(b['hip'], (-.01, .02, -.085)), pel=_add(b['pel'], (-5, 6, -3)), chest=_add(b['chest'], (-12, 16, -8)), hR=(.196, .39, .21, 1), hL=_add(b['hL'], (.10, .02, .08)), uR=(0, 6))
    c.k(f + 12, hip=_add(b['hip'], (.0, -.004, .012)), pel=_add(b['pel'], (2, -2, 1)), chest=_add(b['chest'], (4, -5, 3)), hR=(.152, .325, .63, 1), hL=_add(b['hL'], (-.02, 0, -.02)), uR=(3, 24), m='hit')
    c.k(f + 20, **{k: b[k] for k in ('hip', 'pel', 'chest', 'hR', 'hL', 'uR')})
    c.event(f + 12, 'fist_up', .6)


def _heave(c, f0, f1, b, skip=(), step=6, per=60, amp=1.0):
    """The frame vents: chest heaves, the weight rolls from boot to boot, the arms
    ride on it. Zero at f0 and at every multiple of the period."""
    for f in range(f0, f1 + 1, step):
        if any(a < f < e for a, e in skip):
            continue
        p = 2 * math.pi * (f - f0) / per; w = lambda ph, m=1: (math.sin(m * p - ph) + math.sin(ph)) * amp
        c.k(f, hip=_add(b['hip'], (.024 * w(0), .012 * w(.4), -.006 * w(.2, 2))), pel=_add(b['pel'], (1.5 * w(.3), .8 * w(0, 2), 2.0 * w(0))),
            chest=_add(b['chest'], (2.5 * w(.7), 4.2 * w(.5, 2), -2.6 * w(.5))), hL=_add(b['hL'], (.020 * w(1.0, 2), .012 * w(.9), .022 * w(1.2, 2))),
            hR=_add(b['hR'], (.018 * w(1.1, 2), .012 * w(1.1), .020 * w(1.4, 2))), uL=_add(b['uL'], (2 * w(1), 3 * w(.8, 2))), uR=_add(b['uR'], (2 * w(1.1), 2.5 * w(.9, 2))))


def _fistbump(c, f, z=-.12, x=.40, side=1.0):
    """Both gloves slam together in front of the chest at frame f."""
    c.k(f - 6, hL=(.22, .46, z + .06, 1), hR=(.22, .46, z + .06, 1), eL=(-.2, 1, -.1), eR=(-.2, 1, -.1), tL=70, tR=70, uL=(-10, 4), uR=(-10, 4))
    c.k(f, hL=(x, .145, z, 1), hR=(x, .145, z, 1), tL=70, tR=70, bL=(0, 0), uL=(12, 2), uR=(12, 2), m='hit')
    c.k(f + 3, hL=(x, .175, z + .005, 1), hR=(x, .175, z + .005, 1))
    c.event(f, 'gloves', 1.0)


@clip
def win_a():
    """Champion: slams the gloves together twice, then drives the right fist into the
    air and holds it, chest open to the camera."""
    c = Clip('win_a', 150, end=False, cells=12, note='holds the last frame', cz=1.12)
    c.k(12, hip=(-.02, -.01, -.150), pel=(-44, 8, 0), chest=(-42, 18, 0), head=(-14, 12, 0))
    c.k(24, hip=(-.01, -.01, -.075), pel=(-58, 3, 0), chest=(-66, 6, 0), head=(-46, 8, 0))
    c.step('R', 12, 21, x=-.24, y=-.10, yaw=-88, ref=0, lift=.05, heel=0, land='heel', peel=22)
    c.step('L', 26, 34, x=.26, y=-.06, yaw=-42, ref=0, lift=.05, heel=0, land='heel', peel=22)
    _fistbump(c, 40); c.k(40, chest=(-68, 14, 0), hip=(.0, -.02, -.100), pel=(-60, 5, 0), head=(-52, 14, 0)); c.k(46, chest=(-67, 4, 0), hip=(.0, -.02, -.070), pel=(-60, 2, 0), head=(-52, 4, 0))
    _fistbump(c, 56); c.k(56, chest=(-70, 16, 0), hip=(.0, -.02, -.110), pel=(-60, 6, 0), head=(-52, 15, 0))
    # uppercut to the sky
    c.k(68, hip=(-.02, -.03, -.200), pel=(-74, 12, -3), chest=(-92, 24, -8), head=(-60, 16, 0), hR=(.075, .43, -.441, 1), eR=(-1, .5, -.4), tR=10, hL=(.35, .29, -.053, 1), eL=(-.2, .8, -.8), tL=30, uR=(-4, -2), uL=(4, 0))
    c.k(78, hip=(.02, -.02, -.020), pel=(-52, -3, 3), chest=(-46, -8, 9), head=(-50, -10, 3), hR=(.152, .33, .63, 1), eR=(.2, 1, -.3), tR=-20, uR=(2, 22), hL=(.086, .43, -.378, 1), eL=(-1, .8, -.2), m='hit')
    c.k(84, **WIN_A)
    _pump(c, 92, WIN_A); _pump(c, 114, WIN_A)
    c.k(134, **WIN_A); c.k(142, chest=_add(WIN_A['chest'], (3, -5, -2)), hip=_add(WIN_A['hip'], (.012, 0, .004))); c.k(150, **WIN_A)
    for f, y, p_ in ((92, -52, -6), (97, -70, 2), (112, -74, 0), (118, -36, 2), (132, -30, -2), (142, -52, -8), (150, -52, -6)):
        c.k(f, head=(y, p_, 2))
    c.hold('R', 68, heel=0).hold('R', 77, heel=20).hold('R', 90, heel=8).hold('R', 150, heel=8); c.hold('L', 150)
    c.ring(40, 'chest', (0, 2, 0), 9, .25).ring(56, 'chest', (0, 2.4, 0), 9, .25).ring(78, 'chest', (0, -2.4, 1.5), 8, .2)
    c.events += [(78, 'fist_up', 1.0)]
    return c


@clip
def win_b():
    """Shadow boxing: one-two and an uppercut in the empty air, then he drops the guard,
    rolls the shoulders, plants one fist on the hip and points the other glove at the loser."""
    c = Clip('win_b', 150, end=False, cells=12, note='holds the last frame', cz=1.06)
    c.k(10, hip=(-.03, -.01, -.16), chest=(-24, 17, 0), pel=(-34, 8, 0), hL=(.34, .23, -.07))
    c.k(16, hip=(.06, -.01, -.150), pel=(-56, 8, 0), chest=(-72, 20, -3, 'hit')); c.k(23, hip=(-.05, -.02, -.165), pel=(-46, 8, 0), chest=(-46, 17, 0), hR=(.19, -.28, -.11))
    c.strike('L', [(0, (.6, .1, 1.40)), (16, (1.10, .02, 1.42)), (18, (1.10, .02, 1.42)), (24, (.7, .1, 1.40))], [(10, 0), (16, 1, 'hit'), (17.5, 1), (24, 0)]); c.k(16, tL=(80, 'hit')); c.k(24, tL=18)
    c.k(30, hip=(.10, -.01, -.150), pel=(0, 10, 2), chest=(32, 22, 4, 'hit')); c.k(39, hip=(-.03, -.02, -.300), pel=(-50, 14, 0), chest=(-68, 30, -6), hR=(.2, -.39, -.456), eR=(-1, .4, -.5), tR=40)
    c.k(30, tR=(80, 'hit')); c.k(42, hR=(.22, -.37, -.456))
    c.strike('R', [(0, (1.05, .0, 1.42)), (30, (1.08, 0, 1.42)), (33, (1.05, 0, 1.40)), (40, (.40, -.2, .95)), (45, (.62, -.05, 1.30)), (48, (.66, -.02, 1.74), 'hit'), (53, (.58, -.04, 1.86)), (60, (.45, -.1, 1.6))],
             [(24, 0), (30, 1, 'hit'), (31.5, 1), (37, 0), (43, 0), (47, 1), (54, 1), (62, 0)])
    c.k(48, hip=(.10, -.01, -.040), pel=(6, -2, 4), chest=(22, -6, 10), head=(-4, -8, 4), tR=-50, eR=(.1, .4, -1)); c.k(54, hip=(.11, -.01, -.030), pel=(10, -3, 4), chest=(30, -8, 10), head=(-4, -8, 4), tR=-50)
    c.k(68, hip=(.0, -.02, -.100), pel=(-44, 4, 0), chest=(-44, 8, 0), head=(-24, 8, 0), hR=(.28, -.33, -.19), eR=(-.3, .7, -1), tR=20, hL=(.32, .31, -.17), eL=(-.3, .7, -1))
    c.hold('L', 11, heel=0).hold('L', 31, yaw=-6).hold('L', 58, yaw=-10)
    c.hold('R', 12, heel=20).hold('R', 24, heel=24).hold('R', 30, heel=52, yaw=-10).hold('R', 37, heel=30, yaw=-44).hold('R', 43, heel=36).hold('R', 48, heel=62, yaw=-12).hold('R', 56, heel=54)
    c.step('R', 60, 68, x=-.26, y=-.12, yaw=-84, ref=0, lift=.05, heel=0, land='heel', peel=50)
    c.step('L', 70, 78, x=.26, y=-.05, yaw=-36, ref=0, lift=.05, heel=0, land='heel', peel=22)
    # drop the guard, roll the shoulders, stand
    c.k(82, hip=(.0, -.02, -.030), pel=(-56, 0, 0), chest=(-60, 2, 0), head=(-52, 6, 0), hL=(.13, .39, -.462, 1), hR=(.13, .39, -.462, 1), eL=(-.7, .8, -.5), eR=(-.7, .8, -.5), tL=20, tR=20, uL=(6, 0), uR=(6, 0))
    c.k(92, uL=(0, 16), uR=(0, 2), chest=(-58, 0, -4), head=(-50, 4, 6)); c.k(100, uL=(-12, 6), uR=(0, 16), chest=(-58, 1, 4), head=(-54, 6, -6)); c.k(109, uL=(4, 0), uR=(-12, 6), chest=(-60, 0, 0), head=(-54, 4, 0))
    c.k(112, chest=(-66, 6, 0), hip=(-.01, -.02, -.070), hL=(.20, .40, -.36, 1), hR=(.10, .40, -.44, 1))
    c.k(118, **{k: v for k, v in WIN_B.items()}); c.k(118, eL=(-.3, .8, -.9), eR=(-.9, 1, .2), tL=60, tR=30); c.k(127, chest=(-46, 6, 6), hip=(.040, -.02, -.075), head=(-4, 8, 0), hL=(.40, .46, -.06, 1))
    c.k(137, chest=(-54, 0, 5), hip=(.026, -.02, -.055), head=(-10, 6, 0), hL=(.35, .47, -.02, 1)); c.k(150, **WIN_B)
    c.hold('L', 150); c.hold('R', 150)
    c.events += [(16, 'whoosh', .6), (30, 'whoosh', .8), (47, 'whoosh', 1.0)]
    return c


# the signature pose of every other robot after a win: (accent on the way, final pose)
WIN_OWN = dict(
    ronin=(dict(hip=(.05, .0, -.200), pel=(-20, 8, 2), chest=(6, 16, 8), head=(-20, 6, 0), hR=(.42, .52, .02, 1), hL=(.10, .40, -.36, 1), eR=(-.2, 1, -.5), gR=.9),            # one last wide cut, then the blade is put away
           dict(hip=(-.02, -.02, -.060), pel=(-86, 2, 0), chest=(-100, 5, 0), head=(-66, 20, 0), hR=(.36, -.06, -.40, 1), hL=(.18, .30, -.44, 1), eR=(-.4, 1, -.3), eL=(-.8, 1, -.2), gL=.7, gR=1, uR=(10, -4))),
    halo=(dict(hip=(.0, -.02, -.210), pel=(-60, 8, 0), chest=(-62, 24, 0), head=(-50, 22, 0), hL=(.40, .06, -.34, 1), hR=(.40, .06, -.34, 1), gL=.2, gR=.2),                    # folds together, then opens like a wing
          dict(hip=(.01, -.02, .015), pel=(-60, -3, 0), chest=(-64, -10, 0), head=(-54, -6, 0), hL=(.10, .56, .04, 1), hR=(.10, .56, .04, 1), eL=(-.2, .4, -1), eR=(-.2, .4, -1), tL=-70, tR=-70, bL=(-14, 0), bR=(-14, 0), gL=.0, gR=.0, uL=(-8, 8), uR=(-8, 8))),
    titan=(dict(hip=(-.02, -.02, -.240), pel=(-60, 16, 0), chest=(-64, 36, 0), head=(-50, 20, 0), hL=(.40, .20, -.36, 1), hR=(.40, .20, -.36, 1)),                                # both bollards go up
           dict(hip=(.02, -.02, -.050), pel=(-58, -2, 0), chest=(-62, -9, 0), head=(-54, -4, 0), hL=(.14, .50, .26, 1), hR=(.14, .50, .26, 1), eL=(-.1, 1, -.35), eR=(-.1, 1, -.35), tL=-30, tR=-30, uL=(-4, 16), uR=(-4, 16))),
    viper=(dict(hip=(-.08, -.03, -.300), pel=(-70, 12, -4), chest=(-84, 26, -8), head=(-40, 0, -8), hL=(.50, .10, -.02, 1), hR=(.06, .46, .02, 1), gL=.3, gR=.3),                  # coils, then beckons
           dict(hip=(.05, -.02, -.225), pel=(-48, 14, 4), chest=(-46, 26, 8), head=(-46, -4, 12), hL=(.54, .26, .02, 1), hR=(.0, .50, -.10, 1), eL=(-.2, .6, -1), eR=(-.9, 1, .1), tL=-80, gL=.35, gR=.45, uR=(-10, 8))),
    echo=(dict(hip=(.0, -.02, -.220), pel=(-52, 8, 0), chest=(-54, 18, 0), head=(-48, 8, 0), hL=(.14, .40, -.40, 1), hR=(.20, .40, -.30, 1), gR=.3),                               # a spring in the knees and a wave
          dict(hip=(.03, -.04, -.030), pel=(-56, -2, 6), chest=(-60, -5, -7), head=(-54, -2, 10), hL=(.08, .37, -.43, 1), hR=(.12, .34, .44, 1), eL=(-.8, 1, .1), eR=(.1, 1, -.4), tR=-20, gR=.0, uR=(2, 18))),
    frost=(dict(hip=(.0, -.02, -.120), pel=(-60, 4, 0), chest=(-62, 10, 0), head=(-54, 8, 0), hL=(.36, .50, -.10, 1), hR=(.36, .50, -.10, 1)),                                     # closes the gate: arms folded
           dict(hip=(.0, -.02, -.035), pel=(-60, -1, 0), chest=(-64, -4, 0), head=(-56, 4, 0), hL=(.36, -.02, -.20, 1), hR=(.33, -.02, -.33, 1), eL=(-.1, 1, -.25), eR=(-.1, 1, -.45), tL=70, tR=70, uL=(10, 4), uR=(10, 2))),
    anubis=(dict(hip=(-.02, -.02, -.130), pel=(-60, 4, 0), chest=(-64, 12, 0), head=(-50, 14, 0), hL=(.36, .20, -.36, 1), hR=(.20, .40, -.36, 1), gL=.2),                          # weighs the heart: one palm out, held high
            dict(hip=(.02, -.02, -.020), pel=(-54, -2, 1), chest=(-54, -5, 2), head=(-44, 4, 0), hL=(.42, .38, .20, 1), hR=(-.02, .36, -.45, 1), eL=(-.2, .5, -1), eR=(-1, .8, .1), tL=-100, bL=(-34, 0), gL=.05, gR=.4, uL=(6, 12), uR=(-12, 0))),
    brass=(dict(hip=(.0, -.02, -.150), pel=(-60, 10, 0), chest=(-62, 26, 0), head=(-54, 22, 0), hL=(.26, .34, -.36, 1), hR=(.26, .34, -.36, 1)),                                  # fists on the hips, laughs from the boiler
           dict(hip=(.03, -.02, -.040), pel=(-58, -4, 0), chest=(-60, -14, 0), head=(-54, -14, 0), hL=(.06, .40, -.43, 1), hR=(.06, .40, -.43, 1), eL=(-.5, 1, .15), eR=(-.5, 1, .15), tL=30, tR=30, uL=(-8, 4), uR=(-8, 4))),
    onyx=(dict(hip=(-.02, -.02, -.300), pel=(-56, 22, 0), chest=(-58, 52, 0), head=(-46, 24, 0), hL=(.36, .10, -.40, 1), hR=(.36, .10, -.40, 1)),                                  # rears up out of the crouch and tears the air open
          dict(hip=(.02, -.02, -.150), pel=(-56, 8, 0), chest=(-60, 14, 0), head=(-54, -14, 0), hL=(.26, .62, .02, 1), hR=(.26, .62, .02, 1), eL=(-.4, 1, -.2), eR=(-.4, 1, -.2), tL=-40, tR=-40, gL=.3, gR=.3, uL=(-4, 14), uR=(-4, 14))))
WIN_BEAT = dict(halo=(.5, 75), titan=(1.5, 60), viper=(1.1, 50), echo=(1.2, 30), frost=(.6, 75), anubis=(.6, 75), brass=(1.6, 30), onyx=(1.5, 50), ronin=(.5, 75))


def _win_own():
    """The robot's own pose: gathers itself, one accent, one big move into the pose, a
    beat that swells it once more, then it breathes and looks from the loser to you."""
    acc, P = WIN_OWN[S.BODY]; amp, per = WIN_BEAT[S.BODY]; H = S.HEAVY
    c = Clip('win_a', 150, end=False, cells=12, note='holds the last frame', cz=1.12)
    c.k(12, hip=_add(STANCE['hip'], (-.02, 0, -.03)), head=(-14, 12, 0)); t = 34 + 6 * (H - 1); u = t + 13 + 5 * (H - 1)
    c.step('R', 14, 22, x=-.24, y=-.13 - .03 * H, yaw=-88, ref=0, lift=.05, heel=0, land='heel', peel=22); c.step('L', 23, 31, x=.26, y=.0, yaw=-36, ref=0, lift=.05, heel=0, land='heel', peel=22)
    full = {**{k: v for k, v in WIN_A.items() if k in ('uR', 'uL')}, **dict(gL=1, gR=1, tL=18, tR=18, bL=(0, 0), bR=(0, 0), eL=(-.5, .9, -.6), eR=(-.5, .9, -.6)), **P}
    c.k(t, **{**{k: full[k] for k in ('eL', 'eR', 'tL', 'tR')}, **acc}); c.k(t + 5, hip=_add(acc['hip'], (0, 0, -.012)), chest=_add(acc['chest'], (0, 3, 0)))
    over = dict(full); over['chest'] = _add(P['chest'], (3, -5 if P['chest'][1] < 10 else 6, 0)); over['hip'] = _add(P['hip'], (.01, 0, .014)); 
    lag = {k: v for k, v in over.items() if k[0] in 'hegtbu' and k not in ('hip', 'head')}
    c.k(u, 'hit', **{k: over[k] for k in ('hip', 'pel')}); c.k(u + 2, 'hit', chest=over['chest'], head=over['head']); c.k(u + 4, 'hit', **lag); c.k(u + 11, **full)
    sw = u + 26; c.k(sw - 8, hip=_add(P['hip'], (-.01, 0, -.035 * H)), chest=_add(P['chest'], (-3, 7, 0)), **{q: _add(full[q], (.03, -.05, -.05, 0)) for q in ('hL', 'hR')}); c.k(sw, 'hit', **{k: over[k] for k in ('hip', 'chest')}); c.k(sw + 2, 'hit', hL=_add(full['hL'], (0, .015, .02, 0)), hR=_add(full['hR'], (0, .015, .02, 0)))
    s0 = int(sw + 12); c.k(s0, **full); m = int(per); e = s0 + (150 - s0) // m * m
    if e > s0: _heave(c, s0, e, full, per=per, amp=amp * .8)
    y, p, ro = P['head']
    for f, *v in ((s0, y, p, ro), (s0 + 8, y + 36, p + 6, ro * .4), (s0 + 26, y + 38, p + 6, ro * .4), (s0 + 36, y, p, ro), (150, y, p, ro)):
        if f <= 150: c.k(f, head=tuple(v))
    c.k(150, **full); hl = {'halo': (34, 34), 'echo': (30, 4)}.get(S.BODY, (0, 0)); c.hold('L', u - 3); c.hold('R', u - 3)
    c.hold('L', u + 2, heel=hl[0]).hold('L', 150, heel=hl[0]); c.hold('R', u + 2, heel=hl[1]).hold('R', 150, heel=hl[1])
    c.events += [(u, 'pose', 1.0), (sw, 'pose', .7)]
    return c


if S.BODY in WIN_OWN:
    CLIPS['win_a'] = _win_own


def _winhold(name, b, tl):
    """Endless loop behind a win clip; frame 0 is that clip's last frame."""
    n = 120; c = Clip(name, n, loop=True, start=False, end=False, cells=12, note='loop after ' + name[:5], cz=1.12)
    src, _ = solved(name[:5])
    for ch in c.ch:
        v = [q for q in src.ch[ch]]
        c.ch[ch] = [(0, max(v, key=lambda q: q[0])[1], '')]
    for s in 'LR':
        c.foot[s] = [(0, max(src.foot[s], key=lambda q: q[0])[1], '')]
    if name[4] == 'a' and S.BODY in WIN_OWN:
        a_, per = WIN_BEAT[S.BODY]; full = {k: c.ch[k][0][1] for k in ('hip', 'pel', 'chest', 'head', 'hL', 'hR', 'uL', 'uR')}; _heave(c, 0, n, full, per={30: 30, 50: 60, 60: 60, 75: 60}[per], amp=a_ * .8); y, p, ro = full['head']
        for f, *v in ((0, y, p, ro), (30, y, p, ro), (40, y + 36, p + 6, ro * .4), (74, y + 38, p + 6, ro * .4), (86, y, p, ro)):
            c.k(f, head=tuple(v))
    elif name[4] == 'a':
        _heave(c, 0, n - 6, b, skip=((29, 61),)); _pump(c, 30, {**b, 'hip': b['hip']})
        for f, y, p_ in ((0, -52, -6), (22, -52, -6), (30, -78, 2), (58, -74, 0), (66, -26, 1), (98, -30, -2), (108, -52, -6)):
            c.k(f, head=(y, p_, 2))
    else:
        _heave(c, 0, n - 6, b, amp=1.15)
        for f, *v in ((0, -56, 2, 0), (14, -56, 2, 0), (22, -6, 8, 0), (52, -4, 9, 2), (62, -60, 0, 4), (92, -58, 1, 3), (112, -56, 2, 0)):
            c.k(f, head=tuple(v))
        for f, g in ((0, 1), (24, .5), (40, .5), (46, 1.03), (60, 1)):
            c.k(f, gR=g)
    return c


CLIPS['win_a_hold'] = lambda: _winhold('win_a_hold', WIN_A, 0)
CLIPS['win_b_hold'] = lambda: _winhold('win_b_hold', WIN_B, 0)


@clip
def intro():
    """Stands easy, rolls the neck, slams the gloves together, stamps into the stance."""
    c = Clip('intro', 70, start=False, cells=12, note='ends in idle frame 0', cz=1.05)
    c.k(0, **STANCE)
    c.k(0, hip=(-.02, -.02, -.020), pel=(-58, 0, 0), chest=(-62, 1, 0), head=(-46, 8, 0), hL=(.108, .41, -.473, 1), hR=(.108, .41, -.473, 1), eL=(-.7, .8, -.5), eR=(-.7, .8, -.5), tL=20, tR=20, gL=.7, gR=.7)
    c.k(8, head=(-34, 10, 14), chest=(-60, 0, 3), uL=(0, 8)); c.k(16, head=(-26, 4, -14), chest=(-60, 1, -3), uL=(4, 0), uR=(0, 8)); c.k(22, head=(-22, 8, 0), uR=(3, 0), gL=.7, gR=.7)
    c.k(26, hip=(-.02, -.02, -.030), pel=(-58, 0, 0), chest=(-60, -4, 0), gL=1, gR=1)
    _fistbump(c, 33, z=-.10); c.k(33, hip=(.0, -.02, -.090), pel=(-56, 5, 0), chest=(-56, 14, 0), head=(-20, 14, 0)); c.k(39, hip=(-.01, -.02, -.055), pel=(-56, 1, 0), chest=(-55, 3, 0), head=(-18, 6, 0))
    c.k(47, hip=(-.06, -.02, -.060), pel=(-50, -3, 3), chest=(-48, 2, 2), head=(-12, 8, 0), hL=(.36, .37, -.07), hR=(.26, -.37, -.13), eL=(-.1, .7, -.8), eR=(-.2, .7, -.8), tL=30, tR=30, uL=(4, 2), uR=(3, 2))
    c.k(54.5, hip=(.01, -.01, -.250), pel=(-39, 14, 0), chest=(-30, 30, 0), head=(-6, 8, 0), hL=(.39, .23, -.09), hR=(.24, -.27, -.15), eL=(-.05, .42, -1), eR=(-.15, .5, -1), tL=18, tR=18)
    c.k(62.5, hip=(-.024, -.01, -.128), pel=(-40, 7, 0), chest=(-34, 16, 0), head=(-7, 13, 0))
    for s in 'LR':
        c.foot[s] = []
    c.fk('R', 0, -.22, -.08, SOLE, -86, 0); c.hold('R', 26); c.step('R', 41, 48, lift=.04, land='ball', peel=20)
    c.fk('L', 0, .14, -.04, SOLE, -36, 0); c.hold('L', 40); c.fk('L', 46.5, .22, .06, SOLE + .20, -16, -4); c.fk('L', 51, .33, .10, SOLE, -10, -4, m='hit'); c.hold('L', 53, heel=0); c.hold('L', 70)
    c.foot['L'][-1] = (70, (FEET['L'][0], FEET['L'][1], SOLE, -10, 0, 0), ''); c.foot['L'] = [q for q in c.foot['L'] if q[0] not in (51, 53)] + [(51, (FEET['L'][0], FEET['L'][1], SOLE, -10, -4, 0), 'hit'), (53, (FEET['L'][0], FEET['L'][1], SOLE, -10, 0, 0), '')]
    c.ring(33, 'chest', (0, 2.2, 0), 9, .25).ring(51, 'chest', (0, 2.6, 0), 8, .22)
    c.events += [(51, 'stamp', 1.0)]
    return c


@clip
def select():
    """Turntable idle: he shifts from boot to boot, rolls one shoulder after the other,
    looks the camera over and tests a glove."""
    n = 180
    c = Clip('select', n, loop=True, start=False, end=False, cells=12, note='loop')
    b = dict(hip=(-.05, -.03, -.045), pel=(-26, 2, -3), chest=(-20, 4, 3), head=(-10, 6, 0), hL=(.174, .42, -.441, 1), hR=(.152, .43, -.42, 1), eL=(-.7, .9, -.5), eR=(-.7, .9, -.5))
    c.k(0, **{**STANCE, **b})
    for f in range(0, n, 6):
        p = 2 * math.pi * f / n; w = lambda ph, m=1: math.sin(m * p - ph) + math.sin(ph)
        g_ = math.exp(-((f - 112) / 17) ** 2)                                  # the glove test
        c.k(f, hip=_add(b['hip'], (.044 * w(.4), .030 * w(0), -.006 * w(.5, 3))), pel=_add(b['pel'], (4 * w(.3), .8 * w(0, 3), 3.4 * w(0))),
            chest=_add(b['chest'], (-6 * w(.6), 2.4 * w(.4, 3), -4.4 * w(.5))), hL=_add(b['hL'], (.024 * w(.8, 3), .014 * w(1), .016 * w(1.1, 3))),
            hR=tuple(np.array(_add(b['hR'], (.020 * w(1, 3), .012 * w(1.2), .014 * w(1.3, 3)))) * (1 - g_) + np.array((.36, .16, -.10, 1)) * g_)[:3] + (1,),
            uL=(3 + 5 * w(1.0, 2), 1 + 5 * w(.6, 2)), uR=(3 + 5 * w(2.4, 2), 1 + 5 * w(2.0, 2)), tR=18 + 60 * g_)
    for f, *v in [(0, -10, 6, 0), (30, -12, 6, 1), (42, 22, 5, 3), (72, 24, 5.5, 3), (88, -26, 14, -3), (128, -28, 16, -3), (142, -62, 2, 3), (164, -58, 2, 3), (174, -10, 6, 0)]:
        c.k(f, head=tuple(v))
    for f, g in ((0, .75), (90, .75), (100, .15), (109, .1), (116, 1.03), (124, 1.0), (140, .75)):
        c.k(f, gR=g)
    for f, g in ((0, .72), (40, .72), (50, .4), (62, .95), (76, .72)):
        c.k(f, gL=g)
    c.fk('L', 0, .20, .13, SOLE, -4, 0); c.fk('R', 0, -.20, -.13, SOLE, -46, 0)
    return c


# ------------------------------------------------------------------- injuries
def _hurt():
    """Idle under 35 % health: guard sinks, the trunk hangs and catches itself, one
    servo stutters. Same 144-frame clock as idle, so the difference is a clean layer."""
    n = 144; c = Clip('hurt_idle', n, loop=True, cells=6, note='idle with hurt_add on top')
    b = dict(hip=(-.045, -.015, -.185), pel=(-39, 13, 2), chest=(-31, 29, 4), head=(-9, 20, 3), hL=(.365, .24, -.175), hR=(.225, -.285, -.195))
    _breathe(c, n, amp=1.7, **b)
    for f, dz, dp in ((0, 0, 0), (34, -.012, 3), (40, -.045, 9), (46, -.012, 1), (52, -.018, 3), (100, 0, 0), (104, -.010, 4), (108, 0, -1)):
        for ch, d in (('hip', (0, 0, dz)), ('chest', (0, dp, 0)), ('head', (0, dp * 1.2, 0))):
            v = b[ch]; c.ch[ch] = [q for q in c.ch[ch] if abs(q[0] - f) > 2.5 or q[0] == 0 and f != 0] if f else [q for q in c.ch[ch] if q[0] != 0]
            c.ch[ch].append((f, tuple(x + y for x, y in zip(v, d)), ''))
    for s in 'LR':
        c.foot[s] = []; c.place(s, 0)
    return c


def _limp():
    """walk_f on a seized lead knee. Footfalls and clock are those of walk_f, so the feet stay
    locked; the leg swings low and wide without folding, the body vaults over it (up in the
    left stance), then drops onto the good leg, trunk and guard falling with it."""
    c = _walk('limp_walk', 1); n = 26
    up = lambda p: max(0, math.sin(p - .1)); dn = lambda p: max(0, -math.sin(p - .35)) ** 1.5
    for ch, fn in (('hip', lambda p: (-.015 - .02 * dn(p), .040 * math.sin(p - .3), .020 + .042 * up(p) - .062 * dn(p))), ('pel', lambda p: (6 * math.cos(p), 5 + 5 * dn(p), 8 * math.sin(p - .4))),
                   ('chest', lambda p: (5 * math.cos(p - .6), 9 + 13 * dn(p - .25), -11 * math.sin(p - .5))), ('head', lambda p: (0, 6 + 7 * dn(p - .5), -5 * math.sin(p - .7))),
                   ('hL', lambda p: (-.05, .0, -.085 - .06 * dn(p - .4))), ('hR', lambda p: (-.01, .0, -.075 - .05 * dn(p - .5)))):
        c.ch[ch] = [(f, tuple(a + b for a, b in zip(v, fn(2 * math.pi * f / n))), m) for f, v, m in c.ch[ch]]
    for i, (f, (x, y, z, yaw, pit, sp), m) in enumerate(c.foot['L']):
        if 13.5 < f < 25:                                       # the swing: toe drags, foot swings round
            k = {16.5: (.050, .022, 34), 20.5: (.075, .030, 6)}.get(f, (.02, .022, -12)); c.foot['L'][i] = (f, (x, y + k[0], SOLE + k[1], yaw - 10, k[2], sp), m)
    c.info['note'] = c.note = 'walk_f with limp_add on top'
    return c


def _additive(name, over, base):
    """Layer = inverse(base) * over, per bone. As a clip: rest * delta."""
    (co, so), (cb, sb) = over, base
    qi = sb['Q'] * np.array([1, -1, -1, -1])
    a, b = np.moveaxis(qi, -1, 0), np.moveaxis(so['Q'], -1, 0)
    q = np.stack([a[0] * b[0] - a[1] * b[1] - a[2] * b[2] - a[3] * b[3], a[0] * b[1] + a[1] * b[0] + a[2] * b[3] - a[3] * b[2],
                  a[0] * b[2] - a[1] * b[3] + a[2] * b[0] + a[3] * b[1], a[0] * b[3] + a[1] * b[2] - a[2] * b[1] + a[3] * b[0]], -1)
    q = np.where(q[..., :1] < 0, -q, q)
    r = S.RIG; hips = so['hips'] - sb['hips'] + r.h[r.i['hips']]
    G, X = S.fk(r, q, hips)
    c = Clip(name, co.n, loop=True, start=False, end=False, additive=True, base=cb.name, cells=6, note=f'additive layer for {cb.name}, same clock; shown on top of it')
    s = dict(so); s.update(Q=q, hips=hips, G=G, X=X, root=np.zeros((co.n + 1, 3)))
    return c, s


def common(name):
    """The clip a layer is measured against: the common one, also for Brass, whose own idle and walk are written anew (brass.OWN)."""
    if S.BODY != 'brass':
        return solved(name)
    import brass; own, kept, brass.OWN = brass.OWN, _cache.pop(name, None), {}
    try:
        return solved(name)
    finally:
        brass.OWN = own; _cache.pop(name, None)
        if kept:
            _cache[name] = kept


CLIPS['hurt_add'] = lambda: _additive('hurt_add', (lambda c: (c, S.solve(c)))(_hurt()), common('idle'))
CLIPS['limp_add'] = lambda: _additive('limp_add', (lambda c: (c, S.solve(c)))(_limp()), common('walk_f'))
PREVIEW = {'hurt_idle': _hurt, 'limp_walk': _limp}            # review only, not exported


def _oneleg(name, side, move=0):
    """Standing on `side`: weight over the one boot, the arms open for balance and
    keep correcting. move: +1 / -1 is the hop cycle, 26 frames, two hops."""
    n = 26 if move else 96
    v = {0: 0, 1: .054 * .83, -1: -.051 * .83}[move]
    c = Clip(name, n, (lambda f: v * f), loop=True, start=False, end=False, cells=6, note='loop; the other leg is gone' + (f', root {v:+.3f} m per frame' if move else ''))
    L = side == 'L'; o = 1 if L else -1; q = 'R' if L else 'L'
    yaw = -44 if L else -30
    b = dict(hip=(.0, .03 * o, -.13), pel=(yaw, 8, 3 * o), chest=(yaw + 8, 15, -5 * o), head=(-7, 10, -2 * o), hL=(.30, .22, .0), hR=(.14, -.30, -.06), eL=(-.2, .8, -.8), eR=(-.3, .9, -.8))
    c.k(0, **{**STANCE, **b})
    if not move:
        for f in range(0, n, 4):
            p = 2 * math.pi * f / n; w = math.sin(p) + .5 * math.sin(3 * p + .6); u = math.sin(2 * p + .4)
            c.k(f, hip=(.0 + .010 * u, (.03 + .012 * w) * o, -.13 - .010 * abs(u)), pel=(yaw, 8 + 1.5 * u, (3 + 2.2 * w) * o), chest=(yaw + 8 + 2 * u, 15 + 1.5 * w, (-5 - 3.4 * w) * o),
                hL=(.30, .22 + .02 * w, .0 + .035 * w), hR=(.14, -.30 + .02 * w, -.06 - .035 * w))
        c.fk(side, 0, .02, .045 * o, SOLE, -12 if L else -38, 0)
    else:
        for h in (0, 13):
            c.k(h, hip=(.0, .03 * o, -.150), chest=(yaw + 8, 17, -5 * o)); c.k(h + 3, hip=(-.01, .03 * o, -.245), chest=(yaw + 8, 25, -5 * o), hL=(.29, .20, -.05), hR=(.13, -.28, -.12))
            c.k(h + 6.5, hip=(.01, .03 * o, -.090), chest=(yaw + 8, 14, -5 * o)); c.k(h + 9.5, hip=(.01, .03 * o, -.060), chest=(yaw + 8, 13, -5 * o), hL=(.30, .26, .06), hR=(.14, -.34, .02))
            x0 = .02 + .15 * (1 if move > 0 else -1); y = .045 * o; w = -12 if L else -38
            for f, x, z, pit, m in ((0, x0, SOLE, 4, 'hit'), (6, x0 - v * 6, SOLE, 34, 'go'), (8.5, ease(x0 - v * 6, x0, .35), SOLE + .075, 40, ''), (11, ease(x0 - v * 6, x0, .8), SOLE + .06, 14, '')):
                g = h + f; c.foot[side].append((g, (x + v * g, y, z, w, pit, 0), m))
            c.events.append((h, 'step_' + side, .9))
        c.foot[side].sort(key=lambda k: k[0])
    c.k(0, **{'kf' + q: 1}); c.legkey(q, 0, .10, .04, -.40, 70); c.fk(q, 0, 0, -.1 * o, .4)
    c.foot[q] = [(0, (v * 0, -.1 * o, .4, 0, 40, 0), '')]
    return c


for _s in 'LR':
    CLIPS['one_leg_' + _s] = (lambda s=_s: _oneleg('one_leg_' + s, s))
    CLIPS[f'one_leg_{_s}_f'] = (lambda s=_s: _oneleg(f'one_leg_{s}_f', s, 1))
    CLIPS[f'one_leg_{_s}_b'] = (lambda s=_s: _oneleg(f'one_leg_{s}_b', s, -1))


def _nolegs(name, move=0, up=0.):
    """Pelvis on the floor, propped on the rear fist, lead guard up. Moving: plant both
    fists, lift and drag the frame forward."""
    n = 24 if move else 96; v = {0: 0, 1: .054 * .46, -1: -.051 * .46}[move]
    c = Clip(name, n, (lambda f: v * f), loop=True, start=False, end=False, cells=6, cz=.6, body=True, note='loop; both legs are gone' + (f', root {v:+.4f} m per frame' if move else ''))
    z = 0.975 - .781 - S.RIG.hipz                                # pelvis height above the floor is the same on every body
    b = dict(hip=(-.05, -.01, z), pel=(-30, 10, 0), chest=(-24, 26, 0), head=(-7, 2, 0), hL=(.30, .12, .06), hR=(.06, -.34, -.30), eR=(-.7, .8, -.2))
    c.k(0, **{**STANCE, **b})
    if not move:
        for f in range(0, n, 6):
            p = 2 * math.pi * f / n; w = math.sin(p); u = math.sin(2 * p)
            c.k(f, chest=(-24 + 2 * w, 26 + 1.4 * u, 1.2 * w), pel=(-30, 10 + .6 * u, 0), hL=(.30 + .01 * w, .12, .06 + .012 * u), head=(-7 + 1.5 * w, 2 - u, 0))
        c.strike('R', [(0, (.08, -.40, .082 + up))], [(0, 1)])
    else:
        s = 1 if move > 0 else -1
        for f, dx, dz, cp in ((0, -.02 * s, .0, 42), (4, -.02 * s, .010, 47), (8.5, .02 * s, .050, 43), (14, .02 * s, .050, 36), (18, .0, 0, 36)):
            c.k(f, hip=(-.05 + dx, -.01, z + dz), chest=(-24, cp, 0), pel=(-30, 10 + (cp - 26) * .3, 0))
        r0 = .44 if s > 0 else .14
        for sd, y in (('L', .36), ('R', -.36)):
            c.w[sd] = [(2, (r0 + v * 2, y, .137 + up), 'hit'), (15, (r0 + v * 2, y, .137 + up), 'go'), (20, (r0 + v * 20 - v * 7, y * 1.05, .20), '')]
            c.k(0, **{'k' + sd: 1}); c.k(0, **{'e' + sd: (-.7, .8, -.1)})
    for s_ in 'LR':
        c.k(0, **{'kf' + s_: 1}); c.legkey(s_, 0, .40, .06, -.30, 0); c.foot[s_] = [(0, (.3, 0, .3, 0, 0, 0), '')]
    return c


def _propped(name, move=0):
    """The gloves of this body stand on the floor: raise the wrists until no glove is in it."""
    import sys; sys.path[:0] = [S.HERE + '/tools']; import measure as M
    m = M.mesh(); keep = ~m['rod'] & ~m['leg']['L'] & ~m['leg']['R'] & np.array([g.startswith(('hand', 'index', 'middle', 'ring', 'pinky', 'thumb')) for g in m['group']]); up = 0.
    for _ in range(4):
        s = S.solve(_nolegs(name, move, up)); d = -float(M.heights(s['G'], s['X'], keep).min())
        if d < .001:
            break
        up += d + .001
    return _nolegs(name, move, up)


CLIPS['no_legs'] = lambda: _propped('no_legs')
CLIPS['no_legs_f'] = lambda: _propped('no_legs_f', 1)
CLIPS['no_legs_b'] = lambda: _propped('no_legs_b', -1)


import sigs                                            # noqa: E402  the other signatures and throw styles register themselves
import throws                                          # noqa: E402  throws of single robots
