# Victory moves

Ten per robot, one hundred in all: what a winner does after the last blow. Binding for animation, sound and voice; the characters themselves are in `CHARACTERS.md`.

**Status.** The tens of Volt, Brass, Viper, Halo, Titan, Echo and Ronin are built and play in the engine. The other thirty are designs. A robot joins by adding `v2/art/anim/victory/<robot>.py` and running `cook.py`; no engine code is needed. Until then it keeps `win_a` and `win_b`.

## Rules

- **Length** 2 to 5 seconds at the game's speed (30 frames per second), then a hold that lives until the result screen goes.
- **Order:** eye, head, chest, hips, hands. Something heavy starts late and stops late. A small step under the weight before a big gesture.
- **Nobody touches the loser.** He lies at any distance and in any position. A look or a gesture in his direction is enough. No humiliation: cruel robots are cruel in their calm.
- **One idea per move,** readable without words from the fight camera. No two robots share one. A fist in the air belongs to Volt, and only as part of a turn.
- **Voice** has at most one line, in the gap that is named here; the move works without it.
- **Chance.** The engine draws one that fits the damage and the kind of win, never the same twice in a row, and seldom one that was seen lately. Online both players see the same one; there it is drawn from the match alone, so it can repeat.

## How to read the tables

- **Mood:** *big* fills the picture, *medium* tells something, *small* is dry and short.
- **Damage:** the losses that rule a move out: `a` left arm, `b` right arm, `c` left leg, `d` right leg, `h` head. *any* works with every loss; what changes is in brackets. With a lost leg the engine puts the upper body of a move on the standing or sitting pose of that loss, so "any" moves must be told by trunk, head and effects. Without the head, the face and its look are simply missing.
- **Likes:** wins after which it comes more often: `p` perfect, `c` very close (under 22 % health), `t` on time, `w` finished with a throw.
- Every robot has at least three *any* moves.

## Volt

He wants to be looked at. Every move is played to the camera, and no mishap is ever admitted. **Built**, clips in `v2/art/anim/victory/volt.py`.

| Move | Mood | s | What happens | Why only this robot | Eye and face | Parts and effects | Sound | Voice | Damage | Likes |
|---|---|---|---|---|---|---|---|---|---|---|
| `photocall` | big | 3.9 | Three poses for three photographers: double biceps to the left, the good shoulder to the right, fists on hips straight at you. | He is sure there are photographers. | lids narrow on each pose, one slow blink at you | lens flash on each pose | servo, shutter click ×3 | after the third: "That's the one." | not a, b | – |
| `everyside` | big | 5.0 | Both fists up, one full turn in small heavy steps so that every side gets a look. The head stays with you as long as it can, then whips round. | A finished work of art has four sides. | wide while turning, content at the end | boots, fans on the back seen once | steps, fans up | end: "All sides. You're welcome." | not c, d | – |
| `wetfloor` | big | 4.7 | Huge victory stomp. The boot slides away, arms flail, he lands in a deep wide stance, holds it, looks at the floor, at you, and turns it into a pose as if intended. | Never admits a mishap. | brows up in fright, one hard blink, then half shut and important | sliding right boot | stomp, long squeak, clank | “Floor's wet.” | not c, d | – |
| `polish` | medium | 4.2 | A speck on the good shoulder. He breathes on it, rubs it with the glove, looks at it from both sides, presents it. | "Careful. That's my good shoulder." | lids narrow on the speck, wide open for the result | left glove, right pauldron | breath, four rubs, a small ting | “There. Good as me.” | not a, b, h | – |
| `thankyou` | medium | 4.2 | Holds out the left glove, looks at it, kisses it. Does the same with the right one, so that it does not feel left out. Shows you both. | He talks to his fists. | half shut, closed for the kiss | both gloves, mouth plate | servo, two dry kisses of metal | to the left "You." to the right "And you." | not a, b, h | – |
| `stillthere` | medium | 4.2 | Bends down towards the loser, a glove behind the ear, listens for too long. Relieved sigh with the whole chest, a raised fist for him, a glance at you. | The good heart behind the show. | brows worried, one long blink of relief | right hand at the ear | quiet hum from the loser, sigh of the fans | “Did I get you? ...Good.” | not b, c, d, h | – |
| `bow` | medium | 4.5 | A deep theatre bow, held for the applause. Only the lens comes up: are they still there? Left, right. Then down again, a little deeper. | Entrance, act, bow: it is his fighting rhythm. | shut in the bow, wide in the peek | one arm swept back | two servo runs, applause from the arena | none, silence is the joke | any | p |
| `goodside` | small | 3.9 | Drops the guard, turns the good shoulder to you in two steps, corrects it by a hand's width, twice, and looks nobly into the distance. One glance: did you see it? | He has a good side and knows the angle. | flat, then half shut | right pauldron | relay clack, three shorter and shorter servos | none | any | p, t |
| `notired` | small | 4.5 | Gloves on the knees, three breaths that lift the whole frame. Notices you, snaps upright, fists on hips. One knee gives way. That did not happen. | Acting as if nothing had happened is his alone. | half shut, wide with fright, then calm | heavy fans, heat from the back vents | three breaths, servo, one knee | “Tired? Who.” | any | c, t |
| `dusted` | small | 2.9 | Slaps the dust off both gloves, up and down, three times. A look at the loser, fists on hips, a look at you. | Work done, and his gloves are what counts. | busy, then half shut | both gloves, a puff of dust | three claps, clank | “Next.” | not a, b | w |

