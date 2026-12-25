// Whether he says something, and what. No sound and no page in here: events with their time go in, orders come out through `act`:
//   say  { id, take, line, clip, at, rate, skip, fade, parts, loop }   at = behaviour time of his first sound
//   cut  { item, fade }      stop it (or never start it)
//   keep                     the memory for the next visit has changed
// Every rule of lines.json is applied here; what its words mean stands in rules.js.
import { Keys } from './keys.js'
import { NEEDS, LIVE, SILENT, BUSY, EVERY, STORY, LOOP_END, HOLDS, ANSWERS } from './rules.js'

const SAID = .8, LAST = .5, AGAIN = 40 // share of a sentence that counts as heard; the last half second is his; seconds before he tries a cut sentence again (once, then he gives it up for this visit)
const POWER = /^(powerOff|coreOut|eyeOut|bodyContact|offDone|powerOn|eyeOn|pushUp|shakeOff|powerUp|guardCore|coreParry)$/ // the switch in his chest (alive/power.js)
const WAITING = new Set(['wait', 'night']), clamp = (x, a, b) => Math.max(a, Math.min(b, x))
const spoken = l => l.kind === 'line' || WAITING.has(l.group) // the bored breath takes the place of a sentence; a grunt does not

export class Mind {
  constructor({ script, act, random = Math.random, world = {}, memory, ready = () => true }) {
    this.lines = script.lines; this.act = act; this.random = random; this.world = world; this.ready = ready; this.clips = new Map()
    for (const c of script.clips) { if (!this.clips.has(c.id)) this.clips.set(c.id, []); this.clips.get(c.id).push(c) }
    this.byEvent = new Map(); for (const l of this.lines) { const k = l.cue.event; if (!this.byEvent.has(k)) this.byEvent.set(k, []); this.byEvent.get(k).push(l) }
    this.memory = { sound: !!memory?.sound, seen: [...memory?.seen || []], heard: [...memory?.heard || []], hellos: [...memory?.hellos || []].slice(-5), visits: memory?.visits || 0, counted: memory?.counted ?? -9 }; this.quiet = false; this.t = 0
    this.played = new Map(); this.seen = new Set(); this.count = {}; this.shoves = []; this.talks = []; this.lost = 0; this.streak = { n: 0, said: '' }; this.plan = []; this.soon = []; this.later = []; this.windows = []; this.take = {}
    Object.assign(this, { off: null, bit: null, runs: 0, fresh: false, shoulder: '', recount: false, parries: 0, danceCut: false, sulkShoves: 0, dodges: 0, hiding: '', found: 0, butts: 0, cracks: 0, close: false, result: '', shadows: 0, punchAt: -9, afterBang: false, angryAt: -99, spokeAt: -99, waitedAt: -99, waited: 0, menuAt: -99, tries: 0 }); this.keys = new Keys(this); this.room = ''; this.owed = false // room: he stands beside the settings, where he only talks about keys
  }

  // ---------- what the rules ask for
  // said = most of it was heard. What a click cut to pieces has not been said: nothing builds on it, and he may try again later
  told(id) { return !!this.played.get(id)?.said }
  heard(id) { return this.memory.heard.includes(id) || this.told(id) }
  just(id) { const p = this.played.get(id); return !!p && p.run === this.runs && this.t - p.t < 15 || this.plan.some(i => i.line.id === id && i.run === this.runs) }
  get still() { return Math.min(this.t - (this.shoves.at(-1)?.t ?? -99), this.t - (this.missAt ?? -99), this.t - (this.world.moved ?? -99)) }
  get angry() { return this.t - this.angryAt < 20 || !!this.bit && /^(confront|sulk|colour|tantrum|spinner|swat)$/.test(this.bit.name) }
  // how many events like this cue the scene has had, this one included
  nth(cue, before = Infinity) { let n = 0; for (const e of this.bit?.events || []) if (e.t < before && like(cue, e)) n++; return n }

