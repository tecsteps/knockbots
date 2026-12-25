# kit: Blender library for Knockbots v2

Builds robots and props from Python, bakes them and exports GLB. Look and names follow [ART_BIBLE](../../docs/ART_BIBLE.md) and [CONTRACT](../../docs/CONTRACT.md).

```sh
v2/tools/blender.sh path/to/script.py args...     # always use this wrapper (max. 2 Blenders, waits for a slot)
v2/tools/blender.sh --status
v2/tools/blender.sh v2/art/kit/tests/test_kit.py     # must print ALL OK
v2/tools/blender.sh v2/art/kit/tests/test_export.py  # clip and static export
python3 v2/art/kit/tests/test_moves.py               # timing table and CONTRACT equal fight.cpp
v2/tools/blender.sh v2/art/kit/examples/mannequin.py OUT studio close   # modes in the file header
v2/tools/blender.sh v2/art/kit/examples/mannequin.py OUT export 2048          # GLB + JSON + textures, about 4 min
v2/tools/blender.sh v2/art/kit/examples/check_glb.py OUT/mannequin.glb REVIEW # review images from the GLB
v2/tools/blender.sh v2/art/kit/examples/showcase.py OUT
```

`import kit` works in every script run through the wrapper. `kit.args()` returns the script's arguments. The wrapper blocks until a slot is free, so run it in the background.

**Start with `examples/mannequin.py`.** It is a complete robot in about 400 lines and shows every pattern below.

## How a robot is made

```python
from kit import *
from kit import parts as P, materials as MT, pipeline

PALETTE = dict(armor=MT.paint((.74, .33, .012), .33, wear=.5), light=MT.glow((.12, .6, 1)))
def skeleton(): return Skeleton(shoulder_w=.27, finger_spread=.036)
def build(S):
    r = Robot('volt', S)
    F, L = S.frame('forearm_L'), S.length('forearm_L')
    f = Loft([sec(L*.1, .05, .05), sec(L*.5, .07, .065), sec(L*.9, .06, .055)], F)
    r.add(plate(f, rect(.05, .95, .55, .95, .006, .012), .007, .004, groove=(.0075, .0018, .0012)), 'armor', 'forearm_L')
    return r
pipeline.robot('volt', build, skeleton, PALETTE, 'v2/assets/robots/volt')
```

- **Everything is built in rest space** (metres, robot at the origin, front +X, left +Y). Build only the **left** side: parts on `_L` bones are mirrored. For centre bones pass `mirror=True`.
- `build(S)` runs twice, with quality `high` (1.5 M triangles, bake source) and `game` (about 140 000). Grooves, small bolts and recesses exist only in `high`. Builders do this by themselves through `Q`. Do not branch on quality unless you write a new builder, and keep the big shapes identical in both.

## API

`geo` (all exported from `kit`)

| Call | Result |
|---|---|
| `Loft([sec(z, rx, ry, n), ...], frame, soft)` | Body through cross sections. Use `sec` (superellipse), `box8(z, depth, width, chamfer, r, x, y)` or `poly`. Address its surface with (u, v): u runs along the sections, **v = 0 front, .25 medial, .5 back, .75 lateral** on left limbs; on centre bones .25 is the robot's left. v is spread evenly by length inside each quarter, so equal steps in v are about equal metres |
| `plate(S, outline, thickness, lift, bevel, gap, groove, recess, holes, back)` | Armour plate cut from a loft. Outline points are `(u, v, corner radius m, chamfer m)`; `rect(u0, u1, v0, v1, r, cut)` helps. v may be negative or above 1 |
| `body(S)`, `sleeve(S, u0, u1, t)` | Solid of a loft; closed ring plate |
| `bracket(points, depth, bevel, holes)`, `prism`, `lathe(profile)`, `rings`, `sweep`, `curve` | Flat parts, round parts, pipes. Lathe profile runs bottom centre, out, up, back to the axis |
| `S.frame(u, v, h)`, `S.point(u, v, h)` | Mount frame (Z out of the surface) and point; h = plate top is `lift + thickness` |
| `M(loc, rot_degrees, scale)`, `look(origin, z, x)` | Transforms |
| `Group().add(part, material, bone, xf)` | Composite |

