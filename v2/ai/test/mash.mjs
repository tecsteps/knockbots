// Two ways to spoil a fight: one button again and again at a human pace, and staying away. Win rates and the longest
// time without a touch. node test/mash.mjs [fights] [levels] [robots] [cpu]
import { Opponent } from '../opponent.js'
import { PLAYERS, BUTTONS, SHY } from './players.mjs'
import { engine, NAMES, LEVELS } from './lib.mjs'
const E = engine(), { w, g, n } = E
export const MASH = Object.keys(BUTTONS).map(k => 'only ' + k), AWAY = Object.keys(SHY)
export function spoil(c, level, who, N, cpu) { let won = 0, longest = 0, over = 0, ticks = 0
  for (let s = 0; s < N; s++) { w.reset((s * 3 + c) % 10, c, level, s * 23 + c); const p = new PLAYERS[who](s * 3 + c), o = cpu ? null : new Opponent(w, { level, seed: s * 23 + c }); let ev = 0, since = 0, most = 0
    while (!g[2]) { const k = p.keys(g, n); if (o) o.step(k); else w.step(k, -1); ticks++; if (g[3] !== ev) { ev = g[3]; since = 0 } else most = Math.max(most, ++since) }
    won += g[2] === 2; longest = Math.max(longest, most); over += most > 600 }
  return { win: 100 * won / N, longest: longest / 30, over, sec: ticks / N / 30 } }
if (process.argv[1]?.endsWith('mash.mjs')) { const N = +process.argv[2] || 20, list = x => x.split(',').map(Number), cpu = process.argv[5]
  for (const level of list(process.argv[3] || '0,1,2')) { console.log(LEVELS[level], cpu ? 'cpu()' : 'brain', 'win %:', MASH.join(', '), '| win % / longest without a touch in s:', AWAY.join(', ')); const sum = MASH.map(() => 0); let q = 0
    for (const c of list(process.argv[4] || '0,1,2,3,4,5,6,7,8,9')) { const a = MASH.map(k => spoil(c, level, k, N, cpu).win), b = AWAY.map(k => spoil(c, level, k, Math.ceil(N / 2), cpu)); q++; a.forEach((x, i) => { sum[i] += x }); console.log(NAMES[c].padEnd(7), a.map(x => x.toFixed(0).padStart(4)).join(''), ' | ', b.map(x => x.win.toFixed(0).padStart(3) + '/' + x.longest.toFixed(0).padStart(3)).join('  ')) }
    console.log('all    ', sum.map(x => (x / q).toFixed(0).padStart(4)).join('')) } }
