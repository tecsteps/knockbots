#!/usr/bin/env python3
"""licences.py: follows every clip and every piece of music in mix/dist back to its recordings, checks each recording's licence, its
stored evidence and its hash on this disk, and writes ../../CREDITS.md (public), ../AI_SOUND_RIGHTS_INTERNAL.md (working notes about the generated sounds) and ../licences.json. Exit 1 when anything shipped is not proven free.
Accepted: CC0 1.0 and public domain, nothing else. A Freesound recording also needs a reading of its own page (kept by the tracks)."""
import collections, hashlib, json, os, sys
root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); J = lambda p: json.load(open(f'{root}/{p}')); D = f'{root}/design'
lib = J('library/library.json'); F = {f['path'][:-5]: f for f in lib['files']}; dist = J('mix/dist/content.json'); dist['clips'].update({row.split('|')[0]: dict(pack=p) for p, all_ in dist.pop('short', {}).items() for row in all_.split(';')}); [dist['clips'].update(J('mix/dist/' + f)['clips']) for f in dist.get('later', {}).values()]
IMP, X, PAGES = J('design/impacts/sources.json'), J('design/impacts/sources/sources.json'), J('design/impacts/sources/pages.json')['pages']
MAC, WS, WC, SEEN, MUS = J('design/machines/sources.json'), J('design/world/sources.json'), J('design/world/clips-made-from.json'), J('design/world/licences-seen.json'), J('design/music/sources.json')
OWN = {**J('mix/clips/sources.json'), **J('mix/clips/hit.json'), **J('mix/clips/bot.json')['sources'], **J('mix/clips/blackout.json'), **J('mix/clips/overdrive.json'), **J('mix/clips/gaps.json'), **J('mix/clips/sig.json'), **J('mix/clips/life.json'), **J('mix/clips/victory.json'), **J('mix/clips/move.json'), **(J('mix/clips/generated.json') if os.path.exists(f'{root}/mix/clips/generated.json') else {})}
GEN = J('library/generated/generated.json') if os.path.exists(f'{root}/library/generated/generated.json') else dict(takes={}, licence='', watermark='', findings=[])      # made with OpenAI Sound: not recordings, not CC0, counted apart
FREE = {'CC0-1.0': 'CC0 1.0', 'PDM-1.0': 'Public Domain Mark 1.0', 'Public-Domain': 'public domain'}
def licence(s):
    s = str(s)
    if s in FREE: return FREE[s]
    if '/publicdomain/zero/1.0' in s: return 'CC0 1.0'
    if '/publicdomain/mark/1.0' in s: return 'Public Domain Mark 1.0'
    return None
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None
faults, notes, R = [], [], {}                                            # R: recording -> record
def norm(u): return u.rstrip('/').replace('https://www.', 'https://')
seen = {norm(k): v for k, v in SEEN.items()}; pages = {norm(k): v for k, v in PAGES.items()}
def record(name):
    if name in R: return R[name]
    if name.startswith('generated/'): return None
    if name in X: s = X[name]; file = f'{D}/impacts/sources/{name[2:]}.flac'; want = s['sha256']; ev = s['evidence']
    elif name.startswith('src/'): s = WS[name[4:]]; file = next((p for p in (f'{D}/world/sources/{name[4:]}.{e}' for e in ('flac', 'wav')) if os.path.exists(p)), f'{D}/world/sources/{name[4:]}.flac'); want = s['sha256']; ev = s['evidence']
    elif name in F: f = F[name]; s = lib['sources'][f['source']]; file = f'{root}/library/{f["path"]}'; want = f['sha256']; ev = s['evidence']
    else: faults.append(f'{name}: no record of this recording'); R[name] = None; return None
    r = R[name] = dict(title=s['title'], author=s['author'], url=s['url'], licence=licence(s['license']), said=s['license'], retrieved=s['retrieved'], sha256=want, evidence=ev if isinstance(ev, str) else f"{ev.get('file')}: {ev.get('key')} {ev.get('field')}")
    if not r['licence']: faults.append(f'{name}: licence "{s["license"]}" is not free enough')
    have = sha(file); r['hash'] = 'ok' if have == want else 'missing' if have is None else 'differs'
    if r['hash'] != 'ok': faults.append(f'{name}: file on disk {r["hash"]} ({os.path.relpath(file, root)})')
    if isinstance(ev, dict) and str(ev.get('file', '')).startswith('licences/') and not os.path.exists(f"{root}/library/{ev['file']}"): faults.append(f'{name}: evidence file {ev["file"]} is missing')
    u = norm(s['url']); a, b = pages.get(u), seen.get(u, {}).get('licence')
    if 'freesound.org' in u:
        read = [licence(x) for x in (a, b) if x]
        if None in read: faults.append(f'{name}: its page says {a or b}'); r['page'] = f'page: {a or b}'
        elif read: r['page'] = 'page read'
        else: r['page'] = 'collection metadata only'; notes.append(name)
    else: r['page'] = 'page read' if licence(b) else 'stored evidence'
    return r
