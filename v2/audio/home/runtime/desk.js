// The mixing desk of the home page: recordings in two packs, one bus with the volume "effects", single sounds and sounds that go on.
//   play(family, { gain, semi, x, delay })      one of the takes of a family, never one that was heard lately; gain in dB, x = pixel on the page (places it left or right)
//   loop(family, { gain, semi, x } | null)      switches a running sound on, changes it, or lets it fade (null)
//   hush(seconds)                               everything that sounds dies away
export const db = g => 10 ** (g / 20)
const MOST = 14, SAME = 3
export class Desk {
  constructor({ ctx, volume, base }) {
    Object.assign(this, { ctx, volume, base }); this.buffers = {}; this.takes = {}; this.length = {}; this.last = {}; this.voices = []; this.loops = {}; this.log = []
    const c = this.limit = ctx.createDynamicsCompressor(); c.threshold.value = -7; c.ratio.value = 8; c.attack.value = .002; c.release.value = .12
    const e = this.end = ctx.createWaveShaper(), curve = new Float32Array(2049); for (let i = 0; i < 2049; i++) { const x = (i / 1024 - 1) * 2, a = Math.abs(x); curve[i] = Math.sign(x) * (a < .7 ? a : .7 + .25 * Math.tanh((a - .7) / .25)) } e.curve = curve; const half = ctx.createGain(); half.gain.value = .5; c.connect(half).connect(e).connect(ctx.destination) // whatever comes at once, it never clips
    this.fx = ctx.createGain(); this.fx.connect(c); const G = () => { const g = ctx.createGain(); g.connect(this.fx); return g }; this.under = G(); this.hit = G(); this.big = G(); this.room = ctx.createGain(); this.room.connect(this.under); this.level()
    // under: whatever only accompanies him (steps, joints, eye, letters, steam, the menu)   hit: clicks on him   big: the few moments that may cover everything (bang, burst, flash); only what still rings of them after .4 s makes room
  }
  level() { this.fx.gain.setTargetAtTime(.74 * this.volume() ** 1.2, this.ctx.currentTime, .015) }
  // his words come first: 300 Hz to 4 kHz belong to him while he says them. Quick down, slow up
  speech(on) { if (on === this.said) return; this.said = on; const t = this.ctx.currentTime; for (const [g, low] of [[this.under, .33], [this.hit, .28], [this.big, .3]]) { g.gain.cancelScheduledValues(t); g.gain.setTargetAtTime(on ? low : 1, on && g === this.big ? Math.max(t, (this.bigAt ?? -9) + .4) : t, on ? .035 : .35) } }
  // one of the few: it is heard in full, also when he is just talking
  bang(t) { this.bigAt = t; if (!this.said) return; const g = this.big.gain; g.cancelScheduledValues(t); g.setTargetAtTime(1, t, .003); g.setTargetAtTime(.3, t + .4, .05) }
  // decoding needs no permission, so everything is ready before the first click
  async load(name) {
    const [index, bin] = await Promise.all([fetch(this.base + name + '.json').then(r => r.json()), fetch(this.base + name + '.bin').then(r => r.arrayBuffer())]), off = new OfflineAudioContext(1, 1, 48000)
    await Promise.all(Object.entries(index).map(async ([n, [a, l, sec]]) => { const b = await off.decodeAudioData(bin.slice(a, a + l)); this.buffers[n] = b; this.length[n] = sec || b.duration; const f = n.slice(0, n.lastIndexOf('_')); (this.takes[f] ??= []).push(n) }))
  }
  pick(family) { const t = this.takes[family]; if (!t) return null; const old = (this.last[family] ??= []), n = t.filter(x => !old.includes(x)); const id = n[Math.floor(Math.random() * n.length)]; old.push(id); if (old.length > t.length / 2) old.shift(); return id }
  pan(x) { if (x == null) return null; const p = this.ctx.createStereoPanner(); p.pan.value = Math.max(-.7, Math.min(.7, (x / innerWidth * 2 - 1) * .7)); return p }
  play(family, { gain = 0, semi = 0, x, delay = 0, out = this.room } = {}) {
    const id = this.pick(family), c = this.ctx, t = c.currentTime; if (!id) return null; if (out === this.big) this.bang(t + delay)
    if (c.state !== 'running') { if (!navigator.userActivation?.hasBeenActive && !window.kb?.awake || document.hidden) return null; c.resume().catch(() => {}) }
    this.voices = this.voices.filter(v => v.end > t); const same = this.voices.filter(v => v.family === family); if (same.length >= SAME) this.drop(same[0]); if (this.voices.length >= MOST) this.drop(this.voices[0])
    const s = c.createBufferSource(), g = c.createGain(), p = this.pan(x), rate = 2 ** (semi / 12); s.buffer = this.buffers[id]; s.playbackRate.value = rate; g.gain.value = db(gain); s.connect(g); p ? (g.connect(p), p.connect(out)) : g.connect(out); s.start(t + delay); s.onended = () => { g.disconnect(); p?.disconnect() }
    const v = { id, family, g, s, level: db(gain), end: t + delay + this.length[id] / rate }; this.voices.push(v); this.note(family, id); return v
  }
  drop(v, fall = .03) { const t = this.ctx.currentTime; v.g.gain.cancelScheduledValues(t); v.g.gain.setTargetAtTime(0, t, fall); try { v.s.stop(t + fall * 6) } catch {} this.voices = this.voices.filter(o => o !== v) }
  loop(family, o) {
    const c = this.ctx, t = c.currentTime; let l = this.loops[family]
    if (!o) { if (l) { l.g.gain.cancelScheduledValues(t); l.g.gain.setTargetAtTime(0, t, l.fall); l.s.stop(t + l.fall * 6); delete this.loops[family] } return }
    if (!l) { const id = this.pick(family); if (!id || c.state !== 'running') return; const s = c.createBufferSource(), g = c.createGain(); s.buffer = this.buffers[id]; s.loop = true; s.loopEnd = this.length[id]; g.gain.value = 0; s.connect(g); g.connect(this.room); s.start(t, Math.random() * this.length[id]); s.onended = () => g.disconnect(); l = this.loops[family] = { s, g, fall: o.fall ?? .08 }; this.note(family, id) }
    l.g.gain.setTargetAtTime(db(o.gain ?? 0), t, o.rise ?? .03); l.s.playbackRate.setTargetAtTime(2 ** ((o.semi ?? 0) / 12), t, .03)
  }
  hush(fall = .02) { for (const v of [...this.voices]) this.drop(v, fall); for (const f in this.loops) { this.loops[f].fall = fall; this.loop(f, null) } }
  note(family, id) { this.log.push({ what: family, id, at: performance.now() }); if (this.log.length > 300) this.log.shift() }
}
