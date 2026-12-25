// The big fighter between two strikes: he looks at the small one, tilts his head at what he sees, knocks his fists together, shrugs. Bends the pose of the clip
// in the robot's own unmirrored space, like reach.js, and takes it back before the next picture. Any strike or step ends it at once.
import * as THREE from 'three'
import { Q0, add, sub, mul, rot, qmul, qinv, qnorm, qaxis, slerp, between, unit, smooth, clamp, mix } from './num.js'
const V = new THREE.Vector3(), bump = (u, a, b, c, d) => smooth((u - a) / (b - a)) * (1 - smooth((u - c) / (d - c)))
const BITS = { fists: 1.5, shrug: 1.7, tilt: 1.6, nod: 1, crack: 1.7, hips: 3.9, swat: .95, eye: 1.35, bow: 1.9, big: 1.8, chin: 2.4, point: 1.6, pat: 1.9, warm: 2.4, look: 2.2, write: 3, weigh: 2.6, drum: 1.8, back: 2 }

export class Mate {
  constructor(bot, reach, turn, emit) { this.tall = 1; this.bot = bot; this.reach = reach; this.turn = turn; this.emit = emit; this.kept = new Map(); this.dir = null; this.on = 0; this.bit = null; this.free = 0 }
  undo() { for (const [o, q] of this.kept) o.quaternion.copy(q); this.kept.clear() }
  play(n) { if (BITS[n] && this.on > .5 && !this.bit) { this.bit = { n, t: 0, k: 0 }; this.emit('fighterAct', { name: n, strength: .4, duration: BITS[n] }) } }
  spin(n, r) { const o = this.bot.bones[n]; if (!o) return; if (!this.kept.has(o)) this.kept.set(o, o.quaternion.clone()); const par = this.reach.at(o.parent)[1], q = this.reach.at(o)[1]; o.quaternion.set(...qnorm(qmul(qinv(par), qmul(r, q)))) }
  hand(s, goal, w, n = 5, [end, low, top] = ['hand_', 'forearm_', 'upperarm_']) { const B = this.bot.bones, tip = B[end + s], want = [0, 1, 2].map((_, i) => mix(this.reach.at(tip)[0][i], goal[i], w)); for (let it = 0; it < n; it++) for (const [b, k] of [[low + s, .8], [top + s, .7]]) { const p = this.reach.at(B[b])[0], e = this.reach.at(tip)[0]; this.spin(b, slerp(Q0, between(unit(sub(e, p)), unit(sub(want, p))), k)) } }
  // free: he stands and nothing is asked of him
  tick(dt, free) { // his look itself is gaze.js
    this.tilt = this.nod = 0;
    this.free = free ? this.free + dt : 0; this.on = clamp(this.on + (free ? dt / .35 : -dt / .09)); const B = this.bot.bones, on = smooth(this.on); if (on < .002 || !B.head) { this.bit = null; return }
    const b = this.bit, H = this.tall; let tilt = 0, nod = 0; if (b) { b.t += dt; const u = b.t / BITS[b.n]; if (u >= 1) this.bit = null; else {
      if (b.n === 'fists' || b.n === 'crack') { const e = bump(u, 0, .22, .8, 1), T = [.36, .6], hit = Math.max(...T.map(x => 1 - clamp(Math.abs(u - x) / .1))), gap = .105 + .13 * (1 - smooth(hit)) * (u > .2 ? 1 : 1.6); this.hand('L', [.44, 1.12, -gap], on * e); this.hand('R', [.44, 1.12, gap], on * e); while (b.k < 2 && u > T[b.k]) { b.k++; this.emit('fists', { strength: .6 }) } nod = .12 * e * hit }
      else if (b.n === 'shrug') { const e = bump(u, 0, .24, .62, 1); this.spin('clavicle_L', qaxis([1, 0, 0], .2 * e * on)); this.spin('clavicle_R', qaxis([1, 0, 0], -.2 * e * on)); this.hand('L', [.34, 1.02, -.62], on * e * .9); this.hand('R', [.3, 1.02, .66], on * e * .9); tilt = .2 * e }
      else if (b.n === 'hips') { const e = bump(u, 0, .11, .87, 1); this.hand('L', [.16, 1.0, -.44], on * e); this.hand('R', [.16, 1.0, .44], on * e) } // arms akimbo: the view is free on whoever is busy at his knee
      else if (b.n === 'swat') { const e = bump(u, 0, .28, .8, 1), o = smooth((u - .3) / .16) * (1 - smooth((u - .62) / .25)); this.hand('L', [mix(.36, 1.12, o), mix(1.30, .92, o), mix(-.36, .02, o)], on * e, 16); tilt = -.1 * e } // a lazy slap, as at a fly
      else if (b.n === 'eye') { const e = bump(u, .04, .19, .66, 1), r = .025 * Math.sin(b.t * 24) * bump(u, .25, .32, .58, .68); this.hand('L', [.40 + r, 1.50 + r, -.10], e * on, 14) } // something got into it
      // the little scenes of the nine (who.js, duo): heights are Volt's, stretched to the body
      else if (b.n === 'bow') { const e = bump(u, 0, .3, .62, 1) * on; this.spin('spine_01', qaxis([0, 0, 1], -.26 * e)); this.spin('spine_03', qaxis([0, 0, 1], -.24 * e)); this.hand('L', [.12, .84 * H, -.24], e); this.hand('R', [.12, .84 * H, .24], e); nod = .3 * e }
      else if (b.n === 'big') { const e = bump(u, 0, .26, .72, 1) * on; this.spin('spine_03', qaxis([0, 0, 1], .10 * e)); this.hand('L', [.22, 1.42 * H, -.78 * H], e); this.hand('R', [.22, 1.42 * H, .78 * H], e) } // this is how big I am
      else if (b.n === 'chin') { const e = bump(u, 0, .18, .82, 1) * on; this.hand('R', [.30, 1.40 * H + .012 * Math.sin(b.t * 7), .04], e, 12); this.hand('L', [.26, 1.08 * H, .14], e, 8); tilt = .16 * e } // thinks about him
      else if (b.n === 'point') { const e = bump(u, 0, .2, .7, 1) * on, j = .05 * Math.sin(b.t * 13) * bump(u, .25, .32, .6, .68); this.hand('R', [.72, 1.02 * H + j, .10], e, 12); nod = .10 * e }
      else if (b.n === 'pat') { const e = bump(u, 0, .24, .78, 1) * on, j = .07 * Math.max(0, Math.sin(b.t * 11)) * bump(u, .26, .3, .7, .76); this.spin('spine_01', qaxis([0, 0, 1], -.22 * e)); this.hand('R', [.80, 1.06 * H + j, .06], e, 14); nod = .12 * e } // good boy
      else if (b.n === 'warm') { const e = bump(u, 0, .2, .8, 1) * on, j = .03 * Math.sin(b.t * 9); this.hand('L', [.46, 1.06 * H + j, -.17], e); this.hand('R', [.46, 1.06 * H - j, .17], e); nod = .08 * e }
      else if (b.n === 'write') { const e = bump(u, 0, .14, .84, 1) * on, w = u < .66 ? 1 : 0; this.hand('L', [.38, 1.10 * H, -.02], e, 10); this.hand('R', [.40 + .02 * Math.sin(b.t * 17) * w, (1.19 + .12 * smooth((u - .66) / .1)) * H + .012 * Math.sin(b.t * 23) * w, .05 + .05 * Math.sin(b.t * 3.1) * w], e, 12); nod = (u < .66 ? .3 : .02) * e } // a note on his frosted forearm. Reads it, looks up
      else if (b.n === 'weigh') { const e = bump(u, 0, .16, .84, 1) * on, j = .13 * Math.sin(b.t * 4.2) * (1 - smooth((u - .5) / .3)) + .17 * smooth((u - .55) / .2); this.hand('L', [.40, 1.12 * H - j, -.40], e, 8); this.hand('R', [.40, 1.12 * H + j, .40], e, 8); tilt = .8 * j * e } // weighs him. Too light
      else if (b.n === 'drum') { const e = bump(u, 0, .16, .86, 1) * on, j = Math.sin(b.t * 19); this.hand('L', [.40 + .05 * j, 1.0 * H, -.16], e, 8); this.hand('R', [.40 - .05 * j, 1.0 * H, .16], e, 8); while (b.k < 5 && b.t * 19 > 6.3 + b.k * 3.14) { b.k++; this.emit('fists', { strength: .35 }) } } // here, hit here
      else if (b.n === 'back') { const e = bump(u, 0, .18, .84, 1) * on, j = Math.max(0, Math.sin(b.t * 7)); for (const [s, z] of [['L', -.24], ['R', .24]]) this.hand(s, [.42 + .24 * j, 1.12 * H, z], e, 8); nod = .06 * e } // further back please, like behind a lorry
      else if (b.n === 'look') { const e = bump(u, 0, .2, .8, 1) * on; this.spin('spine_02', qaxis([0, 1, 0], .30 * Math.sin(u * 6.3) * e)); this.hand('L', [.30, 1.18 * H, -.30], e * .7); tilt = -.12 * e }
      else if (b.n === 'tilt') tilt = .34 * bump(u, 0, .18, .7, 1); else if (b.n === 'nod') nod = .22 * Math.max(0, Math.sin(u * 12.6)) * (1 - u) } }
    this.tilt = tilt * on; this.nod = nod * on
  }
}
