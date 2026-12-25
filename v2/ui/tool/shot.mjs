// node tool/shot.mjs '[{"url":"/","vp":[1920,1080],"out":"shots/a.png","wait":1500,"eval":"..."}]'   one browser page, many pictures
import { createRequire } from 'module'; import { serve } from './serve.mjs'
const pw = (await import('../../tools/playwright.mjs')).default
const jobs = JSON.parse(process.argv[2]), { s, url } = await serve(0); setTimeout(() => { console.log('TIMEOUT'); process.exit(2) }, +(process.env.T || 100) * 1000).unref()
const b = await pw.chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=metal', '--hide-scrollbars'] })
const ctx = await b.newContext({ viewport: { width: 1920, height: 1080 }, hasTouch: !!process.env.TOUCH, reducedMotion: process.env.CALM ? 'reduce' : 'no-preference' }), p = await ctx.newPage()
p.on('console', m => /error|warn/.test(m.type()) && console.log(m.text().slice(0, 400), m.location().url)); p.on('pageerror', e => console.log('ERR', e.stack.slice(0, 600)))
let t = Date.now(), first = true
for (const j of jobs) {
  if (j.vp) await p.setViewportSize({ width: j.vp[0], height: j.vp[1] })
  if (j.url) { if (first || j.load) { await p.goto(url + j.url); await p.waitForFunction('window.kb && kb.ready', null, { timeout: 60000 }); if (first) console.log('ready', Date.now() - t, 'ms'); first = false } else await p.evaluate(u => kb.go(u), j.url) }
  for (const k of j.keys || []) { if (typeof k === 'number') await p.waitForTimeout(k); else if (k[0] === '+') await p.keyboard.down(k.slice(1)); else if (k[0] === '-') await p.keyboard.up(k.slice(1)); else await p.keyboard.press(k) }
  await p.waitForTimeout(j.wait ?? 1400); if (j.eval) console.log(j.out || '', JSON.stringify(await p.evaluate(j.eval)))
  if (j.out) await p.screenshot({ path: j.out })
}
console.log('done', Date.now() - t, 'ms'); await b.close(); s.close(); process.exit(0)
