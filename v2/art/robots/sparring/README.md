# Spar, the practice robot

A blue boiler that was sent to boxing school: 1.25 m tall, headguard, focus mitts for hands, boxing boots, a tiny speed ball as an antenna, a target on its own belly and the number 00 on its back. It is happy to have this job.

## Why this one

Three sketches stood beside Volt (`review/00_three_*.jpg`):

- **A, the boiler (chosen).** Large head on a spring, short legs, big mitts: reads as a small, willing person from the silhouette alone. Every part says training device. Red and blue stay clear of the yellow in hue and in brightness.
- B, the snack machine. Funny, but a box with a face; its body cannot show much.
- C, the wobble bag. Clearly a punching bag, but brown leather sits close to the yellow and it cannot stand on two feet.

## Files

| File | Content |
|---|---|
| `forms.py`, `build.py` | geometry, materials, bones |
| `make.py` | previews, unwrapping, baking, raw GLB, sidecar |
| `faces.json`, `faces.py`, `face.js` | the 16 expressions: data, atlas painter, live canvas version |
| `pack.mjs` | dents (morph targets), WebP, meshopt; writes to `v2/ui/app/assets` |
| `review.py` | review images from the exported GLB |
| `sketch.py` | the three first characters |

```
v2/tools/blender.sh v2/art/robots/sparring/make.py preview OUT q,face,belly 800 40 q=draft
v2/tools/blender.sh v2/art/robots/sparring/make.py export 2048
GLTF_TOOLS=<folder with node_modules/@gltf-transform and meshoptimizer> node v2/art/robots/sparring/pack.mjs
v2/tools/blender.sh v2/art/robots/sparring/review.py v2/art/robots/sparring/review front,side,back,faces,volt,half,apart 1200 48
```

Output: `v2/ui/app/assets/sparring.glb`, `sparring.json` (bones, parts, sizes, dents), `sparring-face.js`.

## Using it

- Axes: +X front, +Y up, its left is -Z, origin on the floor. Every joint rests with identity rotation: `rotation.z` negative nods forward, `rotation.y` turns, `rotation.x` leans.
- Mesh names are `spar_<part>`. A mesh with several materials loads as a `Group` in three.js; set `visible` on the named object.
- Hide all `spar_wound_*` at the start. When a part goes: hide `spar_<part>`, show `spar_wound_<part>`, fly a copy.
- With `head` go `spar_eye_L`, `spar_eye_R`, `spar_face` and the antenna. With `chest_plate` goes `bolt`. `spring` can jump off alone.
- Dents: morph targets `dent_head`, `dent_chest`, `dent_belly`, 0 to 1; 1.1 is a good overshoot. `dent_chest` and `dent_belly` sit on several meshes (plate, frame, bolt), so traverse and set every mesh whose `morphTargetDictionary` has the name.
- Face: `const face = new Face(THREE, gltf.scene); face.set('uhoh'); face.look(x, y); face.update(dt)`. Names: hopeful brave uhoh dizzy proud sleepy delighted neutral ouch shocked off wink sad knocked cheeky blink.

## Being hit by a big robot

Volt's jab arrives 1.42 m above the floor, his high attacks at 1.72 m. Head centre is 1.07 m, top of the headguard 1.25 m, target centre 0.62 m.

1. Aim the attacker at the robot: move the fist down to the head (y 1.07) or the target (y 0.62, x 0.23) with IK, blended in over the wind-up.
2. Let it come to meet the fist: up on its toes and the head up on its spring. `head.position.y` + 0.18 looks good, + 0.30 is the limit.
3. A low gym box of 0.2 to 0.3 m under its feet covers the rest and is a joke of its own.
4. Keep `spine` and `chest` within about 10 degrees each; the neck and head can take 40.
