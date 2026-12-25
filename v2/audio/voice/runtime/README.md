# Volt's voice on the home screen and in fights

Plain JavaScript, no dependencies. `mind.js` decides what he says, `player.js` says it on the audio clock, `index.js` connects both with the page.

| File | What it does |
|---|---|
| `rules.js` | one rule for every condition (`needs`) and every silence in `lines.json` |
| `mind.js` | events in, orders out: priorities, pauses, chances, pairs, running jokes, cuts. No sound, no page, repeatable with a seed |
| `player.js` | files, the two clocks, start, cut, light and small breaths for the body |
| `subtitles.js` | what he says as text, part by part |
| `index.js` | first click, settings, memory, hidden tab |
| `page.js` | joins it with the home screen: settings of the page, "Forget it" |
| `keys.js` | what he says about the keys under Settings, Controls (event `keys`): one change, one remark, the latest wins, V before everything. Its clips (`load: "keys"`) are fetched when that page opens |
| `fight.js` | the few lines of both robots in a fight, a small player of its own; the others' lines and clips are in `clips/crew.json` |
| `pack.mjs` | `node pack.mjs` writes `clips/script.json` and `clips/credits.json`, which the page uses while it runs from the repository: run it after every change of lines or clips. `node pack.mjs <page>/voice` puts code, clips and both files into a page; `v2/ui/tool/pack.mjs` does that for the game |
| `test/` | `node --test 'test/*.test.mjs'`; `events.json` holds recorded scenes, visits and close-ups, `visits.json` ten visitors of five minutes each. `test/page.mjs` checks the joined page in Chrome (`URL=...`) |

## Use

On the home screen one line is enough (`home` = the `Home` of `alive/view.js`):

```js
import('./voice/page.js').then(m => m.connect({ home, prefs, opponent: () => last.p2 })).catch(e => console.warn('Volt has no voice today', e))
```

There is one set of sound settings, the page's own. `kb.volume('voice')` says how loud he is (0 = muted) and `kb-volume` that it has changed: Mute, All sound, Voice and key M work for him like for everything else. Here only what nobody else needs: `prefs.subs` for the subtitles and the button `data-forget`. Without the folder `voice/` the page works as before, only silent.

Anywhere else use `createVoice` of `index.js`: `voice.event` for every event of the behaviour, `voice.frame()` once per picture after his body has moved, `voice.use({ on, volume, subtitles })` (volume 0 to 1), `voice.forget()`.

`body` gets `{ level, puff, speaking, line }` in every picture. `level` runs from 0 to 1 and drives the light in the lens and the jaw; `puff` is true at the start of a part, for a small breath from the vents. `voice.speaking` is true while he talks and one second before.

## What the home screen does for him

| File | Line | Why |
|---|---|---|
| `alive/brain.js` | `cue()` also emits `soon { event, name, in }` | his voice starts up to .12 s before some movements, so he must know about them |
| `alive/brain.js` | `*listen(max)` | a scene can wait until he has finished his sentence |
| `alive/finale.js` | `listen` before the last wind-up and in the whistling; the full wind-up lasts 2.3 s, with `soon`; .8 s before the first whistled note | "Fine." ends, then nothing but motor, then the yell, which the glass cuts |
| `alive/burst.js` | the dark lasts until .3 s after his last word, 3 s at most | "Nobody move." is said in the dark |
| `alive/duel.js` | `listen` before the deep breath and after the coughs | "I had planned for one fewer." and "I was breathing." have time |
| `alive/view.js` | `event('leave')`, `mouth()` once per picture, `voice({ level, puff })` | he stops with the page, and lens, jaw and plates speak with him |
| `main.js` | the line above, Subtitles and "Forget it" under Settings, Sound, and `createFightVoice` | |

When a scene is built: use `this.cue(time, () => this.emit('name', { name: 'text' }))` with the names written out, because the announcement reads them from the source. An event sent directly works as well, only its sound cannot start early.

## Scenes

The ten newer scenes send `beatNow { name, scene }` at the moments that are made for a sentence; `throw` has events of its own (suggestions in `v2/ui/src/throw/VOICE.md`). Nothing recorded yet: `tearOff`, `cover`, `idea`, `sheepish`, `proud` and `caught:*` in `throw`; `hold`, `where`, `you`, `right`, `start`, `bored`, `ready`, `mine`, `strong`, `one`, `two`, `casual`, `proud`, `low` in the others; `watching`, `late`, `asleep`, `doubleTake`, `blink`, `away`, `nod`.

