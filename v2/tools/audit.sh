#!/bin/bash
# audit.sh [--accept] [REPOSITORY]   looks at everything that the next commits would add or change, before anything is added.
#   Reads only: neither the index nor a file of the repository is touched. Exit 1 when a limit is broken or something must not be public.
#   --accept   remembers this list; the next run shows what is new since then
# Lists of its own, not in the repository, one regular expression per line: .git/info/audit-private (must not appear), .git/info/audit-notice (only shown)
set -euo pipefail
exec python3 -I - "$(cd "$(dirname "$0")" && pwd)" "$@" <<'PY'
import collections, json, os, re, subprocess, sys, tempfile, time, zlib
t0 = time.time(); here, args = sys.argv[1], sys.argv[2:]; accept = '--accept' in args; args = [a for a in args if a != '--accept']
root = subprocess.run(['git', '-C', args[0] if args else here if '/tools' in here else '.', 'rev-parse', '--show-toplevel'], capture_output=True, text=True, check=True).stdout.strip()
gitdir = subprocess.run(['git', '-C', root, 'rev-parse', '--absolute-git-dir'], capture_output=True, text=True, check=True).stdout.strip()
MB = 1e6
LIMIT = dict(all=40 * MB, own=20 * MB, packed=14 * MB, file=1 * MB, changed=3 * MB)
BIG = {'v2/engine/third_party/basis_universal/zstd/zstd.c': 'one-file release of zstd, needed by the cooker',
       'v2/engine/third_party/basis_universal/transcoder/basisu_transcoder.cpp': 'the texture transcoder',
       'v2/ui/app/lib/build/three.core.js': 'three.js r187, the pages do not start without it'}
KINDS = set('gitignore md txt py sh js mjs html css json c cc cpp h hh hpp inl inc wgsl table npz dds woff2 svg'.split()); NAMES = {'LICENSE', 'NOTICE', 'VERSION', 'manifest.webmanifest'}
NEVER = re.compile(r'(^|/)(build(?!/three\.)|gen|dist|out|export|runs|review|takes|casting|__pycache__|node_modules|\.cache|shorts)(/)|INTERNAL|\.DS_Store|(^|/)\.env|\.dev\.vars|\.pem$|\.key$')
THIRD = re.compile(r'^v2/(engine/third_party|ui/app/lib)/')

