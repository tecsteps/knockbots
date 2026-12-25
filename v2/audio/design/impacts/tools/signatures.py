"""The ten signature attacks. charge starts with the wind-up, release falls on the first active frame, wave travels, hit is the
contact. Every take draws its own recordings or its own place in a long one, the tails above all."""
import json
from pathlib import Path
import numpy as np
from kit import *
from recipes import C, HUGE, PANEL, SNAP, SOLID, hue, spill, take, weight
from armour import ICICLE, P, armour, bounce, loose, many
from floors import ROCK

# Seconds from the first frame of the wind-up to the first active frame (startup ticks at 30 per second), and how long a front travels.
_RULES = (Path(__file__).resolve().parents[3] / 'runtime/rules.js').read_text().split('moves: [')[1].split('\n  ],')[0]
LEAD = dict(zip('volt ronin halo titan viper echo frost anubis brass onyx'.split(), (json.loads(l.strip().rstrip(','))[0] / 30 for l in _RULES.strip().split('\n')[16:26])))   # from the rules, never a copy
TRAVEL = dict(ronin=.67, titan=.60, frost=.63)


def sig(name, part, takes):
    def add(f): C[f'robots/{name}/{part}'] = (takes, f); return f
    return add


def spent(x, tau):
    """A pressure store that empties: level and brightness fall together."""
    t = np.arange(len(x)) / SR; return sum(b * np.exp(-t / (tau * k)) for b, k in zip(split(x), (1.6, 1.5, 1.3, 1.0, .75, .5)))


def rise(x, sec, p=1.6):
    """Swells and ends exactly at `sec`; a recording that is too short is laid out with its own grains."""
    n = int(sec * SR); x = x if len(x) >= n else stretch(x, n / len(x) + .02); x = x[:n]; return fade(x * np.linspace(.04, 1, len(x)) ** p, 0, .012)


def big(n, r, k=0, s=0): return hue(size(take(HUGE, n, r, k), s), r)
def click(pool, n, r, s, t=.3, k=0): return damp(hue(size(take(pool, n, r, k), s + r.uniform(-1, 1)), r, 2), t)
def own(name, n, r, k=0, s=0): return hue(size(take(P[name][0], n, r, k), s), r)
PAWL = ['ratchet/hoist_pawl_01', 'ratchet/hoist_pawl_02', 'gear/column_shift_01', 'ratchet/hoist_pawl_02', 'ratchet/hoist_pawl_01']


# VOLT, Circuit Breaker: recoil cylinder cocks, coil pack loads, arcs to the target. Every arc is a stretch of real welding or a real short circuit, unedited in time
def weld(r, d, s=-5): return tame(lp(size(piece('electric/weld_sparks_01', r, d * 1.4 + .02), s), 7000), 11)[:int(d * SR)]
SHORT = [(1.28, .45), (6.68, .45), (1.42, .3), (3.0, .3)]
def dump(n, r, s=-3): return shelf(tame(hp(size(src('x/short_circuit', *SHORT[n % 4]), s + r.uniform(-1.5, 1.5)), 70), 11), 4500, -3)
@sig('volt', 'charge', 3)
def _(n, r):                                         # cylinder cocks over two pawls, coil pack hums up, first discharges at the end
    T = LEAD['volt']; return mix((click(PAWL, n, r, -7, .4)[:int(T * SR)], 0), (click(PAWL, n + 1, r, -5)[:int(.2 * SR)], -3, r.uniform(110, 150)), (rise(lp(size(piece('electric/hum_buzz_01', r, .5), -7), 1200), T), -5), (rise(weld(r, T, -5), T, 2), -2), (fade(size(src(f'airtool/riveter_start_0{5 + n}'), -4)[:int(.28 * SR)], 0, .05), -6, 50))
