// Drop-in for runtime/music.js: same file name, class and methods. New: layers switch on
// the beat, tracks change on the beat, and an ending passes the ducking of the music bus. While metal hits metal the music opens a gap at 1 to 6 kHz.
// { "gain": -2, "length": 8.1356, "loopFrom": 1, "stems": { "base": [...], "fight": [...], "final": [...] },
//   "by": { "fight": { "param": "fight", "curve": [[0,-60],[1,0]] } },
//   "beat": 0.50847,                    seconds; without it everything switches at once, as before
//   "switch": { "fight": 1, "final": 4 },   beats: the grid on which a layer comes and goes
//   "result": { "win": "x_win", "lose": "x_lose", "draw": "x_draw" },   tracks, see GameAudio
//   "direct": true,                     endings: past duck and low-pass, volume setting still applies
//   "first": 10.9, "rise": 4 }          endings: seconds until the second segment starts, and how long that one takes to fade in
// A segment file may ring on past `length`; the tail overlaps the next one.
import { gain, modulate } from './core.js'
export class Music {
  constructor({ content, bank, mixer }) { Object.assign(this, { content, bank, mixer }); this.late = 0; this.playing = []
    const { ctx, buses } = mixer; this.gap = ctx.createBiquadFilter(); this.gap.type = 'peaking'; this.gap.frequency.value = 2500; this.gap.Q.value = 0.45; this.gap.gain.value = 0; this.gap.connect(buses.music.in)
  }
  // Makes room for a contact: `db` less around 2.5 kHz (about 1 to 6 kHz) for 0.12 s, then slowly back within 0.9 s, so
  // the band does not pump. What the bus already ducks counts: the two together never take more than `db`. Call it after the sounds of the event.
  carve(t, db = -4.5) { const g = this.gap.gain, left = Math.min(0, db - Math.min(0, this.mixer.buses.music.duck?.lowest?.(t + 0.01) ?? 0)); if (left > -0.5) return; g.cancelScheduledValues(t); g.setTargetAtTime(left, t, 0.006); g.setTargetAtTime(0, t + 0.12, 0.3) }
  // First grid line of n beats at or after t. The grid starts with the first segment.
  grid(t, n = 1) { const b = this.def?.beat; if (!b || this.origin === undefined || !n) return t; return this.origin + Math.ceil((t - this.origin) / (b * n) - 1e-3) * b * n }
  play(name, fade) {
    if (name === this.name) return
    const { ctx, buses } = this.mixer, t = ctx.currentTime, def = this.content.music?.[name], start = def?.direct ? t : this.grid(t)
    this.stop(fade ?? (def?.direct ? 0.35 : 0.8), start); this.name = name; this.def = def; if (!def) return
    this.out = this.mixer.node(0, def.direct ? buses.music.fader : this.gap); this.out.gain.setTargetAtTime(gain(def.gain ?? 0), t, def.direct ? 0.002 : 0.05); this.start = start; this.origin = undefined
    this.stems = Object.fromEntries(Object.keys(def.stems).map((k) => [k, this.mixer.node(def.by?.[k] ? 0 : 1, this.out)])); this.index = 0; this.current = undefined; this.next = 0; this.want(0)
  }
  want(i) { for (const s of Object.values(this.def.stems)) this.bank.stream(s[i]).catch(() => {}) }
  after(i) { const n = Object.values(this.def.stems)[0].length; return i + 1 < n ? i + 1 : Math.min(this.def.loopFrom ?? 0, n - 1) }
  stop(fade = 0.8, at = this.mixer.ctx.currentTime) {
    const now = this.mixer.ctx.currentTime
    if (this.out) { this.out.gain.setTargetAtTime(0, at, fade / 3); for (const p of this.playing) p.src.stop(at + fade * 2); const o = this.out; setTimeout(() => o.disconnect(), (at - now + fade * 2.5) * 1000 + 200) }
    for (const p of this.playing) this.bank.drop(p.id)
    this.playing = []; this.name = this.def = this.out = null
  }
  frame(t, world = {}) {
    const { def } = this; if (!def) return
    for (const [k, g] of Object.entries(this.stems)) if (def.by?.[k]) {
      const v = gain(modulate(def.by[k], (p) => world[p] ?? 0)); if (Math.abs(v - (g.want ?? -1)) <= 0.01) continue
      const at = Math.max(t, this.grid(t, def.switch?.[k])), up = v > (g.want ?? 0), smooth = def.beat ? (up ? 0.012 : 0.09) : 0.4       // up: the hit on the beat must keep its attack
      g.gain.cancelScheduledValues(t); g.gain.setTargetAtTime((g.want = v), Math.max(t, up && def.beat ? at - 0.03 : at), smooth)
    }
    this.playing = this.playing.filter((p) => { if (p.end > t) return true; p.src.disconnect(); if (![this.index, this.current].some((i) => Object.values(def.stems).some((s) => s[i] === p.id))) this.bank.drop(p.id); return false })
    if (this.next && this.next - t > 1.5) return
    const ids = Object.entries(def.stems).map(([k, s]) => [k, s[this.index]]); if (!ids.every(([, id]) => this.bank.buffers.has(id))) return
    if (this.next && this.next < t) this.late++
    const at = Math.max(this.next || this.start || 0, t + 0.01); if (!this.next || at > this.next) this.origin = at
    for (const [k, id] of ids) { const src = this.mixer.ctx.createBufferSource(), c = this.bank.clip(id); src.buffer = c.buffer; let to = this.stems[k]; if (def.rise && this.index === 1 && this.current === 0) { to = this.mixer.node(0, to); to.gain.setValueAtTime(0, at); to.gain.linearRampToValueAtTime(1, at + def.rise) } src.connect(to); src.start(at, Math.max(0, this.bank.lead)); this.playing.push({ src, id, end: at + c.buffer.duration }) }
    this.next = at + (this.index === 0 && def.first ? def.first : def.length); this.current = this.index; this.index = this.after(this.index); this.want(this.index)
  }
}
