# Effects

`makeEffects()` in `module.h` is picked up by `src/app/app.cpp`. `fx.cpp` decides what happens for each event and move frame of the rules (`fight2.wasm`); `draw.cpp` and `shaders/fx.wgsl` draw it. The module only reads the fight.

- A `Burst` (`draw.h`) is one emission of up to 4095 particles. The vertex shader computes every particle from the burst, its index and the clock: drag, gravity, landing on the floor, up to two bounces, rest. No simulation step, so a frame does not depend on the frame rate, and pause, time jumps and a lost device need no care.
- Smoke, dust, steam and frost use one atlas, baked on the GPU at the first frame (`shaders/fx_bake.wgsl`, 8 shapes x 8 ages, lit from six sides).
- Effects that stick to a body (jets, crescent, lens, claw cuts) are rebuilt each frame from the pose.
- `sig.cpp` draws what the ten signature moves need beyond that: charge on the body, ice on the floor, held blows, second blows. All times and lengths come from `src/gen/rules.h`. It keeps 16 floats per robot (`Cue::memory`, zero at the start of a round); the rime on the boots is `gaze.z` of the look, painted by `shaders/mesh.wgsl`.
- `moves.h` repeats the formula of the travelling signature front. `test/moves.mjs` compares it with `fight2.wasm`.

## The ladder of blows

`blowStep()` (`src/fight/state.h`) puts every attack on one of five steps; `kSteps` in `fx.cpp` says what a step shows (sparks, chips, bolts, water, haze, light, glow), and the camera takes its kick from the same step. Jab: a dry crack and water off the armour. Kick: a ring of spray. Heavy: chips, bolts, plate noise. Special: the element of the robot. Knockout: no larger flash, but water hanging in the air, plates, then the body and the floor.

- `kLooks` holds one line per robot: colour of its energy, its paint for chips, tint of its sparks, `Element` of its special. Another robot needs only that line. A colour chosen on the page (`kb_paint`) wins for chips, plates and torn-off parts.
- `ground()` holds one line per arena: dust, slab, amount, gloss, `wet` (0 = no spray, no rings), `roof` (water on the floor, but no rain on the robots) and `lit` (how much the light of a blow counts where the engine lights the blow itself).
- `spare()` keeps large flashes at least .36 s of real time apart, whatever the players do. No effect fills the picture.
- Effects run on simulation time: a picture of the same tick is the same, however many pictures were drawn before it.

## Optional: refraction

Pressure rings, heat and the Gravity Well lens bend the picture behind them. They need the resolved colour of the frame in `FrameContext`:

    wgpu::TextureView color;   // opaque picture before this pass, tone weighted: c / (1 + max(c))

If the member does not exist, these draws are left out at compile time and everything else works.

## Settings page

    kb.m._kb_fx_options(flash, warp, density)   // 0..1 each, default 1; density has a floor of .1
    kb.m._kb_fx_count(what)                     // 0 particles, 1 draws, 2 bursts

Pictures of 760 lines or less draw about half the particles and no floor mirror.

## Tests

    node src/fx/test/moves.mjs     formula against fight2.wasm
    node src/fx/test/wgsl.mjs      compiles the generated shaders in Chrome
    node src/fx/test/run.mjs       every signature and event: GPU errors, repeatability, pool
    node src/fx/test/seq.mjs OUT.png volt/ronin/testbay input=112:2,148:0,152:256 from=154 to=198 step=4
    node src/fx/test/find.mjs perfect     finds the query for a rare event
