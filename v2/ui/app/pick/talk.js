// What is heard on the choice page: short words of the robots (at most one in about six seconds, none while somebody clicks quickly) and the small sounds of the row. It goes through the fight's mixer: same mute, same volumes.
// Words made for this page are lines of group 'pick' in /voice/crew.json and /voice/script.json with the events pickBeg, pickMine, pickFoe, pickBye, pickPass, pickPoke, pickMeet (vs: only against this one). They are used as soon as they
// have a recording (v2/audio/voice/crew: lines.json, ship.py). Until then, and now and then later, each borrows what he says in fights.
import { next } from './actor.js'
const GAP = 6, CHANCE = { beg: .4, mine: .65, foe: .65, bye: .3, pass: .8, poke: .5, meet: .9 }
const BORROW = {
  volt: { beg: ['self_2', 'hello_3', 'wait_9'], mine: ['polish_3', 'self_2', 'hello_4'], foe: ['fgt_start_1', 'fgt_start_2', 'fgt_start_3'], bye: ['return_2', 'wait_2'], pass: ['wait_5', 'hello_5'], poke: ['flex_1', 'wait_9', 'pow_guard_2'] },
  ronin: { beg: ['won_2'], mine: ['start_1'], foe: ['start_2'], bye: ['won_4'], pass: ['hurt_1'], poke: ['hurt_1', 'won_1'] },
  halo: { beg: ['won_1'], mine: ['won_2'], foe: ['start_2', 'start_1'], bye: ['won_3'], pass: ['won_4'], poke: ['hurt_2', 'hurt_1', 'won_5'] },
  titan: { beg: ['hurt_1'], mine: ['start_1', 'won_5'], foe: ['start_2'], bye: ['won_4', 'won_6'], pass: ['won_3'], poke: ['won_1', 'won_3'] },
  viper: { beg: ['start_1', 'hurt_1'], mine: ['won_1'], foe: ['start_2', 'won_4'], bye: ['lost_1'], pass: ['hurt_1'], poke: ['hurt_2', 'hurt_1'] },
  echo: { beg: ['start_2', 'won_3'], mine: ['won_2', 'start_1'], foe: ['start_2', 'won_1'], bye: ['lost_1'], pass: ['won_5'], poke: ['hurt_1', 'won_2'] },
  frost: { beg: ['won_3'], mine: ['won_3', 'won_1'], foe: ['start_1', 'start_2'], bye: ['lost_1'], pass: ['won_1'], poke: ['won_2', 'hurt_1'] },
  anubis: { beg: ['start_1'], mine: ['won_1'], foe: ['start_2', 'won_3'], bye: ['lost_1'], pass: ['won_2'], poke: ['hurt_1', 'won_3'] },
  brass: { beg: ['start_2'], mine: ['won_1', 'start_1'], foe: ['start_2', 'hurt_1'], bye: ['won_4'], pass: ['won_2'], poke: ['hurt_1', 'part_1'] },
  onyx: { beg: ['start_1'], mine: ['won_1'], foe: ['start_1'], bye: ['lost_1'], pass: ['low_1'], poke: ['hurt_1'] },
}
const Up = s => s[0].toUpperCase() + s.slice(1), get = u => fetch(u).then(r => { if (!r.ok) throw Error(u + ' ' + r.status); return r })
export class Talk {
  constructor(page) { this.page = page; this.last = -99; this.now = null; this.todo = null; this.bufs = new Map(); this.log = [] }
  get sound() { return window.kb.fight.sound } get mixer() { const a = this.sound.audio; return a?.live && a.ctx.state === 'running' ? a.mixer : null } get ctx() { return this.sound.audio.ctx }
  get mute() { const p = this.page.prefs; return p.muted || document.hidden }
  open() { return this.opening ??= Promise.all([this.sound.load(), get('/voice/crew.json').then(r => r.json()), get('/voice/script.json').then(r => r.json()), import('/voice/bus.js'), import('/voice/subtitles.js')]).then(([, crew, volt, bus, S]) => {
    this.bus = bus; this.sub = new S.Subtitles(); this.sub.el.classList.add('picksays'); this.lines = [...crew.lines, ...volt.lines.map(l => ({ ...l, who: 'volt' }))]; this.clips = new Map([...crew.clips, ...volt.clips].map(c => [c.id, c])); this.ready = true; if (this.mixer) this.box0() }).catch(e => console.warn('voices:', e.message)) }
  // which line: his own for this page first, then a borrowed one
  pick(who, kind, vs) { const ev = 'pick' + Up(kind), has = l => this.clips.has(l.id), own = this.lines.filter(l => l.who === who && l.cue?.event === ev && has(l) && (!l.vs || [].concat(l.vs).includes(vs))), pre = who === 'volt' ? '' : who + '_'
    const meant = own.filter(l => l.vs); let list = (meant.length ? meant : own).map(l => l.id); if (kind === 'meet' && !list.length) list = this.lines.filter(l => l.who === who && l.vs === vs && l.cue.event === 'fightStart' && has(l)).map(l => l.id); else if (kind !== 'meet' && (!list.length || Math.random() < .2)) list = (BORROW[who][kind] || []).map(i => pre + i).filter(i => this.clips.has(i))
    return list.length ? list[next('say.' + who + kind + (vs || '') + list.length, list.length)] : null }
  // o: { after: seconds to wait, vs, chip: he stands in the row }. A newer wish replaces one that still waits
  say(who, kind, o = {}) { if (!this.ready || this.mute || !this.mixer || !(this.page.prefs.voice > 0) || this.now || performance.now() / 1000 - this.last < GAP) return; if (Math.random() > (globalThis.kbPick?.talk ? 1 : CHANCE[kind])) return; if (this.todo && this.todo.kind !== 'beg' && kind === 'beg') return
    const id = this.pick(who, kind, o.vs); if (!id) return; const w = this.todo = { who, kind, id, t: performance.now() / 1000 + (o.after ?? .5), chip: o.chip }; this.load(id).then(b => { w.b = b }) }
  async load(id) { const f = this.clips.get(id).file; if (!this.bufs.has(f)) this.bufs.set(f, get('/voice/clips/' + f).then(r => r.arrayBuffer()).then(b => this.ctx.decodeAudioData(b)).catch(() => null)); return this.bufs.get(f) }
  tick(place) { const t = performance.now() / 1000, w = this.todo; if (this.now) { if (this.mute || !(this.page.prefs.voice > 0)) this.hush(); else { this.sub.show({ id: this.now.id, clip: this.now.clip, beat: this.now.clip.beats.length - 1 }, t); if (t > this.now.end) { this.now = null; this.last = t; this.sound.speaking(false); this.sub.clear() } } return }
    if (!w || t < w.t) return; if (t > w.t + 1.2) { this.todo = null; return } if (w.b === undefined) return; this.todo = null; const m = this.mixer; if (!w.b || !m || this.mute) return
    let c = this.clips.get(w.id); if (w.who === 'onyx' && !this.lines.find(l => l.id === w.id)?.cue.event.startsWith('pick')) c = { ...c, sub: '(A furnace rumbles.)' } // his borrowed sounds have captions that tell of a fight
    const ctx = this.ctx, src = ctx.createBufferSource(), g = ctx.createGain(), k = this.page.prefs.voice / 80; if (this.B?.m !== m) { this.B = Object.assign(this.bus.speechBus(ctx, m.direct), { m }) } this.B.volume(this.bus.DEFAULT * k, .001)
    src.buffer = w.b; g.gain.value = this.bus.fit(c) * (w.chip ? .7 : 1); src.connect(g).connect(this.B.in); src.start(ctx.currentTime, Math.max(0, c.lead - .05)); this.now = { ...w, clip: c, src, g, end: t + c.length + .25 }; this.log.push({ who: w.who, kind: w.kind, id: w.id, at: t }); this.sound.speaking(true); const s = this.sub, p = place(w); s.on = !!this.page.prefs.subs; s.el.dataset.who = Up(w.who); s.el.style.left = p.x + 'px'; s.el.style.setProperty('--volt-says', p.bottom + 'px') }
  // who speaks from the row falls silent when the visitor has moved on to another one
  stay(id) { const w = this.now || this.todo; if (w?.kind !== 'beg' || !w.chip || !id || id === w.who) { this.off = 0; return } this.off ||= performance.now(); if (performance.now() - this.off > 250) { this.off = 0; this.hush() } }
  hush() { this.todo = null; const n = this.now; if (!n) return; this.now = null; this.last = performance.now() / 1000 - 3; const t = this.ctx.currentTime; n.g.gain.setTargetAtTime(0, t, .03); try { n.src.stop(t + .15) } catch {} this.sound.speaking(false); this.sub.clear() }
  // the small sounds: x 0 to 1 across the page
  box0() { this.sounds ??= Promise.all([get('/pick/sounds.json').then(r => r.json()), get('/pick/sounds.webm').then(r => r.arrayBuffer()).then(b => this.ctx.decodeAudioData(b))]).then(([map, buf]) => { this.box = { map, buf } }).catch(e => console.warn(e.message)) }
  small(who, name, x, loud = 1) { if (this.mute || !this.mixer || !(this.page.prefs.effects > 0)) return; if (!this.box) return this.box0()
    const l = this.box.map[/^(glass|bump|blow)$/.test(name) ? name : who + '_' + name]; if (!l) return; const [at, len] = l[Math.random() * l.length | 0], ctx = this.ctx, s = ctx.createBufferSource(), g = ctx.createGain(), p = ctx.createStereoPanner(); s.buffer = this.box.buf; s.playbackRate.value = .96 + Math.random() * .08; g.gain.value = .8 * loud * (this.page.prefs.effects / 100) ** 2; p.pan.value = (x - .5) * 1.2; s.connect(g).connect(p).connect(this.mixer.world ?? this.mixer.direct); s.start(0, at, len) }
}
