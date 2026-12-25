"""Review sheets, made only from the exported files (tools/lib.py) and from engine scenes.
   python3 tools/review.py cells CELLDIR [sheet ...]      renders the cells (tools/look.py), an existing cell is kept
   python3 tools/review.py reel CELLDIR FILM.mp4          a few engine scenes as the game shows them, 30 ticks a second, 60 frames
   python3 tools/review.py numbers OUTDIR ENGINELOG       the measured report as a page
   python3 tools/review.py sheets CELLDIR OUTDIR [sheet ...]"""
import glob
import json
import math
import os
import subprocess
import sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import bodies
import clips
import lib as LB
import look
import measure
import preview as PV
import scenes as SC
import sigs
import solver as S

SCENES = os.environ.get('KB_SCENES', S.WORK + '/eng/scenes.bin')
font = lambda n, b=True: ImageFont.truetype(f"/System/Library/Fonts/Supplemental/Arial{' Bold' if b else ''}.ttf", n)
SOLO, WIN, DUO, THROW = (8, 240, 316), (8, 240, 400), (4, 480, 336), (4, 480, 430)      # columns, cell width, cell height
ROBOTS = ['ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx']
# sheet: (title, layout, rows). A row is a clip name, or (clip, number of frames), or (clip, [frames])
SHEETS = {
    '01_idle_walk': ('Stance and walk', SOLO, [('idle', [0, 9, 21, 33, 46, 58, 71, 83]), ('walk_f', 8), ('walk_b', 8)]),
    '02_duck_block': ('Duck and block', SOLO, [('duck_in', [0, 2, 4, 6]), ('duck', [0, 21, 44, 67]), ('block', [0, 21, 44, 67]), ('block_low', [0, 21, 44, 67])]),
    '03_block_hits': ('Blocked hits and guard break', SOLO, [('block_hit', 8), ('block_low_hit', 8), ('block_perfect', 8), ('guard_break', 8)]),
    '04_jabs': ('High jab: left opens, right follows', DUO, [('jab_L', [0, 2, 3, 5, 8, 12, 16, 21]), ('jab_R', [0, 2, 3, 5, 8, 12, 16, 21])]),
    '05_jab_hooks': ('High jab, second in a string: hooks', DUO, [('jab_hook_L', [0, 2, 3, 5, 8, 12, 16, 21]), ('jab_hook_R', [0, 2, 3, 5, 8, 12, 16, 21])]),
    '06_jab_overhands': ('High jab, third in a string: overhands', DUO, [('jab_over_L', [0, 2, 3, 5, 8, 12, 16, 21]), ('jab_over_R', [0, 2, 3, 5, 8, 12, 16, 21])]),
    '07_low_jabs': ('Low jab', DUO, [('low_L', [0, 2, 3, 5, 8, 12, 17, 22]), ('low_R', [0, 2, 3, 5, 8, 12, 17, 22])]),
    '08_boots': ('Kick: rear boot and lead boot', DUO, [('boot_R', 8), ('boot_L', 8)]),
    '09_roundhouse': ('Roundhouse', DUO, [('roundhouse', 12)]),
    '10_sweep': ('Sweep', DUO, [('sweep', 12)]),
    '11_uppercuts': ('Uppercut', DUO, [('upper', 8), ('upper_L', 8)]),
    '12_headbutt': ('Headbutt', DUO, [('headbutt', 12)]),
    '13_backfists': ('Backfist', DUO, [('backfist_R', 8), ('backfist_L', 8)]),
    '14_dive_airjab_R': ('Dive kick and air jab, right', DUO, [('dive_R', 8), ('airjab_R', 8)]),
    '15_dive_airjab_L': ('Dive kick and air jab, left', DUO, [('dive_L', 8), ('airjab_L', 8)]),
    '16_circuit_breaker': ('VOLT: Circuit Breaker', DUO, [('sig_circuit_breaker', 12)]),
    '17_sig_ronin_halo': ('Signatures on their own skeletons: RONIN and HALO', DUO, [('sig_crimson_arc', 8), ('sig_ascension', 8)]),
    '18_sig_titan_viper': ('Signatures on their own skeletons: TITAN and VIPER', DUO, [('sig_aftershock', 8), ('sig_sidewinder', 8)]),
    '19_sig_echo_frost': ('Signatures on their own skeletons: ECHO and FROST', DUO, [('sig_rebound', 8), ('sig_cold_snap', 8)]),
    '20_sig_anubis_brass': ('Signatures on their own skeletons: ANUBIS and BRASS', DUO, [('sig_gravity_well', 8), ('sig_boiler_punch', 8)]),
    '21_sig_onyx': ('Signature on its own skeleton: ONYX', DUO, [('sig_rift_claw', 12)]),
    '22_throw_whiff': ('Throw attempt without a grip', DUO, [('throw', 12)]),
    '23_throw_press': ('Throw and thrown, matched pair: press throw (volt, titan, brass)', THROW, [('throw_lift', [0, 4, 8, 11, 12, 15, 18, 21, 24, 29, 36, 44])]),
    '24_throw_shoulder': ('Throw and thrown, matched pair: shoulder throw (ronin, viper, frost, onyx)', THROW, [('throw_lift_shoulder', [0, 3, 6, 9, 11, 12, 15, 19, 24, 29, 36, 44])]),
    '25_throw_vault': ('Throw and thrown, matched pair: sacrifice throw (halo, echo, anubis)', THROW, [('throw_lift_vault', [0, 3, 6, 9, 11, 12, 15, 19, 24, 29, 36, 44])]),
    '26_hits_own': ('Hit reactions by weapon: headbutt snaps the head, roundhouse and backfist turn the body', SOLO, [('hit_snap', [0, 1, 3, 5, 8, 12, 16, 20]), ('hit_turn_out', [0, 1, 3, 5, 8, 12, 17, 22]), ('hit_turn_in', [0, 1, 3, 5, 8, 12, 17, 22])]),
    '27_hits': ('Hit reactions: frame 0 is held through the hit stop', SOLO, [('hit_high', [0, 1, 3, 5, 8, 12, 16, 20]), ('hit_mid', [0, 1, 3, 5, 8, 12, 16, 20]), ('hit_low', [0, 1, 3, 5, 8, 12, 16, 20]), ('hit_heavy', [0, 1, 3, 5, 8, 12, 17, 22])]),
    '28_launch_trip': ('Launched, and tripped with the get-up', (6, 320, 380), [('hit_launch', [0, 1, 3, 5, 8, 11, 14, 17, 20, 23, 26, 30]), ('tripped', 12)]),
    '29_ko': ('Knock-out, standing: rigid body collapse, then two failed restarts', (6, 320, 380), [('ko', [0, 2, 4, 7, 10, 13, 16, 19, 23, 30, 40, 60])]),
    '30_ko_falls': ('Knock-out by uppercut, by sweep, by throw: one physical fall each', (6, 320, 330), [('ko_air', [0, 3, 6, 10, 14, 18, 22, 26, 28, 31, 36, 84]), ('ko_trip', [0, 3, 6, 10, 15, 22]), ('ko_floor', [0, 3, 7, 12, 24, 60]), ('ko_floor_over', [0, 3, 7, 12, 24, 60])]),
    '31_win_volt': ('VOLT: win A, win B and their endless holds', WIN, [('win_a', 16), ('win_a_hold', [0, 30, 61, 91]), ('win_b', 16), ('win_b_hold', [0, 30, 61, 91])]),
    '32_intro_select': ('Intro and character select', WIN, [('intro', 16), ('select', 8)]),
    '33_one_leg': ('One leg lost: stand, forward, back', SOLO, [('one_leg_L', 4), ('one_leg_R', 4), ('one_leg_L_f', 4), ('one_leg_L_b', 4), ('one_leg_R_f', 4), ('one_leg_R_b', 4)]),
    '34_no_legs': ('Both legs lost: crawl', (6, 320, 230), [('no_legs', 6), ('no_legs_f', 6), ('no_legs_b', 6)]),
    '35_additive': ('Additive layers at full weight: hurt over idle, limp over walk', SOLO, [('hurt_add', [0, 9, 21, 33, 46, 58, 71, 83]), ('limp_add', 8)]),
    '36_jump_land': ('Jump and landing clips, each cell on its own: take-off, rise, apex, fall, land, hard landing', WIN, [('jump_start', [0, 2, 5, 8]), ('jump_rise', [0, 5, 10, 16]), ('jump_apex', [0, 6, 12, 18]), ('jump_fall', [0, 6, 12, 18]), ('land', [0, 2, 5, 8]), ('land_hard', [0, 3, 8, 14])]),
    '37_robots_idle': ('Every robot stands in its own way: each cell from the robot\'s own exported set', (9, 213, 330), [(r + ':idle', [0]) for r in ROBOTS] + [(r + ':idle', [52]) for r in ROBOTS]),
    '38_robots_win': ('Every robot celebrates in its own way: win A half way and held', (9, 213, 330), [(r + ':win_a', [66]) for r in ROBOTS] + [(r + ':win_a', [150]) for r in ROBOTS]),
}
ARCS = {'39_arcs_strikes': ['jab_L', 'jab_over_R', 'boot_R', 'roundhouse', 'sweep', 'upper', 'headbutt', 'backfist_R'],
        '40_arcs_body': ['sig_circuit_breaker', 'dive_R', 'walk_f', 'hit_heavy', 'tripped', 'ko', 'hit_launch', 'win_a']}
