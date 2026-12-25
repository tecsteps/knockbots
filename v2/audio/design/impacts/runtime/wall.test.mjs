// node --test wall.test.mjs : the stage edge with the real fight2.wasm, reported by the game's own Director (../../../runtime/director.js)
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { random } from '../../../runtime/core.js'
import { Director, ROSTER } from '../../../runtime/director.js'
import { Clock, brawler } from '../../../test/clock.js'
import { EDGE, wallHit } from './wall.js'
const bytes = readFileSync(new URL('../../../../engine/web/gen/fight2.wasm', import.meta.url))
async function play(seed) {
  const f = [seed % 10, (seed * 3 + 1) % 10], c = new Clock((await WebAssembly.instantiate(bytes)).instance.exports, { fighters: f, seed, online: true }), p = [brawler(random(seed), 0), brawler(random(seed + 50), 1)], d = new Director(), log = [], due = []
  d.begin(c.g, { robots: f.map((i) => ({ name: ROSTER[i], mass: 420, materials: { body: 'steel' } })) }); d.events.length = 0
  for (let k = 0; k < 7000 && !c.over; k++) { const keys = p.map((q) => q(c.g)), was = [...c.g]; if (c.tick(...(c.delay > 1 ? [0, 0] : keys))) {
    const now = [...c.g]; d.tick(c.g); assert.deepEqual([...c.g], now, 'the sound writes to the fight')
    log.push(...d.events.map((e) => ({ ...e, step: c.steps }))); d.events.length = 0
    if (!now[2]) for (const i of [0, 1]) if (wallHit(d.bot(i, now), d.bot(i, was))) due.push([i, c.steps]) } }
  return { log, due }
}
test('a machine knocked against the edge is reported at the edge, once per blow, and never for leaning on it', async () => {
  let walls = 0, fights = 0
  for (let seed = 1; seed <= 40; seed++) {
    const { log, due } = await play(seed), w = log.filter((e) => e.name === 'wall'); fights += w.length > 0; walls += w.length
    assert.deepEqual(w.map((e) => [e.side, e.step]), due, 'the Director and the rule in wall.js do not agree')
    const last = [-1, -1]
    for (const e of w) {
      assert.ok(Math.abs(Math.abs(e.x) - EDGE) < 1e-3); assert.ok(e.params.energy >= 0.3 && e.params.energy <= 1)
      const blow = log.findLastIndex((h) => h.contact && h.step < e.step && e.step - h.step < 40); assert.ok(blow >= 0, 'no blow before it'); assert.notEqual(blow, last[e.side], 'twice for one blow'); last[e.side] = blow
    }
  }
  assert.ok(walls > 5); console.log(`${walls} wall contacts in ${fights} of 40 fights`)
})
