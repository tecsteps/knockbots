"""Floors and stage edges: the surface leads, the machine that falls adds its own armour at run time.

Neon Heights: wet concrete, dead and flat, a sheet of water is thrown up. Sunset Shrine: stone slabs, they crack against
each other and gravel skips away. Ironworks: thick steel plates on a turntable, they clang and ring on. Earthrise: thin
hollow deck over a void, booms like a drum. Lost Circuit: moss and mud over stone, twigs snap, everything else is swallowed."""
import numpy as np
from kit import *
from recipes import C, hue, take
from armour import bounce, many

BODY = {
    'neon_heights':  ['impact/concrete_slam_02', 'impact/concrete_slam_01', 'impact/on_concrete_02', 'impact/on_concrete_03', 'foot/concrete_heavy_04', 'foot/concrete_heavy_03'],
    'sunset_shrine': [('x/stone_drop', .475, .5), ('x/stone_drop', 13.155, .5), ('x/stone_drop', 4.585, .5), ('x/stone_drop', 18.795, .5), ('x/stone_drop', 15.995, .5)],
    'ironworks':     ['impact/metal_bang_03', ('impact/sheet_change_02', None, 1.6), 'impact/smash_01', ('impact/sheet_change_01', None, 1.5), ('chain/smash_hall_01', .135, 1.6)],
    'earthrise':     ['foot/metal_walk_01', 'foot/metal_jump_01', 'foot/metal_walk_03', 'foot/metal_walk_02', 'foot/metal_walk_05', 'foot/metal_walk_04'],
    'lost_circuit':  [('x/dirt_steps', 1.745, .3), ('x/dirt_steps', 1.165, .3), 'impact/plastic_drum_03', ('x/dirt_steps', 2.415, .1), 'impact/plastic_drum_06']}
#            slam: low share, centre Hz, 20 dB ms
WANT = dict(neon_heights=(.60, 800, 400), sunset_shrine=(.50, 1200, 340), ironworks=(.46, 650, 1100), earthrise=(.72, 300, 420), lost_circuit=(.76, 360, 320))
SLAB = [('x/hammer_stone', t, .22) for t in (4.775, 1.495, 2.935, 3.805, 2.185, 5.425)]      # a small hammer on stone, played two octaves lower: a large one on a slab
WATER = [('x/slap_water_1', .03, .35), ('x/splash_water', .17, .45), ('x/slap_water_3', .15, .4), ('x/slap_water_2', .01, .24), ('x/slap_water_5', .69, .28), ('x/splash_cement', .425, .5)]
TWIG = [('x/branch_crack_1', .335, .2), ('x/branches_1', .065, .3), ('x/branch_crack_2', .155, .25), ('x/branches_2', .695, .3)]
MUD = [('x/squelch', .17, .5), ('x/jungle_mud_steps', 1.985, .42), ('x/jungle_mud_steps', .945, .3), ('x/jungle_mud_steps', 3.865, .4), ('x/jungle_mud_steps', 4.965, .45), ('x/wet_grass_steps', .595, .3)]
PLATE = ['impact/disk_bang_03', 'impact/disk_bang_05', 'impact/disk_bang_04', 'anvil/back_01']
CAN = [('x/can_bottom_1', 0, .6), ('x/can_bottom_2', 0, .6), 'impact/pot_dull_01', ('x/car_hood', 1.805, .4), ('x/oven_door', .805, .12), ('x/shed_door', .805, .5)]
ROCK = [('x/pebbles', 3.205, .16), ('debris/rocks_bucket_01', .52, .2), ('x/pebbles', 2.465, .18), ('debris/rocks_bucket_01', 1.655, .3), ('x/pebbles', 1.575, .18), ('debris/rocks_bag_01', 1.59, .3)]
CHIP = [('x/hammer_stone', t, .12) for t in (4.775, 1.495, 2.935, 3.805, 2.185, 5.425)] + [('x/pebbles', t, .16) for t in (.915, 1.575, 2.465, 2.675, 3.205, 3.375)]      # single stones, no splatter


def spray(n, r, s=-2):
    """Only the sheet of drops: the closing air bubble under a flat splash sings a note between 300 and 900 Hz, and that note sounds like a toy."""
    return tame(fade(hp(hp(size(take(WATER, n, r), s + r.uniform(-2, 2)), 1300), 1300), .002, .15), 10)