@sig('volt', 'release', 3)
def _(n, r): return mix((damp(size(src(f'airtool/riveter_start_0{[6, 8, 7][n]}'), -5), .5), 0), (dump(n + 1, r), 0), (size(src(f'pneumatic/exhaust_vent_0{n + 3}'), -2), -6, 5))
@sig('volt', 'hit', 4)
def _(n, r):                                         # the bank dumps into the plate with one bang and a burst of real arcing, then two or three separate snaps and silence
    late = [(level(damp(size(src(SNAP[(n * 3 + i) % 8], None, .15), r.uniform(-9, -4)), .2), -18), -13 - 4 * i, 330 + 210 * i + r.uniform(-90, 110)) for i in range(3 + n % 2)]
    return dip(drive(mix((own('volt', n, r, 0, -6), 0), (damp(lp(big(n, r, 0, -2), 900), .5), 1), (dump(n, r), 1, 1), (spill(weld(r, r.uniform(.3, .5)), .16), -3, r.uniform(20, 60)), (size(src('electric/crackle_01', .02, .5), -3 + n), -4, r.uniform(120, 200)), *late), 3), -4, 4800)


# RONIN, Crimson Arc: blade leaves its rail, a sheet of hot metal dust flies
@sig('ronin', 'charge', 3)
def _(n, r):                                         # rail lock opens, blade is drawn slowly along its rail
    T = LEAD['ronin']; draw = size([src('scrape/on_stone_06', .1, .7), src('scrape/knife_01', .1, .7), src('scrape/fork_01', .05, .7)][n], -3 - n)
    return mix((rise(draw, T - .02, .7), 0, 20), (damp(size(src('ratchet/wrench_click_12'), -8 + n), .3), -3), (rise(size(piece('scrape/metal_strokes_02', r, .6), -3), T), -7), (damp(size(src(f'ratchet/wrench_click_0{7 + n}'), -10), .25), -6, r.uniform(130, 190)))
@sig('ronin', 'release', 3)
def _(n, r): return mix((size(src(['sweep/blade_01', 'sweep/stick_03', 'sweep/stick_02'][n]), [2, 1, 3][n]), 0), (fade(size(piece('scrape/disk_01', r, .3, .4, 1.2), -3 - 2 * n), .01, .2), -1), (damp(size(src(['impact/brake_disc_01', 'impact/clank_03', 'impact/brake_disc_02'][n]), -7 if n != 1 else -10), .9, .4), -5, 4), (damp(size(src(['impact/disk_bang_05', 'impact/disk_bang_04', 'impact/steel_on_steel_08'][n]), -3), .6), -6, 2), (spent(size(src(f'fire/torch_ignition_0{n + 1}'), -2 - n), .12), -7))
@sig('ronin', 'wave', 3)
def _(n, r):
    T = TRAVEL['ronin']; return fade(mix((fade(dip(size(piece('grind/grinder_on_steel_01', r, .8), -8), -6, 5000), .03, .5), 0), (spent(fade(stretch(size(src(f'fire/torch_ignition_0{n + 1}'), -5), 1.6, seed=n), .03, .25), .3), -3), (fade(lp(size(piece('steam/burst_06', r, .8), -3), 4500), .05, .4), -10), *[(size(take(P['ronin'][2], n * 3 + i, r), -3), -9 - i, r.uniform(80, 600)) for i in range(4)]), .02, .35)[:int((T + .25) * SR)]
@sig('ronin', 'hit', 4)
def _(n, r): return dip(mix((damp(hue(size(take(SOLID, n, r), -4), r), .45), 0), (fade(bend(size(piece('scrape/disk_01', r, .3, .4, 1.25), -6), 1, -4), .001, .15), -5, 2), (damp(size(src(['impact/brake_drum_02', 'impact/clank_06', 'impact/brake_drum_05', 'impact/clank_01'][n]), -11), .7), -6, 3), (hp(damp(big(n, r, 1), .5), 60), 0), (damp(hue(size(take(SOLID, n + 5, r), -6), r), .3, .3), -5, r.uniform(55, 95)), (armour('ronin', n, r, True), -4, 12), (spent(lp(size(piece('steam/burst_06', r, .5), -3), 4500), .1), -17, 40)), -7, 4600)


