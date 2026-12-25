import fs from 'fs'; import { Mind } from '../mind.js'; import { script } from '../pack.mjs'
export const VISITS = JSON.parse(fs.readFileSync(new URL('visits.json', import.meta.url))) // ten visitors of five minutes each, from the menu user to the hammerer
export const SCRIPT = script(), EVENTS = JSON.parse(fs.readFileSync(new URL('events.json', import.meta.url))), DOC = JSON.parse(fs.readFileSync(new URL('../../lines.json', import.meta.url)))
export const seeded = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 }
// plays events [[t, name, data], ...] and returns what was said: { id, from, to, cut, on, e }
export function play(events, { seed = 1, sure = false, memory = { sound: true }, world = {}, fresh = false, only, tail = 4, mind, watch } = {}) {
  const said = [], lines = SCRIPT.lines.filter(l => !only || only.includes(l.id)).map(l => sure ? { ...l, chance: 1 } : l), w = { hour: 12, pointer: 'mouse', pointerY: .5, moved: -99, opponent: 'volt', ...world }
  const m = mind || new Mind({ script: { ...SCRIPT, lines }, random: seeded(seed), memory, world: w, act: (what, d) => { if (what === 'say') said.push(d.item); if (what === 'cut') { d.item.cut = d.at; d.item.fadeOut = d.fade } } })
  if (watch) { const may = m.may.bind(m); m.may = (l, e) => { const ok = may(l, e); if (ok) watch(l, m); return ok } }
  m.fresh = fresh; let i = 0; const end = (events.at(-1)?.[0] || 0) + tail; for (let t = 0; t <= end; t += 1 / 60) { while (i < events.length && events[i][0] <= t + 1e-6) { const [at, n, d] = events[i++]; if (n === 'move') w.moved = at; else m.event(n, d || {}, at) } m.tick(t) }
  return Object.assign(said.map(i => ({ id: i.id, from: i.from, to: i.cut ? Math.min(i.cut, i.to) : i.to, cut: i.cut, on: !!i.on, kind: i.line.kind, line: i.line, e: i.e, item: i })), { mind: m, heard: said.filter(i => i.on).map(i => i.id) })
}
