# BRASS

An old riveted steam boiler on legs. Round belly, big right fist with a steam ram, two unequal stacks, a pressure gauge that glows like a clock, a fire door, an ear trumpet on the deaf side and a brass moustache. No. 09, 700 kg.

    v2/tools/blender.sh v2/art/robots/brass/make.py                       build, bake, export to ./export (about 13 min)
    v2/tools/blender.sh v2/art/robots/brass/preview.py OUT high guard front34,torso     source previews without a bake
    v2/tools/blender.sh v2/art/robots/brass/review.py GLB OUT hero,head   review images from the GLB
    python3 v2/art/robots/brass/metrics.py                                counts and sizes
    node v2/art/robots/brass/engine_shots.mjs OUT ENGINE_COPY arena       pictures from the running engine, against VOLT

| File | Holds |
|---|---|
| `build.py` | skeleton, damage stumps, `build(S)` |
| `trunk.py` | pelvis, boiler, fire door, gauges, fittings, stacks, steam engine, head |
| `arms.py`, `legs.py` | limbs; the right fist is 1.14 times the left one |
| `forms.py` | steam materials (tarnish, polish, soot, lime, verdigris), palette, rivets, hoops, flanges, pipes, hand wheels |
| `base.py` | general tools taken over from VOLT's `forms.py`: paint, plates, lettering, torn joints, rams |
| `glow.py` | emissive picture: optics, fire bed, water glass, hot metal |
| `dial.py`, `dial.npy` | printed scale of the gauges for the emissive picture |
| `slim.py` | copy of the GLB with smaller maps for the cook |
| `lodswap.py` | `.kbm` that shows LOD 1 or 2 as the camera model, to compare LODs in the engine |
| `make.py`, `charts.py`, `pack.cc`, `detail.py` | game mesh, atlas, bake, export; from VOLT, with the one-sided fist and `controls` added |
| `pose.py` | still poses for reviews and range checks |
| `poses.py` | takes frames out of the solved clips for `review.py` (`c:CLIP:FRAME:VIEW`) |
| `hits.py`, `hit.cpp` | counts part intersections in every solved clip |
| `viewer.py` | plain GLB with clips for a web viewer |

## Decisions

- **The boiler is the body.** One pressure vessel from hip to neck, 0.66 m wide, 0.67 m deep, in three courses: raw iron bottom, red jacket, copper and brass top. Everything else is bolted on.
- **Two different arms.** The right one is the machine: steam cylinder, slide bars and a crosshead that pushes the big fist. The left one is a plain riveted sleeve with a normal bucket fist.
- **Mechanical story:** fire door, water glass, gauge, steam mains over the shoulders, ram. The small engine with flywheel on his back runs the feed pump. The stacks are unequal like organ pipes, the right one is taller.
- **Face:** recessed green filament optics under heavy red hoods, the left one hangs lower; a moustache of blow-off pipe; a hinged furnace grate as jaw. The ear trumpet on the right tells that he hears badly.
- **Wear has a cause:** soot runs down from the stacks, lime sits under the valves, brass is polished where hands and enemies touch it and brown in the corners, paint is chipped at rivets, the greaves carry road dust. `causes()` in `trunk.py`, `arms.py` and `legs.py` lists every leak: lime, soot, oil, verdigris.
- **Not VOLT:** no plate shells, no yellow, no lens. Drums, hoops, domes and rivets; oxide red paint, brass, copper, black iron.

## Controls for the game

The sidecar `export/brass.json` lists them under `controls`. All bones turn about their own local Y axis, the crosshead slides along it.

| Control | Bone or material | Range |
|---|---|---|
| Pressure gauge | `x_gauge_L` | rest pose shows 0.42; 264 degrees for the full scale 0 to 1, negative angle raises it, red from 0.74 |
| Small gauge (water) | `x_gauge_R` | rest pose shows 0.42; 264 degrees for the full scale |
| Fire glow | material `brass_light2` | scale the emission: .35 low, 1 normal, 2.2 full steam; the backlight of the dials follows |
| Flywheel | `x_flywheel` | 0.6 to 3 turns per second |
| Steam ram | `x_crosshead_R` | -0.028 to +0.030 m, out on the punch |
| Hand wheels | `x_valve_01` (fire door), `x_valve_02` (blow-down) | free |
| Eye hoods | `x_lid_L`, `x_lid_R` | -25 to 25 degrees |
| Stacks | `x_stack_L`, `x_stack_R` | tilt, a few degrees, whip after hits |

`brass_light` (eyes, water glass) follows Power, `brass_hot` (torn joints) follows Heat.

His clips already move gauges, flywheel, fire door valve, hoods and stacks. For health and charge the game must add its own turn to `x_gauge_L`. The crosshead needs translation, which `.kba` only keeps for the hips, so the game has to drive it. `emitters` in the sidecar lists the points for smoke, steam and oil: both stacks, whistle, safety valve, and the torn neck, shoulders and hips.

## Clips

He needs his own set: `export/brass_clips.glb`, 81 clips, solved on this skeleton with the solver of `v2/art/anim`. What only he needs is in `v2/art/anim/brass.py` and `styles.py`.