def git(*a, **env):
    return [x for x in subprocess.run(['git', *a], capture_output=True, text=True, check=True, env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0', **env}).stdout.split('\0') if x]
with tempfile.TemporaryDirectory() as tmp:      # v2 as if nothing of it were in the index: its own .gitignore if there is one, else the draft beside this script
    draft = os.path.join(here, 'v2.gitignore'); live = os.path.exists(f'{root}/v2/.gitignore')
    if not live and not os.path.exists(draft): sys.exit('no v2/.gitignore and no draft')
    rules = [f'--exclude-from={root}/.gitignore'] + ([] if live else [f'--exclude-from={draft}'])
    v2 = ['v2/' + f for f in git('--git-dir=' + gitdir, f'--work-tree={root}/v2', '-C', f'{root}/v2', 'ls-files', '-z', '--others', '--exclude-per-directory=.gitignore', *rules, GIT_INDEX_FILE=tmp + '/index')]
    print(f"rules: {'v2/.gitignore' if live else draft}")
has_head = subprocess.run(['git', '-C', root, 'rev-parse', '-q', '--verify', 'HEAD'], capture_output=True).returncode == 0
head = {}
if has_head:
    for line in git('-C', root, 'ls-tree', '-r', '-l', '-z', 'HEAD'):
        a, f = line.split('\t', 1); head[f] = a.split()[3]
changed = set(git('-C', root, 'diff', '--name-only', '-z', 'HEAD')) if has_head else set()
other = [f for f in changed | set(git('-C', root, 'ls-files', '-z', '--others', '--exclude-standard')) if not f.startswith('v2/')]
files = [f for f in sorted(set(v2 + other)) if os.path.lexists(f'{root}/{f}')]
fresh = [f for f in files if f not in head or f in changed]                         # what a commit would really add
size = {f: os.lstat(f'{root}/{f}').st_size for f in files}; bad, warn = [], []
total = sum(size.values()); own = sum(s for f, s in size.items() if not THIRD.match(f))

# --- secrets: the values of every .env, never printed
secret = {}
for d in (root, root + '/v2'):
    for f in os.listdir(d):
        if f.startswith(('.env', '.dev.vars')) and not f.endswith('.example'):
            for line in open(f'{d}/{f}', errors='replace'):
                k, eq, v = line.strip().removeprefix('export ').partition('='); v = v.strip().strip('"\'')
                if eq and len(v) >= 8: secret[v.encode()] = f'{f}:{k}'
user = os.path.basename(os.path.expanduser('~')).encode()
who = [x.encode() for x in (subprocess.run(['git', '-C', root, 'config', k], capture_output=True, text=True).stdout.strip() for k in ('user.name', 'user.email')) if x]
extra = lambda n: [x.strip() for x in open(f'{gitdir}/info/{n}') if x.strip() and x[0] != '#'] if os.path.exists(f'{gitdir}/info/{n}') else [x.strip() for x in open(f'{here}/{n}')] if os.path.exists(f'{here}/{n}') else []
C = lambda *p: re.compile(b'|'.join(x if isinstance(x, bytes) else x.encode() for x in p), re.I)
HARD = {
    'key or token': re.compile(rb'sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|AIza[\w-]{35}|xox[baprs]-[\w-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY|eyJ[\w-]{20,}\.[\w-]{20,}\.|(?i:bearer )[A-Za-z0-9._-]{24,}|(?i:(?:api[_-]?key|secret|password|passwd|auth[_-]?token)["\']?\s*[:=]\s*["\'][^"\'\s]{8,}["\'])'),
    'path of one computer': C(rb'/Users/[a-z]\w+|(?<![\w.])/home/[a-z]\w+/|[/"\']private/tmp|/tmp/claude|\bscratchpad\b|_npx/[0-9a-f]{8}', re.escape(user)),
    'link to a session': C(rb'claude\.ai/(code|chat|share)|chatgpt\.com/(c|share)/|\bsession_0[A-Za-z0-9]{8,}'),
    'private message quoted': C(rb'\((?:the )?user(?:\'s (?:words|request|complaint)[^)]{0,40})?(?:, [^):]{0,60})?: ?"', rb'^ *user: ?"', rb'\buser(?:\'s)? (?:complain|finds|calls it|chose it)', rb'\((?:binding, )?user[,;)]'),
    'account id': C(rb'voice_vc_[0-9a-f]{8}'),
    **({'private list': C(*extra('audit-private'))} if extra('audit-private') else {})}
SOFT = {'internal note': C(rb'\bjudges? (?:said|rated)\b|\bastra\b|SOUND_REVIEW|\bcodex (?:exec|app-server)'), **({'notice list': C(*extra('audit-notice'))} if extra('audit-notice') else {})}
MAIL = re.compile(rb'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}'); IMPRINT = {'index.html', 'Knockbots.html', 'v2/ui/app/legal.js'}
packed = 0
for f in files:
    p = f'{root}/{f}'; ext = f.rsplit('.', 1)[-1] if '.' in os.path.basename(f) else os.path.basename(f)
    if os.path.islink(p): bad.append(f'{f}: a link'); continue
    b = open(p, 'rb').read(); packed += len(zlib.compress(b, 1)) if f in fresh else 0; m = NEVER.search(f)
    if m and f.startswith('v2/') and not re.match(r'v2/ui/app/lib/build/three\.', f): bad.append(f'{f}: a kind of folder or file that must stay out')
    if f.startswith('v2/') and ext not in KINDS and os.path.basename(f) not in NAMES and f != 'v2/net/wrangler.toml': bad.append(f'{f}: unexpected kind of file')
    if len(b) > LIMIT['file'] and f not in BIG and (f.startswith('v2/') or f in fresh): bad.append(f'{f}: {len(b) / MB:.1f} MB')
    for v, name in secret.items():
        if v in b: bad.append(f'{f}: holds the value of {name}')
    if THIRD.match(f) or f == 'v2/tools/audit.sh': continue      # its own patterns look like what they search for
    line = lambda at: b.count(b'\n', 0, at) + 1
    for kind, r in HARD.items():
        hits = list(re.finditer(r.pattern, b, r.flags | re.M))
        if kind == 'private message quoted' and ext not in ('md', 'txt'): hits = [m for m in hits if b'"' in m[0]]      # in code "(user)" is a variable
        if kind == 'path of one computer' and f in IMPRINT | {'LICENSE'}: hits = []
        if hits: bad.append(f'{f}:{line(hits[0].start())}: {kind}' + (f', {len(hits)} times' if len(hits) > 1 else ''))
    for kind, r in SOFT.items():
        hits = list(r.finditer(b))
        if hits: warn.append(f'{f}:{line(hits[0].start())}: {kind}: {hits[0][0].decode(errors="replace")[:50]}' + (f' (+{len(hits) - 1})' if len(hits) > 1 else ''))
    if f not in IMPRINT:
        mails = [m for m in MAIL.finditer(b) if not re.search(rb'@(?:example\.|\d+x)|\.(?:png|jpe?g|webp|js|wasm|woff2)$', m[0]) and m[0] != b'noreply@anthropic.com']
        if mails and b'\0' not in b[:4000]: bad.append(f'{f}:{line(mails[0].start())}: e-mail address, {len(mails)} times')

if total > LIMIT['all']: bad.append(f"all files together: {total / MB:.1f} MB, limit {LIMIT['all'] / MB:.0f}")
if own > LIMIT['own']: bad.append(f"without third parties: {own / MB:.1f} MB, limit {LIMIT['own'] / MB:.0f}")
if packed > LIMIT['packed']: bad.append(f"the next commits would add about {packed / MB:.1f} MB compressed, limit {LIMIT['packed'] / MB:.0f}")
later = [f for f in fresh if f in head]; grow = sum(size[f] for f in later)
if grow > LIMIT['changed'] and has_head: warn.append(f'changed files weigh {grow / MB:.1f} MB: does something generated change every time?')
print(f'{len(files)} files, {total / MB:.1f} MB ({own / MB:.1f} MB without third parties). New or changed against HEAD: {len(fresh)} files, about {packed / MB:.1f} MB compressed')
g = collections.defaultdict(lambda: [0, 0])
for f, s in size.items(): k = '/'.join(f.split('/')[:3 if f.startswith('v2/engine') else 2][:-1] or ['.']) if f.count('/') < 3 else '/'.join(f.split('/')[:3]); g[k][0] += 1; g[k][1] += s
print('\nfolders'); [print(f'  {s / 1e3:9.0f} KB {n:5d}  {k}') for k, (n, s) in sorted(g.items(), key=lambda x: -x[1][1])[:24]]
e = collections.Counter(f.rsplit('.', 1)[-1] if '.' in os.path.basename(f) else os.path.basename(f) for f in files); print('\nkinds  ' + ', '.join(f'{k} {n}' for k, n in e.most_common()))
print('\nlargest'); [print(f'  {s / 1e3:9.0f} KB  {f}' + (f'   ({BIG[f]})' if f in BIG else '')) for f, s in sorted(size.items(), key=lambda x: -x[1])[:30]]
state = os.path.join(here if os.path.exists(draft) else gitdir, 'audit-last.json'); old = json.load(open(state)) if os.path.exists(state) else None
if old is not None:
    new, off = [f for f in files if f not in old], [f for f in old if f not in size]; print(f'\nsince the last accepted audit: {len(new)} new, {len(off)} gone'); [print('  +', f, f'{size[f] / 1e3:.0f} KB') for f in new[:60]]; [print('  -', f) for f in off[:30]]
if accept: json.dump(size, open(state, 'w')); print('\nthis list is remembered:', state)
print(f'\n{len(warn)} to look at'); [print('  ', w) for w in warn[:60]]
print(f'\n{len(bad)} to repair before a commit'); [print('  ', x) for x in bad[:120]]
print(f"\n{'NOT READY' if bad else 'ok'}, {time.time() - t0:.1f} s"); sys.exit(1 if bad else 0)
PY
