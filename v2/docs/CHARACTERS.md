# The ten characters

Single source for who the robots are. Art, animation, voice, sound, home screen and computer opponents follow it (contract, section 12). Moves, damage and style values belong to `fight.cpp` and are only used here, never changed.

**Reading it.** Times are at the game's half speed: 30 ticks per second, 1 tick = 33 ms. Move names as in the contract, 8.1. "Checked" means replayed in the unchanged `fight.wasm` as a scripted exchange, not a full fight. Every habit was replayed at all three levels with each of the ten robots as player, reacting after 12 ticks (0.4 s) on Easy and Normal and after 9 on Hard. Strings were replayed against Volt. Who is "he", "she" or "it" is a casting choice made here; the engine does not know.

## 1. At a glance

| Robot | Temper | Side | Sound off: you know it by | Picture off: you know it by |
|---|---|---|---|---|
| Volt | vain, proud, good-hearted | funny | shows you his best side, polishes himself | warm bass, short reports, a transformer hum |
| Ronin | exact, dry, impatient | neither | does not move, but his thumb does | four words at most, a soft leather pat that gets faster |
| Halo | aloof, elegant, dismissive | cold | is above you and looks down | clear high voice, one word too few, a thin turbine |
| Titan | gentle, slow, careful | warm | reaches out a hand after every big blow | long gaps between words, a diesel that idles down |
| Viper | patient, caring, cruel | evil | head stays level while the body circles | a kind, practical whisper very close to you |
| Echo | restless, cheeky, lonely | funny | hops in threes, ears tell her mood | counts, laughs too early, springs and rubber |
| Frost | correct, deadpan, tired | funny | same gestures in the same order | flat clerk's voice, a compressor that cuts out |
| Anubis | grand, stern, theatrical | menace | one raised palm, everybody waits | slow bass with room around it, stone on stone |
| Brass | loud, jolly, stubborn | funny | walks only forwards, a gauge that climbs | shouting over his own chuffs, or sudden silence |
| Onyx | furious, wounded, merciless | evil | shoulders heave, never stands upright | no words at all: a furnace and its bellows |

### Rules for all ten

- **The body leads, the voice follows.** In a fight nobody speaks while a blow is on its way, and at most one short line falls every 10 seconds. Funny robots never know that they are funny.
- **One idea per scene.** Entrance 2.3 s, win pose 5 s, fall 2 s.
- **Win poses work without contact.** The loser lies at any distance and in any position, so nobody touches him. A look in his direction is enough.
- **Reactions have half a second.** A hit lasts 11 to 32 ticks and belongs to the hit clip. What is described below for a lost arm or head is a small gesture of at most 15 ticks, played once, only while the robot stands idle and out of reach. It breaks off at once. Everything longer waits for the end of the round.
- **Taunts** are played under the same condition.
- **Running jokes are rationed.** Each has at least three versions, and silence counts as one of them. Never the same version twice in a fight.

| Running joke | At most |
|---|---|
| Titan is sorry in words | twice per round; otherwise only the engine's guilty idle |
| Echo counts aloud | three times per round; laughs too early once |
| Brass at full volume | twice per round, then medium |
| Frost issues a warning | twice per round |
| Halo finds something superfluous | once per round |
| Ronin's dry remark | once per fight |
| "Good." after a defeat | Volt only |

- **Nobody shares a trick.** Hiding a weakness is for Halo (the feather) and Onyx (the horn); all others wear theirs openly. Acting as if nothing had happened is for Volt; Anubis really does not notice. After their finale Ronin is embarrassed, Halo is content, Titan repairs, Viper leaves a mark, Echo wants to do it again, Frost waits for thanks, Brass is proud and Onyx does not care.
- **Rivals change manners, not habits.** Against a rival a robot may change its pose, its greeting, its first move and its preferred attack (by up to 10 points in the table of section 12). Its habits keep their trigger, their tell and their length. Reaction time and damage never change.

## 2. Volt

Character, voice and home screen are fixed. Full voice and lines: `v2/audio/voice`.

- **Where from:** Built to power an old theatre. One night the star didn't show up, so he walked on stage. He never left. *Look, but don't touch.* (This is what the choice page tells; `story` and `line` in `ui/app/data.js`.)
- **Who:** a heavyweight who thinks he is a finished work of art. Wants to be looked at, not touched.
- **Weakness:** if nobody is looking, he is not sure he is there.
- **Humour:** never admits a mishap, he files a report about it. The angrier, the more polite.
- **Body:** high guard, chin down, weight rolling from boot to boot. Talks to his fists. Looks at you to check that you saw it.
- **Idle:** wipes a knuckle, inspects the shine. **Entrance:** knocks his gloves together, stamps once, holds it for the photographers. **Taunt:** kisses the glove, turns the good shoulder.
- **Hit:** checks the paint before the damage. **Wins:** both fists up, turns so that every side gets a look. **Loses:** goes down slowly, one glove still up, as if that had been the plan.
- **Low health:** guard sinks, chin rises. **Lost arm:** turns the other side to the front. **Lost head:** poses anyway, facing the wrong way.
- **Rivals:** *Ronin:* they had a fight about something. Volt brings it up, Ronin never does. *Echo:* she copies his poses behind his back; he pretends to be annoyed and holds them. *Onyx:* the only one he does not show off for. He still steps back and drops the guard, but he stares.
- **Speaks:** low, slow, full stops. "That was four. You saw two." / "Careful. That's my good shoulder." / "Not him. He's had a day." / "Floor's wet." / "That was the one." / "Did I get you? ...Good."
- **Machine:** transformer and big fans, a relay that clacks before he does anything. A theatre being switched on.
- **Circuit Breaker, the finale:** jabs are the warm-up act and charge the coil; then he rushes in behind one glove. Every clean jab brings it 26 ticks closer. He cannot leave a full coil unused.
- **Home screen:** built. Offended, polite, icy, walks up to you, punches the screen to pieces, then whistles.

