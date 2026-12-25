// Music of the training room. Listens to the room's own events and changes on the beat.
//
//   import { TrainingMusic } from './training-music.js'
//   const music = await TrainingMusic.load(ctx, '/audio/training/', { out: musicBus })
//   music.start();  kb.listeners.add((name, d) => d.source === 'dojo' && music.event(name, d));  music.stop()
//
// What one hears:
//   waiting     the loop: bass, kit, chords, tune
//   thrashed    the loop with one more layer, for as long as blows keep coming
//   part lost   its instrument stops: head = tune, left arm = chords, right arm = kit, both legs = bass. Without a head: every two bars one lost note
//   heap        everything stops on the next beat; a beat later one lonely note, again every four beats
//   repairing   a small loop of its own; every part that snaps in brings its instrument back. A part in the wrong place:
//               the tune comes back in the wrong order. When he notices ("wrong"): a wrong note, and silence. "fix": in order
//   ready       tiny fanfare of one bar, then the loop goes on with its next section
// The definition is the runtime's music format; `repair`, `cues`, `enter`, `pre`, `orders` and `alt` are additional.
const gain = (db) => (db <= -60 ? 0 : 10 ** (db / 20)), clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x))
const curve = (c, x) => { if (x <= c[0][0]) return c[0][1]; for (let i = 1; i < c.length; i++) if (x <= c[i][0]) { const [a, b] = [c[i - 1], c[i]]; return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]) } return c.at(-1)[1] }
const AHEAD = 1.2, SAFE = 0.03, DAMP = 0.13      // DAMP: an instrument that leaves is damped just before the beat, so the note that starts there is not cut
const HOME = { head: 'neck', arm_L: 'arm_L', arm_R: 'arm_R', leg_L: 'leg_L', leg_R: 'leg_R' }
export class TrainingMusic {
  /** Fetches the definition and what is needed to begin. */
  static async load(ctx, base, o = {}) {
    const d = await (await fetch(base + 'training.json')).json(), get = async (id) => ctx.decodeAudioData(await (await fetch(base + d.clips[id].file.opus)).arrayBuffer())
    return new TrainingMusic(ctx, d.music.training, get, o)
  }
  /** get(id) -> Promise<AudioBuffer>. o: out (AudioNode), duck (make room for blows, default true), timer (default true), log(entry) */
  constructor(ctx, def, get, o = {}) {
    Object.assign(this, { ctx, def, get, log: o.log, duck: o.duck !== false, timer: o.timer !== false }); this.buf = new Map(); this.want = new Map(); this.state = 'off'; this.turn = 0; this.seen = {}; this.pass = 0; this.met = {}
    this.out = ctx.createGain(); this.out.gain.value = 0; this.gap = ctx.createBiquadFilter(); this.gap.type = 'peaking'; this.gap.frequency.value = 2500; this.gap.Q.value = 0.45; this.gap.gain.value = 0; this.room = ctx.createGain(); this.gap.connect(this.room); this.room.connect(this.out); this.out.connect(o.out || ctx.destination)
    this.reset()
  }
  reset() { this.off = new Set(); this.odd = false; this.heat = 0; this.heatAt = 0; this.hot = false; this.silent = false }
  // ---------- life
  start() {
    if (this.state !== 'off') return; this.reset(); const t = this.ctx.currentTime, d = this.def; this.out.gain.cancelScheduledValues(t); this.out.gain.setTargetAtTime(gain(d.gain ?? 0), t, 0.03); this.state = 'wait'; this.origin = undefined; this.turn = 0
    this.fetchSeg(d, d.enter[0]).then(() => { if (this.state !== 'wait') return; this.main(this.ctx.currentTime + 0.12, d.enter[0]); for (const id of [...Object.values(d.repair.stems).flat(), ...Object.values(d.cues).flat().map((c) => c.clip)]) this.fetch(id) })
    if (this.timer) this.clock ??= setInterval(() => this.tick(), 60)
  }
  stop(fade = 0.6) { if (this.state === 'off') return; const t = this.ctx.currentTime; this.out.gain.cancelScheduledValues(t); this.out.gain.setTargetAtTime(0, t, fade / 3); this.end(t + fade * 1.5); this.state = 'off'; clearInterval(this.clock); this.clock = undefined }
  // ---------- recordings
  fetch(id) { if (!this.want.has(id)) this.want.set(id, this.get(id).then((b) => { if (!b) throw Error('empty'); if (this.want.has(id)) this.buf.set(id, b) }, () => { this.want.delete(id) })); return this.want.get(id) }
  // The loop may offer another recording of a segment (`alt`): it is taken on every second visit, so a joke does not become an appointment. null: this layer rests.
  ids(def, i) { return Object.entries(def.stems).map(([k, s]) => [k, (this.met[i] || 0) % 2 && def.alt?.[k]?.[i] !== undefined ? def.alt[k][i] : s[i]]).filter(([, id]) => id) }
  fetchSeg(def, i) { return Promise.all(this.ids(def, i).map(([, id]) => this.fetch(id))) }
  drop(i) { for (const id of [...Object.values(this.def.stems).map((s) => s[i]), ...Object.values(this.def.alt || {}).map((a) => a[i])]) { this.want.delete(id); this.buf.delete(id) } }
  // What follows segment i: `orders` are the orders of the sections, one per time round.
  after(def, i) { const n = Object.values(def.stems)[0].length, o = def.orders?.[this.pass % def.orders.length]; if (!o) return i + 1 < n ? i + 1 : def.loopFrom || 0; const p = o.indexOf(i) + 1; if (!p) return i + 1 < n && !o.includes(i + 1) ? i + 1 : o[0]      /* a section this round leaves out, entered after a fanfare: play it to its end */; if (p < o.length) return o[p]; this.pass++; return def.orders[this.pass % def.orders.length][0] }
  // ---------- time
  beat(t, n = 1) { const b = this.def.beat * n; if (this.origin === undefined) return t; return this.origin + Math.ceil((t + SAFE - this.origin) / b - 1e-6) * b }       // first beat (or bar, n = 4) that can still be reached
  // ---------- a set of stems running together: the loop or the repair loop
  run(kind, def, at, index) {
    const { ctx } = this, g = ctx.createGain(); g.connect(this.gap); const r = { kind, def, g, next: at, index, playing: [], stems: {} }; this.origin = at
    for (const k of Object.keys(def.stems)) { const n = ctx.createGain(); n.connect(g); r.stems[k] = { n, v: null } } this.group = r; this.mix(at, true); this.feed(); return r
  }
  main(at, index) { this.state = 'main'; this.run('main', this.def, at, index); this.log?.({ at, what: 'loop', index }) }
  feed() { // starts segments, one ahead
    const r = this.group; if (!r) return; const t = this.ctx.currentTime
    while (r.next < t + AHEAD) {
      const ids = this.ids(r.def, r.index); if (!ids.every(([, id]) => this.buf.has(id))) { for (const [, id] of ids) this.fetch(id); if (r.next < t + 0.05) { r.next += this.def.beat; if (!r.playing.length) this.origin = r.next } return }      // not there yet: wait, but stay on the beat
      for (const [k, id] of ids) { const s = this.ctx.createBufferSource(); s.buffer = this.buf.get(id); s.connect(r.stems[k].n); const a = r.next - (this.def.pre || 0), late = Math.max(0, t - a); s.start(a + late, late); r.playing.push({ s, end: a + s.buffer.duration, i: r.index }) }
      this.log?.({ at: r.next, what: 'segment', kind: r.kind, index: r.index }); r.next += r.def.length; if (r.kind === 'main') this.met[r.index] = (this.met[r.index] || 0) + 1; r.index = this.after(r.def, r.index); if (r.kind === 'main') this.fetchSeg(r.def, r.index)
    }
    r.playing = r.playing.filter((p) => { if (p.end > t) return true; p.s.disconnect(); if (r.kind === 'main' && p.i !== r.index && !r.playing.some((q) => q !== p && q.i === p.i && q.end > t)) this.drop(p.i); return false })
  }
  damp(g, at) { const t = this.ctx.currentTime, a = Math.max(t, at - 0.26); g.setTargetAtTime(0, a, Math.max(0.012, (at - a) / 3.4)) }
  end(at) { // the running set falls silent at `at`
    const r = this.group; if (!r) return; this.group = null; this.damp(r.g.gain, at); const used = new Set(r.playing.map((p) => p.i)); for (const p of r.playing) p.s.stop(at + 0.4)
    if (r.kind === 'main') for (const i of [...used, r.index]) if (!this.def.enter.includes(i) || i !== this.def.enter[(this.turn + 1) % this.def.enter.length]) this.drop(i)
  }
  cue(kind, at) { const l = this.def.cues[kind]; if (!l?.length) return null; let i = Math.floor((this.seen[kind] ??= 0) % l.length); this.seen[kind]++; const c = l[i], b = this.buf.get(c.clip); this.log?.({ at, what: 'cue', kind, i }); if (!b) return c; const s = this.ctx.createBufferSource(); s.buffer = b; const g = this.ctx.createGain(); g.gain.value = gain(c.gain ?? 0); s.connect(g); g.connect(this.gap); s.start(Math.max(this.ctx.currentTime, at - (this.def.pre || 0))); this.last = s; return c }
  // ---------- which layers sound
  world() { const o = this.off; return { thrash: this.hot ? 1 : 0, head: o.has('head') ? 0 : 1, arm_L: o.has('arm_L') ? 0 : 1, arm_R: o.has('arm_R') ? 0 : 1, legs: o.has('leg_L') && o.has('leg_R') ? 0 : 1, order: this.odd ? 0 : 1, hush: this.silent ? 0 : 1 } }
  mix(at, now) {
    const r = this.group; if (!r) return; const w = this.world(), t = this.ctx.currentTime
    for (const [k, s] of Object.entries(r.stems)) {
      const by = [r.def.by?.[k] ?? []].flat(), v = by.reduce((a, m) => a * gain(curve(m.curve, w[m.param] ?? 0)), 1); if (s.v !== null && Math.abs(v - s.v) < 1e-3) continue
      const n = r.def.switch?.[k] ?? 1, up = v > (s.v ?? 0), T = now ? at : this.beat(up ? t : t + DAMP, up ? 1 : n); s.v = v; if (now) { s.n.gain.value = v; continue }
      s.n.gain.cancelScheduledValues(t); up ? s.n.gain.setTargetAtTime(v, Math.max(t, T - 0.03), 0.008) : this.damp(s.n.gain, T); this.log?.({ at: T, what: v ? 'in' : 'out', stem: k, kind: r.kind })
    }
  }
  // ---------- events of the room
  event(name, d = {}) {
    if (this.state === 'off') return; const t = this.ctx.currentTime, k = d.strength ?? 0.5
    if (this.duck && /^(hit|slam|throwOff|letters)$/.test(name)) this.space(t, k)
    if (this.state === 'wait') return
    switch (name) {
      case 'hit': case 'throwOff': this.warm(t, 0.35 + 0.65 * k); if (this.state === 'repair') { this.blows = (this.blows || 0) + 1; if (this.blows > 1) this.back(this.beat(t)) } break
      case 'partOff': if (d.part in HOME) { this.off.add(d.part); this.mix(t) } break
      case 'heap': if (this.state === 'heap') break; this.state = 'heap'; this.heat = 0; this.hot = false; this.blows = 0; { const at = this.beat(t + DAMP); this.end(at); this.lone = at + this.def.beat; this.first = true } break
      case 'mend': if (this.state !== 'heap') break; this.state = 'repair'; this.odd = this.silent = false; this.blows = 0; this.off = new Set(Object.keys(HOME)); { const at = this.beat(t); this.run('repair', this.def.repair, at, 0); this.log?.({ at, what: 'repair' }) } break
      case 'snap': if (!(d.part in HOME)) break; this.off.delete(d.part); if (this.state === 'repair' && d.socket && d.socket !== d.part && !(d.part === 'head' && /head|neck/.test(d.socket))) this.odd = true; this.mix(t); break
      case 'wrong': if (this.state !== 'repair') break; this.odd = true; this.silent = true; this.mix(t); this.cue('oops', this.beat(t)); break
      case 'fix': this.odd = this.silent = false; if (this.state === 'repair') { const at = this.beat(t); this.end(at); this.off = new Set(); this.run('repair', this.def.repair, at, 0); this.log?.({ at, what: 'in order' }) } break
      case 'ready': { const was = this.off.size; this.off.clear(); this.odd = this.silent = false; if (this.state === 'repair') this.fanfare(this.beat(t)); else if (this.state === 'main') { this.mix(t); if (was) this.cue('small', this.beat(t)) } else if (this.state === 'heap') this.back(this.beat(t)) }
    }
  }
  back(at) { this.end(at); if (this.off.size > 4) this.off.delete('leg_L');      // whoever is left plays, at least the bass
    this.silent = this.odd = false; this.turn++; this.blows = 0; this.main(at, this.def.enter[this.turn % this.def.enter.length]) }
  fanfare(at) { this.end(at); const c = this.cue('ready', at); this.turn++; this.main(at + (c?.beats ?? 4) * this.def.beat, this.def.enter[this.turn % this.def.enter.length]) }
  warm(t, k) { this.heat = this.heat * Math.exp(-(t - this.heatAt) / 5) + k; this.heatAt = t; this.weigh(t) }
  weigh(t) { const h = this.heat * Math.exp(-(t - this.heatAt) / 5), hot = this.hot ? h > 0.4 : h > 1.1; if (hot !== this.hot) { this.hot = hot; if (this.state === 'main') this.mix(t) } }
  space(t, k) { const g = this.gap.gain, r = this.room.gain; g.cancelScheduledValues(t); g.setTargetAtTime(-4 - 4 * clamp(k), t, 0.004); g.setTargetAtTime(0, t + 0.12, 0.13); r.cancelScheduledValues(t); r.setTargetAtTime(gain(-2 - 3.5 * clamp(k)), t, 0.005); r.setTargetAtTime(1, t + 0.1, 0.16) }
  /** Runs by itself every 60 ms; call it by hand only with { timer: false }. */
  tick() {
    if (this.state === 'off' || this.state === 'wait') return; const t = this.ctx.currentTime; this.weigh(t); this.feed()
    // without a head the tune is gone; every two bars somebody still tries a note
    if (this.state === 'main' && this.off.has('head')) { this.miss ??= this.beat(t + 5 * this.def.beat); if (this.miss < t + 0.1) { this.cue('lonely', this.miss); this.miss += 8 * this.def.beat } } else this.miss = undefined
    if (this.state === 'heap' && this.lone < t + 0.1) { this.cue('lonely', this.lone); this.lone += 4 * this.def.beat }
  }
}
