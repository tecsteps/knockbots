// The mouth: turns the orders of mind.js into sound on the audio clock. Works on any AudioContext, also on an OfflineAudioContext (films, tests).
// Two clocks: behaviour time (home.time, the clock of his body) and audio time. Every frame says how they lie to each other. A line is planned in behaviour time,
// handed to the audio clock at the last moment (a sentence that is not out yet waits when a picture is late) and corrected until then, so a slow picture never pulls words and movements apart.
import { Mind } from './mind.js'
import { WITHIN } from './rules.js'
import { speechBus, fit } from './bus.js'

const EARLY = .012, clamp = (x, a, b) => Math.max(a, Math.min(b, x)), STAY = 75 // seconds of decoded sound that is kept beside the first set

export class Player {
  // clock: () => behaviour time   body: d => {}   level, puff and what he is saying, every frame   see: seconds from the drawing of a picture until it is seen
  constructor({ script, clock, body, load, random, world, memory, keep, see = .02, latency }) {
    this.script = script; this.clock = clock; this.body = body || (() => {}); this.load = load; this.see = see; this.latency = latency; this.items = []; this.buffers = new Map(); this.bytes = new Map(); this.used = []; this.log = []; this.level = 0; this.volume = 1; this.muted = false; this.puffAt = -9; this.map = null; this.pace = .02; this.last = 0
    this.mind = new Mind({ script, random, world, memory, act: (what, d) => this.act(what, d), ready: (id, c) => !this.ctx || (c ? [c] : this.mind.clips.get(id)).some(c => this.bytes.has(c.file) || this.buffers.has(c.file)) }); this.keep = keep || (() => {}); this.mind.quiet = true
  }
  // ---------- files
  async fetch(which) { for (const c of this.script.clips) if (c.load === which && !this.bytes.has(c.file) && !this.buffers.has(c.file)) try { this.bytes.set(c.file, await this.load(c.file)); if (which === 'first' && this.warm) await this.decode(c) } catch (e) { this.failed = e } } // a missing file only means that he does not say that line
  async decode(c) {
    if (this.buffers.has(c.file)) return this.buffers.get(c.file); const raw = this.bytes.get(c.file); if (!raw) return null
    const job = (this.warm || this.ctx).decodeAudioData(raw.slice(0)).then(b => { this.buffers.set(c.file, b); return b }, () => { this.buffers.delete(c.file); this.bytes.delete(c.file); return null }); this.buffers.set(c.file, job)
    if (c.load !== 'first') { this.used = this.used.filter(u => u !== c); this.used.push(c); let s = 0; for (let i = this.used.length - 1; i >= 0; i--) if ((s += this.used[i].seconds) > STAY && !this.items.some(x => x.clip === this.used[i])) this.buffers.delete(this.used.splice(i, 1)[0].file) } return job
  }
  // ---------- sound on
  use(ctx) { this.ctx = ctx; this.bus = speechBus(ctx, ctx.destination); this.out = this.bus.in; this.set(); this.map = null }
  set() { if (this.ctx && this.out) this.bus.volume(this.muted ? 0 : this.volume) }
  event(name, d) { this.mind.event(name, d || {}, this.clock()); if (name === 'bit') this.prepare((d.name || '').split('.')[0]) }
  prepare(bit) { if (this.ctx) for (const l of this.mind.lines) if ((WITHIN[bit] || [bit]).includes(l.bit.split(':')[0]) && l.cue.offset < .5) for (const c of this.mind.clips.get(l.id) || []) this.decode(c) } // what may have to come at once

  // ---------- orders
  act(what, d) {
    if (what === 'keep') return this.keep(); if (!this.ctx) return
    if (what === 'cut') { const i = this.items.find(x => x.order === d.item); if (i) { i.cut = { at: Math.max(d.at, 0), fade: d.fade }; this.stop(i) } return }
    const o = d.item, c = o.clip, i = { order: o, clip: c, id: o.id, take: o.take, buffer: null, voices: [] }
    // pieces: [behaviour time of the first sound, where it starts in the file, where it ends]
    if (o.parts) i.pieces = o.parts.map((p, k) => ({ at: p.at, from: c.lead + p.from, to: k < o.parts.length - 1 ? c.lead + p.to : c.seconds, pre: k ? EARLY : c.lead }))
    else i.pieces = [{ at: o.from, from: c.lead + o.skip, to: c.seconds, pre: o.skip ? EARLY : c.lead }]
    this.items.push(i); const b = this.buffers.get(c.file); if (b && !b.then) i.buffer = b; else this.decode(c).then(b => { i.buffer = b; if (!b) this.items.splice(this.items.indexOf(i), 1) })
  }
  stop(i) { const { at, fade } = i.cut, t = Math.max(this.audio(at), this.ctx.currentTime); for (const v of i.voices) if (!v.ended) {
    if (v.start > t) { try { v.src.stop() } catch {} v.ended = true; continue } const g = v.g.gain; g.cancelScheduledValues(t); g.setValueAtTime(v.level, t); g.linearRampToValueAtTime(0, t + fade); v.src.stop(t + fade + .01); v.stop = t }
    i.done = this.audio(at) + fade + .02; for (const p of i.pieces) if (!p.on && p.at > at - .05) p.dead = true } // an end that is planned before the sound has begun leaves the beginning alone