  // ---------- in
  event(name, d = {}, t = this.t) {
    this.t = Math.max(this.t, t); const id = d.name ?? d.what ?? d.part ?? '', e = { name, id, d, t }; if (this.power(e)) return
    if (name === 'soon') { this.soon.push({ ...e, name: d.event, id: d.name ?? '', t: t + d.in, d: {}, run: this.runs, known: d.name != null }); return }
    if (name === 'room') { this.room = id; return } if (name === 'keys') return this.keys.event(e); if (name === 'soundOn' && this.room) { this.owed = true; return } // the greeting belongs to the home screen: he keeps it until then
    if (name === 'servo' && d.strength <= .2) return // his joints are never quite still; that is not a cue
    // an announced event: what had to start early is on its way already
    const s = this.soon.findIndex(s => s.name === name && s.run === this.runs && Math.abs(s.t - t) < .3); if (s >= 0) { e.early = this.soon[s].asked; this.soon.splice(s, 1) }
    this.note(e); this.silence(e); if (name === 'leave') { this.room = ''; this.keys.clear() }
    if (!this.quiet) this.answer(e, l => !e.early?.has(l))
    if (name === 'shove' && this.afterBang && (this.told('fin_6') || ++this.afterBang > 5)) this.afterBang = false; if (/^(shove|soundOn)$/.test(name) && this.fresh) { this.fresh = false; this.memory.sound = true; this.memory.visits++; this.act('keep') }
    if (name === 'home' && this.owed) { this.owed = false; return this.event('soundOn', { hit: false }, t) }
    if (name === 'bitEnd') { if (this.bit?.name === id) this.bit = null; if (!this.quiet) this.soon.length = 0 }
  }
  // Somebody has found his switch. From powerOff to powerOn he does not exist: no line, no waiting, no greeting, whatever happens. Until he stands and looks (powerUp) only the waking itself has a sound
  power(e) {
    const { name, id, d, t } = e; if (!POWER.test(name)) { if (!this.off || name === 'room') return false; if (name === 'leave') { this.still0(.06); this.room = ''; this.keys.clear() } if (name === 'soundOn' && this.off === 'waking') this.owed = true; return true } // the press that wakes him brings the sound: he greets when he stands, however slow the pictures are
    if (name === 'powerOff') { this.off = 'off'; this.still0(.02) } if (name === 'powerOn') { this.off = 'waking'; this.still0(.12) } const up = name === 'powerUp'; if (up) this.off = null; if (up && this.owed && !this.room && !this.quiet) { this.owed = false; this.event('soundOn', { hit: false }, t); return true }
    if (this.quiet || this.off === 'off' && name !== 'powerOff') return true
    const fit = (this.byEvent.get(name) || []).filter(l => l.group === 'power' && like(l.cue, e) && !this.played.has(l.id) && this.has(l.id) && this.ready(l.id)), guard = /^(guardCore|coreParry)$/.test(name); if (!fit.length || guard && this.plan.some(i => spoken(i.line))) return true
    if (up) for (const i of [...this.plan]) this.drop(i, .1); const fresh = fit.filter(l => !this.memory.heard.includes(l.id)), pool = fresh.length ? fresh : fit; this.say(pool[this.random() * pool.length | 0], e); return true
  }
  // The watchdog (index.js, once a second): nothing that got lost on the way may keep him silent for good, or let him talk while he is switched off. state = what his switch says itself
  check(state) {
    if (state === 'on' && this.off) { if ((this.astray = (this.astray || 0) + 1) > 2) { this.astray = 0; this.off = null; return 'power' } } else this.astray = 0
    if (state === 'off' && !this.off) { this.off = 'off'; this.still0(.06); return 'off' }
    for (const i of [...this.plan]) if (i.loop && this.t - i.from > 20) { this.drop(i, .12); return 'loop' }
    return ''
  }
  still0(fade) { for (const i of [...this.plan]) this.drop(i, fade); this.later.length = this.soon.length = this.windows.length = 0; this.bit = null; this.runs++ }
  tick(t) {
    this.t = Math.max(this.t, t); const S = this.soon; this.soon = S.filter(s => s.t > t - .3 && s.run === this.runs)
    if (!this.quiet) for (const s of this.soon) if (!s.asked) { const own = this.lines.filter(l => l.cue.offset < .16); s.asked = new Set(own); this.answer(s, l => s.asked.has(l) && (s.known || !l.cue.name), true) }
    for (const w of [...this.later]) if (t > w.until || w.e.t < (this.world.moved ?? -1) && w.e.name !== 'pointerGone') this.later.splice(this.later.indexOf(w), 1); else if (t > w.due && !this.bit && t - (this.freeAt ?? -9) > .5) { this.later.splice(this.later.indexOf(w), 1); if (!this.quiet) this.answer({ ...w.e, t: t - (w.line ? w.line.cue.offset : 0), due: true }) }
    for (const i of [...this.plan]) if (!i.on && t > i.from - .1 && i.line.needs.some(n => LIVE.has(n) && !NEEDS[n](this, i.e, i.line))) this.drop(i)
    for (const i of this.plan) if (!i.on && t >= i.from) this.begun(i)
    this.listened(t)
    this.plan = this.plan.filter(i => t < i.to || i.loop); if (this.room) this.keys.tick(t)
  }

