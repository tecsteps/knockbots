#!/usr/bin/env node
// Renders the review files with the shipped runtime: node render.mjs <packed dir> <out dir> [arenas|round|ui|v1|rooms|stems ...]
// BROWSER=firefox or webkit renders with that engine (Playwright builds).
// v1 comes from the untouched audio.js at the repository root, its arena layers exactly as schedule() plays them.
import { execFileSync } from 'node:child_process'
import { readFileSync, writeFileSync, mkdirSync, rmSync, existsSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { launch, open, serve } from '../../test/browser.mjs'
const here = fileURLToPath(new URL('.', import.meta.url)), [pack, out, ...what] = process.argv.slice(2).map((a, i) => (i < 2 ? resolve(a) : a)), want = (k) => !what.length || what.includes(k)
mkdirSync(out, { recursive: true })
const server = await serve({ pack, out }), browser = await launch(process.env.BROWSER || 'chrome'), { page, errors } = await open(browser, server.url)
const wav = (name, gain = 0) => { const raw = join(out, name + '.f32'); execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'f32le', '-ar', '48000', '-ac', '2', '-i', raw, '-af', `volume=${gain}dB`, '-c:a', 'pcm_s16le', join(out, name + '.wav')]); rmSync(raw); console.log(name) }
// ARENA=ironworks,earthrise limits the places; SECONDS=150 makes the ambience renders longer, for loops and fatigue.
const ARENAS = ['neon_heights', 'sunset_shrine', 'ironworks', 'earthrise', 'lost_circuit'], ONLY = (process.env.ARENA || ARENAS.join()).split(','), LONG = +process.env.SECONDS || 60

if (want('arenas') || want('stems')) for (const [i, arena] of ARENAS.entries()) if (ONLY.includes(arena)) for (const part of want('stems') && what.length ? ['beds', 'events'] : ['']) {
  // stems: beds and single events apart, for audible.py
  // The arena alone while a real fight runs; intensity is forced from 0 to 1 so that 60 s show the whole range.
  const name = part ? `stem_${arena}_${part}` : 'arena_' + arena, log = await page.evaluate(async ([arena, seed, name, part, LONG]) => {
    const { GameAudio } = await import('/runtime/index.js'), RATE = 48000, seconds = part ? 100 : LONG, c = await (await fetch('/pack/content.json')).json(), ctx = new OfflineAudioContext(2, seconds * RATE, RATE), log = []
    c.events = {}; if (part) c.arenas[arena].loops = c.arenas[arena].loops.filter((l) => (l.mode === 'scatter') === (part === 'events')); const audio = new GameAudio({ base: '/pack/', content: c, context: ctx, seed, log: (e) => log.push(e) }), sim = (await WebAssembly.instantiate(await (await fetch('/fight.wasm')).arrayBuffer())).instance.exports
    await audio.init(); await audio.prepare({ fighters: ['volt', 'ronin'], arena })
    const { Clock } = await import('/test/clock.js'), clock = new Clock(sim, { fighters: [0, 1], arena, seed: 3, online: true }); audio.begin(clock.g, { music: undefined })
    const params = audio.director.params.bind(audio.director); let k = 0; audio.director.params = (...a) => { params(...a); const u = Math.min(1, Math.max(0, (k / 60 - 10) / (LONG > 90 ? 100 : 40))); Object.assign(audio.director.world, { intensity: u, low: u * 0.9, time: 1, slow: 0, over: 0 }) }
    const step = () => { audio.frame({ frozen: false, slowmo: 1, dt: 1 / 60 }); k++; if (k < seconds * 60 - 1) ctx.suspend(Math.ceil(((k / 60) * RATE) / 128) * 128 / RATE).then(() => { step(); ctx.resume() }) }
    ctx.suspend(0).then(() => { step(); ctx.resume() }); const b = await ctx.startRendering(), pcm = new Float32Array(b.length * 2); for (let ch = 0; ch < 2; ch++) b.getChannelData(ch).forEach((v, i) => (pcm[2 * i + ch] = v)); await fetch('/save/' + name + '.f32', { method: 'POST', body: pcm })
    return { log: log.filter((l) => l.type === 'voice').map((l) => [+l.t.toFixed(2), l.sound, l.clip.split('/').pop(), l.db, l.pan]), missing: audio.voices.stats, }
  }, [arena, 11 + i, name, part, LONG])
  wav(name); if (part !== 'beds') writeFileSync(join(out, name + '.events.json'), JSON.stringify(log))
}
// A list of [seconds, sound, energy] in one arena, through the whole mix.
async function sequence(name, seconds, list, arena, ambience = false) {
  await page.evaluate(async ([name, seconds, list, arena, ambience]) => {
    const { GameAudio } = await import('/runtime/index.js'), RATE = 48000, c = await (await fetch('/pack/content.json')).json(), ctx = new OfflineAudioContext(2, seconds * RATE, RATE)
    c.events = {}; if (!ambience) c.arenas[arena].loops = []; const audio = new GameAudio({ base: '/pack/', content: c, context: ctx, seed: 5 }), sim = (await WebAssembly.instantiate(await (await fetch('/fight.wasm')).arrayBuffer())).instance.exports
    await audio.init(); await audio.prepare({ fighters: ['volt', 'ronin'], arena }); const { Clock } = await import('/test/clock.js'), clock = new Clock(sim, { fighters: [0, 1], arena, seed: 3, online: true }); audio.begin(clock.g, { music: undefined }); let k = 0; const todo = [...list], end = list.find((l) => l[1] === 'round.ko')?.[0] ?? 1e9, params = audio.director.params.bind(audio.director)
    audio.director.params = (...a) => { params(...a); if (ctx.currentTime >= end) audio.director.world.over = 1 }
    const step = () => { const t = ctx.currentTime; audio.frame({ frozen: false, slowmo: 1, dt: 1 / 60 }); while (todo.length && todo[0][0] <= t) { const [, id, energy = 0.7] = todo.shift(); if (id[0] === '#') audio.mixer.state(id.slice(2), id[1] === '+', t); else audio.voices.play(id, { name: 'x', side: -1, tick: 0, x: 0, y: 1, params: { energy, mass: 420 }, tags: {} }, t + 0.004) } k++; if (k < seconds * 60 - 1) ctx.suspend(Math.ceil(((k / 60) * RATE) / 128) * 128 / RATE).then(() => { step(); ctx.resume() }) }
    ctx.suspend(0).then(() => { step(); ctx.resume() }); const b = await ctx.startRendering(), pcm = new Float32Array(b.length * 2); for (let ch = 0; ch < 2; ch++) b.getChannelData(ch).forEach((v, i) => (pcm[2 * i + ch] = v)); await fetch('/save/' + name + '.f32', { method: 'POST', body: pcm })
  }, [name, seconds, list, arena, ambience]); wav(name)
}
const S = { neon_heights: 'neon', sunset_shrine: 'shrine', ironworks: 'iron', earthrise: 'earth', lost_circuit: 'jungle' }
if (want('round')) for (const a of ONLY) {
  // At half speed: intro of 112 ticks (3.73 s), start, three beats of the clock two seconds apart, knock-out with the real mix states
  // (7 ticks frozen, 22 at 42 %, then full: result after 2.1 s, muffling ends after 2.8 s).
  await sequence('round_' + a, 24, [[0.5, 'round.ready'], [0.5, S[a] + '.ready'], [4.23, 'round.start'], [4.23, S[a] + '.start'], [8, 'round.clock', 0.8], [10, 'round.clock', 0.9], [12, 'round.clock', 1], [15, 'round.ko', 1.2], [15, S[a] + '.ko', 1.2], [15, '#+ko'], [17.1, S[a] + '.result'], [17.8, '#-ko']], a, true)
}
const UI = ['move', 'move', 'move', 'move', 'tab', 'tab', 'slider', 'slider', 'slider', 'slider', 'select', 'select', 'confirm', 'confirm', 'back', 'back', 'on', 'off', 'error', 'open', 'close', 'pause', 'resume', 'match', 'start']
if (want('ui')) { let t = 0.3; const list = UI.map((n, i) => { const at = t; t += n === 'slider' ? 0.12 : n === 'move' ? 0.32 : ['select', 'pause', 'resume', 'match', 'start'].includes(n) ? 1.4 : 0.8; if (UI[i + 1] !== n) t += 0.4; return [at, 'ui.' + n] }); await sequence('ui_all', Math.ceil(t + 1.5), list, 'neon_heights'); writeFileSync(join(out, 'ui_all.cues.json'), JSON.stringify(list)) }
if (want('rooms')) for (const a of ONLY) await sequence('room_' + a, 8, [[0.3, 'round.result'], [3.5, 'round.start']], a)

