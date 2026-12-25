"""High to low: UVs, texture sets, packed maps, push-pull fill, PNG output.

    bake.unwrap(list(lo.values()))
    bake.bake_set('volt', 'a', lo, hi, size=2048)      repeat for more layers
    maps = bake.finish_set('volt', 'a', folder)
    bake.assign(lo.values(), bake.textured('volt', 'a', maps))
pipeline.robot() does all of this.

Maps per set (see CONTRACT.md): _bc sRGB colour, _nm tangent normal (+Y),
_orm occlusion/roughness/metal, _wm wear order/cavity/paint mask.
"""
import math
import os
import bpy
import numpy as np

UNBAKED = ('glow', 'glass')           # materials that stay their own primitives


def _select(obs, active=None):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.hide_viewport = False
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or obs[0]


METHOD = 'AABB'        # exact shapes take up to a minute with FRACTION margins and gain 0-5 % density


def unwrap(obs, margin=.0010, angle=66.0, weight=None, aw=.0):
    """Smart-project all objects into one shared 0..1 square without overlaps.
    weight: optional {object name: texel density factor}."""
    for o in obs:
        if not o.data.uv_layers:
            o.data.uv_layers.new(name='UVMap')
    _select(obs)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0, area_weight=aw, correct_aspect=False)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in obs:
        k = (weight or {}).get(o.name, 1.0)
        if k != 1.0:
            a = np.empty(len(o.data.loops) * 2, 'f')
            o.data.uv_layers.active.data.foreach_get('uv', a)
            o.data.uv_layers.active.data.foreach_set('uv', a * k)
    _select(obs)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=margin, shape_method=METHOD)
    bpy.ops.object.mode_set(mode='OBJECT')


def density(obs, size):
    """Mean texels per metre of triangulated objects."""
    uv_area = area = 0.0
    for o in obs:
        n = len(o.data.loops)
        uv, vi = np.empty(n * 2, 'f'), np.empty(n, 'i')
        co = np.empty(len(o.data.vertices) * 3, 'f')
        o.data.uv_layers.active.data.foreach_get('uv', uv)
        o.data.loops.foreach_get('vertex_index', vi)
        o.data.vertices.foreach_get('co', co)
        u, p = uv.reshape(-1, 3, 2), co.reshape(-1, 3)[vi].reshape(-1, 3, 3)
        a, b = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
        uv_area += np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() / 2
        area += np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1).sum() / 2
    return size * math.sqrt(uv_area / max(area, 1e-9))


# ------------------------------------------------------------ channel wiring
def _wire(mats, channel):
    """Route tagged channels to the surface as emission. channel: name of a
    KB_ tag, or three names for one RGB bake ('ao' is allowed). Returns undo."""
    undo = []
    for m in mats:
        t = m.node_tree
        out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
        old = out.inputs[0].links[0].from_socket
        new = []
        e = t.nodes.new('ShaderNodeEmission')
        new.append(e)

        def src(k):
            if k == 'ao':
                a = t.nodes.new('ShaderNodeAmbientOcclusion')
                a.samples, a.inputs['Distance'].default_value = 16, .35
                new.append(a)
                return a.outputs['AO']
            return t.nodes['KB_' + k].outputs[0]
        if isinstance(channel, str):
            t.links.new(src(channel), e.inputs[0])
        else:
            c = t.nodes.new('ShaderNodeCombineColor')
            new.append(c)
            for i, k in enumerate(channel):
                t.links.new(src(k), c.inputs[i])
            t.links.new(c.outputs[0], e.inputs[0])
        t.links.new(e.outputs[0], out.inputs[0])
        undo.append((t, old, out, new))

    def restore():
        for t, old, out, new in undo:
            t.links.new(old, out.inputs[0])
            for n in new:
                t.nodes.remove(n)
    return restore


def _target(obs, img):
    """Every material of the low mesh needs the bake image as active node."""
    for o in obs:
        for s in o.material_slots:
            t = s.material.node_tree
            n = t.nodes.get('KB_BAKE') or t.nodes.new('ShaderNodeTexImage')
            n.name, n.image = 'KB_BAKE', img
            t.nodes.active = n


def pushpull(a, ok):
    """Fill invalid texels from valid neighbours; also gives clean mip levels."""
    levels = [(a * ok[..., None], ok.astype('f'))]
    while min(levels[-1][1].shape) > 1:
        c, w = levels[-1]
        f = lambda x: x[0::2, 0::2] + x[1::2, 0::2] + x[0::2, 1::2] + x[1::2, 1::2]
        c, w = f(c), f(w)
        s = np.maximum(w, 1e-6)
        k = np.minimum(w, 1)
        levels.append((c / s[..., None] * k[..., None], k))
    c = levels[-1][0]
    for q, w in levels[-2::-1]:
        c = np.repeat(np.repeat(c, 2, 0), 2, 1)
        c = (c + np.roll(c, 1, 0) + np.roll(c, 1, 1) + np.roll(c, (1, 1), (0, 1))) / 4
        c = q + c * (1 - w[..., None])
    return c


def save_png(path, rgb, srgb=False):
    """rgb: float array (h, w, 3), bottom row first, linear."""
    if srgb:
        rgb = np.where(rgb <= .0031308, rgb * 12.92, 1.055 * np.maximum(rgb, 1e-8) ** (1 / 2.4) - .055)
    h, w = rgb.shape[:2]
    im = bpy.data.images.new('out', w, h, alpha=False, float_buffer=False)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.concatenate([np.clip(rgb, 0, 1), np.ones((h, w, 1))], 2).astype('f').ravel())
    im.filepath_raw, im.file_format = path, 'PNG'
    im.save()
    bpy.data.images.remove(im)


