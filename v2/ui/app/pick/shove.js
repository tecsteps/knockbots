// The change on the large stage: the new robot comes up from behind the row on the inner side, runs into the old one and shoves him out; the old one sees him coming, folds around the blow, stumbles off and has a last word.
// Nothing here is timed to look like a contact: every picture the outlines of both bodies are measured (skin points on the real models), the blow falls when they meet, and from then on nobody is ever pushed into the other.
// All places are outward metres (s) from the new one's place: below 0 he is on the inner side, above 0 on the outer. life.js runs it: step, then pose both, then touch.
import * as THREE from 'three'
import { smooth } from '../alive/math.js'
import { b, go, wag, hop, walk, ears, wings, hood } from './acts.js'
const max = Math.max, min = Math.min, abs = Math.abs, clamp = (x, a, c) => max(a, min(c, x))
export const MASS = { echo: 1, halo: 1, viper: 1.1, ronin: 1.3, volt: 1.8, anubis: 1.8, onyx: 2, frost: 2.2, brass: 2.7, titan: 3 }
const HALF = { titan: .62, onyx: .6, brass: .6, frost: .5, halo: .3, volt: .5, echo: .3, ronin: .34, viper: .34, anubis: .36 } // about half as wide as he is deep; only says where the run begins (and where pictures touch)

