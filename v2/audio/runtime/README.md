# Audio runtime

Plays recorded sounds for Knockbots 2 from JSON definitions. It reads the 87 words of the rules (`engine/web/gen/fight2.wasm`; damage and timing come from `rules.js`, which `engine/rules/build.sh` writes) after each confirmed tick and never writes them. Native Web Audio nodes; the only AudioWorklet is the limiter, with a compressor as fallback. No dependencies, no build step, no cross-origin isolation.

**Game speed.** The fight runs at half speed: 30 engine ticks per second (`SPEED` and `TICK` in `core.js`). Frame numbers do not change, but one frame lasts 33.3 ms: a jab contacts after 167 ms, a roundhouse after 567 ms. `lead` is real seconds.

| File | Job |
|---|---|
| `index.js` | `GameAudio`: everything the page calls |
| `director.js` | state to events and parameters (no Web Audio) |
| `content.js` | definition format, checks, which clip goes into which download |
| `life.js` | named movements of an arena (engine event `kb-life`) to sounds, on the engine's clock |
| `victory.js` | the beats of the winner's move (engine event `kb-victory`) to sounds; bends the robot's own loops meanwhile |
| `voices.js`, `layers.js`, `music.js` | one-shots; loops, grains, scatter; streamed music segments |
| `mixer.js`, `space.js`, `limiter.js` | buses, ducking, states, reverb; pan and distance; limiter |
| `bank.js` | download, decode, seamless loops |
| `tools/pack.mjs` | content folder to download packs |

## For sound designers

### Folder

```
content/
  mix.json  events.json  clips.json (optional)
  sounds/*.json          all files are merged; the file name does not matter
  robots/default.json    fallback for every robot;  robots/<name>.json only what differs
  arenas/default.json    arenas/<name>.json
  music/<track>.json
  clips/**/*.wav|flac    clip id = path without extension: "impacts/plate_heavy_01"
```

`../test/content` is a complete example with every slot filled. Copy it, then replace its `neutral/...` clips: those are noise bursts for measuring, not sounds.

### Work loop

```
node runtime/tools/pack.mjs <content> <out> --check          # mistakes only
node runtime/tools/pack.mjs <content> <out> [--clips <dir>]  # encode, pack, size report, 4 MB limit
node test/audition.mjs --content <out> impact.body --param mass=900 --tag material=ceramic
node test/bench.mjs --content <out> --fight fights/brawl.json --spectrogram --stems
```

`audition` renders one sound at four energies, dry or in an arena (`--arena`), and prints onset, attack, peak, loudest 50 ms, crest, decay, centroid and low-frequency share. `bench` renders a whole fight.

### Levels

The packer matches the loudest 50 ms of every clip to -18 dBFS RMS, so `"gain": 0` means the same loudness for every take. Set levels in the definitions, not in the files. `clips.json` changes this per path, later patterns win:

```json
{ "loops/*": { "trim": false }, "ambience/*": { "channels": 2, "kbps": 80, "level": -24 }, "ir/*": { "level": false, "trim": false } }
```

Default 64 kbit/s Opus per mono channel. Files may be any rate; they are played at 48 kHz.

### A sound

```json
"impact.body": {
  "bus": "impacts",              // machines | impacts | ambience | music | ui
  "priority": 90,                // 0..100. When voices run out the lowest goes first
  "max": 3,                      // how many of this sound at once; the oldest fades
  "cooldown": 0.05,              // seconds in which it cannot start again
  "at": "event",                 // event | self (robot) | wave (signature front) | center
  "follow": false,               // pan moves with the robot or wave
  "until": "contact",            // "action": fades when the robot does something else; "contact": also on a hit
  "fadeOut": 0.05,
  "duck": [{ "bus": "music", "db": -7, "attack": 0.005, "hold": 0.14, "release": 0.35 }],
  "layers": [{
    "clips": { "ceramic": ["a", "b", "c"], "*": ["d", "e", "f", "g"] },   // or just a list
    "choose": "material",        // tag that selects the list
    "align": "hit",
    "gain": -2, "gainRange": [-1, 1],         // dB, dB
    "pitch": 0, "pitchRange": [-1, 1],        // semitones
    "by": { "gain":  { "param": "energy", "curve": [[0.15, -6], [1.1, 2]] },
            "pitch": { "param": "mass", "curve": [[180, 3], [420, 0], [900, -5]] } },
    "delay": 0, "delayRange": [0, 0.02],      // seconds, sample accurate
    "start": 0, "length": 0.4, "fadeIn": 0, "fadeOut": 0.05,   // part of the clip
    "lowpass": 9000, "highpass": 60, "wet": 1.4, "pan": 0,
    "when": { "energy": [0.6, null], "zone": ["head", "body"] }, "chance": 0.7
  }]
}
```

