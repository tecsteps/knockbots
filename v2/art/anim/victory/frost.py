"""Frost's ten victory moves: the matter is closed. He has never seen a joke and is one. See v2/docs/VICTORY.md.
The trunk turns in one piece like a cupboard, every gesture has a beginning, an end and a pause between. PEN holds what he writes on the slate of his left forearm (own.write puts the
fingertip on the glass), LID what the eyelid does on purpose; handwheel and ice ridge come from robots/frost/gears.py."""
import os
import layers
os.environ.setdefault('FROST_JSON', layers.ROBOTS + '/frost/export/frost.json')
own = layers.own('frost/own.py')                            # his stance first
import base as B                                            # noqa: E402
from base import *                                          # noqa: E402,F403

TABLE = dict(fileclosed=dict(mood='big', without='ab'), cordon=dict(mood='big', without='b'), freezeframe=dict(mood='big', without='ab', more=dict(p=5)), approved=dict(mood='medium', without='ab'), finalwarning=dict(mood='medium', without='b'),
             defrost=dict(mood='medium', without='ab', more=dict(c=6)), drop=dict(mood='medium'), clockout=dict(mood='small', without='ab', more=dict(t=5)), tipcheck=dict(mood='small'), coldbreath=dict(mood='small'))
CAMERA = dict(fileclosed=[(0, 0, 4.8, 1.24, 1.05, 0), (26, 0, 3.9, 1.30, 1.15, 0), (92, 0, 3.9, 1.30, 1.15, 0), (112, 0, 3.6, 1.36, 1.2, 0)], cordon=[(0, 0, 4.9, 1.20, 1.0, .1), (30, 0, 5.2, 1.10, .85, .25), (84, 0, 5.2, 1.10, .85, .25), (128, 0, 4.7, 1.24, 1.05, 0)],
              freezeframe=[(0, 0, 4.8, 1.26, 1.05, 0), (24, 0, 4.4, 1.30, 1.1, 0), (60, 0, 4.0, 1.38, 1.2, 0)], approved=[(0, 0, 4.7, 1.28, 1.05, 0), (30, 0, 4.0, 1.36, 1.15, 0)], finalwarning=[(0, 0, 4.7, 1.30, 1.05, .1), (28, 0, 4.1, 1.38, 1.15, .1)],
              defrost=[(0, 0, 4.7, 1.24, 1.05, 0), (30, 0, 4.1, 1.24, 1.1, 0)], drop=[(0, 0, 4.7, 1.32, 1.1, 0), (28, 0, 3.7, 1.52, 1.25, 0)], clockout=[(0, 0, 4.7, 1.26, 1.05, 0), (26, 0, 4.1, 1.30, 1.1, 0)], tipcheck=[(0, 0, 4.8, 1.26, 1.05, 0)],
              coldbreath=[(0, 0, 4.7, 1.30, 1.1, 0), (24, 0, 4.0, 1.38, 1.15, 0)])
# eyelid in degrees: 7 on duty, 0 wide open, 24 shut. The hold keeps the last value.
R0 = 7.
LID = dict(fileclosed=[(0, R0), (22, R0), (30, 12), (66, 12), (74, R0), (110, R0), (116, 0)], cordon=[(0, R0)], freezeframe=[(0, R0), (30, 2)], approved=[(0, R0), (60, R0), (62, 16), (68, R0)], finalwarning=[(0, R0), (76, R0), (80, 14)], defrost=[(0, R0), (30, 12), (76, 12), (82, R0)],
           drop=[(0, R0), (30, R0), (32, 0), (62, 0), (68, R0)], clockout=[(0, R0), (54, R0), (66, 17)], tipcheck=[(0, R0)], coldbreath=[(0, R0), (30, 12), (64, 12), (72, R0)])
