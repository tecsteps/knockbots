// A robot that can be led by a few numbers, laid over whatever clip he plays: chest, head, eyes, two hands, two feet and his own small parts. The numbers are goals; springs carry the body there, so any gesture
// may break off into any other at any moment. Works for a Bot of ../stage.js (big) and for the small robots of strip.js. Bones and joint limits: ../alive/rig.js.
import { Rig, SIDE } from '../alive/rig.js'
import { D, TAU, clamp, add, sub, mul, unit, Q0, qmul, qinv, rot, qaxis, slerp, ypr } from '../alive/math.js'

// Where a hand goes: p [forward, outward from the shoulder, up] in arm lengths, d where the fingers point, m where the palm looks, g [thumb, index, the other three] 0 open to 1 closed, e where the elbow points
const P = (p, d, m, g = [.1, .08, .12], e = [-.35, .75, -.6]) => ({ p, d, m, g, e })
export const HANDS = {
  low: P([.10, .16, -.90], [.1, 0, -1], [0, -1, 0], [.3, .3, .4]), wave: P([.34, .30, .52], [0, .1, 1], [1, 0, 0]), stop: P([.66, -.04, .16], [.05, 0, 1], [1, 0, 0]), small: P([.46, .08, .10], [.1, .1, 1], [1, 0, 0], [.3, .2, .3]),
  hip: P([.06, .10, -.60], [.5, -.6, -.4], [-.2, -.9, 0], [.4, .5, .6], [-.5, 1, 0]), point: P([.86, -.10, .16], [1, 0, .05], [0, -1, 0], [.8, 0, 1]), me: P([.40, -.34, .02], [-.7, -.7, .1], [-.7, .5, 0], [.1, 0, 1]), chest: P([.42, -.36, -.14], [.05, -1, .15], [-1, 0, 0]),
  beckon: P([.60, -.06, .12], [.45, 0, .9], [-1, 0, .2], [.7, .1, .9]), come: P([.66, -.02, .02], [.8, 0, .6], [-.6, 0, .8]), offer: P([.74, .02, -.12], [1, 0, .05], [0, 0, 1], [.05, .1, .12]), chin: P([.42, -.42, .20], [.05, -.35, 1], [-1, 0, 0], [.2, .1, .9]), brow: P([.34, -.18, .44], [-.1, -.9, .4], [.2, 0, -1]),
  ear: P([.16, -.02, .42], [-.1, -.1, 1], [.7, -.5, 0]), hat: P([.38, -.30, .52], [-.2, -.7, .7], [-.6, -.5, -.2], [.4, .2, .4]), knock: P([.74, -.16, .24], [.9, 0, .5], [.3, -.3, -1], [.9, 1, 1]), fist: P([.24, .26, .66], [0, -.05, 1], [.3, -1, 0], [.9, 1, 1]), flex: P([.10, .46, .30], [.2, -.5, .9], [-.4, -.8, 0], [.9, 1, 1], [0, .5, -.9]),
  away: P([.56, .26, -.02], [.5, .9, .1], [0, 0, -1]), shrug: P([.36, .30, -.26], [.45, .9, .1], [0, 0, 1]), fold: P([.36, -.52, -.24], [.1, -1, .15], [-.8, 0, -.3], [.3, .4, .5]), form: P([.56, -.30, .02], [.1, -.95, .25], [-.9, 0, .5], [.2, .1, .1]), pen: P([.56, -.36, .16], [.5, -.7, -.3], [-.2, -.4, -1], [.8, .7, .9]), mouth: P([.44, -.30, .34], [.4, -.3, .9], [-.3, -1, 0]),
  thrust: P([.88, -.12, -.16], [1, 0, 0], [0, -1, 0], [.9, 1, 1]), wipe: P([.40, -.20, .10], [.1, -.5, .8], [-1, 0, 0], [.2, .1, .3]), high: P([.10, .24, .92], [0, .1, 1], [1, 0, 0]), down: P([.60, .04, -.10], [1, 0, .1], [0, 0, -1]), scale: P([.60, .10, .06], [1, .1, 0], [0, 0, 1], [.05, .1, .1]), claw: P([.70, .10, .22], [.7, -.1, .4], [.4, -.2, -.8], [.3, .4, .42]), grab: P([.56, .16, .20], [.6, -.1, .8], [.5, -.6, 0], [.6, .75, .75]), belly: P([.46, -.12, -.36], [.2, -.9, -.2], [-1, 0, 0]), back: P([-.30, -.05, -.62], [-.4, -.8, -.2], [-1, 0, 0]),
}
const BODY = ['turn', 'lean', 'tilt', 'hy', 'hp', 'hr', 'jaw', 'up', 'side', 'fwd', 'lf', 'lu', 'rf', 'ru'], ARM = 18, CHAIN = s => ['clavicle_', 'upperarm_', 'forearm_', 'hand_', 'pauldron_'].map(b => b + s), LEG = s => ['thigh_', 'shin_', 'foot_', 'toe_'].map(b => b + s), SPINE = ['spine_01', 'spine_02', 'spine_03', 'neck', 'head', 'jaw']
const same = (q, w) => q.x === w[0] && q.y === w[1] && q.z === w[2] && q.w === w[3]
export class Goal { // what a gesture asks for, new in every picture. u.turn += 10; u.hand('R', 'wave', 1, [0, .1, 0]); u.part('x_ear_01_L', 'z', 20)
  constructor() { for (const n of BODY) this[n] = 0; this.L = this.R = null; this.parts = {}; this.x = this.y = this.z = this.spin = this.out = 0; this.look = null; this.gaze = 1; this.blink = 0; this.hz = 1 }
  hand(s, name, k = 1, by = null, wr = null, g = null) { if (k > .001) { const h = HANDS[name]; this[s] = { h, k: Math.min(1, k), p: by ? add(h.p, by) : h.p, wr, g: g || h.g } } return this }
  both(name, k, by, wr, g) { return this.hand('L', name, k, by, wr, g).hand('R', name, k, by, wr, g) }
  part(n, axis, deg) { (this.parts[n] ??= [0, 0, 0])['xyz'.indexOf(axis)] += deg; return this }
  pair(n, axis, deg) { return this.part(n + '_L', axis, deg).part(n + '_R', axis, -deg) } // mirrored left and right
}
export class Puppet {
  // hz: how fast his body follows, z: how much it swings on. root: the group with the bones, rest: Map(bone -> { p, q })
  constructor(root, rest, { hz = 2.6, z = .72, legs = true } = {}) {
    const bones = [], list = this.bone = []; root.traverse(o => { if (o.isBone) { bones.push({ name: o.name, parent: o.parent.isBone ? o.parent.name : null, ...rest.get(o) }); list.push(o) } })
    this.root = root; this.rig = new Rig(bones); this.hz = hz; this.z = z; this.legs = legs; const i = this.rig.i; this.len = this.rig.arm[0] + this.rig.arm[1]; this.hips = i.hips
    this.n = BODY.length + 2 * ARM; this.x = new Float64Array(this.n); this.v = new Float64Array(this.n); this.goal = new Float64Array(this.n); for (const s of [0, 1]) this.aimAt(BODY.length + s * ARM, HANDS.low, HANDS.low.p, HANDS.low.g, null); this.x.set(this.goal)
    this.eye = [0, 0]; this.ev = [0, 0]; this.parts = {}; this.base = list.map(b => b.quaternion.toArray()); this.put = list.map(() => null); this.hp = list[this.hips].position.toArray(); this.hput = null; this.w = 0
    const own = this.rig.names; this.arms = ['L', 'R'].map(s => CHAIN(s).filter(n => i[n] != null).map(n => i[n]).concat(own.map((n, k) => /^(thumb|index|middle|ring|pinky)_0/.test(n) && n.endsWith('_' + s) ? k : -1).filter(k => k >= 0))); this.leg = ['L', 'R'].map(s => LEG(s).map(n => i[n])); this.spine = SPINE.map(n => i[n]).filter(k => k != null)
    this.twist = ['L', 'R'].map(s => this.rig.twists.filter(([t]) => own[t].endsWith('_' + s) && /arm/.test(own[t])))
    this.kids = own.map(() => []); this.rig.par.forEach((p, k) => p >= 0 && this.kids[p].push(k)) }
  aimAt(o, h, p, g, wr) { const G = this.goal; G.set(p, o + 1); G.set(h.e, o + 4); G.set(g, o + 7); G.set(h.d, o + 10); G.set(h.m, o + 13); G[o + 16] = wr?.[0] || 0; G[o + 17] = wr?.[1] || 0 }
  // the pose of the clip; a bone still as this puppet left it was not touched by the clip since
  read() { const { bone, base, put } = this; for (let k = 0; k < bone.length; k++) { const q = bone[k].quaternion; if (!put[k] || !same(q, put[k])) base[k] = [q.x, q.y, q.z, q.w]; put[k] = null } const h = bone[this.hips].position; if (!this.hput || h.x !== this.hput[0] || h.y !== this.hput[1] || h.z !== this.hput[2]) this.hp = [h.x, h.y, h.z]; this.hput = null }
  // hand the body back as the clip had it
  free() { const { bone, base, put } = this; for (let k = 0; k < bone.length; k++) if (put[k] && same(bone[k].quaternion, put[k])) bone[k].quaternion.fromArray(base[k]); if (this.hput) bone[this.hips].position.fromArray(this.hp); this.put.fill(null); this.hput = null }
  write(k, q) { const b = this.bone[k].quaternion; b.set(q[0], q[1], q[2], q[3]); this.put[k] = [b.x, b.y, b.z, b.w] }
  // u: Goal, eye: [forward, up, right] a point in the robot's own space that he looks at, or null. on: 0 lets go of the body gently
  frame(dt, u, eye, on = 1) {
    this.read(); const { x, v, goal, rig, base } = this, B = BODY.length; for (let k = 0; k < B; k++) goal[k] = u[BODY[k]] * on
    for (const s of [0, 1]) { const o = B + s * ARM, a = u['LR'[s]]; goal[o] = a ? a.k * on : 0; if (a) this.aimAt(o, a.h, a.p, a.g, a.wr) }
    const w = TAU * this.hz * u.hz, n = Math.max(1, Math.ceil(dt * w / .35)), h = dt / n; for (let k = 0; k < this.n; k++) { let a = x[k], b = v[k]; const g = goal[k]; for (let j = 0; j < n; j++) { b += (w * w * (g - a) - 2 * this.z * w * b) * h; a += b * h } x[k] = a; v[k] = b } for (let k = B - 4; k < B; k++) x[k] = goal[k] // feet are placed, not swung
    this.w += (Math.max(0, on * u.gaze) - this.w) * (1 - Math.exp(-dt * 6)); const c = n => x[BODY.indexOf(n)]
    // first the clip alone: where are his feet, where does he look
    const hips = this.hp, feet = this.legs ? [] : null; rig.fk([0, 0, 0], hips, base); if (feet) for (const s of 'LR') feet.push({ p: rig.at('foot_' + s), F: rig.frame('foot_' + s), T: rig.frame('toe_' + s) })
    const E = ypr(c('turn'), c('lean'), c('tilt')), part = k => slerp(Q0, E, k), extra = { spine_01: part(.3), spine_02: part(.35), spine_03: part(.35) }, move = [c('fwd'), c('up'), -c('side')]; rig.fk([0, 0, 0], add(hips, move), base, extra)
    const C = rig.C = rig.frame('spine_03'), i = rig.i, H = rig.frame('head'), f = rot(C, [1, 0, 0]), cy = Math.atan2(-f[2], f[0]); let to = this.eye
    if (eye) { const d = sub(eye, rig.at('head')); to = [Math.atan2(-d[2], d[0]), -Math.atan2(d[1] - .04, Math.hypot(d[0], d[2]))] } const r = to[0] - cy; to = [cy + clamp(r - TAU * Math.round(r / TAU), -1.12, 1.12), clamp(to[1], -.6, .62)]
    for (const k of [0, 1]) { const q = TAU * this.hz * 1.25 * u.hz; this.ev[k] += (q * q * (to[k] - this.eye[k]) - 2 * .85 * q * this.ev[k]) * Math.min(dt, .03); this.eye[k] += this.ev[k] * Math.min(dt, .03) }
    const F = rot(H, [1, 0, 0]), up = rot(H, [0, 1, 0]), k = this.w, yaw0 = Math.atan2(-F[2], F[0]), pit0 = -Math.asin(clamp(F[1], -1, 1)), roll0 = Math.asin(clamp(up[2], -1, 1)) * Math.cos(yaw0) + Math.asin(clamp(up[0], -1, 1)) * -Math.sin(yaw0)
    const want = ypr((yaw0 + (this.eye[0] - yaw0) * k) / D + c('hy'), (pit0 + (this.eye[1] - pit0) * k) / D + c('hp'), roll0 / D * (1 - k * .6) + c('hr')), dH = qmul(want, qinv(H)); extra.neck = slerp(Q0, dH, .45); extra.head = slerp(Q0, dH, 1)
    const nk = i.neck, hd = i.head, turn = (b, q) => { rig.G[b] = qmul(q, rig.G[b]) }; turn(nk, extra.neck); this.under(nk); rig.G[hd] = qmul(want, rig.B[hd]); this.under(hd); if (i.jaw != null && Math.abs(c('jaw')) > .05) { turn(i.jaw, qmul(want, qmul(ypr(0, c('jaw')), qinv(want)))) }
    const L = k => qmul(qinv(rig.G[rig.par[k]]), rig.G[k]); for (const b of this.spine) this.write(b, L(b))
    if (this.legs && (Math.abs(move[0]) + Math.abs(move[1]) + Math.abs(move[2]) + Math.abs(c('lf')) + Math.abs(c('lu')) + Math.abs(c('rf')) + Math.abs(c('ru')) > .002)) { const b = this.bone[this.hips].position; b.set(hips[0] + move[0], hips[1] + move[1], hips[2] + move[2]); this.hput = [b.x, b.y, b.z]
      for (const s of [0, 1]) { const t = feet[s], q = s ? ['rf', 'ru'] : ['lf', 'lu'], lift = Math.max(0, c(q[1])); t.p = add(t.p, [c(q[0]), lift, 0]); if (lift > .01) { t.F = qmul(t.F, ypr(0, Math.min(35, lift * 160))); t.T = t.F } rig.legIK('LR'[s], t); for (const b of this.leg[s]) this.write(b, L(b)) } }
    for (const s of [0, 1]) this.reach(s, B + s * ARM)
    for (const n in this.parts) if (!u.parts[n]) u.parts[n] = [0, 0, 0]
    for (const n in u.parts) { const b = i[n]; if (b == null) continue; const p = this.parts[n] ??= { x: [0, 0, 0], v: [0, 0, 0] }, q = TAU * this.hz * 1.5; let big = 0; for (let k = 0; k < 3; k++) { p.v[k] += (q * q * (u.parts[n][k] * on - p.x[k]) - 2 * .32 * q * p.v[k]) * Math.min(dt, .025); p.x[k] += p.v[k] * Math.min(dt, .025); big = Math.max(big, Math.abs(p.x[k])) }
      if (big > .1) this.write(b, qmul(base[b], qmul(qmul(qaxis([1, 0, 0], p.x[0] * D), qaxis([0, 1, 0], p.x[1] * D)), qaxis([0, 0, 1], p.x[2] * D)))) } }
  under(k) { const { rig, base } = this; for (const c of this.kids[k]) { rig.X[c] = add(rig.X[k], rot(rig.G[k], rig.p[c])); rig.G[c] = qmul(rig.G[k], base[c]); this.under(c) } }
  reach(s, o) { const { rig, x, base } = this, k = clamp(x[o]); if (k < .004) return; const S = 'LR'[s], sg = SIDE[S], at = n => [x[o + n], x[o + n + 1], x[o + n + 2]], [f, out, up] = at(1), A = this.len, dir = v => rot(rig.C, unit([v[0], v[2], -v[1] * sg]))
    const g = at(7), c = { el: { [S]: at(4) }, up: { [S]: [0, 0] }, wr: { [S]: [0, 0, 0] }, aim: { [S]: { dir: rot(rig.C, unit([at(10)[0], at(10)[2], -at(10)[1] * sg])), palm: dir(at(13)), k: 1 } }, grip: { [S]: [g[0], g[1], g[2], g[2], g[2]].map(v => clamp(v)) } }
    if (x[o + 16] || x[o + 17]) { const a = c.aim[S], y = a.dir, z = a.palm, w = unit([y[1] * z[2] - y[2] * z[1], y[2] * z[0] - y[0] * z[2], y[0] * z[1] - y[1] * z[0]]), q = qmul(qaxis(w, x[o + 16] * D), qaxis(z, x[o + 17] * D * sg)); a.dir = rot(q, y); a.palm = rot(q, z) } // wr: [the hand nods, the hand swings sideways], degrees
    rig.armIK(S, rig.chestPoint([f * A, rig.span + out * A, up * A], S), c)
    const now = {}; for (const b of this.arms[s]) { const q = qmul(qinv(rig.G[rig.par[b]]), rig.G[b]); now[b] = slerp(base[b], q, k); this.write(b, now[b]) }
    for (const [t, b] of this.twist[s]) { if (!now[b]) continue; const l = qmul(rig.qi[b], now[b]), a = 2 * Math.atan2(l[1], l[3]), y = a > Math.PI ? a - TAU : a < -Math.PI ? a + TAU : a; this.write(t, qmul(rig.q[t], qaxis([0, 1, 0], y / 2))) } }
}
