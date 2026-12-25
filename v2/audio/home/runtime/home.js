// Everything that is heard on the home page beside Volt's voice. One line in main.js: import('/audio/home/home.js').then(m => m.connect({ home, kb }))
// kb.homeSound = { ctx, desk, fx, touch, eye, music }   music.beat(): tempo and place of the tune    fx: a bus that already carries the volume "effects", for other modules
import { Desk } from './desk.js'
import { Touch } from './touch.js'
import { EyeSound } from './eye.js'
import { MAP } from './events.js'
import { Music } from './music.js'
import { Menu } from './ui.js'
import { Wall } from './wall.js'
import { ctx } from './start.js'
class Home {
  constructor(home, kb, desk) { Object.assign(this, { home, kb, desk, fx: desk.fx, ctx: desk.ctx, timers: {} }); this.eye = new EyeSound(desk); this.dark = false; this.wall = new Wall(this) }
  // steam that nobody has told of with an event
  steam() { const h = this.home, was = h.breathe, s = this; h.breathe = function (kind, time) { const at = performance.now(); if (/puff|burst|in/.test(kind || '')) setTimeout(() => { if (Math.abs((s.air ?? -1e9) - at) > 250) s.play(kind === 'in' ? 'suck' : 'puff', { gain: kind === 'burst' ? -7 : -12 }) }, 30); return was.call(this, kind, time) } }
  clicked() { return !!this.touch.click || performance.now() - (this.touch.last_ ?? -1e9) < 60 } // the letter that was just clicked has already answered
  px(x) { try { return x == null ? undefined : this.home.wallPx?.(x, 1)?.[0] } catch { return undefined } }
  play(f, { front, ...o } = {}) { return this.desk.play(f, { ...o, semi: (o.semi || 0) + (/^(clank|creak|clap|shaken|spark|tap|rub)$/.test(f) ? 3 : 1.2) * (Math.random() - .5), out: front ? this.desk.big : this.desk.room }) }
  loop(f, o) { clearTimeout(this.timers[f]); this.desk.loop(f, o) }
  // steps, joints and drives, from the bones themselves: ../../runtime/moves.js
  async walk() { const { Moves } = await import('/audio/runtime/moves.js'), m = new Moves({ ctx: this.ctx, out: this.desk.under, robot: 'volt', gain: 3, lid: false }); await m.load(); this.moves = m }
  later(f, sec) { this.timers[f] = setTimeout(() => this.desk.loop(f, null), sec * 1000) }
  // a click on him is in front of everything else for a moment
  knocked() { this.music?.dip(); this.moves?.duck?.(-9, .3); const g = this.desk.room.gain, t = this.ctx.currentTime; g.cancelScheduledValues(t); g.setTargetAtTime(.4, t, .008); g.setTargetAtTime(1, t + .3, .12) }
  duck(sec = .4, g = -7) { this.moves?.duck?.(g, sec) }
  event(n, d = {}) { if (n === 'leave' || n === 'asleep' && !d) this.quiet(); if (/^(puff|exhale|splutter|cough|inhale|sigh|holdBreath|gasp|wakeStand|powerUp|hiccup)$/.test(n)) this.air = performance.now(); const f = MAP[n]; if (f) try { f(d, this) } catch (e) { console.warn('sound of', n, e) } }
  quiet() { this.desk.hush(.12); this.eye.stop(); this.dark = false }
  frame(dt) {
    const say = !!this.kb.voice?.talking; this.music.frame(say); this.desk.speech(say)
    const h = this.home, on = h.active && !h.broken && !document.hidden, B = h.body; if (!on || !B?.eye) { if (this.was) { this.was = false; this.desk.loop('lens', null); this.moves?.stop() } return } this.was = true
    const E = B.eye
    if (this.moves) { if (this.dark || this.kb.home.power?.state === 'off') this.moves.stop(); else { this.moves.near?.(h.cam?.z - B.root?.[1]); this.moves.frame(h.bot, dt) } }
    this.wall.frame(h.letters, dt)
    if (!this.dark && !E.dead && this.kb.home.power?.state !== 'off') this.eye.frame({ lid: [Math.max(E.lid.x[0], E.shut), E.lid.x[1]], iris: E.iris.x[0], focus: E.focus.x[0] }, dt, Math.min(1, h.near || 0))
  }
}
export function connect({ home, kb = window.kb, base = new URL('.', import.meta.url).href }) {
  const volume = () => kb.volume('effects'), desk = new Desk({ ctx, volume, base }), s = new Home(home, kb, desk) // start.js wakes the context
  s.music = new Music({ ctx, kb, base }); addEventListener('kb-volume', () => { desk.level(); s.music.level() })
  s.touch = new Touch({ ctx, home, volume, desk, front: () => s.knocked() }); kb.listeners.add((n, d) => { if (/^(fight|dojo)$/.test(d?.source)) return; s.touch.event(n, d); s.event(n, d); s.music.event(n, d) })
  s.ready = Promise.resolve(kb.ready).then(() => s.touch.ready).then(() => desk.load('ui')).then(() => Promise.all([desk.load('fx'), s.music.load()])).then(() => s.walk()).catch(e => console.warn('no sounds on the home page', e)) // the clicks come first, the rest when the page can be used
  s.menu = new Menu(s); s.steam()
  let t0 = 0; const tick = t => { const dt = Math.min(.1, (t - t0) / 1000); t0 = t; s.frame(dt); requestAnimationFrame(tick) }; requestAnimationFrame(tick)
  return kb.homeSound = s
}
