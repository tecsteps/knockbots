# TITAN

A 900 kg recovery vehicle that has stood outside for decades: olive paint in patches, deep rust, a turquoise stake box for a shoulder, a red repair plate, two exhaust stacks, one good lamp and one weak one. Wide, forward, fists at the knee, gentle until he gets going.

## Build

W = a work folder outside the repo.

    TITAN_WORK=W/work v2/tools/blender.sh v2/art/robots/titan/make.py OUT 2048      build, bake, export (11 min on the loaded Mac)
    python3 rust.py W/work OUT/textures OUT/titan.glb                               paint only: new rust and paint in 15 s, no Blender
    python3 trim.py OUT/titan.glb                                                   wounds under 1,100 triangles
    ./clips.sh OUT W/cl                                                             82 clips: own.py (stance, own clips), then gears.py (flaps, lids, spades, beacon)
    ./cook.sh OUT W/ck RUNTIME                                                      titan.kbm, titan.kba, 9 ktx2

Checks and pictures:

    python3 metrics.py OUT
    KB_BODY=titan KB_ANIM_WORK=W/cl/solve python3 poses.py W/cl/anim OUT/titan.glb OUT/titan_clips.glb poses.npz idle walk_f boot_R
    KB_POSES=poses.npz v2/tools/blender.sh review.py OUT/titan.glb PICTURES hero,head,c:boot_R:12:side
    KB_ANIM_WORK=W/cl/solve python3 sheet.py OUT/titan.glb poses.npz sheet.jpg side walk_f              contact sheet without Blender
    KB_ANIM=W/cl/anim KB_ANIM_WORK=W/cl/solve python3 hits.py                                           which parts cut each other
    KB_BODY=titan KB_ANIM_WORK=W/cl/solve python3 viewer.py OUT W/cl/anim show.glb idle walk_f boot_R   plain GLB for a web viewer
    python3 lodswap.py titan.kbm LOD.kbm 1                                                              draw LOD1 as the camera model
    node engine_shots.mjs PICTURES ENGINE_COPY fightcam_new shock bo_far mirror                         engine pictures

## Integrate

1. Copy `export/runtime/titan.kbm` and `titan_*.ktx2` to `engine/assets/fighters`, `titan.kba` to `engine/assets/fighters/clips`.
2. Manifest: `"titan": "fighters/titan.kbm"` under `fighters`.
3. Add his bit (8) to the mask of robots with their own clips in `shared.kba`. Without it the engine never asks for `titan.kba`. Do not cook `shared.kba` again for this (the export has moved on since): only the robot mask in its header changes, the uint32 at byte 32. In the game since 24 December; mask 316 = Halo, Titan, Viper, Echo, Brass.
4. `python3 engine_patch.py ENGINE_DIR --dry`, then without `--dry`, then rebuild. It adds his finish to `own.h` and three small places in `mesh.wgsl`, all behind `key.w > 1.5`, so no other robot changes:
   - chips show dark old steel with a rust rim instead of white metal
   - in a mirror match the turquoise crate becomes mustard and the red plate slate, the white coat is toned down
   - three quarters of the hue of coloured light are taken back from his matte body, never its strength. Otherwise the pink sign paints the olive maroon and Blackout paints the rust blue

   It is safe to run twice and stops if the engine's text has moved on. Tested in a private copy; a dry run matches the live engine. The values are also in `export/titan.json`, `looks.finish`.
5. `kLooks` already has his line (paint 0x4C5530, Rock). The lamps are warmer than the energy colour there: `{1, .62f, .16f}` in the sidecar.
6. Emitters (stacks, lids, spades, jaw, torn joints), lamps and moving parts are in `export/titan.json`: `emitters`, `looks.eyes`, `controls`. Nothing in the engine reads the emitters yet.

`taunt` is an extra clip, nothing in the engine plays it yet.

## Files

| File | Holds |
|---|---|
| `base.py`, `forms.py` | form language: folded plate with weld seams, bolts, cast parts, torn joints |
| `trunk.py`, `arms.py`, `legs.py`, `build.py` | the parts, skeleton, stumps |
| `paint.cc`, `rust.py` | paint, rust, dirt, damage order |
| `own.py`, `gears.py`, `pose.py` | stance, own clips, body volumes, moving parts |
| `engine_patch.py` | his finish and the three shader places |
| `make.py`, `charts.py`, `pack.cc`, `detail.py`, `glow.py`, `metrics.py`, `slim.py`, `viewer.py`, `lodswap.py`, `poses.py`, `sheet.py`, `ras.cc`, `engine_shots.mjs` | copied from the other robots and adapted |

