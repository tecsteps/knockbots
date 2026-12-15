// Run from the project root using node balance.mjs
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
const bytes = readFileSync('fight.wasm')
console.log('SHA256', createHash('sha256').update(bytes).digest('hex'))
assert.deepEqual(Buffer.from(readFileSync('binary.js', 'utf8').split('"')[1], 'base64'), bytes)
const game = new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports
const g = new Float32Array(game.memory.buffer, game.state(), 49),
  p = g.subarray(8, 27),
  c = g.subarray(27, 46)
let tests = 0
for (let id = 0; id < 10; id++) {
  function hit(a, b, d = 1.14, counter = 0) {
    game.reset(id, 9 - id, 0, 131)
    p[0] = -d / 2
    c[0] = d / 2
    for (let i = 0; i < 60 && !g[3]; i++) game.step(i == 0 ? a : 0, i >= counter ? b : 0)
    tests++
    return [g[6], g[46], 150 - c[3], g[1]]
  }
  assert.equal(hit(64, 128)[2], [20, 20, 20, 24, 20, 20, 20, 22, 20, 20][id])
  assert.equal(hit(64, 136)[0], 7)
  assert.equal(hit(64, 0, 1.56)[0], 7)
  assert.equal(hit(64, 0, 1.78)[0], 0)
  assert.equal(hit(64, 4)[0], 0)
  assert.equal(hit(64, 4, 1.14, 7)[0], 0)
  assert.equal(hit(32, 2)[0], 1)
  assert.equal(hit(32, 128)[1], 0)
  assert.equal(hit(32, 128, 1.14, 10)[1], 1)
  assert.equal(hit(32, 128, 1.14, 10)[3], 6)
  assert.equal(hit(32, 128, 1.14, 8)[3], 3)
  assert.equal(hit(40, 128)[0], 9)
  assert.equal(hit(40, 136)[0], 1)
  assert.equal(hit(40, 10)[0], 1)
  assert.equal(hit(40, 4)[0], 0)
  assert.equal(hit(36, 0)[0], 10)
  assert.equal(hit(36, 128)[0], 1)
  assert.equal(hit(36, 0)[2], id == 2 ? 15 : 11)
  assert.equal(hit(26, 4)[1], 3)
  assert.equal(hit(16, 8)[0], 0)
  for (const wait of [6, 12]) {
    game.reset(id, 9 - id, 0, 131)
    p[0] = -0.68
    c[0] = 0.68
    for (let i = 0; i < 60 && !g[3]; i++) game.step(i == 0 ? 4 : i == wait ? 32 : 0, 0)
    assert.equal(g[6], 10, 'jump then kick ' + id + ' delayed ' + wait)
    tests++
  }
}
console.log('PASS', tests)
// Compare fixed button patterns with a policy using visible movement, attacks, distance and cooldown.
// Each tactic faces 1000 bouts per level across all ten player characters.
// Percents are simulated player wins, not an estimate of success for humans.
for (const style of [
  'jab',
  'kick',
  'sweep',
  'jump',
  'simultaneous',
  'throw',
  'mix',
  'guard',
  'punish',
  'adaptive',
])
  for (let level = 0; level < 3; level++) {
    let wins = Array(10).fill(0),
      time = 0,
      draws = 0,
      hp = 0,
      cp = 0
    for (let id = 0; id < 10; id++)
      for (let n = 0; n < 100; n++) {
        game.reset(id, (id + 1 + (n % 9)) % 10, level, 1200 + n)
        let k = 0
        for (let i = 0; i < 7500 && !g[2]; i++) {
          const d = Math.abs(p[0] - c[0]),
            f = p[2] == 1 ? 2 : 1,
            back = 3 ^ f,
            t = i % 12 == 0
          if (style == 'jab') k = f + (t ? 16 : 0)
          if (style == 'kick') k = f + (t ? 32 : 0)
          if (style == 'sweep') k = t ? 40 : f
          if (style == 'simultaneous') k = f + (t ? 36 : 0)
          if (style == 'jump') k = f + (t ? (p[1] ? 32 : 4) : 0)
          if (style == 'throw') k = f + (t ? 64 : 0)
          if (style == 'mix') k = t ? [16, 32, 40, 64, 256][(i / 12) % 5] : f
          if (style == 'guard') k = 136
          if (style == 'punish' || style == 'adaptive') {
            if (i % 12 == 0) {
              const atk = (c[4] >= 5 && c[4] <= 10) || c[4] >= 15,
                recovering = atk && c[5] >= { 5: 9, 6: 18, 7: 12, 8: 9, 9: 18, 10: 21, 15: 15, 16: 23 }[c[4]]
              if (c[4] == 7 && !recovering && d < 1.6) k = 4 + 32
              else if (atk && !recovering && d < 2.6) k = 136
              else if (recovering && d < 1.97) k = d < 1.46 ? 16 : 32
              else if (style == 'punish') k = 136
              else if (c[1] > 0.2 && d < 1.45) k = f + 24
              else if (c[4] == 4 && d < 1.5) k = 64
              else if (d > 1.82) k = f
              else if (p[18] == 0) k = 256
              else if (d < 1.42) k = 16
              else k = i % 2 == 0 ? 32 : 40
            }
          }
          game.step(k, -1)
          time++
        }
        if (g[2] == 1) wins[id]++
        if (g[2] == 3) draws++
        if (!g[2]) throw Error('timeout')
        hp += p[3]
        cp += c[3]
      }
    if (level > 0 && ['jab', 'kick', 'simultaneous', 'sweep', 'throw'].includes(style))
      assert.ok(wins.reduce((a, b) => a + b) < 500, style)
    console.log(
      style,
      level,
      wins.reduce((a, b) => a + b) / 10,
      wins.join('/'),
      'draws',
      draws,
      'time',
      (time / 60000).toFixed(1),
      'hp',
      hp / 1000,
      cp / 1000,
    )
  }