def world(n, deep=0):
    out = []
    for m in WC[n]:                                                         # "ir:x" is the echo of arena x, itself made of recordings; inside its own list it is the computed tail
        if not m.startswith('ir:'): out.append(m)
        elif n != 'ir/' + m[3:]: out += world('ir/' + m[3:])
    return sorted(set(out))
made = {}
for id in dist['clips']:
    kind, _, rest = id.partition('/')
    if kind == 'music': continue
    if kind == 'world': made[id] = world(rest)
    elif kind == 'mix': made[id] = OWN[id]
    elif id in IMP['clips']: made[id] = IMP['clips'][id]
    elif id in MAC: made[id] = list(MAC[id])
    else: faults.append(f'{id}: nobody recorded what it is made of'); continue
    if not made[id]: faults.append(f'{id}: list of recordings is empty')
    for n in made[id]: record(n)
for pack_ in ('touch', 'fx', 'ui'):                                                # the home page: ../../home
    for id, v in J(f'home/clips/{pack_}.sources.json').items():
        made['home/' + id] = v
        for n in v: record(n)
used = collections.Counter(n for v in made.values() for n in set(v)); ai = {}
for id, v in made.items():
    for n in v:
        if n.startswith('generated/'):
            t = GEN['takes'].get(n[10:]); ai.setdefault(n, []).append(id)
            if not t: faults.append(f'{n}: no record of this generated take')
            elif sha(f'{root}/library/{n}.flac') != t['sha256']: faults.append(f'{n}: file on disk differs')
# Music: whole instruments by repository, loops and single recordings by file.
repos = MUS['repos']; per = collections.Counter(f['repo'] for f in MUS['files'])
for n, r in repos.items():
    p = f"{D}/music/{r['evidence_file']}"; text = open(p).read() if os.path.exists(p) else ''
    if licence(r['licence']) != 'CC0 1.0' or not ('CC0 1.0' in text or 'Creative Commons Zero' in text or 'CC0' in text): faults.append(f'{n}: licence text not proven')
for f in MUS['files']:
    if f['repo'] not in repos: faults.append(f"{f['path']}: repository unknown")
    if not f.get('sha256'): faults.append(f"{f['path']}: no hash")
SWAP = J('mix/music/swaps.json') if os.path.exists(f'{root}/mix/music/swaps.json') else {}      # recordings the mix replaced in the music
for f in MUS['library']['files']:
    f = dict(f, path=SWAP.get(f['path'], f['path']))
    record(f['path'].removeprefix('library/').removesuffix('.flac')); used[f['path'].removeprefix('library/').removesuffix('.flac')] += 0
loops = MUS['loops']['files']
for f in loops:
    l = licence(f.get('license') or f.get('licence') or '')
    if not l: faults.append(f"loop {f['id']}: licence {f.get('license') or f.get('licence')}")
shipped = sorted({c['file']['opus'] for c in dist['clips'].values() if 'file' in c}); missing = [f for f in shipped if not os.path.exists(f'{root}/mix/dist/{f}')]; extra = [f for f in os.listdir(f'{root}/mix/dist/music') if 'music/' + f not in shipped]
if missing: faults.append(f'{len(missing)} music files missing')
if extra: notes.append(f'{len(extra)} music files in dist belong to no piece')
good = {k: v for k, v in R.items() if v}; by = collections.Counter(v['licence'] for v in good.values()); state = collections.Counter(v['page'] for v in good.values())
# Tracks of arenas with a light show: engine/assets/arenas/<arena>_music/track.json names the recordings. Counted apart from the mix.
E = os.path.abspath(f'{root}/../engine/assets/arenas'); arenas = {}
for d in sorted(os.listdir(E)) if os.path.isdir(E) else []:
    if d.endswith('_music'):
        arenas[d[:-6]] = json.load(open(f'{E}/{d}/track.json')).get('samples') or []; faults += [] if arenas[d[:-6]] else [f'{d}: track.json names no recordings']
        for n in arenas[d[:-6]]: record(n)
