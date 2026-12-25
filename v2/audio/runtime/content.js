// The definition format: checks it, answers "which sounds does this event play",
// and lists the clips each download pack needs. Used by the runtime and by tools/pack.mjs.
import { fallbacks } from './core.js'
import { BUSES } from './mixer.js'
import { SIG_EVENTS } from './sig.js'
export const EVENTS = ['round.ready', 'intro', 'round.fight', 'clock', 'attack', 'swing', 'miss', 'step', 'step.push', 'scuff', 'move.go', 'move.stop', 'move.lid', 'move.own', 'jump', 'jump.double', 'land', 'land.hurt', 'land.knee', 'touch', 'touch.body', 'getup', 'duck', 'rise', 'guard', 'throw.lift', 'throw.drop', 'slam.throw', 'slam.trip', 'wall', 'hit', 'block', 'parry', 'clash', 'feedback.punish', 'feedback.antiair', 'feedback.guardbreak', 'feedback.counter', 'break', 'debris', 'damage.servos', 'damage.critical', 'signature.ready', 'chill', 'ko', 'ko.fall', 'timeup', 'result.win', 'result.lose', 'result.draw', 'pose.win', 'ui', ...Object.keys(SIG_EVENTS)]
export const EVENT_PARAMS = ['energy', 'mass', 'target', 'combo', 'lead', 'load', 'speed', 'step', 'tail']
export const SIDE_PARAMS = ['load', 'arm', 'leg', 'torso', 'speed', 'height', 'air', 'hp', 'damage', 'critical', 'wear', 'lost', 'guard', 'strain', 'charge', 'ready', 'chill', 'hurt', 'alive', 'mass', 'gauge', 'held']
export const WORLD_PARAMS = ['time', 'slow', 'frozen', 'distance', 'clock', 'low', 'intensity', 'over', 'fight', 'works']
export const TAGS = ['material', 'striker', 'floor', 'foot', 'zone', 'move', 'limb', 'robot', 'other', 'part', 'limp']
const PARAMS = new Set([...EVENT_PARAMS, ...SIDE_PARAMS, ...WORLD_PARAMS])
const SOUND = ['bus', 'priority', 'max', 'cooldown', 'at', 'follow', 'until', 'fadeOut', 'duck', 'layers', 'note']
const LAYER = ['clips', 'choose', 'gain', 'gainRange', 'pitch', 'pitchRange', 'lowpass', 'highpass', 'by', 'delay', 'delayRange', 'align', 'start', 'length', 'fadeIn', 'fadeOut', 'when', 'chance', 'pan', 'wet', 'slow', 'note']
const LOOP = ['id', 'mode', 'clip', 'sound', 'bus', 'gain', 'pitch', 'lowpass', 'highpass', 'by', 'attack', 'release', 'smooth', 'xfade', 'wet', 'slow', 'position', 'grain', 'every', 'gap', 'at', 'follow', 'pan', 'late', 'note']
const BY = ['gain', 'pitch', 'lowpass', 'highpass', 'delay']