PALM = ('hand_R', 0, .9705, .6305, .96, -.29, 0)
GRILLE = ('jaw', .162, 1.755, 0, .958, -.287, 0)
# never with `again`: that repeats to the end of time, through the hold too
AIR = dict(fileclosed=[('cold', 68, 76, 0, .8, *GRILLE)], cordon=[('cold', 28, 84, 0, 1.1, *PALM)], freezeframe=[('cold', 23, 27, 0, 1.4, 'spine_03', .34, 1.32, z, .7, -.1, z * 4) for z in (-.16, 0, .16)], defrost=[('cold', 71, 77, 0, 1, *PALM)],
           clockout=[('cold', 62, 78, 0, .7, 'spine_03', -.24, 1.13, 0, 0, -1, 0)], coldbreath=[('cold', 28, 50, 0, 1.3, *GRILLE)], tipcheck=[])
BONES = {}


def solved(name):
    """As in base; a move that writes (c.pen) gets its fingertip put on the slate."""
    if name not in B._done:
        c = B.hold_of(name[:-5], solved(name[:-5])[0]) if name.endswith('_hold') else MOVES[name]()
        if getattr(c, 'pen', None):
            c, s = own.write(c, c.pen)
        else:
            c, s = CL.off_floor(c, S.solve(c)); s = s if c.loop else CL.falls.arms_clear(c, s, 0, c.n)
        B._done[name] = c, s
    return B._done[name]


B.solved = solved


def extra(eye):
    return []


def post(glb):
    layers.frost(glb, LID)


cs, DESK, PEN, CROSS, SHOW = own.cs, own.DESK, own.PEN, own.CROSS, own.SHOW
FACE = dict(hip=(-.01, 0, -.045), pel=(-36, 0, 0), chest=(-52, -1, 0), head=(-54, 1, 0))               # the cabinet, door to the camera
SIDE = dict(hip=(-.01, 0, -.045), pel=(-20, 0, 0), chest=(-28, -1, 0))
AT = dict(hL=cs(.10, .390, -.480), eL=(-.8, .8, -.2), tL=(0,), bL=(0, 0), gL=(1,), uL=(0, 0)); AR = dict(hR=cs(.10, .390, -.480), eR=(-.8, .8, -.2), tR=(0,), bR=(0, 0), gR=(1,), uR=(0, 0))      # at attention
W = {k: own.STANCE[k] for k in ('hR', 'eR', 'tR', 'bR', 'uR', 'gR')}


def stand(c, f=4, face=FACE, R=(-.10, -.225, -56), L=(.15, .190, -24)):
    """Two flat steps, the second one closes the file: he stands square."""
    c.step('R', f, f + 9, x=R[0], y=R[1], yaw=R[2], ref=0, lift=.04, heel=0, land='flat', peel=10); c.step('L', f + 11, f + 20, x=L[0], y=L[1], yaw=L[2], ref=0, lift=.04, heel=0, land='flat', peel=10)
    c.k(f + 5, hip=(-.03, -.01, -.085)); c.k(f + 21, **{k: v for k, v in face.items() if k != 'head'})


def points(c, *keys):
    c.point = {'R': [(0, 0), *keys, (c.n, keys[-1][1])]}


