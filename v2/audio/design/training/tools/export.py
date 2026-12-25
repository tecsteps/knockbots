#!/usr/bin/env python3
"""Rendered parts -> clips (FLAC) and the definition in the runtime's music format.   usage: export.py RENDER_DIR WORK_DIR"""
import json, os, sys, shutil, numpy as np, soundfile as sf
src, work = sys.argv[1:3]; me = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); I = json.load(open(src + '/info.json')); SR = 48000
shutil.rmtree(work + '/clips', ignore_errors=True); os.makedirs(work + '/clips/music/training'); os.makedirs(me + '/content/music', exist_ok=True); r = np.random.default_rng(1); seen = {}
def clip(name):
    x = sf.read(f'{src}/{name}.wav')[0]; e = np.abs(x).max(1); q = np.where(e > 10 ** (-(66 if name[-2:].isdigit() else 58) / 20))[0]; n = min(len(x), (q[-1] if len(q) else 480) + 2400); x = x[:n].copy(); x[-960:] *= np.linspace(1, 0, 960)[:, None]
    p = 'music/training/' + name; sf.write(f'{work}/clips/{p}.flac', np.clip(x + (r.random(x.shape) - r.random(x.shape)) / 32768, -1, 1), SR, subtype='PCM_16'); return p
on = lambda p: dict(param=p, curve=[[0, -60], [1, 0]]); n = I['bars'] // 4; stems = {s: [clip(f'{s}_{i:02d}') for i in range(n)] for s in ('bass', 'kit', 'chords', 'tune', 'thrash')}
d = dict(note=f"Zu Diensten. {I['bpm']} bpm, {I['bars']} bars; the second time round has another order, other jokes and two sections of its own: {sum(map(len, I['orders'])) * I['length']:.0f} s before it repeats", gain=0, length=round(I['length'], 6), loopFrom=0, stems=stems, beat=round(I['beat'], 7),
    by=dict(bass=on('legs'), kit=on('arm_R'), chords=on('arm_L'), tune=on('head'), thrash=on('thrash')), switch=dict(bass=1, kit=1, chords=1, tune=1, thrash=4),
    pre=I['pre'], enter=[0, 2, 4, 6, 16, 12, 10, 14],
    repair=dict(length=round(I['length'], 6), loopFrom=0, stems={s: [clip('repair_' + s)] for s in ('bass', 'kit', 'chords', 'tune', 'wrong')}, by=dict(bass=[on('legs'), on('hush')], kit=[on('arm_R'), on('hush')], chords=[on('arm_L'), on('hush')], tune=[on('head'), on('order'), on('hush')], wrong=[on('head'), dict(param='order', curve=[[0, 0], [1, -60]]), on('hush')])),
    orders=I['orders'], alt=dict(tune={str(i): clip(f'alt_{i:02d}') for i in I['alt']}, kit={str(i): None for i in I['quiet']}),
    cues={k: [dict(clip=clip(c), beats=b, **(dict(gain=-5) if c == 'lonely_3' else {})) for c, b in l] for k, l in I['cues'].items()})
json.dump(d, open(me + '/content/music/training.json', 'w'), indent=1); K = lambda k, **o: dict(kbps=k, **o)
rules = {'music/*': dict(level=False, trim=False, channels=2, kbps=46), 'music/training/bass*': K(42, channels=1), 'music/training/kit*': K(34), 'music/training/chords*': K(30), 'music/training/thrash*': K(40), 'music/training/repair*': K(28), 'music/training/repair_tune': K(42), 'music/training/repair_wrong': K(36), 'music/training/repair_bass': K(40, channels=1), **{f'music/training/{k}*': K(34) for k in ('oops', 'ready', 'small')}, 'music/training/lonely*': K(36, channels=1)}
json.dump(rules, open(me + '/content/clips.json', 'w'), indent=1); print('ok', len(os.listdir(work + '/clips/music/training')))
