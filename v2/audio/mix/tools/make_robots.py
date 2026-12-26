#!/usr/bin/env python3
"""make_robots.py [robot ...]: the machine clips that the final mix makes again, from ../../library, into mix/clips/mix/bot (flac, 48 kHz mono).
Each stands in for the clip of the same name in design/machines (bot.json: replaces) or is new: "sick", the drive that fails under load.
Tools, hulls and skins are the ones of design/machines/build, so new and old clips of a robot belong to the same body. No oscillator.

Every robot gets one mechanism that nobody else has, in steps, joints and drive, and its own rhythm there:
  volt  traction motor and contactors, mains hum     frost  one slow piston, stroke by stroke, gas that escapes
  halo  a small jet with one pure tone, glazed china       titan  rust: every joint sticks, groans and breaks free
  anubis stone that grinds on stone, bronze           onyx   furnace and bellows, claws
  ronin strips and pawls   viper joint after joint    echo   springs and dampers   brass  a chuff with every step"""
import json, os, sys
me = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, me + '/../../design/machines/build')
import numpy as np, soundfile as sf
import dsp, robots
from dsp import *
from robots import Robot, A, H
OUT = me + '/../clips/mix/bot'; os.makedirs(OUT, exist_ok=True); rng = np.random.default_rng
SKIN = dict(volt=('impact/box_hit_04', -11, -1), ronin=('impact/pan_01', -14, -1.5), halo=('impact/jar_bang_03', -19, -1), titan=('impact/tank_machine_04', -15, 0), viper=('impact/sheet_hit_04', -17, -2), echo=('impact/plastic_drum_04', -13, -2), frost=('impact/hollow_thud_02', -18, -1), anubis=('bell/temple_otagi_02', -20, -2), brass=('impact/barrel_drum_05', -11, -3), onyx=('impact/metal_bang_04', -13, -1))
low = lambda i, p=0, db=0, t=.3, pool=(13, 4, 14, 3, 12): decay(sat(hit(f'impact/thump_low_{pool[i % len(pool)]:02d}', 0, .6, pitch=p, db=0), 5), t) * g(db)      # overdriven, so that a small loudspeaker still shows the weight
puls = lambda parts, dur: mix(*parts, dur=dur)

def fail(x, dur, seed, deep=9, gap=(.25, .8), hole=-26, stop=None, catch=None, rub=None):
    """A drive that fails under load: at uneven moments it is held (speed and level fall), drops out, and jerks back with a knock. `rub` is what grinds, loudest while the drive is held."""
    r = rng(seed); pts, lev, rb, ev, t = [(0, 0)], [(0, 0)], [(0, -14)], [], r.uniform(.1, .3)
    while t < dur - .55:
        d, w, o = deep * r.uniform(.5, 1), r.uniform(.1, .3), r.uniform(.04, .16); pts += [(t, 0), (t + w, -d), (t + w + o, -d * 1.2), (t + w + o + .05, 1.2), (t + w + o + .25, 0)]
        lev += [(t, 0), (t + w, -6), (t + w + .015, hole), (t + w + o, hole), (t + w + o + .012, 3), (t + w + o + .2, 0)]; rb += [(t - .02, -13), (t + w * .6, 0), (t + w + o, 1), (t + w + o + .06, -14)]
        if stop: ev.append((stop(int(r.integers(99))) * g(r.uniform(-5, 0)), t + w))
        if catch: ev.append((catch(int(r.integers(99))) * g(r.uniform(-4, 1)), t + w + o - .004))
        t += w + o + r.uniform(*gap)
    y = env(warp(extend(x, dur * 1.8, seed=seed), pts + [(dur * 3, 0)])[:n(dur)], *lev); parts = [y] + ev
    if rub is not None: parts.append(env(extend(rub, dur, seed=seed + 1), *rb))
    return mix(*parts, dur=dur)

def volt():
    r = Robot('volt', SKIN['volt'])
    relay = lambda i, p=0, db=0: decay(hit('airtool/riveter_start_0' + '56785'[i % 5], 0, .3, pitch=-3 + p, lpf=6500), .1) * g(db)                                   # a contactor: hard, dry, double
    hum = lambda dur, db=0, p=0: rec('hum/substation_01', .2, .2 + dur * st(p), pitch=p, hpf=70, lpf=2600, fin=.02, fout=.05) * g(db)                                    # contact microphone on a transformer
    tram = lambda i, dur, p=0, **k: extend(rec('motor/gantry_move_0' + '34'[i % 2], *[(.16, 2.06), (1.6, 3.35)][i % 2], pitch=p, fin=0, fout=0, **k), dur, seed=5 + i)      # axis motor at constant speed
    r.loop('idle', lambda: mix(hum(5.8), bed('hum/transformer_house_01', 5.8, db=-4), bed('electric/hum_buzz_01', 5.8, 1, 3.6, hpf=200, lpf=3500) * g(-10)))
    r.loop('arm', lambda: mix(bed('motor/crane_travel_02', 3.4, 1.0, 4.4, hpf=80, lpf=4200), tram(0, 3.4, -4, hpf=250, lpf=2600) * g(-5), hum(3.4, -4), (bed('electric/hum_buzz_01', 3.4, 1, 3.6, hpf=300, lpf=3000) * g(-11))))
    r.loop('leg', lambda: mix(tram(1, 3.4, -7, hpf=90, lpf=3000), hum(3.4, 2, 0), tram(0, 3.4, -9, hpf=90, lpf=1800) * g(-4)))
    r.takes('joint', 4, lambda i: mix(relay(i, 1, -3), (env(tram(i, .34, -1 + i, hpf=250, lpf=4500), (0, -14), (.05, 0), (.2, -2), (.33, -30)), .03), (relay(i + 2, -2, -5), .3), dur=.45))
    r.takes('step', 5, lambda i: mix(low(i, 2 - i % 3, 2, .3), (decay(hit(['impact/car_door_01', 'foot/paving_run_01', 'mechanism/toolcase_02', 'foot/paving_run_05', 'impact/car_door_02'][i], 0, .4, pitch=-6 + i, lpf=2600), .16) * g(-1), .001), (relay(i, 0, -7), .07 + .008 * i), (env(tram(i, .3, -6 + i % 3, hpf=150, lpf=3500), (0, -20), (.06, -1), (.16, -3), (.3, -30)) * g(-8), .07), (relay(i + 3, -4, -12), .26 + .012 * i), dur=.46))
    surge = lambda at, tail, p=0: env(mix(bed('electric/hum_buzz_01', at + tail, 1, 3.6, pitch=p, hpf=90, lpf=5000), hum(at + tail, -3, p)), (0, -20), (.04, -7), (at, 0), (at + .04, -10), (at + tail, -40))       # the mains takes the load: the hum swells up to the blow
    r.takes('effort', 5, lambda i: mix(relay(i, 2, 0), (env(tram(i, A + .35, -4 + i, hpf=200, lpf=5000), (0, -14), (.06, -4), (A, 0), (A + .04, -12), (A + .35, -36)), 0), (surge(A, .3, i % 3) * g(1), 0), (relay(i + 1, -2, -2), A)))
    r.takes('heave', 3, lambda i: mix(*[(relay(i + j, -2 - j, -2 * j), .06 * j) for j in range(3)], (env(tram(i, H + .5, -9 + i, hpf=110, lpf=4000), (0, -14), (.08, -4), (H, 0), (H + .05, -12), (H + .5, -36)), 0), (surge(H, .45, -2 + i) * g(2), 0), (relay(i + 3, -5, 0), H)))
    r.takes('land', 3, lambda i: mix(low(i, -2 + i, 3, .5), (decay(hit(['impact/car_door_01', 'mechanism/toolcase_02', 'impact/car_door_02'][i], 0, .5, pitch=-7 + i, lpf=2600), .3), .001), *[(relay(i + j, -2 - j, -4 - 2 * j), .05 + .055 * j) for j in range(3)], (surge(.12, .5, -1) * g(-5), .06), dur=.95))
    r.loop('sick', lambda: fail(mix(tram(1, 5.8, -6, hpf=90, lpf=3200), hum(5.8, 1, 3)), 3.4, 3, 11, (.12, .45), -34, lambda i: puls([(relay(i + j, j % 3, -3 - j % 4), .034 * j) for j in range(5)], .3), lambda i: mix(relay(i, -3, 3), (rec('electric/weld_sparks_01', .6 + .3 * (i % 9), .85 + .3 * (i % 9), fout=.1) * g(-1), 0)), mix(bed('electric/weld_sparks_01', 3.4, .6, 4.3, lpf=8000), bed('motor/crane_travel_02', 3.4, .9, 4.4, pitch=-7) * g(1))), None)