## Ronin

Nothing is wasted, except by the thumb. The body is calm, one finger is not. **Built**, clips in `v2/art/anim/victory/ronin.py`. The left hand stays on the rail at his hip in eight of the ten.

| Move | Mood | s | What happens | Why only this robot | Eye and face | Parts and effects | Sound | Voice | Damage | Likes |
|---|---|---|---|---|---|---|---|---|---|---|
| `sheathe` | big | 4.2 | One flat draw at nobody, a held breath, wipes the blade arm along the elbow, pushes it home. The strips tick once when it clicks. | The blade is part of his arm and has its own manners. | brim level, eye on the blade, never on you | blade arm, rail at the hip | draw, cloth, one tick | none | not b | – |
| `hatfall` | big | 4.8 | The hat has been cut loose. It slides off his head, he catches it at the hip without looking, looks at it, and puts it back on. | "The hat stays on." | eye under the brim, one finger wider | the hat, right hand | a creak, one catch, felt on steel | “Close.” | not b, c, d, h (the hat lies in a hand that only the standing pose knows) | c |
| `candle` | big | 5.0 | Kneels, holds up a fist, lets his own steam rise from it in one straight thread, waits, and cuts the thread in two with the blade. | He practises patience by cutting it. | down, up at the cut | steam from the left fist, blade | one long breath, a swish, a tick | none | not a, b, c, d | – |
| `lastbow` | medium | 3.6 | Turns to the loser, bows deep, waits for the answer. None comes. The thumb starts on the leather: pat, pat, pat. | He bows to everyone and waits badly. | down; one glance at you while the thumb runs | thumb, rail | soft pats, faster and faster | “Well?” | any (stump shakes instead of the thumb) | – |
| `drawline` | medium | 3.4 | Draws a line on the floor with the toe, steps back behind it, sinks into the stance as if the next one were already there. | One wants one fight without a mistake; this was not it. | under the brim, on the line | toe, dust line | scrape, strips settle | “Again. Slower.” | not c, d | – |
| `rethink` | medium | 4.0 | Repeats his last blow in slow motion, stops halfway, corrects the wrist by two degrees, repeats it. Nods once. | He corrects himself after a win. | on his own hand | arm, wrist | gear train slow, one tick | “Early.” | not a, b | – |
| `impatient` | medium | 3.8 | Stands perfectly still. The thumb pats. He notices, holds the thumb with the other hand. The foot starts. | The weakness nobody dares to mention. | motionless | thumb, then toe | pats, hand, taps | none | not a, b, c, d | t |
| `hatdown` | small | 2.4 | Puts the hat straight with two fingers, exactly level. Done. | The brim is his horizon. | disappears behind the brim | hat | felt on steel | none | not h | – |
| `turnaway` | small | 2.6 | Turns his back in one move from the hips and stands. Only the scarf keeps moving. Over the shoulder the brim lifts one finger. | A decided fight bores him. | one glint past the brim | scarf | one tick, cloth | none | any | p |
| `halfbreath` | small | 3.0 | Lets out the breath he has held since the bell. The whole armour sinks two fingers. He looks round whether anybody saw it. | He believes he was calm. | narrow, a quick look aside | steel strips on cord | a long breath, strips rattle down | “You breathed in.” | any | c |

