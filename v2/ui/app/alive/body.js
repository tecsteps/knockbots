// The performer: layers one on top of the other, every frame.
//   posture and idle life  ->  keyed bit  ->  springs (mass, overlap, settle)  ->  clip from the game  ->  shove  ->  gaze  ->  planted feet
// It knows nothing about moods or the screen; brain.js tells it what to do. No engine types.
import { D, TAU, clamp, mix, smooth, smoother, soft, wrap, add, sub, mul, mad, dot, len, cross, unit, vmix, perp, Q0, qmul, qinv, rot, qaxis, qvec, qlog, slerp, ypr, yawOf, noise, Spring } from './math.js'
import { Rig, SIDE, kv } from './rig.js'

export const FIST = [1, 1, 1, 1, 1], OPEN = [0, .04, .02, .04, .1], LOOSE = [.45, .42, .5, .56, .6], POINT = [1, 0, 1, 1, 1], TWO = [1, 0, 0, 1, 1], THUMB = [0, 1, 1, 1, 1], FLAT = [.35, 0, 0, 0, 0], CLAW = [.3, .35, .35, .35, .4]
const HZ = { root: [2.2, .85], hip: [2.5, .72], pel: [2.5, .68], chest: [2.7, .60], head: [3.1, .56], jaw: [6, .5], puff: [2.2, .8], plate: [3.2, .5], hL: [3.8, .62], hR: [3.8, .62], eL: [3, .85], eR: [3, .85], wL: [4.6, .55], wR: [4.6, .55], uL: [3.4, .55], uR: [3.4, .55], gL: [7, .75], gR: [7, .75] }
const NUM = Object.keys(HZ).filter(k => !/^h[LR]$/.test(k))
// hands: [space, a, b, c]. c = chest [forward, outward, up] from the middle of the shoulders; r = root [forward, left, up from the floor];
// h = head, p = pelvis [forward, left, up]; w = stage [x, y, z]
const BASE = { hip: [-.05, -.03, -.045], pel: [-26, 2, -3], chest: [-20, 4, 3], head: [-10, 6, 0], jaw: [0], puff: [0], plate: [0], hL: ['c', .174, .42, -.441], hR: ['c', .152, .43, -.42], eL: [-.7, .9, -.5], eR: [-.7, .9, -.5], wL: [30, 0, 0], wR: [18, 0, 0], uL: [3, 1], uR: [3, 1], gL: [.75, .75, .75, .75, .75], gR: [.72, .72, .72, .72, .72] }
export const POSTURE = {
  // the poster: chest out, both fists hanging heavy in front
  poster: { yaw: -49, feet: { L: [.17, .20, -8], R: [-.16, -.22, -31] } },
  // beside the panel of the settings: the poster, turned towards the page he reads along with
  desk: { yaw: -84, feet: { L: [.13, .20, 2], R: [-.12, -.22, -27] }, pel: [-20, 2, -3], chest: [-16, 4, 3] },
  // the same man, square to the user
  front: { yaw: -84, feet: { L: [.05, .185, 10], R: [-.05, -.185, -16] }, hip: [-.03, 0, -.03], pel: [-2, 2, 0], chest: [0, 3, 0], head: [0, 4, 0], hL: ['c', .13, .40, -.47], hR: ['c', .13, .40, -.47] },
  guard: { yaw: -49, feet: { L: [.36, .15, -10], R: [-.35, -.205, -50] }, hip: [-.02, -.015, -.15], pel: [-36, 7, 0], chest: [-32, 15, 0], head: [-8, 6, 0], hL: ['c', .40, .47, -.02], hR: ['c', .33, .165, -.12], eL: [-.1, .75, -1], eR: [-.35, .8, -1], wL: [30, 0, 0], wR: [30, 0, 0], uL: [4, 1], uR: [3, 1], gL: FIST, gR: FIST },
  // hands on his hips
  hips: { yaw: -80, feet: { L: [.04, .20, 14], R: [-.04, -.20, -20] }, hip: [0, 0, -.02], pel: [0, 0, 0], chest: [0, -4, 0], head: [0, 2, 0], hL: ['p', .10, .30, .06], hR: ['p', .10, -.30, .06], eL: [-.25, 1, .1], eR: [-.25, 1, .1], wL: [55, 20, -20], wR: [55, 20, -20], uL: [0, 5], uR: [0, 5], gL: FIST, gR: FIST },
  // bent forward, so that his lens is where the user's eyes are
  close: { yaw: -90, feet: { L: [.10, .25, 9], R: [-.14, -.25, -13] }, hip: [-.10, 0, -.16], pel: [0, 15, 0], chest: [0, 36, 0], head: [0, 5, 0], hL: ['c', .05, .50, -.44], hR: ['c', .05, .50, -.44], eL: [-.6, 1, -.3], eR: [-.6, 1, -.3], gL: FIST, gR: FIST },
  // offended: back to the user, arms hanging
  sulk: { yaw: 104, feet: { L: [.03, .16, 8], R: [-.03, -.16, -10] }, hip: [-.03, 0, -.06], pel: [0, 8, 0], chest: [0, 22, 0], head: [0, 34, 0], hL: ['c', .10, .34, -.56], hR: ['c', .10, .34, -.56], eL: [-.8, .7, -.4], eR: [-.8, .7, -.4], wL: [10, 5, 0], wR: [10, 5, 0], uL: [10, -8], uR: [10, -8], gL: LOOSE, gR: LOOSE },
}
for (const k in POSTURE) POSTURE[k] = { ...BASE, ...POSTURE[k] }

// Cubic through the keys, never past them (so a hold stays a hold). Modes: 'hit' arrives at full speed, 'go' leaves at full speed, 'lin'
export function curve(keys, t) {
  const n = keys.length; if (n === 1 || t <= keys[0][0]) return keys[0][1]; if (t >= keys[n - 1][0]) return keys[n - 1][1]
  let i = 0; while (keys[i + 1][0] < t) i++; const [x0, a, ma] = keys[i], [x1, b, mb] = keys[i + 1], h = x1 - x0, u = (t - x0) / h, p = keys[i - 1], q = keys[i + 2], u2 = u * u, u3 = u2 * u
  return a.map((v, k) => { const w = b[k], s = (w - v) / h, tan = (s0, s1, h0, h1) => s0 * s1 > 0 ? 3 * (h0 + h1) / ((2 * h1 + h0) / s0 + (h1 + 2 * h0) / s1) : 0
    let m0 = p ? tan((v - p[1][k]) / (x0 - p[0]), s, x0 - p[0], h) : 0, m1 = q ? tan(s, (q[1][k] - w) / (q[0] - x1), h, q[0] - x1) : 0
    if (ma === 'hit') m0 = 0; if (ma === 'go') m0 = s * 1.2; if (mb === 'hit') m1 = s * 1.15; if (mb === 'go') m1 = 0; if (ma === 'lin') m0 = s; if (mb === 'lin') m1 = s
    return (2 * u3 - 3 * u2 + 1) * v + (u3 - 2 * u2 + u) * h * m0 + (3 * u2 - 2 * u3) * w + (u3 - u2) * h * m1 })
}
// A bit: [{t, m?, channel: value, ...}] -> one track per channel
// A channel that joins in later starts to move at the key before its first one.
export function tracks(keys) { const o = {}; let was = 0; for (const { t, m, ...ch } of keys) { for (const c in ch) { const K = o[c] ??= Object.assign([], { from: was }); K.push([t, typeof ch[c] === 'number' ? [ch[c]] : ch[c], m]) } was = t } return o }
const lead = (K, t) => smooth((t - K.from) / Math.max(1e-3, K[0][0] - K.from))

