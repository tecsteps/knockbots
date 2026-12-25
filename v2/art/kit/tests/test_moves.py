"""python3 v2/art/kit/tests/test_moves.py: the timing table and the tables in
CONTRACT.md equal fight.cpp."""
import importlib.util, os, re, sys
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('moves', here + '/../moves.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
src = open(here + '/../../../../fight.cpp').read()
enum = re.search(r'enum Action \{(.*?)\};', src, re.S).group(1)
v, seen = -1, {}
for e in enum.split(','):
    n, _, k = e.strip().partition('=')
    v = int(k) if k else v + 1
    seen[n.strip().lower()] = v
assert seen == m.ACTION, (seen, m.ACTION)
body = re.search(r'constexpr Move moves\[Tripped \+ 1\] = \{(.*?)\n?\s*\{14, 4, 39.*?\}\};', src, re.S).group(0)
body = re.sub(r'//.*', '', body)
rows = re.findall(r'\{([^{}]*)\}', body[body.index('=') :])
assert len(rows) == 30, len(rows)
for i, r in enumerate(rows):
    f = [x.strip() for x in r.split(',') if x.strip()]
    if not f:
        assert i not in m.MOVES, i
        continue
    h = next((x.split('::')[1].lower() for x in f if '::' in x), 'mid')
    t = 'trip' if 'Trip' in f else 'flinch'
    assert m.MOVES[i] == (*map(int, f[:5]), float(f[5]), float(f[6]), h, t), (i, f, m.MOVES[i])
print('moves OK', len(m.MOVES))

rows = 0
for line in open(here + '/../../../docs/CONTRACT.md'):
    f = [x.strip() for x in line.strip().strip('|').split('|')]
    if len(f) == 12 and f[0].isdigit():
        k = m.MOVES[int(f[0])]
        assert m.ACTION[f[1].lower()] == int(f[0]), f
        assert (*map(int, f[3:8]), float(f[8]), f[9].split(',')[0].lower()) == (*k[:6], k[7]), (f, k)
        rows += 1
    elif len(f) == 11 and f[0] in m.FIGHTERS:
        i = m.FIGHTERS.index(f[0])
        assert f[1] == '`sig_' + m.SIGNATURES[i] + '`', f
        assert (*map(int, f[2:7]), float(f[7]), float(f[8]), f[9].lower()) == m.MOVES[16 + i][:8], (f, m.MOVES[16 + i])
        rows += 1
assert rows == 21, rows
print('contract OK', rows)
