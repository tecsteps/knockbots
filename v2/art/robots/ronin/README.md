# RONIN

The samurai. Red lacquer plates with gilt rims over dark steel, a travelling hat with a crescent crest, one hand at the hip, a blade that folds along the right forearm. Still, exact, dry: every movement ends in stillness. R-04.

## Put him into the game

1. `cd v2/engine && python3 tools/content.py` copies `export/runtime/*.kbm` and `*.ktx2` to `assets/fighters/` and writes `ronin: fighters/ronin.kbm` into the manifest.
2. Copy `export/runtime/ronin.kba` to `assets/fighters/clips/`. `content.py` does not copy clips.
3. Add his bit (2) to the mask in `shared.kba`, otherwise the engine never asks for `ronin.kba`. Do not cook `shared.kba` again for this (the export has moved on since): only the robot mask in its header changes, the uint32 at byte 32. In the game since 24 December; mask 318 = Ronin, Halo, Titan, Viper, Echo, Brass.
4. His finish in `src/app/own.h`, one more entry in the list and one more name in the `return`:
   `ronin{{1, .90f, .05f, .35f}, {.235f, .0085f, .0085f, 1}, {1.f, 1.f, 1.f}, 1.2f, .25f};` and `f.name == "ronin" ? &ronin :`
   The first four numbers are fire, calm (higher = drier, fewer drops and streaks), strength of the rim light, form shadow. The second four are the colour the second paint replaces.
5. **One change in `shaders/mesh.wgsl`, without it the red turns pink.** The white edge light mirrors in flat lacquer. Put this line before `if (mask.rim > .002) {`
   `let who_ = fighters[max(v.d.y, 0)]; let shine = select(RIM_SHINE * min(1., 1.25 * who_.own.z), RIM_SHINE, who_.key.w > 1.5);`
   and use `shine` instead of `RIM_SHINE` in the two lines below it (`spec += ... * brdf * comp`, `coatSpec += ... * coatF`). Fighters with a third number of .8 or more look exactly as before. Titan has .16 for another reason; the `select` leaves him as he is.
   Left skirt plate in `arena_front`, red to green: 3.1 with the line, 1.5 without it, 1.2 for the previous model.
6. The scarf is cloth that its clips already animate. In `kSaid` of `src/physics/secondary.cpp` add `{"ronin", "scarf", Kind::Soft},`. Without it the engine swings it a second time.
7. `kLooks` in `src/fx/fx.cpp` already holds his row (index 1).
8. `taunt` is in the pack; the engine did not call that clip when this was written.

**Second paint:** works through `key` above. The page chose white lacquer in the mirror match, which reads well next to the red one.

## Build

    v2/tools/blender.sh v2/art/robots/ronin/make.py [OUT 2048]        build, bake, export (about 7 minutes)
    KB_POSES=poses.npz v2/tools/blender.sh v2/art/robots/ronin/review.py GLB OUT hero,head,damage     run `silhouette` last, it replaces the materials
    v2/tools/blender.sh v2/art/robots/ronin/preview.py OUT high stance front34,head                  look without a bake
    python3 v2/art/robots/ronin/metrics.py ; python3 v2/art/robots/ronin/attached.py ronin.glb       counts; do hinged parts hang on their hinge

`make.py` prints `no hit`: surface whose bake rays found nothing. Anything above a few cm2 shows the colour of a neighbour.

Clips (W = work folder, A = a copy of `art/anim`, next to it a copy of `art/kit`):

    export KB_ANIM_WORK=W KB_BODY=ronin
    cd A; python3 tools/dump_glb.py EXPORT/ronin.glb ronin
    python3 RONIN/own.py A W/base/ronin_clips.glb                                                      shared clips with his stance, his own clips
    python3 RONIN/layer.py A EXPORT/ronin.glb EXPORT/ronin.json W/base/ronin_clips.glb EXPORT/ronin_clips.glb     hat, blade, skirt, scarf, thumb
    python3 RONIN/poses.py A EXPORT/ronin.glb EXPORT/ronin_clips.glb poses.npz                          frames for review.py, sheet.py, clash.py
    v2/tools/blender.sh RONIN/clash.py EXPORT/ronin.glb poses.npz 1 [clip ...]                          which parts enter which, distance of the left hand to the rail, per clip
    python3 RONIN/sheet.py GLB poses.npz OUT.jpg side ko:10,20,30 size=300x390 follow=1                contact sheet without Blender
    python3 RONIN/viewer.py EXPORT A EXPORT/ronin_clips.glb show.glb idle walk_f jab_R                  plain GLB for a web viewer

