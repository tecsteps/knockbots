"""The table beside the finished set for newly made clips: side.py ANIM SET.json clip ...   (frames, note, planted feet; as anim/tools/report.py writes them, everything else stays)"""
import json, os, sys
out, want = sys.argv[2], sys.argv[3:]
sys.argv = ['own.py', sys.argv[1]]; src = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../own/own.py'); exec(compile(open(src).read().split("if __name__ == '__main__'")[0], src, 'exec'))
import clips, measure as M
d = json.load(open(out))
for n in want:
    c, _ = clips.solved(n); r = d['clips'][n]; new = dict(frames=c.n, note=c.info.get('note', '') or r['note'])
    if r['planted'] is not None: new['planted'] = {q: M.planted(c, q) for q in 'LR'}
    for k, v in new.items():
        if json.loads(json.dumps(v)) != r[k]: print(n, k, r[k], '->', v)
    r.update(new)
json.dump(d, open(out, 'w'), separators=(',', ':'))
