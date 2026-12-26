#!/usr/bin/env python3
"""make_hits.py: the ordinary hits of the final mix, from ../../library and ../../design/impacts/sources, into mix/clips/mix/hit (flac, 48 kHz mono).
Why: a jab had an edge and a plate but no weight (impact.weight began at energy .45, a jab has .3), four of the nine fists were the same hollow
knock, and a guarded blow was a short hit. What each clip is made of: mix/clips/hit.json. Uses the bench of design/impacts/tools; no oscillator."""
import json, os, sys
me = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, me + '/../../design/impacts/tools')
import numpy as np, soundfile as sf, zlib
import kit
from kit import *
from recipes import C, SOLID, PANEL, LOW, HUGE, hue, take, spill
from armour import P, many, bounce, row, ICICLE
OUT = me + '/../clips/mix/hit'; os.makedirs(OUT, exist_ok=True); M = {}
def clip(name, n):
    def add(f): M[name] = (n, f); return f
    return add

def body(x, f0, t, r, push=8, top=520):
    """What a small loudspeaker can still show of a heavy body: the low blow is overdriven, so that its overtones (2, 3, 4 x f0) carry the weight."""
    x = lp(hp(x, f0 * .55, 2), top, 2); x = bell(bell(x, f0, 7, 1.6), f0 * 2.1, 4, 1.4); x = drive(x, push + 6); x = shelf(x, 190, 11); x = damp(lp(x, 1500), t, .35, 0); return hp(x, 38)

# The fist: a hard knuckle row on plate. No hollow thuds any more. Twelve takes, each from its own pair of recordings.
EDGE = ['impact/steel_on_steel_01', 'impact/pipe_slap_01', 'impact/sheet_hit_02', 'foot/metal_step_01', 'impact/steel_on_steel_04', 'impact/disk_bang_04', 'impact/sheet_hit_06', 'impact/thud_metallic_01', 'impact/steel_on_steel_07', 'impact/box_hit_04', 'impact/sheet_hit_04', 'impact/disk_bang_01']
PRESS = ['impact/car_door_02', 'impact/gate_close_02', 'impact/dumpster_01', 'impact/car_door_03', 'impact/crane_bang_01', 'impact/box_hit_01', 'impact/metal_bang_01']
@clip('fist', 12)
def _(n, r):
    a = damp(hue(size(src(EDGE[n]), r.uniform(-9, -4)), r), r.uniform(.09, .15), .4); b = damp(hue(size(take(PRESS, n, r), r.uniform(-4, 1)), r), r.uniform(.12, .22), .35)
    y = mix((a, 0), (b, r.uniform(-3, 1), r.uniform(0, 5))); return hp(shelf(bell(drive(y, 4), 3600, -4, .7), 6500, -4), 70)

# The mass behind it. Light: a short push. Heavy: the machine is moved, the floor under it answers.
@clip('push', 9)
def _(n, r):
    f = r.uniform(92, 125); return body(size(take(LOW, n, r), r.uniform(-2, 3)), f, r.uniform(.22, .34), r, 9, 620)
@clip('mass', 9)
def _(n, r):
    f = r.uniform(62, 84); a = body(size(take(LOW, n, r), r.uniform(-5, -1)), f, r.uniform(.5, .8), r, 10, 480); b = body(size(take(HUGE, n, r, 1), r.uniform(-4, 0)), f * r.uniform(1.4, 1.7), .4, r, 6, 700)
    return mix((a, 0), (b, -5, r.uniform(28, 75))) if n % 3 else mix((a, 0), (b, -4, r.uniform(2, 8)))

# A guarded blow: thick forearm plates close (dead, dry, middle range), then the dampers behind them give way and let the pressure go. Nothing rings, nothing falls.
VENT = [1, 2, 8, 6, 5, 7, 3, 4]
@clip('guard', 8)
def _(n, r):
    a = damp(hue(size(take(PRESS, n, r), r.uniform(-1, 3)), r), .085, .2); b = damp(hue(size(take(SOLID, n, r, 2), r.uniform(-12, -8)), r), .07, .5); return drive(bell(hp(lp(mix((a, 0), (b, 0, r.uniform(0, 3))), 3200), 160), 520, 4, 1), 5)
