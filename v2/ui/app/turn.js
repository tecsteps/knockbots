// Turning round. The fight engine switches `face` within one tick and the root's reflection turns over with it. This module draws the way there: at that
// moment the pose is mirrored and turned by half a circle, so that nothing moves on the screen, and from there eye and head, chest, hips and then the feet
// come round through the side that faces the camera. Same rules and numbers as v2/engine/src/anim/turn.h. All times in engine ticks.
//   turn.keep(); (undo your own bends); turn.undo(); bot.pose(...); turn.step({...}); (your own bends)
import { clamp, mix, wrap, add, sub, mul, dot, len, cross, unit, Q0, qmul, qinv, qnorm, rot, qaxis, slerp, between } from './dojo/num.js'
// time: ticks from side to side. steps: 1 = both feet together, 2 = one after the other, 3 = with a small step in between. lift: how high a foot goes.
// hop: how high the body goes with one step. lead: how far head and chest run ahead of the hips. lean: into the turn. dip: the knees give. over: swing past the end and back. drag: how far the heavy fists stay behind
export const TURN = {
  volt: { time: 8.8, steps: 2, lift: .11, hop: 0, lead: 1, lean: .16, dip: .085, over: .20, drag: .8 },
  ronin: { time: 6.5, steps: 2, lift: .045, hop: 0, lead: .6, lean: .03, dip: .045, over: .05, drag: .25 },
  halo: { time: 7.5, steps: 2, lift: .035, hop: .03, lead: 1.1, lean: .04, dip: .015, over: 0, drag: .5 },
  titan: { time: 9, steps: 2, lift: .12, hop: 0, lead: .8, lean: .18, dip: .110, over: .14, drag: 1 },
  viper: { time: 7, steps: 2, lift: .022, hop: 0, lead: 1.3, lean: .14, dip: .070, over: .06, drag: .7 },
  echo: { time: 6, steps: 1, lift: .05, hop: .13, lead: 1, lean: .05, dip: .080, over: .18, drag: .6 },
  frost: { time: 8.5, steps: 3, lift: .055, hop: 0, lead: .35, lean: .02, dip: .040, over: .02, drag: .15 },
  anubis: { time: 8.5, steps: 2, lift: .045, hop: 0, lead: .9, lean: .03, dip: .035, over: 0, drag: .4 },
  brass: { time: 8.5, steps: 2, lift: .10, hop: 0, lead: .7, lean: -.06, dip: .095, over: .20, drag: .9 },
  onyx: { time: 7, steps: 2, lift: .08, hop: 0, lead: 1.2, lean: .19, dip: .080, over: .14, drag: .7 },
}
const START = { 5: 5, 6: 12, 7: 7, 8: 5, 9: 13, 10: 13, 15: 9, 26: 11, 27: 17, 28: 12, 29: 14 }, SIG = [10, 14, 9, 22, 8, 12, 13, 14, 18, 11] // first tick on which the strike can land
const STEPS = [[.10, .56], [.50, .98]] // one after the other, from a stand: the first foot waits until the weight has left it
const SWITCH = [[.06, .64], [.22, .84]] // legs that would cross in two steps: the second foot is off the floor before the first one is down
const PI = Math.PI, Y = [0, 1, 0], HALF = [0, 1, 0, 0], S = x => { x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10) }, W = (t, a, b) => S((t - a) / Math.max(.01, b - a))
const way = (t, a, b) => W(t, a + .2 * (b - a), b - .04 * (b - a)), bump = (t, a, b) => { const u = clamp((t - a) / Math.max(.01, b - a)), s = Math.sin(PI * u); return s * s }, fade = (t, T) => t < T ? t * (1 - t / T) ** 3 : 0, soft = (x, m) => m * Math.tanh(x / m)
const ry = a => [0, Math.sin(a / 2), 0, Math.cos(a / 2)], yaw = q => wrap(2 * Math.atan2(q[1], q[3])), mz = q => [-q[0], -q[1], q[2], q[3]], ml = q => [q[0], -q[1], -q[2], q[3]]
const qlog = q => { const s = q[3] < 0 ? -1 : 1, l = Math.hypot(q[0], q[1], q[2]), k = l < 1e-7 ? 2 * s : 2 * s * Math.atan2(l, q[3] * s) / l; return [q[0] * k, q[1] * k, q[2] * k] }, qexp = v => { const a = len(v), k = a < 1e-7 ? .5 : Math.sin(a / 2) / a; return [v[0] * k, v[1] * k, v[2] * k, Math.cos(a / 2)] }
const most = (v, m) => { const l = len(v); return l > m ? mul(v, m / l) : v }, back = d => { d = wrap(d); return d > .35 * PI ? d - 2 * PI : d } // the long way if need be: always past the camera
const swap = n => n.replace(/_([LR])(?=_|$)/, (_, s) => s === 'L' ? '_R' : '_L')
// part of the turn's time in which a group of joints goes from the old stance to the new one
const PART = n => /^(neck|head|jaw|x_)/.test(n) ? [0, .62] : /^(spine|clavicle|pauldron)/.test(n) ? [.04, .78] : /^(upperarm|forearm)/.test(n) ? [.2, 1.12] : /^(thigh|shin|foot|toe|kneecap|hips)/.test(n) ? [.05, .9] : [.25, 1.15]