ARC = [('hips', 'hips', (255, 255, 255)), ('hand_R', 'right fist', (255, 90, 60)), ('hand_L', 'left fist', (255, 200, 40)), ('toe_R', 'right foot', (70, 200, 255)), ('toe_L', 'left foot', (90, 235, 120))]
HEAD = 'poses read back from the exported GLB, on VOLT\'s own model, gameplay camera; f counts game ticks, 30 a second'


STAND = "each robot's own exported GLB; no own model yet: VOLT's, stretched and tinted; f counts game ticks, 30 a second"


def frames(c, k):
    if isinstance(k, list):
        return k
    if c.loop:
        return [round(i * c.n / k) for i in range(k)]
    m = (c.info.get('marks') or [None])[0]
    if m and k >= 12:
        a = sorted({0, round(m * .30), round(m * .60), m - 2, m - 1, m, m + 2, m + 4}); r = k - len(a)
        return a + [round(m + 4 + (c.n - m - 4) * (i + 1) / r) for i in range(r)]
    if m:
        e = m + 3
        return sorted({0, round(m * .40), round(m * .75), m, e, *[round(e + (c.n - e) * q) for q in (.28, .58, 1)]})
    return sorted({round(i * c.n / (k - 1)) for i in range(k)})


# ------------------------------------------------------------------------- cells
class Poses:
    def __init__(self):
        self.Q, self.H = [], []

    def put(self, p):
        self.Q.append(p[0]); self.H.append(p[1]); return len(self.Q) - 1


