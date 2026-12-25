#!/usr/bin/env node
// node browsers.mjs --content <dir packed with --mp3> [chrome firefox webkit]
// Graph checks and a real-time fight with gesture, pause, tab hide and device loss. Output is muted.
import { readFileSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { launch, open, serve } from './browser.mjs'
const a = process.argv.slice(2), pack = a[a.indexOf('--content') + 1], kinds = a.filter((v) => ['chrome', 'firefox', 'webkit'].includes(v)), fight = JSON.parse(readFileSync(fileURLToPath(new URL('fights/brawl.json', import.meta.url))))
let bad = 0; const check = (ok, text) => { console.log((ok ? '  ok    ' : '  FAIL  ') + text); if (!ok) bad++ }, sleep = (ms) => new Promise((y) => setTimeout(y, ms))
for (const kind of kinds.length ? kinds : ['chrome']) {
  const server = await serve({ pack }), browser = await launch(kind); console.log(`${kind} ${browser.version()}`)
  try {
    const { page, errors } = await open(browser, server.url), g = await page.evaluate(() => window.graph())
    for (const c of ['opus', 'mp3']) if (g[c]) check(typeof g[c] === 'object' && Math.abs(g[c].onsetErrorMs) < 1.5, `${c}: ${typeof g[c] === 'string' ? g[c] : `decoder shifts by ${g[c].decoderLeadMs.toFixed(2)} ms, onset error after correction ${g[c].onsetErrorMs.toFixed(2)} ms, length ${g[c].lengthErrorMs.toFixed(1)} ms`}`)
    for (const [id, l] of Object.entries(g.loops)) check(l.seamStep <= 1 && Math.abs(l.levelInFadeDb) < 1.5, `loop ${id}: step at the seam ${l.seamStep} of the largest inside, level ${l.levelInFadeDb} dB`)
    for (const k of ['limiter', 'fallback']) check(g[k].samplePeakDb <= -1.2, `14 dB overload through ${g[k].kind}: ${g[k].samplePeakDb} dBFS`)
    const t = spawnSync('ffmpeg', ['-hide_banner', '-nostats', '-f', 's16le', '-ar', '48000', '-ac', '1', '-i', '-', '-af', 'ebur128=peak=true', '-f', 'null', '-'], { input: Buffer.from(Int16Array.from(g.limited).buffer) }).stderr.toString(), tp = +/Peak:\s+(-?[\d.]+)/.exec(t.slice(t.lastIndexOf('Summary')))?.[1]
    check(tp <= -1, `true peak after the worklet: ${tp} dBTP`)
    check(g.duck.largestStep < 0.02 && g.duck.at0_29 < -11 && g.duck.at0_37 < -16 && g.duck.at1_1 > -1, 'overlapping ducks: ' + JSON.stringify(g.duck))

    console.log(`  info  rendering cost with 40 filtered voices, % of one core on this (busy) machine: ${JSON.stringify(g.cost)}`)

    await page.evaluate((f) => window.live({ fight: f }), fight); await sleep(400)
    check(await page.evaluate(() => !window.audio.ctx), 'no AudioContext before a gesture')
    await page.click('#go'); await sleep(4500); let s = await page.evaluate(() => window.audio.stats())
    check(s.state === 'running' && s.played > 0 && s.loops > 2 && s.rebuilt === 0, `running after a click: ${s.played} voices, ${s.loops} loops, ${s.limiter}, ${s.rate} Hz, reported latency ${s.latencyMs?.toFixed(1)} ms, grain gaps ${s.starved}`)
    await page.evaluate(() => { window.hold = true; window.audio.pause(true) }); await sleep(500); s = await page.evaluate(() => { const before = window.audio.voices.stats.played; window.audio.ui('confirm'); return { ...window.audio.stats(), ui: window.audio.voices.stats.played - before } }); check(s.loops === 0 && s.ui > 0, 'pause: machines stopped, menu sound still plays')
    await page.evaluate(() => { window.hold = false; window.audio.pause(false) }); await sleep(700); s = await page.evaluate(() => window.audio.stats()); check(s.loops > 2, 'resume: machines run again')
    const hid = await page.evaluate(async () => { const a = window.audio, set = (v) => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => v }); document.dispatchEvent(new Event('visibilitychange')) }, wait = (ms) => new Promise((y) => setTimeout(y, ms)); set(true); await wait(300); const n = a.voices.stats.played, state = a.ctx.state; await wait(1200); const during = a.voices.stats.played - n; set(false); await wait(120); const burst = a.voices.stats.played - n; await wait(500); return { state, during, burst, after: a.ctx.state } })
    check(hid.state !== 'running' && hid.during === 0 && hid.burst < 12 && hid.after === 'running', 'hidden tab: ' + JSON.stringify(hid))
    s = await page.evaluate(async () => { const a = window.audio; await a.ctx.close(); await a.rebuild(); await new Promise((y) => setTimeout(y, 900)); const n = a.voices.stats.played; await new Promise((y) => setTimeout(y, 1800)); return { ...a.stats(), more: a.voices.stats.played - n } })
    check(s.state === 'running' && s.loops > 2 && s.rebuilt === 1, `new context after a lost one: ${s.state}, ${s.loops} loops, ${s.more} voices after it`)
    if (kind === 'chrome') { const p = await page.evaluate(() => { const q = window.audio.ctx.playbackStats; return q ? { underrunEvents: q.underrunEvents ?? q.fallbackFramesEvents, underrunDuration: q.underrunDuration ?? q.fallbackFramesDuration, total: q.totalDuration ?? q.totalFramesDuration, averageLatency: q.averageLatency } : null }); console.log('  info  playbackStats ' + JSON.stringify(p)) }
    check(!errors.length, 'no page errors' + (errors.length ? ': ' + errors.slice(0, 3).join(' | ') : ''))
  } catch (e) { check(false, String(e.message).slice(0, 600)) } finally { await browser.close(); server.close() }
}
console.log(bad ? bad + ' FAILED' : 'ALL OK'); process.exitCode = bad ? 1 : 0
