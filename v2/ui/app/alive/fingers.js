// What only a phone can do with him: slap him in passing, tickle him, pull at him, flick him up, press him down, wipe over the letters, shake the whole phone.
// The mouse knows nothing of all this; a plain tap stays what it was (view.js, pokeAt). Checks: node tool/homecheck.mjs <folder> swipe
import { clamp, mix, smooth, add, sub, mul, len } from './math.js'
import { OPEN, FLAT, LOOSE, POINT } from './body.js'

const SLOP = 12, HOLD = .24
const kind = p => p?.split('_')[0], pan = x => Math.sign(x) || 1

// ---------- the four scenes that only fingers start (this = brain.js)
const SCENES = {
  // as long as the finger rubs him he writhes, then he needs a moment
  *tickle(F) {
    const B = this.b, P = B.base, g = B.eye.goal; let s = this.r() < .5 ? -1 : 1, n = 0; this.focus = 'user'; g.iris = .8; const end = this.t + 6
    const hug = { hL: ['p', .27, .11, .15], hR: ['p', .29, -.09, .10], eL: [-.4, 1, -.5], eR: [-.4, 1, -.5], gL: OPEN, gR: OPEN, aL: ['p', 0, -1, 0, -1, 0, 0], aR: ['p', 0, 1, 0, -1, 0, 0] }
    do { s = -s; n++; const a = this.r.in(.8, 1.15); this.emit(n % 3 === 1 ? 'splutter' : 'rub', { strength: .4 }); if (n % 2) B.stagger(s * .09, 0, .3)
      yield* this.play([{ t: .17, ...hug, chest: [P.chest[0] * .5 + s * 10 * a, 15, s * 13 * a], hip: [-.10, s * .06, -.10], uL: [0, 13], uR: [0, 13], tilt: -s * 15 * a, nod: n % 2 ? 7 : -4, lid: [.55, .62, -8], sn: 1.8 }], { hold: 1, until: .17, rate: 1 }) } while (this.t - F.rubAt < .4 && this.t < end)
    g.lid = [.05, 0, -5]; this.emit('sigh', { strength: .5 }) // stop! one hand up, the other one still on his belly
    yield* this.play([{ t: .30, m: 'hit', hL: ['c', .48, .24, .04], eL: [-.1, 1, -.5], gL: OPEN, aL: ['c', .1, 0, 1, 1, 0, 0], hR: hug.hR, chest: [P.chest[0], 13, 3], hip: [-.08, 0, -.09], tilt: 5, nod: 0, sn: 1.6 }, { t: .62, chest: [P.chest[0], 20, 2] }, { t: .95, chest: [P.chest[0], 11, 2], shake: 8 }, { t: 1.15, shake: -8 }, { t: 1.4, shake: 0 }], { out: .5, rate: 1 }) },
  // flicked up: both boots leave the floor, and everything rings when he is down again
  *hop(F, k) {
    const B = this.b, P = B.base, L = B.standKey('L'), R = B.standKey('R'), h = .13 + .20 * k, air = 2 * Math.sqrt(2 * h / 9.8) * 1.25, up = (K, y, pitch = 0) => [K[0], K[1], y, K[3], pitch], a = .15, b = a + air / 2, c = a + air
    this.focus = 'user'; B.eye.goal.lid = [0, 0, -9]; B.eye.goal.iris = 1; this.emit('servo', { strength: .7 }); const wide = u => ({ hL: ['c', .06, .70, u], hR: ['c', .06, .70, u], eL: [-.3, 1, -.1], eR: [-.3, 1, -.1], gL: OPEN, gR: OPEN })
    yield* this.play([{ t: a, m: 'go', fL: up(L, 0), fR: up(R, 0), hip: [P.hip[0], 0, -.07], ...wide(-.30), chest: P.chest, sn: 3 }, { t: b, fL: up(L, h, 24), fR: up(R, h * .9, 28), hip: [P.hip[0], 0, h - .02], ...wide(.06), uL: [0, 13], uR: [0, 13], tilt: 6 }, { t: c, m: 'hit', fL: up(L, 0), fR: up(R, 0), hip: [P.hip[0], 0, -.06], ...wide(-.10) },
      { t: c + .13, m: 'hit', fL: up(L, 0), fR: up(R, 0), hip: [P.hip[0] - .05, 0, -.26], ...wide(-.34), chest: [P.chest[0], 22, 0], uL: [0, 0], uR: [0, 0], tilt: 0, sn: 2 }, { t: c + .75, fL: up(L, 0), fR: up(R, 0), hip: P.hip, chest: P.chest, hL: P.hL, hR: P.hR, sn: 1.2 }],
      { out: .3, rate: 1, on: [[c, () => { for (const s of 'LR') this.emit('step', { side: s, strength: .9 }); this.w.letters?.jump(true, .25 + .3 * k, null); F.buzz(18) }]] }) },
  // pressed down like a spring in a box, until he has had enough and shoots up again
  *squash(F, k) {
    const B = this.b, P = B.base, top = { hL: ['h', .03, .15, .20], hR: ['h', -.03, -.15, .20], eL: [.1, 1, .15], eR: [.1, 1, .15], gL: FLAT, gR: FLAT, aL: ['h', -.1, -.9, .3, 0, 0, -1], aR: ['h', -.1, .9, .3, 0, 0, -1] }
    this.focus = 'user'; B.eye.goal.lid = [.45, .4, -6]; this.emit('strain', { strength: .5 }); const low = [P.hip[0] - .10, 0, -.24 - .14 * k]
    yield* this.play([{ t: .16, m: 'hit', hip: low, chest: [P.chest[0], 27, 0], ...top, uL: [0, 12], uR: [0, 12], sn: 2.4 }, { t: .55, hip: [low[0], .03, low[2] + .02], tilt: 7 }, { t: .95, hip: [low[0], -.02, low[2] - .02], tilt: -4 }], { hold: 1, until: .95, rate: 1 })
    this.emit('twang', { strength: .7, name: 'slip' }); yield* SCENES.hop.call(this, F, .15) },
  // the whole phone shakes: he rides it out with both arms, and afterwards the room goes on turning for him alone
  *rattled(F) {
    const B = this.b, P = B.base, g = B.eye.goal, end = this.t + 7; g.lid = [0, 0, -8]; g.iris = 1; this.focus = 'user'; this.emit('clank', { strength: .7 }); let n = 0
    do { const s = F.way * (n++ % 2 ? -1 : 1); if (n % 2) this.emit('clank', { strength: .4 }); yield* this.play([{ t: .20, hL: ['c', .06, .70, .04 + s * .20], hR: ['c', .06, .70, .04 - s * .20], eL: [-.3, 1, -.1], eR: [-.3, 1, -.1], gL: OPEN, gR: OPEN, uL: [0, 11], uR: [0, 11], hip: [-.06, s * .06, -.17], chest: [P.chest[0], 8, s * 12], tilt: -s * 10, sn: 1.9 }], { hold: 1, until: .20, rate: 1 }) } while (this.t - F.joltAt < .6 && this.t < end)
    this.emit('dizzy', { strength: .6 }); this.spiral = .6; g.lid = [.2, .3, -8]; this.focus = null; const w = (t, s) => ({ t, chest: [P.chest[0] + s * 6, 9 - Math.abs(s) * 3, s * 9], hip: [-.05, s * .05, -.08], tilt: s * 14, hL: ['c', .12, .56, -.24 + s * .06], hR: ['c', .12, .56, -.24 - s * .06], sn: 1 })
    yield* this.play([w(.45, 1), w(1.05, -1), w(1.65, .8), w(2.2, -.5)], { rate: 1, hold: 1, until: 2.2 }); this.spiral = 0; this.focus = 'user'; g.lid = [0, 0, -5]; B.blink(2)
    yield* this.play([{ t: .14, shake: 16, chest: P.chest, sn: 2 }, { t: .28, shake: -16 }, { t: .42, shake: 12 }, { t: .56, shake: 0, tilt: 0 }, { t: .8, hip: P.hip }], { out: .5, rate: 1, on: [[.14, () => this.emit('clank', { strength: .4 })]] }) },
  // the phone stands on its head: down is up now. The floor lets go of him, he turns over in the air, lands on the upper edge of the page and stands there, upright for whoever holds the phone. Turned back, he falls home
  *ceiling(F) {
    const B = this.b, P = B.base, w = this.w, g = B.eye.goal, L = B.standKey('L'), R = B.standKey('R'), foot = (K, y, pitch = 0, f = 0) => [K[0] + f, K[1], y, K[3], pitch], wide = u => ({ hL: ['c', .08, .66, u], hR: ['c', .08, .66, u], eL: [-.3, 1, -.1], eR: [-.3, 1, -.1], gL: OPEN, gR: OPEN }), rest = { hL: P.hL, hR: P.hR, eL: P.eL, eR: P.eR, gL: LOOSE, gR: LOOSE, aL: 0, aR: 0 }, flat = { fL: foot(L, 0), fR: foot(R, 0) }
    const x = B.root[0] + B.shift[0], H = 1.0, top = Math.max(1.95, w.point(w.l.W / 2, 5, .30)[1]), dir = F.upright[0] > 0 ? 1 : -1; w.flip = null
    const fall = function* (a0, a1, y0, y1) { // half a somersault, knees up, and a landing that goes right through him
      const air = .50 + .10 * Math.max(0, Math.abs(y1 - y0) - .3); this.focus = 'user'; g.lid = [0, 0, -9]; g.iris = 1; this.emit('servo', { strength: .8 }); for (const l of w.letters?.l || []) if (l.mode === 'fix') w.letters.hit(l.i, { y: -Math.cos(a0) * w.rand.in(1.2, 2.4), r: w.rand.in(-50, 50) })
      yield* this.play([{ t: .20, m: 'go', fL: foot(L, .05, 22), fR: foot(R, 0, 10), hip: [P.hip[0], 0, .02], ...wide(.10), chest: [P.chest[0], -4, 0], sn: 3 }], { hold: 1, until: .20, rate: 1 }) // his boots come off the floor, one after the other
      w.flip = { a: a0, x, h: H, y: y0, t: 0, air, a0, a1, y0, y1 }
      yield* this.play([{ t: air * .45, fL: foot(L, .34, 30, .10), fR: foot(R, .24, 36, -.04), hip: [P.hip[0], 0, .02], ...wide(-.02), chest: [P.chest[0], 20, 0], tilt: 10, sn: 3 }, { t: air, m: 'hit', ...flat, hip: [P.hip[0], 0, -.05], ...wide(.16), chest: P.chest, tilt: 0 }, { t: air + .13, m: 'hit', ...flat, hip: [P.hip[0] - .07, 0, -.37], ...wide(-.36), chest: [P.chest[0], 30, 0], uL: [0, 0], uR: [0, 0], sn: 2 }, { t: air + .55, ...flat, hip: [P.hip[0] - .06, 0, -.33], chest: [P.chest[0], 25, 0] }, { t: air + 1.15, ...flat, hip: P.hip, chest: P.chest, ...rest, sn: 1.2 }],
        { out: .3, rate: 1, until: air + 1.1, on: [[air, () => { for (const s of 'LR') this.emit('step', { side: s, strength: 1 }); this.emit('clank', { strength: .8 }); w.letters?.jump(true, .5, null); F.buzz(30); B.blink(2) }]] }) }.bind(this)
    yield* fall(0, dir * Math.PI, H, top - H)
    const say = [
      function* () { this.focus = [x - 2.2, 1.2, 2]; yield .75; this.focus = [x + 2.2, 1.7, 2]; yield .75; this.focus = 'user' }, // where am I?
      function* () { this.emit('servo', { strength: .4 }); yield* this.play([{ t: .30, hL: ['c', .30, .42, -.10], hR: ['c', .30, .42, -.10], eL: [-.2, .8, -.8], eR: [-.2, .8, -.8], gL: OPEN, gR: OPEN, aL: ['c', .3, 0, 1, 1, 0, 0], aR: ['c', .3, 0, 1, 1, 0, 0], uL: [0, 13], uR: [0, 13], tilt: 11, sn: 1.5 }, { t: 1.0, tilt: 9 }], { out: .4, rate: 1, until: 1.0 }) }, // what was that for?
      function* () { const k = (t, y) => ({ t, m: 'hit', fR: foot(R, y, y * 60), hip: [P.hip[0], .05, -.04], sn: 2 }), on = () => this.emit('step', { side: 'R', strength: .7 }); this.focus = [x, .1, 1.2]; yield .3; yield* this.play([k(.18, .16), k(.30, 0), k(.55, .16), k(.67, 0)], { out: .3, rate: 1, on: [[.30, on], [.67, on]] }); this.focus = 'user' }, // does this floor hold?
      function* () { yield* this.play([{ t: .28, hR: ['c', .34, .40, .10], eR: [-.1, .7, -1], gR: POINT, tilt: 6, sn: 1.6 }, { t: .5, hR: ['c', .34, .40, -.12] }, { t: .72, hR: ['c', .34, .40, .12] }, { t: .94, hR: ['c', .34, .40, -.12] }, { t: 1.1, hR: ['c', .34, .40, 0] }], { out: .4, rate: 1 }) }] // turn it round again!
    for (let n = 0; F.over; n++) { yield* say[n < 4 ? n : this.r.int ? this.r.int(4) : Math.floor(this.r() * 4)].call(this); const end = this.t + (n < 3 ? .5 : 1.8); g.lid = n > 3 ? [.45, .32, 0] : [.12, .05, 0]; yield () => !F.over || this.t > end }
    yield* fall(dir * Math.PI, dir * 2 * Math.PI, top - H, H); w.flip = null
    this.emit('sigh', { strength: .6 }); g.lid = [.42, .2, 14]; yield* this.play([{ t: .26, hR: ['c', .30, .46, .06], eR: [-.1, .6, -1], gR: [1, 0, 1, 1, 1], aR: ['c', .1, 0, 1, 1, 0, 0], chest: [P.chest[0], 6, 2], shake: 8, sn: 1.6 }, { t: .5, shake: -9 }, { t: .74, shake: 9 }, { t: .98, shake: -6 }, { t: 1.2, shake: 0 }], { out: .45, rate: 1 }) }, // and never do that again
}

