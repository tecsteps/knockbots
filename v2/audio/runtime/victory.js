// What the winner does after the last blow is heard as well. The engine tells it with the window event kb-victory: the move with all its beats when it starts, then every beat on its own
// picture. A robot's `victory` says what they sound like. Its clips are a pack of their own ("victory-<robot>") that loads while the fight is already running.
//   on      { beat or move.beat, or the move itself for its start: [{ play, after: seconds, energy, who: 'other', every: seconds, times, fade }] }     move.beat goes before beat; energy: instead of the beat's strength; every/times/fade: again and again, each time quieter
//   bend    { move: [[seconds, dB, semitones], ...] }     what the robot's own running machines do meanwhile: they hold their breath, stop, spin up. The last point stays until the next fight
export class Victory {
  constructor(play) { this.play = play; this.defs = []; this.reset() }
  set(robots) { this.defs = robots.map((r) => r.victory ?? {}) }
  reset() { this.run = null; this.wait = []; this.queue = [] }
  event(d) { this.queue.push(d) }           // the detail of kb-victory
  frame(dt) {
    if (this.run) this.run.t += dt; for (const w of this.wait) w.left -= dt
    for (const d of this.queue) {
      const def = this.defs[d.side] ?? {}
      if (d.at === 'start') { this.wait = []; this.run = { side: d.side, move: d.move, t: 0, k: 0, seconds: d.seconds ?? 0, beats: d.beats ?? [] }; this.cue(def.on?.[d.move], d.move, 1); continue }
      const r = this.run; if (!r || d.side !== r.side) continue
      for (let i = r.k; i < r.beats.length; i++) if (r.beats[i].name === d.beat) { r.k = i + 1; r.t = r.beats[i].at; break }          // the picture's clock is the clock
      this.cue(def.on?.[`${r.move}.${d.beat}`] ?? def.on?.[d.beat], d.beat, d.strength ?? 1)
    }
    this.queue.length = 0
    this.wait = this.wait.filter((w) => w.left > 0.004 || void this.play(w.c, w.side, w.id, w.energy))
  }
  cue(list, id, strength) {
    const { side } = this.run
    for (const c of list ?? []) for (let i = 0; i < (c.times ?? 1); i++) this.wait.push({ left: (c.after ?? 0) + i * (c.every ?? 0), c, id, side: c.who === 'other' ? 1 - side : side, energy: (c.energy ?? strength) * (1 - (c.fade ?? 0)) ** i })
  }
  get on() { return !!this.run && this.run.t < this.run.seconds }          // the performance itself, not the pose that is held after it
  // For the loops of a side: [dB, semitones].
  bend(side) {
    const r = this.run, p = r?.side === side && this.defs[side]?.bend?.[r.move]; if (!p) return null
    const i = p.findIndex(([t]) => t > r.t); if (i < 0) return p.at(-1).slice(1); if (!i) return null
    const [a, b] = [p[i - 1], p[i]], u = (r.t - a[0]) / (b[0] - a[0]); return [a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u]
  }
}
