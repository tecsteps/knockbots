"""Arena baking for the engine: one Blender scene in, arena.json + GLB + EXRs out.

    A = Arena(out_dir, 'ironworks')
    A.key(pos, target, w, h, radiance)         engine coordinates (x right, y up, z to the camera)
    A.rim(pos, target, w, h, radiance)         fighters only; never in the bake
    A.lightmaps([[objects of layer 0], [objects of layer 1]], size=2048)
    A.probes((-7, .1, -4), (7, 4.5, 4), (15, 6, 9))
    A.reflection((0, 1.4, 1), box_min, box_max)
    A.finish(fog=..., grade=..., points=...)

What goes where: static lights, emitters and sky are baked with all bounces.
The key light's direct part is left out and stored as a visibility mask, because
the engine evaluates it live (fighters cast real shadows). Its bounces are baked.
Radiance is linear W/sr/m2, the same number the runtime uses.
"""
import json
import math
import os
import sys
import time
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
AREA_POWER = math.pi                 # Watt per unit radiance and square metre; checked by calibrate()
B = lambda p: Vector((p[0], -p[2], p[1]))          # engine -> Blender
E = lambda v: [round(v[0], 5), round(v[2], 5), round(-v[1], 5)]


def gpu():
    p = bpy.context.preferences.addons['cycles'].preferences
    if os.environ.get('KB_BAKE_CPU'):
        return 'CPU'
    try:
        p.compute_device_type = 'METAL' if sys.platform == 'darwin' else 'OPTIX'
        p.get_devices()
        for d in p.devices:
            d.use = d.type != 'CPU'
        return 'GPU' if any(d.use for d in p.devices) else 'CPU'
    except TypeError:
        return 'CPU'