def frost():
    r = Robot('frost', SKIN['frost']); ram = lambda i, p=-6, db=0: decay(hit('airtool/chisel_start_0' + '86573'[i % 5], 0, .4, pitch=p, lpf=4200), .2) * g(db)
    gas = lambda i, d, db=0: rec('pneumatic/exhaust_vent_0' + '12867'[i % 5], .02, .02 + d, hpf=900, lpf=9000, fin=.004, fout=d * .7) * g(db)
    ice = lambda i, p=2, db=0: decay(hit('ice/smash_0' + '1345'[i % 4], 0, .4, pitch=p, hpf=1100), .09) * g(db)
    # A first version hammered a pneumatic chisel as the piston in idle, arms, legs and joints: easy to know, but it sounded like a wind-up toy (mass 2 of 10). Those are the track's again.
    comp = lambda dur, p, k=1: bed(f'pneumatic/compressor_run_0{k}', dur, pitch=p, hpf=45, lpf=3500); puff = lambda i, p=-6, db=0: decay(hit('pneumatic/exhaust_cycle_01', *[(.0, .5), (.95, 1.5), (1.9, 2.5), (2.8, 3.3), (3.6, 3.9)][i % 5], pitch=p, lpf=3000), .28) * g(db)
    r.takes('step', 5, lambda i: mix(low(i, -1 + i % 3, 4, .34, (15, 11, 12, 15, 11)), (decay(hit(['impact/oil_tank_parts_01', 'impact/oil_tank_parts_03', 'impact/oil_tank_parts_05', 'impact/oil_tank_parts_02', 'impact/oil_tank_parts_04'][i], 0, .6, pitch=-5 + i % 3, lpf=1500), .3) * g(-2), .002), (decay(rec('foot/gravel_step_0' + '12313'[i], .05 + .1 * i, .3 + .1 * i, pitch=-3, hpf=700, lpf=6000, fout=.15), .14) * g(-8), .004), (ice(i, -2 + i, -16), .015), (gas(i, .24, -8), .17 + .01 * i), dur=.5))      # a full tank on a sole that breaks the crust of ice, then the leg lets gas go
    r.loop('sick', lambda: fail(mix(comp(5.8, -5), bed('pneumatic/compressor_cycle_01', 5.8, .65, 2.9, pitch=-6, lpf=2500) * g(-2)), 3.4, 8, 9, (.2, .6), -30, lambda i: puff(i, -9, 1), lambda i: mix(puff(i, -5, 3), (decay(hit('impact/oil_tank_parts_0' + str(1 + i % 8), 0, .5, pitch=-6, lpf=1800), .3), 0), (gas(i, .5, -4), .01)), mix(bed('steam/hiss_03', 3.4, hpf=700, pitch=-3) * g(-6), extend(rec('scrape/rock_01', .1, .9, pitch=-8, lpf=2800), 3.4, seed=2))), None)

