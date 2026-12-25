// One robot of the choice page, large or small: plays gestures (acts.js) on a Puppet, breathes in between, and knows which gestures the visitor has seen least.
import { Puppet, Goal } from './puppet.js'
import { ACTS, BODY, breath } from './acts.js'
import { TAU } from '../alive/math.js'
const KEY = 'knockbots2.pick'; let seen = null
const memory = () => { if (!seen) try { seen = JSON.parse(localStorage.getItem(KEY)) || {} } catch { seen = {} } return seen }
// the least seen first; among equals by chance, and never the one of last time while there is another
export function next(key, n) { const m = memory(), c = m[key] ??= { n: [], l: -1 }; let best = [], low = 1e9; for (let i = 0; i < n; i++) { if (i === c.l && n > 1) continue; const k = c.n[i] || 0; if (k < low) { low = k; best = [i] } else if (k === low) best.push(i) } const i = best[Math.random() * best.length | 0]; c.n[i] = (c.n[i] || 0) + 1; c.l = i; try { localStorage.setItem(KEY, JSON.stringify(m)) } catch {} return i }
export class Actor {
  constructor(id, body, opts) { this.id = id; this.body = body && new Puppet(body.root, body.rest, { ...BODY[id], ...opts }); this.time = Math.random() * 9; this.act = null; this.u = new Goal(); this.on = 0 }
  get busy() { return !!this.act }
  // kind: a list of ACTS[id], or a gesture itself. d: { delay, end() }
  play(kind, d = {}) { let g = kind, n = 0; if (typeof kind === 'string') { const l = ACTS[this.id][kind]; if (!l) return null; n = globalThis.kbPick?.take ?? next(this.id + '.' + kind, l.length); g = l[n % l.length] } const was = this.act; this.act = { g, len: g[0], f: g[1], o: g[2] || {}, kind: d.kind || (typeof kind === 'string' ? kind : 'meet'), n, t: -(d.delay || 0), end: d.end, sound: 0 }; was?.end?.(false); return this.act }
  stop() { const a = this.act; this.act = null; a?.end?.(false) }
  // moves on by dt; heard(name) for every sound of the gesture. Then the caller fills u.look with a place and calls body.frame
  step(dt, heard) { const u = this.u = new Goal(), a = this.act; this.time += dt; if (a) { a.t += dt; if (a.t >= 0) { a.f(u, Math.min(a.t, a.len)); const s = a.o.snd; while (s && a.sound < s.length && s[a.sound][0] <= a.t) heard?.(s[a.sound++][1]) } if (a.t >= a.len) { this.act = null; a.end?.(true) } }
    const [hz, deg] = breath[this.id], w = Math.sin(this.time * TAU * hz); u.lean -= deg * w; u.up += .0022 * deg * w; if (this.id === 'onyx') u.jaw += 3 + 3 * w
    return u }
}
