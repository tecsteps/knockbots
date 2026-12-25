"""What ONYX needs in the engine, as exact text replacements. Safe to run twice; stops if the engine's text has moved on.

    python3 engine_patch.py ENGINE_DIR [--dry]

own.h      its finish. own: gain of the fire, how calm water and small edges are, the light line of the air on its rim, form
           shadow. key: the crimson enamel, so that a second paint changes that and leaves the steel; key.w 1.25 marks black steel.
           tone: gain on its plates. Last two: gain of the eyes and grates, least glow of a fracture.
mesh.wgsl  only for key.w between 1.1 and 1.5: black steel takes most of the hue out of coloured light and less of its gloss (no lilac
           in Neon Heights, no gold in Blackout), and red lead primer stands round every chip.
fx         the trail of the Rift Claw starts at the four real claw tips, four thin lines that are cold after 0.2 s."""
import os
import sys

ON = 'who.key.w > 1.1 && who.key.w < 1.5'
EDITS = [
    ('src/app/own.h', ' onyx{{', [
        (None, 'static const Finish brass', lambda l: l.rstrip(';') + ', onyx{{1.6f, .86f, .30f, 0}, {.062f, .0042f, .0056f, 1.25f}, {.92f, .92f, .92f}, 4.0f, .16f};'),
        (None, 'return f.name == "brass" ? &brass', lambda l: l.replace(': nullptr;', ': f.name == "onyx" ? &onyx : nullptr;'))]),
    ('shaders/mesh.wgsl', 'black steel', [
        (None, 'let old = who.key.w > 1.5; let rim = select(0.,', lambda l: l + '\n    if (' + ON + ') { base = vec4f(mix(base.rgb, vec3f(.135, .046, .026), smoothstep(t - .07, t - .015, wm.r) * wm.b * smoothstep(0., .15, d) * .9), base.a); }      // black steel under red lead: the primer shows round every blow'),
        (None, 'if (mat.light.x > .5) { emissive *= select(select(who.tint.x', lambda l: l + '\n    if (LAMPS && ' + ON + ') { emissive *= 2.6; }      // its fire is the lamp of the dark arena'),
        (None, '// rust and olive stay what they are', lambda l: l + '\n    let who = fighters[max(v.d.y, 0)]; if (' + ON + ') { diffuse = mix(diffuse, vec3f(luma(diffuse)), .60); spec = mix(spec, vec3f(luma(spec)), .55) * .62; coatSpec = mix(coatSpec, vec3f(luma(coatSpec)), .35) * .70; }      // black steel stays black under coloured light'),
        (None, 'c *= frame.lamps[i].own; }        // its own fists', lambda l: l + '\n      if (FIGHTER) { let who = fighters[max(v.d.y, 0)]; if (' + ON + ') { c = mix(c, vec3f(luma(c)), .35) * .20; } }      // and before the headlamps of Blackout')]),
    ('src/fx/draw.h', '2 sides x 4 claws', [(None, 'constexpr int kTrails = 6', lambda l: l.replace('kTrails = 6', 'kTrails = 8').replace('2 sides x 3 claws', '2 sides x 4 claws'))]),
    ('src/fx/fx.cpp', 'index_03_', [
        (None, 'bool on = id[s] == 9 && b.action() == Signature && b.frame >= 9', lambda l: l.replace('b.frame >= 9 ', 'b.frame >= 10 ')),
        (None, 'for (int k = 0; k < 3; k++) { vec4* q = trail[s * 3 + k]; vec3 p = tip', lambda l: l.replace('for (int k = 0; k < 3; k++) { vec4* q = trail[s * 3 + k]; vec3 p = tip + across * (float(k - 1) * .058f);',
            'static const char* const claws[4] = {"index_03_", "middle_03_", "ring_03_", "pinky_03_"}; const char* side = hand(f.match, s) == HandL ? "L" : "R";\n    for (int k = 0; k < 4; k++) { vec4* q = trail[s * 4 + k]; vec3 p = tip + across * ((float(k) - 1.5f) * .040f); if (int c = skel[s]->find(std::string(claws[k]) + side); c >= 0) { const mat4& C = P[s].world[size_t(c)]; p = vec3(C[3]) + glm::normalize(vec3(C[1])) * .085f; }')),
        (None, 'void clear(int s) { for (int k = 0; k < 3; k++)', lambda l: l.replace('k < 3', 'k < 4').replace('s * 3 + k', 's * 4 + k')),
        (None, 'if (id[s] == 9) for (int k = 0; k < 3; k++) if (trail', lambda l: l.replace('k < 3', 'k < 4').replace('s * 3 + k', 's * 4 + k').replace('x.s0 = k == 1 ? .015f : .011f; x.life1 = .34f; x.gain = 4.5f;', 'x.s0 = k == 3 ? .005f : .0075f; x.life1 = .20f; x.gain = 3.2f;'))]),
]


def main(e, dry):
    todo = []
    for f, mark, subs in EDITS:
        p = os.path.join(e, f)
        t = open(p).read()
        if mark in t:
            print('already there:', f)
            continue
        L = t.split('\n')
        for _, key, fn in subs:
            i = [k for k, q in enumerate(L) if key in q]
            assert len(i) == 1, f'{f} has moved on ({key!r} found {len(i)} times): do this one by hand'
            new = fn(L[i[0]])
            assert new != L[i[0]], f'{f}: nothing replaced at {key!r}'
            L[i[0]] = new
        todo.append((p, '\n'.join(L)))
    for p, t in todo:                                                      # all or nothing
        print('patched:', p) if not dry else print('would patch:', p)
        if not dry:
            open(p, 'w').write(t)


main(sys.argv[1], '--dry' in sys.argv)