def halo():
    r = Robot('halo', SKIN['halo']); quiet = lambda x: bell(bell(bell(x, 416, -9, 5), 1389, -12, 6), 2637, -12, 6)                     # the tones of the F-22's fans go down: what stays is air and, in the drives that run by themselves, the lowest one. One pure tone is hers
    def jet(dur, p=0, seed=1, **k): return quiet_at(bed('jet/idle_01', dur, pitch=p, **k), p)
    def quiet_at(x, p): return bell(bell(bell(bell(x, 416 * st(p), -9 + 7 * (p >= 0), 5), 1389 * st(p), -12, 6), min(2637 * st(p), 9000), -16, 5), min(4070 * st(p), 12000), -20, 4)
    burn = lambda dur, a=6.0, p=0, **k: bell(flat(rec('jet/liftoff_flyby_01', a, a + dur * st(p), pitch=p, fin=0, fout=0, **k), .9, .1), 4780, -10, 4)     # an afterburner at work
    shell = lambda i, p=-6, db=0: decay(hit('debris/pots_0' + '15324'[i % 5], pitch=p), .05) * g(db); pop = lambda i, db=0: decay(hit('fire/forge_ignition_0' + '13'[i % 2], 0, .4, pitch=2 + i % 3, lpf=5000), .14) * g(db)
    def burst(at, tail, i, p=0, db=0):      # fuel in, the roar opens, cut at the blow
        L = at + tail; x = mix(burn(L, 4.0 + .6 * i, p, hpf=110, lpf=7000), jet(L, 3, hpf=200) * g(-3)); x = lp(x, 2500) + hp(x, 2500) * np.interp(np.arange(len(x)) / SR, [0, at, at + .05], [.15, 1.2, .3])
        return mix(env(x[:n(L)], (0, -22), (.05, -11), (at * .5, -6), (at, 0), (at + .05, -9), (at + .5 * tail, -17), (L, -42)), (pop(i, -7), .015)) * g(db)
    r.loop('idle', lambda: mix(jet(5.9, 0, hpf=130, lpf=7500), bed('hum/turbine_hall_01', 5.9, pitch=5, hpf=120, lpf=2500, db=-5)), 2)
    r.loop('leg', lambda: mix(jet(3.4, -3, hpf=100, lpf=6000), burn(3.4, 5.2, -2, hpf=90, lpf=3000) * g(-3)), 3)
    def spool():      # the arm's grain bed: the same jet from idle to full power, darker and slower at the start
        x = warp(jet(7.0, 1, hpf=140), [(0, -9), (2.4, 2), (9, 2)])[:n(2.9)]; b = burn(2.9, 5.0, 0, hpf=200, lpf=8000); k = np.linspace(0, 1, len(x)) ** 1.6; return lp(x, 2600) * (.8 + .2 * k) + hp(x, 2600) * (.15 + .85 * k) + b[:len(x)] * .7 * k
    r.add('spool', spool, a=0, b=0)
    r.loop('strain', lambda: mix(burn(3.2, 5.0, 1, hpf=150, lpf=8000), jet(3.2, 5, hpf=400) * g(-4)), 3)
    r.takes('effort', 5, lambda i: burst(A, .4, i, 1 - i % 3)); r.takes('heave', 3, lambda i: burst(H, .6, i + 2, -2 + i))
    r.takes('jump', 3, lambda i: mix(burst(.12, .75, i, -1 + i, 0), (shell(i, -9, -8), .01), dur=.95))
    cup = lambda i, p=0, db=0, t=.16: decay(hit('glass/clink_01', 0, .45, pitch=-5 + p, hpf=700, lpf=11000), t) * g(db); saucer = lambda i, p=0, db=0: decay(hit('debris/pots_0' + '15324'[i % 5], 0, .4, pitch=4 + p, hpf=500), .09) * g(db)
    r.takes('joint', 4, lambda i: mix(env(burn(.3, 4.5 + i, 3, hpf=500, lpf=9000), (0, -30), (.03, 0), (.1, -5), (.3, -34)), (shell(i, -5, -5), .12 + .02 * i), (cup(i, 7 - i, -13, .07), .125 + .02 * i), (decay(hit('ratchet/drill_click_0' + '1425'[i], 0, .2, pitch=-2), .05) * g(-9), .02), dur=.36))      # a steering nozzle opens, the flap stops on its shell
    r.takes('step', 5, lambda i: mix(low(i, 6 - i % 3, -2, .13, (1, 5, 2, 4, 3)), (saucer(i, i % 3 - 1, 0), 0), (cup(i, (0, 2, -1, 1, 3)[i], -5), .003), (saucer(i + 2, 3, -8), .055 + .006 * i), (shell(i, -8 + i % 3, -5), .004), (env(burn(.34, 4.2 + .8 * i, 2, hpf=350, lpf=9000), (0, -30), (.05, 0), (.14, -7), (.34, -36)) * g(-6), .075), dur=.36))      # a cup set down on a saucer: the toe, a breath later the heel, then a short push of the calf thruster
    r.takes('stall', 3, lambda i: mix(env(warp(jet(2.4, 1, hpf=120), [(0, 0), (.3, -4), (1.1, -12)])[:n(1.1)], (0, 0), (.4, -8), (.55, -3), (1.1, -36)), *[(pop(i + j, 2 - 2 * j), t) for j, t in enumerate([.02, .14, .31, .42])], dur=1.15))
    r.add('up', lambda: mix(*[(decay(hit('electric/spark_ignition_0' + str(1 + j)), .05) * g(-11), .02 + .11 * j) for j in range(3)], (pop(1, -2), .36), (env(warp(mix(jet(6, 0, hpf=90), bed('steam/torch_flow_01', 6, hpf=300, db=-9)), [(0, -12), (1.6, 0), (9, 1)])[:n(2.6)], (0, -22), (.3, -8), (1.6, 0), (2.6, -12)), .36), dur=3.0), b=.4)
    r.add('down', lambda: mix(pop(0, 0), (env(warp(jet(5, 0, hpf=60), [(0, 0), (2.2, -14), (9, -14)])[:n(2.2)], (0, 0), (1.2, -10), (2.2, -38)), 0), (shell(2, -12, -5), 1.5), dur=2.3), b=.4)
    r.loop('sick', lambda: fail(mix(jet(5.8, -4, hpf=90, lpf=2600), burn(5.8, 4.5, -4, hpf=90, lpf=2200) * g(-3)), 3.2, 5, 5, (.2, .6), -24, lambda i: pop(i, 4), lambda i: mix(pop(i + 1, 5), (pop(i, 0), .07)), bed('fan/noisy_bearing_01', 3.2, pitch=-7, hpf=200, lpf=3000)), None)

def titan():
    r = Robot('titan', SKIN['titan'])
    CR = [('stress/closet_door_01', .3, 1.3), ('stress/rusty_gate_01', .6, 1.6), ('stress/closet_door_01', 1.9, 2.9), ('stress/rusty_gate_01', 2.6, 3.6), ('stress/closet_door_01', 3.4, 4.4), ('stress/spring_door_01', .9, 1.9), ('stress/rusty_gate_01', 4.6, 5.6)]
    def creak(i, dur, p=-12, db=0):      # hinges of a door and a gate, an octave down: the hinge of something that weighs as much as a car
        x = rec(*CR[i % 7], pitch=p - 2, lpf=1700, hpf=90); x = x[:n(dur)] if len(x) >= n(dur) else x; return fade(flat(x, .5, .08), .02, dur * .35) * g(db)
    rust = lambda i, d=.35, db=0: decay(rec('debris/rocks_bag_01', .1 + .23 * (i % 7), .1 + .23 * (i % 7) + d, hpf=1200, lpf=7000, fin=.02, fout=d * .7), d * 1.4) * g(db); clunk = lambda i, p=0, db=0: decay(hit('impact/tank_machine_0' + '1456'[i % 4], 0, .8, pitch=p), .45) * g(db)
    r.loop('idle', lambda: mix(extend(bed('engine/diesel_idle_01', 5.9, pitch=-3, hpf=40, lpf=2600), 8.2, seed=4), extend(rec('engine/diesel_stop_03', .1, 1.7, pitch=-1, lpf=3500, fin=0, fout=0), 8.2, seed=3) * g(-6), (creak(1, .7, -15, -17), 2.1), (creak(4, .6, -14, -19), 6.0), dur=8.2), None)      # a tractor at the lowest revs it can hold: every stroke by itself
    r.loop('arm', lambda: mix(bed('hydraulic/loader_bucket_04', 4.2, hpf=60, lpf=2500, pitch=-2), bed('engine/diesel_work_01', 4.2, 0, 4.6, lpf=1800, db=-2), *[(creak(j, .8, -11 - j % 3, -5 - 2 * (j % 2)), t) for j, t in enumerate([.1, 1.25, 2.2, 3.3])], dur=4.2), None)
    r.loop('leg', lambda: mix(flat(rec('engine/bulldozer_tracks_01', 6.4, 10.4, hpf=90, lpf=850, fin=0, fout=0), .5, .4), bed('engine/tank_drive_01', 4.0, lpf=800, db=-4), *[(creak(j + 3, .7, -14 + j % 2, -6), t) for j, t in enumerate([.3, 1.5, 2.9])], dur=4.0), None)
    r.takes('joint', 4, lambda i: mix(creak(i, .42, -12 + i, 0), (clunk(i, 3, -2), .36 + .02 * i), (rust(i, .25, -13), .38), dur=.72))      # it sticks, groans, breaks free with a jerk
    r.takes('effort', 5, lambda i: mix(drive('engine/diesel_rev_05', 1.7 + .12 * i, 3.6 + .12 * i, A, .7, bend=-3, back=-8, pitch=-1 - .5 * i, db=0), (creak(i + 2, .3, -10, -5), .02), (clunk(i, 4, -9), .24)))
    r.takes('heave', 3, lambda i: mix(drive('engine/diesel_rev_05', 1.5 + .3 * i, 4.7, H, 1.0, bend=-3, back=-7, pitch=-2, db=0), (creak(i, .5, -13, -4), .04), (clunk(i + 1, 1, -7), .44)))
    r.takes('step', 5, lambda i: mix(decay(hit(*[('impact/concrete_slam_01', 0, .7), ('impact/pile_driver_05', 0, .7), ('impact/metal_bang_02', .3, 1.1), ('impact/concrete_slam_02', 0, .7), ('impact/crane_bang_01', 0, .7)][i], pitch=[-4, -3, -2, -3, -5][i], lpf=3500), .5) * g(4), (low(i, 0, 2, .45, (9, 7, 10, 8, 6)), 0), (creak(i + 1, .33, -13 + i % 3, -5), .1 + .02 * (i % 3)), (rust(i, .3, -12), .05), dur=.56))
    r.takes('land', 3, lambda i: mix(decay(hit(['impact/concrete_slam_01', 'impact/pile_driver_05', 'impact/concrete_slam_02'][i], 0, .9, pitch=-5, lpf=3500), .7) * g(3), (low(i, -3, 3, .6, (9, 7, 10)), 0), (creak(i + 2, .6, -14 + i, -2), .12), (rust(i, .6, -7), .06), (clunk(i, 0, -6), .5), dur=1.1))
    r.takes('latch', 5, lambda i: mix(clunk(i, 2 + i % 3, 0), (creak(i, .22, -8 + i % 3, -5), .03), (rust(i, .2, -11), .02)))
    crank = lambda a, d, db=0: rec('engine/diesel_crank_01', a, a + d, db=db, fin=.01, fout=.12, hpf=35)
    r.add('up', lambda: mix(crank(1.9, .75, 0), (clunk(2, -3, -3), .74), (creak(3, .4, -14, -8), .85), (crank(1.9, 1.5, 2), 1.25), (rec('engine/diesel_rev_06', .1, 1.2, pitch=-4, fout=.5) * g(2), 2.45), (rust(2, .4, -10), 2.5), dur=3.5), b=.5)      # the first try fails
    r.loop('sick', lambda: fail(mix(bed('engine/diesel_work_01', 5.8, 0, 6.8, lpf=2200), bed('hydraulic/loader_bucket_01', 5.8, hpf=300, pitch=-5, db=-5)), 3.6, 6, 8, (.25, .6), -18, lambda i: creak(i, .3, -11, -2), lambda i: mix(clunk(i, 0, 5), (rust(i, .3, -5), .02)), mix(creak(1, 1.0, -12), (creak(5, 1.0, -13), .9), (creak(3, .9, -11), 1.9))), None)

