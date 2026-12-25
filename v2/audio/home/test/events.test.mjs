// Every event that ui/app/alive tells is either heard or silent on purpose, and every sound that an event asks for exists.
import { test } from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs'; import { fileURLToPath } from 'node:url'
import { MAP, SILENT } from '../runtime/events.js'
const alive = fileURLToPath(new URL('../../../ui/app/alive/', import.meta.url)), code = fs.readdirSync(alive).filter(f => f.endsWith('.js')).map(f => fs.readFileSync(alive + f, 'utf8')).join('\n')
const told = new Set([...code.matchAll(/\b(?:emit|event|bus|noise)\??\.?\(([^{}()]*?)(?:, \{|\)|, d\b)/g)].flatMap(m => [...m[1].matchAll(/(?<!=== |== )'(\w+)'/g)].map(q => q[1])))
test('every event of the home page has a sound or is silent on purpose', () => { assert.ok(told.size > 100); assert.deepEqual([...told].filter(n => !MAP[n] && !SILENT[n]), []); assert.deepEqual(Object.keys(MAP).filter(n => SILENT[n]), []) })
test('every sound that is asked for is in the pack', () => {
  const have = new Set(Object.keys({ ...JSON.parse(fs.readFileSync(new URL('../dist/fx.json', import.meta.url))), ...JSON.parse(fs.readFileSync(new URL('../dist/touch.json', import.meta.url))), ...JSON.parse(fs.readFileSync(new URL('../dist/ui.json', import.meta.url))) }).map(n => n.replace(/_\d+$/, ''))), miss = new Set()
  const ask = f => have.has(f) || miss.add(f), s = { wall: {}, play: ask, loop: ask, later() {}, duck() {}, px() {}, clicked: () => false, music: {}, desk: { hush() {}, drop() {} }, eye: { stop() {} } }
  for (const f of Object.values(MAP)) for (const d of [{ strength: 1 }, { strength: .3, name: 'knock' }, { strength: 1, name: 'calm', what: 'land' }, { what: 'crack' }, { what: 'fixed', on: false }, { part: 'head', strength: .4, name: 'screw' }, { start: true, name: 'edge' }]) f(d, s)
  for (const m of fs.readFileSync(new URL('../runtime/eye.js', import.meta.url), 'utf8').concat(fs.readFileSync(new URL('../runtime/wall.js', import.meta.url), 'utf8'), fs.readFileSync(new URL('../runtime/ui.js', import.meta.url), 'utf8')).matchAll(/(?:play|loop|say)\('(\w+)'/g)) ask(m[1]); assert.deepEqual([...miss], [])
})
