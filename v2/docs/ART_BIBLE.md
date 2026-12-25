# Knockbots v2 art bible

Technical rules (names, budgets, files) are in [CONTRACT.md](CONTRACT.md). The Blender kit that implements this document is in `../art/kit` ([README](../art/kit/README.md)).

## 1. Direction in one sentence

**Two-metre fighting machines, built by engineers for a brutal sport, photographed by a good sports photographer in real places.**

Three tests for every asset:

1. **Weight.** Can you see what carries the load, and what drives each joint?
2. **Age.** Can you see what it has been through, without it looking dirty everywhere?
3. **Identity.** Is it recognisable as a black silhouette 200 px tall?

Not wanted: toy plastic, anime glow, noise used as detail, scenes in one colour, text glued on everything.

## 2. Why v1 looks cheap

Seen in `preview/neon.jpg`, `selection.jpg`, `kick.jpg`, `throw.jpg`, `damage.jpg`:

| What is visible | Why it reads as cheap | v2 rule |
|---|---|---|
| Limbs are a few large facets with hard shading breaks (HALO's thighs, TITAN's plates) | No bevels, so no edge highlight; large objects never have zero-radius edges | Every metal edge has a real radius (1.5 to 4 mm) and catches light |
| Parts are primitives pushed into each other: spheres at elbows, boxes at shoulders | Nothing is mounted, no gap, no joint; the shape cannot move | Frame, then actuator, then armour. Plates stand off the frame on visible posts |
| One flat colour per part, the same gloss on paint, metal and rubber | The eye finds no material | Three to five materials per fighter, separated mainly by **roughness and metalness**, then by colour |
| Purple/blue light on everything; ANUBIS and the floor have the same hue and value | Fighter and stage merge | Stage keeps mid values and low saturation behind the fighters; rim light separates them |
| Cyan glows on chest, ear, eye, hand, shin and feet at once | Glow replaces design; nothing is the focus | At most 2 % of a fighter's visible area emits light. One main optic, one status light family |
| Black ellipse shadows, feet hover | No contact | Contact shadow, foot pressing, weight on one leg |
| Huge heads, huge hands, tiny waist on every robot | Chibi proportion says toy | Head 1/7 to 1/9 of the height; exaggeration is reserved for one feature per robot |
| Floating rings, wings and shoulder pads | No attachment | Everything has a bracket, hinge or field emitter |
| Painted anime skyline behind lit 3D | Two different worlds | Backdrop is built or rendered with the same light as the stage |
| Scan lines, skewed outlined type | Arcade nostalgia over image quality | Clean image, precise broadcast-style HUD |

The abandoned renderer (`f48beb7:docs/shots/01-hero-idle.jpg`) shows the opposite mistake: strong AO, grain, bokeh and rust noise on box models. It read as visual noise and missed 60 fps. **Detail must be structure first. Texture noise never replaces modelling, and post effects never replace light.**

## 3. Anatomy of a fighting machine

Build order, inside out. If layer 1 and 2 do not work alone, armour will not save the robot.

1. **Frame.** Cast or machined beams on the bone axes: waisted struts, ribbed spine, pelvis casting. Dark metal. Visible in 25 to 40 % of the silhouette's interior: waist, elbows, knees, armpits, behind the calf.
2. **Drives.** Rotary actuators at hip, shoulder, elbow and knee: finned housing, output flange with a bolt circle, bearing. Hydraulic cylinders where linear force is needed: behind elbow, knee and ankle, beside the spine. Both cylinder ends sit on lugs that are bolted to the frame.
3. **Lines.** Hoses and looms run from a source to a consumer: pump or pack on the back, over the shoulder, along the limb, into the drive. They have fittings, clamps and slack at joints. No decorative cables.
4. **Armour.** Curved plates, 5 to 10 mm thick, on standoffs 8 to 20 mm above the frame. Nested: a lower plate disappears under the next, shingled away from the expected impact.
5. **Skin.** Paint, stencils, wear.

Rules of thumb:

