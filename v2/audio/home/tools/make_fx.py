#!/usr/bin/env python3
"""make_fx.py: everything else that is heard on the home page (../runtime/home.js): the pane between him and the visitor, his lens and its lid, the letters, his tools, the power switch. Free recordings only -> ../dist/fx.json and fx.bin"""
from cut import *
made = {}; P = lambda *a, **k: part(made, *a, **k)
def cut_(p, a, b, st=0, rt=None): x = unit(speed(load(p, a, b), st)); return damped(x, rt) if rt else x
def back(x): return x[::-1]
def swell(x, up): e = np.minimum(1, np.arange(len(x)) / (up * SR))[:, None] ** 1.5; return x * e
def run(x, rate):                    # a machine whose speed follows rate(0..1): tape speed over its length, for running up and down
    n = len(x); p = [0.0]; T = np.linspace(0, 1, n * 4); s = rate(T); q = np.cumsum(s); q = q[q < n - 2]; k = q.astype(int); f = (q - k)[:, None]; return x[k] * (1 - f) + x[k + 1] * f
CR = [('ice/crack_01', .75), ('ice/crack_03', 2.45), ('ice/crack_05', .05), ('ice/crack_06', 1.35), ('ice/crack_09', .75)]
# --- the pane. It hangs in front of the visitor: a deep blow into the frame, steel on thick glass, the glass gives
def raw(p, st=0, b=2.5): return unit(strike(speed(load(p, 0, b), st)))
def tinkle(key, per, sec, hi=0): return unit(scatter([damped(hit('clink_01', q + hi, where='glass/'), .35) for q in (2, 5, 7, 10)] + [raw(f'glass/bottles_rattle_0{q}', 3 + hi, .4) for q in (1, 2, 4)], sec, per, key, gain=(-12, 0), pitch=(-3, 5), wrap=False) * np.exp(-np.arange(int(sec * SR)) / SR * 3)[:, None])
low = lambda i=0, st=-5: damped(lp(hit(f'thump_low_0{1 + i % 5}', st), 190, 3), .5)
# A blind naming again: dumpster_01 is a breaking window as long as nobody damps it, break_01 a bottle, clink_01 and the rattling bottles glass that falls. bottle_smash_01, stomp_01 and ice are heard as wood and stone
P('bang', [lambda i=i: L((0, low(i), 0), (0, damped(hit(('metal_bang_01', 'pile_driver_02', 'metal_bang_03', 'pile_driver_04', 'workshop_hammer_01')[i], -5), .4), -8), (0, raw('impact/dumpster_01', (0, 1, -1, .5, -.5)[i]), -3), (0, raw('glass/break_01', -i), -3), (.02, tinkle(f'bang{i}', 24, 1.0), -7)) for i in range(5)], 1.5, low=28)
P('fist', [lambda i=i: L((0, low(i), 0), (0, damped(hit('clink_01', -7 - i, where='glass/'), .5), -4)) for i in range(3)], .7, low=28)
P('creep', [lambda i=i: L((0, swell(lp(cut_(CR[i][0], max(0, CR[i][1] - .1), CR[i][1] + .9, 1 + i), 8500), .05), 0), (.25, lp(cut_('ice/crack_05', .05, .5, 4 + i, .3), 8500), -4), (.6, cut_(CR[(i + 2) % 5][0], CR[(i + 2) % 5][1], CR[(i + 2) % 5][1] + .3, 5, .25), -6), (.15, tinkle(f'creep{i}', 9, .9, -3), -6)) for i in range(4)], 1.2, top=-6, low=300)
P('burst', [lambda i=i: L((0, raw('impact/dumpster_01', -i), 0), (.05, raw('impact/dumpster_01', 3), -3), (.11, raw('impact/dumpster_01', -4), -4), (0, raw('glass/break_01', -2), -2), (0, low(i, -7), 1), (.04, tinkle(f'burst{i}', 45, 2.2), -4)) for i in range(2)], 2.4, low=28)
P('shards', [lambda i=i: tinkle(f'shards{i}', 20 - 5 * i, 1.5, (0, 2, -2)[i]) for i in range(3)], 1.5, top=-6, low=300)
P('rumble', [lambda: lp(load('thunder/roll_01', .3, 3.4), 220) * np.exp(-np.arange(int(3.1 * SR)) / SR * 1.3)[:, None]], 2.8, top=-3, low=28)
P('rap', [lambda i=i: L((0, raw(f'glass/bottles_rattle_0{(4, 1, 2, 5)[i]}', -6, .5), 0), (0, low(i, 2), -7)) for i in range(4)], .45, low=60)
P('wipe', [lambda i=i: swell(bp(cut_('stress/rusty_squeak_01', a, a + .45, 7 + i), 700, 6000), .08) for i, a in enumerate((.9, 1.2, 1.5))], .35, top=-9, low=500, soft=True)
# --- the eye: a camera lens, recorded with its own motor; the lid is a plate of steel on a pin
loop(made, 'lens', lambda: np.concatenate([cut_('servo/lens_focus_06', .08, .62), cut_('servo/lens_focus_08', .30, .80)]), .8, xf=.15)
P('lensstop', [lambda p=p: cut_('servo/' + p, 0, .16, -1, .1) for p in ('lens_focus_01', 'lens_focus_03', 'lens_focus_10', 'lens_focus_12')], .14, top=-9, low=200)
P('lidclose', [lambda i=i, p=p, s=s: L((0, damped(hit(p, s, where='mechanism/'), .09), 0), (.002, damped(hit(f'clank_0{3 + i}', -3 + i), .12), -2), (.028, damped(hit('lock_09', -2, where='mechanism/'), .05), -6)) for i, (p, s) in enumerate((('shutter_04', -3), ('lock_06', -2), ('shutter_06', -4), ('lock_05', -3), ('shutter_02', -3)))], .16, low=150)
P('lidopen', [lambda i=i, p=p, s=s: lp(damped(hit(p, s, where='mechanism/'), .06), 5000) for i, (p, s) in enumerate((('shutter_03', 1), ('lock_09', 0), ('lock_12', 2), ('shutter_04', 2), ('lock_05', 3)))], .12, top=-6, low=250)
P('notch', [lambda i=i: damped(hit(f'wrench_click_{i:02d}', -3, where='ratchet/'), .05) for i in (1, 3, 5, 7, 9)], .08, top=-6, low=300)
# --- letters, plates, small parts
P('knock', [lambda i=i, p=p: L((0, damped(hit(p, -3), .3), 0), (0, damped(lp(hit(f'thump_low_0{4 + i}', 5), 700), .15), -5)) for i, p in enumerate(('sheet_change_01', 'plastic_drum_02', 'car_hood_01', 'plastic_drum_04'))], .4)
P('clank', [lambda i=i: damped(hit(f'steel_on_steel_0{1 + i}', -4), .3) for i in range(5)], .4)
P('ting', [lambda i=i, p=p: damped(hit(p, 0, where='debris/'), .4) for i, p in enumerate(('ringing_clicks_01', 'ringing_clicks_03', 'ringing_clicks_05', 'ringing_clicks_07'))], .45, top=-6, low=300)
P('clink', [lambda i=i: damped(hit(f'coin_0{1 + i}', -5, where='debris/'), .25) for i in range(5)], .3, top=-6, low=300)
P('tick', [lambda i=i: damped(hit(f'lock_{n:02d}', 0, where='mechanism/'), .06) for i, n in enumerate((9, 5, 6, 12))], .1, top=-6, low=200)
P('creak', [lambda i=i, p=p, a=a, s=s: swell(cut_(p, a, a + .75, s), .06) for i, (p, a, s) in enumerate((('stress/ship_hinge_01', .1, -2), ('stress/rusty_squeak_01', 1.0, -7), ('stress/spring_door_01', .4, -3), ('stress/rusty_gate_01', .6, -2)))], .7, top=-6, low=120, soft=True)
P('shaken', [lambda i=i: L((0, cut_(f'debris/scrap_rattle_0{1 + i}', .1, .9, -3, .6), 0), (.02, cut_('debris/toolbox_01', .2 * i, .2 * i + .7, -4, .5), -5)) for i in range(3)], .7, low=80)
P('crash', [lambda i=i, p=p: L((0, damped(hit(p, -3), 1.1), 0), (.01, damped(lp(hit(f'thump_low_1{i}', -4), 300), .5), 0), (.12, cut_('debris/scrap_rattle_02', .1, .9, -2, .6), -9), (.3, damped(hit('on_concrete_03', -4), .3), -8)) for i, p in enumerate(('dumpster_01', 'smash_01', 'metal_boom_01'))], 1.5, low=30)
P('thud', [lambda i=i: L((0, damped(lp(hit(f'thump_low_0{6 + i}', -3), 500), .4), 0), (0, damped(hit(f'on_concrete_0{1 + i}', -6), .4), -4), (0, damped(hit(f'oil_tank_parts_0{3 + i}', -6), .3), -8)) for i in range(4)], .6, low=30)
P('helmet', [lambda i=i: L((0, damped(lp(hit(('car_door_03', 'hollow_thud_02', 'tank_machine_05')[i], -1), 1800), .12), 0), (.006, damped(lp(hit(f'steel_on_steel_0{3 + i}', -6), 3000), .08), -8)) for i in range(3)], .2, top=-6, low=90)      # steel fingers on the helmet: closed, heavy, short
# He laughs with his shoulders: three times up and down, .17 s apart (alive/duel.js). Every time the plates lift off and drop, and a contactor in the chest chatters along
P('laugh', [lambda i=i: L(*[q for k in range(3) for q in ((.17 * k, damped(lp(hit(f'clank_0{1 + (k + i) % 5}', -7 + k % 2), 3500), .07), -9), (.17 * k + .08, damped(lp(hit(f'steel_on_steel_0{1 + (2 * k + i) % 5}', -7 - k), 2600), .13), -2 * k), (.17 * k + .08, damped(lp(hit(f'hollow_thud_0{1 + (k + i) % 4}', -2 - k), 900), .12), -3 - 2 * k), (.17 * k + .02, cut_('servo/window_lift_01', .5 + .3 * k, .6 + .3 * k, -4 - k, .1), -12))]) for i in range(3)], .62, top=-3, low=90)
P('clap', [lambda i=i: L((0, damped(hit(f'steel_on_steel_0{4 + i}', 2), .1), 0), (0, damped(hit(f'pipe_fist_0{1 + i}', 3), .12), -3), (.012, damped(hit(f'clank_0{2 + i}', 0), .08), -6)) for i in range(4)], .25, low=120)
P('swish', [lambda i=i: speed(load(f'sweep/stick_0{1 + i % 3}'), (-6, -8, -4, -10)[i]) for i in range(4)], .5, top=-6, low=60, soft=True)
P('bigswish', [lambda i=i: L((0, speed(load(f'sweep/stick_0{1 + i}'), -14), 0), (.05, speed(load('sweep/blade_01'), -9), -5)) for i in range(2)], .9, top=-4, low=40, soft=True)
P('rip', [lambda i=i: L((0, cut_('stress/rusty_gate_01', .7, 1.4, -6 + 2 * i), -2), (.25, damped(hit(('sheet_change_02', 'car_hood_01')[i], -4), .8), 0), (.3, cut_('tear/can_twist_01', 0, .6, -6), -4), (.34, cut_('debris/scrap_rattle_03', .1, .8, -2, .5), -6)) for i in range(2)], 1.2, low=50)
P('scrape', [lambda i=i, p=p: swell(cut_(p, 0, .9, -5), .05) for i, p in enumerate(('scrape/disk_on_concrete_01', 'scrape/disk_on_concrete_02', 'scrape/rock_01'))], .8, top=-6, low=80, soft=True)
P('rub', [lambda i=i: swell(lp(cut_('scrape/on_stone_06', .25 * i, .25 * i + .4, 2), 5000), .06) for i in range(3)], .3, top=-9, low=250, soft=True)
P('tap', [lambda i=i: damped(hit(f'clank_0{2 + i}', -5), .08) for i in range(4)], .12, top=-6, low=120)
P('twang', [lambda i=i: L((0, wobble(unit(strike(speed(load(f'spring/scissor_spring_0{1 + i}'), -24 + 3 * i))), 6 + i, 2.2, 2.2), 0), (0, damped(hit('hung_metal_02', -5 + i), .7), -9)) for i in range(3)], 1.0, low=70)
# --- his tools and machines
P('screw', [lambda i=i: L((0, cut_('mechanism/lead_screw_vise_01', .05, .6, 3 + i), 0), (.1, damped(hit(f'wrench_click_{2 + i:02d}', 0, where='ratchet/'), .05), -5)) for i in range(3)], .5, top=-6, low=120)
# the screw that falls out of him: the thread lets go and rings, it hums through the air, hops on the floor, rolls out, and is turned in again
P('ping', [lambda i=i: L((0, damped(hit(f'wrench_click_0{3 + i}', 2, where='ratchet/'), .05), -4), (.016, damped(hit('brake_drum_hung_03', 9 + 2 * i), .8), 0), (.016, damped(hit(f'coin_0{(3, 6, 1)[i]}', -2, where='debris/'), .4), -4)) for i in range(3)], .7, top=-3, low=250)
P('whirl', [lambda i=i: (lambda x: x * (.35 + .65 * np.abs(np.sin(np.pi * (9 + 2 * i) * np.arange(len(x)) / SR)))[:, None])(swell(speed(load(f'sweep/stick_0{1 + i}'), 1 + i), .08)) for i in range(3)], .5, top=-8, low=250, soft=True)
P('hopmetal', [lambda i=i: L((0, damped(hit(f'coin_0{(3, 6, 1, 4, 7)[i]}', -3, where='debris/'), .35), 0), (0, damped(hit('brake_drum_hung_03', 9 + i), .35), -4), (0, damped(hit('clank_08', 2 + i), .15), -6)) for i in range(5)], .4, top=-3, low=200)
P('rollout', [lambda i=i: (lambda n: L(*[(t, damped(hit(f'coin_0{1 + (i + k) % 7}', -8 + .3 * (k % 3), where='debris/'), .06), -3 - 1.1 * k) for k, t in enumerate(np.cumsum([0] + [.05 + .008 * j for j in range(n)]))], (0, damped(bp(cut_('scrape/disk_on_concrete_02', .1, .8, 6), 500, 5000), .9), -9)))(10) for i in range(3)], 1.0, top=-6, low=250)
P('screwin', [lambda i=i: L(*[(.02 + .22 * k, swell(cut_('mechanism/lead_screw_vise_01', .05, .24, 3 + k + i, .3), .02), -2) for k in range(3)], *[(.05 + .22 * k + .035 * j, damped(hit(f'wrench_click_{1 + (i * 3 + k * 2 + j) % 13:02d}', 1 + k, where='ratchet/'), .04), -5) for k in range(3) for j in range(3)]) for i in range(3)], .75, top=-4, low=150)
P('seat', [lambda i=i: L((0, damped(hit(f'lock_0{(4, 1)[i]}', -2, where='mechanism/'), .14), 0), (.01, damped(hit(f'steel_on_steel_0{2 + i}', 1), .3), -4)) for i in range(2)], .35, top=-3, low=120)
# --- what was seen and not heard
P('wall', [lambda i=i: L(*[(.012 + .06 * k + .014 * ((k * 7 + i) % 3), L((0, damped(hit(('tank_machine_03', 'tank_machine_02', 'tank_machine_04')[(k + i) % 3], (k * 5 + i * 3) % 7 - 2), .5), 0), (0, damped(hit(('clank_08', 'clank_06')[k % 2], (k * 3 + i) % 6 - 9), .35), -2)), -1 - 1.5 * k) for k in range(6)]) for i in range(4)], .8, low=90)
loop(made, 'whirr', lambda: lp(L(*[(.1818 * k, damped(unit(speed(load(f'sweep/stick_0{1 + k % 3}'), -9 - (k % 2))), .5), -1.2 * (k % 2)) for k in range(12)]), 2600), 1.818, top=-6, xf=.1)
loop(made, 'drag', lambda: lp(cut_('scrape/disk_on_concrete_03', .2, 3.2, -5), 3500), 1.8, top=-9)
P('warn', [lambda i=i: L((0, swell(run(cut_('jet/tank_turbine_whine_01', 1, 6, -2 + i), lambda t: .35 + 3.2 * t), .7), -4), (0, swell(run(cut_('hum/transformer_house_01', 0, 5, 3 + i), lambda t: .5 + 2.6 * t), .6), 0), (0, swell(cut_('electric/flash_charge_01', 1.4, 2.8, -5), .8), -12)) for i in range(3)], 1.6, top=-5, low=90, soft=True)
P('flare', [lambda i=i: L((0, damped(hit(f'ringing_clicks_0{(1, 3, 7)[i]}', 3, where='debris/'), .5), 0), (0, damped(hit('brake_drum_hung_03', 6 + i), .5), -2), (0, cut_(f'electric/spark_ignition_0{1 + i}', 0, .3, 0, .2), -4)) for i in range(3)], .6, top=-3, low=250)
P('rebirth', [lambda i=i: L((0, back(tinkle(f'rebirth{i}', 30, 1.0)), 0), (0, swell(back(raw('impact/dumpster_01', 2))[-int(.95 * SR):], .8), -8), (.98, damped(hit('hung_metal_01', -4), .4), -2), (1.0, cut_('electric/lamps_power_up_01', 1.1, 1.9, 0, .7), -5)) for i in range(2)], 1.8, top=-4, low=80, soft=True)
P('fingers', [lambda i=i: L(*[(.045 * k + .008 * ((k + i) % 2), damped(hit(f'steel_on_steel_0{1 + (k + i) % 5}', 1 + k % 3), .07), -1.5 * k) for k in range(4)]) for i in range(3)], .35, top=-5, low=200)
P('owl', [lambda i=i: L(*[(t, damped(hit(f'wrench_click_{1 + (k + 3 * i) % 13:02d}', -3 + 5 * t, where='ratchet/'), .05), -1) for k, t in enumerate(np.cumsum([.085 - .0021 * k for k in range(24)]))], (0, swell(run(cut_('servo/window_lift_01', .3, 3.3, -2), lambda t: .6 + 1.6 * t), .3), -8)) for i in range(2)], 1.28, top=-4, low=120)
P('slipgear', [lambda i=i: L(*[(.05 * k, damped(hit(f'wrench_click_{2 + (k + 4 * i) % 12:02d}', -6 + k, where='ratchet/'), .06), -k) for k in range(5)], (.02, cut_('stress/rusty_squeak_01', .9 + .2 * i, 1.2 + .2 * i, 2, .25), -7)) for i in range(3)], .4, top=-5, low=120)
P('wrench', [lambda i=i: L(*[(.09 * k, damped(hit(f'wrench_click_{1 + (i * 4 + k) % 13:02d}', -4, where='ratchet/'), .06), -1.5 * (k % 2)) for k in range(5)], (.46, damped(hit(f'steel_on_steel_0{2 + i}', -2), .15), -5)) for i in range(3)], .65, low=120)
loop(made, 'crank', lambda: cut_('gear/generator_crank_01', .8, 3.4), 2.0)
loop(made, 'charge', lambda: L((0, cut_('hum/transformer_house_01', 0, 2.5, 3), 0), (0, cut_('jet/tank_turbine_whine_01', 3, 5.5, -5), -8)), 1.8)
loop(made, 'roll', lambda: L((0, lp(cut_('engine/bulldozer_tracks_01', .5, 3.5, -5), 1500), 0), (0, cut_('scrape/disk_on_concrete_03', .2, 3.2, -7), -8)), 2.0)
loop(made, 'fly', lambda: (lambda x: x * (1 + .5 * np.sin(2 * np.pi * 11 * np.arange(len(x)) / SR))[:, None])(bp(cut_('motor/contact_mic_razor_01', 1.0, 3.6, 7), 220, 2200)), 1.6)
loop(made, 'hiss', lambda: hp(cut_('steam/hiss_03', .5, 3.5), 300), 2.0)
P('puff', [lambda i=i, p=p: cut_(p, 0, .6, -1, .45) for i, p in enumerate(('steam/burst_05', 'steam/burst_04', 'steam/burst_08', 'steam/burst_07'))], .5, top=-6, low=120)
P('suck', [lambda: swell(load('pneumatic/suction_vent_01', .1, 1.6), .5), lambda: swell(load('pneumatic/suction_vent_03', 0, .8), .2)], 1.3, top=-9, low=120, soft=True)
P('spark', [lambda i=i: damped(cut_(f'electric/spark_ignition_0{1 + i}', 0, .3, -2), .2) for i in range(4)], .28, top=-6, low=150)
P('plug', [lambda i=i, p=p: L((0, damped(hit(p, -4, where='mechanism/'), .15), 0), (.02, damped(hit('box_hit_01', 0), .12), -5), (.05, cut_('electric/spark_ignition_03', 0, .3, -3, .15), -10)) for i, p in enumerate(('lock_01', 'lock_04', 'toolcase_01'))], .4, low=80)
P('photo', [lambda i=i, p=p: hit(p, -1, where='mechanism/') for i, p in enumerate(('shutter_02', 'shutter_03', 'shutter_06'))], .3, top=-6, low=150)
P('flash', [lambda: swell(hp(load('electric/flash_charge_01', 1.5, 2.9), 1500), .3)], 1.2, top=-14, low=800, soft=True)
P('paint', [lambda i=i: L((0, damped(lp(hit(f'pile_driver_0{1 + i}', -3), 1500), .6), 0), (.02, cut_('electric/lamps_power_up_01', 1.1 + .1 * i, 1.9, -2, .6), -5), (.05, damped(hit('hung_metal_03', -8 + i), 1.0), -9)) for i in range(2)], 1.2, low=30)
# --- the power switch
P('down', [lambda: L((0, damped(hit('column_shift_02', -3, where='gear/'), .15), -3), (.02, run(cut_('jet/tank_turbine_whine_01', 1, 6, -7), lambda t: np.maximum(.05, (1 - t * 2.6)) ** 1.4), -5), (.02, run(lp(cut_('hum/transformer_house_01', 0, 5, 2), 2500), lambda t: np.maximum(.05, (1 - t * 2.2)) ** 1.3), -2), (.1, cut_('electric/spark_ignition_02', 0, .3, -2, .2), -9), (.33, cut_('electric/spark_ignition_05', 0, .3, -2, .2), -11))[:int(1.9 * SR)] * np.minimum(1, (1.9 - np.arange(int(1.9 * SR)) / SR) / 1.2)[:, None]], 1.9, top=-4)
P('dead', [lambda i=i: L((0, damped(lp(hit(f'barrel_drum_0{1 + i}', -9), 700), .35), 0), (0, damped(lp(hit('hollow_thud_02', -4), 500), .2), -2)) for i in range(2)], .45)
P('drop', [lambda i=i: L((0, damped(lp(hit(f'thump_low_1{2 + i}', -5), 350), .5), 0), (0, damped(hit(('crane_bang_01', 'dumpster_01', 'car_door_04')[i], -5), .7), -2), (.03, damped(hit(f'on_concrete_0{4 + i}', -5), .4), -5), (.1, cut_('debris/scrap_rattle_01', .1, .8, -3, .5), -10)) for i in range(3)], 1.1, low=28)
P('fall', [lambda i=i: L((0, damped(lp(hit(f'thump_low_0{2 + i}', 0), 500), .2), -2), (0, damped(hit(f'on_concrete_0{1 + i}', -2), .3), 0), (.01, damped(hit(f'steel_on_steel_0{3 + i}', -7), .2), -6)) for i in range(4)], .45)
P('up', [lambda: L((0, damped(hit('column_shift_01', -2, where='gear/'), .2), 0), (.16, damped(hit('lock_04', -5, where='mechanism/'), .15), -3), (.1, swell(run(cut_('hum/transformer_house_01', 0, 5, 2), lambda t: np.minimum(1, .25 + t * 4.2)), .9), -4), (.1, swell(run(cut_('jet/tank_turbine_whine_01', 1, 6, -8), lambda t: np.minimum(1, .2 + t * 4)), 1.0), -9))], 1.7, top=-5)
P('lamp', [lambda: cut_('electric/lamps_power_up_01', 1.1, 1.9, 0, .7), lambda: L((0, cut_('electric/spark_ignition_06', 0, .3, 0, .2), 0), (.05, cut_('electric/lamps_power_up_01', 1.3, 2.0, 3, .5), -5))], .7, top=-8, low=100)
P('twitch', [lambda i=i: L((0, cut_('servo/window_lift_01', .4 + .5 * i, .7 + .5 * i, 4 + 2 * i), 0), (.2, damped(hit(f'clank_0{2 + i}', 0), .08), -8)) for i in range(3)], .32, top=-6, low=100, soft=True)
P('strain', [lambda i=i: L((0, swell(run(cut_('servo/window_lift_01', .3, 3.3, -5 + i), lambda t: .7 + .5 * t), .15), 0), (0, lp(cut_('hydraulic/loader_bucket_01', .5 + i, 1.8 + i, -3), 1800), -3), (.4, cut_('stress/ship_hinge_01', .1, .8, -7), -8)) for i in range(2)], 1.1, top=-5, soft=True)
pack(made, 'fx', '48k')
