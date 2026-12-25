# Impacts and damage

Sounds for every blow, guard, throw, floor, stage edge, loss of a part, knock-out and signature attack. All clips are cut and mixed by script from CC0 recordings in `../../library` and `sources/`. Nothing here uses an oscillator. The one calculated sound source is `plate()`: bending modes of a real steel, bronze, alloy or iron plate, struck by a recording.

| Path | Content |
|---|---|
| `content/` | definitions and clips in the format of `../../runtime` |
| `dist/` | the same, encoded and packed (Opus), impacts only |
| `sources/` | extra CC0 recordings from FSD50K (crockery, polymer, mud, wet ground, stone, anvils) with licence evidence; `x/...` in the recipes. `pages.json`: what each Freesound page itself says |
| `sources.json` | for each clip its recordings; for each recording page, author, licence, hash |
| `runtime/` | `wall.js` the rule for the "wall" event, for the test |
| `tools/` | `recipes.py` shared clips, `armour.py` what each machine answers and what comes loose, `floors.py` surfaces and stage edges, `signatures.py`, `defs.py` levels, layers, events |
| `review/` | `<scene>__v2.wav`, `__v1.wav` (same moment, v1's audio.js), `__recording.wav`, spectrogram sheets, `metrics.json`, `takes.json`; `fight_*` thirty seconds of fight with impacts, machines and world (no music), stage edge included |

## Licences

`kit.py` refuses a recording unless its metadata says CC0 and, for Freesound, its page is listed as CC0 in `sources/pages.json`. The FSD50K metadata is a snapshot: some authors have since changed their page to CC BY-NC or deleted it, and those recordings are out. No script here reads the pages of Freesound; a person has to open the page of a new recording and add the entry.

## Build

```
PY=<python with numpy scipy soundfile matplotlib> tools/make.sh <scratch dir>       # everything
PY=... tools/make.sh <scratch dir> pack render                                      # single steps: clips check pack render bench
$PY tools/build.py <dir> robots/volt                                                # only the clips that start with this name
$PY tools/check.py content/clips                                                    # limits every clip must keep, exit 1 when one is broken
$PY tools/heard.py <scratch dir>/rend                                               # the same separation test on finished hits and slams
node --test runtime/wall.test.mjs                                                   # stage edge with the real fight.wasm
```

Clips are deterministic: each take has a random generator seeded by its name. A take that shares a recognisable stretch with an earlier take of its family is drawn again with other numbers and another size, up to six times.

## Layers of a blow

`@other.armour` leads: the plate of the machine that is hit, or `frame` once the armour is gone. No recording serves two machines there, and the material must be audible from the first millisecond, so the steel fist in front of it is quieter the less the machine resembles a steel plate (`FRONT` in `defs.py`). `impact.contact` is a fist (one hard edge) or a kick (heel, then the ball of the foot, grit, a push below 250 Hz). `impact.weight` starts at energy .45; its pitch and level follow the mass of the struck machine. A block is two forearm plates knocking together, then a valve that lets pressure go. Headbutt, backfist, uppercut, sweep and dive kick add their own `move.*` sound. `@other.loose` drops zero to three small parts of the struck machine at random moments. On a floor the surface leads and `@self.body` adds the armour of the machine that fell.

Layers of one sound that use the same family draw from separate takes (`part()` in `defs.py`), because the runtime avoids repeats only within a layer.

`WANT` in `armour.py` holds the target of each machine: share of energy under 200 Hz, spectral centre, decay. They were set from mass and plate thickness and are checked, they are not measurements of a real robot.

## Joining the tracks

The runtime plays only the most specific entry of `events.json`. `attack.signature` here would silence a drive burst that another track puts on `attack`. `tools/merge.py OUT CONTENT...` joins the folders and gives each event the sounds of every track.

A machine that is knocked against the edge of the stage is the event "wall". The runtime's Director reports it itself; nothing has to be added from outside.

`signatures.py` holds the wind-up times (`LEAD`) and travel times (`TRAVEL`) of the signatures in seconds at 30 ticks per second. If the game speed or the startup frames change, change them and rebuild.
