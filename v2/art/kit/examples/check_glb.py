"""Review images from an exported robot, exactly what the game gets.

    v2/tools/blender.sh v2/art/kit/examples/check_glb.py ROBOT.glb OUT_DIR [studio|game|loss ...]
"""
import os
import bpy
from mathutils import Matrix
from kit import *
from kit import rig, render as R

a = args()
glb, out, modes = a[0], a[1], a[2:] or ['studio', 'game', 'loss']
name = os.path.splitext(os.path.basename(glb))[0]
reset()
bpy.ops.import_scene.gltf(filepath=glb, bone_heuristic='BLENDER')
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
objs = {o.get('kb_module', o.name) + ('' if not o.name.endswith(('_glow', '_glass')) else o.name[-5:]): o for o in bpy.data.objects if o.type == 'MESH' and 'kb_module' in o}
print('OBJECTS', len(objs), 'BONES', len(arm.data.bones), 'IMAGES', [(i.name, i.size[:]) for i in bpy.data.images])


def aim_actuators():
    rig.update()
    for n in rig.ACTS:
        for s in 'LR':
            x, y = (arm.pose.bones[f'act_{n}_{s}_{e}'] for e in 'ab')
            p, q = x.head.copy(), y.head.copy()
            for pb, d in ((x, q - p), (y, p - q)):
                rig.aim(arm, pb.name, d, pb.matrix.col[2].xyz)


def show(*lost):
    show_loss({o.name: o for o in ()}, *lost)
    for o in objs.values():
        m = o['kb_module'].split('@')[-1]
        k = o['kb_module']
        gone = any(m == q or (q[:4] == 'arm_' and m == 'pauldron_' + q[-1]) or (q[:4] == 'leg_' and m == 'shin_' + q[-1]) for q in lost)
        o.hide_render = (k[6:] not in lost) if k.startswith('wound_') else True if k.startswith(('cap_', 'decal_flip')) else gone


class P:         # the stance only needs these proportions
    p = dict(ankle=arm.data.bones['foot_L'].head_local.z, toe_x=arm.data.bones['toe_L'].head_local.x)
    J = {'hips': (arm.data.bones['hips'].head_local,)}
    head = staticmethod(lambda b: arm.data.bones[b].head_local)
    tail = staticmethod(lambda b: arm.data.bones[b].tail_local if b != 'foot_L' else arm.data.bones['toe_L'].head_local)


H = arm.data.bones['head'].head_local.z + .26
show()
rig.orthodox(arm, P)
aim_actuators()
if 'studio' in modes:
    R.cycles(128, (1200, 1500)); R.studio(H)
    R.turntable(out, name + '_glb', H, ('front34', 'back34'))
if 'loss' in modes:
    R.cycles(128, (1200, 1500))
    if 'studio' not in modes:
        R.studio(H)
    show('arm_L', 'head', 'shin_R', 'shin_L')
    R.turntable(out, name + '_loss', H, ('front34',))
    show()
if 'game' in modes:
    R.cycles(128)
    R.game_set()
    arm.location.x = -1.52
    # the opponent is a mirrored copy, as in the runtime; decals switch to _flip
    twin = arm.copy()
    bpy.context.scene.collection.objects.link(twin)
    twin.scale.x, twin.location.x = -1, 1.52
    for o in list(objs.values()):
        c = o.copy()
        bpy.context.scene.collection.objects.link(c)
        c.parent, c.modifiers[0].object = twin, twin
        k = o['kb_module']
        if k.startswith('decal'):
            c.hide_render = not k.startswith('decal_flip')
    for pb in arm.pose.bones:
        twin.pose.bones[pb.name].matrix_basis = pb.matrix_basis.copy()
    R.gameplay_camera()
    R.shot(f'{out}/{name}_game.png')
