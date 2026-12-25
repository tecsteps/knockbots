# Lost Circuit

Early morning in a flooded valley, a low sun from the left. The fight stands on a raised road of old slabs; behind it a lake, forest, karst cliffs, falling water, haze.

* **The Sleeper**, thirty metres of overgrown stone and bronze, lies on his side with his head in his hand. Everybody takes him for a statue. He is not one.
* **The guide** (with the flag) explains him to four visitors on the boardwalk at his chest. Whenever the guide looks at the visitors, the Sleeper opens an eye, drums his fingers, scratches. Whenever the guide turns round, he freezes with his eyes shut.
* **The small visitor** sees it every time, points and jumps. Nobody believes them. One photographs, one does not understand the map, one takes a picture of themselves with him.

Timetable, 40 s: eye 2.5, drum 4, turn 7.9 (he freezes), scratch 15.2, finger to the nose 20.7, turn 20.9, shrug 24, doze 30, a heron lands on his head 33.8, he blows it off 37.7.
K.O.: visitors duck, he holds his breath with wide eyes. When the camera of the victory has come to rest and shows him, he winks and puts a thumb up: beside his chin if his head is free in the picture, else further right. The guide turns round, and the thumb stays up.
Events for the sound: `eye`, `drum`, `turn`, `freeze`, `scratch`, `shrug`, `doze`, `bird`, `blow`, `thumb`.

Files: `maps.py` pictures (`maps_paint.py` order of the paint colours), `forest.py` grows 16 trees and 4 sprays of real leaves and renders them in Blender to pictures (Cycles, once; `FOREST=no` keeps them), `trees.py` their shapes, `sculpt.py` distance fields to triangles (needs numba, runs outside Blender), `sleeper.py` the giant, `poses.py` his gestures, `people.py` the visitors in numbers, `jungle.py` trees, land, water, visitors, birds, `skylight.py` sky, `build.py` bake, `life.py` movement, `make.sh` all of it.
A gesture is swapped by one line in `POSES` (poses.py) and one in `SCENES` (life.py); no new bake is needed.
Arm, lids, visitors and birds have no lightmap: they are lit live, because a baked shadow stays behind when they move.
Falling water: the group name carries the speed (`fall|31`). Each drop is seven narrow strands of different length and speed with torn ones below; bushes sit on the lip, spray on the lip, foam at the foot.
The sun is already in the pictures of the trees, so they are never mirrored and do not take the live shadow. Which trees stand in the light and which in the dark is decided by `sunny()` in life.py (second UV of the leaves: x = how deep in the shade, y = 1 for green shade).
Two materials for everything see-through: `air` (water, spray, mist, wet rock on one sheet) and `shaft` (beams of the sun). That keeps the arena at 14 materials.
The light on the road is painted (`shade.py`): an even half shade where the fighters stand, a few patches of sun beside and behind them, darker towards the edges. A brighter lane raised the flash count, so keep it calm. `gobo` in jungle.py are crowns outside the picture that lay shade across the Sleeper; they exist only while the light is baked. Falls and foam carry how much of them is there in their second UV and fade where they touch rock or water.

Everything is made here, no downloaded assets. Final cook: `--mode xuastc6 --quality 51`. `sketch.py` drew the first rough preview and is not needed for the arena.
