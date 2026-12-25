// Search for TUNE in robots.js: node test/tune.mjs <robots> <levels> [rounds]. The goal is the strength of today's cpu().
import { TUNE, ROBOTS } from '../robots.js'
import { Opponent } from '../opponent.js'
import { PLAYERS } from './players.mjs'
import { duel } from './arena.mjs'
import { engine, NAMES } from './lib.mjs'
// win rate of today's cpu() against each scripted player, average of its ten robots, 60 fights (test/rates.mjs 60 0,1,2 0,1,2,3,4,5,6,7,8,9 cpu)
const WHO = ['masher', 'blocker', 'jumper', 'good', 'casual', 'jabber', 'lowJabber', 'kicker'], GOAL = [[1, 18, 9, 3, 26, 7, 6, 1], [5, 52, 86, 12, 52, 67, 42, 72], [58, 70, 95, 50, 90, 89, 60, 85]]
const FLOOR = ['only sweep', 'only jab', 'only throw'], LEAST = [0, 70, 90] // one button must not be enough
const MAX = [.6, .4, .2, .8, .5, .12, .6, .6, .35, .6], E = engine(), mean = l => l.reduce((a, b) => a + b, 0) / l.length
export function rates(c, level, N, off = 0) { return [...WHO, ...(level ? FLOOR : [])].map(k => { let w = 0; for (let s = 0; s < N; s++) { E.w.reset((s * 3 + c) % 10, c, level, s + 1); const p = new PLAYERS[k](s * 13 + c + off), o = new Opponent(E.w, { level, seed: s * 91 + c + off }); while (!E.g[2]) o.step(p.keys(E.g, E.n)); w += E.g[2] === 2 } return 100 * w / N }) }
// the first five as close as possible, above all the casual player, who is most people; for those who press one button more is fine
const cost = (r, level) => { const g = GOAL[level], mixed = level ? 5 : 8; return (mean(r.slice(0, mixed)) - mean(g.slice(0, mixed))) ** 2 + 2 * Math.max(0, Math.abs(r[3] - g[3]) - 10) + Math.max(0, r[4] - g[4] - 8) ** 2 * .2 + g.reduce((a, x, i) => a + Math.max(0, (i < mixed ? Math.abs(r[i] - x) : x - r[i]) - 14) ** 2, 0) * .05 + r.slice(8).reduce((a, x) => a + Math.max(0, LEAST[level] - x) ** 2, 0) * .1 }
// against the other nine brains: between 30 and 70 percent
const among = (c, level) => { let w = 0; for (let b = 0; b < 10; b++) if (b !== c) for (let i = 0; i < 4; i++) { const s = i * 101 + c * 10 + b; w += i % 2 ? 1 - duel(b, c, level, s).won : duel(c, b, level, s).won } return 100 * w / 36 }
const SENSE = [.5, .7, .3, .7, .4, .4, .7, .6, .4, .6], // below this the character is gone
  LO = c => [.35, 0, SENSE[c], 0], HI = (c, level) => [3.2, MAX[c], c > 7 ? 3 : 2, [1, .7, .4][level]]
if (process.argv[1]?.endsWith('tune.mjs')) for (const c of process.argv[2].split(',').map(Number)) for (const level of process.argv[3].split(',').map(Number)) {
  let best = TUNE[c][level].slice(); best[2] = Math.max(SENSE[c], best[2]); let N = +process.argv[5] || 20, q = c * 7 + level + 1; const rnd = () => (q = Math.imul(q ^ q >>> 15, 0x2c1b3c6d) + 0x9e3779b9 | 0, (q >>> 0) / 4294967296)
  const test = t => { ROBOTS[c].tune[level] = t; const r = rates(c, level, N), a = among(c, level); return [cost(r, level) + Math.max(0, Math.abs(a - 50) - 20) ** 2 * .3, r] }; let [bc, br] = test(best); const rounds = +process.argv[4] || 20
  for (let i = 0; i < rounds && bc > 20; i++) { const w = i < rounds / 2 ? 1 : .45, hi = HI(c, level), lo = LO(c), t = best.map((v, j) => +Math.min(hi[j], Math.max(lo[j], j === 0 ? v * Math.exp((rnd() * 2 - 1) * .8 * w) : v + (rnd() * 2 - 1) * (j === 2 ? .8 : hi[j] * .6) * w)).toFixed(2)); const [k, r] = test(t); if (k < bc) { bc = k; br = r; best = t } }
  ROBOTS[c].tune[level] = best; console.log(c, level, JSON.stringify(best), NAMES[c], 'cost', bc.toFixed(0), 'avg', mean(br.slice(0, level ? 5 : 8)).toFixed(0), [...WHO, ...FLOOR].slice(0, br.length).join(' '), br.map(x => x.toFixed(0)).join(' ')) }