@clip('valve', 8)
def _(n, r):
    x = lp(hp(size(src(f'pneumatic/exhaust_vent_0{VENT[n]}', None, .5), r.uniform(-3, 2)), 600, 4), 5200); rod = damp(size(take(['ratchet/hoist_pawl_02', 'gear/column_shift_01', 'mechanism/drawer_01', 'impact/car_door_03'], n, r), -9 + n % 3), .1)
    return mix((fade(spill(x, .13), .006, .1), 0), (rod, -9, r.uniform(110, 170)))

# The perfect guard: a hard double edge and the blade that slides off, bright and open, over in half a second. The first version was a clean steel note of a second: recognised every time,
# but a listener called it an identical, painful bell. So now no single tone holds more than a small part, eight takes from different bars, and some mass under it.
@clip('parry', 8)
def _(n, r):
    bar = lambda k, s, t: damp(tame(size(src(f'impact/clank_0{[1, 6, 4, 8, 3, 2, 7, 5][(n + k) % 8]}'), s), 30), t, .3); edge = damp(hue(size(take(SOLID, n, r), -4 + r.uniform(-2, 2)), r), .14, .3)
    slide = fade(hp(lp(size(src(['scrape/knife_01', 'scrape/fork_01', 'scrape/disk_01', 'scrape/metal_strokes_01'][n % 4], .05 + .08 * n, .4), -2 + n % 3), 7500), 900), .004, .3); plate = damp(hue(size(take(SOLID, n + 3, r), -9), r), .22, .35)
    return hp(tame(mix((bar(0, -15 + .8 * n, .5), 1), (bar(3, -18 + .7 * (7 - n), .42), -1, r.uniform(14, 34)), (edge, -1), (plate, -1), (body(size(take(LOW + HUGE, n, r, 1), 4), 150, .16, r, 5, 700), -1), (lp(tame(slide, 28), 4200), -11, 14)), 22), 90)

# What the struck machine's body does after the plate: its own structure, every robot another one (contract section 12).
def cabinet(p, s, n, r, t, top): return damp(lp(hue(size(take(p, n, r), s + r.uniform(-1, 1)), r, 2.5), top), t, .4)
HULL = {   # f0 Hz, seconds
    'volt': (98, .34), 'ronin': (128, .2), 'halo': (170, .16), 'titan': (58, .8), 'viper': (150, .2), 'echo': (140, .22), 'frost': (74, .55), 'anubis': (88, .6), 'brass': (66, .75), 'onyx': (52, .5)}
