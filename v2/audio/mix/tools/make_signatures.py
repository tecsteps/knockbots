#!/usr/bin/env python3
"""make_signatures.py [robot ...]: what the one decision of each signature move sounds like (../signatures.mjs), from ../../library, into mix/clips/mix/sig
(flac, 48 kHz mono), sources in mix/clips/sig.json. Recordings only, through the hull of their robot like its steps and drives. Times that belong to the rules come from
../../runtime/rules.js. After new values of the rules: this script, then build.mjs.
  volt    contactors, mains, arcs           ronin   blade in its rail                halo   jet and fuel
  titan   two fists of tank plate           viper   hip plate over the floor         echo   heel springs, rubber
  frost   a sheet of ice: grows, gives, goes   anubis  stone that turns, drags, pushes    brass  valves, boiler, steam    onyx  furnace, claws, hot metal"""
import json, os, sys
me = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, me + '/../../design/machines/build')
import numpy as np, soundfile as sf
import dsp, robots
from dsp import *
from robots import Robot
from make_robots import SKIN
OUT = me + '/../clips/mix/sig'; os.makedirs(OUT, exist_ok=True)
RULES = open(me + '/../../runtime/rules.js').read(); ROW = [json.loads(l.strip().rstrip(',')) for l in RULES.split('moves: [')[1].split('\n  ],')[0].strip().split('\n')]; T = lambda row: ROW[row][0] / 30
word = lambda k: int(RULES.split(f' {k}: ')[1].split(',')[0])
THROUGH = word('through') / 30; DIVE = (ROW[10][0] - 5) / 30; CLAW = 9 / 30             # the dive of the encore starts at its frame 5; the second claw is out 9 ticks after the press
def rec(path, a=0.0, b=None, **k): t = len(dsp.raw(path)) / SR; b = t if b is None else b; back = max(0, b - t); return dsp.rec(path, max(0, a - back), b - back, **k)
click = lambda i, p=-4, db=0, t=.05: decay(hit('ratchet/wrench_click_' + ['07', '08', '10', '11', '12'][i % 5], 0, .16, pitch=p, lpf=6500), t) * g(db)
low = lambda i, p=0, db=0, t=.16: decay(sat(hit(f'impact/thump_low_{[13, 4, 14, 3, 12][i % 5]:02d}', 0, .5, pitch=p), 5), t) * g(db)
thud = lambda name, p, t, db=0, lpf=5000, d=.7: decay(hit(name, 0, d, pitch=p, lpf=lpf), t) * g(db)
def puff(src, a, d, p=0, db=0, hpf=400, lpf=8000, top=.02): return env(rec(src, a, a + d * st(p), pitch=p, hpf=hpf, lpf=lpf, fin=.003, fout=.05), (0, -9), (top, 0), (d * .4, -7), (d, -40)) * g(db)
def grow(x, at, tail=.06, start=-24, db=0): x = extend(x, at + tail) if len(x) < n(at + tail) else x[:n(at + tail)]; return env(x, (0, start), (at * .55, start * .45), (at, 0), (at + tail, -30)) * g(db)      # swells to the moment `at`
def few(pool, times, seed, pitch=(-2, 2), db=(-8, 0), t=.12, d=.35, **k):      # single recorded events at given moments
    q = np.random.default_rng(seed); return mix(*[(decay(hit(pool[int(q.integers(len(pool)))] if i % 2 else pool[(i // 2 + seed) % len(pool)], 0, d, pitch=q.uniform(*pitch), **k), t * q.uniform(.6, 1.4)) * g(q.uniform(*db)), float(x)) for i, x in enumerate(times)])
def rush(src, a, d, peak, p=0, hpf=100, lpf=5000, db=0): return env(flat(rec(src, a, a + d * st(p), pitch=p, hpf=hpf, lpf=lpf, fin=0, fout=.02), .5, .06), (0, -20), (peak, 0), (peak + (d - peak) * .5, -9), (d, -36)) * g(db)

def volt():
    r = Robot('volt', SKIN['volt']); relay = lambda i, p=0, db=0, t=.1: decay(hit('airtool/riveter_start_0' + '56785'[i % 5], 0, .3, pitch=-3 + p, lpf=6500), t) * g(db)
    mains = lambda a, d, p=0, db=0: mix(rec('hum/substation_01', a, a + d * st(p), pitch=p, hpf=70, lpf=2600, fin=0, fout=.02), rec('electric/hum_buzz_01', .4 + a % 2, .4 + a % 2 + d * st(p), pitch=p, hpf=160, lpf=5000, fin=0, fout=.02) * g(-1)) * g(db)
    arc = lambda a, d, db=0, lpf=7000: rec('electric/weld_sparks_01', a, a + d, hpf=250, lpf=lpf, fin=.002, fout=d * .5) * g(db)
    r.takes('coil', 4, lambda i: mix((relay(i, 0, 1), 0), (relay(i + 2, -3, -5), .055 + .006 * i), (env(mains(.3 * i, .5, 6), (0, -16), (.07, 0), (.2, -5), (.5, -34)) * g(-1), .01), (arc(.5 + .5 * i, .1, -10), .012), dur=.52))      # one contactor falls in, the mains takes the load
    r.takes('full', 2, lambda i: mix((thud('mechanism/toolcase_02', -8 + i, .22, 1, 3500), 0), (relay(i, -5, 2, .16), .002), (relay(i + 1, -3, -2), .09), (few(['electric/spark_ignition_03', 'electric/spark_ignition_05', 'electric/crackle_01', 'electric/spark_ignition_07'], [.03, .1, .17 + .03 * i, .31, .47, .55 + .05 * i], 11 + i, (-6, -1), (-9, -3), .1, .22, lpf=7000), 0), (env(mains(1 + i, .8, -2), (0, -8), (.06, 0), (.3, -8), (.8, -36)) * g(-7), .02), (thud('impact/hung_metal_04', -8 + i, .4, -7, 3000, .8), .004), dur=.95))      # the big one: the bank is full and spits
    r.takes('load', 2, lambda i: mix((relay(i, -4, 2, .15), 0), *[(relay(i + j, -6 + j, -8 + 2 * j), T(16) * x) for j, x in enumerate((.3, .52, .69, .81, .9))], (grow(rec('electric/crackle_01', .1 + .4 * i, .2 + .4 * i + T(16) * 1.4, pitch=-3, hpf=150, lpf=4500), T(16), .06, -20, -4), 0), (few(['electric/spark_ignition_03', 'electric/crackle_01', 'electric/spark_ignition_05', 'electric/spark_ignition_07'], [T(16) * x for x in (.35, .55, .7, .82, .93)], 31 + i, (-5, 0), (-12, -5), .06, .16, lpf=7000), 0)))      # a full coil lets go into the rush
    r.takes('finale', 3, lambda i: mix((relay(i, -5, 3, .16), 0), (thud('mechanism/toolcase_01', -7 + i, .2, -2, 3500), .004), (grow(warp(mains(.8 * i, T(15) * 2.4, 0), [(0, -4), (T(15), 1), (9, 1)]), T(15), .12, -12, 3), 0), (grow(rec('motor/gantry_move_03', .3 + .2 * i, 1.4 + .2 * i, pitch=2, hpf=150, lpf=4500), T(15), .1, -14, -1), 0), (rush('sweep/stick_01', 0, .24, .06, -5, 60, 3000, -2), T(15) - .09)))      # the arm goes up under current
    r.takes('bang', 3, lambda i: mix((arc(.62 + .9 * i, .2, -2, 4500), 0), (thud('impact/car_door_01', -9 + i, .35, 1, 2200), 0), (low(i, -4, 4, .4), 0), (relay(i, -2, 0), .002), (env(mains(2, .8, -3), (0, 0), (.3, -8), (.8, -36)) * g(-1), .03), dur=.95))      # the bank dumps through the glove
    r.loop('hum', lambda: mix(rec('hum/substation_01', .2, 4.4, pitch=5, hpf=90, lpf=2600, fin=0, fout=0)[:n(2.6)], bed('electric/hum_buzz_01', 2.6, .3, 3.6, pitch=3, hpf=200, lpf=4500) * g(1), bed('electric/weld_sparks_01', 2.6, .5, 4, hpf=1200, lpf=6500) * g(-13)))

def ronin():
    r = Robot('ronin', SKIN['ronin']); rail = lambda i, a, d, p=0, db=0: rec(['scrape/knife_01', 'scrape/metal_strokes_01', 'scrape/metal_strokes_02'][i % 3], [.12, .5, 1.7][i % 3] + a, [.12, .5, 1.7][i % 3] + a + d * st(p), pitch=p, hpf=400, lpf=7500, fin=.004, fout=.02) * g(db)
    r.takes('thumb', 3, lambda i: mix((click(i, -7, 2, .06), 0), (click(i + 2, -2, -6, .04), .028), (decay(rail(i, .08, .16, -5), .16) * g(-4), .02), (thud('impact/brake_disc_0' + '121'[i], -5 + i, .22, -15, 6000, .4), .03), dur=.34))      # the thumb pushes the guard: the blade is free by a finger's width
    r.takes('draw', 3, lambda i: mix((grow(warp(rail(i, 0, .4, -2), [(0, -3), (.12, 0), (.5, 0)]), .125, .1, -11, 0), 0), (click(i, -5, -3, .05), 0), (thud('impact/brake_disc_0' + '212'[i], 1 + i, .35, -12, 8000, .5), .1), dur=.42))      # let go: the blade runs out of its rail in four ticks
    r.takes('glance', 4, lambda i: mix((thud(['impact/steel_on_steel_08', 'impact/clank_03', 'impact/disk_bang_04', 'impact/clank_06'][i], -4 + i, .28, 0, 8000), 0), (env(rec('scrape/disk_01', .3 + .06 * i, 1.0, pitch=-4, hpf=400, lpf=4500), (0, -4), (.05, 0), (.16, -8), (.34, -32)) * g(-4), .008), (low(i, 1, 1, .16), 0), (thud('impact/brake_disc_0' + '1212'[i], -2 + 2 * i, .8, -7, 7000, 1.1), .004), (click(i, -6, -9), .24), dur=.95))      # iron slides off along the blade
    r.loop('edge', lambda: mix(bed('scrape/bowed_cymbal_01', 2.4, 1.9, 4.2, pitch=-12, hpf=90, lpf=900) * g(-7), bed('stress/tower_drone_01', 2.4, .5, 5, pitch=-1, hpf=60, lpf=900)))      # steel under tension

def halo():
    r = Robot('halo', SKIN['halo'])
    def jet(a, d, p0, p1, db=0): x = mix(rec('jet/idle_01', a, a + d * 2.2, hpf=80, lpf=1800, fin=0, fout=0) * g(-6), rec('steam/torch_flow_01', .05, .8, hpf=200, lpf=5000, fin=0, fout=0) * g(-3) if d < .3 else extend(rec('steam/torch_flow_01', .05, .8, hpf=200, lpf=5000, fin=0, fout=0), d * 2.2) * g(-3), bed('fire/furnace_roar_01', d * 2.2, hpf=60, lpf=1500) * g(1)); return warp(x, [(0, p0), (d, p1), (9, p1)])[:n(d)] * g(db)
    lit = lambda i, db=0, t=.18: decay(hit('fire/forge_ignition_0' + '123'[i % 3], 0, .5, lpf=2500, pitch=i % 3), t) * g(db)
    r.takes('steer', 3, lambda i: mix((lit(i, -4, .12), 0), (env(jet(.4 + i, .42, 0, -2), (0, -8), (.05, 0), (.2, -6), (.42, -34)), .005), dur=.46))
    r.takes('turn', 3, lambda i: mix((lit(i, 1), 0), (grow(jet(1 + .9 * i, DIVE + .12, -4, -2), DIVE, .12, -16, 0), .01), (rush('sweep/stick_0' + '231'[i], 0, .26, .07, -2, 80, 5000, 0), DIVE - .11), (click(i, -3, -9), .05)))      # thrust cut, she tips over, the jets push her down
    r.takes('heel', 3, lambda i: mix((thud('impact/jar_bang_0' + '134'[i], -4 + i, .22, 0, 6500), 0), (low(i, 2, 2, .22), 0), (env(jet(2 + i, .5, -2, -5), (0, 0), (.08, -3), (.3, -13), (.5, -36)) * g(-2), .005), dur=.55))

def titan():
    r = Robot('titan', SKIN['titan']); fist = lambda i, p=0, db=0: mix((thud(['impact/tank_machine_04', 'impact/tank_machine_07', 'impact/metal_bang_02', 'impact/tank_machine_09', 'impact/gate_close_02'][i % 5], -5 + p, .42, -2, 2600, 1.0), 0), (low(i, -6 + p, 6, .5), 0), (thud('impact/barrel_boom_01', -5 + p, .35, 0, 900), .001)) * g(db)
    r.takes('fists', 4, lambda i: mix((fist(i, 0, 0), 0), (fist(i + 2, -2, -1), .055 + .006 * i), (few(['debris/scrap_rattle_03', 'impact/oil_tank_parts_02', 'impact/clank_05'], [.21, .34 + .03 * i], i, (-9, -5), (-14, -10), .16, .4, lpf=4000), 0), dur=1.15))      # both fists, one a hair after the other
    r.takes('arms', 3, lambda i: mix((env(rec('hydraulic/loader_relief_0' + '212'[i], .3, .95, pitch=-3 + i, lpf=3500), (0, -3), (.05, 0), (.3, -9), (.6, -34)), 0), (thud('mechanism/toolcase_02', -9 + i, .25, -3, 3000), 0), (rush('sweep/stick_0' + '123'[i], 0, .3, .05, -9, 40, 1800, -3), 0), dur=.6))      # pistons run out under the load, the floor is not hit
    r.takes('stride', 3, lambda i: mix((env(rec('hydraulic/loader_relief_0' + '121'[i], .1, .6, pitch=-5 + i, lpf=2800), (0, -12), (.12, 0), (.27, -4), (.42, -30)), 0), (env(rec(['stress/rusty_gate_01', 'stress/spring_door_01', 'stress/closet_door_01'][i], [.55, .2, .2][i], [.95, .6, .6][i], pitch=-9, hpf=120, lpf=2200), (0, -14), (.14, 0), (.4, -30)) * g(-6), .03), (thud('ratchet/hoist_pawl_0' + '121'[i], -7, .12, -5, 4000), .02), dur=.48))

def viper():
    """What slides is a row of forty belly plates over concrete, so that is what is heard: plate after plate drops into the floor, fast while she is fast, further and further apart as she
    stops. Under it the weight of the hip, dragged, level and brightness as a hand would do it: no evened-out surface, no stretched stroke. That was the old one, and it was called artificial."""
    r = Robot('viper', SKIN['viper'])
    plate = lambda j, p=0, db=0: mix(decay(hit('impact/sheet_hit_0' + '246135'[j % 6], 0, .2, pitch=6 + p, hpf=500, lpf=8000), .022), (decay(hit('scrape/on_stone_0' + '13524'[j % 5], 0, .2, pitch=-5 + p, hpf=180, lpf=4000), .035) * g(-3), .002)) * g(db)
    def scutes(i, d, slow0, slow1, seed, db=(0, 0), first=0.):      # slow0, slow1: seconds between two plates at the start and at the end
        q = np.random.default_rng(seed); t, out, j = first, [], 0
        while t < d:
            u = (t - first) / max(.01, d - first); out.append((plate(i + j, 1.5 - 3 * u + q.uniform(-1.2, 1.2), db[0] + (db[1] - db[0]) * u + q.uniform(-5, 0) - (4 if j % 3 else 0)), t)); t += (slow0 + (slow1 - slow0) * u ** 1.6) * q.uniform(.75, 1.3); j += 1
        return mix(*out, dur=d + .06)
    ground = lambda i, d, p=-6: flat(rec(['scrape/disk_on_concrete_01', 'scrape/disk_on_concrete_03', 'scrape/disk_on_concrete_02'][i % 3], .5 + .5 * i, .5 + .5 * i + d * st(p), pitch=p, hpf=60, lpf=1500, fin=0, fout=0), .7, .09)      # one uncut stretch of a heavy steel disc on concrete, dark: the hip
    hip = lambda i, db=0: mix((thud('impact/hollow_thud_0' + '143'[i % 3], -2 + i, .11, 0, 1600), 0), (low(i, 3, 0, .13), 0), (thud('impact/pan_0' + '121'[i % 3], -5, .05, -9, 5000), .004)) * g(db)
    catch = lambda i, p=-6, db=0: thud('scrape/on_stone_0' + '13524'[i % 5], p - 3, .06, db - 2, 2600, .25)
    L0 = T(20)      # from the press to the contact, from the rules
    r.takes('charge', 3, lambda i: mix(*[(click(i + j, -8 + 2 * j, -9 - j, .03), .016 * j) for j in range(4)], (hip(i, -7), .10), (env(ground(i, L0 + .2), (0, -40), (.10, -14), (.2, -3), (L0, 0), (L0 + .12, -24)), 0), (scutes(i, L0 + .10, .030, .017, 60 + i, (-6, 1), .13), 0), dur=L0 + .16))      # the servos fold her down one after the other, the hip lands, she is away
    r.takes('release', 3, lambda i: mix((env(ground(i + 1, .95), (0, 0), (.25, -5), (.6, -14), (.92, -40)), 0), (scutes(i + 2, .86, .020, .105, 70 + i, (0, -11)), 0), (catch(i, -7, -7), .84), dur=1.0))      # the plates count her down until she lies still
    def through(i):
        L = THROUGH; return mix((env(ground(i + 2, L + .12), (0, -8), (.05, -1), (L * .45, 0), (L * .85, -6), (L + .1, -34)), 0), (scutes(i + 4, L + .04, .018, .032, 80 + i, (0, -4)), 0), (catch(i, -9, -6), .06 + .05 * i), (puff('pneumatic/exhaust_vent_0' + '234'[i % 3], 0, .16, -6, -12, 200, 2500), 0))      # low on the hip under him, one unbroken slide; the edge catches once
    r.takes('through', 3, through)
    r.takes('legs', 3, lambda i: mix((rush('sweep/stick_0' + '213'[i], 0, .26, .08, -4, 90, 3500, 0), 0), (catch(i + 1, -4, -8), .07), (thud('impact/sheet_hit_0' + '246'[i], -4, .08, -13, 4500), .075), dur=.28))      # the shins go by on both sides
    r.takes('up', 3, lambda i: mix((env(ground(i, .2), (0, -2), (.16, -30)) * g(-2), 0), (catch(i, -8, 0), .03), (puff('pneumatic/air_burst_01', .1 + .3 * i, .26, 1, -7, 600, 7500), .06), *[(click(i + j, -3 + 2 * j, -6 + j, .04), .08 + .045 * j) for j in range(6)], dur=.40))      # sole catches, joint after joint comes up

def echo():
    r = Robot('echo', SKIN['echo']); coil = lambda i, p=0, db=0, t=.35: decay(rec('spring/release_01', .56, .93, pitch=p, hpf=150, lpf=7000, fout=.1), t) * g(db) if i % 2 else decay(hit('spring/scissor_spring_0' + '124'[i // 2 % 3], 0, .5, pitch=p - 6, lpf=7000), t * .7) * g(db)
    sole = lambda i, p=0, db=0: thud('impact/plastic_drum_0' + '4125'[i % 4], p + 3, .1, db, 3000)
    r.takes('kick', 3, lambda i: mix((sole(i, 0, 2), 0), (sole(i + 1, -2, 0), .025), (coil(1, -3 + i, 2), .01), (coil(2 * i, 1, -2), .03), (low(i, 3, 0, .14), 0), (puff('pneumatic/air_burst_02', .03 + .08 * i, .3, 1, -3, 300, 6000), .015), (rush('sweep/blade_01', 0, .34, .1, 0, 70, 4000, -4), .08), dur=.62))      # both heels push off him, the springs let go together
    r.takes('back', 3, lambda i: mix((sole(i + 2, 2, 0), 0), (coil(1 if i % 2 else 2 * i, 3 + i, 0), .01), (puff('pneumatic/air_burst_02', .05 + .1 * i, .18, 3, -8, 400, 6000), .01), dur=.4))
    r.takes('over', 3, lambda i: mix((rush('sweep/stick_0' + '312'[i], 0, .3, .1, -3, 90, 4500, 0), 0), (rush('sweep/stick_0' + '123'[i], 0, .24, .07, 1, 120, 5500, -4), .16), (decay(coil(1, 4, -14), .2), .12), dur=.45))      # she turns over his head

def frost():
    r = Robot('frost', SKIN['frost']); FLOE = ['ice/crack_01', 'ice/crack_03', 'ice/crack_04', 'ice/smash_01', 'ice/smash_03', 'ice/smash_04', 'ice/smash_05', 'ice/break_01', 'ice/break_02']
    def grows(i): q = np.random.default_rng(40 + i); t = np.cumsum(.02 + q.exponential(.03, 18) * np.linspace(.5, 3.2, 18)); t = t[t < .55]; return mix((few(FLOE, t, 40 + i, (-8, 0), (-10, 0), .07, .3, hpf=200, lpf=6000), 0), (env(rec('steam/hiss_04' if i % 2 else 'steam/hiss_01', .5 + i, 1.6 + i, hpf=900, lpf=6000), (0, -12), (.1, -2), (.5, -9), (1.1, -40)) * g(-9), 0), (env(rec('scrape/rock_01', .1, 1.2, pitch=-7, hpf=60, lpf=900), (0, -10), (.15, 0), (.6, -8), (1.1, -36)) * g(-8), 0), dur=1.15)      # it runs out from the middle: fast and dense, then single cracks at the rim
    r.takes('grow', 3, grows)
    sheet = lambda i, p, db=0: env(rec(['stress/boat_hull_01', 'stress/closet_door_01', 'stress/spring_door_01'][i % 3], [5.3, .1, .15][i % 3], [5.8, .5, .5][i % 3], pitch=p, hpf=180, lpf=3800), (0, -9), (.06, 0), (.2, -9), (.34, -36)) * g(db)
    r.takes('creak', 5, lambda i: mix((few([f for f in FLOE if f != 'ice/crack_01'], [0, .05 + .02 * (i % 3), .13 + .015 * i], 60 + i, (-7, -2), (-7, 0), .07, .25, hpf=200, lpf=7500), 0), (sheet(i, -4 + 2 * (i % 3), -7), .012), (decay(rec('glass/crunch_boot_01', 2.05 + .02 * i, 2.35, pitch=-3 + i % 2, hpf=300, lpf=6500), .12) * g(-4), .004), dur=.36))      # weight on a thin sheet
    def melts(i): q = np.random.default_rng(80 + i); a = np.sort(q.uniform(.0, .55, 6)); b = np.sort(q.uniform(.1, .85, 5)); return mix((few(FLOE, a, 80 + i, (-3, 5), (-12, -4), .06, .22, hpf=500, lpf=9000), 0), (env(rec('ambience/tokyo_rain_drain_01', 1.2 + 2.6 * i, 2.4 + 2.6 * i, hpf=250, lpf=5000), (0, -20), (.25, -3), (.6, -4), (1.05, -34)), 0), (few(['ice/crack_06', 'ice/crack_09'], b, 90 + i, (-9, -5), (-14, -8), .05, .2, lpf=3000), 0), dur=1.05)      # last splinters let go, then only water
    r.takes('melt', 2, melts)

def anubis():
    r = Robot('anubis', SKIN['anubis']); slab = lambda i, a, d, p=-8, db=0: rec(['scrape/rock_01', 'scrape/on_stone_06', 'debris/rocks_bag_01'][i % 3], a, a + d * st(p), pitch=p, hpf=50, lpf=2600, fin=.01, fout=.05) * g(db)
    bronze = lambda i, p=-6, db=0, t=.6: thud(['bell/temple_otagi_02', 'bell/gong_sabi_01', 'bell/gong_sabi_02', 'bell/gong_01'][i % 4], p, t, db, 3500, 1.3)
    r.takes('palm', 3, lambda i: mix((env(slab(0, .05 + .1 * i, .34, -5 - i), (0, -12), (.1, 0), (.22, -4), (.34, -30)), 0), (low(i, 0, -2, .12), .27), (thud('impact/on_concrete_0' + '257'[i], -7, .12, -2, 2500), .27), (bronze(i, -4, -11, .35), .275), dur=.6))      # the wrist of stone turns and stops
    r.takes('pull', 3, lambda i: mix((env(slab(0, .05, .95, -9), (0, -14), (.12, -3), (.45, 0), (.62, -8), (.95, -36)), 0), (env(rec('debris/rocks_bag_01', .3 + .8 * i, 1.5 + .8 * i, pitch=-6, hpf=60, lpf=2200), (0, -16), (.4, 0), (.58, -6), (.95, -34)) * g(-2), 0), (env(rec('percussion/bassdrum_rub10_01', .3 + .5 * i, 1.4 + .5 * i, lpf=300), (0, -20), (.4, 0), (.58, -6), (.95, -34)) * g(-8), 0), (thud('impact/on_concrete_0' + '146'[i], -9, .2, -4, 1800), .5), dur=.98))      # the other one is dragged in over the stone and stops against him
    r.takes('push', 3, lambda i: mix((low(i, -7, 6, .55), 0), (thud('impact/barrel_boom_01', -8 + i, .5, 0, 1200, 1.2), 0), (env(rec('thunder/roll_01', .35 + .5 * i, 1.45 + .5 * i, pitch=-2, hpf=40, lpf=1500), (0, -3), (.07, 0), (.35, -9), (1.0, -36)) * g(1), .005), (bronze(i + 1, -9, -6, .8), .004), (env(slab(2, .5 + 1.2 * i, .7, -4), (0, -4), (.1, 0), (.7, -34)) * g(-7), .05), dur=1.15))      # a front of air, dust runs after it
    r.loop('draw', lambda: mix(bed('percussion/bassdrum_rub10_01', 2.6, .3, 2.5, pitch=-4, lpf=600), bed('scrape/gong_01', 2.6, 1, 5.5, pitch=-6, hpf=150, lpf=1800) * g(-4), extend(rec('scrape/rock_01', .1, 1.1, pitch=-11, hpf=50, lpf=900), 2.6, seed=3) * g(-3)))

def brass():
    r = Robot('brass', SKIN['brass']); jet = lambda i, d, db=0, p=-3: puff('steam/burst_0' + '1268'[i % 4], .02, d, p + i % 3, db, 350, 7000, .02)
    stroke = lambda i, p=0, db=0, t=.2: thud(['pneumatic/exhaust_vent_05', 'pneumatic/exhaust_vent_06', 'pneumatic/exhaust_vent_07', 'pneumatic/exhaust_vent_08'][i % 4], p - 3, t, db, 5000, .5)
    valve = lambda i, p=-6, db=0, t=.2: thud(['mechanism/drawer_01', 'gear/column_shift_01', 'mechanism/toolcase_01', 'gear/column_shift_02'][i % 4], p, t, db, 5000)
    r.takes('gauge', 4, lambda i: mix((valve(i, -5 + i, 0, .14), 0), (stroke(i, -4, 1), .03), (jet(i, .26, -3), .045), (click(i, -5, -8), .1), (click(i + 1, -4, -10), .145), dur=.42))      # a valve lifts, one stroke goes into the boiler, the needle ticks on
    r.takes('full', 2, lambda i: mix((valve(i + 2, -8, 2, .25), 0), (thud('impact/barrel_drum_0' + '53'[i], -5, .3, -3, 2200), 0), (env(rec('steam/burst_04', .1 + .7 * i, 1.2 + .7 * i, pitch=-5, hpf=350, lpf=6500), (0, -10), (.06, 0), (.35, -6), (.9, -36)), .04), (few(['mechanism/toolcase_02', 'impact/lid_ring_02'], [.16, .25, .33, .43, .55], i, (-3, 1), (-15, -9), .06, .2, lpf=5000), 0), dur=1.05))      # the needle is at the end: the safety valve chatters
    r.takes('load', 3, lambda i: mix((valve(i, -8, 1, .25), 0), (grow(warp(mix(bed('fire/furnace_roar_01', T(24) * 2, 0, None, lpf=1100), bed('steam/hiss_01', T(24) * 2, 2.5, 6.8, pitch=-3, hpf=300, lpf=4000) * g(-7)), [(0, -3), (T(24), 0), (9, 0)]), T(24), .06, -18, 1), 0), *[(valve(i + j, -9 + 2 * j, -8 + 2 * j, .1), T(24) * x) for j, x in enumerate((.42, .66, .83))], dur=T(24) + .08))      # the pressure climbs behind the piston
    r.takes('steam', 3, lambda i: mix((stroke(i, -7, 3, .3), 0), (env(rec('steam/burst_0' + '142'[i], .0, 1.2, pitch=-9, hpf=70, lpf=1100, fout=.2), (0, -12), (.09, -1), (.28, -6), (.7, -18), (1.15, -40)), 0), (low(i, -4, -1, .2), 0), (env(extend(rec('steam/torch_flow_01', .05, .8, pitch=-5, hpf=80, lpf=1100), 1.5), (0, -10), (.1, -2), (.3, -7), (.7, -18), (1.1, -40)), .01), (env(bed('fire/furnace_roar_01', 1.2, lpf=500), (0, 0), (.3, -8), (.9, -36)) * g(-4), 0), dur=1.2))      # the whole cylinder empties at once
    r.loop('press', lambda: mix(bed('steam/hiss_01', 2.6, 1.2, 6.8, pitch=-4, hpf=300, lpf=5500), bed('fire/furnace_roar_01', 2.6, pitch=-2, lpf=500) * g(-1)))

def onyx():
    r = Robot('onyx', SKIN['onyx']); claw = lambda i, p=-6, db=0, t=.08: thud('scrape/on_stone_0' + '12435'[i % 5], p, t, db, 5500, .3)
    fire = lambda i, d, p=-3: mix(rec('fire/torch_ignition_0' + '313'[i % 3], .1, .1 + d * st(p), pitch=p, fin=.004, fout=.02, hpf=90, lpf=5000)[:n(d)], bed('fire/furnace_roar_01', d, pitch=p, hpf=60, lpf=1200) * g(-7)); link = lambda i, p=-5, db=0: thud('chain/drop_0' + '12'[i % 2], p - 3, .16, db)
    r.takes('claw', 3, lambda i: mix((link(i, -5, -2), 0), *[(claw(i + j, -8 + 2 * j, -7 + j), .03 + .035 * j) for j in range(3)], (grow(warp(fire(i, CLAW * 2.2), [(0, -6), (CLAW, 4), (9, 4)]), CLAW, .1, -15, 2), 0), (rush('sweep/stick_0' + '321'[i], 0, .28, .08, -7, 60, 3500, 1), CLAW - .1)))      # the other hand opens, the furnace draws, it comes down
    def second(i):      # one long tear downwards, then the plate snaps free
        q = np.random.default_rng(7 + i); L = .24 + .02 * i; at = np.cumsum(q.uniform(.02, .04, 9) * np.linspace(1.3, .7, 9)); return mix((thud(['impact/metal_bang_04', 'impact/disk_bang_02', 'impact/metal_bang_03'][i], -7, .3, 1, 3200), 0), (low(i, -4, 3, .3), 0), *[(claw(i + j, -9 + q.uniform(-2, 2), -3 + j * .3, .07), float(t)) for j, t in enumerate(at) if t < L], (env(rec(['tear/can_crunch_09', 'tear/can_crunch_03', 'tear/can_crunch_08'][i], [1.15, .0, .45][i], [1.6, .45, .9][i], pitch=-8, hpf=100, lpf=4500), (0, -6), (.1, 0), (L, -4), (L + .12, -34)) * g(1), .01), (thud('impact/sheet_change_01', -6, .3, -2, 4500), L), (env(fire(i, .9), (0, -10), (.12, 0), (.9, -36)) * g(-5), .05), dur=1.1)
    r.takes('second', 3, second)
    r.takes('heal', 2, lambda i: mix((env(bed('fire/furnace_roar_01', 1.0, pitch=-2, hpf=60, lpf=1600), (0, -18), (.3, -1), (.4, 0), (1.0, -34)) * g(1), 0), (env(rec('fire/forge_ignition_0' + '31'[i], 0, .8, pitch=-3, hpf=90, lpf=3500, fout=.2), (0, 0), (.3, -7), (.8, -34)) * g(-1), .3), (env(rec('fire/coal_01', .05, .72, pitch=-4, hpf=300, lpf=6000), (0, 0), (.6, -26)) * g(-3), .36), (thud('ratchet/hoist_pawl_01', -7 + i, .12, -8, 3500), .46), (thud('mechanism/toolcase_02', -8 + i, .2, -8, 3000), .62), (link(i, -4, -9), .74), dur=1.05))      # the furnace draws breath and burns up, the plates pull together

ALL = dict(volt=volt, ronin=ronin, halo=halo, titan=titan, viper=viper, echo=echo, frost=frost, anubis=anubis, brass=brass, onyx=onyx)
if __name__ == '__main__':
    js = me + '/../clips/sig.json'; only = sys.argv[1:] or list(ALL); made = json.load(open(js)) if os.path.exists(js) else {}
    for name in only:
        robots.OUT.clear(); robots.LOOPED.clear(); ALL[name]()
        for k in [k for k in made if k.startswith(f'mix/sig/{name}_')]: del made[k]
        for k, x in robots.OUT.items():
            assert np.isfinite(x).all() and np.abs(x).max() > 0, k; f = k.replace('/', '_'); sf.write(f'{OUT}/{f}.flac', x * g(-3) / np.abs(x).max(), SR, subtype='PCM_16'); made['mix/sig/' + f] = sorted(USED[k])
        print(name, ' '.join(f'{k.split("/")[1]}:{len(x) / SR:.2f}' for k, x in robots.OUT.items()))
    json.dump(dict(sorted(made.items())), open(js, 'w'), indent=1)