**Fighting mind**
- **Distance:** in and out. From 2.4 m to 1.3 m, two beats of work, back out to be seen. **Tempo:** entrance, act, bow.
- **Likes:** jab, jab (11, sure), then out; two low jabs into a Sweep against a high guard; Circuit Breaker from 2.4 m.
- **Defence:** steps back first, guards second. Hardly jumps.
- **Ahead:** more Roundhouse and Backfist, because they look good. You can duck both. **Behind:** a third jab before he leaves. **Cornered:** guards one blow, then boxes his way out; he hates the wall behind his good side. **Hurt:** jabs for the coil, bets everything on the finale.
- **Without** one arm no throw, so more kicks; without both only Headbutt and kicks, and no finale.
- **Habit, the full coil:** the coil on his forearm burns and hums, then he rushes. Guard, then throw him: 25. *Checked.*
- **Small habit, the pose:** after every clean string of two he takes one step back, turns the good shoulder to the camera and drops the guard. Relay clack, fans up. Boot at once: 14. *Checked.*
- **Easy** always rushes when the coil is full. **Normal** sometimes lands two jabs first. **Hard** sometimes lets the coil burn, waits for your guard and walks in with a throw.

## 3. Ronin

- **Where from:** He left home to learn patience. That was years ago, and he would like to be finished now. *Wants one fight without a mistake. Soon.*
- **Who:** a lone swordsman who has practised patience for so long that he believes he has it. Wants one fight in which nobody makes a mistake, soon.
- **Weakness:** waiting. His thumb pats the leather of the blade rail, and the longer nothing happens, the faster it goes. He does not hear it. Everybody else does.
- **Humour:** dry. The calmest pose in the arena, with one finger that is not calm at all.
- **Body:** deep and sideways, one hand at the hip, hat brim level. Moves only from the hips. Looks from under the brim; it lifts one finger's width when something interests him.
- **Idle:** still for four seconds, then pat. Pat, pat. **Entrance:** walks in, stops, bows; is upright again a little before you could have answered. **Taunt:** loosens the blade by a thumb's width and pushes it back.
- **Hit:** gives way like a reed and is back on his mark. **Wins:** wipes the blade arm, sheathes, then turns to the loser and bows. **Loses:** sets the hat straight before he goes down on his side.
- **Low health:** stance deeper, movements smaller. **Lost arm:** the other hand takes over the rail. **Lost head:** he straightens the stance, nothing else.
- **Rivals:** *Volt:* he knows what he did and will not discuss it. Waits for the posing to end; the thumb runs. *Anubis:* the only one who can wait longer. Ronin bows, Anubis lowers the palm. *Onyx:* no bow, blade first.
- **Speaks:** four words at most, never "I", mostly about timing. Low, plain, no accent. "Early." / "Again. Slower." / "The hat stays on." / "You breathed in." / "Well? ...Well?" / after a loss: "You waited."
- **Machine:** a quiet gear train under steel strips on cord. One tick of the strips means only this: he has decided. Impatience has its own sound, the soft leather pat of the thumb, never metal.
- **Crimson Arc, the answer to haste:** one held breath at the hip, then one flat draw that runs out to 5.65 m, a good half of the stage (starts at tick 14). A perfect guard brings it 90 ticks closer: your hurry sharpens his blade.
- **Home screen:** *First poke:* nothing. The brim drops one finger. *More:* he shifts by a hand's width just before the click arrives; you hit the wall. *Learned:* the brim turns to the spot before your pointer gets there. Really? Again? *Too much:* he turns his back and lets you click. Pat. Pat, pat. *Finale:* hand at the hip, he waits for the one click that deserves it. If you keep clicking, none is good enough; if you stop, it takes too long. Either way he draws too early, at nothing. The cut runs level through everything at the height of his hat. The upper half of the page hangs there for a breath, tilts, and comes down like a shutter. Dark. One soft pat. *After:* the page is whole. He stands sheathed with the hat pulled down much too far. If you come near, he waits for you, demonstratively, for almost two seconds.

**Fighting mind**
- **Distance** 2.3 to 2.6 m, just outside your longest kick. **Tempo:** long nothing, one blow, long nothing, shorter every time.
- **Likes:** late guard, then Sweep (15, or 20 as a punish; checked against Boot and Roundhouse); Crimson Arc at anyone who runs in from far or runs away.
- **Defence:** the best timing of all ten, with an ordinary guard. Never retreats further than one step.
- **Ahead:** a fight that is already decided bores him. The thumb starts after half the time, and he comes to you. **Behind:** steps to 2.0 m and lowers the hand, to tempt you. **Cornered:** no panic; one perfect guard, then out. **Hurt:** stops tempting, uses the Arc on the first mistake.
- **Honour:** steps back while you get up and never strikes before you stand.
- **Without** both arms the Arc is gone: he guards with the stumps and only sweeps.
- **Habit, the guard:** he answers every approach with a guard: strips tick, brim drops. Walk in, do nothing, throw: 20. *Checked.*
- **Small habit, the thumb:** if you do nothing for about three seconds, the pats run together, he sinks, comes in himself and sweeps. Jump straight up, kick down: 16. *Checked.*
- **Easy** guards early and holds it. **Normal** guards on time. **Hard** sometimes sweeps you if you walk in for a second throw.

## 4. Halo

- **Where from:** Made to stand on a tower and be admired. She looked down, saw everything that was wrong, and came to remove it. *Never mention the bent feather.*
- **Who:** something finished, among things that are not. Wants a world with less in it. She does not inspect you; she has looked, and you can go.
- **Weakness:** she throws away everything that is bent, except her own third left feather. She turns that side away from the light.
- **Menace:** she is not angry. She is leaving things out, and you are one of them.
- **Body:** upright on the balls of the feet, no wasted path, every gesture ends dead still. Looks down at everybody, even at those who are taller. Fingers never close completely.
- **Idle:** hangs a hand's width above the floor, lets herself down, thinks better of it. **Entrance:** comes down from above; the dust moves away from the place where she will land. **Taunt:** brushes you aside with two fingers, from a distance.
- **Hit:** looks at the point of contact, not at you. **Wins:** rises, opens the wings and turns her back to all of it. The dust clears a circle around her. **Loses:** folds the wings first, then falls; the feather sticks out.
- **Low health:** thrusters stutter, she lands on one foot and pretends it was meant. **Lost arm:** lets the last cable drop without looking. **Lost head:** stands perfectly, the ring still turning.
- **Rivals:** *Brass:* noise, smoke and rivets. She lands upwind. *Titan:* picks up what she throws away and keeps it. She cannot decide whether that is an insult. *Echo:* jumps badly, lands wrong, and it is beautiful. Halo has not forgiven her.
- **Speaks:** clear, high, very little. Judgements of taste, no numbers, no questions, no exclamation. "Less." / "Someone was proud of that weld." / "Do not help." / "Your left knee is a rumour." / "I would have left that out." / after a loss: "Unfinished."
- **Machine:** a small turbine and glazed shells, one pure tone. When she is annoyed the tone goes up by a hair.
- **Ascension, the only blow she calls correct:** folds to the floor and rises as one straight line through your chin (starts at tick 9, takes off at 6, launches). It ends where she likes to be: above.
- **Home screen:** *First poke:* rises by a hand and lets the dust you brought sink. *More:* a little higher each time; you must aim higher, she stays level. *Learned:* a wing folds over that part. There is nothing there for you. *Too much:* she begins to edit the page. She looks at a letter until it lets go and drifts out of the picture; then at the next. She looks at the menu, considers it, and spares it. *Finale:* she is through with this draft. She takes the picture off the wall by its frame, turns it round and leans it against the wall: grey back, a hook, a bit of string. Dark. *After:* the page hangs there again, clean and still, and she is content. On the floor lies one bent feather. When you notice it, the wing comes down over it.

