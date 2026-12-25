"""Review images from the exported GLB (export/sparring.glb), not from the source.

    v2/tools/blender.sh v2/art/robots/sparring/review.py OUT [shots] [height] [samples]
shots: front side back q close belly faces volt half apart poses dents game"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make import *

LOOKS = ['hopeful', 'brave', 'uhoh', 'dizzy', 'proud', 'sleepy', 'delighted', 'neutral', 'wink', 'ouch', 'shocked', 'knocked', 'sad', 'cheeky', 'blink', 'off']


def load():
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, 'export/sparring.glb'))
    arm = next(o for o in bpy.context.selected_objects if o.type == 'ARMATURE')
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    objs = {o.name.removeprefix('spar_'): o for o in bpy.context.selected_objects if o.type == 'MESH' and o.name.startswith('spar_')}
    mats = {}
    e, m = (os.path.join(HERE, f'export/textures/spar_{k}.png') for k in ('eyes', 'mouth'))
    for k, p in (('eye_L', e), ('eye_R', e), ('face', m)):
        mats[k] = picture('live_' + k, p)
        objs[k].data.materials[0] = mats[k]
    a = next(m for m in objs['body'].data.materials if m.name.startswith('spar_a'))
    a.use_backface_culling = False
    return arm, objs, mats


def dent(objs, **k):
    for o in objs.values():
        if o.data.shape_keys:
            for b in o.data.shape_keys.key_blocks[1:]:
                b.value = k.get(b.name.removeprefix('dent_'), 0)


def piece(objs, name, at, rot=(0, 0, 0), lay=None):
    """A part lying free: rest-pose copy, turned around its own centre. lay=(roll, yaw): on its long side."""
    names = [name] + (['eye_L', 'eye_R', 'face'] if name == 'head' else [])
    c = None
    out = []
    for n in names:
        o = objs[n]
        q = bpy.data.objects.new('piece_' + n, o.data.copy())
        q.modifiers.clear()
        bpy.context.scene.collection.objects.link(q)
        if q.data.shape_keys:
            for b in q.data.shape_keys.key_blocks[1:]:
                b.value = 0
        v = np.empty(len(q.data.vertices) * 3, 'f')
        o.data.vertices.foreach_get('co', v)
        v = v.reshape(-1, 3)
        if c is None:
            c = (v.min(0) + v.max(0)) / 2
            m = M((0, 0, 0), rot)
            if lay:
                ax = np.linalg.svd(v[::3] - v[::3].mean(0), full_matrices=False)[2]
                ax[2] = np.cross(ax[0], ax[1])
                c = v.mean(0)
                m = M((0, 0, 0), (0, 0, lay[1])) @ M((0, 0, 0), (lay[0], 0, 0)) @ Matrix(ax.tolist()).to_4x4()
            w = (v - c) @ np.array(m)[:3, :3].T
            up = -w[:, 2].min()
        q.matrix_world = Matrix.Translation((at[0], at[1], up + (at[2] if len(at) > 2 else 0))) @ m @ Matrix.Translation([-x for x in c])
        out.append(q)
    return out


def volt(at, yaw=0.0, pose_='guard'):
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '../volt/export/volt.glb'))
    new = list(bpy.context.selected_objects)
    arm = next(o for o in new if o.type == 'ARMATURE')
    for o in new:
        if any(k in o.name for k in ('wound_', 'cap_', 'decal_flip')) or o.name.startswith('Icosphere'):
            o.hide_render = True
    import pose as PO
    PO.POSES[pose_](arm)
    arm.location, arm.rotation_mode, arm.rotation_euler = (*at, 0), 'XYZ', (0, 0, math.radians(yaw))
    return new


def snap(path, loc, target, lens, size, samples):
    s = R.cycles(samples, size)
    s.render.film_transparent = True
    R.camera(loc, target, lens)
    R.shot(path)
    comp(path)


if __name__ == '__main__':
    a = args()
    out, shots, h, smp = a[0], (a[1] if len(a) > 1 else 'q').split(','), int(a[2]) if len(a) > 2 else 1200, int(a[3]) if len(a) > 3 else 48
    os.makedirs(out, exist_ok=True)
    reset()
    arm, objs, mats = load()
    stage(.42)                                                   # softer key: enamel keeps its colour from the side
    show(objs)
    vs = bpy.context.scene.view_settings
    vs.view_transform, vs.exposure = 'Standard', -.62       # keeps the colours as full as in the game
    expression(mats, 'hopeful')
    names = dict(front='01_front', side='02_side', back='03_back', q='04_three_quarter', qback='05_three_quarter_back', face='06_face_close', belly='07_belly_close', backclose='08_back_close', headback='09_head_back', boot='10_boots', side34='11_waist_spring')
    pose(arm, 'rest')
    for v in shots:
        if v in names:
            shoot(f'{out}/{names[v]}.png', v, h, smp)
    if 'poses' in shots:
        L = []
        for p, f in (('ready', 'brave'), ('hello', 'delighted'), ('hit', 'ouch'), ('slump', 'dizzy')):
            pose(arm, p)
            expression(mats, f)
            dent(objs, belly=.8 if p == 'hit' else 0)
            shoot(f'{out}/_{p}.png', 'q', int(h * .75), smp)
            L.append(f'{out}/_{p}.jpg')
        subprocess.run(['magick', *L, '+append', '-quality', '92', f'{out}/12_poses.jpg'], check=True)
        [os.remove(p) for p in L]
    if 'faces' in shots:
        L = []
        pose(arm, 'rest')
        dent(objs)
        for f in LOOKS:
            expression(mats, f)
            shoot(f'{out}/_{f}.png', 'facefront', int(h * .33), max(16, smp // 2))
            L.append(f'{out}/_{f}.jpg')
        subprocess.run(['magick', 'montage', *L, '-tile', '4x', '-geometry', '+0+0', '-quality', '92', f'{out}/13_faces.jpg'], check=True)
        [os.remove(p) for p in L]
        expression(mats, 'hopeful')
    if 'dents' in shots:
        pose(arm, 'rest')
        expression(mats, 'uhoh')
        L = []
        for k in ('head', 'chest', 'belly'):
            dent(objs, **{k: 1})
            shoot(f'{out}/_{k}.png', 'face' if k == 'head' else 'belly', int(h * .6), smp)
            L.append(f'{out}/_{k}.jpg')
        subprocess.run(['magick', *L, '+append', '-quality', '92', f'{out}/14_dents.jpg'], check=True)
        [os.remove(p) for p in L]
        dent(objs)
    if 'half' in shots:
        pose(arm, 'slump')
        expression(mats, 'uhoh')
        dent(objs, head=.9, belly=.5)
        show(objs, ('chest_plate', 'arm_R', 'antenna', 'bolt'))
        bits = piece(objs, 'chest_plate', (.34, -.56), (0, -84, 20)) + piece(objs, 'arm_R', (.52, .34), lay=(0, 118)) + piece(objs, 'antenna', (.62, -.14), lay=(0, 40)) + piece(objs, 'bolt', (.70, .06), lay=(0, 70))
        snap(f'{out}/15_half_broken.png', (4.9, -2.6, 1.35), (.20, -.10, .50), 100, (int(h * 1.05), h), smp)
        shoot(f'{out}/16_inside.png', 'belly', int(h * .8), smp)
        for o in bits:
            bpy.data.objects.remove(o)
        dent(objs)
    if 'apart' in shots:
        pose(arm, 'rest')
        arm.location = (-.05, .02, -.205)
        arm.rotation_mode = 'XYZ'
        arm.rotation_euler = (math.radians(4), math.radians(-7), math.radians(-16))
        lost = ('chest_plate', 'back_plate', 'arm_L', 'arm_R', 'leg_L', 'leg_R', 'head', 'antenna', 'bolt', 'spring')
        show(objs, lost)
        expression(mats, 'sad')
        bits = []
        bits += piece(objs, 'head', (.46, -.34), (-9, 0, -24))
        bits += piece(objs, 'chest_plate', (.30, .62), (0, -84, -20)) + piece(objs, 'back_plate', (-.42, .52), (0, 40, -28))
        bits += piece(objs, 'arm_L', (.66, .26), lay=(0, 60)) + piece(objs, 'arm_R', (.10, -.80), lay=(180, -60))
        bits += piece(objs, 'leg_L', (-.10, -.44), (0, 0, -40)) + piece(objs, 'leg_R', (.66, -.78), lay=(0, 160))
        bits += piece(objs, 'antenna', (.86, -.06), lay=(0, 40)) + piece(objs, 'bolt', (.92, .20), lay=(0, 70)) + piece(objs, 'spring', (.88, -.44), lay=(0, 30))
        snap(f'{out}/17_dismantled.png', (4.8, -2.3, 2.2), (.24, -.03, .22), 82, (int(h * 1.35), h), smp)
        for o in bits:
            bpy.data.objects.remove(o)
        arm.location, arm.rotation_euler = (0, 0, 0), (0, 0, 0)
        show(objs)
    if 'volt' in shots or 'game' in shots:
        pose(arm, 'ready')
        expression(mats, 'brave')
        show(objs)
        new = volt((-.62, 0), 0)
        arm.location, arm.rotation_mode, arm.rotation_euler = (.60, 0, 0), 'XYZ', (0, 0, math.radians(180 + 38))
        turn(arm, 'head', Y, -13)
        turn(arm, 'head', Z, -12)
        if 'volt' in shots:
            snap(f'{out}/18_with_volt.png', (.9, -7.2, 1.45), (.04, 0, .95), 88, (int(h * 1.35), h), smp)
        if 'game' in shots:
            for o in new:
                if o.type == 'ARMATURE':
                    va = o
            import pose as PO
            PO.POSES['punch'](va)
            pose(arm, 'hit')
            turn(arm, 'head', Y, 12)
            arm.rotation_euler = (0, 0, math.radians(180 + 14))
            PO.fist(va, 'R', Vector((.95, -.02, 1.13)), Vector((.3, -1.0, .75)), (0, -.35, 1))     # aimed down at the small head
            PO.pauldrons(va)
            PO.update()
            expression(mats, 'ouch')
            snap(f'{out}/19_with_volt_punch.png', (.3, -7.2, 1.45), (.04, 0, .95), 88, (int(h * 1.35), h), smp)
