#!/usr/bin/env node
// Renders cases of the signature moves (engine/rules/cases.h) through the shipped runtime, without a picture: what is heard, and when.
//   node signatures_render.mjs OUT [case ...] [--dist folder] [--arena sunset_shrine] [--solo impacts] [--dry] [--quiet] [--seed 1] [--hp 40] [--charge 0]
// --quiet: no arena and no music, the robots only. --hp: health of the robot at the start. --charge: coil or gauge at the start instead of the case's.
// "gauge" and "coil" are no cases of the contract: eight jabs in a row by brass and volt. OUT/<case>.wav, <case>.log.json (events and voices; time 0 = tick 0)
import { execFileSync } from 'node:child_process'
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { launch, open, serve } from '../../test/browser.mjs'
const me = fileURLToPath(new URL('..', import.meta.url)), a = process.argv.slice(2), take = (k, d) => { const i = a.indexOf(k); return i < 0 ? d : a.splice(i, 2)[1] }, flag = (k) => { const i = a.indexOf(k); return i >= 0 && !!a.splice(i, 1) }
const pack = resolve(take('--dist', join(me, 'dist'))), o = { arena: take('--arena', 'sunset_shrine'), solo: take('--solo'), seed: +take('--seed', 1), hp: +take('--hp', 0), charge: take('--charge'), dry: flag('--dry'), quiet: flag('--quiet') }, [out, ...names] = a
const cases = JSON.parse(readFileSync(new URL('../../../engine/web/gen/cases.json', import.meta.url)))
const jabs = Array.from({ length: 8 }, (_, i) => [[2 + 26 * i, 16, 0], [4 + 26 * i, 0, 0]]).flat(); for (const [k, robot] of [['gauge', 'brass'], ['coil', 'volt']]) cases[k] = { robot, other: 'frost', d: 1.15, charge: 0, runs: { left: [[0, 0, 0], ...jabs] }, ticks: 230, near: true }
mkdirSync(out, { recursive: true }); const server = await serve({ pack, out }), browser = await launch('chrome'), { page, errors } = await open(browser, server.url)
await page.addScriptTag({ type: 'module', content: `
import { GameAudio } from '/runtime/index.js'
import { ROSTER } from '/runtime/director.js'
import { TICK } from '/runtime/core.js'
import { WORDS } from '/runtime/rules.js'
const bytes = await (await fetch('/gen/fight2.wasm')).arrayBuffer()
window.sigcase = async (c, o, name) => {
  const s = (await WebAssembly.instantiate(bytes)).instance.exports, g = new Float32Array(s.memory.buffer, s.state(), WORDS), id = (n) => ROSTER.indexOf(n), ticks = c.ticks ?? 150, run = c.runs.left, fps = 60, log = [], content = await (await fetch('/pack/content.json')).json()
  s.reset(id(c.robot), id(c.other), -1, 7); g[8] = -c.d / 2; g[27] = c.d / 2; g[77] = o.charge === undefined ? c.charge : +o.charge; if (o.hp) g[11] = o.hp
  if (o.quiet) { content.arenas[o.arena].loops = []; delete content.arenas[o.arena].life }
  for (const b of ['machines', 'impacts', 'ambience', 'music', 'ui']) { const m = (content.mix.buses[b] ??= {}); if (o.solo && b !== o.solo) m.gain = -96; if (o.dry) m.send = -96 }
  const ctx = new OfflineAudioContext(2, Math.round((ticks * TICK + 1) * 48000), 48000), audio = new GameAudio({ base: '/pack/', content, context: ctx, seed: o.seed, log: (e) => log.push(e) })
  await audio.init(); await audio.prepare({ fighters: [c.robot, c.other], arena: o.arena }); audio.begin(g, { resume: true, ...(o.quiet ? { music: '' } : {}) }); let t = 0, k = [0, 0, 0], shot = 0
  const picture = () => { const at = shot / fps, due = Math.min(ticks, Math.floor(at / TICK + 1e-6) + 1); for (; t < due; t++) { for (const r of run) if (r[0] <= t) k = r; if (c.near && !g[1]) { const mid = (g[8] + g[27]) / 2; if (g[27] - g[8] > c.d) { g[8] = mid - c.d / 2; g[27] = mid + c.d / 2 } } s.step(k[1], k[2]); audio.tick(g) } const from = log.length; audio.frame({ frozen: g[1] > 0 && !g[2], slowmo: 1, dt: 1 / fps }); for (let i = from; i < log.length; i++) log[i].picture = at; shot++ }
  const when = () => Math.ceil((shot / fps) * 48000 / 128) * 128 / 48000, next = () => { if (t < ticks) ctx.suspend(when()).then(() => { picture(); next(); ctx.resume() }) }
  next(); const buffer = await ctx.startRendering(), L = buffer.getChannelData(0), R = buffer.getChannelData(1), pcm = new Float32Array(L.length * 2); for (let i = 0; i < L.length; i++) { pcm[2 * i] = L[i]; pcm[2 * i + 1] = R[i] }
  await fetch('/save/' + name + '.f32', { method: 'POST', body: pcm }); return { log, stats: audio.stats() }
}
window.sigready = true` }); await page.waitForFunction('window.sigready')
const play = async (n) => { for (let k = 0; ; k++) try { return await page.evaluate(([c, o, n]) => window.sigcase(c, o, n), [cases[n], o, n]) } catch (e) { if (k > 2 || !/Failed to fetch/.test(String(e))) throw e; console.log(n, 'again: the local server did not answer') } }
for (const n of names.length ? names : Object.keys(cases)) {
  const r = await play(n), raw = join(out, n + '.f32'); execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'f32le', '-ar', '48000', '-ac', '2', '-i', raw, '-c:a', 'pcm_s16le', join(out, n + '.wav')]); rmSync(raw); writeFileSync(join(out, n + '.log.json'), JSON.stringify(r))
  const v = r.log.filter((e) => e.type === 'voice' && /^sig\./.test(e.sound)); console.log(n, 'missing', r.stats.missing, 'refused', r.stats.refused, 'stolen', r.stats.stolen, '|', v.map((e) => `${(e.picture * 30).toFixed(0)}:${e.sound}@${((e.t - e.picture) * 1000).toFixed(0)}ms`).join(' '))
}
await browser.close(); server.close(); if (errors.length) { console.log(errors.slice(0, 5)); process.exitCode = 1 }