- **Takes.** Each list is shuffled; no take repeats back to back, and sounds that share takes do not play the same one within 6 s while another is left. Use 3 or more for impacts and steps.
- **`by`** targets `gain`, `pitch`, `lowpass`, `highpass`, `delay`. Several modulators in a list add up; cutoffs take the strictest.
- **`align: "hit"`** starts at the strike, skipping noise before it. Use it on the main layer of every contact. **`align: "active"`** puts the loudest moment of the take on the first active frame of the attack. Use it for whooshes and drive bursts on `attack` events.
- **`wet`** scales the reverb send. 0 is dry.
- JSON has no comments (the ones above are for this page). Sounds, layers, loops, mix states, robots and arenas may have a `"note"`.

### Events

`events.json` maps event names to sound lists. A name falls back by its dots: `hit.signature.volt`, then `hit.signature`, then `hit`. Only the most specific entry plays.

`"@self.step"` plays what the acting robot put into its slot `step`, `"@other.ring"` the opponent's, `"@arena.x"` the arena's. Slots live in `robots/<name>.json`: `"slots": { "step": "titan.step" }`. A missing slot uses `default.json`; `null` means silence.

| Event | When | Side |
|---|---|---|
| `round.ready`, `intro`, `round.fight` | intro starts; each robot as the camera shows it; first tick | none, robot, none |
| `attack.<move>` | wind-up starts. Moves: `jab boot throw low sweep dive upper airjab roundhouse headbutt backfist signature.<robot>` | attacker |
| `swing.<move>` | first active frame, hit or not | attacker |
| `miss.<move>` | attack ended without contact | attacker |
| `hit.<move>`, `block.<move>`, `parry.<move>`, `clash` | contact | attacker (`@other` = victim) |
| `feedback.punish` `.antiair` `.guardbreak` `.counter` | together with the hit | attacker |
| `break.<part>` | `pauldron_L pauldron_R arm_L arm_R shin head leg_L leg_R` torn off | owner |
| `debris` | loose part lands | owner |
| `step`, `step.push` | footfall; push-off at the start of a ground attack | robot |
| `jump`, `jump.double`, `land`, `land.hurt` | | robot |
| `land.knee`, `touch`, `touch.body`, `getup` | what meets the floor when somebody lands hard, falls or gets up: moments and strength from `falls.js`, made by `../moves/tools/contacts.sh` out of the engine's clips and bodies. Run it again when they change. `getup`: the heavy ones heave themselves off the knee | robot; tag `part` |
| `duck`, `rise`, `guard` | posture changes | robot |
| `throw.lift`, `throw.drop`, `slam.throw`, `slam.trip` | lift and drop: thrower; slam: the one who falls | |
| `wall` | knocked against the stage edge, once per blow, never against the standing one | who is pushed |
| `damage.servos`, `damage.critical` | under 97.5 and 52.5 of 150 health | robot |
| `sig.<name>` | what the player decides in a signature move, and what is stored or lies on the floor: list with parameters in `sig.js`, sounds in `../mix/signatures.mjs` | who does it |
| `hit.` and `block.signature.titan.fists`, `.anubis.push`, `.anubis.pull`, `.onyx.second`, `hit.upper.finale`, `hit.dive.encore` | the variant that touched | attacker |
| `swing.signature.titan.fists`, `.close` | the fists meet the other one; stay short of him. No wave runs | Titan |
| `signature.ready`, `chill` | cooldown over; slowed by FROST | robot |
| `ko`, `ko.fall`, `timeup` (`.draw`) | last hit; body meets the floor; clock | loser |
| `clock` | each of the last 10 seconds | none |
| `result.win` `.lose` `.draw`, `pose.win` | 25 ticks after the end; winner starts his pose | |
| `ui.<name>` | whatever the page sends: `move confirm back ...` | none |