# HALO, Ascension: turbines light, they push the whole time, dust ring, lift
def thrust(r, d, a=0., b=0.):
    """Two small gas turbines: the broad roar of the exhaust leads, the wheel whistles far behind it. a and b: speed at the start and the end in semitones."""
    n = int(d * SR); lay = lambda x, w, k: stretch(x, max(1, d * 1.6 / (len(x) / SR)), w, k)
    jet = lay(piece('jet/idle_01', r, 1.4), .22, int(r.integers(99))); gas = lay(size(src('steam/torch_flow_01', r.uniform(.03, .15), .8), r.uniform(-5, 3)), .16, int(r.integers(99))); wheel = lay(piece('airtool/drill_whine_01', r, .9, .2, 1.4), .14, 1); roar = lp(lay(piece('fire/furnace_roar_01', r, .9), .22, 2), 900)
    whirl = lay(piece('scrape/disk_on_concrete_03', r, 1.3, .35, 2.75), .22, int(r.integers(99)))          # a steel disk at speed: the even rush of blades
    whirl = size(whirl, -4)[:len(jet)]; x = mix((jet, -2), (gas, -4), (wheel, -18), (roar, -4), (whirl, -1)); x = bend(x, a, b)[:n]; return hp(lp(shelf(dip(x, -6, 3800), 2600, -4), 6500), 90)
@sig('halo', 'charge', 3)
def _(n, r):                                         # fuel valves, both burners light with a thump, the wheels run up and the roar opens
    T = LEAD['halo']; return mix((rise(thrust(r, T, -11 - n, 0), T, 1.3), 1), (size(src(f'ratchet/drill_click_0{3 + n}'), -5), -9), (spent(size(src(f'fire/forge_ignition_0{n + 1}', None, .5), 4), .1), -3, 35), (spent(size(src(f'fire/torch_ignition_0{n + 1}'), -3), .1)[:int(.2 * SR)], -4, 60))
@sig('halo', 'release', 3)
def _(n, r):                                         # full thrust lifts her for almost a second and blows the dust away, then the fuel is cut and the wheels run down
    d = r.uniform(1.0, 1.15); x = thrust(r, d, .5, -5); x = x * np.interp(np.arange(len(x)) / SR, [0, .04, .55, .8, d], [.6, 1, .8, .4, 0]); return mix((x, 1), (spent(size(src(f'fire/forge_ignition_0{n + 1}', None, .5), 0), .2), -1), (fade(lp(hp(size(piece('steam/burst_08', r, .7, 0, 1.2), -6), 400), 3500), .02, .5), -9), *[(size(take(ROCK, n + i, r), -5), -21, r.uniform(120, 420)) for i in range(2)])
@sig('halo', 'hit', 4)
def _(n, r): return mix((armour('halo', n, r, True), 0), (damp(hue(size(take(SOLID, n + 2, r), -7), r), .2, .3), -8), (damp(lp(size(take(['impact/hollow_thud_02', 'impact/hollow_thud_03', 'impact/hollow_thud_04'], n, r), 0), 500), .2), -4), (fade(thrust(r, .75, 0, -6), .01, .5), -4, 5))


# TITAN, Aftershock: both forearm pistons draw back, hit the floor, the floor plates jump along the front
@sig('titan', 'charge', 3)
def _(n, r):                                         # both forearms are pressed back against their relief valves, plates groan, lock snaps in
    T = LEAD['titan']; return mix((rise(size(piece(f'hydraulic/loader_relief_0{n % 2 + 1}', r, .9), -3 - n), T, .8), 0), (damp(size(src(['impact/car_door_03', 'impact/car_door_04', 'impact/car_door_01'][n]), -4), .4), -4), (rise(bend(size(piece(['stress/closet_door_01', 'stress/spring_door_01', 'stress/rusty_gate_01'][n], r, .8), -10), 0, -3), T), -10), (click(PAWL, n, r, -10, .35), -5, 1000 * T - 230), (damp(size(src('mechanism/toolcase_02'), -8 + n), .3), -8, r.uniform(230, 300)))