POOL = Poses()


def actor(body, pose, x, y, face, lost='', foe=False):
    P = LB.lib(body).points(pose, lost) * [face, 1, 1] + [x, 0, y]
    return dict(body=body, pose=POOL.put(pose), x=float(x), y=float(y), face=int(face), lost=lost, foe=foe, pts=P)


def solo_body(name):                                             # 'ronin:idle' is ronin's own idle
    return name.split(':')[0] if ':' in name else sigs.OWNER.get(name, 'volt')


def clip(name):
    return clips.solved(name.split(':')[-1])[0]


def cell(name, f, w, h, out):
    c = clip(name); body = solo_body(name); name = name.split(':')[-1]; L = LB.lib(body); V = LB.lib()
    if 'cut' in c.info:
        other = c.info['other']; vx, vy = clips.victim_root(f, style=c.info['style']); face = 1 if f < 12 else -1
        A = actor(body, L.pose(name, min(f, 41)) if f <= 41 else V.pose('idle', f - 41), 0, 0, face); B = actor('volt', V.pose(other, f), vx, vy, -face, foe=True)
        return dict(out=out, w=w, h=h, cam=[0, float(vx), float(vy)], bodies=[A, B])
    r = L.root(name, f); lost = measure.missing(name)
    if c.info.get('additive'):
        A = actor(body, L.add(L.pose(c.info['base'], f), name, f), 0, 0, 1)
    else:
        A = actor(body, L.pose(name, f), r[0], r[2], 1, lost)
    B = [A]; x2 = float(r[0]) + 1.8; d = c.info.get('dist')
    if d:
        hit = c.info.get('react'); c0 = c.info['marks'][0]; x0 = L.root(name, c0)[0] + d
        if f < c0 or hit not in V.C:
            q = np.zeros(3); p = V.pose('idle', 0)
        else:
            n = len(V.C[hit][0]) - 1; k = min(n, round((f - c0) / c.info.get('stun', 20) * n)); q = V.root(hit, k); p = V.pose(hit, k)
        x2 = max(x0 - float(q[0]), float(r[0]) + 1.14 if f > c0 else 0); B.append(actor('volt', p, x2, q[2], -1, foe=True))
    return dict(out=out, w=w, h=h, cam=[float(r[0]), x2, float(r[2])], bodies=B)


def fit(cs, cap=.95, share=1.0, pad=(48, 40, 26), scale=None):
    """The largest scale at which every shown body stays inside its cell; one scale for
    the row, each cell centred on its fighters like the game camera."""
    for q in cs:
        q['centre'] = [float(np.mean([b['x'] for b in q['bodies']])), 1.0]
    P = [np.concatenate([b['pts'] for b in q['bodies']]) for q in cs]; w, h = cs[0]['w'], cs[0]['h']; W, H = w - pad[0], h - pad[1] - pad[2]
    s = scale or cap
    for _ in range(5):
        U = []
        for q, p in zip(cs, P):
            q['scale'] = s; a = px(q, p); U.append(np.concatenate([a.min(0), a.max(0)]))
        U = np.array(U); g = min(1, (W / (U[:, 2] - U[:, 0])).min(), (H / (U[:, 3] - U[:, 1])).min()) if not scale else 1; s *= g
        low = max(1.0, (U[:, 3] - U[:, 1]).max() * g)
        for q, u in zip(cs, U):
            m = 540 * s / g * 3.6 / 7; q['centre'][0] += float((u[0] + u[2]) / 2 - w / 2) / m
            q['centre'][1] -= float(u[3] - (h - pad[2])) / m if g > .999 else float((u[1] + u[3]) / 2 - h / 2) / m      # soles on one line
            q['scale'] = s
        if scale:
            continue
    # one height for the row: the floor line does not move from cell to cell
    if all(abs(q['cam'][2]) < .02 for q in cs):
        z = float(np.median([q['centre'][1] for q in cs]))
        for q in cs:
            q['centre'][1] = z
    return cs


