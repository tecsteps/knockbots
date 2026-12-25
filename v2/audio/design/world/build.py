#!/usr/bin/env python3
"""Builds content/clips/world from the recording library and sources/. Deterministic.
usage: build.py [group ...]      groups: ir ui round neon iron earth shrine jungle"""
import json, os, sys
import numpy as np
import dsp
from dsp import *
from rooms import ROOMS, room

ONLY = set(sys.argv[1:]); BED = -23                            # beds: LUFS; one-shots: the packer matches their loudest 50 ms
_ir = {}
def ir(n):
    if n not in _ir:
        keep, dsp._log = dsp._log, None; _ir[n] = room(key=n, **{k: v for k, v in ROOMS[n].items() if k != 'sources'}); dsp._log = keep
    if dsp._log is not None and 'ir:' + n not in dsp._log: dsp._log.append('ir:' + n)
    return _ir[n]
def group(n): return not ONLY or n in ONLY
def clip(name, x, mono=False): f = save(name, x, mono); print(f'{name:28s} {sec(x):6.2f} s {"mono" if mono else "st  "} {lufs(x):6.1f} LUFS  peak {peak(x):5.1f}', flush=True)
def bed(name, x, mono=False, level=BED): clip(name, loud(x, level), mono)
# Wide beds are stored in mono and played twice, left and right, at different places: at these bitrates Opus lets the treble of a wide stereo
# texture pump by 10 dB (measured), and in mono it does not.
def shot(name, x, i=0.001, o=0.05, mono=True, top=-3): clip(name, norm(fade(x, i, o), top), mono)
def low(x, db, f=130): return shelf(hp(x, 34), f, db, high=False)      # beds leave the bottom to the impacts
def cut(p, a, b, i=0.004, o=0.05): return fade(load(p, a, b), i, o)
def unit(x): return x / np.abs(x).max()


if group('ir'):
    for n in ROOMS:
        start('ir/' + n); x = ir(n); dsp._log += ROOMS[n]['sources']; clip('ir/' + n, x * 0.7 / np.abs(x).max())

# ------------------------------------------------------------------------------------------------ menu
# One control desk of the arena crew: detents, latches, a clamp and an air valve. All are small real mechanisms,
# treble trimmed above 9 kHz because a menu is heard a thousand times.
if group('ui'):
    soft = lambda x, f=8500: lp(hp(x, 70), f); small = Shared(lambda: fade(load('space/tunnel_clap_04', .012, .5), .0005, .4)); small_ = lambda: small() / np.sqrt((small() ** 2).sum(0).mean())
    panel = Shared(lambda: fade(lp(load('mechanism/toolcase_01', .2, .52), 3500), .001, .3))              # the sheet-metal desk all of this is mounted in: every part rings a little through it
    desk = lambda x, wet=.35, tail=.16: conv(x, panel(), wet, 1, tail); T = lambda n, a=0, b=None: load(n, a, b)
    def ui(name, x, i=0, o=.08): start_at = int(np.argmax(np.abs(x).max(1) > np.abs(x).max() * .12)); shot('ui/' + name, conv(fade(x[max(0, start_at - 48):], i, o), small_(), .16, 1, .32), 0, .3)      # a trace of a small tiled room, so that no tail ends on a cut
    # Moving the choice: six clicks of one and the same torque wrench. Values: six clicks of one ratchet screwdriver.
    for k in range(1, 7): start(f'ui/detent_{k}'); ui(f'detent_{k}', desk(soft(speed(strike(load(f'ratchet/wrench_click_{k + 6:02d}'))[:int(.16 * SR)], -6), 5000)))
    for k in range(1, 7): start(f'ui/pawl_{k}'); ui(f'pawl_{k}', desk(soft(speed(strike(load(f'ratchet/drill_click_{k:02d}'))[:int(.11 * SR)], -6), 4200), .3, .1), o=.06)
    # A lever leaves one notch and falls into the next. Tabs only.
    for k, (p, q, st, gap) in enumerate([('mechanism/shutter_02', 'mechanism/lock_08', -6, .07), ('mechanism/lock_09', 'mechanism/lock_11', -7, .078), ('mechanism/shutter_04', 'mechanism/lead_screw_vise_02', -10, .064), ('mechanism/shutter_06', 'mechanism/drill_mode_lever_01', -7, .072)], 1):
        start(f'ui/selector_{k}'); a = soft(speed(load(p, 0, .16), st + 2), 4500); b = soft(dull(speed(load(q, 0, .26), st), 6), 4200); ui(f'selector_{k}', mix([(0, norm(a, -7), -6), (gap, norm(b, -7), 0), (gap, norm(lp(load(f'impact/hollow_thud_0{k}', 0, .22), 700), -7), -9)]), o=.12)
    # Confirm: a latch snaps shut, metal on metal, with the desk under it.
    for k, (p, st) in enumerate([('mechanism/lock_12', -1), ('mechanism/lock_10', -1), ('mechanism/lock_07', 0), ('mechanism/toolcase_01', -3)], 1):
        start(f'ui/latch_{k}'); ui(f'latch_{k}', shelf(bell(lp(strike(speed(load(p, *((.17, .5) if 'tool' in p else (0, .34))), st - 2), under=5), 5500), 2800, -5, .8), 2000, -4), o=.22)
    for k, (p, st) in enumerate([('impact/hollow_thud_01', -3), ('impact/hollow_thud_02', -4), ('impact/hollow_thud_03', -3), ('impact/hollow_thud_04', -5)], 1):
        start(f'ui/body_{k}'); ui(f'body_{k}', lp(speed(load(p, 0, .25), st), 900), o=.12)
    # Back is the opposite movement: something is let go. A slide runs out and ends in felt: nothing snaps, no metal above 2.5 kHz.
    for k, (p, a, b, st, th) in enumerate([('mechanism/drawer_01', .02, .34, -5, 4), ('debris/toolbox_02', .68, 1.02, -3, 2), ('mechanism/drawer_01', .12, .44, -8, 3), ('debris/toolbox_02', 2.06, 2.34, -4, 1)], 1):
        start(f'ui/release_{k}'); x = lp(hp(speed(load(p, a, b), st), 160), 2300); n = len(x); x = unit(x) * np.linspace(1, 0, n)[:, None] ** 1.4; ui(f'release_{k}', mix([(0, x, 0), (n / SR * .55, unit(lp(load(f'impact/hollow_thud_0{th}', 0, .2), 420)), -4)]), .012, .1)
    # Choosing a machine: a heavy gear lever goes home, with the body of the desk under it. No loose sheet metal.
    for k, (p, a, b, st, t) in enumerate([('gear/column_shift_02', 0, .37, -4, 'impact/thump_low_07'), ('gear/column_shift_01', .45, .73, -5, 'impact/thump_low_09'), ('impact/thud_metallic_01', 0, .3, -4, 'impact/thump_low_08'), ('mechanism/toolcase_02', .03, .4, -4, 'impact/thump_low_06')], 1):
        start(f'ui/choose_{k}'); ui(f'choose_{k}', mix([(0, bell(lp(dull(speed(load(p, a, b), st), 5), 5000), 3200, -5, .7), 0), (0, lp(load(t, 0, .4), 500), -10), (0, lp(speed(load(f'impact/hollow_thud_0{k}', 0, .25), k - 2), 900), -6)]), o=.2)
    for k, (p, a, b, st, low_db) in enumerate([('mechanism/toolcase_01', .17, .6, -2, -4), ('mechanism/toolcase_02', .03, .6, -2, -4), ('impact/door_slam_02', 0, .5, -5, -2)], 1):
        start(f'ui/clamp_{k}'); x = fade(speed(load(p, a, b), st), 0, .3); ui(f'clamp_{k}', soft(mix([(0, shelf(x, 2500, -5), 0), (.004, lp(load('impact/gate_close_01', 0, .4), 700), low_db)])), o=.2)
    for k, (p, a, b) in enumerate([('pneumatic/exhaust_vent_09', 0, .45), ('pneumatic/hose_coupler_01', 0, .25), ('pneumatic/exhaust_vent_05', 0, .17)], 1):
        start(f'ui/valve_{k}'); shot(f'ui/valve_{k}', lp(hp(load(p, a, b), 180), 7500), .004, .1)
    toggle = Shared(lambda: load('mechanism/toggle_switch_01')); on = lambda i: events(toggle(), 14, .15, .3)[i]
    for k, (i, st) in enumerate([(0, -5), (1, -6)], 1): start(f'ui/switch_on_{k}'); ui(f'switch_on_{k}', desk(soft(speed(on(i), st), 5000), .22, .2), o=.2)
    for k, (i, st) in enumerate([(-1, -9), (0, -11)], 1): start(f'ui/switch_off_{k}'); ui(f'switch_off_{k}', desk(soft(speed(on(i), st), 2900), .22, .2), o=.2)      # the same switch, darker: off is less than on
    for k, (p, st) in enumerate([('mechanism/lock_07', -5), ('mechanism/lock_10', -8), ('impact/thud_metallic_01', -6)], 1):                          # a lever against its stop, twice: no click-through, no ring
        start(f'ui/blocked_{k}'); a = unit(strike(lp(speed(load(p, 0, .16), st), 1900), under=6)); ui(f'blocked_{k}', mix([(0, a, 0), (.105, lp(a, 1300), -3)]), o=.06)
    for k, (p, a, b, st) in enumerate([('mechanism/drawer_01', 0, .42, -2), ('debris/toolbox_02', .06, 1.0, 2), ('debris/toolbox_02', 2.0, 2.52, -1)], 1): start(f'ui/drawer_out_{k}'); ui(f'drawer_out_{k}', shelf(lp(speed(load(p, a, b), st - 2), 3200), 1500, -5), .02, .16)
    for k, (a, b, p, t) in enumerate([(.03, .2, 'mechanism/lock_12', 2), (.12, .3, 'mechanism/lock_10', 4), (.06, .26, 'debris/toolbox_02', 3)], 1):
        start(f'ui/drawer_in_{k}'); d = load('mechanism/drawer_01', a, b)[::-1]; end = load(p, *((2.65, 3.2) if 'box' in p else (0, .3))); ui(f'drawer_in_{k}', soft(mix([(0, fade(unit(d), .002, .03), -7), (b - a - .05, unit(end), 0), (b - a - .05, unit(lp(load(f'impact/hollow_thud_0{t}', 0, .25), 900)), -5)]), 5000), o=.14)
    # Pause: the main contactor opens and the air leaves. Resume: the lever goes in and the big drive pulls away.
    for k, (c, v, st) in enumerate([(('electric/lamps_power_up_01', 1.08, 1.5), ('pneumatic/exhaust_vent_09', 0, .5), -3), (('impact/thud_metallic_01', 0, .3), ('pneumatic/air_burst_02', .02, .6), -4), (('mechanism/toolcase_02', .03, .5), ('pneumatic/exhaust_vent_07', 0, .18), -5)], 1):
        start(f'ui/power_off_{k}'); ui(f'power_off_{k}', mix([(0, unit(strike(lp(speed(load(*c), st), 6000 if k == 1 else 3500), under=6)), 0), (0, unit(lp(load(f'impact/thump_low_0{6 + k}', 0, .5), 400)), -8), (.05, unit(lp(speed(load(*v), -5), 4500)), -12)]), o=.3)
    for k, (g, m, st) in enumerate([(('gear/column_shift_02', 0, .37), ('motor/crane_travel_01', 0, .5), -2), (('gear/column_shift_01', .45, .73), ('motor/gantry_move_04', 1.34, 2.0), -4), (('mechanism/drill_mode_lever_01', 0, .29), ('motor/gantry_move_03', 0, .65), -5)], 1):
        start(f'ui/power_on_{k}'); m = lp(speed(load(*m), st), 2400); ui(f'power_on_{k}', mix([(0, unit(lp(speed(load(*g), -3), 5500)), 0), (.09, unit(m) * np.linspace(.5, 1, len(m))[:, None], -12)]), o=.4)

