"""Pictures from the delivered files only: neon_heights.glb plus the baked lightmaps. No lamp, no
sky light, no fighter. Diffuse = base colour x (lightmap + baked key), emission from the emissive
maps; mirrors see that same baked picture (what planar mirror and probes show at runtime).

    v2/tools/blender.sh v2/art/arenas/neon/baked_only.py BAKE_DIR OUT_DIR name=ex,ey,ez,tx,ty,tz,fov ...
    kind=light: lightmap on white, no textures
"""
import json
import math
import os
import sys
import bpy
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = argv[:2]
KIND = 'full'
B = lambda p: Vector((p[0], -p[2], p[1]))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=f'{SRC}/neon_heights.glb')
J = json.load(open(f'{SRC}/arena.json'))
FOG = J['fog']
S = bpy.context.scene
S.world = bpy.data.worlds.new('black')
S.render.engine = 'CYCLES'
p = bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type = 'METAL'
p.get_devices()
for d in p.devices:
    d.use = d.type == 'METAL'
S.cycles.device = 'GPU'
S.cycles.max_bounces, S.cycles.diffuse_bounces, S.cycles.glossy_bounces, S.cycles.transparent_max_bounces = 3, 0, 2, 64
S.view_settings.view_transform = 'Raw'


def img(f):
    i = bpy.data.images.load(f'{SRC}/{f}', check_existing=True)
    i.colorspace_settings.name = 'Non-Color'
    return i


def film(m):
    from maps import water
    i = next(n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and 'orm' in n.image.name)
    w, h = i.size
    a = np.empty(w * h * 4, 'f4')
    i.pixels.foreach_get(a)
    r = a.reshape(h, w, 4)[..., 0]                           # bottom row first; the engine's v runs downwards
    u, v = np.meshgrid((np.arange(w) + .5) / w, 1 - (np.arange(h) + .5) / h)
    k = water(r, u, v)
    o = bpy.data.images.new(m.name + '_film', w, h, float_buffer=True)
    o.colorspace_settings.name = 'Non-Color'
    o.pixels.foreach_set(np.repeat(k[..., None], 4, 2).astype('f4').ravel())
    return o


def light_by_probes(o):
    """Colour attribute 'sh': shIrradiance() of engine/shaders/_light.wgsl at every corner."""
    P = J['probes']
    nx, ny, nz = P['dim']
    g = np.fromfile(f"{SRC}/{P['file']}", '<f4').reshape(nz, ny, nx, 4, 3)
    me = o.data
    c = np.empty(len(me.vertices) * 3, 'f4')
    me.vertices.foreach_get('co', c)
    c = c.reshape(-1, 3) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)
    p = np.stack([c[:, 0], c[:, 2], -c[:, 1]], -1)
    li = np.empty(len(me.loops), 'i')
    me.loops.foreach_get('vertex_index', li)
    n = np.empty(len(me.loops) * 3, 'f4')
    me.corner_normals.foreach_get('vector', n)
    n = n.reshape(-1, 3) @ np.array(o.matrix_world.to_3x3()).T
    n = np.stack([n[:, 0], n[:, 2], -n[:, 1]], -1)
    q = np.clip((p - P['min']) / (np.array(P['max']) - P['min']), 0, 1) * (np.array(P['dim']) - 1)
    i = np.minimum(q.astype(int), np.array(P['dim']) - 2)
    f = q - i
    s = 0
    for a in (0, 1):
        for b in (0, 1):
            for d in (0, 1):
                w = (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if d else 1 - f[:, 2])
                s = s + w[:, None, None] * g[i[:, 2] + d, i[:, 1] + b, i[:, 0] + a]
    s = s[li]
    L = np.linalg.norm(s[:, 1:], axis=1)
    r = np.minimum(L / np.maximum(s[:, 0], 1e-5), .98)
    t = .5 + .5 * np.einsum('kac,ka->kc', s[:, 1:], n) / np.maximum(L, 1e-6)
    e = 1 + 2 * r
    k = (1 - r) / (1 + r)
    v = s[:, 0] * (k + (1 - k) * (e + 1) * np.maximum(t, 0) ** e)
    at = me.attributes.new('sh', 'FLOAT_COLOR', 'CORNER')
    at.data.foreach_set('color', np.concatenate([v, np.ones((len(v), 1))], 1).astype('f4').ravel())


