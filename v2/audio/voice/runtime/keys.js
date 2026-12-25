// What Volt says about the keys (Settings, Controls). One event, 'keys': { name: 'change' | 'swap' | 'same' | 'refused' | 'cancel' | 'reset' | 'V', key: 'Space' | 'X' | 'M' ..., many }.
// One change, one remark: nobody waits for him, the latest change wins, and between two sentences there is a pause. Only V goes before everything.
// The lines are those with cue.event 'keys' in lines.json; cue.name says what they belong to. The gestures are in ui/app/alive/desk.js.
export const RULES = { gap: 2.2, late: 3.2, special: .7, favourite: .34, many: .45, close: 2.5 } // seconds between two sentences; how old a change may be when he finds the time; how often a key with a line of its own gets it, how often he goes on with his favourites, how often he notices the hurry; seconds between two steps of that joke at least
export const CHANCE = { change: .8, swap: .85, same: .9, refused: .75, cancel: .55, reset: 1 }
export const JOKE = ['favourite', 'favourite2', 'favourite3', 'favourite4'] // he says it of every letter, and in the end he is caught at it
export class Keys {
  constructor(mind) { this.m = mind; this.lines = mind.lines.filter(l => l.cue.event === 'keys'); this.step = 0; this.last = ''; this.waits = null }
  of(name) { const m = this.m; return this.lines.filter(l => l.cue.name === name && m.has(l.id) && m.ready(l.id)) }
  get talk() { return this.m.plan.find(i => i.line.kind === 'line') }
  event(e) {
    if (this.m.quiet) return; const talk = this.talk
    if (e.name === 'V' || e.id === 'V') { this.waits = null; if (talk?.line.cue.name === 'V') return; for (const i of [...this.m.plan]) this.m.drop(i, .05); return this.say(this.pick(['V']), e) } // his own line about V he always finishes
    if (talk && !talk.on && talk.line.cue.name !== 'V') this.m.drop(talk) // not said yet, and already old
    if (this.talk || this.m.t - this.m.spokeAt < RULES.gap) { this.waits = e; return }
    this.say(this.choose(e), e)
  }
  tick(t) { const e = this.waits; if (!e || this.talk || t - this.m.spokeAt < RULES.gap) return; this.waits = null; if (t - e.t < RULES.late) this.say(this.choose(e), { ...e, t }) }
  clear() { this.waits = null }
  choose(e) {
    const r = this.m.random, { key, many } = e.d, own = key && this.of(key).length && !this.of(key).every(l => l.id === this.last)
    if (e.id === 'refused') return r() < CHANCE.refused || own ? this.pick(own ? [key] : ['refused']) : null
    if (many && r() < RULES.many) return this.pick(['many', 'change']); if (own && /^(change|swap)$/.test(e.id) && r() < RULES.special && !this.recent(this.of(key)[0].id, 6)) return this.pick([key])
    if (r() > (CHANCE[e.id] ?? .8)) return null
    if (e.id === 'change' && this.step < JOKE.length && r() < RULES.favourite + .16 * this.step) return this.pick([JOKE[this.step], 'change'])
    return this.pick([e.id, 'change'])
  }
  recent(id, n) { return this.m.memory.heard.slice(-n).includes(id) }
  // the first pool that has anything; what was heard lately is less likely, the last line never comes twice running
  pick(pools) {
    let L = []; for (const p of pools) if ((L = this.of(p)).length) break; if (L.length > 1) L = L.filter(l => l.id !== this.last); if (!L.length) return null
    const H = this.m.memory.heard, w = L.map(l => { const i = H.lastIndexOf(l.id); return i < 0 ? 1 : .08 + .5 * (1 - (i + 1) / H.length) }); let x = this.m.random() * w.reduce((a, b) => a + b, 0), k = 0; while (k < w.length - 1 && (x -= w[k]) >= 0) k++; return L[k] }
  say(l, e) { if (!l) return; this.last = l.id; const s = JOKE.indexOf(l.cue.name); if (s >= 0) this.step = s + 1; e.d.said = l.cue.name; this.m.say(l, e) }
}