if (want('v1')) {
  await page.addScriptTag({ content: readFileSync(join(here, '../../../../audio.js'), 'utf8') + '\nwindow.V1 = ArcadeAudio; window.V1scores = scores' })
  const v1 = async (name, seconds, mode, arg) => { await page.evaluate(async ([name, seconds, mode, arg]) => {
    const ctx = new OfflineAudioContext(2, seconds * 48000, 48000), m = new V1(ctx)
    if (mode === 'arena') { const step = (15 / V1scores[arg][0]) * 32; for (let at = 0.05; at < seconds; at += step) { m.play('air', at, [0.105, 0.142, 0.16, 0.124, 0.15][arg], [0.89, 1.2, 0.71, 0.52, 1.43][arg], 0.28); m.play(['motor', 'chain', 'plate', 'turbine', 'hydraulic'][arg], at, 0.08, 0.56, -0.63) } }
    else for (const [t, c] of arg) ctx.suspend(t).then(() => { m.cue(c); ctx.resume() })
    const b = await ctx.startRendering(), pcm = new Float32Array(b.length * 2); for (let ch = 0; ch < 2; ch++) b.getChannelData(ch).forEach((v, i) => (pcm[2 * i + ch] = v)); await fetch('/save/' + name + '.f32', { method: 'POST', body: pcm })
  }, [name, seconds, mode, arg]); wav(name) }
  for (const [i, a] of ARENAS.entries()) await v1('v1_arena_' + a, 60, 'arena', i)
  await v1('v1_round', 14, 'cues', [[0.5, 'ready'], [2.37, 'fight'], [6, 'ko'], [8.5, 'win']]); await v1('v1_ui', 6, 'cues', [[0.3, 'pick'], [1.3, 'pick'], [2.3, 'pick'], [3.3, 'pick']])
}
await browser.close(); server.close(); if (errors.length) { console.log(errors); process.exitCode = 1 }
