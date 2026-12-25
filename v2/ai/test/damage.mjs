// Proof that fairStep() equals the engine's own computer. The engine plays with its cpu(); its key bits are read
// back (Bot.last) and fed to a second engine through fairStep(). All 75 words must stay equal in every tick.
import assert from 'node:assert/strict'
import { fairStep } from '../step.js'
import { engine, random, LEVELS } from './lib.mjs'
const A = engine(), B = engine(), ACTS = [16, 32, 64, 24, 40, 26, 144, 256, 4, 8, 128, 136]
export function damage(fights = 1500) {
  let ticks = 0, blows = 0, kills = 0, saved = 0, time = 0, parts = 0, limbKo = 0
  for (let f = 0; f < fights; f++) {
    const level = f % 3, r = random(f * 7919 + 1), p = f % 10, c = (f * 7 + (f / 10 | 0)) % 10; let k = 0
    A.w.reset(p, c, level, f + 1); B.w.reset(p, c, level, f + 1)
    // some fights start near the end: little health, little time, parts almost lost
    if (f % 4) for (const e of [A, B]) { const q = random(f + 5); e.g[11] = 1 + (q() * 150 | 0); e.g[30] = 1 + (q() * 150 | 0); if (f % 4 > 1) e.g[0] = 60 + (q() * 900 | 0); for (const [o, m] of [[55, 28], [56, 28], [57, 26], [69, 32], [70, 32], [71, 32]]) if (f % 4 > 2) e.g[o] = q() * m * (q() < .5 ? 1.3 : 1) }
    for (let t = 0; t < 5600 && !A.g[2]; t++) {
      if (r() < .16) k = (r() < .55 ? A.g[10] > 0 ? 2 : 1 : r() < .3 ? 3 & (1 + r() * 2) : 0) | (r() < .7 ? ACTS[r() * ACTS.length | 0] : 0)
      const hp = A.g[11], ev = A.g[3], frozen = A.g[1] > 0
      A.w.step(k, -1); fairStep(B.w, B.g, B.n, k, frozen ? -1 : A.n[27 + 12], level) // cpu() gives no keys during hit stop
      ticks++
      if (A.g[3] !== ev && A.g[7] === 1 && A.g[6] !== 1) { blows++; if (A.g[11] > 0 && (hp - A.g[11]) / [.61, .64, .875][level] >= hp) saved++ }
      if (A.g[2]) { if (!A.g[11]) { kills++; if (hp > 30) limbKo++ } if (!A.g[0]) time++; if ([55, 56].some(o => A.g[o] >= 28)) parts++ }
      for (let i = 0; i < 87; i++) if (A.n[i] !== B.n[i]) assert.fail(`fight ${f} (${LEVELS[level]}) tick ${t}: word ${i} is ${B.g[i]} instead of ${A.g[i]}`)
    }
  }
  assert.ok(kills > 100 && saved > 5 && time > 20, 'the hard cases must occur')
  return { fights, ticks, blows, kills, limbKo, savedFromFullDamage: saved, timeOver: time, armLost: parts }
}
if (process.argv[1]?.endsWith('damage.mjs')) { console.time('damage'); console.log('PASS', damage()); console.timeEnd('damage') }
