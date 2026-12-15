import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
const {
  instance: { exports: game },
} = await WebAssembly.instantiate(readFileSync('fight.wasm'))
const g = new Float32Array(game.memory.buffer, game.state(), 46)
const p = g.subarray(8, 27),
  cpu = g.subarray(27)
const run = (n, k = 0, c = 0) => {
  while (n--) game.step(k, c)
}
function pair(distance = 1) {
  game.reset(0, 1, 1, 1)
  p[0] = -distance / 2
  cpu[0] = distance / 2
}
for (const [key, damage] of [
  [16, 6],
  [144, 15],
  [32, 14],
  [64, 20],
  [24, 5],
  [40, 12],
  [26, 13],
]) {
  pair()
  run(20, key)
  assert.equal(cpu[3], 150 - damage)
  pair()
  run(20, key, 136)
  assert.equal(cpu[3], key == 64 ? 130 : 150)
  pair(3)
  run(20, key)
  assert.equal(cpu[3], 150)
}
pair()
run(15, 32, 8)
assert.equal(cpu[3], 150)
pair()
run(15, 40, 128)
assert.equal(cpu[3], 138)
pair()
run(15, 40, 4)
assert.equal(cpu[3], 150)
pair()
run(1, 6)
run(37)
assert.ok(p[0] > cpu[0] && p[1] == 0 && p[2] == -1)
pair()
run(1, 16)
run(8)
run(1, 16)
run(10)
assert.equal(cpu[9], 2)
pair()
run(5400)
assert.equal(g[2], 3)
for (let level = 0; level < 3; level++) {
  let wins = 0,
    total = 0
  for (let seed = 0; seed < 100; seed++) {
    game.reset(seed % 10, 9 - (seed % 10), level, seed)
    for (let i = 0; i < 7500 && !g[2]; i++) {
      const k = Math.abs(p[0] - cpu[0]) > 1.68 ? (p[2] == 1 ? 2 : 1) : i % 32 == 0 ? 32 : 0
      game.step(k, -1)
      total++
    }
    assert.ok(g[2])
    wins += g[2] == 2
  }
  console.log({ level, wins, seconds: total / 6000 })
}
for (let id = 0; id < 10; id++) {
  pair()
  p[11] = id
  run(1, 256)
  assert.equal(p[4], 16)
  run(27)
  assert.ok(cpu[3] < 150, 'Signature failed ' + id)
  run(50)
  run(1, 256)
  assert.notEqual(p[4], 16)
}
pair()
run(10, 4)
const high = p[1]
pair()
p[3] = 65
run(10, 4)
assert.ok(p[1] < high)
pair()
p[3] = 35
run(15, 26)
assert.equal(cpu[3], 131)
pair()
run(7, 1)
const walking = p[0]
pair()
p[3] = 35
run(7, 1)
assert.ok(p[0] > walking)
for (let id = 0; id < 10; id++) {
  pair()
  p[11] = id
  run(1, 256)
  for (let ticks = 0; ticks < 245; ) {
    if (!g[1]) ticks++
    run(1)
  }
  assert.equal(p[18], 0)
  run(1, 256)
  assert.equal(p[4], 16)
}
const encoded = readFileSync('binary.js', 'utf8').split('"')[1]
assert.deepEqual(Buffer.from(encoded, 'base64'), readFileSync('fight.wasm'))

// Guard against a single repeatable input trivializing the strongest CPU.
for (const attack of [16, 24]) {
  const wins = []
  for (let level = 0; level < 3; level++) {
    let count = 0
    for (let seed = 0; seed < 100; seed++) {
      game.reset(seed % 10, 9 - (seed % 10), level, seed)
      for (let tick = 0; tick < 7500 && !g[2]; tick++) {
        const forward = p[2] === 1 ? 2 : 1
        game.step(tick % 7 ? forward : attack === 16 ? forward | attack : attack, -1)
      }
      assert.ok(g[2])
      count += g[2] === 1
    }
    wins.push(count)
  }
  assert.ok(wins[2] < 60 && wins[0] > wins[2], 'Jab pressure balance: ' + wins)
}

// Training uses the real CPU input path. Every fighter stays passive even at close range.
for (let id = 0; id < 10; id++) {
  for (const [key, damage] of [
    [16, 6],
    [144, 15],
    [64, 20],
  ]) {
    game.reset(0, id, -1, 42)
    p[0] = -0.6
    cpu[0] = 0.6
    run(300, 0, -1)
    assert.equal(cpu[4], 0)
    assert.equal(cpu[0], Math.fround(0.6))
    run(1, key, -1)
    run(180, 0, -1)
    assert.equal(cpu[3], 150 - damage)
    assert.equal(cpu[4], 0)
    assert.equal(p[3], 150)
    assert.equal(g[3], 1)
  }
}

