# Knockbots v2 asset and runtime contract

Exact rules between art, engine and tools. Interchange is glTF 2.0; a converter makes runtime data from it. Visual rules are in [ART_BIBLE.md](ART_BIBLE.md). The kit in `../art/kit` implements everything marked **(kit)**.

Words: **must** = the converter or the engine depends on it. **should** = the default, deviate only with a reason written in the asset's README.

## 1. Space and units

| | Engine and glTF | Blender |
|---|---|---|
| Unit | metre, second; combat runs at 60 ticks/s | same, 60 fps |
| Handedness | right-handed | right-handed |
| Up | +Y | +Z |
| Along the stage | +X (P1 starts at x = -1.52, P2 at +1.52) | +X |
| Towards the camera | +Z | -Y |
| Robot front (rest pose) | +X | +X |
| Robot left (rest pose) | -Z | +Y |

- Conversion (x, y, z) Blender = (x, z, -y) glTF, done by the exporter's `+Y up` option. No other rotation or scale. All object transforms **must** be identity at export; armature scale 1.
- Floor is y = 0. A robot's `root` is on the floor under its hips at x = 0, z = 0.
- Combat positions are clamped to |x| <= 4.6. Fighters keep 1.14 m between centres. Fight plane is z = 0.

### Camera (v1 framing, kept)

Implemented by `render.gameplay_camera(x1, x2, height, ratio)` **(kit)** and tested against v1's projection (`tests/test_kit.py` allows 0.02 in normalised screen units).

This stays the framing for judging assets in the studio. In the game the fight camera goes nearer and moves by its own rules: `engine/DESIGN.md`, section 4k.

```
d      = |x1 - x2|                 r = width / height          h = highest airborne height
scale  = min(3.95, 14 r / (d + 2.26), 3.92 - 1.04 h)
look_y = 1.23 + 0.44 h - (r < 1 ? 1.95 / scale : 0)
tilt   = max((0.49 - look_y) / 7, 0.15)
eye    = ((x1 + x2) / 2,  look_y + 7 tilt,  7)       pitch down = atan(tilt) = 8.53 deg
tan(fovy / 2) = 1 / scale                             28.6 deg at the start, 49.4 deg wall to wall
```

At the start on 1920x1080, one metre at the fight plane is 302 px; a fighter is about 600 px tall. Intro and victory shots come up to 2.5 times closer and orbit up to 50 degrees to each side, so arenas **must** be complete for 200 degrees around the fight.

### Fighter facing and mirroring

The state's `face` is +1 or -1. For `face = -1` the engine draws the robot **mirrored** (scale -1 on X at the root, front-face winding flipped), as v1 does. So the leading left side is always the far side and the chest is open to the camera on both sides. Consequences:

- Module names stay valid without swapping. Engine `left` is the mesh's `_L`.
- Lettering would read backwards. Every text or logo **must** therefore exist in two meshes, `..._decal_<module>` and `..._decal_flip_<module>`. The engine shows exactly one of them: `decal` for face +1, `decal_flip` for face -1 **(kit: `Robot.decal`).** Never paint letters into the atlas.
- Asymmetric designs (BRASS arm, ONYX horn) keep their left or right relative to the fighter, which is right for gameplay.

## 2. Skeleton

One hierarchy, one rest pose, own proportions per robot **(kit: `Skeleton`).** Names are exact, lower case, side suffix `_L` / `_R`.

```
root
  hips
    spine_01 > spine_02 > spine_03
      neck > head > jaw
      clavicle_S
        pauldron_S
        upperarm_S
          upperarm_twist_S
          forearm_S
            forearm_twist_S
            hand_S
              thumb_01_S  > thumb_02_S  > thumb_03_S
              index_01_S  > index_02_S  > index_03_S
              middle_01_S > middle_02_S > middle_03_S
              ring_01_S   > ring_02_S   > ring_03_S
              pinky_01_S  > pinky_02_S  > pinky_03_S
    thigh_S
      thigh_twist_S
      kneecap_S
      shin_S
        shin_twist_S
        foot_S > toe_S
```

Actuator pairs, one bone at each end of a cylinder. `_a` holds the barrel, `_b` the rod:

| Pair | Parent of `_a` | Parent of `_b` |
|---|---|---|
| `act_shoulder_S_a/_b` | spine_03 | upperarm_S |
| `act_elbow_S_a/_b` | upperarm_S | forearm_S |
| `act_waist_S_a/_b` | hips | spine_03 |
| `act_knee_S_a/_b` | thigh_S | shin_S |
| `act_ankle_S_a/_b` | shin_S | foot_S |

86 shared bones. A robot **must** contain all of them, even without geometry. Limit with secondary bones: **128**.

**Axes.** Local +Y runs along the bone to its tail, local +Z points to the robot's front. For feet and toes +Z points up, for thumbs towards the palm. Flexion:

| Joint | Positive rotation about | Meaning |
|---|---|---|
| forearm_L, forearm_R | local X | elbow bends |
| shin_L, shin_R | **negative** local X | knee bends |
| index to pinky, `_L` | negative local Z | curls to the palm |
| index to pinky, `_R` | positive local Z | curls to the palm |

**Rest pose.** Standing straight, arms 32 degrees out from vertical, elbows and knees straight, palms to the body, fingers straight, feet forward.

**Driven bones.** They have no keys; the converter drops any it finds. The runtime computes them after blending and IK, in this order, and `<name>.json` lists the pairs:

1. `*_twist_S` = 50 % of the child's rotation about Y (twist part of the swing-twist split).
2. `kneecap_S` = 50 % of the local rotation of `shin_S`.
3. `act_*_a`: rotate so that +Y points at the head of `_b`; then the reverse. Length changes appear as rod travel because barrel and rod are separate rigid parts.

`hips` and `root` are the only bones with translation keys. Hips translation is scaled by the robot's hip height when a clip is shared.

**Secondary bones** start with `x_`, parent is any shared bone, chain numbers have two digits. Mirrored ones end with `_L` / `_R`. They are simulated at runtime (spring chains with limits) unless the kind is `keyed`; the kind goes into the sidecar. **The sidecar decides**: what it says differently from the name table of `engine/src/physics/secondary.cpp` stands in `kSaid` there, `src/physics/test/kinds.py` compares them. `soft` = keyed with a small spring on top: the clip leads, each link follows a little late and at most 18 degrees off, no sag (key the drawn shape, not against gravity). `chain` = a real chain or cord: held by its hook alone, links of fixed length, gravity 9.81 in the seconds of the spectator, contact with body and floor, no way back to the drawn shape (`engine/src/physics/chain.h`, in the menus `ui/app/loose.js`). Engine and menus run Onyx's `x_mane`, the `x_rope` of Ronin and Frost and Titan's `x_chain` this way; their sidecars call them `spring`. Parts that are drawn standing up (antennas, crests, exhausts) stay springs.

