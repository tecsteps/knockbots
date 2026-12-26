# Knockbots 2 engine

C++20 compiled with Emscripten 6.0.10, WebGPU through emdawnwebgpu, WGSL. No game engine. The combat simulation of version 2 is `web/gen/fight2.wasm`, built from `rules/fight2.cpp` by `zsh rules/build.sh`; this engine reads its 87 words (`rules/CONTRACT.md`) and never writes them. `fight.wasm` in the repository root belongs to version 1 and online play and stays byte for byte. Start, reach and holding times come from `src/gen/rules.h`, which the same build writes: never copy such a number. `kb_words()` lets the page refuse an engine of another version.

Asset rules are in [../docs/CONTRACT.md](../docs/CONTRACT.md). This file says how the runtime is built.

## 1. Decisions

| Topic | Decision | Why |
|---|---|---|
| Rendering path | Forward, 4x MSAA, with a 1x depth/normal/velocity prepass | Hard-surface robots need clean edges without ghosting. A fight has one key light, so deferred brings nothing. Tile GPUs like it |
| Temporal effects | None. Every frame is complete by itself | Fast limbs ghost under TAA; screenshots are deterministic |
| Arena light | Baked in Cycles: lightmaps, L1 SH probe volume, reflection probes | Real bounce light at the cost of a few texture reads |
| Key light | Live LTC rectangle everywhere; its shadow on the arena is a baked mask, its bounces are baked | Fighters cast real soft shadows, highlights have the shape of a softbox |
| Rim light | Live LTC rectangle on fighters only | Separation from the background |
| Fighter shadows | One map per fighter for the key, one for the rim, PCSS filtering, contact shadows in screen space | Tight fit: about 1.5 mm per texel at 2048² |
| Floor | Planar mirror with a blur that grows with distance behind the floor; probes answer rays that leave the screen | Matches the path-traced reference closely, no SSR noise |
| Tone | AgX with a per-arena grade, in one 48³ LUT | Saturated paint and sparks keep their hue |
| Textures | XUASTC 6x6 (DCT quality 70) in KTX2, transcoded in plain workers to ASTC 6x6, BC7 or RGBA8; light in UASTC HDR to BC6H or RGB9E5 | One file for all GPUs, a third of the size of UASTC, no visible loss in a side-by-side of the test robot |
| Threads | None. No cross-origin isolation needed | Hosting and ads stay simple |

## 2. Modules

```
src/core     math (glm), no dependencies
src/gpu      device, buffers, layouts, timestamp queries            -> core
src/asset    .kbm models, .kbe arena light, .ktx2 textures          -> gpu
src/render   Renderer: FrameInput in, picture out. Knows no combat  -> asset
src/fight    state layout, match clock and events, gameplay camera  -> render types only
src/modules.h  contracts for anim, physics, fx
src/anim  src/physics  src/fx   colleagues' code
src/app      wires all of it; exports for web/app.js
```

`web/app.js` owns the rules (fight2.wasm), input and the HTML HUD. `web/engine.js` loads `kb.wasm` and restarts it after a device loss; the rules live outside, so the match goes on.

**How a module plugs in.** Put `src/anim/module.h` (or `physics`, `fx`) in place with a factory; the build finds all `src/**/*.cpp`, and `src/app/app.cpp` switches from the placeholder on its own:

```cpp
#include "modules.h"
namespace kb {
std::unique_ptr<Animator> makeAnimator();   // src/anim/module.h
std::unique_ptr<Physics>  makePhysics();    // src/physics/module.h
std::unique_ptr<Effects>  makeEffects();    // src/fx/module.h
}
```

Order in a frame: match ticks, `Animator::pose` for both sides, `Physics::step`, palettes and motion vectors, module visibility, `Physics::draw`, `Effects::update`, camera, `Renderer::render` (which calls `RenderHook::compute` and `RenderHook::transparent`).

Rules all three rely on:

