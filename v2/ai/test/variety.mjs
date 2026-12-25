// Is it a fight or a loop? Per robot: row: the most damage before the player has a turn (free for 12 ticks, or an own blow); long: the same without counting own blows as a turn, the share of the
// most frequent first blow, and the share of the most frequent three blows in a row. node test/variety.mjs [level] [fights]
import { Opponent } from '../opponent.js'
import { ATTACK } from '../step.js'
import { PLAYERS } from './players.mjs'
import { engine, NAMES } from './lib.mjs'
const E = engine(), { w, g, n } = E, top = o => { const e = Object.entries(o).sort((a, b) => b[1] - a[1]), all = e.reduce((s, x) => s + x[1], 0); return [100 * e[0][1] / all, e[0][0]] }
const NAME = { 5: 'jab', 8: 'low', 6: 'boot', 9: 'sweep', 7: 'throw', 15: 'upper', 27: 'round', 28: 'headbutt', 29: 'backfist', 16: 'SIG', 10: 'dive', 26: 'airjab' }
export function variety(level, fights) { return NAMES.map((_, c) => { const first = {}, three = {}, open = {}; let row = 0, long = 0
  for (let s = 0; s < fights; s++) { w.reset(s % 10, c, level, s * 17 + 1); const o = new Opponent(w, { level, seed: s * 17 + 1 }), p = new PLAYERS[s % 2 ? 'casual' : 'good'](s * 3 + c), seq = []; let act = 0, fr = 0, free = 99, sum = 0, all = 0, was = 0, hp = 150
    while (!g[2]) { o.step(p.keys(g, n)); if (g[1] > 0) continue; const a = g[31]; if (ATTACK(a) && (a !== act || g[32] < fr)) seq.push(NAME[a]); act = a; fr = g[32]
      free = !g[14] && !g[9] ? free + 1 : 0; if (free >= 12) sum = all = 0; const own = ATTACK(g[12]); if (own && !was) sum = 0; was = own; // an own blow is a turn too
      if (g[11] < hp) { sum += hp - g[11]; all += hp - g[11]; row = Math.max(row, sum); long = Math.max(long, all) } hp = g[11] }
    first[seq[0]] = (first[seq[0]] || 0) + 1; const o3 = seq.slice(0, 3).join(' '); open[o3] = (open[o3] || 0) + 1; for (let i = 0; i + 3 <= seq.length; i++) { const k = seq.slice(i, i + 3).join(' '); three[k] = (three[k] || 0) + 1 } }
  const [f, fk] = top(first), [t, tk] = top(three); return { row, long, first: f, firstName: fk, triple: t, tripleName: tk, openings: Object.keys(open).length } }) }
if (process.argv[1]?.endsWith('variety.mjs')) variety(+(process.argv[2] ?? 1), +process.argv[3] || 60).forEach((v, c) => console.log(NAMES[c].padEnd(7), 'most damage in a row', v.row, '| first blow', v.firstName, v.first.toFixed(0) + ' %,', v.openings, 'different openings | most frequent three', v.tripleName, v.triple.toFixed(0) + ' %'))
