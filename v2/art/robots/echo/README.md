# ECHO

E-05, the rabbit. Restless, cheeky, lonely. Satin magenta over white polymer and graphite, two big boots, a waist on springs, two radar ears that show her mood. Ice blue only in the visor and the soles.

    v2/tools/blender.sh v2/art/robots/echo/make.py [OUT 2048]                 build, bake, export to ./export (about 7 minutes)
    python3 v2/art/robots/echo/wear.py [RAW]                                 after every make.py: paints the wear and the resting eyes, half a minute
    KB_POSES=poses.npz v2/tools/blender.sh v2/art/robots/echo/review.py GLB OUT hero,head,silhouette,clip:boot_R:12:-50 [samples] [scale]
    v2/tools/blender.sh v2/art/robots/echo/preview.py OUT game guard front34,head      quick look without a bake
    python3 v2/art/robots/echo/metrics.py ; python3 v2/art/robots/echo/attached.py export/echo.glb

Clips, on her own skeleton (W = work folder with an empty `base` in it, A = a copy of `art/anim`, next to it a link `kit` to `art/kit`):

    export KB_ANIM_WORK=W KB_BODY=echo
    cd A; python3 tools/dump_glb.py EXPORT/echo.glb echo
    python3 ECHO/own.py A W/base/echo_clips.glb                                  shared clips with her stance, and her own clips
    python3 ECHO/earclips.py A EXPORT/echo.glb EXPORT/echo.json W/base/echo_clips.glb EXPORT/echo_clips.glb
    python3 ECHO/poses.py A EXPORT/echo.glb EXPORT/echo_clips.glb poses.npz      frames, read back from the finished file
    python3 ECHO/through.py EXPORT/echo.glb poses.npz 1                          which limb enters which part, in which frame
    python3 ECHO/sheet.py EXPORT/echo.glb poses.npz OUT.jpg side ko:10,34,59 follow=1      contact sheet without Blender
    python3 ECHO/viewer.py EXPORT A EXPORT/echo_clips.glb show.glb idle walk_f boot_R      plain GLB for a web viewer

Single clips (idle, hurt_add, the four hits) are cooked alone and put into the pack, all others stay byte for byte: `ride.py`, commands in its head.

## Cook

Only pictures changed (make.py without new shapes, wear.py): `python3 tools/sharp.py echo` is enough.


Paths from `v2/engine`; `slim.py` needs `textures/echo_{a,b}_wm.png` beside the GLB.

    python3 ../art/robots/echo/slim.py ../art/robots/echo/export/echo.glb SCRATCH/slim.glb
    build/kbcook model SCRATCH/slim.glb SCRATCH/echo.kbm --mode xuastc6 --quality 28 --tex 2048 --force      never xuastc8
    ./lodcut SCRATCH/echo.kbm SCRATCH/echo_cut.kbm .013 .0033 .030 .012 .2      LOD1 and LOD2 again; this file goes into the runtime as echo.kbm
    build/clipcook SCRATCH/echo.kba ../art/robots/echo/export/echo_clips.glb ../art/robots/echo/export/echo_clips.json --robots 32

`lodcut` is built from `lodcut.cpp` (the command stands in its head). kbcook cannot make small closed parts coarser, they pile up; without this step LOD2 has 22,796 triangles. The step does not touch LOD0.

The result is already in `export/runtime`.

## Put her into the game