@move('fileclosed', 138, hold=(.4, 120, []))
def fileclosed(c):
    """Writes the result on the frosted forearm, reads it, breathes on it, stamps it with the fist, holds it up for you to see."""
    c.step('R', 5, 14, x=-.06, y=-.228, yaw=-14, ref=0, lift=.04, heel=0, land='flat', peel=10); c.k(12, hip=(-.03, 0, -.080)); c.k(22, hip=(-.01, 0, -.050), pel=(-14, 1, 0), chest=(-14, 3, 0)); c.k(8, **{k: own.STANCE[k] for k in ('hL', 'eL', 'tL', 'bL', 'uL', 'eR', 'tR', 'bR', 'uR', 'gR')})
    c.k(20, **DESK); c.k(96, **DESK); c.k(24, **PEN); c.k(62, **PEN); points(c, (12, 0), (22, 1), (64, 1), (72, 0)); c.k(14, head=(-2, 6, 0)); c.k(22, head=(2, 26, 0)); c.k(56, head=(2, 27, 0)); c.k(66, head=(6, 23, 0)); c.k(70, head=(2, 31, 0)); c.k(78, head=(2, 28, 0)); c.k(90, head=(2, 27, 0)); c.k(100, head=(2, 24, 0)); c.k(114, head=(-34, 1, 0))
    ST = dict(eR=(-.1, 1, -.2), tR=(62,), bR=(0, 0)); c.k(80, **ST, hR=cs(.44, .17, .13), gR=1, uR=(6, 12)); c.k(86, **ST, hR=cs(.44, .17, .145), uR=(6, 13)); c.k(90, 'hit', **ST, hR=cs(.455, .140, .015), uR=(8, 0)); c.k(96, hR=cs(.455, .140, -.008), uR=(8, 0)); c.k(104, hR=cs(.40, .28, -.12), tR=(40,))
    c.k(86, chest=(-14, 0, 0)); c.k(90, 'hit', chest=(-14, 7, 0), hip=(-.01, 0, -.066)); c.k(97, chest=(-14, 4, 0), hip=(-.01, 0, -.052)); c.k(101, pel=(-14, 1, 0), chest=(-14, 4, 0))
    E = dict(SHOW, hip=(-.01, 0, -.045), pel=(-34, 0, 0), chest=(-56, 0, 0), hR=cs(.33, .385, -.37), eR=own.STANCE['eR'], tR=own.STANCE['tR'], bR=(0, 0), uR=(2, 0)); c.k(116, **E); c.k(138, **E, head=(-46, 1, 0)); c.ring(90, 'chest', (0, 1.6, 0), 7, .20)
    for f in (30, 40, 50): c.event(f, 'scratch', .5)
    c.event(68, 'breath', .7).event(90, 'thud', 1).event(114, 'knock', .6); L, _ = own.lines(29, (5, 3), dt=3.0); c.pen = [(26, -.050, .030, .025), *L[:-1], (58, .030, -.012, .040)]


@move('cordon', 140, hold=(.4, 120, []))
def cordon(c):
    """Draws a line of ice on the floor round the place where the loser lies, by a slow sweep of the palm from where he stands; checks the corners."""
    c.step('R', 4, 13, x=-.12, y=-.232, yaw=-26, ref=0, lift=.04, heel=0, land='flat', peel=10); c.k(10, hip=(-.03, 0, -.085)); P = dict(eR=(-.4, 1, -.3), tR=(-10,), bR=(30, 0), gR=(.02,), uR=(6, 0)); c.k(24, **AT); c.k(28, **P, hR=cs(.44, .02, -.16)); c.k(30, hip=(.01, 0, -.10), pel=(6, 6, 0), chest=(20, 14, 0), head=(18, 22, 0))
    c.event(28, 'hiss', .7); c.k(82, **P, hR=cs(.46, .36, -.20)); c.k(82, hip=(-.01, -.02, -.10), pel=(-26, 5, 0), chest=(-40, 13, 0), head=(-34, 21, 0)); c.event(56, 'crackle', .6).event(82, 'stop', .6); c.k(96, **AR); c.k(98, hip=(-.01, 0, -.045), pel=(-16, 0, 0), chest=(-20, -1, 0))
    for f, y, p in ((92, 16, 18), (100, 6, 12), (108, -12, 12), (116, -30, 18)): c.k(f, head=(y, p, 0)); c.k(f + 5, head=(y, p, 0)); c.event(f + 1, 'tick', .4)
    c.k(130, head=(-46, 1, 0)); c.event(130, 'knock', .5); c.k(118, pel=(-16, 0, 0), chest=(-20, -1, 0)); E = dict(hip=(-.01, 0, -.045), pel=(-26, 0, 0), chest=(-38, -1, 0), head=(-46, 1, 0)); c.k(134, pel=E['pel'], chest=E['chest']); c.k(140, **E, **AT, **AR)


