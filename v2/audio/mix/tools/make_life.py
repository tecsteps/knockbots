#!/usr/bin/env python3
"""make_life.py: the clips of what moves in an arena and names itself (runtime/life.js), into mix/clips/mix/life (+ life.json: made from).
Recordings only, in the echo of their arena; the tools are those of design/world."""
import json, os, sys
me = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, me + '/../../design/world'); sys.dont_write_bytecode = True
import numpy as np, soundfile as sf
import dsp
from dsp import *
from rooms import ROOMS, room
OUT = me + '/../clips/mix/life'; os.makedirs(OUT, exist_ok=True); made = {}
def echo(n): dsp._log += [s for s in ROOMS[n]['sources'] if s not in dsp._log]; keep, dsp._log = dsp._log, None; x = room(key=n, **{k: v for k, v in ROOMS[n].items() if k != 'sources'}); dsp._log = keep; return x
def put(name, x, i=.001, o=.05, top=-3):
    x = norm(fade(x, i, o), top).mean(1); x *= amp(top) / np.abs(x).max(); sf.write(f'{OUT}/{name}.flac', x, SR, subtype='PCM_16'); made[f'mix/life/{name}'] = sorted(set(dsp._log)); print(f'{name:16s} {len(x) / SR:5.2f} s')
def unit(x): return x / np.abs(x).max()
def curve(n, pts): t, v = zip(*pts); return np.interp(np.arange(n) / SR, t, v)[:, None]

# ---- Ironworks. The furnace door is a plate on two chains: a drive pulls it up in 1.6 s; it comes down in 0.9 s and drops into its frame.
I = 'ironworks'
for k, (m, a, st, c) in enumerate([('motor/gantry_move_03', .1, -5, 'chain/rattle_02'), ('motor/crane_travel_02', .5, -4, 'chain/grind_02')], 1):
    start(f'door_open_{k}'); n = int(1.75 * SR); d = speed(load(m, a, a + 1.5), st)[:n]; r = lp(speed(load(c, .4 * k, .4 * k + 1.6), -5), 2600)[:n]; b = lp(speed(load(f'impact/gate_close_0{k + 1}'), -7), 1800)
    x = mix([(0, unit(d) * curve(len(d), [(0, .2), (.25, 1), (1.4, .9), (1.7, 0)]), 0), (.05, unit(r) * curve(len(r), [(0, .5), (.3, 1), (1.5, .7), (1.7, 0)]), -7), (1.55, unit(b), -9)]); put(f'door_open_{k}', conv(lp(x, 4500), echo(I), .6, .8, 1.0)[:int(2.5 * SR)], .02, .7)
for k, (g, st, w) in enumerate([('impact/gate_close_01', -9, 'thump_low_02'), ('impact/gate_close_02', -8, 'thump_low_05'), ('impact/gate_close_03', -10, 'thump_low_01')], 1):
    start(f'door_shut_{k}'); x = mix([(0, unit(strike(speed(load(g), st))), 0), (0, unit(speed(load('impact/' + w, 0, .8), -3)), -4)]); put(f'door_shut_{k}', conv(lp(x, 3800), echo(I), .6, .9, 1.5)[:int(1.9 * SR)], .0005, .9)
