"""How every impact clip is made. One function per family; `n` is the take number, `r` its own random generator.

Heavy blows follow the same order as the real thing: contact edge (0 ms), body of the plate, weight below 150 Hz,
then what comes loose. Sizes are semitones: -5 means the recorded object, 1.33 times larger.
Sources were picked from measurements and from a listener's description of every candidate.
"""
import numpy as np
from kit import *

C = {}                                              # clip id prefix -> (number of takes, function)
def clip(name, n):
    def add(f): C[name] = (n, f); return f
    return add


def hue(x, r, db=3.5, semi=.7):
    """Another place on the same object: small change of size, a few modes stronger, a few weaker."""
    x = size(x, r.uniform(-semi, semi))
    for f in np.geomspace(170, 6500, 6) * r.uniform(.8, 1.25, 6): x = bell(x, min(f, 9000), r.uniform(-db, db), r.uniform(1.2, 3))
    return x


def take(pool, n, r, k=0):
    """Take n of a pool in order (so neighbours differ); k steps through a second, different member."""
    p = pool[(n + k * (1 + n // len(pool)) * 3 + k) % len(pool)]; return src(p) if isinstance(p, str) else src(*p)


# Pools, by what the recordings show ------------------------------------------------------------------------------
HUGE = ['impact/metal_bang_04', 'impact/thump_low_01', 'impact/hung_metal_07', 'impact/thump_low_03', ('impact/door_slam_01', .0, 1.1), 'impact/thump_low_04', 'impact/metal_bang_03', 'impact/thump_low_02', 'impact/sheet_change_02']
SOLID = [f'impact/steel_on_steel_0{i}' for i in range(1, 9)] + ['impact/disk_bang_04', 'impact/disk_bang_05', 'impact/disk_bang_01']
PANEL = [f'impact/sheet_hit_0{i}' for i in range(1, 8)] + [f'impact/barrel_drum_0{i}' for i in range(1, 7)]
SHELL = [f'impact/barrel_hit_0{i}' for i in range(1, 9)] + ['impact/metal_boom_01']
HUNG = [f'impact/hung_metal_0{i}' for i in (7, 1, 5, 2, 9, 6, 3, 4, 8)]
LOW = ['impact/thump_low_01', 'impact/concrete_slam_02', 'impact/thump_low_04', 'impact/pipe_fist_04', 'impact/thump_low_02', 'impact/pipe_fist_01', 'impact/thump_low_03', 'impact/thump_low_05', 'impact/concrete_slam_01', 'impact/thump_low_13', 'impact/pipe_fist_02']
BUCKLE = ['impact/box_hit_01', ('impact/car_crash_01', 1.31, 1.0), 'impact/smash_01', ('tear/can_crunch_07', .73, .9), ('tear/can_crunch_08', .5, .9), ('impact/box_hit_03', 1.4, .5), ('tear/can_crunch_09', 1.19, .5), 'impact/dumpster_01']


def weight(n, r, semi=-3, top=420, t=.45):
    """Mass being stopped. Abruptly or against a yielding support, with or without a second push: no two decays alike."""
    a = damp(lp(size(take(LOW, n, r), semi + (n * 3 % 7 - 3) * .7 + r.uniform(-.5, .5)), top), t * r.uniform(.55, 1.25), r.uniform(.1, .5))
    if n % 3 == 1 and n < 6: return a
    b = damp(lp(size(take(LOW, n, r, 1), semi + r.uniform(-3, 2)), top * .8), t * r.uniform(.3, .7), .3); return mix((a, 0), (b, r.uniform(-8, -4), r.uniform(35, 95)))


def chatter(r, span=90, first=-6, semi=-5, k=None):
    """Two heavy parts do not meet once: they touch, spring apart and touch again within a tenth of a second."""
    k = k or int(r.integers(2, 5)); y = np.zeros(int((span / 1000 + .5) * SR)); t = np.sort(r.uniform(.12, 1, k) ** 1.4) * span / 1000
    for i, u in enumerate(t):
        pool = SOLID if r.random() < .5 else PANEL; x = damp(hue(size(src(pool[int(r.integers(len(pool)))]), semi + r.uniform(-3, 2)), r), r.uniform(.12, .3), .35); a = int(u * SR); m = min(len(x), len(y) - a)
        y[a:a + m] += level(lp(x, 9000 - 1500 * i), -18 + first - 2.5 * i + r.uniform(-2, 2))[:m]
    return y


# Contact edge: the part that strikes. The struck machine answers in armour.py and must stay in front -----------------
SKIN = ['impact/pipe_slap_01', 'foot/metal_step_01', 'impact/hollow_thud_01', 'impact/thud_metallic_01', 'impact/hollow_thud_03', 'impact/on_concrete_01', 'impact/hollow_thud_04', 'foot/metal_step_02', 'impact/hollow_thud_02']


@clip('impacts/contact/light', 9)                    # a gloved steel fist arrives: short, damped, most of it between 150 and 900 Hz
def _(n, r):
    a = damp(hue(size(take(SKIN, n, r), r.uniform(-5, 0)), r), r.uniform(.1, .18), .2); b = damp(hue(size(take(SOLID, n, r), r.uniform(-12, -7)), r), r.uniform(.08, .16), .5)
    x = mix((a, 0), (b, r.uniform(-7, -3), r.uniform(0, 2))) if n % 3 else mix((a, 0), (b, r.uniform(-6, -3), 1), (damp(hue(size(take(SKIN, n + 4, r), -2), r), .1, .3), r.uniform(-7, -4), r.uniform(28, 55)))
    return hp(shelf(bell(x, 3600, -4, .7), 6000, -3), 80)


@clip('impacts/contact/hard', 9)                     # the same fist with the shoulder behind it
def _(n, r):
    a = damp(hue(size(take(SOLID, n, r, 1), -9), r), .26, .35); b = damp(hue(take(HUNG, n, r), r), .22, .3); c = damp(hue(size(take(SKIN, n, r), -4), r), .2, .2)
    return bell(drive(punch(mix((a, 0), (b, r.uniform(-5, -1), r.uniform(0, 1)), (c, r.uniform(-3, 0), r.uniform(0, 2))), r.uniform(-1, 3)), r.uniform(1, 4)), 3600, -3, .7)


@clip('impacts/contact/sole', 8)                     # a kick is a push, not a tap: heel, then the ball of the foot, grit under the sole, the plate is shoved
def _(n, r):
    heel = damp(lp(hue(size(take(['impact/car_door_02', 'impact/door_slam_01', 'foot/concrete_heavy_02', 'impact/plastic_drum_05', 'foot/concrete_heavy_06'], n, r), r.uniform(-7, -3)), r), 2200), .3, .3)
    ball = damp(lp(hue(size(take(['foot/metal_step_01', 'impact/box_hit_04', 'foot/metal_step_02', 'impact/on_concrete_06', 'foot/concrete_heavy_01'], n, r), r.uniform(-6, -2)), r), 3500), .18, .4); t = r.uniform(18, 34)
    grit = tame(fade(lp(hp(size(piece(['scrape/rock_01', 'debris/rocks_bag_01'][n % 2], r, .16), -5), 250), 2600), .01, .09), 9); return drive(mix((heel, 0), (ball, -2, t), (grit, -8, t * .6), (weight(n, r, -1, 240, .5), -1)), 4)


# Each strike has its own second half, so moves can be told apart with closed eyes ----------------------------------
@clip('impacts/skull', 5)                            # headbutt: two closed housings, dry and hollow
def _(n, r):
    a = damp(hue(size(take(SHELL, n, r), -1), r), .2, .5); b = damp(hue(size(take(SHELL, n + 3, r), 5), r), .14, .5); return hp(mix((a, 0), (b, -2, r.uniform(1, 5)), (damp(size(src(f'impact/jar_bang_0{n + 1}'), -7), .16), -6, 1)), 120)


@clip('impacts/backhand', 5)                         # back of the hand: a flat slap, then the knuckle row runs across the plate
def _(n, r):
    slap = damp(hue(size(take(['impact/pipe_slap_01', 'impact/sheet_hit_05', 'impact/barrel_drum_04', 'impact/sheet_hit_07', 'impact/barrel_drum_02'], n, r), -2), r), .16, .2); y = np.zeros(int(.4 * SR)); t = 0
    for i in range(4): x = level(damp(hue(size(take(SOLID, n * 4 + i, r), -6), r), .1, .4), -20 - 2 * i); a = int(t * SR); y[a:a + len(x)] += x[:len(y) - a]; t += r.uniform(.011, .019)
    return bell(mix((slap, 0), (y, -2, 7)), 3800, -4, .8)


@clip('impacts/rising', 5)                           # uppercut: the fist rides up the chest plate, faster and faster, and leaves over the edge
def _(n, r):
    d = r.uniform(.16, .22); x = bend(piece(['scrape/metal_strokes_02', 'scrape/metal_strokes_01', 'scrape/metal_strokes_02', 'scrape/fork_01', 'scrape/metal_strokes_01'][n], r, d * 1.3, .4, 4), -14, r.uniform(-9, -6)); x = tame(fade(x, .004, .02) * np.linspace(.35, 1, len(x)), 10)
    return dip(mix((lp(x, 1700), -7), (damp(hue(size(take(SOLID, n, r), -5), r), .2, .4), 0, 1000 * len(x) / SR - 8)), -5)


@clip('impacts/slide', 6)                            # sweep: the shin goes through under the foot and drags it over the floor; low, no hiss
def _(n, r):
    x = lp(hp(size(piece(['scrape/metal_strokes_01', 'scrape/rock_01', 'scrape/metal_strokes_02'][n % 3], r, .13 + .012 * n), -9 - n % 2 * 3), 150), 1800); return mix((tame(fade(x, .006, .1), 9), -2), (damp(hue(size(take(SOLID, n + 2, r), -9), r), .2, .3), -1, r.uniform(35, 75)), (damp(lp(size(take(LOW, n, r), 0), 500), .3), -4, r.uniform(0, 10)))


@clip('impacts/stamp', 4)                            # dive kick: both soles, not quite together, with the whole machine behind them
def _(n, r):
    s = lambda k: damp(lp(hue(size(take(['impact/door_slam_01', 'impact/thump_low_04', 'impact/car_door_02', 'impact/metal_bang_03', 'impact/thump_low_03'], n, r, k), r.uniform(-4, 0)), r), 3000), .25, .3); return mix((s(0), 0), (s(1), -2, r.uniform(26, 48)))


# Structure --------------------------------------------------------------------------------------------------------
@clip('impacts/frame', 7)                            # armour gone: strut, cylinder and hoses take the blow
def _(n, r):
    a = damp(hue(size(take(SOLID, n, r, 2), -9 + (n % 3 - 1) * 1.6), r), .4, .35); b = damp(hue(size(take(['impact/disk_bang_04', 'x/shed_door', 'impact/disk_bang_05', 'impact/disk_bang_02'], n, r), -5), r), .45, .35); return mix((a, 0), (b, -2, .5), (hp(size(piece('hydraulic/loader_shake_02', r, .3), n - 5), 250), -14, 40))


@clip('impacts/shell', 5)                            # head: a closed, hollow sensor housing
def _(n, r):
    a = damp(hue(size(take(SHELL, n, r), 2), r), .28, .45); b = damp(hue(size(src(f'impact/jar_bang_0{n + 1}'), -4), r), .22, .4); return hp(mix((a, 0), (b, -3, 1)), 110)


@clip('impacts/weight', 10)
def _(n, r): return weight(n, r)


@clip('impacts/buckle', 8)                           # plate bends and stays bent; the size of the second bend differs every time
def _(n, r):
    a = size(take(BUCKLE, n, r), -7 if n not in (3, 4, 6) else -15); b = size(take(BUCKLE, n, r, 1), -8 if n % 3 else -12)
    return fade(damp(drive(mix((lp(a, 6000), 0), (lp(b, 5000), -6, r.uniform(15, 90))), 4), .7, .3), .002)


@clip('impacts/fragments', 9)                        # one torn piece of plate or bracket that hits something once or twice
def _(n, r):
    p = [('debris/part_fall_01', 0, .25), ('impact/angle_iron_01', 0, .4), ('impact/on_concrete_04', 0, .4), ('x/shed_door', 2.905, .25), ('debris/toolbox_01', 2.5, .3), ('impact/clank_03', 0, .5), ('debris/scrap_rattle_01', 1.61, .3), ('impact/on_concrete_07', 0, .4), ('impact/on_concrete_05', 0, .4)]
    y = np.zeros(int(.9 * SR)); t = 0
    for i in range(1 + int(r.integers(3))): x = level(damp(hue(size(take(p, n + 3 * i, r), -9 + ((n * 2 + i * 3) % 7 - 3) * 1.3 + r.uniform(-.5, .5)), r), .35, .3), -18 - 6 * i); a = int(t * SR); m = min(len(x), len(y) - a); y[a:a + m] += x[:m]; t += r.uniform(.07, .19)
    return shelf(dip(lp(hp(y, 180), 7000), -5), 2800, -4)


def spill(x, tau): return x * np.exp(-np.arange(len(x)) / SR / tau)


# Guard ------------------------------------------------------------------------------------------------------------
@clip('impacts/guard', 9)                            # two forearm plates are knocked together and their drives give way: clack-clack, then the pressure valve lets go. The valve recordings start with a pop near 180 Hz that glides up like a drop of water: cut away
def _(n, r):
    a = damp(hue(size(take(SOLID, n, r, 3), -4 + (n % 3 - 1) * 1.5), r), .13, .25); b = damp(hue(size(take(SOLID, n + 4, r, 2), -8 + (n % 4 - 1.5) * 1.2), r), .15, .3); t = r.uniform(13, 24)
    give = spill(size(src(f'pneumatic/exhaust_vent_0{[1, 2, 8, 6, 1, 8, 2, 7, 5][n]}', None, .35), r.uniform(-5, 1)), .09); rod = damp(size(take(['ratchet/hoist_pawl_02', 'gear/column_shift_01', 'mechanism/drawer_01'], n, r), -7 + n % 4), .12)
    return hp(punch(mix((a, 0), (b, 1, t), (fade(lp(hp(give, 700, 4), 4500), .008, .05), -7, t + r.uniform(18, 35)), (rod, -10, t + r.uniform(70, 110))), 2), 170)


@clip('impacts/parry', 5)                            # force slides off along the plate: one clean edge, a deep steel note held by a heavy arm
def _(n, r):
    ring = strike('x/shed_door', .81) if n == 1 else src(['impact/disk_bang_05', 'x/shed_door', 'impact/disk_bang_04', 'impact/disk_bang_01', 'impact/disk_bang_02'][n]); bar = src(['impact/brake_drum_hung_04', 'impact/brake_disc_01', 'impact/brake_drum_hung_03', 'impact/brake_disc_02', 'impact/brake_drum_hung_02'][n])
    thick = plate(size(ring, -4), r, r.uniform(.42, .75), r.uniform(.28, .5), r.uniform(.011, .02), STEEL, loss=.007, n=90, bright=.8)       # an arm plate rings in many unrelated notes, none of them long
    slip = fade(size(src(*[('scrape/disk_01', .55, .3), ('scrape/fork_01', .3, .3), ('scrape/metal_strokes_01', .84, .3), ('scrape/disk_01', .75, .3), ('scrape/metal_strokes_02', .5, .3)][n]), -4 - n % 3), .002, .16)
    return hp(mix((damp(hue(size(ring, r.uniform(-8, -4)), r, 5), .85, .45), 0), (damp(hue(thick, r, 5), 1.1, .5), -2, .3), (damp(hue(size(bar, r.uniform(-13, -6)), r), .5, .5), -9, .5), (lp(slip, 2600), -15, 6), (hp(damp(take(HUGE, n, r), .22), 130), -2), (damp(hue(size(take(SOLID, n, r, 2), -5), r), .3, .4), -7, r.uniform(45, 110)), (damp(take(PANEL, n, r), .12), -5)), 100)


@clip('impacts/clash', 4)
def _(n, r):
    return drive(mix((hue(size(src(['impact/metal_bang_03', 'impact/metal_bang_04', 'impact/disk_bang_02', 'impact/hung_metal_07'][n]), 0), r), 0), (hue(size(take(SOLID, n, r, 1), -5), r), 0, 1), (hue(size(take(SOLID, n, r, 4), -8), r), -3, r.uniform(6, 14)), (damp(size(take(BUCKLE, n, r), -8), .3), -12, 40)), 3)


@clip('impacts/guardbreak', 3)                       # guard torn open: blow, linkage gives way, pressure leaves
def _(n, r):
    return dip(mix((hue(src(['impact/metal_bang_04', 'impact/sheet_change_02', 'impact/thump_low_01'][n]), r), 0), (size(take(BUCKLE, n, r, 1), -8), -2, 30), (fade(lp(bend(size(piece(['stress/closet_door_01', 'stress/spring_door_01', 'stress/spring_door_01'][n], r, .5), -13), 1, -6), 1800), .02, .2), -11, 60), (size(take(BUCKLE, n + 3, r), -10), -5, r.uniform(110, 170)),
               (lp(hp(size(src(['steam/burst_05', 'pneumatic/air_burst_02', 'steam/burst_07'][n]), -6), 200), 3200), -9, 90)), -5)


# Throw ------------------------------------------------------------------------------------------------------------
@clip('impacts/grab', 4)                             # hand closes on armour, jaws lock
def _(n, r):
    a = src(*[('impact/box_hit_04', 0, .5), ('mechanism/toolcase_01', .0, .7), ('impact/car_door_03', 0, .7), ('gear/column_shift_01', .05, .6)][n]); b = src(['ratchet/hoist_pawl_01', 'ratchet/hoist_pawl_02', 'mechanism/toolcase_02', 'mechanism/drawer_01'][n])
    return mix((damp(hue(size(a, -6), r), .6), 0), (damp(size(b, -8), .5), -3, 45), (damp(size(take(PANEL, n, r), -4), .25), -2), (damp(hue(size(take(SOLID, n + 2, r), -9), r), .3), -8, r.uniform(90, 130)))


@clip('impacts/carry', 3)                            # joints and plates take the other machine's weight: the lift pump strains, the frame groans low; no squeal
def _(n, r):
    a = bend(size(src(*[('stress/spring_door_01', .1, .6), ('stress/train_brake_01', 1.5, .6), ('stress/closet_door_01', 1.5, .6)][n]), [-13, -5, -15][n]), 0, -3)
    b = src('hydraulic/loader_relief_01', 0, .9) if n % 2 else src('hydraulic/loader_relief_02', 0, .9)
    return fade(mix((fade(lp(a, 1100)[:int(.85 * SR)], .06, .3), -5), (fade(lp(size(b, -2 - n), 2600), .05, .3), 0), *[(damp(hue(size(take(PANEL, n + i, r), -10), r), .22), -10 - 3 * i, r.uniform(120, 230) * (1 + i)) for i in range(2)]), .02, .2)


# Failure ----------------------------------------------------------------------------------------------------------
SHRIEK = [('stress/train_brake_02', 1.4, 1.0, -8), ('stress/ship_hinge_01', .32, .45, -10), ('stress/closet_door_01', 1.5, .9, -5), ('stress/tram_squeal_02', 6.0, .9, -9), ('scrape/on_stone_06', 0, 1.0, -9), ('stress/rusty_gate_01', 2.45, .8, -9), ('scrape/gong_01', 2.0, 1.2, -5)]


@clip('impacts/shear/small', 5)                      # a plate leaves its bolts
def _(n, r):
    t = np.cumsum(r.uniform(18, 55, 3)); b = [damp(size(src(f'impact/{["steel_on_steel", "clank", "steel_on_steel"][i]}_0{1 + (n * 2 + i) % 8}'), [-4, -14, -9][i]), .22, .3) for i in range(3)]
    s = SHRIEK[(n + 1) % 7]
    return mix((damp(hue(size(take(PANEL, n, r), -2), r), .5), 0), *[(x, -3 - 2 * i, t[i]) for i, x in enumerate(b)], (fade(size(src(*s[:3]), s[3]), .01, .2)[:int(.3 * SR)], -11, 8), (damp(size(take(BUCKLE, n, r), -10), .35), -8, 40))


def knocks(r, dur=.9, k=5):
    """The structure keeps moving: big parts lean on each other, slower and softer."""
    y = np.zeros(int((dur + .5) * SR))
    for i in range(k):
        x = lp(damp(hue(size(take(HUGE + PANEL, int(r.integers(20)), r), r.uniform(-9, -2)), r), .3, .3), 2600 - 300 * i); a = int(dur * (i / k) ** 1.2 * SR * r.uniform(.8, 1.15)); m = min(len(x), len(y) - a); y[a:a + m] += level(x, -18 - 3 * i + r.uniform(-2, 1))[:m]
    return y


@clip('impacts/shear/big', 6)                        # a joint tears: blow, bolts let go one after another, steel shrieks and parts
def _(n, r):
    s = SHRIEK[n]; k = 5; t = np.sort(r.uniform(10, 260, k))
    b = [damp(hue(size(take(SOLID + ['impact/angle_iron_01', 'impact/angle_iron_02'], int(r.integers(99)), r), r.uniform(-10, -5)), r), .25, .3) for _ in range(k)]
    cry = drive(fade(bend(size(src(*s[:3]), s[3] - n % 3), 2, r.uniform(-6, -3)), .015, .15), 8)[:int(r.uniform(.34, .55) * SR)]
    return drive(mix((damp(hue(take(HUGE, n, r), r), .8), 0), (size(take(BUCKLE, n, r), -9 if n not in (3, 4, 6) else -16), -1, 20), (fade(lp(cry, 6000), .02, .12), -5, 25), *[(x, r.uniform(-8, -2), t[i]) for i, x in enumerate(b)],
                     (damp(hue(size(take(HUGE, n, r, 1), r.uniform(0, 3)), r), .3), -4, 1000 * len(cry) / SR + 20), (knocks(r), -5, 1000 * len(cry) / SR + 120)), 3)


SNAP = [f'electric/spark_ignition_0{i}' for i in range(1, 9)]


def arc(r, d, semi=-6, rate=100):
    """One discharge. A mains-fed arc goes out and strikes again in every half wave, so real spark snaps follow each other about
    100 times a second, no two equally strong; a little welding noise lies in the gaps and the buzz of the feeding coil holds it together."""
    n = int(d * SR); y = np.zeros(n + 4800); t = 0; g = 0
    while t < d:
        s = size(src(SNAP[int(r.integers(8))], None, .05), semi + r.uniform(-5, 3)); s = s[:int(r.uniform(.004, .011) * SR)]; s = fade(s, 0, len(s) / SR * .8); g = .7 * g + r.normal(0, 3.5); a = int(t * SR)
        if r.random() > .12: y[a:a + len(s)] += s * 10 ** ((g - 5 * t / d) / 20)
        t += (1 / rate) * r.uniform(.9, 1.1) * (1 if r.random() > .2 else .5)
    burn = tame(size(src('electric/weld_sparks_01', r.uniform(0, 3.8), min(.55, d * 1.4 + .05)), semi), 9)[:n]; e = np.sqrt(signal.fftconvolve(y ** 2, np.exp(-np.arange(960) / 150), 'full')[:len(burn)].clip(0)); burn = burn * e / (e.max() + 1e-9)
    growl = lp(size(src('electric/hum_buzz_01', r.uniform(.2, 2.5), min(.9, d * 1.3 + .05)), -2), 7000)[:n]; first = size(src(SNAP[int(r.integers(8))], None, .15), semi - 5)
    k = np.clip(np.interp(np.arange(len(growl)), 3360 * np.arange(len(growl) // 3360 + 2), r.uniform(.2, 1.4, len(growl) // 3360 + 2)), .03, 1); growl = growl * k * np.linspace(1, .45, len(growl))
    x = mix((y, -2), (first, 1), (fade(burn, .001, .02), -13), (fade(growl, .001, min(.09, d / 2)), 1))
    if d > .2: x = mix((x, 0), (fade(size(src('electric/crackle_01', 0, .32), r.uniform(-4, 1)), 0, .2), -2, r.uniform(0, 1000 * d / 3)))
    return x


def sparks(r, dur=1.0, first=0.0, semi=-6):
    """A torn power cable: a few discharges, each shorter and weaker, with growing pauses and single snaps between them."""
    y = np.zeros(int((dur + .6) * SR)); t = first
    while t < dur:
        d = r.uniform(.05, .24) * (1 - .5 * t / dur); x = arc(r, d, semi) if r.random() < .75 else size(src(SNAP[int(r.integers(8))], None, .15), semi - r.uniform(0, 6))
        a = int(t * SR); m = min(len(x), len(y) - a); y[a:a + m] += level(x, -18 - 6 * t / dur + r.uniform(-4, 0))[:m]; t += d + r.exponential(.13) + .06 * t
    return fade(y, 0, .2)


@clip('impacts/arcs', 9)
def _(n, r): return shelf(hp(sparks(r, [.5, .9, .7, 1.1, .6, .8, .55, .75, .65][n]), 200), 5500, -7)


@clip('impacts/fluid', 4)                            # hose bursts, pressure leaves through the torn end
def _(n, r):
    a = src(*[('steam/burst_05',), ('pneumatic/air_burst_02', .03, .9), ('steam/burst_01', 0, .9), ('steam/burst_07',)][n]); return damp(mix((lp(size(a, -4), 6500), 0), (fade(lp(size(piece(['steam/hiss_01', 'pneumatic/air_brake_04', 'steam/hiss_03', 'pneumatic/air_burst_01'][n], r, .9), -7), 5000), .02, .5), -4, 30), (fade(size(piece(f'hydraulic/loader_relief_0{n % 2 + 1}', r, .5), r.uniform(-2, 2)), .01, .3), -8, 20)), 1.0, .2)


@clip('impacts/bolts', 7)                            # bolts, clips and splinters coming down
def _(n, r):
    p = [('debris/part_fall_01', 0, 1.1), ('impact/angle_iron_01', 0, .5), ('impact/clank_03', 0, .8), ('impact/on_concrete_04', 0, .6), ('impact/angle_iron_02', 0, .5), ('debris/scrap_rummage_01', .1, .5), ('impact/steel_bundle_01', 0, .45), ('debris/toolbox_01', 2.5, .8), ('impact/clank_05', 0, .8)]
    x = np.zeros(int(1.6 * SR)); t = 0
    for i in range(4 + int(r.integers(3))):
        y = level(damp(hue(size(src(*p[(n + i * 2) % 9]), r.uniform(-11, -5)), r), .8, .3), -18 - 2.2 * i + r.uniform(-2, 2)); a = int(t * SR); m = min(len(y), len(x) - a); x[a:a + m] += y[:m]; t += r.uniform(.05, .22)
    return fade(shelf(dip(lp(hp(x, 250), 7500), -5), 2800, -4), 0, .35)


# Knock-out --------------------------------------------------------------------------------------------------------
@clip('impacts/ko', 3)
def _(n, r):
    a, b = [('impact/metal_bang_04', 'impact/sheet_change_02'), ('impact/thump_low_01', 'impact/metal_bang_03'), ('impact/hung_metal_07', 'impact/metal_bang_04')][n]
    s = SHRIEK[[1, 0, 6][n]]; cry = fade(bend(size(src(*s[:3]), s[3] - 3), 2, -8), .02, .25)[:int(.6 * SR)]       # the joint gives way: the squeal falls and dies, it never stands on one note
    return drive(mix((hue(size(src(a), -2), r), 0), (hue(src(b), r), -2, 2), (damp(lp(size(src('impact/metal_bang_02'), 0), 300), 1.6, .2), -3), (size(take(BUCKLE, n, r), -9), -3, 25), (lp(cry, 2500), -8, 70), (knocks(r, 1.7, 7), -3, 200), (fade(lp(size(piece('hydraulic/loader_shake_02', r, .7), -7), 1800), .05, .4), -10, r.uniform(300, 700))), 3)


@clip('impacts/settle', 4)                           # wreck comes to rest: a few late creaks and knocks, further and further apart
def _(n, r):
    x = np.zeros(int(2.4 * SR)); t = .05
    while t < 1.9:
        k = r.integers(3); y = damp(hue(size(take(HUGE + PANEL, int(r.integers(20)), r), r.uniform(-8, -4)), r), .3) if k == 2 else size(piece('hydraulic/loader_shake_02', r, r.uniform(.12, .3)), r.uniform(-9, -4)) if k else bend(size(piece('stress/closet_door_01', r, .5), r.uniform(-14, -10)), 1, -4)
        y = level(fade(y, .004, min(.12, len(y) / SR / 2)), -18 - 7 * t + r.uniform(-3, 1)); a = int(t * SR); m = min(len(y), len(x) - a); x[a:a + m] += y[:m]; t += r.uniform(.12, .3) * (1 + 1.2 * t)
    return fade(lp(x, 4500), 0, .3)


