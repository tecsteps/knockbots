// The hint after he is awake (alive/nudge.js), as a new visitor meets it: wake him, the label comes, stays while he moves, goes with the first touch, never comes back.
// node tool/nudgecheck.mjs [folder for pictures]
import { serve } from './serve.mjs'
const pw = (await import('../../tools/playwright.mjs')).default, { s, url } = await serve(0), out = process.argv[2]; setTimeout(() => { console.log('TIMEOUT'); process.exit(2) }, 100e3).unref()
const b = await pw.chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=metal', '--hide-scrollbars'] }); let bad = 0; const say = (n, ok, x = '') => { if (!ok) bad++; console.log(ok ? 'ok  ' : 'FAIL', n, typeof x === 'string' ? x : JSON.stringify(x)) }
const SIZES = [['desktop', 1440, 900, 0], ['small window', 1000, 640, 0], ['phone', 390, 844, 1], ['phone across', 844, 390, 1]]
await Promise.all(SIZES.map(async ([name, width, height, touch]) => {
  const c = await b.newContext({ viewport: { width, height }, hasTouch: !!touch, isMobile: !!touch, deviceScaleFactor: touch ? 2 : 1 }), p = await c.newPage(), pic = n => out && p.screenshot({ path: `${out}/${name.replace(' ', '-')}-${n}.png` }), hit = (x, y) => touch ? p.touchscreen.tap(x, y) : p.mouse.click(x, y)
  p.on('pageerror', e => say(name + ': page error', false, e.message)); await p.goto(url + '/'); await p.waitForFunction('window.kb&&kb.ready', null, { timeout: 60e3 }); await p.waitForTimeout(1500)
  const look = () => p.evaluate(() => { const e = document.querySelector('#nudge b'), r = e?.getBoundingClientRect(), bar = kb.home.l.bar; return { state: kb.home.power.state, text: e?.textContent || '', in: !!r && r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= bar + 1, r: r && [r.x, r.y, r.width, r.height].map(Math.round) } })
  const body = () => p.evaluate(() => kb.home.screen(kb.home.rig.at('spine_03')).slice(0, 2)), wake = async () => { const [x, y] = await body(); await hit(x, y - 20) }
  let q = await look(); const slept = q.state === 'asleep'; say(name + ': no hint while he sleeps', !slept || !q.text, q); if (slept) await wake(); await p.waitForFunction(() => document.querySelector('#nudge b'), null, { timeout: 15e3 }).catch(() => {}); await p.waitForTimeout(500)
  q = await look(); say(name + ': the hint comes after the waking click', slept && q.text === `Go on, ${touch ? 'tap' : 'click'} him` && q.in, q); await pic('hint')
  let out_ = 0, n = 0; for (let i = 0; i < 24; i++) { await p.waitForTimeout(400); q = await look(); if (q.text) { n++; if (!q.in) out_++ } } say(name + ': it stays, and stays in the picture', n > 8 && !out_, { seen: n, of: 24, outside: out_ }); await pic('later')
  await p.waitForFunction(() => document.querySelector('#nudge b') && kb.home.nudge.box, null, { timeout: 30e3 }); await p.evaluate(() => { kb.log = []; kb.listeners.add((n, d) => kb.log.push(n)) })
  if (name === 'desktop' || name === 'phone') { const [x, y, w, h] = (await look()).r; await hit(x + w / 2, y + h / 2) } else { const [x, y] = await body(); await hit(x, y - 30) }
  await p.waitForTimeout(700); q = await look(); const log = await p.evaluate(() => kb.log); say(name + ': the first click on ' + (name === 'desktop' || name === 'phone' ? 'the label' : 'him') + ' reaches him, and the hint goes', !q.text && log.some(l => /shove|touch|power|answer/.test(l)), { log: log.slice(0, 5) })
  await p.waitForTimeout(3500); q = await look(); await p.evaluate(() => { kb.go('/settings/sound') }); await p.waitForTimeout(500); await p.evaluate(() => { kb.go('/') }); await p.waitForTimeout(3000); const z = await look(); say(name + ': it does not come back', !q.text && !z.text); await c.close()
})).catch(e => say('run', false, e.message))
await b.close(); s.close?.(); console.log(bad ? bad + ' FAILED' : 'all fine'); process.exit(bad ? 1 : 0)
