// A click on Volt sounds at once, on the part that was hit, whatever he is doing. He may answer, duck or talk; the metal does not ask him.
// The page tells of every click with the event "touch" { part, x, y } (alive/view.js, pokeAt) and, still inside the same click, of what else it met: "letter" and "miss".
const CLIPS = 5, MOST = 6, GAIN = { head: 3, chest: 3, belly: 3, arm: 3, hand: 2, leg: 3, antenna: 2, eye: 1, letter: -5, air: -4 }, KIND = { shoulder: 'arm', shin: 'leg' }, db = g => 10 ** (g / 20)
export class Touch {
  // ctx: an AudioContext that may still be asleep   volume: () => 0 to 1
  constructor({ ctx, home, volume, desk, front }) {
    Object.assign(this, { ctx, home, volume, desk, front }); this.log = []; this.voices = []; this.times = []; this.last = {}; this.click = null; this.buffers = desk.buffers
    // decoded before the first click, which needs no permission; that click only has to wake the context
    this.out = desk.hit; this.ready = desk.load('touch')
  }
  event(n, d = {}) {
    if (n === 'touch') { const c = this.click = { at: performance.now(), part: this.part(d), x: d.x, y: d.y }; queueMicrotask(() => { this.click = null; this.last_ = performance.now(); if (!c.dead) this.meet(c) }) } // everything that this click meets is told before the microtask
    else if (this.click) { if (n === 'letter') this.click.letter = true; if (n === 'miss') this.click.missed = true; if (n === 'offKnock') this.click.dead = true }
  }
  part({ part, x, y }) {
    const h = this.home, at = p => h.screen(p), near = (p, r) => { const s = at(p); return Math.hypot(s[0] - x, s[1] - y) < r * s[2] }
    try {
      if (part === 'head' && h.body.eyeAt && near(h.body.eyeAt, .06)) return 'eye'; if (part && ['L', 'R'].some(s => near(h.rig.at('hand_' + s), .085))) return 'hand'
      const a = part === 'head' ? [] : this.antennas(); for (const [p, q] of a) for (const k of [.35, .6, .85, 1]) if (near([0, 1, 2].map(i => p[i] + (q[i] - p[i]) * k), .045)) return 'antenna'
      if (part === 'head' && h.body.eyeAt && near(h.body.eyeAt, .085)) return 'eye'
    } catch {}
    const k = part?.split('_')[0]; return KIND[k] || k || null
  }
  antennas() { const o = []; for (const s of 'LR') { const b = this.home.bot?.bones?.['x_antenna_' + s]; if (b) { const m = b.matrixWorld.elements; o.push([[m[12], m[13], m[14]], [m[12] + m[4] * .32, m[13] + m[5] * .32, m[14] + m[6] * .32]]) } } return o }
  meet(c) {
    const beside = !c.part && !c.letter && (c.missed || this.home.seen?.(c.x, c.y) < .16), what = c.part || (c.missed || beside ? 'air' : c.letter ? 'letter' : null); if (!what) return // the empty wall says nothing
    const now = performance.now(); this.times = [...this.times.filter(t => now - t < 1400), now]; const quick = Math.min(1, (this.times.length - 1) / 6) // hammering: a little louder and higher
    if (!this.volume()) return this.log.push({ what, muted: true, at: c.at })
    const go = () => { if (performance.now() - c.at < 600) this.strike(what, quick, c) }
    this.buffers[what + '_1'] ? go() : this.ready.then(go, () => {})
  }
  clip(what, quick = 0) { if (quick > .25 && this.last[what] && Math.random() < .7) return `${what}_${this.last[what]}`; let i; do i = 1 + Math.floor(Math.random() * CLIPS); while (i === this.last[what]); this.last[what] = i; return `${what}_${i}` } // never the same twice in a row
  strike(what, quick, c) {
    const x = this.ctx, t = x.currentTime; if (x.state !== 'running') x.resume().catch(() => {}); const id = this.clip(what, quick), b = this.buffers[id]; if (!b) return
    // no pile: what still rings makes room, the oldest goes
    this.voices = this.voices.filter(v => v.end > t); for (const v of this.voices) if (v.what === what || this.voices.length >= MOST) { v.g.gain.cancelScheduledValues(t); v.g.gain.setTargetAtTime(v.level * (this.voices.length >= MOST && v === this.voices[0] ? 0 : .16), t, .03) }
    if (what !== 'air') this.front?.()
    this.play(b, what, GAIN[what] - 3 + 2.5 * quick + 1.2 * (Math.random() - .5), (quick > .25 ? .5 : 1.4) * (Math.random() - .5) + 1.2 * quick, t)
    if (/head|chest|belly|arm|leg/.test(what) && Math.random() < (quick > .4 ? .15 : .6)) this.play(this.buffers[this.clip('rattle')], 'rattle', -20 + 4 * quick, 3 * (Math.random() - .5), t + .05 + .05 * Math.random()) // something in him is always loose
    this.log.push({ what, id, at: c.at, ms: performance.now() - c.at, state: x.state, latency: Math.round(1000 * (x.outputLatency || x.baseLatency || 0)) }); if (this.log.length > 200) this.log.shift()
  }
  play(b, what, gain, semi, t) {
    if (!b) return; const s = this.ctx.createBufferSource(), g = this.ctx.createGain(), rate = 2 ** (semi / 12), level = db(gain); s.buffer = b; s.playbackRate.value = rate; g.gain.value = level; s.connect(g); g.connect(this.out); s.start(t); s.onended = () => g.disconnect(); this.voices.push({ what, g, level, end: t + b.duration / rate }); if (this.desk.said) { g.gain.setTargetAtTime(0, t + .07, .035); s.stop(t + .35) } // while he talks a click is a short knock, never a ring over his words
  }
}
