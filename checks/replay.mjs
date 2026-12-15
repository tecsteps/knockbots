// Run with the same fight.wasm used to record the log.
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
const { fights } = JSON.parse(readFileSync(process.argv[2], 'utf8'))
for (const match of fights) {
  // A browser history can span updates. Keep the original CPU for older logs.
  const path = match.build === "b375cfb468db" ? "./b375cfb468db.wasm" :
    ['58b4ffd425ad', 'a494353919f7', '62225520fced', 'd9222589845f'].includes(match.build)
      ? './58b4ffd425ad.wasm'
      : match.build === '7cfc30af8ddc'
      ? './7cfc30af8ddc.wasm'
      : ['fb61892eac07', 'd4ae89a4f241'].includes(match.build)
        ? './fb61892eac07.wasm'
        : match.build === '971843fd738d'
          ? './971843fd738d.wasm'
          : match.build === '40c0563f3989'
            ? './40c0563f3989.wasm'
            : match.build === '77d859a412d8'
              ? './77d859a412d8.wasm'
              : ['1cc852e0ca68', '8b36c977ecd2'].includes(match.build)
                ? './1cc852e0ca68.wasm'
                : ['e03deafebcb7', '327a14e44a52'].includes(match.build)
                  ? './e03deafebcb7.wasm'
                  : '../fight.wasm'
  const {
    instance: { exports: game },
  } = await WebAssembly.instantiate(readFileSync(new URL(path, import.meta.url)))
  const g = new Float32Array(game.memory.buffer, game.state(), 63)
  game.reset(...match.fighters, match.diff, match.seed)
  let bits = 0,
    index = 0
  assert.ok(match.ticks >= 0 && match.ticks <= 10000)
  for (let t = 0; t < match.ticks; t++) {
    if (match.inputs[index]?.[0] === t) bits = match.inputs[index++][1]
    game.step(bits, -1)
  }
  assert.deepEqual([g[11], g[30]], match.hp, 'HP mismatch. Check the build ' + match.build)
  assert.deepEqual(Array.from(g.subarray(55, 61)), match.wear)
  console.log(match.names.join(' vs '), match.difficulty, match.outcome, match.hp)
  console.table(match.attacks.filter((a) => a.side === 0 && [5, 8, 26].includes(a.action)))
}
