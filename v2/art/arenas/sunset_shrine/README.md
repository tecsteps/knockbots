# Sunset Shrine

A shrine above a lake where machines come after their last shift. Their pilot light goes into a lantern boat and out on the
water; the largest walk into the bay themselves and stay. The gate is an old harbour crane, painted red every tenth year.
A keeper sweeps the court, and the wind brings the leaves back.

## Build

    make.sh WORK_DIR [draft]                 pictures, geometry, bake, life -> v2/assets/arenas/sunset_shrine
    v2/engine/tools/content.py sunset_shrine cook for the engine

`OUT=dir` writes elsewhere, `TEXTURES=no` keeps the pictures of the last run. A draft takes about 40 s of Blender time, the full bake about 5 min.

| File | Does |
| --- | --- |
| `maps.py` | all pictures, with numpy, scipy and PIL: stone, paint, iron, wood, leaves, trees, cloth, clouds |
| `skylight.py` | the evening sky as a function; it paints the dome and lights the bake |
| `site_.py` | geometry in metres, engine axes; module names say what a piece does |
| `build.py` | Blender: materials, light, lightmaps, key masks, probes, reflection, export |
| `life.py` | movement, light channels, lanes, reactions to the fight, leaves; no Blender needed |

Everything is made here. No downloaded pictures or models. Lettering uses the Hiragino Mincho font of macOS, drawn into the pictures.

## Worth knowing

- **Sun** 62 degrees left of straight ahead, 15 degrees high. Shadows fall to the right and forward, clear of the other fighter.
  The bright gap over the far shore is part of the sky picture, not the sun: it is the one bright place behind the fight.
- **Lake**: everything far away exists a second time upside down below the water (`mirrored` in `build.py`). The water is a
  see-through layer over it (`kb_lake`). It is only visible beyond z = -45, the edge of the terrace hides the rest.
- **Floor map**: the floor lies in its lightmap exactly as it lies in the world (`floorMap` in life.json). So a fighter can look up
  whether the sun reaches it.
- **Third key mask**: shade of the leaves alone, on the floor. It sways with the wind.
- **Trees left of the court** stand below the wall, so that the lane stays in the sun. Moving them shades the fight.
- **Floor mirror**: materials with `kb_no_mirror` (trees, water, clouds, mist) are left out of it. The floor is dry and rough, nobody misses them.
- **Calf in the gate**: a small walker (`move_walkc`) circles on the near water, about 135 s a round, and is seen whole between the posts below the paper strips.
- **Crown shade**: `life.py` writes how deep each spray sits in its tree into the second UV; the shader darkens by it. No spray starts at 0,
  the sunlit side would be pale yellow; the right tree stands in the full sun and starts higher.
- **Trees of the wood** are crossed cards with normals that go round the trunk (`rounded` in `life.py`). In the lake only one card of each is kept.
- **The near hill** (`hill`, `crag` in `site_.py`) is rock with ledges, forest floor on them, boulders at the water. Its picture in the lake (`under`)
  has a quarter of the detail.
- **Rock of the near hill** is the picture `cliff` (9 m): faces of three sizes that meet with a step, moss on the ledges. Its normals carry the small relief.
- **Two on the pier** (`pilgrims` in `site_.py`) are jointed figures of `../figure.py`; they walk to the gate and back, 74 and 92 s a round.
- **Fighters in the shade**: the `rim` rectangle stands high at the left of the camera and models them, `fill` in `site_.py` adds soft light from the camera side
  to the probes, two warm points behind the terrace give the edge.
- **Without a new bake**: `build.py OUT_DIR nobake` writes no lightmap UVs. For changes to far land and trees take only the module `far` from that model
  and put it into the baked one.
- **Size**: about 15.2 MB cooked with `--mode xuastc6 --quality 60`. Cooked textures are named by content: after a new cook delete those that
  neither the `.kbm` nor the `.kbe` names.