def anubis():
    r = Robot('anubis', SKIN['anubis'])
    stone = lambda dur, p=-8, seed=1, db=0: flat(extend(rec('scrape/rock_01', .05, 1.0, pitch=p, hpf=70, lpf=3800, fin=0, fout=0), dur, seed=seed), .8, .1) * g(db)                            # one real block drawn over another; no motor in it, so nothing can bark
    slab = lambda dur, p=-3, seed=1, db=0: grains('debris/rocks_bag_01', dur, None, 40, (.03, .07), seed=seed, pitch=(p - 2, p + 2), hpf=300, lpf=4500) * g(db)
    bell_ = lambda i, p=0, db=0, t=.4: decay(shelf(hit(['bell/temple_otagi_01', 'bell/temple_otagi_04', 'bell/temple_otagi_03'][i % 3], 0, 1.2, pitch=p), 400, -5), t) * g(db); block = lambda i, p=-5, db=0: decay(hit(['impact/on_concrete_02', 'impact/concrete_slam_02', 'impact/on_concrete_03', 'impact/on_concrete_01', 'impact/concrete_slam_01'][i % 5], 0, .5, pitch=p, lpf=4500), .2) * g(db)
    hold = lambda x, at, tail, back=-24: env(x[:n(at + tail)], (0, -12), (.05, -5), (at - .02, 0), (at + .04, back), (at + tail, -44))
    toll = lambda i, p=-14, db=0, t=.9: decay(shelf(hit(['bell/temple_otagi_02', 'bell/gong_sabi_01', 'bell/gong_sabi_02'][i % 3], 0, 1.7, pitch=p, lpf=2400), 900, -5), t) * g(db)      # a hollow pillar of bronze, struck and left alone: it hums, it does not ring
    sand = lambda dur, seed=1, db=0: grains('debris/rocks_bag_01', dur, None, 26, (.02, .05), seed=seed, pitch=(3, 7), hpf=2200, lpf=8000) * g(db)                                    # what runs through the joints
    deep = lambda dur, db=0, seed=1: bed('hum/substation_01', dur, pitch=-3, hpf=38, lpf=170) * g(db)                                    # the floor of him: what three hundred kilos of hollow bronze do to a room
    r.loop('idle', lambda: mix(bed('hum/wind_generator_mechanics_01', 5.9, pitch=-11, hpf=40, lpf=420), deep(5.9, 0, 1), bed('scrape/gong_01', 5.9, 1, 5.5, pitch=-12, hpf=60, lpf=700) * g(-9), stone(5.9, -16, 11, -15), sand(5.9, 12, -25), (env(stone(.8, -12, 21), (0, -20), (.3, 0), (.8, -32)) * g(-2), 1.5), (toll(1, -17, -13, .9), 1.55), (env(stone(.5, -10, 22), (0, -18), (.2, 0), (.5, -30)) * g(-5), 4.1)), 2)      # the mass itself hums, sand runs in it; twice in six seconds a joint of stone settles. No motor
    r.takes('land', 3, lambda i: mix(block(i + 1, -9 + i, 4), (low(i, -4, 4, .55, (9, 7, 10)), 0), (toll(i, -13 + i, -8, .8), .004), (env(slab(.7, -5, 80 + i), (0, -4), (.08, 0), (.7, -34)) * g(-5), .05), (block(i + 3, -11, -5), .16 + .02 * i), dur=1.1))      # a pillar is set down, tips once onto its edge, dust runs out
    r.takes('toll', 3, lambda i: mix(toll(i, -12 - i, 0, 1.0), (low(i, -5, -4, .3), 0), dur=1.25))                                                                  # a heavy blow against him: the whole figure answers
    r.loop('arm', lambda: mix(stone(3.4, -6, 3), slab(3.4, -2, 4, -8), bed('hum/wind_generator_mechanics_01', 3.4, pitch=-9, hpf=50, lpf=500, db=-6), deep(3.4, -1)), 6)
    r.loop('leg', lambda: mix(stone(3.6, -12, 5), slab(3.6, -7, 6, -7), bed('hum/wind_generator_mechanics_01', 3.6, pitch=-12, hpf=45, lpf=400, db=-4), deep(3.6, 1)), 6)
    r.loop('strain', lambda: mix(stone(3.2, -14, 7), slab(3.2, -10, 8, -5)), 6)
    r.takes('joint', 4, lambda i: mix(env(stone(.36, -9 + i, 20 + i), (0, -10), (.05, 0), (.24, -3), (.36, -30)), (block(i, -4 + i, -3), .27 + .02 * i), (bell_(i, -5 + i, -13, .3), .28 + .02 * i), dur=.6))
    r.takes('effort', 5, lambda i: mix(hold(stone(.9, -7 + i, 30 + i), A, .4), (hold(deep(.9, 1), A, .4), 0), (hold(slab(.9, -3, 40 + i), A, .35) * g(-7), 0), (block(i, -3, -10), .02)))
    r.takes('heave', 3, lambda i: mix(hold(stone(1.3, -12 + i, 50 + i), H, .5), (hold(deep(1.3, 2), H, .5), 0), (hold(slab(1.3, -7, 60 + i), H, .45) * g(-5), 0), (low(i, -2, -8, .3), .02)))
    r.takes('step', 5, lambda i: mix(block(i, [-9, -4, -7, -3, -10][i], [4, 2, 3, 1, 4][i]), (low(i, [-5, -1, -3, 0, -6][i], 6, .42, (4, 9, 2, 7, 4)), 0), (bell_(i, [-7, -4, -5, -2, -9][i], -4, .9), .003), (env(stone(.26, [-6, -2, -9, -4, -7][i], 70 + i), (0, -14), (.04, 0), (.26, -30)) * g([-6, -10, -8, -13, -5][i]), [.17, .21, .19, .22, .16][i]), dur=.5))      # a block set down, a bell held by a hand, the heel drags
    r.loop('sick', lambda: fail(mix(stone(5.8, -8, 9), bed('hum/wind_generator_mechanics_01', 5.8, pitch=-6, lpf=900, db=-3)), 3.4, 12, 8, (.2, .55), -30, lambda i: block(i, -8, 3), lambda i: mix(block(i, -2, 3), (bell_(i, -11, -3, .25), 0), (env(slab(.3, 0, i), (0, 0), (.3, -26)) * g(-2), .01)), extend(rec('scrape/disk_on_concrete_02', .3, 1.3, pitch=-9, lpf=3200), 3.4, seed=4)), None)

