// node --test unit.test.mjs : everything that needs no browser.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { Bag, curve, modulate, random, fallbacks } from '../runtime/core.js'
import { Director, MOVES, SIGNATURES, ROSTER, wavefront } from '../runtime/director.js'
import { SIG_EVENTS } from '../runtime/sig.js'
import { WORDS } from '../runtime/rules.js'
import { FALLS } from '../runtime/falls.js'
import { groups, resolve, validate } from '../runtime/content.js'
import { Hold } from '../runtime/mixer.js'
import { Space } from '../runtime/space.js'
import { Clock, brawler } from './clock.js'
const root = new URL('../../../', import.meta.url), bytes = readFileSync(new URL('v2/engine/web/gen/fight2.wasm', root)), source = readFileSync(new URL('v2/engine/rules/fight2.cpp', root), 'utf8'), cases = JSON.parse(readFileSync(new URL('v2/engine/web/gen/cases.json', root)))
const sim = async () => (await WebAssembly.instantiate(bytes)).instance.exports
const robots = [{ name: 'volt', mass: 420, materials: { body: 'steel' } }, { name: 'ronin', mass: 310, materials: { body: 'steel' } }]
async function play({ seed = 1, fighters = [0, 1], ticks = 7000, each = (d, g) => d.tick(g), begin = {} } = {}) {
  const s = await sim(), c = new Clock(s, { fighters, seed, online: true }), p = [brawler(random(seed), 0), brawler(random(seed + 50), 1)], d = new Director(), log = []
  d.begin(c.g, { robots: fighters.map((f) => ({ ...robots[0], name: ROSTER[f] })), ...begin }); const drain = () => { log.push(...d.events.map((e) => ({ ...e, sim: c.steps }))); d.events.length = 0 }; drain()
  for (let k = 0; k < ticks && !c.over; k++) { const i = p.map((f) => f(c.g)); if (c.tick(...(c.delay > 1 ? [0, 0] : i))) { each(d, c.g, c); drain() } } return { log, clock: c, d }
}
test('move table equals fight2.cpp', () => {
  const rows = [...source.slice(source.indexOf('Move moves[')).split('};')[0].replace(/\/\/.*/g, '').matchAll(/\{([^{}]*)\}/g)].map((m) => m[1].split(',').map((v) => parseFloat(v)))
  for (const [id, m] of Object.entries(MOVES)) assert.deepEqual([m.startup, m.active, m.duration, m.damage], rows[id].slice(0, 4), m.name)
  SIGNATURES.forEach((m, i) => assert.deepEqual([m.startup, m.active, m.duration, m.damage], rows[16 + i].slice(0, 4), m.name))
})
test('wave fronts equal fight2.wasm', async () => { const s = await sim(); for (const id of [1, 3, 6]) for (let f = 0; f < 50; f++) assert.ok(Math.abs(wavefront(id, f) - s.wavefront(id, f)) < 1e-5) })
test('every engine contact gives exactly one contact event on its own tick', async () => {
  for (let seed = 1; seed < 25; seed++) {
    const want = []; let last = 0
    const { log } = await play({ seed, fighters: [seed % 10, (seed * 3 + 1) % 10], each: (d, g, c) => { if (g[3] !== last) { last = g[3]; want.push(c.steps) } d.tick(g) } })
    assert.deepEqual(log.filter((e) => e.contact).map((e) => e.sim), want, 'seed ' + seed)
    assert.equal(log.filter((e) => /^(ko|timeup)(\.draw)?$/.test(e.name)).length, 1); assert.equal(log.filter((e) => e.name.startsWith('result.')).length, 1)
    for (const e of log) for (const [k, v] of Object.entries(e.params)) assert.ok(Number.isFinite(v), `${e.name} ${k}`)
  }
})
// The 36 cases of the contract (engine/rules/cases.h) with their recorded keys: which of the new events come, and when.
async function playCase(slug, run = 'left', ticks = 130, hp = 0, each) {
  const c = cases[slug], s = await sim(), g = new Float32Array(s.memory.buffer, s.state(), WORDS), me = run.startsWith('left') ? 0 : 1, f = me ? -1 : 1, mid = run.endsWith('wall') ? f * (4.6 - c.d / 2) : 0, id = (n) => ROSTER.indexOf(n), two = me ? [c.other, c.robot] : [c.robot, c.other], d = new Director(), log = []
  s.reset(id(two[0]), id(two[1]), -1, 7); g[8 + 19 * me] = mid - f * c.d / 2; g[8 + 19 * (1 - me)] = mid + f * c.d / 2; g[77 + 6 * me] = c.charge; if (hp) g[11 + 19 * me] = hp; d.begin(g, { resume: true, robots: two.map((name) => ({ ...robots[0], name })) }); d.events.length = 0
  for (let t = 0, k = [0, 0, 0]; t < ticks; t++) { for (const r of c.runs[run]) if (r[0] <= t) k = r; s.step(me ? k[2] : k[1], me ? k[1] : k[2]); d.tick(g); each?.(d); for (const e of d.events) { log.push({ ...e, tick: t }); assert.ok(!e.name.startsWith('sig.') || e.name in SIG_EVENTS, 'unknown: ' + e.name) } d.events.length = 0 }
  return log.filter((e) => e.side === me)
}
// Exactly these and no others, in all 36 cases. '/wall': what differs at the wall, where Halo cannot be steered back any faster and nobody walks over the ice.
const WANT = { 'volt-finale': 'loaded choice encore pose', 'ronin-held': 'held released', 'ronin-turned': 'turned', 'halo-encore': 'choice encore', 'halo-back': 'steer', 'halo-back/wall': '', 'halo-forward': 'steer', 'titan-step': 'step', 'viper-through': 'choice side out', 'echo-plain': 'back', 'echo-over': 'choice side', 'echo-guarded': 'back',
  'frost-plain': 'ice.grows ice.creaks ice.creaks ice.melts', 'frost-plain/wall': 'ice.grows ice.melts', 'frost-back': 'ice.grows ice.melts', 'frost-guarded': 'ice.grows ice.melts', 'anubis-back': 'choice', 'anubis-held': 'held released', 'brass-full': 'loaded steam', 'brass-forward': 'step', 'brass-guarded': 'loaded steam', 'onyx-second': 'choice claw', 'onyx-guarded': 'choice claw' }
