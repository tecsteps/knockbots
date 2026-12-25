// Too many shoves: he takes one huge breath, comes out of the poster and settles it eye to eye.
// The game needs no words. He pulls his head back and his lens turns red: he is about to butt the glass. Just before he does, the lens flares: that is the
// moment, one poke right into it and he falls over his own swing. Poke too early and he shuts the lids and lets fly at once; do nothing and the glass
// cracks. From the second round on he also bluffs. Three hits or three cracks end it. Every hit stays visible on him, every crack on the glass.
// Who has won once meets a better prepared robot: he swings from the side, and then the soft spot is the cheek he winds up with; or the lens flares, dies
// down, and flares for real a moment later. Who has won three times is watched through a hand: he covers the lens, and peeks out between the fingers.
// Nobody moves at all: a staring contest, and he is the one who has to blink. Whoever only hammers away gets the grand finale (finale.js).
import { clamp, mix, smooth, smoother, add, sub, mul, len, unit, noise } from './math.js'
import { FIST, OPEN, LOOSE, POINT, TWO, THUMB, FLAT, CLAW } from './body.js'
import { walk, until, tick } from './walk.js'
import { finale } from './finale.js'

class Duel { // what he knows about the finger in front of him
  constructor(brain) { this.br = brain; this.b = brain.b; this.w = brain.w; this.state = 'stare'; this.hits = 0; this.cracks = 0; this.hover = 0; this.spots = []; this.evt = null; this.t = 0; this.quiet = 0; this.off = [0, 0, 0]; this.played = false; this.mad = 0; this.round = 0; this.grip = 0; this.limit = brain.r.in(6.5, 9); this.moved = 0 }
  region(x, y) { const e = this.w.screen(this.b.eyeAt), k = e[2]; const dx = (x - e[0]) / k, dy = (y - e[1]) / k; return Math.hypot(dx, dy) < (this.w.mouse.type === 'touch' ? .080 : .064) ? 'eye' : Math.abs(dx) > Math.abs(dy) ? dx < 0 ? 'left' : 'right' : dy < 0 ? 'top' : 'chin' }
  get furious() { return this.cracks > 0 && this.mad >= this.limit && !this.done }
  poke(h, v, px) {
    this.quiet = 0; if (!h) { this.b.blink(); this.br.emit('miss', {}); if (this.cracks) this.mad += .6; return } this.played = true
    const spot = this.region(px.x, px.y), same = this.spots.at(-1) === spot, fast = (this.speedPeak > .55 && this.hover < .34) || Math.hypot(v[0], v[1]) > .30; this.spots.push(spot); const e = { spot, v, h, px }
    const soft = this.soft || 'eye'; if (this.state === 'now' && (spot === soft || soft !== 'eye' && spot !== 'eye' && (px.x - this.w.screen(this.b.eyeAt)[0]) * (soft === 'left' ? -1 : 1) > 0)) { this.evt = { kind: 'counter', ...e }; this.b.shove('head', h.p, mul(unit([v[0] * .8, v[1] * .5, -.9]), .8)); this.br.emit('shove', { part: 'lens', strength: 1 }); return }
    if (this.cracks) this.mad += 1
    if (this.state === 'wind' || this.state === 'now' || this.state === 'bluff') { this.evt = { kind: 'early', ...e }; return }
    if (this.state !== 'stare') { if (this.state !== 'butt') { this.br.emit('clank', { strength: .3 }); this.b.push.neck.v[1] += v[0] * 1.5; this.b.push.neck.v[2] += .5 } return }
    const lands = fast && !same; this.evt = { kind: lands ? 'hit' : 'seen', ...e }
    if (lands) { this.b.shove('head', h.p, mul(unit([v[0] * .8, v[1] * .5, -.9]), .5)); this.br.emit('shove', { part: spot === 'eye' ? 'lens' : 'head', strength: .7 }) }
  }
  tick(dt) {
    this.t += dt; this.quiet += dt; const m = this.w.mouse, b = this.b, g = b.eye.goal; if (this.cracks) this.mad = Math.max(0, this.mad - dt * .30)
    const sp = m.in ? Math.hypot(m.x - (this.lx ?? m.x), m.y - (this.ly ?? m.y)) / Math.max(dt, 1e-3) / 1000 : 0; this.lx = m.x; this.ly = m.y; this.speedPeak = Math.max(sp, (this.speedPeak || 0) * Math.exp(-dt * 4.5)); const e = b.eyeAt && this.w.screen(b.eyeAt); if (!e) return
    const d = Math.hypot(m.x - e[0], m.y - e[1]) / e[2]; this.dist = d; this.hover = m.in && d < .17 && sp < .35 ? this.hover + dt : Math.max(0, this.hover - dt * 3); this.stir = sp > .02 ? 0 : (this.stir ?? 9) + dt; if (sp > .02) this.quiet = Math.min(this.quiet, 1)
    // hold the head in the middle of the picture; after a reaction the grip comes back slowly
    this.grip = this.hold ? Math.min(1, this.grip + dt * 1.6) : 0
    if (this.hold) { const c = this.w.close, want = [c.x + this.off[0], c.y + this.off[1], c.z + this.off[2]], er = sub(want, b.eyeAt).map(x => clamp(x, -.12, .12)), k = dt * 2.6 * this.grip; b.trim[1] = clamp(b.trim[1] + er[0] * k, -.3, .3); b.trim[0] = clamp(b.trim[0] + er[2] * k, -.4, .4); b.trim[2] = clamp(b.trim[2] + er[1] * k, -.34, .16) }
    // macro focus: the nearer the pointer to the lens, the tighter the iris
    if (this.state === 'stare') { const n = m.in ? 1 - smooth(d / .22) : 0; g.iris = mix(.52, .06, n); g.focus = n * .8 }
  }
}