- **Load path.** Trace the force of a punch: fist, wrist bearing, forearm strut, elbow axle, upper arm, shoulder drive, chest frame, spine, pelvis, rear leg, floor. Every joint on it needs an axle at least as thick as 40 % of the strut.
- **Clearance.** A plate may not cross a joint. It ends 10 to 25 mm before the axle, or splits and overlaps.
- **Range.** Elbow 0 to 140°, knee 0 to 135°, hip flexion 0 to 120° (high kicks), shoulder free. Check extremes before detailing.
- **Hands** have five fingers, three phalanges each, knuckle axles, rubber pads and a plate on the back. Size 1.1 to 1.6 times human depending on the robot.
- **Feet** have a sole with tread, a hinged toe and an ankle with a rear cylinder.
- **Heads** are sensor housings: optics behind a bezel or glass, a protected jaw, neck with visible actuation. An expression comes from brow angle and shutter lids, not from a painted face.

### Three scales of detail

| Scale | Size | Share of effort | Examples | Carried by |
|---|---|---|---|---|
| Primary | over 15 cm | 50 % | silhouette, plate shapes, gap between masses | geometry |
| Secondary | 1.5 to 15 cm | 35 % | panel splits, vents, cylinders, hubs, brackets, hoses | geometry, normal map |
| Tertiary | under 1.5 cm | 15 % | bolts, engraved lines, stencils, scratches, cast grain | normal, roughness and colour maps |

Distribution is 70/30: calm surfaces beside dense mechanics. Never spread detail evenly. Put density at joints, flanks and back; keep chest, thigh and shin plates calm so that light can travel over them.

Panel gaps are 1.5 to 3 mm, engraved border lines sit 6 to 10 mm inside an edge, bolt heads are 8 to 14 mm. These sizes are fixed for all robots: they give scale. A bigger robot has more bolts, not bigger ones.

## 4. Proportions and silhouettes

Height is to the top of the head, without crests. Gameplay treats every robot the same (about 2 m, body gap 1.14 m between centres), so mass goes into width, limb thickness and posture, **not** into reach. Shoulder width is the distance between shoulder joints. Values are targets for `Skeleton(...)`.

| Robot | Height | Shoulder joints | Leg (hip joint) | Head | Hand scale | Mass read | Posture |
|---|---|---|---|---|---|---|---|
| VOLT | 1.96 | 0.54 | 0.90 | 0.24 | 1.55 | 420 kg | high boxing guard, chin down |
| RONIN | 1.98 | 0.48 | 0.98 | 0.23 | 1.10 | 310 kg | deep side stance, one hand at the hip |
| HALO | 2.06 | 0.42 | 1.06 | 0.22 | 1.00 | 180 kg | upright, on the balls of the feet |
| TITAN | 1.94 | 0.68 | 0.80 | 0.22 | 1.70 | 900 kg | wide, forward, arms hang to the knee |
| VIPER | 1.90 | 0.42 | 0.96 | 0.23 | 1.10 | 210 kg | low, twisted, head forward |
| ECHO | 1.92 | 0.42 | 1.04 | 0.22 | 1.05 | 190 kg | light bounce, hands low |
| FROST | 1.98 | 0.54 | 0.92 | 0.23 | 1.25 | 480 kg | square, planted |
| ANUBIS | 2.04 | 0.47 | 1.02 | 0.25 | 1.15 | 290 kg | upright, slow, one open palm |
| BRASS | 1.94 | 0.60 | 0.82 | 0.26 | 1.60 | 700 kg | barrel chest, leaning back |
| ONYX | 2.02 | 0.58 | 0.94 | 0.24 | 1.45 | 540 kg | hunched, claws open |