// How each of them shoves. v metres a second, spin where he looks at the blow (0 as he stands, 58 the viewer, 117 straight at the other), with: which parts may touch, push seconds until he stands in his place.
// u(u, q): q.t since he came, q.h since the blow (below 0 before), q.dy how much higher the other one's chest is, in arm lengths
export const KIND = {
  volt: { v: 3, spin: 62, push: .3, blow: 'clank', u(u, q) { // a swing of the hip, and the pose that was the point of it
    const w = b(q.h, -.16, .16, .08), a = go(q.h, .22, .4); u.side = .1 * b(q.t, .05, .3) * (q.h < -.16) - .3 * w; u.tilt = -16 * w; u.hand('R', 'flex', 1 - a, [0, .1, .25]); u.hand('L', 'hip', 1)
    if (a) { u.both('flex', a * b(q.h, .2, 1.35, .2)); u.turn = 14 * b(q.h, .5, 1.2); u.hp = -10 * a; if (q.h > 1.3) u.hand('R', 'me', b(q.h, 1.3, 1.8, .1)) } } },
  ronin: { v: 2.8, spin: 112, arm: 'R', push: .4, blow: 'bump', u(u, q) { // one straight thrust as with the sheath, then the bow and the hat
    const w = b(q.h, -.1, .3, .07); u.hand('R', 'hip', 1); if (q.h > -.22) u.hand('R', 'thrust', b(q.h, -.2, .34, .08), [.12 * w - .3 * (1 - w), 0, q.dy]); u.hand('L', 'hip', 1); u.lean = 7 + 10 * w - 14 * min(0, q.dy); u.up = -.06 * w; u.turn = 16 * w
    if (q.h > .55) { u.lean = 24 * b(q.h, .55, 1.1, .16); u.hp = 12 * b(q.h, .55, 1.1); u.both('low', b(q.h, .5, 1.1), [.06, -.05, 0]); u.hand('R', 'hat', b(q.h, 1.12, 1.8)) } } },
  halo: { v: 2.1, spin: 105, arm: 'R', push: .55, glide: 1, blow: 'bump', u(u, q) { // one finger
    u.y = .1 * (1 - go(q.h, .6, 1.2)); u.hand('R', 'point', b(q.t, .08, 9) * (1 - go(q.h, .42, .6)), [.06, 0, .02 + q.dy]); u.hand('L', 'low', 1, [0, .2, .1]); u.hp = 5; u.hr = 9 * b(q.h, -.2, .4); u.lean = -4 - 26 * min(0, q.dy) * (1 - go(q.h, .3, .6)); wings(u, 22 * b(q.t, 0, 9) * (1 - go(q.h, .3, 1.2)) + 6 * wag(q.t, 3))
    if (q.h > .5) { u.hand('R', 'wipe', b(q.h, .55, 1.25), [0, 0, 0], [16 * wag(q.h, 3.4), 0]); u.look = q.h < 1 ? 'down' : 'you' } } },
  titan: { v: 2.5, spin: 34, push: .34, blow: 'blow', u(u, q) { // waves to you, does not look where he goes, and is so sorry
    u.look = q.h < .1 ? 'you' : q.h < 1.25 ? 'him' : 'you'; u.hand('R', 'wave', 1 - go(q.h, 0, .1), [0, 0, -.1], [0, 24 * wag(q.t, 2.4)]); u.side = -.12 * b(q.h, -.2, .1); u.tilt = -5 * b(q.h, -.2, .12)
    if (q.h > .08) { u.spin0 = 88 * b(q.h, .1, .95, .16); u.both('stop', b(q.h, .14, .75, .1), [-.12, .06, 0]); u.lean = -8 * b(q.h, .08, .3, .08) + 6 * b(q.h, .35, 1.1); u.up = -.05 * b(q.h, .3, 1.1); u.both('shrug', b(q.h, .85, 1.6, .16)); u.hp = 9 * b(q.h, 1.1, 1.8) } } },
  viper: { v: 3.1, spin: 118, arm: 'R', push: .36, low: 1, blow: 'bump', u(u, q) { // low, a foot behind his, one soft hand on the chest
    const w = b(q.h, -.12, .32, .08); u.up = -.04 * (1 - go(q.h, .3, .7)); u.lean = 7 * (1 - go(q.h, .3, .6)); u.tilt = 8 * w; u.hand('R', 'stop', b(q.t, .1, 9) * (1 - go(q.h, .3, .5)), [.04 + .16 * w, 0, .1 + q.dy]); u.hand('L', 'claw', .7 * (1 - go(q.h, .3, .6)), [-.3, .1, -.2]); if (w > .02) { u.rf = .5 * w; u.ru = .1 * w }
    hood(u, -16 + 40 * b(q.h, .3, 1.2)); if (q.h > .45) { u.hand('R', 'mouth', b(q.h, .5, 1.3), [0, 0, 0]); u.hr = 12 * b(q.h, .5, 1.4); u.look = q.h > .9 ? 'you' : 'him' } } },
  echo: { v: 3.3, spin: 112, legs: 1, push: .34, blow: 'bump', u(u, q) { // both feet
    const w = b(q.h, -.24, .13, .1); u.y = q.h < 0 ? .3 * go(q.h, -.3, -.06) : .3 * (1 - go(q.h, .06, .3)); u.lean = -30 * w; u.lf = u.rf = .62 * w; u.lu = u.ru = .34 * w; u.both('high', w, [-.2, .1, -.1]); ears(u, 34 * w + 14 * wag(q.t, 3))
    if (q.h > .3) { u.y = hop(q.h, .34, .3, .18) + hop(q.h, .66, .3, .12) + hop(q.h, 1.0, .26, .08); u.both('high', b(q.h, .34, .95, .1), null, [0, 26 * wag(q.h, 3)]); u.look = 'you'; u.up = -.07 * b(q.h, .26, .38, .05) } } },
  frost: { v: 2.4, spin: 117, arm: 'LR', push: .5, carry: 1, blow: 'clank', u(u, q) { // a cupboard has to go there; then the box is ticked
    const w = 1 - go(q.h, .42, .62); u.both('stop', b(q.t, .06, 9) * w, [q.h < 0 ? -.1 : .06, -.02, .02 + q.dy]); u.lean = 20 * w * b(q.t, .1, 9); u.hp = 5 * w; u.up = -.07 * w
    if (q.h > .65) { u.look = q.h < 1.35 ? 'down' : 'you'; u.hand('L', 'form', b(q.h, .7, 1.7)); u.hand('R', 'pen', b(q.h, .78, 1.4), [0, .07 * wag(q.h, 3.4), .04 * wag(q.h, 6)]); u.hp = 6 } } },
  anubis: { v: 2.4, spin: 104, push: .7, gap: .34, glide: 1, blow: 'bump', u(u, q) { // does not touch: a hand, and the other one is heavier over there
    const w = b(q.h, -.16, .45, .1); u.hand('R', 'stop', b(q.t, .1, 9) * (1 - go(q.h, .06, .16))); if (q.h > .04) u.hand('R', 'away', b(q.h, .05, .8, .09), [.12, .1 * go(q.h, .05, .3), .14]); u.hand('L', 'back', 1); u.hp = -6 * w; u.lean = -3; u.turn = -18 * go(q.h, .02, .2) * (1 - go(q.h, .5, .8)); u.pair('x_ear', 'y', 22 * w)
    if (q.h > .8) { u.hand('R', 'scale', b(q.h, .85, 1.8), [0, 0, .05 * wag(q.h, 1.2)]); u.look = q.h > 1.1 ? 'you' : 'down' } } },
  brass: { v: 3.3, spin: 128, push: .26, blow: 'blow', steam: 1, u(u, q) { // shoulder first
    const w = 1 - go(q.h, .16, .36); u.turn = -34 * w * b(q.t, .04, 9); u.lean = 24 * w; u.hp = 8 * w; u.up = -.09 * w; u.both('belly', w, [.1, 0, .25], null, [.9, 1, 1]); u.fwd = .1 * b(q.h, -.08, .12, .06)
    if (q.h > .3) { u.hand('R', 'fist', b(q.h, .34, .95, .12), [0, 0, .12 * abs(wag(q.h, 2.4))]); u.jaw = 18 * abs(wag(q.h, 3)) * b(q.h, .35, 1.6); u.lean = -9 * b(q.h, .4, 1.6); u.hand('L', 'belly', b(q.h, .5, 1.6), [.08, .05, 0]); u.look = q.h > .7 ? 'you' : 'him' } } },
  onyx: { v: 3.6, spin: 120, push: .28, blow: 'blow', u(u, q) { // head first
    const w = 1 - go(q.h, .1, .3); u.lean = 12 * w; u.up = -.02 * w; u.hp = 6 * w; u.fwd = .14 * b(q.h, -.1, .12, .06); u.both('back', w, [.1, .2, .1]); u.jaw = 6
    if (q.h > .18) { u.hp = -14 * b(q.h, .2, 1); u.jaw = 26 * b(q.h, .25, 1.05, .08); u.both('claw', b(q.h, .24, 1.15, .1), [.02 * wag(q.h, 8), .16, .02 * wag(q.h, 7)]); u.hr = 16 * wag(q.h, 5) * b(q.h, 1.05, 1.5, .1) } } },
}
// the last word of the one who goes: a hand, and what he does with it
const LAST = { volt: (u, k, t) => u.hand('R', 'point', k, [0, .06, .1], [0, 22 * wag(t, 2.8)]), ronin: (u, k) => { u.hand('R', 'hat', k); u.hp += 8 * k }, halo: (u, k, t) => { u.hand('R', 'away', k, [0, .1, .1 + .06 * wag(t, 2)]); u.hr += 10 * k }, titan: (u, k, t) => u.hand('R', 'wave', k, [0, 0, -.05], [0, 24 * wag(t, 2.6)]), viper: (u, k, t) => u.hand('R', 'point', k, [0, 0, .12], [18 * wag(t, 2), 0]),
  echo: (u, k, t) => { u.both('high', k, null, [0, 30 * wag(t, 3)]); ears(u, 20 * wag(t, 3) * k) }, frost: (u, k, t) => { u.hand('L', 'form', k); u.hand('R', 'point', k, [-.1, .1, .3], [0, 16 * wag(t, 3)]) }, anubis: (u, k) => { u.hand('R', 'stop', k, [0, 0, .06]); u.hp += 6 * k }, brass: (u, k, t) => { u.hand('R', 'fist', k, [.2, -.1, .08 * wag(t, 4)]); u.jaw += 14 * k * abs(wag(t, 3)) }, onyx: (u, k, t) => { u.both('claw', k, [.1, 0, .05 * wag(t, 6)]); u.jaw += 20 * k } }