# A slab on the driven rollers: iron on iron without a beat of its own, and the weight on it. A loop: life.js knows where it is.
start('slab'); x = mix([(0, loud(duo(lp(hp(speed(load('chain/grind_02'), -9), 70), 1900), 7, 'sl1'), -23), 0), (0, loud(duo(lp(speed(load('motor/crane_travel_03'), -7), 900), 7, 'sl2'), -23), 1), (0, loud(duo(bp(load('steam/hiss_01'), 1200, 5000, 1), 7, 'sl3'), -23), -15)]); put('slab', calm(x, 5), .01, .01, -4)
start('crane'); x = lp(bell(loud(duo(speed(load('motor/crane_travel_02', .5, 4.5), -5), 7, 'cr1'), -23), 1400, -8, 1.5), 1300, 2); put('crane', conv(x, echo(I), .5, .7)[SR:int(7.5 * SR)], .01, .01, -4)
# Iron runs from the ladle: the fire over it, the heavy stream, the spitting mould. The start is its own clip, the rest a loop of any length.
start('pour'); n = 9; x = mix([(0, loud(lp(hp(duo(speed(load('fire/furnace_roar_01'), -3), n, 'po1'), 130), 2600), -23), 0), (0, loud(lp(duo(speed(load('water/mud_pool_01'), -5), n, 'po2'), 900), -23), -5), (0, loud(lp(hp(duo(load('steam/hiss_04'), n, 'po3'), 1200), 7000), -23), -11)]); put('pour', conv(x, echo(I), .5, .9)[SR:int(8.5 * SR)], .01, .01, -4)
start('pour_start'); x = mix([(0, fade(speed(load('fire/torch_ignition_01'), -9), .02, .5), 0), (.25, unit(lp(hp(load('steam/hiss_04', 0, 1.4), 1200), 6500)) * curve(int(1.4 * SR), [(0, 0), (.12, 1), (1.3, 0)])[:len(load('steam/hiss_04', 0, 1.4))], -9)]); put('pour_start', conv(x, echo(I), .5, .9, .8)[:int(2.2 * SR)], .01, .7)

# ---- Sunset Shrine: nine birds of tin leave the gate. Wings of sheet metal, .30 to .40 s a beat, each bird a little later than the last; they thin out as they fly off.
S = ['impact/sheet_hit_0' + str(i) for i in range(1, 8)]
def wings(key, birds, beat, long, takes, air, room_):
    r = rng(key); parts = []; T = [unit(lp(hp(speed(load(p, 0, .3), q), 500), 5200)) for p, q in takes]; A = [unit(fade(bp(speed(load(p), -4), 300, 2400, 1), .02, .06)) for p in air]
    for b in range(birds):
        per = beat * (1 + .045 * b); t = .2 * b + r.uniform(0, .05); stop = long - .05 * b
        while t < stop:
            far_ = -16 * (t / long) ** 1.3; parts += [(t, fade(T[int(r.integers(len(T)))][:int(.12 * SR)], .004, .08), far_ - 8 + r.uniform(-4, 1)), (t + .02, A[int(r.integers(len(A)))], far_ - 3 + r.uniform(-4, 1))]; t += per * r.uniform(.9, 1.1)
    return conv(mix(parts), echo(room_), .45, .9, .8)[:int((long + .5) * SR)]
for k in (1, 2): start(f'birds_{k}'); put(f'birds_{k}', wings(f'birds{k}', 9, .31, 4.6, [(p, 1.5 + k) for p in S[k::2]], ['sweep/stick_01', 'sweep/stick_02', 'sweep/stick_03'], 'sunset_shrine'), .002, 1.2)
# ---- Blackout: six bats, leather instead of tin, five beats a second.
start('bats'); put('bats', lp(wings('bats', 6, .22, 2.6, [('sweep/stick_02', 3), ('sweep/stick_03', 2)], ['sweep/stick_01', 'sweep/stick_02'], 'ironworks'), 4200), .002, .9)
# Something crawls through the hall behind the drums: a small drive that has not been oiled, wading.
start('crawler'); x = mix([(0, loud(duo(lp(speed(load('motor/gantry_move_04', .5, 4.5), -7), 1700), 7, 'cw1'), -23), 0), (0, loud(duo(lp(speed(load('water/mud_pool_01'), -2), 1500), 7, 'cw2'), -23), -6)]); put('crawler', conv(x, echo('ironworks'), .6, .7)[SR:int(7.5 * SR)], .01, .01, -4)
start('alarm'); x = load('electric/lamps_power_up_01', .9, 2.6); put('alarm', conv(lp(speed(x, -2), 3500), echo('ironworks'), .8, .6, 1.0)[:int(2.4 * SR)], .002, .9)
# ---- Earthrise: the Moon. No air, so nothing out there is heard through it: only what the ground and the deck pass on (dull, low, near), and the radio in the helmet.
plate = Shared(lambda: fade(load('impact/oil_tank_parts_04', .02, 1.4), 0, .9))
def deck(x, f=420, wet=.35, tail=.5): p = plate(); return lp(conv(x, p / np.sqrt((p ** 2).sum(0).mean()), wet, .9, tail), f, 2)
def radio(x): x = unit(bp(x, 480, 2500, 3)); return bp(np.tanh(2.2 * x), 480, 2700, 2)       # narrow band, small loudspeaker
static = Shared(lambda: loud(duo(load('steam/hiss_01'), 6, 'st'), -20)); crack = Shared(lambda: load('electric/crackle_01', 0, 3))
def over(x, db, open_=.05):        # the carrier opens with a click, there is noise under the signal, it closes with a click
    n = len(x) + int((open_ + .09) * SR); c = unit(speed(load('ratchet/drill_click_05', 0, .12), 2)); return radio(mix([(0, c, -7), (.012, unit(fade(static()[:n], .004, .02)), db), (open_, unit(x), 0), (n / SR, c, -10)]))