// Successful throws exchange sides, including corner escapes and lethal throws.
for (const playerThrows of [true, false])
  for (const dir of [-1, 1])
    for (const origin of [-4.6, -1, 3.4])
      for (const lethal of [true, false]) {
        pair()
        const [pivot, victim] = playerThrows ? [p, cpu] : [cpu, p]
        pivot[0] = origin * dir
        victim[0] = (origin + 1.2) * dir
        pivot[2] = dir
        victim[2] = -dir
        if (lethal) victim[3] = 1
        run(1, playerThrows ? 64 : 128, playerThrows ? 128 : 64)
        run(25)
        assert.ok(victim[1] > 1.7)
        run(35)
        assert.ok((pivot[0] - victim[0]) * dir > 1.8)
        assert.ok(Math.abs(pivot[0]) <= 4.6 && Math.abs(victim[0]) <= 4.6)
        assert.equal(pivot[2], -dir)
        assert.equal(victim[2], dir)
        assert.equal(victim[1], 0)
        assert.equal(g[2], lethal ? (playerThrows ? 1 : 2) : 0)
      }

const feedback = new Float32Array(game.memory.buffer, game.state(), 61)
for (const dir of [-1, 1]) {
  const back = dir > 0 ? 1 : 2
  for (const [keys, action, damage] of [
    [144, 29, 15],
    [back | 32, 27, 18],
    [back | 16, 28, 12],
    [20, 26, 8],
    [36, 10, 11],
  ]) {
    pair(1.3)
    p[0] *= dir
    cpu[0] *= dir
    p[2] = dir
    cpu[2] = -dir
    run(1, keys)
    assert.equal(p[4], action)
    run(23)
    assert.equal(cpu[3], 150 - damage)
  }
}
pair()
run(8, 128)
run(14, 144)
assert.equal(cpu[3], 150)
run(1)
assert.equal(cpu[3], 135)
assert.equal(feedback[59], 15)
pair()
run(21, 144, 8)
assert.equal(cpu[3], 150)
pair(3)
for (const side of [-1, 1, -1, 1]) {
  run(1, 16)
  assert.equal(feedback[53], side)
  run(23)
}
function takeHit(key) {
  p[0] = -0.6
  cpu[0] = 0.6
  run(1, 0, key)
  run(65)
}
pair()
takeHit(32)
takeHit(32)
assert.deepEqual([...feedback.slice(55, 58)], [0, 28, 0])
run(1, 64)
assert.notEqual(p[4], 7)
run(1)
run(1, 16)
assert.equal(feedback[53], -1)
run(45)
run(1, 144)
assert.equal(p[4], 29)
run(46)
takeHit(32)
takeHit(32)
assert.equal(feedback[55], 28)
for (const k of [16, 24, 26, 64, 256, 144]) {
  run(1, k)
  assert.ok(p[4] < 5)
  run(1)
}
run(1, 17)
assert.equal(p[4], 28)
run(40)
run(1, 32)
assert.equal(p[4], 6)
pair()
takeHit(40)
takeHit(40)
takeHit(40)
assert.ok(feedback[57] >= 26)
assert.equal(feedback[55] + feedback[56], 0)
run(1, 33)
assert.equal(p[4], 6)
pair()
run(25, 128, 32)
assert.equal(feedback[56], 0)

// Sustained guard breaks under repeated hits. A timed guard clears the strain.
const strain = new Float32Array(game.memory.buffer, game.state(), 63)
for (const timed of [false, true]) {
  pair()
  for (let n = 0; n < 4; n++) {
    p[0] = -0.6
    cpu[0] = 0.6
    const release = n === 3 && timed
    run(1, 32, release ? 0 : 128)
    run(9, 0, release ? 0 : 128)
    run(34, 0, 128)
    if (timed && n === 2) run(14)
  }
  assert.equal(strain[62], 0)
  assert.equal(cpu[3], timed ? 150 : 136)
  assert.equal(feedback[46], timed ? 1 : 4)
}

// A close hit-confirm must carry through pushback, including on a side switch.
for (const dir of [-1, 1]) {
  for (const distance of [1.14, 1.3, 1.45, 1.6]) {
    for (let id = 0; id < 10; id++) {
      game.reset(id, (id + 1) % 10, -1, 1)
      p[0] = 0
      cpu[0] = dir * distance
      p[2] = dir
      cpu[2] = -dir
      for (let t = 0; t < 33; t++) game.step(t % 13 === 0 ? 16 : 0, -1)
      assert.equal(cpu[9], 3, 'Jab chain ' + [dir, distance, id])
    }
  }
}
pair(1.7)
run(20, 16)
assert.equal(cpu[3], 150, 'A distant jab must still miss')

// A grab can overlap the last protected tick, but must wait for tick 21.
// Ordinary strikes can still punish an unguarded recovery.
for (const reverse of [false, true]) {
  for (const key of [16, 64]) {
    pair(1.2)
    const [attacker, victim] = reverse ? [cpu, p] : [p, cpu]
    const press = (k) => game.step(reverse ? 0 : k, reverse ? k : 0)
    press(64)
    run(18)
    assert.equal(victim[4], 12)
    for (let n = 0; n < 60 && victim[4] === 12; n++) press(0)
    assert.equal(victim[4], 0)
    const hp = victim[3]
    for (let tick = 2; tick <= 20; tick++) {
      attacker[0] = victim[0] - attacker[2] * 1.18
      press(tick === 13 ? key : 0)
    }
    if (key === 64) {
      assert.equal(victim[3], hp)
      press(0)
      assert.equal(victim[4], 12)
    } else assert.ok(victim[3] < hp)
  }
}
