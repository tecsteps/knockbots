// Scripted players on the left side. Each sees the fight late, like a person: nothing before SEE ticks (0.4 s).
import { random } from './lib.mjs'
const L = 1, R = 2, J = 4, D = 8, P = 16, K = 32, G = 64, Q = 128, X = 256, SEE = 12
const HEAVY = [6, 9, 27, 29, 10, 26, 16, 28], SIG = [2.6, 5.5, 1.5, 4.5, 2.6, 2, 5, 2.7, 1.8, 2.5]
export class Player {
  constructor(seed, see = SEE) { this.r = random(seed * 31 + 7); this.see = see; this.log = []; this.t = 0; this.q = []; this.wait = 0; this.start() }
  start() {}
  keys(g, n) {
    this.t++; this.log.push([g[27], g[28], g[31], g[32], n[42], g[33], n[27 + 13]]); if (this.log.length > this.see + 1) this.log.shift()
    const [x, y, act, fr, used, dur] = this.log[0], me = { x: g[8], y: g[9], vy: g[16], act: g[12], fr: g[13], dur: g[14], used: n[23], cd: g[26], hp: g[11] }
    this.me = me; this.foe = { x, y, act, fr, used, dur }; this.d = Math.abs(g[27] - g[8]); this.f = g[10] > 0 ? R : L; this.b = this.f ^ 3; this.free = !me.dur; this.type = g[19]
    if (this.q.length) { const [k, t] = this.q[0]; if (--this.q[0][1] <= 0) this.q.shift(); return k }
    return this.play() | 0
  }
  press(k, hold = 1) { this.q.push([k & 15 | k & Q, 1]); this.q.push([k, hold]); this.q.push([0, 1]); return 0 }
}
// presses something all the time, mostly forwards
class Masher extends Player { play() { if (this.wait-- > 0) return this.walk; const r = this.r(); this.wait = 6 + this.r() * 14 | 0; this.walk = this.r() < .7 ? this.f : this.r() < .3 ? this.b : 0
  return this.press((this.r() < .5 ? this.walk : 0) | (r < .4 ? P : r < .7 ? K : r < .78 ? G : r < .86 ? D | P : r < .92 ? D | K : r < .96 ? J : X)) } }
// hides behind the guard, answers after a blow has gone past
class Blocker extends Player { play() { const { foe, d } = this
  if (this.free && this.over(foe) && d < 1.8 && this.r() < .3) return this.press(d < 1.35 ? P : K)
  if (this.wait-- > 0) return this.hold; this.wait = 20; const r = this.r()
  if (d > 2.1) return this.hold = r < .6 ? this.f : Q
  if (d < 1.4 && r < .18) return this.press(G); if (r < .26) return this.press(this.r() < .5 ? P : D | P)
  return this.hold = this.r() < .75 ? Q : Q | D }
  over(o) { return ((o.act >= 5 && o.act <= 10) || o.act === 15 || o.act === 16 || o.act > 25 && o.act < 30) && o.fr > 14 } }
// in the air whenever possible
class Jumper extends Player { play() { const { me } = this; if (me.y > 0) { if (me.act === 2 && me.fr > this.at) { this.at = 99; return this.f | (this.r() < .7 ? K : P) } return this.f }
  if (!this.free || this.wait-- > 0) return this.d > 2 ? this.f : 0; this.wait = 4 + this.r() * 14 | 0; this.at = 8 + this.r() * 18 | 0; return this.press(J | (this.d > 1.3 ? this.f : 0)) } }
// walks in and hammers one button
class Jabber extends Player { play() { return this.t % 7 ? this.f : this.f | P } }
class LowJabber extends Player { play() { return this.t % 7 ? this.d > 1.35 ? this.f : D : D | P } }
class Kicker extends Player { play() { return this.t % 12 ? this.d > 1.6 ? this.f : 0 : K } }
// spacing, guard on what can be seen, punishes, short strings, throws against guards, uses the signature
class Good extends Player {
  start() { this.seen = -1; this.plan = 0; this.last = 0 }
  play() { const { me, foe, d, f, b, free } = this, blow = HEAVY.includes(foe.act)
    if (me.act === 5 && me.used === 1 && me.fr >= 7 && me.fr < 9) return this.r() < .8 ? P : 0
    if (me.dur && me.act !== 11) return me.act === 30 || me.act === 12 ? Q : 0
    if (me.act === 11) return this.r() < .5 ? b : Q
    if (blow && foe.fr < this.last) this.seen = -1; this.last = blow ? foe.fr : 0
    if (blow && !foe.used && foe.fr < 12 && d < (foe.act === 16 ? 5.5 : 2.4)) { if (this.seen < 0) this.seen = this.r() < .6 ? 1 : 0; if (this.seen) return Q | (foe.act === 9 ? D : 0) }
    if (!blow) this.seen = -1
    if ((blow || foe.act === 15 || foe.act === 7) && foe.fr > 13 && foe.fr < 30 && foe.used !== 1 && d < 1.85 && this.r() < .35) return this.press(d < 1.4 ? P : K)
    if (foe.y > .5 && d < 1.6 && this.r() < .12) return this.press(D | f | P)
    if (this.wait-- > 0) return this.hold; this.wait = 9 + this.r() * 10 | 0; const r = this.r()
    if (!me.cd && d < SIG[this.type] && r < .2) return this.press(X)
    if (d > 1.95) return this.hold = r < .62 ? f : r < .8 ? 0 : r < .92 ? b : Q
    if (d > 1.45) return r < .3 ? this.press(K) : r < .38 ? this.press(D | K) : (this.hold = r < .75 ? f : r < .9 ? b : Q)
    if (foe.act === 4 && r < .5) return this.press(G)
    return r < .3 ? this.press(P) : r < .42 ? this.press(D | P) : r < .5 ? this.press(G) : r < .56 ? this.press(D | K) : (this.hold = r < .78 ? b : r < .92 ? Q : 0) } }
