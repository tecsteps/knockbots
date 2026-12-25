// node --test shipped.test.mjs : the folder the game loads (mix/dist) against the rules (fight2.wasm)
import { SIG_EVENTS } from '../../runtime/sig.js'
import { SILENT } from '../signatures.mjs'
import assert from 'node:assert/strict'
import { existsSync, readFileSync, statSync } from 'node:fs'
import test from 'node:test'
import { EVENTS, expand, validate } from '../../runtime/content.js'
import { fallbacks, random } from '../../runtime/core.js'
import { Director, ROSTER } from '../../runtime/director.js'
import { Clock, brawler } from '../../test/clock.js'
const dist = new URL('../dist/', import.meta.url), c = expand(JSON.parse(readFileSync(new URL('content.json', dist)))), wasm = await WebAssembly.compile(readFileSync(new URL('../../../engine/web/gen/fight2.wasm', import.meta.url)))
const play = (n) => { for (const k of fallbacks(n)) if (c.events[k]) return c.events[k]; return null }
async function fight(seed, passive = false) {
  const f = [seed % 10, (seed * 3 + 1) % 10], sim = (await WebAssembly.instantiate(wasm)).exports, k = new Clock(sim, { fighters: f, seed, online: true }), p = [0, 1].map((i) => brawler(random(seed * 97 + i), i)), d = new Director(), out = []
  d.begin(k.g, { robots: f.map((i) => ({ name: ROSTER[i], mass: 420, materials: {} })) }); out.push(...d.events); d.events.length = 0
  for (let n = 0; n < 9000 && !k.over; n++) { if (k.tick(...(passive || k.delay > 1 ? [0, 0] : p.map((q) => q(k.g, n))))) d.tick(k.g); out.push(...d.events.map((e) => ({ ...e, n }))); d.events.length = 0 }
  return out
}
test('definitions are valid and every file is there', () => {
  assert.deepEqual(validate(c).errors, [])
  for (const p of Object.values(c.packs)) assert.equal(statSync(new URL(p.opus.file, dist)).size, p.opus.bytes)
  for (const [id, x] of Object.entries(c.clips)) if (x.file) assert.ok(existsSync(new URL(x.file.opus, dist)), id); else assert.ok(c.packs[x.pack], id)
})
test('a first fight costs at most 4 MB, whoever fights wherever', () => { const s = JSON.parse(readFileSync(new URL('sizes.json', dist))); assert.ok(s.largestFirstFight.kb <= 4096, JSON.stringify(s.largestFirstFight)) })
test('ten robots and six arenas have every slot', () => {
  const need = new Set(Object.values(c.events).flat().filter((x) => x[0] === '@').map((x) => x.slice(1).split('.')))
  const some = ['signature_wave', 'step', 'lid', 'own', 'react']          // only robots whose move has one; only arenas under water; only the arena with an audience; only robots with something that opens or hangs
  for (const [kind, slot] of need) if (!some.includes(slot) && !slot.startsWith('sig_')) /* one robot's own decision: the next test */ for (const [n, o] of Object.entries(kind === 'arena' ? c.arenas : c.robots)) if (n !== 'default') assert.ok(slot === 'chill' || slot in o.slots && c.sounds[o.slots[slot]], `${n} has no ${slot}`)
  for (const a of Object.keys(c.arenas)) if (a !== 'default') { assert.ok(c.music[c.arenas[a].music], a); assert.notEqual(c.arenas[a].slots.end, c.arenas[a].slots.start) }
})
test('each decision of a signature move has the sound of its own robot, and travels in his pack', () => {
  const own = { volt: 'coil loaded encore finale pose', ronin: 'held released turned', halo: 'steer encore heel', titan: 'step fists arms', viper: 'choice side out', echo: 'choice side back', frost: 'ice_grows ice_creaks ice_melts', anubis: 'choice held push pull', brass: 'gauge loaded steam step', onyx: 'claw second heals' }, used = new Set(Object.values(c.events).flat().filter((x) => x.startsWith('@self.sig_')).map((x) => x.slice(10)))
  for (const [r, l] of Object.entries(own)) for (const k of l.split(' ')) { const s = c.sounds[c.robots[r].slots['sig_' + k]]; assert.ok(s, r + ' ' + k); assert.ok(used.has(k), k); for (const l of s.layers) assert.ok((l.delay ?? 0) <= 1 / 30, `${r} ${k} later than one tick`); for (const l of s.layers) for (const x of l.clips) assert.equal(c.clips[x].pack, 'robot-' + r, x) }
  for (const [r, o] of Object.entries(c.robots)) if (r !== 'default') for (const k in o.slots) if (k.startsWith('sig_')) assert.ok(own[r].split(' ').includes(k.slice(4)), r + ' ' + k)
  for (const n of Object.keys(SIG_EVENTS)) assert.ok(c.events[n], n); for (const x of SILENT) { const [r, k] = x.split(' '); assert.ok(!own[r].split(' ').includes(k), x) }
})
test('every event of 40 fights has a sound, the knock-out signal comes once', async () => {
  const silent = new Set(); let walls = 0, kos = 0
  for (let s = 1; s <= 40; s++) { const e = await fight(s); for (const x of e) if (!play(x.name)) silent.add(x.name.split('.').slice(0, 2).join('.')); walls += e.filter((x) => x.name === 'wall').length; kos += e.filter((x) => play(x.name)?.includes('round.ko')).length; assert.ok(e.filter((x) => play(x.name)?.includes('round.ko')).length <= 1) }
  assert.ok(walls > 5); assert.ok(kos > 30); assert.deepEqual([...silent], [])
})
test('when time runs out the arena plays its own three strokes', async () => { const e = await fight(3, true), t = e.filter((x) => x.name.startsWith('timeup')); assert.equal(t.length, 1); assert.ok(play('timeup').includes('@arena.end')); assert.ok(EVENTS.includes('wall')) })