@sig('titan', 'release', 3)
def _(n, r): return drive(mix((big(n, r, 0, -4), 0), (damp(lp(size(src(['impact/metal_bang_02', 'impact/gate_close_02', 'impact/gate_close_03'][n]), -1), 500), 1.6, .2), 0), (size(src(['impact/concrete_slam_01', 'impact/concrete_slam_02', 'foot/concrete_heavy_04'][n]), [-2, -2, -6][n]), 0, 6), (weight(n, r, -5, 220, .7), 1), *[(size(take(ROCK, n * 3 + i, r), -7), -9 - 2 * i, r.uniform(30, 60) + 120 * i) for i in range(4)]), 4)
@sig('titan', 'wave', 3)
def _(n, r):                                         # plate after plate is thrown up by the front and drops back into its frame
    y = np.zeros(int(1.6 * SR)); t = 0; k = 9 + n % 2
    for i in range(k):
        x = level(damp(size(take(P['titan'][0] + PANEL, i * 2 + n * 5, r), -5 + r.uniform(-2, 1)), .5), -18 - .5 * i + r.uniform(-2, 1)); a = int(t * SR); m = min(len(x), len(y) - a); y[a:a + m] += x[:m]; t += TRAVEL['titan'] / k * r.uniform(.75, 1.25)
        z = level(damp(size(take(PANEL, i + 4 * n, r, 1), -8), .25), -25 - .6 * i); a = int((t + r.uniform(.09, .14)) * SR); m = min(len(z), len(y) - a); y[a:a + m] += z[:m]
    return drive(mix((y, 0), (fade(stretch(size(piece('debris/rocks_bag_01', r, 1.0), -7), 1.2, seed=n), .01, .4), -7), (lp(size(piece('stress/train_brake_01', r, 1.2), -8), 160), -5)), 3)
@sig('titan', 'hit', 4)
def _(n, r): return drive(mix((armour('titan', n, r, True), 0), (damp(big(n, r, 2, -5), .7), -2, 3), (weight(n, r, -5, 260, .6), 1), *[(size(take(ROCK, n * 3 + i, r), -6), -13 - 2 * i, r.uniform(40, 90) + 140 * i) for i in range(3)]), 4)


# VIPER, Sidewinder: the hip goes down at once and she slides on it for 0.4 s; the hit comes in the middle of the slide
STROKE = [('scrape/metal_strokes_02', 1.61, .5), ('scrape/metal_strokes_01', 4.36, .66), ('scrape/metal_strokes_02', .47, .46), ('scrape/metal_strokes_02', 2.77, .44)]
def slide(n, r, d, s=-5):
    """Her hip plate is dragged over the floor: one single real stroke of metal on metal, near the pitch it was recorded at, another one far lower as the weight on it, stones underneath.
    Single catches laid over it every few hundredths were heard as a machine that stutters; a disc on concrete rings with a note of its own; the stroke pitched low growls like an animal."""
    m = int(d * SR); fit = lambda x: x if len(x) >= m else stretch(x, m / len(x) + .03, .3, n); one = fit(size(src(*STROKE[n % 4]), max(-1, s + 5))); low = fit(size(src(*STROKE[(n + 1) % 4]), -10)); grit = fit(size(piece('scrape/rock_01', r, 1.0), -5))
    x = mix((tame(one, 11)[:m], 0), (lp(low, 350)[:m], -5), (tame(lp(grit, 2200), 10)[:m], -9)); return shelf(lp(hp(x, 70), 6000), 2400, -2)
@sig('viper', 'charge', 3)
def _(n, r):                                         # she drops on her hip and is already sliding
    T = LEAD['viper']; x = slide(n, r, T + .28); x = x * np.interp(np.arange(len(x)) / SR, [0, .06, T, T + .15, T + .28], [0, .6, 1, .9, 0]); return mix((x, 1, 20), (damp(own('viper', n, r, 0, -4), .2), -5, 18), (spent(size(src(f'pneumatic/exhaust_vent_0{n + 2}'), 2), .07), -8))
@sig('viper', 'release', 3)
def _(n, r): x = slide(n + 1, r, .95, -6); return mix((fade(x * np.exp(-np.arange(len(x)) / SR / .5), .004, .3), 0), (spent(size(src(f'pneumatic/hose_coupler_0{n + 2}'), -6), .08), -14))
@sig('viper', 'hit', 4)
def _(n, r): return dip(mix((armour('viper', n, r, True), 0), (damp(hue(size(take(SOLID, n, r, 1), -7), r), .25), -5), (damp(lp(size(take(['impact/hollow_thud_02', 'impact/pipe_fist_02', 'impact/hollow_thud_03'], n, r), 0), 600), .3), -3)), -4, 4200)


