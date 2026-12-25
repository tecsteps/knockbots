// The body: turns a handful of controls (pelvis, chest, head, wrists, elbows, feet) into bone rotations. Two-bone IK, joint limits and driven
// bones follow the clip solver in art/anim/solver.py, so that these poses and the exported clips speak the same language. No engine types.
import { D, clamp, smooth, soft, add, sub, mul, mad, dot, len, cross, unit, perp, vmix, Q0, qmul, qinv, rot, qaxis, qvec, qlog, slerp, between, basis, ypr, yawOf } from './math.js'

const FINGERS = ['thumb', 'index', 'middle', 'ring', 'pinky'], BEND = [0, 80, 100, 66], FOLD = .345, PALM = .115
export const SIDE = { L: 1, R: -1 }
// key space is [forward, left, up]; the stage is [x, y up, z towards the camera]
export const kv = v => [v[0], v[2], -v[1]]

export class Rig {
  constructor(bones) { // [{name, parent, p, q}] parents first
    this.names = bones.map(b => b.name); this.i = Object.fromEntries(this.names.map((n, k) => [n, k])); this.par = bones.map(b => b.parent == null ? -1 : this.i[b.parent])
    this.p = bones.map(b => [...b.p]); this.q = bones.map(b => [...b.q]); const n = bones.length
    this.B = []; this.H = []; for (let k = 0; k < n; k++) { const a = this.par[k]; this.B[k] = a < 0 ? this.q[k] : qmul(this.B[a], this.q[k]); this.H[k] = a < 0 ? this.p[k] : add(this.H[a], rot(this.B[a], this.p[k])) }
    this.Bi = this.B.map(qinv); const h = b => this.H[this.i[b]], d = (a, b) => len(sub(h(a), h(b)))
    this.arm = [d('upperarm_L', 'forearm_L'), d('forearm_L', 'hand_L')]; this.leg = [d('thigh_L', 'shin_L'), d('shin_L', 'foot_L')]
    this.hipH = h('hips')[1]; this.ankle = {}; for (const s of 'LR') this.ankle[s] = sub(h('foot_' + s), h('toe_' + s)); this.sole = h('toe_L')[1]
    this.shoulder = sub([h('upperarm_L')[0], h('upperarm_L')[1], 0], h('spine_03')); this.span = -h('upperarm_L')[2]
    this.G = this.B.map(q => [...q]); this.X = this.H.map(p => [...p])
    this.kids = {}; this.fing = {}
    for (const s of 'LR') { this.fing[s] = FINGERS.map(f => [1, 2, 3].map(j => this.i[`${f}_0${j}_${s}`]))
      const hb = this.i['hand_' + s], sg = SIDE[s], ax = v => unit([sg * v[1], v[2], v[0]]) // closed thumb, as directions in the hand
      this.fing[s].thumb = [[[.30, .72, .62], [-.7, .5, -.2]], [[-.62, .52, .58], [-.5, -.8, .1]], [[-.97, .02, .25], [-.1, -1, 0]]].map(([a, b], j) => { const r0 = qmul(this.Bi[hb], this.B[this.fing[s][0][j]]); return [r0, basis(ax(a), ax(b))] }) }
    this.init()
  }
  at(b) { return this.X[this.i[b]] }
  // aligned rotation of a bone: identity at rest, so x = forward, y = up, z = right for every body part
  frame(b) { const k = this.i[b]; return qmul(this.G[k], this.Bi[k]) }
  put(k, g) { this.G[k] = g; return g }
  place(k) { const a = this.par[k]; return this.X[k] = add(this.X[a], rot(this.G[a], this.p[k])) }
  setA(b, A) { const k = this.i[b]; this.place(k); return this.put(k, qmul(A, this.B[k])) }

