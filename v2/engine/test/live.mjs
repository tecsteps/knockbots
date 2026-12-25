// The real game, real clock: node test/live.mjs OUTDIR url seconds count     also checks that a pause stops the ambient clock
import { mkdirSync } from 'node:fs'
import { open, visit } from './lib.mjs'
const [dir, url, sec = 2, count = 4] = process.argv.slice(2); mkdirSync(dir, { recursive: true })
const s = await open({ base: /^http/.test(url) ? new URL(url).origin : undefined }), { page, errors } = await visit(s.browser, /^http/.test(url) ? url : s.server.url + url, {})
const t = () => page.evaluate(() => [kb.m._kb_life_time(), performance.now() / 1000])
for (let i = 0; i < count; i++) { await page.screenshot({ path: `${dir}/${i}.png` }); const a = await t(); await page.waitForTimeout(sec * 1000); const b = await t(); console.log(`ambient ${(b[0] - a[0]).toFixed(2)} s in ${(b[1] - a[1]).toFixed(2)} s`) }
console.log(JSON.stringify(await page.evaluate(() => kb.info())).slice(0, 900))
await page.keyboard.press('Escape'); await page.waitForTimeout(400); const a = await t(); await page.waitForTimeout(1200); const b = await t(); console.log('paused: ambient', (b[0] - a[0]).toFixed(3), 's')
for (const e of new Set(errors)) console.log('ERROR ' + e); await s.close(); process.exit(errors.length ? 1 : 0)
