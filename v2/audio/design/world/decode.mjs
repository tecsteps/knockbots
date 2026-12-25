#!/usr/bin/env node
// Decodes every clip of dist/ with the runtime's own loader and compares length and peak with content.json; builds every loop.
//   node decode.mjs [dist] [chrome firefox webkit]      (KB_PLAYWRIGHT chooses the Playwright, PLAYWRIGHT_BROWSERS_PATH its browsers)
import { resolve } from 'node:path'
import { launch, open, serve } from '../../test/browser.mjs'
const a = process.argv.slice(2), kinds = a.filter((v) => ['chrome', 'firefox', 'webkit'].includes(v)), pack = resolve(a.find((v) => !kinds.includes(v)) || 'dist')
for (const kind of kinds.length ? kinds : ['chrome']) {
  const server = await serve({ pack }), browser = await launch(kind), { page, errors } = await open(browser, server.url)
  const r = await page.evaluate(async () => {
    const { Bank } = await import('/runtime/bank.js'), c = await (await fetch('/pack/content.json')).json(), b = new Bank('/pack/', c), codec = await b.probe(), bad = []; let n = 0, loops = 0
    for (const p of Object.keys(c.packs)) { await b.load(p); for (const [id, i] of Object.entries(c.clips)) if (i.pack === p) {
      const k = b.clip(id); if (!k) { bad.push(id + ': not decoded'); continue } n++; let top = 0; for (let ch = 0; ch < k.buffer.numberOfChannels; ch++) for (const v of k.buffer.getChannelData(ch)) if (Math.abs(v) > top) top = Math.abs(v)
      const db = 20 * Math.log10(top + 1e-9) - i.peak, short = i.duration + b.lead - k.buffer.duration; if (short > 0.005 || Math.abs(db) > 3) bad.push(`${id}: ${(short * 1000).toFixed(0)} ms short, peak ${db.toFixed(1)} dB off`) } }
    for (const ar of Object.values(c.arenas)) for (const l of ar.loops || []) if (l.clip && l.mode !== 'grain') { const o = b.loop(l.clip, l.xfade), d = o.getChannelData(0), s = Math.abs(d[0] - d[d.length - 1]); let m = 0; for (let i = 1; i < d.length; i++) m = Math.max(m, Math.abs(d[i] - d[i - 1])); loops++; if (s > m) bad.push(`${l.clip}: step at the seam`) }
    return { codec, lead: b.lead * 1000, n, loops, bad }
  })
  console.log(`${kind} ${browser.version()}: ${r.codec}, ${r.n} clips, ${r.loops} loops, decoder lead ${r.lead.toFixed(2)} ms, ${r.bad.length} problems`, ...r.bad.slice(0, 12), ...errors); if (r.bad.length || errors.length) process.exitCode = 1
  await browser.close(); server.close()
}
