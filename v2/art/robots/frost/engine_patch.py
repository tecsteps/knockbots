"""The lines FROST needs in the engine, as exact text replacements. Safe to run twice; stops if the engine's text has moved on.

    python3 engine_patch.py ENGINE_DIR [--dry]

src/app/own.h              his finish: own = lamp gain, water, light line of the air behind him, own form shadow; key = the enamel as it stands
                           in the texture (a mirror match repaints exactly this colour); tone; gain of the eyes; least glow of a fracture.
                           The same values are in export/frost.json, looks.finish
src/physics/secondary.cpp  eyelid, handwheel and ice ridge are keyed in every clip, no springs; only the tags on the hip swing
src/lights/robotlights.txt his beam starts in the lamp of the door, his glow in the eyes
src/app/app.cpp            his second coat in a mirror match is oxide red (looks.second), everybody else keeps white
shaders/mesh.wgsl          enamel and hoarfrost keep their own hue under coloured lamps: 80 percent of the hue of the light is taken back, half of it
                           in the reflections; the switch is key.w = 1.25 (Titan, 1.5 and more, stays as he is)
src/fx/fx.cpp              cold vapour: thin threads fall from both valve wheels, a heavier fall out of every torn joint
assets/manifest.json       fighters/frost.kbm
assets/fighters/clips/shared.kba   his bit (64) in the list of robots with clips of their own; the clips in the pack stay byte for byte"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
F = json.load(open(os.environ.get('FROST_JSON', os.path.join(HERE, 'export', 'frost.json'))))['looks']['finish']


def num(x):
    return f'{x:g}' if float(x) == int(x) else f'{x:g}f'.replace('0.', '.', 1) if abs(x) < 1 else f'{x:g}f'


def vec(a):
    return '{' + ', '.join(map(num, a)) + '}'


FINISH = ', frost{' + ', '.join((vec(F['own']), vec(F['key']), vec(F['tone']), num(F['eyes']), num(F['stump']))) + '}'


def valve():
    """Rest point of the right valve wheel from the sidecar; the left one is its mirror."""
    d = json.load(open(os.environ.get('FROST_JSON', os.path.join(HERE, 'export', 'frost.json'))))
    p = {q['name']: q['point'] for q in d['emitters']}
    f = lambda v: '{' + ', '.join(f'{x:.4f}f' for x in v) + '}'
    return f'left ? vec3{f(p["valve_L"])} : vec3{f(p["valve_R"])}'


def main(e, dry):
    def edit(path, pairs):
        p = os.path.join(e, path)
        t = open(p).read()
        for done, old, new in pairs:
            if done in t:
                print('already there:', path, done)
                continue
            assert t.count(old) == 1 and new != old, (path, 'text not found', old[:80])
            t = t.replace(old, new)
            print('patched:', path, done)
        if not dry:
            open(p, 'w').write(t)
    h = open(os.path.join(e, 'src/app/own.h')).read().split('\n')
    line = next(q for q in h if 'static const Finish brass' in q)
    ret = next(q for q in h if 'return f.name == "brass" ? &brass' in q)
    edit('src/app/own.h', [(' frost{{', line, line.rstrip(';') + FINISH + ';'), ('"frost" ? &frost', ret, ret.replace(': nullptr;', ': f.name == "frost" ? &frost : nullptr;'))])
    coat = 'vec4 coat(int i) const { return i && fighter[0].id == fighter[1].id && paint[i].w <= 0 ? kSecond : paint[i]; }'
    edit('src/app/app.cpp', [('kSecondFrost', coat, coat.replace('? kSecond :', '? (fighter[i].name == "frost" ? kSecondFrost : kSecond) :') + '\n  static constexpr vec4 kSecondFrost{.270f, .028f, .023f, 1};      // oxide red')])
    titan = 'if (fighters[max(v.d.y, 0)].key.w > 1.5) { diffuse = mix(diffuse, vec3f(luma(diffuse)), .75); }'
    edit('shaders/mesh.wgsl', [('key.w - 1.25', titan, 'if (abs(fighters[max(v.d.y, 0)].key.w - 1.25) < .1) { diffuse = mix(diffuse, vec3f(luma(diffuse)), .80); spec = mix(spec, vec3f(luma(spec)), .55); }      // Frost: ice is as cold in pink neon as in a cold store\n    ' + titan)])
    edit('src/fx/fx.cpp', [('void coldFall', '  // Echo is made of springs:', """  // Frost (his sidecar, "emitters", kind cold): the vapour falls, it never rises.
  bool cold(int s) const { return id[s] == 6 && skel[s] && skel[s]->find("x_crest_01") >= 0; }
  void coldFall(vec3 p, float t, vec3 d, float k) { Burst& b = puff(p, t, 1, kFrost, .15f * k, .022f, .055f, 1.1f, d, .08f, .34f * k, .35f, true); b.grav = .30f; }
  void valves(int s, int k, float t, const Pose* P) { if (k % 9) return; bool left = k / 9 % 2; vec3 d(0, -1, left ? -.4f : .4f), p = on(P, s, left ? "pauldron_L" : "pauldron_R", VALVE, &d); coldFall(p, t, vec3(0, -1, .15f), .8f); }
""".replace('VALVE', valve()) + '  // Echo is made of springs:'),
        ('cold(v) && age', '    Wound& W = wound[v][w]; vec3 p = at(P, v, int(W.pos.x)); vec3 out = W.out;', '    Wound& W = wound[v][w]; vec3 p = at(P, v, int(W.pos.x)); vec3 out = W.out; if (cold(v) && age % (age < 200 ? 3 : 7) == 0) coldFall(p, t, vec3(out.x * .5f, -.6f, .2f), age < 200 ? 1.6f : 1.f);'),
        ('valves(s, now', '      if (id[s] == 5 && own_[s] && now != tick) spring(', '      if (now != tick && now % 3 == 0 && b.hp > 0 && cold(s)) valves(s, now, float(now) / 60 - lag, poses);\n      if (id[s] == 5 && own_[s] && now != tick) spring(')])
    edit('src/physics/secondary.cpp', [('{"frost", "crest"', 'const Said kSaid[] = {', 'const Said kSaid[] = {{"frost", "crest", Kind::Keyed}, {"frost", "valve", Kind::Keyed}, {"frost", "shutter", Kind::Keyed}, ')])
    edit('src/lights/robotlights.txt', [('frost  beam spine_03  .30 1.35 .00', 'frost  beam spine_03  .30 1.42 .05', 'frost  beam spine_03  .30 1.35 .00'), ('frost  glow head      .28 1.86  .00', 'frost  glow head      .28 1.76  .00', 'frost  glow head      .28 1.86  .00')])
    p = os.path.join(e, 'assets/manifest.json')
    m = json.load(open(p))
    if m['fighters'].get('frost') != 'fighters/frost.kbm':
        m['fighters']['frost'] = 'fighters/frost.kbm'
        print('patched: manifest')
        if not dry:
            json.dump(m, open(p, 'w'), indent=1)
    p = os.path.join(e, 'assets/fighters/clips/shared.kba')
    with open(p, 'rb' if dry else 'r+b') as f:
        f.seek(32)
        b, = struct.unpack('<I', f.read(4))
        print('shared.kba robots', b, '->', b | 64)                               # Header::robots, src/anim/format.h
        if not dry:
            f.seek(32)
            f.write(struct.pack('<I', b | 64))


if __name__ == '__main__':
    main(sys.argv[1], '--dry' in sys.argv)