def onyx():
    # Four fifths of the first version lay below 120 Hz: on a laptop an empty hum. Fire, forged plate and claws now also fill 150 to 2500 Hz. The weight below stays: without it a listener heard a hollow crate.
    robots.HULL['onyx'] = [(56, 4, 1), (250, 1, .8), (760, 3, .8), (5000, -5, .6)]
    r = Robot('onyx', SKIN['onyx']); fire = lambda dur, p=3, db=0, a=0.: bed('fire/furnace_roar_01', dur, a, pitch=p, hpf=45, lpf=6000) * g(db)
    flame = lambda dur, p=7, db=0, a=0.: level(mix(sat(bed('fire/furnace_roar_01', dur, a, pitch=p, hpf=130, lpf=5000), 9), bed('steam/torch_flow_01', dur, pitch=p - 13, hpf=250, lpf=2600) * .5), -18) * g(db)      # the same furnace, its tongues instead of its rumble
    forged = lambda i, p=0, db=0, t=.3: decay(mix(hit(['impact/hung_metal_09', 'impact/hung_metal_01', 'impact/hung_metal_08', 'impact/hung_metal_07', 'impact/hung_metal_03'][i % 5], 0, .9, pitch=p - 4, hpf=110, lpf=2600), hit(f'anvil/hot_steel_0{i % 3 + 1}', 0, .7, pitch=p - 15, hpf=200, lpf=3200) * g(-3)), t)[:n(2.4 * t)] * g(db)      # hammer on thick hot steel: short, dark, no bell
    plate = lambda i, p=0, db=0: decay(shelf(hit(['impact/metal_boom_01', 'impact/metal_bang_01', 'impact/hung_metal_07', 'impact/metal_bang_02'][i % 4], 0, .9, pitch=p), 2200, -8), .4) * g(db)
    claw = lambda i, p=-6, db=0: decay(sat(hit('scrape/on_stone_0' + '12435'[i % 5], 0, .4, pitch=p - 5, lpf=5000), 8), .13) * g(db - 1); whoomp = lambda i, p=-3, db=0: rec('fire/torch_ignition_0' + '313'[i % 3], *[(0, .9), (0, .8), (.12, .9)][i % 3], pitch=p, fin=.001, fout=.4) * g(db)
    link = lambda i, p=-8, db=0: decay(hit('chain/drop_0' + '12'[i % 2], pitch=p, lpf=4500), .16) * g(db); coal = lambda i, d, db=0: rec('fire/coal_01', .02 + .09 * (i % 4), .02 + .09 * (i % 4) + d, pitch=-3, hpf=400, lpf=6000, fout=d * .5) * g(db)
    def draw(d, p=-9, db=0):      # leather and air: the lungs fill, thinner and higher towards the end
        x = extend(rec('pneumatic/suction_vent_01', .3, 1.6, pitch=p, hpf=180, lpf=2400), d); return env(sweepband(x, [(0, 330), (d, 950)], 1.1), (0, -26), (d * .35, -9), (d * .9, 0), (d, -30)) * g(db)
    def rip(i, d, db=0, p=-8): return mix(*[(claw(i + j, p + (j % 3) - j * .4, -1.1 * j), d * j / 4) for j in range(4)]) * g(db)
    def bellows(rate, dur, p, db=0):      # the fire is fanned: air in, flame up, again and again
        x = mix(fire(dur, p), flame(dur, p + 4, 1)); t = np.arange(len(x)) / SR * rate % 1; e = np.interp(t, [0, .12, .45, .8, 1], [-14, 0, -3, -12, -14]); k = np.interp(t, [0, .12, .5, 1], [.1, 1, .3, .1]); return (lp(x, 700) + hp(x, 700) * k) * g(e) * g(db)
    def rest():      # the furnace with the door half shut: he drags air in, the lid falls, the fire answers; the second breath is the shorter one, and the chain settles
        L = 5.2; o = [fire(L, 2, 0), env(flame(L, 5, 0), (0, -24), (1.05, -22), (1.22, 4), (1.7, -4), (2.5, -17), (3.45, -22), (3.6, 6), (4.05, -1), (4.8, -22), (L, -22))]
        for at, d, i in ((.05, 1.05, 0), (2.7, .8, 1)): o += [(draw(d, -9 + i, 5), at), (forged(i + 1, -9, -5, .16), at + d + .01), (low(i, 1, -8, .2), at + d + .01), (coal(i, .5, -3), at + d + .1), (coal(i + 2, .4, -6), at + d + .45), (link(i, -10, -7), at + d + .62), (link(i + 1, -8, -10), at + d + .75)]
        return mix(*o, dur=L)
    r.loop('idle', lambda: cyc(rest(), 4.8, .3), None)
    r.loop('arm', lambda: cyc(mix(bellows(3.2, 3.76, 5), bed('fan/extractor_01', 3.76, 2.6, 6.9, pitch=-5, lpf=900, db=-7)), 1 / 3.2, .2), None)
    r.loop('leg', lambda: cyc(mix(bellows(2.2, 4.1, 0), bed('fan/extractor_01', 4.1, 2.2, 6.9, pitch=-8, lpf=700, db=-6)), 1 / 2.2, .2), None)
    r.takes('step', 5, lambda i: sat(mix(low(i, -2 + i % 3, 5, .34, (12, 16, 11, 12, 16)), (plate(i, -7 + i, 1)[:n(.35)], .001), (forged(i, -8 + i % 3, -1, .2)[:n(.3)], .003), *[(claw(i + j, -5 - j, 0 - 1.5 * j), .014 + .034 * j + .004 * i) for j in range(3)], (whoomp(i, -3, -8)[:n(.35)], .11), (link(i, -9, -8), .15 + .01 * i), dur=.48), 5))      # three claws bite one after the other, the fire answers, the chain falls back
    # Before a blow the bellows drag air in, and in; at the blow the door flies open.
    def blow(at, tail, i, p, db): return mix((draw(at, -8 + i % 3, 6), 0), (env(fire(at + tail, 3 + i % 3, 4), (0, -14), (.06, -8), (at, 0), (at + tail, -34)), 0), (low(i, -1, 0, .3), at - .02), (env(flame(tail + .06, p, 2, .5 * i), (0, -14), (.05, 0), (tail * .4, -6), (tail, -34)), at - .05), (forged(i, -6, -2, .16), at - .02), (coal(i, .3, -9), at + .06)) * g(db)
    r.takes('effort', 5, lambda i: blow(A, .42, i, 8 - i % 3, 0)); r.takes('heave', 3, lambda i: blow(H, .54, i + 1, 5 - i, 1))
    r.takes('latch', 5, lambda i: mix(plate(i, -5 + i % 3, 2), (forged(i, -6 + i % 3, 0, .22), .001), (low(i, 0, 3, .3), 0), (rip(i, .08, 2), .004), (whoomp(i, -2 + i % 3, -4)[:n(.5)], .03)))
    r.takes('slam', 3, lambda i: mix(plate(i, -8 + i, 3), (forged(i + 2, -10 + i, 1, .45), .001), (low(i, -2, 5, .45), 0), (rip(i + 1, .12, 3, -10), .004), (env(flame(.8, 5, 0, i), (0, -12), (.06, 0), (.8, -34)), .03), (coal(i, .5, -8), .1)))
    # Struck: a hammered plate, then the fire goes up a third. No flinch in it, nothing rattles.
    def struck(i, t, tail, p): return mix(plate(i + int(p) % 3, p - 6, 3), (forged(i, p - 5, 1, t), .001), (low(i, p / 2, 4, t + .1), 0), (draw(tail * .6, -5 + p, -4), .16), (env(mix(flame(tail, 5, 1, .4 * i)[:n(.09)], (flame(tail, 9, 2, .4 * i + 1), .06)), (0, -20), (.05, -9), (.12, 0), (tail * .5, -7), (tail, -36)), .035), (coal(i, .3, -10), .09), dur=tail + .06)
    r.takes('light', 7, lambda i: sat(struck(i, .2, .42, [0, 3, -3, 1, 5, -5, 2][i]), 5)); r.takes('heavy', 6, lambda i: sat(struck(i + 1, .42, .72, [-3, 0, -6, -1, 2, -4][i]), 6))
    r.loop('sick', lambda: fail(mix(bellows(4.1, 5.8, 2), bed('fan/extractor_01', 5.8, 2.2, 6.9, pitch=-2, lpf=1500, db=-2)), 3.4, 14, 10, (.2, .6), -32, lambda i: plate(i, -9, 1), lambda i: mix(whoomp(i, 0, 5)[:n(.4)], (plate(i + 1, -3, 1), 0)), extend(rec('scrape/disk_01', .2, 1.4, pitch=-12, lpf=2600), 3.4, seed=6)), None)

