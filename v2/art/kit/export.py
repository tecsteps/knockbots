"""glTF 2.0 export for robots, clips and arenas, plus the <name>.json sidecar."""
import json
import os
import bpy
from . import moves
from .rig import HIERARCHY, ACTS, SIDES

COMMON = dict(export_format='GLB', export_yup=True, export_apply=False, export_extras=True, export_cameras=False,
              export_lights=False, export_attributes=False, use_selection=True, check_existing=False)


def _pick(obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.hide_viewport = False
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def robot(path, arm, objs, images=True):
    """Skinned mesh file: rest pose, no animation. Helper (mch_) bones are dropped."""
    for pb in arm.pose.bones:
        pb.matrix_basis.identity()
    _pick([arm, *objs])
    bpy.ops.export_scene.gltf(filepath=path, export_skins=True, export_def_bones=True, export_influence_nb=4,
                              export_all_influences=False, export_rest_position_armature=True, export_animations=False, export_tangents=True,
                              export_normals=True, export_materials='EXPORT' if images else 'PLACEHOLDER',
                              export_image_format='AUTO', **COMMON)
    return path


def clips(path, arm):
    """All actions of the armature, sampled at 60 fps, skeleton only."""
    _pick([arm])
    bpy.ops.export_scene.gltf(filepath=path, export_skins=True, export_def_bones=True, export_animations=True,
                              export_animation_mode='ACTIONS', export_force_sampling=True, export_frame_step=1,
                              export_anim_slide_to_zero=True, export_optimize_animation_size=True, **COMMON)
    return path


def static(path, objs):
    """Arena geometry: unskinned, UV0 texture, UV1 lightmap."""
    _pick(list(objs))
    bpy.ops.export_scene.gltf(filepath=path, export_skins=False, export_animations=False, export_tangents=True, **COMMON)
    return path


class Clip:
    """Record one action at 60 fps.

        with Clip(arm, 'boot_R') as c:    length from fight.cpp
            pose...; c.key(0)
            pose...; c.key(12)            first contact frame

    Use the clip names of CONTRACT.md section 8. Other clips take `length`, or end
    at their last key.
    """

    def __init__(self, arm, name, length=None):
        self.arm, self.name, self.timing = arm, name, moves.clip_timing(name)
        fixed = self.timing[2] if self.timing else moves.LENGTH.get(name)
        if fixed and length not in (None, fixed):
            raise ValueError(f'{name} is {fixed} frames long in fight.cpp, not {length}')
        self.length = fixed or length

    def __enter__(self):
        a = bpy.data.actions.new(self.name)
        a.use_fake_user = True
        d = self.arm.animation_data or self.arm.animation_data_create()
        d.action = a
        self.action, self.last = a, 0
        bpy.context.scene.render.fps = 60
        return self

    def key(self, frame):
        for pb in self.arm.pose.bones:
            if pb.constraints or pb.name.startswith('mch_'):
                continue
            pb.keyframe_insert('rotation_quaternion', frame=frame, group=pb.name)
            if pb.name in ('hips', 'root'):
                pb.keyframe_insert('location', frame=frame, group=pb.name)
        self.last = max(self.last, frame)

    def __exit__(self, *e):
        n = self.length if self.length is not None else self.last
        self.action.use_frame_range = True
        self.action.frame_start, self.action.frame_end = 0, n
        if self.timing:
            self.action['kb_startup'], self.action['kb_active'], self.action['kb_duration'] = self.timing
        return False


def sidecar(path, name, S, objs, extra=None):
    """Facts the runtime needs next to the GLB."""
    conv = lambda v: [round(v.x, 5), round(v.z, 5), round(-v.y, 5)]
    d = dict(
        version=1, name=name, height=round(S.height, 4),
        bones=[dict(name=n, parent=p, head=conv(S.head(n)), tail=conv(S.tail(n))) for n, p in S.bones],
        actuators=[[f'act_{a}_{s}_a', f'act_{a}_{s}_b'] for s in SIDES for a in ACTS],
        half_follow=[[f'kneecap_{s}', f'shin_{s}', .5] for s in SIDES],
        twist=[[f'{a}_twist_{s}', f'{b}_{s}', .5] for s in SIDES for a, b in (('upperarm', 'forearm'), ('forearm', 'hand'), ('thigh', 'shin'), ('shin', 'foot'))],
        modules=sorted({o.get('kb_module', '') for o in objs}),
        meshes=[dict(name=o.name, module=o.get('kb_module', ''), triangles=sum(len(p.vertices) - 2 for p in o.data.polygons), materials=[m.name for m in o.data.materials]) for o in objs],
    )
    d['triangles'] = sum(m['triangles'] for m in d['meshes'] if not m['module'].startswith(('wound_', 'cap_', 'decal_flip')))
    d.update(extra or {})
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        json.dump(d, f, indent=1)
    return d