def px(q, p):
    """Stage points to cell pixels, same camera as the render."""
    eye, pit = PV.gamecam(*q['cam']); scale = min(3.95, 14 * 16 / 9 / (abs(q['cam'][0] - q['cam'][1]) + 2.26), 3.92 - 1.04 * q['cam'][2])
    f = 1080 * q['scale'] * scale / 2; a = PV.project(eye, pit, p); b = PV.project(eye, pit, np.array([q['centre'][0], 0, q['centre'][1]]))
    d = (a - b) * f
    return np.stack([q['w'] / 2 + d[..., 0], q['h'] / 2 - d[..., 1]], -1)


def rows(key):
    t, (cols, w, h), R = SHEETS[key]
    o = []
    for r in R:
        n, k = r if isinstance(r, tuple) else (r, 8)
        c = clip(n); fr = frames(c, k)
        o.append([n, c, fr, [cell(n, f, w, h, f"{key}_{n.replace(':', '_')}_{f:03d}.png") for f in fr]])
    solo = [r for r in o if len(r[3][0]['bodies']) == 1 and not r[1].info.get('air')]
    if solo and len(solo) == len(o):                          # one scale for the whole sheet of single figures
        s = min(fit(r[3])[0]['scale'] for r in o)
        for r in o:
            fit(r[3], scale=s)
    else:
        for r in o:
            if 'cut' in r[1].info:                            # the game camera backs off while the victim is high: enlarge each frame
                for q in r[3]:
                    fit([q], 1.5)
            else:
                for i in range(0, len(r[3]), cols):               # one scale for each line of cells
                    fit(r[3][i:i + cols])
    return o


def arc_cells(key):
    o = []
    for n in ARCS[key]:
        c = clip(n); L = LB.lib(solo_body(n)); f = (c.info.get('marks') or [{'walk_f': 6, 'hit_heavy': 5, 'tripped': 7, 'ko': 23, 'win_a': 48}.get(n, 7)])[0]
        q = cell(n, f, 480, 470, f'{key}_{n}.png'); q['bodies'] = q['bodies'][:1]; r = L.rig; Q, H, _ = L.C[n]; G, X = S.fk(r, Q, H); X = X + np.array([L.root(n, k) for k in range(len(Q))])[:, None]
        T = {b: X[:, r.i[b]] + (G[:, r.i[b]][:, :, 1] * S.FIST if b.startswith('hand') else 0) for b, *_ in ARC}
        q['bodies'][0]['pts'] = np.concatenate([q['bodies'][0]['pts'], *T.values()]); fit([q], .80, pad=(40, 30, 30)); q['name'], q['f'], q['T'] = n, f, T
        o.append(q)
    return o


# -------------------------------------------------------------------- engine scenes
ACTS = {0: 'Idle', 1: 'Walk', 2: 'Air', 3: 'Duck', 4: 'Block', 5: 'Jab', 6: 'Boot', 7: 'Throw', 8: 'Low', 9: 'Sweep', 10: 'Dive', 11: 'Hit', 12: 'Thrown', 13: 'KO', 14: 'Win', 15: 'Upper', 16: 'Signature', 26: 'AirJab', 27: 'Roundhouse', 28: 'Headbutt', 29: 'Backfist', 30: 'Tripped'}
_sc = {}


def scene(name):
    if not _sc:
        _sc.update(LB.scenes(SCENES))
    return _sc[name]


def scene_cell(name, t, w, h, out):
    fr, ev, sd = scene(name)[t]; pair = SC.SCENES[name].get('bodies', ('volt', 'volt'))
    B = [actor(pair[i], s['pose'], s['x'], s['y'], s['face'], foe=i == 1) for i, s in enumerate(sd)]
    return dict(out=out, w=w, h=h, cam=[sd[0]['x'], sd[1]['x'], max(sd[0]['y'], sd[1]['y'])], bodies=B, tick=t, freeze=fr, side=sd)


