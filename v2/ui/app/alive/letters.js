// The giant letters as loose things: each one hangs in its place on springs, can ring, jump, swing on its last screw, spin, or lie on the floor.
// Pure numbers; the screen only reads x, y (in letter heights), turn, spin and squash.
import { clamp, mix, smooth, D, TAU } from './math.js'
export class Letters {
  constructor(n, random) { this.rand = random; this.l = Array.from({ length: n }, (_, i) => ({ i, x: 0, y: 0, r: 0, s: 0, q: 0, vx: 0, vy: 0, vr: 0, vs: 0, vq: 0, mode: 'fix', px: .5, py: .5, home: 0 })); this.on = () => {} }
  hit(i, p) { const l = this.l[i]; if (!l) return; for (const k in p) l['v' + k] += p[k] }                // a push on the springs
  crook(i, deg, kick = 1) { const l = this.l[i]; if (!l || l.mode !== 'fix') return; if (!this.l.some(q => q !== l && q.lean)) { l.lean = deg; l.leanT = 0; l.leanFor = this.rand.in(10, 17) } l.vr += deg * 26 * kick; l.vq += .5 } // it gives way and stays a little crooked, until he sees it (repair.js). One at a time: a second one only shakes
  get leaning() { return this.l.filter(l => l.lean && l.mode === 'fix') }
  ring(i, a = 1) { const l = this.l[i]; if (l) { l.vq += .9 * a; l.vr += 40 * a * (this.rand() < .5 ? -1 : 1) } }
  jump(all, a = 1, from = null) { this.l.forEach((l, k) => { const d = from == null ? 0 : Math.abs(k - from) * .035; setTimeoutLike(this, d, () => { if (l.mode === 'fix') { l.vy -= a * this.rand.in(.8, 1.25); l.vr += a * this.rand.in(-26, 26) } }) }) }
  loose(i, side = -1) { const l = this.l[i]; if (!l) return; l.mode = 'hang'; l.px = side < 0 ? .1 : .9; l.py = .06; l.vr += side * -30 }     // one screw left
  fall(i, floor, side = 1) { const l = this.l[i]; if (!l) return; l.mode = 'fall'; l.floor = floor; l.px = .5; l.py = .5; l.vr += side * 14; l.vy -= .2; l.to = side * this.rand.in(15, 20) }
  // somebody hammers at a letter: it shakes, then hangs on one screw, falls, and in the end it is in two pieces. Returns what has just happened
  smash(i, s, floor, t) { const l = this.l[i]; if (!l || !/fix|hang|fall/.test(l.mode)) return ''; l.hurt = t - (l.hurtAt ?? -9) > 5 && l.mode === 'fix' ? 1 : (l.hurt || 0) + 1; l.hurtAt = t; const n = l.hurt, k = 1 + .5 * n; l.vq += .5 * k; l.vr += (s * 70 + this.rand.in(-12, 12)) * k; l.vx -= s * .5 * k; const was = l.mode
    if (was === 'fix' && n >= 3) { l.by = 'user'; this.loose(i, s > 0 ? -1 : 1); l.hurt = 3; return 'hang' } if (was === 'hang' && n >= 5) { l.by = 'user'; this.drop(i, floor, s > 0 ? 1 : -1); l.hurt = 5; return 'fall' } if (was === 'fall' && !l.split) { l.vy -= .7; if (n >= 7) { l.split = 1; return 'crack' } } return 'poke' }
  drop(i, floor, side) { const l = this.l[i], r = l.r; this.fall(i, floor, side); l.r = r * .6 } // torn off its last screw
  join(i) { const l = this.l[i]; if (l) l.split = 0 }
  lift(i, time = .8) { const l = this.l[i]; if (!l || l.mode === 'fix') return; l.mode = 'lift'; l.lean = 0; l.k = 0; l.split = 0; l.time = time; l.from = [l.x, l.y, l.r, l.px, l.py] }
  press(i, y, r) { const l = this.l[i]; if (!l) return; if (l.mode !== 'press') { l.px = .1; l.py = .5 } l.mode = 'press'; l.ty = y; l.tr = r }                    // somebody leans on it and it gives way
  let(i) { const l = this.l[i]; if (!l || l.mode !== 'press') return; l.mode = 'fix'; l.vy -= 5.2; l.vr -= 60; l.vq += .9 }                                       // and it has had enough of that
  spin(i, v) { const l = this.l[i]; if (l) { l.mode = 'spin'; l.vs = v; l.turns = 0 } }
  reset() { for (const l of this.l) if (l.mode !== 'fix') this.lift(l.i, .7); else l.lean = 0 }
  tick(dt) {
    for (const j of [...(this.jobs || [])]) if ((j.t -= dt) <= 0) { this.jobs.splice(this.jobs.indexOf(j), 1); j.f() }
    const n = Math.max(1, Math.ceil(dt * 120)), h = dt / n
    for (const l of this.l) if (l.lean) l.leanT += dt
    for (const l of this.l) for (let k = 0; k < n; k++) {
      const sp = (a, v, w, z, to = 0) => { l[v] += (-w * w * (l[a] - to) - 2 * z * w * l[v]) * h; l[a] += l[v] * h }
      sp('q', 'vq', 34, .10); l.g = (l.g || 0) + ((l.split || 0) - (l.g || 0)) * (1 - Math.exp(-h * 16)); if (!l.split && l.g < .004) l.g = 0
      if (l.mode === 'fix') { sp('x', 'vx', 17, .3); sp('y', 'vy', 15, .32); sp('r', 'vr', l.lean ? 11 : 19, l.lean ? .22 : .16, l.lean || 0); if (l.s) sp('s', 'vs', 9, .3) }
      else if (l.mode === 'press') { l.vy += (-900 * (l.y - l.ty) - 24 * l.vy) * h; l.y += l.vy * h; l.vr += (-700 * (l.r - l.tr) - 18 * l.vr) * h; l.r += l.vr * h; sp('x', 'vx', 17, .3) }
      else if (l.mode === 'hang') { const w = 5.2; l.vr += (-w * w * (l.r - (l.px < .5 ? 38 : -38)) - .55 * w * l.vr) * h; l.r += l.vr * h; sp('x', 'vx', 17, .3); sp('y', 'vy', 15, .4) }
      else if (l.mode === 'fall') { l.vy += 9.5 * h; l.y += l.vy * h; l.x += l.vx * h; if (l.y > l.floor) { l.y = l.floor; if (l.vy > .5) { this.on('letter', { i: l.i, what: 'land', strength: clamp(l.vy / 4) }); l.vr += l.vy * 22 * Math.sign(l.to) } l.vy *= -.28; l.vx *= .6 } const g = l.y >= l.floor - .01 ? 13 : 3; l.vr += (-g * g * (l.r - l.to) - (g > 5 ? 5 : 1) * l.vr) * h; l.r += l.vr * h }
      else if (l.mode === 'spin') { l.vs *= Math.exp(-.55 * h); l.s += l.vs * h; if (Math.abs(l.vs) < 260) { const t = Math.round(l.s / 360) * 360; l.s -= t; if (Math.abs(l.s) < 95) l.mode = 'fix' } sp('r', 'vr', 19, .2); sp('x', 'vx', 17, .3); sp('y', 'vy', 15, .4) }
      else if (l.mode === 'lift') { l.k = Math.min(1, l.k + h / l.time); const e = smooth(l.k); l.x = mix(l.from[0], 0, e); l.y = mix(l.from[1], 0, e); l.r = mix(l.from[2], 0, e); l.vx = l.vy = l.vr = 0; if (l.k === 1) { l.mode = 'fix'; l.vq += .6; l.px = l.py = .5; this.on('letter', { i: l.i, what: 'click', strength: .4 }) } }
    }
  }
  get moving() { return this.l.some(l => l.mode !== 'fix' || l.g || Math.abs(l.x) + Math.abs(l.y) > 1e-4 || Math.abs(l.r - (l.mode === 'fix' && l.lean || 0)) > .01 || Math.abs(l.q) > 1e-4 || Math.abs(l.s) > .05) }
}
function setTimeoutLike(o, t, f) { t > 0 ? (o.jobs ??= []).push({ t, f }) : f() }