# ----------------------------------------------------------------------------------- start, clock, end of a round
if group('round'):
    # The mains contactor of the hall: a big relay throws over in a steel cabinet. Four different ones.
    for k, (p, a, b, st, q) in enumerate([('electric/lamps_power_up_01', 1.08, 1.62, 0, 'gear/column_shift_01'), ('src/bridge_door', 17.66, 18.3, 1, 'mechanism/lead_screw_vise_02'), ('impact/thud_metallic_01', 0, .31, -2, 'mechanism/lock_11'), ('mechanism/toolcase_02', .03, .7, -6, 'gear/column_shift_02')], 1):
        start(f'round/contactor_{k}'); shot(f'round/contactor_{k}', dull(mix([(0, unit(strike(lp(speed(load(p, a, b), st), 11000), under=6)), 0), (.004, unit(speed(load(q, *((.45, .73) if '_01' in q and 'gear' in q else (0, .35))), -5)), -9)]), 5, 18), .001, .25)
    start('round/lamps_hum'); h = lp(load('electric/lamps_power_up_01', 2.0, 4.8), 5000); clip('round/lamps_hum', norm(fade(h, .5, 1.4), -6), True)
    # Ready: a winch pulls the barrier up against its spring, notch by notch and ever faster. The start lets go of it. A chain hoist, a torque wrench and a hoist brake.
    P = [[('ratchet/hoist_pawl_02', .02, -6), ('ratchet/hoist_pawl_02', .11, -7), ('ratchet/hoist_pawl_02', .4, -5)], [('ratchet/wrench_click_10', 0, -13), ('ratchet/wrench_click_12', 0, -13), ('ratchet/wrench_click_09', 0, -12)], [('ratchet/hoist_pawl_01', .24, -9), ('ratchet/hoist_pawl_01', .32, -10), ('gear/column_shift_01', .45, -3)]]
    for k, seed in enumerate(('w1', 'w2', 'w3'), 1):
        start(f'round/winch_{k}'); r = rng(seed); pawl = [lp(speed(load(p, a, a + .22), st), 6000) for p, a, st in P[k - 1]]; pawl = [fade(unit(x), .001, .1) for x in pawl]
        at, gap, parts = 0., .46, []
        for i in range(9): parts += [(at, pawl[int(r.integers(3))], -7 + .8 * i + r.uniform(-1, 1)), (at, lp(speed(load(f'impact/hollow_thud_0{1 + k}', 0, .25), -5 + i * .35), 700), -11 + .8 * i)]; at += gap * r.uniform(.94, 1.06); gap *= .87
        drive = lp(speed(load(['motor/crane_travel_02', 'motor/gantry_move_04', 'motor/crane_travel_01'][k - 1], *[(.1, 3.4), (1.5, 4.4), (.3, 4)][k - 1]), -5), 900); drive = drive if sec(drive) > at + .1 else stretch(drive, at + .2, seed); shot(f'round/winch_{k}', mix(parts + [(0, fade(unit(drive)[:int((at + .1) * SR)], .4, .12), -20)]), .001, .12)
    # The barrier drops: a gate slams, its latch bites. Steel halls only; the shrine and the ruin have their own. Four different gates.
    for k, (g, st, m, l) in enumerate([(('impact/gate_close_02', 0, None), -1, 'impact/thump_low_01', 'impact/steel_on_steel_04'), (('impact/gate_close_03', 0, None), 0, 'impact/thump_low_03', 'impact/steel_on_steel_06'), (('src/bridge_door', 41.35, 42.6), -4, 'impact/thump_low_05', 'impact/steel_on_steel_03'), (('src/bridge_door', .22, 1.5), -5, 'impact/pipe_fist_02', 'impact/steel_on_steel_08')], 1):
        start(f'round/barrier_{k}'); shot(f'round/barrier_{k}', mix([(0, unit(strike(speed(load(*g), st), under=6)), 0), (0, unit(load('impact/metal_boom_01' if k < 3 else 'impact/tank_machine_05', 0, 1.2)), -7), (0, unit(load(m)), -6), (0, unit(strike(load(l), under=6)), -2), (.055, unit(load('impact/steel_bundle_01' if k % 2 else 'impact/angle_iron_01', 0, .4)), -18)]), .0005, .4)
    for k, (a, b, st) in enumerate([(.1, 1.7, -1), (0, 1.5, 0), (.1, 1.6, 1)], 1):
        p = ['pneumatic/air_brake_01', 'pneumatic/air_brake_04', 'pneumatic/air_brake_01'][k - 1]; start(f'round/air_dump_{k}'); shot(f'round/air_dump_{k}', bell(lp(speed(load(p, a, b), st), 8500, 1), 5500, -4, .8), .012, 1.0)
    for k, a in enumerate([1.33, 2.33, 3.33, 4.33, 5.335, 6.335], 1):               # six seconds of a town-hall clock
        start(f'round/tick_{k}'); x = strike(hp(load('gear/tower_clock_01', a - .06, a + .5), 55), .0005, .2, 4); shot(f'round/tick_{k}', lp(x[:int(.32 * SR)], 9000), .0005, .22)
    for k, (p, a, st) in enumerate([('ratchet/hoist_pawl_02', .02, -5), ('ratchet/hoist_pawl_01', .24, -6), ('ratchet/wrench_click_12', 0, -9)], 1):
        start(f'round/pawl_{k}'); shot(f'round/pawl_{k}', lp(speed(load(p, a, .5), st), 6500), .001, .1)
    # The knock-out as the building feels it. The blow itself is ko.hit of the impacts track, the body of the hit belongs to the arena; this is the ground under all of them:
    # a howitzer, a tank gun, a sonic boom and a falling weight, each with its own ground.
    for k, (b, st, c, cs, m, ms) in enumerate([(('blast/howitzer_03',), -4, 'impact/concrete_slam_01', 0, 'impact/pipe_fist_01', -2), (('blast/tank_cannon_02', 0, 1.6), -5, 'impact/concrete_slam_02', -2, 'impact/thump_low_12', 0), (('blast/sonic_boom_01', .7, 1.5), 3, 'impact/car_crash_01', -6, 'impact/thump_low_13', -1), (('impact/crane_bang_01', 0, 1.3), -5, 'impact/thump_low_14', -2, 'impact/pipe_fist_03', -4)], 1):
        start(f'round/ko_body_{k}'); shot(f'round/ko_body_{k}', lp(dull(mix([(0, unit(strike(speed(load(*b), st), under=6)), -1), (0, unit(strike(speed(load(c, 0, 1.6), cs), under=6)), 0), (.002, unit(strike(speed(load(m), ms))), -3)]), 6, 18), 6500, 1), .0005, .6)
    for k, (p, a, b, st) in enumerate([('blast/tank_cannon_02', .1, 3.3, -4), ('thunder/roll_02', .3, 4.2, -5), ('blast/sonic_boom_01', .76, 3.8, 0), ('thunder/roll_03', 1, 5, -4)], 1):
        start(f'round/ko_far_{k}'); shot(f'round/ko_far_{k}', lp(speed(load(p, a, b), st), 1100), .02, 1.8)
    for k, (p, a, b, st) in enumerate([('fan/ventilation_stop_01', 0, 3.6, -3), ('fan/ventilation_stop_01', .5, 3.6, -7)], 1): start(f'round/power_down_{k}'); v = bell(load(p, a, b), 5550, -14, 8); shot(f'round/power_down_{k}', dull(lp(speed(v, st), 6000), 5), .05, 2.6)      # 4.67 kHz was the bearing of the fan

