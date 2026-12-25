# Overdrive (arena 5, `overdrive`)

A warehouse rave of machines: concrete, steel, a wall of loudspeakers, a robot at the desk, a crowd of machines, trusses that move,
moving heads, laser fans, strobes and a picture wall. Everything here is made by code; no outside pictures, models or scans.

| File | What it does |
|---|---|
| `geo.py` | small mesh kit and GLB writer |
| `hall.py` | geometry, materials and the rig. The head of the file lists the node names the light show looks for |
| `tex.py` | floor with the OVERDRIVE stencil, concrete, crowd plates and the glass of their eyes (`eye_emissive`), computed. Every part of the show has two colours: see `Show::cue` in `v2/engine/src/show/show.cpp`. Lettering: Archivo (OFL), `v2/ui/app/fonts` |
| `bake.py` | own path tracer (numba): lightmaps, probes, reflection, in four light groups the show colours while the game runs |
| `draft_light.py` | rough light without tracing, for grey-box work |
| `make.sh` | everything in order, then cooks into `v2/engine/assets/arenas`. `make.sh trace` traces the light again |

The show itself is in `v2/engine/src/show` (`show.cpp` cues, `beams.cpp` beams and lasers) and `v2/engine/shaders/_led.wgsl`.
Music: `v2/audio/design/overdrive`. The part and the beat always come from the music, so light and sound share one clock.

## Crowd, walls and colours

- Six kinds (`drum`, `crt`, `spot`, `boom`, `dish`, `rigger`) stand only in the front rows (negative weight in `hall.py`). They have
  rounded edges, worn paint and cables. The simpler kinds fill the rows behind. Crowd, cables and boxes are left out of the floor mirror
  (`kb_no_mirror`), which pays for part of the extra triangles.
- The traced light is kept (`bake.py out tex=out/tex reuse=1`) as long as the large flat faces of floor, concrete, steel and black stay
  the same. Dressing uses its own materials (`cable`, `case`, `poster`), so it needs no new trace.
- The hall avoids the paint of the two robots (`Show::guests`): no green light with Viper or Titan, no amber with yellow, gold or rust.
- The light on the crowd is lower right behind the fighters (`calmBehind` in `_led.wgsl`), and a slow steady stage light stays on between
  the flashes.

## Flashing light: binding

- Soft lights are the default until the player has chosen, and always with Reduce motion. Full strobe needs an explicit choice.
- Soft lights go through a limiter on the finished picture (`fs_calm` in `shaders/post.wgsl`). It counts brightenings per field of
  the picture and dims a field that would flash too often, so it covers show, hits and camera together.
- After every change to light, music parts, effects, camera or this limiter, measure again in `v2/engine`:
  `node test/flash.mjs hits=fight` and `node test/flash.mjs hits=storm` (four heavy blows a second), also with `fps=30` and `fps=120`.
  Limit: 3 flashes a second. Target for soft lights: 2.
- `flash.mjs` is our own checker, built on the definitions of WCAG 2.3.1. It is not a certified test, and passing it does not rule out
  a risk for a person. Never write anywhere that this arena is safe.
