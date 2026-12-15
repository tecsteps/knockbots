# Knockbots

Open the standalone **[Knockbots.html](Knockbots.html)** or the source version **index.html** in a browser with WebGL 2 and WebAssembly. Solo play runs locally. Online play requires the arena service. To play from a phone, serve only the packaged file on a trusted network (`mkdir -p dist && cp Knockbots.html dist/index.html && python3 -m http.server 8000 --directory dist`) and open the server address on the phone. The game fills its browser viewport. The fullscreen button uses the browser Fullscreen API where available. Sound starts on first interaction.

## Online multiplayer

Choose **Multiplayer** and create a named guest profile. Save the private recovery code from the lobby. It grants full access to your rating and works on another device once the first session closes. Sign out removes the code from this browser. The service stores only its SHA-256 hash and cannot recover a lost code.

* **Invite a friend** creates a single-use, unlisted, unranked room. Share the link and stay connected. The guest chooses a fighter and clicks **Join friend's fight**.
* **Host ranked fight** lists the chosen fighter and arena. Anyone in the lobby can choose **Join**. The top 100 includes players who have completed public matches. Ratings start at 1200 with K = 32, a 400-point scale and zero-sum changes. Leaving after countdown forfeits. The countdown can be cancelled without a rating change.
* The host plays on the left at the start. Both players use the standard controls. Online play continues when focus changes. Escape or × offers to leave, and P is disabled.

### Arena service

Run `node package.mjs` after rebuilding combat to generate both the browser bundle and the Worker engine identifier. Run `node checks/online.mjs` with Node 22.13+ for in-memory WebSocket, SQLite and combat tests. To try the whole stack locally, use separate browser profiles with the following server.

```sh
mkdir -p dist
cp Knockbots.html dist/index.html
npx wrangler@4 dev --local --port 8793 --assets dist
```

Open http://localhost:8793 in each browser. The demo uses a workers.dev subdomain and SQLite Durable Objects. The deployment script reads the account subdomain and inserts the verified arena host into the Pages build. It requires Workers Scripts and Pages edit access. No zone route is required. Use `node tools/deploy.mjs` to publish the Worker, verify the live WebSocket upgrade and combat version, then publish Pages. The script allows six minutes for the active arena to adopt the deployment. If the Worker uploaded but the script stopped before publishing Pages, run `node tools/deploy.mjs --resume` to recheck the arena and finish Pages without restarting the Worker rollout. On deployments with the diagnostic endpoint, `/api/version` on the Worker host reports both the Worker and arena versions. If Pages already serves the matching build with this workers.dev host, `node tools/deploy.mjs --arena-only` deploys and verifies just the Worker. Add `--check` to test without deploying.

One Durable Object currently coordinates up to 100 lobby and match sockets plus 500 read-only homepage connections. Fighter select shows a live count of open ranked fights. Private rooms and active fights are excluded. This is a demo cap, not a measured capacity. Profiles and ratings persist in SQLite. Rooms live in memory and disappear on restart. The server runs one WASM instance per match at 60 ticks per second and sends ordered inputs in 30 batches per second. Browsers preview up to six ticks of local motion and reconcile each render against confirmed inputs. Hits, sounds and scores use confirmed frames. The first unexpected disconnect per player after countdown pauses the fight for up to eight seconds. Reconnecting with the same profile restores the state. Leaving deliberately, losing the connection again or exceeding the grace period forfeits the fight. Test round-trip latency and jitter from the target regions before scaling. Heavy traffic calls for separate regional match servers and a central rating service. Guest accounts cannot prevent collusion or rating farming.

## Controls

Use the arrows to choose, Tab to switch sides, Q/E for the arena, D for difficulty and Enter to fight. Choose **CPU · Opponent** above the roster and then a portrait to change the opponent. Choose **1P · Player** to change your fighter. Selecting the opponent's robot swaps the two fighters.

Select **Training** with D or the CPU button to practice against a stationary opponent. It takes damage and can be thrown, but never attacks or blocks. The normal timer and knockout rules apply.

| Action | Keyboard | Touch |
| --- | --- | --- |
| Move, jump, duck | WASD or arrows | Direction pad, including diagonals |
| Jab, kick, throw | J, K, L | Named buttons |
| Air jab / dive kick | W + J / W + K | Jump plus Jab / Kick |
| Spinning backfist | Space + J | Guard + Jab |
| Headbutt / roundhouse | Back + J / Back + K | Away plus Jab / Kick |
| Guard | Space | Guard |
| Signature | I | Special |
| Freeze the frame for screenshots / resume | P | — |
| Pause and move guide | Escape | Ⅱ |
| Rematch / return to select | Enter / Backspace at results | Menu buttons |
| Fullscreen | F | ⛶ |
| Sound | M | Music icon at selection |