def ronin():
    r = Robot('ronin', SKIN['ronin']); strip = lambda i, p=3, db=0: decay(hit('debris/ringing_clicks_0' + str(1 + i % 8), pitch=p, hpf=500), .1) * g(db)
    def run(seed, count, gap, db=0, p=-2): q = rng(seed); t = np.cumsum(q.uniform(*gap, count)); return mix(*[(strip(int(q.integers(8)), p + q.uniform(-3, 3), db - 9 * j / count - q.uniform(0, 3)), x) for j, x in enumerate(t)])
    r.takes('step', 5, lambda i: mix(low(i, 4 - i % 3, 1, .2, (5, 3, 6, 5, 3)), (decay(hit('impact/steel_on_steel_0' + '25368'[i], 0, .3, pitch=-9 + i, lpf=3000), .1) * g(-5), .001), (lp(run(60 + i, 6, (.02, .045), -10, -4), 5200), .05), dur=.42))      # narrow iron foot, then the skirt of strips runs through once
    def wave(i):      # it leaves him at full height and is gone after half a second: bright and near, then darker, lower and further away
        air = lambda a, d, lo, hi: rec('jet/liftoff_flyby_01', a, a + d, hpf=lo, lpf=hi, fin=.004, fout=.1); d = .72
        near = env(warp(air(.5 + .25 * i, 1.1, 500, 5200), [(0, 2), (d, -7)])[:n(d)], (0, -8), (.05, 0), (.17, -9), (.34, -24), (d, -50)); far = env(warp(air(.9 + .25 * i, 1.1, 120, 1100), [(0, 0), (d, -8)])[:n(d)], (0, -14), (.09, 0), (.28, -7), (.5, -18), (d, -40))
        return mix(whip('sweep/blade_01', .30, pitch=-3 - i), (near * g(-5), .02), (far * g(0), .03), (decay(hit('impact/lid_ring_0' + str(1 + i), 0, .6, pitch=-9 + i, lpf=2600), .4) * g(-15), .02), dur=.8)
    r.takes('wave', 3, wave)
    r.loop('sick', lambda: fail(mix(bed('gear/flywheel_gear_01', 5.8, pitch=-6, hpf=80, lpf=4500), bed('ratchet/coaster_lift_01', 5.8, pitch=-8, db=-7, lpf=2500)), 3.4, 9, 8, (.2, .5), -28, lambda i: decay(hit('chain/drop_0' + str(1 + i % 2), pitch=-5), .2), lambda i: mix(*[(rec('ratchet/hoist_pawl_02', .02, .16, pitch=-4 + j, lpf=5000) * g(-2 * j), .06 * j) for j in range(3)]), extend(rec('chain/grind_02', 0, 3, pitch=-5, lpf=4000), 3.4, seed=1)), None)

def viper():
    r = Robot('viper', SKIN['viper'])
    def zip_(j, p, db=0, d=.075): s = .2 + .045 * (j % 8); return mix(env(rec('servo/lens_focus_0' + '678'[j % 3], s, s + d * 1.3, pitch=p, hpf=300, lpf=6500), (0, -8), (d * .3, 0), (d * 1.1, -22)), (decay(rec('ratchet/wrench_click_' + ['02', '04', '06', '08', '09', '11'][j % 6], hpf=300, lpf=5000, pitch=-6), .04) * g(-6), d * .8)) * g(db)
    r.takes('step', 5, lambda i: mix((low(i, 1, 3, .2, (4, 5, 6, 4, 5)), 0), (decay(hit('impact/hollow_thud_0' + '14314'[i], 0, .4, pitch=-3 + i % 3, lpf=1800), .10), 0), (decay(hit('impact/steel_on_steel_0' + '13524'[i], 0, .3, pitch=-7 + i, hpf=250, lpf=5000), .05) * g(-7), .003),
        *[(decay(hit('impact/sheet_hit_0' + '246135'[(i + j) % 6], 0, .3, pitch=-1 + 2 * j, hpf=300, lpf=7000), .055 - .01 * j) * g(-4 - 2 * j), .022 + (.024 + .003 * i) * j) for j in range(3)], (low(i + 2, 5, -5, .10, (4, 5, 6, 4, 5)), .045 + .004 * i), *[(zip_(i + 2 * j, -6 + 2 * j, -9 - j), .11 + .066 * j) for j in range(4)], dur=.46))      # 200 kg on a sprung aluminium shin: heel and floor, then the scales of the leg settle one after the other, then the wave runs up the spine. Two shoes on paving, as it was, could have been anybody
    r.loop('sick', lambda: fail(bed('motor/drill_run_slow_02', 5.8, pitch=-3, hpf=90, lpf=3500), 3.2, 4, 7, (.1, .4), -34, lambda i: mix(*[(zip_(i + j, -9 - j, 0, .05), .045 * j) for j in range(4)]), lambda i: rec('servo/receipt_printer_01', .35 + .5 * (i % 6), .6 + .5 * (i % 6), hpf=400, pitch=-4, fout=.08), bed('servo/printer_axis_01', 3.2, 1.55, 6.9, pitch=-5, hpf=200, lpf=5000) * g(-2)), None)

