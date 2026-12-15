// Both controllers see the same pre-frame snapshot. Rotate four plans,
// initiative, starting range and arena side for every pairing.
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
const game = new WebAssembly.Instance(new WebAssembly.Module(readFileSync(process.argv[4] || 'fight.wasm')))
  .exports
const g = new Float32Array(game.memory.buffer, game.state(), 63)
const a = g.subarray(8, 27),
  b = g.subarray(27, 46)
const names = 'Volt Ronin Halo Titan Viper Echo Frost Anubis Brass Onyx'.split(' ')
const rounds = Number(process.argv[2] || 128),
  seed = Number(process.argv[3] || 101)
const scores = names.map(() => names.map(() => 0))
const menus = [
  [16, 16, 16, 24, 32, 64, 17, 144],
  [32, 40, 33, 36, 32, 40, 16, 20],
  [64, 64, 17, 16, 24, 32, 144, 40],
  [16, 32, 24, 40, 64, 26, 33, 17],
]
function pilot(role, rng) {
  let next = 0,
    keys = 0
  function random() {
    rng = (Math.imul(rng, 1664525) + 1013904223) >>> 0
    return rng / 4294967296
  }
  return (me, them, t, wear) => {
    if (t < next) return keys
    next = t + 5 + Math.floor(random() * 9)
    const f = me[2] > 0 ? 2 : 1,
      back = 3 - f,
      d = Math.abs(me[0] - them[0])
    const atk = them[4],
      threat = (atk >= 5 && atk <= 10) || (atk >= 15 && atk <= 29)
    if (threat && them[5] < 15 && d < 2.05 && random() < [0.25, 0.32, 0.36, 0.63][role])
      return (keys = atk === 7 ? 4 | back : atk === 9 ? 136 : random() < 0.3 ? back : 128)
    if (me[4] === 11 && random() < 0.45) return (keys = back)
    if (me[1] > 0 && me[11] === 5 && me[4] === 2 && me[8] < .05 && random() < .36)
      return (keys = 4 | (d < 1.25 ? back : f))
    if (me[1] > 0) return (keys = f | (random() < 0.72 ? 32 : 16))
    if (
      d > 2.05 &&
      atk === 16 &&
      them[5] < 32 &&
      game.wavefront(them[11], 60) >= d &&
      random() < [0.26, 0.41, 0.32, 0.71][role]
    )
      return (keys = them[11] === 3 ? 136 : 128)
    if (d > 2.65 && !me[18] && game.wavefront(me[11], 60) >= d && random() < 0.39) return (keys = 256)
    if (d > 2.65) return (keys = f | (random() < 0.09 ? 4 : 0))
    if (!me[18] && d < [2.28, 2.38, 1.52, 2.7, 2.29, 1.78, 2.1, 2.65, 1.95, 2.24][me[11]] && random() < 0.34)
      return (keys = 256)
    if (d > 1.46 + random() * 0.66) return (keys = f)
    if (random() < 0.08) return (keys = back)
    let cmd = menus[role][Math.floor(random() * 8)]
    if (them[4] === 4 && d < 1.38 && random() < 0.57) cmd = 64
    if (cmd === 64 && (g[wear] >= 28 || g[wear + 1] >= 28)) cmd = 32
    if (cmd & 16 && g[wear] >= 28 && g[wear + 1] >= 28) cmd = random() < 0.5 ? 17 : 40
    if (d > 1.58 && (cmd === 16 || cmd === 24 || cmd === 64)) cmd = 32
    return (keys = (cmd & ~3) | (cmd & 1 ? back : cmd & 2 ? f : 0))
  }
}
game.reset(0,1,-1,1)
const maxHealth = a[3]
let ticks = 0
let games = 0,
  draws = 0,
  timeouts = 0,
  perfect = 0
for (let i = 0; i < 10; i++)
  for (let j = i + 1; j < 10; j++)
    for (let n = 0; n < rounds; n++)
      for (const swap of [0, 1]) {
        const l = swap ? j : i,
          r = swap ? i : j
        const base = (seed + n * 3719 + i * 731 + j * 307) * 313
        const left = pilot(n % 4, base),
          right = pilot((n >> 2) % 4, base + 177)
        game.reset(l, r, -1, base)
        a[0] = -(b[0] = 0.62 + ((n * 47) % 109) / 54)
        for (let t = 0; t < 7500 && !g[2]; t++, ticks++) game.step(left(a, b, t, 55), right(b, a, t, 58))
        assert.ok(g[2])
        games++
        draws += g[2] === 3
        timeouts += !g[0]
        perfect += a[3] === maxHealth || b[3] === maxHealth
        scores[l][r] += g[2] === 1 ? 1 : g[2] === 3 ? 0.5 : 0
        scores[r][l] += g[2] === 2 ? 1 : g[2] === 3 ? 0.5 : 0
      }
console.log({ seed, games, seconds: ticks/games/60, draws, timeouts, perfect })
let pass = true
for (const [id, row] of scores.entries()) {
  const pct = row.map((x) => (50 * x) / rounds),
    avg = pct.reduce((a, b) => a + b) / 9
  if (avg < 47 || avg > 53 || pct.some((x, j) => j !== id && (x < 35 || x > 65))) pass = false
  console.log(
    names[id].padEnd(7),
    avg.toFixed(2),
    pct.map((v, j) => (j === id ? '--' : v.toFixed(0))).join(' '),
  )
}
if (process.argv.includes('--verify')) assert.ok(pass, 'Outside target')