## Halo

She has looked, and you can go. Every gesture ends dead still. She never touches the floor for a loser. **Built**, clips in `v2/art/anim/victory/halo.py`.

| Move | Mood | s | What happens | Why only this robot | Eye and face | Parts and effects | Sound | Voice | Damage | Likes |
|---|---|---|---|---|---|---|---|---|---|---|
| `ascend` | big | 4.5 | Rises a man's height, opens the wings one feather after the other and turns her back to all of it. | She ends where she likes to be: above. | closes, not down at him | wings, thrusters, dust ring clears a circle | the pure tone, rising | “Less.” | not c, d (the engine sets a robot without a leg on the floor) | p |
| `curtain` | big | 4.0 | Folds both wings in front of herself like a curtain, stands, opens them a crack, sees that the loser is still there, closes them again. | A world with less in it, made on the spot. | one bright line through the crack | wings | feathers shut like a fan | none | any | – |
| `halospin` | big | 4.4 | The ring over her head tilts, spins up, she lifts it with one finger, sets it back exactly level and lets the finger hang there. | Only she has a ring to straighten. | on the ring | head ring, one hand | tone goes up by a hair, stops | “Correct.” | not b, h | – |
| `featheraway` | medium | 3.8 | Finds one bent feather, plucks it, holds it out, lets go, looks away before it lands. | She throws away everything that is bent. | does not follow the feather | right wing feather | a small snap, nothing | “I would have left that out.” | not a, b | – |
| `thirdleft` | medium | 3.6 | The same inspection on the left wing. Stops at the third feather. It is bent. She covers it with the other wing and looks at you: you saw nothing. | The one flaw she keeps. | a quarter too wide for a moment | third left feather | tone wavers | none | not a, b | c |
| `twofingers` | medium | 3.0 | Brushes the loser out of the picture with two fingers from across the stage. Looks at the empty place she imagines there, satisfied. | From a distance, never touching. | on the place, not on him | two fingers, wind over the floor | short breath of the turbine | “Better.” | not b | – |
| `noground` | medium | 3.8 | Lets herself down to the floor, tests it with a toe, thinks better of it, hangs a hand's width above it again. | The floor is for others. | down at the toe, up again | toes, thrusters | tone down, tone up | none | not c, d | – |
| `clean` | small | 2.4 | Turns one hand over, looks at the knuckles, blows once. Nothing was on them. | She did not let it touch her. | half closed | hand | one breath | none | not b | p |
| `endstill` | small | 2.2 | Stops in the middle of a gesture and does not move again. The dust sinks round her. | Every gesture ends dead still; this one is all end. | straight ahead, through you | dust | tone cut off | none | any | t |
| `onefoot` | small | 3.2 | A thruster stutters, she lands on one foot, holds it as if it had been meant, turns the hand to match. | Pretended elegance, on low fire. | does not blink | one thruster, one foot | stutter, one soft step | “Do not help.” | any (without legs she settles on the wings) | c |

## Titan

He would rather have carried it. No triumph lasts longer than his look at the loser. **Built**, clips in `v2/art/anim/victory/titan.py`.