// The measurements of the clips are most of the file, so the shipped one keeps them short: { pack: "id|duration|peakAt|hitAt|onset|gain;..." } in ms and dB. Safe to call twice.
// peakAt is needed only where a layer aims for it (align 'active'); it is left out everywhere else.
const KEYS = ['duration', 'peakAt', 'hitAt', 'onset', 'gain']
// Falling, landing hard, getting up: what of a robot meets the floor (falls.js). Made of his own landing, step and body, so nothing is loaded for it and nothing is written down ten times.
export function bodies(c) {
  const { sounds: S, robots: R } = c, limb = (gain, more) => ({ gain, gainRange: [-2, 1], pitchRange: [-1.5, 1.5], align: 'hit', by: { gain: { param: 'energy', curve: [[0.2, -8], [0.5, -2], [1, 3]] } }, ...more })
  for (const r of Object.keys(R)) if (S[`${r}.land`] && S[`${r}.step`] && S[`body.${r}`]) {
    const step = S[`${r}.step`].layers[0], { when, ...body } = S[`body.${r}`].layers[0]
    // knee, hand and arm: a short, dull knock of his own armour. His step and landing, played alone, squeaked
    const dull = (gain, pitch, part) => limb(gain, { clips: body.clips, pitch, lowpass: 4500, length: 0.35, fadeOut: 0.26, when: { part } })
    S[`${r}.limb`] = { bus: 'impacts', priority: 52, max: 3, cooldown: 0.04, layers: [dull(body.gain + 1, 0.5, ['knee']), dull(body.gain - 2, 2, ['hand', 'arm']), limb(step.gain - 3.5, { clips: step.clips, when: { part: ['foot'] } })] }
    S[`${r}.heap`] = { bus: 'impacts', priority: 60, max: 2, layers: [{ ...body, gain: body.gain, lowpass: 9000, length: 0.9, fadeOut: 0.6, by: { gain: { param: 'energy', curve: [[0.25, -13], [0.5, -8], [0.9, -3]] } } }] }
    Object.assign((R[r].slots ??= {}), { limb: `${r}.limb`, heap: `${r}.heap` })
  }
  return c
}
export function shorten(c) { if (c.sounds['volt.limb']) { c.bodies = 1; for (const [r, o] of Object.entries(c.robots)) if (o.slots?.limb) { delete c.sounds[`${r}.limb`]; delete c.sounds[`${r}.heap`]; delete o.slots.limb; delete o.slots.heap } } const aims = new Set(Object.values(c.sounds).flatMap((x) => x.layers).filter((l) => l.align === 'active').flatMap((l) => (Array.isArray(l.clips) ? l.clips : Object.values(l.clips).flat()))); c.short = {}; for (const [id, x] of Object.entries(c.clips)) if (x.pack && !x.file) { (c.short[x.pack] ??= []).push([id, ...KEYS.map((k) => (x[k] === undefined || (k === 'peakAt' && !aims.has(id)) ? '' : k === 'gain' ? x[k] : Math.round(x[k] * 1e4) / 10))].join('|')); delete c.clips[id] } for (const k of Object.keys(c.short)) c.short[k] = c.short[k].join(';'); return c }
export function expand(c) { for (const [pack, all] of Object.entries(c.short ?? {})) for (const row of all.split(';')) { const [id, ...v] = row.split('|'), x = (c.clips[id] = { pack }); v.forEach((n, i) => { if (n !== '') x[KEYS[i]] = KEYS[i] === 'gain' ? +n : n / 1000 }) } delete c.short; if (c.bodies) { delete c.bodies; bodies(c) } return c }

// Everything an event plays: [{ id, def, owner }]. "@self.fist" means the slot "fist" of the acting robot.
export function resolve(content, name, tags = {}, arena) {
  let list
  for (const n of fallbacks(name)) if ((list = content.events[n])) break
  const out = []
  for (const ref of list || []) { const id = slot(content, ref, tags, arena); if (id && content.sounds[id]) out.push(id) }
  return out
}
export function slot(content, ref, tags, arena) {
  if (ref[0] !== '@') return ref
  const dot = ref.indexOf('.'), who = ref.slice(1, dot), key = ref.slice(dot + 1)
  const from = who === 'arena' ? content.arenas[arena] : content.robots[who === 'other' ? tags.other : tags.robot], base = who === 'arena' ? content.arenas.default : content.robots.default
  for (const s of [from?.slots, base?.slots]) for (const n of fallbacks(key)) if (s && n in s) return s[n]        // null silences the default
}
export const VICTORY = ['play', 'after', 'energy', 'who', 'every', 'times', 'fade', 'note']
export const takes = (layer) => (Array.isArray(layer.clips) ? layer.clips : Object.values(layer.clips || {}).flat())
export const robotOf = (c, name) => ({ ...c.robots.default, ...c.robots[name], name, slots: { ...c.robots.default?.slots, ...c.robots[name]?.slots } })
export const arenaOf = (c, name) => ({ ...c.arenas.default, ...c.arenas[name], name })

