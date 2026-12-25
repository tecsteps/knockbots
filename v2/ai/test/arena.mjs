// Brains against today's cpu(), and against each other. A brain on the left side is softened like the computer when it
// meets cpu(); between two brains both hit at full strength. watch() also looks for standoffs: ticks without a contact.
import { Opponent } from '../opponent.js'
import { Mind } from '../mind.js'
import { ROBOTS } from '../robots.js'
import { fairStep } from '../step.js'
import { engine, NAMES, LEVELS, pct } from './lib.mjs'
const E = engine(), { w, g, n } = E
export function duel(a, b, level, seed, cpu) { w.reset(a, b, level, seed + 1); const p = new Mind(ROBOTS[a], a, level, seed * 3 + 1, 0), q = cpu ? null : new Mind(ROBOTS[b], b, level, seed * 5 + 2, 1); let t = 0, ev = 0, since = 0, quiet = 0
  while (!g[2]) { const k = p.think(g, n); if (cpu) fairStep(w, g, n, k, -1, level, 0); else w.step(k, q.think(g, n)); t++; if (g[3] !== ev) { ev = g[3]; since = 0 } else quiet = Math.max(quiet, ++since) }
  return { won: g[2] === 1 ? 1 : g[2] === 3 ? .5 : 0, ticks: t, quiet, late: !g[0] } }
export function versusCpu(level, N) { return NAMES.map((_, c) => { let s = 0, t = 0; for (let i = 0; i < N; i++) { const r = duel(c, (c + 1 + i % 9) % 10, level, i * 7 + c, true); s += r.won; t += r.ticks } return { win: 100 * s / N, sec: t / N / 30 } }) }
export function roundRobin(level, N) { const win = NAMES.map(() => 0), grid = NAMES.map(() => NAMES.map(() => 0)); let t = 0, fights = 0, quiet = 0, late = 0
  for (let a = 0; a < 10; a++) for (let b = 0; b < 10; b++) if (a !== b) for (let i = 0; i < N; i++) { const r = duel(a, b, level, i * 101 + a * 10 + b); win[a] += r.won; win[b] += 1 - r.won; grid[a][b] += r.won / N / 2; grid[b][a] += (1 - r.won) / N / 2; t += r.ticks; fights++; quiet = Math.max(quiet, r.quiet); late += r.late }
  return { win: win.map(x => 100 * x / (18 * N)), grid, sec: t / fights / 30, quiet: quiet / 30, late: 100 * late / fights } }
if (process.argv[1]?.endsWith('arena.mjs')) for (const level of (process.argv[3] || '0,1,2').split(',').map(Number)) { const N = +process.argv[2] || 4, c = versusCpu(level, N * 9), r = roundRobin(level, N)
  console.log(LEVELS[level]); console.log('  against cpu()  ', NAMES.map((x, i) => x + pct(c[i].win, 100)).join(' '), ' avg', (c.reduce((a, x) => a + x.win, 0) / 10).toFixed(0)); console.log('  each other     ', NAMES.map((x, i) => x + pct(r.win[i], 100)).join(' '), ' length', r.sec.toFixed(0), 's, longest pause', r.quiet.toFixed(0), 's, on time', r.late.toFixed(0), '%') }
