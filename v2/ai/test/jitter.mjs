// Trembling: how often a minute a robot changes its mind about walking, guarding or crouching within 4 ticks (a seventh of a second)
import { Opponent } from '../opponent.js'
import { PLAYERS } from './players.mjs'
import { engine } from './lib.mjs'
const E = engine()
export function jitter(c, level, names = ['good', 'casual', 'blocker', 'passive', 'kiter', 'jumper'], N = 2) { const { w, g, n } = E; let bad = 0, T = 0
  for (const k of names) for (let s = 0; s < N; s++) { w.reset((s * 3 + c) % 10, c, level, s * 53 + c); const p = new PLAYERS[k](s * 7 + c), o = new Opponent(w, { level, seed: s * 53 + c }); let was = -1, since = 99
    for (; !g[2]; T++) { o.step(p.keys(g, n)); const free = !g[33] && !g[28], m = free ? o.keys & 139 : -1; if (m !== was) { if (since < 4 && m >= 0 && was >= 0) bad++; was = m; since = 0 } since++ } }
  return bad / T * 1800 }
if (process.argv[1].endsWith('jitter.mjs')) for (const l of [0, 1, 2]) console.log(l, Array.from({ length: 10 }, (_, c) => jitter(c, l).toFixed(1)).join(' '))