def echo():
    r = Robot('echo', SKIN['echo']); body = lambda i, p=-7, t=.14: decay(hit('impact/tank_machine_0' + '35782'[i % 5], 0, .5, pitch=p, lpf=1500), t)      # what the coil is bolted to: without it every coil was a small, plasticky ratchet
    snap = lambda i, p=-11, db=0, t=.25: mix((decay(hit('spring/scissor_spring_0' + str(1 + i % 5), 0, .5, pitch=p - 4, lpf=3600), t), 0), (body(i, p / 2 - 2, min(.14, t * 1.3)) * g(-3), .001)) * g(db)
    twang = lambda i, p=-8, db=0: decay(hit('spring/release_01', .6, .95, pitch=p + i % 3), .4) * g(db); gum = lambda i, p=0, db=0: decay(hit(['mechanism/toolcase_02', 'impact/car_door_02', 'impact/car_door_01', 'impact/car_door_03', 'mechanism/toolcase_01'][i % 5], 0, .4, pitch=p - 3, lpf=2400), .13) * g(db)
# Trainers on springs: a fat rubber slap, the sole squeaks when it turns, and the boot spring is heard giving way and coming back, twice, the second time smaller and higher. Nobody else swings after a step.
    chirp = lambda i, db=0, p=0: env(warp(rec('stress/braking_metal_01', .6 + .9 * (i % 4), 1.1 + .9 * (i % 4), hpf=500, lpf=4200), [(0, 4 + p), (.04, 7 + p + i % 3), (.15, 3 + p), (.6, 3 + p)]), (0, -20), (.015, 0), (.07, -4), (.13, -34)) * g(db)
    boing = lambda i, p=0, db=0, t=.34: mix((decay(warp(hit('spring/release_01', .56, .95, lpf=5500), [(0, p - 11), (.05, p - 5), (.16, p - 8), (.5, p - 9)]), t), 0), (decay(warp(hit('spring/scissor_spring_0' + '1243'[i % 4], 0, .5, lpf=5000), [(0, p - 12), (.07, p - 7), (.5, p - 11)]), t * .7) * g(-3), .004)) * g(db)
    r.takes('step', 5, lambda i: mix((gum(i, 0, 3), 0), (decay(hit('impact/box_hit_0' + '14141'[i], 0, .3, pitch=1 + i % 3, lpf=2600), .07) * g(-4), .001), (low(i, 4, 1, .15, (5, 4, 3, 6, 5)), 0), (chirp(i, (-11, -40, -14, -9, -40)[i]), .012), (boing(i, i % 3 - 1, -1), .035), (boing(i + 1, 4 + i % 2, -9, .2), .17 + .012 * i), (snap(i + 2, -7, -17, .1), .30 + .01 * i), dur=.46))
    r.takes('land', 3, lambda i: mix((gum(i, -4, 4), 0), (gum(i + 1, -2, 1), .022), (low(i, 1, 3, .26, (5, 4, 3)), 0), (chirp(i + 1, -9, -3), .03), (boing(i, -6, 3, .55), .03), (boing(i + 1, 0, -4, .4), .26), (boing(i + 2, 5, -11, .24), .44), (snap(i, -9, -16, .14), .58), dur=.8))
    r.takes('jump', 3, lambda i: mix(*[(snap(i + j, -15 + 3 * j, -9 + 2 * j, .06), .034 * j) for j in range(4)], (chirp(i, -14, 2), .10), (boing(i, 0, 4, .5), .14), (gum(i, 3, -4), .14), (rec('pneumatic/air_burst_02', .05, .33, hpf=500, lpf=6000, fout=.2) * g(-12), .15), dur=.62))
    # Arms and legs: the old ones held a sweeping whirr that was taken for an aircraft. Now the coils close one after the other over a dry gear.
    coils = lambda dur, step, p, seed: (lambda q: mix(*[(snap(int(q.integers(9)), p + q.uniform(-2, 2), -q.uniform(0, 7), .07), .02 + step * j + q.uniform(-.02, .02)) for j in range(int(dur / step))], dur=dur))(rng(seed))
    r.loop('arm', lambda: mix(bed('motor/industrial_cycle_03', 4.2, 2.0, 6.7, pitch=3, hpf=140, lpf=3500), coils(4.2, .21, -9, 3) * g(0)), None)
    r.loop('leg', lambda: mix(bed('motor/industrial_cycle_03', 4.4, 2.0, 6.7, pitch=-3, hpf=70, lpf=2600), coils(4.4, .29, -13, 5) * g(1)), None)
    r.takes('joint', 4, lambda i: mix(*[(snap(i + j, -14 + 2 * j, -6 + 2.5 * j, .16), (0, .1, .19)[j]) for j in range(3)], (boing(i, -2 + i, -3, .22), .26), (gum(i, 2, -6), .3), dur=.55))
    # At rest: her fan, and a rack of loaded coils that never quite come to rest over it. The old bed was a ventilation shaft, any robot could have stood there.
    def rack(dur):
        q = rng(29); t = np.cumsum(q.exponential(.17, 80) + .035); return mix(*[(decay(snap(int(q.integers(9)), q.choice([-13, -10, -8, -15]), 0, .12), .1) * g(-q.uniform(6, 20)), x) if j % 4 else (boing(j, q.uniform(-7, -3), -q.uniform(9, 17), .3), x) for j, x in enumerate(t[t < dur - .4])], dur=dur)
    r.loop('idle', lambda: mix(bed('ambience/paper_factory_01', 5.05, pitch=2, hpf=140, lpf=2200), bed('motor/industrial_whirr_01', 5.05, .1, 2.3, pitch=-3, hpf=90, lpf=1500) * g(-6), rack(5.05) * g(1)))
    r.loop('sick', lambda: fail(bed('motor/industrial_cycle_04', 5.8, pitch=-4, hpf=70, lpf=3500), 3.4, 7, 8, (.15, .5), -32, lambda i: mix(snap(i, -15, 3, .4), (snap(i + 1, -11, -1), .06)), lambda i: mix(twang(i, -12, 4), (snap(i + 2, -13, 1), .05), (snap(i, -9, -4), .15)), bed('motor/industrial_whirr_01', 3.4, .1, 2.3, pitch=-8, lpf=3000) * g(-1)), None)