CHANNELS = (('bc', 'color'), ('orm', ('ao', 'rough', 'metal')), ('wm', ('wear', 'cavity', 'paint')), ('nm', None))


def bake_set(robot, tag, lo, hi, size=2048, samples=16, extrusion=.009, reach=.022):
    """lo, hi: {module: object}, same keys; lo objects already share a UV square.
    Render-visible objects outside these modules still occlude. Results collect
    in memory images until finish_set()."""
    s = bpy.context.scene
    engine, smp, den = s.render.engine, s.cycles.samples, s.cycles.use_denoising
    s.render.engine, s.cycles.samples, s.cycles.use_denoising = 'CYCLES', samples, False
    b = s.render.bake
    b.use_selected_to_active, b.use_cage, b.cage_extrusion, b.max_ray_distance = True, False, extrusion, reach
    b.margin, b.use_clear, b.normal_space = 0, False, 'TANGENT'
    b.normal_r, b.normal_g, b.normal_b = 'POS_X', 'POS_Y', 'POS_Z'
    mats = {m for o in hi.values() for m in o.data.materials}
    hidden = {o: o.hide_render for o in lo.values()}
    for name, ch in CHANNELS:
        img = bpy.data.images.get(f'{robot}_{tag}_{name}')
        if img is None:
            img = bpy.data.images.new(f'{robot}_{tag}_{name}', size, size, alpha=True, float_buffer=True)
            img.colorspace_settings.name = 'Non-Color'
            img.pixels.foreach_set(np.zeros(size * size * 4, 'f'))
        _target(lo.values(), img)
        restore = _wire(mats, ch) if ch else (lambda: None)
        for mod, o in lo.items():
            for q in lo.values():
                q.hide_render = q is not o
            _select([hi[mod], o], o)
            bpy.ops.object.bake(type='EMIT' if ch else 'NORMAL')
        restore()
    for o, h in hidden.items():
        o.hide_render = h
    s.render.engine, s.cycles.samples, s.cycles.use_denoising = engine, smp, den


def finish_set(robot, tag, folder):
    """Fill gaps, write the PNGs, drop the memory images. Returns {map: path}."""
    os.makedirs(folder, exist_ok=True)
    out = {}
    for name, _ in CHANNELS:
        img = bpy.data.images[f'{robot}_{tag}_{name}']
        w, h = img.size
        px = np.empty(w * h * 4, 'f')
        img.pixels.foreach_get(px)
        px = px.reshape(h, w, 4)
        ok = px[..., 3] > .5
        if name == 'nm':
            ok &= px[..., 2] > .05
        out[name] = os.path.join(folder, f'{robot}_{tag}_{name}.png')
        save_png(out[name], pushpull(px[..., :3], ok), name == 'bc')
        print(f'BAKED {out[name]} coverage {ok.mean():.2f}', flush=True)
        bpy.data.images.remove(img)
    return out


def split_unbaked(objs):
    """Move glow and glass faces of low modules into objects of their own, so the
    atlas only holds opaque surface. Returns ({module: opaque}, {name: object})."""
    opaque, rest = {}, {}
    for mod, o in objs.items():
        kinds = [m.get('kb_kind') for m in o.data.materials]
        for kind in UNBAKED:
            ids = [i for i, k in enumerate(kinds) if k == kind]
            if not ids:
                continue
            mi = np.empty(len(o.data.polygons), 'i')
            o.data.polygons.foreach_get('material_index', mi)
            sel = np.isin(mi, ids)
            if not sel.any():
                continue
            if sel.all():
                rest[f'{mod}_{kind}'] = o
                break
            _select([o])
            for tool in ('EDIT', 'OBJECT'):
                bpy.ops.object.mode_set(mode=tool)
                if tool == 'EDIT':
                    bpy.ops.mesh.select_all(action='DESELECT')
            o.data.polygons.foreach_set('select', sel)
            bpy.ops.object.mode_set(mode='EDIT')
            bpy.ops.mesh.separate(type='SELECTED')
            bpy.ops.object.mode_set(mode='OBJECT')
            n = next(q for q in bpy.context.selected_objects if q is not o)
            n.name = n.data.name = f'{o.name}_{kind}'
            n['kb_module'] = mod
            rest[f'{mod}_{kind}'] = n
        if o not in rest.values():
            opaque[mod] = o
    return opaque, rest


def textured(robot, tag, maps):
    """glTF-ready material from a baked set."""
    m = bpy.data.materials.new(f'{robot}_{tag}')
    if m.node_tree is None:
        m.use_nodes = True
    t = m.node_tree
    b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')

    def tex(key, srgb=False):
        n = t.nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(maps[key])
        n.image.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
        return n
    t.links.new(tex('bc', True).outputs[0], b.inputs['Base Color'])
    sp = t.nodes.new('ShaderNodeSeparateColor')
    t.links.new(tex('orm').outputs[0], sp.inputs[0])
    t.links.new(sp.outputs[1], b.inputs['Roughness'])
    t.links.new(sp.outputs[2], b.inputs['Metallic'])
    nm = t.nodes.new('ShaderNodeNormalMap')
    t.links.new(tex('nm').outputs[0], nm.inputs['Color'])
    t.links.new(nm.outputs[0], b.inputs['Normal'])
    g = bpy.data.node_groups.get('glTF Material Output') or bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
    if not g.interface.items_tree:
        g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    n = t.nodes.new('ShaderNodeGroup')
    n.node_tree = g
    t.links.new(sp.outputs[0], n.inputs[0])
    m['kb_kind'] = 'opaque'
    return m


def assign(obs, material):
    for o in obs:
        o.data.materials.clear()
        o.data.materials.append(material)
        o.data.polygons.foreach_set('material_index', np.zeros(len(o.data.polygons), 'i'))
        o.data.update()
