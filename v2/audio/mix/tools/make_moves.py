#!/usr/bin/env python3
"""make_moves.py [robot ...]: what is heard when a robot moves, from ../../library, into mix/clips/mix/move (flac, 48 kHz mono), sources in mix/clips/move.json.
  go    1-4  a limb starts: pressure, valve, motor or whatever drives this robot (the running motion itself is the loop "arm" / "leg")
  stop  1-3  it arrives: a small latch, shorter and drier than a blow
  lid   1-3  what opens and shuts on him (shutter, hood, furnace door, jaw)
  own   1-3  what hangs on him and moves by itself (tail, feathers, skirt, chain, ears)
  scuff 1-2  a sole that slides
All of them run through the hull of their robot, like its steps and drives (design/machines/build). No oscillator."""
import json, os, sys
me = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, me + '/../../design/machines/build')
import numpy as np, soundfile as sf
import dsp, robots
from dsp import *
from robots import Robot
from make_robots import SKIN
OUT = me + '/../clips/mix/move'; os.makedirs(OUT, exist_ok=True)
def rec(path, a=0.0, b=None, **k):      # a take asked for behind the end of its recording comes from further in front
    T = len(dsp.raw(path)) / SR; b = T if b is None else b; back = max(0, b - T); return dsp.rec(path, max(0, a - back), b - back, **k)
click = lambda i, p=-4, db=0, t=.05: decay(hit('ratchet/wrench_click_' + ['02', '07', '08', '10', '11', '12'][i % 6], 0, .16, pitch=p, lpf=6500), t) * g(db)
low = lambda i, p=0, db=0, t=.16: decay(sat(hit(f'impact/thump_low_{[13, 4, 14, 3, 12][i % 5]:02d}', 0, .4, pitch=p), 5), t) * g(db)
def puff(src, a, d, p=0, db=0, hpf=500, lpf=8000, top=.03): return env(rec(src, a, a + d * st(p), pitch=p, hpf=hpf, lpf=lpf, fin=.004, fout=.05), (0, -9), (top, 0), (d * .45, -7), (d, -38)) * g(db)      # a valve opens, the pressure falls
def run(piece, count, step, seed, fall=8): q = np.random.default_rng(seed); t = np.cumsum(q.uniform(*step, count)); return mix(*[(piece(j) * g(-fall * j / count - q.uniform(0, 3)), x) for j, x in enumerate(t)])
def scuff(src, a, d, p=0, hpf=150, lpf=4000): return env(flat(rec(src, a, a + d * st(p), pitch=p, hpf=hpf, lpf=lpf), .5, .06), (0, -16), (d * .3, 0), (d * .7, -4), (d, -34))

def volt():      # contactor, axis motor, and the pneumatics that hold the weight
    r = Robot('volt', SKIN['volt']); relay = lambda i, p=0, db=0: decay(hit('airtool/riveter_start_0' + '56785'[i % 5], 0, .3, pitch=-3 + p, lpf=6500), .1) * g(db)
    motor = lambda i, d, p=0: env(rec('servo/window_lift_01', .5 + .45 * (i % 4), .5 + .45 * (i % 4) + d * st(p), pitch=p, hpf=200, lpf=7000, fin=0, fout=0), (0, -14), (.05, 0), (d * .7, -3), (d, -34))
    air = lambda i, d, db=0: puff(*[('pneumatic/air_burst_01', .12), ('pneumatic/air_brake_02', .15), ('pneumatic/air_brake_01', .32), ('pneumatic/air_burst_02', .06)][i % 4], d, -2 + i % 3, db, 700, 7500)
    r.takes('go', 4, lambda i: mix(relay(i, 1, -7), (air(i, .22, -4), .012), (motor(i, .42, -4 + i) * g(4), .02), dur=.46))
    r.takes('own', 3, lambda i: mix(motor(i + 1, .20, -3 + i), (relay(i, 0, -4), .15), dur=.24))
    r.takes('stop', 3, lambda i: mix(relay(i + 1, -2, 0), (low(i, 4, -8, .08), 0), (air(i + 1, .16, -8), .02), dur=.22))
    r.takes('lid', 3, lambda i: mix(decay(hit('mechanism/shutter_0' + '234'[i], 0, .15, pitch=-2, lpf=8000), .07), (click(i, -6, -5), .035), dur=.13))
    r.takes('scuff', 2, lambda i: scuff('scrape/disk_on_concrete_0' + '13'[i], .3, .32, -3, 200, 3000))

