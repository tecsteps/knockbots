# VOLT

Yellow heavyweight boxer: one lens, oversized gloves, whip antenna, V-01.

    v2/tools/blender.sh v2/art/robots/volt/make.py                      build, bake, export to ./export (12 to 25 min, by machine load)
    v2/tools/blender.sh v2/art/robots/volt/review.py GLB OUT hero,head  review images from the GLB
    v2/tools/blender.sh v2/art/robots/volt/preview.py OUT high guard front34,head
    v2/tools/blender.sh v2/art/robots/volt/clip.py guard,punch,kick     which rigid parts intersect
    python3 v2/art/robots/volt/metrics.py                               counts and sizes
    node v2/art/robots/volt/engine_shots.mjs OUT ENGINE_COPY arena arena_damage    pictures from the running engine

| File | Holds |
|---|---|
| `build.py` | skeleton, damage stumps, `build(S)` |
| `arms.py`, `trunk.py`, `legs.py` | the parts |
| `forms.py` | paint, strike steel and torn metal shaders, palette, stencil font, wounds, lighter game versions of kit parts |
| `glow.py` | emissive picture (iris, light guides, heat) and its UV code |
| `charts.py` | UV charts: a plate is one chart with its rim, a tube one ribbon |
| `pack.cc` | island packer on exact shapes, compiled by `make.py` with clang |
| `make.py` | game mesh, hidden triangle removal, atlas, exploded bake, contact shade, export |
| `pose.py`, `detail.py`, `review.py` | test poses, copy of the engine's micro surface, review renders |

## Decisions

- **Gloves are the design.** Forearms grow to the fist, the glove is 1.4 times a normal hand. A forged bar with one lobe per knuckle sits on two dampers. The recoil rod in the coil bay has its own bone (`x_recoil_S`). Hazard stripes only there.
- **Belt buckle** with the bolt: a boxer's title belt, and it closes the gap at the waist.
- **Legs are two big yellow masses** with a dark knee between them. One cuisse wraps the front and the outside of the thigh, one greave the shin and the calf bulge; the calf halves swing on hinges, the inner thigh guard is dark. The greave is arched over the instep, a forged ankle guard on the strut fills the arch. Plates sit on forged arms, inner liners close their backs.
- **Fist:** every finger has a steel drum between two cheeks, a strike pad and a pin at each joint. The thumb clamps the index and middle finger from below (`pose.thumb`).
- **Three different breaks:** arm = bearing race with loose balls and a snapped shaft, leg = splined hollow axle and bent pipes, neck = vertebra, column and a fan of wires.
- **Paint in layers:** topcoat, red oxide primer, steel. Scrapes and gashes are single placed marks, not noise.
- **Hip:** a clamp ring on the thigh clasps the pelvis drive, a rubber boot closes the gap, a fender concentric with the axle covers it. The thigh turns under the fender in a high kick.
- **Border grooves are real geometry** in the game mesh, so they stay sharp lines at any distance.
- **Exploded bake.** Each part and its high detail twin sit alone in space while they are baked. No plate receives the picture of its neighbour, no edge gets a dark fringe. Contact shade and the dirt in it come from the assembled game mesh in four poses.
- **UVs** are squared up with the texel grid and packed by exact shape: 75 % atlas use, round 1 had 46 to 58 %.
- **Lettering is baked** into the atlas with the same noise as the paint, so chips run through both.
- **Hidden triangles are removed** only if their own module covers them in rest, guard, kick and crouch, so detached modules have no holes.
- **Wear follows use:** bare patches and dents on gloves, knees and shoulder tops, paint of other robots on the knuckles, mud and dust from the floor up, a few single gashes on chest and shoulders.

## For the runtime

- `textures/volt_em.png` (1024 x 512) is the `emissiveTexture` of `volt_light` (lens, reactor, status rings) and `volt_hot` (fracture faces).
- `volt_a` and `volt_b` carry `kb_detail_layer 2`, scale 24, strength .17 (handled paint: hairlines of 2 mm to 15 mm). Scale 9 looked like creased leather.
- `pauldron_S` must follow the swing (not the twist) of the upper arm by 70 %. The sidecar has it as `pauldron_follow`; `pose.pauldrons` is the reference.
- Decal modules now also exist for `leg_S` and `shin_S`.

## Deviations from the contract

- Output lies in `./export`, not in `v2/assets/robots/volt`. Copy it there when that folder has an owner.
- Right limbs mirror the left ones and share UVs, and so does the right half of trunk and head. Chest and shoulder-blade armour, lettering and everything on the centre line is unique. The sidecar lists this in `mirrored_uv`. Limb wear is therefore the same left and right.
- The antennas stand on the back pack, not on the head. They are part of `core`.
- Height to the crown is 1.91 m, the bible asks for about 1.96 m.
- Triangles are over the target of 120 000 and under the limit of 150 000.

## Review checklist

1. Silhouette: yes, gloves, round shoulders, antenna. Checked in the gameplay image.
2. Mounts, drives, hose ends: yes for what the review images show. Shoulder and pack hoses end in bolted ports.
3. Three roughness levels: yes (gloss paint, machined and dented steel, rubber and cast parts).
4. No facets at the gameplay camera: yes. In close-ups the finger drums, cheeks and hubs, the shoulder rims, the brow end and the hoses in the wounds show their segments.
5. Calm and dense areas: yes.
6. Emissive area under 2 %: yes, measured by `metrics.py`.
7. Feet on the floor: yes, also the pushing foot in the punch.
8. Loss states: arm, leg and head loss checked close up.
9. Gameplay camera and close: yes, also in the running engine (`review/volt_arena*.jpg`, private engine copy, Neon Heights).

## Open points

- `pose.py` holds stills for reviews and range checks, not clips. The clips should take over the guard (fists low, wide and forward, lens free) and the pose limits: a tightly folded elbow (wrist closer than about 0.4 m to the shoulder) pushes the forearm into the pauldron.
- **Clipping that is left** (`clip.py punch,kick,crouch`): in the full punch the right pauldron still sinks into the chest side armour (overlap about 30 cm long, hidden behind the plates in the review views), the lead thigh plate overlaps the pelvis drive, and in the crouch the rear boot meets shin guard and toe cap. A chest and pauldron with more clearance, or a pauldron that slides outward in the punch, would clear the first.
- All vertices together (with wounds, caps and mirrored decals) are 202 302, over the limit of 190 000; visible at once are 179 329. Wounds have 1 583 to 1 878 triangles, over the 1 100 of the contract; two of the caps are at 1 118.
- `review.py` uses the compositor's glare node as stand-in for the engine's bloom, and the engine's detail layer through `detail.py`. Exposure and rim light differ between the shots (values in the file); `mech` is the brightest. The game look depends on the engine's own light and tone curve, see the arena images.
- The wear mask formula was tested only in Cycles. The share of bare metal at the start of a fight was judged by eye, not measured against the 3 to 6 % of the contract.
- LOD1 (66 384 triangles) and LOD2 (33 492) come from the converter; seen only at arena distance, not compared side by side with LOD0.
- **Download over budget:** `kbcook --mode xuastc6 --quality 60` turns this robot into 13.6 MB (3.4 MB model, 10.2 MB textures) against the contract's limit of 8 MB with clips. As WebP quality 82 the same textures take 3.7 MB. This needs a decision on the texture codec or `--rdo`, not on the art.

## Lens from the side

Seen from the side the lens lies in its tube. `mesh.wgsl` (`sideLight`, `gaze.w` 1) lights a blue ring in the disc on each side of the head and the rim of the visor. The menu body does not have it.

