"""Render rig: (a) neutral studio with turntable, (b) the gameplay camera with
v1's exact framing. Cycles on METAL, AgX, OIDN."""
import math
import os
import bpy
import numpy as np
from mathutils import Matrix, Vector


def cycles(samples=128, size=(1920, 1080), denoise=True, look='AgX - Medium High Contrast', exposure=0.0):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'
    p.get_devices()
    for d in p.devices:
        d.use = d.type == 'METAL'
    c = s.cycles
    c.device = 'GPU'
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = samples, True, .02
    c.use_denoising = denoise
    if denoise:
        c.denoiser = 'OPENIMAGEDENOISE'
        c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 6, 3, 4, 12
    c.sample_clamp_indirect = 6
    s.render.resolution_x, s.render.resolution_y = size
    s.render.resolution_percentage = 100
    s.render.film_transparent = False
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = look
    s.view_settings.exposure = exposure
    s.render.image_settings.file_format = 'PNG'
    return s


def _link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def clear():
    """Remove the lights, cards and floor of an earlier studio() or game_set()."""
    for o in [o for o in bpy.data.objects if o.get('kb_set')]:
        bpy.data.objects.remove(o)


def _mark(before):
    for o in bpy.data.objects:
        if o not in before:
            o['kb_set'] = True


def area(name, loc, target, size, power, color=(1, 1, 1), size_y=None, spread=140):
    d = bpy.data.lights.new(name, 'AREA')
    d.shape, d.size, d.size_y = 'RECTANGLE', size, size_y or size
    d.energy, d.color, d.spread = power, color, math.radians(spread)
    o = _link(bpy.data.objects.new(name, d))
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def card(name, loc, target, w, h, value):
    """Emissive card, only for reflections: gives metals something to mirror."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    e, o = t.nodes.new('ShaderNodeEmission'), t.nodes.new('ShaderNodeOutputMaterial')
    e.inputs[0].default_value = (value, value, value, 1)
    t.links.new(e.outputs[0], o.inputs[0])
    me.materials.append(m)
    ob = _link(bpy.data.objects.new(name, me))
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('Z', 'Y').to_euler()
    ob.visible_camera = False
    return ob


def world(top=(.045, .05, .06), bottom=(.012, .012, .013), strength=1.0):
    w = bpy.data.worlds.new('studio')
    bpy.context.scene.world = w
    if w.node_tree is None:
        w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    co, sep, mp, mx, bg, out = (t.nodes.new('ShaderNode' + k) for k in ('TexCoord', 'SeparateXYZ', 'MapRange', 'MixRGB', 'Background', 'OutputWorld'))
    t.links.new(co.outputs['Generated'], sep.inputs[0])
    t.links.new(sep.outputs[2], mp.inputs[0])
    mp.inputs[1].default_value, mp.inputs[2].default_value = -.4, .9
    t.links.new(mp.outputs[0], mx.inputs[0])
    mx.inputs[1].default_value, mx.inputs[2].default_value = (*bottom, 1), (*top, 1)
    t.links.new(mx.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = strength
    t.links.new(bg.outputs[0], out.inputs[0])


def studio(height=2.0, key=1.0, floor=(.055, .055, .058), backdrop=True, facing=(1, 0)):
    """Neutral product-photography set. Key from the camera's upper left, large
    side strip, cool rim, dark flags. Subject stands at the origin."""
    clear()
    before = set(bpy.data.objects)
    h = height / 2
    world()
    f = Vector((facing[0], facing[1], 0)).normalized()
    side = Vector((f.y, -f.x, 0))                 # camera side: the robot's right
    p = lambda a, b, z: tuple(f * a + side * b + Vector((0, 0, z)))
    area('key', p(2.1, 2.6, height * 1.75), (0, 0, h), 1.5, 150 * key, (1, .965, .92))
    area('fill', p(3.2, .4, h * 1.1), (0, 0, h), 2.6, 26 * key, (.88, .94, 1))
    area('rim_l', p(-2.3, -1.9, height * 1.35), (0, 0, h * 1.1), .55, 210 * key, (.80, .90, 1), 2.4)
    area('rim_r', p(-2.4, 2.3, height * .95), (0, 0, h), .40, 130 * key, (1, .93, .84), 2.2)
    area('top', p(0, 0, height * 2.1), (0, 0, 0), 1.8, 24 * key)
    card('strip', p(.4, 3.6, h * 1.3), (0, 0, h), .35, 2.6, 3.2 * key)
    card('bounce', p(1.6, 2.2, .02), (0, 0, h), 1.6, .8, .5 * key)
    if backdrop:
        n, R, d = 24, 1.4, 5.5
        prof = [(-14., 0.)] + [(d - R + R * math.sin(a), R - R * math.cos(a)) for a in np.linspace(0, math.pi / 2, n)] + [(d, 9.)]
        V = [(x, y, z) for x, z in prof for y in (-14, 14)]
        me = bpy.data.meshes.new('cyc')
        me.from_pydata(V, [], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(prof) - 1)])
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        m = bpy.data.materials.new('cyc')
        if m.node_tree is None:
            m.use_nodes = True
        b = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (*floor, 1)
        b.inputs['Roughness'].default_value = .62
        me.materials.append(m)
        c = _link(bpy.data.objects.new('cyc', me))
        c['kb_follow'] = True
    _mark(before)
    return bpy.context.scene


def camera(loc, target, lens=70, dof=None, fstop=4.0, name='cam'):
    d = bpy.data.cameras.new(name)
    d.lens, d.sensor_width = lens, 36
    d.clip_start = .02
    o = _link(bpy.data.objects.new(name, d))
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if dof:
        d.dof.use_dof, d.dof.focus_distance, d.dof.aperture_fstop = True, dof, fstop
    bpy.context.scene.camera = o
    cyc = bpy.data.objects.get('cyc')
    if cyc:                                       # backdrop always behind the subject
        v = Vector(target) - Vector(loc)
        cyc.rotation_euler = (0, 0, math.atan2(v.y, v.x))
        cyc.location = (target[0], target[1], 0)
    return o


def shot(path, cam=None):
    s = bpy.context.scene
    if cam:
        s.camera = cam
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('RENDERED', path, flush=True)


VIEWS = {'front': 0, 'front34': -38, 'side': -90, 'back34': -142, 'back': 180, 'far34': 38}


def orbit(azimuth, height=2.0, dist=7.2, elev=6, lens=None, fill=1.18, target_z=None):
    """Camera around the origin; azimuth 0 looks at the front (+X), negative
    azimuths move to the robot's right, the side the gameplay camera sees."""
    a, e = math.radians(azimuth), math.radians(elev)
    s = bpy.context.scene.render
    z = target_z if target_z is not None else height * .5
    loc = (dist * math.cos(a) * math.cos(e), dist * math.sin(a) * math.cos(e), z + dist * math.sin(e))
    o = camera(loc, (0, 0, z), lens or 50)
    if lens is None:                             # subject height fills 1/fill of the frame
        o.data.sensor_fit, o.data.sensor_height = 'VERTICAL', 24
        o.data.lens = 24 * dist / (height * fill)
    return o


