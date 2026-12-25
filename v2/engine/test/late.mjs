// node test/late.mjs [part ...] [URL=<running copy>]     the two stages of the robots' maps in the real game. Parts: all ten in five fights (volt/ronin ...), fail order loose leave rematch weak
// Alone, without a browser: test/late.test.mjs. Sizes of all pairs: tools/firstfight.py
import { createRequire } from 'node:module'; import { serve } from '../../ui/tool/serve.mjs'
const pw = (await import('../../tools/playwright.mjs')).default
const url = process.env.URL || (await serve(0)).url, want = process.argv.slice(2), FIGHTS = ['volt/ronin/neon_heights', 'halo/titan/blackout', 'viper/echo/ironworks', 'frost/anubis/earthrise', 'brass/onyx/sunset_shrine']
setTimeout(() => { console.log('TIMEOUT'); process.exit(2) }, 400000).unref()
const LATE = (await (await fetch(url + '/assets/manifest.json')).json()).late
const b = await pw.chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=metal', '--enable-unsafe-webgpu', '--mute-audio', '--disable-audio-output'] })
let bad = 0; const ok = (n, v, x) => { if (!v) bad++; console.log(v ? 'ok  ' : 'BAD ', n, x === undefined ? '' : JSON.stringify(x)) }
async function open(path, init) {
  const c = await b.newContext({ viewport: { width: 1280, height: 720 } }), p = await c.newPage(); p.asked = []; p.wrong = []
  await p.addInitScript(() => { localStorage.setItem('knockbots2.settings', JSON.stringify({ flash: 'normal' }))
    // what the page holds on the graphics card, and when a map comes in
    window.PHASES = []; const post = Worker.prototype.postMessage; Worker.prototype.postMessage = function (m, ...a) { if (/_late_/.test(m?.url || '')) PHASES.push(document.body.dataset.phase || ''); return post.call(this, m, ...a) }
    window.GPU = { bytes: 0, most: 0 }; const size = d => { const e = /6x6/.test(d.format) ? 6 : /^(bc|astc)/.test(d.format) ? 4 : 0, [w, h, l = 1] = d.size; let n = 0; for (let i = 0; i < (d.mipLevelCount || 1); i++) { const a = Math.max(1, w >> i), c = Math.max(1, h >> i); n += (e ? Math.ceil(a / e) * Math.ceil(c / e) * 16 : a * c * 4) * l } return n }
    const make = GPUDevice.prototype.createTexture, end = GPUTexture.prototype.destroy; GPUDevice.prototype.createTexture = function (d) { const t = make.call(this, d); if (/_[cnoew]_/.test(d.label || '')) { t.kb = size(d); GPU.bytes += t.kb; GPU.most = Math.max(GPU.most, GPU.bytes) } return t }; GPUTexture.prototype.destroy = function () { GPU.bytes -= this.kb || 0; this.kb = 0; end.call(this) } })
  if (init) await p.addInitScript(init)
  p.on('request', r => /_late_/.test(r.url()) && p.asked.push(r.url().split('/').pop())); p.on('pageerror', e => p.wrong.push(e.message)); p.on('console', m => /WebGPU|validation|destroyed/i.test(m.text()) && ['error', 'warning'].includes(m.type()) && p.wrong.push(m.text().slice(0, 300)))
  if (path) await p.goto(url + path); return p
}
const until = (p, js, t = 60000) => p.waitForFunction(js, null, { timeout: t, polling: 50 }).then(() => true, () => false)
const maps = robots => robots.flatMap(r => LATE[r].map(([s]) => s)), widths = (p, robots) => p.evaluate(l => l.map(u => { const E = kb.fight.host.E; return E?.m ? E.str('/assets/' + u, x => E.m._kb_map_width(x)) : 0 }), maps(robots))
const all = async (p, robots, w, t = 60000) => { for (const end = Date.now() + t; Date.now() < end; await p.waitForTimeout(100)) if ((await widths(p, robots)).every(x => x === w)) return true; return false }
// A machine that drops frames for seconds draws fewer pixels, and then gets no late maps (host.js). This computer may be busy with other work, so the
// scale is held, except in the part that looks at exactly this.
const live = async (p, scale = 1) => { const v = await until(p, "window.kb&&kb.fight.phase==='fight'"); await p.evaluate(s => kb.fight.host.E.m._kb_scale(s), scale); return v }, errors = p => p.evaluate(() => [...window.kbErrors || []]).then(l => [...l, ...p.wrong])

