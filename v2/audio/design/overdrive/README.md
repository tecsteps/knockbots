# Overdrive: the track

132 bpm, F sharp minor. `track.py` makes it from oscillators, noise and machine recordings of `v2/audio/library`; `dsp.py` has the tools;
`make.sh` renders the parts and encodes them for the engine. No loops, no melodies or recordings of other people's music.

Recordings: `sources.json` (title, author, licence, address). 16 of the 18 are CC0 1.0. `impact/tank_machine_04` and `_07`
(Peter Cusack, archive.org) carry the Public Domain Mark. `../../mix/tools/licences.py --write` checks
them and lists them in `v2/audio/CREDITS.md`; `v2/ui/tool/pack.mjs` stops when a track uses an excluded recording.

Parts: in, groove, build, drop, peak, break, build2, drop2, peak2, strip, then again from build. The game calls `last` (last seconds),
`ko` and `after`. `web/show.js` of the engine plays them without gaps and hands part and beat to the light show.
