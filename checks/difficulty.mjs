import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
const { instance: { exports: game } } = await WebAssembly.instantiate(readFileSync('fight.wasm'))
const g = new Float32Array(game.memory.buffer, game.state(), 63)
for (const [style, moves] of Object.entries({
  mixed: [16,32,0,40,16,0,256,32,64,128],
  basics: [16,0,16,0,32,0,32,0],
  jabs: [16,0],
  kicks: [32,0],
})) {
  for (let level = 0; level <= 2; level++) {
    let wins = 0, perfect = 0, shutout = 0, damage = 0
    for (let n = 0; n < 500; n++) {
      game.reset(n % 10, (n + 1 + n % 9) % 10, level, n + 777)
      let input = 0, index = n
      for (let t = 0; t < 7500 && !g[2]; t++) {
        if (t % 15 === 0)
          input = Math.abs(g[8]-g[27]) > 1.46 ? (g[10]>0 ? 2 : 1) : moves[index++ % moves.length]
        game.step(input, -1)
      }
      wins += g[2] === 1
      perfect += g[11] === 150
      shutout += g[30] === 150
      damage += 150 - g[30]
    }
    if (level === 2 && style === 'mixed') {
      assert.ok(wins >= 100 && wins <= 240, 'Hard should reward varied attacks')
      assert.ok(shutout < 25, 'Too many Hard fights without a single hit')
    }
    if (style === 'basics') {
      if (level === 0) assert.ok(wins >= 300 && wins < 450)
      if (level === 1) assert.ok(wins >= 150 && wins < 300)
    }
    console.log(style, level, 'wins', wins/5, 'untouched', perfect/5, 'no hits landed', shutout/5, 'avg dealt', damage/500)
  }
}
