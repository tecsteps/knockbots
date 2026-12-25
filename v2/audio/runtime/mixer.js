// Buses, ducking, mix states, arena reverb and the output stage. Native nodes
// everywhere except the limiter.
//
//   voices, loops -> bus.in   -> low-pass -> duck -> fader -> world | direct -> master -> limiter -> out
//                 -> bus.send -> duck -> convolver A | B -> world
//
// "world" (machines, impacts, ambience, reverb) closes on pause; ui and music do not.
import { gain, random, clamp } from './core.js'
export const BUSES = ['machines', 'impacts', 'ambience', 'music', 'ui']
const WORLD = new Set(['machines', 'impacts', 'ambience'])
const OPEN = 20000

// Several overlapping requests on AudioParams; the lowest one wins, and when it
// ends the next lowest takes over. setTargetAtTime starts from whatever value
// the param has, so nothing jumps, and the whole plan is on the audio clock.
export class Hold {
  constructor(params, rest, map) { this.params = params; this.rest = rest; this.map = map; this.list = []; this.now = rest }
  add(t, value, { attack = 0.005, hold = Infinity, release = 0.2, key } = {}) {
    if (key !== undefined) this.list = this.list.filter((e) => e.key !== key)
    if (value < this.rest) this.list.push({ value, end: t + attack + hold, release, key })
    this.plan(t, attack)
  }
  drop(t, key, release) {
    const e = this.list.find((e) => e.key === key); if (!e) return
    this.list = this.list.filter((x) => x !== e)
    this.plan(t, release ?? e.release)
  }
  lowest(t) { let v = this.rest; for (const e of this.list) if (e.end > t && e.value < v) v = e.value; return v }
  plan(t, time) {
    this.list = this.list.filter((e) => e.end > t)
    let value = this.lowest(t)
    const steps = [[value, t, time]]
    for (const e of [...this.list].filter((e) => e.end < Infinity).sort((a, b) => a.end - b.end)) { const v = this.lowest(e.end); if (v !== value) steps.push([(value = v), e.end, e.release]) }
    for (const p of this.params) { p.cancelScheduledValues(t); for (const [v, at, s] of steps) p.setTargetAtTime(this.map(v), at, Math.max(0.001, s / 3)) }   // 95 % after s seconds
  }
}

// One impulse response per arena: early reflections from its geometry, tail from
// a recorded response, or from decaying noise while no recording exists.
// Energy is normalised, so `level` is the wet level for a dry level of 0 dB.
export function impulse(def, tail, rate, make, seed = 7) {
  const early = def.early || [], pre = (def.predelay ?? 0) / 1000
  const length = Math.ceil(rate * Math.max(0.05, pre + (tail ? tail.duration : (def.rt60 ?? 1) * 1.1), ...early.map((e) => e.ms / 1000 + 0.02)))
  const out = make(2, length, rate), rng = random(seed)
  for (let c = 0; c < 2; c++) {
    const d = out.getChannelData(c), at = Math.round(pre * rate)
    if (tail) d.set(tail.getChannelData(Math.min(c, tail.numberOfChannels - 1)).subarray(0, length - at), at)
    else {
      // Two bands with their own decay: highs die first in every real room.
      const low = def.rt60 ?? 1, high = low * (def.damping ?? 0.45), k = 1 - Math.exp((-2 * Math.PI * (def.split ?? 1800)) / rate); let lp = 0
      for (let i = at; i < length; i++) { const x = rng() * 2 - 1, t = (i - at) / rate; lp += k * (x - lp); d[i] = lp * 10 ** ((-3 * t) / low) + 0.45 * (x - lp) * 10 ** ((-3 * t) / high) }
    }
    let e = 0; for (const x of d) e += x * x
    const n = Math.sqrt(1 / (e || 1)) * gain(def.tail ?? 0)
    for (let i = 0; i < length; i++) d[i] *= n
    for (const r of early) {
      // A wall is a delayed copy whose highs are softened by the material.
      const pan = clamp(r.pan ?? 0, -1, 1), side = Math.cos(((c ? 1 - pan : 1 + pan) * Math.PI) / 4) * gain(r.db ?? -6), k = 1 - Math.exp((-2 * Math.PI * (r.lowpass ?? 6000)) / rate)
      for (let i = Math.round((r.ms / 1000) * rate), v = side * k; i < length && Math.abs(v) > 1e-6; i++, v *= 1 - k) d[i] += v
    }
  }
  return out
}

