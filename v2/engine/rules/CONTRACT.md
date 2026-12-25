# Version 2's own fight engine: contract

State of this file: FINAL, rules and values. fight3.cpp sha1 4372538c5164ad8a6e44f2ea9b67ee4bab45477a, fight2.wasm sha1 deb5f654e468c23c268d4e6886fd64b110352fd5. Against the first copy of this file only the numbers of Titan and Viper changed (see "Rules for all ten"), and damage values. One bug fixed since c5c72bb6: a late choice of Viper now makes the move longer (see his row), so he never jumps to the other side in one tick. After ed3f91cb a last correction of VALUES only (damage, stun, recharge, damage taken, push of Halo and Viper): `changes.txt` lists all of them, old and new. No start, active, duration, reach, window or word changed.

## Files (all in this folder)

* `fight3.cpp`: the source with the present values. `fight2.wasm`: built from it, a working copy.
* Build and check: `zsh make2.sh` (needs Homebrew llvm@22 and lld@22). It compiles, compares 400 random fights of the wasm with the native program and prints the two sha1.
* `rules.py` writes `fight2.cpp` out of the old source (`fight0.cpp`, equal to the live fight.cpp); `bake.py tune_final.txt` puts the first values in (`fight3_ed3f.cpp`), `bake7.py w2.txt` the last ones and writes `fight3.cpp`. Change rules in rules.py only, never in fight3.cpp.
* `timeline.cpp`: prints the list of ticks below. `zsh wasm.sh SOURCE TARGET` only compiles.
* `texts.js`: the text lines. `ai/`: the ten minds for this engine (final). `ai_before/`: the live minds.
* Version 1 and online play keep `fight.wasm`. Version 2 must load its own file under its own name. fight2.wasm does not work with code that knows 75 words, and the other way round.

## Exports

`reset(p, c, level, seed)`, `step(keys0, keys1)`, `state()`, `rating(id, field)`, `wavefront(id, frame)` as before, 30 ticks a second. New:

* `soft(sides)`: bit 0 left, bit 1 right. Says that the keys of this side come from a computer outside, so its blows are softened as those of the built-in cpu(). Set it right before `step`, back to 0 right after it: `w.soft(2); w.step(player, computer); w.soft(0)`. It is not part of the state and `reset` does not clear it. `fairStep` in `ai/step.js` does this; the old way of lifting the health before the step does not work any more, because damage is no longer a whole number.
* Damage and health are now fractions (138.3). Round them where they are shown.

## The 87 words

f = Float32, i = Int32, at the address `state()`. Words 0 to 74 have the place and meaning they have in version 1.

| word | type | what | range |
|---|---|---|---|
| 0 | f | ticks left | 5400 to 0 |
| 1 | f | freeze, hit stop in ticks | 0 to 7 |
| 2 | f | result | 0 running, 1 left won, 2 right won, 3 draw |
| 3 | f | event counter, goes up by 1 with every contact | 0, 1, 2, ... |
| 4, 5 | f | contact point x, y | |
| 6 | f | kind: the action that hit, 1 = guarded | 1, 5 to 10, 15, 16, 26 to 29 |
| 7 | f | attacker | 0, 1 |
| 8 to 26 | | left robot, see below | |
| 27 to 45 | | right robot | |
| 46 | f | feedback | 0 none, 1 timed guard, 2 punish, 3 anti air, 4 guard broken, 5 counter, 6 clash |
| 47, 48 | i | guard lock | |
| 49 to 52 | f | throw origin, victim origin, landing, throw direction | |
| 53, 54 | f | jab side | |
| 55 to 57 | f | left robot: left arm, right arm, leg armour | arm lost at 28, legs weak at 26 |
| 58 to 60 | f | right robot, the same | |
| 61, 62 | f | strain of the guard | 0 to 48, breaks at 48 |
| 63, 64 | i | throw grace | |
| 65, 66 | f | chill: ticks the robot is slowed by Frost's lance | |
| 67, 68 | i | wake protection | |
| 69 to 71 | f | left robot: head, front leg, rear leg | lost at 32 |
| 72 to 74 | f | right robot, the same | |
| **75 to 80** | | **signature of the left robot, new** | |
| **81 to 86** | | **signature of the right robot, new** | |

