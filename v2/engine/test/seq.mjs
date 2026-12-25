// node test/seq.mjs OUTDIR "volt/brass/neon_heights?input=112:16" 112,120,130 [1280x720]     several moments of one deterministic fight, one browser. "ko", "ko+40": counted from the knockout
import { mkdirSync } from 'node:fs'
import { open, visit } from './lib.mjs'
const [dir, path, times, size = '1280x720'] = process.argv.slice(2), [width, height] = size.split('x').map(Number); mkdirSync(dir, { recursive: true })
const s = await open(), { page, errors } = await visit(s.browser, `${s.server.url}/fight/${path}${path.includes('?') ? '&' : '?'}shot=100&hud=0`, { width, height })
await page.addStyleTag({ content: '#panel,#hud{display:none!important}' }); const over = () => page.evaluate(() => kb.m.HEAPF32[kb.m._kb_state() / 4 + 2])
let ko = 0, n = 0; const out = []
for (const w of times.split(',')) {
  let t = Number(w); if (w.startsWith('ko')) { if (!ko) for (t = 200; t < 7000 && !ko; t += 10) { await page.evaluate((k) => kb.goto(k), t); if (await over()) ko = t } t = ko + Number(w.slice(3) || 0) }
  await page.evaluate((k) => kb.goto(k), t); await page.screenshot({ path: `${dir}/${String(n++).padStart(2, '0')}.png` }); out.push(t)
}
console.log('ticks', out.join(' '), 'gpu errors', await page.evaluate(() => kb.m._kb_errors())); for (const e of new Set(errors)) console.log('ERROR ' + e); await s.close(); process.exit(errors.length ? 1 : 0)