// Clips per pack, most important pack first. A clip that two owners need goes to "core".
export function groups(c) {
  const sound = (id) => (c.sounds[id]?.layers || []).flatMap(takes)
  const loops = (l) => (l || []).flatMap((d) => (d.sound ? sound(d.sound) : [d.clip]))
  const need = { ui: [], core: [] }, now = (l) => (l || []).filter((d) => !d.late)
  for (const [name, refs] of Object.entries(c.events)) for (const r of refs) if (r[0] !== '@') need[name.startsWith('ui') ? 'ui' : 'core'].push(...sound(r))
  for (const [n, r] of Object.entries(c.robots)) need[n === 'default' ? 'core' : 'robot-' + n] = [...(n === 'default' ? need.core : []), ...Object.values(r.slots || {}).flatMap(sound), ...loops(r.loops)]
  for (const [n, a] of Object.entries(c.arenas)) need[n === 'default' ? 'core' : 'arena-' + n] = [...(n === 'default' ? need.core : []), ...Object.values(a.slots || {}).flatMap(sound), ...loops(now(a.loops)), ...[...Object.values(a.life?.on || {}).flat(), ...(a.life?.beat || [])].flatMap((x) => sound(x.play)), ...(a.reverb?.ir ? [a.reverb.ir] : [])]
  const owner = new Map()
  for (const [g, clips] of Object.entries(need)) for (const clip of clips) { const o = owner.get(clip); owner.set(clip, o === undefined || o === g ? g : o === 'ui' ? 'ui' : 'core') }
  for (const [n, r] of Object.entries(c.robots)) for (const x of Object.values(r.victory?.on || {}).flat()) for (const clip of sound(x.play)) { const o = owner.get(clip); if (o === undefined) owner.set(clip, 'victory-' + n); else if (!['ui', 'core', 'robot-' + n, 'victory-' + n].includes(o)) owner.set(clip, 'core') }        // loads during the fight; what the fight itself needs stays where it is
  for (const [n, a] of Object.entries(c.arenas)) for (const clip of loops((a.loops || []).filter((d) => d.late))) { const o = owner.get(clip); if (o === undefined) owner.set(clip, 'late-' + n); else if (!['ui', 'core', 'arena-' + n, 'late-' + n].includes(o)) owner.set(clip, 'core') }        // late: true on a loop: rare, so the fight does not wait for it
  for (const [n, m] of Object.entries(c.music || {})) for (const s of Object.values(m.stems || {}).flat()) if (!owner.has(s)) owner.set(s, 'music')
  return owner
}