# -------------------------------------------------------------------------------------------- Neon Heights
if group('neon'):
    R = 'neon_heights'
    start('neon/city'); a = settle(ride(lp(load('ambience/roof_city_night_01'), 1700, 3), .35), 5); b = duo(lp(load('city/night_street_02'), 1600, 1), 26, 'nc'); bed('neon/city', low(mix([(0, stretch(a, 26, 'city'), 0), (0, b, -5)]), -5), True)
    start('neon/rain'); n = 17
    x = mix([(0, loud(duo(load('rain/steady_01'), n, 'r1'), -23), 0), (0, loud(duo(load('rain/loop_01'), n, 'r2'), -23), -4), (0, loud(stretch(load('ambience/rain_tin_roof_01'), n, 'r3'), -23), -9), (0, loud(stretch(load('ambience/tokyo_rain_drain_01'), n, 'r4'), -23), -9)])
    bed('neon/rain', shelf(tame(hp(x, 90), 12), 7000, -3), True)
    start('neon/vent'); bed('neon/vent', stretch(ride(hp(load('src/roof_vent', 0, 40), 45)), 12, 'vent'), True)
    start('neon/sign'); x = mix([(0, settle(ride(load('src/transformer', 4, 20)), 8), 0), (0, stretch(hp(load('electric/hum_buzz_01', .3, 3.7), 300), 16, 'sb', 1.6, .3), -3)]); bed('neon/sign', bp(x, 80, 6000, 1), True)
    d = sorted(events(hp(load('ambience/tokyo_rain_pipe_01'), 250), 12, .06, .25), key=lambda e: -np.abs(e).max())[:5]
    for k, x in enumerate(d, 1): start(f'neon/drip_{k}'); dsp._log.append('ambience/tokyo_rain_pipe_01'); shot(f'neon/drip_{k}', conv(x, ir(R), .5, 1, .6), .001, .3)
    for k, (p, st) in enumerate([('impact/hung_metal_09', -4), ('impact/oil_tank_parts_04', -3), ('impact/pipe_slap_01', -5), ('impact/hung_metal_07', -5), ('impact/lid_ring_01', -7), ('impact/cemetery_gate_02', -4)], 1):    # the sign scaffold moves in the wind
        start(f'neon/scaffold_{k}'); shot(f'neon/scaffold_{k}', far(speed(load(p, 0, 1.6), st), 35, ir(R), .8), .003, 1.2)
    # A tube strikes, holds and drops out: the hum of a real sign in pieces; the last piece dies away with the glass, and the starter ticks.
    for k, seed in enumerate(('fl1', 'fl2', 'fl3', 'fl4'), 1):
        start(f'neon/flicker_{k}'); z = load('electric/hum_buzz_01', .3 + .25 * k, 3.4); w = load('electric/crackle_01', .15 * k, .15 * k + .6); r = rng(seed); y = []; n = 3 + k % 3
        for i in range(n): t = r.uniform(.05, .3); a = int(r.uniform(0, sec(z) - .7) * SR); y += [fade(z[a:a + int(t * SR)], .002, .02), np.zeros((int(r.uniform(.03, .17) * SR), 2))]
        e = z[int(.4 * SR):int(1.1 * SR)]; y = np.concatenate(y + [fade(e * np.exp(-np.arange(len(e)) / (.11 * SR))[:, None], .003, .3)]); tick = lambda q: norm(load(q, 0, .2), -8)
        shot(f'neon/flicker_{k}', conv(hp(mix([(0, y, 0), (0, tick('mechanism/lock_09'), -4), (sec(y) - .7, tick('ratchet/drill_click_02'), -7), (0, w, -10)]), 140), ir(R), .3, 1, .9), .001, .7)
    for k, (st, L) in enumerate([(-1, 5.5), (-3, 7), (1, 4.8)], 1):   # a car on the wet road, thirty floors down
        start(f'neon/pass_{k}'); x = stretch(speed(load('city/wet_road_01'), st), L, f'p{k}', 3); t = np.linspace(-1, 1, len(x)); near = 1 / (1 + 14 * (t + .1) ** 2); y = lp(x, 900) * near[:, None] + (lp(x, 3000) - lp(x, 900)) * (near ** 2)[:, None]
        shot(f'neon/pass_{k}', y, 1.0, 1.5)
    for k, (a, b, st) in enumerate([(0, .62, 0), (.38, 1, -3)], 1): start(f'neon/train_{k}'); z = load('city/tokyo_train_01'); n = len(z); shot(f'neon/train_{k}', far(speed(z[int(a * n):int(b * n)], st), 60, ir(R), .7), 1.4, 2.4)
    for k, (p, a, b, st) in enumerate([('thunder/roll_02', .3, 8.4, 0), ('thunder/roll_03', .3, 8.4, 0), ('thunder/roll_02', 2.6, 8.4, -5)], 1): start(f'neon/thunder_{k}'); shot(f'neon/thunder_{k}', lp(speed(load(p, a, b), st), 700, 1), .15, 4)

