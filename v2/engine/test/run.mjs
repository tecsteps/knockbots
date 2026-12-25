// npm-free test run: node test/run.mjs [--out DIR] [--only NAME] [--base URL]
// Needs installed Chrome and a GPU. Every capture fails on a WebGPU validation
// error, console error or missing file. GPU timings are printed as contended:
// other programs may use the GPU, so they rank passes and are not a frame rate.
import { createHash } from 'node:crypto'
import { execSync } from 'node:child_process'
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { join } from 'node:path'
import { open, visit, info } from './lib.mjs'
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d }
const repo = fileURLToPath(new URL('../../..', import.meta.url)), out = arg('out', fileURLToPath(new URL('../build/shots', import.meta.url))), only = arg('only')
mkdirSync(out, { recursive: true })
const s = await open({ base: arg('base') }), report = { captures: {}, timings: {} }
let failed = 0
async function test(name, f) {
  if (only && !name.includes(only)) return
  const t = Date.now()
  try { const note = await f(); console.log(`ok    ${name}${note ? '  ' + note : ''}  (${((Date.now() - t) / 1000).toFixed(1)} s)`) } catch (e) { failed++; console.log(`FAIL  ${name}\n      ${String(e.message || e).replace(/\n/g, '\n      ')}`) }
}
const must = (v, m) => { if (!v) throw Error(m) }
const url = (route, q) => `${s.server.url}/fight/${route}?${new URLSearchParams(q)}`
const sha = (b) => createHash('sha256').update(b).digest('hex')

await test('fight.wasm is the committed file', () => {
  const a = sha(readFileSync(join(repo, 'fight.wasm'))), b = sha(execSync('git show HEAD:fight.wasm', { cwd: repo, maxBuffer: 1 << 26 }))
  must(a === b, `${a} differs from HEAD ${b}`); return a.slice(0, 12)
})

const V1 = 'a50f04f6b82158842f95bc5198aee185a2bcffd1', V2 = join(repo, 'v2/engine/web/gen/fight2.wasm')
await test('version 1 keeps its rules, version 2 has its own', () => {
  const s1 = (f) => createHash('sha1').update(readFileSync(f)).digest('hex'); must(s1(join(repo, 'fight.wasm')) === V1, 'fight.wasm has changed'); must(s1(V2) !== V1, 'fight2.wasm is fight.wasm')
})
// Same inputs in Node and through the engine must give the same 87 words.
const INPUT = [[0, 2], [30, 0], [34, 16], [38, 0], [60, 32], [64, 0], [110, 66], [120, 0], [180, 4], [186, 32], [200, 0], [230, 256], [240, 2], [300, 16], [304, 0], [330, 128], [360, 8], [380, 40], [390, 0], [420, 18], [700, 0]]
await test('engine shows the state fight2.wasm computes', async () => {
  const sim = (await WebAssembly.instantiate(readFileSync(V2))).instance.exports, words = () => new Uint32Array(sim.memory.buffer, sim.state(), 87)
  const { page, errors, context } = await visit(s.browser, url('titan/viper/testbay', { shot: 0, difficulty: 3, seed: 77, input: INPUT.map((x) => x.join(':')).join(',') }), { width: 480, height: 270 })
  must(!errors.length, errors.join('\n')); must(await page.evaluate(() => kb.m._kb_words()) === 87, 'the picture engine knows another number of words')
  sim.reset(3, 4, 2, 77)
  let ticks = 0, delay = 112, prevFreeze = 0
  for (const stop of [200, 330, 520, 800]) {
    await page.evaluate((t) => kb.goto(t), stop)
    const got = await page.evaluate(() => { const p = kb.m._kb_state() >> 2; return [...kb.m.HEAPU32.subarray(p, p + 87)] })
    // The presentation clock holds some ticks back (intro, KO); step until the sim reaches the same tick.
    for (; delay > 1; delay--) ticks++
    let guard = 0
    while (words().join() !== got.join()) {
      if (guard++ > 1000) throw Error(`no matching simulation state for presentation tick ${stop}`)
      const at = ticks++; sim.step(INPUT.reduce((m, [t, k]) => (at >= t ? k : m), 0), -1)
    }
  }
  await context.close(); return 'bitwise at 4 points'
})

