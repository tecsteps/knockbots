"""Light on the road, how much of the sun arrives: a calm half shade where the fighters stand, a few strong patches of sun behind and beside them, darker towards the edges of the picture.
Painted, not baked: a hard leaf pattern under a moving camera flickers, and a bright lane behind bright robots raises the flash count."""
import numpy as np
SUN = ((2.6, -4.3, 4.0, 1.5), (-7.4, -3.2, 2.5, 1.7), (5.6, 3.7, 2.6, 1.4), (-4.9, 3.0, 1.9, .9))      # x, z, half width, half depth in metres
LANE, SHADE, EDGE = .40, .20, .09


def floor(n, x0, x1, z0, z1):
    """n x n, first row = z0 (the edge to the lake)."""
    z, x = (np.mgrid[0:n, 0:n] + .5) / n; x, z = x0 + (x1 - x0) * x, z0 + (z1 - z0) * z; r = np.random.default_rng(31); w = sum(a * np.sin(x * fx * k + z * fz * k + p) for a, k, fx, fz, p in zip((.10, .08, .07, .06, .05), (.9, 1.3, 2.0, 3.1, 4.4), r.uniform(-1, 1, 5), r.uniform(-1.2, 1.2, 5), r.uniform(0, 6, 5)))
    s = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
    v = SHADE + (EDGE - SHADE) * s(5, 9, np.abs(x) + .8 * w); v = v + (LANE - v) * (1 - s(.7, 1.9, np.abs(z - .1) + .8 * w)); sun = np.zeros((n, n))
    for cx, cz, rx, rz in SUN: sun = np.maximum(sun, 1 - s(.72, 1.14, np.hypot((x - cx) / rx, (z - cz) / rz) + w))
    return v + (1 - v) * sun