1. Copy `export/runtime/echo.kbm` and `echo_*.ktx2` to `assets/fighters/`, `echo.kba` to `assets/fighters/clips/`.
2. `assets/manifest.json`, under `fighters`: `"echo": "fighters/echo.kbm"`.
3. Add her bit (32) to the mask in `shared.kba`, otherwise the engine never asks for `echo.kba`. Do not cook `shared.kba` again for this (the export has moved on since): only the robot mask in its header changes, the uint32 at byte 32. In the game since 24 December; mask 316 = Halo, Titan, Viper, Echo, Brass.
4. `src/physics/secondary.cpp`, `kSaid`: add `{"echo", "ear", Kind::Soft}`. The clips say what the ears mean, the engine lets the tips follow late. Without this line they are springs (`Spring`): they still work, but swing over the drawn mood.
5. `src/app/own.h`, `finish`: `echo{{1, .14f, .9f, 0}, {.36f, .011f, .105f, 1}, {.92f, .92f, .92f}, 1.3f, .08f}` (until December 26 the second number was .70: it dulled everything to at least .42 roughness and took the metal away) and return it for `"echo"`. The key makes the second paint change the magenta.
6. Second paint for the mirror match: signal lime, linear `.33, .54, .010` (`#9BC31A`).
7. `fx.cpp` has her values in `kLooks` already.

All seven steps were tried in a private copy of the engine; nothing in `v2/engine` was changed. Eye positions for the lamps, emitters (soles, sound) and all values above also stand in `export/echo.json` under `eyes`, `emitters`, `look`, `finish`, `secondary`.

| File | Holds |
|---|---|
| `shape.py` | her form language: shells, springs, shaders, palette |
| `boots.py`, `legs.py`, `trunk.py`, `arms.py` | the parts; head and ears are in `trunk.py` |
| `build.py` | skeleton, torn joints, marks |
| `own.py` | stance and own clips: idle, walk, intro, both wins and their loops, select, Rebound; changed boots, sweep and vault; patched in memory over a copy of `art/anim` |
| `ride.py` | the list of clips that are cooked on their own |
| `wear.py`, `uvmap.cc` | wear painted over the clean bake: every texel knows where on her it lies |
| `earclips.py` | ears, eyelids, heel springs, latches, the kicks and the raised ear after a defeat; also swings arms and airborne legs clear of her thick thighs |
| `lodcut.cpp` | LOD1 and LOD2 part by part; keeps waist springs and eyes |
| `silhouettes.py` | all robots as black shapes at fight size |
| `through.py` | the check for limbs inside other parts |
| `forms.py`, `glow.py`, `charts.py`, `pack.cc`, `make.py`, `detail.py`, `metrics.py`, `review.py`, `sheet.py`, `ras.cc`, `viewer.py`, `slim.py`, `lodswap.py`, `engine_shots.mjs` | copied from VOLT, BRASS and HALO and adapted |

## Decisions

- **Everything heavy sits below the knee.** Boots at one and a quarter shoe size, thin springy waist, small fists. From far away: two ears, two boots.
- **What drives what.** Coil and ram at the ankle, three leaf springs at the heel that open when the boot leaves the floor, a pressure ring and strike pad in the sole, four spring legs in the waist, a two-joint fork for each ear.
- **Eyes are a dot matrix behind a dark visor,** with a pupil that lies deeper and follows the opponent (`echoEye` in mesh.wgsl, only for her; the menus use the painted one); two shutters close over them for blinks, hits and defeat.
- **Yellow tag on the right ear only.** Nobody knows why she keeps it.
- **She never boxes.** Fists by the hips, weight on one leg. Idle (288 frames, 9.6 s): three hops, then she forgets the left boot in the air, looks around, notices, puts it down; two hops, nobody joins in, the ears sink step by step, the toe taps, a hand goes to the ear and she listens; startles, begins again.
- **Hurt, she does not breathe like a man:** the springs give little, the hops shrink, the third hardly comes off, one hand holds the ribs, the other hangs (`hurt_add`, on the clock of the idle).
- **Struck, she rides the blow.** Both boots leave the floor, she lands, sinks, comes up too far and hops into place; a boot in the chest is three hops, each shorter. Kicked at the shin she hops on the other leg.
- **She skips instead of walking,** with a moment in the air on every step.
- **Entrance:** somersault, lands too far, windmills, hops back. **Win A:** jumps and claps, goes quiet, looks at the loser with both ears up. **Win B:** turns with a hop and waves her heel. **Beaten:** one boot kicks three more times, weaker each time, then one ear stands up and stays up, in every defeat.
- **Rebound is a kick.** Knee at the chest at 9, leg stretched and sole in the target at 12, up and over at 15, the other leg folded. After the landing she is surprised that it worked: both ears up, eyes wide, a look at her own boot.
- **Boots:** the hips stay 12 to 13 cm further back than in the shared clip, so the leg arrives stretched; the pelvis is tilted under it and the trunk falls back. The judge asked for the pelvis further forward; with a fixed contact point that would bend the knee more.
- **Lids go down with effort** in every attack and open wide when it is over.
- **Plates look built:** engraved border lines, screwed hatches, a ribbed panel on the thigh, bare steel collars and a steel strike blade on the shin. The upper arm is a cast beam between two half shells with straps, cable and ram. The waist has vertebrae with lugs and thick coils in steel seats.
- **Wear has a cause:** chips in clusters where she kicks, scrapes along the way of a kick, black rubber and the paint of others on shins and toes, grease under every edge, dust from the floor up, a test target and her tally on the thigh. Before: scuffs at toes, soles and knees where she kicks, straight scrapes on thighs and shins, chips at rims. Damage opens torn flakes on the large plates, so heavy damage reads from the fight camera.
- White is `.48`, roughness .54: brighter burns out in Blackout.