def brass():     # steam cylinder, belly plate, hinges of a stove
    r = Robot('brass', SKIN['brass']); jet = lambda i, d, db=0, p=-3: puff('steam/burst_0' + '1268'[i % 4], .02, d, p + i % 3, db, 500, 7000, .02)
    stroke = lambda i, p=0, db=0, t=.2: decay(hit('pneumatic/exhaust_cycle_01', *[(.28, .56), (1.69, 1.97), (2.54, 2.82), (1.16, 1.42)][i % 4], pitch=p, lpf=5000), t) * g(db)
    door = lambda i, p=-4, db=0, t=.2: decay(hit('mechanism/' + ['drawer_01', 'lock_10', 'lock_12', 'lock_07'][i % 4], 0, .4, pitch=p, lpf=5000), t) * g(db)
    r.takes('go', 4, lambda i: mix(stroke(i, -5 + i, 0), (jet(i, .36, -1), .03), (stroke(i + 1, -3, -9), .2), dur=.48))
    r.takes('stop', 3, lambda i: mix(door(i, -7 + i, 0, .16), (low(i, 1, -5, .12), 0), (jet(i + 1, .14, -12), .03), dur=.26))
    r.takes('lid', 3, lambda i: mix(door(i + 1, -3 + i, 0), (door(i, 0, -9, .1), .07), dur=.26))
    r.takes('scuff', 2, lambda i: scuff('scrape/disk_on_concrete_0' + '12'[i], .4, .36, -8, 120, 2200))
    # own: the glass of his gauge when he raps it or a blow makes the needle jump: a dull tap on thick glass, the brass ring round it, the needle that ticks back
    tap = lambda i, p=0: mix(decay(hit('glass/clink_01', 0, .3, pitch=-9 + p, hpf=350, lpf=6000), .09), (decay(hit('impact/pot_dull_01', pitch=5 + p, lpf=3500), .12) * g(-6), 0), (low(i, 5, -8, .08), 0))
    r.takes('own', 3, lambda i: mix(tap(i, (0, 1.5, -1)[i]), (click(i, 1, -13, .03), .055), (click(i + 2, 3, -16, .03), .10), (click(i + 3, 2, -20, .03), .16), dur=.24))
    # laugh: a good blow warms him. Four puffs through the empty barrel, each one lower and later than the one before: ha, ha-ha, ha
    ha = lambda i, p, db: bell(bell(mix(decay(hit(f'impact/barrel_drum_0{1 + i % 6}', pitch=p, lpf=2600), .13), (stroke(i, p - 3, -2, .13), .004), (decay(hit('impact/barrel_boom_01', pitch=p + 5, lpf=900), .15) * g(-5), .003)), 640 * st(p + 5), 7, 3), 1120 * st(p + 5), 5, 3) * g(db)
    r.takes('laugh', 3, lambda i: mix(*[(ha(i + j, (0, -1.5, -2.5, -5)[j] - (0, 1.5, -1)[i], (-1, 0, -2.5, -5)[j]), ((0, .15, .28, .44), (0, .13, .30, .47), (0, .16, .29, .43))[i][j]) for j in range(4)], dur=.72))

