# ONYX

A machine that was built wrong. Blackened steel, one half in dark crimson enamel, held together by staples; one long horn and the stump of its twin; a furnace in the right shoulder and an empty seat where the left one was. It hangs forward from the hips, the claws reach the knee, and it never stands upright. Not a monster: every part is forged, bolted and driven like a machine.

## Build

W = a work folder outside the repo. Blender and the cooker are heavy jobs; run them one at a time.

    TMPDIR=W/tmp v2/tools/blender.sh $PWD/make.py OUT 2048                          build, bake, export (about 8 min)
    ./clips.sh OUT W/cl                                                             82 clips: own.py (stance, own clips), then bellows.py (lids on the shoulder blades)
    ./cook.sh OUT W/ck RUNTIME                                                      onyx.kbm, onyx.kba, 9 ktx2
    c++ -O2 -std=c++20 -I v2/engine/src -I v2/engine/third_party/meshoptimizer/src lodcut.cpp v2/engine/third_party/meshoptimizer/src/*.cpp -o W/lodcut
    W/lodcut RUNTIME/onyx.kbm W/onyx.kbm                                            LOD1 and LOD2 again without the parts nobody sees there

Checks and pictures:

    python3 metrics.py OUT
    KB_BODY=onyx KB_ANIM_WORK=W/cl/solve python3 poses.py W/cl/anim OUT/onyx.glb OUT/onyx_clips.glb poses.npz idle walk_f boot_R
    KB_ANIM_WORK=W/cl/solve python3 through.py OUT/onyx.glb poses.npz 2             arm and leg inside another part, mm
    v2/tools/blender.sh clash.py OUT/onyx.glb poses.npz 3                           triangles that cut each other
    KB_ANIM_WORK=W/cl/solve python3 sheet.py OUT/onyx.glb poses.npz sheet.jpg side walk_f follow=1
    KB_POSES=poses.npz v2/tools/blender.sh review.py OUT/onyx.glb PICTURES hero,head,side
    KB_BODY=onyx KB_ANIM_WORK=W/cl/solve python3 viewer.py OUT W/cl/anim OUT/onyx_clips.glb show.glb idle walk_f jab_L
    node engine_shots.mjs PICTURES ENGINE_COPY arena_front blackout mirror          engine pictures

`preview.py` draws the source without a bake, `dry.py` even without Blender (Python 3.12 with numpy, mathutils, triangle).

## Integrate

1. Copy `export/runtime/onyx.kbm` and `onyx_*.ktx2` to `engine/assets/fighters`, `onyx.kba` to `engine/assets/fighters/clips`.
2. Manifest: `"onyx": "fighters/onyx.kbm"` under `fighters`.
3. `shared.kba` needs its bit in the mask of the robots that have their own clips: `clipcook ... --robots` value 512 added, or bit 512 set in the 32-bit word at byte offset 32. Without it the engine never asks for `onyx.kba`.
4. `python3 engine_patch.py ENGINE_DIR --dry`, then without `--dry`, then rebuild. All or nothing, safe to run twice, stops if the text has moved on. Four files: `src/app/own.h` its finish (`key.w` 1.25 marks black steel); `shaders/mesh.wgsl` three lines that act only on that mark (less hue and gloss from coloured light, less of the Blackout headlamps, red lead primer round every chip); `src/fx/draw.h` and `src/fx/fx.cpp` the Rift Claw trail: four thin lines from the four real claw tips, cold after 0.2 s, instead of three straight ones from a point before the hand. A stand-in without finger bones keeps the old rule.
5. `kLooks` and `robotlights.txt` already have its lines.
6. Mirror match: the key colour is the crimson enamel only, so the second Onyx gets a bone-white half and keeps its black steel.
7. `export/onyx.json` also has the emitters (claws, bellows, tear, shoulder grate, stumps), the eye positions, sound marks and the moving parts under `controls`. The lids on the shoulder blades are keyed, the shoulder lames are hinges, the chain is a spring. The claw emitters (`rift_*`) carry clip, frames, width and life of the trail; the engine patch uses the same numbers, nothing reads the list itself yet.

`taunt` is an extra clip: one step nearer. Nothing in the engine plays it yet.

## Files

| File | Holds |
|---|---|
| `forge.py`, `forms.py` | materials (steel, enamel, bare rims, temper colours at strike points) and the form language |
| `trunk.py`, `head.py`, `arms.py`, `legs.py`, `wound.py`, `build.py` | the parts, stumps, skeleton |
| `glow.py` | the coal picture, eyes, heat in a fracture |
| `own.py`, `bellows.py`, `pose.py` | stance, own clips, shared clips fitted to its long arms, lids, still poses |
| `strikes.py` | every blow in its own way: claws open and hooked, trunk low, the other arm hanging; kicks, spins, air rakes, Rift Claw, one-leg hops |
| `make.py`, `charts.py`, `pack.cc`, `detail.py`, `slim.py` | bake and export |
| `lodcut.cpp`, `lodswap.py` | LOD1 and LOD2 without small parts; look at a LOD in the engine |
| `engine_patch.py`, `engine_shots.mjs`, `cook.sh`, `clips.sh` | engine |
| `limbs.py` (angles of the limbs and lean at the hit), `through.py`, `clash.py`, `attached.py`, `metrics.py`, `sheet.py`, `poses.py`, `review.py`, `viewer.py`, `dry.py`, `preview.py`, `clip.py`, `ras.cc` | checks and pictures |

## Decisions

- **Uneven on purpose.** Right: big enamelled shoulder with the furnace grate and two spikes, one of them clearly the greater. Left: a small bare cap with an empty seat of the same size. One horn, one snapped stump. One lid on the hump open, one patched.
- **Readable although almost black.** Matt iron in the gaps, hammered steel that breaks the light into facets, crimson on one side, matt against glossy sheets on the chest. The ground edge is bright only where something strikes (knuckles, claws, knees) and fades on long stretches elsewhere.
- **Coloured light.** Any grey steel turns lilac in Neon Heights and gold in Blackout. The paint alone cannot stop it, because the sheen does not depend on the paint. So the steel is dark (3.6 %) and the engine takes hue and strength out of its sheen. Blackout still lays orange haze in front of everything: there Onyx is a dark shape with a lit face, not black.
- **Old iron, not plastic.** Every plate has hammer facets of about 30 mm, own roughness per material (steel .42 with scale islands, enamel .28, cast iron .74, ground edges about .20), primer round the chips, soot at every opening to the fire.
- **Glow has a source.** Only fire: eyes, mouth grate, the tear in the chest, the shoulder grate. No red light, nothing blinks.
- **Built wrong, still a machine:** the tear is held by staples, the tag of the pair on its chest is struck out, the forge was never finished on the left. Every joint shows its pin, rod or bellows.
- **Idle:** it rocks as if hung on a chain; the right claws run down its own front thigh and touch it. **Intro:** on all fours with the claw tips on the ground, gets up halfway. **Wins:** still looking for something to hit; tears at the floor. **KO:** falls, gets one claw under itself, falls again.
- **It does not box.** Jabs, hooks and uppercuts are rakes with open fingers; at the hit the arm is long and the trunk lies forward. Only the block closes the hands.
- **Long arms.** The shared clips were made for a shorter reach. `hit_mid`, `hit_low`, the landings, `hit_launch`, `thrown_shoulder` and the shoulder throw were changed so that the forearms go round its thighs, chest and head.

## Measured

| | ONYX | Limit |
|---|---|---|
| Visible triangles LOD0 | 117,036 | 120,000 |
| LOD0 / 1 / 2 with stumps and caps | 125,443 / 43,746 / 14,470 | |
| Vertices with stumps (glb / cooked) | 166,390 / 163,855 | 190,000 |
| Draw calls, bones | 13, 95 | 35, 128 |
| Emissive surface | 0.54 % | 2 % |
| Wounds, caps | 896 to 1,060, 739 to 754 triangles | 1,100 |
| Runtime pack with clips | 7.6 MB (`xuastc6`, quality 26) | 8 MB |

Clips: 82, of which 80 are whole poses (`review/all_clips_*.jpg`, five frames each) and two are additive. All 23 attacks touch on the engine's startup frame, contact error at most 3.9 mm (`backfist_L`). Planted feet do not slide. Deepest point below the floor 0.1 mm on the stand-in body. Every `ko` ends lying.
Engine: Neon Heights, Blackout, Sunset Shrine, mirror match, worn, lost arm, leg and head, LOD1 and LOD2 on the camera model: 23 pictures, no GPU errors.

### Limbs at the hit

`limbs.py` measures them. Straight blows have the elbow or knee at 150 degrees or more. Bent on purpose or by reach: `airjab_R` (142) and the left arm of the Rift Claw at frame 11, which follows the right one. `boot_R` (154, wanted 155) and `roundhouse` (157, wanted 160) are just short; the kicks lean back 16 to 42 degrees.

## Values step

After a bake the parts have too similar brightness. `python3 values.py export` repaints the exported textures (worn grey steel on head, forearms, shins and feet, dark inner frame, ground edges, wider embers and heat-tempered steel around them); it needs only `export/onyx.glb` and refuses a second run (`export/textures/values.txt`).
`python3 retex.py KBCOOK export WORK 22,19` then cooks only the textures. The mesh in `onyx.kbm` stays byte for byte, only the texture names in it change, so the old `onyx_*.ktx2` must be deleted in `engine/assets/fighters`. A file that would become larger is taken from the next quality in the list, or nothing is written. `atlas.py` finds parts, edges and creases for the repaint.

## Open

- **Big shoulder and head** cut each other in 189 of the checked frames, also in the win poses. The shoulder follows the arm by rule (0.7); a smaller share or a smaller plate would solve it. Seen from the game camera it reads as a shoulder pulled up to the ear.
- **Idle scrape:** the claws lie on the left thigh at frames 72 to 74 (0 to 3 mm); between 62 and 70 they hang free above it. Checked on the vertices every second frame, nothing cuts in.
- **Pivot feet** slip on the turn: `backfist_R` 19 mm per frame at its worst, `backfist_L` and `sweep` 11 to 12, `roundhouse` 9. `land` and `land_f` 22 for one frame.
- **Shin and thigh** touch by 20 mm in `backfist_L` (frame 12), hand and thigh by 25 mm in `ko_floor`. The limping clips are only right with the leg gone.
- **Shoulder throw** holds its grip within 67 mm.
- **Blackout:** the steel is dark and face and grate glow, but the haze and the bloom of the chest lamp still lie over the body, and polished edges flash pale. That is the arena's light, not the material.
- **Rift Claw trail** follows the real claw tips but is nearly straight: the hand crosses the picture in few frames.
- **Behaviour from the character sheet** that needs the engine: sparks at the thigh in the idle, seams from red to yellow when badly hurt, glow that goes out last, `taunt`. The clip, emitters and `glow` material are there.

## Licence

Everything is made by these scripts. No foreign models, textures or fonts.

## Fire, blows and sound (second pass)

- `wider.py` (once, on `export/onyx.glb`; it marks itself) and `wider.cpp` (the same warp on the cooked `.kbm`) open the tear in the chest by up to 22 mm and the eye slits by up to 6 mm. No point is added.
- Embers in the joint gaps, the bright ground edges and the dark seat on the left are in `engine/shaders/mesh.wgsl` (Onyx block, `emberAt`). How the fire breathes, draws in before a blow, jumps after a hit, goes yellow below 42 % and dies last is in `engine/src/app/own.h`.
- `manner.py`, loaded by `own.py`: how he takes a blow (`hit_high`, `hit_mid`, `hit_heavy`, `guard_break`) and gets up over all fours (`tripped`). `hit_heavy` must first carry the chest behind the boots: `src/anim/test.py launch` checks it.
- Clips go into the pack one by one; the shared throws in it belong to others, so the whole pack is not cooked again.
- Sound: `onyx()` in `audio/mix/tools/make_robots.py` and `make_moves.py`. Bellows breath, hammered plate, then the fire up a third, claws in threes. Weight below 120 Hz stays.
