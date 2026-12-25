// Runs in the browser under test (Chrome, Firefox, Safari's WebKit): the shipped pack, the shipped runtime, no help from a test tool.
import { GameAudio } from '/runtime/index.js'
import { ROSTER } from '/runtime/director.js'
import { TICK, random } from '/runtime/core.js'
import { Clock, brawler } from '/test/clock.js'
Object.defineProperty(document, 'hidden', { get: () => false })                  // the runtime rests in hidden tabs; this test runs without a visible window
const say = (o) => fetch('/report', { method: 'POST', body: JSON.stringify(o) }), out = { agent: navigator.userAgent, isolated: crossOriginIsolated }, db = (v) => +(10 * Math.log10(v + 1e-12)).toFixed(1), errors = []; addEventListener('error', (e) => errors.push(e.message)); addEventListener('unhandledrejection', (e) => errors.push(String(e.reason)))
const fight = JSON.parse(await (await fetch('/fights/lost_circuit.json')).text()), wasm = await (await fetch('/gen/fight2.wasm')).arrayBuffer()
try {
  // 1. Offline: a fixed list of blows through the whole mix, so that engines can be compared.
  const c = await (await fetch('/pack/content.json')).json(), S = 8, ctx = new OfflineAudioContext(2, S * 48000, 48000), a = new GameAudio({ base: '/pack/', content: c, context: ctx, seed: 5 }), t0 = performance.now()
  await a.init(); await a.prepare({ fighters: fight.fighters, arena: fight.arena }); out.codec = a.bank.codec; out.decoderLeadMs = +(a.bank.lead * 1000).toFixed(2); out.loadMs = Math.round(performance.now() - t0); a.mixer.room(a.arena.reverb, a.bank.clip(a.arena.reverb.ir)?.buffer)
  ;[[0.5, 'hit.jab', 0.3], [1.5, 'hit.boot', 0.6], [2.5, 'block.boot', 0.5], [3.5, 'slam.throw', 1], [5, 'ko', 1.2]].forEach(([t, n, energy]) => { for (const id of c.events[n] ?? c.events[n.split('.')[0]]) { const r = id.replace('@arena.', '').replace(/^@(self|other)\./, ''), name = id.startsWith('@arena') ? a.arena.slots[r] : id[0] === '@' ? a.robots[1].slots[r] : id; if (name) a.voices.play(name, { name: n, side: 1, tick: 0, x: 0.5, y: 1, params: { energy, mass: 700, target: 480 }, tags: { limb: 'arm', other: 'frost', material: 'plate', floor: 'grass', zone: 'body' } }, t, {}) } })
  const t1 = performance.now(), b = await ctx.startRendering(); out.offlineMs = Math.round(performance.now() - t1); out.limiter = a.mixer.limiter; out.played = a.voices.stats.played; out.missing = a.voices.stats.missing
  const L = b.getChannelData(0), R = b.getChannelData(1); let peak = 0; for (let i = 0; i < L.length; i++) peak = Math.max(peak, Math.abs(L[i]), Math.abs(R[i])); out.peakDb = db(peak ** 2)
  out.levels = Array.from({ length: S * 4 }, (_, k) => { let s = 0; for (let i = k * 12000; i < (k + 1) * 12000; i++) s += L[i] ** 2 + R[i] ** 2; return db(s / 24000) }); out.onsets = [0.5, 1.5, 2.5, 3.5, 5].map((t) => { let top = 0; const n = Math.round(t * 48000); for (let i = n - 240; i < n + 4800; i++) top = Math.max(top, Math.abs(L[i])); for (let i = n - 240; i < n + 4800; i++) if (Math.abs(L[i]) > top * 0.1) return +((i - n) / 48).toFixed(1) })
} catch (e) { out.offlineError = String(e.stack || e) }
await say({ ...out, step: 'offline' })
try {
  // 2. Live: a fight in real time, silent (muted at the output), 25 s.
  const a = new GameAudio({ base: '/pack/', seed: 1 }); a.setMuted(true); await a.init(); await a.prepare({ fighters: fight.fighters, arena: fight.arena }); await a.unlock?.()
  const sim = (await WebAssembly.instantiate(wasm)).instance.exports, clock = new Clock(sim, { ...fight, fighters: fight.fighters.map((n) => ROSTER.indexOf(n)), online: true }), input = [0, 1].map((i) => brawler(random(fight.seed * 97 + i), i)); a.begin(clock.g, {}); let acc = 0, last = 0, k = 0, worst = 0, sum = 0, n = 0; const from = performance.now()
  await new Promise((done) => { const loop = () => { const now = performance.now(); if (now - from > 25000) return done(); acc += last ? Math.min(100, now - last) / 1000 / TICK : 0; const dt = last ? (now - last) / 1000 : 1 / 60; last = now; const t = performance.now(); while (acc >= 1) { acc--; const keys = clock.delay > 1 ? [0, 0] : input.map((f) => f(clock.g, k)); k++; if (clock.tick(...keys)) a.tick(clock.g) } a.frame({ frozen: clock.frozen, slowmo: clock.slowmo, dt }); const d = performance.now() - t; worst = Math.max(worst, d); sum += d; n++ }, w = new Worker(URL.createObjectURL(new Blob(['setInterval(() => postMessage(0), 16)']))); w.onmessage = loop; setTimeout(() => { w.terminate(); done() }, 27000) })      // a worker's clock also runs in a window that nobody sees
  const s = a.stats(); out.live = { state: s.state, played: s.played, loops: s.loops, missing: s.missing, starved: s.starved, musicLate: s.musicLate, limiter: s.limiter, memoryMB: s.memoryMB, scriptMsPerPicture: +(sum / n).toFixed(3), worstMs: +worst.toFixed(1), pictures: n, outputLatencyMs: Math.round((a.ctx.outputLatency || 0) * 1000), baseLatencyMs: +((a.ctx.baseLatency || 0) * 1000).toFixed(1) }
} catch (e) { out.liveError = String(e.stack || e) }
await say({ ...out, errors, step: 'done' }); document.title = 'done'
