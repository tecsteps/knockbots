// The robot who makes room for the next one: hears him, gets a push from behind (or jumps aside when somebody falls from the sky), stumbles past the small one on the side of the
// viewer and runs out of the picture. The room goes on with the new one meanwhile. His boots go as far as the ground passes under them (Turn.pace)
import { clamp, mix, smooth, qaxis, slerp } from './num.js'
const LANE = .92, LEG = .034 // how far in front of the small one he passes
export class Leaver {
  constructor(K, me, s, sky) {
    this.K = K; this.s = s; this.sky = sky; this.x = me.x; this.y = Math.max(0, me.y); this.z = 0; this.face = me.face || s; this.v = this.vy = 0; this.t = 0; this.f = 0; this.lean = 0; this.pushed = this.ran = -1; this.B = K.turn.B; this.hip = this.B[K.turn.i.hips]
    this.q0 = this.B.map(o => o.quaternion.toArray()); this.h0 = this.hip.position.toArray(); this.guest = { slot: 'gone', bot: K.bot, x: this.x, y: this.y, z: 0, yaw: 0, face: this.face } } // the picture he leaves from
  undo() { this.K.gaze.undo(); this.K.mate.undo(); if (this.raw) { this.B.forEach((o, i) => o.quaternion.fromArray(this.raw[i])); this.hip.position.fromArray(this.h); this.raw = null } }
  push(v, up = 0) { if (this.pushed >= 0) return; this.pushed = this.t; this.run(); this.v = Math.max(this.v, v); this.vy += up } // from behind
  run() { if (this.ran < 0) this.ran = this.t }
  // at: where he looks. In seconds
  tick(dt, at) {
    const K = this.K, bot = K.bot, r = bot.root, s = this.s; this.undo(); this.t += dt; const run = this.ran < 0 ? -1 : this.t - this.ran, hit = this.pushed < 0 ? 9 : this.t - this.pushed
    if (run >= 0) { const to = (this.sky ? 4.6 : 4.3) / Math.sqrt(K.who.heft); this.v += (to - this.v) * (1 - Math.exp(-dt * (this.v > to ? 2.2 : 9))); this.z = LANE * smooth(run / .34) }
    this.x += s * this.v * dt; if (this.y > 0 || this.vy > 0) { this.vy -= 10 * dt; this.y = Math.max(0, this.y + this.vy * dt); if (!this.y) this.vy = 0 }
    const back = this.face !== s, pace = K.turn.pace(back ? 'walk_b' : 'walk_f'); this.f += Math.min(3.4 * 60, this.v / Math.max(LEG / 2, pace)) * dt; bot.pose(run >= 0 ? back ? 'walk_b' : 'walk_f' : 'idle', this.f, .14, dt)
    r.position.set(this.x, this.y, this.z); r.scale.setScalar(1); bot.setFace(this.face); r.rotation.y = 0; this.raw = this.B.map(o => o.quaternion.toArray()); this.h = this.hip.position.toArray()
    const k = 1 - smooth(this.t / .2); if (k > 0) { this.B.forEach((o, i) => o.quaternion.set(...slerp(this.raw[i], this.q0[i], k))); this.hip.position.set(...this.h.map((v, i) => mix(v, this.h0[i], k))) }
    const trip = smooth(hit / .13) * (1 - smooth((hit - .2) / .6)), go = clamp(run < 0 ? 0 : run / .2), M = K.mate, Z = [0, 0, 1], w = Math.sin(this.t * 19) // bent over his own feet, arms out for balance; then only in a hurry
    if (go > 0) { const l = (.10 * go + .40 * trip) * (back ? -1 : 1); for (const n of ['spine_01', 'spine_02', 'spine_03']) M.spin(n, qaxis(Z, -l / 3)); if (trip > .01) { M.spin('upperarm_L', qaxis(Z, (.9 + .5 * w) * trip)); M.spin('upperarm_R', qaxis(Z, (.9 - .5 * w) * trip)); M.spin('spine_01', qaxis([1, 0, 0], .1 * w * trip)) } }
    r.updateMatrixWorld(true); K.gaze.tick(dt, at, 'free'); r.updateMatrixWorld(true); Object.assign(this.guest, { x: this.x, y: this.y, z: this.z, face: this.face }) }
  face3() { return [this.x, this.y + 1.7 * this.K.tall / 2.12, this.z] } // where his face is, about
  end() { this.undo(); const K = this.K; K.gaze.on(false); K.turn.reset(); K.leap.reset(); K.bot.setFace(1); K.bot.root.visible = false; for (const d of K.bot.dots || []) d.visible = false }
}
