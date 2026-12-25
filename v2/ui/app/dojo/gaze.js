// The big one keeps his eye on the small one, whatever he does: the lens first, the head a moment later, each as far as it may go. Comes last in a picture,
// after every other bend, and is taken back first. Worked out in the robot's own unmirrored space; the direction is remembered in the room, so a turn does not swing it.
import * as THREE from 'three'
import { Eye } from '../alive/eye.js'
import { add, sub, mul, dot, rot, qmul, qinv, qnorm, slerp, between, unit, smooth, clamp, mix, Q0, Spring } from './num.js'
// how far the head may leave the pose of the clip (radians), and how much of the way it goes
const FREE = [1.0, 1], DOWN = [.9, 1], AIR = [.6, .9], HIT = [.30, .7], GRIP = [.35, .8], NONE = [0, 0]
export const LENS = [.42, .34], HEAD_RATE = 9, LENS_RATE = 26 // reach of the lens to the side and up or down; how fast each closes in, per second
const STAGE = .34 // like an actor: the head stays a little with the viewer, so that he sees the lens; the lens does the rest
const V = new THREE.Vector3(), EYE = [.16, .10, 0]
export class Gaze {
  constructor(bot, reach, turn, lens = true) { this.own = lens; this.bot = bot; this.reach = reach; this.turn = turn; this.kept = []; this.lens = [0, 0]; this.most = 0; this.w = 0; this.dir = null; this.lid = 0; this.squint = new Spring(0, 9, .7)
    this.me = { look: { eye: { x: this.lens } }, eye: { lid: { x: [.12, .05, 0] }, shut: 0, iris: { x: [.5] }, focus: { x: [0] }, heat: { x: [0] }, glow: 1, dead: 0 } }; this.next = 3; this.b = -1 }
  on(v) { if (!this.own) { this.dir = null; return } /* only Volt has this lens: the others look with the whole head */ if (v && !this.eye && typeof window !== 'undefined' && window.WebGL2RenderingContext) { const E = this.eye = new Eye(this.bot), r = this.bot.rest; for (const [o, p, q] of [[E.lidA, E.a0, E.qa], [E.lidB, E.b0, E.qb]]) { const s = r.get(o); if (s) { p.set(...s.p); q.set(...s.q) } } }
    const E = this.eye; this.lit = v; this.dir = null; if (!E) return; const home = E.head.children.some(o => o !== E.disc && o.name === '' && o.visible && o.material?.uniforms?.iris); if (v || !home) E.on(v); else E.disc.visible = E.glass.visible = false // the start page has a lens of its own: never two at a time
  }
  undo() { for (const [o, q] of this.kept) o.quaternion.copy(q); this.kept.length = 0 }
  shut(t = .3) { this.lid = Math.max(this.lid, t) } // the lids close at once and open slowly
  spin(o, r) { this.kept.push([o, o.quaternion.clone()]); const p = this.reach.at(o.parent)[1], q = this.reach.at(o)[1]; o.quaternion.set(...qnorm(qmul(qinv(p), qmul(r, q)))) }
  head() { const I = this.turn.i, [p, q] = this.reach.at(this.bot.bones.head), h = qmul(q, qinv(this.turn.R0[I.head])); return { p: add(p, rot(h, EYE)), h } }
  place(out = [0, 0, 0]) { const e = this.head().p; return this.bot.root.localToWorld(V.set(...e)).toArray(out) } // where his face is now, in the room
  // at: the point to look at, in the room; free: which part of the pose may give way; tilt, nod: a gesture on top
  tick(dt, at, kind, tilt = 0, nod = 0) {
    const B = this.bot.bones, root = this.bot.root, L = kind === 'free' ? FREE : kind === 'down' ? DOWN : kind === 'air' ? AIR : kind === 'hit' ? HIT : kind === 'grip' ? GRIP : NONE, ease = 1 - Math.exp(-dt * 10); this.most = mix(this.most, L[0], ease); this.w = mix(this.w, L[1], ease)
    const { p, h } = this.head(), fwd = rot(h, [1, 0, 0]), want = unit(sub(root.worldToLocal(V.set(...at)).toArray(), p)), out = d => { const s = Math.sign(root.scale.x) || 1; return [d[0] * s, d[1], d[2]] }
    this.dir ??= out(fwd); { const g = unit(add(out(want), [0, 0, STAGE])), k = 1 - Math.exp(-dt * HEAD_RATE); this.dir = dot(this.dir, g) < -.6 ? unit(add(this.dir, mul([g[2], 0, 1], .5))) /* the long way goes past the camera */ : unit(this.dir.map((v, i) => mix(v, g[i], k))) }
    const d = out(this.dir), a = Math.acos(clamp(dot(fwd, d), -1, 1)), R = slerp(Q0, between(fwd, d), a > 1e-4 ? Math.min(a, this.most) / a * this.w : 0)
    this.spin(B.neck, slerp(Q0, R, .38)); this.spin(B.head, qmul(qmul(rot2([1, 0, 0], tilt), rot2([0, 0, 1], -nod)), slerp(Q0, R, .62)))
    const now = this.head(), l = rot(qinv(now.h), unit(sub(root.worldToLocal(V.set(...at)).toArray(), now.p))), k = 1 - Math.exp(-dt * LENS_RATE), e = [clamp(Math.atan2(-l[2], l[0]), -LENS[0], LENS[0]), clamp(-Math.atan2(l[1], Math.hypot(l[0], l[2])), -LENS[1], LENS[1])]; for (let i = 0; i < 2; i++) this.lens[i] = mix(this.lens[i], e[i], k)
    // what is left between the lens and the other one's face
    this.off = Math.acos(clamp(dot(unit([Math.cos(this.lens[1]) * Math.cos(this.lens[0]), -Math.sin(this.lens[1]), -Math.cos(this.lens[1]) * Math.sin(this.lens[0])]), l), -1, 1))
    this.next -= dt; if (this.next < 0) { this.next = 2 + 4 * Math.random(); this.b = 0 } let s = 0; if (this.b >= 0) { this.b += dt; const b = this.b; s = b < .07 ? smooth(b / .07) : b < .11 ? 1 : 1 - smooth((b - .11) / .13); if (b > .24) this.b = -1 } this.lid = Math.max(0, this.lid - dt); const E = this.me.eye, z = this.squint.step(this.lid > 0 ? 1 : 0, dt); E.shut = clamp(Math.max(s, z)); E.lid.x[0] = .12 + .5 * clamp(z)
    if (this.eye && this.lit) if (this.eye.old?.[0]?.visible) this.eye.on(true); if (this.eye && this.lit) this.eye.set(this.me, (this.t = (this.t || 0) + dt))
  }
}
const rot2 = (a, t) => { const s = Math.sin(t / 2); return [a[0] * s, a[1] * s, a[2] * s, Math.cos(t / 2)] }