Robot, first word b = 8 or 27: +0 x, +1 y, +2 face (1 right, -1 left), +3 health (0 to 150), +4 action, +5 frame, +6 duration, +7 vx, +8 vy, +9 combo, +10 flash, +11 type (0 Volt to 9 Onyx), then i: +12 last keys, +13 buffer, +14 ttl, +15 used (0 not yet touched, 1 hit, 2 guarded or turned aside), +16 airUsed, +17 chain, and f: +18 recharge of the signature in ticks.

New words, first word s = 75 or 81:

| word | type | name | meaning and range |
|---|---|---|---|
| s+0 | f | stage | 0 nothing yet. 1: the blow has touched and the choice is open (Viper after a hit, Echo). 2: the choice has been taken. 3: Echo springs back. Stays 2 during the added Upper (Volt) and Dive (Halo). Back to 0 at the end |
| s+1 | f | hold | Ronin: 0 to 23, ticks the pose has been held; below 0 ticks still to wait after a blow was turned aside. Anubis: 0 to 24 ticks held. Volt: 1 = this rush was started with a full coil. Brass: the pressure used in this blow, 0 to 5. Onyx: from stage 2 on the frame at which the second claw is out. Viper: from stage 2 on ticks until he is on the other side, 14 to 0. Only valid while the action is the signature (or the added blow): it is not cleared afterwards |
| s+2 | f | charge | Volt: coil, 0 to 3, one per clean jab or low jab; 3 = full; emptied when a rush starts with a full coil. Brass: gauge, 0 to 5, one per blow given, taken or guarded (not his own signature); emptied when he presses the button. The others always 0. Neither is cleared by being hit |
| s+3 | f | ice | Frost: x of the middle of the ice patch, -4.3 to 4.3 |
| s+4 | f | melt | Frost: ticks until the ice has melted, 102 to 0. 0 = no ice. The patch reaches 0.6 m to each side and slows only the OTHER robot on the ground, to 62 %. It melts on during any later action, but not during hit stop |
| s+5 | i | lock | the directions that were already held when the button was pressed (1 left, 2 right). Such a direction counts only after it was let go |

## Rules for all ten

* A plain press gives the whole move. The choice is a bonus.
* A direction (forward, back) counts only when it is pressed AFTER the button. Whoever walks into the move with a direction held changes nothing; that direction counts only after it was let go and pressed again. The opposite direction counts at once.
* The frame of the action stands still while a pose is held (Ronin, Anubis: frame 10) and while Ronin waits after turning a blow aside. **Pictures: do not add the part of the tick between two steps to the frame then**, or the robot trembles. Test: hold (s+1) changed and frame did not.
* During hit stop (word 1 above 0) nothing advances, but keys are remembered.
* Kind (word 6) of the added blows: Volt's finale 15 (Upper), Halo's encore 10 (Dive), Onyx' second claw 16 again. To tell them from the normal blows: stage of the attacker is 2 at that moment.
* The event counter goes up a second time for the added blow. A blow turned aside by Ronin is an event with kind 1, feedback 1, attacker = the one who struck, stage of Ronin 2.
* Titan's wave: only when the other one is farther than 1.5 m in the frames 17 to 20, otherwise the fists hit. Between 1.3 and 1.7 m a high and a low guard both work.
* **Start, active and duration changed against version 1 for two signatures:** Titan {17, 18, 50} (was {22, 18, 55}) and Viper {12, 10, 41} (was {8, 10, 37}). The picture engine keeps copies in `src/fight/match.cpp`, rows 19 and 20. The other eight are as before. The reach of the three waves did not change, so `src/fx/moves.h` is right as soon as `moveTiming()` is.

## The ten moves