@move('freezeframe', 120, hold=(.4, 120, []))
def freezeframe(c):
    """Both palms together, a cold ring runs out, everything loose stops in the air. He counts it with one finger, then lets it drop."""
    stand(c, 1); c.k(14, hL=cs(.42, .24, -.10), hR=cs(.42, .24, -.10), eL=(-.2, 1, -.6), eR=(-.2, 1, -.6), tL=(80,), tR=(80,), bL=(20, 0), bR=(20, 0), gL=(.05,), gR=(.05,), uL=(6, 2), uR=(6, 2), head=(-30, 3, 0)); H = dict(tL=(90,), tR=(90,), bL=(40, 0), bR=(40, 0), gL=(.02,), gR=(.02,))
    c.k(23, 'hit', hL=cs(.44, .035, -.10), hR=cs(.44, .035, -.10), **H); c.event(23, 'clap', 1).event(26, 'silence', 1); c.ring(23, 'chest', (0, 1.4, 0), 8, .2); c.k(34, hL=cs(.44, .035, -.10), hR=cs(.44, .035, -.10), **H); c.k(36, head=(-54, 0, 0)); c.k(46, **AT)
    F = dict(eR=(0, .8, -1), tR=(40,), bR=(16, 0), gR=(1,), uR=(10, 8)); points(c, (38, 0), (46, 1), (94, 1), (104, 0))
    for i, (o, z) in enumerate(((.14, .00), (.24, -.04), (.34, .02), (.44, -.03))):
        f = 50 + 9 * i; c.k(f, **F, hR=cs(.52, o, z)); c.k(f + 4, **{**F, 'bR': (28, 0)}, hR=cs(.53, o, z)); c.k(f + 3, head=(-46 - 8 * i, 0, 0)); c.event(f + 4, 'ting', .4)
    c.k(86, **F, hR=cs(.52, .44, -.03)); c.k(90, head=(-54, 1, 0)); c.k(94, **{**F, 'bR': (44, 0)}, hR=cs(.52, .44, -.08)); c.event(95, 'crackle', .7); c.k(98, head=(-54, 14, 0)); c.k(108, **AR); c.k(110, head=(-54, 1, 0)); c.k(120, **FACE, **AT, **AR)


@move('approved', 96, hold=(.4, 120, []))
def approved(c):
    """Arms crossed, one short nod. Notices that a nod needs a counter-nod, waits for it, gives it himself."""
    stand(c, 1, SIDE, (-.09, -.226, -34), (.16, .200, -12)); c.k(10, **{k: own.STANCE[k] for k in ('hL', 'hR', 'eL', 'eR', 'tL', 'tR', 'uL', 'uR')}, gL=1, gR=1); c.k(20, hL=cs(.50, .10, -.330), hR=cs(.52, .26, -.08)); c.k(29, **CROSS, gL=.8, gR=.8); c.event(29, 'clack', .5); c.k(26, head=(-20, 0, 0)); c.k(34, head=(-20, 0, 0)); c.k(38, head=(-20, 16, 0)); c.k(43, head=(-20, 0, 0)); c.event(38, 'knock', .8)
    c.k(50, head=(-20, 0, 0)); c.k(58, head=(4, 1, 0)); c.k(70, head=(4, 1, 0)); c.k(76, head=(-52, 0, 0)); c.k(80, head=(-52, 0, 0)); c.k(84, head=(-52, 16, 0)); c.k(89, head=(-52, 0, 0)); c.event(84, 'knock', .8); c.k(96, **SIDE, **CROSS, gL=.8, gR=.8, head=(-52, 0, 0))


@move('finalwarning', 102, hold=(.4, 120, []))
def finalwarning(c):
    """Holds up the flat hand, then one finger, once, twice; sees that nobody listens any more and puts the third back."""
    c.step('R', 3, 12, x=-.09, y=-.228, yaw=-24, ref=0, lift=.04, heel=0, land='flat', peel=10); c.k(8, hip=(-.03, 0, -.080)); G_ = dict(hip=(-.01, 0, -.050), pel=(-14, 1, 0), chest=(-16, 0, 0)); c.k(18, **G_); c.k(16, **AT, head=(-3, 0, 0)); U = dict(eR=(.0, .8, -1), uR=(12, 12)); c.k(12, hR=cs(.24, .42, -.06), eR=(-.4, 1, -.6))
    c.k(20, 'hit', **U, hR=cs(.500, .400, .060), tR=(82,), bR=(70, 0), gR=.02); c.event(20, 'stop', .7); c.ring(20, 'chest', (0, 1.2, 0), 7, .2); c.k(32, **U, hR=cs(.500, .400, .060), tR=(82,), bR=(70, 0), gR=.02); O = dict(U, tR=(40,), gR=1.0); points(c, (33, 0), (36, 1), (80, 1), (86, 0)); c.k(41, **O, hR=cs(.38, .42, .150), bR=(4, 0))
    c.k(46, **O, hR=cs(.40, .42, .135), bR=(20, 0)); c.k(50, **O, hR=cs(.38, .42, .150), bR=(4, 0)); c.event(46, 'knock', .7); c.k(58, **O, hR=cs(.38, .42, .150), bR=(4, 0)); c.k(62, **O, hR=cs(.40, .42, .135), bR=(20, 0)); c.k(66, **O, hR=cs(.38, .42, .150), bR=(4, 0)); c.event(62, 'knock', .7).event(70, 'silence', .6)
    c.k(66, head=(-3, 0, 0)); c.k(72, head=(-3, 22, 0)); c.k(80, head=(-3, 22, 0)); c.k(80, **O, hR=cs(.38, .42, .148), bR=(4, 0)); c.k(92, **AR); c.event(92, 'servo', .4); c.k(92, head=(-40, 1, 0)); c.k(102, **G_, **AT, **AR, head=(-40, 1, 0))


