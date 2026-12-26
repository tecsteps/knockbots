# ANUBIS

The pharaoh. Black bronze with warm edges, wide gold plates, lapis enamel, a jackal head with 28 cm ears that turn before the head does, a collar of 24 leaves that opens like the hood of a cobra, one open palm. He stands still, moves one thing at a time, and holds it a little too long.

## Build

W = a work folder outside the repo.

    v2/tools/blender.sh v2/art/robots/anubis/make.py OUT 2048      build, bake, export (6 min)
    ./clips.sh OUT W/cl                                            82 clips: own.py (stance, own clips) with fit.py, then layer.py (ears, collar, loin panel, cape); 7 min, no Blender
    ./cook.sh OUT W/ck RUNTIME                                     anubis.kbm (LOD1 and LOD2 through lodcut), anubis.kba, 9 ktx2

`clips.sh` and `cook.sh` take the Python to use from `PY`; it needs numpy, scipy and Pillow.

Checks and pictures:

    python3 metrics.py OUT ; python3 attached.py OUT/anubis.glb                                                counts; do hinged parts hang on their hinge
    KB_BODY=anubis KB_ANIM_WORK=W/cl/solve python3 poses.py W/cl/anim OUT/anubis.glb OUT/anubis_clips.glb poses.npz [clip ...]
    KB_ANIM_WORK=W/cl/solve python3 through.py OUT/anubis.glb poses.npz 2                                      which limb enters which part, in which frame
    KB_ANIM_WORK=W/cl/solve python3 sheet.py OUT/anubis.glb poses.npz sheet.jpg side walk_f boot_R:4,8,12      contact sheet without Blender
    KB_POSES=poses.npz v2/tools/blender.sh review.py OUT/anubis.glb PICTURES hero,head,clip:boot_R:12:-62:1    studio pictures of the export
    KB_BODY=anubis KB_ANIM_WORK=W/cl/solve python3 viewer.py OUT W/cl/anim OUT/anubis_clips.glb show.glb idle walk_f    plain GLB for a web viewer
    node engine_shots.mjs PICTURES ENGINE_COPY arena bo_far well mirror                                        engine pictures

## Integrate

1. Copy `export/runtime/anubis.kbm` and `anubis_*.ktx2` to `engine/assets/fighters`, `anubis.kba` to `engine/assets/fighters/clips`.
2. `python3 engine_patch.py ENGINE_DIR --dry`, then without `--dry`, then rebuild. Safe to run twice, stops if the engine's text has moved on. It writes:
   - `src/app/own.h`: his finish (`looks.finish` in `anubis.json`)
   - `src/physics/secondary.cpp`: ears, collar, loin panel and cape are `Soft` (the clip leads, they follow). Without these lines the ears shake like springs, the collar does not follow its clip and the cape swings a second time on top of its clip
   - `src/app/own.h`, `src/app/app.cpp`: `own::cover`. When his head is gone, the twelve collar hinges stand up one after the other and close over the neck
   - `src/fx/fx.cpp`: `sand`. **Required, otherwise the idle has no reason:** while the right palm is tipped, sand runs over its fingers into the left palm
   - `shaders/mesh.wgsl`: `key.w` 1.25 in his finish means "solid metal body". Blows bare bright bronze with a dark dent, copper under lapis; gold keeps its hue under coloured light and does not burn white under the key lamp. Only for him, all others keep their code path
   - `assets/manifest.json`: `"anubis": "fighters/anubis.kbm"`
   - `assets/fighters/clips/shared.kba`: his bit, 128, in the list of robots with clips of their own; the clips in the pack stay byte for byte. If the pack is cooked again, 128 must be in the `--robots` value, otherwise the engine never asks for `anubis.kba`
3. `kLooks`, `robotlights.txt` and the Gravity Well in the engine already know him and fit.
4. Emitters (`palm_well`, `palm_dust`, `palm_sand`, torn joints), lamps, sound marks and moving parts are in `export/anubis.json`. `sand` in the engine uses the point of `palm_sand`; the other emitters are not read yet.

`taunt` is an extra clip, nothing in the engine plays it yet.

## Files

| File | Holds |
|---|---|
| `temple.py`, `forms.py` | form language and materials: bronze, gold, enamel, granite, pins, slits, hatches |
| `head.py`, `trunk.py`, `arms.py`, `legs.py`, `glow.py`, `wound.py`, `build.py` | the parts, skeleton, lights, stumps |
| `own.py` | stance and own clips |
| `fit.py` | second pass over every clip: the arms find a way round his own chest, head, belt and thighs |
| `layer.py` | ears, collar, loin panel, cape |
| `engine_patch.py`, `clips.sh`, `cook.sh` | integration and runtime files |
| `pose.py`, `make.py`, `charts.py`, `pack.cc`, `detail.py`, `metrics.py`, `slim.py`, `lodcut.cpp`, `viewer.py`, `poses.py`, `sheet.py`, `ras.cc`, `dry.py`, `through.py`, `attached.py`, `review.py`, `engine_shots.mjs` | copied from the other robots and adapted |

`dry.py` draws him in 20 seconds without Blender. Its colours are flat; judge materials only after the bake.

