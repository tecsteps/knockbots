// Minimal fight page. Route: /fight/<fighter>/<fighter>/<arena>
// Query: tier=phone|low|medium|high, difficulty=0..3, seed, stats=1, scale=.8
// Test mode (?shot=<tick>): deterministic, no clock; see DESIGN.md, section 9.
// One case of the signature moves (rules/cases.h): /fight/viper/frost/neon_heights?case=viper-through&run=left-wall&shot=20
//   run: left | right (the side of the robot), left-wall | right-wall (its enemy stands at the edge). shot: tick as in rules/CONTRACT.md.
//   Without shot the case plays in real time, again and again; loop=<ticks> says how long one round is. other=<robot>: another enemy.
import { Engine } from '/engine.js'
import { allowed, Late } from '/late.js'
import { Lights, Track } from '/show.js'
const $ = (id) => document.getElementById(id)
const ROSTER = ['volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx']
const TIERS = ['phone', 'low', 'medium', 'high']
const CLASSIC = '/classic/'      // where the WebGL 2 game is served
const OFF = ['mask', 'coat', 'mirror', 'bloom', 'motionblur', 'rimshadow', 'detail']   // ?off=mirror,bloom: cost experiments
const VIEWS = ['', 'normal', 'color', 'rough', 'metal', 'ao', 'shadow', 'irradiance', 'reflection', 'diffuse', 'specular', 'keymask']
const q = new URLSearchParams(location.search)
const shot = q.has('shot')

let [, page, p1, p2, arena, view] = location.pathname.split('/')
const cases = q.has('case') ? await (await fetch('/gen/cases.json')).json() : null, one = cases?.[q.get('case')], run = one?.runs[q.get('run')] ? q.get('run') : 'left'
if (cases && !one) throw Error('no such case. There are: ' + Object.keys(cases).join(' '))
if (one) { const foe = ROSTER.includes(q.get('other')) ? q.get('other') : one.other, was = [p1, p2].join(); [p1, p2] = run.startsWith('left') ? [one.robot, foe] : [foe, one.robot]; if (page !== 'fight' || was !== [p1, p2].join()) { page = 'fight'; arena ||= 'testbay'; history.replaceState(null, '', `/fight/${p1}/${p2}/${arena}${location.search}`) } }
if (page !== 'fight' || !ROSTER.includes(p1) || !ROSTER.includes(p2) || !arena) {
  p1 = ROSTER.includes(p1) ? p1 : 'volt'; p2 = ROSTER.includes(p2) ? p2 : 'ronin'; arena ||= 'testbay'
  history.replaceState(null, '', `/fight/${p1}/${p2}/${arena}${location.search}${location.hash}`)
}
const picks = [ROSTER.indexOf(p1), ROSTER.indexOf(p2)]
document.title = `${p1} vs ${p2} - Knockbots 2`

function panel(title, text, ...actions) {
  const el = $('panel'); el.hidden = !title; if (!title) return
  el.querySelector('h1').textContent = title; el.querySelector('p').textContent = text
  el.querySelector('div').replaceChildren(...actions.map(([label, act]) => { const b = document.createElement(typeof act === 'string' ? 'a' : 'button'); b.textContent = label; typeof act === 'string' ? (b.href = act) : (b.onclick = act); return b }))
  el.querySelector('button,a')?.focus()
}
function noWebGPU(why) {
  $('load').hidden = true
  const secure = isSecureContext ? '' : ' This page must be opened over https.'
  panel('This browser cannot show Knockbots 2', `The game needs WebGPU${why ? ` (${why})` : ''}.${secure} Use a current Chrome, Edge or Safari with hardware acceleration switched on, or play the original version, which runs without WebGPU.`, ['Play Knockbots 1', CLASSIC], ['Try again', () => location.reload()])
  document.documentElement.dataset.state = 'unsupported'
}