1. Gloves, forearms and upper arms go around the boiler (`BELLY`, `off_belly`, `around`).
2. Left and right fist may differ in size (`FISTS`), so both hit the contact point exactly.
3. `brass.py`: leans back behind his belly, sinks into every step, late follow-through; Boiler Punch points at the target with the left hand; `select` raps the gauge glass; `win_b` drums on the belly; keys for his `x_` bones.
4. Boot and roundhouse are lower and step in, because his legs are short.
5. `styles.py`: wide, bow-legged stance, right fist low so that gauge and fire stay visible; in the block and before a blow lands both fists stay below his face.

To repeat, in `v2/art/anim`: `KB_BODY=brass python3 tools/dump_glb.py export/brass.glb brass`, then `KB_BODY=brass python3 export_clips.py OUT.glb`.

## Numbers

| | |
|---|---|
| Triangles | 129,447 visible, 139,829 with caps, wounds and decals |
| Vertices | 162,359 visible, 178,579 in all |
| LODs (kbcook, all modules) | 139,829 / 63,326 / 30,854 triangles |
| Joints, materials, draw calls | 97, 6, 18 |
| Emissive surface | 0.47 % |
| Textures, export | two sets of 2048 (colour, normal, ORM, wear), one emission 1024 |
| Textures, runtime | colour 2040, normal and ORM 1020, wear 510, emission 1020 |
| `runtime/` | 7.33 MB: `brass.kbm`, 9 KTX2 files, `brass.kba` (81 clips, 434 KB) |
| `export/brass.glb` | 46.5 MB with PNG textures, source for the cook |

    python3 slim.py export/brass.glb COOK/brass.glb
    kbcook model COOK/brass.glb runtime/brass.kbm --quality 22 --mode xuastc6 --tex 2048 --force
    clipcook runtime/brass.kba export/brass_clips.glb export/brass_clips.json --robots 256

Clip measurements (`tools/measure.py`, 81 clips):

- Sole or hand below the floor: `block_low_hit` 19, `no_legs_f` 15, `low_R` 7 mm; all others up to 4 mm.
- Foot slip: `block_low_hit` 3.4, `low_L` 3.2, `low_R` 2.5 mm; `backfist_R` no longer slips.
- Fist or foot off the contact point: `sweep` 28 mm, `sig_boiler_punch` 11 mm.
- Limb target out of reach, solver shortens the move: jumps and falls up to 92 mm, `sweep` 64, `boot_L` 57 mm. `boot_R` and `roundhouse` are now below 8 mm (were 145 and 159).
- Arm inside the safety distance around the boiler: `thrown` 63, `ko_trip` 58, `thrown_vault` 58, `hurt_add` 52, `sweep` 35, `walk_f` 27 mm; none in jabs, hooks, backfists, kicks and Boiler Punch.

`hits.py` still finds parts that overlap in deep bends: elbows (the right one more than before, because of the twin rams and cheeks), shin and foot, shin and thigh, pauldron and boiler in throws. So "no plate through plate" is not met everywhere.

## Deviations from the contract

- Build output is in `export/` and `runtime/` here, not in `v2/assets/robots/brass`.
- Left and right limbs share mirrored UVs.
- Visible triangles are above the target of 120,000, under the limit of 150,000.
- Wounds of arm and leg have 1,182 and 1,156 triangles (target 1,100); head 1,065, caps 801 to 839.
- The joints `act_shoulder_*` exist and move but carry no geometry: the shoulder ram was removed because it ran through the boiler.

## Seen and checked

Pictures in `review/`: all views, details, torn joints, silhouettes, six poses, the character moments, the walk and three attacks are renders of the final bake. `arena*.jpg` come from a private copy of the engine, Neon Heights against VOLT, without GPU errors. `lods.jpg` shows LOD 0, 1 and 2 at fight distance in the engine: LOD 1 looks the same, LOD 2 loses rivets and roundness.

## Open

- The engine does not yet drive the fire glow, the pressure by health and charge, the crosshead or the emitters.
- A cracked gauge glass and popped rivets on damage are not built: they need a damage switch in the engine.
- The gauge knock sits in `select`, because the engine cannot pick a second idle clip.
- The overlaps and measurements listed above.

## His own way to move, his face in the fight

- `art/anim/brass.py`: `OWN` holds the clips written for a boiler instead of the common ones: `idle` (480 frames: the load rolls from boot to boot, he drums on his belly, raps the glass of his gauge, breathes steam), `walk_f`, `walk_b`, `hit_high`, `hit_mid`, `hit_heavy`. `getup` is the end of `tripped`: he rocks up over his round back. A fist that raps or drums must touch: check the gap with the skinned mesh after a change of the chest.
- Guard: both fists in front of the face (`styles.py`, `engine/src/anim/bearing.h`).
- `engine/shaders/mesh.wgsl`, rows with `gaze.w == 6`: `boilerFace` (light in the eye tubes, fire behind the grate, as strong as the fire is), steel instead of black iron at the joints, temper colours and soot round the fire door, the bare spot where he drums.
- Sound: `own` is the rap on the glass and the needle that ticks back (it follows `x_gauge_*`), `laugh` answers a good blow (`audio/mix/signatures.mjs`, `audio/mix/tools/make_moves.py`).