## Decisions

- **Three big masses:** wedge hull and two crates on the shoulders. The head sits low between them, the stacks break the outline. No round shell anywhere, that is Volt's.
- **Every joint shows its drive:** ram at the elbow, chain wheel at the hip, wheel hub as knee, winch at the belt, rubber bellows at the waist, earth spades at the heels.
- **Old scale is calm and dark.** Orange only where water runs or stands: below bolts and seams, at lower rims, round a fresh break. Pits sit in groups there.
- **Rust has a cause.** It starts at welds, rims and bolts, runs down from there, sits where water stands, and is rubbed bright where metal slides. The paint lifts first, then primer shows, then rust.
- **Repairs do not match:** turquoise crate, red plate, a strap, moss in a corner of the collar.
- **Damage order is his own.** Every blow is a spot of its own that grows from its middle, near rims and corners first. Nothing smaller than a fingernail, dark steel with a rust rim, never white.
- **Dry in the rain.** Rust drinks water. The lilac white on his front in Neon Heights came from the light line of the air behind a robot, not from the gloss; the finish turns that line down.
- **900 kg on one leg:** he sinks before he lifts, the standing knee stays bent (about 50 degrees in `boot_R`, 94 in `roundhouse`), and the floor gets the weight back.
- **Rams beside the winch** carry the hull (`act_yoke_*`, four extra bones).
- **Idle:** the hands hang at the knee; the right one takes hold of the rattling left wrist. Intro: he ducks under a door that is not there. Wins: half a cheer; a hand held out to the loser. Select: bows and waves you back.
- **Aftershock:** both fists overhead, the heel spades drop, then the arms come down as posts and the knuckles meet the floor.

## Measured
| | TITAN | Limit |
|---|---|---|
| Visible triangles LOD0 | 105,324 | 120,000 |
| LOD0 / 1 / 2 with stumps and caps | 115,112 / 48,664 / 26,499 | |
| Vertices with stumps | 146,092 | 190,000 |
| Draw calls, bones | 13, 102 | 35, 128 |
| Emissive surface | 0.03 % | 2 % |
| Wounds, caps | 1,033 to 1,087, 822 to 843 triangles | 1,100 |
| Runtime pack with clips | 6.4 MB (`xuastc6`, quality 26) | 8 MB |

Clips: 82, of which 80 are whole poses (sheets `review/all_clips_*.jpg`, five frames each, camera follows him) and two are additive. All 23 attacks touch on the engine's startup frame. Contact error at most 4.3 mm (`sweep`). Planted feet slide at most 1.3 mm. Deepest point below the floor 5.3 mm (`low_L`). `throw_lift` keeps its grip within 9 mm. Every `ko` ends lying.
Engine: Neon Heights and Blackout, no GPU errors, LOD1 and LOD2 looked at in the fight camera.

## Values step

After a bake the parts have too similar brightness. `python3 values.py export` repaints the exported textures (lighter green on head and hull, dark greasy joints, bare steel on knuckles, knee discs and sole edges, rust at the edges); it needs only `export/titan.glb` and refuses a second run (`export/textures/values.txt`).
`python3 retex.py KBCOOK export WORK 22,18` then cooks only the textures. The mesh in `titan.kbm` stays byte for byte, only the texture names in it change, so the old `titan_*.ktx2` must be deleted in `engine/assets/fighters`. A file that would become larger is taken from the next quality in the list, or nothing is written. `atlas.py` finds parts, edges and creases for the repaint.

## Open

- **Reach:** at the farthest hit distance `boot_R` ended up to 119 mm and `sweep` 73 mm short. Measured on an earlier clip build, not measured again.
- **Parts cut each other** (`hits.py`, counts only, no depth): crate and hull with raised arms, forearm and crate, forearm and hull in `select`, `idle`, `win_a`, fist and head in the one-leg clips.
- **Rams at the waist:** barrel and rod reach 375 mm. In `tripped` the hull is 389 mm away for a moment, so they part by 14 mm. In `ko` they are pushed together to 34 mm and the rod goes into the hip gearbox.
- **`low_L`** goes 5.3 mm below the floor.
- **`boot_L`**, the kick for a lost right leg, is still a jump, as in the shared set.
- **Neon Heights:** he is darker than Volt. The far shoulder box is almost black there.
- **Mirror match:** tested with the page's white, not with the sand of the sidecar.

## Licence

Everything is made by these scripts. No foreign models, textures or fonts.