## Moving parts

| Bone | Does | Kind |
|---|---|---|
| `x_ear_01_S` | turns the ear about its own axis | soft |
| `x_ear_02_S`, `x_ear_03_S` | fork and middle hinge, fold back | soft |
| `x_shutter_S` | eyelid, 0 open, 40 degrees closed | keyed |
| `x_heel_S` | heel spring, pressed on the floor, opens 20 degrees | keyed |
| `x_damper_S` | latch behind the greave, opens in the air | keyed |

## Measured

| | ECHO | Limit |
|---|---|---|
| Visible triangles LOD0 | 126,800 (target 120,000) | 150,000 |
| LOD0 / 1 / 2 with stumps | 136,397 / 44,976 / 14,418 | 45,000 / 14,000 as target |
| Vertices with stumps | 152,057 | 190,000 |
| Draw calls, bones | 18, 98 | 35, 128 |
| Emissive surface | 0.41 % | 2 % |
| Wounds, caps | 964 to 1,073, 737 to 868 triangles | 1,100 |
| Runtime pack with clips | 7.3 MB | 8 MB |
| Height without ears | 1.88 m | 1.92 in the bible |

81 clips. Body at most 2.5 mm below the floor, planted feet slide at most 1.6 mm, all 23 attacks hit on their frame, contact error at most 3.2 mm. The ears stay above the floor and out of the body in every clip. Knee of the kicking leg at contact: Rebound 162, `boot_R` 164, `boot_L` 155 degrees.

## Open

- **Fast tumble:** in `thrown` the left boot goes 58 mm into the right thigh around frame 17, in the air. `one_leg_*` and `no_legs` show more in the check, but there the leg is gone.
- **Slip in falls:** `thrown`, `thrown_shoulder` and the `ko` clips are simulated, a sole can graze the floor while the body flies by.
- The last frame of a defeat is still: the boot rests, only the ear stands. The kicks are over by then.
- `throw_lift_echo` (art/anim/throws.py): in the deepest crouch a shin touches the load for a frame or two.
- LOD2 is 418 triangles over its target. Up close it loses lettering, the cup on the shoulder and the ankle coil (`review/engine_lods.jpg`).
- The contact sheets colour whole triangles, so the thigh panel looks torn there. The renders and engine pictures are right.
- `limp_add` is still the shared one, made for her stance; measured, not looked at.
- The ten moves of VICTORY.md are a later stage.

## Licence

Everything is made by these scripts. No foreign models, textures or fonts.
