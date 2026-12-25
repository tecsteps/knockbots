"""What each machine answers when it is struck, and what comes loose from it.

No recording serves two machines here. Mass and plate decide the numbers in WANT (checked by check.py): share of energy
under 200 Hz, centre of the spectrum, time to fall 20 dB. Material decides the pools."""
import numpy as np
from kit import *
from recipes import C, hue, take

KG = dict(volt=420, ronin=310, halo=180, titan=900, viper=210, echo=190, frost=480, anubis=290, brass=700, onyx=540)
#            heavy: low, centre Hz, 20 dB ms   light: the same
WANT = dict(titan=((.80, 245, 370), (.58, 400, 200)), brass=((.60, 430, 520), (.38, 640, 260)), onyx=((.66, 520, 330), (.50, 760, 160)), frost=((.44, 1150, 420), (.26, 1500, 260)), volt=((.47, 720, 380), (.25, 980, 150)),
            ronin=((.32, 1200, 180), (.18, 1600, 110)), anubis=((.28, 900, 520), (.15, 1150, 360)), viper=((.14, 1900, 300), (.07, 2350, 200)), echo=((.42, 480, 190), (.12, 850, 60)), halo=((.18, 2500, 120), (.08, 3000, 80)))


def many(pool, n, r, k, span, semi, t60, fall=2.0, top=16000):
    """k small parts of one kind meet within `span` ms, each its own recording."""
    y = np.zeros(int((span / 1000 + .5) * SR)); t = np.sort(r.uniform(0, 1, k) ** 1.3) * span / 1000; t[0] = 0
    for i, u in enumerate(t):
        x = lp(damp(hue(size(take(pool, n * 5 + i, r), semi + r.uniform(-2, 2)), r), t60, .3), top); a = int(u * SR); m = min(len(x), len(y) - a); y[a:a + m] += level(x, -18 - fall * i + r.uniform(-2, 2))[:m]
    return y


def bounce(pool, n, r, semi, t60, k=3, gap=.11, top=14000):
    """One loose part: falls, jumps up, lands again sooner and softer, every time on another corner."""
    y = np.zeros(int(1.0 * SR)); t = 0; g = 0
    for i in range(k):
        x = lp(damp(hue(size(take(pool, n + 2 * i, r), semi + ((n * 4 + i * 2) % 9 - 4) * 1.1 + r.uniform(-.3, .3)), r), t60, .3), top); a = int(t * SR); m = min(len(x), len(y) - a); y[a:a + m] += level(x, -18 + g)[:m]; t += gap * r.uniform(.7, 1.3) * .72 ** i; g -= r.uniform(4, 7)
    return y


