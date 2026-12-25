// Knockbots 2 audio. The page calls it; the engine and the rules (fight2.wasm) do not know it.
//   const audio = new GameAudio({ base: '/audio/' }); await audio.init()
//   await audio.prepare({ fighters: ['volt', 'ronin'], arena: 'ironworks' })
//   audio.begin(state)                 after every reset of the rules: all 87 words
//   audio.tick(state)                  after every confirmed step
//   audio.frame({ ... })               once per picture, after the ticks
import { Life } from './life.js'
import { RATE, clamp, random } from './core.js'
import { arenaOf, expand, resolve, robotOf } from './content.js'
import { Bank } from './bank.js'
import { Director } from './director.js'
import { Layers } from './layers.js'
import { Motion } from './motion.js'
import { Mixer } from './mixer.js'
import { Music } from './music.js'
import { Space, framing } from './space.js'
import { Victory } from './victory.js'
import { Voices } from './voices.js'
export { Director, framing }
const LEAD = 0.004          // all layers of an event start together, just ahead of the render thread
const STALE = 4             // ticks; older ones in a burst (online catch-up) make no sound

export class GameAudio {
  // context: an OfflineAudioContext for the test bench. log: gets every event, voice and mix state.
  constructor({ base = './', content, context, seed, worklet = true, meter = 0, onmeter, log, fetch: get } = {}) {
    Object.assign(this, { base, context, worklet, meter, onmeter, log, get }); this.content = content
    this.rng = random(seed ?? (Math.random() * 2 ** 32) >>> 0); this.offline = !!context; this.status = 'loading'
    this.prefs = { muted: false, mono: false, volumes: {} }; this.queue = []; this.paused = this.hidden = false; this.scene = null; this.rebuilt = 0
    this.keep = []; this.life = new Life((...a) => this.world(...a)); this.victory = new Victory((...a) => this.won(...a))
  }
  async init() {
    this.content ??= await (await (this.get ?? fetch)(this.base + 'content.json')).json()
    expand(this.content); this.bank = new Bank(this.base, this.content, { fetch: this.get, rate: this.context?.sampleRate ?? RATE })
    this.director = new Director({ timing: this.content.mix.timing }); this.space = new Space(this.content.mix.space); this.space.mono = this.prefs.mono
    await this.bank.probe(); await this.bank.load('ui'); this.status = 'ready'
    if (this.context) await this.build(this.context)
    else this.listen()
    return this
  }
  // Everything the fight needs. Resolves when it can start with all its sounds; the fight need not wait.
  async prepare({ fighters, arena, keep = [] }) {
    const set = ['ui', 'core', ...fighters.map((f) => 'robot-' + f), 'arena-' + arena]; this.keep = [...set, 'late-' + arena, ...fighters.map((f) => 'victory-' + f), ...keep]
    this.names = fighters; this.arenaName = arena; this.bank.retain(this.keep)
    this.robots = fighters.map((f) => robotOf(this.content, f)); this.arena = arenaOf(this.content, arena); this.victory.set(this.robots); if (this.life.name !== arena) this.life.set(arena, this.arena.life)
    await Promise.all([...new Set(set)].map((p) => this.bank.load(p)))
    this.bank.load('late-' + arena).catch(() => {})             // what is heard now and then (`late` in the arena's loops): the fight does not wait for it
    if (this.scene === 'fight') this.stage()
  }
  // What a robot does when it has won: definitions and clips of their own (content.later), so they cost nothing before the first fight.
  async later(f) {
    const c = this.content, file = c.later?.[f]; if (file) { delete c.later[f]; try { const x = JSON.parse(new TextDecoder().decode(await this.bank.fetchBytes(file))); for (const k of ['sounds', 'clips', 'packs']) Object.assign(c[k], x[k]); c.robots[f].victory = x.victory } catch (e) { c.later[f] = file; throw e } }
    for (const r of this.robots) if (r.name === f) r.victory = c.robots[f].victory
    this.victory.set(this.robots); await this.bank.load('victory-' + f)
  }
  preload(names) { this.keep.push(...names); return names.reduce((p, n) => p.then(() => this.bank.load(n)), Promise.resolve()) }