def viper():     # small valves and joint after joint
    r = Robot('viper', SKIN['viper'])
    def zip_(j, p, db=0, d=.075): s = .2 + .045 * (j % 8); return mix(env(rec('servo/lens_focus_0' + '678'[j % 3], s, s + d * 1.3, pitch=p, hpf=300, lpf=6500), (0, -8), (d * .3, 0), (d * 1.1, -22)), (click(j, -6, -6, .04), d * .8)) * g(db)
    valve = lambda i, d, db=0: puff('steam/silo_release_0' + '1245'[i % 4], .015, d, -5 + i, db, 900, 6500, .012)
    claw = lambda i, p=-4, db=0: decay(hit('scrape/on_stone_0' + '12435'[i % 5], 0, .3, pitch=p, hpf=250, lpf=4500), .05) * g(db)
    sss = lambda i, d, db=0: env(rec('steam/hiss_02', .5 + 1.1 * i, .5 + 1.1 * i + d * st(-7), pitch=-7, hpf=1100, lpf=5200, fin=0, fout=0), (0, -14), (.05, 0), (d * .5, -5), (d, -36)) * g(db)      # the valves of a snake
    r.takes('go', 4, lambda i: mix(sss(i, .40, 4), *[(click(i + j, -9 + j, -6 - j, .035), .03 + .032 * j) for j in range(6)], dur=.46))
    r.takes('stop', 3, lambda i: mix(click(i, -4, 0, .05), (click(i + 2, -1, -6, .04), .03), dur=.1))
    rib = lambda j, p=0: decay(hit('impact/sheet_hit_0' + '246135'[j % 6], 0, .2, pitch=5 + p, hpf=450, lpf=7500), .03)
    r.takes('lid', 3, lambda i: mix(run(lambda j: mix(rib(i + j, j), (click(i + j, -7 + j, -5, .035), .002)), 6, (.011, .024), i, 3), (decay(hit('impact/gate_close_0' + '121'[i], 0, .2, pitch=5, hpf=200, lpf=3500), .05) * g(-5), .10), (valve(i, .14, -12), .09), dur=.24))      # rib after rib, then the frame of the hood arrives
    # The tail lies on the floor and draws its line: the steel tip on stone, soft in and soft out, and the links above it that close one after the other
    line = lambda i, d, db=0: env(rec(['scrape/on_stone_06', 'scrape/on_stone_01', 'scrape/on_stone_06'][i], [.15, 0, .38][i], [.15, 0, .38][i] + d * st(-5), pitch=-5, hpf=700, lpf=6000, fin=0, fout=0), (0, -30), (d * .35, 0), (d * .6, -3), (d, -36)) * g(db)
    r.takes('own', 3, lambda i: mix((line(i, .42, -3), 0), *[(click(i + j, -8 + j, -7 - 1.5 * j, .03), .02 + .046 * j) for j in range(5)], (claw(i, -6, -9), .30), dur=.46))
    r.takes('scuff', 2, lambda i: scuff('scrape/on_stone_0' + '35'[i], .0, .2, -3, 900, 6500))

def halo():      # a steering nozzle, thin shells, glass; six glazed feathers that lie down one after the other, front to back, the third a little late and too high
    r = Robot('halo', SKIN['halo']); burn = lambda a, d, p=3: rec('jet/liftoff_flyby_01', a, a + d * st(p), pitch=p, hpf=600, lpf=8000, fin=0, fout=0)
    glass = lambda i, p=-3, db=0, t=.09: decay(hit('glass/bottles_rattle_0' + '1345'[i % 4], 0, .3, pitch=p, hpf=500, lpf=9000), t) * g(db); shell = lambda i, p=-6, db=0: decay(hit('debris/pots_0' + '15324'[i % 5], pitch=p), .05) * g(db)
    r.takes('go', 4, lambda i: mix(env(burn(4.5 + i, .36), (0, -26), (.05, 0), (.14, -5), (.36, -36)), (glass(i, 1 - i, -9), .02), dur=.38))
    r.takes('stop', 3, lambda i: mix(shell(i, -4 + i, 0), (glass(i, 3, -4, .12), .004), dur=.16))
    tile = lambda i, p, db=0: decay(hit('glass/clink_01', 0, .3, pitch=p, hpf=900, lpf=11000), .07) * g(db)
    r.takes('own', 3, lambda i: mix(*[(mix(shell(i + j, 3 - j, -2), tile(i + j, 6 - 1.6 * j + (5 if j == 2 else 0), -4), glass(i + j, 5 - j, -8, .05)) * g(-.8 * j), .034 * j + (.045 if j == 2 else 0) + .003 * ((i * 5 + j * 3) % 4)) for j in range(6)], (env(burn(6 + i, .3, 5), (0, -30), (.1, -8), (.3, -36)), 0)))
    r.takes('scuff', 2, lambda i: scuff('scrape/on_stone_0' + '24'[i], .0, .2, 1, 1500, 9000))