def structure(name, n, r):
    f, t = HULL[name]; low = body(size(take(LOW + HUGE, n, r, 1), r.uniform(-3, 1)), f * r.uniform(.93, 1.07), t, r, 9, max(420, f * 5)); S = lambda *a, **k: size(src(*a), k.get('s', 0)); late = lambda a, b: r.uniform(a, b)
    if name == 'volt':     # steel cabinet: the doors shake, a contactor drops out and pulls in again
        clack = lambda: damp(S(f'airtool/riveter_start_0{[5, 6, 7, 8, 6][n % 5]}', None, .3, s=-7), .12); return mix((low, 0), (cabinet(['impact/box_hit_01', 'impact/box_hit_04', 'impact/box_hit_03', 'impact/dumpster_01'], -5, n, r, .5, 1400), -1, 2), (clack(), -9, late(80, 110)), (clack(), -12, late(150, 210)))
    if name == 'ronin':    # the skirt of steel strips swings and falls back in a run
        return mix((low, -1), (row(P['ronin'][0], n + 3, r, 9, (14, 30), -11, .08, 4200), -3, 30))
    if name == 'halo':     # hollow ceramic over a stiff frame: one dead stony push, then the feathers tremble
        return mix((low, 0), (tame(damp(size(src('x/clay_pot', 0, .5), -9 + n), .14), 10), -2, 1), (many([('x/tile_shatter', .945, .12), ('x/earthen_plate', .445, .12)], n, r, 5, 170, -8, .05, 2, 5000), -13, 60))
    if name == 'titan':    # half a tank: the hull groans on its bearings, rust and scale trickle down
        rust = fade(lp(hp(piece(['debris/rocks_bag_01', 'scrape/rock_01'][n % 2], r, .7), 900), 5500), .05, .45); return mix((low, 1), (cabinet(['impact/crane_bang_01', 'impact/gate_close_01', 'impact/metal_bang_01', 'impact/pile_driver_05'], -8, n, r, .9, 900), -1, 3), (fade(lp(size(piece('stress/ship_hinge_01', r, .5), -8), 1300), .06, .3), -9, late(90, 160)), (rust, -13, late(110, 190)))
    if name == 'viper':    # light tubes: the spine whips, sheet snaps back
        return mix((low, -1), (cabinet(['x/car_hood'], -2, n, r, .25, 2600) if n % 2 else damp(size(src('x/can_bottom_1', 0, .5), -5), .2), -2, 1), (row(['impact/pan_01', 'debris/pots_03', 'impact/pan_02'], n, r, 6, (12, 24), -9, .05, 4500), -10, 40))
    if name == 'echo':     # the coil-overs take the blow, compress and swing back
        sp = damp(size(src('spring/release_01'), -7 + n), .4, .2); up = damp(size(src('spring/release_01'), -2 + n), .22, .1); at = late(20, 38)      # down, back up, and once more, smaller
        return mix((low, 0), (damp(lp(size(take([f'impact/plastic_drum_0{i}' for i in range(1, 7)], n, r), -4), 1100), .24), -1, 1), (lp(sp, 3400), -2, at), (lp(up, 4200), -7, at + late(120, 150)), (lp(size(up, 4), 4500), -14, at + late(235, 275)))
    if name == 'frost':    # a full tank: dull boom, the liquid swashes, crust breaks off
        return mix((low, 1), (cabinet(['impact/barrel_boom_01', 'impact/barrel_boom_02', 'impact/metal_boom_01'], -3, n, r, .6, 800), -2, 2), (tame(hp(many(ICICLE, n, r, 4, 260, 2, .3, 2, 9000), 700), 12), -11, late(60, 120)), (fade(lp(size(src(f'x/slap_water_{n % 5 + 1}'), -8), 700), .02, .2), -9, late(90, 140)))
    if name == 'anubis':   # solid bronze on stone: a dark, short hum, no ring
        return mix((low, 0), (damp(lp(size(take(P['anubis'][0], n, r), -17), 900), 1.0, .4), -1, 1), (damp(lp(size(src('x/stone_drop', None, .5), -6 + n % 3), 900), .2), -6, late(60, 100)))
    if name == 'brass':    # the boiler booms, water hammers in the pipes, a safety valve spits
        return mix((low, 0), (cabinet([f'impact/barrel_drum_0{i}' for i in range(1, 7)], -11, n, r, 1.0, 700), 0, 1), (damp(lp(size(src('x/radiator_tap', 3.9 if n % 2 else 4.3, .4), -9), 1500), .15), -9, late(90, 130)), (fade(lp(hp(size(piece('steam/burst_06', r, .35), 0), 900), 5000), .01, .3), -13, late(120, 180)))
    return mix((low, 2), (damp(lp(size(take(P['onyx'][0], n, r), -19), 800), .7, .4), -1, 1), (fade(lp(size(piece('fire/furnace_roar_01', r, .45), 0), 900), .05, .35), -10, late(50, 90)))      # onyx: a forged block, then the fire inside flares
for k in HULL: M[f'struct_{k}'] = (5, lambda n, r, k=k: structure(k, n, r))

if __name__ == '__main__':
    only = sys.argv[1:]; js = me + '/../clips/hit.json'; made = json.load(open(js)) if only and os.path.exists(js) else {}
    for name, (count, f) in M.items():
        if only and not any(name.startswith(o) for o in only): continue
        for i in range(count):
            kit.USED.clear(); x = f(i, np.random.default_rng(zlib.crc32(f'{name}{i}'.encode()))); assert np.isfinite(x).all(), name; e = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, 'same')); last = len(x) - int(np.argmax(e[::-1] > e.max() * .004)); x = fade(x[:last], 0, .03)
            sf.write(f'{OUT}/{name}_{i + 1}.flac', x / np.abs(x).max() * .7, SR, subtype='PCM_16'); made[f'mix/hit/{name}_{i + 1}'] = sorted(kit.USED)
        P_ = np.abs(np.fft.rfft(level(x), 1 << 17)) ** 2; q = np.fft.rfftfreq(1 << 17, 1 / SR); s = lambda a, b: round(100 * P_[(q >= a) & (q < b)].sum() / P_.sum()); print(f'{name:14s} {count} x  {len(x) / SR:.2f} s   <100 {s(20, 100)}  -200 {s(100, 200)}  -700 {s(200, 700)}  -2.5k {s(700, 2500)}  up {s(2500, 2e4)}')
    json.dump(made, open(js, 'w'), indent=1); print(len(made), 'clips')
