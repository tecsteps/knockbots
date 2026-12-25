// node --test moves.test.mjs   feet and limbs: when is a step heard, when nothing, and does every robot have his own
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { expand, resolve, shorten, takes } from '../../runtime/content.js'
import { random } from '../../runtime/core.js'
import { Director } from '../../runtime/director.js'
import { Motion } from '../../runtime/motion.js'
import { WORDS } from '../../runtime/rules.js'
const dist = new URL(process.env.DIST ?? '../../mix/dist/', import.meta.url), raw = JSON.parse(readFileSync(new URL('content.json', dist))), c = expand(structuredClone(raw)), ROBOTS = Object.keys(c.robots).filter((r) => r !== 'default'), CALM = Array(8).fill(0)
// A walk with known contacts: each foot swings `lift` metres high for 45 % of a stride of `beat` seconds
const gait = (t, beat, lift, side) => { const u = ((t / beat + side / 2) % 1 + 1) % 1; return u < 0.45 ? [lift * Math.sin((Math.PI * u) / 0.45), 0.6 * (Math.floor(t / beat + side / 2) + u / 0.45)] : [0, 0.6 * (Math.floor(t / beat + side / 2) + 1)] }
const rows = (beat, lift, fps, seed) => { const m = new Motion(), q = random(seed), out = [], real = []; let t = 0, last = 0; while (t < 12) { t += (1 / fps) * (0.8 + 0.4 * q()); for (const s of [0, 1]) for (let k = 0; k < 40; k++) { const at = beat * (k + 0.45 - s / 2); if (at > last && at <= t && at > beat) real.push({ at, s }) } for (const e of m.frame(t - last, { turned: CALM, feet: [0, 1].map((s) => { const [h, x] = gait(t, beat, lift, s); return [h, x, 0] }) })) if (e.name === 'step' && t > beat) out.push({ ...e, t }); last = t } return { out, real } }
test('every contact of a foot is one step within 20 ms, from a stroll to a run, at 60 and 100 pictures a second', () => {
  for (const [beat, lift] of [[1.4, 0.05], [1, 0.08], [0.7, 0.12], [0.5, 0.2]]) for (const fps of [60, 100]) { const { out, real } = rows(beat, lift, fps, 3); assert.equal(out.length, real.length, `${beat} s, ${fps}/s: ${out.length} of ${real.length}`); for (const [i, r] of real.entries()) { assert.equal(out[i].foot, r.s); assert.ok(Math.abs(out[i].t - r.at) <= 0.0205, `${beat} s, ${fps}/s: ${((out[i].t - r.at) * 1000).toFixed(1)} ms`) } }
})
test('a hard step is louder than a careful one', () => { const e = (l, b) => { const { out } = rows(b, l, 60, 1); return out.reduce((s, x) => s + x.energy, 0) / out.length }; assert.ok(e(0.2, 0.5) > e(0.05, 1.4) + 0.2) })
test('who stands is silent, and trembling pictures are no steps', () => { const m = new Motion(), q = random(5), l = []; for (let i = 0; i < 1200; i++) l.push(...m.frame(1 / 60, { turned: CALM.map(() => 0.004 * q()), feet: [0, 1].map((s) => [0.004 * q(), s, 0]) })); assert.deepEqual(l, []) })
test('a limb starts once, stops once; a slow look is quieter than a swing', () => {
  const swing = (top, sec) => { const m = new Motion(), l = []; for (let t = 0; t < sec + 0.6; t += 1 / 60) l.push(...m.frame(1 / 60, { turned: [t < sec && t > 0.05 ? (top * Math.sin((Math.PI * t) / sec)) / 60 : 0, ...CALM.slice(1)], feet: [[0, 0, 0], [0, 1, 0]] })); return l }
  const big = swing(12, 0.5), small = swing(1.8, 1.2); for (const l of [big, small]) { assert.equal(l.filter((e) => e.name === 'stop').length, 1); assert.ok(l.filter((e) => e.name === 'go').length >= 1 && l.filter((e) => e.name === 'go').length <= 2) }
  assert.ok(Math.max(...big.map((e) => e.energy)) > 3 * Math.max(...small.map((e) => e.energy)))
})
test('every robot walks with his own clips: ten steps, own valves and latches', () => {
  const seen = new Map(); for (const r of ROBOTS) for (const n of ['step', 'move.go', 'move.stop', 'scuff']) { const own = resolve(c, n, { robot: r }).filter((id) => !id.startsWith('floor')); assert.ok(own.length, `${r} ${n}`); const l = own.flatMap((id) => c.sounds[id].layers.filter((x) => !/fault/.test(takes(x)[0])).flatMap(takes)); assert.ok(new Set(l).size >= { step: 6, 'move.go': 4, 'move.stop': 3, scuff: 2 }[n], `${r} ${n} ${new Set(l).size}`); for (const k of l) { assert.ok((seen.get(k) ?? r) === r, `${k} is heard from ${seen.get(k)} and ${r}`); seen.set(k, r) } }
})
test('short definitions say the same (to a tenth of a millisecond)', () => { const x = structuredClone(c), y = expand(shorten(structuredClone(c))); assert.deepEqual(Object.keys(y.clips).sort(), Object.keys(x.clips).sort()); for (const [k, v] of Object.entries(x.clips)) if (!v.file) for (const [q, w] of Object.entries(v)) if (typeof w === 'number' && (q !== 'peakAt' || y.clips[k][q] !== undefined)) assert.ok(Math.abs(y.clips[k][q] - w) < 6e-5, `${k} ${q}`) })
test('in a fight: a real contact is a step, not while he flies or lies', () => {
  const d = new Director(), g = new Float32Array(WORDS); g[0] = 5000; g[11] = g[30] = 150; d.begin(g, { robots: [{ name: 'volt' }, { name: 'titan' }], resume: true }); d.count = 50; const n = () => { const l = d.events.map((e) => e.name); d.events.length = 0; return l }; n()
  d.move(1, { name: 'step', foot: 0, energy: 0.6, x: 1 }); assert.deepEqual(n(), ['step']); d.g[28] = 1; d.move(1, { name: 'step', foot: 0, energy: 0.6, x: 1 }); assert.deepEqual(n(), []); d.g[28] = 0; d.g[31] = 13; d.move(1, { name: 'step', foot: 0, energy: 0.6, x: 1 }); d.move(1, { name: 'go', group: 'arm', energy: 1 }); assert.deepEqual(n(), []); d.move(0, { name: 'go', group: 'lid', energy: 1 }); assert.deepEqual(n(), ['move.lid'])
})
test('soles that sink into the floor in a fast move do not make the feet deaf', () => { const m = new Motion(), l = []; for (let i = 0; i < 400; i++) { const t = i / 60, dip = t < 1 ? -0.055 * Math.sin(Math.PI * t) : 0, feet = [0, 1].map((s) => [t < 1.2 ? dip : gait(t - 1.2, 0.9, 0.1, s)[0], 0, 0]); l.push(...m.frame(1 / 60, { turned: CALM, feet }).filter((e) => e.name === 'step').map((e) => ({ ...e, t }))) } assert.equal(l.filter((e) => e.t < 1.15).length, 0); assert.ok(l.length >= 9 && l.length <= 13, String(l.length)) })
test('the tip of a foot that draws a circle on the floor scrapes; a flat step does not', () => {
  const run = (lift, sec) => { const m = new Motion(), l = []; for (let t = 0; t < sec + 1; t += 1 / 60) { const u = Math.min(1, Math.max(0, (t - 0.2) / sec)), h = u > 0 && u < 1 ? lift(u) : 0, a = 2 * Math.PI * u; l.push(...m.frame(1 / 60, { turned: CALM, feet: [[h, 0.1 * Math.sin(a), 0.1 * Math.cos(a)], [0, 1, 0]] })) } return l.filter((e) => e.name === 'scuff').length }
  assert.ok(run((u) => Math.min(0.026, u * 0.3, (1 - u) * 0.3), 1.2) >= 1); assert.equal(run((u) => 0.03 * Math.sin(Math.PI * u), 0.3), 0); assert.equal(run((u) => 0.12 * Math.sin(Math.PI * u), 0.6), 0)
})
test('soles that come to rest a centimetre above the floor: every step is still a step, only a jump is a landing', () => {
  const m = new Motion(), l = []; for (let i = 0; i < 1200; i++) { const t = i / 60, feet = [0, 1].map((s) => { const u = (t + s * 0.5) % 1, j = t - 16; return [0.012 + (j > 0 && j < 1 ? 0.8 * Math.sin(Math.PI * j) : j >= 1 ? 0 : t < 15 && u < 0.45 ? 0.08 * Math.sin((Math.PI * u) / 0.45) : 0), s, 0] }); l.push(...m.frame(1 / 60, { turned: CALM, feet })) }
  const s = l.filter((e) => e.name === 'step'), land = s.filter((e) => e.fly > 0.18); assert.ok(s.length >= 31 && s.length <= 33, `${s.length} steps`); assert.ok(land.length >= 1 && land.length <= 2, `${land.length} landings`)
})