**Fighting mind**
- **Distance** 3.0 to 3.8 m, one jump away. **Tempo:** pause, flight, one blow, away again.
- **Likes:** jump and Dive (15, her best); the empty jump, steered to land just short, then a throw; Ascension when someone stands close.
- **Defence:** air, not guard: fragile arms and a thin guard, walks no faster than most. Jumps back rather than block twice.
- **Ahead:** goes higher and keeps diving. She waits for no clock; she wants it cleared away. **Behind:** shortens the pause between two flights and blames the arena. **Cornered:** Ascension; walls are for others. **Hurt:** her jump gets lower, so she starts it closer.
- **Without** her head there is no Ascension. Without both legs she cannot jump, and Ascension becomes the only way she still gets off the floor.
- **Habit, the encore:** a perfect approach needs no second version. The Dive that hit comes again from the same place: the feathers fold in the same order, front to back, and the turbine plays the same three rising notes. Uppercut as she comes down: 13. *Checked from 2.6 to 3.4 m.*
- **Easy** repeats it until it fails twice. **Normal** repeats it once. **Hard** sometimes repeats only the take-off, lands short and throws.

## 5. Titan

- **Where from:** A recovery truck that pulled broken machines out of ditches. Things kept falling on him, so they added armour. *Only wants to help. Sorry about your arm.*
- **Who:** 900 kg of recovery vehicle. He was built to lift broken machines out of ditches; the armour was added later because things kept falling on him. Wants to pick something up and have it be better afterwards.
- **Weakness:** he does not know how strong he is until he is holding it.
- **Humour:** size and tenderness. He handles the arena, the wall and his opponent like goods marked fragile.
- **Body:** arms down to the knee, head between the shoulder blocks, every step a decision. Bends down to look at you. Checks where you could best be held. Keeps his hands open.
- **Idle:** the engine shakes him a little; he holds his own wrist so that it does not rattle. **Entrance:** ducks under a door that is not there and puts each foot down as if the floor were asleep. It cracks. **Taunt:** waves you back out of the danger area, like a man behind a lorry.
- **Hit:** looks down, late, as if somebody had knocked. **Wins:** arms halfway up, sees the loser, lets them sink. **Loses:** sits, then lies down slowly to the side where nobody is.
- **Low health:** exhaust coughs, he covers the slit. **Lost arm:** holds the stump and nods. **Lost head:** the hands pat the place, once.
- **Rivals:** *Volt:* friends. Lets him win the staring contest. *Viper:* he starts to reach out, remembers, and draws the hand back slowly. It takes exactly as long as with anybody else. *Echo:* terrified of stepping on her, so he looks at the floor instead of at her boots.
- **Speaks:** very deep, slow, with gaps in which he thinks. Talks about loads, not feelings. "You weigh nothing." / "Is this yours?" / "That lifted easier than planned." / "I'll stand over here." / "Hold on to something." / "Sorry. ...Force of habit." / after a loss: "Down. ...That was gentle. Thanks."
- **Machine:** a diesel with winches and hydraulics. It revs before a blow and drops to a guilty idle right after it.
- **Throw, his real trade:** the rescue lift, as practised a thousand times. It just does not stop at the top (24, strongest in the game).
- **Aftershock, the accident:** heaves both fists up, hangs there and still thinks about it, then the floor pays (starts at tick 22, low, runs 4.65 m). He hits the ground because he would rather not hit you.
- **Home screen:** *First poke:* thinks he is in the way, steps aside. *More:* steps further aside; the poster tilts under his weight and the letters start to slide. *Learned:* holds one huge palm in front of the spot, carefully, so that your pointer does not get hurt. *Too much:* offers you a bolt as a present. If you keep clicking he sits down and hides behind the T, which hides nothing. *Finale:* he has dust in the exhaust. He fights the sneeze, holds two fingers under the slit, points at the letters: hold on. The sneeze blows the page off the wall, letters, menu, colour. Dark. Far away something falls over. *After:* he repairs it, properly. The page is up again, he is just setting the last bolt under the K, checks it with one finger, and it holds. This is the happiest he ever looks.

**Fighting mind**
- **Distance** 1.2 to 1.4 m, throwing range. **Tempo:** step, guard, step, grab. The slowest walk of all; he is quicker backwards than forwards.
- **Likes:** Throw; Boot, then Aftershock under a high guard (30, checked); Aftershock at anyone who stays 3 to 4.5 m away.
- **Defence:** walks behind his guard, which survives five heavy blows and breaks on the sixth. Never jumps.
- **Ahead:** softer moves and longer pauses. He is one of only two who slow down. **Behind:** stops being careful and is suddenly good. **Cornered:** picks you up and puts you where he was standing; a throw swaps sides. **Hurt:** more Aftershock, he does not want anyone near.
- **Without** an arm the throw is gone and with it his plan: Boot and Aftershock, looking helpless.
- **Habit, the hand:** after a throw or a torn-off part he stands there with one hand stretched out and no guard, engine at guilty idle. Take the hand: throw him, 20. *Checked.* On Easy and Normal a quick Boot arrives as well.
- **Easy** holds it for a good second. **Normal** a little less. **Hard** two thirds of a second, and half a second once he is behind; the throw still arrives in time.

## 6. Viper

