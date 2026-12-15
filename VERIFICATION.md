# Knockbots review

## Previous release

Independent reviews used the criteria in REVIEW.md. The final review scores were 9/10 for visuals, gameplay, audio and performance under simulated load. The user accepted the M1 Max as the performance target.

## Scope of verification

- Visual review covered selection, all ten robots, all five arenas, and five close-range impact frames in Chrome. The reviewer used stills and code for motion. Impact flashes can briefly hide face details. Preview images are Chrome captures of live rendering. See preview/selection.jpg and preview/neon.jpg.
- Gameplay review included keyboard matches, guard, pause and guide, uppercut, signature attacks, KO and replay. Deterministic WebAssembly probes covered all ten special attacks and defenses. In 100 seeded bouts per setting, forward jab every 12 ticks won 82 on Easy, 21 on Normal and 8 on Hard. Repeating forward kicks remains strong against Normal.
- Audio review used a browser OfflineAudioContext render of the game mixer with a scripted cue sequence. The independent reviewer heard a mono downmix covering three arenas and measured the stereo recording at −15.3 LUFS and −0.9 dBTP. A supplementary listening pass included Earthrise and Lost Circuit plus the revised Ironworks mix and measured −15.0 LUFS and −0.7 dBTP.
- Desktop fullscreen entry and exit were exercised in Chrome. Phone tests used emulated viewports and Chrome touch events. Simultaneous crouch and guard, simultaneous forward and special, and release to neutral were verified. Physical phones and Safari were not tested.

## Performance

Chrome, WebGL 2, ANGLE Metal on Apple M1 Max. Each row covers 300 requestAnimationFrame intervals after warmup at 1440 × 900 in the scripted benchmark.

| Arena | fps | 95th percentile ms | Frames above 20 ms |
| --- | ---: | ---: | ---: |
| Neon Heights | 60.02 | 18.1 | 0 |
| Sunset Shrine | 60.00 | 18.3 | 0 |
| Ironworks | 59.99 | 18.2 | 0 |
| Earthrise | 60.00 | 17.9 | 0 |
| Lost Circuit | 60.02 | 18.2 | 0 |

An independent stress run rendered four extra multisampled color and depth targets per frame in addition to the live 1280 × 720 scene, across all five stages. It reported 60.00–60.02 fps and a 95th percentile at or below 18.3 ms. This is a workload proxy. Memory bandwidth, thermal behavior and GPU availability on a base M1 may differ.

## Adaptive rendering and high-density phone checks

With adaptive rendering enabled, the 1600 × 1000 Chrome run on M1 Max held full resolution throughout. Across five arenas, frame rates ranged from 60.00 to 60.02 fps and 95th percentile frame times ranged from 17.9 to 18.2 ms. None of the 1,500 measured intervals exceeded 20 ms.

In a separate browser test, injected 33.3 ms timing samples reduced a 1120 × 630 canvas first to 980 × 551 and then to 700 × 394. Stable 16.66 ms samples restored 1120 × 630. The displayed width stayed 1120 CSS pixels throughout. These injected timings verify the scaling response only.

Chrome mobile emulation at device pixel ratio 3 exposed overflow from the scenery. After fixing the background positioning, the document width matched the viewport in both 390 × 844 and 844 × 390 layouts. Two concurrent touch points triggered movement plus the signature attack in both orientations. Releasing both returned the input mask to zero, with no WebGL errors.

## Portable build a5157c23e32a

Chrome loaded the single HTML file's contents from the workspace. All five embedded panoramas decoded and the browser made zero HTTP resource requests. The B-key test on Apple M1 Max reported 59.99–60.02 fps at 1440 × 900 across all five stages, with no measured intervals above 20 ms. The report showed the full render size on every stage. A forced early knockout restarted combat, Escape cancelled a separate test, and a complete run restored the prior selection. Enter then started a regular fight with audio running, a successful signature input and no WebGL error.

To repeat the benchmark, open Knockbots.html, press B at fighter selection, and keep the game visible until the report appears. The renderer and build ID at the top identify the test device and version.

## Gameplay and visual revision 6006239f39c5

The gameplay reviewer scored the revised simulation 9/10. Run `node test.mjs` and `node balance.mjs` from the project root. The latter checks 220 outcomes across the roster, then runs 30,000 simulated bouts. Each cell below represents 1,000 seeded bouts and shows the percentage won by the scripted player. The scripts use known simulation state. These figures do not predict a human player's odds.

| Strategy | Easy | Normal | Hard |
|---|---:|---:|---:|
| Forward and kick every 12 ticks | 90.5 | 9.5 | 0.1 |
| Repeat sweep | 84.0 | 8.5 | 0 |
| Repeat throw | 92.5 | 37.6 | 1.6 |
| Jump and kick simultaneously | 98.4 | 34.3 | 17.9 |
| Jump then kick while airborne | 99.8 | 69.0 | 34.8 |
| Guard and punish | 79.8 | 69.6 | 68.8 |
| Adapt to spacing and attacks | 100 | 91.5 | 48.8 |