# ECHO, Rebound: heel springs load and let go, body turns over in the air, sole hits with its pressure ring
SPRING = [('spring/release_01', .6, .35)] + [f'spring/scissor_spring_0{i}' for i in range(1, 6)] + [('x/screen_door_spring', 1.5, .4), ('x/screen_door_spring', 3.3, .4)]
@sig('echo', 'charge', 3)
def _(n, r):                                         # heel springs are wound down tooth by tooth, polymer creaks, then the jump at 0.1 s and air rushing past
    T = LEAD['echo']; turn = mix(*[(size(src(f'sweep/stick_0{(n + i) % 3 + 1}'), 1 - i), -3 * (1 - i), 110 + 130 * i) for i in range(2)])
    return mix((rise(size(piece(f'ratchet/coaster_lift_0{n % 2 + 1}', r, .3), -3), .12, .4), -3), (size(take(SPRING, n, r), -3), 3, 95), (damp(size(take(P['echo'][0], n, r), -2), .12), -5, 90), (fade(turn[:int(T * 1.2 * SR)], 0, .1), -4))
@sig('echo', 'release', 3)
def _(n, r): return mix((size(src(f'sweep/stick_0{3 - n % 2}'), 1 + n), 0), (size(take(SPRING, n + 3, r), -4), 2), (damp(size(take(P['echo'][0], n + 2, r), 0), .12), -6))
@sig('echo', 'hit', 4)
def _(n, r): return mix((armour('echo', n, r, True), 0), (damp(hue(size(take(PANEL, n, r), -1), r), .16), -3), (damp(lp(size(src(['x/plastic_bin', 'impact/plastic_drum_04', 'impact/plastic_drum_01', 'impact/plastic_drum_02'][n], *((.195, .4) if n == 0 else ())), 6), 1200), .1), -8), (damp(lp(big(n, r, 0, 0), 900), .6), 0), (spent(size(src('pneumatic/air_burst_02', .03 + .1 * n, .4), 0), .06), -8, 2), (size(take(SPRING, n + 1, r), -3), 1, r.uniform(20, 45)), (damp(size(take(SPRING, n + 4, r), -10), .4), -9, r.uniform(140, 220)))


# FROST, Cold Snap: valves open, ice grows along the floor, shatters on the target
FLOE = P['frost'][1]
@sig('frost', 'charge', 3)
def _(n, r):
    T = LEAD['frost']; return mix((shelf(rise(size(piece(['steam/hiss_04', 'steam/hiss_01', 'steam/hiss_02'][n], r, .6), -4), T, .6), 4000, -8), 0), (size(piece('ice/crack_06', r, .4), -4)[:int(.35 * SR)], -3, 70), (damp(size(src('mechanism/lead_screw_vise_02', .1, .3), -9 + n), .3), -4), (damp(size(src('impact/lid_ring_03'), -9 - n), .25), -9, 25))
@sig('frost', 'release', 3)
def _(n, r): return mix((fade(size(src(['steam/burst_06', 'steam/burst_08', 'steam/burst_02'][n], .02, .8), -5), .002, .5), -9), (size(take(FLOE, n * 2, r), -2), 0), (damp(own('frost', n, r, 0, -3), .3), -5))
@sig('frost', 'wave', 3)
def _(n, r):                                         # floor ice grows in jumps towards the target
    T = TRAVEL['frost']; y = np.zeros(int((T + .5) * SR)); t = 0; i = 0
    while t < T:
        x = level(damp(size(take(FLOE, n * 3 + i, r), r.uniform(-5, 1)), .45, .1), -18 + r.uniform(-4, 0) - 3 * abs(t / T - .4)); a = int(t * SR); m = min(len(x), len(y) - a); y[a:a + m] += x[:m]; t += r.uniform(.045, .12); i += 1
    return fade(mix((tame(y, 11), 0), (fade(size(piece('ice/break_02', r, .8), -7), .01, .3), -5, 30), (fade(size(piece('steam/hiss_04', r, .9), -6), .02, .3), -14)), .002, .3)
@sig('frost', 'hit', 4)
def _(n, r):
    shatter = mix((size(src(f'ice/smash_0{[1, 5, 4, 3][n]}'), -7), 0), (size(take(FLOE, n + 2, r), -8), 0, r.uniform(0, 12)), (damp(size(piece('x/vase_1', r, .4, .45, 1.6), -8), .4), -6, 12))
    fall = mix((hp(many(ICICLE, n * 2 + 1, r, 8 + n % 3, 850, 1, .6, 1.1, 10000), 500), 0), (damp(size(take(FLOE, n + 1, r), -9), .3), -4, r.uniform(120, 260)))          # single splinters, never a steady trickle
    return drive(mix((armour('frost', n, r, True), 0), (damp(lp(big(n, r, 0, -2), 1500), .3), -5), (weight(n, r, -3, 300), -3), (tame(shatter, 11), 2, r.uniform(8, 25)), (tame(fade(fall, .003), 11), -7, 130)), 3)