// ---------------------------------------------------------------- simulation
// The rules of version 2 (rules/fight2.cpp). Only this block talks to them. Version 1 keeps its own /fight.wasm.
const WORDS = 87
const sim = (await WebAssembly.instantiateStreaming(fetch('/gen/fight2.wasm'))).instance.exports
if (!sim.soft) throw Error('these are the rules of version 1')
const g = new Float32Array(sim.memory.buffer, sim.state(), WORDS)
const difficulty = Math.min(2, Math.max(-1, Number(q.get('difficulty') ?? (shot ? 0 : 2)) - 1))
let seed = Number(q.get('seed') ?? (shot ? 1 : crypto.getRandomValues(new Uint32Array(1))[0]))
// Sets a case up as rules/cases.h does, and gives its recorded keys tick by tick.
let beat = 0
function setUp() {
  if (!one) return sim.reset(...picks, difficulty, seed)
  sim.reset(...picks, -1, 7); beat = 0; const me = run.startsWith('left') ? 0 : 1, f = me ? -1 : 1, mid = run.endsWith('wall') ? f * (4.6 - one.d / 2) : 0
  g[8 + 19 * me] = mid - f * one.d / 2; g[8 + 19 * (1 - me)] = mid + f * one.d / 2; g[77 + 6 * me] = one.charge
}
function play(input) { if (!one) return sim.step(input, -1); let k = [0, 0, 0]; for (const r of one.runs[run]) if (r[0] <= beat) k = r; beat++; run.startsWith('left') ? sim.step(k[1], k[2]) : sim.step(k[2], k[1]) }
const hooks = {
  words: WORDS,
  step(input, heap, at) { play(input); heap.set(g, at); return true },
  life(name, phase, at) { (window.kbLife ??= []).push([+engine.m._kb_life_time().toFixed(2), name, phase]); dispatchEvent(new CustomEvent('kb-life', { detail: { name, phase, at } })) },
  gpuError(m) { (window.kbErrors ??= []).push(m) },
  async lost(reason, message) {
    console.warn('graphics device lost: ' + message)
    document.documentElement.dataset.state = 'lost'
    const clock = [engine.m._kb_clock(0), engine.m._kb_clock(1)]
    held = 0; $('note').textContent = 'Restoring graphics…'
    try {
      await boot(); await playable()
      engine.resume(g, clock[0], clock[1]); $('note').textContent = ''; ready()
    } catch (e) { noWebGPU(e.message) }
  },
}
const engine = new Engine(hooks)

// -------------------------------------------------------------------- input
const CODES = { ArrowLeft: 1, ArrowRight: 2, ArrowUp: 4, ArrowDown: 8, KeyA: 1, KeyD: 2, KeyW: 4, KeyS: 8, KeyJ: 16, KeyK: 32, KeyL: 64, KeyI: 256, Space: 128 }
let held = 0, paused = false
const down = new Set()
const mask = () => [...down].reduce((m, k) => m | CODES[k], 0)
onkeydown = (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey) return
  if (CODES[e.code]) { e.preventDefault(); if (e.repeat) return; down.add(e.code); held = mask(); if (!paused) engine.m?._kb_input(held, CODES[e.code]) }
  if (e.repeat) return
  if (e.code === 'Escape' || e.code === 'KeyP') pause(!paused)
  if (e.code === 'Backquote') $('stats').hidden = !$('stats').hidden
  if (e.code === 'Enter' && engine.m?._kb_clock(1)) rematch()
}
onkeyup = (e) => { if (down.delete(e.code)) { held = mask(); engine.m?._kb_input(held, 0) } }
onblur = () => { down.clear(); held = 0; engine.m?._kb_input(0, 0); if (!shot && !paused && !g[2]) pause(true) }
// Light show of the arena (manifest.shows): its track is the clock of the lamps. The warning has its own address, /fight/<a>/<b>/<arena>/lights
let track = null, lights = null, before = 0, chosen = Promise.resolve()
const home = `/fight/${p1}/${p2}/${arena}`
function lamps(full) { if (!engine.m) return; engine.m._kb_lights(full ? 1 : 0); engine.m._kb_fx_options(full ? 1 : 0.12, 1, 1); document.documentElement.dataset.lights = full ? 'full' : 'soft' }
async function askLights(first, push = true) {
  if (push && !location.pathname.endsWith('/lights')) history[first ? 'replaceState' : 'pushState'](null, '', home + '/lights' + location.search)
  await lights.ask(first)
  if (location.pathname.endsWith('/lights')) first ? history.pushState(null, '', home + location.search) : history.replaceState(null, '', home + location.search)
}
onpopstate = () => { if (!lights) return; if (location.pathname.endsWith('/lights')) { if (running && !paused) pause(true); askLights(false, false) } else lights.close?.() }
function pause(on) {
  if (!running || engine.m._kb_clock(1)) return
  paused = on; engine.m._kb_pause(on ? 1 : 0); track?.pause(on)
  on ? panel('Paused', 'A D move, W jump, S duck, J jab, K kick, L throw, I special, Space guard.', ['Resume', () => pause(false)], ...(lights ? [['Lights', () => askLights(false)]] : [])) : panel()
}

