"""Whole robot build in one call: high mesh, game mesh, atlas, bakes, GLB, JSON.

    from kit import pipeline
    pipeline.robot('volt', build, skeleton, palette, folder, size=2048)

build(S) returns a scene.Robot; it is called twice, for high and game quality.
"""
import os
import time
import bpy
from . import bake, export, materials, scene
from .quality import quality

# Atlas sets: a gets what the camera frames closest, b the limbs.
SETS = {'a': ('core', 'head', 'pauldron_L', 'pauldron_R', 'wound_head', 'cap_head', 'wound_arm_L', 'wound_arm_R'),
        'b': ('arm_L', 'arm_R', 'leg_L', 'leg_R', 'shin_L', 'shin_R', 'wound_leg_L', 'wound_leg_R',
              'cap_arm_L', 'cap_arm_R', 'cap_leg_L', 'cap_leg_R')}


def robot(name, build, skeleton, palette, folder, size=2048, samples=16, high=True, extra=None, sets=SETS, weight=None):
    """Writes <folder>/<name>.glb, <name>.json and textures/. high=False skips the
    bakes (placeholder materials) for quick rig and size checks. weight: texel
    density per module, default 1.0. Returns the sidecar dict."""
    t = time.time()
    log = lambda *a: print(f'[{time.time() - t:6.1f}s]', *a, flush=True)
    scene.reset()
    bpy.context.scene.render.engine = 'CYCLES'
    materials.palette(name, **palette)
    S = skeleton()
    with quality('game'):
        r = build(S)
    arm, lo = r.build(wounds=True, tri=True)
    log('game mesh', sum(r.stats().values()), 'triangles in the file')
    known = {m for s in sets.values() for m in s}
    lo, loose = bake.split_unbaked(lo)
    decals = {m: o for m, o in lo.items() if m.startswith('decal')}
    lo = {m: o for m, o in lo.items() if m not in decals}
    missing = set(lo) - known
    if missing:
        raise KeyError(f'modules without atlas set: {missing}')
    groups = {k: {m: lo[m] for m in s if m in lo} for k, s in sets.items()}
    groups = {k: g for k, g in groups.items() if g}         # a half-built robot may lack a set
    for g in groups.values():
        bake.unwrap(list(g.values()), weight={o.name: (weight or {}).get(m, .7 if m.startswith(('wound', 'cap')) else 1.0) for m, o in g.items()})
    for k, g in groups.items():
        log(f'set {k}: {bake.density(g.values(), size):.0f} texels per metre')
    if high:
        # bake against original materials on the low mesh, then swap
        col = bpy.data.collections.new('high')
        bpy.context.scene.collection.children.link(col)
        with quality('high'):
            rh = build(S)
        _, hi = rh.build(arm, wounds=True, suffix='_hi', collection=col)
        hi, _ = bake.split_unbaked(hi)          # glow and glass must not bake onto the surface below
        log('high mesh', sum(rh.stats().values()), 'triangles')
        for o in [*loose.values(), *decals.values()]:
            o.hide_render = True
        tex = os.path.join(folder, 'textures')
        for k, g in groups.items():
            # wounds sit where intact parts are: keep them out of each other's AO
            for part in (False, True):
                sub = {m: o for m, o in g.items() if m.startswith(('wound', 'cap')) == part}
                if not sub:
                    continue
                for m, o in hi.items():
                    o.hide_render = m.startswith(('wound', 'cap')) != part
                for q, h in groups.items():
                    for o in h.values():
                        o.hide_render = True
                bake.bake_set(name, k, sub, {m: hi[m] for m in sub}, size, samples)
            maps = bake.finish_set(name, k, tex)
            bake.assign(list(g.values()), bake.textured(name, k, maps))
            log('set', k, 'done')
        for o in list(col.objects):
            bpy.data.objects.remove(o)
    objs = [*lo.values(), *loose.values(), *decals.values()]
    for o in objs:
        o.hide_render = o.get('kb_module', '').startswith(('wound_', 'cap_', 'decal_flip'))
    for m in {m for o in objs for m in o.data.materials}:
        materials.flatten(m)
    os.makedirs(folder, exist_ok=True)
    export.robot(os.path.join(folder, name + '.glb'), arm, objs)
    d = export.sidecar(os.path.join(folder, name + '.json'), name, S, objs, {'atlas': {k: list(g) for k, g in groups.items()}, **(extra or {})})
    log('exported', d['triangles'], 'visible triangles')
    return d