P = {  # pools: lead, second body, loose parts
    'volt':   ([f'impact/sheet_hit_0{i}' for i in range(1, 8)], [f'impact/steel_on_steel_0{i}' for i in (3, 5, 1, 7, 2)] + ['impact/thud_metallic_01'], [f'debris/ringing_clicks_0{i}' for i in (3, 5, 7)] + [('debris/toolbox_01', 2.5, .3), ('debris/part_fall_01', .26, .3), ('debris/toolbox_01', 3.25, .3)]),
    'ronin':  (['impact/angle_iron_01', 'impact/clank_01', 'impact/angle_iron_02', 'impact/clank_04', 'impact/steel_bundle_01', 'impact/clank_06', 'debris/pots_04', 'impact/clank_02', 'impact/clank_08'], ['debris/cutlery_01', ('debris/cutlery_01', .36, .25), ('debris/cutlery_01', .94, .3), ('debris/scrap_rattle_03', .35, .25)], ['impact/angle_iron_01', 'debris/pots_04', 'impact/angle_iron_02', ('debris/scrap_rattle_03', .35, .25), 'impact/clank_06', 'debris/pots_01']),
    'halo':   ([('x/earthen_plate', .305, .13), ('x/clay_pot', 0, .5), ('x/tile_shatter', .945, .12), ('x/earthen_plate', .445, .12), ('x/tile_shatter', 1.195, .12)], [('x/tile_shatter', .005, .19), ('x/vase_1', .465, .35), ('x/tile_shatter', .335, .3), ('x/tile_shatter', .655, .3), ('x/vase_1', .9, .35)], [('x/tile_shatter', .945, .12), ('x/earthen_plate', .305, .13), ('x/tile_shatter', 1.195, .12), ('x/tile_shatter', .7, .1), ('x/earthen_plate', .445, .12)]),
    'titan':  (['impact/metal_bang_04', 'impact/crane_bang_01', 'impact/gate_close_01', 'impact/metal_bang_01', ('impact/car_crash_01', 1.31, .8), 'impact/pile_driver_05'], ['impact/gate_close_02', 'impact/gate_close_03', 'impact/thump_low_06', 'impact/thump_low_08', 'impact/thump_low_10', 'impact/metal_bang_02'], [('impact/cemetery_gate_01', 0, .5), 'impact/disk_bang_01', ('hydraulic/loader_shake_02', 1.98, .4), ('hydraulic/loader_shake_02', 2.8, .4), ('debris/toolbox_02', 2.03, .4)]),
    'viper':  (['impact/pan_01', ('x/cookie_sheet', .15, .3), 'debris/pots_03', 'impact/pan_02', 'debris/pots_05', ('x/cookie_sheet', .555, .2), 'debris/pots_02'], [('x/car_hood', .775, .4), ('x/cookie_sheet', .15, .3), ('x/can_bottom_1', 0, .6), ('tear/can_crunch_08', .5, .18), ('x/can_bottom_2', 0, .6)], ['debris/pots_02', 'debris/pots_03', 'impact/pan_02', 'debris/pots_05']),
    'echo':   (['x/plastic_slam_1', ('x/plastic_slam_2', .025, .5), ('x/plastic_tap_2', .175, .3), ('x/plastic_slam_4', .005, .5), ('x/plastic_slam_3', .025, .5)], [('x/plastic_bin', .195, .4)] + [f'impact/plastic_drum_0{i}' for i in (1, 2, 4, 5)], [f'spring/scissor_spring_0{i}' for i in range(1, 6)] + [('x/plastic_tap_2', .175, .3)]),
    'frost':  (['impact/brake_drum_01', 'impact/barrel_hit_09', 'impact/brake_drum_03', 'impact/barrel_hit_11', 'impact/brake_drum_04', 'impact/barrel_hit_13', 'impact/lid_ring_03'], ['ice/smash_01', ('ice/crack_09', .57, .5), 'ice/smash_05', ('ice/crack_03', .43, .5), 'ice/smash_04', ('ice/crack_06', .1, .6), 'ice/smash_03'], [('ice/break_01', .37, .12), ('ice/break_02', .19, .1), ('ice/break_01', .69, .11), ('ice/crack_04', .27, .15), ('ice/break_02', .52, .1), ('ice/crack_01', .24, .1), 'ice/smash_03']),
    'anubis': (['impact/brake_drum_hung_03', 'impact/brake_disc_02', 'impact/brake_drum_hung_01', 'impact/brake_drum_hung_04', 'impact/brake_disc_01'], [('bell/hiroshima_peace_01', None, 1.2), ('bell/gong_sabi_01', None, 1.2), ('bell/hiroshima_peace_01', None, 1.0), ('bell/gong_sabi_02', None, 1.2)], ['impact/brake_disc_01', 'impact/brake_drum_hung_02', 'impact/brake_disc_02', 'bell/hand_nepal_01', 'impact/brake_drum_hung_04']),
    'brass':  ([f'impact/barrel_drum_0{i}' for i in range(1, 7)], ['impact/metal_boom_01', 'impact/barrel_boom_01', 'impact/barrel_boom_02', ('x/radiator_tap', 3.9, .4), ('x/radiator_tap', 4.3, .4)], [('x/radiator_spoons', t, .12) for t in (.445, .565, 1.555, 3.745, 3.895)]),
    'onyx':   (['anvil/hot_steel_01', ('x/hammer_blows_2', .775, .4), 'anvil/hot_steel_02', ('x/hammer_blows_2', 1.825, .5), 'impact/disk_bang_02', 'anvil/hot_steel_03', ('x/hammer_blows_2', 4.035, .4)], ['anvil/horn_01', 'impact/disk_bang_02', ('x/anvil_smith_1', 5.225, .5), 'impact/disk_bang_03', 'anvil/back_01'], ['anvil/plate_3mm_01', 'anvil/hammer_on_metal_01', 'anvil/plate_3mm_02', 'anvil/hammer_on_metal_05', 'anvil/hammer_on_metal_03', 'anvil/hammer_on_metal_02', 'anvil/hammer_on_metal_04']),
}
LOW = {'volt': [f'impact/thump_low_0{i}' for i in range(1, 6)], 'titan': ['impact/thump_low_07', 'impact/thump_low_09', 'impact/gate_close_02', 'percussion/bassdrum_hit_f_01'], 'brass': ['impact/lid_ring_01', 'impact/lid_ring_04', 'impact/lid_ring_02'], 'onyx': ['impact/thump_low_11', 'impact/thump_low_12', 'impact/thump_low_16'],
       'frost': ['impact/thump_low_13', 'impact/thump_low_14', 'impact/thump_low_15'], 'ronin': [f'impact/pipe_fist_0{i}' for i in range(1, 5)], 'anubis': ['impact/hollow_thud_02', 'impact/hollow_thud_03'], 'viper': ['impact/hollow_thud_01', 'impact/hollow_thud_04'], 'echo': ['impact/plastic_drum_03', 'impact/plastic_drum_06'], 'halo': [('x/clay_pot', 0, .5)]}


