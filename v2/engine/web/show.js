// Arenas with a light show: the arena's own track, the clock that music and lamps share, and the
// choice between soft lights and full strobe. Used by app.js for every arena in manifest.shows.
//
// Safety: soft lights are the default. Full strobe needs a click on "Full strobe" in the warning,
// kept in this browser. A link with ?lights=full never skips the warning, and a system that asks
// for reduced motion always gets soft lights.
const ORDER = ['in', 'groove', 'build', 'drop', 'peak', 'break', 'build2', 'strip', 'last', 'ko', 'after', 'drop2', 'peak2']      // numbering of Show::Section in src/show/show.h
const KEY = 'kb.lights', calm = matchMedia('(prefers-reduced-motion: reduce)')
const read = () => { try { return localStorage.getItem(KEY) } catch { return null } }
const write = (v) => { try { localStorage.setItem(KEY, v) } catch {} }

export class Lights {
  constructor(query, change) {
    this.asked = query.get('lights'); this.change = change; this.session = null
    calm.addEventListener('change', () => change(this.full))
  }
  get calm() { return calm.matches }
  get choice() { return this.asked === 'soft' && !this.session ? 'soft' : read() ?? this.session }
  get full() { return !calm.matches && this.choice === 'full' }
  get unanswered() { return this.asked === 'full' ? !calm.matches && read() !== 'full' && !this.session : !this.choice }
  choose(v, keep = true) { this.session = v; if (keep) write(v); this.change(this.full) }

  // The warning. Resolves when it is closed; the choice is already applied then.
  ask(first) {
    this.close?.()
    return new Promise((yes) => {
      const d = document.createElement('dialog'); d.className = 'lights'; d.setAttribute('aria-labelledby', 'lights-title'); d.setAttribute('aria-describedby', 'lights-text')
      d.innerHTML = `<h1 id="lights-title">Flashing lights</h1>
        <p id="lights-text">This arena contains flashing light. It can cause seizures in people with photosensitive epilepsy.</p>
        <div><button class="soft" autofocus>Soft lights</button><button class="full">Full strobe</button><a href="/fight/volt/volt/neon_heights">Other arena</a></div>
        <p class="more">${calm.matches ? 'Your system asks for reduced motion, so the lights stay soft. They flash far less, but we cannot rule out a risk. If flashing light affects you, choose another arena.' : 'Soft lights have no strobe and flash far less, but we cannot rule out a risk. If flashing light affects you, choose another arena.'}</p>`
      const [soft, full] = d.querySelectorAll('button'); full.disabled = calm.matches
      if (!first) (this.full ? full : soft).setAttribute('aria-current', 'true')
      const done = () => { if (!this.close) return; this.close = null; d.close(); d.remove(); yes() }; this.close = done
      soft.onclick = () => { this.choose('soft'); done() }; full.onclick = () => { this.choose('full'); done() }
      d.oncancel = (e) => { e.preventDefault(); if (first) this.choose('soft', false); done() }        // Escape: soft now, and ask again next time
      d.onkeydown = (e) => { if (!/^Arrow/.test(e.key)) return e.stopPropagation(); e.preventDefault(); e.stopPropagation(); const o = document.activeElement === soft ? full : soft; if (!o.disabled) o.focus() }
      document.body.append(d); d.showModal(); soft.focus()
    })
  }
}