Runtime files: `python3 slim.py EXPORT/ronin.glb slim/ronin.glb` with `ronin.json` beside it, `kbcook model slim/ronin.glb ronin.kbm --mode xuastc6 --quality 30`, `clipcook ronin.kba ronin_clips.glb ronin_clips.json --robots 2` (`ronin_clips.json` is written to `W/base` by `own.py`).
Then `lodcut ronin.kbm out.kbm .013 .0033 .038 .016 .5`, and `out.kbm` goes into the runtime as `ronin.kbm`. `lodcut` is built from `lodcut.cpp`, the command stands in its head. Without this step LOD1 and LOD2 show black and gilt streaks on the red plates; phones draw LOD1.
`node engine_shots.mjs OUT ENGINE_COPY arena blackout mirror` takes the engine pictures, `lodswap.py` puts LOD1 or LOD2 in the place of LOD0.

| File | Holds |
|---|---|
| `lac.py` | his form language: lames with gilt rim, lacing, lacquer in three layers, blade steel, cloth |
| `trunk.py`, `head.py`, `arms.py`, `legs.py`, `build.py` | the parts and the skeleton |
| `wound.py` | torn joints: lacquer edge, iron tube, hot core, snapped shaft, cut cord |
| `own.py` | stance, idle, walk, intro, wins, taunt, guard, duck, signature, both knockouts that differ from the shared ones, and arm paths around his own trunk |
| `fit.py` | second pass over every solved clip: left hand closed on the rail by contact, arms led round his own body and hat, grip on the opponent in the shoulder throw. Results are cached in `W/fit` |
| `layer.py` | keys for hat (kept off body and floor), blade, skirt plates, thumb, and the simulated scarf |
| `lodcut.cpp` | LOD1 and LOD2 again: texture islands stay apart, eyes and furnace stay whole |
| `clash.py`, `dry.py`, `sheet.py`, `ras.cc` | checks and previews |
| the rest | copied from Volt, Brass and Halo and adapted |

## Decisions

- **Three values:** red plates on the outside, near-black lacquer inside, pale cord and scarf as the only light accents. Limbs stay apart from the trunk in Neon Heights and in Blackout.
- **Silhouette:** wide hat, narrow waist, skirt, blade behind the elbow. No line in common with Volt.
- **The left hand holds the leather grip of the scabbard rail** and leaves it for a left-hand blow, the guard, the jump and when he is hit or thrown. `RAIL`, `GRIP` and `LEATHER` in `trunk.py` are the only place where the grip is defined; `fit.py` and `clash.py` read them from there. The fists are low in the idle and come up only in the guard.
- **Red over foil:** the lacquer carries metalness (.60 to .75), so its reflections are red and not white.
- **Damage is lacquer damage:** long blade cuts, bites out of the rim, then flakes down to the iron. The nick in the hat brim is an old cut and always there.
- **The skirt answers the legs:** `layer.py` turns each plate out as far as the thigh below it needs; the engine's hinge swings around that.

## Moving parts

| Bone | Does | Kind |
|---|---|---|
| `x_brace_hat` | hat, tips in wins, guard and falls | keyed |
| `x_fang_blade_R` | blade, 0 folded to 172 degrees drawn | keyed |
| `x_tasset_F/B/L/R` | skirt plates | hinge on top of keys |
| `x_brace_tasset_*` | no geometry; lever that puts the engine's collision point at the lower edge | keyed |
| `x_sode_01..03_S` | shoulder lames | hinge |
| `x_scarf_01..08` | scarf tail, never rises more than 20 degrees above level | keyed, soft on top |
| `x_rope_01..04` | rope ends | spring |

Eyes, emitters (blade root and tip, furnace, rail mouth, torn joints), controls and sound marks are in `export/ronin.json`.

## Measured (final model)

| | RONIN | Limit |
|---|---|---|
| Visible triangles LOD0 | 114,951 | 120,000 |
| LOD0 / 1 / 2 with stumps | 124,210 / 47,889 / 23,570 | |
| Vertices with stumps | 159,242 | 190,000 |
| Draw calls, bones | 16, 114 | 35, 128 |
| Runtime pack with clips | 7,981,579 bytes | 8 MB |

