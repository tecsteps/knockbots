// How the small one goes from the floor into the hands of each fighter and out of them again. The rules know one way for all; here it follows the picture:
// up to the release it is where hands (soles, palm, back) are, from there on it falls in one line to the spot and the tick the rules have for it.
import { clamp, mix, smooth, add, sub, mul, dot, unit, cross, vmix, rot, qmul, qinv, qaxis, slerp, D } from './num.js'

const HANDS = /^(hand|forearm|index|middle|ring|pinky|thumb)/, Y = [0, 1, 0], flat = v => { const l = Math.hypot(v[0], v[2]); return l > 1e-4 ? [v[0] / l, 0, v[2] / l] : [1, 0, 0] }
const key = (K, f) => { let i = K.findIndex(k => k[0] > f); if (i < 0) return K.at(-1)[1]; if (!i) return K[0][1]; const [a, b] = [K[i - 1], K[i]]; return mix(a[1], b[1], smooth((f - a[0]) / (b[0] - a[0]))) }
// a body from two directions: where its head points and where its face looks
const frame = (up, face) => { const u = unit(up), f = unit(sub(face, mul(u, dot(face, u)))), r = cross(f, u), m = [f, u, r]; const t = m[0][0] + m[1][1] + m[2][2]; let q; if (t > 0) { const s = Math.sqrt(t + 1) * 2; q = [(m[1][2] - m[2][1]) / s, (m[2][0] - m[0][2]) / s, (m[0][1] - m[1][0]) / s, s / 4] } else { const i = m[1][1] > m[0][0] ? (m[2][2] > m[1][1] ? 2 : 1) : m[2][2] > m[0][0] ? 2 : 0, j = (i + 1) % 3, k = (i + 2) % 3, s = Math.sqrt(m[i][i] - m[j][j] - m[k][k] + 1) * 2; q = [0, 0, 0, 0]; q[i] = s / 4; q[j] = (m[i][j] + m[j][i]) / s; q[k] = (m[i][k] + m[k][i]) / s; q[3] = (m[j][k] - m[k][j]) / s } return q }

