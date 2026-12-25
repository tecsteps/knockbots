// node --test test/flashcount.test.mjs : the flash counter against made pictures whose flashes are known
import test from 'node:test'; import assert from 'node:assert/strict'
import { GX, GY, lights, turns, together, places } from './flashcount.mjs'
const FPS = 60, sec = 4, n = FPS * sec, N = GX * GY
export function count(f) {
  const L = new Float32Array(n * N); for (let t = 0; t < n; t++) for (let y = 0; y < GY; y++) for (let x = 0; x < GX; x++) L[t * N + y * GX + x] = f(t / FPS, x, y)
  const { log } = turns(L, null, null, n); return { rule: together(log, n, FPS).flashes, first: together(log, n, FPS, 0, n, { back: false }).flashes, places: places(log, n, FPS).flashes }
}
const square = (t, hz) => (t * hz) % 1 < .5 ? .1 : .6, rnd = (x, y) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s) }
const show = (name, c) => console.log(name.padEnd(46), 'rule', c.rule, ' first form', c.first, ' same place', c.places)
for (const hz of [1, 2, 3, 4, 6, 10, 15]) test(`${hz} flashes a second over the whole picture`, () => { const c = count((t) => square(t, hz)); show(hz + ' Hz whole picture', c); assert.equal(c.rule, hz); assert.ok(Math.abs(c.places - hz) <= .5) })
test('5 a second on exactly a quarter of a window, in pieces', () => { const c = count((t, x, y) => x % 2 && y % 2 ? square(t, 5) : .1); show('5 Hz, every fourth field', c); assert.ok(c.rule === 0 || c.rule === 5); const d = count((t, x) => x % 2 ? square(t, 5) : .1); show('5 Hz, every second field', d); assert.equal(d.rule, 5) })
test('5 a second on a fifth of a window does not count', () => { const c = count((t, x, y) => x >= 20 && x < 25 && y >= 10 && y < 15 ? square(t, 5) : .1); show('5 Hz, 25 of 144 fields', c); assert.equal(c.rule, 0) })
test('too weak, or too bright on the dark side', () => { assert.equal(count((t) => (t * 5) % 1 < .5 ? .1 : .19).rule, 0); assert.equal(count((t) => (t * 5) % 1 < .5 ? .82 : 1).rule, 0) })
test('one light going on and off once, its fields up to .25 s apart', () => { const c = count((t, x, y) => { const d = rnd(x, y) * .25; return t > 1 + d && t < 1.5 + d ? .6 : .1 }); show('one swell, fields spread over .25 s', c); assert.ok(c.places <= 1); assert.equal(c.rule, 1) })
test('5 a second with fields up to .06 s apart still counts 5', () => { const c = count((t, x, y) => square(t + rnd(x, y) * .06, 5)); show('5 Hz, fields spread over .06 s', c); assert.ok(c.rule >= 5) })
test('sharp on, slow and scattered off, 5 a second', () => { const c = count((t, x, y) => { const u = (t * 5) % 1; return u > .3 + .65 * rnd(x, y) ? .1 : .6 }); show('5 Hz, on sharp, off scattered', c); assert.ok(c.rule >= 5) })
test('two halves of a window in turn, 5 a second each', () => { const c = count((t, x) => square(t + (x % 16 < 8 ? 0 : .1), 5)); show('5 Hz, halves in turn', c); assert.ok(c.rule >= 5) })
test('four quarters light up one after the other, each once a second, overlapping', () => { const c = count((t, x, y) => { const k = (x % 16) >> 2, u = (t + 1 - k / 4) % 1; return u < .27 ? .6 : .1 }); show('quarters in turn, 1 Hz each', c); assert.ok(c.rule >= 4) })
test('one bright bar crosses once', () => { for (const v of [12, 24, 48, 96]) show(`one bar, 6 fields wide, ${v} fields a second`, count((t, x) => { const p = (t - 1) * v; return x < p && x > p - 6 ? .6 : .1 })) })
test('a camera pans over bright posts: places flash v / distance times a second', () => { for (const [v, d] of [[24, 12], [48, 12], [96, 12], [24, 4]]) { const c = count((t, x) => ((x + t * v) % d + d) % d < d / 2 ? .6 : .1); show(`posts every ${d} fields, ${v} fields a second`, c); assert.ok(c.places >= Math.min(v / d, 15) - .5 && c.rule >= Math.floor(v / d)) } })

test('light apart from movement', () => {
  const both = (f) => { const L = new Float32Array(n * N); for (let t = 0; t < n; t++) for (let y = 0; y < GY; y++) for (let x = 0; x < GX; x++) L[t * N + y * GX + x] = f(t / FPS, x, y); const { log } = turns(L, null, null, n); return [together(log, n, FPS).flashes, lights(log, n, FPS).flashes] }
  assert.deepEqual(both((t) => square(t, 3)), [3, 3])      // a lamp: the whole wall turns one way
  assert.deepEqual(both((t, x, y) => ((Math.round(t * FPS / 10) + x + y) % 2 ? .1 : .6)).slice(1), [0])      // light and shade change places, as when a body moves: no light
})
