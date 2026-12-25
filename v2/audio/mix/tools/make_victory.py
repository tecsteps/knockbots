#!/usr/bin/env python3
"""make_victory.py [robot ...]: what a winner is heard doing (runtime/victory.js; the moves: v2/docs/VICTORY.md), into mix/clips/mix/victory/<robot> (+ victory.json: made from).
Recordings only, dry: the arena's echo is added by the player. The tools are those of design/world. Seconds in the comments are frames of the move / 30."""
import json, os, sys
me = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, me + '/../../design/world'); sys.dont_write_bytecode = True
import numpy as np, soundfile as sf
import dsp
from dsp import *
OUT, LIST = me + '/../clips/mix/victory', me + '/../clips/victory.json'; made = json.load(open(LIST)) if os.path.exists(LIST) else {}
def duo(x, dur, key):      # as in dsp, for recordings of a second or two as well
    p = min(6., .6 * sec(x)); return np.concatenate([stretch(x, dur, key + c, p, min(1.2, p / 3))[:, :1] for c in 'LR'], 1)
def unit(x): return x / np.abs(x).max()
def curve(n, *pts): t, v = zip(*pts); return np.interp(np.arange(n) / SR, t, v)[:, None]
def shape(x, *pts): return x * curve(len(x), *pts)
def cut(x, s): return x[:int(s * SR)]
def bend(x, *pts):
    """Playback speed in semitones along the time of the result: a drive that runs up or down, a whistle that finds its note."""
    n = int(pts[-1][0] * SR); v = 2 ** (np.interp(np.arange(n) / SR, *zip(*pts)) / 12); p = np.cumsum(v) - v[0]; k = int(np.searchsorted(p, len(x) - 3)); p = p[:k]; i = p.astype(int); f = (p - i)[:, None]; return x[i] * (1 - f) + x[i + 1] * f
def put(name, x, i=.001, o=.04, top=-3):
    e = np.convolve(np.abs(x).max(1), np.ones(480) / 480, 'same'); x = x[:np.nonzero(e > e.max() * amp(-46))[0][-1] + 1]; x = fade(x, i, o).mean(1); x *= amp(top) / np.abs(x).max(); os.makedirs(os.path.dirname(f'{OUT}/{name}'), exist_ok=True); sf.write(f'{OUT}/{name}.flac', x, SR, subtype='PCM_16'); made[f'mix/victory/{name}'] = sorted(set(dsp._log)); print(f'{name:22s} {len(x) / SR:5.2f} s')
def takes(name, count, make, **k):
    for i in range(count): start(name); put(f'{name}_{i + 1}', make(i), **k)
hit = lambda p, st=0, a=0, b=1.2: unit(strike(speed(load('impact/' + p, a, b), st)))
low = lambda i, st=0: unit(lp(speed(load(f'impact/thump_low_{(2, 5, 1, 9, 13)[i % 5]:02d}', 0, .8), st), 700))