const CONTACT = { 'volt-finale': 'hit.signature.volt hit.upper.finale', 'halo-encore': 'hit.signature.halo hit.dive.encore', 'titan-close': 'hit.signature.titan.fists', 'titan-far': 'hit.signature.titan', 'titan-step': 'hit.signature.titan.fists', 'titan-guarded': 'block.signature.titan.fists', 'anubis-plain': 'hit.signature.anubis.pull', 'anubis-back': 'hit.signature.anubis.push', 'onyx-second': 'hit.signature.onyx hit.signature.onyx.second', 'onyx-guarded': 'block.signature.onyx block.signature.onyx.second' }
test('the signature moves tell what the player decides, once and on both sides', async () => {
  assert.equal(Object.keys(cases).length, 36); for (const k of [...Object.keys(WANT), ...Object.keys(CONTACT)]) assert.ok(cases[k.split('/')[0]], k)
  for (const slug in cases) for (const run of ['left', 'right', 'left-wall', 'right-wall']) {
    const log = await playCase(slug, run), names = log.filter((e) => e.name.startsWith('sig.')).map((e) => e.name.slice(4)); assert.equal(names.join(' '), (run.endsWith('wall') ? WANT[slug + '/wall'] : undefined) ?? WANT[slug] ?? '', slug + ' ' + run)
    if (CONTACT[slug]) assert.equal(log.filter((e) => e.contact).map((e) => e.name).join(' '), CONTACT[slug], slug + ' ' + run); assert.equal(log.filter((e) => e.name.startsWith('miss.')).length, 0, slug + ' ' + run)
  }
})
test('what leads up to a blow ends on the tick of the blow, the steam leaves with it, the fists send no wave', async () => {
  for (const run of ['left', 'right', 'left-wall', 'right-wall']) {
    const at = (log, n) => log.find((e) => e.name === n), ends = (log, n, hit) => { const a = at(log, n), b = at(log, hit); assert.ok(a && b, n + ' ' + hit); assert.ok(Math.abs(a.tick + a.params.lead * 30 - b.tick) <= 1, `${n} ${run}: ${a.tick} + ${a.params.lead * 30} for ${b.tick}`) }
    let l = await playCase('volt-finale', run); ends(l, 'sig.loaded', 'hit.signature.volt'); ends(l, 'sig.encore', 'hit.upper.finale'); ends(await playCase('halo-encore', run), 'sig.encore', 'hit.dive.encore'); ends(await playCase('onyx-second', run), 'sig.claw', 'hit.signature.onyx.second'); ends(await playCase('onyx-guarded', run), 'sig.claw', 'block.signature.onyx.second')
    l = await playCase('brass-full', run); ends(l, 'sig.loaded', 'hit.signature.brass'); assert.equal(at(l, 'sig.steam').tick, at(l, 'hit.signature.brass').tick)
    for (const c of ['titan-close', 'titan-step', 'titan-guarded']) { l = await playCase(c, run); assert.ok(at(l, 'swing.signature.titan.fists') && !at(l, 'swing.signature.titan')) } assert.ok(at(await playCase('titan-far', run), 'swing.signature.titan'))
  }
})
test('a signature that touches has the next 27 ticks to itself, an ordinary blow none', async () => {
  for (const [slug, run] of [['titan-close', 'left'], ['titan-guarded', 'right'], ['anubis-plain', 'left'], ['onyx-second', 'left'], ['volt-finale', 'right'], ['frost-plain', 'left']]) { const log = await playCase(slug, run), own = log.filter((e) => e.contact); assert.ok(own.length); for (const e of own) assert.equal(e.params.tail, 1, slug + ' ' + e.name); const last = own.at(-1).tick; for (const e of log) if (e.tick < own[0].tick || e.tick >= last + 27) assert.equal(e.params.tail, 0, `${slug} ${e.name} ${e.tick}`) }
  let n = 0; for (let seed = 1; seed < 9; seed++) for (const e of (await play({ seed, fighters: [seed % 10, (seed * 3 + 1) % 10] })).log) if (e.contact) { const sig = /signature|finale|encore/.test(e.name); assert.equal(e.params.tail, sig ? 1 : 0, e.name); n += sig } assert.ok(n > 5)
})
test('the second claw heals Onyx, heard on its tick', async () => { const l = await playCase('onyx-second', 'left', 60, 45); assert.equal(l.find((e) => e.name === 'sig.heals')?.tick, l.find((e) => e.name === 'hit.signature.onyx.second').tick) })
test('hold, coil and gauge are parameters of the running machines, 0 to 1, and fall back to nothing', async () => {
  for (const [slug, k] of [['brass-full', 'gauge'], ['volt-finale', 'gauge'], ['ronin-held', 'held'], ['anubis-held', 'held']]) { let top = 0, last; await playCase(slug, 'left', 130, 0, (d) => { last = d.sides[0][k]; assert.ok(last >= 0 && last <= 1); top = Math.max(top, last) }); assert.ok(top > 0.6, slug + ' ' + top); if (k === 'held') assert.equal(last, 0)}
})
test('coil and gauge are heard step by step', async () => {
  let coil = 0, gauge = 0; for (let seed = 1; seed < 9; seed++) { const { log } = await play({ seed, fighters: [0, 8] }); for (const e of log) { if (e.name === 'sig.coil') { coil++; assert.ok(e.side === 0 && e.params.step >= 1 && e.params.step <= 3) } if (e.name === 'sig.gauge') { gauge++; assert.ok(e.side === 1 && e.params.step >= 1 && e.params.step <= 5) } } } assert.ok(coil > 8 && gauge > 20, [coil, gauge].join())
})
test('falls: every part that meets the floor is heard at its moment, knee and hand carry the weight of a launch', async () => {
  for (const k of Object.keys(FALLS)) for (const r of ROSTER) assert.ok(k === 'launched' || k.startsWith('ko') ? FALLS[k][r].length : FALLS[k][r], k + ' ' + r)
  for (const [k, l] of Object.entries(FALLS)) for (const r of ROSTER) for (const [at, part, e] of l[r]) assert.ok(Number.isInteger(at) && at < 50 && part && e > 0.1 && e <= 1.01, `${k} ${r}`)
  let knees = 0, touches = 0, falls = 0, kos = 0
  for (let seed = 1; seed < 24; seed++) {
    const pair = [seed % 10, (seed * 3 + 1) % 10], { log, d } = await play({ seed, fighters: pair }); const of = (n) => log.filter((e) => e.name === n); knees += of('land.knee').length; touches += of('touch').length; falls += of('ko.fall').length; kos += of('ko').length
    for (const e of of('land.knee')) assert.ok(log.some((x) => x.name === 'land.hurt' && x.side === e.side && e.tick - x.tick === FALLS.launched[ROSTER[pair[e.side]]][0][0]), 'the feet come first, the knee at the moment of this robot')
    assert.ok(of('ko.fall').length <= of('ko').length)
  }
  assert.ok(knees > 5 && touches > 20 && kos > 3 && falls > 0, [knees, touches, kos, falls].join())
})
test('a state delivered twice stays silent', async () => { const a = await play({ seed: 3 }), b = await play({ seed: 3, each: (d, g) => { d.tick(g); d.tick(g) } }); assert.deepEqual(b.log.map((e) => [e.name, e.sim]), a.log.map((e) => [e.name, e.sim])) })
test('a snapshot after a reconnect stays silent', async () => {
  const { log } = await play({ seed: 4, begin: { resume: true }, each: (d, g, c) => { if (c.steps < 200 || c.steps > 700) d.tick(g) } })
  assert.equal(log.filter((e) => e.name.startsWith('round.')).length, 0); assert.equal(log.filter((e) => e.sim === 701).length, 0); assert.ok(log.some((e) => e.sim > 701))
})
test('the director never writes to the state', async () => { const { clock } = await play({ seed: 6 }), { clock: other } = await play({ seed: 6, each: () => {} }); assert.deepEqual([...new Uint32Array(clock.g.buffer, clock.g.byteOffset, WORDS)], [...new Uint32Array(other.g.buffer, other.g.byteOffset, WORDS)]) })
test('takes never repeat back to back and all get used', () => { for (const n of [2, 3, 5]) { const b = new Bag([...Array(n).keys()], random(n)); let last, count = Array(n).fill(0); for (let i = 0; i < 600; i++) { const v = b.next(); assert.notEqual(v, last); last = v; count[v]++ } assert.ok(Math.max(...count) - Math.min(...count) <= 1) } })
test('curves and modulators', () => { assert.equal(curve([[0, -10], [1, 0]], 0.5), -5); assert.equal(curve([[0, 1], [1, 2]], 9), 2); const r = (p) => ({ a: 1, b: 0 })[p]; assert.equal(modulate([{ param: 'a', curve: [[0, 0], [1, 3]] }, { param: 'b', curve: [[0, 2]] }], r), 5); assert.equal(modulate([{ param: 'a', curve: [[0, 900]] }, { param: 'b', curve: [[0, 400]] }], r, -1), 400); assert.deepEqual([...fallbacks('hit.signature.volt')], ['hit.signature.volt', 'hit.signature', 'hit']) })
test('a longer duck survives a shorter one', () => {
  const calls = [], p = { cancelScheduledValues: () => (calls.length = 0), setTargetAtTime: (v, t) => calls.push([+v.toFixed(3), t]) }, h = new Hold([p], 0, (v) => v)
  h.add(0, -14, { hold: 1, attack: 0 }); h.add(0.1, -3, { hold: 0.1, attack: 0 }); assert.deepEqual(calls, [[-14, 0.1], [0, 1]]); h.add(0.2, -20, { hold: 0.1, attack: 0 }); assert.deepEqual(calls.map((c) => c[0]), [-20, -14, 0])
})
test('pan follows the picture', () => { const s = new Space(); assert.equal(s.at(0).pan, 0); assert.ok(s.at(2).pan > 0.3 && Math.abs(s.at(2).pan + s.at(-2).pan) < 1e-9); s.set({ eye: [0, 2, -7], target: [0, 1.2, 0], fovy: 0.5 }, 1.78); assert.ok(s.at(2).pan < 0) })
const load = (d) => { const j = (f) => JSON.parse(readFileSync(new URL('content/' + f, import.meta.url))); const names = ['default', ...ROSTER]; return { mix: j('mix.json'), events: j('events.json'), sounds: j('sounds/neutral.json'), robots: Object.fromEntries(names.map((n) => [n, j(`robots/${n}.json`)])), arenas: { default: j('arenas/default.json'), ironworks: j('arenas/ironworks.json') }, music: { test: j('music/test.json') } } }
test('definitions: slots, packs and mistakes', () => {
  const c = load(); assert.deepEqual(validate(c).errors, []); c.robots.volt.slots = { step: 'machine.fault', signature_release: null }
  assert.deepEqual(resolve(c, 'step', { robot: 'volt' }), ['machine.fault']); assert.deepEqual(resolve(c, 'step.push', { robot: 'titan' }), ['machine.step']); assert.deepEqual(resolve(c, 'swing.signature.volt', { robot: 'volt' }), []); assert.deepEqual(resolve(c, 'swing.signature.halo', { robot: 'halo' }), ['machine.release'])
  c.sounds.own = { layers: [{ clips: ['x/1', 'x/2', 'x/3'] }] }; c.robots.volt.slots.jump = 'own'; assert.equal(groups(c).get('x/1'), 'robot-volt'); c.robots.halo.slots = { jump: 'own' }; assert.equal(groups(c).get('x/1'), 'core')
  c.sounds.own.layers[0].gian = 3; c.sounds.own.bus = 'fx'; c.events['hit.jab'].push('nope'); c.sounds.own.layers[0].by = { gain: { param: 'velocity', curve: [[0, 0]] } }; const e = validate(c).errors.join('\n'); for (const w of ['"gian"', '"fx"', '"nope"', '"velocity"']) assert.ok(e.includes(w), w)
})