82 clips, all looked at as contact sheets.

| Motion | Worst value | Where |
|---|---|---|
| Hand on the rail, gap | 0.8 mm | limit 5 |
| Hand on the rail, sinking | 2.8 mm | limit 3 |
| Contact error of an attack | 2.3 mm | `airjab_L` |
| Planted foot | does not slide | |
| Loop gap | 0.03 mm | |
| Hat below the floor | never | |
| Hat into the body | 10 mm | `ko_trip` |
| Scarf above level | 20 degrees | |
| Foot slip in a fall, per frame | 45 mm | `thrown_shoulder` 35; `ko_air` 30, `ko` 21 |

`clash.py` looks at every third frame, 1,243 poses. Every ko ends flat on the floor and still.
The value `throw_grip_worst_gap_mm` in `ronin_clips_report.txt` is measured against the shared grip points, which `fit.py` replaces; ignore it.

## Open

- **The red depends on the engine.** Without the line in `mesh.wgsl` (step 5) the left skirt plate falls back to 1.5:1.
- **`ko` ends on his back,** not on his side: he falls sideways over the knee and one hand, then rolls over. The blade tip dips 11 mm into the floor at frame 33.
- **Arms:** `hit_mid` 3 to 14 the folded blade and the right forearm graze the right thigh. Single frames elsewhere: forearm at the hat in `block_hit` 3, `jab_over_R` 3, `thrown_vault` 9 to 12; left forearm at the hip on its way back to the rail.
- **`throw_lift_shoulder`:** the grip is up to 16 mm (left) off the opponent, one frame of the right hand sinks in 44 mm.
- **Crescent:** 28 mm deep now, still a thin line exactly from the side.
- **`low_R`:** the blade lies under the arm, it does not lead.
- The mask stays dark in Neon Heights although its cheeks are one step lighter; the eyes carry the face there.
- `arena_damage` was not used: damage was judged with `duel_worn` (20 health) and the lost-limb shots.
- 18 kB of room are left in the runtime pack.

## Second coat (`../repaint.py`)

The textures of the build are painted over once more without Blender: `python3 ../repaint.py ronin`, then `cook ronin WORK QUALITIES` for the engine and `menu ronin` for the body in the menu. After a new build run it again, once.

`mesh.wgsl` knows him by `gaze.w` 2: the mask under the hat gets light from the floor, and the eye slit runs on to the temple (`sideLight`).

## Licence

Everything is made by these scripts. No foreign models, textures or fonts.

## Pass of 26 December: beside VOLT

- **Machine under the plates** (`lac.gear`, `legs.py`, `arms.py`): brass wheel train on the inner side of the thigh, wheels at knee and elbow that turn with the lower limb against a pinion on the upper one, brass tendons on the upper arm. Hubs and the ribs of the beam are only in the bake source; 117,733 visible triangles of 120,000.
- **Wear with a cause**: from the rim of a plate inwards, not in its middle; wheels are old brass in oil (`wheel`), sunk under the strips. `WORN` (where he is hit and rubs) and `GREASE` (below every joint) in `lac.py`. The cheek plates are red `menpo` with gilt moustache; `repaint.py` leaves them red.
- **Eye**: `lids()` in `engine/src/app/own.h` (narrow in guard and while he holds the blade, wide when hit, heavy under 35 % health, slow blink), drawn in the kind-2 branches of `engine/shaders/mesh.wgsl`. Not in the menus.
- **Clips**: `idle` is 264 frames (breath, thumb pats and the blade trembles, weight to the rear leg, blade loosened by a thumb's width). `reed()` in `own.py` makes his seven hit clips from the shared ones; `_getup` is his in `tripped` only, the throw clips keep the shared one. Solve single clips with `art/anim/choice.sh ronin WORK CLIP...` (`KB_RULES=engine/src/gen/rules.h`), then `keep.py` puts them into the export.
- **Signature**: the pose sinks and turns further the longer he holds it (`sig/volt_ronin_halo.h`), the light runs on past the point (`fx/sig.cpp`, `bladeLight`).
- **Sound**: `audio/mix/tools/make_robots.py ronin()`: step, effort and idle with the weight below 200 Hz. The pats are heard through `move.lid`, because the blade moves.