def brass():
    r = Robot('brass', SKIN['brass']); stroke = lambda i, p=0, db=0, t=.18: decay(hit('pneumatic/exhaust_cycle_01', *[(.28, .56), (1.69, 1.97), (2.54, 2.82), (1.16, 1.42), (3.10, 3.38), (1.97, 2.25)][i % 6], pitch=p, lpf=6000), t) * g(db)
    jet = lambda i, d=.3, db=0: rec('steam/burst_0' + '1212'[i % 4], .02, .02 + d, fin=.006, fout=d * .7, hpf=700) * g(db); boom = lambda i, p=-9, db=0: decay(hit('impact/barrel_drum_0' + str(1 + i % 6), pitch=p, lpf=2500), .4) * g(db)
    breath = lambda i, db=0, d=.3: env(rec('steam/hiss_03', .5 + .5 * (i % 5), .5 + .5 * (i % 5) + d, hpf=500, lpf=4200, fin=.01, fout=.05), (0, -14), (.05, 0), (d, -30)) * g(db)
    r.takes('step', 5, lambda i: mix(low(i, 0, 3, .24, (7, 8, 9, 8, 7)), (decay(hp(boom(i, -3 + i, -2), 260), .14), .002), (stroke(i, -2 + i % 3, -5, .12), .16 + .01 * i), (breath(i, -16), .18 + .01 * i), dur=.5))      # tread, boiler, and one chuff
    # Arms, legs and joint stay those of the track: opened up with an equaliser they lost their weight, rebuilt from single strokes they were clicks (both lost in a blind comparison)
    def limp(dur):      # the engine misses: strokes come late, weak or not at all, a rod binds, the pressure falls and comes back in a rush
        q, t, parts = rng(23), 0., []; press = lambda t: -5 + 5 * np.sin(2 * np.pi * t / 3.1)
        j = 0
        while t < dur:
            k = q.random()
            if k < .52: parts += [(stroke(j, q.uniform(-9, 0), q.uniform(-6, 0) + press(t), q.uniform(.1, .3)), t), (decay(rec('motor/belt_drive_cycle_01', .1 + .8 * (j % 5), .4 + .8 * (j % 5), pitch=-7, lpf=3000), .15) * g(-6), t + .05)]
            elif k < .78: parts += [(boom(j, q.uniform(-13, -6), -5), t), (jet(j, q.uniform(.25, .6), -5), t + .02)]
            t += q.choice([.13, .24, .33, .55, .75], p=[.2, .3, .2, .2, .1]) * q.uniform(.85, 1.2); j += 1
        return mix(*parts, dur=dur)
    r.loop('sick', lambda: fail(limp(5.8), 3.6, 11, 9, (.2, .55), -30, lambda i: boom(i, -4, 2), lambda i: mix(boom(i, -12, 2), (jet(i, .5, 3), .01), (decay(hit('impact/jar_bang_0' + '1245'[i % 4], pitch=-6), .2), .05)), mix(bed('steam/hiss_01', 3.6, hpf=900) * g(-4), extend(rec('chain/grind_02', 0, 3, pitch=-9, lpf=2500), 3.6, seed=2))), None)

# The idle of a robot in its last third: far deeper than before (it was 1.6 semitones for VOLT): the machine stalls, almost dies and recovers.
def sag(name, src, deep, seed, knock):
    k = f'{name}/sag'; dsp._now[0] = k; USED[k] = {p: list(q) for p, q in USED.get(f'{name}/idle', {}).items()}
    robots.OUT[k] = fail(src, 5.2, seed, deep, (.3, .9), -22, None, knock)

resample = lambda x, p: np.interp(np.arange(int(len(x) / st(p))) * st(p), np.arange(len(x)), x)
ALL = dict(volt=volt, frost=frost, halo=halo, titan=titan, anubis=anubis, onyx=onyx, ronin=ronin, viper=viper, echo=echo, brass=brass)
DEEP = dict(halo=(5, 8), volt=(9, 1), frost=(9, 2), onyx=(8, 3), echo=(8, 4), brass=(9, 5), anubis=(7, 6), titan=(8, 7))
OLD = me + '/../../design/machines/content/clips/'
if __name__ == '__main__':
    js = me + '/../clips/bot.json'; only = sys.argv[1:] or list(ALL); made = json.load(open(js)) if sys.argv[1:] and os.path.exists(js) else dict(replaces={}, sources={}); allsrc = json.load(open(me + '/../../design/machines/sources.json'))
    for name in only:
        robots.OUT.clear(); robots.LOOPED.clear(); ALL[name](); O = robots.OUT
        if name in DEEP:      # idle: the new one, or the one of the track
            begin(f'{name}/sag'); own = f'{name}/idle' in O; x = O[f'{name}/idle'] if own else sf.read(f'{OLD}{name}/idle.flac')[0]; x = lp(x, 2600) if name == 'halo' else x
            if not own: USED[f'{name}/idle'] = {p: [] for p in allsrc[f'{name}/idle']}
            knock = {'halo': lambda i: hit('fire/forge_ignition_03', 0, .4, pitch=-2, lpf=4000), 'volt': lambda i: hit('airtool/riveter_start_05', 0, .3, pitch=-6), 'frost': lambda i: hit('airtool/chisel_start_08', 0, .4, pitch=-9), 'onyx': lambda i: rec('fire/torch_ignition_01', 0, .5, pitch=-4, fout=.3), 'echo': lambda i: hit('spring/scissor_spring_02', 0, .4, pitch=-13), 'brass': lambda i: hit('impact/barrel_drum_02', pitch=-10), 'anubis': lambda i: hit('impact/on_concrete_02', 0, .4, pitch=-8), 'titan': lambda i: hit('impact/tank_machine_04', 0, .5, pitch=-2)}[name]
            begin(f'{name}/sag'); O[f'{name}/sag'] = fail(x, 5.2, DEEP[name][1], DEEP[name][0], (.3, .9), -22, None, lambda i: level(knock(i), -24)); USED[f'{name}/sag'].update({p: [] for p in USED[f'{name}/idle']})
        # Five more steps: the contact of one take, the mechanism of another, at another moment and level. Three listeners in a row counted the same step in a walk of eight seconds.
        q = rng(sum(map(ord, name))); S5 = [O[f'{name}/step_{i}'] for i in range(1, 6)]; c = n(.055)
        for i in range(5):
            u, v = S5[i], S5[(i + 2) % 5]; k = f'{name}/step_{i + 6}'; begin(k); at = q.uniform(.045, .11); foot = decay(warp(u, [(0, 0), (1, 0)])[:n(.24)], .16); rest = fade(v[c:], .008, .05) * g(q.uniform(-9, 1))
            O[k] = mix((resample(foot, q.uniform(-2.5, 1.5)), 0), (resample(rest, q.uniform(-2, 2)), at)); USED[k] = {p: [] for j in (i, (i + 2) % 5) for p in USED[f'{name}/step_{j + 1}']}
        for d in (made['replaces'], made['sources']):
            for k in [k for k in d if k.startswith((name + '/', f'mix/bot/{name}_'))]: del d[k]
        for k, x in O.items():
            assert np.isfinite(x).all() and np.abs(x).max() > 0, k; id = 'mix/bot/' + k.replace('/', '_'); sf.write(f'{OUT}/{k.replace("/", "_")}.flac', x * g(-3) / np.abs(x).max(), SR, subtype='PCM_16'); made['sources'][id] = sorted(USED[k])
            if os.path.exists(f'{OLD}{k}.flac'): made['replaces'][k] = id
        print(name, len(O), 'clips', round(sum(len(x) for x in O.values()) / SR, 1), 's')
    json.dump(made, open(js, 'w'), indent=1)