  // ---------- facts
  note(e) {
    const { name, id, d, t } = e, C = this.count, end = this.bit
    if (name === 'bit' && !id.includes('.')) { this.bit = { name: id, from: t, events: [] }; this.runs++; this.result = ''; this.close = false; this.tries = 0; if (id === 'parry') this.parries++; if (id !== 'sulk' && id !== 'back') this.sulkShoves = 0 }
    this.bit?.events.push(e); C[name] = (C[name] || 0) + 1
    if (LOOP_END.has(name)) for (const i of [...this.plan]) if (i.loop) this.drop(i, .12)
    for (const i of [...this.plan]) if (i.line.cutBy === name && i.e !== e && t - i.from > .1) this.drop(i, .012) // hard, in the middle of the word
    switch (name) {
      case 'bitEnd': this.freeAt = t; if (d.interrupted) { if (id === 'dance') this.danceCut = true; for (const i of [...this.plan]) if (i.tied && !i.on && i.run === this.runs) this.drop(i) } if (id === 'confront' || id === 'flee') { this.close = false; this.hiding = '' } if (id === 'confront') { this.recount = true; this.streak = { n: 0, said: '' } } break
      case 'shove': {
        this.listened(t); for (const i of [...this.plan]) if (this.stays(i)) i.last = i.on; else if (i.on && i.line.kind === 'line' && !i.line.cutBy && i.to - t < LAST) { i.last = true; this.said(i) } else if (i.on && i.line.kind === 'line' && !i.said) { this.lost++; this.drop(i, i.line.cutBy ? .012 : .06) } else this.drop(i, i.line.cutBy ? .012 : .06) // half a word before the end he finishes
        const S = this.streak; if (t - (this.shoves.at(-1)?.t ?? -99) >= 12) { S.n = 0; S.said = '' } S.n++; e.first = C.shove === 1; e.gap = t - (this.shoves.at(-1)?.t ?? -99); this.shoves.push({ t, part: id, kind: id.split('_')[0], gap: e.gap }); if (this.shoves.length > 40) this.shoves.shift()
        if (this.bit?.name === 'sulk') this.sulkShoves++; else if (!(this.sulkShoves && t - this.shoves.at(-2)?.t < 6)) this.sulkShoves = 0; break }
      case 'answer': for (const i of [...this.plan]) if (!i.on && i.e.name === 'shove' && spoken(i.line) && this.tier(i.line) > 0) this.drop(i); break // the scene has its own answer; only the count goes on
      case 'mood': if (/annoyed|outburst|confront|sulk/.test(id)) this.angryAt = t; break
      case 'miss': this.missAt = t; if (this.bit) this.bit.missed = true; break
      case 'fail': if (end?.name === 'flex') this.see('flex'); break
      case 'swing': if (id === 'shadow') { this.shadows++; this.see('shadow') } break
      case 'dodge': if (end?.name === 'dodge') this.dodges++; break
      case 'flee': this.hiding = id; this.found = 0; break
      case 'found': this.found = d.nth ?? this.found + 1; for (const i of [...this.plan]) if (i.line.kind === 'line' && i.e !== e && /^(sneak|peek)$/.test(i.e.name)) this.drop(i); break // nobody goes on being a letter once he is found
      case 'focus': this.close = true; break
      case 'result': this.result = id; break
      case 'confront': this.cracks = 0; break
      case 'glass': if (id === 'butt') this.butts++; break
      case 'crack': this.cracks = d.nth ?? this.cracks + 1; break
      case 'punchGlass': this.punchAt = t; break
      case 'restart': this.afterBang = 1; this.close = false; break
      case 'return': case 'home': for (const i of [...this.plan]) if (!i.on && i.e.name === 'pointerGone') this.drop(i); this.later = this.later.filter(w => w.e.name !== 'pointerGone'); break
      case 'leave': for (const i of [...this.plan]) this.drop(i, .06); this.later.length = this.soon.length = this.windows.length = 0; this.bit = null; break
    }
  }
  see(what) { this.seen.add(what); if (!this.memory.seen.includes(what)) queueMicrotask(() => { this.memory.seen.push(what); this.act('keep') }) } // "seen before" is not this very moment
  silence(e) {
    for (const w of this.windows) for (const [name, u] of w.rule.until) if (name === e.name && like(u, e) && (!u.nth || this.nth({ event: name, ...u }) === u.nth)) w.to = Math.min(w.to, e.t + (u.off || 0))
    if (e.name === 'bitEnd') this.windows = this.windows.filter(w => !w.rule.bit || w.rule.bit !== e.id)
    this.windows = this.windows.filter(w => this.t < w.to + 1)
    for (const rule of SILENT) if (rule && rule.from[0] === e.name && (!rule.bit || this.bit?.name === rule.bit) && (!rule.on || rule.on(this, e)) && like(rule.from[1], e) && (!rule.from[1].nth || this.nth({ event: e.name, ...rule.from[1] }) === rule.from[1].nth)) {
      const w = { rule, from: e.t + (rule.from[1].off || 0), to: e.t + 9 }; for (const [name, u] of rule.until) if (name === e.name && like(u, e)) w.to = e.t + (u.off || 0); if (w.to <= w.from) continue
      this.windows.push(w); for (const i of [...this.plan]) if (!i.on && i.line.kind === 'line' && i.e !== e && i.from > w.from + .02 && i.from < w.to - .02) this.drop(i) }
  }
  hushed(at, e) { return this.windows.some(w => { let to = w.to; if (e.known !== undefined) for (const [name, u] of w.rule.until) if (name === e.name) to = Math.min(to, e.t + (u.off || 0)); return at > w.from - .02 && at < to - .02 }) }

