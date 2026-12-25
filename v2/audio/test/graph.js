// Checks of the audio graph that need a browser but no clock: they run in an
// OfflineAudioContext without suspend(), so Firefox and WebKit can run them too.
import { GameAudio } from '../runtime/index.js'
import { Bank } from '../runtime/bank.js'
import { Mixer } from '../runtime/mixer.js'
const RATE = 48000, db = (v) => 20 * Math.log10(v + 1e-9), top = (d, a = 0, b = d.length) => { let m = 0; for (let i = a; i < b; i++) m = Math.max(m, Math.abs(d[i])); return m }
const lead = (d, level, from = 0) => { for (let i = from; i < d.length; i++) if (Math.abs(d[i]) > level) return i; return -1 }
export async function graph() {
  const content = await (await fetch('/pack/content.json')).json(), out = {}
  // Both codecs: decodable? how much does the decoder shift? does a known onset survive?
  for (const codec of Object.keys(content.codecs)) try {
    const bank = new Bank('/pack/', { ...content, codecs: { [codec]: content.codecs[codec] } }); await bank.probe(); await bank.load('core')
    const c = bank.clip('neutral/debris_1'), d = c.buffer.getChannelData(0), real = lead(d, top(d) * 0.2)
    const l = bank.buffers.get('neutral/loop_idle'); out[codec] = { decoderLeadMs: bank.lead * 1000, onsetErrorMs: ((real / RATE) - (bank.lead + 0.04)) * 1000, lengthErrorMs: (l.duration - content.clips['neutral/loop_idle'].duration) * 1000 }
  } catch (e) { out[codec] = String(e) }
  // Loop seam: the step across the end is no larger than the steps inside, and the level does not dip.
  const bank = new Bank('/pack/', content); await bank.probe(); await bank.load('core')
  const tone = bank.decoder().createBuffer(1, 2 * RATE, RATE); { const d = tone.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = 0.3 * Math.sin(i * 0.0231) + 0.2 * Math.sin(i * 0.0587) } bank.buffers.set('tone', tone); content.clips.tone = { duration: 2 }
  out.loops = {}; for (const id of ['tone', 'neutral/loop_idle', 'neutral/loop_legs', 'neutral/loop_air']) {
    const d = bank.loop(id).getChannelData(0), n = d.length; let step = 0; for (let i = 1; i < n; i++) step = Math.max(step, Math.abs(d[i] - d[i - 1])); const rms = (a, b) => { let s = 0; for (let i = a; i < b; i++) s += d[(i + n) % n] ** 2; return db(Math.sqrt(s / (b - a))) }
    out.loops[id] = { seamStep: +(Math.abs(d[0] - d[n - 1]) / step).toFixed(3), levelInFadeDb: +(rms(0, 9000) - rms(n >> 1, (n >> 1) + 9000)).toFixed(2) }
  }
  // Limiter: +14 dB too much of everything, with and without the worklet.
  for (const worklet of [true, false]) {
    const ctx = new OfflineAudioContext(2, RATE * 2, RATE), c = structuredClone(content); c.mix.master.gain = 14; const a = new GameAudio({ base: '/pack/', content: c, context: ctx, seed: 2, worklet }); await a.init(); await a.prepare({ fighters: ['volt', 'titan'], arena: 'ironworks' })
    for (let i = 0; i < 12; i++) for (const id of ['impact.body', 'body.slam']) a.voices.play(id, { name: 'x', side: -1, x: 0, y: 1, tick: 0, params: { energy: 1.1, mass: 700 }, tags: {} }, 0.1 + i * 0.13)
    const r = await ctx.startRendering(); out[worklet ? 'limiter' : 'fallback'] = { kind: a.mixer.limiter, samplePeakDb: +db(Math.max(top(r.getChannelData(0)), top(r.getChannelData(1)))).toFixed(2) }
    if (worklet) out.limited = [...new Int16Array(Float32Array.from(r.getChannelData(0), (v) => v * 32767))]
  }
  // Ducks that overlap must not step. A constant source shows the gain itself.
  { const ctx = new OfflineAudioContext(1, RATE * 1.2, RATE), m = new Mixer(ctx, { buses: { music: { gain: 0 } } }), src = ctx.createConstantSource(); src.offset.value = 0.5; src.connect(m.buses.music.in); src.start()
    m.duck(0.1, [{ bus: 'music', db: -12, attack: 0.02, hold: 0.4, release: 0.2 }]); m.duck(0.2, [{ bus: 'music', db: -4, attack: 0.01, hold: 0.05, release: 0.05 }]); m.duck(0.3, [{ bus: 'music', db: -18, attack: 0.02, hold: 0.05, release: 0.1 }])
    const d = (await ctx.startRendering()).getChannelData(0), at = (t) => +db(d[Math.round(t * RATE)] / 0.5).toFixed(1); let step = 0; for (let i = 4800; i < d.length; i++) step = Math.max(step, Math.abs(d[i] - d[i - 1])); out.duck = { rest: at(0.09), at0_19: at(0.19), at0_29: at(0.29), at0_37: at(0.37), at0_5: at(0.5), at1_1: at(1.1), largestStep: +(step / 0.5).toFixed(4) } }
  // Pure rendering cost: two robots, arena, reverb, limiter and 40 voices all the time.
  out.cost = {}; for (const part of ['all', 'loops only', 'no reverb', 'no limiter']) { const S = 8, ctx = new OfflineAudioContext(2, RATE * S, RATE), a = new GameAudio({ base: '/pack/', content, context: ctx, seed: 3, worklet: part !== 'no limiter' }); await a.init(); await a.prepare({ fighters: ['volt', 'titan'], arena: 'ironworks' }); const g = new Float32Array(75); g[0] = 5400; g[11] = g[30] = 150; g[8] = -1.5; g[27] = 1.5; a.begin(g); a.frame(); if (part === 'no reverb') a.mixer.room(null); a.mixer.sweep(99)
    const c = a.bank.loop('neutral/loop_legs'); if (part !== 'loops only') for (let t = 0; t < S; t += 0.5) for (let i = 0; i < 40; i++) { const s = ctx.createBufferSource(), v = ctx.createGain(), p = ctx.createStereoPanner(), f = ctx.createBiquadFilter(); s.buffer = c; s.playbackRate.value = 0.9 + i * 0.005; v.gain.value = 0.02; s.connect(f); f.connect(v); v.connect(p); p.connect(a.mixer.buses.impacts.in); p.connect(a.mixer.buses.impacts.send); s.start(t, 0, 0.5) }
    const t0 = performance.now(); await ctx.startRendering(); out.cost[part] = +((performance.now() - t0) / S / 10).toFixed(1) }
  return out
}
window.graph = graph