/* ---------- outlines ---------- */
const AT = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1], [1, 1, 0], [1, -1, 0], [-1, 1, 0], [-1, -1, 0], [1, 0, 1], [1, 0, -1], [-1, 0, 1], [-1, 0, -1], [0, 1, 1], [0, 1, -1], [0, -1, 1], [0, -1, -1]], skins = new WeakMap(), p = new THREE.Vector3()
const part = n => /^(x_|.*twist)/.test(n) ? null : /_[LR]$/.test(n) && /hand|arm|thumb|index|middle|ring|pinky|elbow/.test(n) ? 'arm' + n.slice(-1) : /shin|foot|toe|heel/.test(n) ? 'leg' : /spine|hips|pelvis|neck|head|jaw|thigh|clavicle|pauldron|chest/.test(n) ? 'body' : null
// the outermost skin points of every bone, in 18 directions: enough to know where he ends in any pose
function skin(root) { let s = skins.get(root); if (s) return s; const best = new Map(); s = { body: [], armL: [], armR: [], leg: [] }
  root.traverse(m => { if (!m.isSkinnedMesh) return; const g = m.geometry, pos = g.attributes.position, ix = g.attributes.skinIndex, wt = g.attributes.skinWeight, names = m.skeleton.bones.map(o => part(o.name)), step = max(1, Math.round(pos.count / 1400)); for (let i = 0; i < pos.count; i += step) { let j = 0, w = -1; for (let c = 0; c < 4; c++) if (wt.getComponent(i, c) > w) { w = wt.getComponent(i, c); j = ix.getComponent(i, c) } if (!names[j]) continue
    const bone = m.skeleton.bones[j], k = best.get(bone) || best.set(bone, { part: names[j], l: AT.map(() => [-1e9]) }).get(bone), x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i); p.set(x, y, z).applyMatrix4(m.bindMatrix); for (let a = 0; a < 18; a++) { const d = AT[a], q = d[0] * p.x + d[1] * p.y + d[2] * p.z; if (q > k.l[a][0]) k.l[a] = [q, m, i] } } })
  for (const { part, l } of best.values()) { const seen = new Set(); for (const [q, m, i] of l) if (m && !seen.has(m.uuid + i)) { seen.add(m.uuid + i); s[part].push([m, i]) } } skins.set(root, s); return s }