test('arena life: sounds wait for their moment, stand still with the works, follow the way', async () => {
  const { Life } = await import('../runtime/life.js'), heard = [], l = new Life((c, e, id, wait) => heard.push([c.play, +(l.time + wait).toFixed(2), id]))
  l.set('x', { hold: 6.5, on: { door: [{ play: 'open' }, { play: 'shut', after: 8.9 }] }, move: { belt: { on: 'slab', spans: [[0, 10]], path: [[-10, 0, 0], [10, 0, 0]] } } })
  const go = (to) => { while (l.time < to - 1e-9) l.frame((l.time ?? 0) + 1 / 60) }; l.frame(0)
  l.event('door'); l.event('slab'); go(1); assert.deepEqual(heard[0].slice(0, 1), ['open']); assert.ok(heard[0][1] < 0.03); go(5); assert.ok(Math.abs(l.at('belt')[0]) < 0.1); assert.equal(l.params().belt, 1)
  l.event('ko'); go(9); assert.ok(l.params().works < 0.01 && l.params().belt < 0.01); assert.equal(heard.length, 1); const x = l.at('belt')[0]; go(11); assert.ok(Math.abs(l.at('belt')[0] - x) < 0.02)
  go(20); assert.deepEqual(heard[1][0], 'shut'); assert.ok(Math.abs(heard[1][1] - (8.9 + 6.5)) < 0.1, heard[1][1]); assert.equal(l.params().belt, 0)
  l.frame(0.1); assert.equal(l.wait.length, 0); assert.equal(l.params().works, 1)      // the arena starts again
})