# ----------------------------------------------------------------------------------------------- Ironworks
if group('iron'):
    R = 'ironworks'; H = lambda x, w=1.0, d=.25, tail=None: conv(x, ir(R), w, d, tail)
    start('iron/hall'); n = 14                                  # furnaces and turbines: only a floor of air under the work
    x = mix([(0, loud(duo(load('fire/furnace_roar_01'), n, 'f1'), -23), 0), (0, loud(duo(load('hum/turbine_hall_01'), n, 'f2'), -23), -8), (0, loud(duo(hp(load('fan/ventilation_01'), 700), n, 'f4'), -23), -14)])
    bed('iron/hall', bell(low(calm(H(x, .35, .9)[int(2 * SR):int(n * SR)], 4), -14, 190), 330, -5, .6), True)
    # The work: a hundred seconds of the presses of a steel works in Kitakyushu, as they happened. Heavy strokes, a change of tool, a long run, single
    # blows with pauses. The only cut is around a warning horn (65 to 75 s). It starts at a random place, so a whole round hears no moment twice.
    start('iron/works'); x = splice(load('src/steelworks'), [(4.2, 62.6), (91.4, 133.9)], .5); x = bell(hp(x, 45), 89, -11, 4); bed('iron/works', tame(bell(bell(low(H(x, .3, 1)[:len(x)], -4, 130), 2131, -9, 7), 3000, -4, .8), 17, .3), True)
    start('iron/furnace'); x = mix([(0, duo(lp(load('jet/rocket_texture_01'), 1200, 1), 11, 'b1'), -2), (0, duo(load('fire/furnace_roar_01'), 11, 'b2'), 1), (0, duo(bp(load('steam/hiss_01'), 900, 5000, 1), 11, 'b3'), -14)]); bed('iron/furnace', hp(x, 90), True)
    # A power hammer in the next bay. The first sample is steel on steel, close and dry; the weight of the ram and the hall come after it.
    A = [('anvil/hot_steel_01', -5), ('anvil/hot_steel_02', -7), ('anvil/hot_steel_03', -4), ('anvil/plate_16mm_01', -9), ('anvil/horn_01', -10), ('impact/workshop_hammer_04', -7), ('anvil/orchestral_03', -12), ('anvil/plate_3mm_02', -11)]; W = ['pipe_fist_01', 'thump_low_01', 'concrete_slam_02', 'thump_low_05', 'pipe_fist_03', 'thump_low_02', 'concrete_slam_01', 'pipe_fist_04']
    def blow(k, st=0, ring=6): p, q = A[k % 8]; return mix([(0, unit(dull(strike(speed(load(p, 0, 1.2), q + st)), ring)), 0), (.0015, unit(strike(speed(load('impact/' + W[k % 8], 0, .8), st / 2))), -5), (.001, unit(lp(speed(load(f'impact/on_concrete_0{1 + k % 7}'), -5), 2500)), -9)])
    for k in range(1, 9): start(f'iron/hammer_{k}'); shot(f'iron/hammer_{k}', H(lp(blow(k - 1), 9000, 1), .5, 1, 2.0)[:int(2.6 * SR)], .0003, 1.4)
    # A smith at the far anvil: two taps on the anvil, then the blows, as uneven as a hand is.
    for k, (n, gap, st, j) in enumerate([(5, .62, 2, 0), (4, .74, 0, 2), (7, .5, 3, 1), (3, .83, -1, 4)], 1):
        start(f'iron/smith_{k}'); r = rng(f'smith{k}'); at, parts = 0., []
        for i in range(n):
            tap = i % 3 == 2; x = blow(j + (3 if tap else 0), st + r.uniform(-.4, .4) + (3 if tap else 0), 8); parts.append((at, x[int(r.uniform(0, 12)):], -9 + r.uniform(-2, 1) if tap else r.uniform(-3, 0))); at += gap * (r.uniform(.45, .55) if tap else r.uniform(.93, 1.08))
        shot(f'iron/smith_{k}', conv(lp(mix(parts), 6000, 1), ir(R), .55, .9)[:int((at + 2) * SR)], .0005, 1.4)
    # Rails of a rolling mill fall onto the stack: one crane, nine loads. Shipyard workers hammer plates at the other end.
    for k, (p, a, b, st) in enumerate([('b', 38.05, 39.4, -1), ('b', 89.05, 90.4, 0), ('c', 4.7, 6.3, -2), ('c', 6.35, 7.6, 0), ('c', 9.95, 11.3, -3), ('c', 42.1, 43.9, 0), ('d', 5.1, 7.6, 0), ('b', 5.1, 6.9, -2), ('b', 9.0, 11.5, 0)], 1):
        start(f'iron/clang_{k}'); shot(f'iron/clang_{k}', H(strike(hp(speed(load('src/rail_yard_' + p, a, b), st), 55), .001, .15, 5), .45, 1, 1.8)[:int(3.2 * SR)], .001, 1.6)
    for k, (a, b) in enumerate([(123.7, 127.4), (139.2, 141.6), (5.4, 9.2), (14.8, 18.6)], 1):
        start(f'iron/plates_{k}'); x = hp(load('src/shipyard_far', a, b), 260, 3); shot(f'iron/plates_{k}', H(shelf(fade(x, .15, .5), 2500, 3), .6, 1, 1.4), .12, 1.5)
    # The ladle tips: the flame jumps, heavy liquid runs, the mould spits and hisses.
    for k, (L, st) in enumerate([(5.2, 0), (6.4, -2), (4.4, 1)], 1):
        start(f'iron/pour_{k}'); r = rng(f'pour{k}'); roar = hp(lp(speed(stretch(load('fire/furnace_roar_01'), L + 1.5, f'po{k}'), -3 + st), 2600, 1), 130); t = np.linspace(0, 1, int(L * SR)); up = np.interp(t, [0, .35, .6, 1], [.02, 1, .8, 0])[:, None]
        run = lp(hp(speed(stretch(load('water/mud_pool_01'), L + 1, f'pm{k}'), -4 + st), 180), 1800); spit = hp(stretch(load('steam/hiss_04'), L + 1, f'ph{k}'), 1200); n = len(t)
        x = mix([(0, fade(speed(load('fire/torch_ignition_01'), -9), .15, .3), -8), (.05, norm(roar[:n] * up, -6), 0), (.25, norm(lp(run[:n], 900) * up, -6), -9), (.5, norm(lp(spit[:n], 7000) * np.interp(t, [0, .12, .3, .6, 1], [0, 1, .5, .18, 0])[:, None], -6), -12)]); shot(f'iron/pour_{k}', H(x, .55, .9, 1.4), .03, 1.6)
    for k, (p, a, b, st) in enumerate([('src/rail_yard_a', 11.9, 16.8, -2), ('src/rail_yard_a', 41.0, 46.6, -3), ('motor/crane_travel_01', 0, 3.8, -4)], 1):      # the magnet crane takes its load, travels and brakes
        start(f'iron/crane_{k}'); shot(f'iron/crane_{k}', lp(bell(H(fade(speed(load(p, a, b), st), .3, .8), .5, .7, 1.4), 1400, -8, 1.5), 1100, 2), .3, 1.4)
    for k, (p, a, b) in enumerate([('steam/burst_06', 0, 2.2), ('steam/burst_08', 0, 2), ('steam/burst_04', 0, 2.3), ('steam/silo_release_03', 0, 2)], 1):        # steam from the scale: far off, without the breathy middle
        start(f'iron/steam_{k}'); shot(f'iron/steam_{k}', far(bell(lp(hp(fade(speed(load(p, a, b), -4), .01, .8), 260), 6000, 1), 1700, -7, .7), 20, ir(R), .7)[:int(3 * SR)], .02, 1.6)
    for k, (a, b) in enumerate([(.45, 1.0), (1.9, 2.8), (2.9, 4.1)], 1): start(f'iron/sparks_{k}'); shot(f'iron/sparks_{k}', H(hp(cut('electric/weld_sparks_01', a, b), 400), .3, 1, .8), .001, .5)

