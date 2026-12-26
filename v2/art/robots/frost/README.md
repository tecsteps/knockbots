# FROST

F-06, the sentinel. An inspector of fights, deadly serious. A walking cold store: pale blue enamel, white quilted insulation, frosted aluminium. Two cold tanks on the back feed square forearms through frosted pipes. The ice grows from the valves and the cold plates, never on a joint.

## Build

W = a work folder outside the repo.

    FROST_WORK=W/work v2/tools/blender.sh v2/art/robots/frost/make.py OUT 2048      build, bake, export (4 to 11 min)
    python3 surface.py W/work OUT/textures OUT/frost.glb                            paint only: new paint and frost, no Blender
    python3 trim.py OUT/frost.glb                                                   wounds under 1,100 triangles
    ./clips.sh OUT W/cl                                                             82 clips: own.py (stance, own clips), then gears.py (eyelid, handwheel, ice ridge)
    python3 poses.py W/cl/anim OUT/frost.glb OUT/frost_clips.glb OUT/poses.npz $(all clip names)
    python3 check.py OUT OUT/poses.npz --fail                                       floor, rams, hose ends; stops the build on a violation
    ./cook.sh OUT W/ck RUNTIME                                                      frost.kbm, frost.kba, 9 ktx2

Checks and pictures:

    export KB_BODY=frost KB_ANIM_DIR=W/cl/anim KB_ANIM_WORK=W/cl/solve FROST_JSON=OUT/frost.json
    python3 metrics.py OUT
    python3 poses.py W/cl/anim OUT/frost.glb OUT/frost_clips.glb poses.npz idle walk_f boot_R
    python3 through.py OUT/frost.glb poses.npz 2                                    which limb enters which part
    python3 sheet.py OUT/frost.glb poses.npz sheet.jpg side walk_f                  contact sheet without Blender
    KB_POSES=poses.npz v2/tools/blender.sh v2/art/robots/frost/review.py OUT/frost.glb PICTURES hero,head,c:boot_R:12:side
    python3 viewer.py OUT W/cl/anim show.glb idle walk_f boot_R                     plain GLB for a web viewer
    python3 lodswap.py frost.kbm LOD.kbm 1                                          draw LOD1 as the camera model
    node engine_shots.mjs PICTURES ENGINE_COPY fightcam_new shock bo_far mirror     engine pictures

In `review.py`, run `silhouette` in a call of its own: it blacks out everything that follows.

## Integrate

1. Copy `export/runtime/frost.kbm` and `frost_*.ktx2` to `engine/assets/fighters`, `frost.kba` to `engine/assets/fighters/clips`.
2. `python3 engine_patch.py ENGINE_DIR --dry`, then without `--dry`, then rebuild the engine. It is safe to run twice and stops if the engine's text has moved on. It changes:
   - `src/app/own.h`: his finish, read from `export/frost.json`, `looks.finish`
   - `src/physics/secondary.cpp`: ice ridge, handwheel and eyelid are keyed, no springs. Only the tags on the hip swing
   - `src/lights/robotlights.txt`: his beam starts in the lamp of the door, his glow in the eyes
   - `src/app/app.cpp`: `kSecondFrost`, signal red {.270, .028, .023, 1} for the second of two Frosts; the others keep `kSecond`
   - `shaders/mesh.wgsl`: robots whose `key.w` is 1.25 (only his) see pink and violet light with 20 % of its saturation on the paint and 45 % in the reflections: the blue stays blue in Neon Heights. Warm light (red over green over blue) he takes with 78 and 90 %, or he looks pasted into a sunset. **The patch still holds the older line without the warm part; do not run it over the present shader**
   - `src/fx/fx.cpp`: vapour that falls from his valves and out of his torn joints, at the emitter points of the sidecar
   - `assets/manifest.json`: `fighters/frost.kbm`
   - `assets/fighters/clips/shared.kba`: his bit (64) in the mask of the robots with clips of their own. Without it the engine never asks for `frost.kba`. If `shared.kba` is cooked again, add 64 to `--robots`
