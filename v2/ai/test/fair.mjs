// Fair play. Two fights run with the same keys until tick T; then the player does something else in the second one.
// The computer must press exactly the same keys in both for at least its reaction time, unless its own body was
// touched. Also: same seed, same fight; Training stands still; no impossible throws or signatures are asked for.
import assert from 'node:assert/strict'
import { Opponent } from '../opponent.js'
import { LEVEL } from '../mind.js'
import { engine, random, NAMES, LEVELS } from './lib.mjs'
const A = engine(), B = engine(), KEYS = [16, 32, 64, 24, 40, 26, 144, 256, 4, 6, 5, 8, 128, 136, 1, 2, 0]
export function fair(trials = 600) {
  const first = [[], [], []]; let same = 0
  for (let q = 0; q < trials; q++) { const level = q % 3, c = (q / 3 | 0) % 10, r = random(q + 77), R = LEVEL[level].react, T = 60 + (r() * 900 | 0), other = KEYS[r() * KEYS.length | 0]; let k = 0
    A.w.reset(q % 10, c, level, q); B.w.reset(q % 10, c, level, q); const a = new Opponent(A.w, { level, seed: q }), b = new Opponent(B.w, { level, seed: q })
    for (let t = 0; t < T + 60 && !A.g[2] && !B.g[2]; t++) {
      if (r() < .15) k = r() < .5 ? A.g[10] > 0 ? 2 : 1 : KEYS[r() * KEYS.length | 0]
      a.step(k); b.step(t >= T && t < T + 14 ? other : k)
      if (a.keys !== b.keys) { assert.ok(t > T + R, `${NAMES[c]} ${LEVELS[level]} knew a key after ${t - T} ticks`); first[level].push(t - T); break }
      let touched = false; for (let i = 27; i < 46; i++) if (i !== 39 && A.n[i] !== B.n[i]) touched = true; if (touched || A.g[1] !== B.g[1]) { same++; break } } }
  // same seed, same fight; another seed, another fight
  for (let c = 0; c < 10; c++) { const play = seed => { A.w.reset(0, c, 1, 1); const o = new Opponent(A.w, { level: 1, seed }), r = random(5); let h = 0; for (let t = 0; t < 1500 && !A.g[2]; t++) { o.step(r() < .1 ? KEYS[r() * KEYS.length | 0] : 0); h = Math.imul(h ^ o.keys, 16777619) + 1 | 0 } return h }; assert.equal(play(3), play(3)); assert.notEqual(play(3), play(4)) }
  // Training
  for (let c = 0; c < 10; c++) { A.w.reset(0, c, -1, 1); const o = new Opponent(A.w, { level: -1, seed: 1 }); for (let t = 0; t < 900 && !A.g[2]; t++) { o.step(t % 40 ? A.g[8] < A.g[27] ? 2 : 1 : 16); assert.equal(o.keys, 0) } assert.equal(A.g[11], 150); assert.ok(A.g[30] < 150) }
  // losses
  for (let c = 0; c < 10; c++) for (const w of [[55], [55, 56], [69], [57], [70], [70, 71]]) { A.w.reset(1, c, 2, c); for (const i of w) A.g[i + 3] = 40; const o = new Opponent(A.w, { level: 2, seed: c }), r = random(c), lost = i => A.g[i + 3] >= (i < 57 ? 28 : i === 57 ? 26 : 32); let acts = 0
    for (let t = 0; t < 2500 && !A.g[2]; t++) { A.g[11] = 150; const arm = lost(55) || lost(56), sig = lost(69) || (c === 4 || c === 5 ? lost(57) : lost(55) && lost(56)) /* as it was when the key was chosen: a part can break in the very same tick */; o.step(r() < .06 ? KEYS[r() * KEYS.length | 0] : 0); const k = o.keys; if (k & 64) assert.ok(!arm, 'throw without an arm'); if (k & 256) assert.ok(!sig, 'signature without its part'); if (A.g[31] >= 5) acts++ } assert.ok(acts > 100, `${NAMES[c]} without ${w} does nothing`) }
  return { trials, touchedFirst: same, earliestReaction: first.map((x, i) => `${LEVELS[i]} ${Math.min(...x)} ticks = ${Math.round(Math.min(...x) * 33.3)} ms, median ${x.sort((p, q) => p - q)[x.length >> 1]}`) }
}
if (process.argv[1]?.endsWith('fair.mjs')) console.log('PASS', fair())
