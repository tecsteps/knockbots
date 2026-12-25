"""The evening sky as numbers: radiance for any direction (engine axes). Used for the picture of the dome and for the light of the bake."""
import numpy as np
SUN = np.array((-.850, .262, -.455)); SUN = SUN / np.linalg.norm(SUN)
GAP = (-.235, .085)                              # its place: angle from straight ahead, height
PEAK = 6.0                                       # the brightest value the dome picture can hold


def radiance(d):
    """d (..., 3), unit. Without the disc of the sun, which is the key light."""
    d = np.asarray(d, 'f4'); y = np.clip(d[..., 1], 0, 1)[..., None]; az = np.arctan2(d[..., 0], -d[..., 2]); sa = np.arctan2(SUN[0], -SUN[2]); side = (.5 + .5 * np.cos(az - sa))[..., None]; c = np.clip(d @ SUN, -1, 1)[..., None]
    mixf = lambda a, b, t: np.asarray(a, 'f4') + (np.asarray(b, 'f4') - np.asarray(a, 'f4')) * t; st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    hor = mixf((.50, .30, .40), (2.15, .92, .30), side ** 2.2); low = mixf((.42, .26, .44), (1.10, .46, .34), side ** 1.6); mid = mixf((.20, .19, .43), (.46, .30, .45), side); top = np.array((.115, .150, .37), 'f4')
    col = mixf(hor, low, st(.0, .13, y)); col = mixf(col, mid, st(.08, .38, y)); col = mixf(col, top, st(.30, .95, y))
    gap = np.exp(-(((az - GAP[0]) / .20) ** 2 + ((d[..., 1] - GAP[1]) / .045) ** 2)[..., None])      # a gap in the clouds over the far shore: the one bright place of the picture
    halo = np.exp(-(((az - GAP[0]) / .55) ** 2 + ((d[..., 1] - .05) / .16) ** 2)[..., None])
    return col * np.array((.86, .90, 1.0), 'f4') + gap * np.array((4.2, 2.35, .85), 'f4') + halo * np.array((.62, .27, .07), 'f4') + np.array((2.6, 1.25, .42), 'f4') * np.exp((c - 1) * 38) + np.array((.75, .30, .10), 'f4') * np.exp((c - 1) * 7)


def dome(n=512, m=256):
    """Picture for the sky dome: u once round, v = sqrt of the height over the horizon in quarter turns, so the horizon has most rows."""
    v = ((np.arange(m) + .5) / m) ** 2 * np.pi / 2; a = ((np.arange(n) + .5) / n) * 2 * np.pi - np.pi; A, E = np.meshgrid(a, v); return radiance(np.stack([np.sin(A) * np.cos(E), np.sin(E), -np.cos(A) * np.cos(E)], -1))


def equirect(n=512):
    """World picture for Cycles, row 0 = straight down; the lower half is dark ground."""
    m = n // 2; e = ((np.arange(m) + .5) / m - .5) * np.pi; a = ((np.arange(n) + .5) / n) * 2 * np.pi - np.pi; A, E = np.meshgrid(a, e); c = radiance(np.stack([np.sin(A) * np.cos(E), np.sin(E), -np.cos(A) * np.cos(E)], -1)); c[E < 0] = (.10, .075, .085); return c
