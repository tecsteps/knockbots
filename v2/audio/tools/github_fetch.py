#!/usr/bin/env python3
"""Fetch the files named in github_picks.txt, pinned to a commit and checked
against their git blob hash. Refuses a repository whose LICENSE is not CC0.

usage: github_fetch.py WORKDIR PICKS_FILE [--list]
"""
import hashlib, json, os, re, sys, time, urllib.parse, urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (compatible; audio-library-builder/1.0)'}


def url(u):
    for a in range(5):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90).read()
        except Exception as e:
            print('retry', u, e, flush=True); time.sleep(10 * (a + 1))
    raise SystemExit('failed ' + u)


def main(work, picks, only_list):
    repos, man = {}, []
    for l in open(picks):
        if l[0] == '#' or not l.strip():
            continue
        repo, cat, pat = [x.strip() for x in l.split('|', 2)]
        if repo not in repos:
            d = os.path.join(work, repo.replace('/', '__')); os.makedirs(d, exist_ok=True)
            t = os.path.join(d, 'tree.json')
            if not os.path.exists(t):
                c = json.loads(url(f'https://api.github.com/repos/{repo}/commits/HEAD'))['sha']
                j = json.loads(url(f'https://api.github.com/repos/{repo}/git/trees/{c}?recursive=1'))
                j['commit'] = c; json.dump(j, open(t, 'w'))
            j = json.load(open(t))
            lic = [x['path'] for x in j['tree'] if x['path'].lower() in ('license', 'license.txt', 'license.md')]
            text = url(f'https://raw.githubusercontent.com/{repo}/{j["commit"]}/{lic[0]}').decode()
            if 'CC0 1.0 Universal' not in text:
                raise SystemExit(repo + ': LICENSE is not CC0')
            open(os.path.join(d, 'LICENSE.txt'), 'w').write(text)
            repos[repo] = (j, d, lic[0])
        j, d, lic = repos[repo]
        hits = [x for x in j['tree'] if x['path'].lower().endswith(('.wav', '.flac')) and re.search(pat, x['path'])]
        print(len(hits), sum(x['size'] for x in hits) >> 20, 'MB', repo, cat, pat, flush=True)
        for x in hits:
            f = os.path.join(d, x['sha'] + os.path.splitext(x['path'])[1].lower())
            u = f'https://raw.githubusercontent.com/{repo}/{j["commit"]}/' + urllib.parse.quote(x['path'])
            man.append(dict(file=f, repo=repo, commit=j['commit'], path=x['path'], url=u, category=cat, license_file=lic))
            if only_list or os.path.exists(f):
                continue
            b = url(u)
            if hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest() != x['sha']:
                print('hash mismatch', x['path']); continue
            open(f, 'wb').write(b); time.sleep(.1)
    json.dump(man, open(os.path.join(work, 'manifest.json'), 'w'), indent=1)
    print(len(man), 'files')


main(sys.argv[1], sys.argv[2], '--list' in sys.argv)