`parts` (P): `bolt`, `bolts_on(S, uvs, d, kind, h)`, `standoffs(S, uvs, depth)`, `bearing`, `hub`, `drive` (rotary actuator), `hinge(r, w, bone_a, bone_b)`, `spring`, `piston(a, b, r, bones)`, `actuator(S, 'knee', r)`, `lug`, `cable(points, r, kind)`, `loom`, `bellows`, `flex(part, a, b, p0, p1)`, `vent`, `grille`, `lens`, `light_bar`, `connector`, `handle`, `text(S, u, v, string, size, h)`, `strut(S, bone)`, `hand(S, style, claw=)`, `foot(S, style='boot'|'claw')`, `stump(r, h, seed)`. Signatures and units are in the docstrings.

`rig`: `Skeleton(secondary=[(name, parent, head, tail)], acts={...}, **proportions)`; keys in `rig.DEFAULT`. `S.frame(bone)`, `S.head/tail/length(bone)`, `S.acts[name]`. Posing: `pose(arm, {bone: (x, y, z)})`, `turn`, `ik(arm, upper, lower, target, pole)`, `aim`, `grip(arm, side, 0..1)`, `orthodox(arm, S)`.

`scene`: `Robot(name, S)` with `.add(part, material, bone, module=None, mirror=None)`, `.wound(module, group)`, `.cap(module, group)`, `.decal(text, bone, both=)`, `.stats()`, `.build()`. `obj(part)` makes a plain object, `show_loss(objs, 'arm_L', ...)` previews damage.

`materials` (MT): `palette(name, slot=recipe)`, recipes `paint`, `metal`, `solid`, `glow`, `glass`, or a name from `MT.LIB`. Standard slots: armor, armor2, accent, frame, cast, steel, dark, bolt, chrome, brass, copper, gold, titanium, rubber, polymer, cable, black, burnt, cloth, ceramic, glass, visor, light, light2, hot, decal, decal2.

`render` (R): `cycles(samples, size)`, `studio(height)`, `turntable(folder, stem, height, views)`, `orbit(azimuth, height, dist, elev, lens)`, `camera(loc, target, lens)`, `gameplay_camera(x1, x2, height, ratio)`, `game_set()`, `shot(path)`.

`bake`, `export`, `pipeline`: `pipeline.robot(...)` does it all; `high=False` skips baking for a quick size and rig check. `export.Clip(arm, 'boot_R')` records a clip with the engine's length and refuses another one; use the clip names of CONTRACT section 8 (`jab_L`, `sig_ascension`, `throw_lift`). `export.clips(path, arm)` writes **every action in the file**. `export.static(path, objs)` writes arena geometry. `moves.clip_timing('sig_ascension')` gives (startup, active, duration).

## Gotchas

- **`P.text` h is the top of the plate** (`lift + thickness`), otherwise the letters are inside.
- The shin armour needs `module='shin_L'`; without it the plates belong to the leg.
- Items of a Group that already have a bone (hand, foot, hinge, actuator) keep it: pass `None, None`.
- `groove` and `recess` are dropped without a message if the plate is too small for them.
- Coarse sections give hard kinks: use 4 to 6 sections per limb and `soft=.02`.
- Wear comes from mesh attributes made in `scene.mesh`. Objects built by hand in Blender have none, so their paint stays clean.
- Tiny plates (finger armour) can still have sub-millimetre overlaps at the corners. If a plate shows a star or a spike, its corner cuts are too long for its size.
- Parts under 16 mm are missing in the game mesh and only baked. Anything that must be seen in the outline has to be bigger, or built directly with `sweep`.
- Paint wear above .55 looks like scrap; the bible allows 3 to 12 % chipped area.
- glTF cannot store node maths. `pipeline.robot` flattens glow, glass and decal materials to constants; for props and arenas call `MT.flatten(material)` or bake before `export.static`.
- Glow strength above 3 clips to white in AgX and loses its colour.
- `act_`, `_twist_` and `kneecap_` bones are driven by constraints. Do not key them. The clip GLB still contains channels for them (sampled); the converter must drop them.
- Bones imported from a GLB have other lengths. Use joint positions (`head_local` of the child), as `rig.ik` does.
- The GLB's `kb_pos`-based wear needs identical rest geometry: change the skeleton before baking, not after.
