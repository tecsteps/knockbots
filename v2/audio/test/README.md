# Audio tests

Needs node 22, ffmpeg, installed Chrome and Playwright (global, or `KB_PLAYWRIGHT=<folder>`). Browser output is muted.

```
node --test unit.test.mjs                               director, ducking, definitions; no browser
node bench.mjs --neutral                                whole chain with measuring signals
node bench.mjs --content <packed dir> [--fight fights/moves.json] [--fighters halo,brass] [--arena earthrise]
               [--seconds 20] [--fps 30] [--stems] [--no-worklet] [--spectrogram] [--out <dir>]
node audition.mjs --content <packed dir> <sound id>     one sound, measured
node browsers.mjs --content <dir packed from content/ with --mp3> chrome firefox webkit
```

`bench.mjs` steps the rules (`fight2.wasm`), runs the shipped runtime in an `OfflineAudioContext` that stops at every picture, and writes `<fight>.wav`, `.log.json` (all events and voices) and `.report.json`. The same content and seed give the same events and voices; samples differ below -130 dB, because Chrome does not sum nodes in a fixed order. It fails on: true peak over the target, loudness off target by more than 2 LU (not with `--neutral`), a contact without sound, more than 10 % of contacts audible later than their own frame, missing clips, page errors.

How onsets are measured: impacts bus alone, no reverb, same take; first sample above 10 % of the following peak and above 1.6 times the level before. `null` means an earlier sound was still too loud to tell.

Fights: `players` is `"brawl"` (mixes everything, deterministic), `"cpu"` (right side only), or `[[tick, keys], ...]`.

`content/` holds complete example definitions. `make-clips.mjs` generates their clips: band-limited noise with known onsets, for measuring only. Never ship them.