- **Where from:** She ran a small repair shop. She was kind, she was careful, and no customer ever came back. *She will find the joint that hurts.*
- **Who:** she looks after people. She finds the joint that hurts and stays with it until it no longer does, because it is no longer there. She does not need to win. She wants to finish her work.
- **Weakness:** she must be taken seriously. When she misses, the hood snaps shut with a clack, and for a moment she is only a thin machine with a tail.
- **Menace:** care, at the wrong moment. She is practical, attentive, never in a hurry and never loud. Nothing about her flirts.
- **Body:** low, twisted, the spine moves in a wave from skull to tail while the head stays level like a lamp on a wire. Looks at the joint she will work on next. Fingers count along her own forearm.
- **Idle:** circles on the spot, tail draws a slow line on the floor. **Entrance:** already there; the hood opens rib by rib. **Taunt:** points at your knee, tilts the head: that one?
- **Hit:** goes with the blow, comes back with the jaw a little open, a little nearer. **Wins:** sinks down where she stands, folds the claws and listens in the loser's direction until it is quiet. **Loses:** keeps crawling until the light goes; the tail last.
- **Low health:** hood half open and trembling, voice even softer. **Lost arm:** tests the stump with one claw, twice, professionally. **Lost head:** the tail goes on searching the floor.
- **Rivals:** *Titan:* he reaches out a hand to everybody. She watches it start and watches it go back. *Ronin:* he waits for mistakes and she does not make them. It is the only time she moves first. *Onyx:* nothing in there can be looked after; she keeps away.
- **Speaks:** a warm, matter-of-fact whisper, like someone at a sickbed at night. "We" and "you". No hissing, no purring. "Shh. We've only started." / "That one was already loose." / "Sit. It's quicker." / "Which knee is the bad one?" / "Don't look at it." / after a loss: "I know your steps now."
- **Machine:** dozens of tiny servos, one after another down the spine, so a movement runs past your ear. When she is about to strike, all of them stop.
- **Sidewinder, from where you are not looking:** drops onto one hip and slides under high blows into your ankles (starts at tick 8, low, safe from high attacks in ticks 3 to 12). It works without arms. It does not work with ruined shins: then she has to walk to you.
- **Home screen:** *First poke:* no reaction at all, except that her eyes are now on the pointer and not on you. *More:* each poke, and she is a little nearer to it; you never see her move. *Learned:* she no longer dodges there. She waits there. A quick click, and the hood opens over it. *Too much:* she is gone. The page is empty and quiet. Two yellow eyes in the hole of the O; the tail slips away behind the menu. *Finale:* she strikes from behind you: the picture shakes once, two small holes in the glass, green mist seeps from them, thickens, and all is dark except two eyes. They close. *After:* she stands in her place. The two holes stay in the glass for the rest of your visit.

**Fighting mind**
- **Distance** 2.0 to 2.4 m, circling; in for one bite, out again. **Tempo:** slow, slow, very fast.
- **Likes:** two low jabs (8 and 7), then Sidewinder under a high guard (29, checked). She works on one leg: five low jabs take it off a normal robot that still has three quarters of its health. *Checked.*
- **Defence:** distance; the fastest walk in both directions. Her guard is thin and her limbs break early, so she slides under kicks instead of blocking.
- **Ahead:** she no longer tries to finish you. She comes in more often than before and starts on the other leg. **Behind:** two bites instead of one. **Cornered:** Sidewinder at once, the only time she looks frightened. **Hurt:** stays beyond every kick and lives on single bites at your ankles.
- **Without** arms she still slides; with a lost leg she crawls close and only bites.
- **Habit, the slide:** she cannot let anything leave. Walk backwards from about 2 m: the tail stops drawing, the hood lies flat, all servos fall silent, and she slides after you. Jump straight up and kick down on her: 16. *Checked.* A low guard works too.
- **Small habit, the missed bite:** step back so that a bite catches only air. Clack, the hood is shut, and she stands there for most of a second. Throw her: 20. *Checked.* A perfect guard against a bite does the same.
- **Easy** slides at the first step back. **Normal** at the second. **Hard** sometimes only goes flat, waits until you crouch, and walks in with a throw.

## 7. Echo

- **Where from:** She tested shoes in a factory, a million hops a year. When it closed it got quiet, so she hopped away. *Laughs before her own jokes. Play along!*
- **Who:** a kicker who cannot stand silence. As long as something bounces, she is not alone. Wants somebody to play along.
- **Weakness:** the moment when nothing happens. The ears sink, and she listens whether anybody is still there.
- **Humour:** laughs before the end of her own joke, to be on the safe side. Kind: she never laughs at someone who is really hurt.
- **Body:** on springs, hands low, ears trailing half a beat behind and giving away her mood. Looks everywhere, you last. Stands only on one leg at a time.
- **Idle:** hops, forgets a foot in the air, notices. **Entrance:** somersaults in, lands too far on the other side, comes back. **Taunt:** turns round and waves her heel at you.
- **Hit:** "Ooh!", rolls through and hops up as if it had been a ride. **Wins:** jumps, claps, stops, looks towards the loser with both ears up: again? **Loses:** lies on her back, one ear up, one boot still kicking.
- **Low health:** the hops become small and uneven, two and a half instead of three. **Lost arm:** looks at it, half a second, hops on. **Lost head:** without the ears the rhythm goes wrong; every third hop comes too soon.
- **Rivals:** *Frost:* collects his warnings; she has a full set. *Volt:* copies every pose behind him, badly and with love. *Viper:* ears flat, no jokes, for the first time standing still.
- **Speaks:** bright and quick, but short. In a fight she only counts and laughs, usually too early; full sentences are for the time before and after. In the fight: "One. Two." / "...Ha!" / "Ooh!" Outside it: "Why is it so quiet." / "Say something. Or hit me." / "Listen! ...No. That was me." / after a loss: "Again! ...Please?"
- **Machine:** coil springs, dampers, rubber. Compress, latch, let go. You hear three hops before you see one.
- **Rebound, the punchline:** the floor throws her up and over backwards, a boot comes through your chin on the way (starts at tick 12, airborne from 3). It does not need arms, only good shins. She always looks surprised that it worked.
- **Home screen:** *First poke:* delighted. Somebody plays! *More:* pokes back: a hand comes to the glass and taps exactly where your pointer is. Then it is tag; she hops away, you follow, letters are cover, trampoline and hiding place. *Learned:* dodges before you click, with a different trick each time, and bows. *Too much:* there is no too much, she only gets faster. If you stop, she stops, ears drop: "...Hello?" *Finale:* faster and faster from edge to edge until the page itself starts to stretch and bulge. One bounce too many: it pops like a rubber sheet and everything flies off. Dark. One squeaking boot. *After:* the page is back, upside down, with her hanging from it. She turns it round, holds on to her ears, looks at you: again?

