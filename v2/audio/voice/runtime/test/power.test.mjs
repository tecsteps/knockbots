import test from 'node:test'; import assert from 'node:assert/strict'
import { Mind } from '../mind.js'; import { SCRIPT, DOC, play, seeded } from './tools.mjs'
// the switch in his chest. The lines come from lines.json, the clips are invented, so that the rules hold before anything is recorded
const L = DOC.lines.filter(l => l.group === 'power'), clip = l => ({ id: l.id, take: 1, file: l.id, lead: .1, length: l.max - .1, seconds: l.max + .5, beats: [0], level: '' }), have = new Set(SCRIPT.clips.map(c => c.id)), S = { ...SCRIPT, lines: [...SCRIPT.lines.filter(l => l.group !== 'power'), ...L], clips: [...SCRIPT.clips.filter(c => !L.some(l => l.id === c.id)), ...L.map(clip)] }
const run = (events, { seed = 1, memory = { sound: true }, mind, tail = 6 } = {}) => { const said = [], m = mind || new Mind({ script: S, random: seeded(seed), memory, world: { hour: 12, pointer: 'mouse', pointerY: .5, moved: -99, opponent: 'volt' }, act: (w, d) => { if (w === 'say') m.out.push(d.item); if (w === 'cut') d.item.cut = d.at } }); m.out = said; let i = 0; for (let t = events[0][0]; t <= events.at(-1)[0] + tail; t += 1 / 60) { while (i < events.length && events[i][0] <= t + 1e-6) m.event(events[i][1], events[i++][2] || {}, t); m.tick(t) } return { said: said.map(i => ({ id: i.id, from: i.from, to: Math.min(i.to, i.cut ?? 1e9), max: i.to })), m } }
const round = (t, how, name) => [[t, 'powerOff', { name: how }], [t + .4, 'coreOut'], [t + .8, 'eyeOut'], [t + 1.5, 'bodyContact', { strength: 1 }], [t + 2.5, 'offDone'], [t + 60, 'powerOn', { name }], [t + 60.6, 'eyeOn', { name }], [t + 62, 'pushUp', { name }], [t + 63.5, 'shakeOff', { name }], [t + 65, 'powerUp', { name }]]
test('switch: he falls asleep with a line at once, whatever he was saying', () => {
  for (let seed = 1; seed < 40; seed++) { const { said } = run([[0, 'bit', { name: 'headshake' }], [0, 'shove', { part: 'chest' }], [6, 'shove', { part: 'chest' }], [7.5, 'powerOff', { name: 'seat' }]], { seed }), off = said.filter(s => /^pow_off/.test(s.id)); assert.equal(off.length, 1); assert.ok(Math.abs(off[0].from - 7.6) < .03); for (const s of said) if (s !== off[0]) assert.ok(s.to <= 7.56, s.id + ' talks over it') }
})
test('switch: while he is off there is nothing, for shoves, waiting, menus and visitors who come back', () => {
  const noise = []; for (let t = 12; t < 65; t += 2.3) noise.push([t, ['shove', 'idle', 'menu', 'return', 'home', 'pointerGone', 'bit', 'soundOn', 'hoverBody', 'landed'][Math.floor(t) % 10], { part: 'chest', name: '20', hidden: 90, midLine: true }])
  for (let seed = 1; seed < 30; seed++) { const { said } = run([...round(8, 'face', ['groggy', 'offended', 'nap'][seed % 3]), ...noise].sort((a, b) => a[0] - b[0]), { seed }); assert.deepEqual(said.filter(s => s.from > 10.5 && s.from < 68).map(s => s.id), [], 'seed ' + seed) }
})
test('switch: waking has the right words, ignores shoves until he stands, and nothing comes twice in a visit', () => {
  for (let seed = 1; seed < 40; seed++) { let m, all = []; for (let k = 0; k < 4; k++) { const name = ['groggy', 'offended', 'nap', 'offended'][k], ev = [...round(k * 100 + 1, 'knees', name), [k * 100 + 63, 'shove', { part: 'head' }], [k * 100 + 64, 'shove', { part: 'head' }]].sort((a, b) => a[0] - b[0]), r = run(ev, { seed, mind: m }); m = r.m; const up = r.said.filter(s => /^pow_wake/.test(s.id) && s.id !== 'pow_wake_3'); assert.equal(up.length, 1, name); assert.equal(L.find(l => l.id === up[0].id).cue.name, name); assert.equal(r.said.some(s => s.id === 'pow_wake_3'), name === 'groggy'); assert.equal(r.said.length, name === 'groggy' ? 3 : 2); all.push(...r.said.map(s => s.id)) } assert.equal(new Set(all).size, all.length) }
})
test('switch: he says new things first, guards the core without talking over himself, and is himself again afterwards', () => {
  for (let seed = 1; seed < 20; seed++) assert.equal(run([[1, 'powerOff', {}]], { seed, memory: { sound: true, heard: ['pow_off_1', 'pow_off_2', 'pow_off_3', 'pow_off_5'] } }).said[0].id, 'pow_off_4')
  const { said, m } = run([[1, 'guardCore'], [5, 'guardCore'], [9, 'guardCore'], [12, 'coreParry']]); assert.deepEqual(said.map(s => s.id).sort(), ['pow_guard_1', 'pow_guard_2', 'pow_guard_3']); assert.equal(m.off, null)
  let talks = 0; for (let seed = 1; seed < 40; seed++) { const r = run([...round(1, 'seat', 'nap'), [80, 'shove', { part: 'chest' }], [90, 'shove', { part: 'chest' }], [95, 'shove', { part: 'chest' }]], { seed }); talks += r.said.some(s => s.from > 79) } assert.ok(talks > 35)
  const mute = run([[1, 'powerOff', {}], [5, 'powerOn', { name: 'nap' }]]).m; assert.equal(mute.off, 'waking')
})

test('the press that wakes him brings the sound: he greets after he has got up, however long that takes', () => {
  for (let seed = 1; seed < 20; seed++) { const { said } = run([[1, 'powerOn', { name: 'heave', start: true }], [1.2, 'soundOn', { hit: false }], [6, 'powerUp', { name: 'heave', start: true }]], { seed, memory: {} }), h = said.filter(s => /^hello/.test(s.id)); assert.equal(h.length, 1); assert.ok(h[0].from >= 6) }
})
test('watchdog: a lost powerUp does not silence him for good, and switched off is switched off', () => {
  const { m } = run([[1, 'powerOn', { name: 'heave' }]]); for (let i = 0; i < 4; i++) m.check('on'); assert.equal(m.off, null); m.check('off'); assert.equal(m.off, 'off'); m.check('waking'); assert.equal(m.off, 'off')
})
