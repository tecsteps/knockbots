// The shared core of the ten computer opponents: eyes with a human delay, plans made of small steps, spacing,
// chains with the cancel windows of fight.cpp, defence. What a robot wants is in robots.js.
//
// Fair play. A brain knows its own body at once. Everything about the other fighter comes from a picture that is
// `react` ticks old (14, 11, 9 ticks = 467, 367, 300 ms at 30 ticks a second) and is carried forward as a person
// would do it: a walk goes on, a jump falls, a blow follows through. It never sees keys.
//
// What it notices about the other one, all from the same late picture: the same button again and again (wise, answered by
// outfox), jumping on the spot (hops, under), attack after attack from the air (airs), backing away and kicking (gives,
// stalk), a long time without a touch (dry, advance), and that he has had no chance to act for a while (lock: it waits).
// Also: two or more blows in a fixed order (learn: book, str, toCome; Normal and Hard only), blocked low until the last one and then
// answered (step 'string'), and expected in the pause between two of them (lull); somebody who does nothing but guard, hop or walk back (idler,
// press); own blows guarded in a row (stuck: then a throw) or into the air (missed: goes closer, takes another blow); a jump on the spot (spot).
//
// Porting to C++: no closures that keep state, no exceptions, plans are arrays of plain steps, one random stream.
import { ATTACK, DURATION } from './step.js'
export const LEFT = 1, RIGHT = 2, JUMP = 4, DOWN = 8, PUNCH = 16, KICK = 32, GRAB = 64, GUARD = 128, SPECIAL = 256, FWD = 1024, BACK = 2048
const ACTIONS = JUMP | PUNCH | KICK | GRAB | SPECIAL
// act: action in the engine; from, active: contact frames; reach: distance at the press from which it lands; low: must be guarded low; high: goes over a crouch
export const MOVE = {
  jab: { act: 5, keys: PUNCH, from: 5, active: 4, reach: 1.52, high: 1 }, low: { act: 8, keys: DOWN | PUNCH, from: 5, active: 4, reach: 1.42 },
  boot: { act: 6, keys: KICK, from: 12, active: 6, reach: 1.88, high: 1 }, sweep: { act: 9, keys: DOWN | KICK, from: 13, active: 5, reach: 1.78, low: 1 },
  throw: { act: 7, keys: GRAB, from: 7, active: 5, reach: 1.46 }, upper: { act: 15, keys: DOWN | FWD | PUNCH, from: 9, active: 6, reach: 1.36 },
  round: { act: 27, keys: BACK | KICK, from: 17, active: 5, reach: 2.2, high: 1 }, headbutt: { act: 28, keys: BACK | PUNCH, from: 12, active: 4, reach: 1.62, high: 1 },
  backfist: { act: 29, keys: GUARD | PUNCH, from: 14, active: 4, reach: 1.8, high: 1 }, sig: { act: 16, keys: SPECIAL },
  dive: { act: 10, from: 13, active: 9, reach: 1.61 }, airjab: { act: 26, from: 11, active: 9, reach: 1.41 },
}
const NAME = []; for (const k in MOVE) NAME[MOVE[k].act] = k
// signature of each robot: contact frames, length, range, low
export const SIG = [[10, 6, 36, 2.5], [14, 20, 46, 5.6], [9, 12, 43, 1.5], [17, 18, 50, 4.6, 1], [12, 10, 41, 2.6, 1], [12, 9, 38, 2.1], [13, 19, 45, 5.05], [14, 5, 39, 2.76], [18, 5, 48, 1.88], [11, 8, 42, 2.65]]
// What a level changes: attention and precision. Never the character. react: ticks until something seen is acted on, late:
// up to so many more. learn: how often a move must be seen to be expected, wary: how often that is used. quiet: length of
// the other one's turn, breath: share of it between two blows of one plan. air: answers a jump. slip: error in metres.
// wise: how often the same button twice, or three times and more in a row, gets the robot's own answer (mash). mercy: damage in a row after which it
// waits until the other one has been free to act for 12 ticks.
export const LEVEL = [
  { react: 14, late: 7, habit: 1, chain: .25, learn: 0, guard: .22, punish: .12, pace: 1.5, quiet: 1.7, breath: .8, wary: 0, air: .1, trap: 0, slip: .24, wise: [0, 0], mercy: 16 },
  { react: 11, late: 5, habit: .75, chain: .55, learn: 3, guard: .8, punish: .45, pace: 1.12, quiet: 1.5, breath: .7, wary: .65, air: .65, trap: 0, slip: .16, wise: [.3, .65], mercy: 24 },
  { react: 9, late: 3, habit: .5, chain: .93, learn: 2, guard: 1.2, punish: .75, pace: .8, quiet: .72, breath: 0, wary: .55, air: .85, trap: .25, slip: .04, wise: [.75, .97], mercy: 34 },
]
// Steps of a plan
export const hit = (name, o) => ({ op: 'hit', name, ...o })               // press an attack; then: true = as a cancel of the one before
export const then = name => hit(name, { then: true })
export const go = (to, max = 45, force) => ({ op: 'go', to, max, force }) // walk in until this close; not close enough in time: give the plan up, unless forced
export const away = (to, max = 30) => ({ op: 'away', to, max })           // walk back until this far
export const hold = (keys, n) => ({ op: 'hold', keys, n })
export const tell = (name, n, keys = 0) => ({ op: 'tell', name, n, keys }) // the picture and sound before or after a habit; nothing interrupts it but a blow
export const leap = (dir, o) => ({ op: 'leap', dir, ...o })               // jump; kick: 'dive' or 'airjab'; back: second jump of Echo; short: steer Halo to land in front
export const guard = (kind, wait = 40) => ({ op: 'block', kind, wait, max: 80, sure: true }) // behind the arms until this blow comes, then the answer
export const duck = (kind, wait = 34) => ({ op: 'duck', kind, wait })     // the same under a high blow
export const bait = (kind, wait = 45) => ({ op: 'bait', kind, wait })     // just out of its reach, then in
export const meet = (name, max = 40) => ({ op: 'meet', name, max })          // somebody walks in: strike so that he walks into it
export const only = when => ({ op: 'only', when })                        // goes on only if the last blow was a 'hit', 'block' or 'miss'