**Fighting mind**
- **Distance** changes all the time, 1.4 to 3.0 m. **Tempo:** highest of all, light, in threes.
- **Likes:** Boot (16); over your head and back with the second jump, kicking on the way down (checked); Jab into Rebound, which is quick but can be guarded (23 if it is not, checked).
- **Defence:** is not there. Thin guard, weak arms, strong legs: hops back, jumps out of throws. Almost never guards.
- **Ahead:** shows off with jumps that serve no purpose. **Behind:** hops twice before each kick instead of three times. **Cornered:** uses you as a gym horse and is out on the other side. **Hurt:** jumps lower, so she runs instead.
- **Without** arms hardly anything changes. Without shin armour she loses Rebound and has nothing funny left: short kicks, honest and dangerous.
- **Habit, the silence:** stand in your guard and do nothing. The ears sink step by step, the hops get quieter, the last one is missing, and out of the gap comes Rebound. Guard it, then take the floor away from under her with a Sweep: 17. *Checked.*
- **Small habit, on three:** two hops on the spot, "One. Two.", and the Boot comes on three. Duck, it passes over you, Uppercut: 18. *Checked.*
- **Easy** bears the silence for a good second. **Normal** for a second and a half. **Hard** for almost two, and sometimes she kicks on four.

## 8. Frost

- **Where from:** Thirty years a freezer in a licence office. He has read every form. Now he inspects fights. *Would love a thank you. Will not say so.*
- **Who:** inspector of fights. Wants it done properly, on the right form, with a signature.
- **Weakness:** longs to be thanked. If it happens a drop runs down his visor. Condensation, he says.
- **Humour:** total seriousness in the middle of a brawl. He never sees the joke, he asks for its number.
- **Body:** square, planted, elbows at the same angle. Turns the whole upper body like a cupboard. Looks at you, down at his forearm, at you again: noted.
- **Idle:** writes on his frosted forearm with one fingertip, reads it over, breathes on it, starts again. **Entrance:** walks in, enters the time on his forearm, looks up: you may begin. **Taunt:** holds up a flat hand, then one finger: first warning.
- **Hit:** waits until it is over, then enters it. **Wins:** arms crossed, one short nod: approved. **Loses:** freezes where he stands, tips over in one piece.
- **Low health:** the compressor cuts out and restarts; he looks at it until it behaves. **Lost arm:** the other one goes on writing. **Lost head:** the finger stops, then finishes the line.
- **Rivals:** *Echo:* her file is the thickest; he would miss her. *Brass:* boiler inspection forty years overdue. They have this conversation every time. *Onyx:* there is no form for this. It disturbs him more than the claws.
- **Speaks:** flat, nasal, tired, always a complete sentence, often passive. "Your guard has been noted." / "That was outside the marked area." / "Please leak in one direction." / "A second warning will not be issued twice." / "This arm is not approved." / after a loss: "The result will be appealed."
- **Machine:** an old cold compressor that knocks, cuts out, sighs and starts again on schedule. Ice cracks when he shifts his weight.
- **Cold Snap, the official notice:** gathers both palms, takes a stand and pushes the cold along the floor (starts at tick 13, 5.1 m; slows you to under two thirds for four seconds). It hurts little. It means: remain where you are.
- **Home screen:** *First poke:* looks at the spot, at you, makes a note. *More:* note, note. A flat hand. With his toe he draws a line of ice on the floor: up to here. *Learned:* the spots you like are covered by a neat plate of ice; your click makes it ring. *Too much:* ice grows wherever you click, on the letters too; he checks each one and is content. *Finale:* he closes the page. Frost creeps in from all four edges until everything is one white-blue sheet. He knocks on it twice from inside with one finger. The sheet drops out of the frame in one piece. Dark. A compressor restarts. *After:* all is open again. He holds out a small stamped tag and keeps holding it out, one moment longer than necessary. It is the moment for a thank-you. Then he puts it away.

**Fighting mind**
- **Distance** 3.2 to 4.6 m for the notice, then in to 1.3 m by the shortest way. **Tempo:** metronome.
- **Likes:** his procedure. It comes on two forms, and the second half is always the same:
  - **Form A, with appendix:** Cold Snap, Boot, Uppercut (16). About 230 ticks with the walking.
  - **Form B, without appendix:** Cold Snap needs 210 ticks to recharge. Until then he holds up a flat hand for 20 ticks instead, first warning, then Boot, Uppercut. About 160 ticks.
  - A and B alternate without a gap; the next Cold Snap is always ready in time. *Checked.*
- **Also likes:** Uppercut into Cold Snap, as a postscript, if it has just recharged (28, checked).
- **Defence:** one of the best guards, high and low as prescribed. Slow feet: he does not chase, he slows you down.
- **Ahead:** serves the full procedure and comes up to you to do it, instead of waiting at a distance. The matter must be closed. **Behind:** the same with a shorter flat hand; he calls that expedited. **Cornered:** guard, Uppercut, then a new form. **Hurt:** drops the first step; his Uppercut now does 22.
- **Without** both arms or the head there is no Cold Snap. Form B every time, and he is ashamed of it.
- **Habit, step three:** after the Boot comes the Uppercut, always, hit or not. In between he looks down at his forearm, nods, and the compressor knocks once. Step back to 1.6 m, let it go past, Boot: 19. *Checked.*
- **Easy** has form A and form B. **Normal** as well, but sometimes begins with a guard. **Hard** has a third form that begins with a Sweep, and varies the length of the nod. Boot, then Uppercut stays in all of them.

## 9. Anubis

Black bronze and gold, dignified throughout. No curses, prayers or tomb jokes, and no law court: his world is the scale, the weight and the palm. The wink is only ever about his sense of theatre.