3. `kLooks` already has his line (paint 0x4F86B8, Ice).
4. **Mirror match:** the patch sets his second paint, signal red (`looks.second` in `export/frost.json`). A white one would come close to Halo.
5. Emitters (valves, vents, torn joints), eye positions and moving parts are in `export/frost.json`: `emitters`, `looks.eyes`, `controls`. `controls.slate` is the writing plate and the fingertip that writes on it.

`taunt` is an extra clip.

## Files

| File | Holds |
|---|---|
| `base.py`, `forms.py` | form language: folded plate, quilted jacket, frosted pipe, ice |
| `ice.py` | crystals and frozen lumps as one closed skin, from one distance field |
| `check.py` | the three automatic checks: deepest vertex under the floor per clip, overlap of every ram stage (15 mm at least), distance of the hose ends to their unions, all on `frost.glb` with the solved poses |
| `trunk.py`, `arms.py`, `legs.py`, `build.py` | the parts, skeleton, stumps |
| `paint.cc`, `surface.py` | enamel, insulation, metal, rime, ice, damage order |
| `own.py`, `gears.py`, `pose.py` | stance, own clips, body volumes, moving parts |
| `engine_patch.py` | the lines he needs in the engine |
| `make.py`, `charts.py`, `pack.cc`, `detail.py`, `glow.py`, `trim.py`, `metrics.py`, `slim.py`, `lodcut.cpp`, `viewer.py`, `lodswap.py`, `poses.py`, `sheet.py`, `ras.cc`, `hits.py`, `hit.cpp`, `through.py`, `clip.py`, `preview.py`, `review.py`, `engine_shots.mjs` | copied from the other robots and adapted |

## Decisions

- **A cabinet that fights.** Square door with hinges and a handle for a chest, boxes for shoulders and forearms, a square head with a visor and an eyelid. No round shell, that is Volt's.
- **Blue in front, white at the sides, metal between.** Halo is white with thin lines; Frost has large blue plates, quilted cloth and heavy frames.
- **The enamel** is a little more cyan than the #4F86B8 of the art bible (linear .074, .252, .418), because the pink light of Neon Heights pulled the first version towards lavender.
- **Ice has a source.** The cold comes from the tanks, runs through the manifold behind the neck, over the shoulder box, down the upper arm and through a swivel at the elbow into the forearm. Every pipe on the way is white with hoarfrost. Ice grows from the relief valve on the crown, the cold plate on the shoulder, the forearm union and the slots of the grille, never on a joint: milky and rimed at the root, clear at the tips.
- **The rams are telescopes** with two to four stages. Their reach (`REACH` in `build.py`) was measured over all clips; `check.py` measures it again.
- **The form on his forearms** is a decal: his notes on the left, the page for the loser on the right, with a red stamp.
- **Quilting is mostly in the normal map**, with weak seams: strong ones turned into noise at fight distance.
- **Chips only where something can strike:** rims, corners, folds. A flat stays whole.
- **Idle:** writes on the frosted forearm with one finger, reads it over. The fingertip is solved onto the plate, it does not hover. Intro: enters the time, looks up. Wins: both forearms level across the door, one over the other, and one nod; writes the result, stamps it with the fist and shows it. Taunt: flat hand, one finger. Ko: locks and falls backwards in one piece.
- **Wear with a cause** (`repaint2.py`, the last coat, over `../repaint.py`): meltwater runs down from under the ice and leaves lime, or rust where it passed a bolt; oil under the joints; dirt from the hall on boots and shins; quilts off-white, not grey. Ice is blue and lets light through at its edges.
- **The porthole at the temple** is the eye one sees from the side: the iris goes to where he looks (`porthole` in `engine/shaders/mesh.wgsl`). The two strips of the visor follow the gaze too (`lens` in `engine/src/app/own.h`).
- **Idle, eight seconds:** writes, reads it over, moves his weight to the other boot in one piece, the compressor cuts out, he looks down and strikes his own door, it starts again with a kick. The handwheel falls shut and flies open with it: that is what the sound hears (`frost.lid` in `audio/mix/moves.mjs`).
- **Under 35 %** (`hurt`) he holds the door shut with one hand and drops a hand's breadth whenever the compressor misses. The layer is as long as the idle; change both together.
- **He does not bend, he tips.** A jab turns only the head; it is put straight again with a click. A blow on the door folds him at the hips, forearms shut. A boot sends him over onto his heels in one piece, he teeters and comes down on both soles. K.O.: he locks, a knee gives, he falls in the pose in which he stopped, and only the floor breaks him open.
- **Guard:** two cupboard doors shut, a quarter of a metre lower than his stance.
- **Walk:** a wardrobe that is walked over a floor, tipped onto the boot that stands.
- **Cold Snap:** gathers high, then drops the hips and presses both palms towards the floor at frame 13, and stays there. The ice trail of the engine starts in front of them.
- **Heavy blows:** in the six jabs and the uppercuts pelvis and shoulders turn as one block, the hips drop with the fist, and he needs three frames longer to stop.
- **Shoulder throw:** he turns in beside the opponent, the left arm pulls, the right one lets go before it would have to reach through his own chest.