def titan():     # rust that lets go, a winch, oil under pressure
    r = Robot('titan', SKIN['titan']); clunk = lambda i, p=0, db=0, t=.3: decay(hit('impact/tank_machine_0' + '1456'[i % 4], 0, .8, pitch=p), t) * g(db)
    creak = lambda i, d, p=-9, db=0: fade(flat(rec(*[('stress/closet_door_01', .3), ('stress/rusty_gate_01', .6), ('stress/closet_door_01', 1.9), ('stress/spring_door_01', .9), ('stress/rusty_gate_01', 4.6)][i % 5], pitch=p, hpf=120, lpf=3000)[:n(d)], .5, .06), .012, d * .4) * g(db)
    oil = lambda i, d, db=0: env(rec('hydraulic/loader_bucket_04', .5 + 1.2 * i, .5 + 1.2 * i + d, hpf=120, lpf=3200, pitch=0, fin=0, fout=0), (0, -14), (.07, 0), (d * .6, -4), (d, -34)) * g(db)
    dirt = lambda i, d, db=0: decay(rec('debris/rocks_bag_01', .1 + .4 * i, .1 + .4 * i + d, hpf=1000, lpf=6000, fin=.01, fout=d * .7), d * 1.3) * g(db)
    r.takes('go', 4, lambda i: mix(oil(i, .55), (creak(i, .34, -8 + i % 3, -4), .05), (clunk(i, 4, -10), .0), dur=.6))
    r.takes('stop', 3, lambda i: mix(clunk(i, 1 + i, 0), (dirt(i, .2, -9), .02), dur=.34))
    r.takes('lid', 3, lambda i: mix(creak(i + 1, .2, -2 + i, 0), (clunk(i, 7, -3, .15), .16), dur=.36))
    r.takes('own', 3, lambda i: run(lambda j: clunk(i + j, 8 - j % 3, 0, .1), 3, (.05, .1), 30 + i, 6))
    r.takes('scuff', 2, lambda i: mix(scuff('scrape/disk_on_concrete_0' + '23'[i], .3, .5, -9, 90, 2600), (dirt(i + 2, .3, -10), .1)))

def echo():      # coil, damper, rubber
    r = Robot('echo', SKIN['echo']); snap = lambda i, p=-11, db=0, t=.25: decay(hit('spring/scissor_spring_0' + str(1 + i % 5), 0, .5, pitch=p, lpf=5500), t) * g(db)
    twang = lambda i, p=-8, db=0, t=.3: decay(hit('spring/release_01', .6, .95, pitch=p + i % 3), t) * g(db); rubber = lambda i, d, p, db=0: env(rec('stress/ship_hinge_01', .3 + .06 * i, .3 + .06 * i + d * st(p), pitch=p, hpf=300, lpf=4000), (0, -12), (d * .4, 0), (d, -34)) * g(db)
    # going: rubber bushes give, one spring leans in; stopping: the spring swings out. No row of clicks: that was heard as loose sheet metal.
    r.takes('go', 4, lambda i: mix((rubber(i % 3, .26, -5 + i, 0), 0), (decay(lp(twang(i, -9, 0, .3), 2600), .3), .05), (snap(i, -15, -10, .06), .02), dur=.5))
    r.takes('stop', 3, lambda i: mix((decay(lp(twang(i, -6, 0, .22), 3000), .22), 0), (snap(i, -10, -7, .07), .0), (decay(lp(twang(i, -2, -9, .14), 3000), .14), .09), dur=.24))
    r.takes('lid', 3, lambda i: mix(click(i, -1, 0, .04), (snap(i, 2, -9, .05), .01), dur=.09))
    # her ears: two long blades on a spring each. They swish, stop against the damper and shiver.
    ear = lambda i, d, p, db: env(rec('sweep/stick_0' + '312'[i % 3], .02, .02 + d * st(p), pitch=p, hpf=260, lpf=4200, fin=.01, fout=.03), (0, -14), (d * .45, 0), (d, -26)) * g(db)
    r.takes('own', 3, lambda i: mix((ear(i, .2, 4 + i, 0), 0), (snap(i, -3, -1, .08), .12), *[(twang(i + j, 3 + 2 * j, -3 - 5 * j, .13), .125 + .062 * j) for j in range(4)], dur=.42))
    r.takes('scuff', 2, lambda i: mix(scuff('stress/ship_hinge_01', .32 + .1 * i, .16, -1 + i, 400, 5000), (env(rec('stress/braking_metal_01', 1.5 + i, 1.72 + i, pitch=5 + 2 * i, hpf=600, lpf=4500), (0, -20), (.03, -3), (.1, -8), (.15, -34)) * g(-5), .02)))