@move('defrost', 120, hold=(.4, 120, []))
def defrost(c):
    """The arm has frozen to the hip. He looks at it, waits the prescribed three seconds, knocks on it once, it comes off. Noted."""
    stand(c, 1, SIDE, (-.09, -.226, -34), (.16, .200, -12)); c.k(14, **AR, **AT); c.k(22, head=(-40, 0, 0)); c.k(24, **AR)
    for f in (27, 31): c.k(f, chest=(-28, -1, 4), hR=cs(.10, .390, -.470)); c.k(f + 2, chest=(-28, -1, 0), hR=cs(.10, .390, -.480)); c.event(f, 'creak', .6)
    c.k(40, head=(-78, 27, 0)); c.k(74, head=(-78, 27, 0)); [c.event(f, 'tick', .35) for f in (44, 52, 60)]; c.k(58, **AT); c.k(66, hL=cs(.33, -.10, -.200), eL=(.2, .8, -.7), tL=(30,), gL=(1,), uL=(8, 0)); c.k(71, 'hit', hL=cs(.26, -.235, -.330), eL=(.2, .8, -.6), tL=(30,), gL=(1,), uL=(8, -4)); c.event(71, 'knock', 1).event(74, 'crackle', .8)
    c.k(66, chest=(-32, 1, 0)); c.k(71, 'hit', chest=(-38, 6, 0)); c.k(80, chest=(-30, -1, 0)); c.k(70, **AR); c.k(77, 'hit', hR=cs(.30, .46, -.28), eR=(-.4, 1, -.4), tR=(20,), gR=(.3,), uR=(4, 8)); c.k(76, hL=cs(.30, -.18, -.300)); c.k(88, **AT); c.k(86, hR=cs(.28, .45, -.30), gR=(1,)); c.k(100, **AR); c.k(92, head=(-60, 10, 0)); c.k(104, head=(-52, 0, 0)); c.k(108, head=(-52, 12, 0)); c.k(112, head=(-52, 0, 0)); c.event(108, 'knock', .4)
    c.k(120, **SIDE, **AT, **AR, head=(-52, 0, 0))


@move('drop', 108, hold=(.3, 120, []))
def drop(c):
    """Stands at attention. One drop runs down the visor. He looks up at the ceiling to blame it, then one short nod throws it off."""
    stand(c, 1); c.k(20, **AT, **AR); c.k(24, head=(-54, 0, 0)); c.k(32, head=(-54, 0, 0)); c.event(30, 'ting', .5); c.k(38, head=(-54, 9, 0)); c.k(46, head=(-54, 9, 0)); c.k(54, head=(-50, -24, 3)); c.k(66, head=(-50, -24, 3)); c.event(54, 'servo', .4); c.k(74, head=(-54, 2, 0))
    c.k(80, head=(-54, -5, 0), chest=(-52, -3, 0)); c.k(84, head=(-54, 25, 0), chest=(-52, 5, 0)); c.event(84, 'knock', .6); c.k(90, head=(-54, 25, 0), chest=(-52, 4, 0)); c.k(98, head=(-54, 1, 0), chest=(-52, 0, 0)); c.k(108, **FACE, **AT, **AR)      # one short nod throws it off: he needs no hand for that, nor a face: open to him with any damage, the whole chest nods


