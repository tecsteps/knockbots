// The tune of the home page and of the menus: two layers and an angry part, in pieces of four bars, decoded just before they are needed.
//   base while nothing happens, base + play when somebody plays with him, angry when he is. Every change falls on a bar line.
//   The shatter stops it dead; after his whistling it comes back with the saxophone riff. Switched off, it runs down like a record.
//   beat()  { bpm, beat (counted from the first bar, with fraction), bar, next (seconds to the next beat), part } or null while it is silent
const PAGES = /^(home|select|arena|settings|credits)$/, AHEAD = 1.6
export class Music {
  constructor({ ctx, kb, base }) {
    Object.assign(this, { ctx, kb, base }); const G = v => { const g = ctx.createGain(); g.gain.value = v; return g }
    this.low = ctx.createBiquadFilter(); this.low.type = 'lowpass'; this.low.frequency.value = 20000; this.low.Q.value = .4; this.duck = G(1); this.page = G(0); this.vol = G(0); this.press = G(1); this.low.connect(this.duck).connect(this.press).connect(this.page).connect(this.vol).connect(ctx.destination); this.level()
    this.layer = { base: G(1), play: G(0), angry: G(0) }; for (const k in this.layer) this.layer[k].connect(this.low); this.on = false; this.now = 'base'; this.live = []; this.cache = new Map(); this.log = []
  }
  async load() { const m = await (await fetch(this.base + 'music.json')).json(); this.bin = await (await fetch(this.base + 'music.bin')).arrayBuffer(); this.bar = m.beats * 60 / m.bpm; this.len = m.bars * this.bar; this.m = m; this.decode('base', 0); this.decode('play', 0) }
  dip() { const g = this.press.gain, t = this.ctx.currentTime; g.cancelScheduledValues(t); g.setTargetAtTime(.4, t, .006); g.setTargetAtTime(1, t + .3, .14) } // a click on him
  level() { this.vol.gain.setTargetAtTime(.42 * this.kb.volume('music') ** 1.2, this.ctx.currentTime, .03) }
  decode(k, i) { const id = k + i; let p = this.cache.get(id); if (p) return p; const [a, l] = this.m.parts[k][i], off = this.off ??= new OfflineAudioContext(2, 1, 48000), e = { b: null }; e.p = off.decodeAudioData(this.bin.slice(a, a + l)).then(b => { e.b = b }, () => {}); this.cache.set(id, e); if (this.cache.size > 9) this.cache.delete(this.cache.keys().next().value); return e }
  // ---------- the clock: piece `i` of the band starts at `at`
  piece(k, i, at, spin = 0) {
    const e = this.decode(k, i); if (!e.b) return false; const c = this.ctx, s = c.createBufferSource(), g = c.createGain(), lap = this.m.lap, end = at + this.len + (spin ? spin * .45 : 0), x = .008
    s.buffer = e.b; s.connect(g); g.connect(this.layer[k]); const from = Math.max(c.currentTime, at - x); g.gain.setValueAtTime(0, from); g.gain.linearRampToValueAtTime(1, Math.max(from + .001, at)); g.gain.setValueAtTime(1, end - .001); g.gain.linearRampToValueAtTime(0, end + x)
    if (spin) { s.playbackRate.setValueAtTime(.1, from); s.playbackRate.linearRampToValueAtTime(1, from + spin) } s.start(from, lap - (at - from)); s.stop(end + x + .01); s.onended = () => { g.disconnect(); this.live = this.live.filter(o => o.s !== s) }; this.live.push({ s, g, k, at, end }); return true
  }
  begin(i, spin = 0) { const at = this.ctx.currentTime + .04; const e = ['base', 'play'].map(k => this.decode(k, i)); if (!e.every(x => x.b)) return false; for (const k of ['base', 'play']) this.piece(k, i, at, spin); this.zero = at + spin * .45 - i * this.len; this.next = i + 1; this.now = 'base'; this.set('base', at, true); this.log.push(['begin', i]); return true }
  set(part, at, hard) { const L = this.layer, to = { base: part === 'angry' ? 0 : 1, play: part === 'play' ? 1 : 0, angry: part === 'angry' ? 1 : 0 }; for (const k in L) { const g = L[k].gain; g.cancelScheduledValues(hard ? 0 : this.ctx.currentTime); g.setValueAtTime(hard ? to[k] : this.is?.[k] ?? g.value, Math.max(this.ctx.currentTime, at - .015)); g.linearRampToValueAtTime(to[k], at + (to[k] ? .005 : .03)) } this.is = to; this.now = part; this.log.push([part, +(at - this.zero).toFixed(2)]) }
  dead(fall = .004) { const t = this.ctx.currentTime; for (const o of this.live) { o.g.gain.cancelScheduledValues(t); o.g.gain.setTargetAtTime(0, t, fall); try { o.s.stop(t + fall * 8 + .01) } catch {} } this.live = []; this.zero = null }
  runDown(sec = 1.5) { const t = this.ctx.currentTime; for (const o of this.live) { if (o.at > t) { try { o.s.stop() } catch {} continue } const r = o.s.playbackRate, g = o.g.gain; r.cancelScheduledValues(t); r.setValueAtTime(1, t); r.linearRampToValueAtTime(.05, t + sec); g.cancelScheduledValues(t); g.setValueAtTime(1, t); g.setValueAtTime(1, t + sec * .65); g.linearRampToValueAtTime(0, t + sec); o.s.stop(t + sec + .03) } this.live = []; this.zero = null }
  // ---------- what happens on the page
  event(n, d = {}) {
    const now = performance.now() / 1000
    if (/^(shove|block|miss|vandal|answer)$/.test(n)) this.fun = now + 20
    if (n === 'mood') this.cross = (d.strength ?? 0) >= .7 && d.name !== 'sulk'
    if (n === 'confront' || n === 'throwStart' && d.name !== 'calm') { this.cross = this.scene = true }
    if (n === 'result' || n === 'bitEnd' && /^(confront|throw|lightsOut)$/.test(d.name) && !this.gone) this.cross = this.scene = false
    if (n === 'shatter') { this.dead(); this.gone = true; this.cross = this.scene = false; this.back = Infinity; this.fun = 0 }
    if (this.gone) { if (n === 'restart') this.back = now + 9; else if (n === 'whistle') this.back = now + (d.duration || 2) + .5; else if (n === 'bitEnd' && this.back < Infinity) this.back = Math.min(this.back, now + .4) } // he whistles first, then the band dares to go on
    if (n === 'powerOff') { this.runDown(); this.off_ = true } if (n === 'powerOn') { this.off_ = false; this.spin = 1.1 }
    if (n === 'colourBreak' && this.bar) { const f = this.low.frequency, t = this.ctx.currentTime, b = this.bar / 4; f.cancelScheduledValues(t); f.setValueAtTime(20000, t); f.exponentialRampToValueAtTime(420, t + .12); f.setValueAtTime(420, t + b * 2); f.exponentialRampToValueAtTime(20000, t + b * 4) }
    if (n === 'glass' && (d.strength ?? 0) > .5) this.hit = now + .7
    if (n === 'leave') { this.off_ = this.gone = this.cross = this.scene = false }
  }
  frame(speaking) {
    const c = this.ctx, t = c.currentTime, now = performance.now() / 1000, r = this.kb.route, on = !!r && PAGES.test(r.name) && !(r.name !== 'home' && /fight|intro|pause/.test(this.kb.fight?.phase || '')); if (!this.m || c.state !== 'running') return
    if (on !== this.on) { this.on = on; this.leftAt = now; this.page.gain.setTargetAtTime(on ? 1 : 0, t, on ? .2 : .15) } if (!on) { if (this.live.length && now - this.leftAt > 1) this.dead(); return }
    const d = now < (this.hit || 0) ? .3 : speaking ? .38 : 1; if (d !== this.d) { this.duck.gain.setTargetAtTime(d, t, d < (this.d ?? 1) ? .05 : .5); this.d = d }
    if (this.off_ || r.name === 'home' && this.kb.home?.power?.state === 'off') { if (this.zero != null) this.runDown(); return } if (this.gone) { this.decode('base', this.m.riff); this.decode('play', this.m.riff); if (now < this.back) return; if (this.begin(this.m.riff)) this.gone = false; return }
    const N = this.m.parts.base.length; if (this.zero == null) { if (now < (this.hold || 0)) return; if (this.begin(this.spin ? this.m.riff : 0, this.spin)) this.spin = 0; return } // the first visit starts at the beginning
    // the next pieces of the band
    if (this.next * this.len + this.zero < t) { this.dead(); return } // the page slept
    const at = this.zero + this.next * this.len, i = this.next % N; this.decode('base', i); if (at - t < AHEAD + 3) this.decode('play', i); if (at - t < AHEAD && this.cache.get('base' + i)?.b && this.cache.get('play' + i)?.b) { this.piece('base', i, at); this.piece('play', i, at); if (this.now === 'angry') this.wrath(this.next, at); this.next++ }
    // what it should be now
    const home = r.name === 'home', want = this.cross && home ? 'angry' : this.fun > now && home ? 'play' : 'base'; if (want === this.now) return
    const bar = this.zero + Math.ceil((t + .07 - this.zero) / this.bar) * this.bar; if (want === 'angry') { const k = Math.floor((bar - this.zero + .01) / this.len), e = this.decode('angry', k % this.m.parts.angry.length); if (!e.b) return; this.wrath(k, this.zero + k * this.len, bar); if (this.next > k + 1) this.wrath(k + 1, this.zero + (k + 1) * this.len) } this.set(want, bar)
  }
  wrath(k, at, from) { // the angry loop runs on the same bars; it may be joined in the middle of a piece
    const i = k % this.m.parts.angry.length, e = this.decode('angry', i); if (!from || from <= at + .01) { if (!this.piece('angry', i, at)) e.p.then(() => this.zero != null && at > this.ctx.currentTime && this.piece('angry', i, at)); return }
    const c = this.ctx, s = c.createBufferSource(), g = c.createGain(), end = at + this.len; s.buffer = e.b; s.connect(g); g.connect(this.layer.angry); g.gain.setValueAtTime(1, end - .001); g.gain.linearRampToValueAtTime(0, end + .008); s.start(from, this.m.lap + from - at); s.stop(end + .02); s.onended = () => g.disconnect(); this.live.push({ s, g, k: 'angry', at: from, end })
  }
  beat() { if (this.zero == null || !this.on || this.ctx.state !== 'running') return null; const t = this.ctx.currentTime - (this.ctx.outputLatency || 0) - this.zero, n = this.m.parts.base.length * this.len; if (t < 0) return null; const b = (t % n) / this.bar * 4; return { bpm: this.m.bpm, beat: b, bar: Math.floor(b / 4), next: (1 - b % 1) * this.bar / 4, part: this.now } }
  get state() { return { on: this.on, part: this.zero == null ? null : this.now, off: !!this.off_, gone: !!this.gone } }
}