def scene_rows(key):
    title, (cols, w, h), R = SC.SHEETS[key]; o = []
    for name, note, ticks in R:
        if ticks == 'hit':
            t0 = next(t for t, (_, _, sd) in enumerate(scene(name)) if any(q['contact'] for q in sd)); ticks = [t0, t0 + 1, t0 + 2, t0 + 3]
        cs = [scene_cell(name, t, w, h, f'{key}_{name}_{t:03d}.png') for t in ticks]
        own = any(k in name for k in ('throw', 'jump', 'launch', 'knock'))      # the game camera pulls out here: each cell keeps its own scale
        for i in range(0, len(cs), 1 if own else cols):
            fit(cs[i:i + (1 if own else cols)], 1.7 if own else .95)
        o.append([name, note, cs])
    return o


REEL = dict(string=70, jab_to_boot=64, guard_then_hit=88, jump_dive=60, roundhouse=70, sweep_trip=78, launch=66, press_throw=80, shoulder_throw=80, vault_throw=80, breaker=70, knock_out=130, knock_out_air=130)      # scene: ticks


def between(a, b, u):
    """The picture between two ticks, as the game draws it: poses and places interpolated."""
    q0, h0 = a['pose']; q1, h1 = b['pose']; q1 = q1 * np.sign((q0 * q1).sum(1, keepdims=True) + 1e-9); q = q0 * (1 - u) + q1 * u; q /= np.linalg.norm(q, axis=1, keepdims=True)
    return (q, h0 * (1 - u) + h1 * u), a['x'] * (1 - u) + b['x'] * u, a['y'] * (1 - u) + b['y'] * u


def reel(tmp, film):
    cells = []; n = 0
    for k, m in REEL.items():
        T = scene(k); pair = SC.SCENES[k].get('bodies', ('volt', 'volt'))
        for t in range(min(m, len(T) - 1)):
            for u in (0, .5):
                A, B = T[t][2], T[t + 1][2]; bs = []
                for i in (0, 1):
                    a, b = A[i], B[i]; pose, x, y = between(a, b, u) if a['face'] == b['face'] else (a['pose'], a['x'], a['y'])
                    bs.append(actor(pair[i], pose, x, y, a['face'], foe=i == 1))
                xs = [b['x'] for b in bs]; cam = [xs[0], xs[1], max(b['y'] for b in bs)]
                cells.append(dict(out=f'{n:05d}.jpg', w=960, h=540, cam=cam, bodies=bs, scale=.5, centre=[sum(xs) / 2, 1.23 + .44 * cam[2]])); n += 1
    draw(cells, tmp)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '60', '-i', tmp + '/%05d.jpg', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', film], check=True); print(film, n, 'pictures')


def every(only):
    cells = []; ok = lambda k: not only or k[:2] in only
    for k in SHEETS:
        if ok(k):
            for r in rows(k):
                cells += r[3]
    for k in ARCS:
        if ok(k):
            cells += arc_cells(k)
    for k in SC.SHEETS:
        if ok(k):
            for r in scene_rows(k):
                cells += r[2]
    return cells


def shot(q):
    """A cell for the renderer: the game camera, enlarged around the cell's centre."""
    eye, pit = PV.gamecam(*q['cam']); scale = min(3.95, 14 * 16 / 9 / (abs(q['cam'][0] - q['cam'][1]) + 2.26), 3.92 - 1.04 * q['cam'][2]); bs = []
    for b in q['bodies']:
        r = LB.lib(b['body']).rig; Q, H = POOL.Q[b['pose']], POOL.H[b['pose']]; G, X = S.fk(r, Q[None], H[None]); was, S.RIG = S.RIG, r; M = PV.skin(G[0], X[0], (b['x'], 0, b['y']), b['face']); S.RIG = was
        bs.append((b['body'], M, look.FOE if b['foe'] else None if b['body'] == 'volt' else tuple(np.array(bodies.TINT[b['body']]) ** 1.6), b['lost']))
    return eye, pit, (q['centre'][0], 0, q['centre'][1]), 1080 * q['scale'] * scale / 2 / 7, bs


def draw(cells, out):
    os.makedirs(out, exist_ok=True); size = {}
    for q in cells:
        if not os.path.exists(os.path.join(out, q['out'])):
            size.setdefault((q['w'], q['h']), []).append(q)
    for (w, h), L in size.items():
        for i in range(0, len(L), 48):
            for q, a in zip(L[i:i + 48], look.render([shot(q) for q in L[i:i + 48]], w, h)):
                Image.fromarray(a).save(os.path.join(out, q['out']), quality=94)
            print(min(i + 48, len(L)), 'of', len(L), (w, h), flush=True)


