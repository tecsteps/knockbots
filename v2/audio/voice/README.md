# Volt speaks

`lines.json` holds everything Volt says, hums and breathes on the home screen, with exact cues, and his few lines in fights (group `fight`). `clips/` holds the recordings and `clips/manifest.json` everything the player needs to know about them.

## Who he is

Volt is a heavyweight who believes he is a finished work of art, and people keep touching it. He is proud, vain and good-hearted.

- He speaks low, slowly and in short statements. A full stop is his favourite punctuation.
- The angrier he gets, the quieter and more polite he becomes. Only his stomps are loud.
- He never admits a mishap. He files a report: "Floor's wet." "That was there before."
- He talks tenderly to his own parts. His left elbow is a shy colleague.
- After a head-butt he asks whether the player is all right. That slips out; do not play it for a laugh.
- He never insults the player, never explains a joke, never laughs at his own.
- Most jokes are one flat statement. "Statement. ...Dry correction." is his favourite trick and wears out: about a dozen lines use it, please not more.

Voice direction: there is no loudspeaker in him. An air motor is his voice and valves are his consonants. He has practised speaking to humans, and he does it very correctly: every word complete, full forms ("I do not blink."), every sentence with its full stop, long pauses, dry and polite in every mood. Short forms slip out only when something has slipped: "Floor's wet." "It's loose." The motor is large and heavy: a second, slow rotor turns inside every vowel, also in a whisper, and it loses pressure while a valve speaks a consonant. Valves speak, they do not decorate: no hiss after a sentence, no tick in every pause. Not a villain, not a cartoon, not a known character, never a "robot effect".

This is the draft "All machine" (`valves` in `voices.json`, heard in `casting/valves`). Compare every change with those files: it has to stay the same person. Then ask somebody who knows nothing how big and how heavy he is, and what makes the voice.

## Playing the clips

`clips/<id>.<take>.webm` is Opus, mono, 48 kHz. Each entry of the manifest has:

| Field | Meaning |
|---|---|
| `lead` | seconds in the file before his first sound (a coupling that closes). Start the file at event + `offset` - `lead`. Lines that answer a blow have almost none |
| `length` | the voice without lead and tail; never longer than `max` in `lines.json` |
| `beats` | start of every part, counted from his first sound |
| `words` | word, start, end in the file, for gestures on a word |
| `level` | one digit (0 to 9) per 20 ms of the file, for lens and chest light |
| `sub` | subtitle; empty for pure sounds |
| `load` | `first`: load at once (together below 600 KB). `later`: stream afterwards. `fight`, `practice`, `keys`, `pick`: only there |
| `loop` | only `strain_fx`: repeats after 4.8 s without a seam |

The loudness is part of the acting: speech is at about -18 LUFS, whispers lie below and outbursts above. Do not normalise again.

## How to read a line

| Field | Meaning |
|---|---|
| `kind` | `line` = words, `sound` = grunt, breath or hum, `tune` = whistle |
| `cue` | event, optional `name` (side, part, letter action), `nth`, `min` (strength) and `each` (one part per event), plus `offset` in seconds |
| `at`, `bitEnds` | the same moment and the length of the bit, measured in the running preview |
| `max` | longest allowed length in seconds; `beats` = where parts must start inside the file |
| `needs` | what must have happened before; all entries must be true |
| `chance`, `again` | how often he bothers, and when the line may return |
| `pair`, `cutBy` | the line that belongs to it, or the event that cuts it hard |
| `sub` | subtitle where it differs from the text |

`rules` says who wins when several lines fit and how long he stays quiet. `silent` lists the moments that must stay without words. `runningJokes` shows which lines build on each other. `tunes` has the notes of his one tune: he hums it while dancing and whistles it after breaking the screen.

## On the home screen

`runtime/` is the player: it applies every rule of `lines.json` to the events of the behaviour and starts the clips on the audio clock. `runtime/README.md` says how to connect it.