def convert(m, layer):
    t = m.node_tree
    b = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
    if not b:
        return
    N = lambda k, **a: _n(t, k, a)
    src = lambda i: i.links[0].from_socket if i.links else None
    base, emi, rough, metal, nrm = (src(b.inputs[k]) for k in ('Base Color', 'Emission Color', 'Roughness', 'Metallic', 'Normal'))
    est = b.inputs['Emission Strength'].default_value

    def col(sock, value):
        if sock:
            return sock
        n = N('RGB')
        n.outputs[0].default_value = value
        return n.outputs[0]
    base = col(base, b.inputs['Base Color'].default_value)
    if m.get('kb_wetness'):                                  # the engine's water film: darker, smooth, flat
        w = N('TexImage')
        w.image = film(m)
        k = N('Mix', data_type='RGBA', blend_type='MIX')
        k.inputs[7].default_value = (.46, .46, .46, 1)
        k.inputs[6].default_value = (1, 1, 1, 1)
        t.links.new(w.outputs[0], k.inputs[0])
        q = N('Mix', data_type='RGBA', blend_type='MULTIPLY')
        q.inputs[0].default_value = 1
        t.links.new(base, q.inputs[6])
        t.links.new(k.outputs[2], q.inputs[7])
        base = q.outputs[2]
        r = N('Mix', data_type='FLOAT')
        t.links.new(w.outputs[0], r.inputs[0])
        t.links.new(rough, r.inputs[2])
        r.inputs[3].default_value = .045
        rough = r.outputs[0]
        nm = next(n for n in t.nodes if n.type == 'NORMAL_MAP')
        g = N('Math', operation='MULTIPLY_ADD')
        t.links.new(w.outputs[0], g.inputs[0])
        g.inputs[1].default_value, g.inputs[2].default_value = -.965, 1
        t.links.new(g.outputs[0], nm.inputs['Strength'])
    if m.get('kb_shaft'):
        a = src(b.inputs['Alpha'])
        e, tr, add = N('Emission'), N('BsdfTransparent'), N('AddShader')
        t.links.new(base, e.inputs[0])
        t.links.new(a, e.inputs[1])
        t.links.new(e.outputs[0], add.inputs[0])
        t.links.new(tr.outputs[0], add.inputs[1])
        t.links.new(add.outputs[0], out.inputs[0])
        return
    e1 = N('Emission')
    if layer is not None:
        uv = N('UVMap')
        uv.uv_map = LM
        s = None
        for f in (J['lightmaps'][layer], f'neon_heights_lmkey{layer}.exr')[:1 if layer == 1 else 2]:      # the key does not reach the city
            i = N('TexImage')
            i.image = img(f)
            t.links.new(uv.outputs[0], i.inputs[0])
            if s:
                a = N('VectorMath', operation='ADD')
                t.links.new(s, a.inputs[0])
                t.links.new(i.outputs[0], a.inputs[1])
                s = a.outputs[0]
            else:
                s = i.outputs[0]
        x = N('Mix', data_type='RGBA', blend_type='MULTIPLY')
        x.inputs[0].default_value = 1
        t.links.new(s, x.inputs[6])
        if KIND == 'light':
            x.inputs[7].default_value = (.8, .8, .8, 1)
        else:
            t.links.new(base, x.inputs[7])
        dif = x.outputs[2]
        if metal and KIND != 'light':
            y = N('Mix', data_type='RGBA', blend_type='MIX')
            t.links.new(metal, y.inputs[0])
            t.links.new(dif, y.inputs[6])
            y.inputs[7].default_value = (0, 0, 0, 1)
            dif = y.outputs[2]
        t.links.new(dif, e1.inputs[0])
    else:                                                    # thin parts: probe volume, evaluated per vertex like the engine does per pixel
        at = N('Attribute')
        at.attribute_name = 'sh'
        x = N('Mix', data_type='RGBA', blend_type='MULTIPLY')
        x.inputs[0].default_value = 1
        t.links.new(at.outputs[0], x.inputs[6])
        if KIND == 'light':
            x.inputs[7].default_value = (.8, .8, .8, 1)
        else:
            t.links.new(base, x.inputs[7])
        dif = x.outputs[2]
        if metal and KIND != 'light':
            y = N('Mix', data_type='RGBA', blend_type='MIX')
            t.links.new(metal, y.inputs[0])
            t.links.new(dif, y.inputs[6])
            y.inputs[7].default_value = (0, 0, 0, 1)
            dif = y.outputs[2]
        t.links.new(dif, e1.inputs[0])
    sh = e1.outputs[0]
    if emi or est and sum(b.inputs['Emission Color'].default_value[:3]) > 0 and b.inputs['Emission Color'].links:
        e2, add = N('Emission'), N('AddShader')
        t.links.new(emi, e2.inputs[0])
        e2.inputs[1].default_value = est
        t.links.new(sh, add.inputs[0])
        t.links.new(e2.outputs[0], add.inputs[1])
        sh = add.outputs[0]
    if KIND != 'light' and 'sky' not in m.name:
        g = N('BsdfPrincipled')                                # specular part only: black diffuse
        g.inputs['Base Color'].default_value = (0, 0, 0, 1)
        if metal:
            y = N('Mix', data_type='RGBA', blend_type='MIX')
            t.links.new(metal, y.inputs[0])
            y.inputs[6].default_value = (0, 0, 0, 1)
            t.links.new(base, y.inputs[7])
            t.links.new(y.outputs[2], g.inputs['Base Color'])
            t.links.new(metal, g.inputs['Metallic'])
        for q, k in ((rough, 'Roughness'), (nrm, 'Normal')):
            if q:
                t.links.new(q, g.inputs[k])
            elif k == 'Roughness':
                g.inputs[k].default_value = b.inputs[k].default_value
        add = N('AddShader')
        t.links.new(sh, add.inputs[0])
        t.links.new(g.outputs[0], add.inputs[1])
        sh = add.outputs[0]
    fogmix(t, sh, out, N)