  // ---------------------------------------------------------------- context
  // Browsers start audio only inside a gesture. The context is made there, not before.
  listen() {
    const go = () => this.unlock(); for (const e of ['pointerdown', 'pointerup', 'touchend', 'keydown']) addEventListener(e, go, { capture: true, passive: true })
    document.addEventListener('visibilitychange', () => this.hide(document.hidden)); addEventListener('pagehide', () => this.hide(true)); addEventListener('pageshow', () => this.hide(document.hidden))
    navigator.mediaDevices?.addEventListener?.('devicechange', () => { this.checkSoon = performance.now() + 700 })
  }
  async unlock() {
    if (this.status === 'loading' || this.hidden) return
    if (!this.ctx && !this.building) { try { if (navigator.audioSession) navigator.audioSession.type = 'ambient' } catch {} await this.build(this.make()) }
    if (this.ctx && this.ctx.state !== 'running' && this.ctx.state !== 'closed') await this.ctx.resume().catch(() => {})
  }
  make() { const C = globalThis.AudioContext ?? globalThis.webkitAudioContext; try { return new C({ latencyHint: 'interactive', sampleRate: RATE }) } catch { return new C({ latencyHint: 'interactive' }) } }
  async build(ctx) {
    this.building = true; if (!this.offline) ctx.resume().catch(() => {})             // still inside the gesture
    let ok = false; if (this.worklet && ctx.audioWorklet) try { const file = ctx.audioWorklet.addModule(new URL('limiter.js', import.meta.url)); await (this.offline ? file : Promise.race([file, new Promise((_, no) => setTimeout(no, 1500))])); ok = true } catch {}      // slow or refused: compressor instead
    this.ctx = ctx; this.building = false; ctx.onerror = () => this.rebuild()
    this.mixer = new Mixer(ctx, this.content.mix, { worklet: ok, volumes: this.prefs.volumes, meter: this.meter, onmeter: this.onmeter }); this.mixer.mute(this.prefs.muted)
    const parts = { content: this.content, bank: this.bank, mixer: this.mixer, space: this.space, rng: this.rng, limits: this.content.mix.voices, log: this.log && ((e) => this.log(e)) }
    this.voices = new Voices(parts); this.layers = new Layers({ ...parts, voices: this.voices, life: this.life, victory: this.victory }); this.music = new Music(parts); this.roomFor = null; this.clock = { at: ctx.currentTime, since: performance.now() }
    if (this.scene) this.stage()
    if (this.track) this.music.play(this.track)
  }
  // Output device gone or context stuck: a new context, same buffers, loops start again.
  async rebuild() { const now = performance.now(); if (this.offline || this.building || now - (this.lastBuild ?? -1e9) < 5000) return; this.lastBuild = now; this.rebuilt++; const old = this.ctx; this.ctx = null; this.mixer?.close(); old?.close?.().catch(() => {}); await this.build(this.make()) }
  hide(on) { this.hidden = on; if (!this.ctx) return; this.queue.length = 0; on ? this.ctx.suspend().catch(() => {}) : this.ctx.resume().catch(() => {}) }
  get live() { return !!this.ctx && !this.hidden && (this.offline || this.ctx.state === 'running') }
  watch(now) {
    const { clock, ctx } = this, t = ctx.currentTime
    if (t !== clock.at || ctx.state !== 'running') { clock.at = t; clock.since = now } else if (now - clock.since > 1500) { clock.since = now; this.rebuild() }
    if (this.checkSoon && now > this.checkSoon) { this.checkSoon = 0; if (ctx.state !== 'running') ctx.resume().catch(() => {}) }
  }

