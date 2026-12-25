"""The lines ANUBIS needs in the engine, as exact text replacements. Safe to run twice; stops if the engine's text has moved on.

    python3 engine_patch.py ENGINE_DIR [--dry]

src/app/own.h              his finish: how he takes water, the light line of the air and a second paint (looks.finish in anubis.json)
src/app/own.h              also cover(): when the head is gone the collar leaves stand up and close over the open neck
src/app/app.cpp            the two calls of cover() after own::drive
src/fx/fx.cpp              sand(): it runs from the upper palm into the lower one whenever he tips it (emitter palm_dust in anubis.json)
shaders/mesh.wgsl          key.w between 1 and 1.5 marks a body of solid metal: a blow bares bright raw metal with a dark dent round it, copper under blue enamel, never grey primer
src/physics/secondary.cpp  ears, collar, loin panel and cape are soft: the clips lead them, they follow a little late. As cloth the cape flew level behind him in the walk
assets/manifest.json       fighters/anubis.kbm
assets/fighters/clips/shared.kba   his bit (128) in the list of robots with clips of their own; the clips in the pack stay byte for byte"""
import re
import json
import os
import struct
import sys

FINISH = ', anubis{{1, .45f, .55f, 0}, {.017f, .058f, .265f, 1.25f}, {1.f, 1.f, 1.f}, 1.5f, .10f}'
COVER = '''// Anubis without a head: the twelve leaves of his collar stand up one after the other and close over the neck.
inline void cover(const Fighter& f, bool headless, float dt, Instruments& I, Pose& P) {
  if (f.name != "anubis") return; I.fold = headless ? std::min(1.f, I.fold + dt * 1.8f) : 0; if (I.fold <= 0) return;
  const Skeleton& S = f.skeleton(); char n[] = "x_collar_01_L";
  for (int s = 0; s < 2; s++) for (int k = 0; k < 6; k++) {
    n[10] = char('1' + k); n[12] = s ? 'R' : 'L'; int i = S.find(n); if (i < 0) continue;
    vec3 y = glm::normalize(vec3(glm::inverse(S.joints[size_t(i)].invBind)[1])); float u = saturate(I.fold * 1.5f - .08f * float(k)); u = u * u * (3 - 2 * u);
    P.world[size_t(i)] = P.world[size_t(i)] * glm::rotate(mat4(1), u * (glm::radians(k % 2 ? 114.f : 124.f) - std::asin(glm::clamp(y.y, -1.f, 1.f))), vec3(1, 0, 0));
  }
}
'''
SAND = '''  // Anubis weighs sand (his sidecar, "emitters": palm_sand): while the upper palm is tipped over the other hand a thin stream runs over its rim.
  void sand(int s, float t, const Pose* P) {
    vec3 n(0, -.5299f, -.8480f), p = on(P, s, "hand_R", {0, .9988f, .5605f}, &n), q = at(P, s, HandL); if (p.y - q.y < .10f || glm::length(vec2(p.x - q.x, p.z - q.z)) > .24f || n.y > .82f || n.y < -.45f) return;
    vec3 rim = p + glm::normalize(vec3(0, -1, 0) + n * n.y) * .048f, to = on(P, s, "hand_L", {0, .9988f, -.5605f}); vec2 side(to.x - rim.x, to.z - rim.z); rim += vec3(side.x, 0, side.y) * .45f;      // it leaves over the fingers and lands in the other palm
    float fall = std::sqrt(std::max(rim.y - to.y, .02f) / 4.9f); vec3 v = vec3(side.x, 0, side.y) * (.55f / fall) + vec3(0, -.12f, 0); Burst& g = oil(rim, t, 16, v, .05f, glm::length(v) * .9f, glm::length(v) * 1.1f, .03f); last(g, fall * .85f, fall, .03f); size(g, .0025f, .0050f); g.color = vec3(1.f, .95f, .74f); g.gain = 1; g.drag = .2f;     // grains: drops keep at least a pixel, puffs of this size vanish
  }
'''