Triangle budget: `FINE` in `temple.py` (rounder curves on what the camera sees close up) and `GAME` in `make.py` (everything else). Both together must stay under 120,000 visible.

## Decisions

- **Three value steps:** black bronze, gold planes at forearm, shin, knee and collar, lapis as the only colour. The gold sits where he strikes and where his outline ends, so the limbs stay readable in Blackout.
- **Every dark plate has a warm bare edge.** The edge is baked, not a light trick.
- **The machine shows at the joints:** four granite drums on ball races as waist, bronze drums at elbow and knee, slats and rams behind the thigh.
- **The collar:** 12 hinges, two leaves each. The contract calls it a hinge or spring part. It is `soft`, because it is acting, not dangling.
- **The gravity coil sits in the right palm only.** So the right hand does everything that matters, and the left hand stays low in all scenes.
- **Idle:** the right palm pours sand into the left one until both weigh the same. An ear hears something at frame 134, the head follows at 140 and finds nothing.
- **Walk:** a procession. Hips, chest and palm stay at one height, only the legs walk.
- **Block:** both gold forearms close in front of the face like a gate, the eyes stay free above the hands, the shoulder plates lift.
- **Gravity Well:** both palms. They open at chest height by frame 9 and close at 16.
- **Eye:** a ball with a lit iris (`x_eye_L/R`) and two gold lids (`x_shutter_01/02_L/R`). No clip moves them: `engine/src/app/own.h` (`watch`) turns the ball to where he looks and brings the lids down: half closed at rest, a slow blink every 3.4 to 6.6 seconds, narrow in a blow, wide for a moment after a hit, shut when beaten. `make.py` keeps the triangles of the lids that the brow hides in the rest pose.
- **Being hit:** he takes it upright, the head goes first, and he comes back slowly; he never folds. When he is tripped he gets up straight.
- **Cape and loin panel** are plates on a chain, the cape as nine rows of overlapping feathers (`layer.py`), with a limit for every clip while he stands. When he falls or bows the limits go and they drape.
- **Entrance:** two steps out of the dark, the collar opens, he waits, waits a little more. **Win A:** the palm sinks all the way down. **Win B:** looks away, the collar opens leaf by leaf, looks back, palm up: silence. **Select:** weighs you, nods once. **Taunt:** the palm goes up. Too light.
- **Knockout:** the head goes round and comes back, he sinks upright onto the right knee, the palm still held out, stays so, then the pillar falls.
- **Under 35 % health** he stands straighter (`hurt_add`). Only the hip lets go twice for a moment.

## Measured

| | |
|---|---|
| Height | 2.007 m, 2.24 m with ears |
| LOD0 | 117,430 visible triangles, 167,557 vertices, 14 meshes; 125,266 triangles with stumps and torn parts |
| LOD1 / LOD2 | 41,980 / 12,664 triangles, stumps and torn parts included |
| Stumps and caps | 646 to 1,041 triangles each |
| Bones | 115 |
| Runtime files | 7.97 MB: kbm 2.95, 9 ktx2 4.51, kba 0.51 |
| Clips | 82, 3,865 frames; 22 of 22 attacks hit on their startup frame, contact error at most 2.5 mm |
| Kicks | knee at contact: boot_R 171, boot_L 163, roundhouse 163 to 175, sweep 176 to 160 degrees, held for at least two frames |
| Walk | cape at most 14, loin panel at most 30 degrees out |
| Floor | body, ears, collar and cape: nothing more than 8 mm below it in any clip (points sampled per bone, `*_add` clips not counted); no planted foot slides |

`report` in the anim folder does not count ears and cape. They used to go up to 19 cm through the floor in falls; `lifted` in `layer.py` folds them away.

The last value of `lodcut` in `cook.sh` is the number of the lamp material. Here it is 1, on other robots 3. With the wrong number LOD2 stays at 34,000 triangles.

## Known limits

- `thrown`, frame 24: forearm 39 mm in the head for a moment. `ko_floor`, frame 1: 24 mm.
- `no_legs*` and `one_leg_*`: legs overlap by up to 68 mm, but in play the missing leg is hidden.
- `ko`, last frame: the cape follows his back, but its lower end stands off stiffly instead of lying on the legs (`engine_knockout.jpg`).
- The sand takes the colour of the arena: under the magenta signs of Neon Heights it is pink.
- `ko_air`: one plate of the loin panel stands up for some frames in the middle of the fall.
- `walk_f`: the last link of the loin panel jumps from 27 to 8 degrees in one frame, when the knee lets go of it.
- Gravity Well: the engine's effect leaves the muzzle free, but still covers the middle of the collar.
- The nostril is black on black and shows only close up.
- The report's throw grip gap of 317 mm is its own measure (glove against a fixed point). `fit.py` holds the arm of the opponent instead.
- Mirror match: the engine turns the lapis into ivory.
- `engine_shots.mjs lost_head` freezes time, so the collar does not move there. For that picture `own::cover` was run with a fixed step.

## Cape in the engine

`engine/src/physics/secondary.cpp` (`hung`): while the trunk is upright the strips stay within about 58 degrees of the plumb line, lower links less, and they keep out of back and legs.

## Licence

Everything is made by these scripts. No foreign models, textures or fonts.
