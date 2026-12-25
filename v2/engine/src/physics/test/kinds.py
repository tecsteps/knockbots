"""The kinds the engine gives the x_ bones of robots with their own body against their sidecars: python3 kinds.py"""
import json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); src = open(H + '/../secondary.cpp').read()
table = dict(re.findall(r'\{"(\w+)", Kind::(\w+)\}', src.split('kKinds[]')[1].split('};')[0])); said = {(r, s): k for r, s, k in re.findall(r'\{"(\w+)", "(\w+)", Kind::(\w+)\}', src)}
name = {'keyed': 'Keyed', 'spring': 'Spring', 'soft': 'Soft', 'hinge': 'Hinge', 'cloth': 'Cloth'}; bad = 0
for r in ('volt', 'brass', 'viper', 'halo'):
    p = f'{H}/../../../../art/robots/{r}/export/{r}.json'
    if not os.path.exists(p): continue
    for b, k in json.load(open(p)).get('secondary', {}).items():
        k = k if isinstance(k, str) else k.get('kind'); s = b[2:].split('_')[0]; have = said.get((r, s)) or table.get(s, 'Spring')
        if name.get(k) != have: bad += 1; print(r, b, 'sidecar', k, 'engine', have)
print('kinds', 'FAILED' if bad else 'ok'); sys.exit(bad > 0)
