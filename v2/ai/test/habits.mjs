// Every habit in a running fight: does it come, and does the answer from CHARACTERS.md work? The player sees the
// tell and everything else 12 ticks late (Easy, Normal) or 9 (Hard), and uses only the keys a person would.
import assert from 'node:assert/strict'
import { Opponent } from '../opponent.js'
import { Player } from './players.mjs'
import WEIGHT from './weights.js'
import { engine, NAMES, LEVELS, pct } from './lib.mjs'
const J = 4, D = 8, P = 16, K = 32, G = 64, Q = 128, X = 256
const tap = (p, k) => p.t % 2 ? k : k & 15, reach = (p, r, k) => p.d > r ? p.f : tap(p, k), sig = o => o.act === 16
// jump up and kick on the way down
const drop = (p, a, dir = 0) => { const { me } = p; return a < 2 ? J | dir : me.y > 0 && me.act === 2 && me.vy < 0 && me.y < 1.42 ? tap(p, K) | dir : me.y > 0 ? dir : 0 }
const stand = () => 0, guard = () => Q
// [robot, habit, damage it should bring, before the tell, after it: a = ticks since it was seen, last: another safe answer]
export const HABITS = [
  [0, 'coil', 25, (p) => p.d > 2.3 ? p.f : Q, (p, a) => p.blocked || a > 60 ? reach(p, 1.5, G) : Q],
  [0, 'pose', 14, stand, p => reach(p, 1.84, K)],
  [1, 'guard', 20, p => p.d > 1.4 ? p.f : 0, p => reach(p, 1.5, G)],
  [1, 'thumb', 16, stand, (p, a) => drop(p, a)],
  [2, 'encore', 13, p => p.d < 2.2 && p.foe.y < .1 ? p.b : 0, p => p.foe.y > 1.25 ? tap(p, D | p.f | P) : D],
  [3, 'hand', 20, stand, p => reach(p, 1.5, G)],
  [4, 'slide', 16, p => p.d > 2.2 ? p.f : p.b, (p, a) => drop(p, a)],
  [4, 'slide', 14, p => p.d > 2.2 ? p.f : p.b, (p, a) => p.blocked || a > 40 ? reach(p, 1.84, K) : Q | D, 'low guard'],
  [4, 'hood', 20, p => p.d > 2.6 ? p.f : p.foe.act !== 8 && p.d < 1.64 ? p.b : 0, p => reach(p, 1.5, G)],
  [5, 'silence', 19, p => p.d > 2 ? p.f : Q, (p, a) => p.blocked || a > 80 ? reach(p, 1.6, K) : Q],
  [5, 'three', 18, stand, (p, a) => !(p.foe.act === 6 && p.foe.fr + p.see > 18 || a > 45) || !p.free ? D : p.d > 1.34 ? p.f : tap(p, D | p.f | P)],
  [6, 'nod', 19, guard, (p, a) => p.foe.act === 15 && p.foe.fr > 14 - p.see ? reach(p, 1.86, K) : p.d < 1.66 ? p.b : 0],
  [7, 'palm', 13, p => p.d > 2.5 ? p.f : 0, (p, a) => drop(p, a, p.f)],
  [7, 'palm', 14, p => p.d > 2 ? p.f : 0, (p, a) => p.blocked || a > 60 ? reach(p, 1.84, K) : Q, 'guard'],
  [7, 'hands', 15, stand, p => reach(p, 1.5, P)],
  [8, 'point', 13, p => Math.abs(p.me.x) > 3 && p.d > 1.8 ? p.f : Q, (p, a) => sig(p.foe) && p.foe.fr > 20 - p.see && !p.near ? reach(p, 1.86, K) : (p.near ??= p.d < 1.42 || Math.abs(p.me.x) > 3.8) ? tap(p, P) : p.d < 1.94 ? p.b : 0],
  [8, 'clank', 12, stand, p => reach(p, 1.74, D | K)],
  [9, 'answer', 23, p => { if (p.me.act === 5) p.did = p.t; return p.t - (p.did || -99) < 45 ? p.d < 1.8 ? p.b : 0 : p.d > 1.45 ? p.f : tap(p, P) }, p => p.foe.act === 15 || sig(p.foe) && p.foe.fr > 6 ? p.d > 2.15 ? p.f : tap(p, p.b | K) : p.d < 1.8 ? p.b : 0],
]
// The encore comes down steeply: the uppercut starts when she is seen at the top of her jump. Later is too late
const E = engine()
export function habits(trials = 40, only) {
  const rows = []
  for (const [id, name, want, before, after, how = ''] of HABITS) if (!only || only.split(',').includes(name)) for (let level = 0; level < 3; level++) {
    let shown = 0, won = 0, sum = 0, wait = 0; const lost = [], see = level === 2 ? 9 : 12
    for (let s = 0; s < trials; s++) {
      E.w.reset(s % 10, id, level, s + 1); const o = new Opponent(E.w, { level, seed: s * 37 + id + level * 1000 }), p = new Player(s, see), { g, n } = E
      const least = (want - 3) * WEIGHT[id][0] * Math.min(...WEIGHT[s % 10].slice(1)); let a = -1, at = 0, hp = 0, mine = 0, left = 0
      p.play = () => { p.blocked = p.blocked || a > 0 && p.me.act === 4 && p.me.dur > 0; const v = p.log[p.log.length - 1], u = p.log[p.log.length - 2] || v; p.foe.vy = p.log.length > 1 ? p.log[1][1] - p.log[0][1] : 0; p.air = p.foe.y + p.foe.vy * see - .00425 * see * see; p.ahead = Math.abs(p.foe.x + (p.log.length > 1 ? p.log[1][0] - p.log[0][0] : 0) * see - p.me.x); return a >= 0 ? after(p, a++) : before(p) }
      for (let t = 0; t < 4000 && !g[2]; t++) {
        if (name === 'silence' && g[70] >= 32 && g[71] >= 32) break // the answer is a kick, and this player has no legs left
        if (o.mind.tell?.name === name && !at) { at = t; hp = g[30]; mine = g[11]; shown++; wait += t }
        if (at && t === at + see) { a = 0; p.q = [] }
        o.step(p.keys(g, n)); if (at) { left = hp - g[30]; if (t > at + 110 || left >= least || g[11] < mine) break } }
      if (at) { const ok = left >= least && g[11] >= mine; won += ok; sum += ok ? left : 0; if (!ok) lost.push(s) }
    }
    rows.push({ robot: NAMES[id], habit: how ? name + ', ' + how : name, level, trials, shown, won, lost, damage: won ? sum / won : 0, wait: shown ? wait / shown / 30 : 0, want })
  }
  return rows
}
if (process.argv[1]?.endsWith('habits.mjs')) for (const r of habits(+process.argv[2] || 40, process.argv[3])) console.log(r.robot.padEnd(7), r.habit.padEnd(16), LEVELS[r.level].padEnd(6), 'seen in', pct(r.shown, r.trials), '% of fights, first after', r.wait.toFixed(0).padStart(3), 's, answer works', pct(r.won, r.shown), '%, damage', r.damage.toFixed(1), '/', r.want, r.lost.slice(0, 6).join())
