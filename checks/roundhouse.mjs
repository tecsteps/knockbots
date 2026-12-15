import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const {
  instance: { exports: game },
} = await WebAssembly.instantiate(readFileSync(process.argv[2] || 'fight.wasm'))
const g = new Float32Array(game.memory.buffer, game.state(), 63)
const results = {}
for (const dir of [-1, 1])
  for (let id = 0; id < 10; id++) {
    const away = dir > 0 ? 1 : 2
    const spin = away | 32
    function reset() {
      game.reset(id, (id + 1) % 10, -1, 1)
      g[8] = 0
      g[27] = dir * 1.18
      g[10] = dir
      g[29] = -dir
    }
    function check(name, input, action = 27) {
      reset()
      for (const k of input) game.step(k, 0)
      results[name] ??= 0
      if (g[12] === action) results[name]++
      else if (!process.argv[2]) assert.fail([dir, id, name, g[12], action])
    }
    check('together', [spin])
    check('heldBack', [away, away, spin])
    check('kickFirst', [32, 32, 32, spin])
    check('lateRetreat', [32, 32, 32, 32, spin], 6)
    check('forwardKick', [(3 ^ away) | 32], 6)
    check('sweep', [spin | 8], 9)
    check('dive', [spin | 4], 10)
    check('afterJab', [16, ...Array(11).fill(0), spin])
    check('impactTap', [16, ...Array(6).fill(0), spin, ...Array(5).fill(0)])
    reset()
    game.step(32, 0)
    while (g[13] < 31) game.step(0, 0)
    game.step(spin, 0)
    for (let i = 0; i < 4; i++) game.step(0, 0)
    results.recoveryTap = (results.recoveryTap || 0) + Number(g[12] === 27)
    reset()
    game.step(spin, 0)
    for (let i = 0; i < 17; i++) game.step(0, 0)
    assert.equal(g[30], 132)
  }
console.log(results)
if (!process.argv[2]) assert.equal(results.recoveryTap, 20)