# ANUBIS, Gravity Well: the bronze body is brought to resonance as a gong is, stroke by stroke, then everything lands at once
def scales(n, r, k=6): return many(['impact/brake_disc_01', ('debris/scrap_rattle_03', 0, .3), 'debris/ringing_clicks_02', 'impact/brake_disc_02', 'debris/ringing_clicks_08', 'impact/brake_drum_hung_02'], n, r, k, 190, -12, .22, 1.2, 4500)
@sig('anubis', 'charge', 3)
def _(n, r):
    T = LEAD['anubis']; return mix((rise(size(src('bell/gong_03', 1.1 + .45 * n, .9), -4 + n), T, 1.4), 0), (rise(size(piece('percussion/bassdrum_rub10_01', r, .7, .2, 2.6), 0), T), 0), (rise(lp(size(piece('scrape/gong_01', r, .7, .8, 5.5), -10), 1500), T), -8), (rise(scales(n, r), T, 1), -10))
@sig('anubis', 'release', 3)
def _(n, r): return mix((damp(own('anubis', n, r, 0, -12), .9, .35), 0), (scales(n + 1, r), -6, 15), (fade(size(piece('debris/rocks_bag_01', r, .5), -6), .05, .3), -10), (damp(src(f'impact/pipe_fist_0{n + 1}'), .6), 0, 5), (damp(size(src(['bell/gong_01', 'bell/gong_sabi_01', 'bell/gong_sabi_02'][n], None, 1.3), -9), .7, .6), -11))
@sig('anubis', 'hit', 4)
def _(n, r): return drive(mix((damp(big(n, r, 1, -2), .4), -8), (armour('anubis', n, r, True), 2, 1), (damp(own('anubis', n, r, 2, -10), 2.5, .2), 0, 1), (damp(size(src(['bell/gong_sabi_02', 'impact/lid_ring_02', 'bell/gong_sabi_01', 'bell/hiroshima_peace_01'][n], None, 1.2), -8), 1.6, .3), -2, 2), (src(f'impact/pipe_fist_0{n + 1}', None, .8), -6), (scales(n * 2, r, 4), -10, r.uniform(35, 60))), 3)


# BRASS, Boiler Punch: valve gear, steam, crosshead slams home
@sig('brass', 'charge', 3)
def _(n, r):                                         # valve gear turns over, the cylinder fills with a low breath, crosshead reaches its lock. The iron leads, steam is only the air behind it
    T = LEAD['brass']; return mix((rise(lp(size(piece('pneumatic/suction_vent_01', r, .6), -11), 1500), T, .7), -4), (damp(hue(size(src(['gear/column_shift_01', 'mechanism/drawer_01', 'ratchet/hoist_pawl_01'][n]), [-6, -8, -11][n]), r), .4), -2), (rise(lp(size(piece('steam/burst_06', r, .7), -11), 1300), T), -6), (damp(size(src(['mechanism/toolcase_02', 'mechanism/toolcase_01', 'ratchet/hoist_pawl_02'][n]), -5 - 2 * n), .3), -5, r.uniform(180, 250)), (damp(hue(size(src('gear/column_shift_02'), [-10, -7, -4][n]), r), .35), -4, 1000 * T - 220))
@sig('brass', 'release', 3)
def _(n, r): return mix((damp(lp(size(src(['steam/burst_01', 'steam/burst_05', 'steam/burst_02'][n], 0, 1.0), -12), 1400), 1.6, .1), -3), (lp(size(src(f'pneumatic/exhaust_vent_0{5 + n}'), -11), 1800), -5), (damp(own('brass', n, r, 0, -5), .4), 0), (damp(size(take(P['brass'][1], n, r), -5), .5), -4))
@sig('brass', 'hit', 4)
def _(n, r): return drive(mix((damp(big(n, r, 0, -3), .6), 0), (armour('brass', n, r, True), 0, 1), (damp(size(take(SOLID, n, r), -11), .4), -7, r.uniform(20, 32)), (weight(n, r, -4, 260, .6), 0), (spent(size(piece(['steam/burst_01', 'steam/burst_02', 'steam/hiss_01', 'steam/burst_06'][n], r, 1.0), -6), r.uniform(.16, .3)), -5, 25)), 4)