const SHOTS = {
  stance: ['volt/ronin', { shot: 140 }], intro: ['halo/titan', { shot: 40 }], close: ['volt/ronin', { shot: 200, input: '0:0,112:2,175:0' }],
  jab: ['volt/ronin', { shot: 196, input: '112:2,185:0,190:16' }], kick: ['echo/frost', { shot: 201, input: '112:2,182:0,186:32' }], throw: ['titan/echo', { shot: 214, input: '112:2,188:0,190:64' }],
  jump: ['viper/onyx', { shot: 150, input: '112:4' }], portrait: ['volt/ronin', { shot: 140 }, 720, 1280], half: ['volt/ronin', { shot: 140, scale: .67 }], hook: ['volt/ronin', { shot: 140, hook: 1 }],
  thrown: ['viper/onyx', { shot: 169, difficulty: 3, seed: 3 }], losses: ['viper/onyx', { shot: 1000, difficulty: 3, seed: 3 }], ko: ['viper/onyx', { shot: 1215, difficulty: 3, seed: 3 }], victory: ['viper/onyx', { shot: 1310, difficulty: 3, seed: 3 }],
}
for (const [name, [who, q, width = 1920, height = 1080]] of Object.entries(SHOTS)) await test('capture ' + name, async () => {
  const png = []
  for (let k = 0; k < (name === 'stance' || name === 'kick' ? 2 : 1); k++) {
    const { page, errors, context } = await visit(s.browser, url(who + '/testbay', { hud: 0, ...q }), { width, height })
    const i = await info(page); errors.push(...(i?.gpuErrors || [])); must(!errors.length && i && !i.errors, errors.join('\n') || 'GPU errors: ' + i?.errors)
    must(i.draws > 20, 'almost nothing was drawn')
    png.push(await page.screenshot({ path: join(out, name + '.png') })); await context.close()
  }
  report.captures[name] = sha(png[0]); if (png[1]) { must(sha(png[0]) === sha(png[1]), 'two runs of the same URL differ'); return 'two runs identical' }
})
for (const view of ['normal', 'color', 'rough', 'metal', 'ao', 'shadow', 'irradiance', 'reflection', 'diffuse', 'specular', 'keymask']) await test('debug view ' + view, async () => {
  const { page, errors, context } = await visit(s.browser, url('volt/ronin/testbay', { shot: 140, view, hud: 0 }), { width: 960, height: 540 })
  must(!errors.length, errors.join('\n')); await page.screenshot({ path: join(out, 'view-' + view + '.png') }); await context.close()
})
for (const tier of ['phone', 'low', 'medium', 'high']) await test('tier ' + tier, async () => {
  const { page, errors, context } = await visit(s.browser, url('volt/ronin/testbay', { shot: 140, tier, hud: 0 }))
  must(!errors.length, errors.join('\n')); await page.screenshot({ path: join(out, 'tier-' + tier + '.png') })
  const r = await page.evaluate(async () => { const m = kb.m; m._kb_timer(1); for (let i = 0; i < 100; i++) { m._kb_draw(1 / 60); await new Promise(requestAnimationFrame) } await new Promise((r) => setTimeout(r, 200)); return kb.info() })
  report.timings[tier] = r; const e = Object.entries(r.passes); await context.close()
  return `${r.width}x${r.height} ${r.draws} draws ${(r.triangles / 1000) | 0}k triangles; contended GPU ms, sum of passes ${e.reduce((a, [, v]) => a + v, 0).toFixed(1)}: ` + e.map(([k, v]) => `${k} ${v.toFixed(2)}`).join(', ')
})
const LIFE = 'volt/titan/neon_heights', lifeArena = JSON.parse(readFileSync(new URL('../assets/manifest.json', import.meta.url), 'utf8')).arenas.neon_heights
if (lifeArena) await test('ambient life: same second, same picture; another second, another picture', async () => {
  const png = []
  for (const life of [20, 20, 26]) { const { page, errors, context } = await visit(s.browser, url(LIFE, { shot: 160, hud: 0, life })); must(!errors.length, errors.join('\n')); png.push(sha(await page.screenshot({ path: join(out, `life-${life}.png`) }))); await context.close() }
  must(png[0] === png[1], 'two runs of the same second differ'); must(png[0] !== png[2], 'nothing moves')
})
if (lifeArena) await test('ambient life: at most three flashes in any second, none when calm', async () => {
  const count = async (calm) => {
    const { page, errors, context } = await visit(s.browser, url(LIFE, { shot: 160, hud: 0, life: 0, calm }), { width: 480, height: 270 }); must(!errors.length, errors.join('\n'))
    const r = await page.evaluate(() => { const m = kb.m, n = []; let k = 0; while (m._kb_life_gain(k, 0) >= 0) k++; const low = Array(k).fill(1), top = Array(k).fill(1), up = Array(k).fill(true), rises = []
      for (let i = 0; i < 60 * 300; i++) { m._kb_life_step(1 / 60); for (let c = 0; c < k; c++) { const g = m._kb_life_gain(c, 1); if (g < 0) continue; if (up[c]) { top[c] = Math.max(top[c], g); if (g < top[c] - .2) { up[c] = false; low[c] = g } } else { low[c] = Math.min(low[c], g); if (g > low[c] + .2) { up[c] = true; top[c] = g; rises.push(i / 60) } } } }
      let worst = 0; for (let a = 0, b = 0; b < rises.length; b++) { while (rises[b] - rises[a] >= 1) a++; worst = Math.max(worst, b - a + 1) } return [rises.length, worst, k] })
    await context.close(); return r }
  const a = await count(0), b = await count(1); must(a[2] > 0, 'no channels'); must(a[1] <= 3, `${a[1]} flashes in one second`); must(b[0] === 0 || b[1] <= 3, `calm: ${b[1]}`); return `300 s: ${a[0]} rises, at most ${a[1]} in a second; calm: ${b[0]}`
})
await test('real time: the clock runs', async () => {
  const { page, errors, context } = await visit(s.browser, url('titan/echo/testbay', { difficulty: 3, seed: 5 }), { width: 960, height: 540 })
  const at = () => page.evaluate(() => kb.m._kb_clock(3)); const a = await at(); await page.waitForTimeout(3000); await page.keyboard.down('KeyD'); await page.waitForTimeout(400); await page.keyboard.up('KeyD'); const b = await at()
  must(b > a + 60, `clock moved ${b - a} ticks in 3.4 s`); must(!errors.length, errors.join('\n')); await context.close(); return `${b - a} ticks in 3.4 s`
})
await test('dynamic resolution follows the frame time', async () => {   // a fake clock, so the load of this machine does not matter
  const { page, errors, context } = await visit(s.browser, url('volt/ronin/testbay', { difficulty: 1, seed: 5 }), { width: 1280, height: 720,
    init: () => { window.__step = 16; let t = 1000, real = 0; const f = window.requestAnimationFrame.bind(window); window.requestAnimationFrame = (cb) => f((now) => { if (now !== real) { real = now; t += window.__step } cb(t) }) } })
  const scale = () => page.evaluate(() => kb.info().scale), wait = (want) => page.waitForFunction((w) => (w < 1 ? kb.info().scale < w : kb.info().scale >= w), want, { timeout: 90000 })
  await page.evaluate(() => { __step = 30 }); await wait(.65); const low = await scale(); await page.screenshot({ path: join(out, 'scaled.png') })
  await page.evaluate(() => { __step = 16 }); await wait(1); const high = await scale()
  must(!errors.length, errors.join('\n')); await context.close(); return `30 ms frames: scale ${low.toFixed(1)}; 16 ms frames: back to ${high.toFixed(1)}`
})
await test('device loss: the match goes on', async () => {
  const { page, errors, context } = await visit(s.browser, url('volt/ronin/testbay', { difficulty: 1, seed: 5 }), { width: 960, height: 540 })
  await page.waitForFunction(() => kb.state()[0] < 5400, null, { timeout: 30000 }); const before = await page.evaluate(() => kb.state()[0])   // the round clock runs: the intro is over
  await page.evaluate(() => { document.documentElement.dataset.state = 'waiting'; kb.m._kb_lose() })
  await page.waitForFunction(() => document.documentElement.dataset.state === 'ready', null, { timeout: 60000 })
  await page.waitForFunction((b) => kb.state()[0] < b, before, { timeout: 15000 }).catch(() => {}); const after = await page.evaluate(() => kb.state()[0]); await page.screenshot({ path: join(out, 'after-loss.png') })
  must(after < before && after > before - 60 * 30, `timer ${before} -> ${after}`); must(!errors.length, errors.join('\n')); await context.close(); return `round timer ${before} -> ${after}`
})
await test('no WebGPU: clear message', async () => {
  const { page, context } = await visit(s.browser, url('volt/ronin/testbay', {}), { width: 960, height: 540, init: () => Object.defineProperty(Navigator.prototype, 'gpu', { get: () => undefined }) })
  const t = await page.evaluate(() => document.documentElement.dataset.state + ' ' + document.querySelector('#panel').innerText); await page.screenshot({ path: join(out, 'no-webgpu.png') })
  must(/^unsupported/.test(t) && /WebGPU/.test(t), t); await context.close()
})
await test('no adapter: clear message', async () => {
  const { page, context } = await visit(s.browser, url('volt/ronin/testbay', {}), { width: 960, height: 540, init: () => { GPU.prototype.requestAdapter = async () => null } })
  const t = await page.evaluate(() => document.documentElement.dataset.state); must(t === 'unsupported', t); await context.close()
})
writeFileSync(join(out, 'report.json'), JSON.stringify(report, null, 1))
await s.close(); console.log(failed ? `${failed} failed` : 'all passed', out); process.exit(failed ? 1 : 0)