| Robot | Bones | Kind |
|---|---|---|
| volt | `x_antenna_S`, `x_recoil_S` (forearm), `x_shutter_01..02` (lens lids) | spring, keyed, keyed |
| ronin | `x_scarf_01..08`, `x_tasset_F`, `x_tasset_B`, `x_tasset_S`, `x_sode_01..03_S`, `x_rope_01..04` | soft, hinge, hinge, hinge, hinge, chain |
| halo | `x_ring`, `x_wing_S`, `x_feather_01..06_S`, `x_flap_S` (calf) | keyed, keyed, keyed, keyed |
| titan | `x_hatch_S`, `x_brace_S`, `x_exhaust_S`, `x_chain_1..4` (tow chain on the crate) | keyed, keyed, spring, chain |
| viper | `x_hood_01..03_S`, `x_tail_01..08`, `x_fang_S` | keyed, soft, keyed |
| echo | `x_ear_01..03_S`, `x_damper_S` (ankle), `x_heel_S` | spring, keyed, keyed |
| frost | `x_crest_01..03`, `x_valve_S`, `x_rope_01` (tags) | keyed, keyed, chain |
| anubis | `x_ear_S`, `x_cape_01..05_S`, `x_loin_01..05`, `x_collar_S` | spring, cloth, cloth, hinge |
| brass | `x_gauge_S`, `x_flywheel`, `x_crosshead_R`, `x_valve_01..02`, `x_lid_S`, `x_stack_S` | keyed, keyed, keyed, keyed, spring, keyed |
| onyx | `x_mane_01..04`, `x_shoulder_01..03_R`, `x_vent_S` | chain, hinge, keyed |

Side always comes last (`x_feather_03_L`).

## 3. Skinning

- Metal, plastic and glass are **rigid**: every vertex has one influence with weight 1.
- Hoses, bellows and cloth **may** blend two bones **(kit: `parts.flex`, `parts.bellows`).** Never more than two. A hose across a detachable joint belongs to the detachable module.
- Vertex data: POSITION, NORMAL, TANGENT (w sign), TEXCOORD_0, JOINTS_0, WEIGHTS_0. No vertex colours, no morph targets, no TEXCOORD_1 on robots.

## 4. Modules and damage

Mesh node names are `<robot>_<module>[_glow|_glass]`; the node's extras contain `kb_module`.

| Module | Bones | Hidden when (engine state, player i, see 4.2) |
|---|---|---|
| `core` | hips, spines, neck, clavicles | never |
| `head` | head, jaw | `parts.head >= 32` |
| `arm_L` | upperarm_L and below | `wear.left >= 28` |
| `arm_R` | upperarm_R and below | `wear.right >= 28` |
| `pauldron_L/R` | pauldron_S | `wear.left/right >= 13` (shoulder armour off), and with its arm |
| `leg_L` = lead leg | thigh_L and below | `parts.lead >= 32` |
| `leg_R` = rear leg | thigh_R and below | `parts.rear >= 32` |
| `shin_L`, `shin_R` | shin armour on shin_S | both when `wear.legs >= 26`, and each with its leg |
| `wound_head`, `wound_arm_S`, `wound_leg_S` | spine_03, clavicle_S, hips | shown only while that part is gone |
| `cap_head`, `cap_arm_S`, `cap_leg_S` | head, upperarm_S, thigh_S | shown only on the flying part |

v1 draws the engine's lead leg on the near side. v2 maps lead to `leg_L`, so left hand and left foot lead together as in a real orthodox stance. This is display only, but engine code must follow it: `parts.lead >= 32` hides `leg_L`, `parts.rear >= 32` hides `leg_R`. The clip table in 8.1 (`boot_R` is the normal kick, `boot_L` the substitute) depends on it.

Rules:

- **Hiding** skips the module's meshes. Bones keep animating. Secondary bones follow their parent's module.
- **Detaching:** on the loss event the engine copies the current pose of the module's bones, freezes finger pose, and moves the part as one rigid body with its `cap_` mesh. It stays until the round ends.
- **Wounds are closed:** no view may show the inside of a shell or a hole in the body. A wound cap lies at least 5 mm inside the socket so nothing flickers when the part is present (it is hidden then anyway).
- `leg_S` **must** look complete without `shin_S`: strut, cylinder, hoses, fasteners.
- Budget per wound or cap: 1100 triangles.

### 4.2 Reading the state

`state()` points at 75 little-endian 4-byte values. Floats unless noted.

| Index | Field |
|---|---|
| 0..7 | ticks, freeze, result, event, ex, ey, kind, attacker |
| 8..26 | bot 0: x, y, face, hp, act, frame, duration, vx, vy, combo, flash, type, **int** last, buffer, ttl, used, airUsed, chain, float cooldown |
| 27..45 | bot 1, same layout |
| 46 | feedback: 1 perfect guard, 2 punish, 3 anti-air, 4 guard broken, 5 counter, 6 clash |
| 47..48 | int guardLock[2] |
| 49..52 | throwOrigin, victimOrigin, landing, throwDirection |
| 53..54 | jabSide[2]: -1 left, +1 right |
| 55..60 | wear[2]: left, right, legs |
| 61..62 | strain[2] |
| 63..64 | int throwGrace[2] |
| 65..66 | chill[2] |
| 67..68 | int wakeProtection[2] |
| 69..74 | parts[2]: head, lead, rear |