// free: the frame of the clip in which he lets go. lift: between these frames it leaves the floor for the hands. tilt: degrees its head leans away from the big one (0 upright, 90 on its back)
const OVER = { hold: 'over', free: 17.4, lift: [1.2, 8], bend: [1, 5], tilt: [[0, 0], [6, 4], [12, 4], [15, 42], [17.4, 84]], at: .04, palm: .15 } // palm: how thick a hand is
const BACK = { hold: 'back', free: 16, let: 15.2, lift: [2.5, 9.5], bend: [2, 6], up: .22, tilt: [[0, 0], [4, -6], [9, -58], [12, -84], [16, -104], [20, -112], [24, -92]], roll: [[15, 0], [23, 180]], turn: [[6, 25], [10, 52], [13, 88], [16, 128]], r: .42 }
const STYLE = {
  volt: OVER, titan: OVER, brass: OVER, ronin: BACK, viper: BACK, frost: { ...BACK, palm: .09 }, onyx: { ...BACK, palm: .11 },
  halo: { hold: 'sides', free: 16, lift: [2.6, 6.5], bend: [1, 5], tilt: [[0, 0], [4, 6], [8, 12], [14, 14], [16, 16]], out: .12, y: -.16, at: .08 },
  echo: { hold: 'soles', free: 14, let: 6, lift: [3, 8], bend: [3, 6], up: 1.7, lean: .27, tilt: [[0, 0], [3, -12], [8, -88], [11, -96], [13.5, -84], [17, -82], [21, -96], [24, -92]], roll: [[13.5, 0], [24, 180]], at: .1 },
  anubis: { hold: 'palm', free: 16.4, lift: [1.8, 9.5], up: .1, tilt: [[0, 0], [3, 6], [9, 78], [12, 90], [24, 92]], yaw: [[4, 0], [17.4, 170], [24, 180]] },
}
export class Carrier {
  constructor(room) { this.room = room; this.end() }
  get style() { return STYLE[this.room.id] }
  end() { this.on = false; this.lead = this.late = 0; this.from = this.was = this.rel = null; this.push = 0; this.f = 0; this.deep = undefined }
  // The rules stand still for seven ticks when he has got hold of it, and for five at the slam. In the first he already sinks under the load: the clip runs on slowly and is caught up later
  time(f, dt, stop) { if (!this.style) return f; if (f < 1 && !stop && !this.on) this.lead = 0; if (stop && f < 2) this.lead = Math.min(2.3, this.lead + dt * 30 * .36); if (stop && f >= 24 && f < 26) this.late = Math.min(1.2, this.late + dt * 30 * .25); if (f < 23) this.late = 0
    const g = this.room.g[52], turned = this.room.me.face !== g; if (f > 10 && f < 14) f = turned ? Math.max(12, 12 + (f - 11) * 2 / 3) : Math.min(f, 11) // at 12 the picture is mirrored: never between the two
    return this.f = f + this.lead * (1 - smooth(f / 10)) + this.late * (1 - smooth((f - 25) / 8)) }
  // 0 to 1: how far the two are off the floor, for the camera, which goes up with them and gets no wider
  get high() { const T = this.room.toy, want = this.on && this.room.grip && T ? smooth((T.b.chest.p[1] - .9) / .7) : 0; return this.up_ = mix(this.up_ || 0, want, .12) }
  joint(n) { return this.room.bot.bones[n].getWorldPosition(R3(this.room)).toArray() }
  hands() { return mul(add(this.joint('hand_L'), this.joint('hand_R')), .5) }
  // on both soles: as far off them as its belly is thick
  soles(d, T, dt) { const a = this.joint('toe_L'), b = this.joint('toe_R'), m = mul(add(a, b), .5), t = key(this.style.tilt, this.f) * D, n = [Math.cos(t) * -d, -Math.sin(t), 0]; if (this.f > 2.5) this.deep = clamp((this.deep ?? .3) + (.065 - (this.gap(a, T) + this.gap(b, T)) / 2) * .5, .12, .5); return add(add(m, mul(n, this.deep ?? .3)), mul([-d * Math.sin(t), Math.cos(t), 0], .14 * smooth((this.f - 3) / 4))) } // under its belly, not under its chin
  // over the open palm, which is the higher one of the two
  palm() { const a = this.joint('hand_L'), b = this.joint('hand_R'), p = a[1] > b[1] ? a : b; return add(p, [0, .38, 0]) }
  // the way his chest looks, also with the arms straight up
  front(d) { const l = flat(sub(this.joint('upperarm_L'), this.joint('upperarm_R'))), n = [-l[2], 0, l[0]], w = this.f < .5 || !this.out ? [-d, 0, 0] : this.out; return dot(n, w) < 0 ? mul(n, -1) : n }
  // between both hands; over his head it sits on them
  over(h, sh, a) { const u = smooth((h[1] - sh[1]) / .45); return add(add(h, mul(a, mix(.2, .04, u) + this.push * (1 - u))), [0, mix(-.12, .13, u) + this.push * u, 0]) }
  // from behind him over the shoulders to the front, belly on his back
  back(sh, a) { const v = key(this.style.turn, this.f) * D, r = this.style.r + this.push; return add(sh, add(mul(a, Math.cos(v) * r), [0, Math.sin(v) * r, 0])) }
  // distance of a point to the metal of its trunk
  gap(p, T) { let d = 9; const Q = [0, 0, 0]; for (const n of ['chest', 'pelvis']) { const b = T.b[n]; for (const l of [b.balls, b.hull]) for (const c of l) { b.at(c, Q); d = Math.min(d, Math.hypot(p[0] - Q[0], p[1] - Q[1], p[2] - Q[2]) - c[3]) } } return d }
  hold(dt) { // called instead of the shared way; false: this fighter uses that one
    const S = this.style, R = this.room, T = R.toy; if (!S) return false; const f = this.f, d = -R.g[52], c = T.b.chest; if (!this.on) { this.on = true; this.from = [...c.p]; this.q0 = [...c.q] }
    const h = this.hands(), sh = mul(add(this.joint('upperarm_L'), this.joint('upperarm_R')), .5), a = this.out = S.hold === 'soles' || S.hold === 'back' ? [-d, 0, 0] : S.hold === 'over' ? this.front(d) : S.hold === 'palm' ? rot(qaxis(Y, key(S.yaw, f) * D * (d > 0 ? 1 : -1)), [-d, 0, 0]) : flat(sub(h, sh)); let P, q
    const t = R.touch_.find(T); if (t && (S.hold === 'sides' || S.hold === 'over' || S.hold === 'back') && f > (S.hold === 'sides' ? 3 : 1.5) && f < S.free && !HANDS.test(t.by)) this.push = Math.min(S.hold === 'sides' ? .25 : .34, this.push + Math.max(0, t.d - .015) * (S.hold === 'sides' ? .5 : .85))
    const at = S.hold === 'soles' ? this.soles(d, T, dt) : S.hold === 'palm' ? this.palm() : S.hold === 'back' ? this.back(sh, a) : S.hold === 'over' ? this.over(h, sh, a) : add(add(h, mul(a, S.out + this.push)), [0, S.y, 0]), tilt = key(S.tilt, f) * D, spun = q => S.roll ? qmul(q, qaxis(Y, key(S.roll, f) * D)) : q, up = v => add(mul(Y, Math.cos(v)), mul(a, Math.sin(v))), face = v => add(mul(Y, Math.sin(v)), mul(a, -Math.cos(v)))
    if (f < S.free) { const u = smooth((f - S.lift[0]) / (S.lift[1] - S.lift[0])); P = vmix(this.from, at, u); if (S.hold === 'palm') P = add(P, mul(a, .3 * Math.sin(Math.PI * u) ** 2)); /* round the hand, not through it */ q = slerp(this.q0, frame(up(tilt), face(tilt)), smooth(f / 4)); this.v = this.was && dt > 0 ? vmix(this.v || [0, 0, 0], mul(sub(P, this.was), 1 / dt), .5) : [0, 0, 0]; this.was = P; this.rel = null }
    else { // let go: one arc to the spot of the rules, on their tick
      if (!this.rel) this.rel = { p: this.was || at, v: this.v || [0, 0, 0], a, t: tilt, f }
      const r = this.rel, n = 24 - r.f, s = clamp((f - r.f) / n), to = [R.g[51] + d * .12, .2, 0], vy = S.up ?? clamp(r.v[1] / 30 * n, -.2, .5), g = r.p[1] + vy - to[1], e = s * (1.15 - .15 * s); P = [mix(r.p[0], to[0], e), r.p[1] + vy * s - g * s * s, mix(r.p[2], 0, e)]
      const w = smooth(s * 1.3), A = S.roll ? r.a : unit(vmix(r.a, [d, 0, 0], w)), v = S.roll ? tilt : mix(r.t, 114 * D, smooth(s * .5) * 2), U = add(mul(Y, Math.cos(v)), mul(A, Math.sin(v))); q = frame(U, add(mul(Y, Math.sin(v)), mul(A, -Math.cos(v)))); q = spun(q); this.v = this.was && dt > 0 ? mul(sub(P, this.was), 1 / dt) : this.v; this.was = P }
    if (S.hold === 'soles' && f < S.free) { const g = Math.min(this.gap(this.joint('toe_L'), T), this.gap(this.joint('toe_R'), T)); this.push = f > 1.5 && f < 9 && g < .05 ? Math.min(.3, this.push + (.05 - g) * .7) : this.push * .88; P = add(P, mul(a, this.push)) } // the boots push it away before they carry it
    if (S.hold === 'palm' && f < S.free && dt > 0 && (this.grain = (this.grain || 0) + dt) > (R.calm() ? .16 : .035)) { this.grain = 0; R.fx.rise(P[0], Math.max(.03, P[1] - (f < 5 ? 1 : .55)), P[2]) } // what lies around him goes up as well: nobody touches him
    T.hang(add(P, mul(this.v.map(x => clamp(x, -14, 14)), .03)), q); return true }
  // after it has moved: both hands go to its metal, the back bends as far as they need
  grab() {
    const S = this.style, R = this.room, T = R.toy; if (!S || !this.on || !T) return; if (S.hold === 'soles') this.feet(T); if (S.hold === 'palm') return; const f = this.f, w = (1 - smooth((f - (S.let ?? S.free) + .3) / 1.6)); if (w < .01) return
    const M = R.mate, c = T.b.chest, bend = this.from ? 1 - smooth((f - S.bend[0]) / (S.bend[1] - S.bend[0])) : 0, low = this.hands()[1] - c.p[1]; if (bend > .01 && low > .1) { for (const n of ['spine_01', 'spine_02', 'spine_03']) M.spin(n, qaxis([0, 0, 1], -(S.lean ?? .2) * bend)) }
    const side = cross(this.out, Y); for (const s of 'LR') { const p = this.joint('hand_' + s), k = Math.sign(dot(sub(p, c.p), side)) || 1, ax = rot(c.q, [0, 0, 1]), e = S.hold === 'back' ? unit(sub(p, c.p)) : mul(ax, Math.sign(dot(ax, side)) * k); if (S.hold === 'back' && Math.hypot(...sub(p, c.p)) < .1) continue; let g = add(add(c.p, rot(c.q, [0, S.at ?? -.02, 0])), mul(e, .5)); for (let i = 0; i < 6; i++) g = sub(g, mul(e, this.gap(g, T) - (S.palm ?? .055))); M.hand(s, this.local(g), w, 9) }
    R.bot.root.updateMatrixWorld(true) }
  feet(T) { // both soles on its metal, each leg as far as it is short of it or too deep
    const S = this.style, f = this.f, w = smooth((f - 2.6) / 1.4) * (1 - smooth((f - S.free + .2) / 1.4)), M = this.room.mate; if (w < .01) return
    for (const s of 'LR') { const p = this.joint('toe_' + s), c = T.b.chest.p, n = unit(sub(vmix(c, T.b.pelvis.p, .45), p)); let g = p; for (let i = 0; i < 5; i++) g = add(g, mul(n, this.gap(g, T) - .06)); M.hand(s, this.local(g), w, 7, ['toe_', 'shin_', 'thigh_']) }
    this.room.bot.root.updateMatrixWorld(true) }
  local(p) { const v = R3(this.room); v.set(...p); this.room.bot.root.worldToLocal(v); return [v.x, v.y, v.z] }
}
const R3 = r => r.v3 ??= r.bot.root.position.clone()
export { STYLE as THROWS }