  // Pose from controls. c: root [x, z, yaw°], lift, hip [f, l, u], pel, chest, head [yaw, pitch, roll]°, relative to the root's heading;
  // hand.L/R (function of the rig: wrist position on the stage), el, tw, wr, up, grip per side
  pose(c) {
    const i = this.i, R = this.R = ypr(c.root[2]), G = this.G, X = this.X
    X[i.root] = [c.root[0], c.root[3] || 0, c.root[1]]; G[i.root] = qmul(R, this.B[i.root])
    const P = qmul(R, ypr(...c.pel)), C = qmul(R, ypr(...c.chest)), H = qmul(R, ypr(...c.head))
    X[i.hips] = add(add(X[i.root], [0, this.hipH, 0]), rot(R, kv(c.hip))); G[i.hips] = qmul(P, this.B[i.hips])
    this.setA('spine_01', slerp(P, C, .28)); this.setA('spine_02', slerp(P, C, .62)); this.setA('spine_03', C)
    this.setA('neck', slerp(C, H, .45)); this.setA('head', H); this.setA('jaw', qmul(H, ypr(0, c.jaw || 0)))
    this.C = C; this.P = P; this.HD = H
    for (const s of 'LR') this.armIK(s, c.hand[s](this), c)
  }
  chestPoint(v, s) { return add(add(this.X[this.i.spine_03], rot(this.C, this.shoulder)), rot(this.C, [v[0], v[2], -v[1] * SIDE[s]])) } // [forward, outward, up] from the middle of the shoulders
  armIK(s, W, c) {
    const sg = SIDE[s], C = this.C, i = this.i, [l1, l2] = this.arm, e = c.el[s], un = c.up[s], pole = rot(C, unit([e[0], e[2], -e[1] * sg])), Ci = qinv(C); let A = C, S
    const kC = i['clavicle_' + s], kU = i['upperarm_' + s], kF = i['forearm_' + s], kH = i['hand_' + s]
    for (let it = 0; it < 2; it++) { // the shoulder girdle helps a far reach
      let f = un[0], u = un[1]; if (it) { const d = sub(W, S), L = len(d), l = rot(Ci, unit(d)), k = smooth((L / (l1 + l2) - .80) / .25); f += clamp(l[0], -.6, 1) * 22 * k; u += clamp(l[1] + .15, -.2, 1) * 24 * smooth((L / (l1 + l2) - .5) / .4) }
      A = qmul(C, qmul(qaxis([0, 1, 0], -f * sg * D), qaxis([1, 0, 0], u * sg * D))); this.setA('clavicle_' + s, A); S = this.place(kU)
    }
    if (W[1] < PALM && !c.deep) W = [W[0], PALM, W[2]]
    let d = sub(W, S), L = len(d); if (L < FOLD) { const o = rot(C, [.35, -.55, -.75 * sg]); d = mul(unit(add(mul(d, 1 / FOLD), mul(unit(o), .35 * (1 - L / FOLD) + 1e-4))), FOLD); L = FOLD }
    const u = unit(d), Lc = clamp(L, FOLD - .001, (l1 + l2) * .9985), pp = perp(pole, u), cc = clamp((l1 * l1 + Lc * Lc - l2 * l2) / (2 * l1 * Lc), -1, 1)
    let side = unit(pp); const E = add(S, add(mul(u, cc * l1), mul(side, Math.sqrt(1 - cc * cc) * l1))), T = add(S, mul(u, Lc)), ax = cross(side, u) // y towards z about +x
    const hinge = y => { const yy = unit(y), z = cross(ax, yy); return basis(yy, z) }
    this.G[kU] = hinge(sub(E, S)); this.X[kF] = E; const Gf = this.G[kF] = hinge(sub(T, E)); this.X[kH] = T
    const o = c.aim[s]
    if (o) { const k = o.k ?? 1, y = unit(o.dir), palm = unit(perp(o.palm, y)), z = s === 'L' ? cross(palm, y) : cross(y, palm), free = qmul(Gf, this.wrist(s, c)), want = basis(y, z)
      this.G[kH] = this.limitWrist(Gf, k >= 1 ? want : slerp(free, want, k)) } else this.G[kH] = qmul(Gf, this.wrist(s, c))
    this.pauldron(s, A, unit(sub(E, S)), c.plate || 0); this.fingers(s, c.grip[s])
  }
  wrist(s, c) { const sg = SIDE[s], t = c.wr[s]; return qmul(qmul(qaxis([0, 1, 0], -t[0] * sg * D), qaxis([1, 0, 0], t[1] * D)), qaxis([0, 0, 1], t[2] * sg * D)) } // [pronate, bend, sideways]
  limitWrist(Gf, want) { // swing at most 62°; the twist is free, it is a robot
    const l = qmul(qinv(Gf), want), y = rot(l, [0, 1, 0]), a = Math.acos(clamp(y[1], -1, 1)), m = 62 * D; if (a <= m) return want
    return qmul(qmul(Gf, qmul(slerp(Q0, between([0, 1, 0], y), m / a), qinv(between([0, 1, 0], y)))), l) }
  pauldron(s, A, dir, open = 0) { if (open) A = qmul(A, qaxis([1, 0, 0], open * SIDE[s] * D)); const k = this.i['pauldron_' + s], d0 = unit(sub(this.H[this.i['forearm_' + s]], this.H[this.i['upperarm_' + s]])); this.place(k); this.G[k] = qmul(qmul(A, slerp(Q0, between(d0, rot(qinv(A), dir)), .7)), this.B[k]) }
  fingers(s, g) { const sg = SIDE[s], f = this.fing[s], kH = this.i['hand_' + s]
    for (let n = 1; n < 5; n++) for (let j = 0; j < 3; j++) { const k = f[n][j]; this.place(k); this.G[k] = qmul(qmul(this.G[this.par[k]], this.q[k]), qaxis([0, 0, 1], -sg * BEND[j + 1] * g[n] * (1 + .04 * (n - 1)) * D)) }
    for (let j = 0; j < 3; j++) { const k = f[0][j], [a, b] = f.thumb[j]; this.place(k); this.G[k] = qmul(this.G[kH], slerp(a, b, clamp(g[0]))) } }