const clamp = (x, a, b) => x < a ? a : x > b ? b : x
const still = () => ({ x: 0, y: 0, vx: 0, vy: 0, act: 0, fr: 0, dur: 0, used: 0, airUsed: 0, cd: 0, hp: 150, face: 1, type: 0, stage: 0, held: 0, charge: 0 })
function read(o, g, n, i) { const b = 8 + i * 19; o.x = g[b]; o.y = g[b + 1]; o.face = g[b + 2]; o.hp = g[b + 3]; o.act = g[b + 4]; o.fr = g[b + 5]; o.dur = g[b + 6]; o.vx = g[b + 7]; o.vy = g[b + 8]; o.combo = g[b + 9]; o.type = g[b + 11]; o.used = n[b + 15]; o.airUsed = n[b + 16]; o.cd = g[b + 18]; o.arms = (g[55 + i * 3] >= 28) + (g[56 + i * 3] >= 28); o.shins = g[57 + i * 3] >= 26; o.head = g[69 + i * 3] >= 32; o.legs = (g[70 + i * 3] >= 32) + (g[71 + i * 3] >= 32); o.stage = g[75 + i * 6] || 0; o.held = g[76 + i * 6] || 0; o.charge = g[77 + i * 6] || 0; return o }

export class Mind {
  constructor(robot, id, level, seed, side = 1) {
    this.robot = robot; this.id = id; this.level = level; this.side = side; this.L = LEVEL[clamp(level, 0, 2)]; this.R = this.L.react; this.tune = robot.tune[clamp(level, 0, 2)]; this.sharp = this.tune[4] ?? 1; this.s = (seed ^ 0x5bd1e995 ^ id * 7919) | 0
    this.past = Array.from({ length: this.R + 1 }, still); this.me = still(); this.foe = still(); this.seen = still(); this.t = 0
    this.plan = null; this.at = 0; this.phase = 0; this.n = 0; this.wait = 12; this.quiet = 0; this.out = 0; this.last = ''; this.keys = 0
    this.threat = ''; this.alert = 0; this.count = {}; this.lastSeen = -999; this.expected = ''; this.calm = 0; this.dry = 0; this.contacts = 0; this.guards = 0; this.retreat = 0; this.gate = {}; this.hits = 0; this.taken = 0
    this.tell = null; this.locked = false; this.mood = 'calm'; this.err = 0; this.jump = 0; this.rest = 0; this.cover = false; this.sway = 0; this.mem = {}; this.starts = 0; this.wasAct = 0; this.wasFr = 0; this.wasHp = 150; this.blows = 0; this.wake = 0; this.gives = 0; this.idle = this.idleAt = this.idleTill = 0; this.escape = 0; this.same = 0; this.sameKind = ''; this.wise = false; this.hops = 0; this.lock = 0; this.slack = 0; this.airs = 0; this.hunts = 0; this.dug = 0; this.fav = ''; this.favs = 0; this.string = ''; this.stringN = 0; this.book = {}; this.str = ''; this.toCome = 0; this.stuck = 0; this.missed = 0; this.spot = false; this.offAt = 0; this.lulled = -1; this.dir = 0; this.dirAt = -99; this.decided = 0; this.going = 0; this.usedSig = 0; this.wasDur = 0; this.streak = 0; this.perfect = false; this.fidget = 0; this.bias = ''
  }
  r() { let t = this.s = this.s + 0x6D2B79F5 | 0; t = Math.imul(t ^ t >>> 15, 1 | t); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 }
  chance(p) { return this.r() < p }
  int(a, b) { return a + (this.r() * (b - a + 1) | 0) }
  // a weighted choice: [weight, name, plan]; a rival adds 10 points to one of them, and what came last time is less likely now
  pick(list) { let sum = 0; for (const o of list) { if (o[0] > 0 && o[1] === this.bias) o[0] += 10; if (o[1] === this.fav) o[0] *= this.favs > 1 ? .3 : .6; sum += Math.max(0, o[0]) } let x = this.r() * sum
    for (const o of list) if (o[0] > 0 && (x -= o[0]) <= 0) { this.favs = o[1] === this.fav ? this.favs + 1 : 1; this.fav = o[1]; return o[2] } return null }
  // one roll per occasion: a habit shows always, three times in four, or every second time
  habit(name, gap = 80) { if (this.t < (this.gate[name] || 0)) return false; this.gate[name] = this.t + gap; return this.chance(this.L.habit) }
  trap(name) { return this.chance(this.L.trap) && (!name || this.can(name)) } // the same tell, another blow
  ticks(name) { return this.robot.tells[name][this.level] }