class Passive extends Player { play() { return 0 } }
class Turtle extends Player { play() { return Q } }
// an ordinary person: changes between pushing, waiting, guarding and backing off, uses a bit of everything
class Casual extends Player { constructor(seed) { super(seed, 10); this.mood = 0 }
  long(k, n) { for (let i = 0; i < n; i++) this.q.push([k, 1]); return k }
  tap(k, rest) { this.q.push([k, 1], [0, 1]); this.long(0, rest); return 0 }
  play() { const { d, f, b, foe } = this, r = this.r(), blow = HEAVY.includes(foe.act) || foe.act === 5 || foe.act === 8
    if (blow && d < 2.2 && r < .35) return this.long(Q | (foe.act === 9 ? D : 0), 13)
    if (this.mood-- <= 0) { this.mood = 5 + this.r() * 8 | 0; this.how = this.r() * 6 | 0 }
    if (this.how === 0) return this.long(0, 26); if (this.how === 1) return d < 2.3 ? this.long(Q, 22) : this.long(f, 8); if (this.how === 2) return this.long(b, 13)
    const rest = this.how === 3 ? 4 : 13
    if (d > 1.8) { if (r > .12) return this.long(f, 8 + r * 8 | 0); this.q.push([J | f, 2]); this.long(f, 9); return this.tap(K, rest) }
    if (r < .25) { this.q.push([P, 1], [0, 7]); return this.tap(P, rest) } if (r < .45) return this.tap(K, rest); if (r < .55) return this.tap(D | P, rest); if (r < .62) return this.tap(D | K, rest)
    if (r < .7) return this.tap(d < 1.3 ? G : P, rest); if (r < .75) return this.tap(D | f | P, rest); if (r < .8) return this.tap(X, rest); return r < .88 ? this.long(b, 12) : this.long(0, 14) } }
// one button at a human pace: walks in, presses, waits 4 to 14 ticks, presses again. Sees 0.3 s late
class Button extends Player { constructor(seed) { super(seed, 9); this.wait = 0 }
  play() { const [k, range] = this.what(); if (this.d > range) return this.f; if (this.me.dur || this.wait-- > 0) return 0; this.wait = 4 + this.r() * 11 | 0; this.q.push([0, 1]); return k } }
const button = (key, range) => class extends Button { what() { return [typeof key === 'function' ? key(this) : key, range] } }
export const BUTTONS = { sweep: button(D | K, 1.65), jab: button(P, 1.4), low: button(D | P, 1.3), throw: button(G, 1.28), boot: button(K, 1.75), upper: button(o => D | o.f | P, 1.2), round: button(o => o.b | K, 2) }
// who tries to have no fight: jumps on the spot; runs to the wall and hops there; walks back and kicks; waits far away
class Hopper extends Player { play() { return this.t < 15 && this.d > 2.3 ? this.f : this.t % 3 ? J : 0 } }
class Runner extends Player { play() { const { me } = this; if (me.x * (this.f === R ? 1 : -1) > -4.4) return this.b; this.q.push([this.f, 1], [this.f, 1]); return J | this.f } }
class Kiter extends Player { play() { const { d, me } = this; if (me.dur) return 0; if (d < 1.5) return this.b; if (d < 1.9) { this.q.push([0, 1]); return K } return Math.abs(me.x) > 4 && d > 2.2 ? this.f : this.b } }
class Spinner extends Player { play() { const { d, me } = this; if (d > 2.1) return this.f; if (me.dur) return 0; this.q.push([0, 1]); return this.b | K } }
class Far extends Player { play() { return this.d < 3.4 ? this.b : 0 } }
export const SHY = { hopper: Hopper, runner: Runner, kiter: Kiter, spinner: Spinner, far: Far }
export const PLAYERS = { masher: Masher, blocker: Blocker, jumper: Jumper, jabber: Jabber, good: Good, casual: Casual, passive: Passive, turtle: Turtle, lowJabber: LowJabber, kicker: Kicker, ...Object.fromEntries(Object.entries(BUTTONS).map(([k, v]) => ['only ' + k, v])), ...SHY }