  // ------------------------------------------------------------------ fight
  stage() {
    if (!this.ctx) return
    if (this.scene === 'fight') { this.layers.set(0, this.robots[0].loops); this.layers.set(1, this.robots[1].loops) } this.layers.set('arena', this.arena.loops)
    const r = this.arena.reverb; if (this.roomFor !== this.arenaName && (!r?.ir || this.bank.clip(r.ir))) { this.roomFor = this.arenaName; this.mixer.room(r, r?.ir && this.bank.clip(r.ir).buffer) }
  }
  begin(state, { resume = false, local = 0, music = this.arena?.music } = {}) {
    this.scene = 'fight'; this.queue.length = 0; this.bodies = [new Motion(), new Motion()]; this.moved = null; this.victory.reset(); this.extra = 3; this.director.begin(state, { robots: this.robots, floor: this.arena.floor, local, resume })
    if (this.ctx) { const t = this.ctx.currentTime; this.voices.stopWhere((v) => v.bus !== 'ui', t, 0.1); for (const s of ['ko', 'hitstop', 'pause', 'victory']) this.mixer.state(s, false) }
    this.pause(false); this.stage(); if (music) this.play(music)
  }
  // The page of a result that was opened by its address: nobody has fought here. The arena is there, its ending runs into the calm layer.
  scenery(result = 'win', music = this.arena?.music) { this.scene = 'scenery'; this.queue.length = 0; this.pause(false); this.stage(); if (music) this.play(this.content.music?.[music]?.result?.[result] ?? music) }
  // Back to the menu: machines off, the arena may stay.
  end({ music } = {}) { this.scene = null; this.director.live = false; this.victory.reset(); if (this.ctx) { this.layers.clear(0); this.layers.clear(1); this.layers.clear('arena'); for (const s of ['ko', 'hitstop', 'victory']) this.mixer.state(s, false); this.voices.stopWhere((v) => v.bus !== 'ui' && v.bus !== 'music', this.ctx.currentTime, 0.2) } if (music) this.play(music) }
  tick(state) { const d = this.director; if (!d.live) return; d.tick(state); this.collect() }
  collect() { const d = this.director; if (d.events.length) { if (this.live && !this.paused) this.queue.push(...d.events); d.events.length = 0 } }
  // Something the physics or the animation knows better than the state, see Director.report.
  contact(c) { if (this.director.live) { this.director.report(c); this.collect() } }
  // The bodies of the picture just drawn (engine.js, kb_moves): per side 8 sums of radians turned, then height, x, z of both soles. -> joint speeds for the drives, and what is heard of it as events
  bodyWork(o, dt, frozen) {
    const was = this.moved; if (frozen) return this.bodies.map((b) => b.speed); this.moved = o; if (!was) return
    return this.bodies.map((b, i) => { const k = 14 * i, a = Array.from({ length: 8 }, (_, j) => Math.max(0, o[k + j] - was[k + j])); const won = this.victory.on && this.victory.run.side === i && !!this.victory.defs[i]?.on; for (const e of b.frame(dt, { turned: a, feet: [[...o.slice(k + 8, k + 11)], [...o.slice(k + 11, k + 14)]] })) if (!won || e.group === 'lid') this.director.move(i, e); return b.speed })
  }
  // camera { eye, target, fovy }, aspect, dt (s), frozen, slowmo, joints: all optional
  // life: the clock of the arena's own movements in seconds
  frame({ camera, aspect = 16 / 9, dt = 1 / 60, frozen, slowmo = 1, joints, life, moves } = {}) {
    if (moves && this.director.live && this.bodies && !this.paused) joints = this.bodyWork(moves, dt, frozen) ?? joints
    this.moment = this.ctx && this.live && !this.paused && this.scene === 'fight' && this.director.live ? this.ctx.currentTime + LEAD : 0; if (!this.moment) this.life.frame(life)          // keeps count without sound
    const d = this.director; if (d.live) this.collect()
    if (d.live && this.extra > 0 && !this.paused && (this.extra -= dt) <= 0) for (const f of new Set(this.names)) this.later(f).catch((e) => console.warn('sound:', e.message))      // three seconds into the fight: not part of what the player waits for
    if (!this.ctx) return void (this.queue.length = 0)
    if (!this.offline) this.watch(performance.now())
    if (!this.live) return void (this.queue.length = 0)
    const now = this.ctx.currentTime, t = now + LEAD, fight = this.scene === 'fight' && d.live
    if (fight) {
      const g = d.g; frozen ??= g[1] > 0 && !g[2]; d.params(dt, { joints, slowmo, frozen, distance: Math.abs(g[8] - g[27]) }); this.space.set(camera ?? framing(g, aspect), aspect)
      if (!this.paused) {
        this.mixer.state('hitstop', !!frozen, t); this.mixer.state('ko', !!g[2] && g[0] > 0 && g[13] < (this.content.mix.timing?.koHold ?? 46), t); this.mixer.state('result', !!g[2] && g[13] >= 25, t)
        for (const e of this.queue) this.happen(e, t)
        this.life.frame(life); Object.assign(d.world, this.life.params()); this.victory.frame(dt); this.mixer.state('victory', this.victory.on, t)            // after the hits: they have the first claim on voices
        this.voices.frame(t, d.sides); this.layers.frame(t, dt, d.sides, d.world)
      }
    } else { this.voices.sweep(t); if (this.scene === 'scenery' && !this.paused) { this.mixer.state('result', true, t); this.layers.frame(t, dt, [], { time: 1, fight: 0, ...this.life.params() }) } }
    this.queue.length = 0; this.music.frame(t, d.world); this.mixer.sweep(t)
  }
  // One sound of the arena's life.
  world(c, e, id, wait) {
    if (!this.moment) return; const t = this.moment + wait, [x, y, z] = Array.isArray(c.at) ? c.at : e.at ?? [0, 2, -8]
    this.log?.({ type: 'life', t, event: id, after: c.after ?? 0 }); this.voices.play(c.play, { name: 'life.' + id, side: -1, tick: this.director.count, x, y, z, params: { energy: c.energy ?? 0.5 }, tags: {} }, t, {}, this.director.world)
  }
  // One sound of the winner. "step" is a step like any other, with the floor of the arena.
  won(c, side, id, energy) {
    if (!this.moment) return; const t = this.moment, s = this.director.sides[side], tags = { robot: this.names[side], other: this.names[1 - side], foot: this.director.material(side, 'foot'), limp: 'no' }, e = { name: 'victory.' + id, side, tick: this.director.count, x: s.x ?? 0, y: c.play === 'step' ? 0 : 1.2, params: { energy }, tags }
    this.log?.({ type: 'victory', t, beat: id, side, play: c.play }); for (const p of c.play === 'step' ? resolve(this.content, 'step', tags, this.arenaName) : [c.play]) this.voices.play(p, e, t, s, this.director.world)
  }
  happen(e, t) {
    if (this.director.count - e.tick > STALE) return this.log?.({ type: 'late', t, event: e.name, tick: e.tick })
    this.log?.({ type: 'event', t, event: e.name, side: e.side, tick: e.tick, contact: e.contact, x: e.x, y: e.y, params: e.params, tags: e.tags })
    const end = e.name.startsWith('result.') && this.content.music?.[this.track]?.result?.[e.name.slice(7)]; if (end) this.play(end)      // ending, then the calm layer
    for (const id of resolve(this.content, e.name, e.tags, this.arenaName)) this.voices.play(id, e, t + (e.params.delay ?? 0), this.director.sides[Math.max(0, e.side)], this.director.world)
    if (/^(hit|block|parry|clash|break|slam|ko$)/.test(e.name)) this.music.carve(t, e.name.startsWith('block') ? -3 : -4.5)      // 1 to 6 kHz belongs to the impact; after the sounds, so that their ducking counts
  }

