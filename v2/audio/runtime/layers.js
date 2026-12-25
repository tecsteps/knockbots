// Sounds that run all the time and follow the state: drives, servos, pumps, wind.
//   loop     a recording made seamless by bank.loop(); pitch, gain and filter follow parameters
//   grain    short overlapping pieces of one recording; a parameter chooses the place in it,
//            so a recorded run-up of a motor can be "driven" back and forth.
//            With grain.fade the pieces are long passages of a bed: full level, `fade` seconds of
//            overlap, each at another place than the last ones, so no period can be recognised
//   scatter  a one-shot sound at random moments with a rate per second
import { curve, gain, modulate, ratio } from './core.js'
const HANN = Float32Array.from({ length: 65 }, (_, i) => 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / 64))
const RISE = Float32Array.from({ length: 33 }, (_, i) => Math.sin((Math.PI * i) / 64)), FALL = Float32Array.from(RISE).reverse()

export class Layers {
  constructor({ bank, mixer, voices, space, rng, life, victory }) { Object.assign(this, { bank, mixer, voices, space, rng, life, victory }); this.list = []; this.starved = 0 }
  set(owner, defs) { this.clear(owner); for (const def of defs || []) this.list.push({ owner, def, bus: def.bus ?? (owner === 'arena' ? 'ambience' : 'machines'), quiet: 0, last: {} }) }
  clear(owner, fade = 0.15) { const t = this.mixer.ctx.currentTime; this.list = this.list.filter((l) => (owner === undefined || l.owner === owner ? (this.halt(l, t, fade), false) : true)) }
  halt(l, t, fade) { if (!l.src && !l.out) return; l.out.gain.cancelScheduledValues(t); l.out.gain.setTargetAtTime(0, t, fade / 4); l.src?.stop(t + fade * 2); const nodes = l.nodes; l.src = l.out = null; l.last = {}; (this.dying ??= []).push([t + fade * 2 + 0.2, nodes]) }
  // value, seconds; skips changes nobody can hear so that automation lists stay short
  follow(l, name, param, v, time, t, eps) { const last = l.last[name]; if (last !== undefined && Math.abs(v - last) <= eps * Math.max(1e-4, Math.abs(last))) return; if (last === undefined) param.setValueAtTime(v, t); else param.setTargetAtTime(v, t, Math.max(0.004, time / 3)); l.last[name] = v }
  frame(t, dt, sides, world) {
    if (this.dying?.length) this.dying = this.dying.filter(([at, nodes]) => at > t || void nodes.forEach((n) => n.disconnect()))
    const bent = [0, 1].map((i) => this.victory?.bend(i))
    for (const l of this.list) {
      const { def } = l, bow = bent[l.owner], s = typeof l.owner === 'number' ? sides[l.owner] : null, read = (p) => s?.[p] ?? world[p] ?? 0
      if (def.mode === 'scatter') {
        if (s && this.victory?.on && this.victory.run.side !== l.owner) continue        // the loser lies still while the winner has the stage
        const rate = (typeof def.every === 'number' ? 1 / def.every : modulate(def.every, read)) * (world.time > 0.1 ? 1 : 0)
        if (t >= (l.next ?? 0) && this.rng() < rate * dt) { l.next = t + (def.gap ?? 0.15); const x = def.at ? def.at[0] + (this.rng() - 0.5) * (def.at[3] ?? 0) : s?.x ?? 0; this.voices.play(def.sound, { name: 'scatter', side: s ? l.owner : -1, tick: -1, x, y: def.at?.[1] ?? 1, z: def.at?.[2] ?? 0, params: { energy: 0.3 + 0.5 * this.rng() }, tags: {} }, t, s ?? {}, world) }
        continue
      }
      const way = def.follow ? this.life?.at(def.follow) : def.at, p = way ? this.space.at(...way) : s ? this.space.at(s.x, s.y + 1.1) : { pan: 0, db: 0, cutoff: 2e4 }
      const c = this.bank.clip(def.clip); if (!c) continue
      const db = (c.info.gain ?? 0) + (def.gain ?? 0) + modulate(def.by?.gain, read) + p.db + (bow?.[0] ?? 0)
      l.quiet = db < -60 ? l.quiet + dt : 0
      if (l.quiet > 0.5) { this.halt(l, t, 0.1); continue }                       // inaudible: no source running
      if (!l.out) { if (db < -60) continue; this.start(l, t) }
      // Machines sag with time itself: hit stop holds them, slow motion lowers them.
      const slow = (0.35 + 0.65 * Math.max(0, world.time)) ** (def.slow ?? (l.owner === 'arena' ? 0 : 0.5)), rate = ratio((def.pitch ?? 0) + modulate(def.by?.pitch, read) + (bow?.[1] ?? 0)) * slow
      const up = def.attack ?? 0.04, down = def.release ?? 0.18, g = gain(db)
      this.follow(l, 'gain', l.out.gain, g, l.last.gain === undefined || g > l.last.gain ? up : down, t, 0.02)
      this.follow(l, 'pan', l.pan.pan, Math.max(-1, Math.min(1, p.pan + (def.pan ?? 0))), 0.06, t, 0.02)
      const low = Math.min(def.lowpass ?? 2e4, p.cutoff, modulate(def.by?.lowpass, read, -1)); if (l.low) this.follow(l, 'low', l.low.frequency, low, def.smooth ?? 0.08, t, 0.03)
      if (def.mode === 'grain') this.grains(l, c, rate, read, t); else this.follow(l, 'rate', l.src.playbackRate, rate, def.smooth ?? 0.08, t, 0.002)
    }
  }
  start(l, t) {
    const { ctx } = this.mixer, { def } = l, out = ctx.createGain(), pan = ctx.createStereoPanner(), low = def.lowpass || def.by?.lowpass || typeof l.owner === 'number' ? ctx.createBiquadFilter() : null
    l.nodes = [out, pan]; l.out = out; l.pan = pan; l.low = low; l.last = {}
    out.gain.setValueAtTime(0, t); l.last.gain = 0
    let head = out; if (low) { low.type = 'lowpass'; low.Q.value = Math.SQRT1_2; low.connect(out); l.nodes.push(low); head = low }
    if (def.highpass) { const h = ctx.createBiquadFilter(); h.type = 'highpass'; h.frequency.value = def.highpass; h.connect(head); l.nodes.push(h); head = h }
    out.connect(pan); this.voices.send(pan, this.mixer.buses[l.bus], def.wet, l.nodes); l.head = head
    if (def.mode === 'grain') { l.next = t; return }
    const src = ctx.createBufferSource(); src.buffer = this.bank.loop(def.clip, def.xfade); src.loop = true; src.connect(head)
    src.start(t, this.rng() * src.buffer.duration); l.src = src; l.nodes.push(src)        // two equal robots never run in phase
  }
  passages(l, c, rate, t) {
    const { ctx } = this.mixer, { size = [12, 24], fade = 2, ahead = 0.1 } = l.def.grain
    if (l.next < t) l.next = t
    while (l.next < t + ahead) {
      const [lo, hi] = Array.isArray(size) ? size : [size, size], long = Math.min(lo + (hi - lo) * this.rng(), (c.end - c.onset) / rate / 2), span = c.end - c.onset - long * rate
      let at = 0, best = -1; for (let k = 0; k < 6; k++) { const x = span * this.rng(), far = Math.min(...(l.places ?? [-1e3]).map((p) => Math.abs(p - x))); if (far > best) { best = far; at = x } }       // far from the last places
      l.places = [...(l.places ?? []), at].slice(-3)
      const src = ctx.createBufferSource(), g = ctx.createGain(), first = l.last.passage === undefined; l.last.passage = 1; src.buffer = c.buffer; src.playbackRate.value = rate; src.connect(g); g.connect(l.head)
      if (!first) { g.gain.value = 0; g.gain.setValueCurveAtTime(RISE, l.next, fade) }                    // the layer's own attack opens the first one
      g.gain.setValueCurveAtTime(FALL, l.next + long - fade, fade); src.start(l.next, c.onset + at); src.stop(l.next + long); src.onended = () => g.disconnect(); l.nodes.push(src)
      l.next += long - fade
    }
  }
  grains(l, c, rate, read, t) {
    if (l.def.grain?.fade) return this.passages(l, c, rate, t)
    const { ctx } = this.mixer, o = l.def.grain || {}, size = o.size ?? 0.12, step = size / (o.overlap ?? 2), ahead = o.ahead ?? 0.07
    if (l.next < t - 0.001) { if (l.next < t - step) this.starved++; l.next = t }
    while (l.next < t + ahead) {
      const span = c.end - c.onset - size * rate, at = c.onset + Math.max(0, Math.min(span, span * curve(l.def.position.curve, read(l.def.position.param)) + (this.rng() - 0.5) * (o.jitter ?? 0.05)))
      const src = ctx.createBufferSource(), g = ctx.createGain(); g.gain.value = 0; src.buffer = c.buffer; src.playbackRate.value = rate; src.connect(g); g.connect(l.head)
      g.gain.setValueCurveAtTime(HANN, l.next, size); src.start(l.next, at, size * rate + 0.01); src.stop(l.next + size); src.onended = () => g.disconnect()
      l.next += step * (1 + (this.rng() - 0.5) * 0.12)
    }
  }
}
