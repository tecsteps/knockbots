// node --test test/late.test.mjs     web/late.js alone, with an engine and a graphics device made of paper. The real ones: test/late.mjs
import test from 'node:test'; import assert from 'node:assert/strict'
globalThis.requestAnimationFrame = f => setTimeout(f, 0); globalThis.document = { hidden: false }; globalThis.matchMedia = () => ({ matches: false }); console.warn = () => {}
const { allowed, Late } = await import('../web/late.js')
const LIST = { a: [['f/a_c.ktx2', 'f/a_late_c.ktx2', 10], ['f/a_n.ktx2', 'f/a_late_n.ktx2', 20]], b: [['f/b_c.ktx2', 'f/b_late_c.ktx2', 30]] }

function engine({ fail = {}, memory = false, format = 'astc-6x6-unorm' } = {}) {
  const alive = new Set(), asked = [], writes = [], copies = []
  const texture = (w, mips, f) => { const t = { width: w, height: w, mipLevelCount: mips, format: f, destroy() { alive.delete(t) } }; return t }
  const maps = new Map(Object.values(LIST).flat().map(([s]) => ['/assets/' + s, texture(1020, 10, format)]))
  let scopes = []
  const device = { pushErrorScope: k => scopes.push(k), popErrorScope: async () => { const k = scopes.pop(); return memory && k === 'out-of-memory' ? { message: 'no room' } : null }, createTexture: d => { const t = texture(d.size[0], d.mipLevelCount, d.format); alive.add(t); return t },
    queue: { writeTexture: (to, data, lay, size) => writes.push([to.origin[1], size[1], lay.offset]), submit() {} }, createCommandEncoder: () => ({ copyTextureToTexture: (a, b, s) => copies.push([a.mipLevel, b.mipLevel, ...s]), finish() {} }) }
  const m = { late: {}, _kb_loaded: () => 1, _kb_late_base: u => { const t = maps.get(u); if (!t || t.width === 2040) return 0; m.late = { base: t, device }; return 1 }, _kb_late_offer: (u, w) => { assert.equal(w, 2040); alive.delete(m.late.next); maps.set(u, m.late.next); return 1 } }
  const E = { m, str: (s, f) => f(s), transcode: async (url, kind, caps, cap, how) => { asked.push([url, how]); await null; if (fail[url]) throw Error('404'); return { w: 2040, h: 2040, format, edge: 6, mips: [{ data: null, row: 340 * 16, rows: 340 }] } } }
  return { E, m, maps, asked, alive, writes, copies, sizes: () => [...maps.values()].map(t => t.width) }
}

test('all maps come, in slices, with every lower level', async () => {
  const x = engine(); await new Late(LIST).start(x.E, ['a', 'b']); assert.deepEqual(x.sizes(), [2040, 2040, 2040]); assert.equal(x.alive.size, 0)
  assert.ok(x.writes.every(([, h]) => h * 340 * 16 / 6 <= 262144)); assert.equal(x.writes.slice(0, x.writes.length / 3).reduce((a, w) => a + w[1], 0), 2040)
  assert.deepEqual(x.copies.slice(0, 4), [[0, 1, 1020, 1020], [1, 2, 510, 510], [2, 3, 258, 258], [3, 4, 132, 132]]); assert.equal(x.copies.length, 30)
  assert.ok(x.asked.every(([, how]) => how.priority === 'low'))
})
test('a file that fails leaves its small map, the others come', async () => { const x = engine({ fail: { '/assets/f/a_late_c.ktx2': 1 } }); await new Late(LIST).start(x.E, ['a', 'b']); assert.deepEqual(x.sizes(), [1020, 2040, 2040]); assert.equal(x.alive.size, 0) })
test('no memory: everything stays small, nothing is left behind, the other maps are not tried', async () => { const x = engine({ memory: true }); await new Late(LIST).start(x.E, ['a', 'b']); assert.deepEqual(x.sizes(), [1020, 1020, 1020]); assert.equal(x.alive.size, 0); assert.equal(x.asked.length, 1) })
test('leaving in the middle: no exchange, nothing left on the graphics card', async () => {
  for (const at of [0, 1, 5, 20, 60]) { const x = engine(), l = new Late(LIST), p = l.start(x.E, ['a', 'b']); await new Promise(ok => setTimeout(ok, at)); x.E.m = null; await p; assert.equal(x.alive.size, 0, 'after ' + at) }
})
test('stop, and a second start while the first still runs', async () => { const x = engine(), l = new Late(LIST), p = l.start(x.E, ['a', 'b']); const q = l.start(x.E, ['a', 'b']); await Promise.all([p, q]); assert.deepEqual(x.sizes(), [2040, 2040, 2040]); assert.equal(x.alive.size, 0) })
test('rematch: nothing is asked for again', async () => { const x = engine(), l = new Late(LIST); await l.start(x.E, ['a', 'b']); const n = x.asked.length; await l.start(x.E, ['a', 'b']); assert.equal(x.asked.length, n) })
test('two equal robots: one set', async () => { const x = engine(); await new Late(LIST).start(x.E, ['a', 'a']); assert.equal(x.asked.length, 2) })
test('waits behind sound and arena', async () => { const x = engine(); let busy = true; const p = new Late(LIST).start(x.E, ['a'], { busy: () => busy }); await new Promise(ok => setTimeout(ok, 300)); assert.equal(x.asked.length, 0); busy = false; await p; assert.equal(x.asked.length, 2) })
test('from the cache only: the net is never asked, a miss is no complaint', async () => { const l = new Late(LIST), y = engine(); await l.start(y.E, ['a', 'b'], { cached: true }); assert.equal(y.asked.length, 0) /* first visit */; await l.start(y.E, ['a', 'b'])
  const x = engine({ fail: { '/assets/f/a_late_c.ktx2': 1 } }); await l.start(x.E, ['a', 'b'], { cached: true }); assert.ok(x.asked.every(([, h]) => h.cache === 'only-if-cached')); assert.deepEqual(x.sizes(), [1020, 1020, 2040]) })
test('a graphics card that has to unpack the maps gets none', async () => { const x = engine({ format: 'rgba8unorm' }); await new Late(LIST).start(x.E, ['a']); assert.equal(x.asked.length, 0) })
test('who gets them', () => {
  const pc = {}; assert.ok(allowed(2, pc, false)); assert.ok(allowed(3, { deviceMemory: 8, connection: { effectiveType: '4g' } }, false))
  for (const [tier, nav, touch] of [[0, pc, false], [1, pc, false], [2, pc, true], [2, { connection: { saveData: true } }, false], [2, { connection: { effectiveType: '3g' } }, false], [2, { deviceMemory: 4 }, false]]) assert.equal(allowed(tier, nav, touch), false)
})