| Move | Mood | s | What happens | Why only this robot | Eye and face | Parts and effects | Sound | Voice | Damage | Likes |
|---|---|---|---|---|---|---|---|---|---|---|
| `halfcheer` | big | 4.6 | Both arms start up in a great cheer, he sees the loser, the arms stop halfway, sink, and he pats the air: sorry. | Too strong and sorry for it. | bright, then low | both arms, exhaust puff | engine revs, drops to guilty idle | “Sorry. ...Force of habit.” | not a, b | – |
| `hazard` | big | 4.8 | Steps in front of the loser's side, switches on his amber lamps, waves the traffic past with one huge palm. | A recovery vehicle secures the scene first. | checks left, right, left | amber lamps, one palm | relay tick of the lamps, reverse beeper | “Keep moving, please.” | any (without the arm the lamps do it alone) | – |
| `snapped` | big | 4.4 | Wants to clap for the other one, too. The first clap is so loud and shakes the picture so much that he holds his own hands still. | He does not know how strong he is until he hears it. | shuts at the bang | both hands, dust from the arms | one enormous clang, a long ring | “...Oh.” | not a, b | – |
| `handout` | medium | 4.0 | Stretches out a hand to the loser. Waits. Waits. Closes it carefully round nothing and holds that. | He reaches out after every big blow. | on the hand | open hand | idle, one hydraulic sigh | “Hold on to something.” | not b | – |
| `tieup` | medium | 4.2 | Something comes off with a ping: the steel hook of his own winch. He holds it up between two giant fingers, looks at it, down at himself, and offers it to the loser. | "Is this yours?" | comes very near the hook | the hook of his winch leaves its bar | a tiny ping | “Is this yours?” | not a, b | – |
| `backaway` | medium | 3.6 | Takes three careful steps back, on tiptoe, 900 kg, with raised hands, so that nothing else breaks. | Handles the floor as if it were asleep. | on his own feet | feet, cracks at each step | three soft booms | “I'll stand over here.” | not c, d | w |
| `measure` | medium | 3.8 | Weighs the air with both forearms, as if he had the load on again, and nods: that was easier than planned. | He thinks in loads. | up along the arms | winches in both arms | winch up, winch down | “That lifted easier than planned.” | not a, b | w |
| `wristhold` | small | 2.8 | The engine shakes him, the arm rattles; he holds his own wrist until it is quiet. | The machine is louder than he wants to be. | down on the wrist | wrist, loose plates | rattle, stops | none | not a, b | – |
| `sitdown` | small | 4.4 | Sits down with great care, tests whether the floor bears it, rests the hands in the lap. It bears it. | Tired and gentle, never proud. | closes halfway | suspension, dust | long hydraulic hiss, one crack | “Down. ...That was gentle.” | any (without legs he only sinks) | c |
| `nodthanks` | small | 2.6 | A slow nod to the loser. A slower one to you. The exhaust puffs at the end of each. | Good manners from a very big machine. | low, warm | exhaust slit | two coughs of the diesel | “Thanks.” | any (without a head he bows from the chest) | – |

## Viper

She has finished with one joint. Kind, practical, never loud; that is what is wrong with it. **Built**, clips in `v2/art/anim/victory/viper.py`.

| Move | Mood | s | What happens | Why only this robot | Eye and face | Parts and effects | Sound | Voice | Damage | Likes |
|---|---|---|---|---|---|---|---|---|---|---|
| `listen` | big | 4.6 | Sinks down where she stands, folds the claws and holds the head towards the loser until it is quiet. Then a small, satisfied nod. | She stays until it no longer hurts. | yellow slits, slowly closing | hood half open | all servos stop one after another | “Shh. We've only started.” | any | – |
| `hoodrise` | big | 4.0 | The hood opens rib by rib while the body rises out of the coil; at the top the head sways once over everybody, level like a lamp on a wire. | Only she has a hood that means "mine". | does not leave you | hood ribs, spine wave | a run of small servos from tail to skull | none | not h | p |
| `signature` | big | 4.4 | The tail draws a line round herself on the floor, closes the circle, and she puts one claw exactly on the join. | After her finale she leaves a mark. | follows the tail tip | tail, a scratch in the dust | steel on stone, thin and long | “There.” | not c, d | – |
| `count` | medium | 3.8 | Counts along her own forearm with one claw: wrist, elbow, shoulder. Stops at the shoulder. Looks at yours. | She is thinking of the next patient. | on you at the last count | claw, forearm | three taps, silence | “Which knee is the bad one?” | not a, b | – |
| `cleanclaw` | medium | 3.6 | Cleans the claws one at a time on the inside of the elbow, like an instrument that will be needed again. | Care, at the wrong moment. | on the work | five claws | five soft scrapes | “It's quicker if you sit.” | not a, b | – |
| `tuckin` | medium | 4.0 | Smooths a blanket that is not there over the place where the loser lies, from three metres away, and tucks in the edge. | A sickbed at night. | half shut, tender | both hands, flat | cloth-like whisper of the servos | “Don't look at it.” | not a, b | – |
| `pointnext` | medium | 3.0 | Points at your knee through the camera. Tilts the head: that one? | Her taunt, now meant for you. | wide slits | one claw | servos stop | “That one was already loose.” | not b | t |
| `tailtap` | small | 2.8 | Stands still, head level. Only the tip of the tail taps: one, two. On three it stays up. | Patience, visible only in the tail. | unblinking | tail tip | two taps | none | any (the tail does it all) | – |
| `snapshut` | small | 2.6 | The hood claps shut by itself. For a moment she is only a thin machine. She opens it again, slowly, looking at you: that did not count. | She must be taken seriously. | round for a moment, then slits | hood | clack, then rib by rib | none | not h | c |
| `coil` | small | 3.4 | Winds herself down into a low coil and lays the chin on her own back. Finished for today. The eyes stay open. | She does not need to win, she needs to finish. | the last thing that moves | spine, tail | servos fall silent downwards | “I know your steps now.” | any | – |