def touch(kind, n, r, big):
    """One contact of a heavy part with this surface."""
    b = hue(size(take(BODY[kind], n, r), -1.5 + (n % 3 - 1) * 1.4 + r.uniform(-.5, .5)), r, 2.5)
    if kind == 'neon_heights':
        return mix((damp(b, .5, .2), 0), (damp(hue(size(src('impact/pipe_slap_01'), -3 - n % 3), r), .1), -7), (spray(n, r), -4 if big else -7, r.uniform(4, 14)))
    if kind == 'sunset_shrine':
        s = lambda k: damp(hue(size(take(SLAB, n, r, k), r.uniform(-28, -22)), r), .22, .2); return mix((damp(b, .5, .2), 0), (s(0), 1), (s(1), -3, r.uniform(16, 45)), (damp(size(take(CHIP, n, r), -16), .2), -11, r.uniform(20, 45)))
    if kind == 'ironworks':
        s = hue(size(take(PLATE, n, r), r.uniform(-12, -8)), r); return mix((damp(b, 1.4, .3), -2), (damp(s, 1.8, .4), 0, .5), (damp(plate(s, r, 1.1, .9, .018, STEEL, loss=.004, n=60, bright=.9, top=6000), 2.2, .4), 0, .5))
    if kind == 'earthrise':
        c = hue(size(take(CAN, n, r), r.uniform(-17, -13) if n % 6 < 3 else r.uniform(-9, -6)), r); return mix((damp(b, .8, .2), 0), (damp(lp(c, 1800), .7, .3), -2, .5), (damp(plate(c, r, 1.0, .8, .004, ALLOY, loss=.03, n=40, bright=.2, top=1500), .8, .3), -4, .5))
    m = take(MUD, n, r); return mix((damp(lp(b, 900), .4, .1), 0), (tame(fade(lp(size(m, r.uniform(-9, -6)), 3500), .004, .15), 10), -3 if big else 0, r.uniform(6, 16)), (lp(damp(size(src('x/plastic_bin', .195, .3), -4), .2), 300), -3))


def after(kind, n, r, big):
    """What the surface does once the weight lies: each arena its own, in separate small events."""
    y = np.zeros(int(1.7 * SR))
    def put(x, t, g): a = int(t * SR); m = min(len(x), len(y) - a); y[a:a + m] += level(x, -18 + g)[:m]
    if kind == 'neon_heights':                       # thrown water comes down again
        put(fade(hp(size(piece('x/splash_cement', r, .6, .45, 1.6), -2), 700), .05, .4), .1, -4)
        for t in np.sort(r.uniform(.2, .95, 5 if big else 3)): put(hp(size(take([('x/slap_water_4', .235, .06), ('x/splash_water', .3, .12), ('x/slap_water_3', .545, .05), ('x/slap_water_5', .8, .1)], int(r.integers(20)), r), r.uniform(-5, 2)), 1300), t, r.uniform(-14, -8) - 5 * t)
    elif kind == 'sunset_shrine':                    # chips and gravel skip away over the slabs
        t = .1
        while t < (1.0 if big else .6): put(damp(size(take(CHIP, int(r.integers(30)), r), r.uniform(-16, -9)), .2), t, r.uniform(-19, -13) - 8 * t); t += r.exponential(.12) + .06
        put(fade(size(piece('scrape/rock_01', r, .45), -12), .06, .25), .1, -7)
    elif kind == 'ironworks':                        # the plate rocks once in its frame
        put(damp(hue(size(take(PLATE, n + 1, r), -11), r), 1.4), r.uniform(.16, .28), -4); put(damp(hue(size(take(PLATE, n + 2, r), -8), r), 1.0), r.uniform(.36, .6), -9)
    elif kind == 'earthrise':                        # panels of the deck buzz in their clips
        for t in np.sort(r.uniform(.12, .6, 3)): put(damp(lp(hue(size(take(CAN[2:], int(r.integers(20)), r), r.uniform(-9, -5)), r), 2500), .3), t, r.uniform(-17, -10) - 5 * t)
    else:                                            # twigs give way, mud lets go
        for t in np.sort(r.uniform(.05, .6, 4 if big else 2)): put(damp(size(take(TWIG, int(r.integers(20)), r), r.uniform(-5, 0)), .25), t, r.uniform(-14, -9))
        put(fade(lp(size(take(MUD, n + 2, r), -6), 4000), .03, .2), r.uniform(.3, .5), -6); put(fade(size(piece('x/undergrowth', r, .4, 2.4, 9), -2), .05, .25), .1, -14)
    return y