  // ---------- the two clocks
  audio(t) { return (this.map ? t + this.map.off : this.ctx.currentTime) }
  sync() { // smoothed: the audio clock moves in steps, pictures come unevenly
    const raw = this.ctx.currentTime - this.clock() - this.lag(), m = this.map, now = this.ctx.currentTime; if (!m || Math.abs(raw - m.off) > .12) return void (this.map = { off: raw, rate: m?.rate || 0, t: now })
    const dt = now - m.t; if (dt <= 0) return; const e = raw - (m.off + m.rate * dt), jump = Math.abs(e) > .028; m.off += m.rate * dt + (jump ? .85 : .16) * e; if (!jump) m.rate = clamp(m.rate + .02 * e / Math.max(dt, .008), -.2, 1); m.t = now // a stutter is not a slower pace: follow at once
  }
  // sound reaches the ear later than it is played (little in a laptop, much over Bluetooth), the picture reaches the eye later than it is drawn
  lag() { return this.latency ?? clamp((this.ctx.outputLatency || this.ctx.baseLatency || 0) - this.see, -.03, .4) }

  // Pictures were dropped in the middle of a sentence, so his body is behind: the next part ("...It's loose.") waits for it in the pause, where nobody hears the seam
  rest(i, p, v, now) {
    if (i.cut || i.order.parts || v.ended) return; const c = i.clip, rate = v.rate; c.rests ??= c.beats.map(b => { let q = Math.floor((c.lead + b) * this.script.levelHz), a = q; for (let k = q; k > q - .2 * this.script.levelHz && k > 0; k--) if (+c.level[k] < +c.level[a]) a = k; return (a + .5) / this.script.levelHz })
    for (let k = 1; k < c.beats.length; k++) {
      const from = c.lead + c.beats[k], cut = Math.min(c.rests[k], from - EARLY), end = v.start + (cut - v.from) / rate; if (cut < v.from + .1 || from > p.to - .05 || end < now + .03 || +c.level[cut * this.script.levelHz | 0] > 2) continue; if (end > now + .12) return
      const at = p.at + (from - p.from) / rate; if (this.audio(at) - (from - cut) / rate - end < .07) continue
      const g = v.g.gain; g.setValueAtTime(v.level, end - .02); g.linearRampToValueAtTime(0, end); v.src.stop(end + .002); v.end = end; i.pieces.push({ at, from, to: p.to, pre: from - cut, rest: true }); p.to = cut; return
    }
  }

