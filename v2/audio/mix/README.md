# Final mix

Joins the four sound tracks (`../design/machines`, `impacts`, `world`, `music`) into the folder the game loads: `dist/`. The tracks stay as they were; every change is a line in `mix.mjs` with its reason. How the engine calls the sound: `../runtime/README.md`.

| Step | Command (from `v2/audio`) |
|---|---|
| Make the mix's own clips | `$PY mix/tools/make_clips.py`, `make_hits.py [family]`, `make_robots.py [robot]`, `make_blackout.py`, `make_life.py`, `make_victory.py [robot]`, `make_signatures.py [robot]` (Python with numpy, scipy, soundfile) |
| Build `dist/` | `node mix/tools/build.mjs` (stops if a first fight costs more than 4096 KB) |
| Check it | `node --test mix/tools/shipped.test.mjs` |
| Licences, `CREDITS.md` | `python3 mix/tools/licences.py --write` (exit 1 if a shipped file has a fault) |
| Do arena sounds come with their picture? | `URL=http://127.0.0.1:PORT node mix/tools/life_check.mjs ironworks:80 sunset_shrine:95` (a packed copy; arena:seconds) |
| Is every beat of a victory move heard? Does Volt speak after it? | `URL=http://127.0.0.1:PORT [LOSER=volt] [OUT=folder for wavs] node mix/tools/victory_check.mjs volt brass:whistle,valves` |
| Render the five fights | `node mix/tools/render.mjs OUT --v1 --stems --dry` (`--fights DIR` for others) |
| Render the signature moves, and see the tick of every sound | `node mix/tools/signatures_render.mjs OUT [case ...] --quiet` (cases: `engine/rules/cases.h`) |
| Measure them | `python3 -I mix/tools/measure.py OUT --json FILE` |
| Browser engines | `node mix/tools/engines.mjs chrome firefox webkit` |

- `fights/*.json`: robots, arena, seed. The keys come from two seeded players, so the same `fight2.wasm` plays the same fight every time. `find-fights.mjs` searches for others.
- `clips/`: made from recordings of `../library`, sources beside them. `make_clips.py`: single tones taken out of blows (`sources.json`, `replaces.json`). `make_hits.py`: hit, block and perfect guard, and each robot's body (`hit.json`). `make_robots.py`: steps, joints, drives and failing drives (`bot.json`). `make_blackout.py`: the arena Blackout and the time-up whistle (`blackout.json`).
- `music/`: Ironworks and Earthrise without one recording whose licence did not hold, see `music/README.txt`.
- `dist/` and `content/` are results; do not edit them.

What moves in an arena is heard when it moves: the `life` blocks in `mix.mjs`, played by `../runtime/life.js`. Offline renders have no picture, so these sounds are missing there: judge arenas with `ui/tool/record.mjs`.

The decisions of the ten signature moves are in `signatures.mjs`: one slot `sig_...` per robot, so each sound travels in his own pack. Lengths that depend on the rules are read from `../runtime/rules.js`: after new values run `make_signatures.py`, then the build.

What happens around a signature is in `alone()` in the same file, called last in `mix.mjs`: one tail of its own per robot, and the common scrap stays out. For 27 ticks after a signature has touched, the director hands `tail: 1` to every sound; break, `loose` and buckle layers with `when: { tail: [null, 0.5] }` are silent then. A new common scrap layer needs that condition too (`shipped.test.mjs` checks it).

What the winner does (`docs/VICTORY.md`) is heard on the beats of its move: the block "What the winner is heard doing" in `mix.mjs`, played by `../runtime/victory.js`. The build puts these definitions and clips into `packs/victory-<robot>.*`; they are loaded three seconds into the fight, so they do not count for the first download.
