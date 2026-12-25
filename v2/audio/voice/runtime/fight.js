// The robots in a fight: a handful of short lines, rare, never over the K.O., never two at once. Not the mind of the home screen: in a fight everybody has one thing on his mind.
// Volt's lines are in script.json, those of the others in crew.json; only the two in the ring are loaded.
// It speaks through the fight's own mixer (same limiter, same mute, same "All sound"), so there is no second audio context during a fight; the music steps back while one of them talks.
//   createFightVoice({ kb, prefs, base })   listens to kb.listeners, events with source 'fight'
import { speechBus, fit, DEFAULT, BLOWS } from './bus.js'
import { Subtitles } from './subtitles.js'

export const RULES = { most: 3, gap: 12, start: .4, hurt: .12, part: .6, low: .5, end: .65, own: .7, rival: .6, close: .7 } // lines in one fight (both corners together), seconds between two of them, how often one takes a chance, how often the winner has the last word, how often a line for this very opponent, how loud before the bell, where nothing else is loud yet
// The winner's move is a scene of its own, with beats that are heard. When is there room for a sentence? After the last beat that leaves enough of it (its number comes back, -1: at once); after the very last one the sentence may run on into the result page. Nothing: then nobody speaks
const VOLT = 1.28, REST = 1.1 // 3.4 and 1.3 dB on the volume curve: his voice is broader than theirs, so less of it lies where words are
const SILENT = new Set(['bow', 'goodside']), ROOM = 1.6, AFTER = .3, SOON = .12, CLEAR = .4, loud = b => (b?.strength ?? 0) >= .7, before = (b, last) => last ? SOON : AFTER, after = (b, last) => loud(b) ? CLEAR : before(b, last) // nobody begins a sentence into the ring of a heavy blow
// scenes that live from silence (docs/VICTORY.md, voice "none"): nobody talks into them, also not from the floor
const QUIET = new Set('bow goodside ascend sheathe candle impatient hatdown turnaway curtain thirdleft noground clean endstill wristhold hoodrise tailtap snapshut footforgotten clockout collar silence statue earturn sinkhand knockgauge hornhide'.split(' '))
export const SOFT = /^(ear_sinks|giggle)$/ // beats that hardly sound: a line may lie over them
// after `seconds` the winner only holds his pose until the result page goes (breathes, ticks, every 8 seconds again). A faint beat there may lie under a sentence; a clear one may not
export const HELD = .4, quiet = (b, seconds) => SOFT.test(b.name) || b.at > seconds && b.strength <= HELD
export const plan = d => find(d, after) ?? find(d, before) // [number of the beat, seconds after it]; a scene too short for the long pause keeps the short one
export const room = d => plan(d)?.[0] ?? null
function find({ move, beats, seconds = 0, need = ROOM }, wait) {
  if (SILENT.has(move)) return null; if (!beats?.length) return [-1, AFTER]
  for (let i = beats.length - 1; i >= 0; i--) { const b = beats[i]; if (b.at > seconds || SOFT.test(b.name)) continue; const next = beats.slice(i + 1).find(b => !quiet(b, seconds)), w = wait(b, b.at + AFTER > seconds), at = b.at + w; if (at <= seconds && (!next || next.at - at >= need)) return [i, w] }
  return null
}
// Who says what, and when. No sound and no page in here: say(line, delay) and hush() go out. lines: { id, who, cue: { event, offset }, vs, move }; ready(line): its sound is there; length(line) in seconds
export class Corner {
  constructor({ lines, say, hush, random = Math.random, ready = () => true, length = () => 1.5 }) { Object.assign(this, { lines, say, hush, random, ready, length }); this.who = []; this.voice = [false, false]; this.last = -99; this.greeted = false; this.bag = {} }
  get on() { return this.voice[0] || this.voice[1] }
  pool(side, event, move) { const me = this.who[side], foe = this.who[1 - side]; return this.voice[side] ? this.lines.filter(l => l.who === me && l.cue.event === event && (!l.vs || l.vs === foe) && (!l.move || [].concat(l.move).includes(move)) && this.ready(l)) : [] }
  pick(side, event, move) { // every line has its turn before one comes back, and never the same twice running; what he says only to this opponent comes first
    let p = this.pool(side, event, move); if (!p.length || p.length === 1 && !p[0].move && p[0].id === this.bag.last) return null; const own = p.filter(l => l.vs); if (own.length) p = this.random() < RULES.rival || own.length === p.length ? own : p.filter(l => !l.vs)
    const k = this.who[side] + event + (own.length ? this.who[1 - side] : '') + (p[0].vs ? 1 : 0) + (p[0].move ? move : ''); let b = (this.bag[k] || []).filter(l => p.includes(l) && (p.length < 2 || l.id !== this.bag.last)); if (!b.length) b = [...p].sort(() => this.random() - .5); if (b.length > 1 && b[0].id === this.bag.last) b.push(b.shift()); const l = b.shift(); this.bag[k] = b; this.bag.last = l.id; return l }
  event(name, d, t) {
    if (name === 'begin') { this.who = [d.you, d.them]; this.voice = this.who.map((w, i) => this.lines.some(l => l.who === w) && !(i && w === d.you)); this.n = 0; this.last = -99; this.t0 = -99; this.over = this.ended = this.hurt = false; this.low = [false, false]; this.turn = null; return this.hush() } // the same robot twice: one of them talks
    if (name === 'greet') { if (!this.on || this.over) return; const S = [0, 1].filter(i => this.pool(i, 'fightStart').length), go = S.length && !this.greeted && this.random() < RULES.start; this.greeted = !!go; if (go) { const i = S[Math.floor(this.random() * S.length)]; this.speak(i, 'fightStart', t, i ? 1.4 : 0) } return } // in his own close-up before the bell; not in two fights running
    if (name === 'leave') { this.voice = [false, false]; return this.hush() } if (!this.on) return
    if (name === 'ko') { this.over = true; return this.hush() }                       // whatever he was about to say: the blow has the word
    if (name === 'victory') { // waiting for the beat itself, not for a time: the picture may be late
      if (d.at === 'start') { if (this.ended) return; this.over = this.ended = true; this.beat = -1; this.turn = null
        if (this.random() < RULES.end) { const w = d.side, a = !SILENT.has(d.move) && this.pool(w, 'fightWon', d.move).length, b = !QUIET.has(d.move) && this.pool(1 - w, 'fightLost').length; if (a || b) { const won = a && (!b || this.random() < RULES.own); this.words = this.pick(won ? w : 1 - w, won ? 'fightWon' : 'fightLost', d.move); this.side = won ? w : 1 - w; const p = this.words && plan({ ...d, need: Math.max(ROOM, this.length(this.words) + .1) }); [this.turn, this.after] = p || [null, 0] } } } else this.beat++
      if (this.turn !== null && this.turn === this.beat) { this.turn = null; this.tell(this.side, this.words, t, this.after - this.words.cue.offset) } return }
    if (!this.over && (name === 'slam' || name === 'hit' && d.strength >= 1) && this.t0 > t + .02 && this.t0 - t < CLEAR && t > this.asked + .05 && this.side !== d.side) { this.n--; this.hush(); this.tell(this.side, this.line, t, CLEAR + .05 - this.line.cue.offset) } // a heavy blow just before his first word: he waits for it
    if (this.over || !this.voice[d.side]) return
    if (name === 'hit' || name === 'slam') { if (this.side === d.side && this.t0 > t && t > this.asked + .05) this.hush(); if (d.low && !this.low[d.side]) { this.low[d.side] = true; if (this.random() < RULES.low && this.speak(d.side, 'fightLow', t, .5)) return } if (d.strength >= 1 && !this.hurt && this.random() < RULES.hurt) this.hurt = this.speak(d.side, 'fightHurt', t) } // hit again before he could open his mouth: then not. The blow that takes an arm sends both events at once: it does not count against its own line
    if (name === 'partLost' && /^(arm|leg)/.test(d.part || '') && this.random() < RULES.part) this.speak(d.side, 'fightPart', t)
  }
  speak(side, event, t, wait = 0) { if (this.n >= RULES.most - 1 || t - this.last < RULES.gap) return false; const l = this.pick(side, event); return !!l && this.tell(side, l, t, wait) }
  tell(side, l, t, wait) { const s = this.say(l, wait); if (!s) return false; this.line = l; this.side = side; this.n++; this.asked = t; this.t0 = t + s.at; this.last = t + s.at + s.length; return true }
}