const ease2 = (o, v, dt, w) => { const h = dt / 2; for (let n = 0; n < 2; n++) for (let i = 0; i < 3; i++) { v[i] += (-w * w * o[i] - 2 * w * v[i]) * h; o[i] += v[i] * h } }

const ZERO = { 1: [0], 2: [0, 0], 3: [0, 0, 0] }

export class Body {
  constructor(rig, clips, random) {
    this.rig = rig; this.clips = clips; this.rand = random; this.t = 0; this.seed = random() * 1e4 | 0; this.on = () => {}
    this.posture = 'poster'; this.base = POSTURE.poster; this.root = [0, 0, this.base.yaw]; this.home = [0, .22]
    this.g = {}; this.s = {}; for (const k of NUM) this.s[k] = new Spring(k === 'root' ? this.root : this.base[k], ...HZ[k])
    this.hand = { L: new Spring(this.base.hL.slice(1), ...HZ.hL), R: new Spring(this.base.hR.slice(1), ...HZ.hR) }
    this.aim = { L: new Spring([1, 0, 0, 0, 0, 1, 0], 4.5, .7), R: new Spring([1, 0, 0, 0, 0, 1, 0], 4.5, .7) }
    this.life = 1; this.calm = false; this.weight = { side: 1, x: new Spring([0], .62, .8), next: 3 }; this.servo = { n: new Spring([0, 0, 0], 5.5, .42), h: new Spring([0, 0], 6, .4), next: 1.5, a: [0, 0, 0], b: [0, 0] }
    this.track = null; this.clip = null; this.out = []; this.off = rig.names.map(() => null); this.offH = null; this.last = null
    // shove: every body part is a mass on a spring
    this.push = { spine: new Spring([0, 0, 0], 1.55, .30), neck: new Spring([0, 0, 0], 2.25, .26), L: new Spring([0, 0, 0], 1.15, .20), R: new Spring([0, 0, 0], 1.15, .20), hip: new Spring([0, 0, 0], 1.05, .72), bump: new Spring([0, 0], 3.2, .30), dip: new Spring([0], 1.35, .6) }
    this.shift = [0, 0]; this.shiftBack = 0
    this.look = { goal: null, w: 1, head: new Spring([0, 0], 1.9, .56), glimpse: null, chest: new Spring([0, 0], 1.0, .75), eye: new Spring([0, 0], 7, .72), aim: [0, 0], roll: new Spring([0], 2.4, .5), tilt: 0, still: 0, jit: [0, 0], jn: 0 }
    this.eye = { lid: new Spring([0, 0, 0], 9, .7), iris: new Spring([.5], 5, .5), focus: new Spring([0], 3.4, .4), heat: new Spring([0], 4, .8), glow: 1, flare: 0, cheek: 0, wear: 0, goal: { lid: [.12, .05, 0], iris: .5, focus: 0, heat: 0 }, blink: -1, next: 2, dead: 0 }
    this.ant = { L: new Spring([0, 0, 0], 5.2, .07), R: new Spring([0, 0, 0], 5.8, .07) }; this.antV = {}
    this.feet = {}; for (const s of 'LR') { const [x, z, y] = this.stand(s); this.feet[s] = { x, z, yaw: y, y: 0, pitch: 0, roll: 0, step: null, kw: 0, k: null, key: null } }
    this.tip = { L: .1, R: .1 }; this.trim = [0, 0, 0]; this.trimOff = null; this.yaw = this.base.yaw; this.queue = 0; this.auto = true; this.tempo = 1; this.support = 0
    const o = {}; this.sample('idle', 0, o) // the fighting stance is the first frame of the game's idle clip
    this.fromClip(POSTURE.guard, o)
  }
  // ---------- postures, bits, clips
  stand(s, base = this.base, root = [this.root[0] + (this.shift?.[0] || 0), this.root[1] + (this.shift?.[1] || 0), this.yaw ?? this.root[2]]) { const f = base.feet[s], v = rot(ypr(root[2]), [f[0], 0, -f[1]]); return [root[0] + v[0], root[1] + v[2], root[2] + f[2]] }
  footNow(s) { const f = this.feet[s], R = this.s.root.x, l = rot(ypr(-R[2]), [f.x - R[0], 0, f.z - R[1]]); return [l[0], -l[2], f.y, wrap((f.yaw - R[2]) * D) / D, f.pitch] } // as a key
  standKey(s) { const f = this.base.feet[s]; return [f[0], f[1], 0, f[2], 0] }
  reset() { for (const k of NUM) this.s[k].set(k === 'root' ? this.root : this.base[k]); for (const s of 'LR') this.hand[s].set(this.base['h' + s].slice(1)); for (const k in this.push) this.push[k].set(this.push[k].x.map(() => 0)); this.fold = 0; this.over_ = null; this.was = null; this.trim = [0, 0, 0]; this.trimOff = null; this.plant() }
  plant() { this.queue = 0; this.sink = this.sink2 = 0; this.fg = this.hg = this.tg = this.last = this.offH = null; this.shift = [0, 0]; this.late = null; this.shf?.set([0, 0]); for (const s of 'LR') { const [x, z, y] = this.stand(s); Object.assign(this.feet[s], { x, z, yaw: y, y: 0, pitch: 0, roll: 0, step: null, key: null, in: null }) } } // both feet at once where they belong (only while nobody can see it)
  take(name, yaw) { const T = this.track; if (T?.hold && T.rel < 0 && (T.ch.fL || T.ch.fR) && Math.abs((yaw ?? POSTURE[name].yaw) - this.root[2]) > 1) this.release(.2);  this.posture = name; this.base = POSTURE[name]; this.root[2] = yaw ?? this.base.yaw }
  play(keys, o = {}) { this.track = { ch: tracks(keys), t: 0, end: o.end ?? Math.max(...keys.map(k => k.t)), out: o.out ?? .3, rel: -1, hold: o.hold, from: {}, rate: o.rate ?? 1 }; const k = this.track; if (this.was) Object.assign(k.from, this.was); delete k.from.sn                                  // a bit that follows a bit starts where that one is
    for (const s of 'LR') { const K = k.ch['f' + s], f = this.feet[s]; if (K && K[0][0] > 0) { const R = this.s.root.x, l = rot(ypr(-R[2]), [f.x - R[0], 0, f.z - R[1]]); K.unshift([K.from, [l[0], -l[2], f.y, wrap((f.yaw - R[2]) * D) / D, f.pitch]]) } }
    return k }
  // one scene takes over from another: the hands do not shoot to their new places. The trunk goes first, then the arm that has less far to go, then the other one; the longer the way, the longer it takes (from .25 s for half the reach of an arm to .48 s).
  // Blows, blocks and dodges do without it
  cut(k = 1) { this.over_ = { t: 0, k, L: { p: [...this.hand.L.x], far: 0 }, R: { p: [...this.hand.R.x], far: 0 } } }
  soft(s, g, dt) { const C = this.over_, c = C?.[s]; if (!c) return g; if (s === 'L') C.t += dt; c.far = Math.max(c.far, len(sub(g, c.p))); const o = C[s === 'L' ? 'R' : 'L'], T = clamp((c.far - .08) * .8, 0, .48) * C.k, wait = c.far > o.far ? .05 : 0; if (C.t > .65) { this.over_ = null; return g } return T < .03 ? g : vmix(c.p, g, smoother((C.t - wait * T / .48) / T)) }
  release(out) { if (this.track && this.track.rel < 0) { this.track.rel = 0; if (out) this.track.out = out } }
  get busy() { return !!this.track && this.track.rel < 0 }
  start(name, o = {}) { this.clip = { name, f: o.from || 0, to: o.to ?? this.clips[name].n, speed: o.speed ?? 1, hold: o.hold, done: false, free: o.free }; this.inert(o.blend ?? .12); this.toClip(o) }
  stop(blend = .34) { if (!this.clip) return; this.clip = null; this.inert(blend); for (const s of 'LR') { const f = this.feet[s]; f.key = null; if (!f.step) { const c = this.shown?.[s]; f.roll = 0; f.y = 0; f.pitch = 0; if (c) { const h = c.ball[1] - this.rig.sole; if (h > .025) { f.y = h; f.x = c.ball[0]; f.z = c.ball[2]; f.pitch = -Math.asin(clamp(rot(c.F, [1, 0, 0])[1], -1, 1)) / D } } } } } // a leg still in the air stays there until somebody puts it down
  untrim(time = .5) { const t = this.trimNow(); this.trim = [0, 0, 0]; this.trimOff = { v: t, t: 0, time } }
  trimNow() { const o = this.trimOff; return o ? this.trim.map((x, i) => x + o.v[i] * (1 - smoother(o.t / o.time))) : this.trim }
  toClip() { const o = {}; this.sample(this.clip.name, this.clip.f, o); for (const s of 'LR') { const f = this.feet[s], c = this.clipFoot(o, s); if (Math.hypot(f.x - c.x, f.z - c.z) > .035 || Math.abs(wrap((f.yaw - c.yaw) * D)) > .16) this.step(s, null, { dur: .22, lift: .05, pre: s === 'L' ? 0 : .10 }); else f.in = { t: 0, x: f.x - c.x, z: f.z - c.z } } }
  inert(time) { this.join = .1; this.offT = Math.max(.02, time); this.offN = 0; this.need = true }
  sample(name, f, o) { const c = this.clips[name]; f = clamp(f, 0, c.n); const a = Math.min(c.n, Math.floor(f)), b = Math.min(c.n, a + 1), k = f - a, n = this.rig.names.length; o.q ??= []; for (let j = 0; j < n; j++) { const q = c.Q[j]; o.q[j] = q ? slerp(q[Math.min(a, q.length - 1)], q[Math.min(b, q.length - 1)], k) : this.rig.q[j] } o.hips = vmix(c.hips[a], c.hips[b], k); return o }
  clipFoot(o, s) { const r = this.rig, R = [this.root[0], this.root[1], this.s.root.x[2]]; r.fk(R, o.hips, o.q); const F = r.frame('foot_' + s), T = r.frame('toe_' + s), h = r.at('thigh_' + s), k = r.at('shin_' + s), p = r.at('foot_' + s), b = r.at('toe_' + s); return { p, F, T, x: b[0], z: b[2], y: Math.max(0, b[1] - r.sole), pitch: -Math.asin(clamp(rot(F, [1, 0, 0])[1], -1, 1)) / D, yaw: yawOf(T) / D, k: unit(perp(sub(k, h), unit(sub(p, h)))) } }
  fromClip(P, o) { const r = this.rig; r.fk([0, 0, 0], o.hips, o.q); r.C = r.frame('spine_03'); const ang = q => { const f = rot(q, [1, 0, 0]), y = Math.atan2(-f[2], f[0]), p = -Math.asin(clamp(f[1], -1, 1)), l = qlog(qmul(qinv(ypr(y / D, p / D)), q)); return [y / D, p / D, l[0] / D] }
    P.pel = ang(r.frame('hips')); P.chest = ang(r.C); P.head = ang(r.frame('head')); for (const s of 'LR') P['h' + s] = ['c', ...this.toChest(r.at('hand_' + s), s)]; P.hR[3] -= .075; P.hL[3] -= .03 } // a little lower than in a fight: here people want to see his face
  toChest(w, s) { const r = this.rig, v = rot(qinv(r.C), sub(w, add(r.X[r.i.spine_03], rot(r.C, r.shoulder)))); return [v[0], -v[2] * SIDE[s], v[1]] }
  world(v, s) { const r = this.rig, [sp, a, b, c] = v; if (sp === 'w') return [a, b, c]; if (sp === 'c') return r.chestPoint([a, b, c], s); if (sp === 'r') return add([this.s.root.x[0] + this.shift[0], 0, this.s.root.x[1] + this.shift[1]], rot(r.R, kv([a, b, c]))); if (sp === 'h') return add(r.X[r.i.head], rot(r.HD, kv([a, b, c]))); return add(r.X[r.i.hips], rot(r.P, kv([a, b, c]))) }
  turn(sp, v, s) { const r = this.rig; return sp === 'w' ? v : rot(sp === 'c' ? r.C : sp === 'h' ? r.HD : sp === 'p' ? r.P : r.R, sp === 'c' ? [v[0], v[2], -v[1] * SIDE[s]] : kv(v)) }
  // ---------- feet
  step(s, to, o = {}) { const f = this.feet[s]; f.key = null; f.in = null; f.step = { t: -(o.pre ?? .10), dur: (o.dur ?? .36) / this.tempo, lift: o.lift ?? .055, from: { x: f.x, z: f.z, yaw: f.yaw, y: f.y, pitch: f.pitch }, to, hard: o.hard ?? .35, heel: o.heel ?? 1, toe: o.toe, k: f.k } }
  plan(dt, clip) {
    const F = this.feet, moving = 'LR'.split('').filter(s => F[s].step)
    if (this.auto && !this.clip && !moving.length && (this.queue -= dt) <= 0) { let best, worst = 0
      for (const s of 'LR') { if (F[s].key) continue; const [x, z, y] = this.stand(s), [ox, oz] = this.stand(s === 'L' ? 'R' : 'L'), e = Math.hypot(F[s].x - x, F[s].z - z) + .25 * ((x - F[s].x) * (x - ox) + (z - F[s].z) * (z - oz)) + .30 * Math.abs(wrap((F[s].yaw - y) * D)) + F[s].y * 3 + Math.abs(F[s].pitch) * .02; if (e > worst) { worst = e; best = s } }
      if (worst > .045) { const m = this.short ? 14 : 34, ahead = clamp(this.root[2] - this.yaw, -m, m), [x, z, y] = this.stand(best, this.base, [this.root[0] + this.shift[0], this.root[1] + this.shift[1], this.yaw + ahead]), far = Math.min(1, worst / .3); this.step(best, { x, z, yaw: y }, { dur: (.30 + .10 * far) * (this.short ? .82 : 1), lift: (.035 + .05 * far) * Math.min(1.8, this.tempo), pre: this.tempo > 1.3 ? .09 : .17, hard: .2 + .3 * far }); this.queue = .03 } }
    this.support = 0
    for (const s of 'LR') { const f = F[s], c = clip?.[s]
      if (f.step) { const p = f.step, to = p.to || c || { x: f.x, z: f.z, yaw: f.yaw }; if (p.to === null && !c) p.to = (([x, z, yaw]) => ({ x, z, yaw }))(this.stand(s)); p.t += dt; if (p.t < p.dur) { this.support = s === 'L' ? -1 : 1; const q = p.to || to; this.over = clamp(Math.hypot(q.x - p.from.x, q.z - p.from.z) / .30, .72, 1) }
        if (p.t <= 0) continue; if (f.off) { p.from.pitch += f.off; f.off = 0 } const u = clamp(p.t / p.dur), e = smoother(clamp((u - .06) / .86)), dist = Math.hypot(to.x - p.from.x, to.z - p.from.z)
        f.x = mix(p.from.x, to.x, e); f.z = mix(p.from.z, to.z, e); f.yaw = p.from.yaw + wrap((to.yaw - p.from.yaw) * D) / D * e
        const up = Math.sin(Math.PI * Math.pow(u, .82)), ey = c ? c.y : 0; f.y = Math.max(0, mix(p.from.y, ey, smooth(ey > .02 ? u : u * 3)) + p.lift * up * up ** .2)
        f.pitch = mix(p.from.pitch, p.toe ?? (c && ey > .02 ? c.pitch : 0), smooth(p.toe || ey > .02 ? u : u * 4)) + p.heel * (26 * Math.sin(Math.PI * clamp(u / .55)) ** 1 * (1 - u) - 13 * smooth((u - .5) / .3) * smooth((1 - u) / .14)) * clamp(dist / .12, .25, 1); f.roll = 0
        if (u >= 1) { f.step = null; f.y = ey; f.pitch = p.toe ?? 0; f.x = to.x; f.z = to.z; f.yaw = to.yaw; if (ey < .02) this.land(s, p.hard) } }
      else if (c) { if (f.in) { f.in.t += dt; if (f.in.t > .25) f.in = null } }
      else if (f.key) { const k = f.key; f.x = k.x; f.z = k.z; f.yaw = k.yaw; f.y = k.y; f.pitch = k.pitch; f.roll = k.roll || 0 } }
  }
  land(s, hard) { this.push.bump.v[0] -= 1.0 * hard; this.push.bump.v[1] += 26 * hard; this.on('step', { side: s, strength: hard, x: this.feet[s].x, z: this.feet[s].z }) }
  // ---------- shove. P = point hit, J = push (1 = a firm shove), both on the stage
  shove(part, P, J) {
    const r = this.rig, p = this.push, c = add(r.at('hips'), [0, .12, 0]), k = cross(sub(P, c), J), side = /_?(L)$/.test(part) ? 'L' : 'R', add3 = (s, v) => { for (let i = 0; i < 3; i++) s.v[i] += v[i] }
    const m = { head: [.95, .9], chest: [1.30, .55], belly: [.9, .4], shoulder: [1.1, .45], arm: [.35, .2], leg: [.25, .15] }[part.split('_')[0]] || [1, .5]
    add3(p.spine, mul([k[0], k[1] * 1.5, k[2]], 15 * m[0])); if (part.startsWith('shoulder')) p.spine.v[1] += k[1] * 6; add3(p.neck, mul(k, -4.2 * m[1])) // the head stays behind at first
    if (part === 'head') { const n = cross(sub(P, r.at('neck')), J); add3(p.neck, [clamp(n[0] * 80, -7.5, 7.5), n[1] * 40, clamp(n[2] * 80 - J[0] * 5.5, -6, 6)]); p.neck.v[0] -= 2.2 * Math.abs(J[2]); this.ant.L.v[0] += J[2] * 16; this.ant.L.v[2] -= J[0] * 22 } // chin up, and over to the side
    if (part === 'belly') { this.fold = 1; p.neck.v[0] += 3.4 * Math.abs(J[2]); p.dip.v[0] -= .9 } // he folds over it
    if (part.startsWith('leg')) { p.dip.v[0] -= 3.6; const f = this.feet[side], q = Math.sign(J[0]) || 1; this.knock = { s: side, x: q, t: 0 }; if (!f.step && !this.clip && !f.key) { this.step(side, { x: f.x + q * .11, z: f.z + .04, yaw: f.yaw }, { dur: .26, pre: .15, lift: .10, hard: .6 }); this.queue = .62 } p.hip.v[0] += q * .5 } // the knee is knocked out from under him, and the foot goes after it to catch him
    const b = part.startsWith('leg') ? .5 : part.startsWith('arm') ? .25 : 1; add3(p.hip, [J[0] * 1.55 * b, -.2 * b, J[2] * (part === 'chest' ? 1.9 : 1.45) * b])
    for (const s of 'LR') { const own = s === side && /^(arm|shoulder)/.test(part), a = cross([0, -1, 0], J); add3(p[s], mul(a, own ? -15 : 6)) }
    if (/head|chest|belly/.test(part)) { const o = Math.abs(J[2]); p.L.v[2] += 5.5 * o; p.R.v[2] -= 5.5 * o; if (part !== 'belly') { p.dip.v[0] -= 1.3 * o } } // from the front: the arms fly out, the knees give
    this.ant.L.v[0] += J[2] * 9; this.ant.R.v[2] -= J[0] * 9
  }
  // later: the ribcage goes first, the feet follow when the weight is already on its way
  stagger(x, z, back = 1.1, later = 0) { if (later) { this.late = { t: later, x, z, back }; return } this.shift[0] += x; this.shift[1] += z; const l = Math.hypot(...this.shift), m = .50; if (l > m) this.shift = this.shift.map(v => v * m / l); this.shiftBack = back; this.queue = 0 }
  blink(n = 1) { this.eye.blink = 0; this.eye.more = n - 1 }

