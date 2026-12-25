#!/bin/bash
# make.sh   renders the parts of the track and encodes them for the engine (Opus in WebM, 112 kbit/s)
set -e; cd "$(dirname "$0")"; D=../../../engine/assets/arenas/overdrive_music; mkdir -p out "$D"; python3 track.py "$PWD/out"
python3 - "$D" <<'P'
import json,sys,subprocess
t=json.load(open('out/track.json')); t['files']={n:n+'.webm' for n in t['sections']}; json.dump(t,open(sys.argv[1]+'/track.json','w'),indent=1)
for n in t['sections']: subprocess.run(['ffmpeg','-v','error','-y','-i',f'out/{n}.wav','-c:a','libopus','-b:a','112k','-vbr','on',f'{sys.argv[1]}/{n}.webm'],check=True)
P
