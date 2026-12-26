# HALO

Tall, aloof, white porcelain and pale gold: six feather blades a side, a gyro ring in the back, a blade under every heel. H-03.

    v2/tools/blender.sh v2/art/robots/halo/make.py [OUT 2048]                build, bake, export to ./export
    KB_POSES=poses.npz v2/tools/blender.sh v2/art/robots/halo/review.py GLB OUT hero,head,clip:walk_f:0-8-16:-70
    v2/tools/blender.sh v2/art/robots/halo/preview.py OUT high stance front34,head     quick look without a bake
    python3 v2/art/robots/halo/metrics.py                                    counts and sizes
    python3 v2/art/robots/halo/attached.py halo.glb                          does every hinged part hang on its hinge

Clips, on her own skeleton (W = work folder, A = a copy of `art/anim`, next to it a link `kit` to `art/kit`):

    export KB_ANIM_WORK=W KB_BODY=halo
    cd A; python3 tools/dump_glb.py EXPORT/halo.glb halo
    python3 HALO/own.py A W/base/halo_clips.glb                                             the shared clips with her own stance and her own clips
    python3 HALO/wingclips.py A EXPORT/halo.glb EXPORT/halo.json W/base/halo_clips.glb EXPORT/halo_clips.glb     wings, ring, flaps
    python3 HALO/poses.py A EXPORT/halo.glb EXPORT/halo_clips.glb poses.npz                 frames for review.py and sheet.py
    python3 HALO/sheet.py GLB poses.npz OUT.jpg side ko:10,20,30 size=300x390               contact sheet without Blender
    python3 HALO/viewer.py EXPORT A EXPORT/halo_clips.glb show.glb idle walk_f jab_R        plain GLB for a web viewer

Single clips only (the usual way; the engine pack also holds `sig_encore`, `sig_encore_land` and `throw_lift_halo`, never cook it as a whole):

    KB_RULES=v2/engine/src/gen/rules.h python3 HALO/own.py A W/base/halo_clips.glb idle hit_high      then wingclips.py ... W/new.glb
    clipcook W/new.kba W/new.glb W/base/halo_clips.json --robots 4; clipedit halo.kba halo.kba +idle=W/new.kba +hit_high=W/new.kba
    python3 HALO/merge_clips.py EXPORT/halo_clips.glb W/new.glb EXPORT/halo_clips.glb          for the menus (`ui/tool/bodies.py`)

Finished maps: `../repaint.py halo`, then `coat.py` (relief, inlay, wear; once each), then `engine/tools/sharp.py halo`.
Runtime files (`export/runtime`): `python3 slim.py EXPORT/halo.glb slim.glb` (smaller maps for emission and wear), `kbcook model slim.glb halo.kbm --mode xuastc6 --quality 30` and `clipcook halo.kba halo_clips.glb halo_clips.json --robots 4`.
`python3 lodswap.py halo.kbm OUT.kbm 1` puts LOD1 in the place of LOD0, to look at it in the engine.
`node engine_shots.mjs OUT ENGINE_COPY arena arena_jab` takes the engine pictures.

| File | Holds |
|---|---|
| `organic.py` | her form language: C2 lofts, smooth outlines, gold joints (`seam`), blades (`vane`), porcelain shader, palette |
| `build.py` | skeleton, stumps, marks |
| `trunk.py`, `wings.py`, `arms.py`, `legs.py` | the parts |
| `wound.py` | torn joints: porcelain rim, titanium lattice, hot core |
| `own.py` | her stance and own clips (idle, walk, intro, wins, dives, Ascension), patched in memory over a copy of `art/anim` |
| `coat.py` | third coat on the finished maps, no Blender: barbs and shafts of the feathers, inlaid gold threads, cuts with sunk screws, bellows, scale of the ring, polished rams, dust, soot, heat colours |
| `merge_clips.py` | puts single clips into `halo_clips.glb` |
| `dry.py`, `sheet.py`, `ras.cc` | previews without Blender |
| `wingclips.py` | keys for wings, ring brace, ring and calf flaps, searched so that no blade enters the floor or the body |
| `forms.py`, `glow.py`, `charts.py`, `pack.cc`, `make.py`, `detail.py`, `metrics.py` | copied from VOLT and adapted |
| `viewer.py`, `slim.py` | copied from BRASS and adapted |

## Decisions