  // ---------- does this line belong to this event, here and now?
  fits(l, e) {
    const c = l.cue, b = this.bit?.name || '', [scene, part] = l.bit.split(':'); if (!like(c, e)) return false
    if (l.part && e.name === 'shove' && l.part !== e.id && l.part !== e.id.split('_')[0]) return false
    const nth = c.nth ?? (EVERY.has(c.event) ? 0 : 1); if (nth && this.nth(c, e.known === undefined ? Infinity : e.t) + (e.known === undefined ? 0 : 1 + this.soon.filter(s => s !== e && s.run === e.run && s.t < e.t && like(c, s)).length) !== nth) return false
    switch (scene) {
      case 'soundOn': return true
      case 'shove': return e.name === 'shove' && (l.kind === 'sound' ? !(b === 'dance' && this.has('dbrk_fx')) : !BUSY.has(b) && b !== 'sulk' && b !== 'dance')
      case 'idle': case 'night': return !b || e.name === 'hoverBody' && !BUSY.has(b)
      case 'menu': return !BUSY.has(b); case 'return': return !b || !BUSY.has(b)
      case 'dodge': case 'triumph': case 'trust': return b === scene || !b && e.name === scene || scene === 'trust'
      case 'breath': case 'walk': case 'walkBack': case 'headbutt': return b === 'confront' && !(scene === 'walk' && this.close)
      case 'staring contest': return b === 'confront' && !this.result
      case 'close': return b === 'confront' && !this.result && !(part === 'shutter' && this.busyHead())
      case 'end': return b === 'confront' && this.result === ({ beaten: 'user', blinks: 'user', wins: 'volt', enough: '' })[part]
      case 'confront': return b === 'confront' && !this.result
      case 'shatter': if (e.name === 'punchGlass' && this.bit?.events.some(x => x.name === 'finale')) return false // the last punch has the yell
        return e.name === 'whistle' ? /^(whistle|innocent)$/.test(b) : e.name === 'shove' ? !BUSY.has(b) : b === 'confront'
      default: return b === scene
    }
  }
  has(id) { return this.clips.has(id) }
  busyHead() { const E = this.bit.events; for (let i = E.length - 2; i >= 0; i--) if (/^(windup|glass|counter|stare|mock|bluff|dizzy)$/.test(E[i].name)) return /^(windup|bluff)$/.test(E[i].name); return false } // lids that shut because he is just lunging out are no joke
  may(l, e) { // may it be said (again)?
    const p = this.played.get(l.id), ok = l.again === 'free' ? true : l.again === 'visit' ? !p || !p.said && p.tries < 3 && (p.tries < 2 || l.group === 'count') && this.t - p.t > (l.group !== 'count' || p.tries > 1 ? AGAIN : 0) : !p || this.t - p.t > parseFloat(l.again)
    return ok && !this.plan.some(i => i.line.id === l.id && !(l.again === 'free')) && this.has(l.id) && this.ready(l.id) && l.needs.every(n => NEEDS[n](this, e, l))
  }

