// The second half of the signatures (rules of version 2) as the page shows it: the lights of Volt's coil and Brass' gauge beside the signature line,
// the second step of the own signature as a prompt (Steps), "Too far away" after a blow into the air (Reach), and the signs of the other robot that no mind announces (data.js, SIGNS). Reads the state of the fight only.
import { RULES } from '../rules.js'
import { SIGNS, STEPS } from '../data.js'
import { kbd, nameOf } from '../keymap.js'
import { coarse } from './wide.js'
const CHARGE = { volt: ['Coil', RULES.coil], brass: ['Steam', RULES.gauge] }, READY = { volt: 'Coil full. After the rush hits, press Special again.', brass: 'Steam full. Your next Boiler Punch is the hardest.' }
const SIG = 16, UPPER = 15, S = i => 75 + 6 * i // stage, hold, charge, ice, melt of robot i
export const lights = f => CHARGE[f.id] ? `<em class="lights" role="img" aria-label="${CHARGE[f.id][0]} 0 of ${CHARGE[f.id][1]}">${'<u></u>'.repeat(CHARGE[f.id][1])}</em>` : ''
// how many lights burn. While the blow runs they show what it was started with
const burning = (f, i) => { const s = S(i), id = f.p[i][11], act = f.p[i][4], hold = f.g[s + 1]; return id === 0 ? (act === SIG || act === UPPER && f.g[s] === 2) && hold ? RULES.coil : f.g[s + 2] : act === SIG ? hold : f.g[s + 2] }
export function show(f, r, root) { // f: the fight, r: its address, root: the score strip
  [r.p1, r.p2].forEach((p, i) => { if (!CHARGE[p.id]) return; const e = root?.querySelector(`.side.${'ab'[i]} .lights`), n = burning(f, i); if (!e || e.dataset.n === '' + n) return; e.dataset.n = n; e.setAttribute('aria-label', `${CHARGE[p.id][0]} ${n} of ${CHARGE[p.id][1]}`); [...e.children].forEach((u, k) => u.classList.toggle('on', k < n)); e.classList.toggle('full', n >= CHARGE[p.id][1]) })
}
// "Too far away": only when the blow is over, has met nobody, and the other robot was never within its reach while it was out. A blow he jumped over or ducked was not too short.
export class Reach {
  constructor() { this.left = 0; this.near = 99; this.on = this.told = false }
  tick(f) { const b = f.p[0], m = RULES.moves[SIG + b[11]]; if (this.left) this.left--
    if (b[4] !== SIG) { this.on = false; if (b[4] === 11 || b[4] === 12) this.left = 0; return this.left }
    if (!this.on) { this.on = true; this.told = false; this.near = 99; this.left = 0 }
    if (f.i[8 + 15]) { this.told = true; return this.left = 0 }
    const t = b[5] - m[0]; if (t >= 0 && t < m[1]) this.near = Math.min(this.near, Math.abs(b[0] - f.p[1][0])); else if (t >= m[1] && !this.told) { this.told = true; if (this.near > m[5]) this.left = 21 } // 0.7 seconds
    return this.left }
}
// Key caps in the words of what the player holds in his hands: the letters of the keyboard, the buttons of a gamepad, the buttons on the glass
const PAD = { 16: 'X', 32: 'A', 64: 'B', 128: 'RB', 256: 'Y' }, TOUCH = { 16: 'Jab', 32: 'Kick', 64: 'Throw', 128: 'Guard', 256: 'Special' }
const arrow = bit => `<svg class="way${bit === 1 ? ' l' : ''}" viewBox="0 0 20 20" role="img" aria-label="${bit === 1 ? 'left' : 'right'}"><path d="M2 10h15M11 4l6 6-6 6"/></svg>`
export const cap = (bit, dev) => dev === 'keys' || !dev ? bit < 3 && !/[←→]/.test(nameOf(bit)) ? kbd(bit) + arrow(bit) : kbd(bit) : `<kbd>${bit < 3 ? arrow(bit) : (dev === 'pad' ? PAD : TOUCH)[bit]}</kbd>`
// How far the second step is, for every robot. soon: it will count, now: it counts, held: the pose stands as long as the button is down, did: taken, gone: too late or not possible
const FAR = (u, id) => !u.used && u.t >= RULES.moves[SIG + id][0] + RULES.moves[SIG + id][1]
const STATE = { // u: action, frame, stage, hold, used, keys, fresh direction, forward, back, seen (kept for one move)
  volt: u => u.act === UPPER && u.stage === 2 ? 'did' : u.act !== SIG || !u.hold ? null : u.used === 1 ? 'now' : u.used || FAR(u, 0) ? 'gone' : 'soon',
  onyx: u => u.act !== SIG ? null : u.stage === 2 ? 'did' : u.used ? u.t < 25 ? 'now' : 'gone' : FAR(u, 9) ? 'gone' : 'soon',
  halo: u => u.act === DIVE && u.stage === 2 ? 'did' : u.act !== SIG ? null : u.used === 1 ? u.y > .5 ? 'now' : u.t > 12 ? 'gone' : 'soon' : u.used || FAR(u, 2) ? 'gone' : 'soon',
  viper: u => u.act !== SIG ? null : u.stage === 2 ? 'did' : u.used === 2 || u.used && !u.stage || FAR(u, 4) ? 'gone' : 'now',
  echo: u => u.act !== SIG ? null : u.stage === 2 ? 'did' : u.used === 2 || u.stage === 3 || FAR(u, 5) ? 'gone' : 'now',
  titan: u => u.act !== SIG ? null : u.seen.F ||= u.t >= 5 && u.t <= RULES.moves[SIG + 3][0] - 4 && u.fresh === u.front ? 'did' : '', brass: u => u.act !== SIG ? null : u.seen.F ||= u.t >= 3 && u.t <= 16 && u.fresh === u.front ? 'did' : '',
  frost: u => u.act !== SIG ? null : u.seen.B ||= u.t === 14 && u.fresh === u.back ? 'did' : '',
  ronin: u => u.act !== SIG ? null : u.stage ? 'gone' : u.hold > 0 ? u.t <= 10 ? 'held' : 'did' : u.t <= 10 && u.keys & 256 ? 'now' : 'gone',
  anubis: (u, key) => u.act !== SIG ? null : key === 'B' ? u.stage === 2 ? 'did' : u.t < 14 && !u.used ? 'now' : 'gone' : u.hold > 0 ? u.t <= 10 ? 'held' : 'did' : u.t <= 10 && u.keys & 256 ? 'now' : 'gone',
}
const LAST = { titan: RULES.moves[SIG + 3][0] - 4, brass: 16, frost: 13 } // until this frame the direction counts
const DIVE = 10, FULL = { ronin: RULES.roninHold, anubis: RULES.anubisHold }
// The prompt. The first two uses in a fight have a line of their own at the place of the subtitles: first which two steps the move has, then, in the move, the second one lights up while it counts.
// After that only the signature line in the score strip says it. Without "Hints in fights" nothing of it is shown.
export class Steps {
  constructor(id, sig) { this.id = id; this.sig = sig; this.list = STEPS[id]; this.uses = 0; this.shows = 0; this.coil = id === 'volt'; this.state = null; this.on = ''; this.left = 0; this.seen = {}; this.wide = false; this.bar = 0 }
  bit(key, f) { const front = this.on === 'move' ? this.front : f.p[0][2] > 0 ? 2 : 1 /* he may turn round in the move, the key stays the same */; return key === 'S' ? 256 : key === 'K' ? 32 : key === 'F' ? front : 3 - front }
  tick(f, keys, busy) { // busy: a subtitle about the other robot is up
    const b = f.p[0], g = f.g, front = b[2] > 0 ? 2 : 1, u = { act: b[4], t: b[5], y: b[1], stage: g[75], hold: g[76], used: f.i[8 + 15], keys, fresh: keys & 3 & ~f.i[80], front, back: 3 - front, seen: this.seen }
    if (u.act === SIG && this.act !== SIG) this.seen = u.seen = {}
    const s = this.list.map(o => STATE[this.id](u, o.key)).map(x => x === '' ? u.t <= LAST[this.id] ? 'now' : 'gone' : x), run = s[0] !== null && !g[2], began = run && !this.run; this.act = u.act; this.run = run
    if (began) { this.uses++; this.wide = this.uses <= 2; this.on = 'move'; this.front = front; this.left = 0; this.since = 0 }
    if (run) { this.state = s; this.since++; this.bar = s.includes('held') ? 1 - g[76] / FULL[this.id] : 0; const open = s.some(x => x === 'now' || x === 'soon' || x === 'held'); if (open || this.since < 30) this.left = 15; else if (this.left) this.left--; if (!this.left) this.on = '' }
    else if (this.on === 'move') { this.bar = 0; if (this.left) this.left--; else this.on = ''; if (g[2] || u.act === 11 && !s.includes('did')) this.on = '' }
    else if (this.on) { if (busy || g[2] || u.act === SIG || u.act > 10 && u.act < 15 || --this.left <= 0) this.on = '' } // the preview
    else if (!busy && !g[2] && f.age > 124 && u.act < 5 && this.shows <= this.uses && this.uses < 2 && !b[18]) { // the move is ready, nobody has used it yet since the last preview
      const near = Math.abs(b[0] - f.p[1][0]) <= RULES.sigRange[b[11]] + .02, full = this.id !== 'volt' || g[77] >= RULES.coil
      if (!full && this.coil) { this.coil = false; this.on = 'coil'; this.left = 125 } else if (full && near) { this.shows++; this.on = 'ready'; this.left = 125 } } }
  get live() { return this.on === 'move' && this.wide }
  // one step: how, key, what for
  step(o, f, state) { const held = state === 'held'; return `<span class="st ${state || 'soon'}${o.key === 'S' ? ' same' : ''}"><em>${held ? 'Let go' : f.i[80] & this.bit(o.key, f) && state === 'now' && (o.key === 'F' || o.key === 'B') ? 'Let go, hold' : o.how}</em>${cap(this.bit(o.key, f), f.dev)}<b>${held ? this.id === 'ronin' ? 'Cut' : 'Pull' : o.does}</b></span>` }
  line(f) { // the wide prompt, or ''
    if (!this.on || this.on === 'move' && !this.wide) return ''; const name = `<span class="nm">${cap(256, f.dev)}<b>${this.sig}</b></span>`, move = this.on === 'move'
    if (this.on === 'coil') return `<span class="st soon"><em>3 clean</em>${cap(16, f.dev)}<b>Charge</b></span>${name}<span class="st soon"><em>Again</em>${cap(256, f.dev)}<b>Uppercut</b></span>`
    return name + this.list.map((o, i) => this.step(o, f, move ? this.state[i] : 'soon')).join('') }
  strip(f) { // in the move, once the wide one is no longer needed: the signature line says it. '' = nothing to say
    if (this.on !== 'move' || this.wide || !this.run) return ''; const i = this.state.findIndex(x => x === 'held' || x === 'did'), n = i >= 0 ? i : this.state.findIndex(x => x === 'now' || x === 'soon'), o = this.list[n] && { ...this.list[n], how: this.list[n].how === 'or' ? 'Hold' : this.list[n].how }; return o ? `<span class="sec">${this.step(o, f, this.state[n])}</span>` : '' }
  ready(f) { return this.list[0].start && this.uses > 1 ? `<span class="add">${this.list.map(o => o.key === 'S' ? 'hold' : cap(this.bit(o.key, f), f.dev)).join(' or ')}</span>` : '' } // beside the key while the move is ready
  cues(f) { return this.on === 'move' && this.run ? this.list.reduce((k, o, i) => this.state[i] === 'now' ? k | this.bit(o.key, f) : k, 0) : 0 } // the buttons on the glass that count now
  spoken(f) { const say = b => { const t = document.createElement('p'); t.innerHTML = cap(b, f.dev); return t.querySelector('kbd').textContent || t.querySelector('svg')?.getAttribute('aria-label') }; return this.on === 'coil' ? '' : `${this.sig}: ${say(256)}. ${this.list.map(o => `${o.how} ${say(this.bit(o.key, f))}: ${o.does}`).join(', ')}.` }
}
// the line of the player's own robot when he is too far away: beside three lights there is only room for the short form on small windows
export const closer = f => coarse.matches || CHARGE[f.id] && innerWidth < 1501 && innerHeight >= 480 ? 'Get closer' : f.sig + ', get closer'
export const strained = f => CHARGE[f.id] && innerWidth <= 600 ? 'Guard weak' : 'Guard almost broken'
// what the other robot (side 1) shows right now, or null
const WHEN = {
  volt: (g, b) => g[83] >= RULES.coil, brass: (g, b) => g[83] >= RULES.gauge,
  ronin: (g, b, d) => b[4] === SIG && !g[81] && g[82] > 2 && d < 1.9,
  halo: (g, b, d, used) => b[4] === SIG && used === 2, echo: (g, b, d, used) => b[4] === SIG && used === 2,
  titan: (g, b, d) => b[4] === SIG && b[5] > 1 && b[5] < 6 && (d > RULES.fistReach + .25 ? 'far' : 'near'),
  viper: (g, b) => b[4] === SIG && g[81] === 2, frost: g => g[85] > 0, anubis: (g, b) => b[4] === SIG && g[82] > 2 && g[81] !== 2,
  onyx: (g, b, d, used) => b[4] === SIG && !g[81] && used === 2,
}
export class Signs {
  constructor(r, own) { this.id = r.p2.id; this.rest = r.level.id !== 'training'; this.own = own ? r.p1.id : ''; this.seen = {}; this.was = null; this.full = false } // in Training he stands still: nothing to warn of
  // once in every tick of the rules. busy: another subtitle is up. A sign is told twice in a fight, then the player knows it
  tick(f, busy) {
    const b = f.p[1], w = WHEN[this.id], k = this.rest && !f.g[2] && w ? w(f.g, b, Math.abs(b[0] - f.p[0][0]), f.i[27 + 15]) : false, key = k ? k === true ? this.id : k : null; if (!key) { this.was = null; return null }
    if (key === this.was || busy || (this.seen[key] || 0) >= 2) return null; this.was = key; this.seen[key] = (this.seen[key] || 0) + 1; return SIGNS[this.id].find(s => !s.at || s.at === key) }
  ready(f) { const c = CHARGE[this.own], v = !!c && f.g[77] >= c[1]; if (v === this.full) return ''; this.full = v; return v ? READY[this.own] : '' } // for screen readers: the own lights are all on
}