for k, w in enumerate(('thump_low_02', 'thump_low_05'), 1):      # a parcel of half a ton falls slowly into two padded mitts, and the old knees give
    start(f'catch_{k}'); knee = speed(load('hydraulic/loader_bucket_01', .4, 1.9), -6)[:int(1.2 * SR)]; x = mix([(0, unit(lp(speed(load('impact/' + w, 0, .8), -4), 500)), 0), (.012, unit(lp(speed(load('percussion/bassdrum_hit_f_01', 0, 1.2), -1), 420)), -2), (.03, unit(lp(speed(load('foot/gravel_step_01', 0, .5), -8), 900)), -10), (.1, unit(knee) * curve(len(knee), [(0, 0), (.2, 1), (.8, .7), (1.2, 0)]), -13)]); put(f'catch_{k}', deck(x, 620), .002, .7)
start('set'); sp = speed(load('stress/spring_door_01', .2, 1.4), -9); x = mix([(0, unit(lp(speed(load('impact/thump_low_09', 0, .7), -2), 500)), 0), (.06, unit(sp) * curve(len(sp), [(0, 1), (1.2, 0)]), -10)]); put('set', deck(x, 700), .002, .6)
for k, w in enumerate(('impact/thump_low_06', 'impact/thump_low_07', 'impact/thump_low_08'), 1): start(f'bump_{k}'); put(f'bump_{k}', deck(mix([(0, unit(load(w, 0, .5)), 0), (.01, unit(speed(load(f'chain/bike_hits_0{k}'), -9)), -11)]), 520), .001, .35)
for k in (1, 2): start(f'wrench_{k}'); put(f'wrench_{k}', deck(unit(dull(speed(load(f'impact/angle_iron_0{k}', 0, .4), -7), 5)), 900, .5, .4), .001, .3)
start('rover'); put('rover', calm(deck(mix([(0, loud(duo(speed(load('motor/crane_travel_01', 1, 6), -9), 7, 'rv1'), -23), 0), (0, loud(duo(speed(load('debris/rocks_bag_01', .2, 6), -7), 7, 'rv2'), -23), -4)]), 430)[SR:int(7 * SR)], 5), .01, .01, -4)
start('engine'); put('engine', deck(loud(duo(speed(load('jet/rocket_texture_01'), -6), 8, 'en1'), -23), 330)[SR:int(7.5 * SR)], .01, .01, -4)
start('lock'); m = speed(load('motor/gantry_move_04', .5, 4.8), -5)[:int(3 * SR)]; put('lock', deck(mix([(0, unit(m) * curve(len(m), [(0, 0), (.15, 1), (2.8, .9), (3, 0)]), 0), (2.98, unit(speed(load('impact/gate_close_03'), -9)), -1)]), 480), .01, .5)
# The radio. Three clicks bring the parcel in. The jury gives 9, 10 and 4: two bright strokes of a real bell and one that is lower, later and choked. Somebody opens the line to look at the Earth and says nothing.
for k in (1, 2): start(f'click_{k}'); put(f'click_{k}', over(unit(crack()[int((k - 1) * .12 * SR):int(((k - 1) * .12 + .1) * SR)]), -8, .03), .001, .02)
def ding(st, length): x = speed(load('bell/tubular_01', 0, 2.5), st); i = int(np.argmax(np.abs(x).max(1) > .2 * np.abs(x).max())); return fade(x[max(0, i - 40):][:int(length * SR)], .001, .06)
for name, st, l in (('nine', 14, .20), ('ten', 19, .30), ('four', 5, .34)): start('mark_' + name); put('mark_' + name, over(ding(st, l), -22), .001, .02)
start('line'); put('line', over(static()[:int(3.6 * SR)] * curve(int(3.6 * SR), [(0, .5), (1.2, .3), (2.2, .55), (3.6, .35)]), -30), .001, .02, -6)
# ---- Lost Circuit: the Sleeper, thirty metres of stone thirty metres away, who moves only when nobody looks. All of it is stone on stone, slow and dull; nothing here is a voice.
C = 'lost_circuit'; far = lambda x, w=.7: conv(lp(x, 3200), echo(C), .6, w, 1.2)[:len(x) + int(.7 * SR)]
knock = lambda i, st: unit(strike(speed(load(f'foot/stone_step_0{1 + i % 2}'), st)))
rub = lambda i, st, n: (lambda x: unit(x * curve(len(x), [(0, 0), (.3 * len(x) / SR, 1), (.7 * len(x) / SR, .7), (len(x) / SR, 0)])))(lp(speed(load(('scrape/rock_01', 'debris/rocks_bag_01', 'scrape/rock_01')[i % 3], *((.1, .9), (1.2, 2.2), (.4, 1.2))[i % 3]), st), 1800)[:int(n * SR)])
grit = lambda a, st=-4: unit(hp(speed(load('debris/rocks_bucket_01', a, a + .9), st), 300))
start('stone_eye'); put('stone_eye', far(mix([(0, rub(0, -7, .45), 0), (.42, knock(1, -4), -12)])), .01, .5)
for k in (1, 2): start(f'stone_drum_{k}'); put(f'stone_drum_{k}', far(mix([(.13 * j, knock(j + k, -9 - k + 1.5 * (j % 2)), -2 * abs(j - 2)) for j in range(4)])), .0008, .7)       # four fingers, .13 s apart as in the picture
start('stone_freeze'); put('stone_freeze', far(mix([(0, knock(0, -12), 0), (.12, grit(.4), -10)])), .001, .7)
start('stone_scratch'); put('stone_scratch', far(mix([(.45 * j, rub(j, -8 + j % 2, .40), -2 * (j % 2)) for j in range(6)] + [(.5 + .9 * j, grit(.3 + .7 * j), -15) for j in range(3)])), .01, .8)
start('stone_shrug'); put('stone_shrug', far(mix([(0, rub(1, -10, 1.2), 0), (.5, rub(0, -12, 1.0), 0), (1.2, knock(0, -14), 0), (1.25, grit(1.1), -7), (1.7, grit(2.0), -11)])), .02, 1.2)
start('stone_doze'); put('stone_doze', far(mix([(0, rub(2, -13, 1.4), 0), (1.1, knock(1, -13), -5)])), .03, 1)
start('stone_thumb'); put('stone_thumb', far(mix([(0, rub(0, -9, .5), -3), (.5, knock(0, -8), 0), (.56, grit(.8), -16)])), .01, .8)
start('blow'); x = lp(hp(load('steam/hiss_04', 2.7, 5.0), 120), 1500); put('blow', far(unit(x) * curve(len(x), [(0, 0), (.12, 1), (.5, .7), (1.3, 0)])), .01, .8)          # air, not a throat
start('heron'); put('heron', lp(wings('heron', 1, .42, 2.0, [('sweep/stick_02', -5), ('sweep/stick_03', -6)], ['sweep/stick_01', 'sweep/stick_02'], C), 2600), .002, 1)
json.dump(made, open(me + '/../clips/life.json', 'w'), indent=1); print(len(made), 'clips')