### VOLT, the boxer
- **Read:** construction-yard heavyweight. Big gloves, thick neck, one great optic.
- **Shape:** rounded trapezoids. Deep forearms that grow towards the fist; short ribs; broad boots. Head is a low dome with a single 90 mm lens under a brow plate, two stub antennas.
- **Build:** forearm houses a visible recoil cylinder and coil pack, which is the source of Circuit Breaker. Knuckle guard is a separate machined bar on dampers.
- **Finish:** industrial yellow (#E3A008), charcoal frame, bare steel knuckles. Stencil V-01, hazard edge on the gloves only. Light: cyan-white.
- **Signature element:** gloves.

### RONIN, the samurai
- **Read:** laminated armour over a lean machine, a wide kasa hat, crescent horns.
- **Shape:** layered horizontal lamellae (shoulder sode, tassets) over narrow, long limbs. The hat is the widest line of the silhouette and hides the eyes: a slit visor glows below the brim.
- **Build:** lamellae are 3 mm steel strips on cords of braided cable, each tasset swings on its own bone. A sheathed blade rail on the left hip feeds the Crimson Arc.
- **Finish:** deep urushi red lacquer (#7E1016) with high gloss, blackened iron, aged gold edges, off-white cloth scarf edge, rope belt. Kanji 浪 on one shoulder.
- **Signature element:** hat line and scarf.

### HALO, the angel
- **Read:** aerospace instrument. Weightless, precise, a little cold.
- **Shape:** long legs, narrow waist, blade feet, four to six feathers per side that fold like a control surface. The halo is an antenna ring carried by three thin struts, not a floating torus.
- **Build:** ceramic shells with 1.5 mm gaps over titanium lattice. Feathers are carbon blades with a light guide edge and individual hinges. Thrusters in calves and back.
- **Finish:** white glazed ceramic (roughness .16), satin titanium, small navy marks, light: pale cyan, only at feather edges, ring and optic.
- **Signature element:** wing fan.

### TITAN, the tank
- **Read:** armoured vehicle that stands up.
- **Shape:** cubic shoulders wider than the hips by a factor of two, head sunk between them, forearms like bollards, short legs, wide track-like feet.
- **Build:** 40 mm plate read: visible cut edges, weld beads, lifting eyes, reactive blocks. Piston groups in twos. Exhausts on the back.
- **Finish: Titan is the old, rusty one.** Decades outdoors. The olive (#4C5530) survives only in patches on large plates, faded and chalky, lifting in flakes at the edges; everything else is rust in real layers: dark brown scale, orange bloom, pitting, streaks that run down from bolts and seams, holes rusted through at thin edges with the frame visible behind. Bare bright metal only where parts rub (joints, piston rods, palms, knuckles). Mended again and again: weld beads, patches of other colours, one shoulder block that came from another machine, a replaced finger, a strap that holds a plate. Moss and a small plant in a shoulder joint that he takes care of. Stencil T-03 hardly readable, one of two amber sensor lamps weak and flickering. He creaks, rust dust falls at every hard hit and flakes break off, but he is heavy and strong, never pitiful. Rust follows water, gravity and wear, no even noise.
- **Signature element:** shoulder blocks.

### VIPER, the cobra
- **Read:** reptile strike. Hood, long spine, hooked fingers.
- **Shape:** S-curve from head to tail; overlapping scale plates that shrink along limbs; the hood opens with six ribs and a membrane.
- **Build:** visible articulated vertebrae from skull to tail (8 tail bones). Two-stage jaw with fangs. Forearms carry injector claws.
- **Finish:** green anodised aluminium (#0C6A52) that shifts to teal at grazing angles, black elastomer between scales, acid yellow optics, translucent hood membrane.
- **Signature element:** hood.

### ECHO, the rabbit kicker
- **Read:** sprint prosthetics and sport shoes. Playful, but engineered.
- **Shape:** thighs and lower legs are the largest masses; tiny torso; two tall ears that trail.
- **Build:** exposed coil-over dampers at the ankles, leaf springs at the heels, sole with a replaceable strike pad and pressure ring. Ears are radar blades with a two-joint base.
- **Finish:** satin magenta (#B3246C) with white polymer and dark graphite; worn soles. Light: ice blue in soles and visor.
- **Signature element:** boots.

### FROST, the sentinel
- **Read:** cryogenic plant with ice that really grows on it.
- **Shape:** heavy square shoulders, layered ice crest on head, shoulders and forearms.
- **Build:** insulated tanks and frosted pipes feed the forearms; ice grows from valves and cold plates, always from a source, always away from joints.
- **Finish:** pale blue enamel (#4F86B8), white insulation, aluminium with frost bloom. Ice: transmission look, roughness .08 with cloudy cores, no glow.
- **Signature element:** ice crest, cold vapour that falls.

### ANUBIS, the pharaoh
- **Read:** temple guardian cast in black metal.
- **Shape:** tall jackal head with 28 cm ears and long muzzle; broad collar; long loincloth and split cape made of thin metal slats.
- **Build:** collar is a ring of 24 leaves on hinges. Slats hang on chains of bones. A gravity coil sits in the right palm.
- **Finish:** black bronze (roughness .32), brushed gold inlay (never flat yellow), lapis enamel, sand in the recesses. Light: turquoise, eyes and palm only.
- **Signature element:** ears and collar.

### BRASS, the steam slugger
- **Read:** locomotive engineer's boxer.
- **Shape:** boiler torso with riveted hoops, two stacks, one giant piston fist, bowed legs.
- **Build:** real steam logic: firebox, boiler, valve gear, crosshead and slide rods on the right arm. Gauges have needles on bones. Rivets in rows with a constant 32 mm pitch.
- **Finish:** burnt orange enamel (#93410F) over copper and polished brass, soot near the stacks, water stains, green sight glass. Light: fire glow from inside, optics green.
- **Signature element:** piston arm and stacks.

### ONYX, the demon
- **Read:** forged weapon, not a monster suit.
- **Shape:** hunched wedge, one broken horn and one long horn, asymmetrical shoulder with a furnace eye, claws to the knee.
- **Build:** overlapping forged plates with hammered faces, spikes that are ground blades with bright edges. Heat glows in the seams only, near the core.
- **Finish:** blackened steel (roughness .42) with satin edges, dark crimson enamel, ember light.
- **Signature element:** horn and shoulder.

## 5. Material library

Values are for the base layer, before the wear layers. Colours are linear Rec.709. All are available as `materials.LIB` or `materials.paint(...)`.

| Material | Base colour | Metalness | Roughness | Surface | Used for |
|---|---|---|---|---|---|
| Painted armour, satin | robot colour, max .80 | 0 | .30 to .42 | fine orange peel, 0.06 mm | main plates |
| Painted armour, matte | robot colour | 0 | .55 to .65 | none | TITAN, stage hardware |
| Lacquer | deep, under .35 | 0 | .16 to .22 | mirror-smooth, broad waves | RONIN, BRASS |
| Primer rim | .20 .19 .17 | 0 | .70 | shows as a thin line round chips | under paint |
| Machined steel | .60 .585 .56 | 1 | .27 | brushed streaks | flanges, joints, bolts |
| Gunmetal | .235 .235 .245 | 1 | .38 | satin | frame |
| Cast iron | .17 .165 .16 | 1 | .52 | sand grain | heavy housings |
| Cast aluminium | .60 .60 .60 | 1 | .46 | light grain | motor housings |
| Black oxide | .07 .07 .075 | 1 | .42 | polished edges | cylinders, fasteners |
| Hard chrome | .72 .72 .73 | 1 | .09 | clean, thin oil film | piston rods, balls |
| Titanium | .42 .385 .345 | 1 | .33 | temper colours near heat | HALO, exhausts |
| Brass / copper / gold | .78 .50 .17 / .86 .42 .27 / .95 .62 .22 | 1 | .30 / .28 / .22 | dark oxide in cavities | fittings, BRASS, inlays |
| Anodised aluminium | colour, .05 to .6 | 1 | .30 to .36 | even, no chips, scratches show bright | VIPER, details |
| Ceramic glaze | .78 .79 .80 | 0 | .16 | none | HALO |
| Rubber | .020 .020 .022 | 0 | .68 | fine grain | hoses, soles, pads, seals |
| Polymer | .045 .047 .052 | 0 | .46 | light grain | inner head shells |
| Braided sleeve | .055 .055 .060 | 0 | .48 | weave 1.5 mm | cables |
| Cloth | colour | 0 | .85, sheen .5 | weave | scarf, loincloth |
| Cover glass | .90 .95 1.0 | 0 | .03 | IOR 1.5, reflection only | optics |
| Emitter | light colour | 0 | n/a | 3 to 6 times white, paler core | optics, status |

Limits: no base colour below .008 or above .85, no pure hues (keep the smallest channel at 4 % of the largest or more), metalness is 0 or 1 except in dirt transitions.

## 6. Wear logic

Wear tells where a machine is touched. In order of strength:

1. **Contact:** knuckles, forearm guards, shins, toe caps, shoulder tops. Paint gone in patches, steel polished, dents.
2. **Edges:** chips follow edges in irregular runs of 5 to 40 mm with a primer rim. Never an even white outline.
3. **Handling:** bright rings around bolts, fingerprints and smudges in roughness only.
4. **Fluids:** oil below cylinder seals and drives, thin dark runs of 20 to 80 mm straight down in the rest pose.
5. **Dirt:** dust in grooves and under overlaps, from the feet up; none on faces that rub.

At fight start 3 to 6 % of the painted area is chipped (HALO 1 %, TITAN 12 %). During a fight the runtime raises the wear threshold of the baked wear mask (`_wm` red) per module, so the same scars grow instead of a new texture fading in. Heavy damage adds soot at wounds and exposed frame.

## 7. Damage look

- A lost part leaves a **torn joint**: ragged sleeve, broken shaft, 5 to 7 hanging cables with copper ends, burnt core. The fracture face glows orange for about 4 s, then cools to dark; sparks fire in short bursts.
- The detached part is the real module with its own torn end. It lands heavily, bounces once and stays until the round ends.
- Leg armour loss reveals the full strut, cylinder and hoses. That is why they are always modelled.
- Fluid is dark hydraulic oil with a visible sheen, not blood and not neon.

## 8. Light and lens

**Camera.** v1's framing stays: eye 7 m from the fight plane, looking down 8.5°, vertical field of view 28.6° at fight start (a 47 mm full-frame lens), opening to 49° when fighters are at opposite walls. Select, intro and victory shots use 60 to 100 mm. Depth of field: none during fights except a slight softening of the far backdrop (built into it); f/2.8 look for intro and victory only.

**Exposure.** Filmic tone curve with a soft shoulder (AgX-like). A white plate in key light sits at 75 to 80 % display, black rubber at 3 to 5 %. Emitters are the only values that clip.

**Fighter light, all arenas.**
- Key from the camera side, 35 to 50° high, 30 to 45° off axis. It shapes chest and thighs.
- Two rims from behind, one stage-coloured, one near neutral. They draw the silhouette and may be 1.5 stops over the key.
- Fill comes from the probes. Key to fill ratio 3:1 to 5:1.
- Long soft reflection shapes (windows, softboxes, sky gaps) matter more than light count: they make metal look like metal. Each arena's reflection probe must contain at least two.

**Separation rule.** In a greyscale thumbnail, fighters differ from the background by at least 20 % value along two thirds of their outline. The stage's middle band (0.4 to 2.2 m high) stays calm and low in contrast.

**Post.** Subtle bloom (only values above 1, radius under 3 % of the height), slight vignette, faint grain under 1.5 %, optional anti-aliasing resolve. No chromatic aberration, no scan lines, no dirt mask, no screen-space effect that costs more than it shows.

## 9. Arenas

Every arena is a real place with a plausible floor, a human scale reference (door, railing, step) and three depth layers: stage 0 to 4 m, middle ground 4 to 25 m, far 25 m and beyond. The fight floor is flat, dry enough to read feet, with 1 to 3 m tiles that show movement.

| Arena | Place | Time and key | Shadow side | Accents | Air |
|---|---|---|---|---|---|
| Neon Heights | Rooftop helipad of an old Tokyo-like tower, wet concrete, air units, sign scaffolds | Night after rain. Key 4300 K floodlight, camera left | deep blue-grey 9000 K sky | magenta sign (camera right rim), cyan strip far left, sodium windows | thin mist between towers, drizzle in the light cones |
| Sunset Shrine | Stone court before a huge vermilion torii, maples, distant mountain | 12° sun at 3200 K from behind left, warm bounce from stone | violet sky, 8000 K | maple red, lantern gold | dust and leaves in backlight, valley haze |
| Ironworks | Casting hall, steel plate floor on a turntable, ladle and crane | Molten steel 1900 K from the right, cool skylight 6500 K from above | dark blue-green steel | orange pour, hazard paint | heat haze low, smoke layers, sparks |
| Earthrise | Hangar deck of a station with a panoramic window on Earth | Hard sun 5800 K through the window from the left | nearly black, blue earthshine as large soft fill | white hull, small amber signs | none in space, faint cold air at the deck vents |
| Lost Circuit | Flooded jungle ruin with a fallen stone colossus, moss-covered circuit slabs | Late morning sun 5200 K through leaves, broken patches | green-cyan bounce | teal light in the colossus' eye and in slab seams | sun shafts, pollen, waterfall mist |

**Colour scripts** (menu, fight start, last seconds, victory):

- *Neon Heights:* blue-grey, blue with magenta rim, rain gets heavier and signs flicker, one warm floodlight stays.
- *Sunset Shrine:* gold, orange-violet, sun touches the ridge and shadows lengthen, lanterns take over.
- *Ironworks:* dark with a slit of orange, balanced, ladle pours at low health and the hall turns orange, steam cools it to blue.
- *Earthrise:* black and white, sun at 40°, Earth's terminator passes and blue wins, city lights at the window.
- *Lost Circuit:* misty green, sunny, cloud shadow and teal seams wake up, full sun.

The change is slow (over 20 s) and only touches dynamic lights and the grade, because GI is baked.

Hybrid light: bakes hold sun, sky, signs and bounce at neutral exposure. Sign flicker, ladle pour and floodlight are extra dynamic lights at up to 30 % of the baked energy, so the bake never looks wrong.

## 10. Motion

- Heavy machines accelerate hard and **stop** hard: anticipation, 2 to 4 frames of travel, contact, short metallic overshoot (1 to 3°), settle in 6 to 10 frames.
- Hips lead, then chest, then shoulder, then fist. The rear foot pushes against the floor and pivots.
- Secondary bones (scarf, ears, tail, antennas, tassets) are simulated and stay under 15 % of the body height in displacement.
- Idle: servo micro-corrections, breathing of the waist bellows of 4 to 6 mm, optics scan. No bobbing on the spot.
- Contact frames, reach and duration are fixed by the engine. See the table in the contract.

## 11. Effects

Physical first: sparks (short 1/60 s streaks, white-yellow to orange, bounce once), metal flakes in paint colour, oil droplets, dust pushed out of the floor, a brief light on both bodies. Hit size follows the engine's damage, not the button.

| Signature | Element | Material |
|---|---|---|
| Circuit Breaker | coil discharge along the forearm, arcs to the target | thin branching arcs, white core, cyan fringe |
| Crimson Arc | a sheet of hot metal dust in a crescent, front at `wavefront()` | red-orange embers, refraction |
| Ascension | thruster lift, dust ring, feather edges flare | shock diamonds |
| Aftershock | floor plates jump along the wave front, dust wall | real debris, no neon |
| Sidewinder | sparks from the hip plate, venom vapour | thin green vapour |
| Rebound | spring release, pressure ring from the sole | air distortion |
| Cold Snap | ice grows along the floor to the target, then shatters | refractive ice, falling fog |
| Gravity Well | light bends, dust and flakes orbit the palm | refraction, dark core |
| Boiler Punch | valves open, steam jet, crosshead slams | dense white steam, lit |
| Rift Claw | glowing cuts that cool in the air | ember trails |

Limits: an effect may cover a fighter's face for at most 3 frames; full-screen flashes are not allowed; additive layers over one pixel: 4 or fewer. Colour-blind safe: hit, block and parry differ in shape (radial, flat fan, thin ring), not only in colour.

## 12. HUD and menus

Broadcast graphics for a machine sport: thin, exact, calm.

- Health bar: 6 px high frame, cut end, segment ticks every 25 %. Fill warm white, recent loss in amber draining after 0.4 s, below 35 % the fill turns signal red. Side colours: left warm white with a yellow key line, right with a coral key line.
- **Module read-out** under the bar: a small line drawing of the robot with head, arms, legs. Intact, damaged, lost are shown as outline, half, gap. It replaces text such as "R ARM LOST".
- Signature: a ring that fills next to the name.
- Type: a condensed grotesk, upright, tabular numerals for the clock. No outlines, no skew, no scan lines. Minimum size 14 px at 1080p.
- Callouts (Counter, Guard broken) appear beside the bar for 0.7 s in one line. The centre of the screen belongs to the fighters.
- Select screen: the real models in the arena's light, on a dark set, key light follows the selection. Portraits are renders with the same rig.

## 13. Review checklist

Reject an asset if one answer is no.

1. Silhouette names the robot at 200 px.
2. Every plate has a mount, every joint a drive, every hose two ends.
3. There are at least three clearly different roughness levels in any 30 cm crop.
4. Edges catch light; no facet is visible in the outline at the gameplay camera.
5. Calm and dense areas are both present.
6. Under 2 % emissive area.
7. Feet stand on the floor; the stance could hold the mass.
8. The head, arm and leg loss states look like broken machines.
9. It holds at 1:1 in the gameplay camera **and** at the select-screen distance.