HULK = {   # what a machine of half a ton does to the ground: a low blow that lives as long as the material lets it
    'neon_heights': ['impact/concrete_slam_01', 'impact/thump_low_13', 'foot/concrete_heavy_02', 'percussion/bassdrum_hit_ff_01', 'impact/pipe_fist_04'], 'sunset_shrine': ['impact/concrete_slam_02', 'impact/pipe_fist_02', 'impact/thump_low_15', 'foot/concrete_heavy_07', 'impact/thump_low_16'],
    'lost_circuit': ['impact/pipe_fist_01', 'impact/thump_low_12', 'impact/thump_low_02', 'percussion/bassdrum_hit_ff_01', 'impact/concrete_slam_01'], 'ironworks': ['impact/metal_bang_02', 'impact/metal_bang_01', 'impact/thump_low_01', 'impact/metal_boom_01', 'impact/crane_bang_01'], 'earthrise': ['impact/barrel_boom_01', 'impact/metal_boom_01', 'impact/lid_ring_01', 'impact/thump_low_04', 'impact/barrel_boom_02']}


FELT = dict(neon_heights=350, sunset_shrine=350, ironworks=900, earthrise=700, lost_circuit=350)       # Hz: stone, concrete and earth give back only the deep part of the blow, steel plates speak too
def ground(kind, n, r, big):
    """Back first, then hips, then one leg after the other (0.07, 0.15 and 0.24 s later at the game's speed)."""
    hard = kind != 'lost_circuit'; h = lambda k, s: hue(size(take(HULK[kind], n, r, k), s + (n % 3 - 1) * 1.5), r, 2, 1)
    w = mix((damp(lp(size(take(['impact/thump_low_13', 'impact/thump_low_06', 'percussion/bassdrum_hit_f_01', 'impact/thump_low_15', 'impact/thump_low_11'], n, r), r.uniform(-3, 1)), 160), .9 if hard else .7, .1), 0), (damp(lp(h(0, -3), FELT[kind]), 1.5 if hard else 1.1, .1), 1), (damp(lp(h(1, -5), FELT[kind] * .65), 1.2, .1), -3, r.uniform(65, 110)))
    parts = [(touch(kind, n, r, big), 0), (w, (-2 if kind == 'ironworks' else 1) if big else -5 if hard else -9), (after(kind, n, r, big), (-3 if kind in ('sunset_shrine', 'lost_circuit') else -5))]
    for i, (a, b, g) in enumerate([(.055, .085, -4), (.13, .17, -7), (.21, .28, -6)]): parts.append((damp(touch(kind, int(r.integers(40)), r, False), .4), g - (0 if big else 1), 1000 * r.uniform(a, b)))
    m = max(len(p[0]) + int((p[2] if len(p) > 2 else 0) * 48) for p in parts); x = np.zeros(m)
    for p in parts:                                  # `after` carries its own levels, so it must not be levelled again
        y = p[0] if p[0] is parts[2][0] else level(p[0], -18 + p[1]); a = int((p[2] if len(p) > 2 else 0) * 48); x[a:a + len(y)] += y * (10 ** (p[1] / 20) if p[0] is parts[2][0] else 1)
    lo, c, f = WANT[kind]; x = aim(x, lo if big else lo * .85, c * (1 if big else 1.1), f if big else f * .7); return drive(lp(x, 9000 if hard else 5000), 3 if big else 1)