## Echo

Please, once more. She fills the silence, and the ears tell the truth. **Built**, clips in `v2/art/anim/victory/echo.py`.

| Move | Mood | s | What happens | Why only this robot | Eye and face | Parts and effects | Sound | Voice | Damage | Likes |
|---|---|---|---|---|---|---|---|---|---|---|
| `threehops` | big | 3.6 | Three hops, each higher, a clap over her head on the third, lands too far on the side, hops back into the picture. | Everything goes in threes. | everywhere, you last | springs, ears trail half a beat | three springs, one clap | “One. Two. ...Ha!” | not c, d | – |
| `flip` | big | 4.0 | Backflip, lands perfectly, cannot believe it, checks both feet, wants to show it again and lands on her seat. | She wants to do it again, always. | huge, then huger | heel springs, dust | spring, silence, squeak, bump | “Did you see that? Wait!” | not c, d | p |
| `airguitar` | big | 4.4 | Plays drums on nothing and on her own knees, faster and faster, one last hit on a cymbal that is not there, holds it with two fingers. | As long as something bounces, she is not alone. | shut while playing | hands, knees, rubber | rubber beats, a "tss" she makes herself | “Tss.” | not a, b | – |
| `again` | medium | 3.6 | Jumps, claps, stops, looks at the loser with both ears up: again? The ears sink one at a time. | She wins a playmate and loses him in the same second. | bright, then lost | ears | spring, clap, silence | “Again! ...Please?” | any (without arms no clap, the ears tell it) | – |
| `copycat` | medium | 4.0 | Copies Volt's biceps pose, badly and with love, then blows out of the cheeks and laughs. | She copies him behind his back. | squeezed with effort | thin arms | a strained servo, a laugh too early | “I'm finished. I'm art.” | not a, b | – |
| `eartrouble` | medium | 3.4 | One ear has folded over. She blows it up, it falls. Lifts it by hand, it falls. Hops once: it stands. | Only she has ears that disobey. | squints up at it | one ear | two puffs, one spring, a pop | “Ha.” | not h | – |
| `highfive` | medium | 3.6 | Holds up a hand to the loser for a high five from across the stage. Waits. Gives it to herself. | Needs a second one for everything and always finds a way. | hopeful, then resolute | both hands | one clap, a bit too soft | “Ooh! Good one.” | not a, b | w |
| `footforgotten` | small | 2.8 | Stands on one leg, listens. Forgets the other one in the air, notices it, puts it down very quietly. | She stands only on one leg at a time. | down at the foot | one boot | one squeak | none | not c, d | – |
| `listenout` | small | 3.2 | Stands still, both ears up, turns them slowly to one side, then to the other. Nobody. Taps the floor with a toe, to hear something. | She cannot stand silence. | slowly smaller | ears | nothing at all, then one tap | “Why is it so quiet.” | any (without head: she knocks on her chest; without legs: with a finger) | t |
| `halfhop` | small | 2.6 | Wants to hop. Gets a hand's width up, comes down with a creak, looks surprised, giggles without sound. | Out of springs and still delighted. | round | heel dampers | a tired spring | “Two and a half.” | any (without legs a jerk of the shoulders) | c |

