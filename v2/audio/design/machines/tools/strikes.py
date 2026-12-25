#!/usr/bin/env python3
"""Is the blow the loudest moment of its attack? python strikes.py [../review]   (after render.mjs)

For the six attacks of the 'strikes' scene: loudest millisecond from the start of the attack to 8 ms before the contact frame
(wind-up, drives, weight shift) against the loudest one from the contact frame to 45 ms after it. Exit code 1 below 3 dB."""
import os, sys
import numpy as np, soundfile as sf
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, '../review')); low = 0
B = [(.4, .167, 'jab'), (1.2, .167, 'jab'), (2.1, .3, 'upper'), (3.4, .4, 'boot'), (4.9, .567, 'round'), (6.7, .467, 'sig')]
for r in ('volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx'):
    p = f'{root}/{r}/strikes_v2.wav'
    if not os.path.exists(p): continue
    x, sr = sf.read(p); m = sr // 1000; e = 10 * np.log10((x[:len(x) // m * m].reshape(-1, m) ** 2).mean(1) + 1e-12); q = lambda a, b: e[int(a * 1000):int(b * 1000)]; o = []
    for at, lead, name in B:
        w, c = q(at, at + lead - .008), q(at + lead - .004, at + lead + .045); d = c.max() - w.max(); low += d < 3; o.append(f'{name} {d:+5.1f} dB at {c.argmax() - 4:+3d} ms')
    print(f'{r:8s}', '  '.join(o), f'  idle {np.median(q(0, .38)):.0f}, blow {max(q(a + l, a + l + .04).max() for a, l, _ in B):.0f} dB')
print(f'{low} of the attacks under 3 dB'); sys.exit(low > 0)
