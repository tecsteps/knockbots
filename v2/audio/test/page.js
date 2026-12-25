// Runs in the browser. render(): fight2.wasm + the shipped runtime into an
// OfflineAudioContext, one suspend per picture, so the result is the exact mix.
import { GameAudio } from '../runtime/index.js'
import { ROSTER } from '../runtime/director.js'
import { TICK, random } from '../runtime/core.js'
import { Clock, brawler, scripted } from './clock.js'
const RATE = 48000, bytes = await (await fetch('/gen/fight2.wasm')).arrayBuffer()
const wasm = async () => (await WebAssembly.instantiate(bytes)).instance.exports
const content = async () => (await fetch('/pack/content.json')).json()
const players = (f) => f.players.map((p, i) => (p === 'brawl' ? brawler(random((f.seed ?? 1) * 97 + i), i) : p === 'cpu' ? null : scripted(p)))

// solo: only this bus. dry: no reverb. worklet: false tests the fallback.
export async function render(fight, { solo, dry, loopsOnly, worklet = true, seconds: limit = 110, tail = 1.5, mixSeed = 1, fps = 60 } = {}) {
  const sim = await wasm(), clock = new Clock(sim, { ...fight, fighters: fight.fighters.map((n) => ROSTER.indexOf(n)), online: !fight.players.includes('cpu') && fight.difficulty !== -1 }), input = players(fight), log = []
  // Dry run for the length, so that the context fits.
  let ticks = 0; { const s = await wasm(), c = new Clock(s, { ...fight, fighters: fight.fighters.map((n) => ROSTER.indexOf(n)), online: clock.online }), p = players(fight); while (!c.over && ticks < Math.min(limit, fight.seconds ?? 110) / TICK) { const k = c.delay > 1 ? [0, 0] : p.map((f) => (f ? f(c.g, ticks) : -1)); c.tick(k[0], fight.difficulty === -1 ? 0 : k[1]); ticks++ } }
  const ctx = new OfflineAudioContext(2, Math.round((ticks * TICK + tail) * RATE), RATE), c = await content()
  if (solo) for (const b of ['machines', 'impacts', 'ambience', 'music', 'ui']) (c.mix.buses[b] ??= {}).gain = b === solo ? c.mix.buses[b].gain ?? 0 : -96
  if (dry) for (const b of Object.values(c.mix.buses)) b.send = -96
  if (loopsOnly) { c.events = {}; c.music = {}; for (const o of [...Object.values(c.robots), ...Object.values(c.arenas)]) o.loops = o.loops?.filter((l) => l.mode !== 'scatter') }
  const audio = new GameAudio({ base: '/pack/', content: c, context: ctx, seed: mixSeed, worklet, log: (e) => log.push(e) })
  await audio.init(); await audio.prepare({ fighters: fight.fighters, arena: fight.arena }); audio.begin(clock.g, { music: fight.music })
  let js = 0, worst = 0, peakLoops = 0, peakVoices = 0, k = 0, pictures = 0; const stats = []
  const picture = () => {
    const t0 = performance.now(), at0 = pictures / fps, due = Math.min(ticks, Math.floor(at0 / TICK + 1e-6) + 1)
    for (; k < due; k++) { const keys = clock.delay > 1 ? [0, 0] : input.map((f) => (f ? f(clock.g, k) : -1)); if (clock.tick(keys[0], fight.difficulty === -1 ? 0 : keys[1])) audio.tick(clock.g) }
    const at = log.length; audio.frame({ frozen: clock.frozen, slowmo: clock.slowmo, dt: 1 / fps }); for (let i = at; i < log.length; i++) log[i].picture = at0; pictures++
    const d = performance.now() - t0; js += d; if (d > worst) worst = d
    peakVoices = Math.max(peakVoices, audio.voices.list.length); peakLoops = Math.max(peakLoops, audio.layers.list.filter((l) => l.out).length)
  }
  // The render quantum grid is 128 frames: a picture starts up to 2.7 ms late, never early.
  const when = () => Math.ceil((pictures / fps) * RATE / 128) * 128 / RATE
  const next = () => { if (k < ticks) ctx.suspend(when()).then(async () => { picture(); if (audio.bank.single.size) await Promise.all(audio.bank.single.values()); next(); ctx.resume() }) }
  next(); const t0 = performance.now(), out = await ctx.startRendering(), wall = performance.now() - t0
  const L = out.getChannelData(0), R = out.getChannelData(1), pcm = new Float32Array(L.length * 2); for (let i = 0; i < L.length; i++) { pcm[2 * i] = L[i]; pcm[2 * i + 1] = R[i] }
  return { pcm, log, info: { seconds: out.duration, ticks, wallMs: wall, jsMs: js, jsWorstMs: worst, peakVoices, peakLoops, result: clock.g[2], ...audio.stats() } }
}
window.bench = async (fight, options, name) => { const { pcm, log, info } = await render(fight, options); await fetch('/save/' + name + '.f32', { method: 'POST', body: pcm }); return { log, info } }

// Real time, for tests of the context itself.
window.live = async ({ seconds = 4, fight, muted = true }) => {
  const log = [], audio = (window.audio = new GameAudio({ base: '/pack/', seed: 1, log: (e) => log.push(e) })); audio.setMuted(muted); await audio.init(); await audio.prepare({ fighters: fight.fighters, arena: fight.arena })
  window.liveLog = log; const sim = await wasm(), clock = new Clock(sim, { ...fight, fighters: fight.fighters.map((n) => ROSTER.indexOf(n)), online: true }), input = players(fight); let acc = 0, last = 0, k = 0
  audio.begin(clock.g, { music: fight.music }); window.clock = clock; window.run = true
  const loop = (now) => { if (window.run) requestAnimationFrame(loop); acc += last ? Math.min(100, now - last) / 1000 / TICK : 0; last = now; while (acc >= 1) { acc--; if (window.hold) continue; const keys = clock.delay > 1 ? [0, 0] : input.map((f) => f(clock.g, k)); k++; if (clock.tick(...keys)) audio.tick(clock.g) } audio.frame({ frozen: clock.frozen, slowmo: clock.slowmo }) }
  requestAnimationFrame(loop)
}
// One sound, several times: energies from soft to hard, takes from the bag.
window.audition = async (id, { energies = [0.25, 0.5, 0.8, 1.1], gap = 2, params = {}, tags = {}, dry = true, arena = 'default', side = {} }, name) => {
  const c = await content(), ctx = new OfflineAudioContext(2, energies.length * gap * RATE, RATE), log = []; if (dry) for (const b of Object.values(c.mix.buses)) b.send = -96
  const audio = new GameAudio({ base: '/pack/', content: c, context: ctx, seed: 1, log: (e) => log.push(e) }); await audio.init(); await audio.prepare({ fighters: Object.keys(c.robots).filter((n) => n !== 'default').slice(0, 10), arena }); if (!dry) audio.mixer.room(audio.arena.reverb, audio.bank.clip(audio.arena.reverb?.ir)?.buffer)
  energies.forEach((energy, i) => audio.voices.play(id, { name: 'audition', side: -1, tick: 0, x: 0, y: 1, params: { energy, mass: 420, target: 420, ...params }, tags: { material: 'steel', floor: 'concrete', foot: 'rubber', ...tags } }, i * gap + 0.05, side)); const out = await ctx.startRendering(), pcm = new Float32Array(out.length * 2); for (let ch = 0; ch < 2; ch++) out.getChannelData(ch).forEach((v, i) => (pcm[2 * i + ch] = v)); await fetch('/save/' + name + '.f32', { method: 'POST', body: pcm }); return log
}
window.ready = true