- **Where from:** He guarded a golden scale in a museum. Nobody came to be weighed, so he went out to find them. *Quiet, please. He is deciding.*
- **Who:** the keeper of a scale. He holds that everything has a weight, and that people ought to be quiet when it is found.
- **Weakness:** he waits for the effect a little too long. Everybody knows it; nobody would tell him.
- **Menace:** certainty. He does not threaten, he announces, and then you are standing where he wanted you.
- **Body:** tall, weight on the back foot, one open palm, the rest does not move. The ears turn to a sound before the head does. Looks down along the muzzle.
- **Idle:** lets sand run from one hand into the other, until both weigh the same. **Entrance:** steps out of the dark, spreads the collar, waits until it is quiet, waits a little more. **Taunt:** weighs you in the right palm. The palm goes up: too light.
- **Hit:** takes the blow standing, turns the head back slowly. **Wins:** holds out the palm and lets it sink, very slowly, all the way down. **Loses:** sinks down upright, like a statue into sand, palm open to the last.
- **Low health:** stands even straighter; the gold trembles. **Lost arm:** the other palm opens in its place. **Lost head:** the collar closes over the gap.
- **Rivals:** *Onyx:* the only weight he never finished finding. He hurries for it. *Ronin:* bows; Anubis lowers the palm. One waits for people, the other moves them. *Brass:* there is no silence to be had with him in the room.
- **Speaks:** slow deep voice in a big room, each word set down. No "I". Only weight, place and silence. "Step forward." / "It has been weighed." / "Wait. ...Now." / "The answer was no before you moved." / "Lighter than you sounded." / after a loss: "It has been weighed. ...Small."
- **Machine:** stone sliding on stone, bronze bearings, a low ring that hangs in the air after he has stopped.
- **Gravity Well, the summons:** both palms open, close on nothing, and you are brought to him (starts at tick 14, reaches 2.77 m, pulls). If your own signature is recharging, it waits almost two seconds longer.
- **Home screen:** *First poke:* one ear turns. *More:* with each poke the light in the room goes down a step; he alone stays lit. *Learned:* the ear on that side folds shut. Your click there no longer makes a sound. *Too much:* he puts you on the scale. The palm rises, the letters lean towards it, dust and small type begin to drift. He looks at you and waits. If you stop now the hand goes down again: heavy enough. *Finale:* the fist closes. Letters, menu and colour are drawn into his hand, folded smaller and smaller, until there is only his palm with a grain of light on it. He blows it out. *After:* he opens the hand and the whole page unfolds from it. Sand trickles from one ear for a few seconds. He has not noticed. Do not mention it.

**Fighting mind**
- **Distance** 2.3 to 2.7 m, the edge of the Well. **Tempo:** ceremonial; glides fast between two long stops.
- **Likes:** Well, then Throw (14 and 22): the pulled one can guard as he likes, only a jump helps (checked). Against jumpers Well, then Uppercut. Well right after you have used your signature.
- **Defence:** solid guard, quick feet, thin limbs. Guards one blow, then steps out of reach; never trades.
- **Ahead:** more ceremony. He is the second of the two who slow down. **Behind:** drops the ceremony; two throws in a row, almost rude. **Cornered:** a throw turns the room round: now you have the wall. **Hurt:** keeps the Well for the first one who comes too close.
- **Without** one arm the Throw becomes a Boot; without both the Well is gone too, and he fights with his forehead, outraged.
- **Habit, the raised palm:** before every Well the palm goes up, the collar spreads, a stone starts to slide, and he stands there for almost a second. Jump at him at once and kick on the way down: 13. *Checked;* Halo may sail right over him, and Titan is too slow from the far edge. The safe answer for everyone is a guard: the Well only pulls those who are open. Boot afterwards: 14. Whoever strolls in late gets caught on the way: 16.
- **Small habit, both hands:** at arm's length, before he grabs, he opens both hands and lets you look at them; one bronze bearing turns. Jab, jab, jab: 15 to 17. *Checked.*
- **Easy, Normal and Hard** differ in how long the palm stays up (section 12). **Hard** now and then raises it, sees you coming and guards.

## 10. Brass

- **Where from:** The oldest boiler in town. They stopped making his parts, so he stopped breaking. *Loud, warm, and scared of going cold.*
- **Who:** a boiler from before everybody else, still under pressure and proud of it. Wants noise, company and a good punch in both directions.
- **Weakness:** he is afraid of going cold. He cannot hear you, because he cannot hear anything over his own boiler. When the fire burns low the noise stops, and suddenly he hears everything: the wind, the crowd, his own rivets cooling. Then he is very quiet.
- **Humour:** honest, broad, at his own expense. Laughs when he is hit well, because it warms.
- **Body:** barrel chest, leaning back, belly first, bowed legs. Always forwards. The gauge on his chest is his face: it shows how he feels before he does.
- **Idle:** knocks on his own gauge, the needle jumps, he is satisfied. **Entrance:** arrives in his own steam, waits until it clears, disappointed that it took so long. **Taunt:** drums on his belly: here, hit here.
- **Hit:** a deep boom, then a laugh; the needle climbs. **Wins:** fists on hips, both stacks whistle, one after the other, not quite in tune. **Loses:** lets off steam for a very long time and sits down in it.
- **Low health:** the fire flickers, the chuffs get gaps, he claps his hands for warmth. **Lost arm:** the pipe whistles; he likes the note. **Lost head:** steam comes out of the neck, in time.
- **Rivals:** *Halo:* has sworn to make her laugh. Forty tries. *Titan:* the best wall he has ever run into. *Frost:* always stands a bit too close, so that the poor man gets warm.
- **Speaks:** hoarse and rolling, at three volumes.
  - **Loud,** at full pressure: "Ha! Good one! My turn!" / "That's not smoke, friend, that's character!"
  - **Medium,** most of the time: "They stopped making the parts. Didn't need any." / "Can't hear you. That's me, that is."
  - **Quiet,** once per fight at most, when the fire is low: "...Is somebody there?" / "...Don't let it go out."
  - After a loss: "Bah! Warm me up and do it again!"
- **Machine:** chuffs instead of breath. Slow when he is content, quick when he winds up, and with gaps when the fire is low. In the gaps you hear the room.
- **Boiler Punch, the only argument:** turns the piston arm once like a crank, points at you with the other hand, and lets go (starts at tick 18, 23 damage, the hardest single blow of all signatures; on a guard it counts two and a half times). It carries him past his own balance. He tells you exactly what is coming, and does it anyway.
- **Home screen:** *First poke:* boom, and a laugh that shakes the letters. *More:* every part of him has a different note; he shows you the best ones. You can play him like a drum kit, and he puts in the bass. *Learned:* holds out the part you like best: come on, harder. *Too much:* the needle climbs with every click. He taps the gauge, laughs a bit less, holds a valve shut with one finger, then a second. *Finale:* he runs out of fingers. Rivets hit the glass, the picture fills with slow brown steam, a deep boom, dark, one ember, one last rivet rolling. *After:* the page is back, except for one round hole next to the K. He stands beside it, black with soot, one stack bent, and points at it with his big thumb. That was him. Did you see it?

