// Volt in the practice room: now and then a sentence to or about Dent, the little one who cannot hit back. The room's own events (source 'dojo') say what has happened; most of it he leaves without comment.
// A strike never waits for him: he waits until the fist is back, and a slam, a stomp or a robot that falls apart takes the word from him.
//   const c = await createCoach({ ctx, out, duck, kb, prefs, base })   band.js, after the room is playable;   c.start(); c.stop()
import { speechBus, fit, BLOWS } from './bus.js'
import { Subtitles } from './subtitles.js'

export const RULES = { gap: 14, quiet: .6, soon: .3, most: 8, recent: 24 } // seconds between two sentences, after a blow, after a press; a streak of lines that count as just heard; how many he remembers for the next visit
// what he may talk about: how often he does (most things one time in five or six), how much it matters when two things happen at once, how long it is still news
const TALK = { In: [.8, 3, 3], Hat: [.5, 4, 2.5], HatOff: [.3, 3, 2.2], HatSlip: [.35, 3, 2.2], Head: [.3, 3, 2.2], Arm: [.16, 2, 2.2], Leg: [.16, 2, 2.2], Bit: [.1, 1, 1.8], Heap: [.4, 4, 3], Mend: [.16, 2, 2.5], Wrong: [.5, 4, 1.6], Ready: [.25, 3, 2.5], Combo: [.35, 3, 2], Signature: [.25, 3, 2.5], Throw: [.16, 2, 2.5], Miss: [.12, 1, 1.5], Same: [.5, 2, 2], Parry: [.16, 1, 1.5], Hide: [.16, 1, 1.2], Punch: [.3, 2, 1.5], Copy: [.3, 2, 2.5], Salute: [.3, 2, 1.5], Polish: [.3, 2, 2.5], Nap: [.5, 3, 3], Bored: [.5, 1, 2], Letters: [.2, 2, 2.2], Done: [1, 6, 5],
  Poke: [.45, 5, 1.5], Kick: [.45, 5, 1.5], Trip: [.6, 5, 2.5], Floor: [.6, 5, 3], Toss: [.6, 5, 2], Caught: [.25, 4, 1.8] }