  // Foot from the ball's place on the floor. pitch > 0 lifts the heel over the toes, pitch < 0 lifts the toes over the heel.
  foot(s, x, z, y, yaw, pitch = 0, roll = 0) { // yaw in stage degrees
    const Y = ypr(yaw), F = qmul(Y, ypr(0, pitch, roll)), a = this.ankle[s]; let ball = [x, this.sole + y, z]
    if (pitch < 0) { const heel = [-.20, -this.sole, 0]; ball = add(add([x, this.sole + y, z], rot(Y, heel)), rot(F, mul(heel, -1))) }
    return { p: add(ball, rot(F, a)), F, T: pitch > 0 ? slerp(Y, F, clamp((y - .02) / .12)) : F, ball: [x, y, z], yaw, k: null }
  }
  // A foot left behind rolls over its toes: the smallest heel lift [deg] that lets the leg reach it
  heel(s, f) { const [a, b] = this.leg, full = (a + b) * .992, h = this.place(this.i['thigh_' + s]); let p = 0; for (; p < 50; p += 2) { const q = this.foot(s, f.x, f.z, 0, f.yaw, p).p; if (Math.hypot(h[0] - q[0], h[1] - .012 - q[1], h[2] - q[2]) <= full) break } return p }
  // Legs onto their feet; the pelvis comes down when a foot is out of reach
  settle(feet) { let drop = 0; const [a, b] = this.leg, full = (a + b) * .9975; for (const s of 'LR') { const f = feet[s]; if (!f) continue; const h = this.place(this.i['thigh_' + s]), dx = f.p[0] - h[0], dz = f.p[2] - h[2], r = Math.hypot(dx, dz), dy = h[1] - f.p[1], m = Math.sqrt(Math.max(.01, full * full - r * r)); drop = Math.max(drop, dy - m) } return drop }
  legIK(s, f) {
    const i = this.i, [l1, l2] = this.leg, h = this.place(i['thigh_' + s]), sg = SIDE[s], d = sub(f.p, h), L = clamp(len(d), Math.abs(l1 - l2) + .18, (l1 + l2) * .9995), u = unit(d)
    const P = this.frame('hips'), use = add(add(mul(unit(rot(f.F, [1, 0, 0]).map((v, k) => k === 1 ? Math.max(0, v) * .5 : v)), .55), mul(rot(P, [1, 0, -.22 * sg]), .45)), [0, .25, 0]), pole = f.k ? vmix(use, f.k, f.kw ?? 1) : use
    let side = unit(perp(pole, u)); if (this.knock?.s === s) side = this.kick(side, u, L, l1, l2); { const Kn = this.kn ??= {}, was = Kn[s]; if (was && !f.k) { const a = unit(perp(was, u)), w = Math.atan2(dot(cross(a, side), u), dot(a, side)), m = .30; if (Math.abs(w) > m) side = rot(qaxis(u, Math.sign(w) * m), a) } Kn[s] = side } // a knee never flips from one side to the other in a single frame
    const cc = clamp((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1), K = add(h, add(mul(u, cc * l1), mul(side, Math.sqrt(1 - cc * cc) * l1))), T = add(h, mul(u, L)), ax = cross(u, side)
    const hinge = y => { const yy = unit(y); return basis(yy, cross(ax, yy)) }
    this.G[i['thigh_' + s]] = hinge(sub(K, h)); this.X[i['shin_' + s]] = K; this.G[i['shin_' + s]] = hinge(sub(T, K)); this.X[i['foot_' + s]] = T
    this.G[i['foot_' + s]] = qmul(f.F, this.B[i['foot_' + s]]); this.place(i['toe_' + s]); this.G[i['toe_' + s]] = qmul(f.T, this.B[i['toe_' + s]])
  }
  // somebody has knocked this knee aside: 15 cm on the stage, or as far as the bend of the leg allows
  kick(side, u, L, l1, l2) { const { x, k } = this.knock, c = clamp((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1), h = Math.sqrt(1 - c * c) * l1, to = m => unit(perp(add(side, [x * m, 0, 0]), u)); let a = 0, b = 6; for (let i = 0; i < 9; i++) { const m = (a + b) / 2; if ((to(m)[0] - side[0]) * x * h < .15 * k) a = m; else b = m } return to(a) }
  // world rotations -> local, with the driven bones of the contract
  finish(out) {
    const { G, par, names, q } = this; out.length = names.length
    for (let k = 0; k < names.length; k++) out[k] = this.free[k] ? q[k] : par[k] < 0 ? q[k] : qmul(qinv(G[par[k]]), G[k])
    return this.twistsOf(out) }
  twistsOf(out) { const { q } = this
    for (const [t, c] of this.twists) { const l = qmul(this.qi[c], out[c]); let a = 2 * Math.atan2(l[1], l[3]); a = a > Math.PI ? a - 2 * Math.PI : a < -Math.PI ? a + 2 * Math.PI : a; out[t] = qmul(q[t], qaxis([0, 1, 0], a / 2)) }
    for (const s of 'LR') { const c = this.i['shin_' + s], k = this.i['kneecap_' + s]; if (k != null) out[k] = qmul(q[k], slerp(Q0, qmul(this.qi[c], out[c]), .5)) }
    return out
  }
  init() { // which bones are only computed
    this.qi = this.q.map(qinv); this.free = this.names.map(n => /^act_|_twist_|^kneecap|^x_/.test(n)); const f = { upperarm: 'forearm', forearm: 'hand', thigh: 'shin', shin: 'foot' }
    this.twists = this.names.flatMap((n, k) => { const m = n.match(/^(\w+?)_twist_(\w)$/); return m ? [[k, this.i[f[m[1]] + '_' + m[2]]]] : [] }); return this
  }
  // Forward pass over local rotations. extra: {bone: stage-space rotation} is laid over the bone and carried by everything below it.
  fk(root, hips, local, extra, hook) {
    const { G, X, par } = this; X[0] = [root[0], root[3] || 0, root[1]]; G[0] = qmul(this.R = ypr(root[2]), this.B[0])
    for (let k = 1; k < par.length; k++) { const a = par[k]; X[k] = this.names[k] === 'hips' ? add(X[0], rot(this.R, hips)) : add(X[a], rot(G[a], this.p[k])); G[k] = qmul(G[a], local[k]); const e = extra?.[this.names[k]]; if (e) G[k] = qmul(e, G[k]); if (hook) hook(this.names[k], k) }
  }
}
