// The training room's own music. The band sits inside the practice robot: a part that falls off takes its player along (audio/design/training).
import { TrainingMusic } from './training-music.js'
import * as knocks from './knocks.js'
import { Own } from './own.js'
const BASE = '/audio/training/', WAKE = ['kb-awake', 'pointerdown', 'keydown', 'touchend']
let moves, steps, moving // his steps, drives and valves, from the bones of every picture (v2/audio/runtime/moves.js)
const CALM = { hit: [-9, .22], slam: [-12, .3], stomp: [-9, .25] }
const crewOf = new Map(); let who = 'volt', crew // the movements of each robot that has been here, and the voices of the nine (crew.js)
let ctx, bus, feet, hits, meter, loading, music, coach, on = false, low = false // coach: Volt says something now and then (v2/audio/voice/runtime/practice.js)
const hear = (n, d) => { if (on && music && d?.source === 'dojo') music.event(n, d); knocks.hear(n, d); if (on && CALM[n] && d?.source === 'dojo') moves?.duck(...CALM[n]) }
function walk(t) { if (!on) return moving = 0; moving = requestAnimationFrame(walk); const dt = Math.min(.1, (t - (walk.t ?? t)) / 1000); walk.t = t; const id = kb.room?.id; if (id && id !== who) cast(id); if (moves && kb.room?.bot) { moves.frame(kb.room.bot, dt); if (moves.ready) face(kb.room.gaze, dt) } }
// his lids click when he blinks or squints, and the lens is turned by a small motor: neither is a bone (gaze.js)
const seen = { shut: false, lens: [0, 0], w: 0, gap: 0 }
function face(g, dt) { if (!g?.lit || !(dt > 0)) return; const s = g.me.eye.shut, [a, b] = g.lens, w = Math.hypot(a - seen.lens[0], b - seen.lens[1]) / dt, x = kb.room.me?.x ?? 0; seen.lens = [a, b]; seen.gap -= dt
  if (!seen.shut && s > .6) { seen.shut = true; moves.play('move.lid', .4, x) } else if (seen.shut && s < .4) { seen.shut = false; moves.play('move.lid', .2, x) }
  if (w > 1.6 && seen.w <= 1.6 && seen.gap < 0) { seen.gap = .35; moves.play('move.go', Math.min(.3, .08 + w * .03), x) } seen.w = w }
const level = () => kb.volume('music') * 1.3 * (low ? .36 : 1), duck = v => { low = v; const t = ctx.currentTime; bus.gain.setTargetAtTime(level(), t, v ? .03 : .3); feet?.gain.setTargetAtTime(v ? .3 : 1, t, v ? .025 : .3); hits?.gain.setTargetAtTime(v ? .28 : 1, t, v ? .02 : .004) } // while he says something. A heavy blow ends his sentence, and is itself again at once
addEventListener('kb-volume', () => { if (!ctx) return; bus.gain.value = level(); knocks.level(kb.volume('effects')); moves?.level(kb.volume('effects')) }) // Settings, or the key M
// another robot is here: his steps and motors, his voice
async function cast(id) { who = id; moves?.stop(); moves = kb.moves = null; /* or the next picture starts the motors of the one who left again, for good */ knocks.own(null); if (!ctx) return; const m = await machine(id); if (who !== id || !on) return; moves = kb.moves = m?.moves; if (id !== 'volt') knocks.own(m?.own || null); const c = await coach, w = await crew; if (who !== id || !on) return; if (id === 'volt') { w?.stop(); c?.start() } else { c?.stop(); w?.start(id) } }
const machine = id => { let p = crewOf.get(id); if (!p) crewOf.set(id, p = import('/audio/runtime/moves.js').then(async ({ Moves }) => { const m = new Moves({ ctx, out: feet, robot: id, land: false, gain: 6 }); m.level(kb.volume('effects')); await m.load(); const own = id === 'volt' ? null : await new Own(m).load(); knocks.feetFrom(true); return { moves: m, own } }).catch(e => { crewOf.delete(id); console.warn('steps:', e) })); return p }
async function begin() { // browsers allow sound only after the first press
  for (const n of WAKE) removeEventListener(n, begin, true)
  if (!on) return
  try {
    if (!ctx) { ctx = new AudioContext(); bus = ctx.createGain(); feet = ctx.createGain(); hits = ctx.createGain(); meter = ctx.createAnalyser(); for (const g of [bus, feet, hits]) g.connect(meter); const top = ctx.createDynamicsCompressor(), last = ctx.createGain(); top.threshold.value = -5; top.knee.value = 2; top.ratio.value = 20; top.attack.value = .001; top.release.value = .09; last.gain.value = .75; meter.connect(top).connect(last).connect(ctx.destination) }
    knocks.open(ctx, hits); knocks.level(kb.volume('effects')); bus.gain.value = level(); if (!document.hidden) ctx.resume()
    crew ??= import('./crew.js').then(m => m.createCrew({ ctx, out: meter, duck, kb, prefs: kb.prefs })).catch(e => { console.warn('the others say nothing in practice today', e) })
    steps = kb.room?.id || who; coach ??= import('../voice/practice.js').then(m => m.createCoach({ ctx, out: meter, duck, kb, prefs: kb.prefs })).catch(e => { console.warn('Volt says nothing in practice today', e) }); cast(steps)
    music = await (loading ||= TrainingMusic.load(ctx, BASE, { out: bus })); if (on) music.start()
  } catch (e) { loading = null; console.warn('training music:', e) } // the room works without it
}
document.addEventListener('visibilitychange', () => { if (ctx) document.hidden ? ctx.suspend() : on && ctx.resume() })
export const band = {
  start() { if (on) return; on = true; knocks.start(); if (!moving) moving = requestAnimationFrame(walk); kb.listeners.add(hear); if (navigator.userActivation?.hasBeenActive || kb.awake) begin(); else for (const n of WAKE) addEventListener(n, begin, true) },
  stop() { on = false; knocks.stop(); moves?.stop(); kb.listeners.delete(hear); for (const n of WAKE) removeEventListener(n, begin, true); music?.stop(); coach?.then(c => c?.stop()); crew?.then(c => c?.stop()); knocks.own(null); who = '' },
  heard: knocks.heard,
  coach: () => coach, crew: () => crew, own: id => crewOf.get(id), get state() { return { on, ctx: ctx?.state, music: music?.state } },
  rms() { if (!meter) return 0; const a = new Float32Array(meter.fftSize); meter.getFloatTimeDomainData(a); return Math.sqrt(a.reduce((s, x) => s + x * x, 0) / a.length) },
}