## Frost

The matter is closed. He has never seen a joke and is one.

| Move | Mood | s | What happens | Why only this robot | Eye and face | Parts and effects | Sound | Voice | Damage | Likes |
|---|---|---|---|---|---|---|---|---|---|---|
| `fileclosed` | big | 4.6 | Writes the result on the frosted forearm, reads it, breathes on it, stamps it with the fist, holds it up for you to see. | Inspector of fights. | down, you, down: noted | frosted forearm, stamp of ice | scratch, breath, thud | “The matter is closed.” | not a, b | – |
| `cordon` | big | 4.8 | Draws a line of ice on the floor round the place where the loser lies, by a slow sweep of the palm from where he stands; checks the corners. | "That was outside the marked area." | along the line, corner by corner | palm, ice line | compressor up, ice grows | “Please do not touch the exhibit.” | not b | – |
| `freezeframe` | big | 4.0 | Both palms together, a cold ring runs out, everything loose stops in the air: dust, sparks. He walks one finger along it and lets it drop. | His cold can hold a moment for inspection. | counts the sparks | cold ring, hanging dust | compressor cuts out, then a patter | “Eleven. As expected.” | not a, b | p |
| `approved` | medium | 3.2 | Arms crossed, one short nod. Notices that a nod needs a counter-nod, waits for it, gives it himself. | Everything with a signature. | flat | crossed arms | one knock per nod | “Approved.” | not a, b | – |
| `finalwarning` | medium | 3.4 | Holds up the flat hand, one finger, two fingers, sees that the loser is no longer listening, puts the third back. | A second warning will not be issued twice. | on the fingers | hand | knock, knock, silence | “The third one is waived.” | not b | – |
| `defrost` | medium | 4.0 | The arm has frozen to the hip. He looks at it, waits the prescribed three seconds, knocks on it once, it comes off. Noted. | A cold machine with its own rules. | down at it, no feeling | ice on the hip, ice crumbs | crack, patter | “This arm is not approved.” | not b | c |
| `drop` | medium | 3.6 | Stands at attention. One drop runs down the visor. He looks up at the ceiling to blame it, one short nod throws it off. | Longs to be thanked. Condensation, he says. | up, then away | one drop on the visor | one drip | “Condensation.” | any | – |
| `clockout` | small | 3.0 | Enters the time on his forearm, switches off his own compressor, the shoulders sink half a hand. Overtime. | A clerk at the end of the shift. | dims by a step | compressor, forearm light | knock, long sigh, silence | none | any (without arms he only switches off) | t |
| `tipcheck` | small | 2.6 | Turns the whole upper body to the loser like a cupboard. Turns it back. Nods. | He has no neck for sympathy. | straight ahead all the time | trunk | ice cracks twice | “Present.” | any | – |
| `coldbreath` | small | 2.8 | Breathes out once, exactly level. The cloud stands in front of him as a neat square and falls to the floor. | Even his breath keeps to the form. | follows the cloud down | chest vent, cold cloud | one breath, a soft crackle | “Please leak in one direction.” | any | – |

## Anubis

It has been weighed. He waits for the effect, a little too long each time.

