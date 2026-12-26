# VIPER

Slim cobra machine: a hood that snaps shut, injector fangs on the forearms, a belly of overlapping scales, a tail as counterweight. L-04.

    v2/tools/blender.sh v2/art/robots/viper/make.py OUT 2048              build, bake, export (12 to 35 min, by machine load)
    v2/tools/blender.sh v2/art/robots/viper/review.py GLB OUT hero,head [samples] [scale] [clips=CLIPS.glb]
    v2/tools/blender.sh v2/art/robots/viper/preview.py OUT high guard front34,head
    python3 v2/art/robots/viper/metrics.py                                counts and sizes of ./export
    python  v2/art/robots/viper/viewer.py GLB CLIPS OUT.glb [clips] [px]  small plain GLB for a web viewer
    node v2/art/robots/viper/engine_shots.mjs OUT ENGINE_COPY arena       pictures from the running engine

Without Blender (`dry/`, needs numpy, scipy, pillow, triangle, python-fcl and mathutils; `ras.cc` is compiled with clang):

    python dry/dry.py OUT.jpg guard,punch front34,head game 700x700       quick picture of the game mesh
    python dry/count.py                                                   triangles per source line
    python dry/rig.py ANIM_COPY WORK                                      skeleton and hulls for art/anim
    KB_BODY=viper KB_ANIM_WORK=WORK python own/own.py ANIM_COPY WORK/viper_solved.glb    solves the shared clips and her own ones
    python dry/moves.py SOLVED.glb export/viper_clips.glb [k/n]           adds hood, fangs, jaw, tail and claws, clears plates (dry/clear.py).
                                                                          k/n: one part in its own process; the last call without k/n joins them
    python dry/sag.py export/viper_clips.glb export/viper_clips_engine.glb  keys the tail against its sag in the engine; no longer used: the tail is keyed as drawn
    python dry/depth.py CLIPS.glb min=20 step=2                           how deep parts sit in each other, mm@frame
    python dry/tailcheck.py CLIPS.glb                                     bend between tail links as drawn
    python dry/tailsim.py CLIPS.glb CLIPS_ENGINE.glb [clips]              the tail run through the engine's own spring solver
    python dry/sheet.py CLIPS.glb OUT.jpg side walk_f:0,6,12,18           clip sheet
    python dry/check.py CLIPS.glb step=4 [clips]                          floor depth and which plates cut each other

| File | Holds |
|---|---|
| `build.py` | skeleton, damage stumps, lettering, `build(S)` |
| `trunk.py`, `limbs.py` | the parts |
| `scales.py`, `forms.py` | scale plates, fan geometry; paint, palette, wounds, lighter game versions of kit parts |
| `glow.py`, `charts.py`, `pack.cc`, `make.py`, `detail.py` | as for VOLT: emissive picture, UV charts, packer, bake and export, micro surface |
| `pose.py` | test poses, and the controls `hood`, `fang`, `jaw`, `tail`, `claw` |

After the bake, in this order: `../repaint.py viper` (coat 1 and 2), `thick.py` (stronger limbs), `coat.py` (third coat). Each runs once and leaves a mark. Then kbcook, `engine/tools/sharp.py viper`, `engine/src/anim/cook_shells.py`, `ui/tool/bodies.py viper`.
Single new clips: `own/own.py ANIM SOLVED.glb clip ...`, `dry/moves.py SOLVED.glb NEW.glb`, `dry/merge.py export/viper_clips.glb NEW.glb clip ...` (writes into its FIRST argument, all other clips stay), `dry/side.py ANIM export/viper_clips.json clip ...`, then `clipcook` and `clipedit viper.kba viper.kba +clip=NEW.kba`.

| | |
|---|---|
| Idle | 12 s, five slow circles, the head stays still. Habit 1 (92 to 190): she counts her claws along the forearm. Habit 2 (232 to 312): head tilted, first claw points at a knee, she is asking what it is made of |
| Tail | lies on the floor and draws its line while she stands and walks; winds up and cracks in every blow, whips after a hit, sweeps twice more when she lies beaten (`crack` in `dry/moves.py`) |
| Walk | level, hips swing, the wave runs through the spine, arms trail |
| Blows, hits | `strike`: wound up further, after the contact she sinks under the blow and comes up through the spine; the contact is the shared one. `whip`: ribs further, skull late, an S runs up the spine |
| Eye | a slit in `shaders/mesh.wgsl` (`gaze.w` 5 to 6), driven by `slit()` in `engine/src/app/own.h`: wide at rest, a line when she strikes; a steel lid from below |

## Controls of its own

