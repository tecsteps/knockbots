// Win rates against the scripted players. node test/rates.mjs [fights per cell] [levels] [robots] [cpu]
import { Opponent } from '../opponent.js'
import { PLAYERS } from './players.mjs'
import { engine, NAMES, LEVELS } from './lib.mjs'
const E = engine()
export function cell(c, level, who, N, cpu, off = 0) { let w = 0, t = 0, long = 0, draws = 0
  for (let s = 0; s < N; s++) { E.w.reset((s * 3 + c) % 10, c, level, s + 1 + off); const p = new PLAYERS[who](s * 13 + c + off), o = cpu ? null : new Opponent(E.w, { level, seed: s * 91 + c + off }); let q = 0; while (!E.g[2]) { const k = p.keys(E.g, E.n); if (o) o.step(k); else E.w.step(k, -1); q++ } t += q; long += !E.g[0]; w += E.g[2] === 2; draws += E.g[2] === 3 }
  return { win: 100 * w / N, sec: t / N / 30, late: 100 * long / N, draws } }
export const WHO = ['masher', 'blocker', 'jumper', 'jabber', 'good', 'lowJabber', 'kicker', 'casual', 'passive', 'turtle']
if (process.argv[1]?.endsWith('rates.mjs')) { const N = +process.argv[2] || 24, list = x => x.split(',').map(Number)
  for (const level of list(process.argv[3] || '0,1,2')) { console.log(LEVELS[level], process.argv[5] ? 'cpu()' : 'brain', 'win % / s,', WHO.join(' ')); const all = WHO.map(() => 0); let n = 0
    for (const c of list(process.argv[4] || '0,1,2,3,4,5,6,7,8,9')) { const r = WHO.map(k => cell(c, level, k, N, process.argv[5])); n++; r.forEach((x, i) => { all[i] += x.win }); console.log(NAMES[c].padEnd(7), r.map(x => x.win.toFixed(0).padStart(3) + '/' + x.sec.toFixed(0).padStart(3)).join(' '), ' avg', (r.slice(0, 8).reduce((a, x) => a + x.win, 0) / 8).toFixed(0)) }
    console.log('all    ', all.map(x => (x / n).toFixed(0).padStart(3) + '    ').join(' '), ' avg', (all.slice(0, 8).reduce((a, b) => a + b) / 8 / n).toFixed(0)) } }
