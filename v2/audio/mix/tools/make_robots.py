#!/usr/bin/env python3
"""make_robots.py [robot ...]: the machine clips that the final mix makes again, from ../../library, into mix/clips/mix/bot (flac, 48 kHz mono).
Each stands in for the clip of the same name in design/machines (bot.json: replaces) or is new: "sick", the drive that fails under load.
Tools, hulls and skins are the ones of design/machines/build, so new and old clips of a robot belong to the same body. No oscillator.

Every robot gets one mechanism that nobody else has, in steps, joints and drive, and its own rhythm there:
  volt  traction motor and contactors, mains hum     frost  one slow piston, stroke by stroke, gas that escapes
  halo  a real jet: roar and fuel, never a tone       titan  rust: every joint sticks, groans and breaks free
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
    r = Robot('halo', SKIN['halo']); quiet = lambda x: bell(bell(bell(x, 416, -9, 5), 1389, -12, 6), 2637, -12, 6)                     # the three tones of the F-22's fans go down: what stays is air
    def jet(dur, p=0, seed=1, **k): return quiet_at(bed('jet/idle_01', dur, pitch=p, **k), p)
    def quiet_at(x, p): return bell(bell(bell(bell(x, 416 * st(p), -9, 5), 1389 * st(p), -12, 6), min(2637 * st(p), 9000), -16, 5), min(4070 * st(p), 12000), -20, 4)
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
    r.takes('joint', 4, lambda i: mix(env(burn(.3, 4.5 + i, 3, hpf=500, lpf=9000), (0, -30), (.03, 0), (.1, -5), (.3, -34)), (shell(i, -5, -5), .12 + .02 * i), (decay(hit('ratchet/drill_click_0' + '1425'[i], 0, .2, pitch=-2), .05) * g(-9), .02), dur=.36))      # a steering nozzle opens, the flap stops on its shell
    r.takes('step', 5, lambda i: mix(low(i, 5 - i % 3, 1, .16, (1, 5, 2, 4, 3)), (shell(i, -10 + i % 3, -3), 0), (decay(hit('scrape/on_stone_0' + '12435'[i], 0, .2, pitch=-3, lpf=7000), .05) * g(-12), .004), (env(burn(.34, 4.2 + .8 * i, 2, hpf=350, lpf=9000), (0, -30), (.05, 0), (.14, -7), (.34, -36)) * g(-6), .075), dur=.44))      # hard blade, then a short push of the calf thruster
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
    r.loop('arm', lambda: mix(stone(3.4, -6, 3), slab(3.4, -2, 4, -8), bed('hum/wind_generator_mechanics_01', 3.4, pitch=-9, hpf=50, lpf=500, db=-7)), 6)
    r.loop('leg', lambda: mix(stone(3.6, -12, 5), slab(3.6, -7, 6, -7), bed('hum/wind_generator_mechanics_01', 3.6, pitch=-12, hpf=45, lpf=400, db=-5)), 6)
    r.loop('strain', lambda: mix(stone(3.2, -14, 7), slab(3.2, -10, 8, -5)), 6)
    r.takes('joint', 4, lambda i: mix(env(stone(.36, -9 + i, 20 + i), (0, -10), (.05, 0), (.24, -3), (.36, -30)), (block(i, -4 + i, -3), .27 + .02 * i), (bell_(i, -5 + i, -13, .3), .28 + .02 * i), dur=.6))
    r.takes('effort', 5, lambda i: mix(hold(stone(.9, -7 + i, 30 + i), A, .4), (hold(slab(.9, -3, 40 + i), A, .35) * g(-7), 0), (block(i, -3, -10), .02)))
    r.takes('heave', 3, lambda i: mix(hold(stone(1.3, -12 + i, 50 + i), H, .5), (hold(slab(1.3, -7, 60 + i), H, .45) * g(-5), 0), (low(i, -2, -8, .3), .02)))
    r.takes('step', 5, lambda i: mix(block(i, -7 + i % 3, 3), (low(i, -2, 2, .34, (4, 9, 2, 7, 4)), 0), (bell_(i, [-7, -4, -5, -2, -9][i], -10, .55), .003), (env(stone(.2, -4, 70 + i), (0, -14), (.04, 0), (.2, -30)) * g(-9), .2), dur=.5))      # a block set down, a bell held by a hand, the heel drags
    r.loop('sick', lambda: fail(mix(stone(5.8, -8, 9), bed('hum/wind_generator_mechanics_01', 5.8, pitch=-6, lpf=900, db=-3)), 3.4, 12, 8, (.2, .55), -30, lambda i: block(i, -8, 3), lambda i: mix(block(i, -2, 3), (bell_(i, -11, -3, .25), 0), (env(slab(.3, 0, i), (0, 0), (.3, -26)) * g(-2), .01)), extend(rec('scrape/disk_on_concrete_02', .3, 1.3, pitch=-9, lpf=3200), 3.4, seed=4)), None)

def onyx():
    r = Robot('onyx', SKIN['onyx']); fire = lambda dur, p=3, db=0, a=0.: bed('fire/furnace_roar_01', dur, a, pitch=p, hpf=45, lpf=6000) * g(db); plate = lambda i, p=0, db=0: decay(shelf(hit(['impact/metal_boom_01', 'impact/metal_bang_01', 'impact/hung_metal_07', 'impact/metal_bang_02'][i % 4], 0, .9, pitch=p), 2200, -8), .4) * g(db)
    claw = lambda i, p=-6, db=0: decay(hit('scrape/on_stone_0' + '12435'[i % 5], 0, .4, pitch=p, lpf=5500), .16) * g(db); whoomp = lambda i, p=-3, db=0: rec('fire/torch_ignition_0' + '313'[i % 3], *[(0, .9), (0, .8), (.12, .9)][i % 3], pitch=p, fin=.001, fout=.4) * g(db)
    def bellows(rate, dur, p, db=0):      # the fire is fanned: air in, flame up, again and again
        x = fire(dur, p); t = np.arange(len(x)) / SR * rate % 1; e = np.interp(t, [0, .12, .45, .8, 1], [-14, 0, -3, -12, -14]); k = np.interp(t, [0, .12, .5, 1], [.1, 1, .3, .1]); return (lp(x, 700) + hp(x, 700) * k) * g(e) * g(db)
    r.loop('arm', lambda: cyc(mix(bellows(3.2, 3.76, 5), bed('fan/extractor_01', 3.76, 2.6, 6.9, pitch=-5, lpf=900, db=-7)), 1 / 3.2, .2), None)
    r.loop('leg', lambda: cyc(mix(bellows(2.2, 4.1, 0), bed('fan/extractor_01', 4.1, 2.2, 6.9, pitch=-8, lpf=700, db=-6)), 1 / 2.2, .2), None)
    r.takes('step', 5, lambda i: mix(low(i, -3 + i % 3, 3, .34, (12, 16, 11, 12, 16)), (plate(i, -6 + i, -2)[:n(.3)], .002), *[(claw(i + j, -5 - j, -7 - 2 * j), .012 + .028 * j + .004 * i) for j in range(3)], (whoomp(i, -5, -11)[:n(.35)], .11), dur=.48))      # three claws bite one after the other, the fire answers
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
    r.takes('step', 5, lambda i: mix(decay(hit('foot/paving_run_0' + '27648'[i], 0, .3, pitch=i % 3, lpf=5000), .11), (low(i, 5, -1, .15, (4, 5, 6, 4, 5)), .001), (decay(hit('foot/paving_run_0' + '53186'[i], 0, .3, pitch=3, lpf=4500), .08) * g(-4), .035 + .004 * i), *[(zip_(i + 2 * j, -5 + 2 * j, -9 - j), .09 + .066 * j) for j in range(5)], dur=.46))      # two soft quick contacts, then the wave runs up the spine
    r.loop('sick', lambda: fail(bed('motor/drill_run_slow_02', 5.8, pitch=-3, hpf=90, lpf=3500), 3.2, 4, 7, (.1, .4), -34, lambda i: mix(*[(zip_(i + j, -9 - j, 0, .05), .045 * j) for j in range(4)]), lambda i: rec('servo/receipt_printer_01', .35 + .5 * (i % 6), .6 + .5 * (i % 6), hpf=400, pitch=-4, fout=.08), bed('servo/printer_axis_01', 3.2, 1.55, 6.9, pitch=-5, hpf=200, lpf=5000) * g(-2)), None)

def echo():
    r = Robot('echo', SKIN['echo']); body = lambda i, p=-7, t=.14: decay(hit('impact/tank_machine_0' + '35782'[i % 5], 0, .5, pitch=p, lpf=1500), t)      # what the coil is bolted to: without it every coil was a small, plasticky ratchet
    snap = lambda i, p=-11, db=0, t=.25: mix((decay(hit('spring/scissor_spring_0' + str(1 + i % 5), 0, .5, pitch=p - 4, lpf=3600), t), 0), (body(i, p / 2 - 2, min(.14, t * 1.3)) * g(-3), .001)) * g(db)
    twang = lambda i, p=-8, db=0: decay(hit('spring/release_01', .6, .95, pitch=p + i % 3), .4) * g(db); gum = lambda i, p=0, db=0: decay(hit(['mechanism/toolcase_02', 'impact/car_door_02', 'impact/car_door_01', 'impact/car_door_03', 'mechanism/toolcase_01'][i % 5], 0, .4, pitch=p - 3, lpf=2400), .13) * g(db)
    r.takes('step', 5, lambda i: mix(gum(i, 1, 1), (low(i, 4, 0, .16, (5, 4, 3, 6, 5)), 0), (twang(i, -9, -5), .05), (snap(i, -11, -12, .16), .15 + .01 * i), (snap(i + 2, -9, -18, .1), .27 + .012 * i), dur=.44))      # sole, coil gives, swings twice
    # Arms and legs: the old ones held a sweeping whirr that was taken for an aircraft. Now the coils close one after the other over a dry gear.
    coils = lambda dur, step, p, seed: (lambda q: mix(*[(snap(int(q.integers(9)), p + q.uniform(-2, 2), -q.uniform(0, 7), .07), .02 + step * j + q.uniform(-.02, .02)) for j in range(int(dur / step))], dur=dur))(rng(seed))
    r.loop('arm', lambda: mix(bed('motor/industrial_cycle_03', 4.2, 2.0, 6.7, pitch=3, hpf=140, lpf=3500), coils(4.2, .21, -9, 3) * g(0)), None)
    r.loop('leg', lambda: mix(bed('motor/industrial_cycle_03', 4.4, 2.0, 6.7, pitch=-3, hpf=70, lpf=2600), coils(4.4, .29, -13, 5) * g(1)), None)
    r.takes('joint', 4, lambda i: mix(*[(snap(i + j, -14 + 2 * j, -6 + 2.5 * j, .16), (0, .1, .19)[j]) for j in range(3)], (twang(i, -8, -4), .3), (gum(i, 2, -6), .3), dur=.55))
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