# ------------------------------------------------------------------------- sheets
def label(c, f):
    m = c.info.get('marks') or []; a = c.info.get('active')
    if f in m:
        return (f'f{f}  RELEASE' if any(k in c.info.get('note', '') for k in ('leaves at', 'pull starts')) else f'f{f}  CONTACT'), (190, 38, 24)
    for e, n, v in c.events:
        if n in ('body', 'slam') and round(e) == f:
            return f'f{f}  IMPACT', (190, 38, 24)
    if 'cut' in c.info and f == 12:
        return 'f12  sides flip', (40, 70, 120)
    if a and a[0] <= f <= a[1]:
        return f'f{f}  active', (128, 84, 20)
    return f'f{f}', (24, 26, 32)


def paste(im, d, cells, q, X, Y, text, col):
    p = os.path.join(cells, q['out']); w, h = q['w'], q['h']
    im.paste(Image.open(p).convert('RGB'), (X, Y))
    d.rectangle((X, Y, X + 14 + d.textlength(text, font=font(17)), Y + 26), fill=col); d.text((X + 7, Y + 3), text, font=font(17), fill='white')
    d.line((X, Y, X, Y + h), fill=(12, 13, 16), width=2); d.line((X, Y, X + w, Y), fill=(12, 13, 16), width=2)


def page(title, sub, cols, w, rowsh):
    H = 46 + rowsh; im = Image.new('RGB', (cols * w, H), (12, 13, 16)); d = ImageDraw.Draw(im)
    d.text((12, 9), title, font=font(24), fill='white'); a = d.textlength(title, font=font(24))
    if a + d.textlength(sub, font=font(16, False)) + 50 < cols * w:
        d.text((cols * w - 12, 15), sub, font=font(16, False), fill=(170, 175, 185), anchor='ra')
    return im, d