def main(e, dry):
    def edit(path, pairs):
        p = os.path.join(e, path); t = open(p).read()
        for done, old, new in pairs:
            if done in t:
                print('already there:', path, done); continue
            assert t.count(old) == 1, (path, 'text not found', old[:80])
            t = t.replace(old, new); print('patched:', path, done)
        if not dry:
            open(p, 'w').write(t)
    h = open(os.path.join(e, 'src/app/own.h')).read().split('\n')
    line = next(q for q in h if 'static const Finish brass' in q)
    box = next(q for q in h if q.startswith('struct Instruments {'))
    ret = next(q for q in h if 'return f.name == "brass" ? &brass' in q)
    edit('src/app/own.h', [(' anubis{{', line, line.rstrip(';') + FINISH + ';'), ('"anubis" ? &anubis', ret, ret.replace(': nullptr;', ': f.name == "anubis" ? &anubis : nullptr;')),
                             ('float fold = 0;', box, box.replace('};', ' float fold = 0; };')),
                             ('inline void cover(', '}  // namespace kb::own', COVER + '}  // namespace kb::own')])
    p = os.path.join(e, 'src/app/app.cpp'); t = open(p).read()
    if 'own::cover(' in t:
        print('already there:', 'src/app/app.cpp', 'own::cover(')
    else:
        t, k = re.subn(r'for \(int i = 0; i < 2; i\+\+\) (own::drive\([^;]*\);)', r'for (int i = 0; i < 2; i++) { \1 own::cover(fighter[i], match.now.parts[i].head >= 32, f.dt, dials[i], pose[i]); }', t)
        assert k == 2, 'app.cpp: own::drive not found twice'
        print('patched: src/app/app.cpp own::cover(')
        if not dry:
            open(p, 'w').write(t)
    edit('src/fx/fx.cpp', [('void sand(int s', '  // Echo is made of springs:', SAND + '  // Echo is made of springs:'),
                           ('sand(s, clock', '      if (id[s] == 5 && own_[s] && now != tick) spring(', '      if (sand_[s] && now != tick && b.hp > 0) sand(s, clock, poses);\n      if (id[s] == 5 && own_[s] && now != tick) spring('),
                           ('sand_[2] = {}', 'bool steam[2] = {}, own_[2] = {};', 'bool steam[2] = {}, own_[2] = {}, sand_[2] = {};'),
                           ('sand_[s] = ', 'steam[s] = fighters[s].name == "brass";', 'steam[s] = fighters[s].name == "brass"; sand_[s] = fighters[s].name == "anubis" && fighters[s].skeleton().find("x_collar_01_L") >= 0;')])
    BARE = 'select(vec3f(.55, .53, .50), vec3f(.235, .205, .180), old), bare)'
    edit('shaders/mesh.wgsl', [('let solid = ', '    base = vec4f(mix(base.rgb, ' + BARE, '''    // key.w between 1 and 1.5: the body is solid metal. A blow bares it bright, with a dark dent round the bite; under blue enamel lies copper
    let solid = who.key.w > 1.1 && who.key.w < 1.5; let blue = smoothstep(.02, .10, base.b - base.r);
    if (solid) { let dent = smoothstep(t - .09, t - .01, wm.r) * wm.b * smoothstep(0., .15, d); base = vec4f(base.rgb * (1. - .60 * dent), base.a); rough = mix(rough, .62, dent); }
    base = vec4f(mix(base.rgb, select(''' + BARE.replace('old), bare)', 'old), mix(vec3f(.80, .56, .30), vec3f(.72, .30, .16), blue), solid), bare)'))])
    thin = '    let thin = 1. - mix(.6, .92, own.y)'
    edit('shaders/mesh.wgsl', [('let solidBody = ', thin, '''    let solidBody = fighters[max(v.d.y, 0)].key.w > 1.1 && fighters[max(v.d.y, 0)].key.w < 1.5;      // gold stays gold: most of the hue of the light is taken back, and a plate that faces the key lamp saturates instead of burning white
    if (solidBody) { spec = mix(spec, f0 * (luma(spec) / max(luma(f0), 1e-3)), .72 * metal); let y = luma(spec + coatSpec); let hold = select(1., (.25 + (y - .25) / (1. + (y - .25) * 4.5)) / max(y, 1e-3), y > .25); spec *= hold; coatSpec *= hold; }
''' + thin)])
    edit('shaders/mesh.wgsl', [('select(.7, 0., solid)', 'metalV *= 1. - .7 * who.own.y * wm.b;', 'metalV *= 1. - select(.7, 0., solid) * who.own.y * wm.b;')])      # his gold is metal through and through: with a third of it as dull paint it goes cream white under the key lamp
    edit('src/physics/secondary.cpp', [('{"anubis", "ear"', 'const Said kSaid[] = {', 'const Said kSaid[] = {{"anubis", "ear", Kind::Soft}, {"anubis", "collar", Kind::Soft}, {"anubis", "loin", Kind::Soft}, {"anubis", "cape", Kind::Soft}, ')])
    p = os.path.join(e, 'assets/manifest.json'); m = json.load(open(p))
    if m['fighters'].get('anubis') != 'fighters/anubis.kbm':
        m['fighters']['anubis'] = 'fighters/anubis.kbm'; print('patched: manifest')
        if not dry:
            json.dump(m, open(p, 'w'), indent=1)
    p = os.path.join(e, 'assets/fighters/clips/shared.kba')
    with open(p, 'rb' if dry else 'r+b') as f:
        f.seek(32); b, = struct.unpack('<I', f.read(4)); print('shared.kba robots', b, '->', b | 128)      # Header::robots, src/anim/format.h
        if not dry:
            f.seek(32); f.write(struct.pack('<I', b | 128))


if __name__ == '__main__':
    main(sys.argv[1], '--dry' in sys.argv)