# ------------------------------------------------------------------------------------------------ Earthrise
if group('earth'):
    R = 'earthrise'; tank = Shared(lambda: fade(load('impact/oil_tank_parts_04', .02, 1.4), .0, .9)); plate = lambda: tank() / np.sqrt((tank() ** 2).sum(0).mean())
    def hull(x, w=1.0, d=.5, cutoff=900):                          # what a steel hull passes on: its own modes, little treble
        return lp(conv(x, plate(), w, d), cutoff, 1)
    # Far: a steel hull that is never quite still. Two contact microphones on a boat, a geophone on a ventilation shaft; water and wind are cut off, no engine runs.
    start('earth/hull'); b = load('src/boat_hull'); b = splice(b, [(13, 27), (31, 39.5), (52.5, 67), (70.5, 79.5)]); n = len(b) / SR; z = settle(ride(hp(b, 45), .5), 9, .25); g = stretch(ride(hp(load('src/steel_geophone', 1, 52), 42)), n, 'gp', 12, 3)
    bed('earth/hull', calm(low(hush(mix([(0, loud(lp(z, 700), -23), -4), (0, loud(lp(g, 420), -23), 0)]), 60, 4000, 1.5, 8), -10, 120), 4, 16), True)
    # Near: the air of the room, very little of it.
    start('earth/air'); x = mix([(0, loud(calm(stretch(load('ambience/broadcast_racks_01'), 15, 'v2'), 3, 16), -23), -4), (0, loud(duo(load('fan/ventilation_03'), 15, 'v3'), -23), 0)]); bed('earth/air', shelf(lp(hp(bell(bell(x, 847, -9, 12), 1694, -4, 12), 260, 2), 3800, 1), 1500, -4), True)      # 847 Hz: one fan of the racks
    # One pump of the life support after the other starts, runs for some seconds and coasts down behind a bulkhead.
    for k, (up, run, down, st) in enumerate([(1.1, 3.4, 2.2, -5), (.8, 2.2, 1.8, -2), (1.4, 3.8, 2.6, -8), (.6, 2.8, 1.5, -9)], 1):
        start(f'earth/pump_{k}'); x = calm(ride(load('ambience/vacuum_pumps_01' if k < 4 else 'hum/fridge_01')), 5); x = spin(speed(x, st), up, run, down); on = lp(speed(load('gear/column_shift_02', 0, .37), -5), 2500); x = mix([(0, norm(on, -8), -2), (.08, norm(x, -8), 0), (up + run + .1, norm(on[::-1].copy()[int(.1 * SR):], -8), -40)])
        shot(f'earth/pump_{k}', conv(hull(x, .35, .8, 850), ir(R), .5, .7, 1.4), .003, 1.6)
    # Knocks somewhere in the hull: a boat, and the frame of a railway station taken with a contact microphone.
    for k, (p, a, b, st) in enumerate([('boat_hull', 9.2, 10.6, 0), ('boat_hull', 11.2, 13.0, 0), ('station_contact_mic', 10.05, 11.4, -5), ('boat_hull', 47.4, 49.6, 0), ('boat_hull', 80.6, 83.2, 0), ('boat_hull', 87.1, 89.3, 0), ('station_contact_mic', 20.7, 21.8, -7), ('station_contact_mic', 40.5, 41.9, -4), ('boat_hull', 52.2, 54.0, -2), ('station_contact_mic', 13.05, 14.2, -9)], 1):
        start(f'earth/knock_{k}'); shot(f'earth/knock_{k}', conv(lp(hp(speed(load('src/' + p, a, b), st), 60), 1400, 1), plate(), .5, .9, 1.4), .02, 1.2)
    for k, (a, b, st) in enumerate([(27.8, 31.2, -3), (43.0, 46.2, -4), (84.0, 86.4, -2), (15.0, 17.4, -5)], 1):               # sun side and shadow side: the hull works
        start(f'earth/strain_{k}'); shot(f'earth/strain_{k}', conv(hull(fade(speed(load('src/boat_hull', a, b), st), .2, .5), .6, .7, 900), ir(R), .5, .8, 1.6), .15, 1.6)
    for k, (p, st) in enumerate([('impact/metal_boom_01', -4), ('impact/gate_close_03', -2), ('impact/tank_machine_01', -5), ('src/bridge_door', -7)], 1):   # a pressure door two sections away
        start(f'earth/door_{k}'); x = mix([(0, speed(load(p, *((13.2, 14.8) if 'bridge' in p else (0, 1.6))), st), 0), (.42, speed(load('impact/gate_close_01'), -4), -9)]); shot(f'earth/door_{k}', conv(hull(x, .8, .4, 480), ir(R), .8, .5, 2.4), .004, 1.8)
    # The airlock next door works through its cycle: slam, motor, valves, slam. One recording, heard through the wall.
    for k, (a, b) in enumerate([(.2, 6.4), (9.9, 17.5), (38.0, 45.0)], 1):
        start(f'earth/airlock_{k}'); shot(f'earth/airlock_{k}', conv(hull(fade(load('src/bridge_door', a, b), .02, 1.0), .5, .8, 520), ir(R), .5, .8, 1.6), .01, 1.8)
    ticks = Shared(lambda: load('src/station_contact_mic'))
    for k in range(1, 7): start(f'earth/tick_{k}'); x = sorted(events(ticks(), 14, .1, .3), key=lambda e: -np.abs(e).max())[k]; shot(f'earth/tick_{k}', conv(speed(x, -5), plate(), .35, 1, .6), .001, .5)      # metal cooling, taken with a contact microphone
    for k, (p, a, b, st) in enumerate([('pneumatic/exhaust_vent_09', 0, .5, -7), ('pneumatic/hose_coupler_01', 0, .33, -6), ('pneumatic/exhaust_vent_06', 0, .22, -8)], 1):   # a small regulator valve: short, dies away in the room
        start(f'earth/valve_{k}'); x = lp(hp(speed(load(p, a, b), st), 250), 5000, 1); e = int(.28 * SR); x = np.concatenate([x, np.zeros((e, 2))]); shot(f'earth/valve_{k}', conv(x * np.exp(-np.arange(len(x)) / (.16 * SR))[:, None], ir(R), .55, 1, 1.3), .004, 1.1)
    # A rack a few metres away switches over: small relays, uneven, one bank after the other.
    rel = [('ratchet/drill_click_05', -5), ('mechanism/shutter_04', -5), ('ratchet/drill_click_01', -6), ('mechanism/lock_09', -7), ('mechanism/shutter_03', -6), ('mechanism/shutter_02', -8)]
    for k in range(1, 6):
        start(f'earth/relay_{k}'); r = rng(f'rel{k}'); parts, at = [], 0.
        for _ in range([3, 7, 2, 5, 9][k - 1]): p, st = rel[int(r.integers(len(rel)))]; x = lp(speed(load(p, 0, .15), st + r.uniform(-1, 1)), 4000); parts.append((at, x / np.abs(x).max(), r.uniform(-8, 0))); at += r.choice([r.uniform(.05, .12), r.uniform(.2, .55)])
        shot(f'earth/relay_{k}', far(mix(parts), 15, ir(R), .9), .001, .9)

