# Earthrise

A landing deck on the rim of a crater. No air: one hard sun from the left, black sky, and blue light from the Earth in every shadow.

* **The Catcher**, eleven metres tall, catches parcels that come from Earth, one every 40 seconds, sets them on the rover and then looks home.
* **Three judges** on crates at the right hold up marks for every catch. The third is never content.
* **Two mechanics** at a broken buggy at the left share one wrench: it flies over the buggy in slow arcs, each works on when he has it (18 s). A third **digs** the ground for a cable (16 s), two lope past over the plain.
* The **ferry** lands and leaves every 80 seconds, the rover hops, greenhouse and airlock work, two lamps fail now and then.
* The Earth turns, clouds and their shadows move on their own, and its light on the deck changes slowly between deep and pale blue.

Timetable (40 s): puffs 5–8.4, catch 10.0, marks 12.2–13.5, set down 20.6, rover 0 and 25, gaze 31. At a K.O. it stands still for a while and everybody hops.
Events for the sound: `puff`, `catch`, `marks`, `set`, `rover`, `gaze`, `toss`, `descend`, `touchdown`, `liftoff`, `door`, `lamp`.

| File | What |
|---|---|
| `maps.py` | All pictures, computed with numpy. Coast lines: `coast.json`, Natural Earth 1:110m, public domain. |
| `moon.py` | Geometry; group names say what moves (`node:NAME[:CHANNEL]`, `chan:CHANNEL`). |
| `build.py` | Materials, sun, bake. The two blues of the Earthlight and the airlock are baked on their own. |
| `life.py` | Movement, timetable, reactions; no Blender needed. |
| `make.sh WORK_DIR [draft]` | All of it. Then cook with `kbcook`. |

Everybody is a jointed figure of `../figure.py`: hands and feet are calculated, legs carry the weight. They have no lightmap, so the sun is right when they turn; their long shadows are cards on the ground (`cast` in `moon.py`).
The ground right behind the deck (`bank`) is a finer sheet of its own with stones, craters, boot and wheel tracks.

Numbers that `life.py` repeats from `moon.py` (Catcher, bed, landing pad, sun) must be changed in both.

Stones and garden, two traps: `boulder()` needs its fine mesh and smooth waves (a coarse one with noise per corner turns whole faces blue in the earthshine), and the cards of `plant()` both have to show their face to the deck (a crossed card stands edge on and the rows melt into a green wall). 620 weak stars, two thirds of them along a band, stand behind the 420 bright ones.