test('what the winner needs loads during the fight, complete and in files of its own', () => {
  assert.ok(!Object.keys(c.clips).some((k) => k.startsWith('mix/victory/')), 'not in the first download')
  for (const [r, f] of Object.entries(c.later)) {
    const x = JSON.parse(readFileSync(new URL(f, dist))), clips = { ...c.clips, ...x.clips }, sounds = { ...c.sounds, ...x.sounds }
    for (const p of Object.values(x.packs)) assert.equal(statSync(new URL(p.opus.file, dist)).size, p.opus.bytes)
    for (const q of Object.values(x.victory.on).flat()) if (q.play !== 'step') { assert.ok(sounds[q.play], q.play); for (const l of sounds[q.play].layers) for (const k of l.clips) assert.ok(clips[k], `${r}: ${k}`) }
  }
  assert.ok(Object.keys(c.later).length >= 4)
})

test('no common scrap behind a signature: only what belongs to the robot who struck', () => {
  const scrap = (l) => [l.clips].flat().some((k) => typeof k === 'string' && /fragments|bolts|loose_/.test(k))
  for (const [id, s] of Object.entries(c.sounds)) if (/^(break|loose|impact)\.|^guard\.break$|^ko\.hit$/.test(id)) for (const l of s.layers) if (scrap(l)) assert.deepEqual(l.when?.tail, [null, 0.5], id)
  assert.ok(c.sounds['impact.open'].layers.every((l) => l.when?.tail && l.gain <= -14 && !scrap(l)), 'caught open: a dull bend, no rattle')
  for (const r of ROSTER) { const h = c.sounds[`signature.${r}.hit`]; assert.ok(!h.layers.some(scrap), r); for (const l of h.layers.slice(2)) for (const k of l.clips) assert.equal(c.clips[k].pack, 'robot-' + r, k); assert.equal(h.duck.find((d) => d.bus === 'music').hold, 0.7) }
})
