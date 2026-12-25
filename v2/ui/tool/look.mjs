// node tool/look.mjs '[{"url":"/","vp":[1920,1080],"out":"a.png","wait":900,"until":"js","eval":"js","keys":["Enter",300]}]'   one page, many pictures, fights included. TOUCH=1 for a phone
import { createRequire } from 'module'; import { serve } from './serve.mjs'
const pw = (await import('../../tools/playwright.mjs')).default, jobs = JSON.parse(process.argv[2]), { url } = await serve(0), T = +(process.env.T || 110)
setTimeout(() => { console.log('TIMEOUT'); process.exit(2) }, T * 1000).unref()
const b = await pw.chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=metal', '--enable-unsafe-webgpu', '--hide-scrollbars'] })
const c = await b.newContext({ viewport: { width: 1920, height: 1080 }, hasTouch: !!process.env.TOUCH, isMobile: !!process.env.TOUCH, deviceScaleFactor: +(process.env.DPR || 1) }), p = await c.newPage(), t0 = Date.now(); p.on('console', m => /error|warn/.test(m.type()) && console.log(m.type(), m.text().slice(0, 300))); p.on('pageerror', e => console.log('ERR', e.stack.slice(0, 700)))
let first = true; for (const j of jobs) {
  if (j.vp) await p.setViewportSize({ width: j.vp[0], height: j.vp[1] }); if (j.url) { if (first || j.load) await p.goto(url + j.url); else await p.evaluate(u => kb.go(u), j.url); await p.waitForFunction('window.kb&&kb.ready', null, { timeout: 90e3 }); first = false }
  for (const k of j.keys || []) typeof k === 'number' ? await p.waitForTimeout(k) : await p.keyboard.press(k)
  if (j.until) await p.waitForFunction(j.until, null, { timeout: 60e3, polling: 50 }).catch(e => console.log('NOT', j.until)); await p.waitForTimeout(j.wait ?? 900); if (j.eval) console.log(j.out || '', JSON.stringify(await p.evaluate(j.eval)))
  if (j.out) await p.screenshot({ path: j.out }); console.log(((Date.now() - t0) / 1000).toFixed(1), j.url || '', await p.evaluate(() => location.pathname + location.search + ' ' + (document.body.dataset.phase || '-')))
}
await b.close(); process.exit(0)