## In fights

`fight.js` listens to events with `source: 'fight'`; `voice.event` ignores them. One of the two robots in the ring speaks: before the bell (never two fights running, only with the intro), after a heavy blow (once), when he loses an arm or a leg, and in the winner's show, .3 s after the last beat that leaves room for a sentence (`plan()`; the pose held after the scene's own seconds breathes and ticks on: a beat up to strength .4 there may lie under the sentence, a stronger one may not; never in `bow` and `goodside`; he waits for the beat itself, so a slow picture does not matter). At most three lines, 12 s apart; the K.O. cuts him off and nothing is said until then. `RULES` holds the numbers. The sound goes through the mixer of the fight, so limiter, mute and "All sound" hold for him too, and `fight.sound.speaking(true)` takes the music back by 6 dB. Pause and leaving stop him. The line before the bell is 3 dB quieter (`close`), because nothing else is loud yet.

A line without a recording does not exist: `pack.mjs` leaves it out of `script.json`, and `fight.js` and `player.js` skip it. So a new line may be written into `lines.json` first and recorded later.

## Being shoved

Shoves lead to his best scenes, so two groups are exempt (`rules.js`): in `ANSWERS` the first sentence of the scene is said even in a hail of clicks, and in `HOLDS` (tantrum, spinner, swat, colour, flight, throw, the walk to the glass) a shove gets its grunt or nothing and does not cut his sentence. As soon as he stands at the glass and answers every click, the usual rules hold again. `test/mind.test.mjs` replays the ten visits and fails if a sentence of such a scene is asked for and never heard, or if he chatters.

- After a shove he speaks only when no other one has come for .85 s. When they come quickly he waits longer: until the usual gap is clearly over, and longer still after every sentence that was cut.
- He knows his visitor: if the last shoves came in hails, the first one after a pause is taken as the start of the next hail, and he waits for its end.
- Every visit begins with a greeting. Once a second a watchdog (`watch` in index.js, `check` in mind.js) looks whether anything keeps him silent that should not: a lost "he is awake", a sound output that stands still or is gone, a loop without an end. `voice.mended` lists what it had to repair. `node test/heard.mjs [blocked allowed again faults long]` measures on the real page whether he is heard.
- Loudness: every voice goes through `bus.js` (one loudness for every line, compression, clearer consonants, a ceiling). While he says words (`voice.talking`) everything else steps back: `audio/home/runtime/desk.js` and `music.js`, `ui/app/dojo/band.js`, `ui/app/ring/sound.js`, `engine/web/show.js`. Goal: 10 dB above everything else between 300 Hz and 4 kHz. After new clips: `python level.py`, then `node runtime/pack.mjs`.
- In a hail of shoves there are only short lines, and fewer than half of the shoves get a grunt.
- A shove in the last half second of a sentence lets him finish.
- A sentence counts as said when 80 % of it was heard. Only then does another line build on it, and only then is it remembered. What was cut is tried once more, 40 s later, and then given up for this visit (the count: three tries).
- At most three sentences a minute while he is being shoved, apart from the count, the close-up and the finale.

## Timing

The movement is planned in behaviour time (`home.time`), the sound in audio time. Every picture says how the two lie to each other. A line goes to the audio clock at the last moment the pictures allow (.07 s before it starts, up to .14 s when they come slowly) and is corrected until 30 ms before. When a picture hangs, a sentence that is not out yet waits with the movement. If it is out already, its next part ("It's not loose. ...It's loose.") waits in the pause until his body has caught up; the seam lies where the recording is silent. The delay of the loudspeaker is taken off, so words are early on slow headphones and heard on the beat. Sounds that answer a surprise (a shove, glass) cannot start early: over Bluetooth they come as late as the headphones are.

## What stays in the browser

`localStorage`, `knockbots2.voice.memory`: sound was on once, how many visits, in which of them he last counted, flex and shadow seen, the last five greetings, the last 40 lines. No dates, nothing is sent. "Forget it" in the settings removes it. Levels, mute and subtitles are part of the page's own `knockbots2.settings`.
