// Feed both controllers the same pre-step state, exactly as in the browser playtest.
import * as left from './luna-left.mjs'
import * as right from './luna-right.mjs'
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
const {
  instance: { exports: game },
} = await WebAssembly.instantiate(readFileSync(new URL('../fight.wasm', import.meta.url)))
const state = new Float32Array(game.memory.buffer, game.state(), 63)
game.reset(left.id, right.id, 1, 1)
let tick = 0
while (!state[2] && tick < 5000) {
  const a = state.slice(8, 27),
    b = state.slice(27, 46),
    l = state.slice(55, 58),
    r = state.slice(58, 61)
  const event = state[3]
  game.step(left.default(a, b, tick, l, r), right.default(b, a, tick, r, l))
  if (state[3] !== event)
    console.log({ tick, attacker: state[7], kind: state[6], feedback: state[46], hp: [state[11], state[30]] })
  tick++
}
assert.ok(state[2] && state[0] > 0, 'Repeated guard stalled the match')
console.log({ tick, winner: state[2] })
