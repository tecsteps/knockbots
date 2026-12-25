// Frame sequence of a scripted fight, one tick at a time as in play, tiled into one picture.
//   node src/fx/test/seq.mjs OUT.png volt/ronin/testbay input=112:2,145:0,150:256 from=150 to=190 step=4 [crop=1200x760+360+180] [cols=4] [scale=.5] [difficulty= seed= tier= cam= off=]
// Prints every event with its tick, so a sequence can be aimed at a contact.
import { execFileSync } from 'node:child_process'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { open, visit, info } from '../../../test/lib.mjs'
const [out, ...rest] = process.argv.slice(2), route = rest.find((a) => !a.includes('=')) || 'volt/ronin/testbay'
const o = Object.fromEntries(rest.filter((a) => a.includes('=')).map((a) => [a.slice(0, a.indexOf('=')), a.slice(a.indexOf('=') + 1)]))
const own = { from: 0, to: 0, step: 1, crop: '', cols: 4, scale: .5, size: '1920x1080', warm: 60, fx: '' }; for (const k in own) if (k in o) { own[k] = o[k]; delete o[k] }
const [width, height] = own.size.split('x').map(Number), from = Number(own.from), to = Number(own.to || own.from), step = Number(own.step)
const s = await open(), q = new URLSearchParams({ hud: 0, ...o, shot: Math.max(0, from - Number(own.warm)) })
const { page, errors } = await visit(s.browser, `${s.server.url}/fight/${route}?${q}`, { width, height })
if (own.fx) await page.evaluate((v) => kb.m._kb_fx_options(...v.split(',').map(Number)), own.fx)
const dir = mkdtempSync(join(tmpdir(), 'fxseq-')), files = [], names = ['hit', 'blocked', 'clash', 'slam', 'land', 'jump', 'start', 'part lost', 'ko', 'winner']
await page.evaluate((names) => { window.__ev = []; kb.hooks.event = (...a) => __ev.push([names[a[0]], ...a.slice(1).map((x) => +x.toFixed(2))]) }, names)
let peak = [0, 0, 0]
for (let t = Math.max(0, from - Number(own.warm)) + 1; t <= to; t++) {
  const shoot = t >= from && (t - from) % step === 0
  const r = await page.evaluate(async (t) => { await kb.goto(t); const e = __ev; __ev = []; return { e, n: [0, 1, 2].map((i) => kb.m._kb_fx_count(i)) } }, t)
  for (const e of r.e) console.log(`tick ${t}: ${e.join(' ')}`)
  peak = peak.map((v, i) => Math.max(v, r.n[i]))
  if (!shoot) continue
  const f = join(dir, String(t).padStart(5, '0') + '.png'); await page.screenshot({ path: f }); files.push([f, t])
}
const i = await info(page); errors.push(...(i?.gpuErrors || [])); console.log(`peak: ${peak[0]} particles, ${peak[1]} draws, ${peak[2]} bursts; GPU errors ${i.errors}`)
for (const e of [...new Set(errors)].slice(0, 6)) console.log('ERROR ' + e.slice(0, 700))
for (const [f, t] of files) execFileSync('magick', [f, ...(own.crop ? ['-crop', own.crop, '+repage'] : []), '-resize', Number(own.scale) * 100 + '%', '-fill', 'white', '-undercolor', '#0008', '-pointsize', '16', '-gravity', 'NorthWest', '-annotate', '+4+4', String(t), f])
execFileSync('magick', ['montage', ...files.map((x) => x[0]), '-tile', own.cols + 'x', '-geometry', '+3+3', '-background', '#111', out]); rmSync(dir, { recursive: true })
await Promise.race([s.close(), new Promise((r) => setTimeout(r, 8000))]); process.exit(errors.length ? 1 : 0)