def sheets(cells, out, only):
    os.makedirs(out, exist_ok=True); ok = lambda k: not only or k[:2] in only
    for k, (title, (cols, w, h), _) in SHEETS.items():
        if not ok(k):
            continue
        R = rows(k); lines = []; x = 0                         # short rows share a line
        for r in R:
            n = len(r[2])
            if n <= cols // 2 and lines and x + n <= cols:
                lines[-1].append((x, r)); x += n
            else:
                lines.append([(0, r)]); x = n
        H = sum(34 + max(math.ceil(len(r[2]) / cols) for _, r in L) * h for L in lines); im, d = page(title, STAND if k[:2] in ('17', '18', '19', '20', '21', '37', '38') else HEAD, cols, w, H); y = 46
        for L in lines:
            for x, (n, c, fr, cs) in L:
                m = c.info.get('marks'); nt = c.info.get('note', ''); b = solo_body(n); X0 = x * w
                a = f'{c.n} frames' + (f', {"release" if any(k in nt for k in ("leaves at", "pull starts")) else "contact"} f{m[0]}, authored at {c.info["dist"]:.2f} m' if m else '') + (f', on {b}' if b != 'volt' else '') + (f'. {nt}' if nt and (len(fr) > cols // 2) else '')
                d.text((X0 + 12, y + 5), n, font=font(21), fill=(255, 208, 90)); tx = X0 + 24 + d.textlength(n, font=font(21))
                while d.textlength(a, font=font(16, False)) > X0 + max(len(fr), 1) * w - tx - 8 and len(fr) < cols and ',' in a or d.textlength(a, font=font(16, False)) > cols * w - tx - 8:
                    a = a.rsplit(' ', 1)[0]
                d.text((tx, y + 9), a, font=font(16, False), fill=(200, 204, 212))
                for i, (f, q) in enumerate(zip(fr, cs)):
                    paste(im, d, cells, q, X0 + (i % cols) * w, y + 34 + (i // cols) * h, *label(c, f))
            y += 34 + max(math.ceil(len(r[2]) / cols) for _, r in L) * h
        im.save(f'{out}/{k}.jpg', quality=90); print(k, im.size)
    for k in ARCS:
        if ok(k):
            arcs(k, cells, out)
    for k, (title, (cols, w, h), _) in SC.SHEETS.items():
        if not ok(k):
            continue
        lines = []; x = 0
        for r in scene_rows(k):
            n = len(r[2])
            if n <= cols // 2 and lines and x + n <= cols:
                lines[-1].append((x, r)); x += n
            else:
                lines.append([(0, r)]); x = n
        im, d = page(title, 'shipped fight.cpp, engine animation runtime with runtime/director.patch, exported clips', cols, w, sum(34 + max(math.ceil(len(r[2]) / cols) for _, r in L) * h for L in lines)); y = 46
        for L in lines:
            for x, (name, note, cs) in L:
                X0 = x * w; t = name.replace('_', ' '); d.text((X0 + 12, y + 5), t, font=font(21), fill=(255, 208, 90)); d.text((X0 + 24 + d.textlength(t, font=font(21)), y + 9), note, font=font(16, False), fill=(200, 204, 212))
                for i, q in enumerate(cs):
                    a, b = q['side']; hot = a['contact'] or b['contact']
                    t = f"t{q['tick']}  {ACTS[a['act']]} f{a['frame']:.0f}" + (f" | {ACTS[b['act']]} f{b['frame']:.0f}" if b['act'] or SC.SCENES[name].get('both') else '') + ('  HIT' if hot else '')
                    paste(im, d, cells, q, X0 + (i % cols) * w, y + 34 + (i // cols) * h, t, (190, 38, 24) if hot else (24, 26, 32))
            y += 34 + max(math.ceil(len(r[2]) / cols) for _, r in L) * h
        im.save(f'{out}/{k}.jpg', quality=90); print(k, im.size)


def arcs(key, cells, out):
    J = arc_cells(key); cols, w, h = 4, 480, 470
    im = Image.new('RGB', (cols * w, 84 + math.ceil(len(J) / cols) * (h + 30)), (12, 13, 16)); d = ImageDraw.Draw(im)
    d.text((12, 9), 'Motion arcs: one dot per frame, the spacing is the speed, the ring is the frame shown', font=font(24), fill='white'); x = 14
    for _, n, col in ARC:
        d.ellipse((x, 52, x + 16, 68), fill=col); d.text((x + 22, 50), n, font=font(18, False), fill=(220, 224, 230)); x += 40 + d.textlength(n, font=font(18, False))
    d.text((x + 10, 50), 'stage space, the engine\'s root path included', font=font(18, False), fill=(150, 155, 165))
    for i, q in enumerate(J):
        X, Y = (i % cols) * w, 84 + (i // cols) * (h + 30); d.text((X + 10, Y + 5), f"{q['name']}  f{q['f']}", font=font(19), fill=(255, 208, 90))
        p = Image.open(os.path.join(cells, q['out'])).convert('RGB'); big = p.resize((w * 3, h * 3), Image.LANCZOS); e = ImageDraw.Draw(big)
        for b, _, col in ARC:
            a = px(q, q['T'][b]) * 3
            for k in range(len(a) - 1):
                e.line((*a[k], *a[k + 1]), fill=col, width=5)
            for v in a:
                e.ellipse((v[0] - 7, v[1] - 7, v[0] + 7, v[1] + 7), fill=col, outline=(10, 10, 12), width=2)
            v = a[q['f']]; e.ellipse((v[0] - 20, v[1] - 20, v[0] + 20, v[1] + 20), outline='white', width=5)
        im.paste(big.resize((w, h), Image.LANCZOS), (X, Y + 30)); d.line((X, Y, X, Y + h + 30), fill=(12, 13, 16), width=2)
    im.save(f'{out}/{key}.jpg', quality=91); print(key, im.size)


def numbers(out, engine_log):
    """The measured report as one page: every clip of the shared set, the worst values of each
    robot's own set, then the checks of the animation runtime. A value outside its limit is red."""
    here = S.HERE + '/export/'; load = lambda f: json.load(open(f)); V = load(here + 'fight_clips_report.json'); tot = V['totals']; R = list(V['clips'].items())
    LIM = dict(pen=5, slide=3, slip=10, err=10, loop=1, spike=30); col = [('clip', 0), ('frames', 270), ('below floor', 380), ('planted slide', 500), ('sole slip/f', 610), ('contact', 700), ('error', 780), ('loop gap', 880)]
    log = [l.rstrip() for l in open(engine_log) if l.startswith(('ok ', 'FAIL'))]; per = math.ceil(len(R) / 2); W = 1920; own = sorted(glob.glob(here + 'robots/*/*_report.json'))
    y1 = 150 + per * 21 + 40; im = Image.new('RGB', (W, y1 + 70 + len(own) * 22 + 70 + len(log) * 24), (18, 20, 24)); d = ImageDraw.Draw(im); g = (170, 176, 186); bad = (255, 96, 80); fine = (226, 229, 234)
    d.text((16, 10), 'Measured on the exported GLB files, shared set on the skinned model of VOLT', font=font(26), fill='white')
    d.text((16, 46), f"{len(R)} clips, {sum(c['frames'] for _, c in R)} frames, {tot['glb_bytes'] / 1e6:.2f} MB raw, {tot['glb_gzip9_bytes'] / 1e6:.2f} MB gzip. Contact on the engine's startup frame {tot['attacks_on_startup_frame']}, clip length equals the engine's {tot['attack_lengths_equal_engine']}.", font=font(17, False), fill=g)
    d.text((16, 70), 'Millimetres. Limits: 5 below the floor, 3 slide of a planted foot, 10 sole slip per frame while a foot turns or pushes, 10 contact error, 1 loop gap. Outside the limit is red, - is not applicable. Knocked-out bodies may slip.', font=font(17, False), fill=g)
    for k in (0, 1):
        for t, x in col:
            d.text((16 + k * 960 + x + (40 if x else 0), 104), t, font=font(14), fill=(255, 208, 90), anchor='ra' if x else 'la')
    for i, (n, c) in enumerate(R):
        X, y = 16 + i // per * 960, 128 + i % per * 21
        if i % 2:
            d.rectangle((X - 6, y - 1, X + 938, y + 19), fill=(25, 28, 34))
        v = c.get('foot_slip') or {}; slip = max([q['max_mm_per_frame'] or 0 for q in v.values()] or [0]); ct = c.get('contact') or []; tm = c.get('timing') or {}
        sl = max(c['slide_mm'].values()) if c.get('slide_mm') else 0; err = max([q['error_mm'] for q in ct] or [0]); pen = c.get('penetration_mm')
        cell = [(n, 0, None), (str(c['frames']), 0, None), ('-' if pen is None else f'{pen:.1f}', pen or 0, LIM['pen']), (f'{sl:.1f}' if c.get('planted_frames') else '-', sl, LIM['slide']), (f'{slip:.1f}' if any(q['contact_steps'] for q in v.values()) else '-', slip, LIM['slip']),
                (f"{tm['contact_frame']}/{tm['engine_startup']}" if tm else '', 0 if tm.get('on_time', True) else 9, 1), (f'{err:.1f}' if ct else '', err, LIM['err']), (f"{c['loop_gap_mm']:.2f}" if 'loop_gap_mm' in c else '', c.get('loop_gap_mm') or 0, LIM['loop'])]
        for (t, x), (a, val, lim) in zip(col, cell):
            d.text((X + x + (40 if x else 0), y), a, font=font(15, False), fill=bad if lim and val > lim else fine, anchor='ra' if x else 'la')
    d.text((16, y1 - 28), 'Grip points, worst gap to the glove in mm: ' + ', '.join(f'{k} {v}' for k, v in tot['throw_grip_worst_gap_mm'].items()), font=font(15, False), fill=(255, 176, 90))
    d.text((16, y1), "Each robot's own set, solved on VOLT's skeleton stretched to its bible proportions (no finished model yet). Worst clip, and how many clips are outside the limit", font=font(20), fill='white'); y = y1 + 34
    for x, t in ((0, 'robot'), (130, 'clips'), (210, 'MB raw / gzip'), (380, 'below floor'), (740, 'planted slide'), (1080, 'contact error before the runtime corrects it'), (1560, 'on startup frame')):
        d.text((16 + x, y), t, font=font(14), fill=(255, 208, 90))
    y += 22
    for f in own:
        q = load(f); T, C = q['totals'], q['clips']; w = lambda key: (max(((key(c), n) for n, c in C.items()), default=(0, '')))
        pen = lambda c: c.get('penetration_mm') or 0; sl = lambda c: max(c['slide_mm'].values()) if c.get('slide_mm') else 0; er = lambda c: max([k['error_mm'] for k in c.get('contact') or []] or [0])
        d.text((16, y), T['body'], font=font(15, False), fill=fine); d.text((146, y), str(len(C)), font=font(15, False), fill=fine); d.text((226, y), f"{T['glb_bytes'] / 1e6:.2f} / {T['glb_gzip9_bytes'] / 1e6:.2f}", font=font(15, False), fill=fine)
        for x, key, lim in ((380, pen, LIM['pen']), (740, sl, LIM['slide']), (1080, er, LIM['err'])):
            v, n = w(key); k = sum(key(c) > lim for c in C.values()); d.text((16 + x, y), f'{v:.1f}  {n if v else ""}' + (f'   ({k} clips)' if k else ''), font=font(15, False), fill=bad if v > lim else fine)
        d.text((1576, y), str(T['attacks_on_startup_frame']), font=font(15, False), fill=fine); y += 22
    y += 26; d.text((16, y), "The animation runtime's own test, runtime/director.patch applied: 60 scripted fights of all robots on the shipped fight.cpp, shared set", font=font(20), fill='white'); y += 34
    for l in log:
        no = l.startswith('FAIL'); d.text((16, y), 'FAIL' if no else 'ok', font=font(15), fill=bad if no else (110, 215, 130)); d.text((80, y), l[6:58].strip(), font=font(15, False), fill=fine); d.text((560, y), l[58:].strip().replace(os.path.dirname(engine_log), '...'), font=font(15, False), fill=g); y += 24
    im.save(f'{out}/50_numbers.jpg', quality=92); print('50_numbers', im.size)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'cells':
        draw(every(a[2:]), a[1])
    elif a[0] == 'reel':
        reel(a[1], a[2])
    elif a[0] == 'numbers':
        numbers(a[1], a[2])
    else:
        sheets(a[1], a[2], a[3:])