| Move | Mood | s | What happens | Why only this robot | Eye and face | Parts and effects | Sound | Voice | Damage | Likes |
|---|---|---|---|---|---|---|---|---|---|---|
| `weighing` | big | 4.8 | Holds out the palm towards the loser and lets it sink, very slowly, all the way down, as if the weight of him lay on it. Heavy enough. | The keeper of a scale. | along the muzzle, on the palm | gravity palm, dust leaning towards it | stone sliding, a low ring | “It has been weighed.” | any (the other palm; without arms he lowers the head) | – |
| `lights` | big | 4.6 | Raises one palm. The light of the arena goes down a step, he alone stays lit. Lowers it. It comes back. | Certainty with a sense of theatre. | the last thing that glows | palm, dimmed surroundings | room goes quiet, one stone | “Wait. ...Now.” | not b | p |
| `collar` | big | 4.2 | Turns the face away, spreads the golden collar plate by plate, turns the face back into the frame of it and holds. | Only he carries his own stage. | opens last | collar | bronze bearings in a row, a ring | none | not h | – |
| `handfuls` | medium | 4.4 | Lets sand run from one hand into the other until both weigh the same. One grain is left over. He looks at it. Lets it fall. | He balances even after the end. | from palm to palm | sand between the palms | fine trickle, one grain | “Lighter than you sounded.” | not a, b | – |
| `summon` | medium | 3.8 | Calls the dust of the fight into his fist from all sides, closes it, opens it: a small black ball. Drops it. | Things come to him. | does not look at it | gravity palm, dust, sparks | low suction, a click | “Step forward.” | not b | w |
| `silence` | medium | 4.4 | One finger to the muzzle. Everybody waits. He waits longer. One ear turns: is anybody still talking? | He wants quiet when it is found. | slowly from left to right | finger, ear | arena falls silent | none | not b, h | t |
| `statue` | medium | 3.6 | Steps back into profile, one foot forward, palm flat, and becomes a relief. Sand trickles from one ear. | He really does not notice. | closed | ear, sand | stone locks, then a trickle | none | not c, d | – |
| `earturn` | small | 2.4 | Does nothing. One ear turns to the loser. Then back. Sentence confirmed. | The ears move before the head does. | still | ears | small bronze tick, twice | none | not h | – |
| `straighten` | small | 3.0 | Trembles in the gold, stands up straighter than before, closes the hand over the wound, and looks past you. | The worse it goes, the straighter he stands. | flickers, then steady | collar, loose gold | ring of thin metal, stops | “The answer was no before you moved.” | any | c |
| `sinkhand` | small | 2.8 | Turns the open palm downwards. That is all. The dust round him lies down flat. | One gesture, and the room is over. | lowers with the hand | palm or, without arms, the collar | one deep note | none | any | – |

## Brass

Company, noise, pressure. The gauge on the chest is the face and gives him away. **Built**, clips in `v2/art/anim/victory/brass.py`.

| Move | Mood | s | What happens | Why only this robot | Eye and face | Parts and effects | Sound | Voice | Damage | Likes |
|---|---|---|---|---|---|---|---|---|---|---|
| `whistle` | big | 4.4 | Fists on hips, both stacks whistle one after the other, not quite in tune. He conducts the second one with a thumb. | A boiler with two voices. | gauge in the green, dancing | both stacks, steam | two whistles, a third apart, nearly | “That's not smoke, friend, that's character!” | any (steam does it; thumb if he has one) | – |
| `drumroll` | big | 4.6 | Drums on his belly, boiler plate for boiler plate, and finishes with a head-butt on a bell that is not there. Boom. | You can play him like a drum kit. | needle jumps with every beat | belly, forearms | different note per plate | “Ha! My turn!” | not a, b | – |
| `valves` | big | 4.8 | The needle climbs into the red out of sheer joy. He holds a valve shut with one finger, then a second, runs out of fingers, disappears in his own steam. It clears: arms spread, delighted. | Pride under pressure. | needle in the red, trembling | valves, gauge, steam cloud | shriek of one valve, two, a deep boom | “Did you see that?” | not a, b | p |
| `bellylaugh` | medium | 3.8 | Laughs with the whole boiler until a rivet pops off, looks after it, laughs at that as well. | Laughs at his own expense. | needle hops | belly, one rivet | chuffs run together, ping | “They stopped making the parts!” | any | – |
| `warmhands` | medium | 4.0 | Holds both hands over his own firebox, rubs them, then holds one out to the loser: want some? | Afraid of cold, generous with heat. | falls, then steadies | firebox glow | crackle, slow chuffs | “Come here, get warm!” | not a, b | – |
| `cantear` | medium | 3.6 | Puts a hand to his ear for the applause. Hears nothing over his boiler. Shrugs, claps for himself. | He really cannot hear you. | swings, puzzled | hand, stacks | very loud chuffs, applause far away | “Can't hear you. That's me, that is.” | not a, b | – |
| `crank` | medium | 3.6 | Turns the piston arm once more like a crank, nothing left in it, it whistles out. Pats it. | The Boiler Punch needs its rest. | sinks to a third | piston arm, side pipe | crank, thin whistle | “She's earned that.” | not a, b | – |
| `knockgauge` | small | 2.8 | The needle hangs. He knocks on his own gauge, it jumps, he is satisfied, thumbs up to himself. | His face is an instrument. | stuck, then well | gauge | two knocks, a tick | none | not a, b | t |
| `quietfire` | small | 4.0 | The noise stops. Suddenly he hears everything: the wind, his own rivets cooling. Looks round. One chuff. Relief. | The one quiet thing about him, and the truest. | very low, one twitch up | ember light in the grate | silence, tick, tick, one chuff | “...Is somebody there?” | any | c |
| `sitsteam` | small | 3.4 | Lets off steam as if sitting down in an armchair, leaning back without a chair, belly first, and stays like that. | He leans back into everything. | falls slowly into the green | side vents | long, long pfff | “Bah! Warm work.” | any | – |