Input: button = Signature. Text = one line for the move list. The ticks are further below.

| robot | input for the choice | when | what is to be seen |
|---|---|---|---|
| Volt, Circuit Breaker | button again (coil must be full) | after a hit, up to the end of the rush | three jabs light the coil step by step; the finale is an uppercut (action 15, 46 ticks), then 12 ticks of pose. He is open during the pose |
| Ronin, Crimson Arc | keep the button down | from frame 10, at most 23 ticks | hand on the hilt, blade a little out, the light on the blade grows; the cut comes 13 ticks after letting go. A held cut weighs more on a guard |
| Ronin | nothing | frames 5 to 12, hold at most 3 | a normal high or middle blow from the ground glances off the sword, the striker reels back, the cut comes about 26 ticks later |
| Halo, Ascension | direction, or Kick | after a hit, in the air (Kick: above 0.5 m, once) | direction: glides away or stays close. Kick: she turns over and dives (action 10), then 24 ticks of recovery on the floor |
| Titan, Aftershock | forward | frames 5 to 13 | one heavy step in while the fists are up. Close: both fists come down on the other one, NO wave. Far: the wave along the floor |
| Viper, Sidewinder | forward | after a hit, up to frame 25 | slides on under him in 14 ticks and rises behind him, both turn round. The move lasts at least 23 frames from the choice, so up to frame 48 after the latest choice (read `duration`, do not assume 41). Guarded: he lies in front of the guard 8 ticks longer |
| Echo, Rebound | forward | after a hit; must be down when the hit stop of 7 ticks ends, so press it during the stop | she kicks off and flies over the head, lands behind, the other one is dizzy 12 ticks longer. Plain: she springs back about 2.5 m. Guarded: a short spring, lands close, long open |
| Frost, Cold Snap | back | up to frame 14 | the lance is the same; a patch of ice grows 3.6 m ahead, with back 1.7 m ahead |
| Anubis, Gravity Well | back | up to frame 14 | palm turned out: pushes the other one about 2 m away instead of pulling him |
| Anubis | keep the button down | from frame 10, at most 24 ticks | the palm draws the other one slowly nearer (1.3 to 3.4 m); held pull weighs more on a guard. Both choices together are possible |
| Brass, Boiler Punch | forward | frames 3 to 16 | gauge and steam grow with every blow in the fight; he walks slowly while winding up. More pressure = more steam, light and damage (15 + 2 per step) |
| Onyx, Rift Claw | button again | after a hit or a guard, up to frame 24 | first claw up, second claw down 9 ticks later (15 after a guard). Both launch. With 52.5 health or less the second one heals 5 |

### Text lines

* **Volt**: Three clean jabs charge the coil. Then press again after a hit for the uppercut. New short name: "Rush punch, then an uppercut". New note: "Each clean jab or low jab brings Circuit Breaker back sooner. Average armour."
* **Ronin**: Hold the button to wait, let go to cut. A blow that meets the sword is turned aside.
* **Halo**: After a hit, steer the landing with a direction or press Kick to dive on the other robot. New short name: "Rising launch". New note: "Steer a jump before attacking. Hard punches on the ground and in the air, fragile armour."
* **Titan**: Close up both fists come from above, guard high. From afar a wave runs along the floor, jump it. New short name: "Fists close, shockwave far".
* **Viper**: After a hit, hold forward to slide through and come up behind the other robot.
* **Echo**: After a hit, hold forward to jump over the head. The other robot stays dizzy for longer.
* **Frost**: Leaves ice on the floor that slows every step. Jump over it or wait until it melts. New short name: "Ice lance and a patch of ice". New note: "Reinforced guard, hard throws and kicks. Slow footwork."
* **Anubis**: Hold the button to draw the other robot in. Press back to push it away instead. New short name: "Gravity pull or push". New note: "Hard throws and mobile footwork. Light limb protection."
* **Brass**: Every blow given or taken adds steam and power. Press forward to walk while winding up. New short name: "Piston strike with steam". New note: "Toughest armour and hard throws. Light blows, vulnerable legs."
* **Onyx**: Press again after the first claw for a second one. It heals Onyx when badly hurt. New short name: "Claw, and a second claw".