summary = dict(generated=dict(takes=len(ai), clips=len({c for v in ai.values() for c in v}), licence=GEN['licence']) if ai else 'none', shipped_clips=len(made), shipped_music_files=len(shipped), recordings=len(good), pages=len({v['url'] for v in good.values()}), instrument_repositories=len(repos), instrument_files=len(MUS['files']), licences=dict(by), evidence=dict(state), hashes_equal=sum(v['hash'] == 'ok' for v in good.values()), faults=faults, metadata_only=[n for n in notes])
json.dump(dict(summary=summary, generated={n: dict(GEN['takes'].get(n[10:], {}), licence=GEN['licence'], clips=v) for n, v in ai.items()}, recordings=good, clips=made, arenas={k: {n: R[n] for n in v} for k, v in arenas.items()}), open(f'{root}/mix/licences.json', 'w'), indent=0, ensure_ascii=False); print(json.dumps(summary, indent=1)[:6000])
if '--write' in sys.argv:
    esc = lambda s: str(s).replace('|', '\\|').replace('\n', ' '); g = collections.defaultdict(list)
    for n, v in good.items(): g[v['url']].append((n, v))
    o = ['# Sound credits', '', ('Most sounds in `v2/audio/mix/dist` are made from the recordings below. They are CC0 1.0 or public domain, so nobody has to be named. We name them anyway, with thanks. **Some sounds are AI-generated**, see the next section.' if ai else 'Every sound in `v2/audio/mix/dist` is made from the recordings below. All of them are CC0 1.0 or public domain, so nobody has to be named. We name them anyway, with thanks.'), '',
         f'Written by `mix/tools/licences.py --write` from the records of the four sound tracks. {len(made)} clips and {len(shipped)} music files go back to {len(good)} recordings from {len(g)} pages and to {len(MUS["files"])} instrument samples from {len(repos)} repositories.', '',
         '**Evidence.** "Page read": the licence was read on the recording\'s own page. "Collection metadata": the licence field of this one clip in the FSD50K metadata; the page itself was not read. "Stored evidence": licence file or archive.org metadata, kept in `library/licences`. Hashes and clip lists: `mix/licences.json`.', '',
         '**Not covered here:** robot voices (`voice`) and the training room music. They are made and recorded separately.', '', '## Recordings', '', '| Title | Author | Page | Licence | Evidence | Retrieved | Recordings used, sha256 (first 12) |', '|---|---|---|---|---|---|---|']
    if ai:
        i = o.index('## Recordings'); o[i:i] = ['## AI-generated sounds', '', f"{len({c for v in ai.values() for c in v})} clips contain material generated with OpenAI Sound. Licence note: {GEN['licence']}. They are neither recordings nor CC0.", '']
        internal = ['# AI-generated sounds: internal notes', '', 'Written by `mix/tools/licences.py --write`. Not public: this file is neither served nor packed. What players read is `../CREDITS.md`.', '',
                    '`GENERATED=0 node mix/tools/build.mjs` builds the mix without them, then `library/generated`, `mix/clips/mix/gen`, `mix/music/gen` and `mix/clips/mix/victory/{titan,echo}` can be left out.', '',
                    'Prompts, dates and hashes: `library/generated/generated.json`. Takes used: ' + ', '.join(f'`{n}` ({len(v)} clips)' for n, v in sorted(ai.items())) + '.', '',
                    '**Rights, as far as they were read (24 December 2026, not legal advice):**', ''] + ['- ' + x for x in GEN['findings']] + ['']
        open(f'{root}/mix/AI_SOUND_RIGHTS_INTERNAL.md', 'w').write('\n'.join(internal))
    for u, l in sorted(g.items(), key=lambda x: (x[1][0][1]['author'] or '').lower()):
        v = l[0][1]; o.append(f"| {esc(v['title'])} | {esc(v['author'])} | {u} | {v['licence']} | {v['page']} | {v['retrieved']} | " + '; '.join(f"{n} `{x['sha256'][:12]}`" for n, x in sorted(l)) + ' |')
    o += ['', '## Instruments (music)', '', '| Repository | Commit | Licence | Samples used |', '|---|---|---|---|'] + [f"| https://github.com/{n} | `{r['commit'][:12]}` | {licence(r['licence'])}, `design/music/{r['evidence_file']}` | {per[n]} |" for n, r in repos.items()]
    o += ['', '## Loops (music)', '', MUS['loops']['note'], '', '| Id | Name | Author | Licence | sha256 (first 12) |', '|---|---|---|---|---|'] + [f"| {esc(f.get('url') or 'https://freesound.org/s/' + str(f['id']) + '/')} | {esc(f.get('title') or f.get('name'))} | {esc(f.get('author') or f.get('user') or f.get('username') or 'see metadata')} | {licence(f.get('license') or f.get('licence') or '')} | `{str(f.get('sha256', ''))[:12]}` |" for f in loops]
    for k, l in arenas.items():
        o += ['', f'## Track of the arena {k.capitalize()}', '', f'Made by `design/{k}/track.py` from synthesis and these {len(l)} recordings.', '', '| Title | Author | Page | Licence | Evidence | Retrieved | Recording, sha256 (first 12) |', '|---|---|---|---|---|---|---|']
        o += [f"| {esc(R[n]['title'])} | {esc(R[n]['author'])} | {R[n]['url']} | {R[n]['licence']} | {R[n]['page']} | {R[n]['retrieved']} | {n} `{R[n]['sha256'][:12]}` |" for n in l if R[n]]
    o += ['', '## Collections', ''] + ['- ' + c for c in lib['credits']] + ['']
    open(f'{root}/CREDITS.md', 'w').write('\n'.join(o))
sys.exit(bool(faults))