def ronin():     # strips on cord, leather, a sword held in its sheath
    r = Robot('ronin', SKIN['ronin']); strip = lambda i, p=3, db=0: decay(hit('mechanism/lock_0' + '597'[i % 3], 0, .2, pitch=p + 2 * (i % 2), hpf=250, lpf=3200), .035) * g(db)
    cord = lambda i, d, db=0: env(rec('stress/boat_hull_01', .4 + 1.1 * i, .4 + 1.1 * i + d, pitch=2, hpf=150, lpf=3000), (0, -14), (d * .3, 0), (d, -34)) * g(db); wood = lambda i, p=0, db=0: decay(hit('mechanism/lock_0' + '579'[i % 3], 0, .3, pitch=p, lpf=4500), .08) * g(db)
    r.takes('go', 4, lambda i: mix(cord(i, .34, 0), (run(lambda j: strip(i + j, 2 - j % 4, 0), 9, (.018, .036), 40 + i, 5) * g(5), .02), dur=.46))
    r.takes('stop', 3, lambda i: mix(wood(i, -4, 0), (strip(i, 5, -8), .012), dur=.14))
    r.takes('lid', 3, lambda i: mix(env(rec('scrape/knife_01', .2 + .2 * i, .42 + .2 * i, hpf=800, lpf=7000), (0, -16), (.1, -4), (.2, -30)), (wood(i, 0, 0), .14), dur=.24))
    r.takes('own', 3, lambda i: mix(cord(i, .30, 1), (run(lambda j: strip(i + 2 * j, 4 - j, 0), 6, (.02, .04), 50 + i, 7), .02), (env(rec('scrape/knife_01', .2 + .2 * i, .40 + .2 * i, hpf=900, lpf=6000), (0, -18), (.08, -7), (.18, -30)), .10), dur=.4))
    r.takes('scuff', 2, lambda i: scuff('scrape/on_stone_0' + '16'[i], .0, .22, -5, 400, 5000))

def frost():     # cold gas, a compressor that knocks, ice that gives
    r = Robot('frost', SKIN['frost']); gas = lambda i, d, db=0: puff(*[('pneumatic/air_brake_02', .2), ('pneumatic/suction_vent_02', .02), ('pneumatic/air_brake_05', 2.1), ('pneumatic/suction_vent_03', .02)][i % 4], d, -6, db, 300, 4500, .06)
    ice = lambda i, p=0, db=0, t=.08: decay(hit('ice/smash_0' + '1345'[i % 4], 0, .4, pitch=p, hpf=900), t) * g(db); knock = lambda i, p=-8, db=0: decay(hit('pneumatic/exhaust_cycle_01', *[(.0, .5), (.95, 1.5), (1.9, 2.5)][i % 3], pitch=p, lpf=2600), .2) * g(db)
    r.takes('go', 4, lambda i: mix(knock(i, -7, -1), (gas(i, .44, -6), .03), (env(rec('pneumatic/compressor_run_01', .4 + .7 * i, .95 + .7 * i, pitch=-3, hpf=80, lpf=1600), (0, -14), (.08, 0), (.4, -5), (.54, -34)) * g(4), 0), (decay(hit('ice/crack_0' + '3791'[i % 4], *[(1.84, 2.2), (1.44, 1.9), (.78, 1.2), (.82, 1.2)][i % 4], pitch=-3, hpf=250), .25) * g(-1), .06), dur=.52))
    r.takes('stop', 3, lambda i: mix(decay(hit('mechanism/' + ['lock_10', 'lock_12', 'lock_07'][i], 0, .3, pitch=-6, lpf=3500), .13), (ice(i, 1, -9), .02), dur=.24))
    r.takes('lid', 3, lambda i: mix(decay(hit('mechanism/drawer_01', 0, .4, pitch=-3 - i, lpf=3500), .16), (gas(i, .16, -9), .03), dur=.28))
    r.takes('own', 3, lambda i: mix(env(rec('foot/gravel_step_0' + '132'[i], .02, .42, pitch=-4, hpf=200, lpf=3800), (0, -8), (.05, 0), (.38, -30)) * g(3), (decay(hit('ice/crack_0' + '379'[i], *[(1.84, 2.2), (1.44, 1.9), (.78, 1.2)][i], pitch=-3, hpf=250), .3), .03), dur=.44))
    r.takes('scuff', 2, lambda i: scuff('foot/gravel_step_0' + '13'[i], .05, .34, -3, 500, 6000))