**Fighting mind**
- **Distance** 1.14 to 1.4 m, belly to belly. He walks forwards without a pause and never takes a step back. **Tempo:** a slow train: one heavy blow, half a step, the next heavy blow.
- **The gauge:** half of it fills with time (the engine's recharge), half with blows, given or taken, guarded or not. Five fill it. He winds up only when the needle is in the red. That makes the pressure visible, and you are helping.
- **Likes:** one jab (8), then the Headbutt (12), which can be guarded; Boot against anyone who backs away; Boiler Punch. After a guarded Boiler Punch two more heavy blows break a normal guard, against Viper one. *Checked.*
- **Defence:** takes it on the arms, his strongest part. Guards seldom but well, high only. Never thinks of his bowed, weak legs.
- **Ahead:** swings bigger: Boot and Headbutt instead of jabs. **Behind:** he stokes: short jabs, no matter whether they land, until the needle is up. **Cornered:** Headbutt, then forward again. **Hurt:** the fire is low; he goes silent and comes even closer, because you are warm.
- **Without** the arms there is no Boiler Punch. He goes on with the head and thinks that is even funnier.
- **Habit, the insult:** guard twice while the needle is in the red, and he winds up: one hand points at you, the chuffs run together, a valve shrieks. Step back, let the arm go past, Boot: 19. Or jab into the wind-up: 13. *Checked both.*
- **Small habit, the high guard:** when he does guard, both fists go up in front of his face with a clank, and the knees stay bare. Sweep: 12. *Checked.*
- **Easy** winds up at every guard. **Normal** at the second. **Hard** also at the second, but sometimes only points, and throws.

## 11. Onyx

- **Where from:** Forged as one of a pair, thrown away when a horn broke. It climbed back out of the scrapyard alone. *It goes for whatever you still have two of.*
- **Who:** it was forged as one of a pair and thrown away when a horn broke. It goes for whatever you still have two of.
- **Weakness:** the broken horn. It keeps that side out of the light and turns it away from whoever looks.
- **Menace:** real. No jokes, no pose, no pity. It never looks at the crowd. As long as you have two arms, it wants an arm; then it wants a leg. When you are as uneven as it is, it slows down for a moment and looks at you almost calmly. Then it goes on.
- **Body:** hunched wedge, claws open, head low, shoulders pump the fire. One side is always further forward than the other. Looks straight at the lens and does not blink; the furnace eye in the shoulder looks at the limb it wants.
- **Idle:** rocks like something on a chain, claws scrape sparks from its own thigh. **Entrance:** comes on all fours out of the dark, stands up only halfway. **Taunt:** none. It takes one step nearer.
- **Hit:** no flinch; the fire jumps. **Wins:** goes on looking for something to hit; sees you. **Loses:** falls, gets one claw under itself, falls again; the glow in the seams goes out last.
- **Low health:** this is what it was made for. It sinks lower, gets quieter, the seams go from red to yellow. **Lost arm:** no reaction at all; the fire is a little lighter. **Lost head:** two steps, as before.
- **Rivals:** *Anubis:* will not be weighed; goes for the raised palm. *Volt:* goes for the good shoulder. *Viper:* walks through her whispering as if she were not there, and that is the only thing that ever insulted her.
- **Speaks:** never. No word, no name, nothing that could be one. Six sounds: *rest:* the furnace with the door half shut / *sees you:* the roar stops, one second of nothing / *before a blow:* bellows drag air in, and in / *hit:* a hammered plate, then the fire up a third / *almost beaten:* a thin, steady gas flame / *won:* forged claws on concrete, coming nearer.
- **Machine:** a forge. The voice is the fire: louder is only angry; quiet is dangerous.
- **Rift Claw, taking it back:** leaps flat over the floor, rakes up and then down (starts at tick 11, leaps from tick 7, launches). When it is badly hurt each hit gives it 5 health: it closes its own wounds with yours.
- **Home screen:** *First poke:* the fire goes silent. Nothing else. That is worse. *More:* the head turns towards you, further than it should. The field behind it gets darker, only the seams are lit. *Learned:* the claw is already lying where you want to click. No dodge, never a step back. *Too much:* it does not come closer; the light does. You only see embers, then one eye, very large. If you leave it alone it needs a long time to calm down, longer than all the others. *Finale:* four claws come through the picture from top to bottom, hook in, and tear it open. An arm reaches out, finds nothing, draws back. Dark, and breathing. *After:* a clean page. It stands as before and rocks. It does not look at the page, and it does not look at you. It has not calmed down; it has simply finished.

**Fighting mind**
- **Distance** 1.2 to 1.8 m; leaps in from 2.7 m. **Tempo:** attacks in bursts of three, hardly any gap between bursts.
- **Likes:** what breaks pairs. While you have both arms: Backfist and Rift Claw. When one is off: low jabs and Sweep at the legs. Uppercut (17) into Rift Claw whenever the first lands: both hit (36; when badly hurt 42 and 5 health back). *Checked.*
- **Defence:** none worth the name: fragile, and does not care. Trades blow for blow. Guards only low, against a second sweep.
- **Ahead:** looks for the next pair. **Behind:** the gaps between bursts disappear. **Cornered:** Rift Claw to throw you off, then straight after you, so that the fight is in the middle again. It does not pass you. **Hurt** (below 35 %): the most dangerous of all; stops wasting blows, waits half a second longer, hunts for the one Uppercut that now does 23.
- **Without** one arm it fights on as before. Without both, Headbutt after Headbutt. It never keeps its distance to protect a wound.
- **Habit, the answer:** no hit stays unanswered. Touch it with one jab: hammered plate, the seams flare, one short gasp of the bellows, and then the Uppercut comes, whether it reaches or not. Jab, step back, Roundhouse into the miss: 29 in all. *Checked.* Below 35 % it stops doing this. End it before then.
- **Easy** also answers blocked jabs. **Normal** only real hits. **Hard** sometimes answers with a Rift Claw, so step back further.

## 12. For the computer brains (`v2/ai`)

Starting values for Normal; to be tuned in play. Shares are per decision, in percent.

| Robot | Keeps (m) | Decides every (ticks) | Attacks in range | Guards a visible blow | Jumps | Throws | Quiet after own attack (ticks) | Main string |
|---|---|---|---|---|---|---|---|---|
| Volt | 2.4 in to 1.3, out again | 16 | 45 | 35 | 4 | 10 | 30, the pose | jab, jab, out |
| Ronin | 2.3–2.6 | 14 | 25 | 65 | 2 | 4 | 26 | guard, Sweep |
| Halo | 3.0–3.8 | 18 | 40 | 15 | 45 | 12 | 22 | jump, Dive |
| Titan | 1.2–1.4 | 22 | 45 | 55 | 0 | 35 | 26, the hand | step, Throw |
| Viper | 2.0–2.4 | 12 | 35 | 10 | 5 | 6 | 16 | low jab, low jab |
| Echo | 1.4–3.0 | 9 | 60 | 5 | 40 | 5 | 8 | hop, hop, Boot |
| Frost | 3.2–4.6, then 1.3 | by the form | 100, by the form | 60 | 0 | 5 | 14, the nod | form A, form B |
| Anubis | 2.3–2.7 | 20 | 35 | 45 | 6 | 30 | 24 | Well, Throw |
| Brass | 1.14–1.4, never back | 22 | 70 | 20 | 0 | 8 | 12 | jab, Headbutt |
| Onyx | 1.2–1.8 | 10 | 75 | 5 | 8 | 6 | 6 | Backfist, Rift Claw |

**Every habit needs a picture and a sound before it can be punished. No tell, no habit.** The answers differ, so that no single recipe beats all ten. "S" needs the robot's signature: it disappears while that recharges or is locked by damage, so these five robots have a second habit that needs none.

| Robot | Habit | Trigger | You see | You hear | Best answer | Damage |
|---|---|---|---|---|---|---|
| Volt | the full coil (S) | coil full, you within 2.4 m | forearm coil burns | rising hum, relay | guard, Throw | 25 |
| Volt | the pose | his string of two hit | one step back, good shoulder, guard down | relay clack, fans | Boot at once | 14 |
| Ronin | the guard | you come within 2.2 m | brim drops, hand comes up | one tick of the strips | walk in, Throw | 20 |
| Ronin | the thumb | nobody attacks for 90 ticks | thumb runs, he sinks | leather pats, faster and faster | jump up, kick down | 16 |
| Halo | the encore | her last Dive hit | feathers fold front to back | the same three turbine notes | Uppercut | 13 |
| Titan | the hand | his throw hit or a part came off | one hand stretched out, no guard | revs fall to a guilty idle | Throw him | 20 |
| Viper | the slide (S) | you walk back near 2 m | tail stops, hood flat | all servos fall silent | jump up, kick down | 16 |
| Viper | the missed bite | her bite hit nothing or met a perfect guard | hood shut, body small | one clack | Throw | 20 |
| Echo | the silence (S) | nobody attacks | ears sink step by step | hops get quieter, one is missing | guard, Sweep | 17 |
| Echo | on three | she wants to kick | two hops on the spot | "One. Two." or two springs | duck, Uppercut | 18 |
| Frost | step three | his Boot is over | looks at the forearm, nods | one knock of the compressor | step back, Boot | 19 |
| Anubis | the raised palm (S) | Well ready, you within 2.7 m | palm up, collar spreads | stone starts to slide | jump in, kick; or guard | 13 |
| Anubis | both hands | he is about to throw | both hands open | one bronze bearing | jab, jab, jab | 15–17 |
| Brass | the insult (S) | two blows guarded, needle in the red | points at you, arm turns | chuffs run together, valve | step back, Boot; or jab | 19; 13 |
| Brass | the high guard | he guards | fists at the face, knees bare | clank | Sweep | 12 |
| Onyx | the answer | it was hit, health above 35 % | seams flare | plate, one bellows gasp | jab, step back, Roundhouse | 29 with the jab |

**Length of the tell, in ticks.** These are the shortest values that were replayed and still leave a player time to react. Do not go below them. For habits that open the guard it is how long it stays open.

| Tell | Easy | Normal | Hard |
|---|---|---|---|
| Volt, coil burns before the rush | 28 | 20 | 15 |
| Volt, guard down in the pose | 36 | 30 | 26 |
| Ronin, sinks before the Sweep (after the thumb) | 10 | 8 | 6 |
| Halo, feathers fold before the jump | 12 | 8 | 8 |
| Titan, hand out | 36 | 26 | 20, behind 16 |
| Viper, tail still before the slide | 14 | 10 | 8 |
| Viper, hood shut | 32 | 26 | 22 |
| Echo, silence until the last hop is missing, then 12 more | 25 | 35 | 45 |
| Echo, two hops before the Boot | 12 | 12 | 12 |
| Frost, the nod | 20 | 14 | 8 |
| Anubis, palm raised | 34 | 28 | 22 |
| Anubis, both hands open | 18 | 14 | 12 |
| Brass, points before the crank | 12 | 8 | 6 |
| Onyx, flare and gasp | 12 | 10 | 8 |

**Difficulty changes attention, not character.** The habits stay at every level, or nobody could learn them.

| | Easy | Normal | Hard |
|---|---|---|---|
| Reacts after | 14 ticks | 11 ticks | 9 ticks, never sooner |
| Shows its habit when triggered | always | three times in four | every second time, and sometimes as a trap |
| Uses its sure chains | rarely | often | nearly always |
| Learns from you | no | a move seen three times | a move seen twice |

- **A trap has the same tell.** Only what follows is different, and at most one time in four.
- **Being ahead is a way of fighting.** Only Titan and Anubis slow down. Volt shows off, Ronin comes to you, Halo keeps diving, Viper starts on the other leg, Echo plays, Frost closes the matter, Brass swings bigger, Onyx looks for the next pair. Nobody runs the clock.
- **Fair play:** a brain sees what a player sees: positions, poses, visible charge. It never reads the player's keys and never acts on a move before the reaction time is over.
- **The engine's help is gone.** It softens the computer's blows (to 61 % on Easy, 64 % on Normal, 88 % on Hard) only for its own brain, that is with `opponent` below 0. A brain outside hits at full strength. Easy and Normal must make up for it with fewer attacks and longer gaps; measure before setting the shares above.
- **It must know its losses.** The engine also corrects impossible inputs only for its own brain. A brain outside has to stop asking for throws with one arm, or for signatures without a head.
- **Heavy blows in a row until the guard breaks:** Titan 6; Frost, Anubis and Brass 5; all others 4.
- **Training** stays as it is: the opponent stands still, in its own idle.

## 13. For the home screen

The binding rules for Volt's screen (contract, section 11) hold for all ten: menu never lost, no flashing, soft version for reduced motion, sound only after the first click, subtitles, the page is whole again at once if the player leaves. Where a finale takes the menu with it, any click or key brings the page back at once. The marks that Viper and Brass leave never touch the menu or make a letter hard to read. Every robot uses the same steps (first poke, more, learned spot, too much, finale, after) with its own answer. What each one makes of you: Volt an admirer, Ronin someone who takes too long, Halo a detail to leave out, Titan someone to be careful with, Viper a patient, Echo a playmate, Frost a case, Anubis a weight, Brass a drummer, Onyx nothing.