export function validate(c) {
  const errors = [], warnings = [], err = (m) => errors.push(m)
  const known = (where, o, keys) => { for (const k of Object.keys(o)) if (!keys.includes(k)) err(`${where}: unknown field "${k}"`) }
  const num = (where, v) => { if (v !== undefined && typeof v !== 'number') err(`${where} must be a number`) }
  const pair = (where, v) => { if (v !== undefined && !(Array.isArray(v) && v.length === 2 && v.every((x) => typeof x === 'number'))) err(`${where} must be [low, high]`) }
  const mod = (where, by) => { for (const m of Array.isArray(by) ? by : [by]) { if (!PARAMS.has(m?.param) && !Object.values(c.arenas || {}).some((a) => m?.param in (a.life?.move || {}))) err(`${where}: unknown parameter "${m?.param}"`); if (!Array.isArray(m?.curve) || !m.curve.length || m.curve.some((p, i) => p.length !== 2 || (i && p[0] < m.curve[i - 1][0]))) err(`${where}: curve must be [[in, out], ...] with rising in`) } }
  const bys = (where, by) => { for (const [k, v] of Object.entries(by || {})) { if (!BY.includes(k)) err(`${where}.by: unknown target "${k}"`); mod(`${where}.by.${k}`, v) } }
  const bus = (where, b) => { if (b !== undefined && !BUSES.includes(b)) err(`${where}: unknown bus "${b}"`) }
  const clip = (where, id) => { if (c.clips && !c.clips[id]) err(`${where}: clip "${id}" does not exist`) }
  for (const k of ['mix', 'events', 'sounds', 'robots', 'arenas']) if (!c[k]) err(`${k} is missing`)
  if (errors.length) return { errors, warnings }
  for (const k of ['robots', 'arenas']) if (!c[k].default) err(`${k}/default.json is missing`)
  for (const b of Object.keys(c.mix.buses || {})) bus('mix.buses', b)
  for (const [n, s] of Object.entries(c.mix.states || {})) for (const b of Object.keys(s)) if (!['attack', 'release', 'note'].includes(b)) bus(`mix.states.${n}`, b)
  for (const [id, s] of Object.entries(c.sounds)) {
    const at = `sound ${id}`; known(at, s, SOUND); bus(at, s.bus)
    if (!s.layers?.length) err(`${at}: no layers`)
    if (s.at && !['event', 'self', 'other', 'wave', 'center'].includes(s.at)) err(`${at}: unknown place "${s.at}"`)
    if (s.until && !['action', 'contact'].includes(s.until)) err(`${at}: until can be "action" or "contact"`)
    for (const k of ['priority', 'max', 'cooldown', 'fadeOut']) num(`${at}.${k}`, s[k])
    for (const d of s.duck || []) { bus(`${at}.duck`, d.bus); num(`${at}.duck.db`, d.db); if (!(d.hold >= 0)) err(`${at}.duck: hold (seconds) is needed`) }
    s.layers?.forEach((l, i) => {
      const w = `${at} layer ${i}`; known(w, l, LAYER); bys(w, l.by)
      for (const k of ['gain', 'pitch', 'lowpass', 'highpass', 'delay', 'start', 'length', 'fadeIn', 'fadeOut', 'chance', 'pan', 'wet']) num(`${w}.${k}`, l[k])
      for (const k of ['gainRange', 'pitchRange', 'delayRange']) pair(`${w}.${k}`, l[k])
      if (!takes(l).length) err(`${w}: no clips`)
      if (!Array.isArray(l.clips)) { if (!l.clips['*']) err(`${w}: a material choice needs a "*" entry`); if (l.choose && !TAGS.includes(l.choose)) err(`${w}: unknown choose "${l.choose}"`) }
      if (l.align && !['active', 'hit'].includes(l.align)) err(`${w}: align can be "active" or "hit"`)
      for (const [k, v] of Object.entries(l.when || {})) if (TAGS.includes(k) ? !Array.isArray(v) : !PARAMS.has(k)) err(`${w}.when: "${k}" must be a tag with a list or a parameter with [low, high]`)
      for (const t of takes(l)) clip(w, t)
      for (const list of Array.isArray(l.clips) ? [l.clips] : Object.values(l.clips)) if (list.length < 3 && (s.bus ?? 'impacts') === 'impacts') warnings.push(`${w}: ${list.length} take(s); repeated hits need 3 or more`)
    })
  }
  const used = new Set(), ref = (where, r) => { if (r[0] === '@') { const [, who] = /^@(self|other|arena)\.\S+/.exec(r) || []; if (!who) err(`${where}: "${r}" must be @self.slot, @other.slot or @arena.slot`); else { const d = c[who === 'arena' ? 'arenas' : 'robots'], key = r.slice(r.indexOf('.') + 1); if (![...fallbacks(key)].some((k) => d.default?.slots?.[k] !== undefined) && !Object.values(d).some((x) => x.slots && key in x.slots)) warnings.push(`${where}: no ${who === 'arena' ? 'arena' : 'robot'} fills slot "${key}"`) } } else { used.add(r); if (!c.sounds[r]) err(`${where}: sound "${r}" does not exist`) } }
  for (const [n, refs] of Object.entries(c.events)) { if (!Array.isArray(refs)) { err(`event ${n} must be a list`); continue } if (![...fallbacks(n)].some((x) => EVENTS.includes(x)) && !EVENTS.some((x) => x.startsWith(n + '.'))) err(`event "${n}" is never fired`); refs.forEach((r) => ref(`event ${n}`, r)) }
  const loops = (where, list, arena) => (list || []).forEach((l, i) => {
    const w = `${where} loop ${l.id ?? i}`; known(w, l, LOOP); bus(w, l.bus); bys(w, l.by)
    if (!['loop', 'grain', 'scatter', undefined].includes(l.mode)) err(`${w}: unknown mode "${l.mode}"`)
    if (l.mode === 'scatter') { if (l.sound) { used.add(l.sound); if (!c.sounds[l.sound]) err(`${w}: sound "${l.sound}" does not exist`) } else err(`${w}: scatter needs a sound`); if (typeof l.every !== 'number') mod(`${w}.every`, l.every) } else if (!l.clip) err(`${w}: clip is missing`); else clip(w, l.clip)
    if (l.mode === 'grain' && !l.grain?.fade) mod(`${w}.position`, l.position)
    if (arena) for (const m of Object.values(l.by || {}).flat()) if (!WORLD_PARAMS.includes(m.param) && !(m.param in (list.moves || {}))) err(`${w}: arenas can only read world parameters, not "${m.param}"`)
  })
  for (const [n, r] of Object.entries(c.robots)) { loops(`robot ${n}`, r.loops); for (const [k, s] of Object.entries(r.slots || {})) if (s !== null) ref(`robot ${n} slot ${k}`, s); if (r.mass !== undefined && !(r.mass > 50)) err(`robot ${n}: mass in kg`) }
  for (const [n, r] of Object.entries(c.robots)) if (r.victory) {
    const w = `robot ${n} victory`; known(w, r.victory, ['on', 'bend', 'note'])
    for (const [k, l] of Object.entries(r.victory.on || {})) for (const x of l) { known(`${w} ${k}`, x, VICTORY); if (x.play !== 'step') ref(`${w} ${k}`, x.play); if (x.times > 1 && !(x.every > 0)) err(`${w} ${k}: times needs every (seconds)`) }
    for (const [k, p] of Object.entries(r.victory.bend || {})) if (!p.length || p.some((q, i) => q.length !== 3 || (i && q[0] <= p[i - 1][0]))) err(`${w} bend ${k}: [[seconds, dB, semitones], ...] with rising seconds`)
  }
  for (const [n, a] of Object.entries(c.arenas)) { if (a.loops) Object.defineProperty(a.loops, 'moves', { value: a.life?.move, configurable: true }); loops(`arena ${n}`, a.loops, true); for (const [k, l] of [...Object.entries(a.life?.on || {}), ['beat', a.life?.beat || []]]) for (const x of l) { ref(`arena ${n} life ${k}`, x.play); if (x.at && x.at !== 'event' && x.at.length !== 3) err(`arena ${n} life ${k}: at is [x, y, z] or "event"`) }
    for (const [k, m] of Object.entries(a.life?.move || {})) if (!m.on || !m.spans?.length || !m.path?.length) err(`arena ${n} life move ${k}: on, spans and path are needed`)
    for (const [k, s] of Object.entries(a.slots || {})) if (s !== null) ref(`arena ${n} slot ${k}`, s); if (a.reverb?.ir) clip(`arena ${n} reverb`, a.reverb.ir); if (a.music && !c.music?.[a.music]) err(`arena ${n}: music "${a.music}" does not exist`) }
  for (const [n, m] of Object.entries(c.music || {})) { if (!(m.length > 0)) err(`music ${n}: length (seconds per segment) is missing`); const l = Object.values(m.stems || {}).map((s) => s.length); if (!l.length || new Set(l).size > 1) err(`music ${n}: all stems need the same number of segments`); for (const s of Object.values(m.stems || {}).flat()) clip(`music ${n}`, s); for (const [k, v] of Object.entries(m.by || {})) mod(`music ${n}.by.${k}`, v) }
  for (const id of Object.keys(c.sounds)) if (!used.has(id)) warnings.push(`sound ${id} is never used`)
  return { errors, warnings }
}
