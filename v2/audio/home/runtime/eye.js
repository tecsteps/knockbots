// The eye of a machine: a camera lens with its own motor behind a steel lid. Nothing has to be announced, the sounds come from what the eye really does.
//   frame({ lid: [upper, lower], iris, focus }, dt)   once per picture, all 0 to 1
const SHUT = .8, OPEN = .55
export class EyeSound {
  constructor(desk, { gain = 0 } = {}) { this.desk = desk; this.gain = gain; this.was = null; this.run = 0; this.dir = 0; this.shut = false; this.notch = 0; this.quiet = 0; this.far = 0 }
  // near: 0 on the wall, 1 with his lens at the glass
  frame({ lid, iris, focus }, dt, near = 0) {
    const w = this.was; this.was = { up: lid[0], iris, focus, top: w?.top ?? lid[0] }; if (!w || !(dt > 0) || dt > .2) return
    const D = this.desk, g = this.gain + 7 * near, v = (lid[0] - w.up) / dt
    this.rest = (this.rest || 0) - dt
    // the lid: a click where it lands, a softer one when it lets go
    if (!this.shut && lid[0] > SHUT) { this.shut = true; this.since = 0; D.play('lidclose', { gain: g - 9 + Math.min(5, Math.abs(v) * .25) + 2 * (Math.random() - .5), semi: 2 * (Math.random() - .5) }) }
    else if (this.shut) { this.since += dt; if (lid[0] < OPEN) { this.shut = false; this.rest = .4; D.play('lidopen', { gain: g - 14 + 2 * Math.random(), semi: 2 * (Math.random() - .5) }) } }
    // half shut and slow: the plate goes over the teeth of a ratchet
    else if (Math.abs(lid[0] - this.was.top) > .07) { if (Math.abs(v) < 6 && !(this.rest > 0)) D.play('notch', { gain: g - 15 + 3 * Math.random(), semi: 8 * (lid[0] - .3) }); this.was.top = lid[0] }
    if (this.shut) this.was.top = lid[0]
    // the lens: only real travel of iris and focus runs the motor, faster means higher; it stops with a small knock
    const d = (iris - w.iris) * 1.0 + (focus - w.focus) * .8, sp = Math.abs(d) / dt; this.run += (sp - this.run) * Math.min(1, dt * 18)
    if (this.run > (this.on ? .10 : .35)) { this.travel = (this.travel || 0) + Math.abs(d); if (!this.on && this.travel > .035) this.on = true; if (this.on) { const s = Math.min(1, this.run / 3); this.dir = Math.sign(d) || this.dir; D.loop('lens', { gain: g - 17 + 7 * s, semi: -5 + 9 * s + this.dir, fall: .025 }) } }
    else { if (this.on) { D.loop('lens', null); D.play('lensstop', { gain: g - 17 }) } this.on = false; this.travel = 0 }
  }
  stop() { this.desk.loop('lens', null); this.was = null; this.on = false }
}