export class Fingers {
  constructor(home) {
    this.h = home; this.f = null; this.rubAt = this.joltAt = -9; this.jolts = []; this.way = 1; this.buzz = () => {}
    const mine = e => this.f && e.pointerId === this.f.id
    addEventListener('pointermove', e => { if (mine(e)) for (const q of e.getCoalescedEvents?.().length ? e.getCoalescedEvents() : [e]) this.move(q.clientX, q.clientY, q.timeStamp || performance.now()) }, { passive: true })
    addEventListener('pointerup', e => { if (mine(e)) this.up() }); addEventListener('pointercancel', e => { if (mine(e)) this.up(true) }); addEventListener('blur', () => this.up(true))
    this.shakes = false; if (matchMedia('(pointer: coarse)').matches) addEventListener('devicemotion', e => this.motion(e)) // an iPhone sends nothing before the visitor has allowed it in a window of the system: not worth asking for a joke
  }
  get brain() { return this.h.brain }
  get free() { const h = this.h; return h.active && h.cam && !h.room && !h.broken && !h.power.off && !this.brain.close }
  // a finger comes down. True: it is ours, and what it means is seen when it moves or leaves
  down(e) { if (e.pointerType !== 'touch' || !this.free) return false; if (this.f) return false; const x = e.clientX, y = e.clientY, hit = this.h.hit(x, y); this.f = { id: e.pointerId, x, y, x0: x, y0: y, t: e.timeStamp || performance.now(), vx: 0, vy: 0, born: this.h.time, hit, turns: [], letters: new Set(), n: 0, end: x, way: 0, turn(x) { const d = x - this.end; if (this.way && Math.sign(d) === this.way) { this.end = x; return false } if (Math.abs(d) < 9) return false; const was = this.way; this.way = Math.sign(d); this.end = x; return !!was } }; return true }
  move(x, y, t) {
    const f = this.f, h = this.h; if (!f) return; const dt = Math.max(1, t - f.t), dx = x - f.x, dy = y - f.y; if (!dx && !dy) return; const q = Math.min(1, dt / 24); f.vx += (dx / dt - f.vx) * q; f.vy += (dy / dt - f.vy) * q
    if (f.turn(x)) f.turns = [...f.turns.filter(t => h.time - t < 1.3), h.time]
    if (f.mode === 'pull' && f.turns.length >= 3) { h.body.tug = null; f.mode = 'swipe'; f.in = true } // back and forth is no pulling: he is being tickled
    if (!f.mode) { const far = Math.hypot(x - f.x0, y - f.y0); if (far < SLOP) { f.t = t; f.x = x; f.y = y; return } f.mode = f.hit && !h.flip && Math.hypot(f.vx, f.vy) < .45 ? 'pull' : 'swipe'; if (f.mode === 'swipe') { f.x = f.x0; f.y = f.y0 } else this.grab() }
    if (f.mode === 'swipe') this.stroke(f.x, f.y, x, y); f.x = x; f.y = y; f.t = t
  }
  up(lost) {
    const f = this.f; this.f = null; if (!f) return; if (f.mode === 'pull') return this.let(f); if (!f.mode && !lost && this.h.active) this.h.pokeAt(f.x0, f.y0, 0, 0) }
  known() { const S = this.brain.seen; if (S.of('swipe') < 3) S.add('swipe'); this.hint(false) }
  // ---------- wiping: every part of him and every letter on the way gets its share once
  stroke(x0, y0, x1, y1) {
    const f = this.f, h = this.h, n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) / 12))
    for (let i = 1; i <= n; i++) { if (!this.free) return; const x = x0 + (x1 - x0) * i / n, y = y0 + (y1 - y0) * i / n, hit = h.hit(x, y); if (hit) { f.off = 0; if (!f.in) { f.in = true; this.slap(hit, x, y) } } else { if (f.in && ++f.off > 3) f.in = false; if (!f.in) this.letter(x, y) } }
    if (f.in && f.turns.length >= 3 && h.time - f.turns.at(-1) < .4) this.rub()
  }
  slap(hit, x, y) {
    const f = this.f, h = this.h, B = this.brain, sp = Math.hypot(f.vx, f.vy), v = [clamp(f.vx / 1.5, -1, 1), clamp(-f.vy / 1.5, -1, 1)], k = clamp((sp - .5) / 2.2), body = kind(hit.part) !== 'arm'; this.known(); if (h.time - this.rubAt < .4) return
    this.buzz(8 + 14 * k); h.mouse.x = x; h.mouse.y = y; h.mouse.in = true; h.mouse.moved = h.time; h.event('touch', { part: hit.part, x, y })
    const steep = Math.abs(f.vy) > 1.6 * Math.abs(f.vx), can = !B.lock && !h.calm() && !B.hiding && body && sp > .7
    if (steep && can) { B.anger = Math.min(B.top - 1, B.anger + 9); B.input = B.lastPoke = B.t; B.calmT = 0; return this.play(f.vy < 0 ? 'hop' : 'squash', k) }
    B.poke(hit, h.along(v), { x, y }); if (h.tall && h.body.late) h.body.late.x = clamp(h.body.late.x, -.24, .24) /* he stays on the page */; if (h.calm() || h.broken) return
    const p = h.body.push, s = pan(f.vx) * k * Math.min(1, Math.abs(f.vx) / (sp || 1)); p.spine.v[1] += s * 4.5; p.neck.v[1] += s * (kind(hit.part) === 'head' ? 13 : 6); h.shake.v[0] += s * 60 // his trunk goes round with it
  }
  letter(x, y) {
    const f = this.f, h = this.h, L = h.letters; if (!L || !h.glyphs) return; const i = h.glyphs.findIndex((g, k) => { const l = L.l[k], X = x - l.x * g.cap, Y = y - l.y * g.cap; return X > g.x && X < g.x + g.w && Y > g.y && Y < g.y + g.cap }); if (i < 0 || f.letters.has(i)) return; f.letters.add(i); this.known()
    const l = L.l[i], sp = Math.abs(f.vx); if (!f.n++) h.event('touch', { x, y }); if (h.calm()) return; if (l.mode !== 'fix') { h.letterPoke(x, y); return } this.buzz(5); h.event('letter', { what: 'poke', i, strength: clamp(.2 + sp * .2) }); L.hit(i, { x: clamp(f.vx * .9, -2.4, 2.4), y: clamp(f.vy * .9, -2.4, 2.4), r: clamp(f.vx * 60, -190, 190), q: .4 }); if (sp > 1.5) L.spin(i, pan(f.vx) * clamp(sp * 420, 700, 1500)) // quick: it goes round on its nail
    this.brain.vandal(i, 'poke') }
  rub() { const B = this.brain, h = this.h; this.rubAt = h.brain.t; if (B.now === 'tickle' || B.lock || B.hiding || h.calm()) return; B.anger = Math.min(B.top - 1, B.anger + 6); B.input = B.lastPoke = B.t; B.calmT = 0; this.play('tickle') }
  play(n, k) { const B = this.brain; B.sulking = false; B.cues = B.cues.filter(c => !c.re); this.last = n; B.run(SCENES[n].call(B, this, k), { name: n, lock: 1 }) }
  // ---------- pulling: he is held where the finger lies. He leans after it, takes a step when he must, and springs back when it lets go
  spot(part) { const r = this.h.rig, s = part.slice(-1), k = kind(part); return r.at(k === 'arm' ? 'hand_' + s : k === 'leg' ? 'shin_' + s : k === 'shoulder' ? 'upperarm_' + s : k === 'head' ? 'head' : 'spine_03') }
  grab() { const f = this.f, B = this.brain, h = this.h; if (B.script && !B.lock) B.stop(); f.part = f.hit.part; f.from = this.spot(f.part); f.gap = sub(f.hit.p, f.from); this.known(); this.buzz(6); h.mouse.x = f.x; h.mouse.y = f.y }
  drag(dt) {
    const f = this.f, h = this.h, B = this.brain, b = h.body; if (!this.free || h.flip) { this.f = b.tug = null; return } const to = h.point(f.x, f.y, f.hit.p[2]), now = this.spot(f.part); let o = sub(sub(to, f.gap), now); o[2] = 0; const l = len(o), m = .55; if (l > m) o = mul(o, m / l); f.pull = o; f.far = Math.min(l, m); const low = b.push.hip.v[1]
    const leg = kind(f.part) === 'leg', arm = kind(f.part) === 'arm'; if (arm) { const p = sub(to, f.gap), T = b.tug; b.tug = { s: f.part.slice(-1), p: [p[0], p[1], f.from[2] + .12], k: Math.min(.95, (T?.k || 0) + dt * 5) }; f.far = Math.min(m, Math.hypot(p[0] - f.from[0], p[1] - f.from[1])); /* the hand goes along, so what counts is how far it is from home */ b.shove('shoulder_' + f.part.slice(-1), now, mul(o, dt * 6)) } else b.shove(leg ? 'belly' : f.part, now, mul(o, dt * (leg ? 5 : 15))); if (leg) b.fold = 0; b.push.hip.v[0] -= o[0] * dt * 9; b.push.hip.v[1] = low + o[1] * dt * 9; /* a blow makes him sink by a fixed amount, a pull must not do that sixty times a second */ b.push.dip.v[0] = Math.max(b.push.dip.v[0], -.6); B.input = B.t; B.idleFor = Math.max(B.idleFor, 1.5); B.calmT = 0; B.focus ??= 'pointer'
    if (f.far > .16 && !f.tight) { f.tight = true; B.emit('strain', { strength: .4 }); this.buzz(10) } f.long = f.far > .38 ? (f.long || 0) + dt : 0; if (f.long > .3) { f.long = 0; b.stagger(o[0] * .3, 0, 1.6) }
  }
  let(f) { const B = this.brain, h = this.h; h.body.tug = null; if (B.focus === 'pointer' && !B.script) B.focus = null; if (!this.free || !f.pull) return; if (f.far < .1) return
    B.emit('twang', { name: 'pluck', strength: .4 + f.far }); this.buzz(16); const p = this.spot(f.part); h.body.shove(f.part, p, mul(f.pull, -1.5)); const fast = Math.hypot(f.vx, f.vy) > .8; B.poke({ part: f.part, p: add(p, [0, 0, .1]), axis: p }, fast ? [clamp(f.vx / 1.5, -1, 1), clamp(-f.vy / 1.5, -1, 1)] : [0, 0]) }
  // ---------- the phone itself
  motion(e) { const g = e.accelerationIncludingGravity; if (g?.x != null && !document.hidden) this.lean(g); const a = e.acceleration?.x != null ? e.acceleration : g?.x != null ? (this.g = this.g ? { x: this.g.x * .9 + g.x * .1, y: this.g.y * .9 + g.y * .1, z: this.g.z * .9 + g.z * .1 } : g, { x: g.x - this.g.x, y: g.y - this.g.y, z: g.z - this.g.z }) : null; if (!a || document.hidden) return; this.shakes = true
    const w = Math.hypot(a.x, a.y, a.z); if (w < 13 || this.h.time - this.joltTime < .13) return; const q = screen.orientation?.angle ?? 0, x = q === 90 ? -a.y : q === 270 ? a.y : a.x; this.jolt(-pan(x), clamp((w - 9) / 22, .2, 1)) }
  // which way is up, seen from the page: [to the right, to the top], 1 = straight
  lean(g) { const q = screen.orientation?.angle ?? 0, [x, y] = q === 90 ? [-g.y, g.x] : q === 270 ? [g.y, -g.x] : q === 180 ? [-g.x, -g.y] : [g.x, g.y], u = this.upright ??= [0, 1]; u[0] += (x / 9.8 - u[0]) * .12; u[1] += (y / 9.8 - u[1]) * .12 }
  hang(dt) { // tilted he leans, upside down he falls
    const u = this.upright, h = this.h, B = this.brain; if (!u) return; this.over = u[1] < (this.over ? -.35 : -.72); this.overFor = this.over ? (this.overFor || 0) + dt : 0; if (!this.free || h.calm()) return; if (this.over) { B.input = B.t; B.calmT = 0; if (this.overFor > .3 && B.now !== 'ceiling' && !B.lock && !B.hiding) { this.known(); this.play('ceiling') } return }
    const x = -u[0]; if (Math.abs(x) < .28 || u[1] < .2 || B.script && B.lock || B.hiding || this.f) return; const b = h.body, low = b.push.hip.v[1], s = Math.sign(x) * (Math.abs(x) - .28); b.shove('chest', add(b.rig.at('spine_03'), [0, .1, 0]), [s * dt * 9, 0, 0]); b.push.hip.v[1] = low; b.push.hip.v[0] -= s * dt * 6; this.slide = (this.slide || 0) + dt; if (Math.abs(s) > .25 && this.slide > .7 && Math.abs(b.shift[0]) < .12) { this.slide = 0; b.stagger(Math.sign(x) * .16, 0, 1.6) } }
  jolt(way, k) {
    const h = this.h, B = this.brain, b = h.body; if (!h.active || h.room || h.broken || h.power.off) return; this.joltTime = h.time; this.joltAt = B.t; this.way = way; this.jolts = [...this.jolts.filter(t => h.time - t < 1.6), h.time]; this.known(); B.input = B.t; B.calmT = 0
    if (h.calm()) return; h.shake.v[0] += way * 170 * k; h.shake.v[1] += 90 * k; if (B.close) return; h.letters?.l.forEach((l, i) => { if (l.mode === 'fix') h.letters.hit(i, { x: way * 1.1 * k, y: -h.rand.in(.1, .9) * k, r: h.rand.in(-60, 60) * k }) }); if (B.lock > 1) return
    b.shove('chest', add(b.rig.at('spine_03'), [0, .1, .2]), [way * .75 * k, .1, -.1]); b.stagger(way * .30 * k, 0, .8, .05); if (B.now === 'rattled' || B.now === 'ceiling') return; h.event('clank', { strength: .3 + .4 * k }); B.anger = Math.min(B.top - 1, B.anger + 4); B.lastPoke = B.t; if (this.jolts.length >= 3 && !B.lock && !B.hiding) this.play('rattled') }
  // ---------- one step of life
  tick(dt) {
    const F = this.h.flip; if (F) { if (this.brain.now !== 'ceiling') this.h.flip = null; else if (F.t < F.air) { F.t = Math.min(F.air, F.t + dt); const u = F.t / F.air; F.a = mix(F.a0, F.a1, mix(u, smooth(u), .6)); F.y = mix(F.y0, F.y1, u * u) } } // he falls: slowly at first
    this.hang(dt); const f = this.f; if (f && !f.mode && f.hit && !this.h.flip && this.h.time - f.born > HOLD) { f.mode = 'pull'; this.grab() } if (f?.mode === 'pull') this.drag(dt)
    const h = this.h, H = this.hintT ??= 3.5; if (H > 0 && (this.hintT = H - dt) <= 0) { if (this.brain.seen.of('swipe') < 1 && matchMedia('(pointer: coarse)').matches && !h.power.off && !this.brain.close) this.hint(true); this.hintT = -1 } if (this.hinted && (this.hinted -= dt) <= 0) this.hint(false) }
  hint(on) { const e = document.querySelector('.fingers'); this.hinted = on && e ? 9 : 0; if (!on) this.hintT = -1; if (e) { if (on) e.textContent = this.shakes ? 'Swipe him, shake your phone, turn it over' : 'Swipe him, tickle him, pull him'; e.classList.toggle('on', on) } }
}
