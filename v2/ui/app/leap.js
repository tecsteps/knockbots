// Jump and landing. The engine is off the floor within one tick and stands still the moment it touches it. The flight clips (jump, jump_f, jump_b: frame = tick of a
// standard jump, 37 = touch-down) hold the dip and the push; this module stretches them over every other jump, keeps the boots where they stood while the legs push,
// and lays the landing over whatever comes after it: walk, guard, duck, or the first ticks of a strike. Same rules and numbers as v2/engine/src/anim/director.cpp.
// Times in engine ticks. Every picture: next(); clip choice (air, down); turn.keep(); turn.undo(); undo(); bot.pose(); step(); turn.step(); sway()
import { smooth, clamp, mix, wrap, add, sub, mul, rot, qmul, qinv, qnorm, slerp, Q0, Spring } from './dojo/num.js'
export const LEAP = {
  gravity: .0085, flight: 37, land: 18, second: .115, // the second boot is this high when the first one touches
  hold: 3.4, free: 8, // boots stay where they stood, then come under him
  level: [4.4, 12], // how long the picture is lifted to the floor when a jump is drawn lower or higher than the standard one
  low: 26, // a jump of fewer ticks is a hop: no time to tuck the legs, from the push straight to the reach
  cut: 6, // ticks to lead over from the last picture
  // how much of the landing shows in hips and trunk, neck, arms, and how long: over other movements
  over: { 1: [1, .7, .35, 13], 3: [.4, .6, .5, 14], 4: [1, .55, .12, 16], hit: [.9, .7, 0, 9] },
}
const L = LEAP, S = x => { x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10) }, W = (t, a, b) => S((t - a) / Math.max(.01, b - a))
const RISE = (() => { const o = [0]; let y = 0, v = .15; while (o.length < L.flight) { y += v; v -= L.gravity; o.push(y) } o.push(0); return o })(), rise = f => { f = clamp(f, 0, L.flight); const i = Math.min(L.flight - 1, Math.floor(f)); return mix(RISE[i], RISE[i + 1], f - i) }
const START = { 5: 5, 6: 12, 7: 7, 8: 5, 9: 13, 15: 9, 16: 10, 27: 17, 28: 12, 29: 14 }
const qlog = q => { const s = q[3] < 0 ? -1 : 1, l = Math.hypot(q[0], q[1], q[2]), k = l < 1e-7 ? 2 * s : 2 * s * Math.atan2(l, q[3] * s) / l; return [q[0] * k, q[1] * k, q[2] * k] }, qexp = v => { const a = Math.hypot(...v), k = a < 1e-7 ? .5 : Math.sin(a / 2) / a; return [v[0] * k, v[1] * k, v[2] * k, Math.cos(a / 2)] }
const PART = n => /^(thigh|shin|foot|toe|kneecap)/.test(n) ? -1 : /^(neck|head|jaw)/.test(n) ? 1 : /^(hips|spine)/.test(n) ? 0 : /^x_/.test(n) ? -2 : 2
const over = (e, n) => { const u = e / n, m = L.flight - 10; return 5 + Math.sqrt(m / n) * n * u * (1 - u) * (1 - 2 * u) + (L.flight - 10) * u * u * (3 - 2 * u) } // a shorter or longer jump: the push and the reach at their own pace, the way between them stretched
const ticks = (y, v) => { const u = v + L.gravity / 2; return Math.max(1, Math.ceil((u + Math.sqrt(Math.max(0, u * u + 2 * L.gravity * y))) / L.gravity - 1e-3)) } // whole ticks until the floor