export class Track {
  constructor(url) { this.url = url; this.t = 0; this.items = []; this.gone = null; this.volume = 0.8; this.paused = false; this.playing = new Set(); this.held = 0 }
  async load() {
    this.info = await (await fetch(this.url)).json(); this.beat = 60 / this.info.bpm; this.restart()
    const wake = () => this.wake(); this.off = new AbortController(); for (const e of ['pointerdown', 'keydown']) addEventListener(e, wake, { capture: true, signal: this.off.signal }); if (navigator.userActivation?.hasBeenActive) wake()
  }
  // Browsers allow sound only after a click or key. Until then the show runs on the page's clock and the music joins in.
  async wake() {
    if (this.closed) return; if (this.ctx) { if (!this.paused && this.ctx.state === 'suspended') this.ctx.resume(); return }
    const c = (this.ctx = new AudioContext({ latencyHint: 'interactive' })); this.out = new GainNode(c, { gain: this.volume }); this.out.connect(c.destination); this.sounds = {}
    const dir = this.url.slice(0, this.url.lastIndexOf('/') + 1); await c.resume()
    const get = async (n) => { this.sounds[n] = await c.decodeAudioData(await (await fetch(dir + this.info.files[n])).arrayBuffer()) }
    const now = this.items.map((i) => i.name); await Promise.all(now.map(get)); await Promise.all(Object.keys(this.info.sections).filter((n) => !now.includes(n)).map(get))
  }
  length(n) { return this.info.sections[n] * this.beat }
  restart() { this.cut(0.03); this.at = 0; this.gone = null; this.items = [{ name: this.info.order[0], start: this.t }] }
  cut(fade, when = 0) { for (const i of this.items) if (i.source) { const g = i.gain.gain, t = Math.max(when, this.ctx.currentTime); g.setValueAtTime(i.level ?? 1, t); g.linearRampToValueAtTime(0, t + fade); i.source.stop(t + fade + 0.01) } }
  after(n) {
    if (n === 'last' && !this.gone) return 'last'
    if (n === 'ko' || n === 'after') return 'after'
    this.at++; if (this.at >= this.info.order.length) this.at = this.info.loop
    return this.info.order[this.at]
  }
  // The fight calls for a scene: `last` on the next bar, `ko` at once.
  call(name) {
    if (this.gone === name || (name === 'last' && this.gone)) return; this.gone = name
    const cur = this.items.find((i) => this.t < i.start + this.length(i.name)) ?? this.items[0], bar = 4 * this.beat
    let start = this.t; if (name === 'last') start = Math.min(cur.start + Math.ceil((this.t - cur.start) / bar + 0.05) * bar, cur.start + this.length(cur.name))
    this.cut(name === 'ko' ? 0.012 : 0.02, name === 'ko' ? 0 : this.shift === undefined ? 0 : start - this.shift)
    this.items = name === 'ko' ? [{ name, start }] : [{ ...cur, end: start, source: null }, { name, start }]
  }
  level(v) { this.volume = v; const g = v * (this.low ? 0.24 : 1); if (this.out && this.set !== g) { this.out.gain.setTargetAtTime(g, this.ctx.currentTime, this.set == null ? 0.001 : this.low ? 0.03 : 0.15); this.set = g } }
  duck(on) { this.low = on; this.level(this.volume) }      // a robot speaks: 12 dB back, like the music of the other arenas
  close() { this.off?.abort(); this.ctx?.close(); this.ctx = null; this.closed = true }
  pause(on) { this.paused = on; if (this.ctx) on ? this.ctx.suspend() : this.ctx.resume() }
  // The sound card's clock stands still: what is scheduled there would come late. When the clock moves again, shift is new
  // and the music joins in where the show is by then; the show itself never jumps.
  lost() {
    this.shift = undefined; for (const i of this.items) i.source = null
    for (const { s, g } of this.playing) { g.gain.cancelScheduledValues(0); g.gain.setValueAtTime(0, 0); try { s.stop() } catch {} } this.playing.clear()
  }
  // Once per frame. Returns the place in the music: [number of the section, beat].
  tick(dt) {
    if (!this.paused) {
      this.t += dt; const c = this.ctx
      if (c?.state === 'running') {      // t is what the ear hears now; shift turns it into the clock of the sound card
        // "running" does not mean that it runs: without a working sound output its time stands still. Then t goes on with the page's clock.
        if (c.currentTime === this.seen) { this.held += dt; if (this.held >= 0.12 && this.shift !== undefined) this.lost() }
        else {
          this.seen = c.currentTime; this.held = 0; const heard = c.currentTime - (c.outputLatency || c.baseLatency || 0); this.shift ??= this.t - heard
          const e = heard + this.shift - this.t; this.t += Math.abs(e) > 0.12 ? e : e * 0.06
        }
      }
      const last = this.items.at(-1), end = last.start + this.length(last.name); if (end - this.t < 0.4) this.items.push({ name: this.after(last.name), start: end })
      while (this.items.length > 1 && this.t >= this.items[1].start) this.items.shift()
      if (this.shift !== undefined) for (const i of this.items) {
        const b = this.sounds?.[i.name]; if (i.source || i.end || !b) continue
        const when = i.start - this.shift, late = Math.max(0, c.currentTime - when), s = new AudioBufferSourceNode(c, { buffer: b }), g = new GainNode(c); s.connect(g).connect(this.out); const on = { s, g }; this.playing.add(on); s.onended = () => this.playing.delete(on)
        if (late > 0.02) { g.gain.setValueAtTime(0, c.currentTime); g.gain.linearRampToValueAtTime(1, c.currentTime + 0.05) }
        if (late < b.duration) s.start(Math.max(when, c.currentTime), late); i.source = s; i.gain = g
      }
    }
    const i = this.items[0]; return [ORDER.indexOf(i.name), Math.min((this.t - i.start) / this.beat, this.info.sections[i.name])]
  }
}