| Bones | Movement | Driven by |
|---|---|---|
| `x_hood_01..03_S` | six ribs with a membrane between them. Rest pose = open. Closing: `pose.CLOSED` (degrees back, then up, per rib) | keyed in the clips |
| `x_fang_S` | forearm blade, 0 folded over the wrist, 24 degrees = out | keyed in the clips |
| `jaw` | opens on hits and attacks | keyed in the clips |
| `x_tail_01..08` | counterweight, lies on the floor when it falls | keyed, with a small soft spring on top (kind "soft", at most 18 degrees per link) |

The fangs in the mouth are fixed.

## Decisions

- **Outline first:** hood, tail and long claws; no part of VOLT's outline returns. Slim waist, narrow shoulders, long forearms.
- **Feminine only by movement.** The trunk is a snake's belly, not a figure.
- **Belly and throat** are 14 rows of pale scutes, each over the next lower one, with dark side scales tucked under. An earlier version with 5 wide rows looked like tins.
- **Hood:** forged ribs on a hinge column behind the neck, a sheet between them, scales on posts behind the ribs. The posts are needed: the sheet bows backwards when the fan folds, scales lying directly on it cut through.
- **Talon foot** of its own: narrow tarsus, three toes on one axle, rubber pads, heel spur.
- **Glow** only in narrow places: eyes, rib light guides, forearm slits, tail gaps, venom tanks on the back.
- **Clips:** the shared set solved on VIPER's own skeleton, with her own idle, intro, select, wins, holds, taunt, stance and falls (`own/own.py`), plus the layer in `dry/moves.py`.

## For the runtime

- `runtime/viper.kbm` + `viper_*.ktx2`: `kbcook model export/viper.glb runtime/viper.kbm --mode xuastc6 --quality 60`. LOD1 and LOD2 are made by the converter.
- `runtime/viper.kba`: `clipcook runtime/viper.kba export/viper_clips.glb export/viper_clips.json --robots 16`. It belongs in `assets/fighters/clips/`.
- **`shared.kba` must be cooked with VIPER's bit in its robots mask**, otherwise the engine never asks for `viper.kba` and plays stand-ins: `clipcook assets/fighters/clips/shared.kba ../art/anim/export/fight_clips.glb ../art/anim/export/fight_clips.json --robots MASK`, MASK = sum of the bits of all robots with own clips, VIPER = 16. Done only in the private engine copy used for the pictures, not in `v2/engine`.
- `pauldron_S` follows 70 % of the upper arm's swing, as for VOLT.

## Sources

Everything is made here by script. No outside models, scans or pictures.

## Measured

| | |
|---|---|
| Triangles visible | 82 134 (target 120 000, limit 150 000); all modules LOD0 91 512, LOD1 40 879 (target 45 000), LOD2 19 060 (**target 14 000**) |
| Vertices | 109 796 visible, 122 531 in all after cooking (limit 190 000) |
| Wounds, caps | 945 to 1 005, 678 to 787 triangles (limit 1 100) |
| Bones, draw calls | 102, 20 |
| Glowing area | 1.03 % (limit 2 %), without the faint light through the hood |
| Runtime files | 2.1 MB model, 0.5 MB clips, 12.8 MB in all (**limit 8 MB**; VOLT is at about the same size, a codec question for both) |
| Clips | 82, 23 of 23 attacks touch on their engine frame, planted feet do not slide |
| Tail as drawn | at most 25 degrees between two links |
| Engine | Neon Heights against VOLT: `viper.kba` is fetched, no "stand-ins" message, no GPU errors (`engine_shots.mjs` prints both) |

## Open points

- The tail follows its clips: kind "soft" in `src/physics/secondary.cpp` (no sag, at most 18 degrees per link off the drawn direction, tested in `physics_test.cc`). `dry/sag.py` and `viper_clips_engine.glb` belong to the former spring.
- Arena stills hold the clock, so the tail in them is not settled: do not judge its curve there.
- `depth.py`, every 2nd frame, worst left over: `throw_lift_shoulder` arms in head and neck (about 50 mm), `thrown*` claws and tail against the legs (58 mm), `hit_launch` shin in shin (57 mm), `jump_f` tail against thigh (58 mm), `hit_mid` forearm in thigh (49 mm), `upper` forearm in the other hand (45 mm). Light scale chips without a back are not counted.
- `ko_air`: the hood goes 98 mm into the floor for a moment at the landing.
- Phone LOD (`review/viper_lods.jpg`): hood and claws keep their shape, but the paint smears on forearms and chest.
- `taunt` is made and cooked, but the engine does not call it yet.
- Limb wear is the same left and right (shared UVs, as for VOLT).

## Second coat (`../repaint.py`)

The textures of the build are painted over once more without Blender: `python3 ../repaint.py viper`, then `cook viper WORK QUALITIES` for the engine and `menu viper` for the body in the menu. After a new build run it again, once.

`mesh.wgsl` knows him by `gaze.w` 5: the scales turn blue where they bend away.