## Measured on the delivered build

| What | Value |
|---|---|
| Visible model | 113,976 triangles, 19 meshes, 97 bones, 5 materials, 3 LODs in the pack |
| Wounds / caps | 1,076 to 1,095 / 828 to 915 triangles |
| `export/runtime` | 7,012 KB |
| Clips | 82, 3,799 frames; all 22 attacks strike on the engine's frame, contact error at most 0.9 mm |
| Deepest point under the floor | -6.6 mm, `low_L` frame 2, tip of the right toe. All falls 0.5 mm or less. (An older README said 5.3 mm; that was measured on a stand-in body, not on his own model.) |
| Last frame of every ko | on the floor within 0.5 mm |
| Drift of a planted foot | at most 3.4 mm (`land_hard`) |
| Smallest overlap of a ram stage | 19 mm (shoulder and waist), limit 15 |
| Hose ends | at most 11.2 mm from the centre of their socket |
| Writing fingertip | 0.0 mm from the plate while he writes |
| Hue of the thigh plates | studio 201.5 deg, Neon Heights 207.4 and 210.5, Blackout 197.5: at most 9 deg off |

## Open

- **Shared falls and one-legged clips:** the shins cross. `through.py` reports up to 119 mm in `no_legs*`, `one_leg_*`, `hit_launch`; forearm in thigh up to 119 mm in `hit_low`, 93 in `hit_mid`. Its bodies are convex and wider than the model, so the visible part is smaller, but it is not zero.
- **Shoulder throw:** while he turns in (frames 4 to 6) the legs pass through each other, up to 88 mm by the same measure. Both hands let go of the opponent early on purpose: the gap to the engine's grip path grows to 439 mm.
- **`thrown`:** left forearm 128 mm in the convex chest at frame 12.
- **Forearm at the chest in `idle`:** 93 mm in the convex chest while he looks at his page; in the studio pictures the arm lies in front of the door.
- **Foot slide in a fall:** in `ko_floor` a sole that touches the floor moves 121 mm in one frame (frame 8, left), while he is already going down. Standing clips are not affected.
- **Damage** shows as bare metal on rims, dents and scratches. At fight distance only the torn joint reads at once; the surface damage is much quieter than Volt's.
- **Everything was judged on still pictures** and frame series. Nobody has watched him move in the running game yet, neither the timing nor the LOD change.

## Second coat (`../repaint.py`)

The textures of the build are painted over once more without Blender: `python3 ../repaint.py frost`, then `cook frost WORK QUALITIES` for the engine and `menu frost` for the body in the menu. After a new build run it again, once.

`mesh.wgsl` knows him by `gaze.w` 4: ice is where the wear map has order 1 and no paint; its green channel says how thick the ice stands. Light goes through it, bluer the deeper it is.

## Licence

Everything is made by these scripts. No foreign models, textures or fonts.