  think(g, n) {
    this.look(g, n); if (this.level < 0 || g[2]) return this.keys = 0
    const own = this.act2(g), k = g[1] > 0 ? this.keys & ~ACTIONS | own & (FWD | BACK) : this.steady(this.act() | 0) | own, { me } = this, air = me.y > 0 || me.vy > 0
    const f = (air ? this.foe.x > me.x : me.face > 0) ? RIGHT : LEFT // in the air the engine turns it at once to where the other one really is: there it goes by what it sees
    return this.keys = k & 1023 & ~(k & (FWD | BACK) ? 3 : 0) | (k & FWD ? f : 0) | (k & BACK ? 3 ^ f : 0)
  }
  // the one decision inside the own signature: taken once, at its start, by the robot's character (option in robots.js).
  // again: the button a second time after a clean hit; kick: Halo's encore; hold: so many ticks; fwd, back: a direction, pressed after the button
  act2() { const { me } = this; if (me.act !== 16) { this.opt = undefined; return 0 }
    if (this.opt === undefined) { this.opt = null; if (me.fr < 9) this.opt = this.robot.option?.(this) || null; this.optHold = this.opt === 'hold' ? this.int(5, this.level === 2 ? 20 : 14) : 0 }
    if (!this.opt || me.fr < 2) return 0
    if (this.opt === 'again' || this.opt === 'kick') { const key = this.opt === 'kick' ? KICK : SPECIAL; if (this.sure2 !== this.starts && me.used) { this.sure2 = this.starts; this.optOn = me.used === 1 ? this.chance(this.L.chain * this.sharp) : this.id === 9 && this.level === 2 && this.chance(.12) } return me.used && this.optOn && !me.stage && !(this.keys & key) ? key : 0 }
    if (this.opt === 'hold') return me.fr < 11 && !me.used && me.held < this.optHold ? SPECIAL : 0
    return this.opt === 'fwd' ? FWD : BACK }
  look(g, n) {
    this.t++; const me = read(this.me, g, n, this.side), N = this.R + 1, slot = this.t % N, want = this.dry > 420 ? Math.min(9, this.R) : this.R
    this.eyes = this.eyes === undefined ? this.R : this.eyes + Math.sign(want - this.eyes); const R = this.eyes // fourteen seconds without a touch: now it looks closely, one tick at a time, until something lands
    read(this.past[slot], g, n, 1 - this.side); const s = this.past[(slot + N - R) % N], was = this.seen, foe = this.foe; if (this.t <= R) Object.assign(s, this.past[slot], { act: 0, fr: 0, vx: 0 }) // before the bell both stand still
    if (this.t === 1) this.bias = this.robot.rivals?.[this.past[slot].type] || ''
    // the old picture, carried forward
    Object.assign(foe, s); const slide = s.dur ? 5.2 * s.vx : s.act === 1 || s.y > 0 && !this.spot ? s.vx * R * .9 : 0; foe.x = clamp(s.x + slide, -4.6, 4.6)
    if (s.y > 0 || s.vy > 0) { foe.y = Math.max(0, s.y + s.vy * R - .00425 * R * R); foe.vy = foe.y ? s.vy - .0085 * R : 0 }
    foe.now = s.act === 16 && s.held && (s.type === 1 || s.type === 7) && s.fr < 14 ? Math.min(11, s.fr + 1) : s.fr + R; /* a pose that is held is there for everybody to see */ this.d = Math.max(Math.abs(foe.x - me.x), foe.y < .8 && me.y < .8 ? 1.14 : 0) + this.err
    this.free = !me.dur && !me.y && !(me.vy > 0); this.ready = !me.cd && this.can('sig'); this.wall = -me.x * me.face > 3.7; this.foeWall = foe.x * me.face > 3.8
    const lead = me.hp - s.hp; this.ahead = lead > 28; this.behind = lead < -28; this.hurt = me.hp <= 52.5
    this.high = s.act === 4; this.down = s.act === 30 || s.act === 12
    // what the other one is doing
    const fresh = ATTACK(s.act) && (s.act !== was.act || s.fr < was.fr)
    if (fresh) { const k = NAME[s.act]; if (this.t - this.lastSeen > 130) this.count = {}; if (this.lastKind !== k) for (const q in this.count) this.count[q] *= .6; this.count[k] = (this.count[k] || 0) + 1; this.same = this.lastKind === k && this.t - this.lastSeen < 200 ? this.same + 1 : 1; this.wise = this.same > (MOVE[k].keys ? 1 : 2) && k !== 'sig' && this.chance(this.wise && this.same > 3 && this.level ? .95 : this.L.wise[this.same > 2 ? 1 : 0] * (this.robot.wise || 1)); this.learn(k); this.hops = 0; this.airs = k !== 'dive' && k !== 'airjab' ? 0 : this.t - this.lastSeen < 200 ? this.airs + 1 : 1; this.lastKind = k; this.lastSeen = this.t; this.threat = k; this.alert = this.t + (this.expected === k ? 0 : this.int(0, this.L.late)); this.passed = false; if (k === 'sig') this.usedSig = this.t
      this.expected = this.L.learn && this.count[k] >= this.L.learn ? k : '' }
    if (this.t - this.lastSeen > 130) this.expected = ''; if (this.t - this.lastSeen > 200) this.wise = false
    // somebody who only jumps; and how much the other one has lost without a moment to act
    // how far his last jump really went: who jumps on the spot, at the wall for example, does not fly in
    if (s.y > 0 && !(was.y > 0)) this.offAt = s.x; if (!(s.y > 0) && was.y > 0) this.spot = Math.abs(s.x - this.offAt) < .35
    if (s.act === 2 && was.act !== 2) this.hops++; this.grounded = s.y > 0 || s.vy > 0 ? 0 : (this.grounded || 0) + 1; if (this.grounded > 45) this.hops = 0
    this.slack = s.dur && !ATTACK(s.act) ? 0 : this.slack + 1; if (this.slack >= 12) this.lock = 0; if (s.hp < was.hp) this.lock += was.hp - s.hp
    this.calm = ATTACK(s.act) || ATTACK(me.act) || me.act === 11 || me.act === 12 || me.act === 30 ? 0 : this.calm + 1
    if (g[3] !== this.contacts) { this.contacts = g[3]; this.dry = this.hunts = 0 } else this.dry++
    this.guards = clamp(this.guards + (s.act === 4 || s.act === 3 ? 1 : -.6), 0, 90); this.retreat = s.act === 1 && s.vx * me.face > .01 ? this.retreat + 1 : 0
    if (s.act === 2 && was.act !== 2 && s.vx * me.face < -.01) this.jump = 1; if (!s.y && !(s.vy > 0)) this.jump = 0
    this.comes = s.act === 1 && s.vx * me.face < -.01; this.gives = clamp(this.gives + (this.retreat ? 1 : this.comes ? -.7 : -.1), 0, 240); Object.assign(was, s)
    // my own body
    if (ATTACK(this.wasAct) && (me.act !== this.wasAct || me.fr < this.wasFr)) { this.streak = this.out === 1 ? this.streak + 1 : 0; this.missed = this.out ? 0 : this.missed + 1; this.robot.after?.(this, this.last, this.out, !ATTACK(me.act)) }
    if (!ATTACK(me.act) && !ATTACK(this.wasAct)) this.streak = 0
    if (ATTACK(me.act) && (me.act !== this.wasAct || me.fr < this.wasFr)) { this.starts++; this.dug = 0; this.out = 0; this.perfect = false; this.last = NAME[me.act] }
    if (ATTACK(me.act) && me.used && !this.out) { this.out = me.used; this.blows++; if (me.used === 1) { this.hits++; this.stuck = 0 } else { this.stuck++; this.perfect = g[46] === 1 } }
    this.wasHit = me.hp < this.wasHp; if (this.wasHit) this.taken++; const caught = me.act === 4 && me.dur && !this.wasDur; if (this.wasHit || caught) { this.blows++; this.robot.touched?.(this, this.wasHit) }
    this.wasAct = me.act; this.wasFr = me.fr; this.wasHp = me.hp; this.wasDur = me.dur
  }
  // Two or three different buttons in a fixed order, again and again. A string is what comes without a pause; seen twice, it is
  // known, and its first blow gives away the last. str: that last blow, toCome: how many blows until then
  learn(k) { const goes = this.t - this.lastSeen < 44 && this.stringN < 4; this.string = goes ? this.string + ' ' + k : k; this.stringN = goes ? this.stringN + 1 : 1; this.str = ''; if (!this.L.learn || k === 'sig') return
    if (this.stringN > 1) this.book[this.string] = (this.book[this.string] || 0) + 1
    let best = 1; for (const q in this.book) { const last = q.slice(q.lastIndexOf(' ') + 1), more = q.split(' ').length - this.stringN; if (this.book[q] > best && MOVE[last].from > 6 && (q + ' ').startsWith(this.string + ' ')) { best = this.book[q]; this.str = last; this.toCome = more } }
    if (this.str && !this.wise) this.wise = this.chance(Math.min(.97, (this.L.wise[1] + .08 * (best - 2)) * (this.robot.wise || 1))) } // surer every time it comes
  // he only guards, walks away or hops: no blow for four seconds while he is clearly behind, or for ten. Then it is no use
  // to be polite. Somebody who just stands there needs no hurry: he sees the usual habits
  idler() { const n = this.t - Math.max(this.lastSeen, 0); return (n > 300 || n > 120 && this.me.hp - this.seen.hp > 18) && (this.guards > 15 || this.gives > 20 || this.hops > 0 || this.seen.y > 0) }
  // two blows in a row into the air: the eye was wrong, so go closer than it says
  short() { return Math.min(.6, Math.max(0, this.missed - 1) * .2) }
  // between two of his strings, once he has shown the same one three times: do not stand there and wait for its first blow. One thought per pause
  lull() { const since = this.t - this.lastSeen; if (!this.L.learn || this.d > 1.9 || since < 16 || since > 150 || this.lulled === this.lastSeen || ATTACK(this.seen.act)) return null
    let best = 2, last = ''; for (const q in this.book) if (this.book[q] > best) { best = this.book[q]; last = q.slice(q.lastIndexOf(' ') + 1) } if (!last) return null; this.lulled = this.lastSeen
    if (!this.chance(Math.min(.95, this.L.wise[1] + .08 * (best - 3)))) return null
    return this.can('throw') && this.d < 1.6 && this.high && this.chance(.4) ? [go(1.38, 12), hit('throw')] : [{ op: 'string', kind: last, max: 60, lull: true, early: this.robot.highOnly || last === 'throw' }] }
  press() { if ((this.hops || this.seen.y > 0) && this.missed > 1) { this.missed = 0; const q = this.can('jab') ? 'jab' : this.can('boot') ? 'boot' : this.middle(); return this.robot.hops && this.can('dive') && this.d > 1.5 && this.chance(.6) ? [leap(FWD, { kick: 'dive', at: 0 })] : q ? [go(1.22, 90), hit(q)] : null } // two blows into the air: something else
    if (this.hops || this.seen.y > 0) return this.under(true)
    if (this.gives > 40 && !this.foeWall && this.can('sweep') && this.missed) return [go(MOVE.sweep.reach - .3, 220), hit('sweep')] // walks backwards out of every throw: low and long
    const k = this.can('throw') && !(this.fav !== 'press' && this.stuck < 1 && this.chance(.35)) ? 'throw' : this.can('sweep') && this.stuck < 2 ? 'sweep' : this.can('throw') ? 'throw' : this.middle(); this.fav = k === 'throw' ? 'throw' : 'press'
    return k ? [go(k === 'throw' ? 1.34 : MOVE[k].reach - .14, 220), hit(k)] : null }
  // what the damage still allows
  can(name) { const m = this.me, k = MOVE[name]; if (k?.high && this.seen.legs === 2) return false // a fighter without legs stands too low for it
    if (name === 'sig') return !m.head && !(this.id === 4 || this.id === 5 ? m.shins : m.arms === 2); if (name === 'throw') return !m.arms; if (name === 'headbutt') return !m.head; if (name === 'jump' || name === 'dive') return m.legs < 2
    if (!k) return false; if (k.keys & PUNCH || name === 'airjab') return m.arms < 2; if (name === 'round') return !m.shins && !m.legs; if (name === 'sweep') return !m.legs; return m.legs < 2 }
  // the next best thing if a move is lost
  instead(name) { for (const k of this.robot.instead || []) if (this.can(k)) return k; for (const k of ['boot', 'headbutt', 'jab', 'low', 'sweep', 'throw', 'upper']) if (this.can(k)) return k; return '' }
  // the distance at the moment a blow would arrive, if the other one goes on walking
  meets(name) { const from = name === 'sig' ? 6 : Math.min(MOVE[name].from, 14); return this.d + (this.dry > 240 ? .1 : this.comes ? -.05 * from : this.retreat > 2 && !this.foeWall ? .04 * from : 0) }
  reach(name) { return name === 'sig' ? SIG[this.id][3] : MOVE[name].reach }
  start(plan, sure = false) { // sure: 1 = no second thoughts, 2 = nothing seen on the way changes it
    if (!plan) return; if (this.robot.swap && !this.wise) plan = this.robot.swap(this, plan) || plan; this.rest = 0; this.sure = sure; this.plan = plan; this.at = this.phase = this.n = 0; this.locked = false; this.tell = null }
  drop() { this.plan = null; this.tell = null; this.locked = this.push = false }