A separate Chrome check sent real keyboard events and stepped combat against fixed opponent actions. Retreat moved Volt backward, Space blocked a high kick, S + Space stopped a sweep, and L removed 20 HP through guard. W + K together and W followed by K both took 11 HP. Escape displayed the mappings in desktop, portrait and landscape layouts.

The visual reviewer rated the second pass 9/10 from captures of the ten fighters, five arenas and a victory pose. Subsequent adjustments separated idle hands, reduced Frost's glow, moved hanging foliage away from the winner and corrected portrait camera height. The game uses live angular meshes with less fine detail than the concept illustration. The earlier audio review predates the new perfect guard chime.

The research agent used [David Sirlin's discussion of viable options](https://www.sirlin.net/articles/balancing-multiplayer-games-part-2-viable-options) and [Infil's examples of long kicks and anti-airs](https://ki.infil.net/kimwu.html) to suggest counters. The CPU can duck predictable high kicks, guard repeated sweeps and punish missed attacks. A player can bait a low guard, jump an incoming throw or change the timing of an aerial approach.

Chrome reported ANGLE Metal on Apple M1 Max for build 6006239f39c5. At 1440 × 900 the five-stage benchmark measured 120.00–120.07 frames per second with p95 intervals of 9.3–9.8 ms. No interval exceeded 20 ms across 1,500 samples. The combat simulation still ticks at 60 Hz. The standalone build decoded all five panoramas offline. Mobile checks used browser emulation.

## Parallax and side-switch throws · e4fb1af2de3a

At 1440 × 900 in Chrome on M1 Max, a one-unit pan shifted the panorama, horizon and middle layer by 9, 24 and 56 CSS pixels respectively on all five stages. The benchmark measured 120.00–120.04 fps and no intervals over 20 ms. The browser test chose Onyx as Volt's opponent, started Training and froze a throw with P. Two PNG frames 510 ms apart matched exactly with audio suspended and the dialog hidden. Resuming exchanged positions and facing directions.

The test suite checks 24 throw combinations across walls, directions, either fighter and knockout outcomes. The 220 control checks and 30,000 simulated bouts also passed. Repeating throws won 41% on Normal and 9.5% on Hard. These results supersede the throw figures above.

## Damage, movement and Luna rematch · 6998f9ecdd8d

- Gameplay reviewer scored 9/10. The regression and balance suites passed, including 220 control checks and 30,000 simulated bouts. Independent review added 15,000 bouts targeting the new moves and checks for guard and limb loss.
- Visual reviewer scored 9/10 after boot overlap, HUD contrast and touch control adjustments. Review used still frames across five arenas and five action examples. Browser checks sampled both victory variants for every fighter at frames 42 and 146 with no WebGL or JavaScript errors. These samples cover rendering, not the full motion of each sequence.
- Chrome on M1 Max at 1440 × 900 measured 119.99–120.08 FPS across five arenas, with 95th percentile frame times of 9.5–10.1 ms. None of 1,500 intervals exceeded 20 ms. Combat runs at 60 Hz. Phone checks used emulated viewports. Audio retains the earlier review score and was not independently rescored for this build.
- The standalone file loaded all five embedded arena images without HTTP requests. Keyboard play and screenshot pause were tested in Chrome.

Two low-effort Luna agents each wrote a controller. A separate Fast setting was unavailable. The browser harness fed both the same fight snapshot each tick and supplied their inputs to the packaged WebAssembly simulation. I reviewed captured frames and event logs. Anubis won the first fight on time, 74 HP to 60, after prolonged blocking. Guard now strains under sustained pressure. Perfect guards reset strain and disengaging allows recovery. In the rematch Viper lost an arm and still won with 60 HP at tick 1272 (21.2 seconds). Run `node checks/duel.mjs` to reproduce the revised simulation.

## Jab reach, CPU pacing and local logs · 7cfc30af8ddc

The close jab regression covers 80 combinations of fighter, distance and direction, plus an out-of-range check. Both test.mjs and balance.mjs passed. A separate scripted player changing inputs every 15 frames won 97.4% on Easy and 41.4% on Normal over 500 matches each. Those rates describe this script only. Normal still counters repeated attacks.

Chrome stored a finished match across reload, exported JSON and reproduced the final 0–44 HP from its seed and input history. The export control fit at 390 × 844 and 1440 × 900.

## Fight presentation and sound · 971843fd738d

- On the M1 Max, a fresh Chrome page with audio enabled measured 119.97–120.03 fps at 1440 × 900 in five arenas. P95 frame intervals were 9.1–9.2 ms, with 0 of 1,500 intervals above 20 ms. An earlier run after switching mobile viewport sizes included a Sunset Shrine dip to 71.58 fps with 42 intervals above 20 ms, triggering dynamic resolution. The dip did not recur on reload.
- Emulated 390 × 844 and 844 × 390 layouts completed side-switch throws without WebGL errors. Physical phones were not tested.
- The WebAssembly suite, 30,000 strategy matches and 6,000 difficulty matches passed. A reviewer tested 600 throws before the final timing correction. Regression checks now cover both sides, the last tick of protection, the first vulnerable tick and ordinary strike damage during protection.
- Sampled recordings covered Volt versus Ronin, Echo versus Onyx and Anubis versus Brass. Visual review scored 9/10 for choreography and damage. Captures used sampled frames and cannot establish live frame pacing. A separate final training capture verified the defeated robot stayed on the floor on a throw knockout.
- Audio review covered the actual compressed Web Audio output. The reviewer listened in mono and measured the stereo mix. After removing doubled Ironworks notes, the revised training capture scored 9.1/10 with −14.8 LUFS, −1.9 dBTP and no clipped samples. The scheduler check covered more than 32 bars of each of the six scores, validating sound names and note parameters.

## Signature and roster balance

The two-controller league uses four input policies with randomized decision intervals. It swaps robot assignments for each pair of input policies and starting distance. Draws count half. Each of 45 pairings ran 2,048 times per validation seed. No match timed out. The largest observed advantage was Titan against Viper at roughly 61%. These results measure the tested policies only.

| Robot | Wins %, seed 81271 | Wins %, seed 46827 |
| --- | ---: | ---: |
| Volt | 48.42 | 49.53 |
| Ronin | 51.98 | 52.19 |
| Halo | 49.68 | 49.82 |
| Titan | 52.01 | 51.76 |
| Viper | 50.79 | 49.84 |
| Echo | 49.15 | 48.58 |
| Frost | 50.38 | 50.36 |
| Anubis | 48.43 | 49.11 |
| Brass | 50.59 | 50.46 |
| Onyx | 48.57 | 48.36 |

Run `node checks/league.mjs 1024 81271 fight.wasm --verify` and repeat with 46827. The separate `checks/signatures.mjs` tests cover high guards, ducks, headbutts, jump clearance, projectile travel, range and fighter abilities.

## 90-second combat update · 8a79de1b43e9

Two-controller simulations used the same four policies, side swaps, initial spacing and seed 46827 on each build. Run `node checks/league.mjs 1024 46827 checks/b375cfb468db.wasm` and `node checks/league.mjs 1024 46827 fight.wasm --verify`. Time measures simulation steps including hit pauses at 60 Hz. The intro and result screen are excluded.

| Build | Fights | Mean seconds | Untouched winners | Timeouts |
| --- | ---: | ---: | ---: | ---: |
| b375cfb468db | 92,160 | 12.119 | 1,456 | 0 |
| 8a79de1b43e9 | 92,160 | 18.285 | 415 | 0 |

Mean duration rose 50.9%. Overall wins ranged from Viper at 47.14% to Ronin at 52.70%. The widest matchup was Titan against Viper at about 63% to 37%. These are scripted bouts. Human fight duration and success rates will vary.

- Gameplay review scored tactical depth 9.1/10, control 9.3/10 and roster balance 9/10. All 120 pressure escapes and 29 confirmed signature follow-ups passed. On Easy, Normal and Hard, a mixed strategy won 89.6%, 85% and 28.4% respectively. The basic strategy won 64.2%, 30.4% and 0.4%. Hard still strongly penalizes predictable play.
- Visual QA rated visuals 9.1/10 and readability 9/10 on 07d1969ddb73. Damage clarity improved from 8.7 to 9.1 after the HUD and thruster fixes in 0ee38daa25da. Review used injected damage at 1920×1200, 980×600, 390×844 and 844×390. A fallen helmet can end up under landscape touch buttons.
- On 07d1969ddb73 the M1 Max performance review scored 9/10. The five-stage damage stress test ran at 110–120 fps with p95 up to 9.2 ms and two intervals over 20 ms out of 1,762. The new benchmark measures five seconds per stage after warmup. These older measurements used the original benchmark and a separate stress run.
- Impact clarity scored 9/10 on an eight-second Chromium mix. Stereo sample peak was −1.018 dBFS with no clipped samples. The listening review used a mono downmix of one arena. A KO can mask the shortest component break.
- Run `node checks/damage.mjs`, `node checks/prediction.mjs` and `node checks/online.mjs` to check the rules, local input preview, reconciliation and reconnect. These use WASM, simulated sockets and local SQLite. Live Cloudflare deployment and real WAN latency testing remain unverified.
