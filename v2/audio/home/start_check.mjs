#!/usr/bin/env node
// When does the page sound? In a browser that allows it: at once, without a click. Otherwise: with the first press (mouse, finger, key), the reaction and the music together. The page watches itself and prints, because every question of a test tool counts as a permission.
//   URL=... node start_check.mjs [free|click|key|menu|touch|practice|settings ...]
import { createRequire } from 'node:module'
const pw = (await import('../../tools/playwright.mjs')).default, url = process.env.URL; let bad = 0
const watch = () => { // every AudioContext of the page is measured at its end
  const t0 = performance.now(), say = (...a) => console.log('SOUND', Math.round(performance.now() - t0), ...a), N = AudioNode.prototype.connect, L = []; window.PRESS = null
  AudioNode.prototype.connect = function (to, ...a) { if (to === this.context.destination && !(this.context instanceof OfflineAudioContext)) { let e = L.find(e => e.c === this.context); if (!e) { const an = N.call.bind ? this.context.createAnalyser() : 0; an.fftSize = 2048; L.push(e = { c: this.context, an, id: L.length }) } N.call(this, e.an) } return N.call(this, to, ...a) }
  for (const n of ['pointerdown', 'keydown', 'touchstart']) addEventListener(n, () => { if (window.PRESS == null) { window.PRESS = performance.now(); say('press', n, 'awake', window.kb?.awake, window.kb?.sound) } }, true)
  addEventListener('kb-awake', () => say('awake')); addEventListener('kb-sound', e => say('sound is', e.detail)); addEventListener('kb-wake', () => say('wake')); const f = new Float32Array(2048)
  setInterval(() => { for (const e of L) if (!e.heard) { e.an.getFloatTimeDomainData(f); if (f.some(v => Math.abs(v) > .004)) { e.heard = true; say('heard context', e.id, window.PRESS == null ? 'without a press' : Math.round(performance.now() - window.PRESS) + ' ms after the press') } } }, 5)
  const r = setInterval(() => { const h = window.kb?.home, s = window.kb?.homeSound; if (/practice|moves/.test(location.pathname) ? window.kb?.room : h?.body?.eyeAt && s?.moves && s.music.m && kb.voice) { clearInterval(r); setTimeout(() => { let e = [5, 5]; try { const q = h.screen(h.body.eyeAt); e = [q[0], q[1] - q[2] * .12] } catch {} say('ready', ...e.map(Math.round)) }, 900) } }, 50)
  setTimeout(() => say('state awake', window.kb?.awake, window.kb?.sound, 'music', window.kb?.homeSound?.music.state?.part ?? '-', 'clips', (window.kb?.homeSound?.desk.log || []).slice(0, 6).map(l => l.id).join()), 14000)
}
for (const how of process.argv.slice(2).length ? process.argv.slice(2) : ['free', 'click', 'key', 'menu', 'touch']) {
  const free = /free/.test(how), touch = how === 'touch', b = await pw.chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=metal', '--mute-audio', '--autoplay-policy=' + (free ? 'no-user-gesture-required' : 'document-user-activation-required')] }), p = await (await b.newContext({ viewport: { width: 1280, height: 720 }, hasTouch: touch })).newPage(), said = []; let go; const ready = new Promise(r => { go = r }); console.log('== ' + how)
  p.on('pageerror', e => { bad++; console.log('  FAIL ' + e.message.slice(0, 200)) }); p.on('console', m => { const t = m.text(); if (t.startsWith('SOUND')) { said.push(t); console.log('  ' + t.slice(6)); if (/ ready /.test(t)) go(t.split(' ready ')[1].split(' ').map(Number)) } })
  await p.addInitScript(watch); await p.goto(url + (/practice/.test(how) ? '/practice' : /settings/.test(how) ? '/settings/sound' : '/')); const [x, y] = await Promise.race([ready, new Promise(r => setTimeout(r, 30e3, [5, 5]))])
  if (!free) { await new Promise(r => setTimeout(r, 1500)); if (how === 'key') await p.keyboard.press('ArrowRight'); else if (how === 'menu') await p.mouse.click(5, 5); else if (touch) await p.touchscreen.tap(x, y); else await p.mouse.click(x, y) }
  while (!said.some(s => / state /.test(s))) await new Promise(r => setTimeout(r, 200)); await b.close()
  const end = said.find(s => / state /.test(s)), heard = said.filter(s => /heard/.test(s)); if (!/awake true runs/.test(end)) { bad++; console.log('  FAIL not awake') } if (!heard.length) { bad++; console.log('  FAIL nothing is heard') } if (!free && heard.some(s => /without/.test(s))) { bad++; console.log('  FAIL sounds before the press') }
}
console.log(bad ? bad + ' faults' : 'ok'); process.exit(bad ? 1 : 0)
