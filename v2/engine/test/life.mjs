// The arena over time, fight standing still: node test/life.mjs OUTDIR route from=0 step=1 count=20 [crop=x,y,w,h] [fail=channel:at:dark] [query ...]
// Writes 000.png, 001.png ... Every picture is drawn after a 1/60 s step, so motion vectors are the real ones.
import { mkdirSync } from 'node:fs'
import { open, visit } from './lib.mjs'
const [dir, route, ...rest] = process.argv.slice(2), q = new URLSearchParams(rest.join('&')), take = (k, d) => { const v = q.get(k) ?? d; q.delete(k); return v }
const from = Number(take('from', 0)), step = Number(take('step', 1)), count = Number(take('count', 20)), crop = take('crop', ''), fail = take('fail', ''), [width, height] = take('size', '1920x1080').split('x').map(Number)
if (!q.has('shot')) q.set('shot', '112'); if (!q.has('hud')) q.set('hud', '0'); q.set('life', String(from))
mkdirSync(dir, { recursive: true }); const s = await open(), { page, errors } = await visit(s.browser, `${s.server.url}/fight/${route}?${q}`, { width, height })
const [name, at, dark] = fail.split(':'); let failed = !fail
for (let i = 0; i < count; i++) {
  if (!failed && from + i * step >= Number(at)) { failed = true; await page.evaluate(([n, d]) => { const c = new TextEncoder().encode(n + '\0'), m = kb.m, p = m._malloc(c.length); m.HEAPU8.set(c, p); m._kb_life_fail(p, d); m._free(p) }, [name, Number(dark || 3)]) }
  await page.evaluate(async (dt) => { const m = kb.m; let t = dt - 1 / 60; if (i0()) t = 0; while (t > 1e-6) { const h = Math.min(t, .2); m._kb_life_step(h); t -= h } m._kb_draw(1 / 60); m._kb_life_step(1 / 60); m._kb_draw(1 / 60); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))); function i0() { const f = !window.__n; window.__n = 1; return f } }, step)
  const [x, y, w, h] = crop ? crop.split(',').map(Number) : [0, 0, width, height]
  await page.screenshot({ path: `${dir}/${String(i).padStart(3, '0')}.png`, clip: { x, y, width: w, height: h } })
}
console.log(JSON.stringify(await page.evaluate(() => (window.kbLife || []).filter((e) => e[1] !== 'signal').slice(-60)))); for (const e of new Set(errors)) console.log('ERROR ' + e)
await s.close(); process.exit(errors.length ? 1 : 0)