  // ---------- one frame
  tick(dt) {
    this.t += dt; const t = this.t, r = this.rig, S = this.s, P = this.base, calm = this.calm ? .35 : 1
    const turnBy = 125 * this.tempo * dt; this.yaw += clamp(this.root[2] - this.yaw, -turnBy, turnBy)
    if (this.late && (this.late.t -= dt) <= 0) { const l = this.late; this.late = null; this.stagger(l.x, l.z, l.back) }
    if (this.shiftBack > 0 && (this.shiftBack -= dt) <= 0) { this.shift = [0, 0]; this.queue = .05 }
    // idle life: breath, weight from leg to leg, small servo corrections
    const n = (f, s) => noise(t * f, this.seed + s), life = this.life, br = Math.sin(TAU * (t * .235 + .12 * n(.11, 1))), br2 = Math.sin(TAU * (t * .235 + .12 * n(.11, 1)) - .7)
    const W = this.weight; if ((W.next -= dt) < 0) { W.side = -W.side; W.next = this.rand.in(2.6, 7) } W.x.step([W.side], dt); const w = W.x.x[0] * life * calm + n(.31, 2) * .25 * life
    const V = this.servo; if ((V.next -= dt) < 0) { V.next = this.rand.in(.5, 2.8); if (this.rand() < .6) V.a = [this.rand.in(-2.2, 2.2), this.rand.in(-1.8, 1.8), this.rand.in(-2, 2)]; else V.b = [this.rand.in(-6, 6), this.rand.in(-6, 6)]; this.on('servo', { strength: .2 }) } V.n.step(V.a, dt); V.h.step(V.b, dt)
    if (this.trimOff && (this.trimOff.t += dt) >= this.trimOff.time) this.trimOff = null; const trim = this.trimNow(); const L = life * calm, idle = { root: [this.root[0], this.root[1], this.yaw],
      hip: [P.hip[0] + trim[0] + .006 * n(.4, 3) * L, P.hip[1] + trim[1] + .040 * w, P.hip[2] + trim[2] - .008 * Math.abs(w) + .004 * br * L], pel: [P.pel[0] + 2.2 * w + 1.5 * n(.23, 4) * L, P.pel[1] + .6 * br * L, P.pel[2] + 2.8 * w],
      chest: [P.chest[0] - 3 * w + 2.5 * n(.19, 5) * L, P.chest[1] - 1.5 * br * L + .8 * n(.5, 6) * L, P.chest[2] - 3.4 * w], head: [P.head[0] + V.n.x[0] * L + 2 * n(.27, 7) * L, P.head[1] + .7 * br2 * L + V.n.x[1] * L, P.head[2] + V.n.x[2] * L - .8 * w], jaw: [P.jaw[0]], puff: [.05 * br * L], plate: [1.2 * br * L],
      wL: [P.wL[0] + V.h.x[0] * L, P.wL[1] + 3 * n(.3, 8) * L, P.wL[2]], wR: [P.wR[0] + V.h.x[1] * L, P.wR[1] + 3 * n(.33, 9) * L, P.wR[2]], uL: [P.uL[0] + 1.2 * n(.2, 10) * L, P.uL[1] + (2 * br + 1.5 * n(.17, 11)) * L], uR: [P.uR[0] + 1.2 * n(.21, 12) * L, P.uR[1] + (2 * br + 1.5 * n(.16, 13)) * L], eL: P.eL, eR: P.eR,
      gL: P.gL.map((g, i) => clamp(g + .13 * L * Math.max(0, n(.35, 20) * 2 - .6) * Math.sin(t * 5 - i * .8))), gR: P.gR.map((g, i) => clamp(g + .13 * L * Math.max(0, n(.32, 30) * 2 - .6) * Math.sin(t * 5.3 - i * .8))) }
    const hands = {}; for (const s of 'LR') { const b = P['h' + s], q = s === 'L' ? 14 : 17; hands[s] = [b[0], b[1] + .012 * n(.3, q) * L, b[2] + .010 * n(.27, q + 1) * L * (b[0] === 'c' || s === 'L' ? 1 : -1), b[3] + (.012 * n(.24, q + 2) + .005 * br) * L] }
    // keyed bit on top
    const T = this.track; let k = 0, sn = 1, lookW = 1, aims = { L: null, R: null }
    if (T) { T.t += dt * T.rate; if (T.rel >= 0) { T.rel += dt; if (T.rel >= T.out) this.track = null } else if (T.t >= T.end && !T.hold) T.rel = 0; k = T.rel < 0 ? 1 : 1 - smooth(T.rel / T.out) }
    const now = {}, val = (c, base) => { // the bit's value for a channel, laid over what he would do anyway
      const K = T?.ch[c], from = T?.from[c]; if (!K && !from) return base
      let v; if (K) { const tt = T.t + .05, start = from ?? base; v = tt >= K[0][0] ? curve(K, tt) : vmix(start, K[0][1], lead(K, tt)) } else v = vmix(from, base, smooth(T.t / .5))
      return now[c] = vmix(base, v, k) }
    // a held pose lives on: he breathes in it, his weight wanders a little over his feet, and now and then he corrects himself
    let slow = 0; if (T) { let m = 0; for (const c of ['hip', 'pel', 'chest', 'head']) { const K = T.ch[c]; if (K && T.t + .05 < K[K.length - 1][0]) { const a = curve(K, T.t + .05), b = curve(K, T.t - .10), u = c === 'hip' ? 260 : 1; for (let i = 0; i < 3; i++) m = Math.max(m, Math.abs(a[i] - b[i]) * u) } } slow = 1 - smooth((m - .8) / 3) }
    this.held = clamp((this.held || 0) + (slow > .5 ? dt / .45 : -dt / .25) * (T ? 1 : 0)); const H0 = smooth(this.held) * life * calm, one = !!(T?.ch.fL || T?.ch.fR), sx = one ? .45 : 1
    const LIVE = T ? { hip: [.010 * n(.55, 61) * H0, .024 * sx * (n(.42, 62) + .35 * Math.sin(t * 1.9)) * H0, (.006 * br - .006) * H0], pel: [1.6 * n(.4, 63) * H0, .8 * br * H0, 1.5 * sx * n(.42, 62) * H0], chest: [2.2 * n(.33, 64) * H0, (-1.9 * br + 1.0 * n(.6, 65)) * H0, -1.9 * sx * n(.42, 62) * H0], head: [(1.6 * n(.45, 66) + V.n.x[0]) * H0, (.9 * br2 + V.n.x[1]) * H0, V.n.x[2] * H0], uL: [0, 2.2 * br * H0], uR: [0, 2.2 * br * H0], wL: [V.h.x[0] * .6 * H0, 0, 0], wR: [V.h.x[1] * .6 * H0, 0, 0] } : null
    if (T) { for (const c of NUM) if (c !== 'root') { idle[c] = val(c, idle[c]); const l = LIVE[c]; if (l && now[c]) idle[c] = idle[c].map((x, i) => x + l[i] * k) } sn = val('sn', [1])[0]; lookW = val('look', [1])[0]; this.look.key = val('tilt', [0])[0]; this.look.nod = [val('nod', [0])[0], val('shake', [0])[0]]; for (const c of ['lid', 'iris', 'focus', 'heat']) idle[c] = val(c, [].concat(this.eye.goal[c])) } else { this.look.key = 0; this.look.nod = null }
    this.eyeKey = T ? idle : null
    this.g = idle; const c = this.c ??= { hand: {}, el: {}, wr: {}, up: {}, grip: {}, aim: {} }
    for (const q of NUM) S[q].step(idle[q], dt, HZ[q][0] * (q === 'root' ? 1 : sn))
    c.root = [S.root.x[0] + this.shift[0], S.root.x[1] + this.shift[1], S.root.x[2]]; this.shf ??= new Spring([0, 0], 2.0, .8); const sh = this.shf.step(this.shift, dt); c.root[0] = S.root.x[0] + sh[0]; c.root[1] = S.root.x[1] + sh[1]
    c.hip = [...S.hip.x]; c.pel = S.pel.x; c.chest = S.chest.x; c.head = S.head.x; c.jaw = S.jaw.x[0] + 11 * (this.talk || 0); c.plate = S.plate.x[0] + 4 * (this.talk || 0); this.puff = S.puff.x[0]
    for (const s of 'LR') { c.el[s] = S['e' + s].x; c.wr[s] = S['w' + s].x; c.up[s] = S['u' + s].x; c.grip[s] = S['g' + s].x
      const K = T?.ch['h' + s], from = T?.from['h' + s], A = T?.ch['a' + s]; c.aim[s] = null
      c.hand[s] = rig => { const own = this.world(hands[s], s), at = q => this.world(q, s); let goal = own
        if (K || from) { const tt = T.t + .05; let p
          if (!K) p = vmix(at(from), own, smooth(T.t / .5)); else if (tt < K[0][0]) p = vmix(from ? at(from) : own, at(K[0][1]), lead(K, tt))
          else { let i = 0; while (i < K.length - 1 && K[i + 1][0] <= tt) i++; if (i === K.length - 1) p = at(K[i][1]); else if (K.every(q => q[1][0] === K[0][1][0])) p = at([K[0][1][0], ...curve(K.map(q => [q[0], q[1].slice(1), q[2]]), tt)]); else { const u = (tt - K[i][0]) / (K[i + 1][0] - K[i][0]); p = vmix(at(K[i][1]), at(K[i + 1][1]), K[i + 1][2] === 'hit' ? u * u * (2 - u) : smooth(u)) } }
          goal = vmix(own, p, k); now['h' + s] = ['c', ...this.toChest(goal, s)] }
        const U = this.tug; if (U?.s === s) { const a = rig.at('upperarm_' + s), v = sub(U.p, a), l = len(v), m = .66; goal = vmix(goal, l > m ? add(a, mul(v, m / l)) : U.p, U.k) } // somebody has him by the hand (fingers.js)
        const x = this.hand[s].step(this.soft(s, this.toChest(goal, s), dt), dt, HZ.hL[0] * (this.over_ ? Math.min(sn, 1.3) : sn)); if (A) this.aimGoal(s, [A, T.t + .05, k], dt, sn); else this.aim[s].step([...this.aim[s].x.slice(0, 6), 0], dt, 3)
        const a = this.aim[s].x; if (a[6] > .01) c.aim[s] = { dir: this.turn('c', a.slice(0, 3), s), palm: this.turn('c', a.slice(3, 6), s), k: a[6] }
        return this.under(rig.chestPoint(x, s), s) } }
    // feet of a playing clip, before the rig is used for the pose
    let clipQ = null, cf = null; const C = this.clip
    if (C) { C.f = Math.min(C.to, C.f + dt * 30 * C.speed); clipQ = this.sample(C.name, C.f, this.co ??= {}); if (C.f >= C.to && !C.hold) C.done = true; cf = { L: this.clipFoot(clipQ, 'L'), R: this.clipFoot(clipQ, 'R') } }
    // foot keys: [forward, left, up, yaw, pitch] from the root, given on the bit as fL / fR
    for (const s of 'LR') { const K = T?.ch['f' + s], f = this.feet[s]; if (K && T.rel < 0) { const q = curve(K, T.t + .05), R = S.root.x, p = rot(ypr(R[2]), [q[0], 0, -q[1]]); f.step = null; f.key = { x: R[0] + p[0], z: R[1] + p[2], y: Math.max(0, q[2]), yaw: R[2] + q[3], pitch: q[4] || 0 } } else f.key = null }
    this.was = now
    this.plan(dt, cf)
    const push = this.push; for (const q in push) push[q].step(push[q].x.length < 3 ? ZERO[push[q].x.length] : ZERO[3], dt); this.fold = Math.max(0, (this.fold || 0) - dt * 1.15)
    const lean = this.lean(dt, !C)
    r.pose(c); const loc = r.finish(this.pl ??= []); let q = loc, hips = rot(qinv(r.R), sub(r.X[r.i.hips], r.X[0]))
    if (clipQ) { q = clipQ.q; hips = clipQ.hips }
    // inertial blend: what is left of the old motion dies away over the new one
    if (this.need && this.last) { this.need = false; const v = dt || 1 / 60; for (let j = 1; j < q.length; j++) { if (r.free[j]) continue; const now = this.last.q[j], o = qlog(qmul(now, qinv(q[j]))), pv = this.last.v?.[j] || [0, 0, 0]; this.off[j] = [o, pv] } this.offH = [sub(this.last.hips, hips), this.last.hv || [0, 0, 0]]; this.offN = 0 }
    let use = q; if (this.offH) { const w = 4.7 / this.offT, h = dt / 2, ease = (o, v) => { for (let n = 0; n < 2; n++) for (let i = 0; i < 3; i++) { v[i] += (-w * w * o[i] - 2 * w * v[i]) * h; o[i] += v[i] * h } }; this.offN += dt; use = this.uq ??= []; for (let j = 0; j < q.length; j++) { const o = this.off[j]; if (o) { ease(o[0], o[1]); use[j] = qmul(qvec(o[0]), q[j]) } else use[j] = q[j] } ease(...this.offH); hips = add(hips, this.offH[0]); if (this.offN > this.offT * 2.2) { this.offH = null; this.off.fill(null) } }
    if (this.last?.q?.length && dt > 0) { const v = this.lv ??= []; for (let j = 0; j < q.length; j++) v[j] = r.free[j] ? null : mul(qlog(qmul(use[j], qinv(this.last.q[j]))), 1 / dt); this.last.v = v; this.last.hv = mul(sub(hips, this.last.hips), 1 / dt) }
    this.last = { q: use.map(x => x), hips: [...hips], v: this.last?.v, hv: this.last?.hv }
    // everything below is laid over whichever source is playing
    const Ri = qinv(r.R), H = add(add(hips, rot(Ri, add(push.hip.x, [lean[0], 0, lean[1]]))), [0, push.bump.x[0] + push.dip.x[0], 0]), sp = push.spine.x, bumpP = rot(r.R, [0, 0, -push.bump.x[1] * D - .85 * smooth(this.fold) * smooth((1 - this.fold) / .18)]), e3 = v => qvec(mul(v, 1)), third = add(mul(sp, .34), mul(bumpP, .33))
    const lim = v => { const l = len(v), m = .62; return l > 1e-6 ? mul(v, m * Math.tanh(l / m) / l) : v }
    const feet = {}; for (const s of 'LR') { const f = this.feet[s], c = cf?.[s]; if (c && !f.step) { const k = f.in ? 1 - smooth(f.in.t / .25) : 0; const sp = f.cx == null || !dt ? 0 : Math.hypot(c.x - f.cx, c.z - f.cz) / dt; f.cx = c.x; f.cz = c.z; f.cl = mix(f.cl || 0, c.y < .05 ? .05 * smooth((sp - .3) / .8) : 0, 1 - Math.exp(-dt * 60)) // a foot that shoots along the floor in a lunge leaves it a little
        feet[s] = { p: add(f.in ? add(c.p, [f.in.x * k, 0, f.in.z * k]) : c.p, [0, f.cl, 0]), F: c.F, T: c.T, k: c.k, kw: .9 }; f.x = c.x; f.z = c.z; f.yaw = c.yaw; f.y = 0; f.pitch = 0 } else { f.cx = null; f.cl = 0; feet[s] = r.foot(s, f.x, f.z, f.y, f.yaw, f.pitch, f.roll) } }
    r.R = ypr(c.root[2]); r.X[0] = [c.root[0], 0, c.root[1]]; r.G[0] = qmul(r.R, r.B[0]); r.X[r.i.hips] = add(r.X[0], rot(r.R, H)); r.G[r.i.hips] = qmul(r.G[0], use[r.i.hips])
    for (const s of 'LR') { const f = this.feet[s], still = !cf && !f.key && (!f.step || f.step.t <= 0), want = still ? r.heel(s, f) : 0; f.off = still ? mix(f.off || 0, want, 1 - Math.exp(-dt * 26)) : 0; if (f.off > .3) feet[s] = r.foot(s, f.x, f.z, f.y, f.yaw, f.pitch + f.off, f.roll) }
    this.join = Math.max(0, (this.join || 0) - dt); this.footGuard(feet, dt); const sink = (k, m) => { const was = this[k] || 0; return this[k] = clamp(clamp(r.settle(feet), 0, m), was - dt * (this.tempo > 2 ? .35 : .75), was + dt * 1.1) }; H[1] -= sink('sink', .16); // he comes up again no faster than legs can lift him
    this.hipGuard(H, dt); H[1] -= sink('sink2', .10)
    const extra = { spine_01: e3(lim(third)), spine_02: e3(lim(third)), spine_03: e3(lim(third)), upperarm_L: e3(lim(push.L.x)), upperarm_R: e3(lim(push.R.x)) }
    r.fk(c.root, H, use, extra, (name, k) => this.gaze(name, k, dt, lookW))
    const N = this.knock; if (N && (N.t += dt) > .75) this.knock = null; r.knock = this.knock && { s: N.s, x: N.x, k: smooth(N.t / .07) * (1 - smooth((N.t - .24) / .5)) }
    for (const s of 'LR') r.legIK(s, feet[s]); this.carry?.(r, dt) // something in his hands
    this.shown = feet; for (const s of 'LR') { const f = feet[s]; f.ball = [...r.at('toe_' + s)]; const g = this.s['g' + s].x, up = rot(r.G[r.i['hand_' + s]], [0, mix(.20, .13, clamp((g[1] + g[2] + g[3]) / 3)), 0])[1]; this.tip[s] = mix(this.tip[s], Math.max(.07, up + .03), 1 - Math.exp(-dt * 12)) } r.finish(this.out); this.smoothTurns(dt, !!clipQ); this.rootNow = c.root; this.hipsNow = H; this.eyes(dt); this.antennae(dt)
    return this
  }
  // nothing important leaves the picture: a hand stops one hand's length under the edge of the page, and the elbow gives way. roof(p) = how high the page goes at that depth
  under(p, s) { if (!this.roof || this.carry) return p; const m = .10, l = this.roof(p) - this.tip[s] - m, e = p[1] - l; return e > 0 ? [p[0], l + m * Math.tanh(e / m), p[2]] : p }
  // ---------- guards: whatever happens above, nothing on the screen may jump from one frame to the next. A jump becomes an offset that dies away.
  // A step is a jump when it is much longer than the one before it. Clips of the game may hit hard, so they get more room.
  footGuard(feet, dt) {
    const G = this.fg ??= {}; for (const s of 'LR') { const f = feet[s], c = this.clip, open = !c || this.join > 0, g = G[s] ??= { p: sub(f.p, rot(f.F, this.rig.ankle[s])), F: f.F, d: 0, w: 0, v: [0, 0, 0], o: [0, 0, 0], ov: [0, 0, 0], r: [0, 0, 0], rv: [0, 0, 0] }
      // measured at the ball of the foot, so that rolling over the toes is no jump and never pushes them into the floor
      const st = this.feet[s].step, quick = st?.to && st.t > 0 ? Math.hypot(st.to.x - st.from.x, st.to.z - st.from.z) / st.dur / 45 : 0, A = this.rig.ankle[s], sole = this.rig.sole, ball = sub(f.p, rot(f.F, A)), low = ball[1] < sole + .02 && g.p[1] < sole + .02
      if (dt && open && len(sub(add(ball, g.o), g.p)) > g.d * 1.8 + (c ? .06 : quick > .035 ? quick : low ? .012 : .035)) { g.o = sub(add(g.p, mul(g.v, dt * .9)), ball); g.ov = [0, 0, 0] }
      if (dt && open && len(qlog(qmul(qmul(qvec(g.r), f.F), qinv(g.F)))) > g.w * 1.8 + (c || this.tempo > 2 ? .7 : .16)) { g.r = qlog(qmul(g.F, qinv(f.F))); g.rv = [0, 0, 0] }
      ease2(g.o, g.ov, dt, 15); ease2(g.r, g.rv, dt, 15); let b = ball; if (len(g.o) > 1e-4 || len(g.r) > 1e-4) { const q = qvec(g.r); b = add(ball, g.o); if (b[1] < sole - .006) b[1] = Math.min(ball[1], sole - .006); f.F = qmul(q, f.F); f.T = qmul(q, f.T); f.p = add(b, rot(f.F, A)) }
      if (dt) { const m = sub(b, g.p); g.v = mul(m, 1 / dt); g.d = len(m); g.w = len(qlog(qmul(f.F, qinv(g.F)))) } g.p = b; g.F = f.F } }
  hipGuard(H, dt) { const r = this.rig, w = add(r.X[0], rot(r.R, H)), g = this.hg ??= { p: w, d: 0, v: [0, 0, 0], o: [0, 0, 0], ov: [0, 0, 0] }; if (dt && (!this.clip || this.join > 0) && len(sub(add(w, g.o), g.p)) > g.d * 1.6 + (this.clip ? .055 : .016)) { g.o = sub(add(g.p, mul(g.v, dt * .9)), w); g.ov = [0, 0, 0] }
    ease2(g.o, g.ov, dt, 11); const l = rot(qinv(r.R), g.o); for (let i = 0; i < 3; i++) H[i] += l[i]; const q = add(w, g.o); if (dt) { const m = sub(q, g.p); g.v = mul(m, 1 / dt); g.d = len(m) } g.p = q }
  smoothTurns(dt, clip) { const r = this.rig, o = this.out, G = this.tg ??= { q: [], w: [], o: [], v: [] }, eps = clip ? .55 : .20; this.guarded ??= r.names.map((n, k) => !r.free[k] && !/^(root|hips|thigh|shin|foot|toe)/.test(n) ? k : -1).filter(k => k >= 0)
    for (const k of this.guarded) { const was = G.q[k]; let q = o[k]; if (was && dt) { const v = G.w[k] || [0, 0, 0], off = G.o[k] ??= [0, 0, 0]; if (len(off) > 1e-4) q = qmul(qvec(off), q); if (len(qlog(qmul(q, qinv(was)))) > len(v) * 1.8 + eps) { G.o[k] = qlog(qmul(qmul(qvec(mul(v, .9)), was), qinv(o[k]))); G.v[k] = [0, 0, 0] }
        ease2(G.o[k], G.v[k] ??= [0, 0, 0], dt, 17); q = len(G.o[k]) > 1e-4 ? qmul(qvec(G.o[k]), o[k]) : o[k]; if (!clip) { const m = qlog(qmul(q, qinv(was))), l = len(m), cap = .52; if (l > cap) { q = qmul(qvec(mul(m, cap / l)), was); G.o[k] = qlog(qmul(q, qinv(o[k]))); G.v[k] = [0, 0, 0] } } G.w[k] = qlog(qmul(q, qinv(was))) } G.q[k] = q; o[k] = q } r.twistsOf(o) }
  lean(dt, on) { // the pelvis goes over the foot that carries the weight
    const a = this.feet.L, b = this.feet.R, m = this.leanS ??= new Spring([0, 0], 2.6, .75), k = this.support, f = k < 0 ? b : a; let x = (a.x + b.x) / 2, z = (a.z + b.z) / 2; if (k) { const o = .50 * (this.over ?? 1); x = mix(x, f.x, o); z = mix(z, f.z, o) }
    const p = this.stand('L'), q = this.stand('R'); return m.step(on ? [clamp(x - (p[0] + q[0]) / 2, -.16, .16), clamp(z - (p[1] + q[1]) / 2, -.16, .16)] : [0, 0], dt) }
  aimGoal(s, [K, tt, w], dt, sn) { if (tt < K.from && this.aim[s].x[6] < .02) return this.aim[s].step([...this.aim[s].x.slice(0, 6), 0], dt); let i = 0; while (i < K.length - 1 && K[i + 1][0] <= tt) i++; const conv = v => { if (!v || v === 1 || !v.length || v[0] === 0) return null; const r = this.rig, a = this.turn(v[0], v.slice(1, 4), s), b = this.turn(v[0], v.slice(4, 7), s), q = x => { const l = rot(qinv(r.C), x); return [l[0], -l[2] * SIDE[s], l[1]] }; return [...q(a), ...q(b)] }
    const a = conv(K[i][1]), b = conv(K[Math.min(i + 1, K.length - 1)][1]), u = i + 1 < K.length ? smooth((tt - K[i][0]) / (K[i + 1][0] - K[i][0])) : 1, cur = this.aim[s].x.slice(0, 6), g = a && b ? vmix(a, b, u) : a || b || cur, k = mix(a ? 1 : 0, b ? 1 : 0, u) * w
    if (this.aim[s].x[6] < .02) { this.aim[s].x.splice(0, 6, ...g); for (let j = 0; j < 6; j++) this.aim[s].v[j] = 0 } this.aim[s].step([...g, k], dt, 4.5 * sn) }
  // ---------- gaze: lens first, then head, then chest; each with its own delay, limit and overshoot
  gaze(name, k, dt, keyed) {
    const r = this.rig, L = this.look
    if (name === 'spine_03') { const y = L.chest.x[0], p = L.chest.x[1]; r.G[k] = qmul(qmul(qaxis([0, 1, 0], y), qaxis(rot(r.R, [0, 0, 1]), -p)), r.G[k]); return }
    if (name === 'neck') { r.G[k] = qmul(qvec(mul(this.push.neck.x, .4)), r.G[k]); return }
    if (name !== 'head') return
    const A = r.frame('head'), Ch = r.frame('spine_03'), w = L.w * keyed, eyeP = add(r.X[k], rot(this.headNow || A, [.16, .10, 0]))
    let dir = L.goal ? unit(sub(L.goal, eyeP)) : rot(A, [1, 0, 0]); const loc = rot(qinv(Ch), dir); let y = Math.atan2(-loc[2], loc[0]), p = -Math.atan2(loc[1], Math.hypot(loc[0], loc[2])); y = soft(y, L.far || 1.35); p = p > 0 ? soft(p, .80) : soft(p, L.up || 1.0)
    // the head follows only when the lens alone would have to strain
    const dy = y - L.aim[0], dp = p - L.aim[1], e = Math.hypot(dy, dp); L.wait = e > .09 ? (L.wait || 0) + dt : Math.max(0, (L.wait || 0) - dt * 2); const snap = (L.snap = Math.max(0, (L.snap || 0) - dt)) > 0; if (L.wait > .10 || e > .5 || snap) { const s = 1 - Math.exp(-dt * (L.quick || (snap ? 24 : 9))); L.aim[0] += dy * s; L.aim[1] += dp * s }
    L.head.step(L.aim, dt, L.hz || (snap ? 3.0 : 1.9), snap ? .50 : .56) // a long way across the screen: quick, and a little too far
    const free = this.clip ? 0 : w, far = Math.max(0, Math.abs(L.aim[0]) - .14) * Math.sign(L.aim[0]); L.chest.step([far * .52 * free * (this.calm ? .5 : 1), L.aim[1] * .16 * free], dt) // the chest goes along a little; not in a clip of the game, its blows are aimed
    const own = qlog(qmul(qinv(Ch), A)), want = qmul(Ch, qmul(qaxis([0, 1, 0], L.head.x[0]), qaxis([0, 0, 1], -L.head.x[1]))), tilt = L.roll.step([(L.tilt + (L.key || 0)) * D], dt)[0]
    let h = slerp(A, want, w); h = qmul(h, qaxis([1, 0, 0], tilt)); if (L.nod || L.nods) { const n = (L.nods ??= new Spring([0, 0], 3.6, .6)).step(L.nod || [0, 0], dt); h = qmul(h, qmul(qaxis([0, 1, 0], n[1] * D), qaxis([0, 0, 1], -n[0] * D))); if (!L.nod && Math.abs(n[0]) + Math.abs(n[1]) < .01) L.nods = null } // yes and no (keys nod, shake): the helmet moves, the lens stays where it looks
     h = qmul(qvec(mul(this.push.neck.x, .6)), h); r.G[k] = qmul(h, r.B[k]); const nk = r.i.neck; r.G[nk] = qmul(slerp(r.frame('neck'), h, .35), r.B[nk]); r.X[k] = add(r.X[nk], rot(r.G[nk], r.p[k])); this.headNow = h; this.eyeAt = add(r.X[k], rot(h, [.16, .10, 0]))
    // lens
    L.jn -= dt; if (L.jn < 0) { L.jn = this.rand.in(.25, 1.3); L.jit = [this.rand.in(-.018, .018), this.rand.in(-.014, .014)] }
    const l = rot(qinv(h), L.glimpse ? unit(sub(L.glimpse, eyeP)) : dir), ey = clamp(Math.atan2(-l[2], l[0]), -.42, .42), ep = clamp(-Math.atan2(l[1], Math.hypot(l[0], l[2])), -.34, .34), lw = Math.max(w, L.eyeW ?? .75); L.eye.step([(ey + L.jit[0]) * lw, (ep + L.jit[1]) * lw], dt)
  }
  // ---------- lens: lids, iris, focus, colour
  eyes(dt) {
    const E = this.eye, g = E.goal, K = this.eyeKey, v = (n, b) => [].concat(K ? K[n] : b); let lid = v('lid', g.lid)
    E.next -= dt; if (E.next < 0) { E.next = this.rand() < .18 ? .3 : this.rand.in(1.8, 6.5); if (!E.stare) this.blink() }
    if (E.blink >= 0) { E.blink += dt; const b = E.blink, c = b < .07 ? smooth(b / .07) : b < .11 ? 1 : 1 - smooth((b - .11) / .13); E.shut = c; if (b > .24) { E.shut = 0; if (E.more > 0) this.blink(E.more); else E.blink = -1 } } else E.shut = 0
    E.lid.step(lid, dt); E.iris.step(v('iris', clamp(g.iris + .05 * noise(this.t * 1.7, 91))), dt); E.focus.step(v('focus', g.focus + .22 * noise(this.t * .6, 92)), dt); E.heat.step(v('heat', g.heat), dt)
  }
  antennae(dt) { for (const s of 'LR') { const a = this.rig.at('spine_03'), f = this.rig.frame('spine_03'), p = add(a, rot(f, [-.15, .62, s === 'L' ? -.12 : .12])), o = this.antV[s] ??= { p, v: [0, 0, 0] }, v = dt ? mul(sub(p, o.p), 1 / dt) : [0, 0, 0], ac = dt ? mul(sub(v, o.v), 1 / dt) : [0, 0, 0]; o.p = p; o.v = v; const l = rot(qinv(f), ac), S = this.ant[s], c = 220; S.v[0] += clamp(-l[2] * 1.2, -c, c) * dt; S.v[2] += clamp(l[0] * 1.2, -c, c) * dt; S.step([0, 0, 0], dt); const m = .5; S.x = S.x.map(x => soft(x, m)) } }
}
