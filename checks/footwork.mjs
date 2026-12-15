// Fixed 60 Hz exchanges. The two sides use ordinary player inputs.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
const game = new WebAssembly.Instance(new WebAssembly.Module(readFileSync('fight.wasm'))).exports
const g = new Float32Array(game.memory.buffer, game.state(), 67)
const a = g.subarray(8, 27),
  b = g.subarray(27, 46)
for (const dir of [1, -1])
  for (let id = 0; id < 10; id++) {
    const back = dir === 1 ? 1 : 2,
      spin = back | 32
    function reset(distance) {
      game.reset(id, (id + 1) % 10, -1, 123)
      a[0] = 0
      b[0] = dir * distance
      a[2] = dir
      b[2] = -dir
    }
    function fight(distance, key, defense = 0, delay = 0) {
      reset(distance)
      for (let i = 0; i < 24; i++) game.step(i ? 0 : key, i >= delay ? defense : 0)
    }
    fight(2.2, 32)
    assert.equal(b[3], 150)
    fight(2.2, spin)
    assert(b[3] < 150)
    fight(2.5, spin)
    assert.equal(b[3], 150)
    fight(1.2, spin)
    assert(b[3] < 150)
    // A jab started nine ticks later loses to the front kick but beats the spin.
    fight(1.2, 32, 16, 9)
    assert(b[3] < 150 && a[3] === 150)
    fight(1.2, spin, 16, 9)
    assert(a[3] < 150 && b[3] === 150)
    fight(1.2, spin, 8)
    assert.equal(b[3], 150)
    fight(1.2, 40, 16)
    assert(a[3] < 150 && b[3] === 150)
    fight(1.2, 40, 32)
    assert(a[3] === 150 && b[4] === 30)
    fight(1.2, 40, 136)
    assert.equal(b[3], 150)
    fight(1.2, 40, 4)
    assert.equal(b[3], 150)
    for (const defense of [0, 8, 128]) {
      fight(1.2, 40, defense)
      assert.equal(b[4], 30)
      assert(b[1] > 0 && b[3] < 150)
      const hp = b[3]
      for (let i = 0; i < 13; i++) game.step(0, 0)
      assert.equal(b[1], 0)
      assert.equal(b[5], 16)
      // Keep the attacker in range to test protection even in the corner.
      for (let i = 0; i < 20; i++) {
        a[0] = b[0] - dir * 1.2
        game.step(i === 8 ? 16 : 0, i >= 17 ? 128 : 0)
        assert.equal(b[3], hp)
      }
      assert.equal(b[4], 4)
      assert.equal(b[6], 0)
    }
    fight(1.2, 40)
    for (let i = 0; i < 33; i++) game.step(0, i === 29 ? 4 : 0)
    assert.equal(b[4], 2)
  }
console.log(
  'PASS reach, delayed jab, sweep defenses, floor protection and buffered wake-up on both sides for all ten fighters',
)
