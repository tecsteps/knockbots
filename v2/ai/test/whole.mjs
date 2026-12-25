// The two modes, computer against computer with the same seeds. "Stay whole": no counter ever reaches a limit,
// every fight ends by health or time.
import assert from 'node:assert/strict'
import { Opponent } from '../opponent.js'
import { Mind } from '../mind.js'
import { ROBOTS } from '../robots.js'
import { engine, LEVELS } from './lib.mjs'
const { w } = engine(), LIMIT = [[55, 13], [56, 13], [57, 26], [69, 32], [70, 32], [71, 32]], GONE = [[55, 28], [56, 28], [69, 32], [70, 32], [71, 32]]
export function whole(N = 1) {
  const out = []
  for (const level of [0, 1, 2]) for (const mode of [false, true]) { let n = 0, ticks = 0, left = 0, bell = 0, maimed = 0
    for (let a = 0; a < 10; a++) for (let b = 0; b < 10; b++) for (let i = 0; i < N; i++) {
      const seed = i * 7919 + a * 131 + b * 17 + level + 1; w.reset(a, b, level, seed); const foe = new Opponent(w, { level, seed, whole: mode }), me = new Mind(ROBOTS[a], a, level, seed * 5 + 2, 0), g = foe.g; let t = 0
      for (; !g[2] && t < 9000; t++) { foe.step(me.think(g, foe.n)); if (mode) for (const s of [0, 3]) for (const [o, limit] of LIMIT) assert.ok(g[o + s] < limit, `word ${o + s} reached ${g[o + s]}`) }
      assert.ok(g[2], 'no end'); if (mode) assert.ok(g[0] <= 0 || !g[11] || !g[30], 'ended without health or time'); n++; ticks += t; left += g[2] === 1; bell += g[0] <= 0; for (const s of [0, 3]) if (GONE.some(([o, limit]) => g[o + s] >= limit)) maimed++ }
    out.push(`${LEVELS[level]}, ${mode ? 'stay whole' : 'break apart'}: ${n} fights, ${(ticks / n / 30).toFixed(1)} s, the player's side (full damage) wins ${(100 * left / n).toFixed(0)} %, to the bell ${bell}, robots without a limb or head at the end ${maimed} of ${2 * n}`) }
  return out
}
if (process.argv[1]?.endsWith('whole.mjs')) console.log(whole(+process.argv[2] || 1).join('\n') + '\nPASS')