def anubis():    # block on block, bronze that rings on
    r = Robot('anubis', SKIN['anubis']); bell_ = lambda i, p=0, db=0, t=.4: decay(shelf(hit(['bell/temple_otagi_01', 'bell/temple_otagi_04', 'bell/temple_otagi_03'][i % 3], 0, 1.2, pitch=p), 400, -5), t) * g(db)
    stone = lambda i, d, p=-6, db=0: env(rec('scrape/rock_01', .05 + .16 * i, .05 + .16 * i + d * st(p), pitch=p, hpf=120, lpf=4200, fin=0, fout=0), (0, -14), (.08, 0), (d * .6, -3), (d, -36)) * g(db); block = lambda i, p=-3, db=0, t=.12: decay(hit(['impact/on_concrete_02', 'impact/on_concrete_03', 'impact/on_concrete_01'][i % 3], 0, .5, pitch=p, lpf=4500), t) * g(db)
    r.takes('go', 4, lambda i: mix(stone(i, .48, -6 + i % 3), (bell_(i, 3, -13, .3), .02), dur=.52))
    r.takes('stop', 3, lambda i: mix(block(i, -2 + i, 0), (bell_(i, -2 + 2 * i, -5, .45), .004), dur=.42))
    r.takes('lid', 3, lambda i: mix(block(i, 5, 0, .06), (block(i + 1, 8, -6, .05), .05), dur=.13))
    r.takes('own', 3, lambda i: mix(bell_(i, 8 - i, 0, .22), (bell_(i + 1, 11, -7, .18), .06), dur=.28))
    r.takes('scuff', 2, lambda i: scuff('scrape/rock_01', .1 + .3 * i, .34, -5, 150, 4000))

def onyx():      # bellows, chain, claws
    r = Robot('onyx', SKIN['onyx']); whoomp = lambda i, p=-3, db=0, d=.4: env(rec('fire/torch_ignition_0' + '313'[i % 3], *[(0, .9), (0, .8), (.12, .9)][i % 3], pitch=p, fin=.004, fout=.1)[:n(d)], (0, -6), (.06, 0), (d, -30)) * g(db)
    link = lambda i, p=-5, db=0: decay(hit('chain/' + ['drop_01', 'drop_02'][i % 2], pitch=p - 3, lpf=5000), .16) * g(db); claw = lambda i, p=-6, db=0: decay(hit('scrape/on_stone_0' + '12435'[i % 5], 0, .3, pitch=p, lpf=5500), .08) * g(db)
    embers = lambda i, d, db=0: env(rec('fire/coal_01', .3 + .7 * i, .3 + .7 * i + d, hpf=700, lpf=8000), (0, -8), (.05, 0), (d, -26)) * g(db)
    r.takes('go', 4, lambda i: mix(whoomp(i, -4 + i % 3, 5), (run(lambda j: link(i + j, -6 + j % 4, 0), 7, (.025, .055), 80 + i, 5) * g(1), .02), (embers(i, .34, -16), .06), dur=.46))
    r.takes('stop', 3, lambda i: mix(link(i, -8, 0), (claw(i, -8, -3), .02), (claw(i + 1, -10, -8), .06), dur=.2))
    r.takes('lid', 3, lambda i: mix(decay(hit('mechanism/shutter_06', 0, .24, pitch=-7 - i, lpf=5000), .12), (embers(i, .22, -6), .02), dur=.26))
    r.takes('own', 3, lambda i: mix(run(lambda j: link(i + j, -7 + 2 * (j % 3), 3), 6, (.035, .075), 90 + i, 7), (claw(i, -12, -2), .03), (whoomp(i, -4, -9, .3), .02)))
    r.takes('scuff', 2, lambda i: mix(*[(scuff('scrape/on_stone_0' + '1243'[(i + j) % 4], .0, .24, -7 - j, 500, 5000), .02 * j) for j in range(3)]))

ALL = dict(volt=volt, brass=brass, viper=viper, halo=halo, titan=titan, echo=echo, ronin=ronin, frost=frost, anubis=anubis, onyx=onyx)
if __name__ == '__main__':
    js = me + '/../clips/move.json'; only = sys.argv[1:] or list(ALL); made = json.load(open(js)) if os.path.exists(js) else {}
    for name in only:
        robots.OUT.clear(); robots.LOOPED.clear(); ALL[name]()
        for k in [k for k in made if k.startswith(f'mix/move/{name}_')]: del made[k]
        for k, x in robots.OUT.items():
            assert np.isfinite(x).all() and np.abs(x).max() > 0, k; f = k.replace('/', '_'); sf.write(f'{OUT}/{f}.flac', x * g(-3) / np.abs(x).max(), SR, subtype='PCM_16'); made['mix/move/' + f] = sorted(USED[k])
        print(name, ' '.join(f'{k.split("/")[1]}:{len(x) / SR:.2f}' for k, x in robots.OUT.items()))
    json.dump(dict(sorted(made.items())), open(js, 'w'), indent=1)