## Where the values are

* `Move moves[]`, rows 16 to 25 in fight3.cpp: start, active, duration, damage, stun, reach, push of the ten signatures.
* `Style styles[]`: walking speed, jump, ..., recharge, and the four new numbers tough, light, heavy, grip (damage taken, jabs, kicks and big punches, throws).
* `Extras extra`: everything about the choices (finale, encore, fists, second claw, holding times, push, pressure, dizziness, ice).
* `tune_final.txt` and `w2.txt` hold the steps from which bake.py and bake7.py make these three.

## Limits known today

* Volt's and Halo's signatures start faster than anybody can react to at close range, as in version 1.
* Halo's encore can miss; then she has the same 24 ticks of recovery after landing.

## Ticks, measured in the engine (`timeline.cpp`, the choice pressed as early as possible)

"d" is the distance of the two. Start is tick 1. Both stand still unless the line says otherwise. Hit stop is included in the ticks, not in the frames.

```
Volt, plain, coil empty (distance 1.5)
  tick   0 frame  1 d 1.50: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 1.50: act Signature (36 ticks)
  tick  11 frame 10 d 1.14: CONTACT kind Signature damage 9.7 freeze 7 | other Hit
  tick  40 frame 32 d 2.89: | other Idle
  tick  44 frame  0 d 2.89: act Idle (0 ticks)

Volt, coil full, second press after the hit (distance 1.5)
  tick   0 frame  1 d 1.50: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 1.50: act Signature (36 ticks)
  tick  11 frame 10 d 1.14: CONTACT kind Signature damage 9.7 freeze 7 | other Hit
  tick  19 frame  0 d 1.43: act Upper (46 ticks) stage 2
  tick  28 frame  9 d 1.23: CONTACT kind Upper damage 4.3 freeze 7
  tick  56 frame 30 d 2.45: | other Air
  tick  63 frame 37 d 2.83: | other Idle
  tick  72 frame  0 d 2.83: act Idle (0 ticks) stage 0

Volt, guarded (distance 1.5)
  tick   0 frame  1 d 1.50: act Idle (0 ticks) | other Block
  tick   1 frame  0 d 1.50: act Signature (36 ticks)
  tick  11 frame 10 d 1.14: CONTACT kind guarded damage 0.0 freeze 3
  tick  40 frame  0 d 1.14: act Idle (0 ticks)

Ronin, plain, from afar (distance 3.5)
  tick   0 frame  1 d 3.50: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 3.50: act Signature (46 ticks)
  tick  25 frame 24 d 3.50: CONTACT kind Signature damage 9.7 freeze 7 | other Hit
  tick  54 frame  0 d 5.08: act Idle (0 ticks) | other Idle

Ronin, button held as long as possible (distance 3.5)
  tick   0 frame  1 d 3.50: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 3.50: act Signature (46 ticks)
  tick  12 frame 10 d 3.50: pose held
  tick  35 frame 11 d 3.50: let go, held 23
  tick  48 frame 24 d 3.50: CONTACT kind Signature damage 9.7 freeze 7 | other Hit
  tick  77 frame  0 d 5.08: act Idle (0 ticks) | other Idle

Ronin, a jab meets the sword (distance 1.4)
  tick   0 frame  1 d 1.40: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 1.40: act Signature (46 ticks)
  tick   5 frame  4 d 1.38: | other Jab
  tick  10 frame  9 d 1.32: stage 2 CONTACT kind guarded damage 0.0 freeze 6 feedback 1
  tick  32 frame 12 d 1.60: | other Idle
  tick  36 frame 16 d 1.60: CONTACT kind Signature damage 9.7 freeze 7 | other Hit
  tick  65 frame 38 d 3.18: | other Idle
  tick  73 frame  0 d 3.18: act Idle (0 ticks) stage 0

Ronin, guarded (distance 1.5)
  tick   0 frame  1 d 1.50: act Idle (0 ticks) | other Block
  tick   1 frame  0 d 1.50: act Signature (46 ticks)
  tick  16 frame 15 d 1.50: CONTACT kind guarded damage 0.0 freeze 3
  tick  50 frame  0 d 1.78: act Idle (0 ticks)

Halo, plain (distance 1.4)
  tick   0 frame  1 d 1.40: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 1.40: act Signature (43 ticks)
  tick   8 frame  7 d 1.34: leaves the floor
  tick  10 frame  9 d 1.28: CONTACT kind Signature damage 8.6 freeze 7 | other Hit
  tick  33 frame 25 d 1.85: | other Air
  tick  44 frame 36 d 2.24: lands
  tick  45 frame 37 d 2.21: | other Idle
  tick  51 frame  0 d 2.14: act Idle (0 ticks)

Halo, Kick after the hit: encore (distance 1.4)
  tick   0 frame  1 d 1.40: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 1.40: act Signature (43 ticks)
  tick   8 frame  7 d 1.34: leaves the floor
  tick  10 frame  9 d 1.28: CONTACT kind Signature damage 8.6 freeze 7 | other Hit
  tick  19 frame  5 d 1.35: act Dive (30 ticks) stage 2
  tick  27 frame 13 d 1.38: CONTACT kind Dive damage 8.6 freeze 7
  tick  42 frame  0 d 2.08: act Idle (24 ticks) stage 0 lands
  tick  50 frame  8 d 3.01: | other Air
  tick  52 frame 10 d 3.14: | other Idle

Halo, steered back after the hit (distance 1.4)
  tick   0 frame  1 d 1.40: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 1.40: act Signature (43 ticks)
  tick   8 frame  7 d 1.34: leaves the floor
  tick  10 frame  9 d 1.28: CONTACT kind Signature damage 8.6 freeze 7 | other Hit
  tick  33 frame 25 d 2.79: | other Air
  tick  44 frame 36 d 4.32: lands
  tick  45 frame 37 d 4.38: | other Idle
  tick  51 frame  0 d 4.62: act Walk (0 ticks)
  tick  52 frame  0 d 4.62: act Idle (0 ticks)

Halo, steered forward after the hit (distance 1.4)
  tick   0 frame  1 d 1.40: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 1.40: act Signature (43 ticks)
  tick   8 frame  7 d 1.34: leaves the floor
  tick  10 frame  9 d 1.28: CONTACT kind Signature damage 8.6 freeze 7 | other Hit
  tick  33 frame 25 d 1.24: | other Air
  tick  44 frame 36 d 1.14: lands
  tick  45 frame 37 d 1.14: | other Idle
  tick  51 frame  0 d 1.14: act Walk (0 ticks)
  tick  52 frame  0 d 1.14: act Idle (0 ticks)

Halo, guarded (distance 1.4)
  tick   0 frame  1 d 1.40: act Idle (0 ticks) | other Block
  tick   1 frame  0 d 1.40: act Signature (43 ticks)
  tick   8 frame  7 d 1.34: leaves the floor
  tick  10 frame  9 d 1.28: CONTACT kind guarded damage 0.0 freeze 3
  tick  40 frame 36 d 1.14: lands
  tick  47 frame  0 d 1.14: act Idle (0 ticks)

Titan, close: fists (distance 1.4)
  tick   0 frame  1 d 1.40: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 1.40: act Signature (50 ticks)
  tick  18 frame 17 d 1.40: CONTACT kind Signature damage 20.5 freeze 7 | other Hit
  tick  47 frame 39 d 3.32: | other Idle
  tick  58 frame  0 d 3.32: act Idle (0 ticks)

Titan, far: wave (distance 3.0)
  tick   0 frame  1 d 3.00: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 3.00: act Signature (50 ticks)
  tick  27 frame 26 d 3.00: CONTACT kind Signature damage 9.7 freeze 7 | other Hit
  tick  53 frame 45 d 4.89: | other Idle
  tick  58 frame  0 d 4.89: act Idle (0 ticks)

Titan, forward held: steps in (distance 2.2)
  tick   0 frame  1 d 2.20: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 2.20: act Signature (50 ticks)
  tick  18 frame 17 d 1.48: CONTACT kind Signature damage 20.5 freeze 7 | other Hit
  tick  47 frame 39 d 3.24: | other Idle
  tick  58 frame  0 d 3.19: act Walk (0 ticks)
  tick  59 frame  0 d 3.19: act Idle (0 ticks)

Titan, close, guarded (distance 1.4)
  tick   0 frame  1 d 1.40: act Idle (0 ticks) | other Block
  tick   1 frame  0 d 1.40: act Signature (50 ticks)
  tick  18 frame 17 d 1.40: CONTACT kind guarded damage 0.0 freeze 3
  tick  54 frame  0 d 1.74: act Idle (0 ticks)

Viper, plain (distance 1.8)
  tick   0 frame  1 d 1.80: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 1.69: act Signature (41 ticks)
  tick  13 frame 12 d 1.14: stage 1 CONTACT kind Signature damage 8.6 freeze 7 | other Hit
  tick  34 frame 26 d 1.86: stage 0
  tick  35 frame 27 d 1.85: | other Idle
  tick  49 frame  0 d 1.82: act Idle (0 ticks)

Viper, forward after the hit: through (distance 1.8)
  tick   0 frame  1 d 1.80: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 1.69: act Signature (41 ticks)
  tick  13 frame 12 d 1.14: stage 1 CONTACT kind Signature damage 8.6 freeze 7 | other Hit
  tick  21 frame 13 d 1.08: stage 2
  tick  27 frame 19 d 0.02: SIDES CHANGED
  tick  35 frame 27 d 1.30: | other Idle
  tick  49 frame  0 d 1.36: act Walk (0 ticks) stage 0
  tick  50 frame  0 d 1.36: act Idle (0 ticks)

Viper, guarded (distance 1.8)
  tick   0 frame  1 d 1.80: act Idle (0 ticks) | other Block
  tick   1 frame  0 d 1.69: act Signature (41 ticks)
  tick  13 frame 12 d 1.14: CONTACT kind guarded damage 0.0 freeze 3
  tick  53 frame  0 d 1.37: act Idle (0 ticks)

Echo, plain: springs back (distance 1.6)
  tick   0 frame  1 d 1.60: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 1.60: act Signature (38 ticks)
  tick   5 frame  4 d 1.51: leaves the floor
  tick  13 frame 12 d 1.20: stage 1 CONTACT kind Signature damage 13.0 freeze 7 | other Hit
  tick  21 frame 13 d 1.50: stage 3
  tick  36 frame 28 d 3.47: | other Idle
  tick  48 frame 40 d 4.07: lands
  tick  49 frame  0 d 4.07: act Idle (0 ticks) stage 0

Echo, forward after the hit: over the head (distance 1.6)
  tick   0 frame  1 d 1.60: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 1.60: act Signature (38 ticks)
  tick   5 frame  4 d 1.51: leaves the floor
  tick  13 frame 12 d 1.20: stage 1 CONTACT kind Signature damage 13.0 freeze 7 | other Hit
  tick  21 frame 13 d 1.50: stage 2
  tick  40 frame 32 d 0.03: SIDES CHANGED
  tick  48 frame 40 d 0.77: | other Idle
  tick  54 frame  0 d 1.34: act Air (0 ticks) stage 0
  tick  55 frame  0 d 1.34: act Idle (0 ticks) lands

Echo, guarded (distance 1.6)
  tick   0 frame  1 d 1.60: act Idle (0 ticks) | other Block
  tick   1 frame  0 d 1.60: act Signature (38 ticks)
  tick   5 frame  4 d 1.51: leaves the floor
  tick  13 frame 12 d 1.20: stage 1 CONTACT kind guarded damage 0.0 freeze 3
  tick  17 frame 13 d 1.27: stage 3
  tick  44 frame 40 d 1.64: lands
  tick  56 frame  0 d 1.66: act Idle (0 ticks) stage 0

Frost, plain: ice far (distance 3.5)
  tick   0 frame  1 d 3.50: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 3.50: act Signature (45 ticks)
  tick  15 frame 14 d 3.50: ICE at 1.85 (3.6 m ahead) for 102 ticks
  tick  25 frame 24 d 3.50: CONTACT kind Signature damage 8.6 freeze 7 | other Hit
  tick  53 frame  0 d 3.80: act Idle (0 ticks)
  tick  61 frame  8 d 3.81: | other Idle

Frost, back: ice near (distance 3.5)
  tick   0 frame  1 d 3.50: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 3.50: act Signature (45 ticks)
  tick  15 frame 14 d 3.50: ICE at -0.05 (1.7 m ahead) for 102 ticks
  tick  25 frame 24 d 3.50: CONTACT kind Signature damage 8.6 freeze 7 | other Hit
  tick  53 frame  0 d 3.85: act Walk (0 ticks)
  tick  54 frame  0 d 3.85: act Idle (0 ticks)
  tick  61 frame  7 d 3.86: | other Idle

Frost, guarded (distance 1.6)
  tick   0 frame  1 d 1.60: act Idle (0 ticks) | other Block
  tick   1 frame  0 d 1.60: act Signature (45 ticks)
  tick  15 frame 14 d 1.60: ICE at 2.80 (3.6 m ahead) for 102 ticks
  tick  16 frame 15 d 1.60: CONTACT kind guarded damage 0.0 freeze 3
  tick  49 frame  0 d 1.65: act Idle (0 ticks)

Anubis, plain: pull (distance 2.4)
  tick   0 frame  1 d 2.40: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 2.40: act Signature (39 ticks)
  tick  15 frame 14 d 2.40: CONTACT kind Signature damage 20.5 freeze 7 | other Hit
  tick  46 frame 38 d 1.14: | other Idle
  tick  47 frame  0 d 1.14: act Idle (0 ticks)

Anubis, back: push (distance 2.4)
  tick   0 frame  1 d 2.40: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 2.40: act Signature (39 ticks)
  tick   3 frame  2 d 2.40: stage 2
  tick  15 frame 14 d 2.40: CONTACT kind Signature damage 18.4 freeze 7 | other Hit
  tick  46 frame 38 d 4.55: | other Idle
  tick  47 frame  0 d 4.60: act Walk (0 ticks) stage 0
  tick  48 frame  0 d 4.60: act Idle (0 ticks)

Anubis, button held (distance 2.6)
  tick   0 frame  1 d 2.60: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 2.60: act Signature (39 ticks)
  tick  12 frame 10 d 2.59: pose held
  tick  36 frame 11 d 2.26: let go, held 24
  tick  39 frame 14 d 2.26: CONTACT kind Signature damage 20.5 freeze 7 | other Hit
  tick  70 frame 38 d 1.14: | other Idle
  tick  71 frame  0 d 1.14: act Idle (0 ticks)

Anubis, guarded (distance 2.4)
  tick   0 frame  1 d 2.40: act Idle (0 ticks) | other Block
  tick   1 frame  0 d 2.40: act Signature (39 ticks)
  tick  15 frame 14 d 2.40: CONTACT kind guarded damage 0.0 freeze 3
  tick  43 frame  0 d 2.21: act Idle (0 ticks)

Brass, plain, gauge empty (distance 1.7)
  tick   0 frame  1 d 1.70: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 1.70: act Signature (48 ticks)
  tick  19 frame 18 d 1.70: CONTACT kind Signature damage 16.2 freeze 7 | other Hit
  tick  56 frame  0 d 4.65: act Idle (0 ticks)
  tick  58 frame  2 d 4.65: | other Idle

Brass, gauge full (distance 1.7)
  tick   0 frame  1 d 1.70: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 1.70: act Signature (48 ticks)
  tick  19 frame 18 d 1.70: CONTACT kind Signature damage 27.0 freeze 7 | other Hit
  tick  56 frame  0 d 4.65: act Idle (0 ticks)
  tick  58 frame  2 d 4.65: | other Idle

Brass, forward: walks while winding up (distance 2.0)
  tick   0 frame  1 d 2.00: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 2.00: act Signature (48 ticks)
  tick  19 frame 18 d 1.69: CONTACT kind Signature damage 16.2 freeze 7 | other Hit
  tick  56 frame  0 d 4.51: act Walk (0 ticks)
  tick  57 frame  0 d 4.52: act Idle (0 ticks)
  tick  58 frame  1 d 4.52: | other Idle

Brass, guarded, gauge full (distance 1.7)
  tick   0 frame  1 d 1.70: act Idle (0 ticks) | other Block
  tick   1 frame  0 d 1.70: act Signature (48 ticks)
  tick  19 frame 18 d 1.70: CONTACT kind guarded damage 0.0 freeze 3
  tick  52 frame  0 d 2.73: act Idle (0 ticks)

Onyx, plain (distance 1.4)
  tick   0 frame  1 d 1.40: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 1.40: act Signature (42 ticks)
  tick  12 frame 11 d 1.14: CONTACT kind Signature damage 13.0 freeze 7 | other Hit
  tick  37 frame 29 d 1.77: | other Air
  tick  47 frame 39 d 2.32: | other Idle
  tick  50 frame  0 d 2.32: act Idle (0 ticks)

Onyx, second press after the hit (distance 1.4)
  tick   0 frame  1 d 1.40: act Idle (0 ticks) | other Idle
  tick   1 frame  0 d 1.40: act Signature (42 ticks)
  tick  12 frame 11 d 1.14: CONTACT kind Signature damage 13.0 freeze 7 | other Hit
  tick  20 frame 12 d 1.14: stage 2
  tick  29 frame 21 d 1.34: CONTACT kind Signature damage 4.3 freeze 7
  tick  54 frame 39 d 2.43: | other Air
  tick  61 frame  0 d 2.88: act Idle (0 ticks) stage 0
  tick  66 frame  5 d 3.13: | other Idle

Onyx, second press after a guard (distance 1.4)
  tick   0 frame  1 d 1.40: act Idle (0 ticks) | other Block
  tick   1 frame  0 d 1.40: act Signature (42 ticks)
  tick  12 frame 11 d 1.14: CONTACT kind guarded damage 0.0 freeze 3
  tick  16 frame 12 d 1.14: stage 2
  tick  31 frame 27 d 1.14: CONTACT kind guarded damage 0.0 freeze 3
  tick  59 frame  0 d 1.50: act Idle (0 ticks) stage 0
```

## Places that know 75 words or load fight.wasm (version 2 only)

* Pages: `ui/app/fight.js` (line 15), `ui/app/ring/fight.js` (copies the state into the picture engine), `ui/app/ring/sound.js`, `ui/app/data.js` (texts, SIG_RANGE), `ui/app/dojo/room.js`, `ui/tool/serve.mjs`, `ui/tool/gamecheck.mjs` (sha1).
* Minds: `ai/step.js`, `ai/opponent.js`, `ai/mind.js`, `ai/test/lib.mjs`, `ai/test/run.mjs` (sha1), `ai/test/damage.mjs`.
* Picture engine: `src/fight/state.h` (static_assert), `src/fight/match.*`, `src/app/app.cpp`, `src/fx/moves.h`, `src/fx/fx.cpp`, `web/engine.js` (75 twice), `web/app.js`, `tools/serve.mjs`, the tests.
* Sound: `audio/runtime/director.js` (Float32Array(75)), `runtime/index.js`, the tests and `mix/tools`.
* All four change on the same day: a page with 87 words and a picture engine with 75 do not fit together.
