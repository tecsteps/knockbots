"""Triangles per source line of the build: where the budget goes."""
import sys, os, collections
sys.argv = ['x']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dry
from dry import *
C = collections.Counter()
class R(Robot):
    def add(self, *a, **k):
        n = len(self.items); super().add(*a, **k)
        f = sys._getframe(1); C[f'{os.path.basename(f.f_code.co_filename)}:{f.f_code.co_name}:{f.f_lineno}'] += sum(g.tris for g, *_ in self.items[n:]); return self
with quality('game', turn=27.5, span=.19, small=.018, radial=.46):
    r = build(skeleton(), R)
print('total', sum(C.values()))
for k, v in C.most_common(45): print(v, k)