def volt():      # everything on him is a traction motor, a contactor or thick plate; his fans are his lungs. His voice is a track of its own: nothing here may sound like a word.
    # The axis motor of his joints at constant speed, let in and cut off by contactors: a gliding tone would be a horn or a throat.
    tram = Shared(lambda: calm(bp(load('motor/gantry_move_03', .16, 2.06), 200, 4500), 6)); whirr = Shared(lambda: calm(duo(load('motor/industrial_whirr_01', .15, 2.2), 4, 'm1'), 5)); relay = lambda i, st=0: fade(unit(strike(lp(speed(load(f'airtool/riveter_start_0{(5, 6, 7, 8)[i % 4]}', 0, .3), st - 3), 6500)))[:int(.12 * SR)], 0, .09)
    def servo(i, length, st=-4, end=-7):
        m = bend(tram()[int(.25 * (i % 3) * SR):], (0, st - 1.2), (.05, st), (length, st)); w = speed(whirr()[int(.4 * i * SR):], st)[:len(m)]; m = m[:int(length * SR)]; w = w[:len(m)]; L = len(m) / SR
        return mix([(0, relay(i, 1), -5), (.015, shape(unit(m), (0, .2), (.05, 1), (L * .6, .85), (L, 0)), 0), (.015, shape(unit(w), (0, .1), (.05, 1), (L, 0)), -9), (L - .02, relay(i + 2, -2), -6), (L, hit('hollow_thud_01', -5, 0, .3), end)])
    takes('volt/servo', 3, lambda i: servo(i, .55)); takes('volt/servo_mid', 2, lambda i: servo(i + 1, .30, -3)); takes('volt/servo_tiny', 2, lambda i: servo(i + 1, .16, -2, -13)); takes('volt/servo_long', 2, lambda i: servo(i + 1, 1.05, -7))
    # A press camera: mirror, flash, and the capacitor that begins to whine again.
    ch = Shared(lambda: hp(load('electric/flash_charge_01', 2.4, 4.15), 1500)); pop = Shared(lambda: hp(load('electric/spark_ignition_03', 0, .06), 900))
    takes('volt/flash', 3, lambda i: mix([(0, unit(speed(load('mechanism/shutter_01'), (0, -1.5, 1.5)[i])), 0), (.03, unit(strike(pop())), -9), (.06, fade(unit(bend(ch(), (0, -9 + 2 * i), (.9, -2 + 2 * i))), .05, .5), -26)]), o=.2)
    start('fists'); x = servo(1, .62, -5); put('volt/fists', mix([(0, hit('clank_03', -12, 0, .5), -8), (0, x, 0), (.6, hit('tank_machine_03', 2, 0, .6), -3), (.62, hit('clank_05', -9, 0, .5), -9)]))
    start('fans'); f = bend(load('fan/ventilation_01', .5, 6.9), (0, -14), (.9, 0), (2.4, 1), (3.6, -5)); put('volt/fans', shape(hp(f, 90), (0, 0), (.8, 1), (2.2, .8), (3.6, 0)), .02, .5)
    # wetfloor: stomp (50), the boot goes away under him (52 to 77), the deep stance (77).
    start('stomp'); put('volt/stomp', mix([(0, low(1, -3), 0), (0, unit(load('foot/concrete_heavy_03')), -2), (.002, hit('tank_machine_04', -2, 0, .9), -5), (.01, hit('oil_tank_parts_02', -5, 0, .7), -12)]), .0005, .3)
    start('slip'); q = bend(load('stress/braking_metal_01', .6, 4.6), (0, .3), (.2, .8), (.5, .2), (.80, -.3)); w = duo(hp(load('water/mud_pool_01'), 500), .8, 'slip'); put('volt/slip', mix([(0, shape(unit(q), (0, 0), (.05, .8), (.16, 1), (.3, .55), (.42, .95), (.66, .8), (.79, 0)), -9), (0, shape(unit(w), (0, 1), (.8, .3)), -4), (0, shape(unit(speed(load('scrape/disk_on_concrete_03', 1, 3.2), -8)[:int(.8 * SR)]), (0, 1), (.8, .1)), 0)]), .004, .04)
    takes('volt/thud', 2, lambda i: mix([(0, low(3 + i, -4), 0), (0, hit(f'tank_machine_0{2 + i}', -3, 0, .8), -4), (.03, unit(lp(speed(load('spring/release_01', .3, 1), -9), 2500)), -14)]), i=.0005, o=.3)
    takes('volt/clank', 3, lambda i: mix([(0, hit(f'clank_0{(1, 4, 6)[i]}', -10 + i, 0, .7), -3), (.001, hit(f'box_hit_0{(1, 4, 1)[i]}', -4 - 2 * (i // 2), 0, .5), 0), (.05 + .01 * i, hit(f'clank_0{(5, 7, 2)[i]}', -13, 0, .5), -13)]), i=.0005, o=.2)
    # Lungs: big fans that draw and blow through the vents, no throat.
    air = Shared(lambda: calm(duo(hp(load('fan/extractor_01', .5, 5.5), 260), 4, 'lung'), 3, 16)); vent = Shared(lambda: duo(load('steam/hiss_04', 2.7, 6.8), 4, 'vent'))
    takes('volt/inhale', 2, lambda i: shape(mix([(0, bend(unit(air()), (0, -5), (.30, i), (.36, -2)), -3), (0, shape(lp(unit(vent()), 3800), (0, .1), (.28, 1), (.34, 0))[:int(.36 * SR)], -3)]), (0, 0), (.24, 1), (.30, .8), (.36, 0)), i=.01, o=.03)
    takes('volt/exhale', 3, lambda i: mix([(0, shape(bend(unit(air()), (0, 0), (.42 + .04 * i, -5)), (0, .3), (.03, 1), (.2, .6), (.42 + .04 * i, 0)), -4), (0, shape(lp(unit(vent())[:int(.4 * SR)], 3400 - 500 * i), (0, 1), (.4, 0)), -1), (0, low(i, -5)[:int(.3 * SR)], -9)]), i=.004)
    start('breath'); v = unit(vent()); put('volt/breath', mix([(0, shape(lp(v[:int(.34 * SR)], 5200), (0, 0), (.03, 1), (.2, .7), (.34, 0)), 0), (0, unit(load('pneumatic/exhaust_vent_03')), -9)]), .004)
    start('sigh'); put('volt/sigh', mix([(0, shape(bend(unit(air()), (0, -2), (1.3, -6)), (0, 0), (.08, 1), (.6, .5), (1.3, 0)), -9), (.02, shape(lp(v[:int(1.1 * SR)], 2600), (0, 0), (.06, 1), (1.1, 0)), 0)]), .01, .1)
    takes('volt/rub', 3, lambda i: unit(shape(lp(speed(load(f'scrape/disk_on_concrete_0{1 + i % 2}', .12, .5), -2 - i), 5200), (0, .5), (.03, 1), (.15, .15), (.19, .9), (.36, 0))), i=.01, o=.1)
    start('ting'); put('volt/ting', fade(unit(mix([(0, hit('brake_disc_02', 9, 0, .8), 0), (0, unit(strike(load('bell/hand_nepal_01', 0, 1.6))), -9)])), 0, .5), .0003, .3)
    takes('volt/kiss', 2, lambda i: mix([(0, lp(hit(f'clank_0{3 + i}', -7 - 2 * i, 0, .08), 4000), -6), (0, unit(load(f'pneumatic/hose_coupler_0{2 + i}', 0, .15)), 0), (.075, unit(speed(load(f'pneumatic/hose_coupler_0{4 + i}', 0, .12), 5)), -5)]), i=.0004)
    start('loser'); h = calm(duo(hp(load('electric/weld_sparks_01', .6, 4.3), 180), 2.2, 'los'), 4, 14); put('volt/loser', mix([(0, shape(unit(lp(h, 3500)), (0, 0), (.1, 1), (.45, .7), (.5, .1), (.62, .9), (1.0, .5), (1.05, .05), (1.4, .6), (2.0, 0)), 0)] + [(t, unit(load(f'electric/spark_ignition_0{k}', 0, .08)), -9) for k, t in ((2, .47), (4, .61), (5, 1.38))]), .05, .3)
    start('relay'); put('volt/relay', mix([(0, unit(speed(load('mechanism/toggle_switch_01', 0, .5), -7)), 0), (.001, unit(lp(load('mechanism/lock_07', 0, .35), 4000)), -2), (.004, hit('box_hit_01', -2, 0, .25), -8)])[:int(.32 * SR)], .0004, .08)
    start('knee'); g = bend(load('stress/closet_door_01', .4, 1.6), (0, -5), (.22, -12)); put('volt/knee', mix([(0, unit(shape(g, (0, .3), (.05, 1), (.22, 0))), -5), (.13, low(1, -2), 0), (.135, hit('clank_07', -12, 0, .4), -8), (.36, servo(2, .22, 0), -10)]))
    takes('volt/clap', 3, lambda i: mix([(0, hit(f'steel_on_steel_0{(2, 3, 5)[i]}', -9, 0, .3), -4), (0, hit(f'box_hit_0{(1, 4, 1)[i]}', 1 - i, 0, .35), 0), (.004, unit(hp(load('steam/burst_07', 0, .2), 900)), -16), (.02, unit(lp(load('foot/gravel_step_01', 0, .4), 5000)), -15)]), i=.0004, o=.1)

def brass():     # a boiler. The whistle and the laugh are his punch lines.
    # One true whistle: a locomotive's, a chord. It is steam before it is a note, climbs into the note, and falls out of it when the pressure goes.
    W = Shared(lambda: hp(load('steam/loco_close_01', 4.0, 7.0), 250)); st_ = Shared(lambda: duo(load('steam/burst_06', .1, 2.0), 4, 'wh'))
    def pipe(k): # one pipe of the chord with its octave: the chord as a whole is a truck's horn
        w = W(); f = (362, 453)[k]; return unit(bp(w, f * .95, f * 1.05, 3)) + .09 * unit(bp(w, f * 1.93, f * 2.07, 3)) + .015 * unit(bp(w, f * 2.9, f * 3.1, 3))
    breath = Shared(lambda: duo(hp(load('steam/burst_06', .1, 2.0), 900), 4, 'wb'))
    t0 = Shared(lambda: hp(load('steam/whistle_chime_01'), 330)); T = Shared(lambda: t0() - .72 * bp(t0(), 1560, 1880, 2))       # a real three-note steam whistle, 13 s: held from 2.5 to 11.2 s, then the pressure goes and it falls out of its note
    def whistle(length, st, at, shake=None):
        a = T()[int(at * SR):int((at + 3) * SR)]; a = bend(a, (0, st - .7), (.08, st - .1), (.14, st), (length, st)); a = a[:int(length * SR)]; z = bend(T()[int(11.12 * SR):int(12.3 * SR)], (0, st + .2), (.25, st + .5), (.6, st + 2), (1.2, st + 2.5));          # little fall: a deep one is a servo that winds down
        c = int(.05 * SR); w = np.linspace(0, 1, c)[:, None]; z = z * (a[-4 * c:].std() / z[:4 * c].std())
        x = np.concatenate([a[:-c], a[-c:] * (1 - w) ** .5 + z[:c] * w ** .5, z[c:]]); n = len(x); L = n / SR; e = curve(n, (0, .03), (.05, .5), (.11, 1), (length, 1), (L, .9))
        if shake is not None: t = np.arange(n) / SR; e = e * (1 - sum(.34 * np.exp(-((t - s) / .035) ** 2) for s in shake))[:, None]       # the thumb conducts: the note takes a breath at every beat
        s = shape(unit(breath())[:int((length + .5) * SR)], (0, 1), (.06, 1), (.16, .7), (length, .7), (length + .5, 0)); return mix([(0, unit(x) * e, 0), (0, s, -.5)])
    start('whistle_L'); put('brass/whistle_L', whistle(.70, -1, 3.0), .002, .3)
    start('whistle_R'); put('brass/whistle_R', whistle(1.10, 1, 5.6, [(f - 78) / 30 for f in (87, 94, 101, 108)]), .002, .3)
    start('whistle_out'); x = bend(pipe(1), (0, 15.4), (.06, 16), (.5, 15.8), (.95, 14)); put('brass/whistle_out', mix([(0, shape(unit(lp(x, 3800)), (0, 0), (.06, .8), (.3, .55), (.42, .75), (.55, .3), (.62, .4), (.93, 0)), -9), (0, shape(unit(hp(st_(), 900))[:int(1.1 * SR)], (0, 1), (.8, .5), (1.1, 0)), 0)]), .004, .1)
    # Boiler plate for boiler plate: every blow another place on the belly, another note. Iron knuckles on a full boiler.
    P = [('barrel_drum_01', -6), ('barrel_hit_02', -7), ('barrel_drum_04', -4), ('barrel_hit_05', -9), ('barrel_drum_06', -2), ('barrel_hit_04', -5), ('barrel_drum_05', 0), ('barrel_hit_06', -3)]
    takes('brass/belly', 8, lambda i: mix([(0, hit(P[i][0], P[i][1], 0, .6), 0), (0, low(i, 1 + i % 3)[:int(.35 * SR)], -3), (0, hit('pot_dull_01', (-7, -4, -2, 0, 1, 3, 5, 8)[i], 0, .5), -9)]), i=.0004, o=.12)
    start('bell'); b = strike(load('bell/hiroshima_peace_01', 3.3, 6.9)); put('brass/bell', mix([(0, unit(speed(b, -6)), -2), (0, low(0, -5), -1), (0, hit('barrel_boom_01', 2, .1, 1.6), -4), (0, hit('steel_on_steel_04', -10, 0, .4), -8)]), .0005, 1.2)
    # Valves: a safety valve lets go, high and thin; a finger shuts it.
    def shriek(i): L = (.52, .33, .88)[i]; x = bend(np.concatenate([pipe(1), pipe(1)[::-1]]), (0, (17, 21, 18)[i]), (.04, (19, 23, 20)[i]), (L, (19.4, 23.6, 22.5)[i])); s = unit(hp(st_(), 2200))[:int(L * SR)]; return mix([(0, shape(unit(hp(x, 1300)), (0, 0), (.04, .8), (L - .02, 1), (L, 0)), -12), (0, shape(s, (0, .6), (L, 1)), 0)])
    for i in range(3): start(f'shriek_{i + 1}'); put(f'brass/shriek_{i + 1}', shriek(i), .003, .012)
    start('plug'); put('brass/plug', mix([(0, unit(load('pneumatic/hose_coupler_01')), 0), (0, hit('clank_04', -12, 0, .15), -6), (0, hit('hollow_thud_02', 3, 0, .2), -3), (.01, unit(lp(load('steam/silo_release_02'), 5000)), -12)]), .0004)
    S = Shared(lambda: unit(mix([(0, unit(duo(speed(load('steam/burst_06', .1, 2.1), -6), 5, 'c1')), 0), (0, unit(duo(speed(load('steam/hiss_04', 2.7, 6.8), -9), 5, 'c2')), -3), (0, unit(duo(speed(load('steam/burst_08', .1, 1.4), -12), 5, 'c3')), -2)])))       # steam out of an iron, larger and larger: a cloud has no note
    start('boom'); s = S(); s = lp(s, 2600) + .5 * hp(s, 2600); put('brass/boom', mix([(0, unit(load('blast/howitzer_02', 0, 1.6)), -2), (0, hit('barrel_boom_02', -3, 0, 2.6), 0), (0, low(1, -7), 0), (.02, hit('metal_boom_01', -5, 0, 1.5), -7), (.03, shape(unit(s)[:int(2.4 * SR)], (0, 1), (.7, .6), (.85, .3), (2.4, 0)), -4)]), .0005, .8)
    # The laugh: strokes of the exhaust through two stacks, each one a beat of the boiler. No throat; it is the rhythm that laughs.
    C = [1, 4, 6, 8, 2, 9]
    # Real strokes of a locomotive that sets off, one by one; none is like another.
    K = Shared(lambda: hp(load('steam/loco_start_02'), 110)); at = [.68, 1.24, 1.79, 2.33, 2.88, 3.40, 3.89, 4.44, 4.91, .05]
    def chuff(i, st=2, long=.25): a = at[i % 10]; x = speed(K()[int(a * SR):int((a + .5) * SR)], st)[:int(long * SR)]; return mix([(0, shape(unit(x), (0, 0), (.022, 1), (.09, .8), (.15, .45), (long, 0)), 0), (0, shape(unit(bp(S(), 500, 5000))[int(.31 * i * SR):int((.31 * i + long) * SR)], (0, 0), (.015, 1), (.07, .6), (long, 0)), -6 - i % 3), (0, unit(speed(load(f'pneumatic/exhaust_vent_0{C[i % 6]}', 0, .2), -5 + i % 3)), -11)])
    takes('brass/chuff', 9, chuff, i=.0008, o=.05); takes('brass/chuff_big', 2, lambda i: mix([(0, chuff(i, -1, .45), 0), (.03, chuff(i + 3, -3, .5), -3)]), i=.0008, o=.15)
    start('rivet'); put('brass/rivet', mix([(0, hit('steel_on_steel_06', 5, 0, .5), 0), (0, unit(load('steam/silo_release_01')), -8)] + [(t, unit(strike(speed(load(f'debris/ringing_clicks_0{k}', 0, .3), 3 - k))), d) for t, k, d in ((.62, 2, -9), (.83, 4, -13), (.95, 5, -17), (1.02, 3, -21))]), .0004, .1)
    takes('brass/pat', 3, lambda i: mix([(0, hit(f'barrel_drum_0{2 * i + 1}', -9 + i, 0, .4), 0), (0, unit(lp(load('foot/concrete_heavy_03'), 1200)), -5)]), i=.001, o=.1)
    start('crackle'); c = duo(load('fire/hot_steel_on_wood_01', 1.4, 6.8), 1.7, 'cr'); r = duo(speed(load('fire/furnace_roar_01'), 5), 1.7, 'rr'); put('brass/crackle', mix([(0, shape(unit(tame(c, 14)), (0, 0), (.2, 1), (1.3, 1), (1.7, 0)), 0), (0, shape(unit(r), (0, 0), (.3, 1), (1.7, 0)), -5)]), .02, .3)
    takes('brass/rub', 2, lambda i: shape(unit(lp(speed(load(f'scrape/disk_on_concrete_0{2 - i}', .1, .5), -11), 2600)), (0, 0), (.08, 1), (.2, .3), (.3, .9), (.5, 0)), i=.01)
    takes('brass/servo', 2, lambda i: mix([(0, shape(unit(lp(bend(load('hydraulic/loader_bucket_01', .3, 2.4), (0, -9), (.1, -3 - i), (.5, -6)), 2600)), (0, 0), (.08, 1), (.4, .6), (.5, 0)), 0), (.46, hit('hollow_thud_02', -3, 0, .3), -5), (.05, unit(load(f'pneumatic/exhaust_vent_0{3 + i}')), -10)]))
    takes('brass/clap', 3, lambda i: mix([(0, hit(f'brake_drum_0{i + 1}', -6, 0, .4), -3), (0, hit(f'barrel_drum_0{i + 2}', -2 + i, 0, .4), 0), (0, hit(f'steel_on_steel_0{i + 5}', -11, 0, .25), -7)]), i=.0004, o=.1)
    def crank(i): st = -1 - 2 * i; r_ = load('ratchet/hoist_pawl_01', 0, .5); return mix([(0, unit(speed(load(('motor/crank_machine_01', 'motor/crank_machine_02')[i % 2], 1.85 if i % 2 == 0 else 1.6, 2.6 if i % 2 == 0 else 2.0), st - 3)), 0), (0, unit(lp(speed(r_, st - 5), 5000)), -4), (0, low(i, -2), -4), (.05, unit(load(f'pneumatic/exhaust_vent_0{i + 4}')), -9)])
    takes('brass/crank', 3, crank, o=.12)
    takes('brass/clank', 2, lambda i: mix([(0, hit(f'clank_0{2 + 4 * i}', -14, 0, .8), -4), (0, hit('barrel_hit_08', -8, 0, .5), 0), (0, low(2 + i, -3), -2)]), i=.0004, o=.2)
    takes('brass/knock', 2, lambda i: mix([(0, unit(strike(speed(load('glass/clink_01', 0, .2), -9))), -2), (0, hit('pot_dull_01', 5 + i, 0, .25), -11), (0, hit('steel_on_steel_03', -5, 0, .15), -4)]), i=.0004)
    start('needle'); put('brass/needle', mix([(0, unit(load('mechanism/lock_01')), 0), (.03, unit(speed(load('spring/scissor_spring_02', 0, .4), 4)), -10), (0, shape(unit(st_())[:int(.32 * SR)], (0, 0), (.02, 1), (.2, .8), (.32, 0)), -5)]), .0005)
    # What cools down ticks: one fine stroke in thin iron, none like the last.
    takes('brass/tick', 3, lambda i: unit(strike(speed(load(f'debris/ringing_clicks_0{(1, 6, 7)[i]}', 0, .35), -3 + 2 * i))), i=.0003, o=.15)
    start('exhale'); put('brass/exhale', shape(unit(lp(S(), 3200))[:int(1.1 * SR)], (0, 0), (.05, 1), (.37, .6), (1.1, 0)), .01, .2)
    start('leak'); put('brass/leak', shape(unit(hp(st_(), 700))[:int(.60 * SR)], (0, 0), (.1, .4), (.55, 1), (.6, .8)), .02, .03)
    start('pfff'); s = S(); put('brass/pfff', mix([(0, shape(unit(lp(s, 3600)), (0, .3), (.04, 1), (.5, .8), (1.6, .45), (2.0, .2), (2.7, 0))[:int(2.7 * SR)], 0), (0, shape(unit(hp(st_(), 1800))[:int(2.6 * SR)], (0, 1), (1.7, .5), (2.6, 0)), -13)]), .004, .6)

def halo():      # almost nothing: air from the turbine, and blades as fine as glass. The turbine itself bends with her (victory: bend).
    # Air first: the whine is turned down, because a gliding whine sounds like a drill.
    J = Shared(lambda: mix([(0, unit(calm(hp(duo(load('jet/idle_01'), 5, 'hj'), 260), 3, 16)), 0), (0, unit(bp(duo(load('steam/hiss_04', 2.7, 6.8), 5, 'hk'), 600, 5200)), -5)])); blade = lambda k, st=0: unit(strike(speed(load(f'glass/bottles_rattle_0{k}', 0, .3), st)))
    thin = lambda k, st: unit(hp(strike(speed(load(f'impact/angle_iron_0{1 + k % 2}', 0, .5), st)), 1500))
    start('thrust'); x = bend(J(), (0, -6), (.3, 0), (.8, 0), (1.5, -4)); put('halo/thrust', shape(unit(x), (0, 0), (.16, 1), (.6, .5), (1.5, 0)), .02, .4)
    r = rng('feathers'); start('feathers'); put('halo/feathers', mix([(.085 * i + r.uniform(0, .012), blade((1, 3, 4, 5, 2)[i % 5], 2 + .55 * i), -8 + .5 * i) for i in range(12)] + [(.085 * i, unit(bp(speed(load(f'sweep/stick_0{1 + i % 3}'), 2 + .3 * i), 900, 7000)), -19) for i in range(12)]), .0005, .2)
    def fan(n_, st, d, per, key): q = rng(key); return mix([(per * i * (1 - .02 * i), (blade if i % 2 else thin)((1, 5, 3, 4, 2)[i % 5], st + d * i), -7 + q.uniform(-3, 0) - (3 if i < n_ - 1 else 0)) for i in range(n_)] + [(per * n_ * .86, thin(0, 3), -10)])
    takes('halo/fan_shut', 2, lambda i: fan(9, 9 - i, -.7, .024, f'fs{i}'), i=.0005, o=.15); start('fan_open'); put('halo/fan_open', fan(4, 3, .8, .045, 'fo')[:int(.35 * SR)], .0005, .12)
    B = Shared(lambda: load('bell/singing_bowl_02', .3, 6))
    start('ring_tilt'); put('halo/ring_tilt', mix([(0, thin(1, 6), 0), (.02, fade(unit(speed(B(), 7))[:int(.7 * SR)], .1, .5), -14)]), .0005, .3)
    start('ring_spin'); x = bend(B(), (0, 1), (.7, 7), (1.9, 7.6), (2.02, 7.6)); a = bend(J(), (0, 0), (1.2, 3), (2.02, 3.5)); put('halo/ring_spin', mix([(0, shape(unit(x), (0, 0), (.7, .8), (1.9, 1), (2.0, 0)), -6), (0, shape(unit(hp(a, 1200)), (0, 0), (.8, 1), (1.95, .9), (2.02, 0)), 0)]), .02, .02)
    start('ring_set'); put('halo/ring_set', mix([(0, unit(strike(speed(load('glass/clink_01', 0, .3), -2))), -2), (0, thin(0, 8), 0)]), .0004, .12)
    start('snap'); put('halo/snap', mix([(0, unit(strike(load('spring/scissor_spring_04', 0, .25))), 0), (.003, blade(2, 7), -6)]), .0003, .08)
    takes('halo/tick', 3, lambda i: mix([(0, thin(i, 3 - 1.5 * i), 0), (0, blade((1, 4, 5)[i], 6 - i), -8)]), i=.0004, o=.05)
    start('brush'); put('halo/brush', shape(unit(bend(J(), (0, -3), (.12, 1), (.55, -3))), (0, 0), (.09, 1), (.25, .5), (.55, 0)), .01, .1)
    start('breath'); put('halo/breath', shape(unit(hp(bend(J(), (0, 6), (.4, 1)), 900)), (0, 0), (.05, 1), (.4, 0)), .01, .1)
    start('toe'); put('halo/toe', mix([(0, unit(strike(speed(load('foot/stone_step_01', 0, .3), 7))), 0), (0, blade(4, 3), -8)]), .0005, .08)
    start('stop'); put('halo/stop', mix([(0, thin(1, 1)[:int(.12 * SR)], 0), (0, unit(speed(load('servo/lens_focus_07', 0, .12), 4)), -4)]), .0004, .08)
    start('stutter'); put('halo/stutter', mix([(t, unit(hp(strike(speed(load(f'fire/forge_ignition_0{k}', 0, .3), 5)), 200)), d) for t, k, d in ((0, 1, 0), (.10, 3, -3), (.17, 2, -6), (.29, 1, -2))]), .001, .1)

def viper():     # joints, scales and valves. The hiss is a valve every time: it opens hard, narrows and shuts; nothing breathes.
    lens = lambda k, a=0, b=.9: load(f'servo/lens_focus_{k:02d}', a, b); H = Shared(lambda: duo(load('steam/burst_03', .5, 1.15), 2, 'vh'))
    def valve(L, lo=2600, hi=9500, shut=True): return mix([(0, unit(load('mechanism/lock_01', 0, .1)), -9), (.004, shape(bp(unit(H()), lo, hi)[:int(L * SR)], (0, 1), (.03, .7), (L, .12)), 0)] + ([(L, unit(load('pneumatic/hose_coupler_03', 0, .06)), -12)] if shut else []))
    scale = lambda k, st: unit(hp(strike(speed(load(f'impact/sheet_hit_0{k}', 0, .3), st)), 700))
    def small(k, L, st, fall=6):        # a stepping axis; high and narrow, low it would be an engine
        st += 4; m = calm(load('servo/scanner_01', (.2, 2.3)[k % 2], (2.2, 3.9)[k % 2]), 6); x = bend(m, (0, st - 2), (.03, st), (L * .8, st - .3 * fall), (L, st - fall * .6)); L = len(x) / SR; return shape(unit(hp(x, 600)), (0, 0), (.02, 1), (L * .7, .8), (L, 0))
    start('servos_down'); put('viper/servos_down', mix([(t, small(k, L, st, 9), d) for t, k, L, st, d in ((0, 0, .5, 3, 0), (.24, 1, .5, 1, -2), (.52, 0, .5, -1, -3), (.84, 1, .45, -3, -5), (1.18, 0, .4, -5, -8))] + [(t + .4, unit(load('mechanism/lock_05', 0, .15)), -14) for t in (0, .3, .55, .9)] + [(1.6, unit(load('mechanism/lock_07', 0, .3)), -11)]), .002, .15)
    takes('viper/servo', 3, lambda i: mix([(0, small(i % 2, .26 + .05 * i, 4 - i), 0), (.25 + .05 * i, unit(load(f'mechanism/lock_0{5 + i}', 0, .12)), -11)]), i=.002)
    # The hood is a fan of thin plates: they slide out of one another and lie down, ever more of them; shut, all fall together.
    def plates(m, gap, st, up): return [(sum(gap * (1 - .5 * up * j / m) for j in range(q)), lp(scale(1 + 2 * (q % 3), st + (.5 if up > 0 else -.6) * q), 7500)[:int(.07 * SR)], -7 + 5 * up * q / m) for q in range(m)]
    for i in range(3): start(f'rib_{i + 1}'); put(f'viper/rib_{i + 1}', mix(plates(5 + 2 * i, .021, 8 + i, 1) + [(0, small(0, .16 + .04 * i, 2 + 2 * i, -3), -5), (.085 + .02 * i, unit(speed(load('spring/release_01', .58, .9), 7 + i)), -7), (.11 + .02 * i, valve(.24 + .06 * i), -13)]), .0005, .05)
    start('clack'); put('viper/clack', mix(plates(8, .007, 9, -.6) + [(.05, lp(hit('gate_close_01', 7, 0, .3), 4500), 0), (.09, valve(.30), -14)]), .0004, .08)
    # Steel on stone, one line of 2.13 s (30 to 94): it swells with every small step and never lifts.
    start('scratch'); a = load('scrape/on_stone_06', .15, .75); s = duo(bp(a, 1800, 9000), 2.2, 'sc'); k = duo(hp(load('scrape/disk_on_concrete_03', 1.0, 2.7), 1500), 2.2, 'sd'); t = np.arange(len(s)) / SR; e = (.62 + .38 * np.sin(2 * np.pi * t / .467 - 1.2) ** 2)[:, None]; put('viper/scratch', shape(mix([(0, unit(calm(s, 7)), 0), (0, unit(k), -3)]) * e[:len(s)], (0, 0), (.04, 1), (2.06, .85), (2.13, 0))[:int(2.13 * SR)], .004, .03)
    takes('viper/tap', 3, lambda i: mix([(0, hit('angle_iron_02', 2 + i, 0, .18), 0), (0, unit(strike(speed(load('ratchet/wrench_click_03', 0, .15), 1))), -5)]), i=.0003)
    start('claw'); put('viper/claw', mix([(0, unit(strike(load('scrape/on_stone_03'))), -4), (0, hit('on_concrete_04', 3, 0, .3), 0), (0, hit('angle_iron_01', -2, 0, .3), -5)]), .0004, .08)
    takes('viper/scrape', 5, lambda i: shape(unit(bp(speed(load(('scrape/knife_01', 'scrape/on_stone_01', 'sweep/blade_01', 'scrape/on_stone_05', 'scrape/knife_01')[i] if i != 2 else 'scrape/knife_01', *((.3, .75), (0, .3), (.35, .7), (0, .24), (.2, .75))[i]), -1.5 + i * .9), 900, 8500)), (0, .15), (.08, 1), (.3, 0)), i=.01)
    takes('viper/smooth', 2, lambda i: mix([(0, shape(unit(bp(duo(load('steam/hiss_02', 2.4, 6.8), .7, f'sm{i}'), 1400, 6500)), (0, 0), (.25, 1), (.7, 0)), 0), (0, shape(small(1, .6, -2 + i, 2), (0, .3), (.6, .5)), -9)] + [(.07 * j + .03, scale(1 + 2 * (j % 3), 11 + j % 2), -21) for j in range(8)]), i=.02, o=.1)
    start('tail'); put('viper/tail', mix([(0, hit('angle_iron_02', -7, 0, .2), 0), (0, unit(strike(speed(load('foot/stone_step_01', 0, .25), 4))), -4), (.011, scale(3, 12)[:int(.06 * SR)], -14)]), .0004, .06)

# Titan and Echo use takes made with OpenAI Sound (library/generated); without them (GENERATED=0) ../generated.mjs lets their own machine sounds play instead.
moves = lambda a, b: load('generated/titan_echo_moves', a, b); body = lambda a, b: load('generated/titan_echo', a, b)

def titan():     # 900 kg that would rather not break anything: whatever he does lightly still has its weight.
    takes('titan/rev', 2, lambda i: mix([(0, shape(unit(moves((3.81, 7.51)[i], (6.04, 9.74)[i])), (0, .6), (.05, 1), (.75, 1), (1.3, .5), (2.2, 0)), 0), (0, shape(unit(lp(speed(moves((3.81, 7.51)[i], (6.04, 9.74)[i]), -7), 500)), (0, .5), (.1, 1), (.8, 1), (1.7, 0)), -3)]), i=.004, o=.3)
    takes('titan/cough', 3, lambda i: mix([(0, unit(speed(moves((16.28, 20.26, 21.98)[i], (16.56, 20.52, 22.22)[i]), -1 - i)), 0), (.004, unit(speed(moves((16.28, 20.26, 21.98)[i], (16.56, 20.52, 22.22)[i]), -6)), -3), (.02, shape(unit(moves(72.7, 73.6)), (0, .6), (.3, 0)), -14), (0, low(i, -2), -13)]), i=.001, o=.08)
    # One clap too loud: two excavator buckets, the weight of a slab under them, and the ring until he holds his hands still 1.9 s later.
    start('clang'); put('titan/clang', mix([(0, shape(unit(moves(26.43, 28.52)), (0, 1), (1.82, .5), (1.92, 0)), 0), (0, shape(unit(speed(moves(35.16, 37.9), -3)), (0, 1), (1.82, .5), (1.92, 0)), -4), (0, unit(body(2.6, 3.8)), -3), (0, low(1, -5), -3)]), i=.0004, o=.05)
    start('hush'); put('titan/hush', mix([(0, unit(lp(body(4.9, 5.4), 900)), 0), (.01, unit(load('mechanism/lock_07', 0, .3)), -12)]), .003, .15)
    takes('titan/ping', 2, lambda i: mix([(0, lp(speed(unit(moves((41.05, 45.34)[i], (41.23, 45.55)[i])), -9 - i), 5000), 0), (.0, hit('clank_03', 2 - i, 0, .2), -8), (.19, hit('clank_05', 4, 0, .15), -14)]), i=.0003, o=.1)
    takes('titan/beep', 4, lambda i: lp(speed(unit(moves((50.41, 51.70, 55.62, 58.25)[i], (50.78, 52.09, 55.98, 58.61)[i])), -2), 6500), i=.004, o=.03)
    start('relay'); put('titan/relay', mix([(0, unit(speed(load('mechanism/toggle_switch_01', 0, .5), -5)), 0), (.001, unit(lp(load('mechanism/lock_07', 0, .35), 3500)), -4)]), .0004, .06)
    start('hiss'); put('titan/hiss', shape(unit(moves(63.48, 69.4)), (0, 0), (.05, 1), (.9, .8), (1.2, .1), (1.3, 0)), .004, .05)
    start('sigh'); put('titan/sigh', shape(unit(lp(moves(72.7, 78.6), 3000)), (0, 0), (.08, 1), (.35, .6), (.8, 0)), .01, .1)
    takes('titan/boom', 3, lambda i: mix([(0, unit(fade(lp(speed(body((26.0, 28.7, 31.4)[i], (27.0, 29.7, 32.4)[i]), -1 - i), 1500)[:int(.5 * SR)], .001, .3)), 0), (.01 * i, unit(load('foot/concrete_heavy_03')), -5 - 2 * i), (.06 + .02 * i, unit(moves(83.0 + .5 * i, 83.3 + .5 * i)), -17), (0, low(i, -2), -7)]), i=.002, o=.25)
    start('thud'); put('titan/thud', mix([(0, unit(speed(body(7.6, 8.8), -2)), 0), (0, low(3, -5), -2), (.09, shape(unit(moves(82.77, 83.3)), (0, 1), (.4, 0)), -14)]), .0006, .3)
    takes('titan/creak', 2, lambda i: shape(unit(bend(load('stress/closet_door_01', .3, 1.6), (0, -9 - i), (.6, -12 - i))), (0, .3), (.08, 1), (.6, 0)), i=.01, o=.1)
    start('rattle'); put('titan/rattle', shape(unit(moves(82.77, 85.2)), (0, .3), (.12, 1), (1.45, .85), (1.54, 0)), .004, .02)
    start('grip'); put('titan/grip', mix([(0, unit(body(10.3, 10.9)), 0), (.004, unit(load('mechanism/lock_07', 0, .3)), -9)]), .0006, .12)
    start('winch_up'); w = lambda st0, st1, a: bend(calm(body(a, a + 1.8), 4), (0, st0), (.75, st1)); put('titan/winch_up', shape(unit(w(-4, -1, 63.9)), (0, .4), (.06, 1), (.68, .9), (.75, 0)), .004, .03)
    start('winch_down'); put('titan/winch_down', shape(unit(w(-3, -7, 69.6)), (0, .4), (.06, 1), (.62, .8), (.7, 0)), .004, .03)

def echo():      # springs, rubber and air. No bell and no whistle: her jokes are made of what she is made of.
    # A coil spring let go, and its damper. The strike of it is what hops; the long shimmer afterwards is a cartoon.
    takes('echo/spring', 5, lambda i: mix([(0, shape(unit(lp(next_onset(131 + 2.75 * i), 5500)), (0, 1), (.2, .8), (.62, 0)), 0), (0, shape(unit(bend(load(f'spring/scissor_spring_0{i + 1}', 0, .6), (0, 0), (.5, 3))), (0, 1), (.45, 0)), -2), (0, unit(lp(speed(moves(97.2 + .86 * i, 97.36 + .86 * i), -4), 900)), -13)]), i=.0008, o=.1)
    takes('echo/rubber', 8, lambda i: unit(lp(speed(moves((93.91, 97.20, 100.67, 104.08, 105.73, 107.48, 110.78, 112.44)[i], (94.05, 97.36, 100.84, 104.27, 105.88, 107.67, 110.94, 112.60)[i]), -3 + (i % 4) * 1.4), 4500)), i=.0006, o=.04)
    takes('echo/clap', 3, lambda i: mix([(0, unit(lp(speed(moves((95.50, 109.14, 116.56)[i], (95.67, 109.31, 116.74)[i]), 1 + i), 3600)), 0), (.001, hit(f'box_hit_0{(1, 4, 1)[i]}', 2 + i, 0, .4), -3), (.003, hit(f'clank_0{4 + i}', -3, 0, .4), -12)]), i=.0004, o=.15)
    takes('echo/squeak', 3, lambda i: shape(unit(bp(bend(load('stress/braking_metal_01', .6 + 1.1 * i, 2.2 + 1.1 * i), (0, 6 + i), (.05, 8 + i), (.17, 5 + i)), 500, 4500)), (0, 0), (.02, 1), (.12, .7), (.17, 0)), i=.004, o=.02)
    takes('echo/puff', 2, lambda i: shape(unit(hp(moves((156.28, 158.03)[i], (157.25, 158.96)[i]), 300)), (0, .3), (.06, 1), (.3, .6), (.42, 0)), i=.006, o=.05)
    start('air_out'); put('echo/air_out', shape(unit(hp(moves(159.84, 162.1), 250)), (0, .6), (.04, 1), (.6, .7), (1.1, 0)), .004, .1)
    takes('echo/flop', 2, lambda i: mix([(0, unit(moves((143.11, 147.77)[i], (143.29, 148.09)[i])), 0), (.01, unit(lp(speed(moves(99.81, 99.97), -5), 700)), -9)]), i=.001, o=.05)
    start('pop'); put('echo/pop', mix([(0, unit(moves(153.38, 153.5)), 0), (.012, unit(load('pneumatic/hose_coupler_03', 0, .06)), -9)]), .0004, .04)
    start('tss'); put('echo/tss', shape(unit(hp(moves(120.0, 120.24), 2500)), (0, 1), (.05, .6), (.22, 0)), .0006, .03)
    start('choke'); put('echo/choke', mix([(0, unit(load('pneumatic/hose_coupler_02', 0, .08)), 0), (.003, unit(moves(107.48, 107.55)), -4)]), .0004, .02)
    start('bump'); put('echo/bump', mix([(0, unit(lp(speed(moves(96.35, 96.52), -4), 1800)), 0), (0, low(2, 6), -10), (.004, unit(next_onset(98, which=body)), -5), (.14, unit(speed(moves(101.47, 101.66), -3)), -7), (.02, shape(unit(load('spring/scissor_spring_03', 0, .5)), (0, 1), (.4, 0)), -10)]), .0005, .2)
    takes('echo/creak', 2, lambda i: shape(unit(lp(bend(load('spring/scissor_spring_05', .0 + .1 * i, 1.0), (0, -9 + i), (.4, -13 + i)), 3000)), (0, .5), (.06, 1), (.42, 0)), i=.01, o=.06)
def next_onset(t, which=None, w=2.4, long=.7):
    """the first event after t in the take of her body"""
    x = body(t, t + w); e = np.abs(x).max(1); k = int(np.argmax(e > .35 * e.max())); return x[max(0, k - 40):k + int(long * SR)]

def ronin():     # leather, cloth, lacquered steel strips on cord, and one blade. Quiet: everything he does is small and exact.
    skin = Shared(lambda: hp(load('percussion/bassdrum_rub10_01', .3, 5.0), 300)); blade = lambda st, l: unit(speed(load('sweep/blade_01', 0, .36), st))[:int(l * SR)]
    vent = Shared(lambda: hp(load('steam/hiss_02', 2.4, 7.0), 300)); rub = lambda a, l, lo, hi: unit(lp(hp(vent()[int(a * SR):int((a + l) * SR)], lo), 2 * hi)); lathe = lambda i, st, k=9000: unit(lp(speed(load(f'impact/pan_0{1 + i % 2}', 0, .3), st), k))      # one strip against the next
    def strips(n, long, seed, st=4):      # loose strips on cord: no two alike, in little clusters, never a run
        q = np.random.default_rng(seed + 40); src = ('impact/pan_01', 'impact/pan_02', 'impact/clank_05', 'impact/clank_02', 'chain/rattle_01'); at = np.sort(long * q.beta(1.1, 2.2, n)); at[0] = 0
        return mix([(float(at[j]), shape(unit(hp(lp(speed(load(src[int(q.integers(0, 5 if j else 2))], 0, .3), st + float(q.uniform(-5, 4))), float(q.uniform(3500, 9000))), 500)), (0, 1), (float(q.uniform(.03, .16)), 0)), -3 - 9 * float(at[j]) / long - float(q.uniform(0, 11))) for j in range(n)])
    tick = lambda i: mix([(0, unit(load(f'mechanism/lock_0{(3, 5, 9)[i % 3]}', 0, .12)), -2), (.004, shape(lathe(i, 9), (0, 1), (.06, 0)), -7)])
    takes('ronin/tick', 3, tick, i=.0003, o=.05)
    takes('ronin/strips', 2, lambda i: strips(9, .42, i), i=.0004, o=.08); start('rattle'); put('ronin/rattle', lp(strips(20, 1.1, 3, -5), 3800), .0004, .2)
    start('grip'); put('ronin/grip', mix([(0, shape(unit(lp(skin()[:int(.25 * SR)], 3000)), (0, .2), (.05, 1), (.22, 0)), -4), (.05, unit(load('mechanism/lock_03', 0, .3)), -3), (.055, shape(lathe(1, 4), (0, 1), (.1, 0)), -11)]), .002, .06)
    # the draw: the blade runs out of its rail and is gone. Then the same way back, slower, with the lock at the end
    start('draw'); run = unit(hp(load('scrape/knife_01', .15, .6), 900)); put('ronin/draw', mix([(0, shape(run, (0, .3), (.06, .9), (.12, 1), (.3, 0)), -9), (.04, blade(-3, .4), 0), (.055, blade(2, .3), -7)]), .003, .1)
    start('sheathe'); put('ronin/sheathe', mix([(0, shape(unit(lp(run, 6000)), (0, .2), (.10, .5), (.16, 0)), -14), (.0, unit(lp(load('mechanism/lock_03', 0, .33), 3400)), -7), (.002, hit('box_hit_01', -2, 0, .35), -1), (.004, shape(lp(hit('lid_ring_02', -8, 0, .6), 2600), (0, 1), (.55, 0)), -7)]), .0005, .25)
    start('wipe'); put('ronin/wipe', mix([(0, shape(rub(.4, .56, 700, 4200), (0, 0), (.07, .8), (.16, .55), (.30, 1), (.42, .5), (.55, 0)), 0), (0, shape(speed(run, -5)[:int(.5 * SR)], (0, 0), (.1, .7), (.3, 1), (.5, 0)), -12)]), .01, .05)      # after the draw: the same blade, slower
    takes('ronin/swish', 2, lambda i: mix([(0, blade(-1 - 3 * i, .36), 0), (.01, shape(unit(lp(load(f'sweep/stick_0{1 + i}', 0, .27), 4000)), (0, .5), (.05, 1), (.26, 0)), -5)]), i=.004, o=.08)
    # the thumb on leather over wood: six blows, each a different one, with their own ends
    takes('ronin/pat', 6, lambda i: mix([(0, shape(lp(hit(('box_hit_01', 'box_hit_03', 'box_hit_02', 'box_hit_04', 'hollow_thud_02', 'hollow_thud_03')[i], (3, 1, 4, 2, 5, 4)[i], 0, .4), (2600, 1900, 3000, 2300, 2100, 2700)[i]), (0, 1), (.09, .5), (.3, 0)), 0), (.012, shape(unit(lp(skin()[int((.4 + .5 * i) * SR):int((.55 + .5 * i) * SR)], 3800)), (0, .2), (.03, 1), (.13, 0)), -14 - i % 3)]), i=.0008, o=.1)
    takes('ronin/tap', 6, lambda i: mix([(0, unit(lp(load(f'foot/{("metal_step_01", "stone_step_01", "metal_step_02", "stone_step_02", "concrete_step_01", "concrete_step_02")[i]}', 0, .4), 5500)), 0), (.002, shape(lp(hit(f'box_hit_0{1 + i % 4}', -3 + i % 3, 0, .3), 1500), (0, 1), (.2, 0)), -6), (.012 + .006 * (i % 3), strips(3, .06, i), -15)]), i=.0006, o=.12)
    takes('ronin/felt', 2, lambda i: mix([(0, shape(rub(1.2 + .7 * i, .3, 600, 2600), (0, 0), (.05, 1), (.14, .4), (.28, 0)), 0), (.05, shape(lathe(i, -1, 2500), (0, 1), (.08, 0)), -13)]), i=.006, o=.05)
    start('cloth'); put('ronin/cloth', mix([(0, shape(unit(lp(hp(skin()[int(2.2 * SR):int(2.8 * SR)], 250), 3200)), (0, 0), (.10, .8), (.17, .4), (.25, .6), (.36, .2), (.45, 0)), -3), (.21, lp(strips(5, .2, 9, -2), 4000), -11)]), .01, .08)
    start('scrape'); q = speed(unit(lp(hp(load('scrape/on_stone_06', .1, 1.0), 90), 1100)), -4); put('ronin/scrape', mix([(0, shape(q[:int(.95 * SR)], (0, 0), (.08, .7), (.35, 1), (.6, .55), (.93, 0)), -5), (0, shape(unit(lp(load('foot/gravel_step_02', 0, .9), 4200)), (0, .5), (.3, .8), (.88, 0)), 0), (.5, shape(unit(lp(load('foot/gravel_step_01', .05, .5), 3600)), (0, .3), (.4, 0)), -9)]), .01, .15)      # the edge of an iron sole through grit; a disk on concrete buzzed and stopped dead
    start('settle'); put('ronin/settle', mix([(0, unit(lp(load('foot/stone_step_02', 0, .4), 3000)), -5), (0, low(3, 2), -10), (.03, strips(12, .4, 1), -3)]), .001, .1)
    start('kneel'); put('ronin/kneel', mix([(0, shape(rub(3.6, .34, 500, 2600), (0, 0), (.1, 1), (.32, 0)), -9), (0, unit(lp(load('foot/stone_step_01', 0, .4), 2600)), -3), (0, low(0, 1), -7), (.05, strips(8, .3, 2), -8)]), .001, .1)
    air = lambda l, k, pts: shape(unit(lp(vent()[:int(l * SR)], k)), *pts)
    start('breath'); put('ronin/breath', mix([(0, shape(lp(load('steam/burst_04', .02, 2.25), 3200), (0, .5), (.06, 1), (1.6, .8), (2.09, 0)), 0), (0, shape(unit(lp(skin()[:int(2.1 * SR)], 900)), (0, 0), (.3, 1), (1.5, .5), (2.09, 0)), -9)]), .02, .02)      # a real valve that loses its pressure, and the leather that sinks with it
    start('sigh'); put('ronin/sigh', air(.62, 2300, ((0, 0), (.06, 1), (.3, .6), (.6, 0))), .01, .06)
    # his arm in slow motion: every tooth of the gear train is heard. It stops on one of them
    start('gears'); g = lp(hp(bend(load('gear/cog_wheel_01', .3, 3.5), (0, -9), (.45, -12), (.75, -15)), 330), 4000); put('ronin/gears', shape(unit(g), (0, .3), (.06, 1), (.6, .8), (.72, .5), (.735, 0)), .004, .01)
    start('stop'); put('ronin/stop', mix([(0, unit(load('ratchet/wrench_click_03', 0, .2)), -2), (0, hit('box_hit_03', -2, 0, .2), 0), (.01, shape(lathe(0, 3), (0, 1), (.1, 0)), -9)]), .0004, .08)
    start('hand'); put('ronin/hand', mix([(0, unit(lp(hit('box_hit_02', -1, 0, .2), 2500)), 0), (.002, unit(lp(hit('clank_05', -7, 0, .2), 4000)), -9), (.02, shape(unit(lp(skin()[int(2 * SR):int(2.3 * SR)], 3500)), (0, .3), (.08, 1), (.28, 0)), -10)]), .0006, .08)
    start('creak'); put('ronin/creak', mix([(0, shape(unit(lp(bend(load('stress/closet_door_01', .5, 2.0), (0, -6), (.35, -9)), 2600)), (0, 0), (.06, 1), (.33, 0)), -9), (.34, shape(lathe(0, 0), (0, 1), (.25, 0)), 0), (.44, shape(lathe(1, 2), (0, 1), (.12, 0)), -9)]), .004, .12)

def frost():     # a cold store: ice that creaks, gas that falls, one slow compressor, a handwheel. He is exact, so are the sounds.
    gas = Shared(lambda: hp(load('steam/hiss_02', 1.0, 7.0), 260)); vent = lambda a, l, k: unit(lp(gas()[int(a * SR):int((a + l) * SR)], k)); ram = lambda i, st=-6: unit(lp(speed(load(f'airtool/chisel_start_0{(8, 6, 5, 7, 3)[i % 5]}', 0, .4), st), 4200)); ice = lambda i, st=0, l=.5: unit(strike(speed(load(f'ice/crack_0{1 + i % 9}', 0, .9), st)))[:int(l * SR)]
    def frozen(n, long, seed, st=5, top=9000):      # ice that grows or crumbles: little cracks, no two alike, thinning out
        q = np.random.default_rng(seed + 70); at = np.sort(long * q.beta(1.0, 1.7, n)); at[0] = 0
        return mix([(float(at[j]), shape(hp(lp(ice(int(q.integers(0, 9)), st + float(q.uniform(-4, 6)), .3), float(q.uniform(3500, top))), 500), (0, 1), (float(q.uniform(.02, .13)), 0)), -2 - 8 * float(at[j]) / long - float(q.uniform(0, 11))) for j in range(n)])
    takes('frost/scratch', 3, lambda i: mix([(0, shape(unit(lp(hp(speed(load(f'scrape/disk_on_concrete_0{1 + i}', (.12, .3, .9)[i], (.12, .3, .9)[i] + .5), -1.5 * i), 700), 7000)), *(((0, 0), (.03, 1), (.12, .5), (.17, .9), (.25, 0)), ((0, 0), (.08, .7), (.20, 1), (.33, 0)), ((0, 0), (.02, 1), (.07, .3), (.12, .8), (.17, .3), (.21, .7), (.29, 0)))[i]), -2), (.05, frozen(5, .22, i, 6), -5)]), i=.004, o=.05)
    takes('frost/breath', 2, lambda i: mix([(0, shape(vent(.2 + 1.2 * i, .85, 3600), (0, 0), (.07, 1), (.35, .6), (.84, 0)), 0), (.3, frozen(5, .5, 10 + i, 9), -19)]), i=.01, o=.1)
    start('fog'); put('frost/fog', mix([(0, hit('angle_iron_01', -4, 0, .3), -12), (.01, shape(unit(lp(load('steam/burst_06', 0, 2.3), 7500)), (0, 1), (.6, .7), (1.5, .3), (2.28, 0)), 0), (.5, frozen(8, 1.2, 97, 7), -13)]), .002, .15)
    start('inhale'); put('frost/inhale', mix([(0, shape(unit(lp(load('pneumatic/suction_vent_01', .1, .8), 3800)), (0, 0), (.22, 1), (.30, .7), (.36, 0)), 0)]), .01, .03)
    start('stamp'); put('frost/stamp', mix([(0, hit('hollow_thud_02', -5, 0, .6), 0), (0, low(1, -1), -4), (.001, ram(0, -4), -5), (.004, ice(2, -2, .4), -5), (.05, frozen(9, .45, 3, 4), -12)]), .0005, .15)
    takes('frost/knock', 3, lambda i: mix([(0, ram(i, -5 + i), 0), (0, hit(f'hollow_thud_0{1 + i}', -3, 0, .35), -3), (.003, ice(i + 4, 3, .1), -13)]), i=.0004, o=.12)
    start('line'); put('frost/line', mix([(0, shape(vent(.4, 1.8, 5000), (0, 0), (.12, .9), (.9, .7), (1.6, .4), (1.78, 0)), -6), (.1, frozen(26, 1.6, 21, 3), -2)]), .01, .1)
    takes('frost/crackle', 2, lambda i: frozen(20, 1.1, 30 + i, 4 - 3 * i), i=.0005, o=.1)
    start('stop'); put('frost/stop', mix([(0, hit('angle_iron_01', -6, 0, .3), -2), (.002, hit('steel_on_steel_04', -6, 0, .5), 0), (.004, hit('hollow_thud_02', -2, 0, .35), -7), (.03, shape(unit(load('steam/silo_release_02', 0, .3)), (0, 1), (.28, 0)), -17)]), .0005, .1)
    takes('frost/tick', 4, lambda i: mix([(0, shape(ice(i, 7, .12), (0, 1), (.07, 0)), 0), (.001, shape(hit('box_hit_03', 7, 0, .1), (0, 1), (.05, 0)), -9)]), i=.0003, o=.03)
    start('clap'); put('frost/clap', mix([(0, hit('steel_on_steel_03', -7, 0, .4), 0), (0, hit('hollow_thud_01', -1, 0, .4), -2), (.004, shape(unit(lp(load('steam/burst_08', 0, 1.3), 7500)), (0, 1), (.25, .5), (1.28, 0)), -9)]), .0004, .15)
    takes('frost/ting', 4, lambda i: mix([(0, unit(strike(hp(speed(load(('glass/clink_01', 'debris/ringing_clicks_02', 'glass/clink_01', 'debris/ringing_clicks_05')[i], 0, .8), (3, 2, -2, 5)[i]), 700)))[:int(.6 * SR)], 0), (.05 + .02 * i, frozen(3, .1, 80 + i, 8), -10)]), i=.0003, o=.25)
    start('drip'); put('frost/drip', mix([(0, shape(unit(strike(hp(speed(load('glass/clink_01', 0, .3), -4), 500))), (0, 1), (.05, 0)), -5), (.004, shape(unit(lp(ram(1, 6), 1800)), (0, 1), (.09, 0)), 0)]), .0004, .04)
    start('door'); put('frost/door', mix([(0, unit(load('impact/car_door_02', 0, .6)), 0), (.05, hit('angle_iron_02', -5, 0, .3), -9)]), .001, .12)      # a cold store's door: rubber, weight, one latch
    takes('frost/creak', 3, lambda i: mix([(0, ice(2 + 2 * i, -5, .5), 0), (.07 + .03 * i, ice(5 + i, -3, .3), -6), (.02, frozen(14, .5, 50 + i, -1), -2)]), i=.0005, o=.1)
    start('patter'); put('frost/patter', mix([(0, ice(5, -4, .5), 0), (.03, unit(strike(load('ice/smash_02', 0, .9))), -7), (.12, frozen(22, 1.1, 60, 6), -5)]), .0005, .15)
    start('wipe'); put('frost/wipe', mix([(0, shape(unit(lp(hp(load('scrape/disk_on_concrete_03', 2.0, 2.5), 500), 5500)), (0, 0), (.08, 1), (.2, .4), (.3, .8), (.45, 0)), 0), (.0, shape(unit(lp(hp(load('scrape/disk_02', .4, .9), 500), 6000)), (0, 0), (.1, 1), (.4, 0)), -8)]), .01, .06)      # a glove over a cold visor
    takes('frost/wheel', 2, lambda i: mix([(0, unit(hp(load(f'mechanism/lead_screw_vise_0{1 + i}', 0, .7), 150)), 0), (.12 + .05 * i, frozen(4, .3, 90 + i, 6), -12)]), i=.003, o=.12)
    start('off'); put('frost/off', mix([(0, hit('steel_on_steel_05', -5, 0, .4), -4), (0, shape(unit(lp(hp(load('pneumatic/compressor_cycle_01', .8, 2.1), 170), 5000)), (0, 1), (.35, .8), (.7, .25), (1.1, 0)), -6), (.55, shape(unit(lp(load('steam/burst_01', 0, 1.1), 7000)), (0, 1), (1.08, 0)), -7), (1.3, frozen(5, .4, 95, 4), -13)]), .001, .12)

def anubis():    # stone on stone, bronze leaves, sand. Slow; every sound ends before the next begins.
    stone = lambda i, st=0, l=.5: shape(unit(hp(lp(strike(speed(load(f'impact/on_concrete_0{1 + i % 3}', 0, .8), st)), 6500), 90))[:int(l * SR)], (0, 1), (l * .4, .5), (l, 0)); bronze = lambda i, st=0, l=.5: shape(unit(strike(speed(load(f'bell/temple_otagi_0{1 + i % 4}', 0, 1.6), st)))[:int(l * SR)], (0, 1), (l * .3, .4), (l, 0))
    slab = lambda i, l, st=-3: unit(lp(duo(speed(load('scrape/rock_01', .08, 1.2), st), l + .1, f'slab{i}'), 4200))[:int(l * SR)]
    grit = Shared(lambda: unit(hp(load('foot/gravel_step_01', 0, .5), 1800)))
    def sand(long, seed, thick=260):      # grains on stone: very many tiny contacts, denser and thinner like a stream from a hand
        q = np.random.default_rng(seed + 90); n = int(4 * thick * long); x = np.zeros((int((long + .1) * SR), 1)); g = grit(); g = g.mean(1)[:, None]
        for a in np.sort(q.uniform(0, long, n)):
            s = int(q.integers(0, len(g) - 900)); m = int(q.integers(40, 260)); w = g[s:s + m] * np.exp(-np.arange(m) / (m / 5))[:, None]; a = int(a * SR); x[a:a + m] += w * float(q.uniform(.1, 1)) ** 2
        return unit(lp(x, 9000))
    takes('anubis/catch', 2, lambda i: mix([(0, stone(i, -1, .4), 0), (.006, bronze(i, 1, .45), -8), (.03, shape(sand(.2, 40 + i, 200), (0, 1), (.2, 0)), -15)]), i=.0006, o=.12)
    start('sink'); put('anubis/sink', mix([(0, shape(unit(lp(speed(load('scrape/rock_01', .05, 1.25), -5), 5000)), (0, 0), (.15, .8), (1.3, 1), (1.55, 0)), 0), (1.05, shape(unit(lp(speed(load('scrape/rock_01', .3, 1.25), -3), 5000)), (0, 0), (.25, .8), (.9, .7), (1.1, 0)), -2), (.1, shape(sand(2.2, 12, 260), (0, 0), (.4, 1), (2.2, 0)), -10), (2.2, stone(0, -4, .4), -2)]), .02, .1)
    start('ring'); put('anubis/ring', mix([(0, shape(unit(lp(speed(strike(load('bell/temple_daedeoksa_01', 0, 5)), -3), 3200)), (0, 1), (.4, .6), (2.0, .15), (3.4, 0)), 0), (.02, shape(unit(lp(strike(load('bell/temple_daedeoksa_02', 0, 4)), 4000)), (0, .8), (2.4, 0)), -6), (0, stone(1, -3, .3), -14)]), .002, .5)
    start('leafring'); put('anubis/leafring', mix([(0, hit('clank_06', -6, 0, .9), 0), (.03, hit('brake_disc_01', -4, 0, .7), -4), (.055, hit('clank_02', -8, 0, .8), -8), (.01, stone(2, 0, .2), -7)]), .0006, .3)
    start('thinring'); put('anubis/thinring', shape(unit(hp(strike(load('bell/hand_nepal_01', 0, 1.6)), 700)), (0, 1), (.2, .5), (.26, .05), (.5, 0)), .0005, .1)      # and the hand stops it
    takes('anubis/leaf', 6, lambda i: mix([(0, hit(('angle_iron_01', 'brake_disc_02', 'angle_iron_02', 'brake_disc_01', 'steel_bundle_01', 'brake_drum_05')[i], (-4, -6, -7, -3, -5, -6)[i], 0, .3), 0), (.012 + .006 * (i % 3), hit('angle_iron_0%d' % (1 + i % 2), -9 + i, 0, .2), -7), (0, stone(i, 2, .12), -6)]), i=.0004, o=.08)
    takes('anubis/plates', 2, lambda i: mix([(0, bronze(i + 1, -4, .3), 0), (.03, bronze(i + 2, -2, .25), -5), (.01, stone(i, -2, .2), -3)]), i=.0005, o=.08)
    start('block'); put('anubis/block', mix([(0, unit(hp(strike(load('impact/concrete_slam_02', 0, .9)), 110)), -2), (.002, stone(1, -3, .6), 0), (.03, unit(lp(load('scrape/rock_01', .5, .9), 5000)), -10), (.05, sand(.7, 1, 120), -14)]), .0006, .25)
    start('deep'); put('anubis/deep', mix([(0, unit(hp(strike(load('impact/concrete_slam_01', 0, 1.2)), 110)), -2), (0, stone(0, -6, .7), 0), (.04, stone(2, -3, .4), -7), (.15, shape(sand(1.4, 2, 200), (0, 0), (.15, 1), (1.4, 0)), -9)]), .001, .3)
    start('pour'); put('anubis/pour', shape(sand(2.0, 3, 420), (0, 0), (.15, 1), (1.4, .8), (1.75, .3), (2.0, 0)), .02, .06)
    takes('anubis/trickle', 2, lambda i: shape(sand(1.1, 5 + i, 200), (0, 0), (.1, 1), (.7, .5), (1.1, 0)), i=.01, o=.06)
    start('grain'); put('anubis/grain', mix([(0, hit('jar_bang_02', 7, 0, .3), 0), (.13, hit('jar_bang_03', 8, 0, .25), -8), (.21, hit('jar_bang_02', 9, 0, .2), -14)]), .0003, .15)
    start('draw'); put('anubis/draw', mix([(0, shape(sand(1.45, 9, 420), (0, 0), (.9, .5), (1.36, 1), (1.45, 0)), 0), (.35, shape(unit(lp(load('scrape/rock_01', .1, 1.2), 4500)), (0, 0), (.9, 1), (1.08, 0)), -8)]), .03, .05)      # sand that runs backwards into him, no engine
    start('shut'); put('anubis/shut', mix([(0, stone(0, 0, .3), 0), (.002, bronze(3, -2, .2), -7), (0, low(1, 2), -7)]), .0005, .1)
    start('ball'); put('anubis/ball', mix([(0, stone(2, -4, .5), 0), (0, hit('brake_drum_01', -7, 0, .4), -6), (0, low(4, 0), -10), (.19, stone(1, -2, .3), -9), (.29, stone(0, -1, .2), -15)]), .0005, .15)
    takes('anubis/ear', 3, lambda i: mix([(0, stone(i, 4, .15), 0), (.001, hit('angle_iron_0%d' % (1 + i % 2), (-6, -4, -8)[i], 0, .25), -4), (.06 + .03 * i, unit(load(f'ratchet/wrench_click_0{4 + i}', 0, .2)), -9)]), i=.0004, o=.1)
    start('lock'); put('anubis/lock', mix([(0, shape(slab(7, .35, -4), (0, 1), (.2, .8), (.24, 0)), -8), (.23, stone(1, -5, .5), 0), (.23, low(0, -2), -4)]), .004, .15)
    start('tremble'); put('anubis/tremble', shape(unit(hp(lp(speed(load('bell/temple_coins_01', 0, 1.6), -5), 5000), 400)), (0, .5), (.1, 1), (.4, .6), (.8, 0)), .004, .12)

def onyx():      # a forge that walks: fire with a door before it, bellows, claws, chain. Never a voice, never a beast.
    fire = Shared(lambda: hp(load('fire/furnace_roar_01', .3, 5.8), 60)); flame = lambda a, l, k=5000, st=0: unit(lp(speed(fire()[int(a * SR):int((a + l * 1.6) * SR)], st), k))[:int(l * SR)]; iron = lambda i, st=0, l=.5: unit(strike(speed(load(('impact/metal_bang_01', 'impact/hung_metal_01', 'impact/hung_metal_07', 'impact/metal_bang_04')[i % 4], 0, .9), st)))[:int(l * SR)]
    bag = lambda a, l, k: unit(lp(hp(load('pneumatic/suction_vent_02' if a else 'pneumatic/exhaust_vent_01', 0, None), 120), k))[:int(l * SR)]; link = lambda i, st=-4, l=.4: unit(strike(speed(load(('chain/drop_01', 'chain/drop_02', 'chain/rattle_01', 'chain/rattle_02')[i % 4], 0, .6), st)))[:int(l * SR)]
    leather = Shared(lambda: hp(load('percussion/bassdrum_rub2_01', .3, 3.4), 200))
    start('in'); put('onyx/in', mix([(0, link(2, -3, .3), -7), (.01, shape(unit(hp(lp(load('pneumatic/suction_vent_01', .35, 1.1), 6000), 200)), (0, .2), (.4, 1), (.6, .6), (.72, 0)), 0), (.05, shape(unit(lp(load('scrape/metal_strokes_02', 2.6, 3.2), 5000)), (0, 0), (.3, 1), (.58, 0)), -9)]), .003, .06)
    start('out'); put('onyx/out', mix([(0, iron(1, -2, .25), -9), (0, shape(unit(hp(load('steam/torch_flow_01', 0, 1.0), 180)), (0, 1), (.4, .7), (.95, 0)), 0), (.1, shape(unit(hp(load('fire/coal_01', 0, .75), 400)), (0, .5), (.3, 1), (.75, 0)), -8)]), .002, .12)
    start('open'); put('onyx/open', mix([(0, hit('brake_drum_04', -5, 0, .7), 0), (.012, hit('hung_metal_03', -3, 0, .7), -4), (.05, shape(unit(hp(load('fire/forge_ignition_03', .01, 1.0), 150)), (0, 1), (.4, .5), (.95, 0)), -5), (.1, unit(hp(load('fire/coal_01', 0, .75), 400)), -13)]), .0006, .1)
    start('cutroar'); put('onyx/cutroar', mix([(0, hit('metal_bang_03', -2, 0, .5), 0), (0, shape(unit(hp(load('fire/forge_ignition_02', .01, .4), 130)), (0, 1), (.27, .9), (.31, 0)), -3), (.305, hit('brake_drum_01', -6, 0, .7), -2), (.31, hit('hung_metal_05', -4, 0, .5), -7)]), .0005, .1)      # and the door falls shut on it
    takes('onyx/claw', 3, lambda i: mix([(0, shape(unit(lp(speed(load(*(('scrape/on_stone_06', .1, 1.1), ('scrape/knife_01', .1, .8), ('scrape/on_stone_03', 0, .4))[i]), (-6, -7, -8)[i]), 7000)), (0, .5), (.05, 1), (.4, .8), (.6, 0)), 0), (.012, hit('steel_on_steel_0%d' % (2 + i), -3, 0, .25), -6), (.06, shape(unit(lp(speed(load('scrape/metal_strokes_01', (.4, 2.1, 4.7)[i], (1.0, 2.7, 5.3)[i]), -2), 5500)), (0, 0), (.08, 1), (.5, 0)), -4), (.15, shape(unit(load(f'foot/gravel_step_0{1 + i}', 0, .4)), (0, .6), (.38, 0)), -13)]), i=.001, o=.07)
    start('drive'); put('onyx/drive', mix([(0, hit('hung_metal_04', -5, 0, .9), 0), (0, unit(hp(strike(load('impact/concrete_slam_01', 0, .8)), 90)), -3), (.02, hit('workshop_hammer_03', -4, 0, .5), -5), (.07, shape(unit(load('foot/gravel_step_02', 0, .6)), (0, 1), (.5, 0)), -9)]), .0005, .15)
    takes('onyx/tap', 4, lambda i: mix([(0, hit(f'steel_on_steel_0{(2, 3, 5, 3)[i]}', -5 + 2 * i, 0, .5), 0), (.002, hp(iron(i, (2, -1, 4, 1)[i], .45), 120), -5)]), i=.0004, o=.2)
    takes('onyx/seam', 4, lambda i: mix([(0, hit(f'workshop_hammer_0{(1, 4, 2, 6)[i]}', (-3, -5, -2, -4)[i], 0, .5), 0), (.001, unit(strike(speed(load(f'anvil/hot_steel_0{1 + i % 3}', 0, .8), (-6, -4, -7, -3)[i]))), -4), (.03, shape(unit(load(f'steam/silo_release_0{1 + i}', 0, .3)), (0, 1), (.15, .4), (.28, 0)), -16)]), i=.0005, o=.2)
    takes('onyx/bent', 2, lambda i: mix([(0, shape(unit(lp(bend(load(*(('stress/metal_enclosure_01', .3, 1.6), ('stress/metal_enclosure_01', 2.6, 4.0))[i]), (0, -2), (.7, -4)), 4200)), (0, 0), (.1, 1), (.4, .7), (.68, 0)), 0), (.55, hit('sheet_hit_04', -3 - i, 0, .4), -5)]), i=.005, o=.15)
    start('plate'); put('onyx/plate', mix([(0, iron(2, -3, .5), 0), (.004, hit('sheet_hit_04', -5, 0, .4), -6), (.03, link(2, -5), -12)]), .0005, .15)
    start('taut'); put('onyx/taut', mix([(0, link(0, -5, .4), 0), (.05, link(1, -7, .4), -3), (.09, iron(2, -6, .7), -1), (.1, link(3, -4, .4), -9)]), .0005, .2)      # the chain that is not there
    takes('onyx/chain', 2, lambda i: mix([(0, link(2 + i, -5, .4), 0), (.05, iron(i, -7, .3), -8)]), i=.002, o=.1)
    takes('onyx/embers', 2, lambda i: mix([(0, shape(unit(hp(speed(load('fire/coal_01', 0, .75), -1 - 2 * i), 400)), (0, .8), (.7, .4)), 0), (.4, shape(unit(hp(speed(load('fire/coal_01', .1, .7), 2), 500)), (0, .8), (.4, 0)), -6)]), i=.004, o=.15)
    start('quench'); put('onyx/quench', mix([(0, unit(strike(speed(load('anvil/hot_steel_03', 0, .8), -5))), -4), (.03, shape(unit(hp(load('steam/quench_04', .45, 2.6), 200)), (0, .6), (.12, 1), (.8, .7), (2.1, 0)), 0), (.05, shape(unit(lp(load('steam/burst_02', .1, 1.0), 6500)), (0, 1), (.35, .3), (.85, 0)), -6), (.5, unit(hp(load('fire/coal_01', 0, .75), 500)), -12)]), .001, .2)
    takes('onyx/steam', 3, lambda i: shape(unit(lp(load(*(('steam/burst_01', 0, 1.1), ('steam/silo_release_03', 0, .3), ('steam/burst_07', 0, .3))[i]), (6000, 8000, 5000)[i])), (0, 1), ((.5, .15, .15)[i], .5), ((1.05, .29, .29)[i], 0)), i=.002, o=.05)
    start('low'); put('onyx/low', mix([(0, hit('brake_drum_03', -8, 0, .7), 0), (.02, hit('hung_metal_06', -5, 0, .6), -7), (.12, shape(unit(hp(load('fire/coal_01', 0, .75), 300)), (0, 1), (.74, 0)), -10)]), .0006, .15)      # the door before the fire
    takes('onyx/tread', 6, lambda i: mix([(0, hit(('steel_on_steel_01', 'brake_drum_02', 'angle_iron_01', 'steel_on_steel_08', 'brake_disc_02', 'steel_on_steel_06')[i], (-7, -9, -8, -4, -10, -9)[i], .09 if i == 3 else 0, .45), 0), (.02 + .013 * (i * 5 % 4), shape(unit(lp(speed(load(f'scrape/on_stone_0{(1, 4, 2, 5, 3, 1)[i]}', 0, .3), (-5, -3, -8, -6, -4, -9)[i]), 6500)), (0, 1), (.25, 0)), (-6, -12, -4, -9, -7, -14)[i]), (.05 + .02 * (i % 3), link(i, (-5, -2, -7, -4, -6, -3)[i], .3), (-9, -5, -14, -7, -12, -6)[i])]), i=.0005, o=.1)      # claws, chain, plate: what each step carries with it

todo = sys.argv[1:] or ['volt', 'brass', 'halo', 'viper', 'titan', 'echo', 'ronin', 'frost', 'anubis', 'onyx']
for r in todo: globals()[r]()
json.dump(dict(sorted(made.items())), open(LIST, 'w'), indent=1); print(len(made), 'clips')
