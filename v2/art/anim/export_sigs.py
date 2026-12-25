"""Solves the new signature clips of one robot and writes them as a small set of their own. No Blender.
   KB_BODY=titan KB_ANIM_WORK=W [KB_ONLY=clip,clip] python3 export_sigs.py sigs_b [OUT.glb]
         writes export/sig/<robot>_sig.glb with its .json and _report.txt; then: engine/src/anim/cook_clips.py --sigs titan
MODULE has OWN = {robot: [clip names]} and TIMING = {clip: (startup, active, duration)}; its clips are registered in clips.CLIPS.
Same way as the whole set of the robot: its own.py (stance, body), the solver, then its moving parts (flaps, ears, hood and tail).
Viper's parts need mathutils: uv run --python 3.12 --with numpy,scipy,pillow,mathutils==3.3.0 python export_sigs.py sigs_b"""
import importlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)); BODY = os.environ['KB_BODY']; ROBOT = os.path.join(HERE, '../robots', BODY)
OUT = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'export/sig', BODY + '_sig.glb')); SOLVED = OUT[:-4] + '_solved.glb'; MODEL = f'{ROBOT}/export/{BODY}'
NAME = sys.argv[1]; os.environ['KB_ANIM_DIR'] = HERE; os.makedirs(os.path.dirname(OUT), exist_ok=True)
sys.path[:0] = [HERE, HERE + '/tools', HERE + '/../kit', ROBOT, ROBOT + '/own']
sys.argv = ['', HERE, *([MODEL + '.glb', MODEL + '.json'] if BODY == 'echo' else [MODEL + '.glb']), SOLVED, OUT]
if os.path.exists(ROBOT + '/own.py') or os.path.exists(ROBOT + '/own/own.py'):
    import own                                                    # noqa: F401  his stance; patches solver, clips and sigs in memory
import export_clips as X                                          # noqa: E402
import clips                                                      # noqa: E402
import report                                                     # noqa: E402
m = importlib.import_module(NAME)
X.names = lambda body: [n for n in m.OWN[body] if n in os.environ.get('KB_ONLY', n).split(',')]
X.timing = lambda n: dict(zip(('kb_startup', 'kb_active', 'kb_duration'), m.TIMING[n])) if n in m.TIMING else {}
X.main(SOLVED); report.main(SOLVED, os.path.dirname(OUT))
stem = OUT[:-4]; os.replace(stem + '_solved.json', stem + '.json'); os.replace(stem + '_solved_report.txt', stem + '_report.txt'); os.remove(stem + '_solved_report.json')
PARTS = dict(titan='gears', echo='earclips', viper='moves').get(BODY)
if not PARTS:
    os.replace(SOLVED, OUT); sys.exit()
if PARTS == 'moves':                                              # hood, fangs, jaw, tail
    sys.path.insert(0, ROBOT + '/dry'); import moves as M; M = importlib.reload(M) if not hasattr(M, 'layer') else M; import clear, sheet, dry      # noqa: E401
    S, parts = sheet.model(); M.CLEARED = clear.Body(parts); C = M.Clips(SOLVED, dry.Arm(S)); layer, tail, now = M.layer, M.tail, {}
    M.layer = lambda n, k, ex: (now.update(n=n), m.HOOD[n](layer, k, ex, M.track) if n in m.HOOD else layer(n, k, ex))[1]

    def cut(arm, frames, k, *a):                                  # his tail does not swing round when only the names of left and right change
        f = clips.solved(now['n'])[0].info.get('cut')
        if not f:
            return tail(arm, frames, k, *a)
        p, q = tail(arm, frames[:f], f, *a), tail(arm, frames[f:], k - f, *a); return {b: list(p[b]) + list(q[b]) for b in p}
    M.tail = cut; M.write(C, OUT)
else:
    P = importlib.import_module(PARTS); hook = 'solve' if PARTS == 'gears' else 'mood'; old = getattr(P, hook)
    setattr(P, hook, lambda n, *a: m.PARTS[n](old, n, *a) if n in getattr(m, 'PARTS', {}) else old(n, *a)); P.main()
os.remove(SOLVED)
