// The sound of the fights: joins the page and v2/audio/runtime. The runtime reads the state of the rules (fight2.wasm) and never writes it.
// One object for the whole visit; the files load while the player is still choosing. Levels come from Settings (prefs), nothing else is stored here.
import { ARENAS } from '../data.js'
import { guard } from '../guard.js'
const BASE = '/audio/fight/', BUS = { machines: 'effects', impacts: 'effects', ambience: 'effects', ui: 'effects', music: 'music' }
export const VOLUMES = { master: 80, music: 60, effects: 90, voice: 80 } // the sliders at these places sound as the mix was made
export class Sound {
  constructor(prefs) { this.prefs = prefs; this.audio = null; this.key = ''; this.done = ''; this.on = false; this.run = 0; this.hush = 0; this.log = null // log(e): every event and voice, for the checks
    addEventListener('kb-volume', () => this.volumes())
    // what moves in the arena is heard (v2/audio/runtime/life.js): the engine names it, and tells these three of the fight to the arena as well
    addEventListener('kb-life', e => guard(() => this.audio?.life.event(e.detail.name, e.detail)))
    // the winner's move and every beat of it (v2/audio/runtime/victory.js)
    addEventListener('kb-victory', e => guard(() => { if (this.on) this.audio?.victory.event(e.detail) }))
    // menu sounds only around a fight: pause and result
    document.addEventListener('focusin', e => { if ((this.on || this.post) && performance.now() > this.hush && e.target.closest?.('.pause [data-nav], .end [data-nav]')) this.audio?.ui('move') })
    document.addEventListener('click', e => { if ((this.on || this.post) && e.target.closest?.('.pause a, .end a')) this.audio?.ui('confirm') }, true) }
  load() {
    return this.loading ??= (async () => {
      const [{ GameAudio }, content] = await Promise.all([import('/audio/runtime/index.js'), fetch(BASE + 'content.json').then(r => { if (!r.ok) throw Error('sound ' + r.status); return r.json() })])
      const up = d => -40 * Math.log10(d / 100), m = content.mix; m.master.gain += up(VOLUMES.master); for (const [b, k] of Object.entries(BUS)) m.buses[b].gain += up(VOLUMES[k])
      const a = new GameAudio({ base: BASE, content, log: e => this.log?.(e) }); this.audio = a; this.volumes(); await a.init(); const free = () => navigator.userActivation?.hasBeenActive || window.kb?.awake; if (free()) a.unlock(); else addEventListener('kb-awake', () => a.unlock(), { once: true }) // files later than the first click: no need to wait for the next one
      window.kb?.listeners.add((n, d) => { if (d?.source === 'fight' && ['ko', 'slam', 'winner'].includes(n)) a.life.event(n, { strength: d.strength }); if (n === 'pause' && this.on) a.ui(d.on ? 'pause' : 'resume') })
      return a })().catch(e => { this.loading = null; this.audio = null; throw e })
  }
  volumes() { const a = this.audio, p = this.prefs; if (!a) return; a.setMuted(!!p.muted); a.setVolume('master', p.master / 100); for (const [b, k] of Object.entries(BUS)) a.setVolume(b, p[k] / 100); this.post?.moves?.level((p.effects / 100) ** 2) }
  // an arena without a mix of its own borrows one (data.js: sound); it gets its own as soon as content.json has it
  arena(id) { const c = this.audio.content.arenas; return c[id] ? id : c[ARENAS.find(a => a.id === id)?.sound] ? ARENAS.find(a => a.id === id).sound : 'neon_heights' }
  want({ p1, p2, arena }) {
    const key = [p1.id, p2.id, arena].join(); if (key === this.key) return this.ready; this.key = key
    return this.ready = this.load().then(a => key === this.key && a.prepare({ fighters: [p1.id, p2.id], arena: this.arena(arena) })).then(() => { if (key === this.key) this.done = key }).catch(e => { console.warn('sound:', e.message); if (key === this.key) this.key = '' }) // a fight without sound is still a fight
  }
  begin(cast, state) { // state: the live words of fight2.wasm
    this.unpost(); const run = ++this.run; this.on = true; this.calm(); const p = this.want(cast), key = this.key, now = resume => { this.audio.begin(state, { resume, ...(ARENAS.find(a => a.id === cast.arena)?.lights ? { music: '' } : {}) }); // Overdrive plays its own track, the clock of its lamps (host.js)
      if (this.held) this.audio.pause(true) }
    if (this.done === key && this.audio) { this.held = false; return now(false) }
    p.then(() => { if (run === this.run && this.on && this.done === key) now(true) }) // came too late for the start: joins in
  }
  tick(state) { if (this.on) this.audio?.tick(state) }
  frame(dt, aspect, held, engine) { const a = this.audio; if (!a?.mixer) return; if (this.post) this.pose(dt); if (this.on && held !== this.held) { this.held = held; a.pause(held) } const e = this.on && engine?.m && !engine.dead; a.frame({ dt, aspect, ...(e ? { ...engine.audio(), life: engine.m._kb_life_time?.() } : {}) }) }
  calm() { this.hush = performance.now() + 300 } // the page moves the focus itself: no click for that
  // A result opened by its address: nobody has fought here. The arena is there, its ending plays, and the winner is heard while he strikes his pose. Where the browser wants a press first, that press
  // starts everything. cast: as for a fight. result: win, lose, draw. who: { id }, bot: () => his body on the page, again: strikes the pose once more, because the first time nobody could hear it
  poster(cast, result, { who, bot, again }) {
    const key = [cast.p1.id, cast.p2.id, cast.arena, result].join(); if (this.post?.key === key) return; this.stop(); this.calm(); const post = this.post = { key, who, bot, again }
    this.want(cast).then(() => { if (this.post !== post || !this.audio) return; post.ready = true; this.audio.scenery(result, ...(ARENAS.find(a => a.id === cast.arena)?.lights ? [''] : [])) })
  }
  pose(dt) { const a = this.audio, p = this.post; if (!p.ready || !a.live) return; if (p.moves) return p.moves.ready && p.moves.frame(p.bot(), dt)
    p.moves = { level() {}, stop() {} }; import('/audio/runtime/moves.js').then(async ({ Moves }) => { const m = new Moves({ ctx: a.ctx, out: a.mixer.world, robot: p.who, floor: a.arena.floor, gain: 6, data: a.content }); await m.load(); if (this.post !== p) return; p.moves = m; this.volumes(); p.again?.() }).catch(e => console.warn('sound:', e.message)) }
  unpost() { if (!this.post) return false; this.post.moves?.stop(); this.post = null; return true }
  stop() { this.run++; if (!this.unpost() && !this.on) return; this.on = this.held = false; const a = this.audio; if (!a) return; a.end(); a.play(''); a.pause(false) }
  release() { this.stop(); this.key = this.done = ''; this.audio?.bank?.retain(['ui', 'core']) } // the robots' and arenas' files go, the common ones stay
  // For the robots' voices in fights (v2/audio/voice brings its own player): the music and the machines make room while somebody speaks
  speaking(on) { const a = this.audio, b = a?.mixer?.buses; if (b) for (const [d, db] of [[b.music.duck, -13], [b.machines.duck, -11], [b.ambience.duck, -8], [b.impacts.duck, -6]]) on ? d.add(a.ctx.currentTime, db, { attack: .05, release: .4, key: 'voice' }) : d.drop(a.ctx.currentTime, 'voice', .4) }
}