const ACT = { parry: 'Parry', hide: 'Hide', punch: 'Punch', copy: 'Copy', salute: 'Salute', polish: 'Polish', nap: 'Nap', sleep: 'Nap' }
const PART = p => p === 'pot' ? 'HatOff' : p === 'head' ? 'Head' : /^arm/.test(p) ? 'Arm' : /^leg/.test(p) ? 'Leg' : 'Bit'
const TOUCH = { poke: 'Poke', drum: 'Poke', tap: 'Poke', kick: 'Kick', headbutt: 'Kick', bolt: 'Toss' }, TEASE = new Set(['Poke', 'Kick', 'Trip', 'Floor', 'Toss', 'Caught'])
export const TOPICS = Object.keys(TALK)
// no sound and no page in here. lines: { id, cue: { event: 'practice' + topic } }; say(line) answers { at, length } or null; hush() stops him; busy(): a strike is running
export class Coach {
  constructor({ lines, say, hush, busy = () => false, random = Math.random, memory = [], keep = () => {}, ready = () => true }) { Object.assign(this, { lines, say, hush, busy, random, memory: [...memory], keep, ready }); this.reset(0) }
  reset(t) { this.want = null; this.now = null; this.next = t; this.blow = this.press = -9; this.still = t; this.same = { id: '', n: 0 }; this.idle = this.touched = false; this.down = 0 }
  enter(t) { this.reset(t); this.offer('In', t) }
  leave() { this.want = this.now = null; this.hush() }
  offer(topic, t) { const [chance, weight, news] = TALK[topic]; if (t < this.next - news || this.now && t < this.now.end || this.want && this.want.weight >= weight || this.random() >= chance) return; const line = this.pick(topic); if (line) this.want = { line, weight, until: t + news, topic } }
  pick(topic) { // what he has said lately is less likely, what he has just said does not come at all
    const last = this.memory.slice(-RULES.most), pool = this.lines.filter(l => l.cue.event === 'practice' + topic && this.ready(l) && !last.includes(l.id)); if (!pool.length) return null
    const w = pool.map(l => this.memory.includes(l.id) ? .2 : 1); let x = this.random() * w.reduce((a, b) => a + b, 0), k = 0; while (k < w.length - 1 && (x -= w[k]) >= 0) k++; return pool[k] }
  event(n, d, t) {
    if (n === 'move') { const w = this.now; if (w && t < w.from) { this.now = null; this.next = t; this.memory = w.before; this.hush(); this.want = { ...w.want, until: t + 1.5 } } // he was about to begin: after you
      this.press = this.still = t; this.idle = false; this.same = d.move === this.same.id ? { id: d.move, n: this.same.n + 1 } : { id: d.move, n: 1 }; if (this.same.n >= 5 && this.same.n % 5 === 0) this.offer('Same', t); return }
    if (n === 'jump' || n === 'under' || n === 'stance') this.still = t
    if (n === 'hit' || n === 'slam' || n === 'stomp' || n === 'heap') { this.blow = t; if (this.now && t < this.now.end && n !== 'hit') { this.now = null; this.next = t + RULES.gap / 2; this.hush() } } // a hit steps back under his words (band.js), so he finishes the sentence. Over a slam, a stomp or a heap nobody talks
    if (n === 'hit' && d.move === 'signature') this.offer('Signature', t); else if (n === 'juggle') { if (d.count === 4) this.offer('Combo', t) } else if (n === 'throwOff') this.offer('Throw', t); else if (n === 'whiff') this.offer('Miss', t)
    else if (n === 'partOff') this.offer(PART(d.part), t); else if (n === 'heap') this.offer('Heap', t); else if (n === 'mend') { if (d.parts > 1) this.offer('Mend', t) } else if (n === 'wrong') this.offer('Wrong', t); else if (n === 'ready') this.offer('Ready', t)
    else if (n === 'pot') this.offer('Hat', t); else if (n === 'potSlip') this.offer('HatSlip', t); else if (n === 'letters') this.offer('Letters', t); else if (n === 'allDone') this.offer('Done', t); else if (n === 'act' && ACT[d.name]) this.offer(ACT[d.name], t)
    else if (n === 'teaseStart') { this.touched = false; this.down = 0; this.offer('Caught', t) } // Dent teases somebody who stands still (ui/app/dojo/tease.js)
    else if (n === 'teaseContact') { if (!this.touched && TOUCH[d.name]) this.offer(TOUCH[d.name], t); this.touched = true } else if (n === 'teaseResult') { if (d.result === 'fell') { this.down = t; this.offer('Trip', t) } }
    else if (n === 'teaseCaught' || n === 'teaseUp') { this.down = 0; if (this.want && TEASE.has(this.want.topic)) this.want = null } // the player is back: the joke is over
  }
  tick(t) {
    if (!this.idle && t - this.still > 7 && t - this.still < 9.5) { this.idle = true; this.offer('Bored', t) }
    if (this.down && t - this.down > 1.8) { this.down = 0; this.offer('Floor', t) }
    const w = this.want; if (!w) return; if (t > w.until && t > this.next + .1) return void (this.want = null); if (t < this.next || this.busy() || t - this.blow < RULES.quiet || t - this.press < RULES.soon) { if (t > w.until) this.want = null; return }
    this.want = null; const s = this.say(w.line); if (!s) return; this.now = { id: w.line.id, want: w, before: this.memory, from: t + s.at, end: t + s.at + s.length }; this.next = this.now.end + RULES.gap; this.memory = [...this.memory.filter(i => i !== w.line.id), w.line.id].slice(-RULES.recent); this.keep(this.memory)
  }
}

