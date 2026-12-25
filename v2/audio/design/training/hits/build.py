"""Packs the training room's hit and machine sounds: hits.bin + hits.json (Opus/WebM slices). Only recordings of the library and of the impacts/machines tracks.
   python3 build.py OUT_DIR"""
import sys, glob, json, subprocess, os, concurrent.futures as cf
import numpy as np
A = os.path.abspath(os.path.dirname(__file__) + '/../../..'); L, I, M = A + '/library/', A + '/design/impacts/content/clips/', A + '/design/machines/content/clips/volt/'
SR = 48000
# family: (patterns, longest second, level of the loudest 40 ms in dB, most takes)
F = {
 'fist_light': ([I+'impacts/contact/light*'], .5, -15, 7), 'fist_hard': ([I+'impacts/contact/hard*'], .6, -13, 7), 'sole': ([I+'impacts/contact/sole*'], .6, -13, 7), 'weight': ([I+'impacts/weight*'], .7, -14, 7),
 'tin': ([L+'impact/oil_tank_parts*'], 1.2, -14, 8), 'tin_big': ([L+'impact/barrel_hit*'], 1.0, -14, 8), 'head': ([L+'impact/box_hit*', L+'impact/pan*', L+'impact/pot_dull*'], .45, -15, 7), 'boom': ([L+'impact/thump_low*'], .6, -12, 10), 'car': ([L+'impact/car_door*', L+'impact/tank_machine*'], .7, -13, 8), 'ring': ([L+'impact/lid_ring*'], .9, -20, 4),
 'crunch': ([L+'tear/can_crunch*'], .5, -17, 9), 'floor': ([L+'impact/on_concrete*'], .6, -14, 8), 'slam': ([I+'floors/ironworks/slam*'], 1.5, -11, 5), 'thud': ([L+'impact/hollow_thud*'], .7, -13, 4),
 'bits': ([L+'debris/light_rattle*', L+'debris/toolbox*', L+'debris/machine_rattle*'], .38, -22, 6), 'part': ([L+'debris/part_fall*', L+'impact/hollow_thud*', L+'impact/box_hit*', L+'impact/clank_0*'], .4, -17, 12), 'shear': ([I+'impacts/shear/small*'], .8, -15, 5), 'scrap': ([L+'debris/scrap_rattle*', L+'debris/scrap_rummage*'], .9, -17, 4),
 'snap': ([M+'latch*'], .5, -14, 5), 'lock': ([L+'mechanism/lock_0*'], .35, -20, 8), 'pop': ([L+'impact/sheet_hit*'], .5, -17, 7), 'spring': ([L+'spring/scissor_spring*'], .8, -20, 5), 'bell': ([L+'spring/bell_rattle*'], .83, -20, 1),
 'anvil': ([L+'anvil/horn_01', L+'anvil/back_0*', L+'anvil/plate_16mm_01'], 1.3, -17, 4), 'pot': ([L+'debris/pots*'], .4, -15, 5), 'click': ([L+'ratchet/wrench_click*'], .3, -20, 9), 'wobble': ([L+'stress/flexatone_0[23]*'], 1.2, -22, 2), 'squeak': ([L+'stress/rusty_squeak_01', L+'stress/metal_squeak*'], .8, -23, 3), 'spark': ([L+'electric/crackle*', L+'electric/spark_ignition*'], .7, -20, 6),
 'servo': ([L+'servo/lens_focus*'], .7, -25, 10), 'toy': ([L+'servo/toy_drill*'], .8, -23, 1), 'wall': ([L+'impact/sheet_hit*', L+'impact/car_hood*'], .9, -15, 6),
 'v_arm': ([M+'effort*'], .9, -19, 5), 'v_swing': ([M+'air_[0-9]*'], .6, -20, 4), 'v_leg': ([M+'air_leg*'], .8, -19, 3), 'v_step': ([M+'step*'], .7, -19, 5), 'v_jump': ([M+'jump*'], .8, -18, 3), 'v_land': ([M+'land*'], 1.0, -15, 3), 'v_joint': ([M+'joint*'], .5, -23, 4), 'v_heavy': ([M+'heave*'], .9, -17, 3),
 'grab': ([I+'impacts/grab*'], .6, -15, 4), 'guard': ([I+'impacts/guard_[0-9]*'], .5, -18, 5), 'charge': ([I+'robots/volt/charge*'], 1.4, -18, 3), 'arcs': ([I+'impacts/arcs*'], .7, -18, 5),
}
KEEP = {'v_arm', 'v_swing', 'v_leg', 'v_jump', 'v_heavy', 'charge'}   # these swell: never cut to an onset
def one(job):
    fam, f, longest, level = job
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).copy()
    x -= x.mean(); h = 240; e = np.sqrt(np.convolve(x * x, np.ones(h) / h, 'same')) + 1e-9
    if fam not in KEEP: # begins at the hit itself, two milliseconds early
        top = e.argmax(); i = top
        while i > 0 and e[i] > e[top] * .12: i -= 24
        x = x[max(0, i + h // 2 - 96):]
    x = x[:int(longest * SR)].copy(); n = min(len(x), int(.09 * SR)); x[-n:] *= np.cos(np.linspace(0, np.pi / 2, n)) ** 2; x[:48] *= np.linspace(0, 1, 48)
    w = int(.04 * SR); r = np.sqrt(np.convolve(x * x, np.ones(w) / w, 'same').max()); g = 10 ** (level / 20) / r; x = x * g; p = np.abs(x).max()
    if p > .84: x = np.tanh(x / p * min(p / .84, 1.6)) / np.tanh(min(p / .84, 1.6)) * .84   # a rounded tip instead of a quieter blow
    y = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libopus', '-b:a', '72k', '-f', 'webm', '-'], input=x.astype(np.float32).tobytes(), capture_output=True, check=True).stdout
    return fam, os.path.relpath(f, A), y
jobs = []
for fam, (pats, longest, level, most) in F.items():
    fs = sorted(sum((glob.glob(p + '.flac') for p in pats), [])); assert fs, fam
    if len(fs) > most: fs = [fs[int(i * len(fs) / most)] for i in range(most)]
    jobs += [(fam, f, longest, level) for f in fs]
out, d, src = bytearray(), {}, {}
with cf.ThreadPoolExecutor(4) as ex:
    for fam, f, y in ex.map(one, jobs): d.setdefault(fam, []).append([len(out), len(y)]); src.setdefault(fam, []).append(f); out += y
o = sys.argv[1]; os.makedirs(o, exist_ok=True); open(o + '/hits.bin', 'wb').write(out); json.dump(d, open(o + '/hits.json', 'w')); json.dump(src, open(os.path.dirname(os.path.abspath(__file__)) + '/made-from.json', 'w'), indent=1)
print(len(jobs), 'takes', len(out) // 1024, 'KB', {k: len(v) for k, v in d.items()})
