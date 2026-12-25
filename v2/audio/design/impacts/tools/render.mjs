#!/usr/bin/env node
// Renders the review scenes with the shipped runtime, and the same moments with v1's audio.js.
//   node render.mjs --content <packed dir> --out <dir> [--only 01,02] [--v1] [--dry] [--seed n]
import { writeFileSync, mkdirSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { launch, open, serve } from '../../../test/browser.mjs'
import { scenes } from './scenes.mjs'
import { SOUNDS } from '../runtime/wall.js'
const a = process.argv.slice(2), o = {}; for (let i = 0; i < a.length; i++) o[a[i].slice(2)] = a[i + 1] && !a[i + 1].startsWith('--') ? a[++i] : true
const out = resolve(o.out); mkdirSync(out, { recursive: true }); const list = scenes.filter((s) => !o.only || o.only.split(',').some((p) => s.name.startsWith(p)))
const server = await serve({ pack: resolve(o.content), out }), browser = await launch('chrome'), { page, errors } = await open(browser, server.url), voices = {}
const ours = async ([s, seed, dry, wall]) => {
  const { GameAudio } = await import('/runtime/index.js'), { resolve } = await import('/runtime/content.js'), c = await (await fetch('/pack/content.json')).json(), ctx = new OfflineAudioContext(2, s.seconds * 48000, 48000), log = []
  c.events.wall ??= wall
  if (dry) for (const b of Object.values(c.mix.buses)) b.send = -96
  for (const r of Object.values(c.robots)) r.loops = []; for (const r of Object.values(c.arenas)) r.loops = []
  const audio = new GameAudio({ base: '/pack/', content: c, context: ctx, seed, log: (e) => log.push(e) }); await audio.init(); const names = [...new Set(s.ev.flatMap((e) => [e.tags.robot, e.tags.other]))]
  await audio.prepare({ fighters: names, arena: s.arena }); audio.mixer.room(audio.arena.reverb, audio.arena.reverb?.ir && audio.bank.clip(audio.arena.reverb.ir)?.buffer)
  const by = new Map(); for (const e of s.ev) { const k = Math.floor(e.t * 60) / 60; by.set(k, [...(by.get(k) || []), e]) }
  let hits = 0; const contact = /^(hit|block|parry|clash)/; for (const [t, list] of by) ctx.suspend(Math.ceil(t * 48000 / 128) * 128 / 48000).then(() => { const T = ctx.currentTime; if (list.some((e) => contact.test(e.event))) hits++; const side = { hits, serial: 0, x: 0, y: 0, wave: 0 }; audio.voices.frame(T + 0.004, [side, side]); for (const e of list) { const ev = { name: e.event, side: 0, tick: 0, x: 0, y: 1, params: e.params, tags: e.tags }, ids = e.event[0] === '@' ? [c.arenas[s.arena].slots[e.event.slice(7)]] : resolve(c, e.event, e.tags, s.arena); for (const id of ids) audio.voices.play(id, ev, ctx.currentTime + 0.004, side) } ctx.resume() })
  const b = await ctx.startRendering(), pcm = new Float32Array(b.length * 2); for (let ch = 0; ch < 2; ch++) b.getChannelData(ch).forEach((v, i) => (pcm[2 * i + ch] = v)); await fetch('/save/' + s.name + '__v2.f32', { method: 'POST', body: pcm }); return { log, stats: audio.voices.stats }
}
const old = async (s) => {
  const ctx = new OfflineAudioContext(2, s.seconds * 48000, 48000), mix = new ArcadeAudio(ctx)
  const by = new Map(); for (const e of s.v1) by.set(e.t, [...(by.get(e.t) || []), e])
  for (const [t, l] of by) ctx.suspend(Math.ceil(t * 48000 / 128) * 128 / 48000).then(() => { for (const e of l) mix.cue(e.name, 0, e.voice, e.part); ctx.resume() })
  const b = await ctx.startRendering(), pcm = new Float32Array(b.length * 2); for (let ch = 0; ch < 2; ch++) b.getChannelData(ch).forEach((v, i) => (pcm[2 * i + ch] = v)); await fetch('/save/' + s.name + '__v1.f32', { method: 'POST', body: pcm })
}
for (const s of list) { const { log, stats } = await page.evaluate(ours, [s, +(o.seed ?? 1) + 17 * scenes.indexOf(s), !!o.dry, SOUNDS]); voices[s.name] = { stats, voices: log.filter((l) => l.type === 'voice').map((l) => [+l.t.toFixed(4), l.sound, l.clip, l.db]), missing: log.filter((l) => l.type === 'missing') } }
const both = list.filter((s) => !s.test); if (o.v1) { await page.addScriptTag({ path: fileURLToPath(new URL('../../../../../audio.js', import.meta.url)) }); await page.evaluate(() => { let s = 7; Math.random = () => (s = (s * 16807) % 2147483647) / 2147483647 }); for (const s of both) await page.evaluate(old, s) }
writeFileSync(join(out, 'voices.json'), JSON.stringify(voices)); await browser.close(); server.close(); console.log(list.length, 'scenes', errors.length ? errors : 'no errors', 'missing', Object.values(voices).reduce((n, v) => n + v.missing.length, 0))