  // ---------- choosing
  answer(e, only, early = false) {
    const all = (this.byEvent.get(e.name) || []).filter(l => only ? only(l) : true); if (!all.length) return
    if (!e.due && (e.name === 'idle' || e.name === 'pointerGone')) { const line = e.name === 'pointerGone' ? all[0] : null; this.later.push({ e, line, due: e.t + (line ? line.cue.offset : 0), until: e.t + 16 }); return } // he waits for a free moment: not in the middle of a show
    let rest = all.filter(l => this.fits(l, e)); if (!rest.length) return
    const sounds = rest.filter(l => !spoken(l)), words = rest.filter(spoken)
    if (!(e.gap < 1.2 && sounds.every(l => l.group === 'grunt') && this.random() > .4)) this.choose(sounds, e) // twenty quick shoves are not twenty grunts
    if (this.words(e)) for (let w = words, n = 0; w.length && n < 4; n++) { // several moments of one event: "...No." and then "He started it."
      const good = w.filter(l => this.may(l, e) && this.free(l, e)); if (!good.length) break
      const first = Math.min(...good.map(l => l.cue.offset)), now = good.filter(l => l.cue.offset < first + .9); this.choose(now, e); w = w.filter(l => !now.includes(l) && l.cue.offset >= first) }
  }
  words(e) { // moments that stay without words whatever fits
    if (e.name === 'shove') { if (e.first && !this.fresh) return false; if (this.streak.n === 2 && !this.streak.said && this.bit?.name !== 'dance' && this.bit?.name !== 'sulk' && !this.afterBang) return false }
    if (/^(colourTry|stomp)$/.test(e.name) && this.tries >= 2) return false
    if (e.name === 'menu' && this.t - this.menuAt < 60) return false
    if (/^(idle|pointerGone)$/.test(e.name)) { if (this.waitedAt < Math.max(this.shoves.at(-1)?.t ?? -99, this.missAt ?? -99, this.world.moved ?? -99)) this.waited = 0; if (this.waited >= 3) return false } // after three he only stands there
    return !(/^(idle|pointerGone)$/.test(e.name) && this.t - this.waitedAt < 40)
  }
  tier(l) { return l.id === 'hello_shoved' || l.id === 'fin_6' ? -1 : l.chance === 1 && STORY.has(l.group) ? 0 : l.group === 'same' ? 1 : l.part && l.group === 'part' ? 2 : 3 }
  linked(l) { return this.tier(l) <= 0 || l.needs.some(n => / just played$/.test(n)) || this.lines.some(o => o.pair === l.id && this.just(o.id)) }
  // somebody who shoves quickly is not talked to: he waits until the shoving pauses, or says what fits between two shoves
  patience(l, e) {
    if (e.name !== 'shove' || !spoken(l)) return 0; const G = Math.max(...this.gaps, this.pace), g = Math.min(e.gap, this.pace || 99), len = this.clips.get(l.id)[0].length * .9, hurt = Math.min(2.4, .8 * this.lost)
    return g < 3 && l.cue.offset + len > g || hurt ? Math.max(0, Math.min(2.8, 1.25 * G + .15), l.cue.offset + hurt) - l.cue.offset : 0 }
  get gaps() { return [0, ...this.shoves.slice(-3).map(s => s.gap).filter(g => g < 3)] }
  // how he knows this visitor: after a pause the first shove is only the start of the next hail
  get pace() { const g = this.shoves.slice(-12).filter(s => this.t - s.t < 180 && s.gap < 3).map(s => s.gap).sort((a, b) => a - b); return g.length < 4 ? 0 : g[g.length * .8 | 0] }
  // in a hail of shoves there is only room for something short
  hail(l) { return this.shoves.filter(s => this.t - s.t < 15).length >= 5 && this.clips.get(l.id)[0].length > 1.35 }
  // while he is being shoved: three sentences a minute, apart from the ones that tell a story
  get enough() { return this.t - (this.shoves.at(-1)?.t ?? -99) < 10 && !BUSY.has(this.bit?.name) && this.talks.filter(t => this.t - t < 60).length >= 3 }
  // a scene that no shove stops: what he says in it, he says to the end
  stays(i) { return i.tied && i.line.kind === 'line' && !i.line.cutBy && i.run === this.runs && HOLDS.has(this.bit?.name) && !this.close }
  // the first sentence of a scene that the shoves have led to, and every sentence of one that they cannot stop
  answers(l, e) { const b = this.bit?.name; return e.name !== 'shove' && l.kind === 'line' && ANSWERS.has(b) && (this.toldRun !== this.runs || HOLDS.has(b) && !this.close) }
  // two clicks within a few seconds: the next one is on its way, and it would cut him short
  restless(at) { const S = this.shoves, n = S.length; return n > 1 && at - S[n - 1].t < 4 && at - S[n - 2].t < 7 }
  free(l, e) { // room for it: the voice, the pause after the last line, and the moments that belong to silence
    const at = e.t + l.cue.offset + this.patience(l, e), len = this.clips.get(l.id)[0].length; if (this.tier(l) > 0 && !this.answers(l, e) && (this.enough || this.hail(l) || e.name !== 'shove' && l.kind === 'line' && this.restless(at))) return false; if (l.kind === 'line' && this.hushed(at, e)) return false
    if (this.plan.some(i => spoken(i.line) && !this.stale(i, l, e, at) && at < i.to + .02 && at + len > i.from)) return false; if (this.plan.some(i => i.held && at < i.to - .05 && at + len > i.from)) return false
    const gap = this.linked(l) ? 0 : !this.angry ? 7 : this.spokeRun === this.runs && this.bit ? 1.1 : 3, end = Math.max(this.spokeAt, ...this.plan.filter(i => spoken(i.line) && !this.stale(i, l, e, at)).map(i => i.to)); return at - end >= gap
  }
  // a remark that still waits for its moment gives way to something that happened since
  stale(i, l, e, at) { return !WAITING.has(l.group) && !i.on && i.e !== e && i.e.t < e.t && i.from > at - .1 && this.tier(l) <= this.tier(i.line) }
  choose(list, e) {
    list = list.filter(l => this.may(l, e)); if (!list.length) return
    const best = Math.min(...list.map(l => this.tier(l))), top = list.filter(l => this.tier(l) === best), ever = top.filter(l => l.needs.includes('first sound ever')), pool = ever.length ? ever : top
    const w = pool.map(l => (1 + 2 * l.needs.length) * (this.memory.heard.includes(l.id) ? .15 : 1)); let x = this.random() * w.reduce((a, b) => a + b, 0), k = 0; while (k < w.length - 1 && (x -= w[k]) >= 0) k++
    const l = pool[k]; if (this.random() < l.chance) this.say(l, e) // if chance says no he stays silent, and nobody jumps in
  }
  say(l, e) {
    const all = this.clips.get(l.id), here = all.filter(c => this.ready(l.id, c)), C = here.length ? here : all; let n = C.length > 1 ? this.random() * C.length | 0 : 0; if (C.length > 1 && C[n] === all[this.take[l.id]]) n = (n + 1) % C.length // only takes that have arrived, and never the same twice
    const clip = C[n], at = Math.max(e.t + l.cue.offset + this.patience(l, e), e.known === undefined ? e.t : 0), i = { line: l, clip, id: l.id, take: clip.take, e, run: this.runs, tied: !/^(shove|trust|bitEnd|menu|menuDither|soundOn|home|return|pointerGone|idle|restart|colourFixed|keys)$/.test(e.name), at, from: at, rate: 1, skip: 0, loop: !!clip.loop }
    this.shape(i, e); i.to = i.loop ? Infinity : i.from + (clip.length - i.skip) / i.rate; if (i.until) i.to = i.until; if (i.fade) i.to = Math.min(i.to, i.fade)
    if (!spoken(l) && this.plan.some(o => o.last && e.name !== 'splutter' || o.on && spoken(o.line) && !o.line.cutBy && o.to - i.from < .6 && !/^(shove|splutter)$/.test(e.name))) return // he is just finishing his sentence
    if (!spoken(l)) for (const o of [...this.plan]) if (!spoken(o.line)) { if (o.from < i.to && i.from < o.to) this.trim(o, i.from) } else if (o.from < i.to && i.from < o.to) { // a sentence is on the way
      if (i.held && o.from < e.t - .3 && o.to < i.to - .2) { i.skip += (o.to - i.from) * i.rate; i.from = o.to } else if (this.tier(l) === 0 || /^(shove|splutter|glass|counter)$/.test(e.name)) this.trim(o, i.from); else return }
    if (spoken(l)) for (const o of [...this.plan]) if (spoken(o.line) && this.stale(o, l, e, i.from)) this.drop(o)
    if (spoken(l)) for (const o of [...this.plan]) if (!spoken(o.line) && o.to > i.from) this.trim(o, i.from) // the end of a grunt makes room for the word
    if (/^col_try|^col_almost/.test(l.id)) this.tries++; if (l.group === 'menu') this.menuAt = this.t; if (WAITING.has(l.group)) { this.waitedAt = this.t; this.waited++ }
    this.plan.push(i); this.act('say', { item: i })
  }
  // sounds that have to be as long as the movement
  shape(i, e) {
    const L = i.clip.length, D = e.d.duration
    if (i.line.cue.each) { // one syllable, one stomp: the other stomps are announced, too
      const at = [e, ...this.soon.filter(s => s !== e && s.run === this.runs && s.t > e.t && like(i.line.cue, s))].sort((a, b) => a.t - b.t).slice(0, i.line.cue.each).map(s => s.t), B = i.clip.beats
      if (at.length === B.length && at.every((t, k) => Math.abs(t - at[0] - B[k]) < .25)) i.parts = B.map((b, k) => ({ at: at[k] + i.line.cue.offset, from: b, to: B[k + 1] ?? L })); if (i.parts) i.until = i.parts.at(-1).at + L - B.at(-1) }
    else if (i.id === 'dance_hum') { const b = [e, ...this.soon.filter(s => s.name === 'beat' && s.t > e.t)].map(s => s.t); if (b.length > 4) i.rate = clamp(.5 / ((b.at(-1) - b[0]) / (b.length - 1)), .9, 1.1) } // his tune in the tempo of his feet
    else if (i.id === 'inhale_fx' && D) { i.held = true; i.rate = clamp(L / D, .92, 1.12); i.skip = Math.max(0, L - D * i.rate); i.from += Math.max(0, D - L / i.rate) } // the last gulp is the joke: the ends meet
    else if (i.id === 'exhale_fx' && D) { i.held = D > 1; i.rate = clamp(L / D, 1, 1.12); if (D < L / i.rate - .1) i.fade = i.from + D + .15 }
    else if (i.line.kind === 'tune' && e.d.bars && e.d.bars < 2) i.skip = L * (1 - e.d.bars / 2) // only the last bar: it ends as the tune ends
  }
  begun(i) {
    i.on = true; this.take[i.id] = this.clips.get(i.id).indexOf(i.clip); this.played.set(i.id, { t: i.from, run: i.run, said: i.line.kind !== 'line', tries: (this.played.get(i.id)?.tries || 0) + 1 }); if (spoken(i.line)) { this.spokeAt = i.to; this.spokeRun = i.run } if (i.tied && i.line.kind === 'line') this.toldRun = i.run
    if (i.line.kind === 'line' && this.tier(i.line) >= 0) { this.talks.push(i.from); if (this.talks.length > 9) this.talks.shift() } if (i.id === 'count_1') this.recount = false }
  listened(t) { for (const i of this.plan) if (i.on && !i.said && i.line.kind === 'line' && t >= i.from + SAID * Math.min((i.clip.length - i.skip) / i.rate, i.until ? i.until - i.from : 99)) this.said(i) }
  said(i) {
    if (i.said) return; i.said = true; const p = this.played.get(i.id), M = this.memory, H = M.heard; this.lost = 0; if (p) p.said = true
    if (i.e.name === 'shove') this.streak.said = i.id === 'count_1' ? '' : i.id; if (i.id === 'shoulder_1') this.shoulder = i.e.id; if (i.id === 'count_6') this.recount = true; if (i.id === 'count_3') M.counted = M.visits
    if (/^hello_/.test(i.id)) { M.hellos = [...M.hellos.filter(h => h !== i.id), i.id].slice(-5) } if (H.includes(i.id)) H.splice(H.indexOf(i.id), 1); H.push(i.id); if (H.length > 40) H.shift(); this.act('keep') }
  trim(o, at) { if (o.from > at - .15) return this.drop(o); o.to = Math.min(o.to, at); this.act('cut', { item: o, at: Math.max(at, this.t), fade: .06 }) }
  drop(i, fade = .06) { const k = this.plan.indexOf(i); if (k < 0) return; this.plan.splice(k, 1); if (i.on) { i.to = this.t; if (spoken(i.line)) this.spokeAt = this.t } this.act('cut', { item: i, at: this.t, fade }) }
}
const like = (c, e) => (!c.event || c.event === e.name) && (!c.name || c.name === e.id) && (!c.min || (e.d.strength ?? (e.known === undefined ? 0 : 1)) >= c.min)
