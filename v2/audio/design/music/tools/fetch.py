#!/usr/bin/env python3
"""Fetch the CC0 instrument samples named in instruments.txt from GitHub.
Pinned to the commits in sources.json when it exists, else to HEAD. Every file is checked
against its git blob hash; a repository whose LICENSE is not CC0 1.0 is refused.
Writes sources.json: url, author, licence evidence, date, sha256 per file.

usage: python3 -I fetch.py WORKDIR [--list]
"""
import concurrent.futures as cf, datetime, hashlib, json, os, re, sys, time, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); UA = {'User-Agent': 'Mozilla/5.0 (compatible; sample-fetch/1.0)'}
def get(u):
    for a in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
        except Exception as e: print('retry', u, e, flush=True); time.sleep(8 * (a + 1))
    raise SystemExit('failed ' + u)
work, only = sys.argv[1], '--list' in sys.argv; os.makedirs(work, exist_ok=True)
sj = os.path.join(HERE, '..', 'sources.json'); old = json.load(open(sj)) if os.path.exists(sj) else {'repos': {}, 'files': []}
known = {(f['repo'], f['path']): f for f in old['files']}; repos, jobs = {}, []
# who recorded what, from the readme, manual or commits of each repository; everything else is by Karoryfer Samples
AUTHOR = {'sgossner/VCSL': 'Versilian Studios (Sam Gossner)', 'sgossner/VSCO-2-CE': 'Versilian Studios (Sam Gossner)', 'freepats/electric-guitar-FSBS-dist1': 'FreePats project', 'sfzinstruments/virtuosity_drums': 'Versilian Studios with Virtuosity Musical Instruments, drummer Austin McMahon', 'sfzinstruments/legato_vocal_tutorial': 'Karoryfer Samples (vowel from the Hadzi-Fia library), D. Smolken', 'sfzinstruments/Osiris_Piano': 'Versilian Studios and Karoryfer Lecolds'}
NOTE = 'The LICENSE file of each repository (evidence_file, the full CC0 1.0 text at the commit used) governs. Some readmes also say "royalty-free"; that describes the same recordings and adds no condition.'
for l in open(os.path.join(HERE, 'instruments.txt')):
    if l[0] == '#' or not l.strip(): continue
    repo, inst, pat = [x.strip() for x in l.split('|', 2)]
    if repo not in repos:
        d = os.path.join(work, repo.replace('/', '__')); os.makedirs(d, exist_ok=True); t = os.path.join(d, 'tree.json')
        if not os.path.exists(t):
            c = old['repos'].get(repo, {}).get('commit') or json.loads(get(f'https://api.github.com/repos/{repo}/commits/HEAD'))['sha']
            j = json.loads(get(f'https://api.github.com/repos/{repo}/git/trees/{c}?recursive=1')); assert not j.get('truncated'); j['commit'] = c; json.dump(j, open(t, 'w'))
        j = json.load(open(t)); lic = [x['path'] for x in j['tree'] if x['path'].lower() in ('license', 'license.txt', 'license.md')][0]
        url = f'https://raw.githubusercontent.com/{repo}/{j["commit"]}/{lic}'; text = get(url).decode()
        if 'CC0 1.0 Universal' not in text: raise SystemExit(repo + ': LICENSE is not CC0')
        os.makedirs(os.path.join(HERE, '..', 'licences'), exist_ok=True); lf = f'licences/{repo.replace("/", "__")}.txt'; open(os.path.join(HERE, '..', lf), 'w').write(text)
        repos[repo] = (j, d, dict(commit=j['commit'], licence='CC0-1.0', evidence_url=url, evidence_file=lf, author=AUTHOR.get(repo, 'Karoryfer Samples'), page=f'https://github.com/{repo}'))
    j, d, _ = repos[repo]; hits = [x for x in j['tree'] if x['type'] == 'blob' and x['path'].lower().endswith(('.wav', '.flac')) and re.search(pat, x['path'])]
    print(f'{len(hits):4d} {sum(x["size"] for x in hits) / 1e6:7.1f} MB {inst}', flush=True); jobs += [(repo, inst, x) for x in hits]
print(len(jobs), 'files', sum(x['size'] for _, _, x in jobs) // 10**6, 'MB')
if only: sys.exit()
def one(job):
    repo, inst, x = job; j, d, _ = repos[repo]; f = os.path.join(d, x['sha'] + os.path.splitext(x['path'])[1].lower()); u = f'https://raw.githubusercontent.com/{repo}/{j["commit"]}/' + urllib.parse.quote(x['path'])
    if not os.path.exists(f):
        b = get(u)
        if hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest() != x['sha']: raise SystemExit('hash mismatch ' + x['path'])
        open(f + '.part', 'wb').write(b); os.rename(f + '.part', f); time.sleep(.05)
    k = known.get((repo, x['path'])); h = hashlib.sha256(open(f, 'rb').read()).hexdigest()
    if k and k['sha256'] != h: raise SystemExit('sha256 differs ' + x['path'])
    return dict(instrument=inst, repo=repo, path=x['path'], url=u, sha256=h, date=k['date'] if k else datetime.date.today().isoformat(), local=os.path.relpath(f, work))
out = []
with cf.ThreadPoolExecutor(5) as ex:
    for i, r in enumerate(ex.map(one, jobs)):
        out.append(r)
        if i % 200 == 0: print(i, flush=True)
json.dump({'note': NOTE, 'repos': {k: v[2] for k, v in repos.items()}, 'files': out, **{k: v for k, v in old.items() if k not in ('note', 'repos', 'files')}}, open(sj, 'w'), indent=0)
print('done', len(out))