const points = (root, parts) => { const s = skin(root), out = []; for (const n of parts) for (const [m, i] of s[n]) { m.getVertexPosition(i, p); p.applyMatrix4(m.matrixWorld); out.push([p.x, p.y, p.z]) } return out }

/* ---------- the scene ---------- */
const RISE = -1.75 // he comes up from behind the row close to the other one, so that he crosses hardly any words
export class Shove {
  // a, c: { id, l } the new and the old one with their places in the picture; out: 1 or -1, which way is outward; edge(): metres from the old one's place to where nothing of him is seen; on(name, point, k): blow, step, gone
  constructor({ a, c, out, edge, on, wait }) { Object.assign(this, { a, c, out, edge, on, K: KIND[a.id], t: 0, h: -9, hit: false, still: 0, waited: wait ? 0 : 9, base: (c.l.to - a.l.to) * out, pushed: 0, steps: 0, early: 0, sees: 0 })
    const r = MASS[a.id] / MASS[c.id]; this.light = r < .6 && !this.K.gap; this.fly = r > 1.9 && !this.K.carry; this.dy = 0; this.T = this.fly ? .8 : this.light ? .9 : clamp(.98 - .1 * (r - 1), .86, 1); const R = HALF[a.id] + HALF[c.id] + (this.K.arm ? .45 : this.K.legs ? .5 : 0) + (this.K.gap || 0); this.R = R; this.s0 = this.base - R - .22 - this.K.v * .04; this.s = this.s0; this.back = null; this.new = { s: this.s0, y: RISE, roll: 0, z: .12 }; this.old = { s: this.base, y: 0, roll: 0, z: -.26 } }
  get waiting() { return this.waited < .9 && this.a.l.bot.still }
  // moves both on; true while it lasts
  step(dt) { const { K, new: n, old: o } = this; if (this.waiting) { this.waited += dt; this.sees += dt; return true } dt = min(dt, .034) // a slow moment of the computer must not swallow the run-up
    this.waited = 9; this.early *= Math.exp(-dt / .035); if (this.still > 0) { this.still -= dt; dt *= .05 } this.dt = dt; this.t += dt; if (this.hit) this.h += dt
    // the new one
    if (!this.hit) { if (this.back) { const r = this.back; r.t += dt; this.s = r.t < .13 ? r.s - .36 * smooth(r.t / .13) : r.s - .36 + (r.t - .13) * r.v; this.h = r.t < .13 ? -9 : min(-.001, (this.s - r.s) / r.v) } else { this.s += K.v * dt * smooth((this.t - .08) / .16); this.h = min(-.001, (this.s - (this.base - this.R)) / K.v) } if (this.s > this.base - .2) this.blow(null) }
    else this.s = this.sc * (1 - smooth(this.h / K.push) * .75 - .25 * min(1, this.h / K.push))
    n.s = this.s; n.y = RISE * (1 - smooth((this.t + .03) / .27)); n.roll = (K.glide ? 3 : 9) * b(this.t, .1, 9, .15) * (this.hit ? 1 - go(this.h, .1, .45) : 1); n.z = .12 * (this.hit ? 1 - go(this.h, .5, .9) : 1)
    // the old one
    if (this.hit) { const q = this.h / this.T, E = this.edge(), f = K.carry ? q ** 2.3 : q < .2 ? q * 1.35 : .27 + (q - .2) * .9125; o.s = this.base + this.pushed + max(0, E - this.pushed) * min(1, f + .018 * Math.sin(q * 18) * (q < .9) * !this.fly); o.y = this.fly ? 1.5 * q * max(0, .62 - q) * 1.6 : .075 * abs(wag(this.h, 1.35)) * b(q, .04, .95, .08); o.roll = this.fly ? 40 * go(q, 0, .5) + 14 * go(q, .5, 1) : 20 * b(q, .02, .55, .14) + 7 * wag(this.h, 1.6) * go(q, .3, .6); const st = Math.floor(this.h * 5.4); if (st > this.steps && !this.fly) { this.steps = st; this.on('step', [0, 0, 0], MASS[this.c.id] / 3) } }
    else { const e = this.back ? b(this.back.t, 0, .3, .05) : 0; o.roll = 6 * e; o.s = this.base + .05 * e }
    if (this.h >= this.T && !this.gone) { this.gone = true; this.on('gone') } return !this.gone || this.h < 2 }
  // what the bodies do: laid into the Goal of each
  newcomer(u) { const { K, t } = this, h = this.h + (this.hit ? this.early : 0); // touched earlier than planned: the pose catches up, it does not jump
    u.hz = 1.9; u.look = h < .6 ? 'him' : 'you'; if (!K.glide && h < K.push + .1) walk(u, t, 3.3, .3, .13, 1 - go(h, K.push - .1, K.push + .1)); u.spin0 = null; K.u(u, { t, h: max(-1, h), dy: this.dy }); const s = K.spin * (1 - go(h, K.push * .7, K.push * .7 + .34)); u.spin = u.spin0 != null && u.spin0 > s ? u.spin0 : s; if (h > .45) { const e = go(h, .45, .7); u.lean += 1.8 * e * wag(h, .85); u.hr += 3 * e * wag(h, .6); u.up += .012 * e * wag(h, 1.5) } // a held pose lives
    if (!K.glide && h < K.push) u.y += .035 * abs(wag(t, 1.65)) }
  leaver(u) { const { c } = this, t = this.t + this.sees, h = this.hit ? this.h : -1, T = this.T, k = this.fly ? 1.25 : this.light ? .9 : 1; u.look = 'him'; u.hz = this.hit ? 1.8 : 1.5
    if (!this.hit) { const e = go(t, -.04, .1); u.hz = 2.4; u.hp = -9 * b(t, -.1, .2, .08) - 3 * e; u.lean = -9 * e; u.up = .05 * b(t, -.06, .16, .07); u.hr = 13 * b(t, -.06, .3, .08); u.jaw = 12 * e; u.both('small', .85 * go(t, .02, .16), [-.12, .12, .08]); if (this.back) { u.look = this.back.t < .3 ? 'down' : 'him'; u.lean = 6 * b(this.back.t, 0, .2, .05); u.hp = 4 } return }
    const q = h / T; u.fwd = -.24 * k * b(h, 0, .2, .05); u.lean = 30 * k * b(h, -.05, .15, .05) - 24 * k * b(h, .13, T * .7, .1); u.hp = 20 * k * b(h, -.05, .14, .04) - 16 * b(h, .16, .5, .08); u.hr = 12 * wag(h, 2.2) * b(h, .1, .7); u.tilt = 9 * wag(h, 2.7) * b(h, .12, T, .1); u.jaw = 16 * b(h, .02, .6, .05); u.spin = this.fly ? 70 * go(q, .1, 1) : 14 * wag(h, 1.3)
    walk(u, h, this.fly ? 4.4 : 2.7, -.26, this.fly ? .26 : .14)
    const fl = b(h, .05, T * .62, .09), fr = b(h, .1, T * .44, .09); u.hand('L', 'high', fl, [.34 + .2 * wag(h, 3.1), .24, -.34 + .3 * wag(h, 3.1)]); u.hand('R', 'high', fr, [.34 - .2 * wag(h, 2.7), .24, -.34 - .3 * wag(h, 2.7)]); if (q > .56 && !this.fly) LAST[c.id](u, go(q, .56, .7), h)
    if (c.id === 'echo') ears(u, 40 * b(h, .02, .4, .06) + 14 * wag(h, 4)); if (c.id === 'halo') wings(u, 38 * b(h, .04, T, .08) + 16 * wag(h, 5)); if (c.id === 'viper') hood(u, 30 * b(h, .03, .6, .06)) }
  // how deep the two bodies are in each other, in metres (below 0: a gap), and the point where they meet
  measure() { const { K, a, c, out } = this; let pen = -9, at = null; const parts = ['body']; if (K.arm) for (const x of K.arm) parts.push('arm' + x); if (K.legs) parts.push('leg'); const A = points(a.l.bot.root, parts), C = points(c.l.bot.root, ['body'])
    for (const n of A) { if (n[1] < .45) continue; for (const m of C) { const dy = n[1] - m[1]; if (dy > .13 || dy < -.13) continue; const d = (n[0] - m[0]) * out; if (d > pen) { pen = d; at = [n[0], (n[1] + m[1]) / 2, max(n[2], m[2]) + .1] } } } return [pen, at] }
  // both stand in their pose: where do they meet? Corrects l.x of both before the picture is drawn
  touch(set) { if (this.gone || this.waiting) return; const { K, a, c, out } = this; let pen = -9, at = null
    if (a.l.bot.still || c.l.bot.still) { pen = this.s - this.old.s + (HALF[a.id] + HALF[c.id]) * .8 }
    else { const y = l => (l.bot.bones.spine_03 || l.bot.bones.head).getWorldPosition(p).y; if (this.t > .3 && !this.hit) this.dy = clamp((y(c.l) - y(a.l)) / .62 * (this.dy ? .5 : 1) + (this.dy ? this.dy * .5 : 0), -.9, .25); [pen, at] = this.measure() }
    this.pen = pen; const deep = pen + (K.gap || 0) - .02 // two centimetres into each other: plates give
    if (!this.hit) { if (deep > 0) { const up = this.new.y > -.3; this.s -= deep; if (!up) { this.new.s = this.s; set(a.l, this.s); return } this.new.s = this.s; set(a.l, this.s); if (!this.back && this.light) { this.back = { t: 0, s: this.s, v: max(2.4, K.v * 1.25) }; this.still = .035; this.on('bump', this.where(at), .5) } else if (!this.back || this.back.t > .13) this.blow(at) } }
    else if (deep > 0 && !K.gap) { this.pushed += deep; this.old.s += deep; set(c.l, this.old.s) } }
  where(at) { return at || [this.a.l.to + this.out * (this.s + HALF[this.a.id]), 1.1, .3] } // still a picture: about where they meet
  blow(at) { this.early = clamp(this.h, -.25, 0); this.hit = true; this.h = 0; this.sc = this.s; this.still = .055; this.on('blow', this.where(at), clamp(MASS[this.a.id] / 2.4, .45, 1.2)) }
}