def row(pool, n, r, k, gap, semi, t60, top=7000):
    """k strips on one cord are pressed together one after the other: each is heard, no two gaps are equal."""
    t = np.concatenate([[0], np.cumsum(r.uniform(*gap, k - 1))]) / 1000; y = np.zeros(int((t[-1] + .4) * SR))
    for i, u in enumerate(t):
        x = level(lp(damp(hue(size(take(pool, n * 4 + i, r), semi + r.uniform(-3, 2.5)), r), t60 * r.uniform(.7, 1.3), .3), top), -18 - 10 * i / k + r.uniform(-3, 1)); a = int(u * SR); m = min(len(x), len(y) - a); y[a:a + m] += x[:m]
    return y


# Long splinters of ice ring once when they land. China cups, played higher, ring like them; the ice recordings give the crack in front.
ICICLE = [('x/cups_2', .035, .3), ('ice/smash_01', None, .3), ('x/cups_7', .335, .3), ('x/cups_4', .035, .15), ('ice/break_01', .37, .3), ('x/cups_3', .035, .3), ('x/cups_8', .035, .3), ('ice/crack_04', .27, .3), ('x/cups_5', .005, .3)]


def armour(name, n, r, heavy):
    a, b, _ = P[name]; h = heavy; o = lambda k: ((n * 3 + 2 * k) % 5 - 2) * .8           # takes that share a recording use it at clearly different sizes
    lead, body = (lambda s, k=0: hue(size(take(a, n, r, k), s + o(k) + r.uniform(-.4, .4)), r, 2.5)), (lambda s, k=0: hue(size(take(b, n + 2 * heavy, r, k), s + o(k + 1) + r.uniform(-.4, .4)), r, 2.5))
    low = damp(hue(size(take(LOW[name], n, r), (n // len(LOW[name]) % 3) * 2.2), r, 2, 1.2), (.9 if name in ('volt', 'onyx', 'titan', 'brass') else .5) if heavy else .2, .3)
    if name == 'titan':                              # 40 mm plate: hardly any treble, solid all through: it stops short and must not groan like a hollow vessel; the second leaf follows
        x = mix((lead(-5), 0), (damp(plate(lead(-6, 1), r, 1.5, 1.1, .038, STEEL, loss=.012, n=24, bright=.3, top=2500), 1.5, .3), -2, .5), (damp(body(-2), .9, .2), -1, 1), (low, 0), *([(damp(lp(body(-6, 1), 900), .35), -7, r.uniform(60, 120))] if h else []))
    elif name == 'brass':                            # riveted shell with air inside: a hollow note of its own, water and pipes answer
        x = mix((damp(lead(-7), 1.2, .5), 0), (damp(body(-2), 2.4, .2), -1, 1), (damp(plate(lead(-6, 1), r, .8, .7, .008, BRONZE, loss=.006, n=40, bright=.4, top=3500), 2.8, .3), 0, .5), (low, -4), *([(fade(piece('steam/burst_08', r, .3, 0, .9), .02, .2), -17, 40), (damp(size(take(P[name][2], n, r), -11), .2), -11, r.uniform(25, 70))] if h else []))
    elif name == 'onyx':                             # one forged block: a single dense clank that hums on low, nothing on it is loose
        x = drive(mix((damp(lead(-14), .8 if h else .4, .45), 0), (damp(body(-16), .7 if h else .3, .4), -4, .3), (low, 0), (damp(lp(plate(lead(-12, 1), r, r.uniform(.7, .85), r.uniform(.45, .55), .045, IRON, loss=.004, n=16, bright=.2, top=2000), 1800), 1.8 if h else .5, .3), -5, .3), (damp(lead(-19, 1), 1.0, .4), -2 if h else -6, .5)), 6)
    elif name == 'frost':                            # enamelled steel drum that rings briefly under a crust: icicles break off and fall as splinters
        x = mix((damp(lead(-8), 2.0 if h else 1.3, .2), 4), (damp(lp(size(take([f'impact/barrel_hit_{i}' for i in (10, 12, 14)], n, r), -3 + o(2)), 1500), .5), -4, .5), (tame(damp(body(-2), .3, .2), 10), -4, r.uniform(0, 3)), (low, -3), (tame(hp(many(ICICLE, n, r, 6 if h else 3, 480 if h else 260, 5, .6, .9, 12000), 600, 4), 12), -4, r.uniform(45, 80)))
    elif name == 'volt':                             # welded boxes of 6 mm steel: a flat clang with a short buzz
        x = mix((lead(-8), -2), (body(-9), 0, r.uniform(0, 1.5)), (damp(plate(lead(-5, 1), r, r.uniform(.6, .8), r.uniform(.42, .55), .007, STEEL, loss=.007 if h else .012, n=60), 2.2 if h else .6, .4), 0 if h else -7, .5), (low, -3), *([(damp(lead(-8, 1), .7), -6, r.uniform(45, 90))] if h else [])); x = shelf(x, 3000, -6)          # not a shot: the edge of the plate is folded
    elif name == 'ronin':                            # narrow lacquered strips on silk cord: a tight dry rattle runs through them over a solid body, none rings
        x = mix((row(a, n, r, 13 if h else 7, (8, 21), -7, .07, 6000), 1), (damp(lp(lead(-14), 2200), .2), -4), (tame(damp(body(-8), .4), 9), -8, 20), (low, -4)); x = shelf(dip(x, -4, 4500), 2800, -4)
    elif name == 'anubis':                           # cast bronze: struck bell metal, many unrelated notes at once, round and low; no small parts
        x = mix((damp(lead(-12), .5, .4), -1), (damp(body(-4), 1.8, .5), 0, .3), (damp(body(.6, 1), 1.0, .5), -5, .5), (damp(plate(lead(-7, 1), r, r.uniform(.4, .6), r.uniform(.27, .36), .016, BRONZE, loss=.006, n=34, bright=.5, top=5000), 1.3, .5), -3, .5), (low, -7)); x = shelf(x, 3500, -5)
    elif name == 'viper':                            # 2 mm aluminium: the sheet slaps, bulges in and snaps back a moment later
        x = mix((damp(lead(-5), 1.1, .15), 0), (damp(lead(-2.5, 1), .5, .2), -3 if h else -6, r.uniform(20, 42)), (damp(plate(lead(-1, 1), r, .42, .3, .002, ALLOY, loss=.0015, n=45), 4.0, .3), 5 if h else 1, .5), (damp(tame(body(-6), 9), .4), -3 if h else -9, r.uniform(1, 6)), (low, -9)); x = dip(x, -4, 4600)
    elif name == 'echo':                             # polymer shells on springs: a dry knock; a real kick also pumps the hollow body behind them
        x = mix((damp(lead(-5 if h else 0), .4 if h else .16, .15), 0), (damp(lp(body(-3 if h else 3), 1800), .7 if h else .15, .2), 0 if h else -7, 1), (damp(low, .6 if h else .15), -1 if h else -12), (fade(size(take(P[name][2][:5], n, r), -6 if h else -2), .004, .1), -5 if h else -9, r.uniform(25, 50)), *([(damp(lp(body(-6, 1), 900), .5), -4, r.uniform(55, 80))] if h else []))
    else:                                            # halo: glazed ceramic: one dry stony knock without ring, then a few single shards
        x = mix((tame(damp(body(-5), .45 if h else .24, .1), 10), 3), (damp(lead(-6), .1, 0), 1), (damp(lead(-9, 1), .09, 0), -5, r.uniform(4, 12)), (low, -6), *([(tame(many(P[name][2], n, r, 4, 380, -3, .16, .9, 9000), 10), -8, r.uniform(90, 140))] if h else [])); x = dip(x, -5, 4600)
    return lp(aim(hp(x, 30 if h else 60), *WANT[name][0 if h else 1]), 15000)


SEMI = dict(volt=-9, ronin=-9, halo=-5, titan=-10, viper=-6, echo=-6, frost=-1, anubis=-8, brass=-13, onyx=-16)
def loose(name, n, r):
    """One or two parts that belong to this machine; the game scatters several of them, never the same way twice."""
    k, t = 1 + n % 2 if name in ('onyx', 'anubis') else int(r.integers(1, 5)), dict(titan=.35, anubis=.4, brass=.3).get(name, .18); x = bounce(P[name][2], n, r, SEMI[name], t, k, .13 if name in ('titan', 'brass', 'onyx') else .09, dict(titan=2600, onyx=3000, echo=5000, volt=7000, brass=6000, anubis=5000, frost=13000).get(name, 9000))
    return hp(shelf(x, 3000, -5), 90 if name == 'titan' else 160)


for name in P:
    C[f'robots/{name}/light'] = (7, lambda n, r, k=name: armour(k, n, r, False)); C[f'robots/{name}/heavy'] = (6, lambda n, r, k=name: armour(k, n, r, True)); C[f'robots/{name}/loose'] = (9, lambda n, r, k=name: loose(k, n, r))
