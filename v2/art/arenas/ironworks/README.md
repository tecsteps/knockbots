# Ironworks

A mill where robots pour the bodies of new robots. The fight stands on the charging floor; the hall lies eight metres lower, so the camera looks over the edge into it.

* **The founder**, eleven metres tall, lifts the near side of a ladle and pours. His arm is calculated: shoulder and elbow follow the handle of the ladle (`life.py`).
* **Rollers** run behind the edge; a glowing slab passes and lights the fighters from behind and from the side.
* **Press** left, a stroke every five seconds, dust falls from the beams. **Furnace** right, doors open, a stoker rakes.
* Behind the open end: hot-blast stoves, a blast furnace with its bridge, then the painted morning.
* **Workers**: jointed figures of `../figure.py`. The smith holds the block in tongs and gives with every blow (four blows, 20 s), the stoker rakes when the middle door opens (20 s), the grinder works a casting below the edge (11 s); in the pauses they look over to the fight. Two walk the gallery, one carries a bar through the hall. At a K.O. they turn round, some raise an arm. They are lit live, without a lightmap. The rack right holds today's castings: heads without eyes.

One shift is 40 seconds: pour 8–16, a slab every 10 seconds, the press all the time. At a K.O. the works stand still for 6.5 seconds and the founder looks up.
Events for the sound: `press`, `pour`, `slab`, `door`, `crane`.

| File | What |
|---|---|
| `maps.py` | All pictures, computed with numpy. No outside material. |
| `mill.py` | Geometry; group names say what moves (`node:NAME[:CHANNEL]`, `chan:CHANNEL`). |
| `build.py` | Materials, light, bake. Pour, press and furnace are baked a second time on their own, so they can go out. |
| `life.py` | Movement, timetable, reactions; no Blender needed. |
| `make.sh WORK_DIR [draft]` | All of it. Then `v2/engine/tools/content.py ironworks`. |

## Worth knowing

- **The pour** (`pour`, `strand`, `fall` in `mill.py`): a tube along the real way of falling metal. `v` of its picture follows the seconds
  of the fall, so the picture runs exactly as fast as the metal (`FLOW` 18 in `life.py`). A white-hot core lies in a cooler skin; both use only the
  strip of `molten` that has no crust. `life.py` keeps the top in the lip while the ladle tips. Drops (`beads`, `drips`) fall by one step and
  start again: that breaks the foot of it up.
- **The hall floor** uses the plates of the stage floor, 18 m a picture, laid along the hall. Its key mask is softened after the bake
  (`soften` in `build.py`): sharp patches of sun on a floor seen this flat are only streaks.

Numbers that `life.py` repeats from `mill.py` (founder, ladle, press, furnace) must be changed in both.