// a foot on its way, in model axes from below the hips: round them in the direction of the turn, on its own side, and out to its new place
const round = (i, from, y0, to, y1, c, wide) => { const a = rot(ry(-y0), from), b = rot(ry(-y1), to), p = [0, 1, 2].map(n => mix(a[n], b[n], c)); p[2] += (i ? 1 : -1) * wide * bump(c, 0, 1); return rot(ry(mix(y0, y1, c)), p) }
const apart = (a, b, c, d) => { let e = 9; for (let i = 0; i <= 4; i++) for (let j = 0; j <= 4; j++) { const u = i / 4, v = j / 4, x = a[0] + (b[0] - a[0]) * u - c[0] - (d[0] - c[0]) * v, y = a[1] + (b[1] - a[1]) * u - c[1] - (d[1] - c[1]) * v, z = a[2] + (b[2] - a[2]) * u - c[2] - (d[2] - c[2]) * v; e = Math.min(e, x * x + y * y + z * z) } return Math.sqrt(e) }

export class Turn {
  constructor(bot, id = 'volt') {
    this.bot = bot; this.style(id); const B = this.B = [], at = new Map()
    bot.root.traverse(o => { if (o.isBone && !/^act_/.test(o.name)) { at.set(o, B.length); B.push(o) } }) // parents first
    this.par = B.map(o => at.has(o.parent) ? at.get(o.parent) : -1); this.top = B.map(o => o.parent); this.i = Object.fromEntries(B.map((o, i) => [o.name, i])); this.m = B.map((o, i) => this.i[swap(o.name)] ?? i); this.part = B.map(o => PART(o.name))
    this.rq = B.map(o => bot.rest.get(o).q); this.rp = B.map(o => bot.rest.get(o).p); const R = this.fk(this.rq, this.rp[this.i.hips]); this.R0 = R.q.map(q => [...q]); this.X0 = R.x.map(p => [...p]); const I = this.i
    this.foot = ['L', 'R'].map(s => ({ th: I['thigh_' + s], sh: I['shin_' + s], ft: I['foot_' + s], to: I['toe_' + s], rel: sub(this.X0[I['toe_' + s]], this.X0[I['foot_' + s]]) })); this.size = this.X0[I.thigh_L][1] / .9; this.solo = B.flatMap((o, i) => /^x_antenna_[LR]$/.test(o.name) && this.m[i] !== i ? [i] : []); this.reset() // parts that are not alike left and right: they stay where they are seen and slide over behind the back
  }
  style(id) { this.k = TURN[id] || TURN.volt }
  // how long the turn may still take: until a strike lands, or shorter for somebody who is hit or blocks
static wait(act, frame, clip = '', type = 0) { const c = act === 16 ? SIG[type] ?? 10 : START[act]; return /throw_|thrown/.test(clip) ? { quick: .5 } : c ? { due: frame < c ? c - .35 - frame : .5 } : act === 11 || act === 30 || act === 13 ? { due: Math.max(.5, 4 - frame) } : act === 4 ? { due: Math.max(.5, 5 - frame) } : {} }
  reset() { this.face = 0; this.on = false; this.t = 0; this.kept = null; this.last = this.prev = null; this.slot = 0; this.lastDt = 1; this.air = false; this.order = -1; this.wide = 0; this.going = this.quickStep = false } // the next picture starts without a past
  root() { let p = [0, 0, 0], q = Q0; for (let o = this.top[0]; o && o !== this.bot.root; o = o.parent) { const k = o.quaternion.toArray(); p = add(rot(k, p), o.position.toArray()); q = qmul(k, q) } return [q, p] } // what lies between the robot's own space and its first bone
  fk(q, hips) { const [rq, rp] = this.base ??= this.root(), Q = [], X = []; for (let i = 0; i < q.length; i++) { const a = this.par[i], A = a < 0 ? rq : Q[a]; X[i] = add(a < 0 ? rp : X[a], rot(A, i === this.i.hips ? hips : this.rp[i])); Q[i] = qmul(A, q[i]) } return { q: Q, x: X } }
  below(P, q, from) { for (let i = from + 1; i < q.length; i++) { let a = this.par[i]; while (a > from) a = this.par[a]; if (a !== from) continue; a = this.par[i]; P.x[i] = add(P.x[a], rot(P.q[a], this.rp[i])); P.q[i] = qmul(P.q[a], q[i]) } }
  put(P, q, i, w) { q[i] = qnorm(qmul(qinv(P.q[this.par[i]]), w)); P.q[i] = w; this.below(P, q, i) }
  spin(P, q, i, w) { this.put(P, q, i, qnorm(qmul(w, P.q[i]))) }
  // the picture that is on the screen now, whatever bent it
  keep() { if (!this.face) return; const r = this.bot.root; this.prev = this.last; this.last = { q: this.B.map(o => o.quaternion.toArray()), h: this.B[this.i.hips].position.toArray(), x: r.position.x, y: r.position.y, s: r.scale.y, face: this.face, dt: this.lastDt } }
  undo() { const k = this.kept; if (!k) return; this.B.forEach((o, i) => o.quaternion.fromArray(k.q[i])); this.B[this.i.hips].position.fromArray(k.h); for (const i of this.solo) this.B[i].position.fromArray(this.rp[i]); this.kept = null }
  // o: x, y, face, s (size); dt in ticks (0 during a hit stop); air; due: ticks until the turn has to be over, if a strike or a hit is waiting; quick: part of the usual time
  step(o) {
    const face = o.face < 0 ? -1 : 1, was = this.face; this.face = face; this.lastDt = o.dt || this.lastDt; if (was && face !== was && this.last) this.begin(o); if (!this.on) { this.air = o.air; return }
    const k = this.k, B = this.B, I = this.i, q0 = B.map(b => b.quaternion.toArray()), h0 = B[I.hips].position.toArray(), Z = this.fk(q0, h0) // the new stance as the clips have it
    if (!this.off) this.measure(o, Z, q0); const T = this.T, left = T - this.t; if (o.due !== undefined && left > 0) { this.rate = Math.max(1, this.rate, left / Math.max(.25, o.due)); this.hurry = true } if (this.hurry) this.calm = Math.max(0, this.calm - o.dt * .6); this.t += o.dt * (left > 0 ? this.rate : 1); const t = this.t
    if (t >= T + 6) { this.on = false; this.slot = 0; this.air = o.air; return }
    this.kept = { q: q0, h: h0 }
    const w = this.w, calm = this.calm, big = this.big, u = t / T, q = q0.map((a, i) => { const [s, e] = this.part[i], z = 1 - W(u, s, mix(Math.min(e, 1), e, calm)), v = add(mul(this.off[i], z), mul(this.vel[i], fade(t, 4 / this.rate))); return qnorm(qmul(qexp(v), a)) })
    // hips: turn and tilt apart from each other
    const lead = k.lead, own = this.going || k.steps === 1 ? 0 : calm /* time for the parts to go one after the other; none on the move or when a strike waits */, pH = W(u, .06 + .05 * lead + own * (.03 + .05 * lead), 1), pC = W(u, .05, 1 - (.17 + .05 * own) * lead), pN = W(u, 0, 1 - (.36 + .05 * own) * lead), late = bump(t, T * .78, T + 3.8) * calm * big * k.over, after = bump(t, T * .86, T + 5.6) * calm * big * k.over // the hips brake first, the chest swings past them and comes back last
    const RT = qmul(Z.q[I.hips], qinv(this.R0[I.hips])), yT = yaw(RT), sT = qmul(ry(-yT), RT), extra = this.dy * (1 - pH) + this.vy * fade(t, 4 / this.rate) + late * .6, yH = yT + extra, tilt = slerp(sT, this.s0, 1 - W(u, .05, .9))
    const mid = bump(u, 0, 1) * big, f = this.steps, end = Math.max(f[0][1], f[1][1]), near = Math.min(f[0][1], f[1][1]), ground = !this.air, from = this.from, on = i => { const [a, b] = f[i], n = b - a, s = Math.max(from, a - .22 * n); return bump(t, s, b - .16 * n) }, sway = ground && k.steps > 1 ? (on(1) - on(0)) * (this.going ? .125 : .185) * big : 0 // onto the foot that stands, before the other one leaves
    const down = ground ? (k.dip * big * (bump(t, -.12 * T, .5 * T) * (t < .19 * T ? W(t, 0, .19 * T) : 1) + .45 * mid + calm * ((k.steps > 1 ? .6 * bump(t, near - .6, near + 1.5) : 0) + 2.1 * bump(t, end - 1.7, end + 1.7) - .15 * bump(t, end + 1.6, end + 4))) - (k.hop ? k.hop * bump(t, f[0][0], f[0][1]) * big : 0)) : 0
    const P = this.fk(q, h0), X = add(Z.x[I.hips], add(mul(this.dh, 1 - W(u, .05, .95)), [sway * w.s, -down * w.s, 0])), leanQ = qaxis(rot(ry(yH), [0, 0, 1]), -k.lean * .5 * mid)
    this.place(P, q, X, qnorm(qmul(leanQ, qmul(ry(yH), qmul(tilt, this.R0[I.hips])))))
    const cE = soft(-this.dy * (pC - pH), .62 + .10 * own) + after * 1.5, nE = soft(-this.dy * (pN - pC), .80) - after * 1.3
    for (const n of ['spine_01', 'spine_02', 'spine_03']) this.spin(P, q, I[n], qmul(ry(cE / 3), qaxis(rot(ry(yH + cE), [0, 0, 1]), -k.lean * .3 * mid)))
    this.spin(P, q, I.neck, ry(nE * .4)); this.spin(P, q, I.head, ry(nE * .6))
    const slow = soft(this.dy * (pC - W(u - 1.4 / T, .05, 1 - (.17 + .05 * own) * lead)) * k.drag, .5) * calm; if (Math.abs(slow) > .001) for (const n of ['upperarm_L', 'upperarm_R']) this.spin(P, q, I[n], ry(slow))
    const air = this.leg < 1 ? .2 * (1 - this.leg) * mid : 0; if (air) this.foot.forEach((F, i) => this.spin(P, q, F.th, qaxis(rot(ry(yH), [1, 0, 0]), i ? -air : air))) // in the air the knees keep clear of each other
    this.cross(P, q, W(u, 0, .3) * (1 - W(u, .8, 1)))
    // feet: they stand, turn on the ball, step, and the hips give when a leg is too short
    if (this.air !== o.air) { if (!o.air) this.land(o, Z); this.air = o.air } this.leg = clamp(this.leg + (o.air ? -1 : 1) * o.dt / 2.5, 0, 1)
    if (this.leg > 0) {
      const hip = P.x[I.hips], own = p => [(p[0] - o.x) * face / o.s - hip[0], (p[1] - o.y) / o.s - hip[1], p[2] / o.s - hip[2]]
      const A = this.foot.map((F, i) => { const G = this.g[i], [a, b, a2, b2] = this.steps[i], more = this.step2 && i === this.first, c = more ? .6 * way(t, a, b) + .4 * way(t, a2, b2) : way(t, a, b), wT = this.world(o, Z.x[F.to]), half = more && t >= b ? G.half ??= [0, 1, 2].map(n => mix(G.p[n], wT[n], .6)) : null, z2 = way(t, a2, b2), far = clamp(len(sub(G.p, wT)) / .25 + Math.abs(G.dy) / 2), p = [0, 1, 2].map(n => half ? mix(half[n], wT[n], z2) : mix(G.p[n], wT[n], c)), up = (bump(t, a, b) + (more ? .6 * bump(t, a2, b2) : 0)) * far
        if (!G.q) p[1] = mix(G.p[1], Math.min(G.p[1], wT[1]), W(t, 0, .22 * T)) // caught in the air: down first, then round
        if (c > 0 && !half) { if (!G.q) { G.q = own([G.p[0], p[1], G.p[2]]); G.y = yH } const to = this.world(o, add(hip, round(i, G.q, G.y, own(wT), yT, c, this.wide))); p[0] = to[0]; p[1] = to[1]; p[2] = to[2] } // round the hips, from where it left the floor to its new place
        p[1] += (k.lift + k.hop * .9) * up * w.s; const RF = qmul(Z.q[F.ft], qinv(this.R0[F.ft])), yF = yaw(RF), e = G.dy * (1 - W(t, a - G.pre, (more ? b2 : b) + G.post)), s = slerp(qmul(ry(-yF), RF), G.s, 1 - c), heel = .34 * bump(t, a - G.pre - .4, b + .2) * far
        return { up: clamp(up * 2), p, e, R: qnorm(qmul(ry(yF + e), qmul(qaxis([0, 0, 1], -heel), s))) } })
      A.forEach((f, i) => { f.ank = sub([(f.p[0] - o.x) * face / o.s, (f.p[1] - o.y) / o.s, f.p[2] / o.s], rot(f.R, this.foot[i].rel)); f.twist = .5 * (f.e - extra) + (this.going ? (i ? -.3 : .3) * mid : 0) })
      let drop = 0; if (!o.air) this.foot.forEach((F, i) => { const L = .996 * (len(sub(this.X0[F.th], this.X0[F.sh])) + len(sub(this.X0[F.sh], this.X0[F.ft]))), d = sub(P.x[F.th], A[i].ank), fl = d[0] * d[0] + d[2] * d[2]; drop = Math.max(drop, fl < L * L ? d[1] - Math.sqrt(L * L - fl) : 0) }); drop = Math.min(drop, .18 * w.s) * this.leg
      if (drop > 0) this.place(P, q, sub(P.x[I.hips], [0, drop, 0]), P.q[I.hips])
      this.foot.forEach((F, i) => { let { ank, R, twist } = A[i]; const G = this.leg * this.leg * (3 - 2 * this.leg), Rf = qmul(P.q[F.ft], qinv(this.R0[F.ft])); if (G < 1) { ank = add(mul(P.x[F.ft], 1 - G), mul(ank, G)); R = slerp(Rf, R, G) }
        this.limb(P, q, F, ank); const ax = unit(sub(P.x[F.ft], P.x[F.th])); if (ax[1] < 0) twist = -twist; this.spin(P, q, F.th, qaxis(ax, twist * G)); this.put(P, q, F.ft, qnorm(qmul(R, this.R0[F.ft]))) })
    }
    this.slot = this.slot0 * (1 - W(u, .15, .85)); for (const i of this.solo) B[i].position.set(...add(mul(this.rp[i], 1 - this.slot), mul(this.rp[this.m[i]], this.slot)))
    B.forEach((b, i) => b.quaternion.set(...q[i])); const a = this.par[I.hips]; B[I.hips].position.set(...rot(qinv(P.q[a]), sub(P.x[I.hips], P.x[a])))
  }
  cross(P, q, on) { // forearms that would run into each other: one goes over, one under
    if (on <= 0) return; const I = this.i, L = P.x[I.hand_L], R = P.x[I.hand_R], l = P.x[I.forearm_L], r = P.x[I.forearm_R]; let g = 9; for (let a = 0; a <= 4; a++) for (let b = 0; b <= 4; b++) g = Math.min(g, Math.hypot(mix(l[0], L[0], a / 4) - mix(r[0], R[0], b / 4), mix(l[2], L[2], a / 4) - mix(r[2], R[2], b / 4)))
    const w = 1 - S((g / this.size - .12) / .26); if (w <= 0) { this.over = 0; return } const v = (R[1] + r[1] - L[1] - l[1]) / 2; this.over ||= v < 0 ? -1 : 1; const h = Math.max(0, .27 * this.size * w - v * this.over) / 2 * on; if (h < .001) return
    for (const [n, s] of [['L', -this.over], ['R', this.over]]) { const d = sub(P.x[I['hand_' + n]], P.x[I['upperarm_' + n]]), f = Math.hypot(d[0], d[2]); this.spin(P, q, I['upperarm_' + n], qaxis(unit(cross(d, Y)), s * Math.min(.7, h / Math.max(.25, f)))) } }
  // where the two boots are in every frame of a walk, below the hips
  walk(name) { const C = this.bot.act[name]?.getClip(); return !C ? null : (this.walks ??= {})[name] ??= (() => { const U = new Map(C.tracks.map(t => [t.name, t.createInterpolant()])); return Array.from({ length: Math.round(C.duration * 60) }, (_, f) => { const P = this.fk(this.B.map((o, i) => { const t = U.get(o.name + '.quaternion'); return t ? [...t.evaluate(f / 60)] : this.rq[i] }), this.rp[this.i.hips]); return this.foot.map(F => P.x[F.to]) }) })() }
  // metres of ground that pass under the standing boot in one frame of a walk
  pace(name) { return (this.paces ??= {})[name] ??= (() => { const w = this.walk(name), l = []; if (!w) return .03; w.forEach((a, f) => { const b = w[(f + 1) % w.length], i = a[0][1] + b[0][1] < a[1][1] + b[1][1] ? 0 : 1; l.push(Math.abs(b[i][0] - a[i][0])) }); l.sort((a, b) => a - b); return Math.max(.012, l[l.length >> 1]) })() }
  // Call it before the clip is chosen. True: the robot turns now, so the clips must change without a blend, the turn leads over by itself.
  // The walk after a turn may go on at any frame, with either foot first and more or less wide a step. Tried out on two stick legs: the way on which they keep clear of each other.
  stride(d, b) {
    const face = b.face < 0 ? -1 : 1; if (!this.face || face === this.face) return false; this.order = -1; this.wide = 0; this.going = this.quickStep = false
    const v = b.vx * face, name = v > 0 ? 'walk_f' : 'walk_b', C = this.bot.act[name]?.getClip(), size = this.size, I = this.i, k = this.k, T = k.time; if (b.act !== 1 || !C) return true
    const walk = this.walk(name)
    const P = this.fk(this.B.map(o => o.quaternion.toArray()), this.B[I.hips].position.toArray()), now = this.foot.map((_, i) => { const p = P.x[this.foot[1 - i].to]; return [-p[0], p[1], p[2]] }), N = walk.length, both = k.steps === 1
    const yawAt = q => -PI * (1 - W(q / T, .06 + .05 * k.lead, 1)), floor = this.X0[this.foot[0].to][1], tall = this.X0[this.foot[0].th][1]; let best = -1e9; this.going = true
    for (let one = 0; one < 2; one++) for (let f = 0; f < N; f++) for (const w of [0, .16, .32]) for (const quick of both ? [false] : [false, true]) { const times = (both ? [[.14, .86], [.18, .92]] : quick ? SWITCH : [[.04, .54], [.46, .98]]).map(x => [x[0] * T, x[1] * T]); let close = 9, air = 0, far = 0
      for (let q = .5; q < T + 1; q += .5) { const yq = yawAt(q), z = walk[(f + Math.round(q)) % N], foot = [], heel = [], knee = []
        for (let i = 0; i < 2; i++) { const g = times[i === one ? 0 : 1], c = way(q, g[0], g[1]), a = [now[i][0] - v * Math.min(q, g[0]), mix(now[i][1], Math.min(now[i][1], floor), W(q, 0, .22 * T)), now[i][2]], p = foot[i] = c > 0 ? round(i, a, yawAt(g[0]), z[i], 0, c, w * size) : a; p[1] += k.lift * size * bump(q, g[0], g[1])
          if (q >= g[1] && q < g[1] + .5) { air += Math.max(0, z[i][1] - floor); far += len(sub(a, z[i])) }
          const turned = -PI * (1 - W(q, i === one ? 0 : g[0] * .5, g[1])), hip = rot(ry(yq), [0, 0, (i ? .1 : -.1) * size]); hip[1] = tall * .92; heel[i] = sub(p, rot(ry(turned), this.foot[i].rel)); knee[i] = add(mul(add(hip, heel[i]), .5), rot(ry(mix(yq, turned, .5)), [.2 * size, 0, 0])) }
        close = Math.min(close, apart(knee[0], heel[0], knee[1], heel[1]), apart(foot[0], heel[0], foot[1], heel[1]), apart(knee[0], heel[0], foot[1], heel[1]), apart(foot[0], heel[0], knee[1], heel[1])) }
      const s = 4 * Math.min(close, .24 * size) - 2 * air - .1 * far - .2 * w * size - (quick ? .25 * size : 0); if (s > best) { best = s; this.quickStep = quick; d.idle = f; this.order = one; this.wide = w * size } }
    return true
  }
  world(o, x) { return [o.x + (o.face < 0 ? -1 : 1) * o.s * x[0], o.y + o.s * x[1], o.s * x[2]] }
  place(P, q, x, r) { const h = this.i.hips; P.x[h] = x; this.put(P, q, h, r) }
  limb(P, q, F, to) { // two bones to a target, in the plane they are in
    const a = P.x[F.th], u0 = sub(P.x[F.sh], a), v0 = sub(P.x[F.ft], P.x[F.sh]), l1 = len(u0), l2 = len(v0), d = sub(to, a), far = clamp(len(d), Math.abs(l1 - l2) * 1.02 + .01, (l1 + l2) * .9985), u = mul(u0, 1 / l1), v = mul(v0, 1 / l2); let n = cross(u, v); const s = len(n); n = s > .05 ? mul(n, 1 / s) : unit(rot(P.q[F.sh], [-1, 0, 0]))
    this.spin(P, q, F.sh, qaxis(n, Math.acos(clamp((far * far - l1 * l1 - l2 * l2) / (2 * l1 * l2), -1, 1)) - Math.atan2(dot(cross(u, v), n), dot(u, v)))); this.spin(P, q, F.th, between(unit(sub(P.x[F.ft], a)), unit(d)))
  }
  flip(L) { // the same picture under the other reflection: names change sides, the body is turned by half a circle
    const q = this.rq.map((r, i) => { const m = this.m[i]; return qmul(r, ml(qmul(qinv(this.rq[m]), L.q[m]))) }), P = this.fk(L.q, L.h), h = this.i.hips, R = qmul(HALF, mz(qmul(P.q[h], qinv(this.R0[h])))), foot = this.foot.map((_, i) => { const F = this.foot[1 - i]; return { p: this.world(L, P.x[F.to]), R: qmul(HALF, mz(qmul(P.q[F.ft], qinv(this.R0[F.ft])))) } })
    return { q, R, x: [-P.x[h][0], P.x[h][1], P.x[h][2]], foot }
  }
  begin(o) { const A = this.flip(this.last), L = this.prev && this.prev.face === this.last.face ? this.flip(this.prev) : A; this.A = A; this.on = true; this.t = 0; this.rate = 1; this.calm = 1; this.hurry = false; this.off = null; this.over = 0; this.quick = o.quick || 1; this.slot0 = 1 - this.slot; const dt = Math.max(.2, this.last.dt)
    this.vel = A.q.map((q, i) => most(mul(qlog(qmul(q, qinv(L.q[i]))), 1 / dt), .25)); this.vy = clamp(wrap(yaw(A.R) - yaw(L.R)) / dt, -.5, .5); this.vx = clamp((o.x - this.last.x) / dt, -.2, .2); this.air = o.air; this.leg = o.air ? 0 : 1 }
  measure(o, Z, q0) { // from the old picture to the new stance
    const A = this.A, I = this.i, k = this.k, RT = qmul(Z.q[I.hips], qinv(this.R0[I.hips])), y0 = yaw(A.R); this.dy = back(y0 - yaw(RT)); this.s0 = qmul(ry(-y0), A.R); this.dh = sub(A.x, Z.x[I.hips]); this.off = A.q.map((q, i) => i === I.hips ? [0, 0, 0] : qlog(qmul(this.solo.includes(i) ? qmul(this.rq[i], ml(qmul(qinv(this.rq[i]), this.last.q[i]))) : q, qinv(q0[i])))); this.vel[I.hips] = [0, 0, 0]
    this.big = clamp(Math.abs(this.dy) / 2); this.T = k.time * this.quick * mix(.45, 1, this.big); this.w = { s: this.size }; this.plan(o, Z, A.foot, 0) }
  plan(o, Z, from, t) { // when each foot goes, from where it is drawn now
    this.from = t; const T = this.T, k = this.k, L = Math.max(T - t, 2.5), at = (a, b) => [t + a * L, t + b * L]; this.step2 = k.steps === 3 && !this.going; this.steps = k.steps === 1 ? [at(.14, .86), at(.18, .92)] : this.quickStep ? SWITCH.map(x => at(...x)) : this.step2 ? [[...at(.02, .38), ...at(.66, .98)], at(.32, .72)] : this.going ? [at(.04, .54), at(.46, .98)] : STEPS.map(x => at(...x))
    // the front foot opens the turn, unless it would come down on the other one, as in a walk backwards: then the rear foot goes first
    const to = this.foot.map(F => this.world(o, Z.x[F.to])), go = clamp(this.vx * L * .5, -.4, .4), apart = i => Math.hypot(to[i][0] + go - from[1 - i].p[0], to[i][2] - from[1 - i].p[2]); this.first = apart(0) < .32 * this.size && apart(1) > apart(0) ? 1 : 0; if (this.order >= 0) this.first = this.order; this.order = -1; if (this.first) this.steps.reverse()
    this.g = from.map((f, i) => { const F = this.foot[i], RF = qmul(Z.q[F.ft], qinv(this.R0[F.ft])), y = yaw(f.R); return { p: f.p, s: qmul(ry(-y), f.R), dy: back(y - yaw(RF)), pre: (this.steps[i][0] - t) * (i === this.first ? 1 : .5), post: i === this.first ? .1 * L : .2 } }) }
  land(o, Z) { const L = this.last, P = this.fk(L.q, L.h); this.plan(o, Z, this.foot.map(F => ({ p: this.world(L, P.x[F.to]), R: qmul(P.q[F.ft], qinv(this.R0[F.ft])) })), this.t) }
}
