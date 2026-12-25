// Motion blur of a blow, one picture per tick: node test/blur.mjs OUTDIR route input=176:16 from=178 count=12 crop=x,y,w,h
import { mkdirSync } from 'node:fs'
import { open, visit } from './lib.mjs'
const [dir, route, ...rest] = process.argv.slice(2), q = new URLSearchParams(rest.join('&')), take = (k, d) => { const v = q.get(k) ?? d; q.delete(k); return v }
const from = Number(take('from', 178)), count = Number(take('count', 12)), crop = take('crop', '560,300,900,640').split(',').map(Number), script = take('input', '').split(',').filter(Boolean).map((s) => s.split(':').map(Number))
mkdirSync(dir, { recursive: true }); const s = await open(), { page, errors } = await visit(s.browser, `${s.server.url}/fight/${route}?shot=0&hud=0&${q}`)
await page.evaluate(([n, script]) => { window.__t = 0; window.__step = () => { kb.m._kb_advance(1, script.reduce((m, [at, k]) => (__t >= at ? k : m), 0)); __t++ }; while (__t < n) __step(); kb.m._kb_draw(1 / 60) }, [from, script])
for (let i = 0; i < count; i++) {
  await page.evaluate(async () => { __step(); kb.m._kb_draw(1 / 60); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))) })
  await page.screenshot({ path: `${dir}/${String(i).padStart(3, '0')}.png`, clip: { x: crop[0], y: crop[1], width: crop[2], height: crop[3] } })
}
for (const e of new Set(errors)) console.log('ERROR ' + e); await s.close(); process.exit(errors.length ? 1 : 0)
