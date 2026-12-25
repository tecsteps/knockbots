"""Review images from the exported GLB, exactly what the game gets.

    v2/tools/blender.sh v2/art/robots/viper/review.py GLB OUT shot[,shot] [samples] [scale]
"""
import os
import sys
from math import cos, pi, radians, sin
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from kit import *
from kit import rig, render as R
import detail
import pose as PO

a = args()
glb, out, shots = a[0], a[1], a[2].split(',')
clips = next((x[6:] for x in a if x.startswith('clips=')), None)      # viper_clips.glb for shots like clip:jab_R@5
a = [x for x in a if not x.startswith('clips=')]
samples = int(a[3]) if len(a) > 3 else 160
scale = float(a[4]) if len(a) > 4 else 1.0
reset()
bpy.ops.import_scene.gltf(filepath=glb, bone_heuristic='BLENDER')
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
objs = [o for o in bpy.data.objects if o.type == 'MESH' and 'kb_module' in o]
print('OBJECTS', len(objs), 'BONES', len(arm.data.bones), 'IMAGES', [(i.name, i.size[:]) for i in bpy.data.images], flush=True)


def damage_shader():
    """CONTRACT: chips and grime grow from the baked wear mask with the damage D of the module."""
    for m in {m for o in objs for m in o.data.materials}:
        t = m.node_tree
        b = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not b or not b.inputs['Normal'].links:
            continue
        L = t.links.new
        im = t.nodes.new('ShaderNodeTexImage')
        tag = m.name.split('.')[0].split('_')[1]
        im.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(glb)), 'textures', f'viper_{tag}_wm.png'))
        im.image.colorspace_settings.name = 'Non-Color'
        sp, at = t.nodes.new('ShaderNodeSeparateColor'), t.nodes.new('ShaderNodeAttribute')
        at.attribute_type, at.attribute_name = 'OBJECT', 'kb_dmg'
        L(im.outputs[0], sp.inputs[0])

        def math(op, *v):
            n = t.nodes.new('ShaderNodeMath')
            n.operation = op
            for i, x in enumerate(v):
                L(x, n.inputs[i]) if hasattr(x, 'links') else setattr(n.inputs[i], 'default_value', x)
            return n.outputs[0]
        D = at.outputs['Fac']
        t0 = math('SUBTRACT', .62, math('MULTIPLY', D, .34))
        r = t.nodes.new('ShaderNodeMapRange')
        r.interpolation_type = 'SMOOTHSTEP'
        L(sp.outputs[0], r.inputs[0]), L(t0, r.inputs[1]), L(math('ADD', t0, .035), r.inputs[2])
        chip = math('MULTIPLY', math('MULTIPLY', r.outputs[0], sp.outputs[2]), math('GREATER_THAN', D, .001))
        dark = math('SUBTRACT', 1, math('MULTIPLY', math('MULTIPLY', D, .35), sp.outputs[1]))
        for sock, v in ((b.inputs['Base Color'], (.55, .53, .50, 1)), (b.inputs['Roughness'], .38), (b.inputs['Metallic'], 1.0)):
            src = sock.links[0].from_socket
            n = t.nodes.new('ShaderNodeMix')
            n.data_type = 'RGBA' if hasattr(v, '__len__') else 'FLOAT'
            s = [i for i in n.inputs if i.enabled]
            L(chip, s[0]), L(src, s[1])
            s[2].default_value = v
            q = [o for o in n.outputs if o.enabled][0]
            if hasattr(v, '__len__'):
                h = t.nodes.new('ShaderNodeVectorMath')
                h.operation = 'SCALE'
                L(q, h.inputs[0]), L(dark, h.inputs['Scale'])
                q = h.outputs[0]
            L(q, sock)


