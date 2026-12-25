// The way of fighting in numbers, measured against the same good player, level by level.
import { Opponent } from '../opponent.js'
import { PLAYERS } from './players.mjs'
import { engine, NAMES } from './lib.mjs'
import { ATTACK } from '../step.js'
const NAME = { 5: 'jab', 8: 'low', 6: 'boot', 9: 'sweep', 7: 'throw', 15: 'upper', 27: 'round', 28: 'headbutt', 29: 'backfist', 16: 'SIG', 10: 'dive', 26: 'airjab' }
export function style(level = 1, fights = 40, who = ['good', 'masher', 'blocker', 'jumper']) {
  const E = engine(), { g, n } = E, out = []
  for (let c = 0; c < 10; c++) { const s = { robot: NAMES[c], ticks: 0, d: 0, guard: 0, seen: 0, stopped: 0, jumps: 0, attacks: 0, moves: {}, tells: {}, gap: [], fwd: 0, back: 0, still: 0, near: 0, mid: 0, far: 0 }
    for (const w of who) for (let f = 0; f < fights; f++) { E.w.reset((f * 3 + 1) % 10, c, level, f + 9); const p = new PLAYERS[w](f * 11 + c), o = new Opponent(E.w, { level, seed: f * 17 + c }); let act = 0, fr = 0, last = 0, tl = '', ev = 0
      while (!g[2]) { o.step(p.keys(g, n)); s.ticks++; const d = Math.abs(g[8] - g[27]), a = g[31]; s.d += d; d < 1.6 ? s.near++ : d < 2.6 ? s.mid++ : s.far++; if (a === 4) s.guard++; if (a === 1) g[34] * g[29] > 0 ? s.fwd++ : s.back++; if (a === 0) s.still++
        if (a === 2 && act !== 2 && !ATTACK(act)) s.jumps++; if (ATTACK(a) && (a !== act || g[32] < fr)) { s.attacks++; s.moves[NAME[a]] = (s.moves[NAME[a]] || 0) + 1; if (last) s.gap.push(s.ticks - last); last = s.ticks }
        if (g[3] !== ev) { ev = g[3]; if (g[7] === 0 && g[46] !== 6) { s.seen++; if (g[6] === 1) s.stopped++ } }
        const q = o.tell?.name; if (q && q !== tl) s.tells[q] = (s.tells[q] || 0) + 1; tl = q; act = a; fr = g[32] } }
    out.push(s) }
  return out }
const T = (a, b) => Math.round(100 * a / b)
export const line = s => { const top = Object.entries(s.moves).sort((a, b) => b[1] - a[1]); return `${s.robot.padEnd(7)} ${(s.d / s.ticks).toFixed(2)} m (near ${T(s.near, s.ticks)} mid ${T(s.mid, s.ticks)} far ${T(s.far, s.ticks)}) | ${(s.attacks / s.ticks * 1800).toFixed(0)} attacks/min | guards ${T(s.guard, s.ticks)} % of the time, stops ${T(s.stopped, s.seen)} % of blows | jumps ${(s.jumps / s.ticks * 1800).toFixed(1)}/min | walks in ${T(s.fwd, s.ticks)} back ${T(s.back, s.ticks)} still ${T(s.still, s.ticks)} | ${top.map(([k, v]) => k + ' ' + T(v, s.attacks)).join(', ')} | habits/min ${Object.entries(s.tells).map(([k, v]) => k + ' ' + (v / s.ticks * 1800).toFixed(1)).join(', ')}` }
if (process.argv[1]?.endsWith('style.mjs')) for (const s of style(+(process.argv[2] ?? 1), +process.argv[3] || 25)) console.log(line(s))
