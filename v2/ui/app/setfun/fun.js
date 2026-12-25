// The settings, seen by Volt. He is the same man as beside the page of the keys (alive/desk.js); here every control does something to him.
// Nothing on the page calls him: he compares the settings (kb.prefs) whenever they have been saved ("kb-volume"), so a slider, a key, a gamepad and a finger are all the same to him.
//   the knob moves -> LIVE   it has rested for .4 s -> AFTER and a remark   a switch, a choice -> FLIP   nobody does anything -> small things, seldom a prank
// He only ever reads the settings. Whatever he seems to change (PRANK.push) is a picture of it.
import { Brain } from '../alive/brain.js'
import { Desk, PARTS } from '../alive/desk.js'
import { POSTURE } from '../alive/body.js'
import { PUZZLED, WARN, ANNOYED, SULK, SHOW } from '../alive/bits.js'
import { clamp, smooth } from '../alive/math.js'
import { Say } from './say.js'
import { LIVE, AFTER, FLIP, MUTED, PRANK, knock1, groove, sign } from './acts.js'
import { Glass1, Waves, drop, reach, lift, nudge } from './things.js'
const REST = .4, SLIDERS = ['master', 'music', 'effects', 'voice'], FLIPS = { muted: 'mute', subs: 'subs', hints: 'hints', calm: 'calm', fps: 'fps' }, CHOICES = { quality: 'quality', strobe: 'strobe' }, $ = s => document.querySelector(s), FULL = p => Object.fromEntries([...SLIDERS, ...Object.keys(FLIPS), ...Object.keys(CHOICES)].map(k => [k, p[k]]))
// how he stands: at the sound with both ears, for the picture like a picture, before the keys with his hands ready
Object.assign(POSTURE, { deskPicture: { ...POSTURE.desk, chest: [-4, -4, 0], pel: [-10, 0, 2], hip: [-.03, .04, -.02], hL: ['p', .10, .30, .06], eL: [-.25, 1, .1], uL: [0, 5], gL: [1, 1, 1, 1, 1] }, deskControls: { ...POSTURE.desk, chest: [-14, 9, 2], hL: ['c', .36, .16, -.36], hR: ['c', .33, .13, -.40], eL: [-.15, 1, -.3], eR: [-.15, 1, -.3], gL: [.4, .55, .6, .65, .7], gR: [.4, .55, .6, .65, .7] } })
const STANCE = { sound: 'desk', picture: 'deskPicture', controls: 'deskControls' }, EVERYDAY = { puzzled: ['tilt', 'whoWasIt', 'inspect'], warning: ['finger', 'dust', 'watching'], annoyed: ['tapping', 'knuckles', 'stomp'] }