Walk away from the opponent to retreat while guarding high. Hold Space to guard in place. Add down to either guard to stop sweeps. Tap Space within the last four simulation frames before contact for Perfect Guard and a faster counter. Guarding during an attack does not cancel its recovery. 

Move close and press L to throw through guard. The opponent lands behind you and both fighters turn around. Jump to escape a grab. After standing back up, you have 20 simulation ticks (about a third of a second) of throw protection. Strikes can still hit during that window. Press W and K together to dive, or jump first and press K near the apex to change the timing. Duck to evade high strikes. Use S + K to trip a grounded opponent. The sweep ducks under high strikes on frames 8–17. An early jab, jump or low block beats it. Use S + forward + J to uppercut a jump. A connecting jab can chain into another jab or kick. Catch an opponent recovering from an attack for five extra damage. Interrupt startup for two extra damage. Equal priority simultaneous strikes clash. Confirm a hit and press I during recovery to start a signature early. Volt, Halo, Echo and Brass use a jab, Ronin, Viper and Anubis a low jab, Titan a kick, and Frost and Onyx an uppercut.

Each fighter starts with 150 HP. Each fight lasts at most 90 combat seconds. Hit pauses briefly stop the combat clock.

Back is left while facing right and right after switching sides. Hold Guard and tap Jab to spin into a high backfist. It can be blocked or ducked and leaves an opening on a miss. Back + J winds up a short headbutt. Guard or duck to avoid it. Back + K starts a spinning roundhouse, including after a connected jab. You can tap the combination during the last eight frames of recovery or press Back within three frames of K. A regular kick starts in 12 frames. The roundhouse takes 17 frames and steps forward during the turn, reaching about 20% farther. A late jab can interrupt it up close. Repeated jabs alternate hands. Consecutive attacks vary their strike paths.

When caught in a jab chain, hold Guard (Space) or walk back during the hits. After two light hits you can defend before the third. Duck to avoid a high jab, or use Down + Guard against a sweep. After blocking a close kick, release Guard and tap Jab during recovery. Holding Guard while pressing Jab starts the slower spinning backfist.

Blocking consecutive hits pushes a grounded attacker away, including at the wall. Sustained blocks build pressure. Volt’s guard breaks after four heavy or six light strikes. Guard strength varies by fighter and Boiler Punch and Aftershock deal extra guard damage. Release guard and stop retreating to recover, or time a perfect block to reset pressure.

## Damage

Unblocked straight strikes damage the lead arm. Regular kicks and backfists damage the rear arm. Roundhouses, headbutts, uppercuts and elevated aerial strikes can knock the head off a standing opponent at 32 head wear. Losing the head disables headbutts and signatures. Each arm breaks at 28 wear points. Each fighter converts incoming damage into wear at a different rate. Once one breaks, arm hits transfer to the other. A single arm can punch but cannot throw. Without arms, use Back + J for a headbutt, kicks or guard. The touch Jab button becomes Headbutt. Arm-dependent signatures are disabled.

Sweeps hit the lead leg. Low punches and throws hit the rear leg. Each leg detaches at 32 wear and further damage transfers to the remaining leg. Losing one leg prevents sweeps and reduces kick power and reach. Losing both disables kicks and jumps, lowers the body beneath high strikes and leaves emergency thrusters for movement. Losing all four limbs and the head shuts the robot down. At 26 wear points the shin armor comes off, walking and jumping weaken, and Back + K falls back to a normal kick. Viper and Echo lose their leg-based signatures. Crossed-out controls indicate unavailable moves. Rematch repairs everything.

## Fighters

Press **I** on the ground or tap **Special**. The HUD shows the action when ready, then the recharge time. Recharges take about three to four seconds of combat time. A hit can interrupt a signature. Block a traveling crescent or ice lance, low-block the shockwave, or time a jump to clear any of the three.

Fighters differ in walking speed, limb durability and guard strength. Arm and leg protection can differ. The fighters have equal starting health.

| Fighter | Strength and tradeoff | Signature |
| --- | --- | --- |
| Volt | Each clean jab or low jab restores 26 recharge frames. Average armor. | Circuit Breaker rushes into punching range. |
| Ronin | A perfect guard restores 90 frames. Standard guard and arm protection. | Crimson Arc sends a crescent across the arena. |
| Halo | Steer a jump before attacking. High air damage, fragile armor. | Ascension launches an opponent upward. |
| Titan | Heavy throws, armored legs and strong guard. Slowest walk. | Aftershock sends a low shockwave along the floor. |
| Viper | Fastest walk, weak guard and fragile limbs. | Sidewinder slides under high strikes and hits low. |
| Echo | Jump twice to reverse direction. Reinforced legs, vulnerable arms. | Rebound flips into a somersault kick. |
| Frost | Reinforced guard and short recharge. Slow footwork. | Cold Snap launches an ice lance that slows movement and weakens jumps for nearly two seconds. |
| Anubis | Strong throws and mobile footwork. Light limb protection. | Gravity Well pulls the opponent close and delays an ongoing recharge by up to 55 frames. |
| Brass | Strongest arm plates and heavy jabs. Vulnerable legs. | Boiler Punch puts 2.5 times the usual heavy pressure on guard. |
| Onyx | Strong uppercut, fragile armor. | Rift Claw leaps forward and launches. Landing it at 35 HP or less restores 5 HP. |


