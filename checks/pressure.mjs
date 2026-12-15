// Fixed input trace for an attacker chaining three punches.
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
const {
  instance: { exports: game },
} = await WebAssembly.instantiate(readFileSync(process.argv[2] || 'fight.wasm'))
const g = new Float32Array(game.memory.buffer, game.state(), 63)
const verify = !process.argv[2]
let maxLock = 0,
  escaped = 0,
  cases = 0
for (const dir of [-1, 1])
  for (const corner of [false, true])
    for (let id = 0; id < 10; id++) {
      for (const defense of [128, dir === 1 ? 2 : 1, 8, 0]) {
        game.reset((id + 9) % 10, id, -1, 11)
        g[27] = corner ? dir * 4.6 : 0
        g[8] = g[27] - dir * 1.15
        g[10] = dir
        g[29] = -dir
        let first = -1,
          freedom = -1
        for (let t = 0; t < 46; t++) {
          game.step(t % 13 === 0 ? 16 : 0, first < 0 ? 0 : defense)
          if (first < 0 && g[30] < 150) first = t
          if (first >= 0 && freedom < 0 && !g[33] && !g[1]) freedom = t
        }
        const saved = g[30] === 150 - ((id + 9) % 10 === 8 ? 15 : 11)
        if (defense) {
          cases++
          escaped += saved
          maxLock = Math.max(maxLock, (freedom < 0 ? 46 : freedom) - first)
          if (verify)
            assert.ok(saved && freedom > first && freedom - first <= 24, [
              dir,
              corner,
              id,
              defense,
              g[30],
              freedom,
            ])
        } else if (verify) assert.equal(g[30], id === 9 ? 129 : 135, 'Unanswered third jab should connect')
      }
    }
console.log({ maxLock, escaped, cases })

if (verify) {
  // A close block leaves time and range for a buffered jab, even at the wall.
  for (const dir of [-1, 1])
    for (const wall of [false, true]) {
      game.reset(0, 1, -1, 1)
      g[27] = wall ? dir * 4.6 : 0
      g[8] = g[27] - dir * 1.15
      g[10] = dir
      g[29] = -dir
      for (let t = 0; t < 32; t++) {
        game.step(t === 0 ? 32 : 0, t < 15 ? 128 : t === 18 ? 16 : 0)
      }
      assert.equal(g[30], 150)
      assert.equal(g[11], 139, 'Blocked kick should allow a punish')
      assert.equal(g[46], 2)
    }

  // Retreat supersedes a mash during stun, even with leg and health penalties.
  game.reset(0, 3, -1, 1)
  g[8] = -1.15
  g[27] = 0
  g[30] = 32
  g[60] = 27
  for (let t = 0; t < 21; t++) game.step(t === 0 ? 16 : 0, t === 16 ? 32 : t > 16 ? 2 : 0)
  assert.equal(g[31], 1)
  assert.ok(g[34] >= 0.04)
}
