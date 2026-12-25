// What moves in the picture of an arena is what is heard. The engine names its events (press, door, birds ...) and tells its clock; an arena's `life` says what they sound like:
//   on     { event or event.phase: [{ play, at: [x, y, z] | 'event', after: seconds, least: strength, x: [from, to], energy }] }     x: only when the event happens there     ko, slam and winner of the fight count as events too
//   move   { name: { on: event, spans: [[from, to], ...], path: [[x, y, z], [x, y, z]], back, x, every, turn } }     from the first span to the end of the last; back: the second span is the way back     something that takes time: loops read it as parameter "name" (0..1) and follow it (`follow`)
//   beat   [{ period, phase, keys: [seconds], play, at }]     what a node of the picture does again and again, on the same clock (period and phase as in life.json; a swing passes its middle at 0 and at half the period)
//   hold   seconds the timetable stands still after a K.O.: movements stop, what is still to come waits. Parameter "works" is its speed, 1 to 0
//   gust   strength of the wind, same formula as the leaves (engine/src/life/litter.cpp); a strong gust is the event "gust"
const AHEAD = 0.12
const here = (o, e) => !o.x || !e.at || (e.at[0] >= o.x[0] && e.at[0] <= o.x[1])
export class Life {
  constructor(play) { this.play = play; this.set() }
  set(name, def) { this.name = name; this.def = def || {}; this.reset() }
  reset() { this.time = null; this.clock = null; this.lost = 0; this.pace = 1; this.hold = 0; this.wait = []; this.runs = {}; this.seen = {}; this.queue = []; this.windy = true }
  // From the page. phase: pass, stutter, out, strike, on.
  event(name, { phase = 'pass', at, strength = 1 } = {}) { this.queue.push({ name, phase, at, strength }) }
  frame(time) {
    const { def } = this; if (time === undefined) return void (this.queue.length = 0)
    if (this.time !== null && time < this.time - 0.001) { const q = this.queue; this.reset(); this.queue = q }          // another arena, or the same one from its start
    const dt = Math.min(0.25, Math.max(0, time - (this.time ?? time))); this.time = time
    if (def.hold) { this.hold -= dt; this.pace += ((this.hold > 0 ? 0 : 1) - this.pace) * (1 - Math.exp(-2.2 * dt)) }        // as in life.cpp
    const step = dt * this.pace, was = this.clock ?? time, now = (this.clock = time - (this.lost += dt * (1 - this.pace)))      // the clock of the timetable: it loses what the works stand still
    for (const b of def.beat || []) for (const k of b.keys) { const o = k - (b.phase || 0) * b.period - AHEAD, n = Math.floor((now - o) / b.period); if (n > Math.floor((was - o) / b.period)) this.wait.push({ left: AHEAD + step, free: !def.hold, c: b, e: { strength: 1 }, id: 'beat' }) }
    for (const w of this.wait) w.left -= w.free ? dt : step
    for (const r of Object.values(this.runs)) r.t += step
    if (def.gust) { const g = this.gust(time + 0.6), on = g > 0.86; if (on && !this.windy) this.queue.push({ name: 'gust', phase: 'pass', strength: g }); this.windy = on }
    for (const e of this.queue) {
      if (e.name === 'ko' && def.hold) this.hold = def.hold
      const id = e.phase === 'pass' ? e.name : e.name + '.' + e.phase
      const n = (this.seen[id] = (this.seen[id] ?? -1) + 1)
      for (const [k, m] of Object.entries(def.move || {})) if (m.on === id && here(m, e) && n % (m.every ?? 1) === (m.turn ?? 0)) this.runs[k] = { t: 0, m }
      for (const c of def.on?.[id] || []) if (e.strength >= (c.least ?? 0) && here(c, e)) this.wait.push({ left: c.after ?? 0, free: !def.hold || c.free, c, e, id })
    }
    this.queue.length = 0
    // What is due soon is put on the audio clock now: a slow frame cannot make it late. Not while the works slow down or start.
    this.wait = this.wait.filter((w) => w.left > (w.free || this.pace > 0.99 ? AHEAD : 0.004) || void this.play(w.c, w.e, w.id, Math.max(0, w.left)))
  }
  gust(t) { const s = -t * 0.83; return Math.min(1, Math.max(0, 0.42 + 0.3 * Math.sin(s) + 0.22 * Math.sin(s * 2.17 + 1.3) + 0.14 * Math.sin(s * 0.37 + t * 0.05))) }
  span(k) { const r = this.runs[k], i = r ? r.m.spans.findIndex(([a, b]) => r.t >= a && r.t < b) : -1; return i < 0 ? null : { r, i } }
  // Parameters for the loops: how fast each thing moves now.
  params() { const o = { works: this.pace }; for (const k of Object.keys(this.def.move || {})) o[k] = this.span(k) ? this.pace : 0; return o }
  at(k) {
    const m = this.def.move?.[k]; if (!m) return null
    const s = this.span(k), last = (this.last ??= {}); if (!s) return last[k] ?? m.path[0]
    const [p, q] = s.i % 2 && m.back ? [m.path[1], m.path[0]] : [m.path[0], m.path[1] ?? m.path[0]], [a, b] = m.back ? m.spans[s.i] : [m.spans[0][0], m.spans.at(-1)[1]], u = (s.r.t - a) / (b - a)
    return (last[k] = p.map((v, i) => v + (q[i] - v) * u))
  }
}