export class Leap {
  constructor(bot, turn) { this.bot = bot; this.turn = turn; this.part = turn.B.map(o => PART(o.name)); this.ok = !!(bot.act.jump && bot.act.land_f && bot.act.land_b); this.ant = turn.B.flatMap((o, i) => /^x_antenna_[LR]$/.test(o.name) ? [{ o, i, a: new Spring(0, 4.6, .13), b: new Spring(0, 4.6, .13) }] : []); this.reset() }
  reset() { this.vy = 0; this.was = 0; this.T = L.flight; this.f = 0; this.mid = true; this.L = null; this.fix = this.back = 0; this.grab = 0; this.off = null; this.t = 0; this.kept = null; this.feet = null; this.act = -1; this.vx = 0; for (const a of this.ant) { a.a.x = a.a.v = a.b.x = a.b.v = 0; a.p = null } }
  // dt in ticks, b: the engine's state now. Before the clip is chosen
  next(b, dt) { this.dt = dt; if (this.L) { this.L.t += dt; if (this.L.t >= this.L.n + 1) this.L = null } this.t += dt
    const up = b.y > 0 || b.vy > 0; if (up) this.vx = b.vx * b.face; else if (this.up && [2, 10, 26].includes(this.last)) { const hard = this.last !== 2 && b.act === 0 && b.dur > 6; this.L = { t: Math.max(0, dt * .5), c: hard ? 'land_hard' : 'land' + this.side(), n: hard ? 14 : L.land, first: hard ? 9 : this.last === 2 ? 4 : 7 }; this.fix = 0 }
    if (up && !this.up && b.act !== 2 && b.act !== 10 && b.act !== 26) this.L = null; this.up = up; this.last = b.act }
  side() { return this.vx > .012 ? '_f' : this.vx < -.012 ? '_b' : '' }
  // the picture may lead over by itself, unless a turn is doing that
  lead(n, face) { const k = this.turn.last; if (this.turn.on || !k || k.face !== face) return false; this.grab = n; return true }
  // clip, frame, blend for a robot in the air
  air(b, al, fresh) { const n = ticks(b.y, b.vy); let bl = 6
    if (fresh || b.vy > this.vy + .01) { this.mid = b.y > 0; this.T = this.mid ? Math.max(L.flight, n + 6) : n; if (fresh) bl = this.lead(this.mid ? 6 : L.cut, b.face || 1) ? 0 : 5; if (!this.mid) { this.fix = 0; this.feet = null; this.L = null } }
    this.vy = b.vy; const left = Math.max(0, n - al), e = this.T - left; const low = this.low = !this.mid && this.T < L.low, half = this.T / 2, was = this.f; this.e = e; this.f = e < 5 ? e : left < 5 ? L.flight - left : low ? (e < half ? 5 : 29.5) + 2.5 * (e < half ? e - 5 : e - half) / Math.max(.5, half - 5) : over(e - 5, Math.max(1, this.T - 10)); if (low && !fresh && was < 15 && this.f > 15) bl = this.lead(6, b.face || 1) ? 0 : 5; return ['jump' + this.side(), this.f, bl] }
  // clip and frame for a robot on the floor, or null: the landing itself, or a clean start for the clip it is laid over
  down(b, idle) { const D = this.L; if (!D) { this.act = b.act; return null } const change = this.act !== b.act || D.fresh === undefined; D.fresh = false; this.act = b.act
    if (b.act === 0) { const bl = change ? this.lead(D.t < 1 ? D.first : 5, b.face || 1) ? 0 : 4 : null; return idle ? [D.c, D.t, bl ?? 0, change] : null }
    if (change) return [null, 0, this.lead(START[b.act] ? Math.min(4, START[b.act] - 1) : 7, b.face || 1) ? 0 : 4]; return null }
  undo() { const k = this.kept; if (!k) return; const T = this.turn; T.B.forEach((o, i) => o.quaternion.fromArray(k.q[i])); T.B[T.i.hips].position.fromArray(k.h); this.kept = null }
  clip(name, f) { const T = this.turn, C = this.bot.act[name]?.getClip(); if (!C) return null; const U = (this.tracks ??= {})[name] ??= (() => { const m = new Map(C.tracks.map(t => [t.name, t.createInterpolant()])); return { q: T.B.map(o => m.get(o.name + '.quaternion')), h: m.get('hips.position'), n: C.duration } })(); const t = Math.min(U.n, Math.max(0, f / 60)); return { q: T.B.map((o, i) => U.q[i] ? [...U.q[i].evaluate(t)] : T.rq[i]), h: U.h ? [...U.h.evaluate(t)] : T.rp[T.i.hips] } }
  // o: x, y, face, s (size), dt in ticks, act, frame, turns: a turn begins with this picture
  step(o) {
    const T = this.turn, I = T.i, B = T.B, D = this.L, dt = o.dt; if (o.turns) this.grab = 0, this.off = null, this.feet = null
    if (o.act === 2 && !this.mid) this.fix = (rise(this.f) - o.y / o.s) * (1 - (this.low ? W(this.e, 3.7, this.T / 2) : W(this.f, ...L.level))), this.from = this.fix, this.back = 0; else if (this.fix) this.fix = this.from * (1 - smooth((this.back += dt) / 4.4)) // a strike out of the push: back on the root before it lands
    let w = [0, 0, 0]; if (D && o.act !== 0) { const c = L.over[o.act] || (START[o.act] ? L.over.hit : null); if (c) { const k = START[o.act] ? 1 - W(o.frame, 0, START[o.act] * .85) : 1 - W(D.t, 0, c[3]); w = c.slice(0, 3).map(v => v * k) } }
    const land = w[0] > .001 || w[1] > .001, takeoff = o.act === 2 && !this.mid && this.f < L.free; if (this.off && this.t >= this.off.n) this.off = null
    if (!land && !this.grab && !this.off && !takeoff && Math.abs(this.fix) < 1e-4) return
    const q0 = B.map(b => b.quaternion.toArray()), h0 = B[I.hips].position.toArray(), q = q0.map(a => [...a]); let h = [...h0]; this.kept = { q: q0, h: h0 }
    const up = rot(qinv((T.base ??= T.root())[0]), [0, 1, 0]); if (this.fix) h = add(h, mul(up, this.fix))
    const A = T.fk(q, h), face = o.face, foot = T.foot.map(F => ({ p: A.x[F.to], r: A.q[F.ft] }))
    if (land) { const a = this.clip(D.c, D.t), z = this.clip(D.c, D.n), body = w[0]; h = add(h, mul(sub(a.h, z.h), body)); q.forEach((v, i) => { const p = this.part[i]; if (p >= 0 && w[p] > .001) q[i] = qmul(v, slerp(Q0, qmul(qinv(z.q[i]), a.q[i]), w[p])) }); const late = L.second * body * (1 - W(D.t, .2, 1.9)); if (late > 0) { const f = foot[D.c === 'land_b' ? 0 : 1]; f.p = add(f.p, [0, late, 0]) } }
    if (this.grab && T.last) { const k = T.last, P = T.fk(k.q, k.h); this.off = { n: this.grab, q: q.map((v, i) => this.part[i] < 0 ? null : qlog(qmul(k.q[i], qinv(v)))), h: sub(k.h, h), f: T.foot.map((F, i) => ({ p: sub(P.x[F.to], foot[i].p), r: qlog(qmul(P.q[F.ft], qinv(foot[i].r))) })) }
      this.off.h = add(this.off.h, mul(up, (k.y - o.y) / o.s)); for (const f of this.off.f) f.p[1] += (k.y - o.y) / o.s; if (takeoff) this.feet = T.foot.map(F => T.world({ ...k, s: Math.abs(k.s) }, P.x[F.to])); this.t = dt; this.grab = 0 }
    if (this.off) { const c = 1 - S(this.t / this.off.n); this.off.q.forEach((v, i) => { if (v) q[i] = qmul(qexp(mul(v, c)), q[i]) }); h = add(h, mul(this.off.h, c)); foot.forEach((f, i) => { const e = this.off.f[i]; f.p = this.feet ? add(f.p, [0, e.p[1] * (1 - S(this.t / 2)), 0]) : add(f.p, mul(e.p, c)); f.r = qnorm(qmul(qexp(mul(e.r, c)), f.r)) }) }
    if (this.feet) { if (!takeoff) this.feet = null; else foot.forEach((f, i) => { const H = this.feet[i]; if (this.f < L.hold || !H.d) H.d = [(H[0] - o.x) * face / o.s - f.p[0], 0, H[2] / o.s - f.p[2]]; f.p = add(f.p, mul(H.d, 1 - W(this.f, L.hold, L.free))) }) }
    const P = T.fk(q.map(qnorm), h), Q = q.map(qnorm); T.foot.forEach((F, i) => { const f = foot[i], R = qmul(f.r, qinv(T.R0[F.ft])); T.limb(P, Q, F, sub(f.p, rot(R, F.rel))); T.put(P, Q, F.ft, f.r) })
    B.forEach((b, i) => b.quaternion.set(...Q[i])); B[I.hips].position.set(...h)
  }
  still() { for (const a of this.ant) { a.o.swung = false; if (a.q) { a.o.quaternion.fromArray(a.q); a.q = null } } }
  // the antennas are whips: they stay behind when the shoulders move and ring after a stop. dt in seconds; the robot's matrices are up to date
  sway(o, dt, V) { const f = o.face; for (const a of this.ant) { a.o.swung = true; const m = a.o.parent.matrixWorld.elements, l = a.o.position, h = .5, x = l.x, y = l.y + h, z = l.z, p = [m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14]]
      if (!a.p || a.f !== f || !dt) { if (!a.p || a.f !== f) a.v = null; a.p = p; a.f = f } else { const v = mul(sub(p, a.p), 1 / dt), d = a.v ? sub(v, a.v) : [0, 0, 0], ax = c => { const e = [m[c], m[c + 1], m[c + 2]], n = Math.hypot(...e) || 1; return (d[0] * e[0] + d[1] * e[1] + d[2] * e[2]) / n }; a.p = p; a.v = v; const sx = ax(0), sz = ax(8); a.a.v += clamp(-sz * 1.5, -5, 5); a.b.v += clamp(sx * 1.5, -5, 5) }
      if (dt) { a.a.step(0, dt); a.b.step(0, dt) } const s = v => .42 * Math.tanh(v / .42), k = a.o.quaternion.toArray(); a.q = k; a.o.quaternion.set(...qnorm(qmul(k, qexp([s(a.a.x), 0, s(a.b.x)])))) } }
}