export const MEMORY = 'knockbots2.voice.practice', STRIKE = new Set([5, 6, 7, 8, 9, 10, 15, 16, 26, 27, 28, 29]) // the engine's numbers for everything that hits
export async function createCoach({ ctx, out, duck = () => {}, kb, prefs, base = new URL('.', import.meta.url).href, random = Math.random }) {
  const get = async f => { const r = await fetch(new URL(f, base)); if (!r.ok) throw Error(`${f}: ${r.status}`); return r }, script = await (await get('script.json')).json(), clip = new Map(script.clips.map(c => [c.id, c])), lines = script.lines.filter(l => l.group === 'practice' && clip.has(l.id)), buffers = new Map()
  const sub = new Subtitles(); sub.el.style.setProperty('--volt-says', 'clamp(84px, 13vh, 130px)'); let now = null, timer = 0, on = false, loading = null; const t = () => ctx.currentTime, volume = () => kb.volume('voice'), B = speechBus(ctx, out, BLOWS); B.volume(volume())
  const read = () => { try { return JSON.parse(localStorage.getItem(MEMORY)) || [] } catch { return [] } }, keep = m => { try { localStorage.setItem(MEMORY, JSON.stringify(m)) } catch {} }
  const files = () => loading ??= (async () => { while (!kb.room?.toy) await new Promise(r => setTimeout(r, 300)); await new Promise(r => setTimeout(r, 1200)); for (const l of lines) { const f = clip.get(l.id).file; try { buffers.set(l.id, await ctx.decodeAudioData(await (await get('clips/' + f)).arrayBuffer())) } catch {} } })() // one after the other, and only once the room can be played
  const hush = (fade = .06) => { const i = now; if (!i) return; now = null; i.g.gain.cancelScheduledValues(t()); i.g.gain.setTargetAtTime(0, t(), fade / 3); try { i.src.stop(t() + fade) } catch {} duck(false); sub.clear(); if (t() < i.start + i.c.lead) C.log.pop() }
  const say = l => { if (!(volume() > 0) || ctx.state !== 'running') return null; hush(); const c = clip.get(l.id), src = ctx.createBufferSource(), g = ctx.createGain(), at = Math.max(c.lead, l.cue.offset); src.buffer = buffers.get(l.id); g.gain.value = fit(c); src.connect(g); g.connect(B.in); src.start(t() + at - c.lead); sub.on = !!prefs.subs; now = { id: l.id, src, g, c, start: t() + at - c.lead, end: t() + at + c.length }; duck(true); C.log.push({ id: l.id, at: performance.now() + at * 1000 }); if (C.log.length > 100) C.log.shift(); return { at, length: c.length } }
  const coach = new Coach({ lines, say, hush: () => hush(), random, memory: read(), keep, ready: l => buffers.has(l.id), busy: () => STRIKE.has(kb.room?.now?.[0]?.act) })
  const tick = () => { if (document.hidden) return hush(); if (now) { sub.show({ id: now.id, clip: now.c, beat: Math.max(0, now.c.beats.filter(b => t() >= now.start + now.c.lead + b).length - 1) }, t()); if (t() > now.end + .1) { duck(false); if (t() > now.end + .8) { sub.clear(); now = null } } } coach.tick(t()) }
  const hear = (n, d) => { if (d?.source === 'dojo') coach.event(n, d, t()) }
  addEventListener('kb-volume', () => { B.volume(volume()); if (now && !(volume() > 0)) hush() })
  const C = { coach, log: [], get speaking() { return now && t() < now.end ? now.id : '' }, get loaded() { return buffers.size },
    start() { if (on) return; on = true; coach.memory = read(); kb.listeners.add(hear); timer = setInterval(tick, 50); coach.reset(t()); coach.next = t() + 1.5; files(); const hello = setInterval(() => { if (!on) return clearInterval(hello); if (buffers.size > 3) { clearInterval(hello); coach.offer('In', t()) } }, 200) },
    stop() { on = false; kb.listeners.delete(hear); clearInterval(timer); coach.leave() } }
  return C
}
