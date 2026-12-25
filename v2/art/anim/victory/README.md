# Victory moves

What a winner does after the last blow. The ideas for all ten robots: `v2/docs/VICTORY.md`.

| File | What |
|---|---|
| `base.py` | helpers: `@move(name, frames, hold)`, lens lids, the endless hold after a move |
| `volt.py` | Volt's ten: clips, `TABLE` (chance, damage), `CAMERA` (keys per move), `extra` (his lens shutters) |
| `brass.py`, `viper.py`, `halo.py`, `titan.py`, `echo.py`, `ronin.py`, `frost.py`, `anubis.py`, `onyx.py` | their ten each, same parts, plus `post(glb)` for parts the solver does not know |
| `layers.py` | those parts: Halo's wings and ring, Viper's hood, jaw, fangs and tail, Titan's flaps, hatches, visor and beacon, Echo's ears, lids and heel springs, Ronin's hat, blade, skirt, scarf and thumb; `loose` lets a part leave the body (Halo's feather) |
| `cook.py` | solves everything and writes `victory_<robot>.kba` and `victory.txt` into the engine's clips folder |
| `check.py` | floor penetration, foot sliding, parts passing through each other |
| `sheet.py` | quick contact sheet straight from the solver, without the engine |

`check.py` and `sheet.py` take the robot from `KB_BODY` (default `volt`), its model work dir from `KB_ANIM_WORK`.

## Add a robot

1. Write `<robot>.py` with the same four parts as `volt.py`. Start from the fighting stance (frame 0 is set for you); 60 to 150 frames, 30 per second.
2. `KB_ANIM_WORK=<work dir with the robot's model> python3 cook.py [ENGINE] <robot>`. The work dir is the one `export_clips.py` uses.
3. Look at it: `/fight/<robot>/titan/neon_heights?victory=<move>`.

No engine code is needed. Bones that a clip pack does not hold (lids, valves, hood, feathers) are moved by lines in the table: `bone <name> <frame> x y z rx ry rz`, metres from rest and degrees.

## Steam, dust and fire

Two more tables per robot module, both written into `victory.txt` and played by the engine in the rhythm of the clip:

- `AIR[move] = [(kind, from, to, again, strength, bone, x, y, z, dx, dy, dz), ...]`: kinds `jet`, `puff`, `smoke`, `thread`, `cloud`, `leak`, `stamp`, `rivet`. `again` repeats it every so many ticks, also during the hold; 0 plays it once.
- `FIRE[move] = [(frame, gain), ...]`: how far Brass's fire swells.

`settle` in `cook.py` leans the last frames of a move over to the first frame of its hold, so the seam stays under 4 degrees; `src/anim/victory_test.sh` in the engine checks it. `BONES[move]` holds extra `bone` lines, computed in `post`.

## Damage

`TABLE[move]['without']` lists the losses that rule a move out: `a` `b` arms, `c` `d` legs, `h` head. With a lost leg the engine puts the upper body of the move on the one-legged or sitting pose; without legs it sets him on the floor. `variant={'cd': 'other_clip'}` plays another clip instead.

## The end pose goes on

`BEATS[move]` in a robot's file (format: `beaten` in `base.py`) gives the endless loop after a move a second small beat: 240 frames instead of 120, offsets on top of the breathing, sounds and vapour of its own. `B.living(AIR, FIRE, glow)` is then the last line of the file. In `AIR` a fifth value `again` other than 0 repeats a source to the end of time, through the hold too: use it only for the loop.