  // close to somebody who keeps his distance and kicks: not with the arms down
  wary() { return this.level > 0 && this.gives > 90 && this.t - this.lastSeen < 400 && this.d < 1.95 && !this.high && !this.robot.never }
  // standing about: one thing for at least a quarter of a second, so that nobody trembles on the edge of a distance
  settle(k) { if (this.idleAt < this.t - 1 || k !== this.idle && this.t >= this.idleTill) { this.idle = k; this.idleTill = this.t + (k & (FWD | BACK) ? this.robot.step || 10 : 7) } this.idleAt = this.t; return this.idle }

  act() {
    const { me, robot, L } = this
    if (me.act === 11 || me.act === 12 || me.act === 30) return this.caught()
    if (this.wasDown) { this.wasDown = false; this.wait = this.int(3, 8); if (robot.answer) this.start(robot.answer(this, this.wasDownBy)) }
    if (me.act === 4 && me.dur) { if (this.plan?.[this.at]?.op === 'under') { this.phase = 2; return GUARD } if (this.plan?.[this.at]?.op === 'string') { this.phase = 2; return this.plan[this.at].early ? GUARD : GUARD | DOWN } if (this.plan?.[this.at]?.op !== 'block') { this.drop(); this.start([{ op: 'block', kind: this.threat, max: 14 }]) } this.phase = 2; return this.guardKeys(this.threat) }
    if (this.dry > 330 && this.free && !this.locked && !this.push && !ATTACK(this.seen.act)) { this.dry = 210; this.quiet = 0; this.push = true; this.start(this.advance(), 2) } // eleven seconds without a touch: enough of habits and waiting
    if (this.plan && this.wise && this.sure !== 2 && !this.locked && this.free && this.d < 3.4) this.drop() // the same again: stop what you are doing
    if (this.plan) { if (!this.locked && this.free && this.sure !== 2) this.notice(); const k = this.run(); if (this.plan) return k; if (ATTACK(me.act)) return 0 }
    if (ATTACK(me.act)) return 0
    if (!this.free) return 0
    this.notice(); if (this.plan) return this.run()
    if (this.lock > L.mercy * (this.wall ? 1.2 : 1)) return this.settle(robot.rest ? robot.rest(this) : 0) // let him stand up and do something
    if (this.wise && this.d < 3.4) { this.start(this.outfox(this.lastKind), 2); if (this.plan) return this.run() }
    if (this.dry < 240) this.start(robot.habit(this)); if (this.plan) return this.run()
    if (this.idler()) { if (this.quiet > 4) this.quiet = 4; if (!this.quiet && !this.down && (this.d < 3.6 || this.dry > 90)) { this.start(this.press(), true); if (this.plan) return this.run() } }
    if (this.start(this.lull(), 2), this.plan) return this.run()
    if (this.quiet > 0) { this.quiet--; return this.settle(robot.rest?.(this) || (this.wary() ? this.guardKeys(this.lastKind) : 0)) } // the other one's turn
    if (--this.wait <= 0) { this.wait = Math.round((robot.every + this.int(-3, 5)) * L.pace * this.tune[0]); this.err = (this.r() * 2 - 1) * L.slip / this.sharp; this.sway = this.r(); this.decided = this.t; this.cover = this.chance(this.tune[1])
      const own = this.expected && this.chance(L.wary) && this.d < 2.9 ? this.expect(this.expected) : null
      const bored = this.calm > 200 || this.dry > 300 && this.chance(.6) ? this.advance() : null
      this.push = false; this.start(own || bored || (this.level && this.gives > 90 && this.dry < 240 && this.t - this.lastSeen < 400 && this.d < 3.2 && !this.high && this.chance(L.wary) && this.stalk()) || (this.guards > 42 && this.chance(.6) && this.siege()) || (this.d < 2.4 && (ATTACK(this.seen.act) || this.comes) && this.chance(this.tune[3]) ? null : this.starts || this.t > 240 || !robot.open ? robot.decide(this) : robot.open(this)), !!own); if (this.plan) return this.run() }
    if ((this.cover || this.wary()) && this.d < 2.1 && !this.high && !this.down) return this.settle(robot.crouch ? DOWN : this.guardKeys(this.expected)) // a while behind the arms, or low on the ground
    if (this.dry > 180 && !this.down) return this.settle(this.d > 1.4 ? FWD : 0) // too long without a touch: goes closer than it likes
    return this.settle(robot.feet ? robot.feet(this) : this.feet(robot.keep))
  }
  // from above: the one blow left to somebody without arms against somebody without legs
  above() { return this.can('dive') ? [leap(FWD, { kick: 'dive' })] : null }
  // nobody waits for ever: goes there and strikes, whatever the other one does
  advance() { const quick = this.can('jab') ? this.robot.near === 'low' ? 'low' : 'jab' : ''
    if (this.hunts > 2) { this.hunts++; if (this.offAt !== undefined && !this.spot && this.chance(.5)) return this.under(true); const far = this.can('boot') ? 'boot' : this.middle(); if (this.ready && this.d < SIG[this.id][3] - .2 && !this.foe.y) return [hit('sig')]; if (far) return this.foe.y > 0 ? [{ op: 'catch', name: far }] : [go(MOVE[far].reach - .2, 120), hit(far)] } // ran away from the short ones: now the long ones
    if (this.hops || this.foe.y > 0) { this.hunts++; return this.under() } if (quick && this.chance(this.hunts++ ? .7 : .2)) return [go(1.34, 200), hit(quick)] // who walks away is caught at the wall, with something fast
    if (this.ready && this.d < SIG[this.id][3] - .2) return [hit('sig')]
    if (this.robot.hops && this.can('dive') && this.d > 1.9 && this.d < 3.6) return [leap(FWD, { kick: 'dive', at: .02 })]; return  this.walkIn(this.middle()) }
  walkIn(k) { return k ? [go(MOVE[k].reach - .06, 100), hit(k)] : this.above() }
  // somebody who only hops: walk under him and time the blow for the way down
  under(now) { const k = this.can('upper') && (now || this.robot.air === 'upper' || this.dry > 240 || this.chance(.4)) ? 'upper' : this.can('boot') ? 'boot' : this.can('headbutt') ? 'headbutt' : ''; return k ? [{ op: 'catch', name: k }] : null }
  // the same button again and again: the robot's own answer, else guard, crouch or distance
  outfox(k) {
    if (this.str && !(this.d > 2 && this.robot.mash && this.chance(.5))) return this.d > 1.95 ? this.comes ? [meet(this.middle())] : null : [{ op: 'string', kind: this.str, max: 90, early: this.robot.highOnly || this.str === 'throw' }]
    if (this.dug > 1) { this.dug = 0; const mid = this.middle(); if (mid) return [go(MOVE[mid].reach - .06, 26), hit(mid)] } // guarded twice: enough
    const p = MOVE[k].keys && this.robot.mash?.(this, k) || this.usual(k); if (p?.some(s => s.op === 'block' || s.op === 'duck')) this.dug++; return p }
  // the blow for kicking distance; some robots have two
  middle() { const { mid, mid2 } = this.robot, k = mid2 && this.can(mid2) && this.chance(.35) ? mid2 : mid; return this.can(k) ? k : this.instead(k) }
  usual(k) { if (!MOVE[k].keys) return this.chance(.7) ? [guard(k)] : this.under() || [guard(k)] // from the air, again and again: guard, then strike when he lands
    const m = MOVE[k], { d, robot } = this, mid = this.middle() || k, far = MOVE[mid].reach, short = m.reach < far - .12
    if (k === 'throw') return d < 1.5 ? [hit('jab'), then('jab')] : this.comes ? [meet('boot')] : [go(1.82, 30), hit('boot')]
    if (d > m.reach + .06) { if (this.comes && this.chance(.6)) return [meet(mid)] // he walks in
      if (short) return [go(far - .06, 40), hit(mid)] // his button is shorter than mine
      return !robot.never && !this.wall ? [bait(k)] : d < m.reach + .4 ? [guard(k)] : null }
    if (m.low && robot.highOnly) return [hit(robot.near)]
    if (short && !this.wall && !robot.never && this.chance(.35)) return [away(m.reach + .22, 12), hit(mid)]
    return m.high && this.chance(robot.duck) ? [duck(k)] : [guard(k)] }
  // somebody who backs away and kicks whoever follows: walks to the edge of the kick, takes it on the arms and answers; no kick, then in
  stalk() { const quick = this.can(this.robot.near) ? this.robot.near : this.instead(this.robot.near), k = this.lastKind === 'round' || this.lastKind === 'sweep' ? this.lastKind : 'boot'; if (!quick) return null; this.gives -= 30
    return [go(1.72, 50, true), this.robot.never ? duck(k, 26) : guard(k, 26), go(MOVE[quick].reach - .06, 50), hit(quick)] }
  // somebody who does nothing but guard: the robot's own way through, else a throw
  siege() { if (this.stuck > 1 && this.can('throw')) return [go(1.38, 70), hit('throw')]; return this.robot.siege?.(this) || (this.can('throw') ? [go(1.4, 60), hit('throw')] : [go(1.7, 60), hit('sweep')]) }
  // spacing: closes in, gives way, or sways a little in between
  // It starts at the edge of its distance and stops in the middle, and a step has a length: robot.step ticks, longer for the heavy ones
  feet([a, b]) { const { d, robot } = this, mid = (a + b) / 2, stop = robot.never || a < 1.3 ? a + .04 : mid; if (d > b) this.going = 1; else if (d < a) this.going = -1; else if (this.going > 0 ? d < stop : d > mid) this.going = 0
    if (this.going > 0) return this.wall && this.comes ? 0 : FWD; if (this.going < 0) return this.wall || robot.never ? 0 : BACK
    return this.t - this.decided > (robot.step || 10) ? 0 : this.sway < .2 && d > a + .3 ? FWD : this.sway > .85 && !robot.never && !this.wall ? BACK : 0 }
  // nobody turns round on the spot: between a step in and a step back there is a moment of standing, except to get out of the way
  steady(k) { const dir = k & FWD ? 1 : k & BACK ? -1 : 0; if (!dir || k & ACTIONS || this.me.y || !this.free) return k
    if (this.dir === -dir && this.t - this.dirAt < 13 + (this.robot.step || 10) / 3 && this.sure !== 2) return k & ~(FWD | BACK); this.dir = dir; this.dirAt = this.t; return k }
  caught() {
    const { me, L } = this; if (!this.wasDown) { this.wasDownBy = this.threat; this.wasDown = true; this.drop(); this.quiet = 0; if (this.chance(this.tune[3])) this.done(); this.escape = this.r(); this.wake = this.r() }
    if (me.act === 11 && me.combo >= 2 && me.fr >= this.R - 4 && (this.wise || this.escape < L.guard * .55)) return this.robot.never || this.wise ? this.guardKeys(this.lastKind) : BACK
    if (me.act === 30 && me.dur - me.fr < 4 && this.wise) return this.guardKeys(this.lastKind)
    if (me.act === 30 && me.dur - me.fr < 4 && this.wake < L.guard * .6) return GUARD | (this.wake < L.guard * .3 ? DOWN : 0)
    return 0
  }
  guardKeys(kind) { const low = kind === 'sweep' || kind === 'sig' && SIG[this.foe.type][4] && !(this.foe.type === 3 && this.d < 1.5); return GUARD | (low && !this.robot.highOnly ? DOWN : 0) }
  // a blow has been seen: decide once what to do about it
  notice() {
    if (this.jump === 1 && this.seen.y > .15 && this.d < 2.6 + (this.hops > 2 ? .4 : 0)) { this.jump = 2; if ((this.hops > 2 || this.dry > 240) && this.d < 3) { if (this.chance(.35 + .25 * this.level)) this.start(this.under(), 2); return } const known = this.level && this.airs > 1; if (this.d < 2.6 && this.chance(known ? .93 : this.L.air * Math.min(1.3, .5 + this.tune[2] / 2))) { const how = this.robot.air; this.start(how === 'upper' && this.can('upper') ? [{ op: 'antiair' }] : how === 'away' && this.chance(.3) ? [this.can('jump') && this.robot.hops ? leap(BACK) : away(3, 26)] : [{ op: 'under' }]); return } }
    const k = this.threat; if (!k || this.t < this.alert) return; const { foe, d, robot, L, seen } = this
    if (!ATTACK(seen.act)) { this.threat = ''; return }
    const m = MOVE[k], sg = SIG[foe.type], from = k === 'sig' ? sg[0] : m.from, end = from + (k === 'sig' ? sg[1] : m.active), long = k === 'sig' ? sg[2] : DURATION[m.act], range = (k === 'sig' ? sg[3] : m.reach) + (foe.y > 0 ? .5 : .15)
    const now = foe.now
    if (now < end && !seen.used) { if (this.passed) return; this.passed = true; if (d > range) return
      if (this.quiet > 0 && this.level === 0) return
      let p = robot.guard / 100 * L.guard * this.tune[2]; if (this.expected === k) p = Math.min(.88, p + .3); else if (k === 'sig') p = Math.max(p, (robot.sees || robot.guard) / 100 * L.guard); // the big one is easy to see
       const plan = this.chance(p) ? this.expected === k && m.high && this.chance(robot.duck) ? [{ op: 'duck', kind: k }] : robot.defend?.(this, k, from - now) || (k === 'throw' ? null : [{ op: 'block', kind: k, late: robot.late ? from - 2 - this.int(0, 1) : 0, max: 60 }]) : null
      if (plan) this.start(plan); return }
    // it has gone past: is there time for an answer?
    this.threat = ''; const left = long - now; if (left < 6 || seen.used === 1 || !this.chance(robot.punish / 100 * L.punish * this.tune[2])) return
    this.start(robot.counter?.(this, k, left) || this.punish(left))
  }
  // the robot's own answers: near and mid name its favourite blow at arm's length and at kicking distance
  punish(left) { const { d, robot } = this, near = robot.near, mid = robot.mid
    if ((near === 'jab' || near === 'low') && left >= MOVE[mid].from + 2 && d < MOVE[mid].reach - .04 && this.chance(.5)) return [hit(mid)] // time enough for the heavy one
    if (left >= MOVE[near].from + 1 && d < MOVE[near].reach - .02) return near === 'jab' || near === 'low' ? [hit(near), then(near)] : [hit(near)]
    if (left >= 6 && d < 1.42 && MOVE[near].from > 6) return [hit('jab')]
    return left >= MOVE[mid].from && d < MOVE[mid].reach - .02 ? [hit(mid)] : null }
  // the same thing again and again: be there first
  expect(k) { const m = MOVE[k], { d, robot } = this, near = robot.near, mid = this.middle(), answer = () => hit(d < 1.4 ? near : mid)
    if (k === 'dive' || k === 'airjab') return this.seen.act === 2 && d < 1.7 && this.foe.y > .3 ? [hit('upper')] : [hold(GUARD, 26), answer()]
    if (k === 'throw') return d < 1.6 ? [hit('jab'), then('jab')] : null
    if (k === 'sweep') return this.robot.highOnly ? [answer()] : [hold(GUARD | DOWN, 24), answer()]
    if (m.reach && d > m.reach + .02) return d < m.reach + .7 ? [{ op: 'bait', kind: k, wait: this.int(24, 50) }] : null
    if (m.high) return d < 1.9 ? this.chance(robot.highOnly ? .15 : .65) ? [{ op: 'duck', kind: k, wait: this.int(16, 34) }, answer()] : [{ op: 'block', kind: k, wait: this.int(16, 34), max: 60 }] : [hit(mid)]
    return d < 1.6 ? [{ op: 'block', kind: k, wait: this.int(16, 34), max: 60 }] : [hit(mid)] }

