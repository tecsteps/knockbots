"""Early morning, the sun still low on the left, over a wet forest: radiance for any direction (engine axes), for the picture of the dome and for the light of the bake."""
import numpy as np
SUN = np.array((-.80, .50, .24)); SUN = SUN / np.linalg.norm(SUN)
PEAK = 3.0


def radiance(d):
    d = np.asarray(d, 'f4'); y = np.clip(d[..., 1], 0, 1)[..., None]; c = np.clip(d @ SUN, -1, 1)[..., None]; az = np.arctan2(d[..., 0], -d[..., 2])[..., None]; mixf = lambda a, b, t: np.asarray(a, 'f4') + (np.asarray(b, 'f4') - np.asarray(a, 'f4')) * t; st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    col = mixf((.86, .93, .84), (.66, .84, .88), st(0, .16, y)); col = mixf(col, (.30, .55, .80), st(.12, .55, y)); col = mixf(col, (.15, .34, .66), st(.45, 1, y)); w = np.exp(-((az + .45) / .7) ** 2) * np.exp(-y / .20)      # the haze is warmest on the left
    return col + w * np.array((.42, .30, .10), 'f4') + np.array((1.5, 1.2, .8), 'f4') * np.exp((c - 1) * 16)


def dome(n=512, m=256): v = ((np.arange(m) + .5) / m) ** 2 * np.pi / 2; a = ((np.arange(n) + .5) / n) * 2 * np.pi - np.pi; A, E = np.meshgrid(a, v); return radiance(np.stack([np.sin(A) * np.cos(E), np.sin(E), -np.cos(A) * np.cos(E)], -1))
def equirect(n=512): m = n // 2; e = ((np.arange(m) + .5) / m - .5) * np.pi; a = ((np.arange(n) + .5) / n) * 2 * np.pi - np.pi; A, E = np.meshgrid(a, e); c = radiance(np.stack([np.sin(A) * np.cos(E), np.sin(E), -np.cos(A) * np.cos(E)], -1)); c[E < 0] = (.055, .080, .040); return c
