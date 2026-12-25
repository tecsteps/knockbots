#!/usr/bin/env python3
"""Labelled review WAVs and sheets. usage: review.py MIX ENDINGS V1_DIR REF_DIR RUNTIME_OUT REVIEW_DIR [piece ...]
Everything is brought to -18 LUFS so that loudness does not decide the comparison."""
import os, subprocess, sys, glob
import numpy as np, soundfile as sf, pyloudnorm
from pieces import PIECES
mix, end, v1, ref, rt, out = sys.argv[1:7]; SR = 48000; here = os.path.dirname(os.path.abspath(__file__)); os.makedirs(out, exist_ok=True)
only = sys.argv[7:] or list(PIECES)
def rd(f, a=0, n=None): x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a), *(['-t', str(n)] if n else []), '-i', f, '-ac', '2', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4').reshape(-1, 2).copy(); z = min(len(x) // 4, 4800); x[-z:] *= np.linspace(1, 0, z)[:, None]; return x
def wr(n, x): L = pyloudnorm.Meter(SR).integrated_loudness(x); g = min(10 ** ((-18 - L) / 20), .89 / np.abs(x).max()); f = f'{out}/{n}.wav'; sf.write(f, x * g, SR, 'PCM_16'); return f
def loop(f, s, e, p, b): x = sf.read(f)[0]; ag = sum(np.load(q) for q in glob.glob(f'{mix}/{p}.*.again.npy')); k = 4800; ag[-k:] *= np.linspace(1, 0, k)[:, None]; r = x[int(4 * b * SR):int((4 * b + e) * SR) + k].copy(); r[:len(ag) - k] = ag[:-k][:len(r)]; y = np.concatenate([x[-int(s * SR):], r]); y[-4800:] *= np.linspace(1, 0, 4800)[:, None]; return y     # exactly the samples of the loop point
REF = dict(neon_heights=None, sunset_shrine=('taiko_ensemble', 'taiko.oga', 0, 20), ironworks=('beethoven_orchestra', 'symphony.opus', 60, 20), earthrise=('beethoven_orchestra', 'symphony.opus', 60, 20), lost_circuit=('grieg_strings', 'praeludium.mp3', 20, 20), menu=('grieg_strings', 'praeludium.mp3', 0, 20), select=None)
for p, (_, bpm, bars) in PIECES.items():
    if p not in only: continue
    [os.remove(f) for f in glob.glob(f'{out}/{p}__*')]
    bar = 240 / bpm; rows = []; a = lambda b: b * bar; stems = sorted(glob.glob(f'{mix}/{p}.*.wav')); three = len(stems) > 1
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{mix}/{p}.wav', '-c:a', 'libopus', '-b:a', '128k', f'{out}/{p}__0_new_whole_loop.webm'], check=True)   # full length, compressed
    rows.append(('main theme, all layers', wr(f'{p}__1_new_theme', rd(f'{mix}/{p}.wav', a(dict(menu=35, select=16).get(p, 12)), a(12)))))
    rows.append(('climax, end of the loop and its start again', wr(f'{p}__2_new_climax_and_loop_point', loop(f'{mix}/{p}.wav', a(8), a(6), p, bar))))
    if three:
        b, f, g = [rd(f'{mix}/{p}.{k}.wav', 0) for k in ('base', 'fight', 'final')]; q = lambda x, s, e: x[int(a(s) * SR):int(a(e) * SR)]
        rows.append(('layers: 2 bars calm, 4 fight, 4 final round', wr(f'{p}__3_new_layers_calm_fight_final', np.concatenate([q(b, 18, 20), q(b + f, 20, 24), q(b + f + g, 24, 28)]))))
        gap = np.zeros((int(.6 * SR), 2), 'f4'); rows.append(('endings: win, loss, draw', wr(f'{p}__4_new_endings_win_loss_draw', np.concatenate([y for k in ('win', 'lose', 'draw') for y in (rd(f'{end}/{p}_{k}.wav'), gap)]))))
        if os.path.exists(f'{rt}/{p}.music.wav'): rows.append(('runtime, music bus: final round comes in, KO, win', wr(f'{p}__5_new_in_a_fight_music_only', rd(f'{rt}/{p}.music.wav', 22, 32))))
        if os.path.exists(f'{rt}/{p}.wav'): rows.append(('the same fight with impacts, machines and ambience', wr(f'{p}__6_new_in_a_fight_with_everything', rd(f'{rt}/{p}.wav', 22, 32))))
    o = p if p != 'select' else 'menu'; rows.append(('v1 equivalent' + (' (v1 has no own select music)' if p == 'select' else ''), wr(f'{p}__8_v1', rd(f'{v1}/v1_{o}.wav', 2, 20))))
    if REF[p]: n, f, s, d = REF[p]; rows.append((f'real recording: {n}', wr(f'{p}__9_real_{n}', rd(f'{ref}/{f}', s, d))))
    subprocess.run([sys.executable, f'{here}/sheet.py', f'{out}/{p}__sheet.png', *[f'{l}={f}' for l, f in rows]], check=True); print(p, len(rows), flush=True)
