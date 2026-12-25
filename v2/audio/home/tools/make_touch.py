#!/usr/bin/env python3
"""make_touch.py: what is heard when Volt is clicked on the home page (../runtime/touch.js), from free recordings only -> ../clips/<part>_<n>.flac, ../dist/touch.json and touch.bin
A click is a knuckle on half a ton of cabinet: every part is another vessel."""
from cut import *
made = {}
# Every part is the same thing in another size: a small hammer on a hollow steel vessel. A short bright blow (a hung tank, a struck plate over it) and a tone that rings on for half a second (a brake drum on a string, parts of an oil tank).
# Chosen by blind naming, where these were heard as bell, gong, steel barrel, pot. The tank alone, low or damped, is heard as wood, and small speakers lose it altogether.
R = lambda p, st, rt, b=2.6, **k: damped(hit(p, st, b, **k), rt)
RING = {'b': ('brake_drum_hung_03', -10, 2, 3.0), 'B': ('brake_drum_hung_01', -9, 2, 3.0), 'o': ('oil_tank_parts_01', 2, -1, 2.0), 'O': ('oil_tank_parts_04', -3, -1, 1.9), 'q': ('oil_tank_parts_06', -1, -2, 1.9)}
def dong(ring, st, k=1.0):
    i = 'bBoOq'.index(ring); p, rs, g, rt = RING[ring]; t, c = (('tank_machine_02', 'clank_06'), ('tank_machine_03', 'clank_08'))[i % 2]
    x = L((0, hp(R(t, st, 2.2 * k), 170), 0), (0, R(c, st - 9, 1.4 * k), -5), (0, R(p, rs + st, rt * k), g)); y = bp(x[:int(.25 * SR)], 300, 5000); return np.tanh(x / np.sqrt((y ** 2).mean()) * .22) # equally loud where every speaker can play; only the tip of the blow is rounded
for name, st, k, rings, long in (('chest', 1, 1, 'obOBo', 1.4), ('belly', 3, .9, 'ObBob', 1.2), ('leg', -2, .9, 'bOoBO', 1.2), ('arm', 5, .85, 'bBObq', 1.1), ('head', 7, .85, 'bOBbO', 1.1), ('hand', 10, .7, 'bBOqb', .9)):
    part(made, name, [lambda i=i, r=r, st=st, k=k: dong(r, st + (0, .4, -.4, .7, -.8)[i], k) for i, r in enumerate(rings)], long, top=-1.5)
part(made, 'antenna', [lambda i=i, h=h: L((0, dong('bBObq'[i], 12, .7), 0), (0, damped(wobble(unit(strike(speed(load(f'impact/oil_tank_parts_0{(6, 4)[i % 2]}'), 7 + i))), h, .2, 2.), 1.4), -7)) for i, h in enumerate((7, 8, 6, 9, 8))], .9, top=-1.5)
part(made, 'eye', [lambda i=i: L((0, R('clink_01', -4 + 1.2 * i, .3, where='glass/'), 0), (0, dong('bBObq'[i], 12, .5), -3)) for i in range(5)], .6, top=-2)
part(made, 'letter', [lambda p=p, st=st, i=i: L((0, damped(lp(hit(p, st), 1500), .22), 0), (0, damped(lp(hit(f'thump_low_0{3 + i}', 3), 600), .16), -3)) for i, (p, st) in enumerate((('steel_on_wood_01', -5), ('plastic_drum_01', -3), ('plastic_drum_03', -4), ('plastic_drum_05', -2), ('steel_on_wood_01', -8)))], .3)
part(made, 'rattle', [lambda i=i: damped(lp(unit(load(f'debris/{("scrap_rattle_01", "scrap_rattle_02", "scrap_rattle_03", "light_rattle_02", "machine_rattle_01")[i]}', .15, .75)), 6000), .35) for i in range(5)], .45)
part(made, 'air', [lambda i=i: L((0, lp(unit(speed(load(f'sweep/stick_0{1 + i % 3}'), (-1, -2, 0, 2, -4)[i])), 7000), -2), (.14, R(f'clank_0{2 + i}', -2, .2), -9)) for i in range(5)], .5)

# the first press wakes him. It must be there at once, so these travel with the clicks. Four parts, because his body says when each begins (alive/power.js): the core kicks in and runs up, he pushes himself up (.85 s), stands, opens his eye
def run(x, rate): n = len(x); s = rate(np.linspace(0, 1, n * 4)); q = np.cumsum(s); q = q[q < n - 2]; k = q.astype(int); f = (q - k)[:, None]; return x[k] * (1 - f) + x[k + 1] * f
seg = lambda p, a, b, s=0: unit(speed(load(p, a, b), s))
def up(x, t): return x * (np.minimum(1, np.arange(len(x)) / (t * SR)) ** 1.5)[:, None]
def till(x, a, f=.12): return x * np.clip((a - np.arange(len(x)) / SR) / f, 0, 1)[:, None]
ST = (0, -2, 2, -1)
x_ = np.abs(load('motor/crane_start_stop_01')).max(1); on_ = int(np.argmax(x_ > .15 * x_.max())) / SR; CRANE = [max(0, on_ + d) for d in (-.05, .1, .25, .4)]
part(made, 'wakecore', [lambda i=i: L((0, damped(hit(('column_shift_01', 'column_shift_02')[i % 2], -3 + ST[i], where='gear/'), .35), 0), (0, dong('bOoB'[i], -6, 1.1), -1), (0, damped(lp(hit(f'thump_low_0{1 + i}', -5), 180, 3), .4), -5),
    (.08, till(up(seg('motor/crane_start_stop_01', CRANE[i], CRANE[i] + 2.4, -2 + ST[i]), .25), 1.9, .9), -4), (.15, till(up(lp(seg('hum/transformer_house_01', .5 * i, 2.2 + .5 * i, 0), 900), .8), 1.9, .8), -10)) for i in range(4)], 2.1, top=-2, low=35)
part(made, 'wakelift', [lambda i=i: L((0, till(up(run(seg('servo/window_lift_01', .3, 3.3, -6 + ST[i]), lambda t: .65 + .9 * t), .1), .84, .05), 0), (.02, till(up(lp(seg('hydraulic/loader_bucket_01', .4 + .4 * i, 1.8 + .4 * i, -3), 2500), .1), .86, .06), -2), (.35, damped(hit(f'steel_on_steel_0{1 + i}', -5), .2), -8)) for i in range(4)], .9, top=-5, low=60, soft=True)
part(made, 'wakestand', [lambda i=i: L((0, dong('OboB'[i], -4, .9), 0), (0, damped(hit(('hung_metal_01', 'hung_metal_04', 'metal_bang_03', 'hung_metal_06')[i], -5), .6), -3), (0, damped(lp(hit(f'thump_low_0{5 + i}', -4), 220, 3), .35), -5), (.06, damped(seg(f'steam/burst_0{(5, 4, 8, 7)[i]}', 0, .8, -1), .6), -10)) for i in range(4)], .8, low=30)
part(made, 'wakeeye', [lambda i=i: L((0, damped(hit(('shutter_03', 'lock_12', 'shutter_04', 'lock_05')[i], 0, where='mechanism/'), .08), 0), (.02, damped(seg('electric/lamps_power_up_01', 1.1, 1.9, 1), .6), -6), (.05, till(seg('servo/lens_focus_06', .08, .62), .32), -5)) for i in range(4)], .6, top=-6, low=100)
pack(made, 'touch', '56k')