def part_land(kind, n, r):
    """A torn arm or plate, some tens of kilograms: lands, bounces, tips over. The surface decides how high it jumps."""
    own = lambda k: damp(hue(size(take(['impact/on_concrete_05', 'impact/disk_bang_04', 'impact/on_concrete_08', 'impact/on_concrete_06', 'impact/steel_on_steel_04'], n, r, k), r.uniform(-9, -6)), r), .35, .3)
    k = dict(neon_heights=-3, sunset_shrine=-5, ironworks=-2, earthrise=-4, lost_circuit=-9)[kind]; t = 1000 * r.uniform(.17, .29) * (.6 if kind == 'lost_circuit' else 1.2 if kind == 'ironworks' else 1)
    p = [(touch(kind, n, r, True), 0), (damp(lp(size(take(HULK[kind], n + 1, r), 2), 400), .5, .1), -3), (lp(own(0), 2200 if kind == 'lost_circuit' else 9000), k, 1)]
    if kind != 'lost_circuit': p += [(damp(touch(kind, n + 2, r, False), .3), -8, t), (own(1), k - 6, t), (damp(own(0), .2), k - 12, t + r.uniform(100, 170))]
    else: p += [(damp(size(take(TWIG, n, r), -3), .25), -9, r.uniform(40, 120)), (lp(size(take(MUD, n + 3, r), -6), 3000), -10, t)]
    lo, c, f = WANT[kind]; return aim(mix(*p), lo * .65, c * 1.35, f * .7)


def wall(kind, n, r):
    """Back against the edge of the stage. Neon Heights: steel frame of a sign. Shrine: stone lantern base and timber rail.
    Ironworks: chain barrier and steel post. Earthrise: hull panel. Lost Circuit: trunk and wet leaves."""
    if kind == 'neon_heights': x, w = mix((damp(hue(size(take(['impact/car_door_02', 'impact/door_slam_02', 'impact/dumpster_01', 'impact/car_hood_01'], n, r), -4), r), .5), 0), (many([('x/radiator_spoons', .095, .12), ('x/radiator_spoons', .445, .12), ('x/radiator_spoons', 1.555, .12)], n, r, 5, 260, -10, .25, 1.5), -7, 20), (fade(spray(n, r), .03, .2), -13, 90)), (.35, 1100, 260)
    elif kind == 'sunset_shrine': x, w = mix((damp(hue(size(take(['impact/steel_on_wood_01', 'foot/stone_step_02', 'foot/stone_step_01'], n, r), -7), r), .3), 0), (damp(size(take(SLAB, n, r), -29 + 2 * n), .2), -3, 2), (damp(size(take(TWIG, n, r), -12), .3), -5, 18), (bounce(ROCK, n, r, -4, .25, 4), -7, 110)), (.45, 1000, 160)
    elif kind == 'ironworks': x, w = mix((damp(hue(size(take(PLATE, n, r), -13), r), 1.2), 0), (size(take(['chain/drop_01', 'chain/drop_02', ('chain/rattle_01', .2, .7), ('chain/rattle_01', .98, .7)], n, r), -8), -3, 6), (size(take([('chain/rattle_01', 1.23, .5), 'chain/drop_02', 'chain/drop_01'], n, r), -10), -8, 180), (damp(size(src('impact/metal_bang_03'), -2 - n), .5), -3)), (.32, 1400, 450)
    elif kind == 'earthrise': x, w = mix((damp(size(take(['impact/barrel_boom_01', 'impact/barrel_boom_02', 'foot/metal_jump_01', 'foot/metal_walk_06'], n, r), -4), .7), 0), (damp(hue(size(take(CAN, n + 2, r), -11 + 2.2 * n), r), .5), -5, 1), (damp(lp(size(take(CAN[:2] + CAN[3:], n + 4, r), -3 - 2.5 * n), 2500), .3), -9, 100 + 25 * n)), (.66, 380, 300)
    else: x, w = mix((damp(size(take(['impact/hollow_thud_02', 'impact/plastic_drum_05', 'impact/hollow_thud_03'], n, r), 1.8 * n - 7), .2), 0), (size(take(TWIG, n, r), -9), -4, 4), (size(take(TWIG, n + 1, r), -3), -9, 90), (fade(piece('x/undergrowth', r, .6, 2.4, 9), .02, .4), -8, 40)), (.60, 800, 160)
    return aim(x, *w)


for a in BODY:
    C[f'floors/{a}/slam'] = (5, lambda n, r, k=a: ground(k, n, r, True)); C[f'floors/{a}/fall'] = (4, lambda n, r, k=a: ground(k, n + 2, r, False))
    C[f'floors/{a}/part'] = (5, lambda n, r, k=a: part_land(k, n, r)); C[f'floors/{a}/wall'] = (4, lambda n, r, k=a: wall(k, n, r))
