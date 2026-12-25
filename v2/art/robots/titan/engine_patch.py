"""The lines TITAN needs in the engine, as exact text replacements. Safe to run twice; stops if the engine's text has moved on.

    python3 engine_patch.py ENGINE_DIR [--dry]

own.h     his finish. The second value of `own` keeps water off him, the third is the light line of the air behind a robot: his
          hull faces it at a grazing angle and turned white with it. key.w = 2 marks an old robot of many coats (below).
mesh.wgsl only for key.w > 1.5, no other robot changes: most of the hue of coloured light is taken back from his matte body;
          blows show dark old steel with a rust rim instead of white metal,
          and in a mirror match the crate and the repair plate are repainted too, not only the olive."""
import os
import sys

FINISH = ', titan{{1, .97f, .16f, 0}, {.069f, .080f, .026f, 2}, {1.28f, 1.42f, 1.20f}, 1.6f, .10f}'
OLD_CHIP = "base = vec4f(mix(base.rgb, vec3f(.55, .53, .50), bare) * (1. - d * .35 * wm.g), base.a);"
NEW_CHIP = ("let old = who.key.w > 1.5; let rim = select(0., smoothstep(t - .10, t - .01, wm.r) * wm.b * smoothstep(0., .15, d), old); base = vec4f(mix(base.rgb, vec3f(.150, .043, .014), rim * .85), base.a);      // an old coat: rust creeps under it round every blow\n    "
            "base = vec4f(mix(base.rgb, select(vec3f(.55, .53, .50), vec3f(.235, .205, .180), old), bare) * (1. - d * .35 * wm.g), base.a);")
OLD_TINT = "        base = vec4f(mix(c, vec3f(who.count.zw, who.tint.z) * min(luma(c) / luma(k), 1.5), same * who.tint.w), base.a);\n"
NEW_TINT = OLD_TINT + ("        if (who.key.w > 1.5) {      // his other coats too: turquoise becomes mustard, red primer slate\n"
                       "          let m = max(max(c.r, max(c.g, c.b)), 1e-3); let sea = smoothstep(.12, .30, (min(c.g, c.b) - c.r) / m) * smoothstep(.10, .50, paint); let red = smoothstep(.45, .62, (c.r - max(c.g, c.b)) / m) * smoothstep(.55, .9, paint);\n"
                       "          base = vec4f(base.rgb * mix(vec3f(1.), vec3f(.72, .70, .64), same * who.tint.w), base.a);\n"
                       "          base = vec4f(mix(mix(base.rgb, vec3f(1.28, .74, .10) * luma(c), sea), vec3f(.62, 1.02, 1.30) * luma(c), red), base.a);\n        }\n")

OLD_HUE = '    if (own.w > 0.) { diffuse *= mix(1., (.26 + .74'
NEW_HUE = ("    if (fighters[max(v.d.y, 0)].key.w > 1.5) { diffuse = mix(diffuse, vec3f(luma(diffuse)), .75); }      // rust and olive stay what they are under coloured neon: most of the hue of the light is taken back, never its strength\n"
           + OLD_HUE)


def main(e, dry):
    def edit(path, pairs):
        p = os.path.join(e, path)
        t = open(p).read()
        for done, old, new in pairs:
            if done in t:
                print('already there:', path, done[:40])
                continue
            assert t.count(old) == 1, (path, 'text not found', old[:80])
            t = t.replace(old, new)
            print('patched:', path, done[:40])
        if not dry:
            open(p, 'w').write(t)
    h = open(os.path.join(e, 'src/app/own.h')).read()
    line = next(q for q in h.split('\n') if 'static const Finish brass' in q)
    ret = next(q for q in h.split('\n') if 'return f.name == "brass" ? &brass' in q)
    edit('src/app/own.h', [(' titan{{', line, line.rstrip(';') + FINISH + ';'), ('"titan" ? &titan', ret, ret.replace(': nullptr;', ': f.name == "titan" ? &titan : nullptr;'))])
    edit('shaders/mesh.wgsl', [('who.key.w > 1.5; let rim', OLD_CHIP, NEW_CHIP), ('his other coats too', OLD_TINT, NEW_TINT), ('stay what they are under', OLD_HUE, NEW_HUE)])


main(sys.argv[1], '--dry' in sys.argv)
