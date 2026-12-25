#!/usr/bin/env node
// Renders whole fights: v2 through the shipped runtime and mix/dist, v1 through the untouched audio.js.
//   node render.mjs OUT [neon_heights ...] [--v1] [--stems] [--dry] [--seed n] [--fps 60] [--dist dir]
// OUT/<fight>.wav is the mix; --stems adds <fight>.<bus>.wav, --dry adds <fight>.impacts-dry.wav for onsets, --v1 adds <fight>.v1.wav.
// Fights are mix/fights/*.json, or --fights dir. <fight>.log.json holds every event and voice with its time.
import { execFileSync } from 'node:child_process'
import { mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { launch, open, serve } from '../../test/browser.mjs'
const me = fileURLToPath(new URL('..', import.meta.url)), a = process.argv.slice(2), take = (k, d) => { const i = a.indexOf(k); return i < 0 ? d : a.splice(i, 2)[1] }, flag = (k) => { const i = a.indexOf(k); return i >= 0 && !!a.splice(i, 1) }
const seed = +take('--seed', 1), fps = +take('--fps', 60), pack = resolve(take('--dist', join(me, 'dist'))), only = take('--only-stems'), from = resolve(take('--fights', join(me, 'fights'))), v1 = flag('--v1'), v1only = flag('--v1-only'), stems = flag('--stems'), dry = flag('--dry'), [out, ...names] = [resolve(a[0]), ...a.slice(1)]
mkdirSync(out, { recursive: true }); const fights = names.length ? names : readdirSync(from).filter((f) => f.endsWith('.json')).map((f) => f.slice(0, -5))
const server = await serve({ pack, out }), browser = await launch('chrome'), { page, errors } = await open(browser, server.url)
const wav = (n) => { const raw = join(out, n + '.f32'); execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'f32le', '-ar', '48000', '-ac', '2', '-i', raw, '-c:a', 'pcm_f32le', join(out, n + '.wav')]); rmSync(raw) }
if (v1 || v1only) { await page.addScriptTag({ content: readFileSync(join(me, '../../../audio.js'), 'utf8') + '\nwindow.V1 = ArcadeAudio' }); await page.addScriptTag({ type: 'module', content: readFileSync(join(me, 'tools/v1.js'), 'utf8').replaceAll('../runtime/', '/runtime/').replaceAll('../test/', '/test/') }); await page.waitForFunction('window.v1ready') }
for (const n of fights) {
  const fight = JSON.parse(readFileSync(join(from, n + '.json'))), run = async (name, o) => { const r = await page.evaluate(([f, o, n]) => window.bench(f, { mixSeed: 1, ...o }, n), [fight, { mixSeed: seed, fps, seconds: 200, ...o }, name]); wav(name); return r }
  const t0 = Date.now()
  if (!v1only) {
    const r = await run(n); writeFileSync(join(out, n + '.log.json'), JSON.stringify({ info: r.info, log: r.log }))
    if (dry) { const d = await run(n + '.impacts-dry', { solo: 'impacts', dry: true }); writeFileSync(join(out, n + '.dry.log.json'), JSON.stringify(d.log)) }
    if (stems) for (const b of only ? only.split(',') : ['machines', 'impacts', 'ambience', 'music']) await run(`${n}.${b}`, { solo: b })
    console.log(n, r.info.seconds.toFixed(1) + ' s', 'render x' + ((r.info.seconds * 1000) / r.info.wallMs).toFixed(1), 'peak voices', r.info.peakVoices, 'loops', r.info.peakLoops, 'missing', r.info.missing, 'stolen', r.info.stolen, 'refused', r.info.refused)
  }
  if (v1 || v1only) { await page.evaluate(([f, n]) => window.v1fight(f, n), [fight, n + '.v1']); wav(n + '.v1') }
  console.log(n, 'done in', ((Date.now() - t0) / 1000).toFixed(0), 's')
}
await browser.close(); server.close(); if (errors.length) { console.log(errors.slice(0, 5)); process.exitCode = 1 }
