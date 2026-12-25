// What he says about the settings. One voice: the newest change counts, he starts when the knob rests, and he leaves air between two sentences.
//   tell(topic, { in, must, when })   he would like to say something about it   hush()   politely cut off   tick(dt)
// Recorded lines go through the player of his voice (kb.voice), everything else is text with a moving mouth. At mute, or with the voice at 0, it is always text.
import { WORDS } from './words.js'
export const GAP = 4, AIR = 1.1, STALE = 2.6 // seconds from the start of one sentence to the next, between the end and the next, and until a remark is old
const cut = s => s.split(/\s+(?=\.\.\.)/), LEN = s => .30 + .062 * s.replace(/\W/g, '').length + .12 * s.split(' ').length
export class Say {
  constructor(fun) { this.f = fun; this.next = null; this.now = null; this.started = -99; this.ended = -99; this.log = []; this.mimeTo = -1; this.el = null }
  get t() { return this.f.t }
  get mind() { return globalThis.kb?.voice?.player?.mind }
  volume() { return globalThis.kb?.volume?.('voice') ?? 0 }
  // can he be heard at all, here and now?
  get aloud() { const V = globalThis.kb?.voice; return this.volume() > 0 && !!V?.player?.ctx && V.player.ctx.state === 'running' && !!V.on }
  line(id) { const m = this.mind; return id && m?.has(id) && m.ready(id) ? m.lines.find(l => l.id === id) : null }
  // the first touch of the page starts the sound, and the recordings need a moment to arrive: better a little late than only to be read
  coming(topic) { const V = globalThis.kb?.voice, m = this.mind; if (!(this.volume() > 0) || !V?.on || WORDS[topic].some(l => !l[0])) return false; return !this.aloud || !WORDS[topic].some(([id]) => this.line(id)) && WORDS[topic].some(([id]) => m.has(id)) }
  text(id, own) { return (own || this.mind?.clips.get(id)?.[0]?.sub || '').replace('--', ' –') }
  tell(topic, o = {}) { if (WORDS[topic]) this.next = { topic, at: this.t + (o.in || 0), until: this.t + (o.in || 0) + (o.must ? 5 : STALE), must: o.must } }
  // which one: heard least so far comes first, never the same twice running (draw() of the brain).
  pick(topic) {
    const aloud = this.aloud; let all = WORDS[topic].map(([id, own]) => ({ id, own, key: 'say.' + (id || topic + '.' + (own || '').slice(0, 9)), rec: this.line(id) })).filter(l => l.own || (aloud ? l.rec : this.text(l.id))); if (aloud && all.some(l => l.rec)) all = all.filter(l => l.rec); if (!all.length) return null // who can hear him hears him: text only where nothing at all is recorded yet
    const f = this.f, keep = f.drawn, k = f.draw('say.' + topic, all.map(l => l.key)); f.drawn = keep; return all.find(l => l.key === k) }
  speak(topic) {
    const l = this.pick(topic); if (!l) return; this.hush(); this.started = this.t; this.log.push([+this.t.toFixed(2), topic, l.key]); if (this.log.length > 200) this.log.shift(); this.f.emit('remark', { name: topic, text: this.text(l.id, l.own) })
    if (l.rec && this.aloud) { const m = this.mind, e = { name: 'keys', id: 'set', d: {}, t: m.t }; for (const i of [...m.plan]) if (i.line.kind === 'line') m.drop(i, .12); m.say(l.rec, e); const i = m.plan.find(i => i.id === l.id); if (i) return void (this.now = { topic, item: i, to: this.t + Math.max(.3, i.to - m.t) }) }
    let t = .12; const parts = cut(this.text(l.id, l.own)).map((s, i) => { const at = t + (i ? .55 : 0), len = LEN(s); t = at + len; return { s, at, len } }); this.now = { topic, parts, from: this.t, to: this.t + t, shown: -1 } }
  get on() { return !!this.now && this.t < this.now.to }
  get busy() { return !!this.mind?.plan.some(i => i.on && i.line.kind === 'line' && i !== this.now?.item) }
  // politely: he stops in the middle of the word, but the voice fades instead of breaking off
  hush() { this.next = null; const n = this.now; if (!n) return; this.now = null; this.ended = this.t; if (n.item) this.mind?.drop(n.item, .16); this.show('') }
  mime(sec) { this.mimeTo = this.t + sec } // he talks, and nothing at all is heard or written
  tick() {
    const n = this.now, w = this.next; if (n?.parts) { const k = n.parts.findLastIndex(p => this.t >= n.from + p.at); if (k !== n.shown && k >= 0) { n.shown = k; this.show(n.parts.slice(0, k + 1).map(p => p.s).join(' ')) } }
    if (n && this.t >= n.to) { this.ended = n.to; this.now = null; if (n.parts) this.off = this.t + .55 } if (this.off && this.t > this.off) { this.off = 0; if (!this.now) this.show('') }
    if (!w || this.t < w.at) return; if (this.t > w.until) return void (this.next = null); if (!w.must && (this.on || this.t - this.started < GAP || this.t - this.ended < AIR)) return; if (this.f.live || !w.must && this.busy) return // the knob still moves, or he is still answering a shove
    if (!this.waited && this.coming(w.topic)) { if (this.t < w.at + 2.5) return; this.waited = true } // no sound within that time: from now on he does not wait
    this.next = null; this.speak(w.topic) }
  // the lens and the jaw while he speaks without sound: syllables
  mouth(s) { const n = this.now, t = this.t; let on = t < this.mimeTo; if (n?.parts) { const p = n.parts.findLast(p => t >= n.from + p.at); on = p && t < n.from + p.at + p.len } if (!on) return s; const v = Math.max(0, Math.sin(t * 19) * .6 + Math.sin(t * 7.3 + 1) * .5); return { ...s, level: .18 + .75 * Math.min(1, v), line: true } }
  show(text) { const e = this.el ??= Object.assign(document.createElement('div'), { id: 'setsay', hidden: true }); if (!e.isConnected) { e.setAttribute('aria-hidden', 'true'); document.body.append(e) } if (e.textContent !== text) e.textContent = text; e.hidden = !text; this.off = 0 }
  end() { this.hush(); this.next = null; this.mimeTo = -1; this.started = this.ended = -99; if (this.el) this.el.hidden = true }
}