@move('clockout', 90, hold=(.2, 120, []))
def clockout(c):
    """Enters the time on his forearm, switches off his own compressor, the shoulders sink half a hand. Overtime."""
    c.step('R', 3, 12, x=-.08, y=-.228, yaw=-20, ref=0, lift=.04, heel=0, land='flat', peel=10); c.k(8, hip=(-.03, 0, -.080)); c.k(16, hip=(-.01, 0, -.050), pel=(-14, 1, 0), chest=(-16, 3, 0)); c.k(17, **DESK); c.k(46, **DESK); c.k(20, **PEN); c.k(44, **PEN); points(c, (10, 0), (18, 1), (46, 1), (54, 0)); c.k(20, head=(0, 26, 0)); c.k(44, head=(0, 27, 0))
    c.k(48, pel=(-14, 1, 0), chest=(-16, 3, 0)); c.k(58, **AT, **AR); c.k(56, head=(-30, 0, 0)); c.event(28, 'scratch', .5).event(40, 'scratch', .4).event(60, 'knock', .5).event(64, 'servos_down', .8); c.k(60, hip=(-.01, 0, -.050), pel=(-20, 1, 0), chest=(-26, 1, 0)); E = dict(hip=(-.02, 0, -.085), pel=(-20, 4, 0), chest=(-26, 12, 0), head=(-34, 17, 0)); D = dict(uL=(-4, -8), uR=(-4, -8))
    c.k(78, **E, **D); c.k(90, **E, **{**AT, 'uL': D['uL']}, **{**AR, 'uR': D['uR']}); L, _ = own.lines(24, (4, 2), dt=3.0); c.pen = [(21, -.050, .030, .025), *L[:-1], (44, .030, -.012, .040)]


@move('tipcheck', 78, hold=(.4, 120, []))
def tipcheck(c):
    """Turns the whole upper body to the loser like a cupboard. Turns it back. Nods."""
    stand(c, 1, FACE, (-.09, -.226, -48), (.16, .195, -18)); c.k(20, **AT, **AR); c.k(18, head=(-54, 1, 0)); c.k(26, pel=(-36, 0, 0), chest=(-52, -1, 0), head=(-54, 1, 0)); c.k(38, pel=(-20, 1, 0), chest=(4, 3, 0), head=(4, 7, 0)); c.event(28, 'creak', .6); c.k(48, pel=(-20, 1, 0), chest=(4, 3, 0), head=(4, 7, 0)); c.k(60, pel=FACE['pel'], chest=FACE['chest'], head=FACE['head']); c.event(50, 'creak', .6)
    c.k(64, head=(-54, 1, 0)); c.k(68, head=(-54, 15, 0)); c.k(73, head=(-54, 1, 0)); c.event(68, 'knock', .8); c.k(78, **FACE, **AT, **AR)


@move('coldbreath', 84, hold=(.3, 120, []))
def coldbreath(c):
    """Breathes out once, exactly level. The cloud stands in front of him and falls to the floor. He watches it to the end."""
    stand(c, 1); c.k(20, **AT, **AR); c.k(18, head=(-54, -1, 0)); c.k(24, chest=(-52, -7, 0)); c.event(18, 'inhale', .4).event(28, 'breath', 1); c.k(34, chest=(-52, 3, 0)); c.k(46, chest=(-52, 0, 0), head=(-54, -1, 0)); c.k(64, head=(-54, 27, 0)); c.k(70, head=(-54, 27, 0)); c.event(66, 'crackle', .4); c.k(78, head=FACE['head']); c.k(84, **FACE, **AT, **AR)