// ---------- one huge breath. Short = only a snort, he knows the way by now
export function* breath(brain, short) {
  const B = brain.b, g = B.eye.goal, r = brain.r, T = short ? { in: .75, hold: .22, out: .5 } : { in: r.in(2.1, 2.5), hold: r.in(.75, 1.05), out: 1.25 }; let choked = 0
  const arms = (f, o, u) => ({ hL: ['c', f, o, u], hR: ['c', f, o, u] })
  for (;;) {
    brain.inhaling = true; brain.gasp = 0; brain.emit('inhale', { duration: T.in, strength: short ? .5 : 1 }); brain.w.breathe?.('in', T.in); g.lid = [.72, .52, 0]; g.iris = .05
    brain.b.play([{ t: T.in * .10, chest: [0, 13, 0], hip: [0, 0, -.08], ...arms(.20, .40, -.50), gL: LOOSE, gR: LOOSE, puff: -.35, plate: -3 }, { t: T.in * .55, chest: [0, -6, 0], hip: [.01, 0, -.01], ...arms(.10, .50, -.46), puff: .55, plate: 12, uL: [-6, 14], uR: [-6, 14], head: [0, -6, 0], sn: .8 },
      { t: T.in * .82, chest: [0, -11, 0], ...arms(.05, .58, -.42), puff: .85, plate: 20, uL: [-10, 19], uR: [-10, 19], head: [0, -10, 0], gL: CLAW, gR: CLAW }, { t: T.in * .89, chest: [0, -10, 0], puff: .82 }, // full. Is it? One more gulp
      { t: T.in, m: 'hit', chest: [0, -16, 0], hip: [.02, 0, .02], ...arms(.02, .62, -.38), puff: 1.12, plate: 27, uL: [-12, 24], uR: [-12, 24], head: [0, -13, 0], jaw: 0, sn: 1.3 }, { t: T.in + 9, chest: [0, -16.5, 0], puff: 1.13 }], { hold: 1, rate: 1 })
    let ok = yield* until(brain, T.in, () => brain.gasp); if (!ok) { brain.emit('hold', { duration: T.hold, strength: 1 }); B.life = .05; ok = yield* until(brain, T.hold, () => brain.gasp || (B.push.neck.v[1] += short ? 0 : .10 * Math.sin(brain.t * 70), 0)); B.life = .2 }
    if (!ok) break
    // shoved in the middle of it: it all comes out at once, he coughs, and starts again from the beginning
    choked++; brain.gasp = 0; brain.emit('splutter', { strength: .9, nth: choked }); brain.w.breathe?.('burst', .35); g.lid = [0, 0, -8]; g.iris = 1; const K = [{ t: .10, m: 'hit', chest: [0, 30, 0], hip: [-.06, 0, -.16], puff: -.4, plate: 0, uL: [6, -6], uR: [6, -6], ...arms(.32, .22, -.16), gL: OPEN, gR: OPEN, sn: 2.4 }]
    for (let i = 0; i < 3; i++) K.push({ t: .36 + i * .24, chest: [i % 2 ? 5 : -5, 14, 0], puff: .1 }, { t: .46 + i * .24, m: 'hit', chest: [i % 2 ? 5 : -5, 29, 0], hip: [-.06, 0, -.15], puff: -.3, lid: [.9, .9, 0], sn: 2 }); K.push({ t: 1.35, chest: [0, 6, 0], lid: [.5, .3, 14], hip: [0, 0, -.05], puff: 0, sn: 1 })
    yield* brain.play(K, { hold: 1, until: 1.35, rate: 1, on: [.42, .66, .90].map(t => [t, () => { brain.emit('cough', { strength: .5 }); brain.w.breathe?.('puff', .12) }]) }); yield* brain.listen(1.6); if (choked > 2) break
    T.in *= .82 }
  brain.inhaling = false
  // and out, long and even. He does not wait for the end of it
  brain.emit('exhale', { duration: T.out, strength: short ? .5 : 1 }); brain.w.breathe?.('out', T.out); brain.cue(T.out, () => brain.emit('exhaleEnd', {})); g.lid = [.42, .24, 14]; g.iris = .12
  B.play([{ t: .16, m: 'hit', chest: [0, 4, 0], puff: .55, plate: 9, uL: [0, 6], uR: [0, 6], ...arms(.16, .47, -.44), gL: FIST, gR: FIST, head: [0, 2, 0], sn: 1.5 }, { t: T.out * .85, chest: [0, 15, 0], puff: -.25, plate: 0, uL: [4, -6], uR: [4, -6], hip: [0, 0, -.07], head: [0, 0, 0], ...arms(.14, .44, -.49), sn: 1 }], { hold: 1, rate: 1 }); yield T.out * (short ? .7 : .9)
}

