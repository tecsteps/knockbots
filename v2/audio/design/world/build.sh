#!/bin/bash
# World sounds: five arenas, round start and end, menu. Everything here can be rebuilt from the library and sources/.
#   PY=<python with numpy scipy soundfile pyloudnorm matplotlib> ./build.sh [clips|check|pack|stems|review ...]      default: clips check pack review
# clips   library + sources/ -> content/clips (build.py, rooms.py, dsp.py)
# pack    content/ -> dist/ (runtime/tools/pack.mjs): encoded Opus packs, content.json, sizes
# stems   beds and single events apart + audible.py: how far each event stands out of the beds
# check   check.py: every clip only from CC0 or public domain recordings, hashes unchanged, and licences-seen.json: what the page of
#         each source said and which review read it. takes.py: takes of one sound must differ, blows start at once, ends are silent.
#         'check.py --live' asks archive.org, Commons and GitHub again (Freesound allows no automated clients)
# review  render.mjs + review.py -> review/: labelled WAVs beside v1 and raw recordings, spectrogram sheets
# Only when sources/ is lost: fetch_sources.py <dir> archive_picks.txt, then extract_sources.py <dir>.
# Long listening: ARENA=ironworks SECONDS=150 node render.mjs dist <dir> arenas, then repeats.py <dir>/*.wav (does material come back?)
# Other browsers: node decode.mjs dist firefox webkit
#
# MERGING with the other designers' folders: merge.py does it for tests (then bench.mjs; FIGHTS="arena=fight.wav" adds the
# knock-out of such a fight to review/). By hand: copy content/clips/world, sounds/{arenas,round,ui}.json, arenas/*.json and the
# "world/..." lines of clips.json; join the lists of events.json: 'ko' is
# shared with impacts (the blow) and machines (power-down), here it is only what the building does. round.start and round.ko are the same
# everywhere (latch and air; ground and distance); the stroke itself is @arena.start and @arena.ko, so those events must stay in the lists.
# robots/default.json and mix.json are stand-ins. The levels assume the shared mix: ambience bus -14, impacts 0, ui -8 dB.
# ROOMS: the reverb levels of arenas/*.json went up by 2 to 6 dB in round 3 and the synthetic early reflections are gone (the impulse
# responses are complete recordings of five places). @arena.result is new: every arena closes with its own sound; default.json falls back to round.result.
# The music designer's track names go into "music" of arenas/*.json.
set -e; cd "$(dirname "$0")"; PY=${PY:-python3}; TMP=${TMP_OUT:-$(mktemp -d)}; [ $# = 0 ] && set -- clips check pack review
for step; do case $step in
  clips)  $PY build.py ;;
  pack)   node ../../runtime/tools/pack.mjs content dist ;;
  stems)  node render.mjs dist "$TMP" stems; $PY audible.py "$TMP" ;;
  check)  python3 check.py; $PY takes.py ;;
  review) node render.mjs dist "$TMP"; $PY review.py "$TMP" $FIGHTS ;;
  *) echo "unknown step $step"; exit 2 ;;
esac; done