// ---------------------------------------------------------------------- hud
const bars = [...document.querySelectorAll('.side')].map((s) => [s.querySelector('.hp'), s.querySelector('.trail')])
const set = (el, v) => { if (el.textContent !== v) el.textContent = v }
function hud() {
  for (const i of [0, 1]) { const v = `scaleX(${Math.max(0, g[11 + i * 19] / 150)})`; for (const b of bars[i]) if (b.style.transform !== v) b.style.transform = v }
  set($('timer'), String(Math.ceil(g[0] / 60)).padStart(2, '0'))
  const delay = engine.m._kb_clock(0), f = g[13]
  set($('call'), g[2] ? (f > 49 ? '' : g[0] ? 'K.O.' : 'TIME') : delay > 51 ? '' : delay > 14 ? 'READY' : !g[3] && delay > -18 ? 'FIGHT' : '')
  const note = ['', 'PERFECT GUARD', 'PUNISH', 'ANTI-AIR', 'GUARD BREAK', 'COUNTER', 'CLASH'][g[46]]
  if (engine.m._kb_clock(2) < 45 && note) set($('note'), note); else if ($('note').textContent !== 'Restoring graphics…') set($('note'), '')
  if (engine.m._kb_clock(1) && $('panel').hidden) panel(['', 'Victory', 'Defeat', 'Draw'][g[2]], '', ['Rematch', () => rematch()])
  if (!$('stats').hidden && engine.m._kb_clock(4) % 20 === 0) { const i = engine.info(); $('stats').textContent = `${i.width} x ${i.height}  ${(i.scale * 100).toFixed(0)}%  ${i.draws} draws  ${(i.triangles / 1000).toFixed(0)}k tris  cpu ${i.cpuMs} ms  gpu ${i.gpuSpanMs} ms\n` + Object.entries(i.passes).map(([k, v]) => `${k.padEnd(16)}${v.toFixed(2)}`).join('\n') }
}

// --------------------------------------------------------------------- boot
let running = false, manifest = { fighters: {}, arenas: {} }
const size = () => engine.m._kb_resize(innerWidth, innerHeight, Number(q.get('dpr') || devicePixelRatio))
function chooseTier() {
  const t = TIERS.indexOf(q.get('tier')); if (t >= 0) return t
  return matchMedia('(pointer: coarse)').matches ? 0 : 2
}
async function boot() {
  const off = (q.get('off') || '').split(',').reduce((m, n) => (OFF.includes(n) ? m | (1 << OFF.indexOf(n)) : m), 0)
  await engine.start(chooseTier() | (off << 8) | (VIEWS.indexOf(q.get('view') || '') > 0 ? 1 << 16 : 0) | (Math.max(0, ['', 'numbers', 'nothing'].indexOf(q.get('pretend') || '')) << 17))
  size()
  for (const i of [0, 1]) { const n = ROSTER[picks[i]]; engine.fighter(i, picks[i], n, '/assets/' + (manifest.fighters[n] ?? manifest.fighters.placeholder)) }
  // life=<second> starts the ambient life there, life=off shows the arena as baked, calm=1 as with reduced motion
  const calm = q.has('calm') ? q.get('calm') !== '0' : matchMedia('(prefers-reduced-motion: reduce)').matches
  engine.m._kb_life(Number(q.get('lifeseed') ?? (shot ? 1 : seed & 0xffff)), calm ? 1 : 0, q.get('life') === 'off' ? 1 : 0)
  engine.m._kb_life_at(Number(q.get('life')) || 0)
  engine.arena(arena, '/assets/' + (manifest.arenas[arena] ?? manifest.arenas.testbay))
  if (lights) lamps(shot ? q.get('lights') === 'full' : lights.full)
  else if (q.get('lights') === 'soft') { lamps(false); engine.m._kb_soft(1) }      // Soft lights in every other arena: the flash limiter
  if (q.has('view')) engine.m._kb_debug(Math.max(0, VIEWS.indexOf(q.get('view'))))
  if (q.get('hook') === '1') engine.m._kb_hook_example()
  if (q.get('empty') === '1') engine.m._kb_empty(1)
  if (q.has('speed')) engine.m._kb_speed(Number(q.get('speed')) || .5)   // comparison only; the game runs at kGameSpeed
  if (q.has('scale')) engine.m._kb_scale(Number(q.get('scale')))
  if (q.has('cam')) engine.m._kb_camera(1, ...q.get('cam').split(',').map(Number))
}
const playable = () => new Promise((yes, no) => {
  const t0 = performance.now()
  const poll = () => {
    const [done, total, , pipes] = engine.progress()
    $('load').querySelector('span').style.width = 100 * (0.7 * done / Math.max(1, total) + 0.3 * pipes) + '%'
    if (engine.m._kb_playable()) return yes()
    if (performance.now() - t0 > 60000) return no(Error('loading timed out'))
    setTimeout(poll, 30)
  }
  poll()
})
function ready() { $('load').hidden = true; $('hud').hidden = q.get('hud') === '0'; document.documentElement.dataset.state = 'ready' }
function rematch(intro) { panel(); seed = shot ? seed : crypto.getRandomValues(new Uint32Array(1))[0]; setUp(); engine.begin(g, intro ?? (!one && q.get('intro') !== '0')); if (track) { track.restart(); track.pause(false) } if (paused) { paused = false; engine.m._kb_pause(0) } }
function loop(now) { requestAnimationFrame(loop); if (engine.dead || !engine.m) return; if (track && running) { const dt = Math.min(0.1, (now - before) / 1000); if (g[2]) track.call('ko'); else if (g[0] && g[0] <= 600) track.call('last'); engine.m._kb_show(...track.tick(dt)) } before = now; engine.m._kb_frame(now); if (running) hud(); if (one && beat > (Number(q.get('loop')) || 110)) rematch() }

