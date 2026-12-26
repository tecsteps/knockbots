// He remembers where he was annoyed. A part that was clicked more than twice is remembered; from then on the pointer coming near is enough, and he takes
// that part out of the way: a leg goes up, an arm goes behind his back, the chest turns aside, the head ducks. Slow fingers he sees early, fast ones late.
// It is no wall: he loses his balance on one leg, guesses wrong, and a gentle finger wins him back.
import { clamp, mix, smooth, unit, noise } from './math.js'
import { FIST, OPEN, LOOSE, POINT, THUMB, CLAW } from './body.js'
import { until } from './walk.js'

export const PART = p => /^(chest|belly)/.test(p) ? 'body' : /^shoulder/.test(p) ? 'arm' + p.slice(8) : p.startsWith('head') || p === 'lens' ? 'head' : p
const other = s => s === 'L' ? 'R' : 'L'

export class Wary {
  constructor(brain) { this.br = brain; this.m = {}; this.near = null; this.gone = 0; this.sp = 0; this.dodges = 0; this.expect = null; this.rest = 0 }
  known(g) { return !!this.m[g]?.known }
  get any() { return Object.values(this.m).some(m => m.known) }
  hit(part) { const g = PART(part), m = this.m[g] ??= { n: 0, trust: 0 }; m.n++; m.t = this.br.t; m.trust = 0; if (m.n > 2 && !m.known) { m.known = true; this.br.emit('learned', { part: g, strength: .5 }) } return m }
  forget(g) { if (g) { const m = this.m[g]; if (m) { m.known = false; m.n = 0; m.trust = 0 } } else this.m = {} }
  // where the pointer is, or, on touch, where the next tap will probably land
  point() { const w = this.br.w, m = w.mouse; if (m.type === 'touch') { const e = this.expect; return e && this.br.t > e.from && this.br.t < e.to ? e : null } return m.in ? m : null }
  touched(g, x, y) { if (this.br.w.mouse.type !== 'touch' || !this.known(g) || this.br.r() > .8) return; const r = this.br.r, f = this.br.t + r.in(.55, .95); this.expect = { x, y, from: f, to: f + r.in(.9, 1.7) } }
  tick(dt) {
    const br = this.br, w = br.w, m = w.mouse, T = br.temper; this.rest = Math.max(0, this.rest - dt); if (this.until && br.t > this.until) { this.until = 0; w.gone() }
    const v = m.in ? Math.hypot(m.x - (this.lx ?? m.x), m.y - (this.ly ?? m.y)) / dt / (w.ppm || 300) : 0; this.lx = m.x; this.ly = m.y; this.sp = Math.max(v, this.sp * Math.exp(-dt * 7))
    for (const g in this.m) { const q = this.m[g]; if (br.t - (q.t ?? 0) > 26 + 14 * (1 - T.jumpy)) this.forget(g) }
    const top = this.above(); if (!this.any && !top || br.close || br.lock || br.hiding) { this.near = null; return }
    // distance to where the part normally is, so that a part that has left does not count as safe
    const p = this.point(); let best = null, bd = 9; if (p) for (const g in this.m) if (this.m[g].known) { const d = w.reach(g, p.x, p.y); if (d < bd) { bd = d; best = g } }
    const reach = mix(.10, .20, clamp(T.jumpy * .7 + .3 * clamp(1 - this.sp / 3))) + (this.near ? .06 : 0)
    if (top) { this.gone = 0; if (this.near !== 'above') this.panic = this.sp > 2.6; this.near = 'above' } else if (best && bd < reach) { this.gone = 0; if (!this.near) this.panic = this.sp > 2.6; this.near = best } else if (this.near && (this.gone += dt) > .22) this.near = null
    const k = this.near && this.m[this.near]; if (k && m.type !== 'touch') { k.trust += dt * (this.sp < .5 ? 1 : .15); if (k.trust > mix(4.5, 8, T.jumpy) && br.t - k.t > 4) { const g = this.near; this.forget(g); this.near = null; br.emit('trust', { part: g, strength: .5 }); return br.run(trusting.call(br, g), { name: 'trust' }) } }
    if (this.near && !this.busy && !this.rest && !br.must && !br.b.clip && !(br.sore > br.t) && !br.cues.some(c => c.re)) { // a reaction that is on its way comes first // a fast finger is noticed late
      this.wait = (this.wait ?? (this.panic ? br.r.in(.10, .20) : br.r.in(.02, .10))) - dt; if (this.wait > 0) return; this.wait = null
      this.ducks = (this.ducks || []).filter(t => br.t - t < 90); if (br.r() > 1 / (1 + this.ducks.length) ** 2) { this.rest = br.r.in(5, 9); return } this.ducks.push(br.t) // ducking away again and again is no fun either: every time makes the next one rarer
      br.run((w.calm() ? glanceAside : DODGE[this.near.split('_')[0]]).call(br, this, this.near.split('_')[1]), { name: 'dodge' }); this.busy = true; this.dodges++; br.nerve += .5 }
    else if (!this.near) this.wait = null
  }
  // a finger that comes down on him from above: how low it is, 0 (over his head) to 1 (where his chest was). One shove, anywhere, is enough to make him careful
  above() {
    const br = this.br, w = br.w, p = this.point(); this.low = 0; if (!p || !w.quietCaps || !Object.keys(this.m).length || w.mouse.type === 'touch') { this.over = false; return false }
    const h = w.homeOf('head'), k = h[2], a = (h[1] - p.y) / k - .16, x = Math.abs(p.x - h[0]) / k // metres above the top of his head, and to the side
    if (a > 0 && a < .9 && x < .40) this.over = true; else if (x > .56 || a > .9 || a < -.72) this.over = false
    if (!this.over || a > (this.near === 'above' ? .36 : .28)) return false; this.low = clamp((.30 - a) / .70); return true }
  done() { this.busy = false }
  // which way is away from the pointer, on the stage (+1 = to the right)
  away(x0) { const p = this.point(); return p && p.x > x0 ? -1 : 1 }
}
const watchPointer = b => { b.focus = 'pointer'; b.b.look.quick = 16; b.b.look.hz = 3 }