## Onyx

No pose, no joke, no camera until it finds you. It has not calmed down; it has only run out of enemy. Its ten differ in what it does with the rest of the fury.

| Move | Mood | s | What happens | Why only this robot | Eye and face | Parts and effects | Sound | Voice | Damage | Likes |
|---|---|---|---|---|---|---|---|---|---|---|
| `stillhungry` | big | 4.2 | Goes on looking for something to hit, left, right, turns the head further than it should, and sees you. One step nearer. | It never fights for the crowd; it finds it by accident. | white-hot on you | furnace eye in the shoulder | bellows in, and in, then nothing | sound: sees you | any | – |
| `roar` | big | 3.8 | Rears up for the only time, claws open, all seams flare, and the roar never comes: the fire goes silent instead. | Quiet is the dangerous one. | seams white, eye dark | seams, furnace door | fire up, up, then cut off | sound: won | any | p |
| `tearfloor` | big | 4.4 | Drives both claws into the floor and pulls four furrows towards itself, slowly, with a look at nobody. | Forged claws need something to go through. | down | claws, sparks, furrows | claws on concrete, coming nearer | sound: won | not a, b | – |
| `halves` | medium | 4.0 | Holds up its own two claws and looks from one to the other. Then at your two hands. Lowers one. | It goes for whatever you still have two of. | on the claws, then on you | both claws | fire drops to rest | sound: rest | not a, b | – |
| `hornhide` | medium | 3.4 | The light falls on the broken horn. It turns that side away and pulls a shoulder in front of it. | The one thing it hides. | narrow, aside | broken horn, shoulder | one bent plate | none | not h | t |
| `quench` | medium | 4.0 | Presses the glowing claw against its own thigh until it stops glowing. No reaction. | It was forged; pain is a temperature. | does not look | claw glow, steam | long hiss | sound: rest | not b | – |
| `circle` | medium | 4.4 | Walks a tight half circle on three limbs like something on a chain, stops where the chain would end. | It rocks as if it were still tied up. | fixed on one point outside | claws as forelegs | claws, one missing clink | sound: rest | not a, b, c, d | – |
| `closewound` | small | 3.0 | The open seams close from the outside in, one after the other. It watches the last one until it is shut. | It closes its own wounds with yours. | down along the chest | seams from yellow to red | thin gas flame, plate by plate | sound: almost beaten | any | c |
| `almostcalm` | small | 3.6 | For one breath the shoulders stop pumping and it looks at the loser almost calmly. Then the bellows start again. | When both are uneven, it slows down. | dims to dark red, back up | shoulders, bellows | the fire at rest, one second of nothing | none | any | – |
| `turnback` | small | 2.6 | Simply turns round and goes into the dark. Two steps, then only the seams are to be seen. It stops there. | It has finished; nothing else was wanted. | seen from behind: the seams | seams, dark | two heavy steps | none | not c, d | w |

## For sound and voice

The engine sends the browser event `kb-victory` when a move begins and on every beat: `{side, robot, move, mood, at: 'start' | 'beat', beat, strength, seconds, beats}`. `beats` lists all beats with their time in seconds after the start, so a line can be placed ahead. Beats are written in the clip (`c.event(frame, name, strength)`).

## For tests

`?victory=<move>` in the address forces one move, whatever the damage. Unknown names are ignored.