test('victory: every beat once, the move before the beat, the machines hold their breath', async () => {
  const { Victory } = await import('../runtime/victory.js'), out = [], v = new Victory((c, side, id, energy) => out.push([c.play, side, +energy.toFixed(2)]))
  v.set([{ victory: { on: { chuff: [{ play: 'a' }], 'laugh.chuff': [{ play: 'b', who: 'other' }], laugh: [{ play: 'c', after: 1, every: 0.5, times: 3, fade: 0.5 }] }, bend: { laugh: [[1, 0, 0], [2, -40, -4]] } } }, {}])
  const beats = [{ name: 'chuff', at: 0.5 }], send = (d) => v.event({ side: 0, move: 'laugh', beats, ...d }), run = (s) => { for (let i = 0; i < s * 60; i++) v.frame(1 / 60) }
  send({ at: 'beat', beat: 'chuff' }); v.frame(0); assert.equal(out.length, 0, 'no move, no beat')
  send({ at: 'start' }); run(0.4); assert.equal(v.bend(0), null); send({ at: 'beat', beat: 'chuff', strength: 0.8 }); v.frame(0); assert.deepEqual(out, [['b', 1, 0.8]]); assert.equal(v.run.t, 0.5, 'the clock of the picture')
  run(2); assert.deepEqual(out.slice(1), [['c', 0, 1], ['c', 0, 0.5], ['c', 0, 0.25]]); assert.deepEqual(v.bend(0), [-40, -4]); assert.equal(v.bend(1), null); v.reset(); assert.equal(v.bend(0), null)
})
