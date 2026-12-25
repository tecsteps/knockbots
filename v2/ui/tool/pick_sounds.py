"""The small sounds of the row of robots on the choice page: four per robot (call, move, own, sulk) the knock on the glass and the blows of a shove -> app/pick/sounds.webm and app/pick/sounds.json {name: [[start, seconds], ...]}
All of them are clips of the fights (audio/mix/clips, audio/design/machines/content/clips), cut short and made equally loud.   python3 tool/pick_sounds.py      needs ffmpeg, numpy"""
import json, os, subprocess, numpy as np
V = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'); OUT = V + '/ui/app/pick/sounds'; SR = 48000
OWN = dict(volt='lid', brass='lid', halo='own'); C = json.load(open(V + '/audio/mix/dist/content.json'))
TAKE = dict(call=('up', 1.0, -19, 1), move=('joint', .45, -23, 2), own=('own', .4, -22, 2), sulk=('down', 1.1, -21, 1))
def find(c):
    for d in ('audio/mix/clips', 'audio/design/machines/content/clips'):
        if os.path.exists(f'{V}/{d}/{c}.flac'): return f'{V}/{d}/{c}.flac'
def read(c, length, level):
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', find(c) or c, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).astype(float); on = np.argmax(np.abs(x) > .02 * np.abs(x).max()); x = x[max(0, on - 96):][:int(length * SR)].copy(); n = min(len(x), int(.12 * SR)); x[-n:] *= np.linspace(1, 0, n) ** 1.5
    w = SR // 10; loud = max(np.sqrt(np.mean(x[i:i + w] ** 2)) for i in range(0, max(1, len(x) - w), w // 2)); g = 10 ** (level / 20) / (loud + 1e-9); return x * min(g, .7 / (np.abs(x).max() + 1e-9))
parts, at, where = [np.zeros(2400)], 2400, {}
def put(name, x): 
    global at
    where.setdefault(name, []).append([round(at / SR, 4), round(len(x) / SR, 3)]); parts.extend([x, np.zeros(4800)]); at += len(x) + 4800
for who in 'volt ronin halo titan viper echo frost anubis brass onyx'.split():
    for name, (slot, length, level, n) in TAKE.items():
        s = f'{who}.{OWN.get(who, "own") if slot == "own" else slot}'; s = s if s in C['sounds'] else who + '.lid'; clips = [c for c in C['sounds'][s]['layers'][0]['clips'] if find(c)]
        for c in clips[:n]: put(f'{who}_{name}', read(c, length, level))
for n in (1, 2, 3): put('glass', read(f'{V}/audio/home/clips/knock_{n}.flac', .3, -21))
# one robot shoves another off the large stage (app/pick/shove.js): a light bump, a heavy blow, and the plates of the one who is hit
for name, key, length, level, n in [('bump', 'impact.contact', .35, -21, 3), ('blow', 'impact.weight', .7, -17, 2)] + [(who + '_clank', 'armour.' + who, .5, -19, 1) for who in 'volt ronin halo titan viper echo frost anubis brass onyx'.split()]:
    for c in [c for l in C['sounds'][key]['layers'] for c in l['clips'] if find(c)][:n]: put(name, read(c, length, level))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-map_metadata', '-1', '-fflags', '+bitexact', '-ac', '1', '-c:a', 'libopus', '-b:a', '56k', '-vbr', 'on', OUT + '.webm'], input=np.concatenate(parts).astype(np.float32).tobytes(), check=True)
json.dump(where, open(OUT + '.json', 'w'), separators=(',', ':')); print(len(where), 'sounds', round(at / SR, 1), 's', os.path.getsize(OUT + '.webm') // 1024, 'KB')
