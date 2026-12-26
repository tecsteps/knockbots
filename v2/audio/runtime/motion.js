// What a moving body does that can be heard: feet that meet the floor or slide on it, limbs that start, run and stop.
// It sees only numbers from the picture just drawn, so it is the same for every robot, on the home page, in practice (moves.js) and in fights (index.js), and needs no browser.
//   frame(dt, { turned, feet }) -> [{ name, group, foot, energy, x }]     and this.speed = { arm, leg, torso, head } in rad/s, smoothed
//   turned  radians each group has turned since the last picture: arm L R, leg L R, torso, head, lid (what opens and shuts), own (tail, feathers, chain ...)
//   feet    [L, R] = [height of the sole over the floor in m, x, z]; a height over 5 means: no foot
import { clamp } from './core.js'
// on, off: rad/s at which a group starts and rests; full: the speed of a big swing. The game runs at half speed, so do these.
const GROUPS = [['arm', 1.1, .45, 9], ['arm', 1.1, .45, 9], ['leg', 1.2, .5, 7], ['leg', 1.2, .5, 7], ['torso', .7, .28, 4], ['head', .8, .3, 4.5], ['lid', 1.6, .5, 9], ['own', 1.8, .7, 9]]
const UP = .022, DOWN = .004, SLIDE = .5
export class Motion {
  constructor() { this.reset() }
  reset() { this.g = GROUPS.map(() => ({ w: 0, on: false, peak: 0, t: 0, rest: 9, gap: 9 })); this.f = [0, 1].map(() => ({ up: false, still: 0, over: 0, low: 0, h: null, x: 0, z: 0, fall: 0, far: 0, slide: 0, drag: 0, gap: 9, air: 0 })); this.speed = { arm: 0, leg: 0, torso: 0, head: 0 }; this.first = true; this.fly = 0 }
  frame(dt, { turned, feet }) {
    const out = []; if (!(dt > .001)) return out; dt = Math.min(dt, .1); if (this.first) { this.first = false; feet.forEach(([h, x, z], i) => Object.assign(this.f[i], { h, x, z, low: clamp(h, -.006, .01), up: h > .05 })); return out }
    feet.forEach(([h, x, z], i) => {
      const f = this.f[i]; f.gap += dt; if (h > 5) { f.h = null; f.up = false; return } if (f.h === null) { Object.assign(f, { h, x, z, up: h > .05 }); return }
      const v = (f.h - h) / dt, d = Math.hypot(x - f.x, z - f.z), was = f.h; f.h = h; f.x = x; f.z = z
      f.low = clamp(Math.min(f.low + (f.up ? 0 : .008) * dt, h), -.006, .024); const over = h - f.low; f.fall = Math.max(f.fall * Math.exp(-dt / .07), v)
      if (d > 1) return // he was put somewhere else
      if (!f.up) { if (over > UP) { f.up = true; f.still = 0; f.over = over; f.far = 0; f.top = over; f.air = 0; f.fall = 0 } else { const s = d / dt; f.slide = s > SLIDE && Math.abs(v) < .08 ? f.slide + dt : 0; if (f.slide > .09 && f.gap > .3) { f.gap = 0; f.slide = 0; out.push({ name: 'scuff', foot: i, energy: clamp(s / 3, .15, 1), x }) } } return }
      f.far += d; f.top = Math.max(f.top, over); f.air += dt
      // the tip of a foot that draws along the floor: low, level and slow for longer than any step
      { const s = d / dt; f.drag = over < .036 && Math.abs(v) < .1 && s > .15 && s < 1.2 ? f.drag + dt : 0; if (f.drag > .2) { f.drag = -.5; out.push({ name: 'scuff', foot: i, energy: clamp(s / 2, .15, .4), x }) } }
      // down: on the floor, there before the next sound can start, or come to rest a little above it: the soles of some poses do
      f.still = over < .02 && Math.abs(v) < .06 && d < .25 * dt ? f.still + dt : 0; f.over = over
      if (over < DOWN || h < DOWN || over < v * .006 || f.still > .06) { f.up = false; f.slide = 0; f.still = 0; if (over < .03) f.low = clamp(h, -.006, .024); if (f.gap > .07) { f.gap = 0; out.push({ name: 'step', foot: i, x, fly: this.fly, energy: clamp(.12 + f.fall / 2.2 + Math.min(.25, f.far * .3) + Math.min(.15, f.top * .6), .15, 1.1) }) } }
    })
    if (!this.f.every((f) => f.up)) this.fly = 0; else if (this.f.every((f) => f.over > .03)) this.fly += dt
    const top = { arm: 0, leg: 0, torso: 0, head: 0, lid: 0, own: 0 }
    turned.forEach((a, i) => {
      const s = this.g[i], [group, on, off, full] = GROUPS[i], w = a / dt, was = s.w; s.w += (w - s.w) * (1 - Math.exp(-dt / (w > s.w ? .03 : .06))); s.gap += dt; top[group] = Math.max(top[group], s.w)
      const say = (name, energy) => out.push({ name, group, energy: clamp(energy, .08, 1.1), side: i < 4 ? i & 1 : undefined })
      if (!s.on) { if (s.w > on && s.gap > .16) { s.on = true; s.peak = s.w; s.t = 0; s.rest = 0; s.said = Math.max(s.w, s.w + (s.w - was) * 2) / full; say('go', s.said); s.gap = 0 } return }
      s.t += dt; s.peak = Math.max(s.peak, s.w); if (s.w > 2.2 * s.said * full && s.gap > .2) { s.said = s.w / full; s.gap = 0; say('go', s.said) } // it was only the beginning of a big swing
      s.rest = s.w < Math.max(off, s.peak * .08) ? s.rest + dt : 0; if (s.rest > .03) { s.on = false; if (s.t > .1) say('stop', s.peak / full) }
    })
    Object.assign(this.speed, top); return out
  }
}
// The same numbers from the bones of a three.js body.
const ARM = ['upperarm', 'forearm'], LEG = ['thigh', 'shin'], NAMES = [...['L', 'R'].map((s) => ARM.map((n) => n + '_' + s)), ...['L', 'R'].map((s) => LEG.map((n) => n + '_' + s)), ['spine_01', 'spine_02', 'spine_03'], ['head']]
const LID = /^x_.*(lid|shutter|hatch|eye|hood|fang|jaw|valve|door|visor|grate|mask|hat|brace_[LR])/, OWN = /^x_(?!flywheel).*(tail|wing|feather|ring|flap|horn|chain|ear_|damper|heel|tasset|sode|hook|gauge)/
export class Bones {
  constructor({ bones, rest, root }) {
    const all = Object.keys(bones); this.b = [...NAMES, all.filter((n) => LID.test(n)), all.filter((n) => OWN.test(n) && !LID.test(n))].map((l) => l.map((n) => bones[n]).filter(Boolean)); this.feet = ['L', 'R'].map((s) => ['foot_' + s, 'toe_' + s].map((n) => bones[n])); this.was = this.b.map((l) => l.map(() => null))
    // height of ankle and toe over the floor when he just stands: from the rest pose
    const V = this.feet[0][0].position.constructor, Q = this.feet[0][0].quaternion.constructor, M = this.feet[0][0].matrix.constructor
    this.floor = this.feet.map((l) => l.map((o) => { let m = new M(); for (let x = o; x && x !== root; x = x.parent) { const r = rest.get(x); m.premultiply(new M().compose(r ? new V(...r.p) : x.position, r ? new Q(...r.q) : x.quaternion, x.scale)) } return m.elements[13] }))
  }
  read() {
    const turned = this.b.map((l, i) => { let most = 0; l.forEach((o, k) => { const q = o.quaternion, a = this.was[i][k]; if (a) { const c = Math.min(1, Math.abs(a[0] * q.x + a[1] * q.y + a[2] * q.z + a[3] * q.w)); most = Math.max(most, 2 * Math.acos(c)) } this.was[i][k] = [q.x, q.y, q.z, q.w] }); return most > .002 ? most : 0 })
    const at = this.feet.map((l) => l.map((o) => o.matrixWorld.elements)); return { turned, feet: at.map((l, i) => [Math.min(l[0][13] - this.floor[i][0], l[1][13] - this.floor[i][1]), l[1][12], l[1][14]]) }
  }
}