# -------------------------------------------------------------------------------------------- Sunset Shrine
if group('shrine'):
    R = 'sunset_shrine'; meiji = Shared(lambda: hp(load('src/shrine_meiji'), 80))
    # The garden of a shrine. Voices and steps are cut out, and the one insect that sat next to the microphone (2.2, 4.4, 6.7 kHz) is taken out of the bed: it comes
    # back as a visitor now and then. The chorus itself swells and rests as evening cicadas do, and is held down where it would saw at the ear (above 7 kHz).
    start('shrine/garden'); m = meiji(); x = splice(m, [(14.6, 25), (.6, 3.4), (33, 37), (45.6, 58.6)], 1.2)
    x = calm(even(hush(even(x), 60, 14000, 1.5), .3), 5, 20); x = shelf(shelf(low(bell(x, 8600, -13, .7), -6, 220), 5500, -7), 9000, -8); x = bell(bell(low(x, -9, 700), 4183, -10, 14), 8000, -5, 5); bed('shrine/garden', breathe(x, 7, 'garden', 1800), True)
    for k, (a, b) in enumerate([(5.2, 11.6), (26.4, 32.4), (37.2, 41.8)], 1):
        start(f'shrine/insect_{k}'); m = meiji(); x = lp(hp(m[int(a * SR):int(b * SR)], 1500, 3), 5200, 2); shot(f'shrine/insect_{k}', far(bell(bell(x, 4300, -12, 3), 2190, -9, 7), 25, ir(R), .8), 1.4, 2.2)
    start('shrine/crickets'); x = even(hush(even(hp(load('src/crickets_aso', 12, 27), 250)), 250, 12000, 1.5)); x = bell(x, 3726, -9, 9); bed('shrine/crickets', breathe(shelf(lp(calm(x, 5, 14), 6000, 1), 3000, -8), 6, 'crickets', 1500), True)      # they take over when the lanterns do
    start('shrine/water'); x = hp(load('src/stream_ito', .5, 16.5), 110); bed('shrine/water', shelf(bell(even(hush(even(x), 60, 12000, 2)), 4800, -4, .8), 6000, -5), True)
    # The bell of the next valley: two more strokes of Mii-dera, from far away. (A quiet recording of another bell lost its stroke when the road beside it was removed.)
    for k, (a, st) in enumerate([(21.25, 2.2), (81.1, 1.4)], 1):
        start(f'shrine/bell_{k}'); x = strike(speed(hp(load('src/miidera', a - .1, a + 11), 70), st), .001, .12, 12)[:int(9 * SR)]; shot(f'shrine/bell_{k}', far(x, 16, ir(R), .5)[:int(9 * SR)], .001, 5)
    # Somebody comes to pray: coins fall into the box, the bronze of the shrine is struck with the rope. Four visitors, as they came.
    for k, (a, b) in enumerate([(1.9, 6.4), (8.6, 12.8), (13.6, 17.4), (46.2, 50)], 1): start(f'shrine/visitor_{k}'); shot(f'shrine/visitor_{k}', far(fade(hp(load('src/shitennoji', a, b), 70), .15, 1.6), 20, ir(R), .6), .1, 1.8)
    for k, (p, a, b, i, o) in enumerate([('leaves_oak', 11.5, 17, 1.6, 2.4), ('leaves_oak', 28.5, 33.5, 1.6, 2.4), ('leaves_oak', 49.5, 55, 1.6, 2.4), ('banners', .4, 6.6, 1.4, 2), ('banners', 12.5, 19, 1.8, 2.4)], 1):        # wind in the oaks, wind in the banners along the path
        start(f'shrine/gust_{k}'); shot(f'shrine/gust_{k}', shelf(hp(load('src/' + p, a, b), 350), 5000, -1 if 'oak' in p else -4), i, o)
    for k, (p, a, b, st) in enumerate([('stress/closet_door_01', .9, 2.3, -15), ('stress/rusty_gate_01', 4.6, 6.4, -17), ('stress/closet_door_01', 2.4, 3.9, -18), ('stress/ship_hinge_01', .2, 1.8, -14)], 1):   # timber of the gate
        start(f'shrine/timber_{k}'); shot(f'shrine/timber_{k}', far(lp(speed(load(p, a, b), st), 1300), 14, ir(R), .6), .05, .9)
    for k, (a, st, db) in enumerate([(19.9, 0, -8), (15.8, 0, -8), (7.45, 0, -8), (19.9, -1.6, -11)], 1):     # the wooden block of a temple, struck by hand; the last one twice
        start(f'shrine/wood_{k}'); x = fade(hp(speed(load('src/tachiki_gongs', a, a + .75), st), 210), .002, .4); x = strike(x, .001); shot(f'shrine/wood_{k}', conv(lp(mix([(0, x, 0)] + ([(1.05, x, db + 6)] if k == 4 else [])), 7000, 1), ir(R), .4, 1), .0005, .6)
    for k, (a, b) in enumerate([(22.9, 27.2), (2.3, 6.4)], 1): start(f'shrine/plaques_{k}'); shot(f'shrine/plaques_{k}', far(lp(hp(bell(load('src/ema_plaques', a, b), 3950, -14, 5), 850, 3), 6000), 6, ir(R), .5), .25, 1.2)     # wooden prayer plaques knock in the wind

# --------------------------------------------------------------------------------------------- Lost Circuit
if group('jungle'):
    R = 'lost_circuit'; stone = lambda x, w=1., d=.35, tail=2.0: conv(x, ir(R), w, d, tail)      # everything inside the walls carries the echo of the empty stone room the arena has
    fa, fb = [Shared(lambda q=q: hp(load(q), 110, 3)) for q in ('src/jungle_fiji', 'src/jungle_fiji_b')]
    # One morning in one forest. Only the quiet passages are the bed; every call that one would recognise is sunk or comes as a single visitor. The insects rise and rest.
    start('jungle/day'); a, b = fa(), fb(); x = np.concatenate([a[int(31 * SR):int(43 * SR)], b[int(3 * SR):int(22 * SR)], b[int(77 * SR):int(93 * SR)]]); x = splice(x, [(0, 11), (12, 30), (31, 44)], .9)
    x = bell(x, 4300, -8, 12); bed('jungle/day', breathe(bell(bell(calm(even(hush(even(x), 60, 12000, 2)), 5, 14), 3000, -3, .8), 4550, -9, 1.6), 13, 'day', 350, (8, 15)), True)
    # Near and hard: rain water runs through a ruin of concrete, now more, now less.
    start('jungle/water'); x = ride(hp(load('src/sub_base_rain', 7, 27), 120), .4); bed('jungle/water', breathe(shelf(low(conv(even(hush(even(x), 90, 12000, 3)), ir(R), .7, .8)[:len(x)], -6, 200), 4000, -4), 9, 'water', 0, (6, 11)), True)
    start('jungle/fall'); x = mix([(0, loud(ride(load('ambience/mine_waterfall_01')), -23), 0), (0, loud(stretch(load('water/waterfall_01'), 10, 'jx'), -23), -6)]); bed('jungle/fall', even(lp(low(stone(x, .8, .4)[int(1 * SR):int(10 * SR)], -6, 160), 3500, 1)), True)
    start('jungle/circuit'); x = mix([(0, stretch(load('hum/transformer_house_01'), 8, 'k1'), 0), (0, stretch(load('stress/resonant_fence_01'), 8, 'k2'), -4)]); bed('jungle/circuit', calm(lp(conv(x, ir(R), .6, .6), 1500, 1), 3, 18)[:int(8 * SR)], True)
    loudest = lambda e: -np.abs(e).max(); drips = [Shared(lambda: hp(load('ambience/hangar_rain_drips_01'), 60)), Shared(lambda: hp(load('rain/gutter_01'), 300))]
    for k in range(1, 8): start(f'jungle/drop_{k}'); g = k > 3; x = sorted(events(drips[g](), 12 if g else 9, .06, .3), key=loudest)[k - 4 if g else k - 1]; shot(f'jungle/drop_{k}', stone(speed(x, [-2, -4, 0, -5, -3, -6, -1][k - 1]), 1.2, 1, 1.9), .001, 1.2)
    # A stone comes loose and falls into the pool or on the steps: recorded in a cave with water in it.
    for k, (p, q, st) in enumerate([(29.3, 30.6, -3), (32.85, 34.2, -4), (48.95, 50.6, -2), (23.9, 26.2, -3)], 1): start(f'jungle/pool_{k}'); shot(f'jungle/pool_{k}', stone(fade(hp(speed(load('src/cave_stones', p, q), st), 90), .004, .5), .9, 1, 1.9), .002, 1.4)
    # Birds that live in the ruin, with the echo of the concrete they were recorded in.
    for k, (p, q) in enumerate([(22.2, 25.6), (8.2, 10.4), (12.3, 16.4), (38.0, 41.6)], 1): start(f'jungle/ruinbird_{k}'); shot(f'jungle/ruinbird_{k}', stone(shelf(hp(load('src/bunker_birds', p, q), 260), 3000, -3), .7, 1, 1.6), .25, 1.4)
    for k, (z, p, q) in enumerate([(fa, 3.0, 5.4), (fa, 6.4, 9.4), (fa, 15.8, 18.0), (fa, 24.4, 28.0), (fa, 110, 113.6), (fb, 23.0, 26.4), (fb, 55.4, 59.6), (fb, 64.2, 66.4), (fb, 93.6, 96.8)], 1): start(f'jungle/bird_{k}'); shot(f'jungle/bird_{k}', far(hp(z()[int(p * SR):int(q * SR)], 600), 25, ir(R), .9), .25, 1)
    for k, (p, q) in enumerate([(38.4, 42.2), (66.2, 69.8)], 10): start(f'jungle/bird_{k}'); shot(f'jungle/bird_{k}', far(hp(load('src/jungle_day', p, q), 900), 35, ir(R), .9), .2, 1)
    for k, (p, a_, b_, st) in enumerate([('scrape/rock_01', 0, 1.3, -10), ('debris/rocks_bucket_01', .6, 1.8, -11), ('scrape/rock_01', .4, 1.2, -14), ('debris/rocks_bucket_01', 2.0, 3.0, -13)], 1):    # the colossus settles in the mud, stones move
        start(f'jungle/stone_{k}'); shot(f'jungle/stone_{k}', stone(lp(speed(load(p, a_, b_), st), 2500), .8, .8, 1.9), .02, 1.4)
    for k, (p, q) in enumerate([(.5, 1.9), (3.0, 4.4), (4.4, 5.8)], 1): start(f'jungle/bubble_{k}'); shot(f'jungle/bubble_{k}', conv(hp(speed(load('water/mud_pool_01', p, q), -2), 110), ir(R), .4, 1, .6), .03, .5)