const parts = {
  async fail() { // one file is missing, one is broken: both stay small, the others come, the fight goes on
    const p = await open(), [n, o] = [LATE.ronin[1][1], LATE.ronin[2][1]].map(x => x.split('/')[1]); await p.route('**/' + n, r => r.fulfill({ status: 404 })); await p.route('**/' + o, r => r.fulfill({ status: 200, body: Buffer.from('not a picture') })); await p.goto(url + '/fight/volt/ronin/blackout?seed=5'); await live(p)
    ok('Volt is complete', await all(p, ['volt'], 2040)); await until(p, "kb.fight.host.late.log.filter(x=>/ronin/.test(x[0])).length>=6"); await p.waitForTimeout(1500); const w = await widths(p, ['ronin']); ok('two of Ronin stay small, four are full', w[1] === 1020 && w[2] === 1020 && w.filter(x => x === 2040).length === 4, w)
    const d = await p.evaluate(async () => { const a = kb.fight.host.E.m._kb_clock(4); await new Promise(r => setTimeout(r, 1000)); return kb.fight.host.E.m._kb_clock(4) - a }); ok('the fight goes on', d > 5 && await p.evaluate(() => kb.fight.phase === 'fight'), d); ok('no error of the graphics card', !(await errors(p)).length, await errors(p)) },
  async order() { // the start that only looks into the cache comes a few milliseconds before the real one and must never call it off, however fast the fight begins
    for (let i = 0; i < 5; i++) { const p = await open('/fight/volt/ronin/neon_heights?seed=5'); await live(p); const n = await p.evaluate(() => { const h = kb.fight.host; h.late?.stop(); h.sharpen(false); h.sharpen(true); return h.all }); ok('start ' + i + ': all maps come', n && await all(p, ['volt', 'ronin'], 2040, 30000)); await p.context().close() } },
  async loose() { // the maps come while torn-off parts lie around: those wear them too, and nothing draws with a map that is gone
    let go; const wait = new Promise(ok => { go = ok }), p = await open(); await p.route('**/*_late_*', async r => { await wait; r.continue().catch(() => {}) }); await p.goto(url + '/fight/viper/onyx/blackout?level=hard&seed=3'); await live(p)
    ok('a part came off first', await until(p, 'kb.fight.lost().flat().length>0', 80000), await p.evaluate(() => kb.fight.lost())); await p.waitForTimeout(1500); ok('small maps until then', (await widths(p, ['viper', 'onyx'])).every(x => x === 1020)); go()
    ok('all maps come', await all(p, ['viper', 'onyx'], 2040)); await p.waitForTimeout(1000); ok('no error of the graphics card', !(await errors(p)).length, await errors(p)); await p.context().close() },
  async leave() { // away while the files are on their way, and back
    const p = await open(); await p.route('**/*_late_*', async r => { await new Promise(ok => setTimeout(ok, 700)); r.continue().catch(() => {}) }); await p.goto(url + '/fight/halo/titan/blackout?seed=5'); await live(p); await until(p, "performance.getEntriesByType('resource').length>0"); for (let i = 0; i < 400 && p.asked.length < 2; i++) await p.waitForTimeout(50)
    await p.evaluate(() => kb.go('/')); ok('left', await until(p, "kb.fight.host.state==='off'")); await p.waitForTimeout(2500); const n = p.asked.length; ok('no further file after leaving', n <= 3, n); ok('no error', !(await errors(p)).length, await errors(p))
    await p.unroute('**/*_late_*'); await p.evaluate(() => kb.go('/fight/halo/titan/blackout?seed=5')); await live(p); ok('back: all maps come', await all(p, ['halo', 'titan'], 2040)); ok('no error then', !(await errors(p)).length, await errors(p)) },
  async rematch() { // again, another opponent, a new engine: the net is asked once for each file
    // the way of a player: over the select page. A page opened on a fight's address has no menus yet and builds a new engine for them (main.js, menus)
    const p = await open('/solo/halo/titan/blackout'); await until(p, 'window.kb&&kb.ready'); await p.evaluate(() => kb.go('/fight/halo/titan/blackout?seed=5')); await live(p); await all(p, ['halo', 'titan'], 2040); const n = p.asked.length; ok('each file once', n === 12, n)
    await p.evaluate(() => kb.fight.again()); await p.waitForTimeout(1500); ok('rematch: full maps from the first picture, nothing asked', p.asked.length === n && (await widths(p, ['halo', 'titan'])).every(x => x === 2040), p.asked.length - n)
    await p.evaluate(() => { window.OLD = kb.fight.host.E; kb.go('/solo/halo/echo/blackout') }); await until(p, "document.body.dataset.view==='select'"); await p.evaluate(() => kb.go('/fight/halo/echo/blackout?seed=5')); await until(p, "kb.fight.r?.p2.id==='echo'&&kb.fight.phase==='fight'"); ok('the engine stays over the select page', await p.evaluate(() => kb.fight.host.E === OLD)); ok('other opponent: Halo stays full', (await widths(p, ['halo'])).every(x => x === 2040)); ok('Echo comes', await all(p, ['echo'], 2040)); ok('only his files', new Set(p.asked).size === 18 && p.asked.slice(n).every(f => f.startsWith('echo')), p.asked.length)
    await p.evaluate(() => kb.go('/')); await until(p, "kb.fight.host.state==='off'"); await p.evaluate(() => { performance.clearResourceTimings(); kb.go('/fight/halo/titan/blackout?seed=6') }); await live(p); ok('a new engine: full again', await all(p, ['halo', 'titan'], 2040)); const net = await p.evaluate(() => performance.getEntriesByType('resource').filter(e => /_late_/.test(e.name)).reduce((a, e) => a + e.transferSize, 0)); ok('from the cache of the browser', net < 12 * 1000, net); ok('no error', !(await errors(p)).length, await errors(p)) },
  async weak() {
    for (const [n, path, init] of [['saving data', '', () => Object.defineProperty(navigator, 'connection', { value: { saveData: true }, configurable: true })], ['a phone', '', () => { const m = window.matchMedia; window.matchMedia = q => /pointer: coarse/.test(q) ? { matches: true, addEventListener() {}, removeEventListener() {} } : m.call(window, q) }], ['tier low', '&tier=low']]) {
      const p = await open('/fight/halo/titan/blackout?seed=5' + path, init); await live(p); await p.waitForTimeout(6000); const w = await widths(p, ['halo', 'titan']); ok(n + ': no file, small maps', !p.asked.length && w.every(x => x > 0 && x <= 1020), [p.asked.length, Math.max(...w)]); await p.context().close() }
    const p = await open('/fight/halo/titan/blackout?seed=5'); await live(p, .6); await p.waitForTimeout(6000); const n = p.asked.length; ok('a machine that struggles: at most the file already on its way', n <= 1 && (await widths(p, ['halo', 'titan'])).every(x => x === 1020), n); await p.evaluate(() => kb.fight.host.E.m._kb_scale(1)); ok('when it recovers they come', await all(p, ['halo', 'titan'], 2040)) },
}
for (const f of FIGHTS) parts[f] = async () => {
  const two = f.split('/').slice(0, 2), p = await open('/fight/' + f + '?seed=5'); await live(p); const first = await widths(p, two), gpu = await p.evaluate(() => ({ ...GPU }))
  ok(f + ': starts with 1020', first.length === 12 && first.every(x => x === 1020), first)
  ok('then 2040', await all(p, two, 2040), await widths(p, two)); const after = await p.evaluate(() => ({ ...GPU, log: kb.fight.host.late.log.map(x => x[1]) })); ok('all twelve offered', after.log.length === 12 && after.log.every(x => x === 'offered')); ok('each file once', new Set(p.asked).size === 12 && p.asked.length === 12, p.asked.length); const when = await p.evaluate(() => [...new Set(PHASES)]); ok('asked for only once the fight runs', when.join() === 'fight', when)
  console.log(`      maps on the graphics card: ${(gpu.bytes / 1e6).toFixed(1)} MB at the start, ${(after.bytes / 1e6).toFixed(1)} MB with the full-size ones, at most ${(after.most / 1e6).toFixed(1)} MB in between`)
  await p.waitForTimeout(500); ok('no error', !(await errors(p)).length, await errors(p)); await p.context().close()
}
for (const n of want.length ? want : Object.keys(parts)) { if (!parts[n]) throw Error('parts: ' + Object.keys(parts).join(' ')); try { await parts[n]() } catch (e) { ok(n, false, e.message.slice(0, 300)) } }
await b.close(); console.log(bad ? bad + ' BAD' : 'all good'); process.exit(bad ? 1 : 0)
