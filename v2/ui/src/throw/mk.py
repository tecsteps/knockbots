# run it from anywhere: python3 src/throw/mk.py  (throw.src.js + mend.src.js + glyphs.json -> app/alive/throw.js)
import json, os
here=os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
g=json.load(open('glyphs.json'))
src=open('throw.src.js').read().replace('/*MEND*/',open('mend.src.js').read())
open('../../app/alive/throw.js','w').write(src.replace('/*GLYPHS*/', 'const G = '+json.dumps(g,separators=(',',':'))))