- **Few, large forms.** One keeled shell per limb, split once along a curved gold joint, as in repaired porcelain. Dense mechanics only where something moves: throat, flank, inner thigh, inner forearm.
- **One motif everywhere:** the feather blade. Wing, elbow, hip and heel are the same form in four sizes.
- **The ring is a gyro rotor.** It runs in three rollers on a folding brace in the back housing and hangs on the chest, not on the head. She can lose the head and the ring keeps turning, as CHARACTERS.md asks.
- **Third left feather is bent** (`x_feather_03_L`), never repaired. It sticks out when the wing is folded.
- **Hands:** shells on two joints, bare titanium claws on the last, a striking bar over the knuckles.
- **She does not box.** Upright, half hovering, open hands; she closes the fist only for the blow. She comes down from above in the intro and turns her back on the camera when she has won.
- **New, the glaze is almost clean:** fine crazing, broad change of gloss and of warm and cool white. White is .63: brighter flattens in Neon Heights.
- **Damage is broken porcelain,** not scratched paint: fine straight cracks first, soonest round the blows, then whole shards fall out. The edge shows the raw body, behind it lies a ribbed titanium lattice (`shards` in `engine/shaders/mesh.wgsl`).
- **The eye** is an iris with a slit pupil behind the visor. It looks where she looks, wanders a little, rests, and shuts for a moment every five seconds (`slitEye`).
- **Idle, 14 s:** hovers, rolls slowly on the air, comes down toe first; two fingers brush something off the forearm; the feathers stretch one after the other, the bent one comes late and she turns that side away; one toe tests the floor.
- **Struck,** hips, ribs and feet are those of the shared clips, because the blow needs their weight (an upright, floating version looked unhurt). Hers: open hands that trail like wings, heels that never touch the floor, a dead stop, and she looks at the place that was touched. High: two fingers go to the cheek. Middle: one flat hand wipes the plate.
- **Knocked out:** she folds the wings first and sinks inside her own height; the floor pushes the blades open like a fan.
- **Marks are cast onto the finished shell** (`settle` in `build.py`), so no letter sinks in.

## Moving parts

| Bone | Does | Kind in the engine |
|---|---|---|
| `x_wing_S` | whole wing about the shoulder hinge | keyed |
| `x_feather_01..06_S` | one blade each; fold -1 (closed), 0 (mantle), 1 (fan) in `pose.wing` | keyed |
| `x_brace_ring` | roller arms; swing the ring around the head when she lies on it | keyed |
| `x_ring` | turns by a third per step; its three segments are equal, so every clip ends on its first picture | spring |
| `x_brace_axis` | no geometry. The engine takes it as the lever of `x_ring`; 1.5 m long, it keeps the spring from tilting the ring out of its rollers | keyed |
| `act_neck_S_a/_b` | neck ram, cylinder and rod; aimed at each other like the shared rams | aimed |
| `x_flap_S` | calf flap, opens in jumps and kicks | keyed |

The wings answer every clip: folded tight in the block, mantle in the idle, a short gather and a snap in each strike, full fan in the air and in Ascension. When she is beaten they fold first, then she falls.

## Deviations

- Output lies in `./export`, not in `v2/assets/robots/halo`.
- The bible carries the ring on three thin struts; here it runs in rollers, because a strut could not turn it.
- `x_brace_ring`, `x_brace_axis` and `act_neck_*` are not in the table of the contract. 109 bones in all, limit 128.
- Right limbs mirror the left ones and share UVs (`mirrored_uv` in the sidecar).
- **To play her:** the manifest needs `halo: fighters/halo.kbm`, and the shared clip pack must be cooked with `--robots` bit 2 set, else the engine never asks for `halo.kba`.

## Measured (final model)

| | HALO | Limit |
|---|---|---|
| Visible triangles LOD0 | 133,550 (target 120,000) | 150,000 |
| LOD0 / 1 / 2 with stumps | 141,227 / 57,790 / 23,496 | |
| Vertices with stumps | 161,169 | 190,000 |
| Draw calls, bones | 17, 109 | 35, 128 |
| Emissive surface | 0.68 % | 2 % |
| Wounds, caps | 780 to 788, 612 to 633 triangles | 1,100 |
| Runtime pack with clips | 7.6 MB (`xuastc6`, quality 30, wear at 1024) | 8 MB |

Clips: 81, of which 79 were posed and looked at with her mesh. Floor penetration of the body at most 2.2 mm, planted feet do not slide, the 23 attacks keep their frame counts, contact error at most 3.2 mm.

## Open

- **`ko_floor_over`:** a foot slips up to 68 mm in one frame while she goes down. `ko`, `ko_floor` and `ko_air` have grippy soles now (`own.py`, `mu`): 42, 9 and 29 mm, in the first step backwards and in the restarts.
- **Falls and throws:** a blade touches the body for 2 to 11 frames (`ko`, `ko_trip`, `ko_air`, `thrown`, `throw_lift_halo`). The ring goes up to 39 mm, a blade up to 9 mm below the floor.
- **Joint overlaps**, small and at the joint, 1,211 frames sampled over all clips: kneecap tip in the greave in 139 (left) and 80 (right), pelvis against thigh 84 and 65. A forearm enters a thigh in 16 (`hit_mid` and four others). In Ascension frame 3 and `upper` frame 3 a hand grazes the other arm for one frame, in `walk_b` the toes touch for one. `no_legs` does not count, the legs are gone there.
- Marks on the feather read `NO STEP` only close up.
- **Glow of the stumps** is clear in Blender, weaker in the engine.
- `xuastc8` would be smaller, but the engine cannot transcode it. Keep `xuastc6`.

## Second coat (`../repaint.py`)

The textures of the build are painted over once more without Blender: `python3 ../repaint.py halo`, then `cook halo WORK QUALITIES` for the engine and `menu halo` for the body in the menu. After a new build run it again, once.

`mesh.wgsl` knows her by `gaze.w` 3 (set in `engine/src/app/own.h`): the shell gets a stronger, clearer reflection and stays white in coloured light. Damage has three steps, taken from the red channel of the wear map: hairlines, flaked glaze over raw biscuit, shards off down to dark titanium. It starts at the hit points.

## Licence

Everything is made by these scripts. No foreign models, textures or fonts.