export const spoken = script => script.lines.filter(l => l.group === 'fight' && script.clips.some(c => c.id === l.id)) // a line without a recording does not exist for him
export async function createFightVoice({ kb, prefs, base = new URL('.', import.meta.url).href, random = Math.random }) {
  const get = async f => { const r = await fetch(new URL(f, base)); if (!r.ok) throw Error(`${f}: ${r.status}`); return r }, [volt, crew] = await Promise.all(['script.json', 'crew.json'].map(f => get(f).then(r => r.json()).catch(e => { console.warn(e.message); return { lines: [], clips: [] } })))
  const lines = [...spoken(volt).map(l => ({ ...l, who: 'volt' })), ...spoken(crew)], C = new Map([...volt.clips, ...crew.clips].map(c => [c.id, c])), clip = id => C.get(id), raw = new Map()
  const sub = new Subtitles(); sub.el.style.setProperty('--volt-says', 'clamp(96px, 15vh, 150px)'); let now = null, buffers = new Map(), run = 0
  const files = L => Promise.all(L.map(async l => { const f = clip(l.id).file; if (!raw.has(f)) try { raw.set(f, await (await get('clips/' + f)).arrayBuffer()) } catch {} })) // a missing file only means that the line is not said
  const sound = () => kb.fight.sound, mixer = () => { const a = sound().audio; return a?.live && a.mixer }
  const ready = async who => { const me = ++run, L = lines.filter(l => who.includes(l.who) && (!l.vs || who.includes(l.vs))); buffers = new Map(); await files(L); const c = new OfflineAudioContext(1, 1, 48000); for (const l of L) { const f = clip(l.id).file; if (me !== run) return false; if (raw.has(f)) buffers.set(f, await c.decodeAudioData(raw.get(f).slice(0)).catch(() => null)) } return me === run } // only the two in the ring, and only once the fight is there
  const back = on => { sound().speaking(on); kb.fight.host.track?.duck?.(on) } // the music makes room; an arena with a light show plays its own
  let B = null; const bus = m => { if (B?.m !== m) { B?.out.disconnect(); B = Object.assign(speechBus(m.ctx, m.direct, BLOWS), { m }); B.volume(DEFAULT * prefs.voice / 80, .001) } return B } // the master volume comes after it, in the mixer
  const hush = (fade = .05) => { const i = now; if (!i) return; now = null; clearInterval(i.watch); const t = i.ctx.currentTime; if (t < i.start) V.log.pop(); i.g.gain.cancelScheduledValues(t); i.g.gain.setValueAtTime(i.level, t); i.g.gain.linearRampToValueAtTime(0, t + fade); try { i.src.stop(Math.max(t, i.start) + fade + .01) } catch {} if (i.duck) back(false); sub.clear() }
  const say = (l, wait) => {
    const m = mixer(), c = clip(l.id), buffer = buffers.get(c.file); if (!m || !(prefs.voice > 0) || prefs.muted || !buffer) return null; hush()
    const ctx = sound().audio.ctx, src = ctx.createBufferSource(), g = ctx.createGain(), at = l.cue.offset + wait, start = ctx.currentTime + at - Math.min(c.lead, at), k = l.cue.event === 'fightStart' ? RULES.close : 1, level = k * fit(c); src.buffer = buffer; g.gain.value = level; src.connect(g); g.connect(bus(m).in); B.volume(DEFAULT * prefs.voice / 80 * (l.who === 'volt' ? VOLT : REST), .001); src.start(start, Math.max(0, c.lead - at)); sub.on = !!prefs.subs; sub.el.dataset.who = l.who[0].toUpperCase() + l.who.slice(1)
    const i = now = { id: l.id, volt: l.who === 'volt', ctx, src, g, start, level, k, end: start + c.seconds, duck: false }; V.log.push({ id: l.id, group: l.cue.event, at: performance.now() + at * 1000 }); if (V.log.length > 100) V.log.shift()
    i.watch = setInterval(() => { const t = ctx.currentTime, f = kb.fight; if (now !== i) return clearInterval(i.watch); if (f.paused || f.frozen || document.hidden || !(prefs.voice > 0)) return hush(); if (t < i.start) return void (f.phase === 'end' && hush()); // the show was cut short before his turn
      if (!i.duck) { i.duck = true; back(true) } sub.show({ id: i.id, clip: c, beat: c.beats.length - 1 }, t); if (t > i.start + c.lead + c.length + .1) hush(.2) }, 50)
    return { at, length: c.length } }
  const corner = new Corner({ lines, say, hush: () => hush(), random, ready: l => !!buffers.get(clip(l.id).file), length: l => clip(l.id).length }), V = { corner, log: [], loaded: Promise.resolve(), get speaking() { return now?.id || '' } }
  kb.listeners.add((n, d) => { if (d?.source !== 'fight') return; const t = () => performance.now() / 1000; if (n === 'leave') { run++; buffers = new Map() } if ((n === 'hit' || n === 'slam') && corner.on) d = { ...d, low: kb.fight.p?.[d.side]?.[3] < 38 }; corner.event(n, d, t()) // 38 of 150: a quarter
    if (n === 'begin' && corner.on) { const intro = kb.fight.delay > 60; ready([d.you, d.them]).then(ok => { if (ok && intro && kb.fight.delay > 60) corner.event('greet', {}, t()) }) } })
  addEventListener('kb-volume', () => { B?.volume(DEFAULT * prefs.voice / 80 * (now?.volt ? VOLT : REST)) })
  return V
}