export class Mixer {
  constructor(ctx, mix, { worklet, volumes = {}, meter = 0, onmeter } = {}) {
    this.ctx = ctx; this.mix = mix; this.volumes = { master: 1, ...volumes }; this.buses = {}; this.rooms = []
    const t = ctx.currentTime, node = (v = 1, to) => { const g = ctx.createGain(); g.gain.value = v; if (to) g.connect(to); return g }
    this.node = node
    this.out = node(1); this.out.connect(ctx.destination)
    this.master = node(gain(mix.master?.gain ?? 0) * this.volumes.master ** 2)
    this.limit(worklet, meter, onmeter)
    this.world = node(1, this.master); this.direct = node(1, this.master)
    this.roomIn = node(1)
    for (const name of BUSES) {
      const def = mix.buses?.[name] || {}, level = this.level(name)
      const low = ctx.createBiquadFilter(); low.type = 'lowpass'; low.frequency.value = OPEN; low.Q.value = Math.SQRT1_2
      const fader = node(level, WORLD.has(name) ? this.world : this.direct), duck = node(1, fader); low.connect(duck)
      const sendFader = node(level * gain(def.send ?? -96), this.roomIn), send = node(1, sendFader)
      this.buses[name] = { in: low, send, fader, sendFader, def, duck: new Hold([duck.gain, send.gain], 0, gain), cut: new Hold([low.frequency], OPEN, (v) => v) }
    }
    this.states = new Set()
  }
  level(name) { return gain(this.mix.buses?.[name]?.gain ?? 0) * (this.volumes[name] ?? 1) ** 2 }
  limit(worklet, meter, onmeter) {
    const { ctx, mix } = this, ceiling = mix.master?.ceiling ?? -1.3
    if (worklet) try {
      const n = new AudioWorkletNode(ctx, 'kb-limiter', { numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [2], processorOptions: { ceiling, meter, ...mix.master?.limiter } })
      if (onmeter) n.port.onmessage = (e) => onmeter(e.data)
      this.master.connect(n); n.connect(this.out); this.worklet = n; this.limiter = 'worklet'; return
    } catch {}
    // Fallback. The node adds make-up gain by itself (spec: (1 / gain at 0 dBFS) ^ 0.6); take it out again,
    // and let a shaper catch what the 2 ms attack lets through.
    const c = ctx.createDynamicsCompressor(), T = -5, R = 20
    c.threshold.value = T; c.ratio.value = R; c.knee.value = 0; c.attack.value = 0.002; c.release.value = 0.12
    const undo = this.node(gain(0.6 * (T - T / R))), clip = ctx.createWaveShaper(), top = gain(ceiling), curve = new Float32Array(4097)
    for (let i = 0; i < curve.length; i++) curve[i] = clamp(i / 2048 - 1, -top, top)
    clip.curve = curve; this.master.connect(c); c.connect(undo); undo.connect(clip); clip.connect(this.out); this.limiter = 'compressor'
  }
  setVolume(name, v) {
    this.volumes[name] = clamp(v); const t = this.ctx.currentTime
    if (name === 'master') return this.master.gain.setTargetAtTime(gain(this.mix.master?.gain ?? 0) * clamp(v) ** 2, t, 0.02)
    const b = this.buses[name]; b.fader.gain.setTargetAtTime(this.level(name), t, 0.02); b.sendFader.gain.setTargetAtTime(this.level(name) * gain(b.def.send ?? -96), t, 0.02)
  }
  mute(on) { this.out.gain.setTargetAtTime(on ? 0 : 1, this.ctx.currentTime, 0.01) }
  gate(open, time = 0.03) { this.world.gain.setTargetAtTime(open ? 1 : 0, this.ctx.currentTime, time) }
  duck(t, list) { for (const d of list || []) this.buses[d.bus]?.duck.add(t, d.db, d) }
  // Named mix states from mix.json: { "ko": { "attack": .02, "release": .8, "music": { "db": -20, "lowpass": 500 } } }
  state(name, on, t = this.ctx.currentTime) {
    const s = this.mix.states?.[name]; if (!s || on === this.states.has(name)) return
    on ? this.states.add(name) : this.states.delete(name)
    for (const bus of BUSES) {
      const b = this.buses[bus], d = s[bus], o = { attack: s.attack, release: s.release, key: name }; if (!d) continue
      if (d.db) on ? b.duck.add(t, d.db, o) : b.duck.drop(t, name, s.release)
      if (d.lowpass) on ? b.cut.add(t, d.lowpass, o) : b.cut.drop(t, name, s.release)
    }
  }
  room(def, tail, fade = 0.5) {
    const { ctx } = this, t = ctx.currentTime
    for (const r of this.rooms) { r.gain.gain.setTargetAtTime(0, t, fade / 3); r.until ??= t + fade * 2 }
    if (!def) return
    const conv = ctx.createConvolver(); conv.normalize = false
    conv.buffer = impulse(def, tail, ctx.sampleRate, (c, n, r) => ctx.createBuffer(c, n, r))
    const g = this.node(0, this.world); g.gain.setTargetAtTime(gain(def.level ?? -12), t, fade / 3)
    this.roomIn.connect(conv); conv.connect(g); this.rooms.push({ conv, gain: g })
  }
  sweep(t) { this.rooms = this.rooms.filter((r) => { if (!(r.until < t)) return true; this.roomIn.disconnect(r.conv); r.conv.disconnect(); r.gain.disconnect(); return false }) }
  close() { this.worklet?.port.postMessage('stop'); this.out.disconnect() }
}
