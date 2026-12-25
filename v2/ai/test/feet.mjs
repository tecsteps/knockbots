// Nervous feet: how often a minute a robot turns round between a step in and a step back within 10 ticks (a third of a
// second), and how many of its walks are 8 ticks or shorter. Against somebody who stands close and guards, and an ordinary
// player. Today's cpu() turns 3 to 6 times a minute. node test/feet.mjs [fights] [cpu]
import { Opponent } from '../opponent.js'
import { Player, PLAYERS } from './players.mjs'
import { engine, NAMES, LEVELS } from './lib.mjs'
const { w, g, n } = engine()
class Near extends Player { play() { return this.d > 1.7 ? this.f : this.t % 60 < 40 ? 128 : 0 } }
export function feet(c, level, N = 8, cpu, who = [Near, PLAYERS.casual, PLAYERS.good]) { return who.map(Who => { let turns = 0, short = 0, T = 0
  for (let i = 0; i < N; i++) { w.reset(i % 10, c, level, i * 9 + c); const p = new Who(i * 5 + c), o = cpu ? null : new Opponent(w, { level, seed: i * 9 + c }); let dir = 0, len = 0, last = 0, end = -99
    for (let t = 0; !g[2] && t < 2700; t++, T++) { const k = p.keys(g, n); o ? o.step(k) : w.step(k, -1); if (g[1] > 0) continue; const d = g[31] === 1 ? g[34] * g[29] > 0 ? 1 : -1 : 0
      if (d !== dir) { if (dir) { short += len <= 8; last = dir; end = t } if (d && last === -d && t - end <= 10) turns++; dir = d; len = 0 } len++ } }
  return { turns: turns / T * 1800, short: short / T * 1800 } }) }
if (process.argv[1]?.endsWith('feet.mjs')) for (const level of [0, 1, 2]) { const x = NAMES.map((_, c) => feet(c, level, +process.argv[2] || 8, process.argv[3])); console.log(LEVELS[level], 'quick turns / short walks a minute: guards close by, ordinary, good player:', x.map((r, i) => NAMES[i] + ' ' + r.map(q => q.turns.toFixed(1) + '/' + q.short.toFixed(0)).join(' ')).join(', ')) }