def select(obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def pixels(im):
    a = np.empty(im.size[0] * im.size[1] * 4, 'f4')
    im.pixels.foreach_get(a)
    return a.reshape(im.size[1], im.size[0], 4)


def save_exr(path, a):
    h, w = a.shape[:2]
    im = bpy.data.images.new('exr', w, h, alpha=False, float_buffer=True)
    im.colorspace_settings.name = 'Non-Color'
    px = np.ones((h, w, 4), 'f4')
    px[..., :3] = a[..., :3]
    im.pixels.foreach_set(px.ravel())
    s = bpy.context.scene.render.image_settings
    im.filepath_raw, im.file_format = path, 'OPEN_EXR'
    im.save()
    bpy.data.images.remove(im)
    del s


class Arena:
    def __init__(self, out, name, samples=256):
        self.out, self.name, self.samples, self.t = out, name, samples, time.time()
        os.makedirs(out, exist_ok=True)
        s = bpy.context.scene
        s.render.engine = 'CYCLES'
        s.cycles.device = gpu()
        s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces = 10, 6, 4
        s.cycles.sample_clamp_indirect = 20
        s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
        s.view_settings.view_transform = 'Raw'
        self.d = dict(model=f'{name}.kbm', reflections=[], lightmaps=[], keymasks=[], floorY=0)
        self.layers = []
        self.log('device', s.cycles.device)

    def log(self, *a):
        print(f'[{time.time() - self.t:6.1f}s]', *a, flush=True)

    # ------------------------------------------------------------- lights
    def _rect(self, name, pos, target, w, h, radiance, softness=1.0, shadow=1.0):
        p, t = B(pos), B(target)
        z = (p - t).normalized()                         # Blender lights shine along -Z
        x = Vector((0, 0, 1)).cross(z).normalized() if abs(z.z) < .99 else Vector((1, 0, 0))
        y = z.cross(x)
        m = Matrix((x, y, z)).transposed().to_4x4()
        m.translation = p
        # Runtime rects shine along right x up, so right is mirrored.
        self.d[name] = dict(pos=E(p), right=E(-x), up=E(y), w=w / 2, h=h / 2, color=[round(c, 4) for c in radiance], softness=softness, shadow=shadow)
        return m

    def key(self, pos, target, w, h, radiance, softness=1.0):
        m = self._rect('key', pos, target, w, h, radiance, softness)
        l = bpy.data.lights.new('KEY', 'AREA')
        l.shape, l.size, l.size_y = 'RECTANGLE', w, h
        k = max(radiance)
        l.color, l.energy = [c / k for c in radiance], k * w * h * AREA_POWER
        self.keylight = bpy.data.objects.new('KEY', l)
        self.keylight.matrix_world = m
        bpy.context.collection.objects.link(self.keylight)
        self.keylight.visible_glossy = self.keylight.visible_camera = False
        return self.keylight

    def rim(self, pos, target, w, h, radiance, softness=1.0):
        self._rect('rim', pos, target, w, h, radiance, softness)

    def calibrate(self):
        """Radiance of a unit area light, measured on a white card 10 m away.
        Must be 1, or the bake and the runtime disagree about AREA_POWER."""
        s = bpy.context.scene
        l = bpy.data.lights.new('CAL', 'AREA')
        l.size, l.energy = 1, AREA_POWER * 1000
        o = bpy.data.objects.new('CAL', l)
        c = bpy.data.objects.new('CALCAM', bpy.data.cameras.new('CALCAM'))
        me = bpy.data.meshes.new('CAL')
        me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
        m = bpy.data.materials.new('CAL')
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value, b.inputs['Specular IOR Level'].default_value = (1, 1, 1, 1), 0
        me.materials.append(m)
        q = bpy.data.objects.new('CAL', me)
        for k in (o, c, q):
            bpy.context.collection.objects.link(k)
        o.location, c.location, q.location = (500, 500, 510), (500, 500, 501), (500, 500, 500)
        c.data.angle = .1
        old, s.camera = s.camera, c
        v = float(self._render(16, 8, 64, 'cal')[4, 8, 1]) * math.pi * 100 / 1000
        s.camera = old
        for k in (o, c, q):
            bpy.data.objects.remove(k)
        self.log('area light radiance per unit:', round(v, 4))
        return v

    def _render(self, w, h, spp, tag, denoise=False):
        s, r = bpy.context.scene, bpy.context.scene.render
        r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
        s.cycles.samples, s.cycles.use_denoising = spp, denoise
        r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = 'OPEN_EXR', 'RGB', '32'
        r.filepath = os.path.join(self.out, f'{self.name}_{tag}.exr')
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(r.filepath)
        im.colorspace_settings.name = 'Non-Color'
        a = pixels(im)
        bpy.data.images.remove(im)
        return a

    def _others(self, on):
        """Everything that emits except the key: lights, emissive materials, world."""
        for o in bpy.data.objects:
            if o.type == 'LIGHT' and o is not self.keylight:
                o.hide_render = not on
        for m in bpy.data.materials:
            for n in (m.node_tree.nodes if m.node_tree else ()):
                if n.type == 'BSDF_PRINCIPLED':
                    i = n.inputs['Emission Strength']
                    if '_e' not in m:
                        m['_e'] = i.default_value
                    i.default_value = m['_e'] if on else 0
        w = bpy.context.scene.world
        if w and w.node_tree:
            for n in w.node_tree.nodes:
                if n.type == 'BACKGROUND':
                    i = n.inputs['Strength']
                    if '_e' not in w:
                        w['_e'] = i.default_value
                    i.default_value = w['_e'] if on else 0

    # -------------------------------------------------------------- baking
    def _bake(self, obs, size, spp, passes, margin=0):
        s = bpy.context.scene
        im = bpy.data.images.new('bake', size, size, alpha=False, float_buffer=True)
        im.colorspace_settings.name = 'Non-Color'
        added = []
        for m in {q for o in obs for q in o.data.materials if q}:
            n = m.node_tree.nodes.new('ShaderNodeTexImage')
            n.image = im
            m.node_tree.nodes.active = n
            added.append((m, n))
        select(obs)
        s.cycles.samples, s.cycles.use_denoising = spp, False
        s.render.bake.margin = margin
        bpy.ops.object.bake(type='DIFFUSE', pass_filter=passes, use_clear=True, margin=margin, target='IMAGE_TEXTURES')
        a = pixels(im)[..., :3].copy()
        for m, n in added:
            m.node_tree.nodes.remove(n)
        bpy.data.images.remove(im)
        return a

    def _light(self, obs, size, spp, margin=0):
        """Irradiance / pi without the key's direct light."""
        k = self.keylight
        k.hide_render = True
        a = self._bake(obs, size, spp, {'DIRECT', 'INDIRECT'}, margin)
        k.hide_render = False
        self._others(False)
        b = self._bake(obs, size, spp, {'INDIRECT'}, margin)
        self._others(True)
        return a + b

    def _denoise(self, a):
        """Open Image Denoise through the compositor; charts are protected by their margin."""
        h, w = a.shape[:2]
        f = os.path.join(self.out, 'noisy.exr')
        save_exr(f, a)
        s, im = bpy.context.scene, bpy.data.images.load(f)
        im.colorspace_settings.name = 'Non-Color'
        t = bpy.data.node_groups.new('denoise', 'CompositorNodeTree')
        t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        i, d, o = (t.nodes.new(k) for k in ('CompositorNodeImage', 'CompositorNodeDenoise', 'NodeGroupOutput'))
        i.image = im
        t.links.new(i.outputs[0], d.inputs[0])
        t.links.new(d.outputs[0], o.inputs[0])
        cam = bpy.data.objects.new('dn', bpy.data.cameras.new('dn'))         # an empty view: the render itself is not used
        s.collection.objects.link(cam)
        cam.location, cam.data.clip_end = (0, 0, 900), 1
        old, s.camera, s.compositing_node_group = s.camera, cam, t
        r = self._render(w, h, 1, 'denoised')
        s.compositing_node_group, s.camera = None, old
        bpy.data.objects.remove(cam)
        bpy.data.node_groups.remove(t)
        bpy.data.images.remove(im)
        for n in ('noisy.exr', f'{self.name}_denoised.exr'):
            os.remove(os.path.join(self.out, n))
        return r[..., :3]

    def lightmaps(self, layers, size=2048, spp=None, unwrap=True, weight=None):
        """layers: lists of mesh objects, one atlas each. Uses the second UV layer.
        weight: {object name: texel density factor}."""
        spp = spp or self.samples
        self.layers = layers
        for k, obs in enumerate(layers):
            for o in obs:
                if 'lm' not in o.data.uv_layers:
                    o.data.uv_layers.new(name='lm')
                o['kb_lightmap'] = k
                o.data.uv_layers['lm'].active = True
            if unwrap:
                self._unwrap(obs, 6.0 / size, weight or {})
            a = self._light(obs, size, spp, 12)
            self.log('lightmap', k, 'mean', a.mean())
            f = f'{self.name}_lm{k}.exr'
            save_exr(os.path.join(self.out, f), self._denoise(a))
            self.d['lightmaps'].append(f)
            # key visibility: shadowed over unshadowed direct light
            self._others(False)
            lit = self._bake(obs, size, max(32, spp // 4), {'DIRECT'}, 6).mean(-1)
            self.keylight.data.use_shadow = False
            free = self._bake(obs, size, 16, {'DIRECT'}, 6).mean(-1)
            self.keylight.data.use_shadow = True
            self._others(True)
            v = np.where(free > 1e-5, np.clip(lit / np.maximum(free, 1e-5), 0, 1), 1)
            f = f'{self.name}_key{k}.png'
            import tex
            tex.image(os.path.join(self.out, f), np.repeat(v[..., None], 3, -1))
            self.d['keymasks'].append(f)
            self.log('key mask', k, 'mean', v.mean())
            for o in obs:
                o.data.uv_layers[0].active = True

    def _unwrap(self, obs, margin, weight):
        select(obs)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0, area_weight=0)
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.average_islands_scale()
        bpy.ops.object.mode_set(mode='OBJECT')
        for o in obs:
            k = weight.get(o.name, 1.0)
            if k != 1:
                a = np.empty(len(o.data.loops) * 2, 'f4')
                o.data.uv_layers['lm'].data.foreach_get('uv', a)
                o.data.uv_layers['lm'].data.foreach_set('uv', a * k)
        select(obs)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=False, scale=True, margin_method='FRACTION', margin=margin, shape_method='AABB')
        bpy.ops.object.mode_set(mode='OBJECT')

    def probes(self, lo, hi, dim, spp=None):
        """L1 SH volume. Each probe is six 1 cm cards that no bounce ray can see; their
        baked irradiance gives the L1 part exactly and L0 within a few percent."""
        nx, ny, nz = dim
        axes = [Vector(v) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]   # engine axes
        count = nx * ny * nz * 6
        px, size = 4, 64
        while (size // px) ** 2 < count:
            size *= 2
        per = size // px
        V, F, U = [], [], []
        i = 0
        for z in range(nz):
            for y in range(ny):
                for x in range(nx):
                    p = Vector([lo[a] + (hi[a] - lo[a]) * (q / max(1, n - 1)) for a, q, n in zip(range(3), (x, y, z), dim)])
                    for n in axes:
                        b, m = B(p), B(n)
                        t = m.orthogonal().normalized()
                        s = m.cross(t)
                        c = [b + m * .002 + (t * u + s * v) * .005 for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                        F.append(tuple(range(len(V), len(V) + 4)))
                        V += c
                        cx, cy = i % per, i // per
                        U += [((cx + u) / per, (cy + v) / per) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]
                        i += 1
        me = bpy.data.meshes.new('probes')
        me.from_pydata(V, [], F)
        me.uv_layers.new(name='uv').data.foreach_set('uv', np.array(U, 'f4').ravel())
        m = bpy.data.materials.new('probe')
        m.use_nodes = True
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.8, .8, .8, 1)
        m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0
        me.materials.append(m)
        o = bpy.data.objects.new('probes', me)
        bpy.context.collection.objects.link(o)
        for k in ('diffuse', 'glossy', 'transmission', 'volume_scatter', 'shadow'):
            setattr(o, 'visible_' + k, False)
        a = self._light([o], size, spp or self.samples * 2)
        bpy.data.objects.remove(o)
        a = a.reshape(per, px, per, px, 3).mean((1, 3)).reshape(-1, 3)[:count].reshape(-1, 6, 3)       # irradiance / pi
        l1 = np.stack([(a[:, 2 * k] - a[:, 2 * k + 1]) / 4 for k in range(3)], 1)                       # exact
        l0 = a.sum(1, keepdims=True) / 6
        sh = np.concatenate([l0, l1], 1).astype('<f4')
        inside = l0.mean(-1)[:, 0] < 1e-4 * l0.mean()
        if inside.any():                                                    # probes buried in geometry copy a neighbour
            g = sh.reshape(nz, ny, nx, 12)
            ok = ~inside.reshape(nz, ny, nx)
            for _ in range(max(dim)):
                for ax in range(3):
                    for d in (1, -1):
                        take = ~ok & np.roll(ok, d, ax)
                        g[take] = np.roll(g, d, ax)[take]
                        ok = ok | take
        f = f'{self.name}_sh.bin'
        sh.tofile(os.path.join(self.out, f))
        self.d['probes'] = dict(min=list(lo), max=list(hi), dim=list(dim), file=f)
        self.log('probes', dim, 'mean radiance', l0.mean(), 'buried', int(inside.sum()))

    def reflection(self, pos, lo, hi, blend=1.5, size=1024, spp=None):
        """Panorama seen from pos; lo, hi: the box its parallax is corrected against."""
        s = bpy.context.scene
        c = bpy.data.cameras.new('pano')
        c.type, c.panorama_type = 'PANO', 'EQUIRECTANGULAR'
        c.clip_start = .02
        o = bpy.data.objects.new('pano', c)
        bpy.context.collection.objects.link(o)
        o.location = B(pos)
        o.rotation_euler = (math.pi / 2, 0, 0)            # looks along Blender +Y, engine -Z
        old, s.camera = s.camera, o
        k = len(self.d['reflections'])
        self._render(size, size // 2, spp or self.samples, f'refl{k}', True)
        s.camera = old
        bpy.data.objects.remove(o)
        self.d['reflections'].append(dict(pos=list(pos), min=list(lo), max=list(hi), blend=blend, file=f'{self.name}_refl{k}.exr'))
        self.log('reflection', k)

    def reference(self, eye, target, fovy=28.6, size=(1280, 720), spp=128, tag='reference'):
        """Path-traced view through the game camera, to compare the runtime with."""
        s = bpy.context.scene
        c = bpy.data.cameras.new('ref')
        o = bpy.data.objects.new('ref', c)
        bpy.context.collection.objects.link(o)
        c.sensor_fit, c.angle = 'VERTICAL', math.radians(fovy)
        o.location = B(eye)
        o.rotation_euler = (B(target) - B(eye)).to_track_quat('-Z', 'Y').to_euler()
        old, s.camera = s.camera, o
        self._render(*size, spp, tag, True)
        s.camera = old
        bpy.data.objects.remove(o)
        self.log(tag)

    def finish(self, objs, fog=None, grade=None, points=(), size=256):
        for o in objs:
            o.data.uv_layers[0].active = o.data.uv_layers[0].active_render = True
        select(objs)
        bpy.ops.export_scene.gltf(filepath=os.path.join(self.out, self.name + '.glb'), export_format='GLB', use_selection=True, export_yup=True, export_extras=True,
                                  export_apply=True, export_tangents=False, export_skins=False, export_animations=False, export_cameras=False, export_lights=False, check_existing=False)
        self.d.update(fog=fog or dict(color=[0, 0, 0], density=0), grade=grade or {}, points=list(points), reflectionSize=size)
        with open(os.path.join(self.out, 'arena.json'), 'w') as f:
            json.dump(self.d, f, indent=1)
        self.log('written', self.out)
