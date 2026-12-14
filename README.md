# Knockbots

Open the standalone **[Knockbots.html](Knockbots.html)** or the source version **index.html** in a browser with WebGL 2 and WebAssembly. Everything runs locally. To play from a phone, serve only the packaged file on a trusted network (`mkdir -p dist && cp Knockbots.html dist/index.html && python3 -m http.server 8000 --directory dist`) and open the server address on the phone. The game fills its browser viewport. The fullscreen button uses the browser Fullscreen API where available. Sound starts on first interaction.

## Controls

Use the arrows to choose, Tab to switch sides, Q/E for the arena, D for difficulty and Enter to fight. Choose **CPU · Opponent** above the roster and then a portrait to change the opponent. Choose **1P · Player** to change your fighter. Selecting the opponent's robot swaps the two fighters.

Select **Training** with D or the CPU button to practice against a stationary opponent. It takes damage and can be thrown, but never attacks or blocks. The normal timer and knockout rules apply.

| Action | Keyboard | Touch |
| --- | --- | --- |
| Move, jump, duck | WASD or arrows | Direction pad, including diagonals |
| Jab, kick, throw | J, K, L | Named buttons |
| Air jab / dive kick | W + J / W + K | Jump plus Jab / Kick |
| Slip cross / roundhouse | Back + J / Back + K | Away plus Jab / Kick |
| Guard | Space | Guard |
| Signature | I | Special |
| Freeze the frame for screenshots / resume | P | — |
| Pause and move guide | Escape | Ⅱ |
| Rematch / return to select | Enter / Backspace at results | Menu buttons |
| Fullscreen | F | ⛶ |
| Sound | M | Music icon at selection |

Walk away from the opponent to retreat while guarding high. Hold Space to guard in place. Add down to either guard to stop sweeps. Tap Space within the last four simulation frames before contact for Perfect Guard and a faster counter. Guarding during an attack does not cancel its recovery. 

Move close and press L to throw through guard. The opponent lands behind you and both fighters turn around. Jump to escape a grab. Press W and K together to dive, or jump first and press K near the apex to change the timing. Duck to evade high strikes. Use S + K to sweep a ducking opponent or S + forward + J to uppercut a jump. A connecting jab can chain into another jab or kick. Catch an opponent recovering from an attack for three extra damage. 

Each fight lasts at most 60 combat seconds. Hit pauses briefly stop the combat clock.

Back is left while facing right and right after switching sides. The slip cross steps away before lunging in. The spinning roundhouse has longer reach but slower startup. Repeated jabs alternate hands. Consecutive attacks vary their strike paths.

Sustained blocks build pressure. After four heavy or six light strikes, an uninterrupted guard breaks. Release guard and stop retreating to recover, or time a perfect block to reset pressure.

## Damage

Unblocked straight strikes damage the lead arm. High kicks, roundhouses, dive kicks and uppercuts damage the rear arm. Each arm breaks at 28 cumulative damage. Once one breaks, arm hits transfer to the other. A single arm can punch but cannot throw. Without arms, use kicks and guard. Arm-dependent signatures are disabled.

Low hits and throws damage the leg assemblies. At 26 damage the shin armor comes off, walking and jumping weaken, and Back + K falls back to a normal kick. Viper and Echo lose their leg-based signatures. Crossed-out controls indicate unavailable moves. Rematch repairs everything.

## Fighters

| Fighter | Strength | Signature |
| --- | --- | --- |
| Volt | Close boxing and jab chains | Circuit Breaker rush |
| Ronin | Sweeps and footwork | Crimson Arc long strike |
| Halo | High jumps and aerial damage | Ascension rising launch |
| Titan | Heavy throws | Aftershock ground quake |
| Viper | Fastest walk and low jabs | Sidewinder low slide |
| Echo | Fast jumping kicks | Rebound somersault |
| Frost | Strong uppercut | Cold Snap extended stun |
| Anubis | Throws and positioning | Gravity Well pull |
| Brass | Heavy jab | Boiler Punch slow high damage |
| Onyx | Launching uppercut | Rift Claw lunging launcher |

Signatures recharge after 245 simulation ticks. The diamond next to the move name means ready. At 65 HP the jump impulse drops by 15%. At 35 HP walk speed falls by 19% and the emergency uppercut gains six damage. A rematch restores both fighters.

## Build and verification

Run `./build.sh` with Clang's wasm32 target and either wasm-ld or Rust's rust-lld. Then run `node test.mjs` and `node balance.mjs` for the deterministic controls and strategy tests. Run `node package.mjs` to refresh the portable HTML after changing the game, assets or WebAssembly. The shipped binary.js embeds the same fight.wasm bytes for offline use. The C++ simulation runs at a fixed 60 Hz. The browser handles input, Web Audio synthesis, WebGL 2 instancing, shaders and pose interpolation. No third-party game engine or CDN is used. Two pixel-art scenery layers scroll at different speeds between the panoramas and the 3D arenas. The five PNG panoramas and the roster concept were generated with imagegen. All character geometry is rendered live.

The backquote key toggles the frame counter and current 3D rendering resolution. During a fight, repeated slow frames reduce the canvas resolution in 12.5% steps down to 62.5% of its initial dimensions. Stable performance gradually restores detail. The HUD, touch targets and simulation rate stay unchanged. See REVIEW.md for review criteria.

Press **B** at fighter selection to run the performance test in either version. Escape cancels the test. Alternatively, open `index.html?benchmark` and click **Benchmark**. Keep the tab visible. The test drives five bouts with all ten fighters, discards the first 20 frames of each stage, and displays frame rate, 95th percentile frame time, slow frames, contact counts and every render size used in each arena. Click the report to dismiss it.

### Reviewing fights

Fighter Select → ↓ LOG exports the last 20 fights as JSON. Game inputs, CPU seed, attacks, damage and outcomes stay in this browser. The web demo clears history on reload or tab close. The offline file retains it in browser storage when available. No upload happens automatically. A tick is 1/60 second, side 0 is the player and side 1 is the CPU. Input values are game button masks from fight.cpp.

Use `node checks/replay.mjs knockbots-fights.json` with the matching build to verify final health and damage and list player jabs.

## Website and license

[MIT License](LICENSE) © 2026 Tecsteps GmbH. Fighter Select links to the imprint, privacy notice and terms. Direct links use `#imprint`, `#privacy` and `#terms`.

Keep the repository root private when serving the game locally. Only the standalone HTML belongs on the public server. Never include a local .env file in Git or a web directory.

For Cloudflare Pages, use Node 22 or later. Set CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN in the local .env file. Run `node package.mjs`, then `node tools/deploy.mjs --check` to identify the existing Pages project by domain. Run `node tools/deploy.mjs` to publish the packaged game and verify the build identifier on knockbots.com.