// less motion asked for: he only leans away a few degrees, looks at the finger, and stands straight again
function* glanceAside(W) { const B = this.b, P = B.base, o = W.away(this.w.screen(B.rig.at('spine_03'))[0]); this.focus = 'pointer'; this.emit('dodge', { name: 'lean', side: o > 0 ? 'R' : 'L', strength: .2 }); try { yield* this.play([{ t: .45, chest: [P.chest[0], P.chest[1], P.chest[2] + o * -7], hip: [P.hip[0], P.hip[1] + o * .02, P.hip[2]], tilt: o * 5, lid: [.24, .12, 0] }, { t: .85, chest: [P.chest[0], P.chest[1], P.chest[2] + o * -7], tilt: o * 5 }], { out: .7, rate: 1 }); yield .5 } finally { W.rest = 5; W.done() } }
// Gone? He does not trust it at once: one eye first, then he comes up, then a small step back into his stand. If the finger returns, he is down again
function* comeBack(W, half, { tilt = 8, time = .5 } = {}) {
  const br = this, B = this.b, P = B.base, r = this.r, s = r() < .5 ? 1 : -1; if (W.near) return; B.auto = true; B.look.quick = null
  const k = B.play([{ t: .22, ...half, lid: [.36, .12, 0], tilt: s * tilt, sn: 1.2 }, { t: .48, ...half, lid: [.30, .10, 0], tilt: -s * tilt * .6 }, { t: .48 + time, hip: [P.hip[0], P.hip[1], P.hip[2] + .012], pel: P.pel, chest: [P.chest[0], P.chest[1] - 4, P.chest[2]], head: P.head, hL: P.hL, hR: P.hR, uL: [0, 7], uR: [0, 7], gL: P.gL, gR: P.gR, tilt: 0, lid: [.12, .06, 0] }, { t: .78 + time, hip: P.hip, chest: [P.chest[0], P.chest[1] + 3, P.chest[2]], uL: P.uL, uR: P.uR }], { hold: 1, rate: r.in(.95, 1.1) })
  yield () => W.near || k.t > .40; if (W.near) return; B.stagger(-s * .035, .02, .42 + time * .5); yield () => W.near || k.t > .78 + time
}
const DODGE = {
  // the leg goes up. First the weight, then the foot; the longer it lasts, the less he likes it
  *leg(W, side) {
    const br = this, B = this.b, r = this.r, fast = W.panic, k = fast ? .62 : 1.15, amp = r.in(.85, 1.15); watchPointer(this); B.eye.goal.lid = fast ? [0, 0, -4] : [.26, .16, 4]; B.eye.goal.iris = .85; B.auto = false; this.emit('dodge', { name: 'leg', side, strength: fast ? .9 : .5 })
    const up = (s, h = 1) => s === 'L' ? [.06, .15 + .21 * h, .42 * amp * h, 14, 26] : [-.02, -.19 - .19 * h, .42 * amp * h, -58, 26], lean = s => { const g = s === 'L' ? 1 : -1; return { hip: [g > 0 ? -.10 : .07, -g * .165, -.02], pel: [B.base.pel[0], 0, g * 7], chest: [B.base.chest[0] + g * 6, 4, -g * 9], hL: ['c', .20, g > 0 ? .58 : .66, g > 0 ? -.02 : -.18], hR: ['c', .20, g > 0 ? .66 : .58, g > 0 ? -.18 : -.02], gL: OPEN, gR: OPEN, eL: [-.3, 1, -.2], eR: [-.3, 1, -.2] } }
    try {
      let s = side, on = 0, sway = 0; const settle = r.in(2.4, 4.2) * (1.2 - .5 * this.temper.jumpy)
      yield* this.play([{ t: .22 * k, ...lean(s), hip: [s === 'L' ? -.08 : .05, -(s === 'L' ? 1 : -1) * .145, -.06], ['f' + s]: B.footNow(s) }, { t: .46 * k, m: fast ? 'hit' : undefined, ...lean(s), ['f' + s]: up(s), sn: fast ? 1.8 : 1.2 }], { hold: 1, until: .44 * k, rate: 1 })
      while (W.near) {
        const want = W.near.startsWith('leg') ? W.near.slice(4) : s
        if (want !== s) { // the other one now: hop
          this.emit('hop', { side: want, strength: .6 }); const o = s; s = want; on = 0; yield* this.play([{ t: .10, hip: [-.02, 0, -.10], ['f' + o]: up(o, .5), chest: [B.base.chest[0], 12, 0] }, { t: .22, m: 'hit', hip: [-.02, 0, .05], ['f' + o]: [...up(o, .28)], ['f' + s]: up(s, .45), sn: 2 }, { t: .36, m: 'hit', ...lean(s), hip: [s === 'L' ? -.08 : .05, -(s === 'L' ? 1 : -1) * .15, -.07], ['f' + o]: B.standKey(o), ['f' + s]: up(s, 1.1) }, { t: .55, ...lean(s), ['f' + s]: up(s), ['f' + o]: B.standKey(o) }], { hold: 1, until: .55, rate: 1, on: [[.33, () => { this.emit('step', { side: o, strength: .55 }); B.push.bump.v[0] -= .5 }]] }); continue }
        // balance: small corrections, then bigger ones, then the arms
        on += .34; const bad = smooth((on - settle * .5) / settle), g = s === 'L' ? 1 : -1, q = Math.sin(sway += 1.9 + r.in(-.3, .3)), l = lean(s); l.chest = [l.chest[0] + q * (4.5 + 9 * bad), l.chest[1] + 9 * bad * Math.cos(sway * .7), l.chest[2] + q * (4 + 9 * bad)]; l.hip = [l.hip[0] + .012 * Math.cos(sway * .8), l.hip[1] + (.018 + .016 * bad) * q, l.hip[2] - .012 - .012 * Math.cos(sway * 1.3) - .03 * bad]; l.pel = [l.pel[0] - q * 3, 0, l.pel[2] - q * 3]; { const w = .30 + .70 * bad; l.hL = ['c', .20 - .16 * q * w, .62, -.05 + .28 * w * Math.sin(sway * 1.3)]; l.hR = ['c', .20 + .16 * q * w, .62, -.05 - .28 * w * Math.sin(sway * 1.3)] }
        yield* this.play([{ t: .36 - .10 * bad, ...l, ['f' + s]: up(s, .96 - .20 * bad + .10 * Math.sin(sway * .9)) }], { hold: 1, until: .34 - .10 * bad, rate: 1 })
        if (on > settle * 1.7) { // down it comes, hard, and right where the finger is
          this.emit('wobble', { name: 'lost', side: s, strength: .8 }); B.eye.goal.lid = [0, 0, -6]; const w = B.standKey(s); yield* this.play([{ t: .16, m: 'hit', ['f' + s]: [w[0] + .05, w[1] + g * .05, 0, w[3], 0], hip: [.02, g * .03, -.17], chest: [B.base.chest[0] - g * 8, 22, g * 9], sn: 2 }, { t: .5, ['f' + s]: [w[0] + .05, w[1] + g * .05, 0, w[3], 0], hip: [0, 0, -.12] }], { hold: 1, until: .55, on: [[.13, () => { this.emit('step', { side: s, strength: .9 }); B.push.bump.v[0] -= .9 }]] }); this.nerve += 1.5; W.rest = r.in(.6, 1.2); on = 0; break } }
      // carefully back to the floor, toes first, as if it were hot
      yield* this.play([{ t: .30, ...lean(s), ['f' + s]: up(s, .55), lid: [.3, .2, 0] }, { t: .62, ['f' + s]: B.standKey(s), hip: B.base.hip, chest: B.base.chest }], { out: .35, on: [[.6, () => this.emit('step', { side: s, strength: .2 })]] })
    } finally { B.auto = true; W.done() }
  },
  // the arm goes away: behind his back, or high up out of reach
  *arm(W, side) {
    const B = this.b, r = this.r, g = side === 'L' ? 1 : -1, fast = W.panic, high = r() < .4, k = fast ? .6 : 1.1; watchPointer(this); B.eye.goal.lid = [.24, .12, 4]; this.emit('dodge', { name: 'arm', side, strength: fast ? .8 : .4 })
    const pose = high ? { ['h' + side]: ['c', .02, .36, .50], ['e' + side]: [.1, 1, .1], ['g' + side]: OPEN, ['u' + side]: [0, 14], chest: [B.base.chest[0] + g * 14, 0, -g * 14], hip: [-.03, -g * .07, -.04] } : { ['h' + side]: ['p', -.27, g * .05, .13], ['e' + side]: [-.8, 1, -.1], ['g' + side]: LOOSE, ['a' + side]: ['p', 0, -g, -.1, -1, 0, 0], ['u' + side]: [-14, 4], chest: [B.base.chest[0] + g * 25, 2, -g * 9], pel: [B.base.pel[0] + g * 8, 2, 0], hip: [-.04, -g * .06, -.05] }
    const x0 = B.root[0], room = clamp(g > 0 ? x0 - this.w.edge(-1, .2) - .85 : this.w.edge(1, .2) - .85 - x0, 0, .13) // while the finger stays he goes down in the knees, over to the other leg, half a step away from it and back
    try { yield* this.play([{ t: .13 * k, m: fast ? 'hit' : undefined, chest: [B.base.chest[0] + g * 12, 4, -g * 5], ['h' + side]: ['c', .02, .52, high ? .12 : -.40], ['e' + side]: high ? [.0, 1, -.2] : [-.8, 1, -.2] }, { t: .40 * k, m: fast ? 'hit' : undefined, ...pose, sn: fast ? 1.7 : 1.1 }, { t: .75 * k, ...pose, chest: [pose.chest[0] - g * 3, pose.chest[1] + 2, pose.chest[2]] }], { hold: 1, until: .5 * k, rate: 1 })
      let n = 0, flip = 1; while (W.near) { yield .1; n += .1; if (n > .55 && W.near?.startsWith('arm')) { n = r.in(-.15, 0); flip = -flip; const q = flip > 0 ? 1.15 : .55; if (r() < .3) { B.blink(1); B.s.uL.v[1] += 30; B.s.uR.v[1] += 30 } B.root[0] = x0 + (flip > 0 ? 0 : -g * room); B.play([{ t: .19, hip: [pose.hip[0], pose.hip[1] * .3, pose.hip[2] - .115], pel: [B.base.pel[0], 7, 0] }, { t: .46, ...pose, pel: [B.base.pel[0] + g * 6, 0, flip * g * 6], hip: [pose.hip[0], flip > 0 ? -g * .13 : g * .09, pose.hip[2]], chest: [B.base.chest[0] + (pose.chest[0] - B.base.chest[0]) * q, pose.chest[1] + (flip > 0 ? 0 : 6), pose.chest[2] * q], tilt: -g * flip * 9 }], { hold: 1, rate: 1 }) } // from one leg to the other, never taking his eye off it
        if (W.near && W.near !== 'arm_' + side) break }
      B.root[0] = x0; yield* comeBack.call(this, W, { ['h' + side]: ['c', .02, .50, high ? .0 : -.44], chest: [B.base.chest[0] + g * 8, 2, -g * 3] }) } finally { B.root[0] = x0; W.done() }
  },
  // chest and belly: aside, like a bullfighter
  *body(W) {
    const B = this.b, r = this.r, w = this.w, fast = W.panic, x = w.screen(B.rig.at('spine_03'))[0]; let o = W.away(x); if (r() < .16) o = -o; watchPointer(this); B.eye.goal.lid = [.24, .12, 2]; this.emit('dodge', { name: 'body', side: o > 0 ? 'R' : 'L', strength: fast ? .9 : .5 }); const k = fast ? .6 : 1.05
    // he does not only bend, he gets out of the way: the feet follow the chest. The arm on the high side stays low, his eye must be free
    const home = B.root[0], room = clamp(Math.min(w.edge(1, .2) - .75, Math.max(w.edge(-1, .2) + .75, home + o * .26)) * o - home * o, 0, .3), put = o => { B.root[0] = home + o * room }
    const pose = (o, back) => ({ hip: [-.05 - .03 * back, o * .13, -.10 - .03 * back], pel: [B.base.pel[0] + o * 14, -4, o * 4], chest: [B.base.chest[0] + o * 38, -9 - 8 * back, -o * 23], hL: ['c', o > 0 ? .16 : .10, o > 0 ? .56 : .46, o > 0 ? -.08 : -.46], hR: ['c', o > 0 ? .10 : .16, o > 0 ? .46 : .56, o > 0 ? -.46 : -.08], gL: OPEN, gR: OPEN, eL: [-.3, 1, -.3], eR: [-.3, 1, -.3], uL: [0, 8], uR: [0, 8] })
    try { let b = r.in(.2, 1); this.cue(.10 * k, () => { put(o); B.queue = 0; B.tempo = fast ? 1.7 : 1.2 }); yield* this.play([{ t: .12 * k, hip: [-.02, -o * .02, -.08], chest: [B.base.chest[0] + o * 8, 4, -o * 4] }, { t: .36 * k, m: fast ? 'hit' : undefined, ...pose(o, b), sn: fast ? 1.8 : 1.2 }, { t: .66 * k, ...pose(o, b * .8) }], { hold: 1, until: .5 * k, rate: 1 })
      let on = .3, flip = 1; while (W.near) { yield .12; if ((on += .12) > .85) { on = r.in(-.3, .15); flip = -flip; const v = flip > 0 ? r.in(1, 1.15) : r.in(.50, .66), p = pose(o, flip > 0 ? r.in(1, 1.6) : 0), h = flip * r.in(.5, .9); p.chest = p.chest.map(x => x * v); p.hip = [p.hip[0], p.hip[1] + o * .07 * h, p.hip[2] - .05 * (flip > 0)]; p.hL = [...p.hL.slice(0, 3), p.hL[3] + .10 * h]; p.hR = [...p.hR.slice(0, 3), p.hR[3] - .10 * h]; B.play([{ t: .22, hip: [p.hip[0], p.hip[1], p.hip[2] - .03] }, { t: .50, ...p, tilt: r.in(-11, 11) }], { hold: 1 }) } const q = W.away(w.screen(B.rig.at('hips'))[0]); if (q !== o && W.near === 'body') { o = q; put(o); this.emit('dodge', { name: 'body', side: o > 0 ? 'R' : 'L', strength: .6 }); yield* this.play([{ t: .16, hip: [0, 0, -.16], chest: [B.base.chest[0], 14, 0] }, { t: .40, ...pose(o, b), sn: 1.4 }], { hold: 1, until: .45, rate: 1 }) } if (W.near && W.near !== 'body') break }
      B.tempo = 1; B.root[0] = home; yield* comeBack.call(this, W, { hip: [-.05, o * .06, -.08], chest: [B.base.chest[0] + o * 14, 2, -o * 9] }) } finally { B.tempo = 1; W.done() }
  },
  // the head goes down between the shoulders, and when that is not enough he goes down with it
  *head(W) {
    const B = this.b, r = this.r, fast = W.panic, o = W.away(this.w.screen(B.rig.at('head'))[0]), deep = r.in(.7, 1.1), k = fast ? .6 : 1; watchPointer(this); B.eye.goal.lid = [.20, .10, -4]; this.emit('dodge', { name: 'head', strength: fast ? .9 : .5 })
    const P = d => ({ hip: [-.10, o * .05, -.06 - .24 * d], pel: [B.base.pel[0], 10, 0], chest: [B.base.chest[0] + o * 6, 16 + 12 * d, -o * 12], head: [0, -10, -o * 6], uL: [6, 16], uR: [6, 16], hL: ['c', .26, .54, -.12], hR: ['c', .26, .54, -.12], gL: OPEN, gR: OPEN, eL: [-.1, 1, -.6], eR: [-.1, 1, -.6] })
    try { yield* this.play([{ t: .14 * k, ...P(.35), sn: 1.6 }, { t: .34 * k, m: fast ? 'hit' : undefined, ...P(deep), sn: fast ? 2 : 1.3 }], { hold: 1, until: .4 * k, rate: 1 }); let n = 0, up = false
      while (W.near) { yield .1; n += .1; if (n > .45) { n = r.in(-.35, 0); up = !up; const d = deep * (up ? r.in(.45, .65) : r.in(.95, 1.08)), p = P(d), v = up ? -1 : 1; p.hip[1] += o * .05 * v; p.chest[0] += o * (up ? -10 : 6); p.chest[2] *= up ? .4 : 1.2; p.hL[3] += .05 * v; p.hR[3] -= .04 * v; yield* this.play([{ t: up ? .34 : .16, m: up ? undefined : 'hit', ...p, tilt: up ? -o * 9 : o * 4, ...(up ? { lid: [.42, .1, 0] } : {}), sn: up ? 1 : 1.7 }, { t: up ? .7 : .3, ...p, tilt: up ? -o * 12 : o * 3 }], { hold: 1, until: up ? .6 : .3, rate: 1 }) } if (W.near && W.near !== 'head') break } // a look over the edge
      yield* comeBack.call(this, W, P(deep * .45)) } finally { W.done() }
  },
  // from above: he goes down under the finger, as low as it takes, and comes up again as it leaves
  *above(W) {
    const B = this.b, r = this.r, fast = W.panic, side = r() < .5 ? 1 : -1, roof = r() < .45; watchPointer(this); B.auto = false; B.look.up = 1.75; B.look.hz = 3.2; this.focus = () => { const h = B.rig.at('head'), p = this.pointer() || h; return [mix(h[0], p[0], .7), h[1] + .80, h[2] + .80] } // it is right above him: head in his neck, one frightened eye straight up
    B.eye.goal.lid = [0, 0, -9]; B.eye.goal.iris = 1; this.emit('dodge', { name: 'duck', strength: fast ? .9 : .5 })
    const P = (d, q = 0) => ({ hip: [-.05 - .11 * d, side * (.02 + q * .02), -.05 - .43 * d], pel: [B.base.pel[0], 4 + 9 * d, side * q * 2], chest: [B.base.chest[0] + side * 5 * d, 2 + 7 * d, side * (3 + q * 4) * d], head: [0, -6 - 16 * d, side * 5], uL: [4, 8 + 10 * d], uR: [4, 8 + 10 * d], gL: OPEN, gR: OPEN,
      hL: roof ? ['c', .16, .46, .02 + .26 * d] : ['c', .26, .54, -.14 - .12 * d], hR: roof ? ['c', .16, .46, .02 + .26 * d] : ['c', .26, .54, -.14 - .12 * d], eL: [-.2, 1, roof ? -.2 : -.5], eR: [-.2, 1, roof ? -.2 : -.5] }) // his hands stay beside the helmet, never in front of the lens
    const x0 = B.root[0]; try {
      let d = Math.max(.35, W.low), on = 0, room = clamp(this.w.edge(1, .2) - .85 - x0, 0, .13), q = 0, next = .7, flip = 1; yield* this.play([{ t: fast ? .13 : .26, m: fast ? 'hit' : undefined, ...P(d), sn: fast ? 2.2 : 1.5 }], { hold: 1, until: fast ? .12 : .2, rate: 1 })
      while (W.near === 'above') { on += .08; const to = Math.max(.28, W.low), was = d; d = to > d ? to : mix(d, to, .45); const shake = d > .6 ? .35 + .65 * smooth((on - 1) / 2) : 0; q = Math.sin(on * 23) * shake; if (shake && on > (this.rattled || 0)) { this.rattled = on + .32; this.emit('rattle', { strength: .08 }) }
        if (Math.abs(d - was) > .015 || shake) B.play([{ t: .10, ...P(d, q), sn: 1.9 }], { hold: 1 })
        else if (on > next) { next = on + r.in(.6, .85); flip = -flip; const p = P(d * (flip > 0 ? 1 : .74), flip * 2); p.chest[0] += flip * 9; p.hip[1] += flip * .085; p.pel[2] += flip * 6; if (d < .75) { B.auto = true; B.root[0] = x0 + (flip > 0 ? room : 0) } B.play([{ t: .20, hip: [p.hip[0], flip * .02, P(d).hip[2] - .07] }, { t: .46, ...p, tilt: flip * 10 }], { hold: 1, rate: 1 }) } // from one leg to the other, peering up past the finger
        yield .08
        if (on > 3.2 && Math.abs(d - was) < .02 && r() < .03) { this.emit('servo', { strength: .3 }); yield* this.play([{ t: .35, ...P(d * .8), lid: [.4, .1, 0], tilt: side * 10 }, { t: .8, ...P(d * .8), tilt: side * 12 }, { t: .95, m: 'hit', ...P(d), sn: 2 }], { hold: 1, until: 1, rate: 1 }) } }
      // is it gone? First the eye, then the rest of him
      B.root[0] = x0; if (!W.near) { B.look.up = null; this.focus = 'pointer'; B.eye.goal.lid = [.1, .04, -4]; yield* this.play([{ t: .30, ...P(d * .62), tilt: side * 8 }, { t: .55, ...P(d * .55), tilt: -side * 8 }], { hold: 1, until: .55, rate: 1 }); yield* comeBack.call(this, W, P(d * .35), { time: .4 }) }
    } finally { B.look.up = B.look.hz = null; B.auto = true; B.root[0] = x0; W.done() }
  },
}
// the finger meant no harm. He lets it come near, stiffly, then breathes again
function* trusting(g) { const B = this.b; this.focus = 'pointer'; B.eye.goal.lid = [.3, .2, 0]; yield* this.play([{ t: .7, chest: [B.base.chest[0], 0, 4], uL: [0, 9], uR: [0, 9], tilt: 6 }, { t: 1.3, uL: [2, -5], uR: [2, -5], tilt: 13, lid: [.12, .05, 0], iris: .85 }, { t: 2.1, tilt: 14 }], { out: .5, on: [[1.0, () => { this.emit('sigh', { strength: .3 }); B.blink() }]] }) }