Full health is 150. The client only reads. Two exceptions, both in `v2/ai/step.js`: `fairStep()` (the computer's softened blows) and `hold()` (section 20).

## 5. Meshes, materials, textures

**Budgets per robot** (visible modules, LOD0):

| | Target | Limit |
|---|---|---|
| Triangles LOD0 | 120 000 | 150 000 |
| LOD1 / LOD2 (made by the converter, same UVs) | 45 000 / 14 000 | |
| Vertices after splits | 150 000 | 190 000 |
| Material primitives per module | 2 | 3 |
| Draw calls, lit pass | 25 | 35 |
| Bones | 110 | 128 |
| Atlas sets | 2 at 2048² | 2 |
| Compressed download incl. clips | 7 MB | 8 MB |

Reasoning: two fighters are 240 000 triangles at LOD0, drawn once in the lit pass and at LOD1 in shadow passes, so about 450 000 per frame. That is light for a base M1. The frame is bound by pixels, and fighters cover 15 to 25 % of the screen. Texel need: 302 px/m in a fight, 750 px/m close-up; the mannequin measures about 820 (set a) and 700 (set b) texels/m at 45 % atlas use, so better packing is worth more than bigger maps. Memory: 8 maps x 5.6 MB (BC7/ASTC 4x4 with mips) = 45 MB per robot, 90 MB for two.

**Download, measured on the mannequin** (138 600 visible triangles, 193 000 vertices in the file): its 8 maps take 4.4 MB as WebP quality 82; geometry takes 14 MB raw and 5.2 MB with gzip only. The 8 MB limit therefore needs two things from the converter: quantised, reordered vertex data (estimate 2 to 2.5 MB, not measured) and an image codec such as WebP, compressed to BC7/ASTC on the client or a comparably small transcodable format. Block-compressed files are too big: the first KTX2 set the engine cooked from this robot takes 28 MB for the 8 maps, which breaks both this limit and the 40 MB total. The normal map's loss from WebP chroma subsampling has not been judged yet.

**Materials.** Names `<robot>_<x>`:

| Name | `kb_kind` extra | Content |
|---|---|---|
| `<robot>_a` | opaque | core, head, pauldrons, their wounds |
| `<robot>_b` | opaque | arms, legs, shin armour, their wounds and caps |
| `<robot>_light`, `_light2` | glow | emitters. Colour and strength from the material; the engine scales strength (power, damage, signature) |
| `<robot>_hot` | glow | fracture faces, cools down after a loss |
| `<robot>_glass` | glass | thin cover glass, drawn after opaque: reflection and Fresnel only, no refraction |
| `<robot>_decal`, `_decal2` | solid | lettering, plain colour |

Opaque surfaces are double-sided. The shader **must** flip the normal on back faces and use base colour .045 .043 .040, roughness .75, metalness 0 there: plate backs show primer, not paint.

**Texture files**, PNG source, linear unless noted, 8 bit:

| File | R | G | B |
|---|---|---|---|
| `<robot>_<set>_bc.png` (sRGB) | base colour | | |
| `<robot>_<set>_nm.png` | tangent normal X | Y, up is positive (OpenGL) | Z |
| `<robot>_<set>_orm.png` | ambient occlusion | roughness | metalness |
| `<robot>_<set>_wm.png` | wear order, 1 = chips first | cavity, **1 = deep in a gap**, 0 = open surface | paint coverage, 1 = painted |

- `orm.g/b` match glTF metallicRoughness, `orm.r` glTF occlusion. `wm` is not referenced by the GLB; the converter finds it by name.
- **Wear mask use** (proposed, not yet tested in an engine; tune the two thresholds there). `wm.r` orders texels by how early they lose paint: 1 first, 0 last. The bake already shows the wear at fight start. For damage D in 0..1 per module the engine computes
  `chip = smoothstep(t, t + .035, wm.r) * wm.b` with `t = mix(.62, .28, D)`, blends to steel (.55 .53 .50, roughness .38, metalness 1), and darkens by `D * .35 * wm.g`.
- AO comes from the whole robot in the rest pose with 0.35 m reach. It multiplies indirect light only.
- Tangents are MikkTSpace. Game meshes are triangulated before the bake **(kit)**.
- Micro detail (scratches, cast grain) may be added at runtime from two shared tiling 512² maps, only closer than 4 m.

**Arena budgets** (LOD0, everything visible from the fight camera):

| | Target | Limit |
|---|---|---|
| Triangles in view | 350 000 | 500 000 |
| Draw calls after instancing | 120 | 180 |
| Material sets 1024² to 2048² | 10 | 14 |
| Lightmaps | 2 at 2048² | 3 |
| Dynamic lights beside the fighter lights | 3 | 4, one with shadow |
| GPU textures | 140 MB | 180 MB |
| Compressed download | 13 MB | 16 MB |

**Download for the first fight** (limit 40 MB): engine and shaders 2.5, UI, fonts, audio 4, two robots 14 to 16, arena 13 to 16 = 33.5 to 38.5 MB.

**Tiers.** *High*: above, 2 shadowed lights, native up to 1440p. *Medium* (base M1, 1080p60): 1 shadowed key at 2048² plus contact shadow. *Low* (phones): LOD1, 1024² textures, one shadow, 720p to 900p internal.

## 6. Arena contract

- Origin at the stage centre, floor at y = 0 and flat for |x| <= 6.5, z from -2.2 to +2.2. Nothing higher than 5 cm there. No object between camera and fighters: keep x in [-9, 9], y in [0.1, 4], z in [1.5, 8] free.
- Required width at distance d behind the fight plane: |x| <= max(4.1 + 0.6 (7 + d), 0.83 (7 + d)), which covers 21:9.
- Node names: `<arena>_floor`, `<arena>_near_*` (d under 4 m), `<arena>_mid_*` (4 to 25 m), `<arena>_far_*`, `<arena>_sky`, `<arena>_fx_*` (empties that mark emitters, extras `kb_fx`), `<arena>_light_*` (empties for dynamic lights, extras `kb_light`: type, colour linear, intensity in cd or lm/m², range, script), `<arena>_anim_*` (moving parts, rigid).
- UV0 = tiling or atlas texture, UV1 = lightmap, unique, inside 0..1, 4 texels padding at 2048².
- Bakes in linear Rec.709 at **exposure 0**, sources in `bake/` as OpenEXR half float:

| File | Content |
|---|---|
| `<arena>_lm_<n>.exr` | irradiance / pi (diffuse light without albedo), denoised, static lights and sky, no dynamic lights |
| `<arena>_lmdir_<n>.png` | optional dominant direction, RGB = dir x .5 + .5 |
| `<arena>_probes.json` + `.bin` | irradiance volume: SH L1 (4 coefficients x RGB, float16), radiance convolved with cosine and divided by pi. Grid x -7..7 step 1, y 0.1..4.1 step 1, z -3..3 step 1.5 |
| `<arena>_refl_<n>.exr` | cube 6 x 256² (face order +X -X +Y -Y +Z -Z, engine axes), captured without fighters. One at (0, 1.2, 0), up to two more at (+-3.5, 1.2, 0). Box extents in the sidecar |
| `<arena>_sky.exr` | equirect 4096 x 2048 or a card set, if the backdrop is not geometry |

- `<arena>.json`: exposure in EV, fog (density, colour, height falloff), key and rim lights for fighters (direction to light, colour, lux), probe grid, reflection boxes, colour script keys, floor material (wetness, footstep, debris type).
- Floor in the fight zone **must** have its own material with roughness detail, because it carries contact shadows and reflections.

## 7. Files

```
v2/art/kit/                      Blender library, see README
v2/art/robots/<name>/build.py    skeleton(), PALETTE, build(S); no scene state
v2/art/robots/<name>/anim.py     clips
v2/art/robots/<name>/README.md   decisions, deviations, open points
v2/art/arenas/<name>/build.py    geometry, lights, bake
v2/assets/robots/<name>/<name>.glb          mesh, skin, materials
v2/assets/robots/<name>/<name>.json         sidecar: bones, driven pairs, modules, atlas sets, counts
v2/assets/robots/<name>/<name>_clips.glb    skeleton and clips
v2/assets/robots/<name>/textures/*.png
v2/assets/robots/<name>/review/*.png|jpg
v2/assets/arenas/<name>/<name>.glb, .json, textures/, bake/, review/
```

`<name>` for robots: volt, ronin, halo, titan, viper, echo, frost, anubis, brass, onyx (engine ids 0 to 9). Arenas: neon_heights, sunset_shrine, ironworks, earthrise, lost_circuit (ids 0 to 4). Everything in `v2/assets` is generated: rebuild with one command, never edit by hand.

## 8. Animation

- 60 fps; **clip frame k is engine frame k** of that action (0 = first tick). The engine samples at `frame + interpolation`. During `freeze` the frame stands still.
- The first active frame shows full contact extension. The engine shortens the reach of every attack except throws and signatures by 0.16 m between frames startup + 2 and startup + 5, so the limb holds for two frames, then draws back by about that much while still active, and fully afterwards.
- Movement along x and y belongs to the engine: clips **must not** move `root`. Hips may shift up to 0.35 m in x and lower as needed.
- Clips start and end in `idle` frame 0 unless noted; the engine cross-fades 3 to 5 frames.
- Clip name = glTF animation name. Extras `kb_startup`, `kb_active`, `kb_duration` **(kit: `export.Clip`)**.
- Fist or foot must reach **x = min(distance, limit) - 0.23 m** from the root at contact; the engine corrects the last centimetres with IK. Author for the distance in the table.

### 8.1 Attacks, copied from `fight.cpp` moves[]

Frame numbers exclude hit stop. Contact is possible in frames startup .. startup + active - 1. `tests/test_moves.py` keeps `kit/moves.py` equal to the engine source.

| id | Action | Clips | Startup | Active | Duration | Damage | Stun | Reach m | Height | Contact y | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | Jab | `jab_L`, `jab_R` | 5 | 4 | 21 | 6 | 11 | 1.53 | High | 1.42 | side from jabSide, alternates; may cancel from frame 8 |
| 6 | Boot | `boot_R`, `boot_L` | 12 | 6 | 36 | 14 | 19 | 1.89 | High | 1.42 | front kick; `_L` when leg_R is lost |
| 7 | Throw | `throw`, `throw_lift` | 7 | 5 | 37 | 20 | 32 | 1.36 | Mid | 1.42 | on a hit the duration becomes hit frame + 41: play `throw_lift` |
| 8 | Low | `low_L`, `low_R` | 5 | 4 | 22 | 5 | 11 | 1.42 | Mid | 0.80 | crouching jab |
| 9 | Sweep | `sweep` | 13 | 5 | 37 | 12 | 36 | 1.75 | Low, trip | 0.26 | body stays under 1.0 m in frames 8 to 17 |
| 10 | Dive | `dive_R`, `dive_L` | 13 | 9 | 30 | 11 | 16 | 1.61 | Mid | 1.28 + own y - target y | air kick; can enter at frame 8 |
| 15 | Upper | `upper` | 9 | 6 | 34 | 13 | 21 | 1.32 | Mid | 1.72 | launches, right arm |
| 26 | AirJab | `airjab_L`, `airjab_R` | 11 | 9 | 27 | 8 | 15 | 1.41 | Mid | 1.28 + own y - target y | can enter at frame 7 |
| 27 | Roundhouse | `roundhouse` | 17 | 5 | 46 | 18 | 23 | 1.98 | High | 1.72 | engine steps forward in frames 10 to 17 |
| 28 | Headbutt | `headbutt` | 12 | 4 | 36 | 12 | 16 | 1.34 | High | 1.72 | engine: back in 0 to 4, forward 7 to 11 |
| 29 | Backfist | `backfist_R`, `backfist_L` | 14 | 4 | 39 | 15 | 17 | 1.76 | High | 1.42 | full spin; `_L` when arm_R is lost |

Contact y is clamped to 0.22 .. 1.42 above the target's feet unless it is a head hit (1.73), which needs a grounded, not ducking target that still has its head. Read `ex`, `ey` for effects; do not compute them.

What the engine still allows after a loss decides which variants are needed:

| Lost | Locked | Consequence for clips |
|---|---|---|
| one arm | throw | `jab`, `low`, `airjab` use the other side only; `upper_L` and `backfist_L` for a lost right arm |
| both arms | throw, all punches except headbutt, signature (not viper, echo) | headbutt must read without arms |
| shin armour (`wear.legs >= 26`) | roundhouse, signature of viper and echo | none |
| one leg | sweep, roundhouse | `boot`, `dive` with the remaining leg; boot reach is 0.18 m shorter |
| both legs | jump and all kicks | high attacks pass over the fighter: keep the body under 1.0 m |
| head | headbutt, signature | none |

### 8.2 Signatures (action 16)

| Fighter | Clip | Startup | Active | Duration | Damage | Stun | Reach m | Push | Height | Engine movement |
|---|---|---|---|---|---|---|---|---|---|---|
| volt | `sig_circuit_breaker` | 10 | 6 | 36 | 16 | 24 | 1.51 | .70 | Mid | rush in frames 4 to 10 |
| ronin | `sig_crimson_arc` | 14 | 20 | 46 | 15 | 19 | 5.65 | .46 | Mid | none, wave front |
| halo | `sig_ascension` | 9 | 12 | 43 | 17 | 27 | 1.35 | .40 | Mid | takes off at frame 6, launches |
| titan | `sig_aftershock` | 22 | 18 | 55 | 16 | 24 | 4.65 | .56 | Low | none, wave front |
| viper | `sig_sidewinder` | 8 | 10 | 37 | 14 | 23 | 1.39 | .38 | Low | slides in frames 0 to 12, under highs in 3 to 12 |
| echo | `sig_rebound` | 12 | 9 | 38 | 17 | 21 | 1.72 | .45 | Mid | takes off at frame 3 |
| frost | `sig_cold_snap` | 13 | 19 | 45 | 12 | 29 | 5.10 | .08 | Mid | none, wave front, slows 118 ticks |
| anubis | `sig_gravity_well` | 14 | 5 | 39 | 14 | 29 | 2.77 | -.32 | Mid | none, pulls the victim |
| brass | `sig_boiler_punch` | 18 | 5 | 48 | 23 | 29 | 1.88 | .84 | Mid | none |
| onyx | `sig_rift_claw` | 11 | 8 | 42 | 19 | 26 | 1.46 | .63 | Mid | leaps from frame 7, launches |

Wave fronts travel from 1.35 m to the reach during the active frames; use the engine's `wavefront(id, frame)` export, do not animate the distance. VIPER and ECHO signatures use the legs: a loss of both arms does not lock them, so they must read without arms. Losing the head locks every signature.

### 8.3 Movement, reactions, scenes

| Action (id) | Clips | Length |
|---|---|---|
| Idle (0) | `idle` | loop, 96 to 180, robot's own tempo |
| Walk (1) | `walk_f`, `walk_b` | loop, 26 frames per cycle (v1 stride phase 0.24 rad per frame) |
| Air (2) | `jump`, `jump_f`, `jump_b` (by direction), then `land`, `land_f`, `land_b`, `land_hard` | jump 37: one clip for the whole flight, frame = tick of a standard jump (dip and push 0 to 5, top 18, touch-down 37), stretched to every jump's real length; land 18, laid over whatever the fighter does next. The engine leaves the floor at once, so the picture holds the boots down for the first ticks and catches up by tick 12. `jump_rise`, `jump_apex`, `jump_fall` stay as a fallback |
| Duck (3) | `duck_in`, `duck` | 6, loop |
| Block (4) | `block_in`, then `block`; `block_low` | `block_in` 10: shut at once (3 to 4 frames of blend), a short stop, settles into frame 0 of `block`; loops after that. The guard comes down slower (blend 9) than it goes up |
| Block with duration 8 / 2 | `block_hit`, `block_low_hit`, `block_perfect` | 8, 8, 12 (additive tail) |
| Hit (11) | `hit_high`, `hit_mid`, `hit_low`, `hit_heavy`, `hit_launch`, `guard_break` | authored at 30, played at frame / duration x 30 |
| Thrown (12) | `thrown` | 44: carried to 24, impact at 24, on the floor to 30, rises 30 to 44 |
| Tripped (30) | `tripped` | 36: falls 0 to 16, settles to 22, rises to 36 |
| KO (13) | `ko`, `ko_floor` | 60, holds the last frame; `ko_floor` after a throw |
| Win (14) | `win_a`, `win_b` | 150, then holds; v1 waits 9 frames so that the last strike finishes |
| Intro | `intro` | 70 |
| Select screen | `select` | loop 180 |

Contact partner clips: `throw_lift` has three body styles as in the engine's arc: **hoist** (volt, titan, brass: release at 15), **vault** (halo, echo, anubis: 13), **shoulder** (the rest: 13). The victim is `thrown`; its path comes from the engine's x and y.

Halo, Echo and Anubis throw in a way of their own (`art/anim/throws.py`, the rules stay the same): `throw_lift_halo` / `_echo` / `_anubis` in their own pack, and for the victim up to the slam `thrown_halo` / `_echo` / `_anubis` in the shared pack. From victim frame 24 on every victim plays its own `thrown` again. The director hangs the victim where hands, soles or the open palm are (`load` and `hold` in `director.cpp`), and lets go at 16, 14 and 17. If one of the two clips is missing, the body style above is used.

**Side change in a throw.** Both fighters swap sides, and the engine flips `face` of both at victim frame 12. Because `face` mirrors the model, the flip is only invisible when the body is side-on at that moment. In `throw_lift` and `thrown` the hips therefore yaw from 0 to 90 degrees (chest to the camera) in frames 5 to 12, and from 90 back to 0 in frames 12 to 19. Key the pose at frame 12 so that it looks the same mirrored. `throw_lift` frame 0 is the hit frame; sample it with the victim's `frame`.

Injury layers, additive on idle and walk: `hurt_add` (health under 35 %), `limp_add` (`wear.legs >= 26`), `one_leg_L`, `one_leg_R`, `no_legs` (full pose sets replacing idle and walk).

## 9. Review images

Each asset ships these in `review/`. Rendered from the **exported GLB**, not from the source scene **(kit: `examples/check_glb.py`)**, and looked at before hand-over.

| Asset | Images |
|---|---|
| Robot | studio stance front34 and back34 at 1200 x 1500; silhouette sheet at 200 px beside all finished robots; face and fist close-up; gameplay camera 1920 x 1080 against the mannequin; loss view (arm, head, shin armour gone); texture sheet |
| Clip set | contact sheet per clip: frame 0, mid-startup, first contact, last active, mid-recovery from the gameplay camera; video at 60 fps |
| Arena | gameplay camera at start, at both walls (x = +-4), wall to wall, 21:9, intro angle +-50 degrees; lightmap only; grey ball, chrome ball and mannequin at x = -1.5 / 0 / 1.5 lit by probes |
| Material | sample block row from `examples/showcase.py` |
| Engine | the same gameplay view next to the Cycles reference |

## 10. Acceptance checks

1. `tools/blender.sh art/kit/tests/test_kit.py` prints `ALL OK`.
2. Sidecar: bone count at most 128, triangles within the limit, all modules of section 4 present.
3. GLB: one skin, no `mch_` nodes, tangents on every opaque primitive.
4. The build runs from a clean checkout with one command and gives the same counts.
5. The review checklist in the art bible is answered in the asset's README.

## 11. Decisions (binding, 23 December 2026)

**Volt is approved.** Keep its design; polish only. It is the quality bar for the other nine robots.

**The game runs at half speed.** The fight runs 30 engine ticks per second, drawn interpolated at the display rate (`kGameSpeed` in `engine/src/fight/match.h`, `SPEED` in `audio/runtime/core.js`). `fight.wasm` and every frame number in this contract stay unchanged. What follows from it:

- One frame lasts 33.3 ms. A jab contacts after 0.17 s, a roundhouse after 0.57 s, a fall with get-up takes 1.2 s. Judge motion at this speed, never at 60 frames per second.
- Every pose is visible twice as long. Held, floating or linear stretches that a fast clip hides now show. Clips need more in-between life: overlap, drag, settle, small weight shifts. Interpolate smoothly between frames; no stepping.
- Online rooms for v2 need the same rate (`net/league.mjs` advances 60 ticks per second today; v1 keeps that).

**Without a block the face is open.** In `idle`, `walk_*`, `duck` and every recovery the lens stays visible from the gameplay camera and from the front: fists lower, wider and further forward (section 17). Only `block` covers it. Check on the real Volt mesh, and later on each robot.

**`tripped` looks unnatural.** Root travel and the 36 frames are fixed by the engine. Required:

- 0 to 4: the sweep takes the struck foot away in the direction of the kick, the other knee buckles, the shoulders already fall. No upright rise, no lifted knee: today it reads as a voluntary backward jump or an uppercut. Hips must not gain height beyond the engine's root arc.
- 4 to 14: an uncontrolled fall. Legs apart and at different angles, arms flung open for balance, spine and head lagging. No tidy seated pose in the air.
- 15 to 21: upper back hits, then hips, then the legs drop and hit heavily one after the other, with a small rebound. Today both legs hang in the air in parallel until frame 24.
- 22 to 36: legs pull in, the fist takes real load, feet get under the hips before the hips rise, then overshoot and settle. No sliding feet.
- The same faults must be looked for in `ko`, `hit_launch`, `thrown` and `hit_heavy`.

**The menus use the "Broadcast" design**: flat fighter colour, giant KNOCK BOTS lettering with the robot in front of it, black menu bar. This overrides section 12 of the art bible for the menus where they conflict. Source: `v2/ui`.

**The robot on the home screen is alive**:

- It shows off with varied moves and never repeats the last one.
- Eye, head, then chest follow the pointer.
- A click or tap on the robot is a shove at that spot and in that direction. Its mood builds with repeated shoves and calms down again.
- Humour comes from timing and body language. No text jokes or speech bubbles.
- Volt comes first; every later robot gets its own temperament on the same system.
- **Too many clicks: it comes for the user.** It walks out of the poster towards the camera until its head fills the picture and stares the user in the eye. The home screen is a small game in itself, playable at once and without instructions, and it never gets in the way of the menu.
- **Equal margins**: KNOCK and BOTS, the menu line and the page edge line up on both sides at every window size, from phones to 21:9. Check 2000 x 878 and 2560 x 1080 as well as the standard sizes.
- **Deep breath before it comes for the user**: when the last shove is one too many, it stops and takes one huge, slow, comic breath before the first step: vents open, chest and shoulder plates rise, eye closes to a slit, a held beat, then a long hiss of air as it lets go and starts walking. The breath must read from the pose without sound. Emit events `inhale`, `hold`, `exhale` with their durations. A shove during the breath makes it splutter and start again.
- **It speaks.** This replaces the earlier "no text jokes" rule for spoken lines; speech bubbles stay out. Spoken lines are pre-made audio, chosen by bit, mood, body part and what happened before, and timed to the movement. The body leads and the line lands on the beat. It is silent often enough to stay funny and never repeats a line soon. Every line needs an optional subtitle and a mute; browsers allow sound only after the first click or key, and he may joke about that. Voice files and line list: `v2/audio/voice`. For the voice, the behaviour code sends an event when each bit starts, at its beats, and when it ends or is interrupted.
- **The stomp that breaks the colour.** In a rage it stomps; on the exact contact frame the whole field jumps from yellow to a wrong colour (for example pink, mint, or another fighter's colour), lettering jolts. It freezes, looks down, looks around, looks at the user: did anyone see that? Then it tries to repair it: another stomp gives a worse colour, a knock on the wall flickers, a careful tap with one toe brings the yellow back, or almost the right yellow until one last tap. Relief, dusts its hands, pretends nothing happened. Several variants, with a different repair and colours each time, sometimes the user's own click fixes it and it is offended or grateful. Rules: everything that uses the field colour changes together (menu bar, shadow, light bounced on the robot); text keeps AA contrast in every colour; no strobing: at most three changes in any second, and with reduced motion one soft fade; if the user leaves the screen the colour is correct again at once. Trigger by URL: `move=colour`. Emit `stomp`, `colourBreak`, `colourTry`, `colourFixed` for sound and voice.
- **The grand finale: it shatters the screen.** The top of the anger ladder, only reached by a player who keeps clicking:
  1. Really angry, up close, it punches the screen: cracks from the point of impact, each hit adds more. It may stop here, and the cracks go away in one of the existing endings.
  2. The player keeps clicking on the cracked screen: it looks at the cracks, looks at the user, winds up with its whole body and goes for it.
  3. The picture bursts into large shards with real depth: each shard carries its piece of the page (robot, lettering and menu bar), tumbles and falls towards the viewer. Black behind it.
  4. Black and a short rumble, with a few last pieces clinking down, about 2 seconds in total. In the dark perhaps one small noise that promises trouble. A gentle vibration on phones that support it.
  5. The home screen starts again as if new, no crack anywhere: it stands in its place, hands behind its back, looks up into the air and whistles innocently. A quick guilty glance at the user, then away again. Its mood starts at calm, but for the rest of the visit it is a little too innocent when the pointer comes near.
  Rules: the menu is never lost. During shards and black a press on the menu area, a key or a gamepad button brings the home screen back at once; clicks and taps anywhere else are ignored, because somebody who hammers at him would otherwise click the dark away, and a menu entry clicked before the burst has already worked. The page is not really reloaded, the address does not change, and screen readers keep the menu. No white flash or strobing. Reduced motion: no shards, a soft fade to dark and back, then the whistling. Trigger by URL: `move=shatter` and `move=whistle`. Emit `punchGlass`, `crack`, `shatter`, `shardFall`, `rumble`, `restart`, `whistle` with strength and duration.
- **It remembers where it was annoyed and dodges**.
  - Memory per body part (head, upper body, each arm, each leg). After more than two clicks on a part, the pointer coming near it is enough: it lifts that leg, pulls the arm away, leans or twists the upper body aside, ducks the head. A fast pointer gives a late, panicky dodge; a slow one a wary, early one. Both legs learned: hop from one to the other. The weight stays believable: it shifts before a foot leaves the floor.
  - It can be fooled: feints, a dodge into the pointer, losing balance when kept on one leg too long, hits that still land. A click that misses because it dodged gives a small triumph.
  - The memory fades when it is left alone; a gentle pointer that comes near without clicking wins trust back.
  - Overdone: it flees. Runs out of the picture and peeks back in from the edge, or hides behind the letters: peeks past the O, looks through its hole, tiptoes from letter to letter with its antenna or a shoulder sticking out, tries to stand as thin as the T. The pointer can find it there; it is startled and moves on or gives up. For this the lettering must really be in front of it.
  - Order with the anger ladder: whether it dodges, flees or gets angry depends on temperament of the moment, so the player cannot predict it. The confrontation and the shattered screen stay reachable for a player who keeps clicking.
  - Touch has no hovering: there it dodges by expecting the next tap near the last ones.
- **Randomness everywhere**: each visit gets a slightly different temperament (brave, jumpy, vain, sleepy); timing, amplitude, side, chosen variant and chance of success vary within natural limits; rare surprises seen only every tenth visit or so. No reaction follows a fixed click count exactly, except the clear rule that a part clicked more than twice is remembered. `seed=` keeps tests repeatable.
- **Shadow:** the cast shadow must be a clean, soft, closed shape at 2x pixel density.

**The Moves screen is a playable training room.** Same Broadcast look. The player controls the fighter directly with keyboard, gamepad or touch; the move just done lights up in the list on the left and becomes the giant lettering. The opponent is a small, cute practice robot that never fights back, comes apart piece by piece and is put together again. No health bar, clock, score, rounds or K.O. screen. The unchanged `fight.wasm` drives it (`step(keys, 0)` keeps the opponent passive), so range, timing and chains equal a real fight. Code in `v2/ui/app/dojo`, model in `v2/art/robots/sparring`.

## 12. Ten characters (binding)

- Every robot has its own look, signature move, character, body language, voice, machine sound and way of fighting as computer opponent. A player should name the robot with the lettering covered, with the sound off, and with the picture off.
- `v2/docs/CHARACTERS.md` is the single source for character. Art, animation, voice, sound, home screen and computer opponents all follow it.
- Today the computer brain in `fight.cpp` (`cpu()`) is the same for all ten apart from signature range. v2 gets one brain per robot outside the engine, in `v2/ai`, that feeds the `opponent` input of `step(keys, opponent)`. `fight.wasm`, the moves, the damage and the style table stay unchanged.

## 13. Special moves and balance (binding; LAST stage, after everything else is done)

- Each robot gets two or three special moves of its own besides its signature, from its character in `CHARACTERS.md`. This lifts the rule "fight engine unchanged" for v2, in this stage only. Until then `fight.wasm` stays byte for byte.
- Order: robots, arenas, menus, sound, voice, computer brains and online first; then these moves with animation, sound, move list, training room and computer brains; then balance.
- v1 keeps its own engine file. v2 gets a separate build, so v1 and online v1 matches do not change. Both sides of an online match must run the same engine version.
- Balance is measured with two equally strong virtual players on the final engine: all 45 pairings and the 10 mirror fights, sides swapped, several skill levels and playing styles, thousands of seeded fights, with confidence intervals. The player must know and use each robot's special moves well, otherwise the result says nothing.
- Goal: every robot 48 to 52 % over all opponents, every single pairing 45 to 55 %, no advantage for the left or right side, draws and time-outs rare, no single move that dominates. Tune numbers, not character. Report misses openly.
- Afterwards an independent check with other virtual players that were not used for tuning, and a look at real players' results once there are enough.

**Volt's voice is "All machine"** (id `valves` in `v2/audio/voice/voices.json`): no loudspeaker, an air motor makes the voice and valves make the consonants; he has practised speaking to humans, very correctly. The other nine robots must sound clearly different from it and from each other.

**Training room:** loose parts of the practice robot must never land on or in front of the move list (seen in a test: a chest panel lay over "Guard").

**The training room is finished.** Keep the practice robot's design, the breaking and repairing, and the controls; polish only.

**Turning round is a movement, never a flip.** In v2 a change of `face` is drawn as a real turn in every place: fights, training room, menus. The engine's face changes at once and keeps deciding hits; the picture catches up in about 6 to 9 ticks (0.2 to 0.3 s): eye and head first, then chest, hips, feet stepping round with weight, a small settle. A strike started during the turn finishes the turn faster and grows out of it. No mirrored pop of arms or lettering at any moment. Each robot turns in its own way (Titan heavy in two steps, Echo with a hop, Viper gliding). From a stand the weight goes onto the standing leg before the other foot leaves; the hips brake first, the chest swings past them and settles last. The numbers live twice, in `ui/app/turn.js` and `engine/src/anim/turn.h`, and must stay equal; the jump's in `ui/app/leap.js` and `engine/src/anim/director.cpp`.

**The training room has its own funny music.** Light, cheeky and a little clumsy, in contrast to the arena pieces; it may react to what happens to the practice robot.

**Ducking from above.** After a single shove anywhere he ducks when the pointer comes down on him from above, as deep as the pointer goes, eye on it, and comes up again when it leaves (`Wary.above`, `DODGE.above` in `v2/ui/app/alive/wary.js`). Keep it, and keep the other dodges.

**The Moves screen is called "Practice".** Menu entry, titles and address (`/practice/<robot>/<move>`); `/moves/...` redirects. Do not bring the old name back.

**The keys can be changed.** `ui/app/keymap.js` is the only place that knows which key does what: nobody writes a key letter anywhere else, a move is written with the standard letters (`S+J`) and shown through `caps()` / `nameOf()`. Kept as `KeyboardEvent.code` in the settings (`keys`), shown with the letter printed on the player's keyboard. Edited at `/settings/controls/<action>`; `?from=/practice/...` is the way back. P, M, F, Esc, Enter, Tab, Backspace and Backquote stay fixed and are refused with a reason. Event on `window`: `kb-keys`. Gamepad and touch are fixed. Test: `gamecheck.mjs keymap`.

**The practice robot is solid.** `ui/app/dojo/shape.js` measures his egg-shaped body from the model; `phys.js` keeps arms, head, loose parts and Volt out of it; shoulders and elbows have separate limits for lean and twist (`swing`). A lost limb leaves an open joint with spring and wires, lies in the picture for about a second and always comes back, round the body. Test: `node v2/ui/tool/dentcheck.mjs [strikes] [seed]` (no browser; about 100 s for 1000 strikes).

**Volt's arms stay out of his own armour.** `ui/app/clear.js` changes the elbows of 38 clip arms from `moves.glb` once at load (table per clip, arm and frame): elbow round the line shoulder to wrist, plus outward and up away from the contact. Hand at contact, timing and the file itself stay as they are. If a clip in `moves.glb` changes, its rows must be measured again or removed.

**They look at each other.** `ui/app/dojo/gaze.js` turns Volt's head and lens to Dent's head, `toy.js` (`lookAt`, `express`) Dent's head and pupils to Volt's, both to the place where it is drawn in this picture. Like actors on a stage: Dent's head goes only half the sideways way, so his face stays with the viewer, and the pupils do the rest; the pot sits back so it never covers them. In a blow Volt's head keeps the pose of the clip, the lens still follows. Looking away is only for a joke (`toy.watch`). This runs in the page; if practice ever gets its poses from the engine's Director (`anim/gaze.h`), switch this one off. Test: "gaze" in `ui/tool/dojocheck.mjs`.

**The practice robot teases when nobody plays.** `ui/app/dojo/tease.js`: ten pranks (`face dance poke miss drum kick bolt tap headbutt trip`), harmless ones first, bolder at 25, 45 and 65 s, 4 to 8 s between them, never the same twice in a row, with a memory across visits. Never damage, never mean. Any input ends it at once; if Volt is on the floor he gets up quickly and the pressed strike is kept. The engine knows nothing of it. `?tease=trip` (or a list) forces pranks. Events: `teaseStart`, `teaseContact`, `teaseResult` (`touched hurtHimself missed fell nothing`), `teaseCaught`, `teaseUp`. Test: `ui/tool/dojocheck.mjs`.

**Two binding rules of the home screen**: (1) once the glass has cracked and the user goes on, it always ends with the shattered, black, rumbling screen; the third crack is the end, never "Volt wins, wipes it clean and walks home". Only when he is left alone may he wipe it. (2) The letters suffer first: before he comes to the glass he always has his outburst, about three in four times one that breaks a letter, however fast the clicks come.

**The thrown letter**: a second way to break the screen. When he is really angry, after the eye has gone red, he tears a letter out of the name and throws it at the user; the screen shatters completely as in the finale. When it is back, the letter is missing from the name and he is utterly shocked by what he did. He runs forward towards the user and out of the picture, comes back with the broken letter, repairs it and puts it back in its place.

- **Broken letters (binding):** a damaged letter is never left like that. Whatever comes in between (a shove, a duel, a dodge), the robot goes back afterwards and repairs it (`app/alive/repair.js`, `Brain.duty`). The user can break letters too: quick clicks on one letter make it shake, hang on one screw (3), fall (5) and break in two (7); the robot scolds the user and repairs it. Doing it again during the repair makes him angrier. Events: `vandal`, `letter` with `hang`, `fall`, `crack`, `notice`.
- **Ducking from above:** he looks up at the pointer, frightened, eye wide open, hands raised.

## 14. Living arenas (binding, all five arenas)

- **Real depth:** the background is modelled geometry with true parallax at every camera movement, never a flat picture that could be recognised as one (only sky and the last, very distant row may be flat).
- **Everything that moves in reality moves:** Neon Heights: cars drive (lanes, gaps, brake lights, traffic lights), the Ferris wheel turns with level cabins and running lights, trains pass, fans turn, cloth and cables sway, steam rises, windows go on and off, people as distant silhouettes, aircraft lights, clouds. Baked mirror images that contradict the movement are removed.
- **Neon lives:** glow and halo, soft hum of brightness, now and then a tube stutters, goes out, stays dark for a while and starts again with flicker; single letters or strokes fail; sequence signs run. The light it throws on floor, walls and robots follows. No strobing: at most three flashes a second, and calm with reduced motion.
- **In the background it stays:** the fighters remain the clearest thing in the picture; movement behind them is slower and lower in contrast. Ambient life runs in real time, independent of the half-speed fight, and holds during pause.
- The same demand holds for the other four arenas with their own life. Sounds of the world follow the visible events (named events).

## 15. Victory moves (binding)

Ten per robot, a hundred in all, designed in `VICTORY.md`. No two robots share an idea, each move comes from the character in `CHARACTERS.md`. Chosen by chance, never the same twice in a row, what has been seen lately is less likely. Every robot needs moves that work after losing an arm, a leg or the head. A robot is only finished when its ten victory moves are in the game.

## 16. Home screen: chance with a memory (binding)

Scenes are drawn by chance, but what the visitor has already seen becomes less likely (`Seen` and `draw()` in `ui/app/alive/brain.js`, kept in the browser), so that somebody who plays for a while sees everything. An outburst may go for the letters, change the colour or swat; whenever it goes for the letters, one breaks and he repairs it. Every scene can be answered by the visitor while it runs (`this.answer`).

## 17. Two more arenas: Overdrive and Blackout (binding)

Ids 5 `overdrive`, 6 `blackout`; the five others keep their ids. Section 14 (everything 3D and moving) holds for both.

- **Overdrive**: techno hall, stroboscopes, lasers, a moving crowd of machines; every light follows the beat of the arena's own track (one clock for music and light).
- **Flash safety**: flashing light can cause epileptic seizures. A one-time warning appears before this arena is first played, with the choice "Full strobe" or "Soft lights"; also in Settings, changeable at any time. Until somebody has chosen, and whenever the system asks for less motion, it is "Soft lights": at most 3 flashes per second over a large part of the picture, no saturated red flashes; intensity then comes from moving beams, lasers and colour. Online and in random selection everybody keeps their own choice. The fight is identical in both.
- **Blackout**: the only strong lights are the robots' own (eye, chest, lamps), hits, sparks and signatures. Lights are real: they light the opponent, throw shadows, swing with the body and go out when the part that carries them breaks. It is extremely dark, but the opponent never becomes unfairly invisible: eye, a rim or a silhouette can always be found, the same for both players. The picture only, no change to fight or computer brains.

## 18. The rusty one (binding)

One robot is very old and rusty: **Titan** (look: art bible, TITAN, finish). It is to be seen, heard and felt: creaking joints, an engine that needs two tries, rust dust and flakes on hard hits, small jerks where a joint sticks before it moves. No change to his fighting values. The other nine keep their own finish, so that he stands out.

## 19. Idle and block must differ at a glance (binding)

For every one of the ten robots, in its own style:

- **Idle, walks and all recoveries**: fists at the height of the chest, clearly below the chin, a little apart and forward. Head and lens are open from the fight camera on both sides.
- **Block**: both forearms up and closed in front of the head, chin down, shoulders up, weight on the rear leg. It covers the face.
- **Crouch without a block**: fists low beside the front knee. **Low block**: both forearms closed as a wall in front of belly and chest. The face stays open in both.
- **Check**: the black silhouettes of idle and block, and of crouch and low block, next to each other, facing left and right. Somebody who does not know which is which has to name the block at once.
- Contact frames and reach of the strikes do not change with it.

Volt is done (`STANCE` in `art/anim/solver.py`; `DUCK`, `GUARD`, `GUARD_LOW`, `block_in` in `clips.py`). The other nine need their own stance in `styles.py` and a new export.

## 20. Two fight modes: robots break apart, or stay whole

- **Break apart** (`break`, the default): sections 4 and 8 as they are. **Stay whole** (`whole`): no limb, head or armour ever leaves a robot; there are no wounds, no moves on one leg and no K.O. by lost parts. Health or time decides. Sparks, bare metal, flakes of paint, dirt and smoke stay.
- **How:** `fight.wasm` is the same file. After every tick `hold()` in `ai/step.js` keeps each damage counter .25 below the first limit at which something comes off: `wear.left/right` 12.75, `wear.legs` 25.75, `parts.*` 31.75. `new Opponent(w, { level, seed, whole: true })` does it by itself, before picture and sound see the state. Everything that reads the limits (rules, modules, physics, clips, victory moves, lamps, computer, sound, voice) follows without a switch of its own. **New code must read losses from these counters only, and never write its own rule for them.**
- **What still differs from a mode without counters:** nothing in the rules, all moves stay available to the end. Because the counters stop, `armWear` and `legWear` of a robot (fragile or strong armour) have no meaning in this mode. On the strip an arm counts as hurt from 12 instead of 13.
- **Address:** `?parts=whole` beside `level`, on the choice, arena, fight, pause, lights and result pages. Missing or unknown means `break`. The last choice is remembered (`knockbots2.solo`). On the choice page key B changes it.
- **Online:** the mode belongs to the match, not to a player. Both sides must run the same one, so it has to be agreed with the seed before the first tick, and `hold()` has to run on both sides (and on a server that replays) after every tick. Otherwise the two states drift apart.
- **Practice** is not touched: Dent falls apart as before.
- **Checks:** `ai/test/whole.mjs`; `ui/tool/gamecheck.mjs modes modesfight`. Balance of the two modes is tuned with section 13.

## Version 2 has its own rules

Since the signature moves have a decision of the player, version 2 no longer plays `fight.wasm`. It loads `/gen/fight2.wasm` (`engine/rules/fight2.cpp`, 87 words, `engine/rules/CONTRACT.md`). Where this contract says that `fight.wasm` is the simulation of version 2 or has 75 words, this replaces it. `fight.wasm` itself stays byte for byte for version 1 and online play. Page, minds, picture engine and sound compare their number of words when a fight begins; parts of two versions lead to a sentence with a Reload button.

The two signatures whose timing changed: Aftershock starts at 17 and lasts 50 frames (table 8.1: 22, 55), Sidewinder starts at 12 and lasts 41 (8.1: 8, 37), up to 48 after a late choice. The clips are still authored to the numbers of 8.1 and `art/kit/moves.py`; the engine stretches them to the rules. A new clip should be authored to the new ones.