All events the lines wait for exist. Two fields came with the player: `cue.min` counts only events of at least this strength, and `cue.each` puts every syllable on an event of its own (`tant_1`, six words on six stomps).

Four lines ask something of the movement:

- `fin_1`: the first punch at the screen must be the left fist.
- `col_almost`: he holds his arm next to the wall before he speaks.
- `fin_5`: the whistle rests until he has finished the sentence.
- `whistle_near`: he goes on two notes higher when the pointer comes near.

## In the practice room, on the settings page, and at his switch

| Group | Where | Rules |
|---|---|---|
| `practice` | `runtime/practice.js`, started by `ui/app/dojo/band.js` | about one event in eight, at least 14 s between two lines, never during a strike; a strike that comes first goes first |
| `keys` | `runtime/keys.js` (ids `key_`) and `ui/app/setfun/say.js` (ids `set_`) | loaded only when the settings open; the game never sends the event `settings`, `say.js` takes the `set_` lines by their ids (`ui/app/setfun/words.js`) |
| `pick` | `ui/app/pick/talk.js` | the choice page; each clip is loaded when it is about to be said |
| `power` | `power()` in `runtime/mind.js` | cuts everything; while he is off nothing is said, whatever happens; no line twice in a visit |

## The other robots

They speak in fights, on the choice page (group `pick`) and in the practice room (group `practice`), a few short lines each. A fight loads only the lines of group `fight`. `crew/lines.json` holds the words, `crew/provenance.json` who spoke them: AI-generated speech, with tool, date and description. The speech gives only words and rhythm; `crew/crew.py` and `crew/crew.json` turn it into nine different machines, none of them with Volt's chain. Onyx has no words, only fire, plate and claws (`crew/onyx.py`).

```
python crew/make.py OUT brass          cuts his takes into lines, gives them his machine (every robot but onyx)
python crew/onyx.py OUT/onyx
python crew/ship.py OUT                clips/<robot>_<line>.webm and clips/crew.json; lines that are not in OUT keep their clips
python level.py                        one loudness for all spoken lines (also after record.py ship)
```

`runtime/fight.js` decides for both corners together: at most three lines in a fight, 12 s apart, never two at once, never over the K.O. A line with `vs` is only for that opponent, one with `move` only for that victory move.

## Changing lines

Keep the ids; audio files are named after them. `takes` says how many versions a sound needs. A new line has to replace a weaker one: 200 for the home screen and 10 for fights is the limit (it was 180 before the ten newer scenes); the settings, the choice page and the practice room have their own lines.

| File | What it does |
|---|---|
| `script.txt` | how every line is acted: emotion, words, exact pauses, direction |
| `volt.json` | the numbers of the voice and of every emotion |
| `volt.py` | takes the actor's words apart and lets motor, air and valves say them |
| `sounds.py` | tune, hum, breaths and everything else without words |
| `record.py` | the steps below |
| `takes/volt/` | the chosen takes, the times of their words and `choice.json` |
| `build.py`, `voices.json`, `scenes.json`, `casting*` | the casting: four drafts, of which `valves` was chosen |

```
export KB_VOICE_HOME=/some/folder/with/8/GB
uv run --script record.py act stomp_1 --seed 2    # new takes (speech model, Apple Silicon)
uv run --script record.py hear stomp_1            # words and times
# put the best [seed, number] first in takes/volt/choice.json
uv run --script record.py finish stomp_1
uv run --script record.py check stomp_1           # is every word understood, also on a phone?
uv run --script record.py ship stomp_1            # needs ffmpeg; without ids: everything
```

`finish` without ids and `ship` rebuild everything from `takes/volt/`; no speech model is needed for that. Then `node runtime/pack.mjs`.

## Licences

The words were spoken by Qwen3-TTS VoiceDesign (Apache-2.0) from a written description, not from the voice of a person. Everything mechanical is a CC0 recording from `v2/audio/library`; `licences/recordings.json` lists each one that can be heard, with its page. Model cards and licence texts are in `licences/`.