## Build and verification

Run `node checks/damage.mjs` for component loss, move limits, clashes, counters and timer checks. Run `node checks/signatures.mjs` to check signature effects and headbutts. Run `node checks/league.mjs 1024 46827 fight.wasm --verify` to test 92,160 two-controller matches across all 45 pairings. Each robot must score 47–53% overall and 35–65% in every matchup. These are automated play styles and cannot establish perfect balance for human players.

Run `./build.sh` with Clang's wasm32 target and either wasm-ld or Rust's rust-lld. Then run `node test.mjs` and `node balance.mjs` for the deterministic controls and strategy tests. Run `node package.mjs` to refresh the portable HTML after changing the game, assets or WebAssembly. The shipped binary.js embeds the same fight.wasm bytes for offline use. The C++ simulation runs at a fixed 60 Hz. The browser handles input, Web Audio synthesis, WebGL 2 instancing, shaders and pose interpolation. No third-party game engine or CDN is used. Two pixel-art scenery layers scroll at different speeds between the panoramas and the 3D arenas. The five PNG panoramas and the roster concept were generated with imagegen. All character geometry is rendered live.

The backquote key toggles the frame counter and current 3D rendering resolution. During a fight, repeated slow frames reduce the canvas resolution in 12.5% steps down to 62.5% of its initial dimensions. Stable performance gradually restores detail. The HUD, touch targets and simulation rate stay unchanged. See REVIEW.md for review criteria.

Press **B** at fighter selection to run the performance test in either version. Escape cancels the test. Alternatively, open `index.html?benchmark` and click **Benchmark**. Keep the tab visible. The test drives five bouts with all ten fighters, discards the first 20 frames of each stage, and displays frame rate, 95th percentile frame time, slow frames, contact counts and every render size used in each arena. Click the report to dismiss it.

### Reviewing fights

Fighter Select → ↓ LOG exports the last 20 solo fights as JSON. Game inputs, CPU seed, attacks, damage and outcomes stay in this browser. The web demo clears history on reload or tab close. The offline file retains it in browser storage when available. No upload happens automatically. A tick is 1/60 second, side 0 is the player and side 1 is the CPU. Input values are game button masks from fight.cpp.

Use `node checks/replay.mjs knockbots-fights.json` with the matching build to verify final health and damage and list player jabs.

## Website and license

[MIT License](LICENSE) © 2026 Tecsteps GmbH. Fighter Select links to the imprint, privacy notice and terms. Direct links use `#imprint`, `#privacy` and `#terms`.

Keep the repository root private when serving the game locally. Only the standalone HTML belongs on the public server. Never include a local .env file in Git or a web directory.

For Cloudflare Pages, use Node 22 or later. Set CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN in the local .env file. Run `node package.mjs`, then `node tools/deploy.mjs --check` to check the Pages project and live arena. Run `node tools/deploy.mjs` to publish the packaged game and verify the build identifier on knockbots.com.

## Combat reference

The [IKEMEN GO engine](https://github.com/ikemen-engine/Ikemen-GO) separates hit properties from the defender’s reaction. The reference download stays outside this repository. Knockbots uses its own C++ implementation and 3D poses. No upstream code or assets are bundled.

* [Character resolution](https://github.com/ikemen-engine/Ikemen-GO/blob/develop/src/char.go) uses collision boxes and state flags along with move-specific guard and fall data. Knockbots keeps its horizontal reach and vertical clearance tests, with move data selecting high, mid or low contact and a separate trip reaction. A low attack need not cause a fall.
* [Common states](https://github.com/ikemen-engine/Ikemen-GO/blob/develop/data/common1.cns.zss) separate trip impact, flight, floor and protected rise (5070, 5071, 5110, 5120). Knockbots uses one 36-tick reaction with a 16-tick arc, 6 grounded ticks and 14 rising ticks. The defender can act immediately afterward with three ticks of strike protection and twelve of throw protection.
* [Command handling](https://github.com/ikemen-engine/Ikemen-GO/blob/develop/src/input.go) treats hit pause separately from input expiry. Knockbots queues inputs during hitstop. The final eight recovery ticks accept buffered actions so players can jump on wake-up. The server and both browsers use the same fixed-step simulation.

Run `node checks/footwork.mjs` to test spacing, interruption, sweep timing and recovery with both facings across the roster.