def turntable(folder, stem, height=2.0, views=('front34', 'side', 'back34', 'front'), **kw):
    for v in views:
        orbit(VIEWS[v], height, **kw)
        shot(f'{folder}/{stem}_{v}.png')


def gameplay_camera(x1=-1.52, x2=1.52, height=0.0, ratio=16 / 9, name='game'):
    """v1's fight camera at rest (game.js: framing, lift; render.js: begin). The v1
    projection is a pure perspective camera: eye 7 m from the stage plane, 1.05 m
    above the look height, pitch atan(.15), tan(fovy/2) = 1/scale.
    Engine (x, y, z) is Blender (x, -z, y). height: airborne height of a fighter."""
    d = abs(x1 - x2)
    scale = min(3.95, 14 * ratio / (d + 2.26), 3.92 - 1.04 * height)
    lift = 1.23 + .44 * height - (1.95 / scale if ratio < 1 else 0)
    tilt = max((.49 - lift) / 7, .15)
    c = bpy.data.cameras.new(name)
    c.sensor_fit = 'VERTICAL'
    c.sensor_height, c.clip_start, c.clip_end = 24, .1, 500
    c.lens = 12 * scale
    o = _link(bpy.data.objects.new(name, c))
    o.location = ((x1 + x2) / 2, -7, lift + tilt * 7)
    o.rotation_euler = (math.pi / 2 - math.atan(tilt), 0, 0)
    s = bpy.context.scene
    s.camera = o
    s.render.resolution_x, s.render.resolution_y = (1920, round(1920 / ratio)) if ratio >= 1 else (1080, round(1080 / ratio))
    return o


def game_set(rim=(.64, .34, 1), base=(.035, .037, .045)):
    """Plain stage floor with stage-like light for gameplay framing checks."""
    clear()
    before = set(bpy.data.objects)
    world((.020, .024, .040), (.006, .006, .010))
    area('key', (-2.6, -5.0, 5.5), (0, 0, 1), 2.4, 520, (1, .93, .84))
    area('rim', (2.0, 4.2, 4.2), (0, 0, 1.2), 1.2, 420, rim, 5)
    area('rim2', (-3.2, 3.8, 3.0), (0, 0, 1.2), .8, 330, (.55, .85, 1), 3)
    area('fill', (0, -7, 1.6), (0, 0, 1), 4, 70, (.8, .88, 1))
    me = bpy.data.meshes.new('floor')
    me.from_pydata([(-30, -8, 0), (30, -8, 0), (30, 40, 0), (-30, 40, 0)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new('floor')
    if m.node_tree is None:
        m.use_nodes = True
    b = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*base, 1)
    b.inputs['Roughness'].default_value = .55
    me.materials.append(m)
    o = _link(bpy.data.objects.new('floor', me))
    _mark(before)
    return o


def sheet(paths, out, cols=2):
    """Contact sheet with ImageMagick."""
    import subprocess
    subprocess.run(['magick', 'montage', *paths, '-tile', f'{cols}x', '-geometry', '+6+6', '-background', '#111', out], check=True)