**Tags** for `choose` and `when`: `material` (struck zone of the victim), `striker` (fist, foot or head of the attacker), `floor`, `foot`, `zone` (`head body legs`), `move`, `limb`, `robot`, `other`, `part`, `limp` (`yes no`). Material names are free; robots declare them:

```json
{ "mass": 180, "materials": { "head": "ceramic", "body": "ceramic", "legs": "ceramic", "fist": "steel", "foot": "steel", "bare": "frame" } }
```

`bare` replaces `body` or `legs` once that armour is gone.

**Event parameters**: `energy` 0..1.2 (move damage, lost health, attacker mass), `mass` kg (attacker, or falling part), `target` kg (victim), `combo`, `load` kg (thrown robot), `lead` s until active, `step` (1.. of coil or gauge), `ticks`, `wait`, `tail` (1 for 27 ticks after a signature has touched, else 0).

**Robot parameters** (also in loops): `load arm leg torso speed height air hp damage critical wear lost guard strain charge ready chill hurt alive mass gauge held`; all 0..1 except `lost` (count) and `mass`. `gauge`: Volt's coil, Brass's pressure; `held`: how long Ronin or Anubis has held his pose.
**World parameters**: `time` (1, 0 in hit stop, 0.42 to 1 after a KO), `slow frozen distance clock low intensity over fight`, `works` (speed of the arena's timetable, 0 while it stands still after a K.O.) and the names under `life.move` of the arena.

### Continuous layers

In `robots/<name>.json` and `arenas/<name>.json` under `loops`. A robot's list replaces the default list.

```json
{ "id": "pump", "clip": "volt/pump_steady", "gain": -14, "xfade": 0.2, "attack": 0.04, "release": 0.18, "wet": 0.5,
  "by": { "gain": { "param": "load", "curve": [[0, 0], [1, 4]] }, "pitch": { "param": "load", "curve": [[0, 0], [1, 3]] } } }
{ "id": "servo", "mode": "grain", "clip": "volt/servo_runup", "position": { "param": "arm", "curve": [[0, 0], [1, 1]] }, "grain": { "size": 0.12, "overlap": 2, "jitter": 0.04 } }
{ "id": "relay", "mode": "scatter", "sound": "volt.relay", "every": { "param": "damage", "curve": [[0.6, 0], [1, 1.2]] }, "gap": 0.4 }
```

- **loop**: any steady recording of 2 s or more. The runtime lays the end over the start at the best matching place, so no loop editing is needed. Under -60 dB it stops and costs nothing.
- **grain**: a recording that goes from slow to fast; the parameter picks the place in it. This is the realistic way to drive a motor: real revolutions instead of a pitch shift.
  With `"grain": { "size": [14, 30], "fade": 2.5 }` the pieces are long passages of a bed (seconds) with an overlap of `fade`, each far from the last three places, so that no period can be recognised.
- **scatter**: a sound at random moments. `every` is a curve in events per second, or in arenas a number: average seconds between two.
- Arenas read only world parameters. `"at": [x, y, z, spread]` places a layer; without it a stereo bed stays centred. `"follow": name` moves a loop along the way of `life.move[name]`. Format of `life`: head of `life.js`.
- `slow` 0..1: how far hit stop and slow motion pull the pitch down (0.5 for robots, 0 for arenas).

### Arena

```json
{ "floor": "steel", "music": "ironworks", "loops": [], "slots": {},
  "reverb": { "ir": "ir/casting_hall", "level": -9, "tail": 0, "predelay": 25,
              "early": [{ "ms": 28, "db": -6, "pan": -0.7, "lowpass": 4500 }] } }
```

`ir` is a recorded impulse response. Without it `rt60`, `damping`, `split` shape decaying noise; that is a placeholder. The energy is normalised, so `level` is comparable between arenas. An early reflection at distance d takes d / 0.343 ms.

### Mix

`mix.json` has bus gains and reverb sends, voice limits, distance curve, `timing` (ticks until debris lands and the KO body falls), and `states`: `hitstop`, `ko`, `result`, `pause` with `db` and `lowpass` per bus. Overlapping ducks and states do not add up; the lowest wins and hands over to the next when it ends. Target: -18 LUFS integrated over a fight, true peak at most -1 dBTP. The bench prints `masterGainForTarget`.

### Music

```json
{ "gain": -4, "length": 13.714, "loopFrom": 1, "stems": { "base": ["m/a1", "m/a2"], "high": ["m/b1", "m/b2"] },
  "by": { "high": { "param": "intensity", "curve": [[0.2, -60], [0.7, 0]] } } }
```

`"result": { "win": "x_win", "lose": "x_lose", "draw": "x_draw" }` names the endings, which are tracks of their own; the calm layer follows. With each contact the runtime takes 1 to 6 kHz out of the music for a moment (`carve`).

Segments start every `length` seconds on the audio clock; a file may ring on past that. They are fetched one ahead, each as its own file.

## For the engine

```js
import { GameAudio } from '/audio/runtime/index.js'
const audio = new GameAudio({ base: '/audio/' })            // content.json and packs/ live there
const ready = audio.init().then(() => audio.prepare({ fighters: ['volt', 'ronin'], arena: 'ironworks' }))
```

Required, all in `web/app.js`:

| Where | Call |
|---|---|
| `hooks.step`, after `heap.set(g, at)` | `audio.tick(g)`; online in the same place, once per confirmed step |
| `rematch()`, after `engine.begin` | `ready.then(() => audio.begin(g))`; online `{ local: side }`, after a snapshot `{ resume: true }` |
| `loop()`, after `_kb_frame(now)` | `audio.frame({ aspect, dt, camera, frozen, slowmo, joints, life })`; all fields optional; `life`: `_kb_life_time()` |
| `pause(on)` and graphics device loss | `audio.pause(on)` |
| back to the menu | `audio.end({ music })` |
| menu input | `audio.ui('move')`, `audio.ui('confirm')`, ... |
| settings | `audio.setVolume(bus or 'master', 0..1)`, `setMuted`, `setMono`; the page stores them |

The order matters: `frame` must follow the ticks of the same picture, because it starts their sounds. Never pass predicted states to `tick`.

New exports the engine should add (until then the runtime derives these from the state):

1. `kb_audio(float* out)`, read once per picture: `eye[3] target[3] fovy` of the camera just used, `aspect`, `frozen` (`match.frozen()`), `slowmo` (0 while `freezeKO`), then per side `arm leg torso`: the largest joint speed of that group in rad/s from the final pose. Without it: v1's framing from the state, no orbit, and drive loads estimated from move timing.
2. `Module.onAudioContact(kind, side, part, x, y, z, energy, massKg, material, foot)` from C++ to `audio.contact({...})`:
   `foot` when a sole meets the floor (energy about vertical speed / 1.5 m/s) from the animator; `debris` for each floor or body contact of a torn part from the physics (energy about speed / 5 m/s, at most one per part and 60 ms). The first report of each kind switches the estimate off for that fight.
3. Server: `/audio/` with `.kba` and `.webm` as `application/octet-stream`; file names in `packs/` contain a hash and may be cached forever, `content.json` may not.

### Behaviour

- **Start.** The AudioContext is created inside the first pointer or key event. Download and decoding do not wait for it.
- **Timing.** Sounds start 4 ms after the picture's script runs; the limiter adds its `lookahead` (4 ms in the shipped mix), the device its own latency. In a burst of ticks, events older than 4 ticks stay silent.
- **Online.** Duplicate states and snapshots make no sound. Nothing is taken back, because only confirmed ticks count.
- **Hidden tab** suspends the context; what happened meanwhile is not replayed. **Pause** closes the world buses; music continues muffled, menu sounds work.
- **Device change.** The browser moves the default output itself. If the clock stands still for 1.5 s, or the context reports an error, a new context takes over with the same buffers.
- **Codec.** Opus in WebM. `decodeAudioData` takes it in Chrome 33+, Firefox 15+ and Safari 15.4+; WebGPU already needs Safari 26. A click inside `content.json` proves at start that the browser can decode, and measures the shift of its decoder, which every start time then corrects. `pack.mjs --mp3` adds a second set for browsers that fail this check; it is not needed today.
- `audio.stats()` shows context, latency, voices, missing clips, downloads and memory. `new GameAudio({ log })` receives every event and voice.