  // ---------- every frame, after his body has moved
  frame() {
    const m = this.mind, t = this.clock(); if (!this.ctx || this.ctx.state === 'suspended' && !this.offline) { m.tick(t); return this.show(0) }
    this.sync(); m.tick(t); const now = this.ctx.currentTime; if (now - this.last < 2) this.pace = Math.max(now - this.last, this.pace * .96); this.last = now
    const ahead = clamp(.03 + 2.5 * this.pace, .07, .14) // what is with the sound card already cannot wait for a picture that hangs: hand it over as late as the pictures allow
    for (const i of this.items) if (i.buffer && !(i.done < now)) for (const p of i.pieces) if (!p.dead) {
      const at = this.audio(p.at), rate = i.order.rate, begin = at - p.pre / rate
      if (p.on) { const v = p.on; if (now < v.start - .03 && Math.abs(begin - v.start) > .005) { try { v.src.stop() } catch {} v.src.disconnect(); i.voices.splice(i.voices.indexOf(v), 1); p.on = null } else { if (i.order.line.kind === 'tune' || i.id === 'dance_hum') { const drift = clamp((v.start + (p.pre) / rate - at) * .6, -.05, .05); if (now > v.start && Math.abs(drift) > .012) v.src.playbackRate.setTargetAtTime(rate * (1 + drift), now, .1) } else if (i.order.line.kind === 'line') this.rest(i, p, v, now); continue } }
      if (begin > now + ahead) continue
      // late: the start of the file is only air and a coupling; that is what gets lost, not the beginning of the word
      const late = Math.max(0, now + .003 - begin), held = i.order.held; if (p.rest ? false : held ? late > (p.to - p.from) / rate - .15 : late > p.pre / rate + Math.max(0, this.lag()) + (i.order.line.cue.offset > .3 ? .25 : .1)) { p.dead = true; if (!i.voices.length) i.missed = true; continue }
      const skip = held ? late : Math.min(late, p.pre / rate + .02), src = this.ctx.createBufferSource(), g = this.ctx.createGain(), start = begin + late, from = p.from - p.pre + skip * rate, cutIn = p.pre === EARLY || skip > p.pre / rate - .01
      src.buffer = i.buffer; src.playbackRate.value = rate; if (i.clip.loop) { src.loop = true; src.loopStart = 0; src.loopEnd = i.clip.length } src.connect(g); g.connect(this.out); const level = fit(i.clip)
      if (cutIn) { g.gain.setValueAtTime(0, start); g.gain.linearRampToValueAtTime(level, start + .008) } else g.gain.setValueAtTime(level, start)
      if (i.clip.loop) src.start(start, from % i.clip.length); else { src.start(start, from); const end = start + (p.to - from) / rate; if (p.to < i.clip.seconds) { g.gain.setValueAtTime(level, end - .012); g.gain.linearRampToValueAtTime(0, end) } src.stop(end + .002) }
      if (i.cut) { const f = Math.max(start, this.audio(i.cut.at)); g.gain.setValueAtTime(level, f); g.gain.linearRampToValueAtTime(0, f + i.cut.fade); src.stop(f + i.cut.fade + .01) }
      const v = { src, g, start, from, rate, level, end: i.clip.loop ? Infinity : start + (p.to - from) / rate, p }; p.on = v; i.voices.push(v)
      if (i.order.fade) { const f = Math.max(start, this.audio(i.order.fade - .35)); g.gain.setValueAtTime(level, f); g.gain.linearRampToValueAtTime(0, f + .35); v.end = f + .36 } if (i.cut) v.stop = this.audio(i.cut.at)
    }
    let level = 0, puff = false, word = null; const heard = now - this.lag() // the moment that is seen with this picture
    for (const i of this.items) for (const v of i.voices) if (heard >= v.start && heard < Math.min(v.end, v.stop ?? Infinity)) {
      let pos = v.from + (heard - v.start) * v.rate; if (i.clip.loop) pos %= i.clip.length; level = Math.max(level, +(i.clip.level[pos * this.script.levelHz | 0] || 0) / 9)
      if (!v.noted && heard >= v.start + v.p.pre / v.rate - .02) { v.noted = true; if (t - this.puffAt > .35 && i.order.line.kind !== 'tune') { this.puffAt = t; puff = true } }
      if (i.order.line.kind !== 'sound' || i.clip.sub) { const b = i.clip.beats; if (!i.beat && i.beat !== 0) i.beat = -1; while (i.beat < b.length - 1 && pos >= i.clip.lead + b[i.beat + 1] - .03) i.beat++; if (i.beat >= 0 && pos < i.clip.lead + i.clip.length + .05) word = i }
    }
    this.said = word; for (const i of [...this.items]) if (i.done ? now > i.done : i.missed || i.voices.length && i.pieces.every(p => p.on || p.dead) && i.voices.every(v => now > v.end)) { this.items.splice(this.items.indexOf(i), 1); for (const v of i.voices) this.note(i, v); i.gone = true }
    this.show(level, puff)
  }
  show(level, puff = false) { this.level += (level - this.level) * (level > this.level ? .75 : .32); if (this.level < .01) this.level = 0; this.body({ level: this.level, puff, speaking: this.speaking, line: this.said }) }
  // for checks: what was heard when, in both clocks. want = where the movement is, at = where his voice was
  note(i, v) { if (!v.p.on || v.dropped) return; const lost = Math.max(0, v.from - v.p.from) / v.rate; this.log.push({ id: i.id, take: i.take, want: v.p.at, start: v.start, first: v.start + (v.p.from - v.from) / v.rate + lost, from: v.from, rate: v.rate, end: Math.min(v.end, v.stop ?? Infinity), heard: v.start < (v.stop ?? Infinity) }); if (this.log.length > 400) this.log.shift() }
  // he is talking, or will be within a second: movements that must not talk over him ask this
  get speaking() { const t = this.mind.t; return !this.mind.quiet && this.mind.plan.some(i => i.line.kind === 'line' && !i.loop && i.from < t + 1.1 && i.to > t) }
  // words are in the air, or about to be: everything else steps back for exactly that long (audio/home/runtime/home.js)
  get talking() { const t = this.mind.t; return !this.mind.quiet && !this.muted && this.mind.plan.some(i => i.line.kind !== 'sound' && !i.loop && i.from < t + .16 && i.to > t - .1) }
  quiet(on) { this.mind.quiet = on; if (on) this.silence() }
  silence(fade = .06) { for (const o of [...this.mind.plan]) this.mind.drop(o, fade); this.mind.later.length = 0 }
}