$('name0').textContent = p1.toUpperCase(); $('name1').textContent = p2.toUpperCase()
if (!navigator.gpu) noWebGPU('it is missing here')
else try {
  manifest = await (await fetch('/assets/manifest.json')).json()
  if (manifest.shows?.[arena]) {
    lights = new Lights(q, lamps); if (!shot) { track = new Track('/assets/' + manifest.shows[arena]); await track.load(); if (lights.unanswered || view === 'lights') chosen = askLights(lights.unanswered) }
  }
  const late = new Late(manifest.late), names = [p1, p2]      // full-size maps: late=0 stays with the small ones. Pictures of one tick wait for them
  await boot(); window.kb = engine; engine.late = late; engine.sim = sim; engine.track = track
  await playable()
  for (const [k, v] of q) if (k.startsWith('grade.')) engine.grade(k.slice(6), Number(v))
  addEventListener('resize', size)
  if (shot) {
    // input=0:2,40:18 means hold mask 2 from tick 0 and 18 from tick 40 on.
    const script = (q.get('input') || '').split(',').filter(Boolean).map((s) => s.split(':').map(Number))
    engine.m._kb_manual(1); if (!q.has('scale')) engine.m._kb_scale(1); rematch(); running = true
    const go = (from, to) => { for (let t = from; t < to; t++) engine.m._kb_advance(1, script.reduce((m, [at, k]) => (t >= at ? k : m), 0)) }
    // The first draws ask for pipelines and full-size textures; draw until nothing is pending.
    const settle = async () => { for (let i = 0, t = performance.now(); performance.now() - t < 60000; i++) { engine.m._kb_draw(1 / 60); await new Promise(requestAnimationFrame); if (engine.m._kb_loaded() && i > 1) break } engine.m._kb_draw(1 / 60); hud(); await new Promise(requestAnimationFrame) }
    let at = one ? -1 : 0                                             // of a case: tick 0 is the state after the first step
    engine.rematch = rematch; engine.goto = async (t) => { if (t < at) { rematch(); at = one ? -1 : 0 } else if (at > 0) engine.m._kb_life_step((t - at) / 60 / Number(q.get('speed') || .5)); go(at, t); at = t; await settle() }   // a sequence takes the city along, in real time
    if (q.get('late') !== '0' && chooseTier() >= 2) { await late.start(engine, names, { now: true }); engine.m._kb_late_now() }
    await engine.goto(Number(q.get('shot')) || 0)
    ready()
  } else {
    await chosen; before = performance.now(); rematch(); running = true; ready(); requestAnimationFrame(loop)
    if (q.get('late') !== '0' && allowed(chooseTier())) late.start(engine, names)
    if (q.get('stats') === '1') $('stats').hidden = false
  }
} catch (e) { console.error(e); noWebGPU(e.message) }
