"""Global build quality. Builders read Q, so one build function yields both the
high-poly bake source and the game mesh:

    with quality('high'): hi = build(rig)
    with quality('game'): lo = build(rig)
"""
from contextlib import contextmanager


class Quality:
    name = 'high'
    turn = 7.0         # max normal change per segment, degrees
    span = 0.035       # max segment length, metres
    bevel_seg = 3      # segments per profile fillet
    grooves = True     # panel grooves and recess steps
    small = 0.0        # parts whose size is below this (m) are skipped; they are baked
    radial = 1.0       # multiplier for round-part segment counts

PRESETS = {
    'high': dict(turn=7.0, span=0.035, bevel_seg=3, grooves=True, small=0.0, radial=1.0),
    'game': dict(turn=24.0, span=0.16, bevel_seg=1, grooves=False, small=0.016, radial=0.42),
    'draft': dict(turn=14.0, span=0.07, bevel_seg=2, grooves=True, small=0.0, radial=0.6),
}
Q = Quality()


def set_quality(name, **over):
    Q.name = name
    for k, v in {**PRESETS[name], **over}.items():
        setattr(Q, k, v)


@contextmanager
def quality(name, **over):
    old = {k: getattr(Q, k) for k in ('name', *PRESETS['high'])}
    set_quality(name, **over)
    try:
        yield Q
    finally:
        for k, v in old.items():
            setattr(Q, k, v)


def segs(radius, lo=8, hi=96):
    """Round-part segment count for a radius in metres."""
    n = (18 + radius * 420) * Q.radial
    return int(max(lo if Q.radial >= 1 else max(6, lo * .75), min(hi, round(n / 2) * 2)))