// ---------- the scene
export function* confront(mode) {
  const brain = this, B = this.b, w = this.w, g = B.eye.goal, first = !this.visits; this.visits = (this.visits || 0) + 1; this.anger = this.top + 5; this.emit('confront', { name: 'start', strength: 1, nth: this.visits })
  try {
    // he stops. The lens comes round first, then, much too slowly, the head
    B.life = .12; B.release(.25); if (first) { this.focus = [2.4, 1.2, 1]; g.lid = [.2, .1, 0]; yield .5 }
    B.look.w = 1; this.focus = 'user'; B.look.hz = first ? .62 : 1.2; B.look.quick = 3; g.lid = [.44, .22, 10]; g.iris = .2; this.emit('servo', { strength: .5 }); yield first ? 1.2 : .4; yield* this.listen(2.4)
    B.look.hz = null; B.look.quick = null; B.tempo = first ? .85 : 1.3; B.take('front', -90); yield* breath(this, !first && mode !== 'breath'); B.tempo = 1
    // out of the poster
    const c = w.close, zEnd = c.z - .46, dist = zEnd - B.root[1], beat = first ? .58 : .54, steps = Math.max(3, Math.round(dist / (first ? .40 : .45))); w.nearTo = 1; w.nearRate = 1 / ((steps + 1) * beat + .1); g.lid = [.40, .2, 12]; yield* walk(this, zEnd, { stride: dist / steps, beat, hard: 1 })
    // down to the user's eyes
    const D = this.close = new Duel(this); D.leave = this.shoo; this.shoo = false; D.z0 = zEnd; B.take('close', -90); B.auto = false; D.hold = true; B.life = .35; g.lid = [.34, .2, 6]; g.focus = 1; this.emit('focus', { strength: .8 }); yield first ? .55 : .3; g.focus = -.6; yield .24; g.focus = 0; g.lid = [.10, .06, 0]; this.focus = 'user'
    if (first) yield* this.play([{ t: .6, tilt: 9 }, { t: 1.0, tilt: 9 }], { out: .5, rate: 1 })
    else yield* this.play([{ t: .22, head: [0, 0, 22], uL: [0, -5] }, { t: .40, head: [0, 0, 24] }, { t: .70, head: [0, 0, -22] }, { t: .88, head: [0, 0, -24] }, { t: 1.05, head: [0, 0, 0] }], { out: .3, rate: 1, on: [[.22, () => this.emit('creak', { strength: .5 })], [.70, () => this.emit('creak', { strength: .5 })]] }) // so, again. He loosens his neck
    this.focus = 'pointer'; B.eye.stare = true; D.evt = null; D.t = 0; D.quiet = 0; this.emit('stare', { strength: .5, score: { ...this.score } })
    let end = yield* fight.call(this, D, mode); D.state = 'end'; B.eye.stare = false; D.done = true
    if (end === 'shatter') yield* finale.call(this, D); else { this.score[end === 'wins' ? 'volt' : end === 'beaten' || end === 'blinks' ? 'user' : 'none']++; this.lastEnd = end; yield* ENDINGS[end].call(this, D) }
  } finally { this.close = null; this.inhaling = false; B.auto = true; B.untrim(.45); B.eye.stare = false; w.nearTo = 0; w.nearRate = .5; if (w.glass?.on && !w.glass.out) this.emit('heal', { strength: .5 }); w.glass?.fade(); B.eye.dead = 0; B.eye.wear = 0; this.spiral = 0; w.breathe?.(null) }
  this.anger = 0; this.wary.forget(); this.nerve = 0
}
function* fight(D, mode) {
  const B = this.b, g = B.eye.goal, w = this.w; if (mode && mode !== 'breath') { for (const m of mode.split(/[+ ]/)) { if (ENDINGS[m] || m === 'shatter') { if (m === 'shatter' && !D.cracks) yield* punch.call(this, D); return m } if (m === 'butt') { yield* butt.call(this, D, 'butt'); continue } if (m === 'counter') { D.fake = 1; yield* butt.call(this, D); continue } if (m === 'bluff') { yield* bluff.call(this, D); continue } if (TRICK[m]) { yield* TRICK[m].call(this, D); continue } if (/^(side|twice|hand)!$/.test(m)) { D.fake = 1; yield* TRICK[m.slice(0, -1)].call(this, D); continue } if (m === 'punch') { yield* punch.call(this, D); continue } if (REACT[m]) { yield* REACT[m].call(this, D, { v: [.3, 0], spot: 'eye' }); yield .3 } } return 'enough' }
  const limit = 55, over = () => D.leave ? 'enough' : D.furious ? 'shatter' : D.hits >= 3 ? 'beaten' : D.cracks >= 3 ? 'shatter' : null; let e2 // cracked glass and somebody who keeps at it: it always ends in the dark. He only wipes it clean when he is left alone
  for (;;) {
    D.state = 'stare'; D.evt = null; const t0 = D.t, patience = this.r.in(1.3, 2.6) * (D.round ? 1 : 1.5); let strain = 0, still = 0
    while (!D.evt) {
      if (!D.played) { // staring contest: only a finger that keeps still counts
        const calm = D.quiet > .5 && D.stir > .5 || !w.mouse.in; still = calm ? still + 1 / 60 : Math.max(0, still - 1 / 20); if (!calm) D.moved += 1 / 60; strain = clamp((still - 3.5) / 5); { const q = strain * strain; if (q > 0) { g.lid = [.10 + .22 * q + .12 * q * noise(D.t * 14, 3), .06 + .18 * q + .10 * q * noise(D.t * 15, 4), 0]; B.look.tilt = 3 * q * noise(D.t * 9, 7); B.push.neck.v[2] += q * (Math.sin(D.t * 61) * .12) } else g.lid = [.10, .06, 0]; if (strain > .5 && !D.whine) { D.whine = 1; this.emit('strain', { strength: .5 }) } } if (still > 9) return 'blinks'; if (D.moved > 6 && still < 1) { D.moved = 0; D.shy = (D.shy || 0) + 1; if (D.shy > 2) return 'enough'; D.evt = { kind: 'bored' }; break } }
      else { if (D.quiet > 16) return D.cracks > D.hits ? 'wins' : 'enough'; if (D.t - t0 > patience && D.quiet > .25) { D.evt = { kind: 'attack' }; break } }
      if (D.t > limit) return D.cracks > D.hits ? 'shatter' : D.hits > D.cracks ? 'beaten' : 'enough'
      if ((e2 = over())) return e2; yield 0
    }
    const e = D.evt; D.evt = null; B.look.tilt = 0; g.lid = [.10, .06, 0]; D.state = 'busy'
    if (e.kind === 'bored') { yield* this.draw('bored', [REACT.rap, REACT.lean]).call(this, D, e); D.quiet = 0; continue }
    if (e.kind === 'hit') yield* (e.spot === 'eye' ? this.draw('eye', [REACT.flinch, REACT.wipe]) : REACT.shakeOff).call(this, D, e)
    else if (e.kind === 'seen') yield* (e.spot === 'eye' ? this.draw('lids', [REACT.shutter, REACT.dodge]) : REACT.dodge).call(this, D, e)
    if ((e2 = over())) return e2
    const won = this.score.user, tricks = won ? ['side', 'twice', 'butt', ...(won > 2 ? ['hand', 'hand'] : [])] : null
    // from the fourth lost duel on he comes twice in a row, without a pause to look
    for (let n = won > 3 && this.r() < .6 ? 2 : 1; n > 0; n--) { D.chain = n > 1; if (n > 1) this.emit('combo', { strength: .8 }); D.evt = null
    if (tricks && (D.round || won > 1) && this.r() < .72) { let n = this.r.pick(tricks); if (n === D.lastRound) n = this.r.pick(tricks); D.lastRound = n; yield* (n === 'side' ? side : n === 'twice' ? twice : n === 'hand' ? peek : butt).call(this, D) }
    else if (D.round && this.r() < .38 && D.lastRound !== 'bluff') { D.lastRound = 'bluff'; yield* bluff.call(this, D) } else { D.lastRound = 'butt'; yield* butt.call(this, D) }
    D.chain = false; D.round++; if ((e2 = over())) return e2 }
  }
}
const BACK = (t, k = 1) => [{ t: t * .55, chest: [0, 10, 0], head: [0, -8, 0], hip: [-.24 * k, 0, -.17], look: .55 }, { t, chest: [0, 7, 0], head: [0, -10, 0], hip: [-.27 * k, 0, -.18], look: .5 }]
// every duel he has lost makes him a little quicker, up to the fourth. A thumb needs longer than a mouse
const tough = br => Math.min(4, br.score.user) * (br.w.mouse.type === 'touch' ? .6 : 1)
// He falls over his own swing. s = the way the poke sends him
function* tumble(D, e) {
  const B = this.b, g = B.eye.goal, w = this.w; D.evt = null; D.hits++; B.eye.wear = D.hits; D.state = 'busy'; B.eye.flare = 0; B.eye.cheek = 0; D.soft = null; g.heat = 0; this.emit('counter', { strength: 1, nth: D.hits }); g.lid = [0, 0, -4]; g.iris = 1; this.spiral = .8; w.breathe?.('spark', .3); const s = Math.sign(e.v[0]) || (this.r() < .5 ? 1 : -1)
  if (D.chain) { D.chain = false; yield* this.play([{ t: .14, m: 'hit', chest: [s * 10, -2, s * 15], head: [s * 20, -12, s * 18], hip: [-.27, -s * .07, -.17], look: 0, gL: OPEN, gR: OPEN, aL: 0, aR: 0, sn: 2 }, { t: .42, chest: [-s * 3, 20, -s * 5], head: [-s * 5, 6, -s * 6], hip: [-.18, s * .03, -.17], look: .5, sn: 1.2 }, { t: .56, chest: [0, 26, 0], head: [0, 0, 0], look: .9 }], { hold: 1, until: .55, rate: 1, on: [[.4, () => { this.spiral = 0; B.blink(1) }]] }); this.focus = 'user'; g.lid = [.44, .24, 20]; return } // he has learned: hardly hit, he is at it again
  yield* this.play([{ t: .16, m: 'hit', chest: [s * 10, -6, s * 16], head: [s * 22, -14, s * 20], hip: [-.30, -s * .08, -.17], look: 0, hL: ['c', .3, .62, -.02], hR: ['c', .3, .62, .1], gL: OPEN, gR: OPEN, aL: 0, aR: 0, sn: 1.8 }, { t: .6, chest: [-s * 6, 18, -s * 12], head: [-s * 10, 10, -s * 16], hip: [-.16, s * .06, -.17], look: .1, sn: 1 }, { t: 1.0, chest: [s * 4, 26, s * 8], head: [0, 14, s * 12], hip: [-.12, 0, -.17] }, { t: 1.35, chest: [0, 32, 0], head: [0, 8, -8], hip: [-.10, 0, -.16], look: .6 }], { out: .4, rate: 1, on: [[.9, () => { this.spiral = 0; B.blink(2) }]] }); D.hold = true; this.focus = 'pointer'; g.lid = [.10, .06, 0]
}
// From the side: head and shoulder go far over to one side, and it is the round plate at his temple that flares, not the lens
function* side(D) {
  const B = this.b, g = B.eye.goal, r = this.r, o = r() < .5 ? 1 : -1, time = r.in(.70, 1.0), now = Math.max(.32, .46 - D.round * .02 - tough(this) * .03); D.state = 'wind'; D.evt = null; g.heat = .85; g.lid = [.40, .30, 14]; g.iris = .08; this.emit('windup', { name: 'side', side: o > 0 ? 'R' : 'L', strength: .8 }); this.focus = 'user'; D.hold = false
  // o = +1: he goes over to the right of the picture and shows the temple on that side
  const far = (k, q = 0) => ({ hip: [-.18 * k, o * .10 * k, -.17], chest: [-o * 20 * k, 22, -o * 17 * k], head: [-o * (24 + q) * k, 0, -o * 14 * k], look: mix(1, .15, k) }), swing = (z, t) => [{ t, m: 'hit', hip: [.02, -o * .05, -.08], chest: [o * 18, 34, o * 10], head: [o * 16, 24, o * 8], look: .1, sn: 3 }]
  B.play([{ t: time * .55, ...far(.7) }, { t: time, ...far(1) }, { t: time + .10, m: 'hit', ...far(1.12, 4), sn: 1.8 }, { t: time + now, ...far(1.16, 5) }], { hold: 1, rate: 1 }); yield* until(this, time, () => D.evt)
  if (!D.evt) { D.state = 'now'; D.soft = o > 0 ? 'right' : 'left'; B.eye.cheek = o; this.emit('flare', { name: 'side', side: o > 0 ? 'R' : 'L', duration: now, strength: 1 }); yield* until(this, now, () => { if (D.fake) { D.fake = 0; D.evt = { kind: 'counter', spot: D.soft, v: [-o * .5, 0] } } return D.evt }) }
  B.eye.cheek = 0; D.soft = null; const e = D.evt; D.evt = null
  if (e?.kind === 'counter') { if (Math.abs(e.v[0]) < .1) e.v = [-o * .4, 0]; return yield* tumble.call(this, D, e) } if (e) this.emit('block', { strength: .7 })
  yield* (e ? early : bonk).call(this, D, swing)
}
// It flares - no it does not. And then it does
function* twice(D) {
  const B = this.b, g = B.eye.goal, r = this.r, n = D.round + this.score.user, time = r.in(.55, .85), gap = r.in(.38, .62), now = Math.max(.32, .42 - n * .015 - tough(this) * .012); D.state = 'wind'; D.evt = null; g.heat = .85; g.lid = [.34, .2, 16]; g.iris = .10; this.emit('windup', { name: 'twice', strength: .8 }); this.focus = 'user'; D.hold = false
  B.play([...BACK(time), { t: time + .10, hip: [-.29, 0, -.18], chest: [0, 5, 0], head: [0, -12, 0], look: .5 }, { t: time + .28, m: 'hit', hip: [-.22, 0, -.18], chest: [0, 14, 0], head: [0, -6, 0], tilt: 5, look: .7 }, { t: time + .16 + gap, m: 'hit', hip: [-.31, 0, -.18], chest: [0, 4, 0], head: [0, -14, 0], tilt: 0, look: .5, sn: 1.8 }, { t: time + .16 + gap + now, hip: [-.32, 0, -.18], chest: [0, 4, 0], head: [0, -14, 0], look: .5 }], { hold: 1, rate: 1 }); yield* until(this, time, () => D.evt)
  if (!D.evt) { B.eye.flare = .42; g.iris = .5; this.emit('flare', { name: 'fake', duration: .16, strength: .4 }); yield* until(this, .16, () => D.evt); B.eye.flare = 0; g.iris = .10; g.heat = .6 } // half as bright, and it dies away
  if (!D.evt) yield* until(this, gap, () => D.evt)
  if (!D.evt) { D.state = 'now'; B.eye.flare = 1; g.heat = 1; g.lid = [0, 0, 10]; g.iris = 1; this.emit('flare', { duration: now, strength: 1 }); yield* until(this, now, () => { if (D.fake) { D.fake = 0; D.evt = { kind: 'counter', spot: 'eye', v: [.4, 0] } } return D.evt }) }
  B.eye.flare = 0; const e = D.evt; D.evt = null; if (e?.kind === 'counter') return yield* tumble.call(this, D, e)
  if (e) { this.emit('block', { strength: .8 }); yield* this.play([{ t: .05, m: 'hit', lid: [1, 1, 0], sn: 3 }, { t: .22, lid: [1, 1, 0], chest: [0, 10, 0] }], { hold: 1, until: .20, rate: 1 }) } yield* (e ? early : bonk).call(this, D)
}
// He knows that finger by now. A hand in front of the lens; the fingers part, there is the eye, and whoever is quick gets him
function* peek(D) {
  const B = this.b, g = B.eye.goal, r = this.r, now = this.handWon ? Math.max(.38, r.in(.40, .50) - tough(this) * .008) : r.in(.55, .75), low = this.w.tall ? -.05 : 0; D.state = 'wind'; D.evt = null; D.hold = false; this.focus = 'user'; this.emit('windup', { name: 'hand', strength: .5 }); g.lid = [.2, .1, -4]; g.heat = 0
  const at = d => ['h', .335, -.05, -.02 + low + d], A = ['h', .05, .62, 1, -1, 0, 0], gapAt = ['h', .335, -.115, -.16 + low * .4], shut = [.55, .16, .16, .16, .16], split = [.2, .0, .95, .0, .1], body = { chest: [0, 26, 0], hip: [-.24, 0, -.14], head: [0, 0, 0], eR: [-.1, 1, -.7], aR: A, look: 1 }
  B.play([{ t: .42, hR: at(0), gR: shut, ...body, sn: 1.3 }, { t: .62, m: 'hit', hR: at(0), gR: shut, uR: [0, 6], uL: [0, 10] }, { t: 1.2, hR: at(.01), gR: shut, chest: [3, 28, 2] }, { t: 3, hR: at(0), gR: shut }], { hold: 1, rate: 1 }); let rounds = 1 + (r() < .5)
  yield* until(this, r.in(1.0, 1.5), () => D.evt); D.evt = null // knocking on the hand does nothing: he is not looking
  while (rounds--) {
    if (this.handWon && r() < .6) { D.evt = null; D.state = 'wind'; const f = [...shut]; f[1 + (r() * 3 | 0)] = -.02; this.emit('peek', { name: 'twitch', strength: .3 }); B.play([{ t: .09, m: 'hit', hR: at(.012), gR: f, ...body }, { t: .24, hR: at(0), gR: shut }, { t: 3, hR: at(0), gR: shut }], { hold: 1, rate: 1 }); yield* until(this, r.in(.42, .75), () => D.evt) // one finger twitches. Nothing behind it: he only wants to see who falls for that
      if (D.evt) { D.evt = null; D.state = 'butt'; g.lid = [.42, .26, 14]; yield* this.play([{ t: .16, hR: ['c', .26, .48, -.16], gR: LOOSE, aR: 0, chest: [-4, 18, 0], sn: 1.6 }], { hold: 1, until: .16, rate: 1 }); return yield* early.call(this, D) } }
    D.state = 'now'; g.iris = .8; g.lid = [0, 0, -6]; this.emit('peek', { name: 'fingers', strength: .5 }); B.play([{ t: .14, hR: gapAt, gR: split, ...body }, { t: 3, hR: gapAt, gR: split }], { hold: 1, rate: 1 }); yield .10; B.eye.flare = .35; yield* until(this, now, () => { if (D.fake) { D.fake = 0; D.evt = { kind: 'counter', spot: 'eye', v: [.4, 0] } } return D.evt }); B.eye.flare = 0
    const e = D.evt; D.evt = null; if (e?.kind === 'counter') { this.handWon = (this.handWon || 0) + 1; return yield* tumble.call(this, D, e) }
    D.state = 'busy'; B.play([{ t: .10, m: 'hit', hR: at(0), gR: shut, ...body, sn: 2 }, { t: 3, hR: at(0), gR: shut }], { hold: 1, rate: 1 }); this.emit('clank', { strength: .3 }); if (rounds) { yield* until(this, r.in(.5, 1.1)); D.evt = null } }
  // nobody dared. He takes the hand down, very satisfied, and gives the glass a flick with one finger
  D.state = 'butt'; g.lid = [.36, .26, 0]; g.iris = .4; yield* this.play([{ t: .26, hR: ['c', .26, .48, -.16], hL: ['c', .28, .44, -.12], gR: LOOSE, aR: 0, chest: [-4, 18, 0], tilt: 7 }, { t: .5, tilt: 8 }], { hold: 1, until: .45, rate: 1 }); yield* punch.call(this, D)
}
const TRICK = { side, twice, hand: peek }
// Red lens, head back. In the last moment before the blow the lens flares: only then a poke into it works.
function* butt(D, force) {
  const B = this.b, g = B.eye.goal, w = this.w, r = this.r, n = D.round + (this.score.user > 0 ? 1 : 0), time = r.in(.55, 1.05) * mix(1, .7, clamp(n / 5)), now = Math.max(.31, .42 - n * .022 - tough(this) * .016); D.state = 'wind'; D.evt = null; g.heat = .85; g.lid = [.34, .2, 16]; g.iris = .10; this.emit('windup', { strength: .8 }); this.focus = 'user'
  B.play([...BACK(time), { t: time + .12, m: 'hit', chest: [0, 5, 0], head: [0, -13, 0], hip: [-.30, 0, -.18], look: .5, sn: 1.8 }, { t: time + now, chest: [0, 4, 0], head: [0, -14, 0], hip: [-.31, 0, -.18], look: .5 }], { hold: 1, rate: 1 }); D.hold = false
  yield* until(this, time, () => D.evt)
  if (!D.evt) { D.state = 'now'; B.eye.flare = 1; g.heat = 1; g.lid = [0, .0, 10]; g.iris = 1; this.emit('flare', { duration: now, strength: 1 }); yield* until(this, now, () => { if (D.fake) { D.fake = 0; D.evt = { kind: 'counter', spot: 'eye', v: [.4, 0] } } return D.evt }) }
  B.eye.flare = 0
  if (D.evt?.kind === 'early' && !force) { D.evt = null; this.emit('block', { strength: .8 }); yield* this.play([{ t: .05, m: 'hit', lid: [1, 1, 0], sn: 3 }, { t: .22, lid: [1, 1, 0], chest: [0, 10, 0] }], { hold: 1, until: .20, rate: 1 }); return yield* early.call(this, D) } // too early: shut, and then he lets fly at once
  if (D.evt?.kind === 'counter') { // he falls over his own swing
    return yield* tumble.call(this, D, D.evt) }
  yield* bonk.call(this, D)
}
// Too early. The fist, the forehead, or, once in a duel, only the lids: never the same twice running
function* early(D, swing) {
  const l = ['fist', 'head', ...(D.mocked ? [] : ['lids'])].filter(n => n !== D.lastEarly), n = D.lastEarly = this.r.pick(l); if (n === 'fist') return yield* punch.call(this, D); if (n === 'head') return yield* bonk.call(this, D, swing)
  const B = this.b, g = B.eye.goal; D.mocked = true; D.state = 'busy'; g.heat = 0; this.emit('mock', { strength: .6 }); D.hold = true; this.focus = 'pointer' // shut like a safe, one lid up, and his shoulders shake with laughing
  yield* this.play([{ t: .22, lid: [1, 1, 0], chest: [0, 20, 0], hip: [-.20, 0, -.17] }, { t: .42, lid: [.15, 1, -10], tilt: 9, chest: [0, 26, 0], hip: [-.14, 0, -.17] }, ...[0, 1, 2].flatMap(i => [{ t: .58 + i * .17, chest: [0, 22, 0], uL: [0, 8], uR: [0, 8] }, { t: .66 + i * .17, chest: [0, 28, 0], uL: [0, -2], uR: [0, -2], sn: 1.5 }]), { t: 1.2, tilt: 9, lid: [.15, 1, -10] }], { out: .3, rate: 1 }); D.evt = null; g.lid = [.10, .06, 0]
}
function* bonk(D, swing) {
  const B = this.b, g = B.eye.goal, w = this.w; D.state = 'butt'; g.heat = 1; g.lid = [.8, .7, 10]; B.play(swing ? [...swing(0, .225), { t: .34, chest: [0, 30, 0], head: [0, 20, 0], hip: [-.04, 0, -.08], look: .2, sn: 2 }, { t: .58, chest: [0, 30, 6], head: [0, 2, 8], hip: [-.14, 0, -.13], sn: 1 }] : [{ t: .07, chest: [0, 6, 0], head: [0, -14, 0], hip: [-.31, 0, -.17], look: .3 }, { t: .225, m: 'hit', chest: [0, 35, 0], head: [0, 27, 0], hip: [.03, 0, -.07], look: .2, sn: 3 }, { t: .32, chest: [0, 30, 0], head: [0, 20, 0], hip: [-.04, 0, -.08], look: .2, sn: 2 }, { t: .56, chest: [0, 30, 6], head: [0, 2, 8], hip: [-.14, 0, -.13], sn: 1 }], { hold: 1, rate: 1 }); yield .235
  crack.call(this, D, add(B.eyeAt, [0, .055, 0]), 'butt'); B.push.neck.v[2] += 5; yield .3
  // and he regrets it. He goes down a little and rubs his temple: beside the lens, not in front of it, and inside the picture
  const rub = (f, u) => ['h', .02 + f, w.tall ? -.225 : -.25, .12 + u]
  D.state = 'dizzy'; D.evt = null; g.heat = 0; g.lid = [.2, .3, -8]; g.iris = .9; this.spiral = .6; this.emit('dizzy', { strength: .6 }); this.focus = null
  yield* this.play([{ t: .3, chest: [4, 30, 7], head: [4, 6, 12], look: 0, hip: [-.12, .03, -.14] }, { t: .7, chest: [-4, 30, -7], head: [-6, 8, -12], look: 0, hip: [-.12, -.03, -.14] }, { t: 1.0, chest: [2, 33, 5], head: [2, 10, 9], look: .2, hip: [-.15, 0, -.31], hR: rub(.03, -.05), eR: [.15, 1, .1], gR: [.2, .15, .15, .15, .2], aR: ['h', .10, 1, .42, 0, .42, -1] }, { t: 1.20, hR: rub(-.04, -.01), look: .6 }, { t: 1.38, hR: rub(.04, -.05), look: .8 }, { t: 1.56, hR: rub(-.04, -.01), look: 1, hip: [-.15, 0, -.31] }], { out: .4, rate: 1, on: [[1.0, () => { this.spiral = 0; this.focus = 'user'; this.emit('rub', { strength: .4 }) }]] })
  D.hold = true; this.spiral = 0; D.evt = null; this.focus = 'pointer'; g.lid = [.10, .06, 0]
}
export function crack(D, at, how) { const w = this.w, p = w.screen(at); D.cracks++; D.mad = Math.max(0, D.mad - 1.5); w.glass?.crack(p[0], p[1], D.cracks); this.emit('glass', { strength: 1, name: how }); this.emit('crack', { name: D.cracks === 1 ? 'first' : 'more', nth: D.cracks, strength: Math.min(1, .6 + D.cracks * .15) }); this.emit('shake', { strength: 1.1 }); w.letters?.jump(true, .5, 2) }
// The other answer: a fist at the glass. The left one first, then in turn
export function* punch(D) {
  const B = this.b, g = B.eye.goal, w = this.w, side = D.fist = D.fist === 'L' ? 'R' : 'L', q = side === 'L' ? 1 : -1, o = side === 'L' ? 'R' : 'L', e = B.eyeAt, c = w.close, z = w.cam.z - .50, spot = w.point(w.l.W * .5 + q * Math.min(w.l.W * .30, w.l.bar * .34), w.l.bar * .40, z); D.state = 'butt'; D.hold = false; g.heat = 1; g.lid = [.46, .26, 18]; g.iris = .06; this.focus = 'user'
  yield* this.play([{ t: .26, ['h' + side]: ['c', -.12, .52, -.12], ['e' + side]: [-.8, .8, -.1], ['g' + side]: FIST, chest: [q * 26, 31, q * 5], pel: [q * 8, 14, 0], hip: [-.24, -q * .05, -.17], look: 1, sn: 1.3, lid: [.46, .26, 18] }, { t: .34, chest: [q * 28, 31, q * 5], ['h' + side]: ['c', -.14, .53, -.11] },
    { t: .45, m: 'hit', ['h' + side]: ['w', ...spot], ['a' + side]: ['w', -q * .10, .12, 1, 0, -1, .1], ['e' + side]: [-.2, 1, -.25], chest: [-q * 24, 34, -q * 7], pel: [-q * 6, 15, 0], hip: [-.12, q * .02, -.17], sn: 3 }, { t: .60, ['h' + side]: ['w', spot[0], spot[1], z - .015], chest: [-q * 24, 34, -q * 7], sn: 1.4 }, { t: 1.0, ['h' + side]: ['c', .20, .50, -.34], ['a' + side]: 0, chest: [0, 35, 0], hip: [-.10, 0, -.16], sn: 1 }], { out: .4, rate: 1, on: [[.15, () => this.emit('windup', { name: 'fist', strength: .7 })], [.50, () => { this.emit('punchGlass', { side, strength: 1 }); crack.call(this, D, [spot[0], spot[1], z + .02], 'fist'); B.push.spine.v[0] -= 1.2 }]] })
  g.heat = .25; g.lid = [.34, .2, 10]; D.hold = true; D.evt = null; this.focus = 'pointer'; yield .15; g.heat = 0; g.lid = [.10, .06, 0]
}
// Red, back, and ... nothing. He only wanted to see what the finger does
function* bluff(D) {
  const B = this.b, g = B.eye.goal, r = this.r, time = r.in(.55, .9); D.state = 'bluff'; D.evt = null; g.heat = .5; g.lid = [.34, .2, 16]; g.iris = .16; this.emit('windup', { name: 'bluff', strength: .6 }); D.hold = false; B.play(BACK(time, .85), { hold: 1, rate: 1 }); yield* until(this, time + .12, () => D.evt)
  if (D.evt) { D.evt = null; this.emit('block', { strength: .8 }); g.heat = 1; yield* this.play([{ t: .05, m: 'hit', lid: [1, 1, 0], sn: 3 }, { t: .22, lid: [1, 1, 0] }], { hold: 1, until: .2, rate: 1 }); return yield* early.call(this, D) }
  D.state = 'busy'; g.heat = 0; this.emit('bluff', { strength: .5 }); g.lid = [.36, .32, 0]; yield* this.play([{ t: .25, hip: [-.16, 0, -.18], chest: [0, 27, 0], tilt: 10 }, ...[0, 1, 2].flatMap(i => [{ t: .36 + i * .17, chest: [0, 22, 0], uL: [0, 7], uR: [0, 7] }, { t: .44 + i * .17, chest: [0, 28, 0], uL: [0, -2], uR: [0, -2], sn: 1.5 }]), { t: 1.0, tilt: 0 }], { out: .35, rate: 1 }); g.lid = [.10, .06, 0]; D.hold = true
}
const REACT = {
  // straight in the lens: shut, back, one careful peek
  *flinch(D, e) { this.emit('bit', { name: 'close.flinch' }); const B = this.b, g = B.eye.goal; g.lid = [1, 1, 0]; D.hold = false; yield* this.play([{ t: .12, m: 'hit', chest: [e.v[0] * 8, 18, e.v[0] * 7], head: [e.v[0] * 14, -8, 0], hip: [-.24, 0, -.10], look: .1, lid: [1, 1, 0], sn: 2 }, { t: .55, chest: [6, 20, 4], hip: [-.23, 0, -.10], lid: [1, 1, 0], sn: 1, look: .3 }, { t: .75, lid: [.62, .62, 6], hip: [-.20, 0, -.11] }, { t: 1.15, lid: [.62, .6, 6], tilt: 10 }, { t: 1.5, lid: [.3, .3, 10], hip: [-.10, 0, -.15], tilt: 0 }], { out: .35, on: [[.7, () => { this.focus = 'pointer' }]] }); g.lid = [.10, .06, 0]; D.hold = true },
  // wipes the lens with the back of his hand and checks the hand
  *wipe(D, e) { const B = this.b, g = B.eye.goal; D.hold = false; yield* this.play([{ t: .10, m: 'hit', lid: [1, 1, 0], head: [0, -6, 6], hip: [-.17, 0, -.13], chest: [0, 26, 0], look: .3, sn: 2 }, { t: .5, hR: ['h', .24, -.215, .055], eR: [-.1, 1, -.5], gR: POINT, aR: ['h', .25, 1, .35, .8, -.3, .1], lid: [.9, .9, 0], sn: 1, look: .8 }, { t: .72, hR: ['h', .24, -.165, .040], lid: [.35, 1, 0], sn: 1.4 }, { t: .90, hR: ['h', .24, -.215, .060] }, { t: 1.08, hR: ['h', .24, -.165, .040] }, { t: 1.28, hR: ['h', .24, -.22, .055], lid: [.3, .5, 0] }, { t: 1.7, hR: ['h', .30, -.25, -.02], aR: ['h', .0, .3, 1, -1, 0, .1], lid: [.1, .1, 0], head: [0, 4, 0], sn: 1, iris: .1 }, { t: 2.05, hR: ['h', .30, -.25, -.02] }], { out: .4, on: [[.7, () => this.emit('squeak', { strength: .5 })], [1.1, () => this.emit('squeak', { strength: .5 })], [1.6, () => { this.focus = () => B.rig.at('middle_01_R') }], [2.05, () => { this.focus = 'user' }]] }); this.focus = 'pointer'; D.hold = true },
  // on the side of the head: he shakes it off like a dog
  *shakeOff(D, e) { const B = this.b, s = Math.sign(e.v[0]) || (e.spot === 'left' ? 1 : -1), K = [{ t: .15, m: 'hit', head: [-s * 26, e.spot === 'chin' ? -16 : 10, s * 14], chest: [-s * 6, 30, s * 6], look: .05, lid: [.7, .7, 0], sn: 1.8 }, { t: .45, head: [-s * 18, 8, s * 10], look: .05, lid: [.8, .8, 0] }]; for (let i = 0; i < 5; i++) K.push({ t: .60 + i * .11, head: [(i % 2 ? 1 : -1) * (24 - i * 3), 12, (i % 2 ? -1 : 1) * 6], look: 0, lid: [.8, .8, 0], sn: 2.6 }); K.push({ t: 1.3, head: [0, 4, 0], look: 1, lid: [.36, .2, 12], sn: 1 }, { t: 1.6, lid: [.36, .2, 12] }); yield* this.play(K, { out: .35, on: [[.6, () => this.emit('rattle', { strength: .6 })]] }) },
  // lids shut like a safe, the finger bounces off, one lid opens
  *shutter(D, e) { const B = this.b; this.emit('block', { strength: .8 }); yield* this.play([{ t: .05, m: 'hit', lid: [1, 1, 0], sn: 3 }, { t: .5, lid: [1, 1, 0], head: [0, 8, 0], sn: 1 }, { t: .75, lid: [.2, 1, -10], tilt: 7 }, { t: 1.15, lid: [.2, 1, -10], tilt: 7 }], { out: .3 }) },
  // out of the way, and he stays there for a moment to enjoy it
  *dodge(D, e) { const B = this.b, s = e.spot === 'left' ? 1 : e.spot === 'right' ? -1 : this.r() < .5 ? 1 : -1, down = e.spot === 'top' || e.spot === 'eye' && this.r() < .4; this.emit('dodge', { strength: .6 }); D.hold = false
    if (down) yield* this.play([{ t: .14, m: 'hit', hip: [-.12, 0, -.40], chest: [0, 30, 0], head: [0, -6, 0], sn: 2.6 }, { t: .5, hip: [-.12, 0, -.40], lid: [.35, .1, 0], sn: 1 }, { t: .95, hip: [-.10, 0, -.17], tilt: 8 }], { out: .35 })
    else yield* this.play([{ t: .14, m: 'hit', chest: [0, 34, s * 23], hip: [-.10, -s * .10, -.19], head: [0, 4, s * 8], sn: 2.6 }, { t: .55, chest: [0, 34, s * 22], hip: [-.10, -s * .10, -.19], tilt: -s * 8, lid: [.35, .1, 0], sn: 1 }, { t: .95, chest: [0, 36, 0], hip: [-.10, 0, -.16] }], { out: .35 }); D.hold = true },
  // anybody home? Knuckles on the glass
  *rap(D) { const B = this.b, w = this.w, z = w.cam.z - .56, e = B.eyeAt, p = [e[0] - .175, e[1] - .10], hit = () => { this.emit('glass', { strength: .35, name: 'knock' }); w.shake.v[0] += 60; w.shake.v[1] -= 40 }; this.focus = 'user'; D.hold = false; const A = ['w', .12, 1, .30, 0, .3, -1], at = (dx, dy, dz) => ['w', p[0] + dx, p[1] + dy, z + dz], back = { chest: [8, 23, 0], hip: [-.24, .03, -.10] }
    yield* this.play([{ t: .55, hR: at(0, 0, -.12), eR: [-.2, .8, -1], gR: FIST, aR: A, ...back, tilt: 0, lid: [.05, .05, -8] }, { t: .72, m: 'hit', hR: at(0, .01, 0), sn: 2.2 }, { t: .86, hR: at(0, 0, -.10) }, { t: .98, m: 'hit', hR: at(0, .01, 0) }, { t: 1.14, hR: at(0, 0, -.10) }, { t: 1.26, m: 'hit', hR: at(0, .01, 0), ...back }, { t: 1.55, hR: at(-.05, -.07, -.16), sn: 1, tilt: 13 }, { t: 2.1, tilt: 15, hR: at(-.05, -.07, -.16), ...back }], { out: .5, on: [[.68, hit], [.94, hit], [1.22, hit]] }); this.focus = 'pointer'; D.hold = true },
  // comes closer still, first with one side of the lens, then with the other
  *lean(D) { const B = this.b, g = B.eye.goal; this.focus = 'user'; D.hold = false; g.iris = .02; yield* this.play([{ t: .6, chest: [4, 40, 5], hip: [-.03, .02, -.17], tilt: 20, lid: [.3, .34, 0], iris: .0 }, { t: 1.2, tilt: 21, iris: .95, chest: [4, 40, 5], hip: [-.03, .02, -.17] }, { t: 1.75, chest: [-4, 40, -5], hip: [-.03, -.02, -.17], tilt: -20, iris: .0, lid: [.3, .34, 0] }, { t: 2.3, tilt: -20, iris: .8 }], { out: .5, on: [[.6, () => this.emit('focus', { strength: .5 })], [1.75, () => this.emit('focus', { strength: .5 })]] }); D.hold = true; this.focus = 'pointer' },
}
// ---------- how it ends
function* home(brain, look = true) { const B = brain.b, w = brain.w, quick = brain.visits > 1; brain.close = null; B.untrim(.6); B.release(.3); B.take('front', 90); B.tempo = quick ? 1.5 : 1.15; B.auto = true; yield .2; yield () => brain.settled; B.tempo = 1; brain.focus = null; B.look.w = .4; w.nearTo = 0; const st = quick ? .52 : .46, beat = quick ? .46 : .54, n = Math.max(2, Math.round((B.root[1] - B.home[1]) / st)); w.nearRate = 1 / ((n + 1) * beat); yield* walk(brain, B.home[1], { away: true, stride: st, beat, hard: .7, lookBack: look ? Math.max(1, n - 2) : -1 }); B.look.w = 1; if (look) { brain.focus = 'user' } B.auto = true }
const ENDINGS = {
  // the user holds the stare
  *blinks(D) { const B = this.b, g = B.eye.goal; this.emit('result', { name: 'user', strength: 1 }); D.hold = false; B.look.tilt = 0; yield* this.play([{ t: .10, m: 'hit', lid: [1, 1, 0], head: [0, 12, 0], hip: [-.14, 0, -.16], sn: 1.8 }, { t: .3, lid: [.6, .6, 0] }, { t: .4, lid: [1, 1, 0] }, { t: .55, lid: [.6, .6, 0] }, { t: .65, lid: [1, 1, 0] }, { t: .9, lid: [0, 0, -8], iris: 1, sn: 1, hip: [-.2, 0, -.12], chest: [0, 26, 0] }, { t: 1.5, hR: ['h', .285, -.13, .11], eR: [.05, 1, -.1], gR: LOOSE, aR: ['h', .1, 1, .25, -.9, 0, .2], lid: [1, 1, 0], look: .3, head: [-14, 14, 0], chest: [-8, 24, 0] }, { t: 1.75, hR: ['h', .28, -.03, .13] }, { t: 1.95, hR: ['h', .285, -.15, .10] }, { t: 2.4, hR: ['c', .30, .46, .10], aR: UPF, gR: OPEN, eR: [-.1, .7, -1], lid: [.45, .1, -6], look: 1, head: [0, 4, 0], chest: [0, 22, 0], tilt: 10 }, { t: 2.6, hR: ['c', .30, .56, .08] }, { t: 2.8, hR: ['c', .30, .40, .10] }, { t: 3.0, hR: ['c', .30, .54, .08] }], { hold: 1, until: 3.1, on: [[.1, () => this.emit('blink', { strength: 1 })]] }); this.focus = 'user'; yield* home(this); g.lid = [.12, .05, 0]; yield .3 },
  // three hits: he sees stars and goes home backwards
  *beaten(D) { const B = this.b, g = B.eye.goal, w = this.w; this.emit('result', { name: 'user', strength: 1 }); D.hold = false; this.spiral = 1; this.focus = null; g.lid = [.15, .3, -10]; g.iris = 1; w.nearTo = 0; w.nearRate = 1 / 3.0
    yield* this.play([{ t: .4, chest: [10, 24, 12], head: [10, 0, 18], look: 0, hip: [-.2, .05, -.10] }, { t: .8, chest: [-8, 20, -12], head: [-12, 10, -18], look: 0, hip: [-.20, -.05, -.13] }], { hold: 1, until: .8, rate: 1 }); this.close = null; B.untrim(.7); B.look.w = 0; B.take('front', -90); B.auto = false; yield* this.play([{ t: .22, hip: [-.10, 0, -.17], chest: [4, 24, 8], pel: [0, 12, 0], head: [0, 12, 10] }, { t: .50, hip: [-.05, .02, -.10], chest: [-4, 6, -8], pel: [0, 4, 0], head: [0, 0, -10], look: 0 }], { hold: 1, until: .46, rate: 1 }); yield* walk(this, -.30, { back: true, stride: .42, beat: .43, hard: .8, wobble: 1 })
    // the wall stops him
    this.emit('thud', { strength: 1 }); this.emit('shake', { strength: .7 }); w.letters?.jump(true, 1, 2); const at = w.letterNear(-.35, 1.6); if (at) w.letters?.loose(at.i, 1); B.push.spine.v[2] -= 2.4; B.push.bump.v[0] -= .8; B.auto = true
    yield* this.play([{ t: .16, m: 'hit', chest: [0, -10, 0], head: [0, 16, 0], hL: ['c', .0, .62, -.28], hR: ['c', .0, .62, -.28], gL: OPEN, gR: OPEN, hip: [-.03, 0, -.14], look: 0, sn: 1.8 }, { t: .8, chest: [0, 14, 4], head: [6, 30, 12], hip: [0, 0, -.13], hL: ['c', .12, .42, -.52], hR: ['c', .12, .42, -.52], sn: 1 }, { t: 1.3, head: [-6, 28, -10], chest: [0, 14, -4] }], { hold: 1, until: 1.4 }); this.spiral = 0; const K = []; for (let i = 0; i < 5; i++) K.push({ t: .12 + i * .11, head: [(i % 2 ? 1 : -1) * (26 - i * 3), 10, 0], look: 0, sn: 2.6, lid: [.8, .8, 0] }); K.push({ t: .9, head: [0, 2, 0], look: 1, sn: 1, lid: [0, 0, 0] }); this.emit('rattle', { strength: .6 }); yield* this.play(K, { hold: 1, until: .9 }); B.look.w = 1; g.lid = [.1, .05, 0]; g.iris = .5; this.focus = 'user'; yield .5
    // respect
    B.root[1] = .22; yield* this.play([{ t: .55, hR: ['h', .19, -.17, .20], eR: [-.1, 1, -.1], gR: FLAT, aR: ['h', .15, .5, .85, 0, .7, -.7], chest: [0, -5, 0], hip: [0, 0, 0], hL: ['c', .04, .38, -.54] }, { t: 1.0, hR: ['h', .19, -.17, .20], chest: [0, -6, 0], head: [0, 4, 0] }, { t: 1.22, m: 'hit', hR: ['c', .52, .46, .22], aR: ['c', .8, .3, .5, 0, -.3, -1], chest: [6, 3, 0], sn: 1.5 }, { t: 1.6, hR: ['c', .50, .46, .2] }], { out: .5 }); const l = w.letters, i = at?.i; if (l && i != null) { this.focus = [at.x, 1.6, -1]; yield .45; B.take('front', 134); B.root[0] = clamp(at.x + .5, -.5, .3); B.root[1] = -.28; yield () => this.settled; const q = [B.root[0] - .54, 1.42, -.84]; yield* this.play([{ t: .4, hL: ['w', q[0], 1.2, -.72], aL: ['w', -.3, .8, -.5, 0, -.2, -1], gL: OPEN, eL: [-.3, .9, -.5] }, { t: .62, m: 'hit', hL: ['w', ...q], sn: 2 }, { t: .8, hL: ['w', ...q] }], { out: .5, on: [[.56, () => { l.lift(i, .16); this.emit('knock', { strength: .6 }) }]] }); this.focus = 'user' } },
  // three cracks: he polishes the glass, because he is a gentleman, and struts home
  *wins(D) { const B = this.b, g = B.eye.goal, w = this.w; this.emit('result', { name: 'volt', strength: 1 }); D.hold = false; this.focus = 'user'; g.lid = [.42, .3, 0]; yield* this.play([{ t: .5, chest: [0, 22, 0], hip: [-.16, 0, -.08], tilt: 8, head: [0, -4, 0] }, { t: 1.0, tilt: -8 }, { t: 1.4, tilt: 0 }], { out: .4 }); const z = w.cam.z - .80, A = ['w', .06, 1, 0, 0, 0, 1], sweep = (t, u, v, m) => { if (w.tall) { u = .34 + (u - .5) * .22; v = Math.min(1.05, v + .18) } const p = w.point(w.l.W * u, w.l.bar * v, z), x = (u - .5) * 2.6; return { t, m, hR: ['w', p[0] - .015, p[1] - .36, z], chest: [-x * 9, 27, -x * 5], hip: [-.16, x * .03, -.12] } } // u, v: where on the page the finger tips are. Beside the lens or below it, never over the edge
    this.focus = () => { const h = B.rig.at('hand_R'), e = B.eyeAt; return [mix(e[0], h[0], .8), mix(e[1], h[1] + .12, .8), h[2] + .22] }; B.look.hz = 3; g.lid = [.1, .1, 0]; const wipe = () => { const p = w.screen(add(B.rig.at('hand_R'), [0, .1, .05])); w.glass?.wipe(p[0] + p[2] * .02, p[1], p[2] * .20) }; for (let k = 0; k < 140; k++) this.cue(.62 + k / 60, wipe)
    yield* this.play([{ ...sweep(.42, .22, 1.05), aR: A, gR: OPEN, eR: [-.1, 1, -.7] }, { ...sweep(.66, .20, .62), aR: A, gR: OPEN, eR: [-.1, 1, -.7] }, sweep(.76, .18, .54), sweep(.96, .48, .95), sweep(1.18, .62, .62), sweep(1.32, .64, .70), sweep(1.56, .50, .98), sweep(1.76, .23, .62), sweep(1.92, .20, .54), sweep(2.10, .24, .51), sweep(2.24, .18, .54), sweep(2.38, .25, .50), { t: 2.75, hR: ['w', w.point(0, 0, z)[0] - .3, w.point(0, w.l.bar * 1.2, z)[1] - .26, z - .1], chest: [0, 24, 0], hip: [-.18, 0, -.08] }], { out: .5, rate: 1, on: [[.6, () => this.emit('squeak', { strength: .7 })], [1.26, () => this.emit('squeak', { strength: .7 })], [2.1, () => this.emit('squeak', { strength: .4 })], [2.4, () => w.glass?.fade()]] }); this.focus = 'user'; B.look.hz = null; B.blink(1); yield .5; yield* home(this); this.focus = 'user'; B.take('front', -86); yield () => this.settled
    yield* this.play([{ t: .35, hL: ['c', .28, .34, -.5], hR: ['c', .28, .34, -.5], chest: [0, 14, 0], hip: [0, 0, -.12] }, { t: .75, m: 'hit', hL: ['c', .04, .66, .24], hR: ['c', .04, .66, .24], eL: [-.1, 1, -.1], eR: [-.1, 1, -.1], gL: FIST, gR: FIST, chest: [0, -11, 0], hip: [0, .05, -.03], uL: [0, 14], uR: [0, 14], head: [0, -8, 0] }, { t: 1.0, hL: ['c', .04, .68, .12], hR: ['c', .04, .68, .12], hip: [0, 0, -.13], chest: [0, -4, 0] }, { t: 1.25, m: 'hit', hL: ['c', .04, .66, .26], hR: ['c', .04, .66, .26], hip: [0, -.05, -.03], chest: [0, -12, 0] }, { t: 1.9, hL: ['c', .04, .66, .23], hR: ['c', .04, .66, .23], hip: [0, -.03, -.05] }], { out: .6, on: [[.6, () => this.emit('cheer', { strength: .7 })]] }) },
  // nobody won: a last long look, and he lets it go
  *enough(D) { const B = this.b, g = B.eye.goal; D.hold = false; this.focus = 'user'; g.lid = [.42, .25, 8]; yield* this.play([{ t: .4, tilt: 10, chest: [0, 32, 0] }, { t: 1.0, tilt: 10 }, { t: 1.4, chest: [0, 20, 0], hip: [-.12, 0, -.06], uL: [0, 12], uR: [0, 12], tilt: 0 }, { t: 1.9, chest: [0, 26, 0], uL: [3, -6], uR: [3, -6] }], { out: .4, on: [[1.4, () => this.emit('sigh', { strength: .6 })]] }); yield* home(this); g.lid = [.12, .05, 0]; yield .4 },
}
const UPF = ['c', 0, 0, 1, 1, 0, 0]