# ---------------------------------------------------------- what each place says at the start, at the knock-out and at the result
if group('voice'):
    # Dry: these play on the impacts bus, which feeds the arena's own reverb. A start is always two quick strokes, a knock-out
    # always one, with a long low decay. Four takes of each; no two takes share their main recording.
    T = lambda n, a=0, b=None: load('impact/' + n, a, b); U = lambda n, st=0, a=0, b=None: unit(strike(speed(load(n if '/' in n else 'impact/' + n, a, b), st)))
    for k, (a, b, c, d) in enumerate([('tank_machine_02', 'tank_machine_03', 'clank_01', 'clank_03'), ('tank_machine_06', 'barrel_drum_02', 'clank_04', 'clank_02'), ('tank_machine_08', 'tank_machine_04', 'clank_06', 'clank_08'), ('lid_ring_04', 'barrel_drum_05', 'brake_drum_05', 'clank_07')], 1):
        start(f'neon/gong_{k}'); shot(f'neon/gong_{k}', mix([(0, U(a, -2, 0, .9), 0), (0, dull(U(c, 0, 0, .5), 9), -6), (0, U(f'steel_on_steel_0{k + 4}', -4), -4), (.23, dull(U(d, 0, 0, .5), 9), -8), (.23, U(b, -3, 0, .7), -4)]), .0005, .4)
    for k, (m, b, st, d) in enumerate([('thump_low_01', 'barrel_boom_01', -4, 'dumpster_01'), ('thump_low_05', 'barrel_boom_02', -6, 'car_crash_01'), ('thump_low_12', 'tank_machine_06', -5, 'car_hood_01'), ('thump_low_14', 'metal_bang_04', -3, 'sheet_change_02')], 1):      # the roof shakes, the sign and half of the lamps go out
        start(f'neon/blackout_{k}'); shot(f'neon/blackout_{k}', mix([(0, U(m, -2), 0), (0, U(b, -2, 0, 2.2), -3), (0, dull(U(d, -2, 0, 1.6), 7), -9), (.16, unit(speed(lp(load('electric/lamps_power_up_01', 1.1, 1.6), 7000), st)), -9), (.36, unit(lp(load(['mechanism/lock_10', 'mechanism/lock_12', 'mechanism/toolcase_01', 'mechanism/lock_07'][k - 1], 0, .3), 5000)), -18)]), .0005, 1.3)
    for k, (a, b, st) in enumerate([(2.0, 3.25, 0), (2.05, 3.1, -1.5), (2.0, 3.25, .8)], 1):
        start(f'iron/whistle_{k}'); w = hp(speed(load('steam/loco_close_01', a, b), st), 250); shot(f'iron/whistle_{k}', mix([(0, fade(w, .07, .45), 0), (0, hp(fade(load(f'steam/burst_0{[8, 4, 6][k - 1]}', 0, 1.4), .01, .8), 500), -11)]), .02, .4)
    # An ingot falls on the casting floor, or a bundle of rails on the stack: iron on sand, concrete and iron, hardly any ring.
    for k, (a, p, q, st, b, m, h) in enumerate([('crane_bang_01', 0, 1.4, -5, 'concrete_slam_01', 'thump_low_01', 1), ('src/rail_yard_c', 42.15, 43.9, -4, 'concrete_slam_02', 'thump_low_03', 2), ('barrel_boom_01', 0, 2.2, -5, 'thump_low_13', 'thump_low_05', 3), ('src/rail_yard_d', 5.25, 7.4, -3, 'pipe_fist_02', 'thump_low_14', 1)], 1):
        start(f'iron/ingot_{k}'); shot(f'iron/ingot_{k}', dull(mix([(0, lp(U(a, st, p, q), 4500), 0), (0, U(b, -2), 0), (0, U(m), -1), (0, lp(U(f'anvil/hot_steel_0{h}', -9), 3500), -7)]), 5, 18), .0005, 1.6)
    for k, (a, b, c, m) in enumerate([(4, 'tank_machine_02', 8, 'thump_low_05'), (6, 'door_slam_02', 7, 'thump_low_01'), (5, 'tank_machine_10', 2, 'thump_low_13'), (1, 'car_door_02', 3, 'pipe_fist_04')], 1):
        start(f'earth/clamps_{k}'); shot(f'earth/clamps_{k}', mix([(0, dull(U(f'steel_on_steel_0{a}', -8, 0, .7), 9), 0), (0, U(m), -2), (.19, dull(U(f'steel_on_steel_0{c}', -9, 0, .7), 9), -2), (.19, dull(U(b, -3, 0, .7), 9), -5), (.21, unit(lp(load('pneumatic/air_brake_04', .2 * k, .2 * k + 1.3), 4500, 1)), -20)]), .0005, 1.2)
    for k, (a, p, q, b, st, c) in enumerate([('oil_tank_parts_04', 0, 2.4, 'metal_boom_01', -7, 'concrete_slam_01'), ('tank_machine_06', 0, 2.4, 'gate_close_03', -6, 'concrete_slam_02'), ('src/bridge_door', .2, 1.8, 'metal_bang_02', -9, 'thump_low_14'), ('tank_machine_10', 0, 2.8, 'metal_bang_04', -5, 'thump_low_12')], 1):
        start(f'earth/hull_hit_{k}'); shot(f'earth/hull_hit_{k}', dull(mix([(0, lp(dull(U(a, st, p, q), 4, 20), 900), -4), (0, lp(U(b, -2, 0, 1.6), 3000), 0), (0, U(c), 0)]), 4, 20), .0005, 2)
    # Shrine: a great drum and wooden clappers, then the evening bell of Mii-dera. No steel in this place.
    D = lambda n: f'percussion/{n}_01'; clack = lambda k, st: U('src/tachiki_gongs', st, (19.9, 15.8)[k % 2], (19.9, 15.8)[k % 2] + .5)
    for k, (a, b, st) in enumerate([('ethniclargemallet_hit_ff_1', 'ethniclargesticks_hit_fff_1', -4), ('ethniclargemallet_hit_ff_2', 'ethniclargemallet_hit_f_1', -5), ('ethniclargesticks_hit_fff_1', 'ethniclargemallet_hit_f_1', -2), ('bassdrum_hit_ff', 'ethniclargemallet_hit_ff_1', -1)], 1):
        start(f'shrine/drum_{k}'); shot(f'shrine/drum_{k}', mix([(0, dull(U(D(a), st), 9), 0), (0, lp(U(f'thump_low_{(7, 9, 11, 15)[k - 1]:02d}', -2), 400), -4), (0, lp(U(f'pipe_fist_0{k}', -5), 1500), -8), (.22 + .015 * k, dull(U(D(b), st + 1), 9), 0), (.22 + .015 * k, lp(U(('thump_low_12', 'thump_low_01', 'thump_low_14', 'thump_low_03')[k - 1], -1), 500), -3), (.22 + .015 * k, clack(k, -3), -10)]), .0003, .8)
    for k, (a, m, c) in enumerate([('ethniclargemallet_hit_ff_2', 'pipe_fist_01', 'concrete_slam_01'), ('bassdrum_hit_ff', 'thump_low_09', 'concrete_slam_02'), ('ethniclargesticks_hit_fff_1', 'thump_low_11', 'on_concrete_02'), ('ethniclargemallet_hit_ff_1', 'pipe_fist_03', 'thump_low_15')], 1):       # a heavy body falls on packed earth and flagstones
        start(f'shrine/earth_{k}'); shot(f'shrine/earth_{k}', dull(mix([(0, U(D(a), -9), -2), (0, lp(U(m, -2), 700), 0), (0, lp(U(c), 600), -1), (0, lp(U(f'on_concrete_0{(1, 4, 6, 7)[k - 1]}', -7), 2600), -9), (.004, unit(lp(speed(load('debris/rocks_bucket_01', .5 * k, .5 * k + .7), -9), 1200)), -12)]), 8), .0005, .7)
    for k, (a, st) in enumerate([(.55, 0), (39.45, -.9), (60.4, .7), (101.95, -1.8)], 1):                  # four of the seven strokes of one evening, each with the first eleven seconds of its own decay, and each as a bell of a slightly different size; the last five sink a little faster than the bell does
        start(f'shrine/great_bell_{k}'); x = speed(load('src/miidera', a - .1, a + 11.4), st); m = np.abs(x).max(1); x = x[max(0, int(np.argmax(m > m.max() * .25)) - 60):]; shot(f'shrine/great_bell_{k}', hp(x, 40), .001, 5.5)
    # Ruin: two blocks of the gate fall into place; at the end part of a wall comes down.
    for k, (m, c, d, e, g, st) in enumerate([('concrete_slam_02', 'on_concrete_01', 'concrete_slam_01', 'on_concrete_04', 'gong_04', -5), ('thump_low_12', 'on_concrete_02', 'pipe_fist_02', 'on_concrete_05', 'gong_02', -6), ('concrete_slam_01', 'on_concrete_03', 'thump_low_14', 'on_concrete_07', 'gong_sabi_01', -7), ('pipe_fist_03', 'src/cave_stones', 'thump_low_13', 'on_concrete_06', 'gong_01', -9)], 1):
        start(f'jungle/gate_{k}'); y = U(c, -8, *((48.95, 49.6) if '/' in c else (0, None))); r = load('scrape/rock_01' if k % 2 else 'debris/rocks_bucket_01', .1 * k, .1 * k + .5); shot(f'jungle/gate_{k}', mix([(0, U(m, -1), 0), (0, lp(y, 2200), -4), (.03, unit(lp(speed(r, -7), 2500)), -13), (.27, U(d, -3), 0), (.27, lp(U(e, -7), 2500), -5), (.27, lp(U('bell/' + g, st, 0, 2.4), 1500), -9)]), .0005, 2.2)
    for k, (m, b, a, c) in enumerate([('concrete_slam_01', 'pipe_fist_01', .55, 'on_concrete_02'), ('thump_low_14', 'thump_low_07', .9, 'on_concrete_05'), ('concrete_slam_02', 'pipe_fist_04', 1.2, 'on_concrete_04'), ('thump_low_12', 'metal_bang_02', 1.7, 'src/cave_stones')], 1):
        start(f'jungle/collapse_{k}'); shot(f'jungle/collapse_{k}', dull(mix([(0, U(m, -2), 0), (0, U(b, -3), -1), (0, lp(U(c, -9, *((29.3, 30.2) if '/' in c else (0, None))), 2000), -5), (.05, unit(lp(speed(load('debris/rocks_bucket_01', a, a + 1.2), -10), 2600)), -10), (.42, unit(lp(speed(load('debris/rocks_bag_01', .8 * k, .8 * k + 1.6), -12), 1800)), -10), (.9, unit(lp(speed(load('src/cave_stones', 23.9, 26.2), -8), 2200)), -15)]), 8), .0005, 1.8)
    # The result: each place closes in its own way.
    for k, (b, t, st) in enumerate([('car_hood_01', 'electric/lamps_power_up_01', -2), ('door_slam_01', 'mechanism/toggle_switch_01', -4), ('box_hit_04', 'mechanism/lock_08', -5)], 1):          # the shutter of the roof exit comes down, a breaker is thrown
        start(f'neon/close_{k}'); shot(f'neon/close_{k}', mix([(0, dull(strike(U(b, st, 0, 1.2), under=5), 7), 0), (0, U('thump_low_08', 1), -4), (.21, unit(lp(speed(load(t, *((1.08, 1.6) if 'lamps' in t else (0, .4))), -3), 6000)), -6)]), .0005, .5)
    for k, (j, st) in enumerate([(0, 0), (2, 1), (1, -3)], 1):           # the smith's last blow and the anvil's answer
        start(f'iron/close_{k}'); p, q = [('anvil/plate_16mm_01', -6), ('anvil/plate_3mm_01', -7), ('anvil/horn_01', -8), ('anvil/hot_steel_01', -7), ('anvil/orchestral_02', -13)][j]; shot(f'iron/close_{k}', mix([(0, dull(U(p, q + st, 0, 1.2), 7), 0), (0, U('pipe_fist_03'), -7), (.3, dull(U(p, q + st + .3, 0, 1.2), 7), -9), (.46, dull(U(p, q + st - .2, 0, 1.2), 7), -15)]), .0003, .6)
    for k, (b, a, v) in enumerate([('tank_machine_04', 0, '01'), ('metal_boom_01', .02, '04'), ('oil_tank_parts_05', .0, '03')], 1):           # bolts of a pressure door go home one after the other
        start(f'earth/close_{k}'); shot(f'earth/close_{k}', mix([(0, lp(dull(U(b, -4, a, a + 1.3), 4, 20), 1500), 0), (0, U('thump_low_08', -3), -2), (.19, lp(U('mechanism/lock_12', -9, 0, .3), 3500), -5), (.33, lp(U('mechanism/toolcase_02', -8, .03, .5), 3000), -8)]), .0005, .6)
    for k, a in enumerate([(19.9, 15.8), (15.8, 7.45), (7.45, 19.9)], 1):        # two strokes on the temple's wooden block, the second one lower
        start(f'shrine/close_{k}'); shot(f'shrine/close_{k}', mix([(0, hp(U('src/tachiki_gongs', -1, a[0], a[0] + .7), 200), 0), (.42, hp(U('src/tachiki_gongs', -3, a[1], a[1] + .7), 180), -2), (.42, lp(U('steel_on_wood_01', -4), 2500), -8)]), .0003, .4)
    for k, (p, q, c) in enumerate([(48.95, 50.4, 'on_concrete_02'), (29.3, 30.6, 'on_concrete_05'), (32.85, 34.2, 'on_concrete_07')], 1):        # one last stone, on the steps and into the water
        start(f'jungle/close_{k}'); shot(f'jungle/close_{k}', mix([(0, lp(U(c, -8), 2400), 0), (0, U(f'thump_low_{(7, 10, 13)[k - 1]:02d}', -k), -6), (.35, unit(hp(speed(load('src/cave_stones', p, q), -4), 90)), -3)]), .0005, .8)

f = os.path.join(HERE, 'clips-made-from.json'); old = json.load(open(f)) if os.path.exists(f) and ONLY else {}
old.update({k: sorted(set(v)) for k, v in dsp.USED.items()}); json.dump({k: v for k, v in sorted(old.items()) if os.path.exists(os.path.join(HERE, 'content/clips/world', k + '.flac'))}, open(f, 'w'), indent=1)