- `FightFrame::match.now` is the last confirmed state. Sample poses at `bot.frame + alpha`; `alpha` is 0 during hit stop and KO freeze. `dt` is 0 while paused and slows down after a KO. Online, `predicted` may be set: use it for poses, never for effects.
- `events` holds what was confirmed since the last frame (`Hit, Blocked, Clash, Slam, Land, Jump, Start, PartLost, Ko, Winner`) with side, contact point and strength. Do not derive hits yourself.
- `Pose.world[j]` is joint to world without the inverse bind matrix. Facing -1 is a reflection (determinant below 0); set `mirrored`. Joint order and names come from `Fighter::skeleton()`, parents first.
- A torn-off part is a normal `DrawModel` of the same model with only that module's bits plus its `cap_`, and `fighter` still set to its side, so that wear, primer backs and rim light stay. Other debris uses `fighter = -1`. Palette spans must live until the next `step`.
- A `DrawModel` that is no fighter but came off one has `fighter` -2 (side 0) or -3 (side 1): it keeps the owner's paint.
- `FighterLook::soles` and `stamps` come from `app.cpp` and `src/fx`: the shade right under each sole (`soleShade` in `_common.wgsl`) and the rings that steps push into the film of water. `hit`, `hitTone`: glowing rim of a fresh dent, cold edge of a guard. `eye`: colour of the eyes, set for the second of two equal robots.
- `src/anim/give.h`: forearms and fists yield where they would sink into the other robot. Picture only; contact points and reach stay.
- Effects may add up to 16 `PointLight`s (shared with the arena's own), `FighterLook` dents (8 per fighter, bind space), `flash`, `power` (optics), `heat` (fracture faces), and `FrameInput::dim` / `flash` (clamped to +35 %).
- `src/app/hook_example.cpp` with `shaders/hook_example.wgsl` is a complete, tested effect pass: compute particles, probe light, shadows, soft depth. Copy it. `//#include` pulls in `_common.wgsl` and `_light.wgsl`. Colleagues' shaders live in `src/<module>/shaders/*.wgsl` and appear as string constants `kb::wgsl::<file name>` in `gen/shaders.h`. Group 0 is the scene, group 2 the light, group 1 is yours. Blending is premultiplied: `One, OneMinusSrcAlpha`; alpha 0 is additive.
- ozz-animation 0.17 is in `third_party` and gets compiled as soon as a file in `src/anim` includes `ozz/`.

## 3. Frame graph

Medium tier, 1080p. Budgets are targets for a base M1 with 16.6 ms per frame. They have **not** been measured on that machine; section 8 has what is known.

| # | Pass | Target | Budget ms |
|---|---|---|---|
| 1 | fx compute | storage buffers | 0.4 |
| 2 | shadows: key x fighter 0, key x fighter 1, rim x both; both fighters seen from the first two arena lights (the big signs) | 3 x 2048² D32, 2 x 1024² D32, LOD1 | 0.9 |
| 3 | prepass | 1x D32 reverse Z, RGB10A2 normal + fighter id, RG16F velocity | 0.8 |
| 4 | GTAO, plus the soft shade of up to 15 spheres per fighter on the scenery | half size R8 | 0.5 |
| 5 | soft shadows (PCSS + contact march), then depth-aware 4x4 resolve | 2x RGBA8 | 1.4 |
| 6 | mirror + 6 blur mips | half size RGBA16F, 4x MSAA, LOD1, cheap shading | 1.1 |
| 7 | forward | 4x MSAA RGBA16F, tone-weighted resolve | 4.5 |
| 8 | transparent: glass, decals, light shafts, fx | 1x HDR | 1.0 |
| 9 | motion blur (16 px velocity tiles) | HDR | 0.6 |
| 10 | bloom, 6 mips | half size | 0.6 |
| 11 | tone map + grade LUT, optional FSR 1 upscale, RCAS sharpen + dither | canvas | 0.7 |

CPU work per frame: well under 1 ms without anim, physics and fx (0.1 to 0.9 ms measured on the development machine).

Order inside the forward pass: fighters first, because they hide the most, then the arena by pipeline and material. Neighbouring visible modules of one material merge into one draw: a fighter takes 6 to 10 draws.

## 4. Light model

- Radiance is linear Rec.709, W/sr/m2, the same numbers in Cycles and at runtime. `tools/bake/arena.py` checks the area-light conversion each time (`area light radiance per unit: 1.0`).
- Lightmap = irradiance / pi without the key's direct part. Probe volume = mean radiance and first moment, read with a non-linear L1 reconstruction, so there is no negative light. Fighters use the probes, scenery uses the lightmap with normal-map detail taken from the probe ratio.
- GGX with LTC terms for both rectangles, multiple-scattering compensation, clear coat, anisotropy, roughness widening from normal variance (cook time) and from geometric curvature (pixel), specular occlusion.
- **Mask** (pass 5): r key shadow, b occlusion. g and a depend on the surface: fighters keep the rim shadow in g, scenery the shadows of the two sign lights in g and a. There is no free texture slot left in the
  forward shader (16 is WebGPU's default limit), so further shadow maps have to go through this pass.
- **Outlines.** No history buffer: one frame depends only on its own state. Instead: normals are interpolated at the centroid; the variance of the normal-mapped normal inside a pixel becomes roughness; highlights on
  edges finer than a pixel are damped; at a silhouette the mask of the neighbour with the matching depth is used, and too little light if there is none. The rim light takes the colour of the probe light from behind the fighter.
- **Sign shadows on the floor.** The bake holds the light of a sign as a share (4b). Where a fighter stands in front of it, share and live point light are taken away, 60 % of it as neutral darkness: removed
  as pure colour, magenta would leave a green stain. The key shadow also holds back up to half of the baked sky and city light.
- **Water** (`kb_planar` with `kb_wetness`): dry, soaked, standing. The soaked band comes from a blurred copy of the water map. In standing water the shader adds wavelets of the wind and rings of drops; the mirror lobe is never
  narrower than 1.3 texels of the mirror picture, and rays that leave it are answered by the reflection capture.
- `kb_detail_layer` picks one of 8 shared micro surfaces: 0 sand cast, 1 brushed, 2 handling scratches, 3 weave, 4 concrete, 5 asphalt, 6 polymer, 7 orange peel.
- Damage follows the contract's `_wm` map: `chip = smoothstep(t, t + .06, wm.r) * wm.b`, `t = mix(.62, .28, D)`. D is `1 - hp / 150` for the whole fighter so far.

## 4b. Ambient life

`src/life` moves everything in an arena that is not a fighter. It knows no arena: all of it comes from `life.json` next to the arena's
`arena.json`, cooked into the end of the `.kbe` (`src/life/format.h`; an old `.kbe` without it stays valid and still; one with another format version has to be cooked again, its scenery stays black).

- **Clock.** Own clock in real seconds, whatever speed the fight runs at. It stops in a pause. Inside it steps 1/60 s and draws from the seed, so the
  same second is the same picture. `life=<second>` starts there, `life=off` shows the arena as baked, `calm=1` (or the system's reduced motion) replaces stutter by slow fades.
- **How a vertex knows its part.** Scenery has no joints, so its four joint bytes hold: node, emissive channel, amount or seed, kind of sway. The glTF carries
  them as `COLOR_0`; the node extra `kb_life: 1` switches this on. Nodes are a bone palette, so current and previous matrices, motion vectors and the mirror pass need nothing new.
- **Nodes**: fixed, spin, level (stays upright on a turning parent), swing, travel (along a path, with pauses). Modules named `move_*` are never culled by their rest place.
- **Traffic and people**: `lanes` with an intelligent driver model, traffic lights, tail lamps that follow the brakes. Each kind is a module `live@<name>`, drawn once per material with all visible instances.
- **Channels** are gains on emission: steady, hum, neon (stutter, outage, restart), tube, blink, chase, write (letter by letter), screen; a channel can have a parent.
  All stutters and restarts together get at most three rises in a second; only one large sign is dark at a time.
- **Light groups.** The bake measures what each large sign adds to lightmaps and probes, one number per texel (`shares`). When the sign dims, the shader takes
  `(1 - gain) * share * colour` out of the lightmap, the CPU does the same for the 3D probe volume, the live point light follows, and the reflection captures are
  darkened around the direction of the sign. The mirror on the floor follows by itself, since it draws the scene. All of it costs nothing while the signs burn.
- **In the vertex shader**: cables, cloth and mist sway with the wind. **In the fragment shader**: window cells of facades (`kb_windows` = columns * 100 + rows of a tile), drifting sky (`kb_drift`).
- **Street light** (`street: {color, below}`): moving things below that height are far outside the probe volume; they get this light, mostly from above.
- **Weather** (`weather.cpp`): drizzle in three depths that takes the colour of the signs behind it, small splashes, steam over `vents`. Light is looked up once per drop. Rings are part of the water shader.
- **Sound**: `onLifeEvent(name, phase, x, y, z)`, in the page as the event `kb-life`. Phases: pass, stutter, out, strike, on. For the event `signal` the phase is the new lamp.

`node test/life.mjs` takes picture sequences, `node test/lifecost.mjs` measures the cost against the same view without life, `node test/blur.mjs` shows the motion blur of a blow.

## 4c. Robot lights

`src/lights`, `src/render/robotlamps.h`, `shaders/_lamps.wgsl`, `shaders/haze.wgsl`. An arena switches them on with
`robotLights` (strength) in the `grade` block of its `arena.json`. Everywhere else no pipeline of this is made and the
fighters stay as they are (`LAMPS` is an override of the mesh and mask shaders).

- **Table** `src/lights/robotlights.txt` (compiled in): per robot one `beam`, up to two `glow`, one `last` (emergency light) and optionally `mirror`
  (colours of the second fighter when both lamps would look alike). Places are in the rest pose and follow the bone. The beam
  dies with the part that carries it, or below 24 health; `last` stays.
- **The lamp slides along the line of sight** 0.9 to 2 m towards the camera. On the screen it stays in its glass, but it lights the
  side of the opponent that we see, and his shadow falls back into the hall. From the side camera the shift is visible.
- **The beam follows the body** of the opponent (hips and chest) as far as the lamp can look there, and opens up to 38 degrees when he is near.
  Fists before the glass (block) take 62 % of it. On fighters only, a weak outer ring reaches legs and feet, and a thin cold edge keeps the outline.
- **Never into the camera** (`kFacing`): a beam turns towards us a little and no further, and follows slowly while one of the two flies overhead (`kTumble`). Before, a throw made the haze of the whole picture dark, white and dark again within a third of a second.
- **Nobody becomes invisible**: when one lamp is out, the other robot is lit by nobody, so its own small light comes up.
- **Shadows** use the maps of key and rim: layer 0 and 1 for the lamps (everything but the robot that carries it, scenery included),
  layer 2 for the light of a blow. The mask pass keeps them in r, a and g.
- **Equal for all**: the table is balanced for luminance on the opponent. With a repainted fighter (`kb_paint`) a lamp whose colour his paint swallows turns whiter and up to 1.8 times stronger. The winner's beam follows the loser on the floor at half strength.
- **Haze** is marched at half size inside the cones with a 4x4 pattern and put together by depth, no history. Dust and drips are instanced quads.
- **Flash limits**: at least 0.3 s between two lights of a blow, two dips of a lamp at most, then 1.1 s rest. `calm=1` has no flicker and soft flashes.
- **Tiers**: phone and low have no soft mask, so the lamps use one shadow tap; scenery casts from medium up; 6, 9, 16, 24 steps in the haze.

## 4d. Leaves, open water and what the arena feels of the fight

Data stands in an extra block behind the life block (`LifeExt` in `src/life/format.h`); arenas without it are unchanged.

- **Reactions** (`reacts` in life.json): on `hit`, `slam`, `land`, `ko` or `victory` a swing node gets a push, a travel node starts, a light channel dips or flares, or a gust of wind passes. `least` is the lowest strength, `delay` and `seconds` its time.
- **Leaves** (`litter`): `src/life/litter.cpp` moves up to 2000 instanced leaves in the fixed steps of Life. Blows, landings and walking robots stir them. One draw for leaves, one for their shadows, one for dust in the key light.
- **Wind**: `gustAt` in `_common.wgsl` is one field of gusts for sprays (sway 5), banners (7) and loose leaves. Sway 6 wobbles mirrored scenery under water.
- **Materials**: `kb_leaf` lets the key light through, `kb_lake` is open water over a mirrored copy of the scenery, `kb_sky` gets no fog, `kb_no_mirror` leaves a piece out of the floor mirror.
- **Light**: `sun` names a channel that dims the key, `fogSun` colours the haze towards it, `floorMap` lets fighters read the key mask of the floor, `moving` is the mask channel that sways.

## 4e. Light show

`src/show` turns the beat of the music into light, for an arena named in `shows` of `assets/manifest.json` (today: Overdrive).

- **One clock.** `web/show.js` plays the parts of the track without gaps and calls `kb_show(section, beat)` before every picture. Lamps, strobes, lasers, picture
  wall, crowd and cones all read that beat. `track.call('last' | 'ko')` asks for the scenes of the fight.
- **Fixtures** are nodes in `life.json`, found by name (list at the top of `v2/art/arenas/overdrive/hall.py`). Material extra `kb_led`: 1 picture wall, 2 tubes, 3 rings on loudspeakers.
- **Data.** `frame.show`, eight vec4f at the end of the frame uniform; meaning in `shaders/_led.wgsl`. Pipeline key `KLed` = 1 << 15, material flag `Led` = 4096.
- **Colours, stage light, crowd.** `Show::guests` tells the show the paint of the two robots, it avoids their colours. `frame.show[6]`: x = second colour of the part, packed (side lamps on crowd and walls), y = strength of the steady stage light, z, w = where the fighters stand. `ShowFrame::sway` moves the key light slowly. The light of `stageBack` is lower right behind the fighters.
- **Soft lights** (`kb_lights(0)`, the default) run through `fs_calm` in `shaders/post.wgsl`: it counts brightenings per field of the finished picture and dims what
  would flash too often. It covers show, hits and camera. `fs_even` then softens the dimming over the
  neighbouring fields and releases it over about a second: the gain of a field alone must never be shown, a moving camera would draw its squares into the sky. Full strobe is `kb_lights(1)` and only follows an explicit choice of the player.
- **Check** after every change to light, effects or camera: `node test/flash.mjs hits=fight` and `hits=storm`, each with `fps=30`, `60`, `120`. Target 2, limit 3 a second. Other arenas: `node test/flash.mjs volt/volt/ironworks sec=30` (introduction, fight and win; look at the pictures of `look=DIR` too, the count does not see ugly dimming), with `lights=soft` for the setting Soft lights (the limiter, `kb_soft`); their normal picture goes over the limit because of moving bodies. Passing is no guarantee and must not be called one. `hits=none`, `cam=still`, `life=off`, `fx=0.001` separate the causes. After a change to the counter: `node --test test/flashcount.test.mjs`.
  It is our own checker on the definitions of WCAG 2.3.1, no certified test. `test/show.mjs` makes sheets of pictures.
- **Soft** (`kb_show_dim`, set by `ui/app/ring/lights.js`): without the strobe, and beams, lasers, sheets, LED wall, the back light of the crowd, the hall and the lamps of a hit a quarter darker, because the stress scene of frost/frost reached 3 flashes a second. The ring that a hit draws on the LED wall is off too: every new hit cut it off and restarted it, and that was what counted (3 / 3.5 with it, 1 / 1 without). Normal is without the strobe at full light, Full strobe is as made.
- **Clock** (`Track.tick` in `web/show.js`): the show follows the sound card's clock. If that clock stands still although the browser says "running", the show goes on with the page's clock; when it moves again the music joins in where the show is, the light does not jump. Check: `node test/show_clock.mjs`.

## 4f. Timetables, lights that ride, sparks (built for Ironworks)

* **Timetable.** A node of kind `track` or a channel with script `track` follows keys and repeats: `life.json` → `"tracks": [{"node": "ladle", "period": 40, "phase": 0, "keys": [[t, x, y, z, angle, ease, "event"], …]}]`; a channel has keys `[t, gain, ease, "event"]`. Ease from a key to the next: 0 even, 1 soft, 2 falls, 3 stays. y below −900 = not there. All tracks read one clock (`Life::works_`), so what belongs together stays together. The reaction `{"on": "ko", "what": "hold", "seconds": 6.5}` stops that clock softly and starts it again.
* **Lights that ride.** `"ride": ["slab"]`: point light 0 of the arena moves with that node (its pivot is where the light is). Its strength comes from a light group with `point`, as before.
* **Sparks.** Sway 8: each card is a point that flies along its normal, falls, dies and starts again, in the vertex shader; second UV = speed / 24 and life / 4, byte 2 = seed. The channel of the card is how many of them glow. Sway 9 lets a texture flow along v.
* **Hot air.** `"heat": 1`: the picture trembles above every point light of the arena, as strongly as that light shines, but only behind 10 m, so never on a robot (`fs_hot`, medium and high). It replaces the un-weighting draw, so it adds no pass. `"rimChannel"`, `"rimBase"`: the back light of the fighters follows a channel.
* Data lies behind `LifeExt` (`LifeExt2`, tag `LXT2`). An arena without `tracks` or `ride` is written and drawn as before.

## 4g. Low gravity (built for Earthrise)

* **Grains.** Sway 10: a card is a grain that is thrown along its normal and falls in a true arc with 1.62 m/s² (`moonGrain` in `shaders/_common.wgsl`), no air, so no swirl and no cloud. Data as for sparks (sway 8); the light channel is how many of them fly.
* **Dust of the fight.** `Ground.gravity` in `src/fx/fx.cpp`: where the arena is Earthrise, floor dust becomes fans of flakes and broken pieces fall slowly. Only the picture; the rules know nothing of it.
* **Hop.** The reaction `{"on": …, "what": "hop"}` lets a node jump once and land with the arena's gravity (`src/life`).

## 4h. Gaze

Every robot looks at the head of the other one as it is drawn in this picture: crouching, in the air, on the floor, behind him after a side switch. `src/anim/gaze.h` corrects the error between the head's own direction and the way there, on top of the clip and after both bodies are solved. The neck takes 35 to 55 % of the turn. Limits and lag per robot: `kNecks`. The head keeps the pose of its clip in blows, hits, throws, falls, knockouts, victory moves and the countdown; the aim fades out within about 2 ticks and in within about 6.
The eyes go first: what the head has not reached is left to the light in the optics, which moves to that side of the lens (`Pose::eyes`, `own::lens`, `FighterLook::gaze`, optics block in `mesh.wgsl`). In a blow the light alone stays on the opponent.
Pictures only: no value goes back to the fight. Practice in the UI has its own aim (`ui/app/dojo/gaze.js`). Test: `python3 src/anim/test.py gaze` measures the angle past the opponent's head per robot over random fights.

## 4h. Poses, and waiting for the camera (built for Lost Circuit)

Three things the reactions in `life.json` can do since then. Arenas that do not use them are unchanged; the file format is the same.

* **Pose.** `{"on": "ko", "what": "pose", "target": "lid0", "amount": 1.5, "seconds": 6}`: a track node leaves its timetable, turns to `amount` radians (0.9 s in, 0.9 s out) and comes back after `seconds`. A new pose takes over from wherever the node is, so they can follow each other. A node needs a track to listen, one key is enough.
* **Watch.** `{"on": "victory", "what": "watch", "target": "see_near", "amount": 0, "seconds": 4, "event": "thumb"}`: waits until the pivot of the target is in the picture, no fighter stands in front of it and the camera is calm for 0.4 s. Then the event goes out and the reactions of `seen` (amount 0) or `seen2` (amount 1) begin. Of several watches the first one free wins, the others are dropped. After `seconds` a moving picture or a fighter in front will do; after three times that, or with a new round, nobody waits any more.
* **Why.** The camera of a victory goes where the winner is. Something that shall be noticed behind them has to wait for it.

## 4i. Arms and floor

The clips are made on one body; the robots have others. After posing, gaze, grips and yielding, two layers correct the picture. No value goes back to the fight, a hand that hits or holds stays where it is.

* **Arms** (`src/anim/arms.h`). The elbow swings round the line from shoulder to wrist, then a free hand gives way by at most 11 % of the hip height. Turning, and above all lifting the elbow is expensive: a forearm that rests on the belly looks better than a wing. What remains is a fist held inside a wide body by a blow at point-blank range.
* **Floor** (`src/anim/floor.h`). Toes and hands bend, then the limb gives, last the whole body rises. In a standing knockout a touching sole grips instead of sliding. In a throw the floor wins over the grip.
* **Shapes.** `python3 src/anim/cook_shells.py` writes `assets/fighters/clips/shell_<robot>.bin` out of the cooked models: distance grids of trunk and hips, points of forearms and hands, the ends of every bone. **Run it after every cook of a robot.** Without an entry a robot keeps the plain clips.
* **Tests.** `python3 src/anim/test.py arms floor` measures on the real metal, move by move, with and without the layer. Look at pictures too: the numbers liked an elbow in the shoulder box.

## 4j. Throws, misses, launches and getting up

The rules know one height for every throw and one reach for every blow. These layers fit the picture to the two bodies in it. They need the body shapes (`shell_<robot>.bin`) and give nothing back to the fight: positions, ticks and hits stay as `fight.cpp` has them.

* **Load** (`src/anim/carry.h`, `Director::load`). When a throw begins, both clips are played through once and the load gets the height at which its metal rests on this thrower. Hands or feet stay on it until the release. In a hoist the load is also moved away from the thrower's head and arms by the depth measured there (`Carry::into`, `Carry::clear`); some overlap stays between two wide robots. A thrower on his back lies on the floor, whatever the size of his back. The place where the thrown robot lands does not change.
* **Miss** (`Director::misses`). If the rules say a blow falls short, the fist or boot stops about 19 cm before the body, and before fists held out in front.
* **Jumping over somebody** (`Director::clears`). The jumper draws up the boot that would go through the opponent. Where that is not enough, the boot stays on his own side. Heavy robots still overlap a little: the rules put them there.
* **Launch** (`Director::tip`, `kTip`, `bearing::aloft`, `bearing::caught`). The rules put a launched robot back on his feet, so nobody may lie flat in the air first: he leans back at most 40 (heavy) to 50 degrees, turns a little about his own length, the legs tread, arms, legs and head trail by speed (`Director::trail`), and he lands deep on knee and one hand, bent forward. Halo, Viper and Echo go on over instead when an uppercut or a signature takes them off the floor with both legs on: one whole turn backwards (`Side::flips`, all 28 frames of `hit_launch`), never back again, onto their feet. The way back of the others is timed by the angle of the trunk (`kLean`), not by the frame. Near the point where head or chest look straight up, the gaze (4h, `upright` in `gaze.h`) lets go of the head.
* **Legs of a launched one** (`Side::fold`). As long as a boot or a knee would be inside the one who struck, the legs hang down under the hips; they swing up when there is room.
* **Bearing** (`src/anim/bearing.h`). Poses as code on top of the clip, no clip data: the catch and the flight above, `dragged` (Gravity Well pulls: chest and hips ahead, arms, head and boots behind, then the stumble; the push keeps `hit_heavy`), `balance` (one leg: pelvis over the boot, sway in several slow waves, arms against it, every three and a half seconds a small hop to save himself; the root never moves), `lift` (a thrower who picks up somebody heavier goes into his knees, and the load leaves the floor late: `heft`, `strain`, also in `Director::load`), `tall` (Titan's stance) and `guard` (Frost and Brass). Called in `Director::carriage`, before blends, springs, gaze, arms and floor.
* **Onyx' second claw** follows his first one upwards with the other arm while the opponent is in the air, and comes down (`sig_rift_second`) on somebody who stands behind his guard.
* **Uppercut** (`Director::chin`). The fist goes to the front of the chin instead of the one point the rules have for everybody. The head stays at the fist for the first half of the hit stop, then it flies. The sparks still use the point of the rules.
* **Where a blow is drawn** (`Animator::touch`, `App::draw`). The rules hit at one height for all robots. If the drawn fist or foot is more than 10 cm away from that point, sparks, flash and dent go to the drawn point, at a head to its skin. Picture only: the rules and the sound keep their point.
* **Getting up** (`Director::getUp`). Titan, Frost and Brass rise over one knee without a stop, the hip by even steps; Halo, Viper and Echo roll backwards onto their feet; the others and every robot without a leg push themselves up. Control returns on the same tick for all.
* **Down again while the blow still lasts.** Then he lands and gets up as he would after it; the launch pose is only for the air. `still_test` draws two pictures a tick and finds everybody who trembles between them; the other tests look once a tick and cannot see that.
* **Order.** All of this happens before gaze, grips and yielding; arms and floor (4i) still come last and see the changed pose.
* **Clips.** `cook_clips.py` leaves out what the engine never plays (list there) and takes the flat version of Volt's `thrown` (`clipedit.cc`).
* **Tests.** `launch`: 200 uppercuts of all pairs (lean, whole turns, legs in the other one), pull against push, one leg. `python3 src/anim/test.py carry over miss`: 800 throws, jumps and misses of all pairs. `arms` compares two directors with all layers on; `Director::plain` takes out the last two in one of them.

### Soft edges for leaves

A masked material that is a leaf (`kb_leaf`) is drawn with `fs_cover` when the picture has 4 samples per pixel: the alpha at the edge decides how many of the 4 samples the leaf covers, so leaves have no stair steps. No blending, no order. Without the 4 samples (low, phone) the hard edge stays. It holds for the leaves of all arenas. The second UV of a crown carries the shade: x = how deep, y = 0 for the reddish shade of blossom, 1 for the green shade of a forest. With y = 1 the light through a leaf takes the colour of the leaf, and its shine follows how light the leaf is: otherwise the gaps in a crown light up brown-grey.

### Water that thins out

See-through layers may carry a second UV with y = 1: x is then how much of the layer is there, and the layer fades over the last 1.4 m before something solid (depth of the picture). Used by the falls and the foam of Lost Circuit; a layer without that UV is drawn as before.

## 4k. The camera slides, it never jumps

`src/fight/camera.cpp` keeps both bodies as they really reach out (`Reach`) at least 5 % away from the sides and below the score strip.

- **Size.** `App` tells it the window in CSS pixels and whether the pointer is coarse (`FightCamera::view`). A phone on its side (touch, under 600 px high) is a small picture: the robots fill it from the lower edge to the strip (`most` 7, in fact their height decides). Heads and hats stay in the picture, antennas, ears and horns may go behind the strip (`kHorn`). Tablets 5.6, desktop 4.95, portrait as wide as both need. With 1.3 to 4.5 m between the two it gives way by up to 14 %, for fingers only 6 % (`kApart`). For fingers the pair stands a little left of the middle, because the buttons reach further into the picture than the joystick (`kThumbs`; follow `ring/phone.css`). Legs may be behind the buttons.
- **Flights.** Whoever flies does so by the parabola of the rules, so highest point and landing place are known at take-off, and both are in the picture from then on. From the take-off on it is framed more calmly than the standing pair, as for a screen without thumbs (`aloft`, `kLoft`): air above, ears and antennas in the picture. It opens just so far that the feet of the one on the floor stay at the lower edge: without his feet nobody can read distance and landing place. Two versions cropped them for larger jumps and lost every blind comparison. After the landing it comes back in without haste (`kBack`). A crane climbs with the jumper and looks up a little; from the highest point on the picture closes in with him again. It stoops for a moment before he is off and dips when he lands. Over the other one it swings and leans a few degrees into the direction, less on the spot; with both in the air it does neither and stays nearer. A hit in the air brings it nearer. Above very high jumpers (Halo) the tips of the wings may go behind the strip and the feet below may give way, never a head or a chest.
- **Glide.** Everything runs on critically damped springs (`Glide`): a small delay, no overshoot, no snap. `calm` has no swing, lean, stoop or dip and half the look upwards. A signature move turns the picture itself, there the swing of a flight is weaker. The shake slider scales kicks, lean and dips.
- **Sideways.** A picture that jumps sideways counts as a flash, because bright signs and robots change places. So the centre moves at most `kSlide` (.10 m, less the nearer it is) a tick in landscape, a quarter more after a heavy blow, and .13 m in portrait; what would then stick out opens the frame at once (`kEdge`), and the frame closes by at most 5 % a tick. A blow that sends somebody metres away opens it during the hit stop already. The kick of a blow and the drop of a slam come on top; on the screen they are no larger than from afar (`level`), and the nearer view circles less (`turn`): a slam in front of the red trees of sunset_shrine otherwise counts as red flashes.
- **Throw.** Wide only while somebody hangs overhead: from tick 12 on it comes in, and a few ticks after the slam (tick 24) it is nearly as near as in the fight again; for fingers it stands a little further over (`kLie`), so that he does not lie under the joystick. At the top nobody's limbs are behind the strip; for that the boots of the thrower leave the picture for a moment. While he falls his feet may go behind the strip. Coming in faster, a stronger drop (.055) or a wider turn (.20) gave four red flashes a second under the trees of sunset_shrine on a phone; now three, the limit.
- **Last blow** of a round: nearer within four ticks, a little lower and tilted; it holds through the slow motion and lets go before it turns to the winner.

After every change here: `node test/flash.mjs` with ronin/echo in sunset_shrine, normal lights, once more with `KB_TOUCH=1` (as a phone), and `node test/sig.mjs --camera`.

## 5. Assets

```
art GLB + PNG            tools/bake/arena.py -> arena.json + EXR + GLB
      \                        /
       build/kbcook model | env | detail     (native, tools/cook)
      /                        \
  .kbm + .ktx2             .kbe + .ktx2 (reflections, lightmaps, key masks)
```

- `.kbm`: 32-byte vertices in two streams (position + skin, rest), meshoptimizer codecs, 3 LODs, module table, skeleton. Skinned vertices are rigid or up to 4 weights.
- Material extras the cooker reads: `kb_kind, kb_planar, kb_unlit, kb_no_shadow, kb_shaft, kb_detail_layer, kb_detail_scale, kb_detail_strength, kb_wetness, kb_coat, kb_coat_rough, kb_aniso, kb_tex, kb_wear`. Node extras: `kb_module, kb_lightmap, kb_skip`.
- Arena scripts import `tools/bake/arena.py` (docstring shows the calls) and `tools/bake/tex.py` (tileable numpy textures). `scenes/testbay.py` is the worked example. Reflections may also be cube strips (6 x N by N), probes may be stored convolved (`"format": "irradiance"`), as the contract describes.
- Textures are cooked at 2040, 1020 or 510 instead of powers of two, because WebGPU wants whole 6x6 blocks in the first mip. Source files stay powers of two; UVs do not change.
- Loading: KTX2 stores small mips first. The page first fetches every texture up to 1024² with HTTP range requests, starts the fight, then `assets::refine()` loads the rest two files at a time, only the missing tail of each. A server without range support still works and sends whole files.
- Robots, two stages. The colour, normal and ORM maps of all ten are cooked at 2040 like Volt's and cut in two files by `tools/sharp.py` (no second coding): `<robot>_<k>_<hash>.ktx2` with 1020 and below, named by the model, and `<robot>_late_<k>_<hash>.ktx2` with the 2040 level alone, listed in `manifest.json` under `late`. Run `python3 tools/sharp.py [robot ...]` again after every change of a robot's pictures or of his cooked files; `tools/content.py` does it on its own. `tools/firstfight.py` gives the download of all pairs and arenas and fails above 40 MB.
  `web/late.js` fetches the late files once the fight runs, one at a time and with low priority, behind sound and arena, fills a new texture by at most 256 KB per picture and copies the smaller levels on the graphics card. The engine puts all maps of a robot in at once (`assets::exchange`) at a cut of the camera, or when the nearer robot stands below 400 pixels a metre: there the 2040 level is hardly read (820 texels a metre). Not on tiers phone and low, touch devices, 4 GB machines, slow lines or with data saving. If anything fails the small map stays. Tests: `test/late.test.mjs`, `test/late.mjs`.
- `tools/content.py` cooks everything found in `../assets` and writes `assets/manifest.json`.

## 6. Memory

Computed from formats and sizes, not measured. GPU at 1080p, medium: render targets about 190 MB (MSAA colour and depth 100, HDR 33, others 57), shadow maps 48 MB, a fighter with 8 maps of 2040² in ASTC 6x6 about 20 MB (BC7: 44 MB), arena light 30 MB plus its materials. Wasm heap starts at 64 MB and grows. Per-frame uploads: bones, draws and uniforms, under 200 KB.

## 7. Quality tiers

| | Phone | Low | Medium | High |
|---|---|---|---|---|
| Max height | 720 | 900 | 1080 | 2160 |
| Shadow map | 1024², in the forward shader | 1024² | 2048² | 4096² |
| AO, contact shadow, soft filter | no | yes, fewer taps | yes | yes, more taps |
| Mirror | no | half | half, 4x MSAA | full, 4x MSAA |
| Shadows of the two sign lights | no | no | yes | yes |
| Coat, micro detail | no | yes | yes | yes |
| Rim shadow, motion blur | no | no | yes | yes |
| Textures | 512² | 1024² | full | full |
| Fighter LOD | 1 | 0 | 0 | 0 |

Dynamic resolution works inside each tier as v1's render budget did: windows of 45 frames, 5 misses over 20 ms lower the scale by 0.1 down to 0.6; 6 good windows raise it again, and a raise that fails doubles that wait. Below 1.0, EASU upscales. The page picks Phone for coarse pointers, otherwise Medium; `?tier=` overrides.

## 8. Failure handling and tests

- No `navigator.gpu`, no adapter or no device: a message with a link to the WebGL 2 game at `/classic/`.
- Device loss: the page builds a new engine instance, uploads everything again and resumes at the same tick.
- `test/run.mjs` drives installed Chrome on the real GPU. It fails on any validation error, compares the engine's state with fight2.wasm bit by bit, checks that a URL gives the same picture twice, and prints pass timings. Timings are **contended** (other programs use the GPU), and Apple GPUs overlap passes, so a pass's span contains waiting for others: never read them as a frame rate and do not add them up.
- `test/burst.mjs` is the better cost signal: 40 frames back to back, fastest of 12 repeats. On the development machine (M1 Max, 32 GPU cores, contended) the fastest values were: phone 1.2 ms, low 2.9, medium 4.0, high 5.4, and medium at scale 0.67 3.1. Of medium, the fighters cost about 1.1 ms, AO with soft shadows 1.0, mirror 0.25, motion blur 0.15, bloom 0.15 (`?off=mask,mirror,bloom,motionblur,coat,rimshadow,detail` switches them off).
- **Risk:** a base M1 has 8 GPU cores. Scaled by core count alone, medium at 1080p would take about 16 ms before effects, so it would run at a reduced render scale. This needs a measurement on that machine before art budgets grow.

## 9. URLs

`/fight/<fighter>/<fighter>/<arena>` with `tier, difficulty, seed, stats, scale, dpr, intro`.
Test parameters: `shot=<tick>` (deterministic, no clock), `input=112:2,150:16` (held keys from tick on), `cam=ex,ey,ez,tx,ty,tz,fov`, `view=normal|color|rough|metal|ao|shadow|irradiance|reflection|diffuse|specular|keymask`, `empty=1`, `hook=1`, `hud=0`, `off=<feature,...>`, `grade.<name>=<value>`.

## 10. Differences from the asset contract

The contract's names, modules, damage thresholds, texture channels and space are implemented as written. These points differ; the engine side wins until the lead decides:

| Contract | Engine today |
|---|---|
| Key and rim as direction and lux | Rectangles in `arena.json`: `pos, right, up, w, h, color` (radiance), light leaves along cross(right, up). `tools/bake/arena.py` writes them |
| Lightmap holds all static light | The key's direct part is left out and stored as a mask per lightmap (`keymasks`), so that fighters can shadow it |
| Two rims in the art bible | One rectangle rim; a second one has to be a `PointLight` |
| Probes float16, 15 x 5 x 5 grid | Any grid in float32, `"format": "radiance"` (default) or `"irradiance"` |
| `<arena>.json` with fog in EV and colour script | `arena.json`: `grade`, `fog`, `key`, `rim`, `points`, `probes`, `reflections`. No colour script, no `_anim_`, `_light_` or `_fx_` empties yet |
| Wear edge `t + .035`, damage per module | `t + .06`, damage per fighter from health |
| LOD1 45 000, LOD2 14 000 | Error-bound: the mannequin gives 59 000 and 24 000 |
| 8 MB per robot | Mannequin: 7.2 MB before the fight starts, 14.1 MB with all 2040² maps |
| Up to 128 bones | No limit in the engine; 86 tested |

## Signature moves with a decision

- `src/anim/sig/sig.h` is the interface of the bodies, one file per robot group beside it; `src/fx/sig.h` that of the effects, all of them in `src/fx/sig.cpp`. Both headers say what a move is given and may do.
- **A frame that stands still.** The rules stop the frame of a signature while its pose is held. `Match::frame(side, alpha)` is the frame to draw; `Match::stands(side)` says that it stands. Never add `alpha` to `bot.frame` yourself: the pose would tremble.
- **Changing sides.** `Director` turns the bodies when the rules turn the faces, lets nobody push the other one away while they cross, and predicts the way. `FightCamera` keeps the direction of a kick and of the orbit from the start of the move, so it does not swing back when the face turns.
- **Tests.** `python3 src/anim/test.py sig` plays the 36 cases of `rules/cases.h`, on both sides, in the middle and at the edge, in quarter ticks: tremble, jumps, facing. `node test/sig.mjs` makes picture sheets of a case and measures the camera. `/fight/<a>/<b>/<arena>?case=NAME&run=left-wall&shot=20` is one picture by hand; without `shot` the case plays in real time.
