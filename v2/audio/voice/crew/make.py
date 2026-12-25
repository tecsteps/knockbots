"""make.py <out> <robot> [line ...]: cuts the robot's take into its lines and gives them his machine -> <out>/<robot>/<id>.wav and .json. Then: onyx.py <out>/onyx, ship.py <out>, runtime/pack.mjs"""
import json, os, sys, numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/..']
import crew as K, build as X
from body import SR
out, r, *only = sys.argv[1:]; x, sr = sf.read(f'{HERE}/takes/{r}.flac'); assert sr == SR; Q = json.load(open(f'{HERE}/takes/{r}.json')); T = {l['id']: l for l in json.load(open(HERE + '/lines.json'))['robots'][r]['lines']}; C = json.load(open(HERE + '/crew.json'))[r]; O = f'{out}/{r}'; os.makedirs(O, exist_ok=True)
def active(a, b):
    e = K.B.env(x[int(a * SR):int(b * SR)], .004, .03)[::480]
    if len(e) < 3: return []
    on = np.concatenate([[0], (e > np.percentile(e, 98) * .03).astype(int), [0]]); s = []
    for u, v in np.flatnonzero(np.diff(on)).reshape(-1, 2) / 100 + a:
        if s and u - s[-1][1] < .14: s[-1][1] = v
        elif v - u > .05: s.append([u, v])
    return s
def meta(id, z, ph, wo, lead):
    q = lambda v: round(float(v), 3); json.dump(dict(id=id, lead=q(lead), voice=q(ph[-1][1] - lead), seconds=q(len(z) / SR), beats=[q(a - lead) for a, b in ph], words=[[w, q(a), q(b)] for w, a, b in wo]), open(f'{O}/{id}.json', 'w'))
for id, a, b in Q['cues']:
    w = Q['words'].get(id)
    if only and id not in only or not w or id not in T: continue
    # a direction that was read aloud is cut off: only the run of words that is the line
    _, _, i, j = min((X.errors(T[id]['text'], [q[0] for q in w[i:j]]), i - j, i, j) for i in range(len(w)) for j in range(i + 1, len(w) + 1)); y = x.copy()
    if i: y[:int((w[i - 1][2] + .4 * (w[i][1] - w[i - 1][2])) * SR)] = 0
    if j < len(w): y[int((w[j - 1][2] + .5 * (w[j][1] - w[j - 1][2])) * SR):] = 0
    w = [list(q) for q in w[i:j]]
    if not i and r == 'viper' and w[0][1] > a - .2: on = [q for q in active(max(0, a - .35), w[0][1]) if q[1] > w[0][1] - .5]; w[0][1] = min(w[0][1], on[0][0] + .1) if on else w[0][1] # the "shh" before the first word
    y, ph, wo = K.lay(y, w); l = dict(C.get('lines', {}).get(id, {})); l = {'lead': .03, **l} if T[id]['event'] == 'fightHurt' else l; z, ph, wo, lead = K.speak(y, ph, wo, C, l, sum(map(ord, id))); sf.write(f'{O}/{id}.wav', z.astype('f4'), SR, subtype='PCM_16'); meta(id, z, ph, wo, lead); print(id, round(ph[-1][1] - lead, 2), flush=True)
