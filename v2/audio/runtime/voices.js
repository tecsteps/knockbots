// One-shot sounds: picks takes, applies response curves, places them, and keeps
// the number of simultaneous voices under control.
import { Bag, curve, gain, modulate, ratio } from './core.js'
const FADE = 0.012, FRESH = 6

export class Voices {
  constructor({ content, bank, mixer, space, rng, limits = {}, log }) { Object.assign(this, { content, bank, mixer, space, rng, log }); this.limits = { total: 40, impacts: 24, machines: 14, ambience: 8, ui: 6, music: 4, ...limits }; this.list = []; this.bags = new Map(); this.recent = new Map(); this.heard = new Map(); this.stats = { played: 0, stolen: 0, refused: 0, missing: 0, peak: 0 } }
  // Everything is timed on the audio clock, so this works the same in an OfflineAudioContext.
  sweep(t) { this.list = this.list.filter((v) => { if (v.end > t) return true; v.nodes.forEach((n) => n.disconnect()); return false }) }
  stop(v, t, fade = FADE) { if (v.stopping) return; v.stopping = true; const now = v.level(t); v.out.gain.cancelScheduledValues(t); v.out.gain.setValueAtTime(now, t); v.out.gain.setTargetAtTime(0, t, fade / 4); v.src.stop(t + fade * 2); v.end = Math.min(v.end, t + fade * 2) }
  stopWhere(test, t, fade) { for (const v of this.list) if (!v.stopping && test(v)) this.stop(v, t, fade ?? v.def.fadeOut ?? 0.05) }
  room(def, id, t, count) {
    const live = this.list.filter((v) => !v.stopping), bus = def.bus ?? 'impacts', pri = def.priority ?? 50
    const same = live.filter((v) => v.id === id), groups = new Set(same.map((v) => v.group))
    if (groups.size >= (def.max ?? 4)) { const old = same[0].group; for (const v of same) if (v.group === old) this.stop(v, t) }
    for (const [pool, limit] of [[(v) => v.bus === bus, this.limits[bus]], [() => true, this.limits.total]]) {
      const l = live.filter((v) => !v.stopping && pool(v)); let over = l.length + count - limit
      if (over <= 0) continue
      // The least important voice goes first, then the one closest to its end.
      l.sort((a, b) => a.priority - b.priority || a.end - b.end)
      for (const v of l) { if (over <= 0) break; if (v.priority > pri) { this.stats.refused++; return false } this.stop(v, t); this.stats.stolen++; over-- }
    }
    return true
  }
  // e: event from the director. t: audio time of its picture. side: live parameters of the acting robot.
  play(id, e, t, side = {}, world = {}) {
    const def = this.content.sounds[id]; if (!def) return 0
    if (def.cooldown && t - (this.recent.get(id) ?? -9) < def.cooldown) return 0
    const read = (p) => e.params[p] ?? side[p] ?? world[p] ?? 0, tag = (k) => e.tags[k], bus = this.mixer.buses[def.bus ?? 'impacts']
    const layers = def.layers.filter((l) => (l.chance ?? 1) >= 1 || this.rng() < l.chance).filter((l) => Object.entries(l.when || {}).every(([k, v]) => (typeof v[0] === 'string' ? v.includes(tag(k)) : read(k) >= (v[0] ?? -Infinity) && read(k) <= (v[1] ?? Infinity))))
    if (!layers.length || !this.room(def, id, t, layers.length)) return 0
    this.recent.set(id, t)
    const place = def.at === 'self' ? [side.x ?? e.x, (side.y ?? 0) + 1.1] : def.at === 'wave' ? [side.wave ?? e.x, 0.2] : def.at === 'center' ? [0, 1] : [e.x, e.y], s = def.bus === 'ui' || def.bus === 'music' ? { pan: 0, db: 0, cutoff: 2e4 } : this.space.at(place[0], place[1], e.z ?? 0)
    const group = {}, ctx = this.mixer.ctx; let n = 0
    layers.forEach((l, i) => {
      const pool = Array.isArray(l.clips) ? '' : l.clips[tag(l.choose ?? 'material')] ? tag(l.choose ?? 'material') : '*', key = `${id}|${def.layers.indexOf(l)}|${pool}`
      if (!this.bags.has(key)) this.bags.set(key, new Bag(pool ? l.clips[pool] : l.clips, this.rng))
      // Two sounds or layers may share takes ("arm lost", "head lost"): not the same one within FRESH seconds while another is left.
      const bag = this.bags.get(key); let take = bag.next(); for (let k = 1; k < bag.items.length && t - (this.heard.get(take) ?? -99) < FRESH; k++) take = bag.next()
      this.heard.set(take, t); const c = this.bank.clip(take)
      if (!c) { if (this.content.clips[take]?.pack?.startsWith('late-')) return; this.stats.missing++; this.log?.({ type: 'missing', t, clip: take }); return }
      const db = (c.info.gain ?? 0) + (l.gain ?? 0) + this.rng.range(l.gainRange) + modulate(l.by?.gain, read) + s.db, rate = ratio((l.pitch ?? 0) + this.rng.range(l.pitchRange) + modulate(l.by?.pitch, read))
      if (db < -70) return
      let when = t + (l.delay ?? 0) + this.rng.range(l.delayRange) + modulate(l.by?.delay, read), offset = c.onset + (l.start ?? 0)
      if (l.align === 'active') {                      // the loudest moment of the take falls on the first active frame
        const lead = (e.params.lead ?? 0) - (this.bank.lead + c.info.peakAt - offset) / rate
        if (lead >= 0) when += lead; else offset += -lead * rate
      }
      if (l.align === 'hit') offset = Math.max(offset, this.bank.lead + c.info.hitAt - 0.0015)      // skip handling noise: contact and strike coincide
      when = Math.max(t, when)
      const length = Math.min(l.length ?? 1e9, c.end - offset); if (length <= 0.002) return
      const src = ctx.createBufferSource(), out = ctx.createGain(), pan = ctx.createStereoPanner(), nodes = [src, out, pan], end = when + length / rate
      src.buffer = c.buffer; src.playbackRate.value = rate; pan.pan.value = Math.max(-1, Math.min(1, s.pan + (l.pan ?? 0)))
      const low = Math.min(l.lowpass ?? 2e4, s.cutoff, modulate(l.by?.lowpass, read, -1)), high = Math.max(l.highpass ?? 0, modulate(l.by?.highpass, read, 1)); let last = src
      for (const [type, f] of [['lowpass', low < 18000 && low], ['highpass', high > 25 && high]]) if (f) { const q = ctx.createBiquadFilter(); q.type = type; q.frequency.value = f; q.Q.value = Math.SQRT1_2; last.connect(q); last = q; nodes.push(q) }
      last.connect(out); out.connect(pan); this.send(pan, bus, l.wet, nodes)
      // Cutting into a take needs a short fade; a natural start must keep its attack.
      const g = gain(db), fin = l.fadeIn ?? (l.align === 'hit' ? 0.0012 : offset > c.onset + 1e-4 ? 0.004 : 0), fout = Math.min(l.fadeOut ?? 0.004, length / rate / 2)
      out.gain.setValueAtTime(fin ? 0 : g, when); if (fin) out.gain.linearRampToValueAtTime(g, when + fin)
      out.gain.setValueAtTime(g, Math.max(when + fin, end - fout)); out.gain.linearRampToValueAtTime(0, end)
      src.start(when, offset, length)
      this.list.push({ id, def, group, bus: def.bus ?? 'impacts', priority: def.priority ?? 50, side: e.side, serial: side.serial, hits: side.hits, level: (x) => (x < when ? 0 : g * Math.max(0, Math.min(1, fin ? (x - when) / fin : 1, fout ? (end - x) / fout : 1))), z: e.z ?? 0, pan, out, src, nodes, start: when, end, offset: l.pan ?? 0 }); n++
      this.log?.({ type: 'voice', t: when, sound: id, clip: take, db: +db.toFixed(1), rate: +rate.toFixed(3), pan: +pan.pan.value.toFixed(2), event: e.name, tick: e.tick })
    })
    if (!n) return 0
    this.mixer.duck(t, def.duck); this.stats.played += n; this.stats.peak = Math.max(this.stats.peak, this.list.length); return n
  }
  send(node, bus, wet = 1, nodes) { node.connect(bus.in); if (wet === 1) node.connect(bus.send); else if (wet > 0) { const w = this.mixer.node(wet, bus.send); node.connect(w); nodes.push(w) } }
  // Sounds that travel with a robot or its wave front, and sounds whose action was interrupted.
  frame(t, sides) {
    this.sweep(t)
    for (const v of this.list) {
      if (v.stopping || v.side < 0) continue
      const s = sides[v.side]
      if ((v.def.until === 'action' && s.serial !== v.serial) || (v.def.until === 'contact' && (s.hits !== v.hits || s.serial !== v.serial))) this.stop(v, t, v.def.fadeOut ?? 0.06)
      else if (v.def.follow) { const p = this.space.at(v.def.at === 'wave' ? s.wave : s.x, s.y + 1, v.z).pan + v.offset; if (Math.abs(p - (v.last ?? 9)) > 0.01) v.pan.pan.setTargetAtTime((v.last = Math.max(-1, Math.min(1, p))), t, 0.02) }
    }
  }
}
