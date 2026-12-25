"""Combat timing, copied from the shipped engine (fight.cpp moves[], Action enum).
tests/test_moves.py compares this table with the source. 60 ticks per second;
frame numbers exclude hit stop. Contact can happen in frames startup ..
startup+active-1, counted from 0 at the first tick of the action."""

ACTION = dict(idle=0, walk=1, air=2, duck=3, block=4, jab=5, boot=6, throw=7, low=8, sweep=9, dive=10,
              hit=11, thrown=12, ko=13, win=14, upper=15, signature=16, airjab=26, roundhouse=27,
              headbutt=28, backfist=29, tripped=30)

FIGHTERS = ('volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx')
SIGNATURES = ('circuit_breaker', 'crimson_arc', 'ascension', 'aftershock', 'sidewinder', 'rebound',
              'cold_snap', 'gravity_well', 'boiler_punch', 'rift_claw')

# action: (startup, active, duration, damage, stun, reach m, push m/tick, height, reaction)
MOVES = {
    5: (5, 4, 21, 6, 11, 1.53, .111, 'high', 'flinch'),
    6: (12, 6, 36, 14, 19, 1.89, .38, 'high', 'flinch'),
    7: (7, 5, 37, 20, 32, 1.36, .55, 'mid', 'flinch'),
    8: (5, 4, 22, 5, 11, 1.42, .112, 'mid', 'flinch'),
    9: (13, 5, 37, 12, 36, 1.75, .48, 'low', 'trip'),
    10: (13, 9, 30, 11, 16, 1.61, .26, 'mid', 'flinch'),
    15: (9, 6, 34, 13, 21, 1.32, .27, 'mid', 'flinch'),
    16: (10, 6, 36, 16, 24, 1.51, .7, 'mid', 'flinch'),       # volt
    17: (14, 20, 46, 15, 19, 5.65, .46, 'mid', 'flinch'),     # ronin
    18: (9, 12, 43, 17, 27, 1.35, .4, 'mid', 'flinch'),       # halo
    19: (22, 18, 55, 16, 24, 4.65, .56, 'low', 'flinch'),     # titan
    20: (8, 10, 37, 14, 23, 1.39, .38, 'low', 'flinch'),      # viper
    21: (12, 9, 38, 17, 21, 1.72, .45, 'mid', 'flinch'),      # echo
    22: (13, 19, 45, 12, 29, 5.1, .08, 'mid', 'flinch'),      # frost
    23: (14, 5, 39, 14, 29, 2.77, -.32, 'mid', 'flinch'),     # anubis
    24: (18, 5, 48, 23, 29, 1.88, .84, 'mid', 'flinch'),      # brass
    25: (11, 8, 42, 19, 26, 1.46, .63, 'mid', 'flinch'),      # onyx
    26: (11, 9, 27, 8, 15, 1.41, .18, 'mid', 'flinch'),
    27: (17, 5, 46, 18, 23, 1.98, .52, 'high', 'flinch'),
    28: (12, 4, 36, 12, 16, 1.34, .35, 'high', 'flinch'),
    29: (14, 4, 39, 15, 17, 1.76, .36, 'high', 'flinch'),
}


def timing(action, fighter=None):
    """(startup, active, duration) for an action name; 'signature' needs fighter."""
    i = 16 + FIGHTERS.index(fighter) if action == 'signature' else ACTION[action]
    return MOVES[i][:3]


# Clips of a decision (art/anim/choice.sh): start, active, frames, counted from the frame at which the clip begins
CHOICES = dict(cold_near=(13, 19, 45), gravity_push=(14, 5, 39), rift_second=(9, 5, 34), gravity_hold=None)


def clip_timing(name):
    """Timing for a clip name of CONTRACT.md section 8 ('jab_L', 'sig_ascension').
    None for clips that are not attacks."""
    if name.startswith('sig_') and name[4:] in CHOICES:
        return CHOICES[name[4:]]
    if name.startswith('sig_'):
        return MOVES[16 + SIGNATURES.index(name[4:])][:3]
    base = name[:-2] if name.endswith(('_L', '_R')) else name
    return MOVES[ACTION[base]][:3] if ACTION.get(base) in MOVES else None


# clips whose length the engine fixes although they are not attacks
LENGTH = dict(throw_lift=41, thrown=44, tripped=36)