# ONYX, Rift Claw: furnace breathes, three claws rip through plate one after the other, the furnace fire behind them
TOOTH = [f'scrape/on_stone_0{k}' for k in (1, 3, 5, 2, 4)] + [('scrape/metal_strokes_01', q, .2) for q in (.84, 2.8, 4.6)] + [('tear/can_crunch_09', 1.19, .2), ('tear/can_crunch_03', None, .2), ('tear/can_crunch_08', .5, .18), ('tear/can_crunch_01', None, .2)]
def rip(n, r, d, s):
    """One claw goes through 4 mm plate: it bites, catches and tears on, catch after catch, faster and faster, until the edge snaps free. Then nothing: the gap makes the next one count."""
    y = np.zeros(int((d + .15) * SR)); t = 0; i = 0
    while t < d - .012:
        x = level(fade(size(take(TOOTH, n * 3 + i, r), -7 + s + r.uniform(-2, 2)), .001, .03)[:int(r.uniform(.04, .08) * SR)], -18 + r.uniform(-3, 1) + 3 * t / d); a = int(t * SR); m = min(len(x), len(y) - a); y[a:a + m] += fade(x, 0, .015)[:m]; t += r.uniform(.022, .045) * (1.2 - .6 * t / d); i += 1
    sheet = tame(size(src(*[('impact/car_crash_01', 1.33, .3), ('impact/dumpster_01', .02, .3), ('impact/sheet_change_01', .05, .3), ('chain/smash_hall_01', .15, .3)][n % 4]), -8 + s), 9)[:int(d * SR)]
    return mix((damp(hue(size(take(P['onyx'][0], n, r), -9 + s), r), .16), 0), (dip(lp(tame(y, 10), 7500), -4, 4300), 4, 3), (fade(lp(sheet, 3000), .002, .02), -5, 3), (damp(hue(size(take(SOLID, n + 3, r), -10 + s), r), .14), 0, 1000 * d))
def flame(n, r, d, s=0):
    """Open burner fire: a thump when the gas catches, then the flame stands and flutters. Real torch and forge, no hiss."""
    f = stretch(size(src('steam/torch_flow_01', .05, .8), -4 + s), d / .8 + .3, .2, n)[:int(d * SR)]; g = lp(size(piece('fire/furnace_roar_01', r, .9), 5), 1500); g = stretch(g, d * SR / len(g) + .1, .2, n)[:int(d * SR)]
    return mix((spent(size(src(f'fire/torch_ignition_0{1 + n % 3}'), -4 + s), .12), 1), (lp(f, 3500), 0), (g, 0))
@sig('onyx', 'charge', 3)
def _(n, r):                                         # the furnace door opens: gas catches, bellows, coals; the claws spread and lock
    T = LEAD['onyx']; return mix((rise(flame(n, r, T), T, .6), 2), (spent(size(src(f'fire/forge_ignition_0{n + 1}', None, .5), 1), .16), 0, 15), (rise(size(piece('fire/coal_01', r, .5), -4), T), -6), *[(click(P['onyx'][2], n + i, r, -11, .16), -7, 90 + 60 * i + r.uniform(-14, 14)) for i in range(3)], (damp(size(src('impact/disk_bang_02'), -10 + n), .2), -8))
@sig('onyx', 'release', 3)
def _(n, r): return mix((size(src(['sweep/blade_01', 'sweep/stick_03', 'sweep/stick_01'][n]), [-3, -6, -4][n]), 0), (fade(flame(n + 1, r, .7), .004, .4), 1))
@sig('onyx', 'hit', 4)
def _(n, r):
    t = [0, r.uniform(235, 265), r.uniform(500, 560)]; cuts = mix(*[(rip(n * 3 + i, r, d, -i), -.7 * i, t[i]) for i, d in enumerate((r.uniform(.1, .13), r.uniform(.11, .14), r.uniform(.17, .22)))])   # apart enough to be counted
    return drive(mix((damp(hue(size(take(P['onyx'][0], n, r), -11), r), .35), 0), (damp(lp(big(n, r, 0, -3), 700), .3), 0), (cuts, 3, 2), (fade(flame(n, r, 1.3, -2), .01, .7), -14, 20)), 3)
