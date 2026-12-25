#!/usr/bin/env python3
"""showcase.py FIGHTS: cuts the showcase from the rendered fights (render.mjs), nothing else in it. Writes showcase/knockbots-v2-showcase.{wav,mp3,json}"""
import json, os, subprocess, sys
import numpy as np, soundfile as sf
src = sys.argv[1]; me = os.path.dirname(os.path.abspath(__file__)) + '/..'; SR = 48000; out = me + '/showcase'; os.makedirs(out, exist_ok=True)
# fight, from, to (seconds; None = its end), name. Each cut waits for a quiet moment just before a blow starts, see the logs.
CUTS = [('earthrise', 20.2, None, 'HALO against ONYX on Earthrise, to the knock-out'), ('sunset_shrine', 20.2, 29.5, 'RONIN against ANUBIS at the Sunset Shrine'), ('ironworks', 34.9, 45.5, 'TITAN against ECHO in the Ironworks'), ('lost_circuit', 29.6, 39.4, 'FROST against BRASS in the Lost Circuit'), ('neon_heights', 42.5, None, 'VOLT against VIPER on Neon Heights, to the knock-out')]
X = int(.45 * SR); y = np.zeros((0, 2)); marks = []
for f, a, b, name in CUTS:
    x, _ = sf.read(f'{src}/{f}.wav'); b = b or len(x) / SR - .6; x = x[int(a * SR):int(b * SR)].copy(); u = np.linspace(0, 1, X)[:, None]; at = max(0, len(y) - X); marks.append(dict(t=round(at / SR + (.1 if at else 0), 2), name=name))
    if len(y): x[:X] *= np.sin(u * np.pi / 2); y[-X:] *= np.cos(u * np.pi / 2); z = np.zeros((at + len(x), 2)); z[:len(y)] += y; z[at:] += x; y = z
    else: x[:2400] *= np.linspace(0, 1, 2400)[:, None]; y = x
y[-SR:] *= np.linspace(1, 0, SR)[:, None] ** 1.5; peak = np.abs(y).max(); y *= min(1, 10 ** (-1.5 / 20) / peak)
w = f'{out}/knockbots-v2-showcase'; sf.write(w + '.wav', y, SR, subtype='PCM_16'); json.dump(marks, open(w + '.json', 'w'), indent=1); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', w + '.wav', '-c:a', 'libmp3lame', '-b:a', '256k', '-metadata', 'title=Knockbots v2 sound', w + '.mp3'], check=True)
t = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', w + '.mp3', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; print(round(len(y) / SR, 1), 's', [l.strip() for l in t[t.rindex('Summary'):].split('\n') if ':' in l and ('I:' in l or 'Peak:' in l)], marks)