def detail_layer():
    """The engine's tiling micro surface (material extras kb_detail_*), same maths as mesh.wgsl."""
    q = detail.layer2()[::-1]
    img = bpy.data.images.new('detail', q.shape[1], q.shape[0], alpha=True, float_buffer=True)
    img.colorspace_settings.name = 'Non-Color'
    img.alpha_mode = 'CHANNEL_PACKED'
    img.pixels.foreach_set(q.astype('f').ravel())
    img.pack()
    for m in {m for o in objs for m in o.data.materials}:
        k = float(m.get('kb_detail_strength', 0))
        if not k:
            continue
        t = m.node_tree
        L = t.links.new
        b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
        N = lambda kind, **kw: [n := t.nodes.new('ShaderNode' + kind), [setattr(n, a, v) for a, v in kw.items()]][0]
        uv, mp, tx, sp = N('UVMap'), N('Mapping'), N('TexImage', image=img), N('SeparateColor')
        mp.inputs['Scale'].default_value = (m['kb_detail_scale'],) * 3
        L(uv.outputs[0], mp.inputs[0]), L(mp.outputs[0], tx.inputs[0]), L(tx.outputs[0], sp.inputs[0])
        nm = b.inputs['Normal'].links[0].from_node
        src = nm.inputs['Color'].links[0].from_socket
        off, add = N('VectorMath', operation='MULTIPLY_ADD'), N('VectorMath', operation='ADD')
        L(tx.outputs[0], off.inputs[0])
        off.inputs[1].default_value, off.inputs[2].default_value = (k, k, 0), (-k / 2, -k / 2, 0)
        L(src, add.inputs[0]), L(off.outputs[0], add.inputs[1]), L(add.outputs[0], nm.inputs['Color'])
        r = N('Math', operation='MULTIPLY_ADD', use_clamp=True)
        a = N('Math', operation='ADD', use_clamp=True)
        L(sp.outputs[2], r.inputs[0])
        r.use_clamp = False
        r.inputs[1].default_value, r.inputs[2].default_value = k * 1.2, -k * .6
        L(b.inputs['Roughness'].links[0].from_socket, a.inputs[0]), L(r.outputs[0], a.inputs[1]), L(a.outputs[0], b.inputs['Roughness'])
        g, x = N('Math', operation='MULTIPLY_ADD'), N('VectorMath', operation='SCALE')
        L(tx.outputs['Alpha'], g.inputs[0])
        g.inputs[1].default_value, g.inputs[2].default_value = 2 * k, 1 - k
        L(b.inputs['Base Color'].links[0].from_socket, x.inputs[0]), L(g.outputs[0], x.inputs['Scale']), L(x.outputs[0], b.inputs['Base Color'])


def bloom(k=.05):
    """The engine's post chain has a soft wide bloom; same look from the compositor."""
    s = bpy.context.scene
    try:
        g = bpy.data.node_groups.new('bloom', 'CompositorNodeTree')
        s.compositing_node_group = g
        g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        a, b, o = g.nodes.new('CompositorNodeRLayers'), g.nodes.new('CompositorNodeGlare'), g.nodes.new('NodeGroupOutput')
        b.inputs['Type'].default_value = 'Bloom'
        b.inputs['Threshold'].default_value, b.inputs['Strength'].default_value, b.inputs['Size'].default_value = 1.6, k, .45
        g.links.new(a.outputs[0], b.inputs[0])
        g.links.new(b.outputs[0], o.inputs[0])
        s.render.use_compositing = True
        print('BLOOM on', [i.name for i in b.inputs], flush=True)
    except Exception as e:
        print('BLOOM off:', e, flush=True)


def cover_glass():
    """CONTRACT: thin glass is reflection and Fresnel only."""
    for m in {m for o in objs for m in o.data.materials if 'glass' in m.name}:
        t = m.node_tree
        t.nodes.clear()
        a, b, x, f, o = (t.nodes.new('ShaderNode' + k) for k in ('BsdfTransparent', 'BsdfGlossy', 'MixShader', 'Fresnel', 'OutputMaterial'))
        f.inputs['IOR'].default_value = 1.45
        b.inputs['Roughness'].default_value = .03
        for p, q in ((f.outputs[0], x.inputs[0]), (a.outputs[0], x.inputs[1]), (b.outputs[0], x.inputs[2]), (x.outputs[0], o.inputs[0])):
            t.links.new(p, q)


def hurt(**d):
    for o in objs:
        m = o['kb_module'].split('@')[-1]
        o['kb_dmg'] = float(d.get(m, d.get('all', 0.0)))
        o.update_tag()


