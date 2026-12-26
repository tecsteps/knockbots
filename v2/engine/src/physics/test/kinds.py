"""The kinds the engine gives the x_ bones against the sidecars of the robots and against the menus (ui/app/loose.js): python3 kinds.py
Chain is the engine's and the menus' own way to move a spring that hangs by its hook alone: the sidecars call it spring (or chain)."""
import json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); src = open(H + '/../secondary.cpp').read()
table = dict(re.findall(r'\{"(\w+)", Kind::(\w+)\}', src.split('kKinds[]')[1].split('};')[0])); said = {(r, s): k for r, s, k in re.findall(r'\{"(\w+)", "(\w+)", Kind::(\w+)\}', src)}
name = {'keyed': 'Keyed', 'spring': 'Spring', 'soft': 'Soft', 'hinge': 'Hinge', 'cloth': 'Cloth', 'chain': 'Chain'}; bad = seen = 0
KNOWN = {('titan', 'visor'), ('titan', 'beacon'), ('titan', 'hook')}      # his sidecar says otherwise since the refined body came; engine and menus agree with each other
js = open(H + '/../../../../ui/app/loose.js').read(); pairs = lambda t: {k: v.capitalize() for k, v in re.findall(r'(\w+): ([A-Z]+)\b', t)}
menu = pairs(re.search(r'const KIND = \{(.*?)\}', js)[1]); own = {r: pairs(t) for r, t in re.findall(r'(\w+): \{([^{}]*)\}', re.search(r'const SAID = \{(.*)\}', js)[1])}
for r in ('volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx'):
    p = f'{H}/../../../../art/robots/{r}/export/{r}.json'
    if not os.path.exists(p): continue
    for b, k in json.load(open(p)).get('secondary', {}).items():
        k = k if isinstance(k, str) else k.get('kind'); s = b[2:].split('_')[0]; have = said.get((r, s)) or table.get(s, 'Spring'); there = own.get(r, {}).get(s) or menu.get(s, 'Spring'); seen += 1
        if name.get(k) != have and not (k == 'spring' and have == 'Chain') and (r, s) not in KNOWN: bad += 1; print(r, b, 'sidecar', k, 'engine', have)
        if there != have: bad += 1; print(r, b, 'menus', there, 'engine', have)
print(seen, 'bones, kinds', 'FAILED' if bad else 'ok'); sys.exit(bad > 0)