export class Fun extends Desk {
  constructor(body, rand, w) {
    super(body, rand, w); this.say = new Say(this); this.glass = new Glass1(this); this.waves = new Waves(); this.falling = []; this.SAY = PARTS.SAY; this.live = null; this.L0 = null; this.forgot = 0; this.whirl = 0; this.asked = 0; this.touched = 0; this.was = FULL(kb.prefs); this.slid = -9
    const mouth = w.voice; w.voice = s => mouth.call(w, this.here ? this.say.mouth(s) : s)
    addEventListener('kb-volume', () => this.compare()); document.addEventListener('click', e => { if (this.here && e.target.closest?.('[data-forget]')) this.forget() }); document.addEventListener('fullscreenchange', () => this.here && this.flip(document.fullscreenElement ? 'full.on' : 'full.off'))
    const busy = e => { if (!this.here) return; this.touched = this.t; const c = e.target.closest?.('[data-pref],[data-flip]'), k = c?.dataset.pref || c?.dataset.flip || ''; if (k !== this.over?.k) this.over = { k, t: this.t }; if (e.type !== 'pointermove' || k) this.caught() }; for (const n of ['pointermove', 'pointerdown', 'focusin', 'wheel', 'keydown']) document.addEventListener(n, busy, { passive: true, capture: true })
  }
  get here() { return this.w.active && this.w.room === 'desk' && this.w.brain === this }
  get calm() { return this.w.calm() }
  // ---------- in and out
  start() { super.start(); this.was = FULL(kb.prefs); this.live = null; this.whirl = 0; this.touched = this.t; this.bored = this.r.in(17, 26); this.tab = ''; this.look0(true) }
  end() { this.leaving = true; super.end(); this.leaving = false; this.falling = drop(this.falling, 0, true); this.live = null; this.whirl = 0; this.say.end(); this.waves.end(); this.glass.set(false); reach(false); lift(0); this.tidy() }
  tidy() { for (const e of document.querySelectorAll('input[type=range]')) if (e.style.getPropertyValue('--nudge')) nudge(e, 0) }
  // which page: his stand, and now and then a word about it
  look0(quiet) { const t = kb.route?.tab; if (!t || t === this.tab) return; const first = !this.tab; this.tab = t; this.stance = STANCE[t] || 'desk'; if (!this.script) this.b.take(this.stance); this.glass.set(t === 'picture' && kb.prefs.strobe === 'full' && !this.calm); if (first || quiet || this.waiting || this.dancing) return; if (this.r() < .75) this.flip('tab.' + t) }
  // ---------- the page has saved something
  compare() {
    const was = this.was, now = this.was = FULL(kb.prefs); if (!this.here) return; this.input = this.touched = this.t; this.caught()
    for (const k of SLIDERS) if (was[k] !== now[k]) return this.slide(k, was[k], now[k])
    for (const k in FLIPS) if (!!was[k] !== !!now[k]) return this.flip(FLIPS[k] + (now[k] ? '.on' : '.off'))
    for (const k in CHOICES) if (was[k] !== now[k] && now[k]) return this.flip(CHOICES[k] + '.' + now[k]) }
  forget() { this.seen.n = {}; try { localStorage.removeItem('knockbots2.seen') } catch { /* nothing was kept */ } this.touched = this.t; this.flip('forget') }
  // a knob. Up and down again within the same pull is one change; too often to and fro, and he gets seasick
  slide(k, from, to) {
    let L = this.live; const d = Math.sign(to - from); if (!L || L.k !== k) { L = this.live = { k, from, turns: [], way: 0, reach: to }; this.say.hush() } L.v = to; L.t = this.t
    if (L.way && d !== L.way && Math.abs(from - L.reach) >= 12) L.turns.push(this.t); if (d !== L.way) L.reach = from; L.way = d; L.turns = L.turns.filter(t => this.t - t < 2.6); this.waiting = false
    if (kb.prefs.muted || this.calm) return; const n = 'set.live.' + k; if (k === 'music' && to <= 0) { this.L0 = L; if (!this.freeze) this.after('music.zero'); return } if (this.now !== n) { const F = k === 'music' && this.freeze ? 0 : 1; if (F) this.go(LIVE[k].call(this, L), n) } }
  rested() {
    const L = this.L0 = this.live; this.live = null; const d = L.v - L.from, p = L.k + '.'; if (kb.prefs.muted) return this.after('deaf'); if (L.turns.length >= 4 && !this.calm) return this.after('sea'); if (!d) return this.after('same')
    if (L.v <= 0) return L.k === 'music' && this.now.startsWith('set.music.zero') ? undefined : this.after(p + 'zero'); if (L.v >= 95 && d > 0) return this.after(L.k === 'master' ? 'master.upbig' : p + 'max', L.k === 'master' ? 'master.max' : ''); if (d < 0 && L.v <= 15 && (L.k === 'master' || L.k === 'voice')) return this.after(p + 'low'); if (L.k === 'master' && d >= 30 && L.v > 55) return this.after('master.upbig'); this.after(p + (d > 0 ? 'up' : 'down')) }
  after(topic, word) { if (this.calm) return this.quietly1(word || topic); const l = AFTER[topic], i = this.nth('set.' + topic, l.length); this.go(l[i].call(this), `set.${topic}.${l[i].name}`) }
  flip(topic) { if (/^mute/.test(topic)) this.asked = 1; if (!topic || this.dancing && !/mute/.test(topic)) return; this.live = null; this.say.hush(); if (topic === 'strobe.full' && kb.prefs.calm) topic = 'strobe.soft'; if (!FLIP[topic]) return; if (this.calm && topic !== 'calm.on') { if (/^strobe/.test(topic)) this.glass.set(false); return this.quietly1(topic === 'forget' && this.forgot++ ? 'forget.again' : ({ 'mute.on': '', 'mute.off': 'unmute' })[topic] ?? topic) } const l = FLIP[topic], i = this.nth('set.' + topic, l.length); this.go(l[i].call(this), `set.${topic}.${l[i].name}`) }
  // less motion: the helmet answers and the words are the same
  quietly1(topic) { if (topic) this.tell(topic, .2); this.run(PARTS.QUIET[/down|low|zero|off|deaf/.test(topic) ? 'tilt' : 'nod'].call(this), { name: 'set.calm' }) }
  nth(bag, n) { if (n < 2) return 0; const l = Array.from({ length: n }, (_, i) => bag + '#' + i), k = this.draw(bag, l); this.drawn = null; return l.indexOf(k) }
  card(list) { const n = list.map((_, i) => 'card' + list.length + '#' + i), keep = this.drawn, k = this.draw('card' + list.length, n); this.drawn = keep; return list[n.indexOf(k)] }
  go(gen, name) { const b = this.b; this.waiting = false; if (this.w.nearTo) return; b.root[0] = b.home[0]; b.root[1] = b.home[1]; if (b.posture !== this.stance) b.take(this.stance); this.sulking = false; this.idleFor = 6; this.run(gen, { name }) }
  tell(topic, wait = 0, must = 0) { if (/^voice/.test(topic) || this.L0?.k === 'voice' && topic === 'same') must = 1; if (/\.(up|down)$/.test(topic) && !must && Math.abs((this.L0?.v ?? 50) - (this.L0?.from ?? 0)) <= 10 && this.r() < .3) return; this.say.tell(topic, { in: wait, must }) } // a small step: sometimes only a look
  *quietly(max) { const t = this.t + max; yield () => !this.say.on || this.t > t } // lets him finish
  // ---------- what the acts need
  knock1(...a) { return knock1.call(this, ...a) } groove(...a) { return groove.call(this, ...a) } sign(...a) { return sign.call(this, ...a) }
  clock() { return globalThis.kb?.homeSound?.music?.beat?.() || null }
  room(x) { return Math.min(x, Math.max(0, this.w.edge(1, .2) - this.b.home[0] - .72)) }
  // his own sounds go through the desk of the home screen, which knows the volume of the effects; at mute nothing is even started
  snd(f, o) { const s = globalThis.kb?.homeSound; if (!s || !(kb.volume('effects') > 0)) return; try { s.play(f, o) } catch { /* not loaded yet */ } }
  bang(v, gong) { if (v < .02) return; if (gong) { this.snd('bang', { gain: -7, semi: -5 }); this.snd('chest', { gain: 1, semi: -5 }); return this.snd('knock', { gain: -4, semi: -7 }) } this.snd('chest', { gain: -10 + 8 * v, semi: 2 - 4 * v }) }
  // the letters of SETTINGS feel it, too
  rattle(k) { const L = this.w.letters; if (!L) return; L.l.forEach((l, i) => { if (l.mode === 'fix') { l.vr += this.r.in(-75, 75) * k; l.vx += .5 * k * (.6 + .4 * Math.sin(i + this.t * 8)); l.vy += this.r.in(-.22, .22) * k } }) }
  quake(k) { const L = this.w.letters; if (!L || this.calm) return; L.jump(true, .8 * k, 0) }
  // ---------- nobody does anything
  idle() { if (this.waiting) return this.await(); if (kb.prefs.muted && this.r() < .45) return this.show('desk', MUTED); const quiet = this.t - this.touched; if (!this.calm && quiet > this.bored && !document.hidden && !this.w.stageBusy) { this.touched = this.t - this.bored * .35; this.bored = this.r.in(20, 34); return this.prank() } this.show('desk', PARTS.IDLE) }
  prank(name) { const S = this.tab === 'sound', set = { ...(S && !kb.prefs.muted && !this.w.l.small ? { push: PRANK.push } : {}), ...(this.w.l.small ? {} : { paper: PRANK.paper }), ...(this.w.glyphs?.[0]?.cap > 0 ? { letter: SHOW.lean } : {}), polish: SHOW.polish, owl: SHOW.owl }, l = Object.keys(set), n = name || this.draw('prank', l, { push: 1.6, paper: 1.2, letter: 1.2, polish: .5, owl: .5 }); if (!set[n]) return; this.go(set[n].call(this), 'prank.' + n); if (n === 'letter') this.say.tell('letter', { in: 5.2 }) }
  // somebody is back at the page: the hand goes off the paper at once
  caught() { if (/^prank\.(push|paper)$/.test(this.now)) { this.stop(); this.finished('prank'); this.idleFor = 5 } }
  finished(n) { const b = this.b; b.release(.45); this.emit('bitEnd', { name: n }); if (Math.hypot(b.root[0] - b.home[0], b.root[1] - b.home[1]) > .46 && n !== 'back') return this.run(this.homeward(), { name: 'back' }); if (b.posture !== this.stance) b.take(this.stance); if (b.clip) b.stop(.4); b.root[0] = b.home[0]; b.root[1] = b.home[1]; b.tempo = 1; b.life = 1; this.idleFor = this.waiting ? .15 : this.r.in(5, 10); if (this.encore) { this.encore = 0; this.dance() } }
  key(what, code) { if (what === 'wait' || /^(change|swap|same|refused|cancel|reset)$/.test(what)) { this.say.hush(); this.live = null } super.key(what, code) }
  names() { return [...super.names(), ...Object.keys(AFTER).map(n => 'after:' + n), ...Object.keys(FLIP).map(n => 'flip:' + n), ...Object.keys(PRANK).map(n => 'prank:' + n), 'prank:letter', 'prank:polish', 'prank:owl'] }
  perform(name) { const [n, k] = name.split(':'); if (n === 'after') { this.L0 ??= { k: k.split('.')[0], v: 80, from: 20 }; return this.after(k) } if (n === 'flip') return this.flip(k); if (n === 'prank') return this.prank(k); super.perform(name) }
  // ---------- a shove. As on the home screen, only that he never comes to the glass here: when it is enough he turns his back on you
  get level() { return Math.min(2, super.level) }
  poke(h, v, px) { this.touched = this.t; const c = h && this.w.power?.core?.()?.at, s = c && this.w.screen(c); if (s && px && /chest|belly/.test(h.part) && Math.hypot(px.x - s[0], px.y - s[1]) < s[2] * .085 && !this.calm) { this.anger += 6; this.b.shove(h.part, h.p, [0, 0, -.35]); return this.go(FLIP.core[0].call(this), 'set.core') } this.live = null; this.waiting = false; this.say.hush(); Brain.prototype.poke.call(this, h, v, px) }
  heed(dt) { if (!this.live && !/^set\.|^keys/.test(this.now)) Brain.prototype.heed.call(this, dt) }
  duty(dt) { if (this.t - this.touched > .8 && !this.live && !this.waiting) Brain.prototype.duty.call(this, dt) }
  vandal(i, what) { Brain.prototype.vandal.call(this, i, what) }
  react() { const l = this.level, name = ['puzzled', 'warning', 'annoyed'][l], S = [PUZZLED, WARN, ANNOYED][l]; this.must = false; this.shown = l; this.emit('mood', { name, strength: l / 4 }); if (this.calm) return this.show('soft', PARTS.QUIET); const n = this.draw('l' + l, EVERYDAY[name]); this.run(S[n].call(this), { name: n }) }
  enough() { this.anger = 30; this.taps = 0; this.cues = this.cues.filter(c => !c.re); if (this.calm) return this.react(); this.emit('mood', { name: 'sulk', strength: .5 }); this.run(SULK.call(this), { name: 'sulk' }) }
  // ---------- every step
  tick(dt) {
    if (this.lay !== this.w.l) { const l = this.lay = this.w.l, e = document.documentElement.style; e.setProperty('--volt-x', Math.round(l.x) + 'px'); e.setProperty('--volt-w', Math.round(l.W - (l.left || 0) - 30) + 'px') }
    if (this.w.glyphs?.length && !(this.w.glyphs[0].cap > 0)) this.w.bindLetters() // the word had no size yet
    this.look0(); if (this.live && this.t - this.live.t > REST) this.rested()
    const o = this.over; if (o?.k === 'muted' && !kb.prefs.muted && !this.asked && this.t - o.t > 1.15 && !this.live && !/^set\./.test(this.now) && (o.t > .5)) { this.asked = 1; this.flip('sure') }
    super.tick(dt); this.spiral += ((this.whirl || 0) - (this.spiral || 0)) * Math.min(1, dt * 5); this.say.tick(dt); this.glass.tick(); this.falling = drop(this.falling, dt)
    const L = this.live, h = L?.k === 'master' && !this.w.l.small && !kb.prefs.muted && !this.calm && L.way > 0 ? smooth((L.v - 58) / 42) : 0; if (h || this.waves.l.length) { const e = $('[data-pref=master]')?.getBoundingClientRect(); this.waves.tick(dt, this.w.l.left ?? 0, e ? e.y + e.height / 2 : 300, h) }
  }
}
