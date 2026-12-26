"""ship.py <folder of finished lines>: one folder per robot (<id>.wav, <id>.json with lead, voice, beats, words, level) -> ../clips/<robot>_<id>.webm and ../clips/crew.json, which the fight reads.
The texts, events and rivals are in lines.json. A line that is not in the folder keeps the clip it has; without one it is left out."""
import json, os, re, subprocess, sys, numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/..'); import volt as V
D = HERE + '/../clips'; T = json.load(open(HERE + '/lines.json'))['robots']; OFF = dict(fightStart=.35, fightHurt=.35, fightPart=.55, fightLow=.4, fightWon=.3, fightLost=.4); lines, clips = [], []; C = json.load(open(D + '/crew.json')); OLD = {c['id']: (l, c) for l, c in zip(C['lines'], C['clips']) if os.path.exists(D + '/' + c['file'])}
def level(z): e = np.array([np.sqrt(np.mean(z[i:i + 960] ** 2)) for i in range(0, len(z), 960)]); return ''.join(str(int(round(9 * a))) for a in np.clip((20 * np.log10(e + 1e-9) + 46) / 34, 0, 1))
for who, r in T.items():
    for l in r['lines']:
        p = f'{sys.argv[1]}/{who}/{l["id"]}'
        if not os.path.exists(p + '.wav'):
            if f'{who}_{l["id"]}' in OLD: a, b = OLD[f'{who}_{l["id"]}']; lines.append(a); clips.append({k: v for k, v in b.items() if k != 'fit'})
            else: print('no recording:', who, l['id'])
            continue
        z, sr = sf.read(p + '.wav'); assert sr == 48000; m = json.load(open(p + '.json')) if os.path.exists(p + '.json') else dict(lead=0., voice=round(len(z) / sr - .2, 3), beats=[0.], words=[]); id = f'{who}_{l["id"]}'; f = f'{D}/{id}.webm'; g = 0.
        for _ in range(5):
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p + '.wav', '-af', f'volume={g}dB', '-map_metadata', '-1', '-fflags', '+bitexact', '-ac', '1', '-c:a', 'libopus', '-b:a', '48k', '-vbr', 'on', '-application', 'audio', f], check=True); x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ar', '48000', '-'], capture_output=True, check=True).stdout, np.float32).astype(float); tp = V.tp(x)
            if tp <= -1.55: break
            g -= tp + 1.7
        lines.append({k: v for k, v in dict(id=id, who=who, group=l.get('group', 'practice' if l['event'].startswith('practice') else 'fight'), kind=l.get('kind', 'line'), cue=dict(event=l['event'], offset=l.get('offset', OFF.get(l['event'], .35 if l['event'].startswith('practice') else .3))), vs=l.get('vs'), move=l.get('move')).items() if v is not None})
        clips.append(dict(id=id, take=1, file=f'{id}.webm', load='fight', lead=m['lead'], length=m['voice'], seconds=round(len(x) / 48000, 3), beats=m['beats'], words=m['words'], level=level(x), sub=l['text'], lufs=round(V.loud(x), 1), peak=round(tp, 1), bytes=os.path.getsize(f)))
have = {c['file'] for c in clips}
for f in os.listdir(D):
    if re.match(r'(' + '|'.join(T) + r')_\w+\.webm$', f) and f not in have: os.remove(f'{D}/{f}')
json.dump(dict(format=1, levelHz=50, lines=lines, clips=clips), open(D + '/crew.json', 'w'), ensure_ascii=False, separators=(',', ':')); print(len(clips), 'clips', sum(c['bytes'] for c in clips), 'bytes', 'loudest peak', max(c['peak'] for c in clips))