// Missed! A small, dignified moment for himself
export function* triumph() { const B = this.b, n = this.draw('triumph', ['shimmy', 'nod', 'tut']); this.emit('triumph', { name: n, strength: .5 }); this.focus = 'user'; B.look.hz = null; B.eye.goal.lid = [.42, .30, 0]
  if (n === 'shimmy') yield* this.play([0, 1, 2, 3].map(i => ({ t: .22 + i * .17, chest: [B.base.chest[0] + (i % 2 ? 9 : -9), -4, i % 2 ? 6 : -6], uL: [0, i % 2 ? 12 : -2], uR: [0, i % 2 ? -2 : 12], tilt: i % 2 ? 7 : -7, sn: 1.6 })), { out: .4 })
  else if (n === 'nod') yield* this.play([{ t: .25, chest: [B.base.chest[0], -9, 0], head: [0, -8, 0] }, { t: .5, m: 'hit', head: [0, 10, 0], sn: 1.5 }, { t: .8, head: [0, -5, 0], tilt: 6 }], { out: .4 })
  else yield* this.play([{ t: .3, hR: ['c', .32, .42, .12], eR: [-.1, .6, -1], gR: POINT, aR: ['c', .1, .5, 1, 1, 0, 0] }, { t: .48, aR: ['c', .1, -.5, 1, 1, 0, 0], sn: 1.5 }, { t: .66, aR: ['c', .1, .5, 1, 1, 0, 0] }, { t: .9, aR: ['c', .1, 0, 1, 1, 0, 0] }], { out: .4 }) }