# The end pose goes on (base.BEATS): he looks at the one who lost, and something small happens a second time.
B.BEATS.update(
    fileclosed=dict(head=[(40, None), (50, (6, 16, 0)), (84, (6, 16, 0)), (94, None), (170, (0, 0, 0)), (175, (0, 14, 0)), (181, None)], ev=[(96, 'breath', .4), (175, 'knock', .5)], air=[('cold', 96, 104, .8, *GRILLE)]),
    cordon=dict(head=[(30, None), (40, (48, 14, 0)), (70, (48, 14, 0)), (80, None), (130, (0, 0, 0)), (140, (-24, 2, 0)), (164, (-24, 2, 0)), (174, None)], ev=[(41, 'tick', .4), (141, 'tick', .4), (100, 'breath', .4)], air=[('cold', 100, 108, .8, *GRILLE)]),
    freezeframe=dict(head=[(30, None), (40, (46, 10, 0)), (66, (46, 10, 0)), (76, None)], hR=[(90, None), (104, (.42, -.05, .45)), (140, (.42, -.05, .45)), (156, None)], eR=[(90, None), (104, (0, .8, -1)), (140, (0, .8, -1)), (156, None)], tR=[(90, None), (104, 40), (140, 40), (156, None)],
        bR=[(90, None), (104, (4, 0)), (116, (4, 0)), (120, (28, 0)), (126, (4, 0)), (140, (4, 0)), (156, None)], pointR=[(0, 0), (92, 0), (102, 1), (140, 1), (150, 0), (240, 0)], ev=[(120, 'ting', .5)]),
    approved=dict(head=[(24, None), (34, (46, 12, 0)), (64, (46, 12, 0)), (74, None), (110, (0, 0, 0)), (114, (0, 15, 0)), (120, (0, 0, 0)), (170, (0, 0, 0)), (180, (24, 0, 0)), (200, (24, 0, 0)), (210, None)], ev=[(114, 'knock', .6), (196, 'breath', .4)], air=[('cold', 196, 204, .7, *GRILLE)]),
    finalwarning=dict(head=[(30, None), (40, (38, 14, 0)), (60, (38, 14, 0)), (70, None)], hR=[(80, None), (96, (.30, 0, .52)), (124, (.30, 0, .52)), (142, None)], eR=[(80, None), (96, (0, .8, -1)), (124, (0, .8, -1)), (142, None)], tR=[(80, None), (96, 40), (124, 40), (142, None)], pointR=[(0, 0), (84, 0), (94, 1), (108, 1), (120, 0), (240, 0)], ev=[(96, 'servo', .4), (126, 'servo', .3)]),
    defrost=dict(head=[(50, None), (60, (-26, 25, 0)), (150, (-26, 25, 0)), (160, None), (190, (0, 0, 0)), (195, (0, 12, 0)), (201, None)], chest=[(84, None), (87, (0, 0, 4)), (90, (0, 0, 0)), (100, (0, 0, 0)), (103, (0, 0, 4)), (106, None)], ev=[(87, 'creak', .6), (103, 'creak', .6), (195, 'knock', .4)]),
    drop=dict(head=[(60, None), (66, (0, 9, 0)), (84, (0, 9, 0)), (94, (4, -24, 3)), (124, (4, -24, 3)), (136, None)], ev=[(58, 'ting', .5), (92, 'servo', .3), (150, 'breath', .5)], air=[('cold', 150, 160, .9, *GRILLE)]),
    clockout=dict(head=[(80, None), (92, (-16, -16, 0)), (122, (-16, -16, 0)), (146, None)], chest=[(80, None), (94, (0, -5, 0)), (122, (0, -5, 0)), (150, None)], ev=[(90, 'servo', .3), (146, 'servos_down', .4)]),
    tipcheck=dict(chest=[(70, None), (84, (52, 3, 0)), (106, (52, 3, 0)), (120, None)], head=[(70, None), (84, (54, 8, 0)), (106, (54, 8, 0)), (120, None)], ev=[(74, 'creak', .5), (110, 'creak', .5)]),
    coldbreath=dict(chest=[(70, None), (84, (0, -6, 0)), (96, (0, 3, 0)), (112, None)], head=[(96, None), (110, (0, 22, 0)), (150, (0, 22, 0)), (162, None)], ev=[(78, 'inhale', .3), (88, 'breath', .7)], air=[('cold', 88, 106, 1.2, *GRILLE)]))
LID.update({m + '_hold': [(0, k[-1][1]), (52, k[-1][1]), (55, 24), (59, k[-1][1]), (186, k[-1][1]), (189, 24), (193, k[-1][1])] for m, k in list(LID.items())})
B.living(AIR)