  // ------------------------------------------------------------ page and menu
  ui(name = 'move', params = {}) { if (!this.live) return; const e = { name: 'ui.' + name, side: -1, tick: 0, x: 0, y: 1, params: { energy: 0.5, ...params }, tags: params.tags || {} }; for (const id of resolve(this.content, e.name, e.tags, this.arenaName)) this.voices.play(id, e, this.ctx.currentTime + LEAD) }
  play(track) { this.track = track; this.music?.play(track) }
  pause(on) {
    if (on === this.paused) return; this.paused = on; this.queue.length = 0; if (!this.ctx) return
    this.mixer.state('pause', on); this.mixer.gate(!on, on ? 0.02 : 0.05); const t = this.ctx.currentTime
    if (on) { this.voices.stopWhere((v) => v.bus !== 'ui' && v.bus !== 'music', t, 0.08); for (const l of this.layers.list) this.layers.halt(l, t, 0.08) }     // they start again on the next frame
  }
  setVolume(bus, v) { this.prefs.volumes[bus] = clamp(v); this.mixer?.setVolume(bus, v) }
  setMuted(on) { this.prefs.muted = on; this.mixer?.mute(on) }
  setMono(on) { this.prefs.mono = on; if (this.space) this.space.mono = on }
  stats() { const { ctx, bank, voices, layers } = this; return { status: this.status, state: ctx?.state, codec: bank?.codec, decoderLead: bank?.lead, limiter: this.mixer?.limiter, rate: ctx?.sampleRate, latencyMs: ctx && 1000 * ((ctx.baseLatency || 0) + (ctx.outputLatency || 0)), voices: voices?.list.length, loops: layers?.list.filter((l) => l.out).length, ...voices?.stats, starved: layers?.starved, musicLate: this.music?.late, downloadedKB: Math.round((bank?.bytes || 0) / 1024), memoryMB: +((bank?.memory() || 0) / 1048576).toFixed(1), packs: bank && [...bank.packs.keys()], rebuilt: this.rebuilt } }
}