def _n(t, k, a):
    n = t.nodes.new('ShaderNode' + k)
    for q, v in a.items():
        setattr(n, q, v)
    return n


def fogmix(t, sh, out, N):
    lp, geo, sp, inc = N('LightPath'), N('NewGeometry'), N('SeparateXYZ'), N('SeparateXYZ')
    t.links.new(geo.outputs['Position'], sp.inputs[0])
    t.links.new(geo.outputs['Incoming'], inc.inputs[0])

    def ma(op, a, b=0.0):
        n = N('Math', operation=op)
        for i, v in enumerate((a, b)):
            if hasattr(v, 'links'):
                t.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]
    L, k = lp.outputs['Ray Length'], FOG['falloff']
    dy = ma('MULTIPLY', ma('MULTIPLY', inc.outputs[2], L), -1.0)
    eye = ma('SUBTRACT', sp.outputs[2], dy)
    dys = ma('ADD', dy, 1.3e-3)
    h = ma('MULTIPLY', ma('EXPONENT', ma('MULTIPLY', ma('SUBTRACT', eye, FOG['height']), -k)), ma('DIVIDE', ma('SUBTRACT', 1.0, ma('EXPONENT', ma('MULTIPLY', dys, -k))), ma('MULTIPLY', dys, k)))
    f = ma('SUBTRACT', 1.0, ma('EXPONENT', ma('MULTIPLY', ma('MULTIPLY', L, h), -FOG['density'])))
    e, x = N('Emission'), N('MixShader')
    e.inputs[0].default_value = (*FOG['color'], 1)
    t.links.new(f, x.inputs[0])
    t.links.new(sh, x.inputs[1])
    t.links.new(e.outputs[0], x.inputs[2])
    t.links.new(x.outputs[0], out.inputs[0])


LM = None
KIND = next((a[5:] for a in argv if a.startswith('kind=')), 'full')
done = {}
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    lay = o.get('kb_lightmap', o.data.get('kb_lightmap'))
    if lay is not None:
        LM = o.data.uv_layers[1].name
    else:
        light_by_probes(o)
    for i, m in enumerate(o.data.materials):
        if (m.name, lay) not in done:
            c = m.copy()
            convert(c, lay)
            done[m.name, lay] = c
        o.data.materials[i] = done[m.name, lay]
for a in argv[2:]:
    n, v = a.split('=', 1)
    if n in ('kind', 'spp', 'size'):
        continue
    v = [float(q) for q in v.split(',')]
    c = bpy.data.cameras.new(n)
    c.sensor_fit, c.angle, c.clip_end, c.clip_start = 'VERTICAL', math.radians(v[6]), 3000, .05
    o = bpy.data.objects.new(n, c)
    S.collection.objects.link(o)
    o.location = B(v[:3])
    o.rotation_euler = (B(v[3:6]) - B(v[:3])).to_track_quat('-Z', 'Y').to_euler()
    S.camera = o
    S.render.resolution_x, S.render.resolution_y = 1920, 1080
    S.cycles.samples, S.cycles.use_denoising = 128, True
    S.render.image_settings.file_format, S.render.image_settings.color_mode, S.render.image_settings.color_depth = 'OPEN_EXR', 'RGB', '32'
    S.render.filepath = f'{OUT}/baked_{n}.exr'
    bpy.ops.render.render(write_still=True)