  next() { this.at++; this.phase = this.n = 0; this.tell = null; this.locked = false; if (this.at >= this.plan.length) { this.plan = null; return false } return true }
  // a string that broke off: leave out the rest of it, keep what comes after
  skip(from = 0) { this.done(); this.at += from; while (this.plan[this.at]?.then) this.at++; this.at--; this.next() }
  run() {
    for (let turns = 0; turns < 6 && this.plan; turns++) {
      const s = this.plan[this.at], { me, d, free, L, robot } = this; if (this.rest > 0 && free) { if (s.op !== 'tell') { this.rest--; return 0 } this.rest = 0 } this.n++
      switch (s.op) {
        case 'hold': if (ATTACK(me.act)) { this.n--; return 0 } if (this.n > s.n) { this.next(); continue } return s.keys
        case 'tell': if (ATTACK(me.act)) { this.n--; return 0 }
          { const nx = this.plan[this.at + 1]; if (nx?.op === 'hit' && !this.can(nx.name)) { this.drop(); continue } } // no false tell for a blow that is lost
          this.locked = true; if (this.n > s.n) { this.next(); continue } this.tell = { name: s.name, left: s.n - this.n + 1, of: s.n }; return s.keys & GUARD && this.level && this.lastKind === 'sweep' && this.t - this.lastSeen < 200 ? this.guardKeys('sweep') : s.keys
        case 'go': if (ATTACK(me.act)) { this.n--; return 0 } if (d <= Math.max(1.16, s.to - this.short() - (this.push || this.dry > 200 || this.retreat > 3 && !this.foeWall && d < 2.4 ? .22 : 0))) { this.next(); continue } if (this.n > s.max) { if (s.force || d < s.to + .12) this.next(); else this.drop(); continue } return FWD
        case 'away': if (ATTACK(me.act)) { this.n--; return 0 } if (d >= s.to || this.wall || this.n > s.max) { this.next(); continue } return BACK
        case 'only': if (ATTACK(me.act)) return 0; if (s.when === 'hit' && this.out !== 1 || s.when === 'block' && this.out !== 2 || s.when === 'miss' && this.out ) { this.drop(); continue } this.next(); continue
        case 'block': { // until the blow has passed or has been taken
          const m0 = MOVE[s.kind], sg0 = SIG[this.foe.type]
          if (this.phase === 2 && free) { const k = s.kind; this.drop(); this.threat = ''; const left = m0 ? (k === 'sig' ? sg0[2] - sg0[0] : DURATION[m0.act] - m0.from) - 9 : 16; if (k && (s.sure || this.chance(this.robot.punish / 100 * this.L.punish * this.tune[2]))) this.start(this.robot.counter?.(this, k, left) || this.punish(left), this.sure); continue }
          const m = MOVE[s.kind], sg = SIG[this.foe.type], end = m ? s.kind === 'sig' ? sg[0] + sg[1] : m.from + m.active : 0
          if (this.phase < 2 && (this.n > s.max || !(s.wait && this.n < s.wait) && (!ATTACK(this.seen.act) || this.foe.now > end + 2))) { this.drop(); continue }
          if (s.sure && ATTACK(this.seen.act) && !this.seen.used && this.foe.now > end) { const p = this.punish(DURATION[this.seen.act] - this.foe.now); if (p) { this.start(p, this.sure); continue } } // it fell short
          return s.late && this.foe.now < s.late ? 0 : this.guardKeys(s.kind) }
        case 'string': { // behind the low guard until the last blow of his string has come, then the answer. Who never guards low strikes before it
          const k = ATTACK(this.seen.act) ? NAME[this.seen.act] : '', last = k === s.kind || !!k && k === this.str && !this.toCome, m = MOVE[last ? k : s.kind] // his string may have two endings
          if (this.n > s.max) { this.drop(); continue }
          if (this.phase === 2 && free) { this.phase = 0; this.threat = ''; s.held = true; if (last) { this.drop(); this.start(this.punish(DURATION[m.act] - m.from - 9), 2); continue }
            if (s.early && this.toCome === 1) { this.drop(); this.start(d < 1.44 && this.can('throw') && s.kind !== 'throw' && this.chance(.5) ? [hit('throw')] : this.can('jab') ? [hit('jab'), then('jab')] : [hit(this.instead('jab'))], 2); continue } }
          if (free && last && this.foe.now > m.from + m.active && this.seen.used !== 1) { const p = this.punish(DURATION[m.act] - this.foe.now); this.drop(); this.start(p, 2); continue } // it fell short
          if (free && !k && s.held && this.high) { this.drop(); this.wise = false; this.start([...(this.can('throw') ? [go(1.38, 16), hit('throw')] : [go(1.6, 20), hit(this.middle())])], 2); continue } // blocked, and his string has broken off: he is behind his guard now
          if (free && !k && !s.lull && this.t - this.lastSeen > 46) { this.drop(); this.wise = false; this.start(this.can('throw') && d < 1.6 ? [go(1.4, 10), hit('throw')] : null, 2); continue } // he rests behind his guard
          return s.early ? GUARD : GUARD | DOWN }
        case 'meet': { const k = this.can(s.name) ? s.name : this.instead(s.name), close = k && this.meets(k) <= this.reach(k) - .06
          if (!k || this.n > s.max || d < 1.3) { this.drop(); continue } if (!close) return this.settle(d > 2.7 ? FWD : 0); this.start([hit(k)], this.sure); continue }
        case 'bait': { // stay just out of reach, let the blow go past, then step in
          const m = MOVE[s.kind], on = this.seen.act === m.act; if (this.n > s.wait && !on) { this.next(); continue } if (this.wall) { this.start([guard(s.kind)], this.sure); continue }
          if (on && this.foe.now >= m.from + m.active && !this.seen.used) { const left = DURATION[m.act] - this.foe.now, k = d < MOVE[robot.near].reach + .1 && left > MOVE[robot.near].from ? robot.near : robot.mid; this.drop(); this.threat = ''; this.start([go(MOVE[k].reach - .04, 9), hit(k)], this.sure || true); continue }
          return this.settle(d < m.reach + .16 ? robot.never ? 0 : BACK : d > m.reach + .3 ? FWD : 0) }
        case 'duck': { const m = MOVE[s.kind]; const on = this.seen.act === m.act, over = on && this.foe.now >= m.from + m.active; if (on) s.saw = true
          if (!over && (s.wait ? !s.saw && this.n < s.wait || on : on) && this.n < 60) return DOWN; if (!over && s.wait && !s.saw) { this.next(); continue } const left = DURATION[m.act] - this.foe.now; if (over && s.wait && this.n < s.wait && d >= 1.42 && !this.punish(left)) return DOWN; this.drop(); this.threat = ''; this.start(over ? this.punish(left) || (this.d < 1.42 ? [hit('low')] : null) : null, this.sure); continue }
        case 'under': // somebody comes down from above: guard until he stands, then answer
          if (this.phase === 2 && free || !this.foe.y && !this.seen.y) { const hurry = this.phase === 2 ? 16 : 9; this.drop(); if (this.chance(this.level && this.airs > 1 ? .95 : this.L.air * .95)) this.start(this.punish(hurry)); continue }
          if (this.n > 45) { this.drop(); if (this.hops > 1) this.start(this.under(), 2); continue } // he goes on jumping
          return GUARD
        case 'catch': { const m = MOVE[s.name], up = this.foe.y > 0 || this.foe.vy > 0, y = up ? this.foe.y + this.foe.vy * m.from - .00425 * m.from * m.from : 0
          if (this.n > 110 || !this.can(s.name)) { this.drop(); continue } if (ATTACK(this.seen.act) && this.seen.y > 0 && this.level) { this.start([{ op: 'under' }]); continue }
          const gap = up ? (this.foe.x + (this.spot ? 0 : this.seen.vx * m.from) - me.x) * me.face : d // where he will be when the blow arrives
          const high = s.name === 'upper' // it reaches everybody in the air
          if (gap > .15 && gap < m.reach - this.short() - (high && this.seen.vx * me.face < 0 ? -.12 : .06) && y < (high ? this.missed > 2 ? .5 + this.starts * 7 % 5 * .3 : 1.7 : .6)) /* the same miss again and again: another moment */ { this.start([hit(s.name)], 2); continue }
          return !up && d > (this.foeWall && this.n < 100 ? (this.dry > 240 && !this.spot ? 2.9 : 1.9) : m.reach - .06) ? FWD : up && gap > m.reach - .1 - this.short() ? FWD : 0 } // at the wall he will come over: wait for him one jump away
        case 'antiair': if (!this.foe.y || this.n > 40) { this.drop(); continue } { const s = this.seen, gap = Math.abs(this.foe.x + s.vx * 9 - me.x); if (ATTACK(s.act) && gap < 1.5) { this.start([{ op: 'under' }]); continue } if (gap < 1.26 && this.foe.vy < .09) { this.start([hit('upper')]); continue } } return this.n < 3 ? 0 : DOWN
        case 'leap': {
          if (!this.phase) { if (!free || !this.can('jump')) { this.drop(); continue }
            if (this.level && this.airs > 1 && this.t - this.lastSeen < 160 && this.chance(.85)) { this.start(s.dir === BACK ? [away(d + .4, 10)] : [hold(GUARD, 12)]); continue } // two in the air is one too many: lets him come down first
            this.phase = 1; this.off0 = me.face; this.off = s.short ? 0 : (this.r() * 2 - 1) * L.slip * 2.4 / this.sharp; return JUMP | s.dir }
          if (this.phase === 1) { if (me.y > 0) this.phase = 2; else if (this.n > 5) { this.drop(); continue } else return JUMP & ~this.keys | s.dir }
          if (!me.y && !(me.vy > 0)) { if (this.phase === 4) this.done(); this.next(); continue }
          if (ATTACK(me.act)) return s.dir
          if (s.back && this.phase === 2 && me.y > .75 && (this.foe.x - me.x) * this.off0 < -.25) { this.phase = 3; return JUMP | (this.foe.x > me.x ? RIGHT : LEFT) }
          const gap = this.foe.x - me.x, side = gap * me.vx >= 0
          if (s.kick && this.phase !== 4 && (!s.back || this.phase === 3) && me.vy < (s.at ?? .02) && me.y < 1.62) { const y5 = me.y + me.vy * 5 - .11, ahead = Math.abs(gap - me.vx * 6); if (y5 - this.foe.y < 1.08 && y5 > -.1 && ahead < (s.reach || 1.5) + this.off) { this.phase = 4; const k = this.can(s.kick) ? s.kick : this.can('dive') ? 'dive' : ''; if (k) return (k === 'dive' ? KICK : PUNCH) | (s.back ? gap > 0 ? RIGHT : LEFT : s.dir) } }
          if (s.back) return this.phase === 3 ? gap > 0 ? RIGHT : LEFT : s.dir
          if (this.id !== 2 || !s.dir) return side ? s.dir : 0
          if (s.dir === BACK) return BACK // Halo steers: she wants to come down this far in front of the other one
          const land = (me.vy + Math.sqrt(Math.max(0, me.vy * me.vy + .017 * me.y))) / .0085, rest = Math.abs(gap) - Math.abs(me.vx) * land * 1.05
          return rest < (s.short || 1.2) + this.off ? BACK : FWD }
        case 'hit': {
          let k = s.name; if (!this.can(k)) k = this.instead(k); if (!k || k === 'sig' && me.cd) { this.drop(); if (!k && free) this.start(this.above()); continue }
          if (k !== s.name && !this.phase && !s.then && free && d > this.reach(k) - .04 && this.n < 50) { this.n = Math.max(this.n, 2); return FWD } // the stand-in may be shorter
          if (!this.phase) {
            if (s.then) { // a cancel: pressed blind in the window, it only comes out after a clean blow
              if (!ATTACK(me.act)) { this.skip(); continue } if (this.n === 1 && !this.chance(this.L.chain * this.sharp)) { this.skip(); continue }
              if (me.fr < (k === 'sig' ? MOVE[this.last].from + 2 : 7)) return MOVE[k].keys & DOWN
            } else if (free && this.n === 1 && !this.sure && this.expected && d < 2.3 && this.plan[this.at - 1]?.op !== 'tell' && this.chance(L.wary * .7)) { this.start(this.expect(this.expected), true); continue }
            else if (!free) { if (this.n > 60) this.drop(); return 0 }
            else if (this.lock > L.mercy * (this.plan[this.at - 1]?.op === 'tell' ? 1.4 : this.wall ? 1.2 : 1)) { this.drop(); continue }
            if (!s.then && this.n < 3) { const before = this.plan[this.at - 1]
              if (k === 'sweep' && this.hops > 1) { this.start(this.under(), 2); continue } // a sweep never finds somebody who hops
              if (this.sure !== 2 && (before?.op !== 'tell' || this.level && this.gives > 90 && k !== 'sig') && !before?.force && this.meets(k) > this.reach(k) + .1) { this.drop(); continue } } // he will be gone
            const keys = MOVE[k].keys; if (this.pressed()) return keys & DOWN
            this.phase = 1; this.n = 0; this.mark = this.starts; return keys }
          if (this.phase === 1) { if (this.starts !== this.mark) this.phase = 2; else { if (this.n > (s.then ? 14 : 5)) { if (s.then) { if (!ATTACK(me.act)) { this.skip(); continue } } else this.drop() } return MOVE[k].keys & (DOWN | FWD) } }
          const nx = this.plan[this.at + 1]; if (nx?.then) { if (!ATTACK(me.act)) { this.skip(1); continue } this.next(); continue }
          if (ATTACK(me.act)) return 0
          this.done(); if (s.flow) this.quiet = 0; if (s.long) this.quiet = Math.round(this.quiet * s.long); this.next(); if (this.plan) { this.rest = Math.round(this.quiet * L.breath); this.quiet = 0 } continue }
        default: this.drop()
      }
    }
    return 0
  }
  pressed() { return (this.keys & ACTIONS) !== 0 }
  // own turn is over: the quiet that gives the other one a chance
  done() { this.quiet = Math.round(this.robot.quiet * this.L.quiet * this.tune[0] * (.75 + this.r() * .5)); if (this.dry > 150) this.quiet = Math.min(this.quiet, 4) } // nobody has been touched for a while: no need to wait
}
