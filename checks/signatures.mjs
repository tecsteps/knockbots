import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
const {
  instance: { exports: game },
} = await WebAssembly.instantiate(readFileSync('fight.wasm'))
const g = new Float32Array(game.memory.buffer, game.state(), 67)
const p = g.subarray(8, 27),
  c = g.subarray(27, 46)
function setup(id, d = 1.2, dir = 1, other = 0) {
  game.reset(id, other, -1, 42)
  p[0] = (-dir * d) / 2
  c[0] = (dir * d) / 2
  p[2] = dir
  c[2] = -dir
}
function run(n, k = 0, b = 0) {
  while (n--) game.step(k, b)
}
for (let id = 0; id < 10; id++)
  for (const dir of [-1, 1]) {
    setup(id, 1.21, dir)
    run(1, 256)
    assert.equal(p[4], 16)
    run(30)
    assert.ok(c[3] < 150)
    setup(id, 1.21, dir)
    run(1, 16 | (dir === 1 ? 1 : 2))
    run(14)
    assert.equal(g[6], 28)
    for (const key of [128, 8]) {
      setup(id, 1.21, dir)
      run(21, 16 | (dir === 1 ? 1 : 2), key)
      assert.equal(c[3], 150)
    }
    setup(id, 4, dir)
    run(1, 256)
    run(14)
    assert.equal(c[3], 150)
    run(36)
    const ranged = [1, 3, 6].includes(id)
    assert.equal(c[3] < 150, ranged)
    if (!ranged) continue
    assert.equal(g[3], 1)
    setup(id, 4, dir)
    run(48, 256, 136)
    assert.equal(c[3], 150)
    setup(id, 4, dir)
    run(15, 256)
    run(30, 0, 4)
    assert.equal(c[3], 150, 'jump over ' + id)
    setup(id, 6, dir)
    run(55, 256)
    assert.equal(c[3], 150)
  }
setup(0)
p[18] = 180
run(6, 16)
assert.equal(p[18], 148)
setup(1)
p[18] = 180
run(10, 0, 32)
run(3, 128)
assert.equal(p[18], 77)
setup(2)
run(1, 4)
run(6, 2)
assert.ok(p[7] > 0.06)
setup(5)
run(6, 4)
run(11)
run(1, 5)
assert.ok(p[8] > 0.09 && p[7] < 0)
setup(6)
run(17, 256)
assert.ok(g[66] > 100)
setup(7)
c[18] = 130
run(15, 256)
assert.ok(c[18] > 130 && c[7] < 0)
setup(8)
run(19, 256, 128)
assert.equal(g[62], 30)
setup(9)
p[3] = 30
run(12, 256)
assert.equal(p[3], 35)
console.log('PASS signatures, headbutts, wave timing, evasion and traits')
