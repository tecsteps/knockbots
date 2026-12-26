// Volt's voice for the home screen. Three calls are enough:
//   const voice = await createVoice({ base: '/voice/', clock: () => home.time, body: s => home.voice(s) })
// page.js does that for the home screen.
//   voice.event(name, data)   for every event of the behaviour      voice.frame()   once per picture, after his body has moved
import { Player } from './player.js'
import { Subtitles } from './subtitles.js'

const MEMORY = 'knockbots2.voice.memory', read = k => { try { return JSON.parse(localStorage.getItem(k)) } catch { return null } }, write = (k, v) => { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, JSON.stringify(v)) } catch {} }

export async function createVoice({ base = './', clock, body, opponent = () => '', bar = () => null, onChange = () => {}, gestures = true, random, ctx, see, latency, memory = read(MEMORY), subtitles = true, settings = {}, power = () => '', now = () => new Date().getHours() } = {}) {
  const url = f => new URL(f, new URL(base, location.href)).href, get = async f => { const r = await fetch(url(f)); if (!r.ok) throw Error(`${f}: ${r.status}`); return r }
  const script = await (await get('script.json')).json(), set = { on: true, subtitles: false, volume: 1, ...settings } // volume 0 to 1: the page keeps the settings, he only follows them
  const world = { pointer: 'mouse', pointerY: null, moved: -99, get hour() { return now() }, get opponent() { return opponent() } }
  let checked = 0, stood = 0, clockAt = -1; const mended = []
  let fresh = memory || {}, sub = null, wake = null, keys = null, hiddenAt = 0, midLine = false, all = null
  const player = new Player({ script, clock, random, world, memory: fresh, see, latency, load: async f => (await get('clips/' + f)).arrayBuffer(), keep: () => write(MEMORY, player.mind.memory), body: s => { body?.(s); sub?.show(s.line, clock()) } })
  const apply = () => { player.volume = set.volume; player.muted = !set.on; player.set(); if (sub) sub.on = set.subtitles; const quiet = !player.ctx || !set.on && !set.subtitles; if (player.mind.quiet !== quiet) player.quiet(quiet) }
  const change = o => { Object.assign(set, o); apply(); onChange(voice) }
  // the first files are decoded before any click, so that he can answer that click at once. The rest follows when the page has nothing else to do
  if (typeof OfflineAudioContext !== 'undefined') player.warm = new OfflineAudioContext(1, 1, 48000)
  const first = player.fetch('first'); const later = () => all ??= first.then(() => new Promise(r => setTimeout(r, gestures ? 1200 : 0))).then(() => player.fetch('later'))

  // ---------- sound only after a click or a key, as browsers want it
  const start = (e, c) => { if (player.ctx) return; const x = c || new AudioContext({ latencyHint: 'interactive' }); player.use(x); player.offline = typeof OfflineAudioContext !== 'undefined' && x instanceof OfflineAudioContext; if (player.offline) player.latency = 0; player.mind.fresh = true; apply(); later() }
  const gesture = e => {
    if (!e.isTrusted && gestures !== 'any' || e.type === 'keydown' && (e.repeat || /^(Escape|Shift|Control|Alt|Meta|Tab)/.test(e.key))) return
    if (e.pointerType) world.pointer = e.pointerType; if (player.ctx) { if (player.ctx.state !== 'running' && !document.hidden) player.ctx.resume().catch(() => {}); return } if (!set.on && !set.subtitles) return
    start(); const x = player.ctx, shoves = player.mind.count.shove || 0; x.resume().catch(() => {}); clearTimeout(wake)
    setTimeout(() => { if (player.mind.count.shove === shoves || !player.mind.count.shove) player.event('soundOn', { hit: false }) }, globalThis.kb?.sound === 'blocked' && globalThis.kb.route?.name === 'home' ? 1700 : 0) // the press has woken him: first he gets up. His body has heard of this click by now: if it hit him, he already talks about that
    wake = setTimeout(() => { if (x.state !== 'running' && player.ctx === x && !document.hidden) { mended.push('start'); renew() } }, 6000); onChange(voice) // a busy computer or a sleeping headphone may need seconds. Every press until then asks again; after that a new context
  }
  const renew = () => { const x = player.ctx; x?.close?.().catch(() => {}); player.ctx = player.out = null; player.quiet(true); player.items.length = 0; if (globalThis.kb?.awake) { const f = player.mind.fresh; start(); player.mind.fresh = f; player.ctx.resume().catch(() => {}) } onChange(voice) }
  // once a second: does everything run that has to run? He must never stay silent because something got lost
  const watch = () => {
    const now = performance.now(), x = player.ctx; if (now - checked < 1000) return; const late = now - checked > 4000; checked = now
    const m = player.mind.check(power()); if (m) mended.push(m); if (!x || player.offline || document.hidden || late) { stood = 0; clockAt = -1; return }
    const runs = x.state === 'running' && x.currentTime !== clockAt; clockAt = x.currentTime; if (runs) { stood = 0; return }
    if (globalThis.kb?.awake || navigator.userActivation?.hasBeenActive) { stood++; if (x.state !== 'running' && x.state !== 'closed') x.resume().catch(() => {}); if (stood > 5 || x.state === 'closed') { stood = 0; mended.push('context'); renew() } } // the output has gone away (headphones): a new context finds the new one
  }
  // the browser lets us sound, with or without a press (v2/audio/home/runtime/start.js): he need not wait for one
  const free = () => { if (player.ctx || !set.on && !set.subtitles) return; start(); player.ctx.resume().catch(() => {}); player.event('soundOn', { hit: false }); onChange(voice) }
  const moved = e => { world.moved = clock(); const b = bar(); world.pointerY = b ? e.clientY / b : e.clientY / innerHeight; if (e.pointerType) world.pointer = e.pointerType }, left = () => { world.pointerY = null }, keyed = () => { world.moved = clock() }
  const hide = () => {
    if (document.hidden) { hiddenAt = performance.now(); midLine = player.items.some(i => i.order.line.kind === 'line' && i.voices.length); player.silence(.02); if (!player.offline) player.ctx?.suspend() }
    else { player.map = null; const s = (performance.now() - hiddenAt) / 1000; if (!player.offline) player.ctx?.resume().catch(() => {}); if (hiddenAt && (s > 60 || midLine)) player.event('return', { hidden: s, midLine }); midLine = false }
  }
  const L = [[window, 'pointerdown', gesture, true], [window, 'keydown', gesture, true], [window, 'pointerup', gesture, true], [window, 'kb-awake', free], [window, 'pointermove', moved, { passive: true, capture: true }], [window, 'pointerdown', moved, { passive: true, capture: true }], [window, 'keydown', keyed, true], [document.documentElement, 'pointerleave', left], [document, 'visibilitychange', hide]]
  if (gestures) for (const l of L) l[0].addEventListener(l[1], l[2], l[3]); if (subtitles) sub = new Subtitles()

  const voice = {
    // his clock stands still on other pages, so a subtitle would stay there; and nothing of the dark is left on the new screen
    event: (n, d) => { if (d?.source === 'fight') return; if (n !== 'keysOpen') player.event(n, d); if ((/^keys/.test(n) || player.mind.room === 'desk') && (set.on || set.subtitles)) keys ??= player.fetch('keys'); /* about 100 clips that only the settings need, all three pages of them */ if (n === 'leave' || n === 'restart') sub?.clear() }, frame: () => { player.frame(); if (gestures) watch() }, mended,
    get speaking() { return player.speaking }, get talking() { return player.talking }, get level() { return player.level }, get on() { return set.on }, set on(v) { this.use({ on: !!v }) }, use(o) { const v = o.on && !set.on; change(o); if (v && !player.ctx && gestures && navigator.userActivation?.isActive !== false) { start(); player.ctx.resume().catch(() => {}); player.event('soundOn', { hit: false }); onChange(voice) } }, get volume() { return set.volume }, set volume(v) { change({ volume: Math.max(0, Math.min(1, +v)) }) }, get subtitles() { return set.subtitles }, set subtitles(v) { change({ subtitles: !!v }) },
    get ready() { return !!player.ctx }, get remembers() { const m = player.mind.memory; return m.sound || m.seen.length > 0 || m.heard.length > 0 }, // is there anything to forget?
    forget() { Object.assign(player.mind.memory, { sound: false, seen: [], heard: [], hellos: [], visits: 0, counted: -9 }); write(MEMORY, null); write('knockbots2.voice.practice', null); onChange(voice) },
    get sounding() { return !!player.ctx && set.on },
    touch: e => gesture(e), // a key that the page has kept for itself is a gesture all the same
    start, player, loaded: () => first, all: later, remove() { for (const l of L) l[0].removeEventListener(l[1], l[2], l[3]); player.silence(); player.ctx?.close?.(); sub?.el.remove() },
  }
  apply(); if (gestures && globalThis.kb?.awake) first.then(() => setTimeout(free, 300)); return voice
}