def primer_backs():
    """CONTRACT section 5: back faces of opaque plates show dull primer."""
    for m in {m for o in objs for m in o.data.materials}:
        t = m.node_tree
        b = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not b or not b.inputs['Base Color'].links or not b.inputs['Normal'].links:
            continue
        g = t.nodes.new('ShaderNodeNewGeometry')
        for sock, v in ((b.inputs['Base Color'], (.045, .043, .040, 1)), (b.inputs['Roughness'], .75), (b.inputs['Metallic'], 0.0)):
            src = sock.links[0].from_socket
            n = t.nodes.new('ShaderNodeMix')
            n.data_type = 'RGBA' if hasattr(v, '__len__') else 'FLOAT'
            s = [i for i in n.inputs if i.enabled]
            t.links.new(g.outputs['Backfacing'], s[0])
            t.links.new(src, s[1])
            s[2].default_value = v
            t.links.new([o for o in n.outputs if o.enabled][0], sock)


def show(*lost):
    for o in objs:
        k = o['kb_module']
        m = k.split('@')[-1]
        gone = any(m == q or (q[:4] == 'arm_' and m == 'pauldron_' + q[-1]) or (q[:4] == 'leg_' and m == 'shin_' + q[-1]) for q in lost)
        o.hide_render = (k[6:] not in lost) if k.startswith('wound_') else True if k.startswith(('cap_', 'decal_flip')) else gone


def to(name):
    PO.POSES[name](arm)
    PO.solve(arm)


class Clip:
    """Clip poses from the GLB of dry/moves.py: pose basis = inverse rest * key, as in the runtime."""
    def __init__(self, path):
        import json, struct
        b = open(path, 'rb').read()
        n = struct.unpack('<I', b[12:16])[0]
        self.j, self.b = json.loads(b[20:20 + n]), b[28 + n:]

    def acc(self, i):
        q = self.j['accessors'][i]
        v = self.j['bufferViews'][q['bufferView']]
        k = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[q['type']]
        return np.frombuffer(self.b, '<f4', q['count'] * k, v['byteOffset']).reshape(-1, k)

    def pose(self, name, f):
        PO.clear(arm)
        N = self.j['nodes']
        q_ = lambda q: Quaternion((float(q[3]), float(q[0]), float(q[1]), float(q[2])))
        an = next(x for x in self.j['animations'] if x['name'] == name)
        for c in an['channels']:
            n, v = N[c['target']['node']], self.acc(an['samplers'][c['sampler']]['output'])[f]
            pb = arm.pose.bones[n['name']]
            if c['target']['path'] == 'rotation':
                pb.rotation_mode = 'QUATERNION'
                pb.rotation_quaternion = q_(n['rotation']).inverted() @ q_(v)
            else:
                d = Vector([float(x) for x in v - np.array(n['translation'])])
                w = arm.data.bones['root'].matrix_local.to_quaternion() @ d
                pb.location = pb.bone.matrix_local.to_3x3().inverted() @ w
        PO.solve(arm)
        rig.update()


def wh(w, h):
    return (int(w * scale) // 2 * 2, int(h * scale) // 2 * 2)


def near(bone, cam, tgt, lens, size):
    p = arm.pose.bones[bone].matrix.translation
    for n in ('rim_l', 'rim_r'):                             # close by, the rims sit in the gloss of every top face
        bpy.data.objects[n].data.energy *= .30
    R.cycles(samples, wh(*size), exposure=-.45)
    R.camera(p + Vector(cam), p + Vector(tgt), lens)


detail_layer()
damage_shader()
cover_glass()
primer_backs()
bloom()
hurt()
show()
H = arm.data.bones['head'].head_local.z + .33


def stage(back=False):
    """Studio with fight-card contrast: one hard edged softbox, two rims, a low fill for the legs' insides."""
    R.studio(H, floor=(.020, .021, .023), facing=(-1, 0) if back else (1, 0))
    for n, k, c in (('key', .70, (1, .955, .90)), ('fill', .70, None), ('rim_l', .50, (.62, .82, 1)), ('rim_r', .60, (1, .86, .70)), ('top', .40, None)):
        l = bpy.data.objects[n].data
        l.energy *= k
        l.color = c or l.color
    bpy.data.objects['key'].data.size = bpy.data.objects['key'].data.size_y = 2.6                  # broad key: the gloss coat keeps its colour in the highlight
    d = -1 if back else 1
    R.area('low', (1.9 * d, 1.5 * d, .30), (0, 0, .75), .9, 20, (.90, .95, 1))
    R.area('low2', (2.6 * d, -1.2 * d, .25), (0, 0, .85), .7, 13, (1, .95, .90))
    R.area('mid', (3.4 * d, -1.0 * d, 1.25), (0, 0, 1.0), 2.2, 15, (.93, .96, 1))          # waist and thighs, between key and floor
    for n in ('low', 'low2', 'mid'):
        bpy.data.objects[n]['kb_set'] = True
    b = next(q for q in bpy.data.objects['cyc'].data.materials[0].node_tree.nodes if q.type == 'BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value = .5


stage()


def shift(x):
    bpy.context.scene.camera.location.x += x


def run(s):
    stage()
    stem = f'{out}/viper_{s}.png'
    if s in ('hero', 'front', 'side', 'back', 'back34'):
        to('guard')
        stage(s.startswith('back'))
        R.cycles(samples, wh(1700 if s == 'side' else 1200, 1500), exposure=dict(hero=.05, side=-.35).get(s, -.05))
        R.orbit(dict(hero=-40, front=-8, side=-90, back=172, back34=-142)[s], H * .83, elev=dict(hero=3).get(s, 5), fill=1.24)
        bpy.context.scene.camera.data.shift_x = dict(hero=.055, side=-.09).get(s, 0)
    elif s.startswith('clip:'):                              # clip:name@frame[@view degrees[@fill]]
        n, f, *v = s[5:].split('@')
        CL.pose(n, int(f))
        stem = f'{out}/viper_{n}_{f}.png'
        R.cycles(samples, wh(1500, 1500), exposure=-.05)
        R.orbit(float(v[0]) if v else -62, H * 1.02, elev=4, fill=float(v[1]) if len(v) > 1 else 1.12)
        shift(.28 if len(v) < 2 else .45)
    elif s in ('shut', 'shut_side'):
        to('shut')
        R.cycles(samples, wh(1200, 1500), exposure=.05)
        R.orbit(-40 if s == 'shut' else -90, H, elev=3, fill=1.24)
    elif s in ('head', 'head_shut', 'head_front'):
        to('shut' if s == 'head_shut' else 'guard')
        near('head', (1.24, -.14, .10) if s == 'head_front' else (.98, -.72, .16), (.02, 0, .08), 78, (1600, 1280))
    elif s == 'hand':
        to('guard')
        near('hand_L', (.95, -.42, .20), (.0, .0, .02), 74, (1600, 1280))
    elif s == 'hand2':
        to('punch')
        near('hand_R', (.10, -.98, .34), (.0, .0, .0), 66, (1600, 1280))
    elif s == 'silhouette':
        silhouette(stem)
        return
    elif s == 'torso':
        to('open')
        near('spine_02', (1.62, -1.05, .10), (.04, -.02, .05), 52, (1600, 1600))
    elif s == 'hips':
        to('open')
        near('hips', (1.42, -.62, .12), (0, .0, .01), 58, (1600, 1280))
    elif s == 'mech':
        to('guard')
        stage(True)
        near('hips', (-1.25, -.98, .22), (.0, -.02, .02), 58, (1600, 1280))
        bpy.context.scene.view_settings.exposure = .35       # its key comes from the far side
    elif s in ('crouch', 'kick', 'punch'):
        to(s)
        R.cycles(samples, wh(1500, 1500), exposure=-.12)
        R.orbit(-62, H * dict(crouch=.90, punch=1.0).get(s, 1.1), elev=4, fill=1.15)
        shift(dict(punch=.40, crouch=.17).get(s, 0))
    elif s in ('crouch_front', 'kick_front', 'punch_front', 'crouch_back', 'kick_back', 'punch_back'):
        p, v = s.split('_')
        to(p)
        R.cycles(samples, wh(1500, 1500), exposure=-.12)
        stage(v == 'back')
        R.orbit(dict(front=-20, back=-150)[v], H * dict(punch=.95, crouch=.82).get(p, 1.1), elev=6, fill=1.15)
        shift(.30 if p == 'punch' else 0)
    elif s in ('damage', 'damage_close'):
        to('guard')
        hurt(all=.55, core=.8, head=.5, arm_R=.9, leg_R=.7)
        if s == 'damage':
            show('arm_R', 'shin_R')
            R.cycles(samples, wh(1200, 1500), exposure=-.12)
            R.orbit(-46, H, elev=4, fill=1.24)
            bpy.context.scene.camera.data.shift_x = .055
        else:
            show('arm_R')
            near('upperarm_R', (-.30, -1.12, .24), (.0, .02, .0), 92, (1600, 1280))
    elif s in ('loss_leg', 'loss_head'):
        to('guard')
        hurt(all=.6)
        show('leg_R' if s == 'loss_leg' else 'head')
        if s == 'loss_leg':
            near('thigh_R', (.10, -1.25, -.22), (.03, .04, .0), 72, (1600, 1280))
        else:
            near('neck', (.95, -.75, .50), (.0, .0, .03), 80, (1600, 1280))
    elif s == 'rest':
        to('rest')
        R.cycles(samples, wh(1200, 1500), exposure=-.12)
        R.orbit(-30, H, elev=4, fill=1.12)
    elif s == 'game':
        game(stem)
        return
    R.shot(stem)
    show()
    hurt()


def silhouette(path):
    """Black shapes, VOLT on the left in his own guard."""
    to('guard')
    old = set(bpy.data.objects)
    volt = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../volt/export/volt.glb')
    bpy.ops.import_scene.gltf(filepath=volt, bone_heuristic='BLENDER')
    new = [o for o in bpy.data.objects if o not in old]
    va = next(o for o in new if o.type == 'ARMATURE')
    for o in new:
        if o.type == 'MESH':
            o.hide_render = str(o.get('kb_module', '')).startswith(('wound_', 'cap_', 'decal'))
    import importlib.util
    sp = importlib.util.spec_from_file_location('volt_pose', os.path.join(os.path.dirname(volt), '../pose.py'))
    VP = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(VP)
    VP.POSES['guard'](va)
    VP.solve(va)
    a_ = radians(-58)                                        # side by side as the camera sees them
    for o, k in ((va, -1.12), (arm, 1.0)):
        o.location.x, o.location.y = -sin(a_) * k, cos(a_) * k
    bpy.data.objects['cyc'].hide_render = True
    m = bpy.data.materials.new('black')
    m.use_nodes = True
    m.node_tree.nodes.clear()
    e, q = m.node_tree.nodes.new('ShaderNodeEmission'), m.node_tree.nodes.new('ShaderNodeOutputMaterial')
    e.inputs[0].default_value = (.004, .004, .005, 1)
    m.node_tree.links.new(e.outputs[0], q.inputs[0])
    bpy.context.view_layer.material_override = m
    w = bpy.context.scene.world
    for n in w.node_tree.nodes:
        if n.type == 'BACKGROUND':
            n.inputs[0].default_value, n.inputs[1].default_value = (.62, .63, .65, 1), 1.0
            for l in list(n.inputs[0].links):
                w.node_tree.links.remove(l)
    R.cycles(16, wh(2300, 1400), exposure=0)
    R.orbit(-58, H, elev=4, fill=1.12)
    R.shot(path)


def game(path):
    """The fight camera with two VOLTs; the opponent is a mirrored copy, as in the runtime."""
    to('guard')
    R.cycles(samples)
    floor = R.game_set()
    sweep = [(-8, 0), (6, 0)] + [(6 + 6 * sin(i * pi / 32), 6 - 6 * cos(i * pi / 32)) for i in range(1, 17)] + [(12, 30)]      # floor swept into a wall: no horizon edge
    me = bpy.data.meshes.new('sweep')
    me.from_pydata([(x, y, z) for y, z in sweep for x in (-40, 40)], [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(sweep) - 1)])
    me.materials.append(floor.data.materials[0])
    me.shade_smooth()
    floor.data = me
    arm.location.x = -1.52
    twin = arm.copy()
    bpy.context.scene.collection.objects.link(twin)
    twin.scale.x, twin.location.x = -1, 1.52
    for o in list(objs):
        c = o.copy()
        bpy.context.scene.collection.objects.link(c)
        c.parent, c.modifiers[0].object = twin, twin
        k = o['kb_module']
        if k.startswith('decal'):
            c.hide_render = not k.startswith('decal_flip')
    for pb in arm.pose.bones:
        twin.pose.bones[pb.name].matrix_basis = pb.matrix_basis.copy()
    R.gameplay_camera()
    r = bpy.context.scene.render
    r.resolution_x, r.resolution_y = wh(1920, 1080)
    R.shot(path)
    for c in [twin, *twin.children]:
        bpy.data.objects.remove(c)
    arm.location.x = 0


CL = Clip(clips) if clips else None
for s in sorted(shots, key=lambda q: dict(game=1, silhouette=2).get(q, 0)):        # these two change the set for good
    run(s)
