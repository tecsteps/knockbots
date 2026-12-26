// His character: what he looks at, which move comes next, how he takes a shove, and what it takes until he comes to the glass.
// Only decisions and timing. The body (body.js) knows how to move, the world (view.js) knows where things are.
import { repair, straighten, damaged, lesson } from './repair.js'
import { clamp, mix, smooth, add, sub, mul, len, unit, noise } from './math.js'
import { SHOW, PUZZLED, WARN, ANNOYED, OUTBURST, SULK, RARE, QUIET, parry, doubleTake } from './bits.js'
import { OPEN, LOOSE, FLAT, CLAW } from './body.js'
import { confront } from './duel.js'
import { Wary, triumph, PART } from './wary.js'
import { flee } from './flee.js'
import { colour } from './colour.js'
import { walk } from './walk.js'
import { whistle, innocence, lightsOut } from './finale.js'
import { fling, ashamed, wants, canThrow } from './throw.js'
import { enrol, isNew, along } from './more.js'

enrol(SHOW, PUZZLED, ANNOYED) // the ten newer scenes (more.js, more2.js) join the pools
const HURT = { head: 17, chest: 12, belly: 14, shoulder: 11, arm: 8, leg: 9 }
// the first answer depends on where it was: after a knee he does something else than after a shoulder
const FIRST = { leg: ['inspect', 'tilt'], shoulder: ['whoWasIt', 'inspect'] }
export const LEVELS = [['puzzled', 0], ['warning', 30], ['annoyed', 62], ['outburst', 96], ['confront', 150]]
const BURST = { ...OUTBURST, *colour() { yield* colour.call(this) } }, ALL = () => ({ ...SHOW, ...PUZZLED, ...WARN, ...ANNOYED, ...BURST, ...RARE, ...QUIET })

// how often this visitor has seen what
class Seen {
  constructor() { try { this.n = JSON.parse(localStorage.getItem('knockbots2.seen')) || {} } catch { this.n = {} } if (this.n.confront == null && this.n.tantrum) this.n.confront = Math.max(...Object.values(this.n)) /* who has been here before has seen him at the glass often enough */ }
  of(k) { return this.n[k] || 0 }
  add(k, d = 1) { this.n[k] = Math.max(0, this.of(k) + d); try { localStorage.setItem('knockbots2.seen', JSON.stringify(this.n)) } catch { /* no storage: it counts for this visit */ } }
}
export class Brain {
  constructor(body, rand, { emit, world }) {
    this.b = body; this.r = rand; this.w = world; this.emit = emit; this.t = 0; this.anger = 0; this.calmT = 0; this.seen = new Seen(); this.last = {}; this.script = null; this.wait = 0; this.lock = 0; this.idleFor = 2.2; this.cues = []; this.focus = null; this.att = { what: 'pointer', until: 0 }; this.pokes = []; this.sulking = false; this.spiral = 0; this.close = null; this.now = ''; this.answer = null
    this.stance = 'poster'; this.keen = false; this.wary = new Wary(this); this.nerve = 0; this.score = { user: 0, volt: 0, none: 0 }; this.visits = 0; this.hiding = null; this.mess = null; this.innocent = false; this.input = 0; this.said = 0; this.born()
  }
  // every visit he has got up on a different foot
  born(name) { const r = this.r, T = this.temper = { brave: r.in(.1, .45), jumpy: r.in(.1, .45), vain: r.in(.1, .45), sleepy: r.in(.1, .45) }; T.name = name in T ? name : r.pick(['brave', 'jumpy', 'vain', 'sleepy']); T[T.name] = r.in(.8, 1); this.scale = r.in(.88, 1.12) * (1 - .10 * T.brave + .10 * T.sleepy); this.fuse = Math.round(r.in(22, 28)); this.taps = 0; this.pace = r.in(.95, 1.05) * (1 - .06 * T.sleepy + .04 * T.jumpy) }
  get top() { return LEVELS[4][1] * this.scale }
  // ---------- scripts are generators: they yield seconds, or a test that has to become true
  run(gen, { lock = 0, name = '' } = {}) { const key = this.drawn, C = this.b.clip; this.stop(); if (!/^(parry|dodge|guard)/.test(name)) { if (C) this.b.inert(.42); this.b.cut() } this.script = gen; this.lock = lock; this.now = name; this.began = this.t; this.nowKey = key === name ? key : null; this.drawn = null; this.wait = 0; this.answer = along(this, name); this.emit('bit', { name }); this.next() }
  stop() { if (this.script) { const s = this.script, n = this.now; this.script = null; this.answer = null; if (this.nowKey && this.t - this.began < 2.2) this.seen.add(this.nowKey, -1); this.nowKey = null; /* cut off before anybody could see it */ s.return?.(); if (n) this.emit('bitEnd', { name: n, interrupted: true }) } this.cues.length = 0; this.focus = null; this.fists = null; this.spiral = 0; this.b.auto = true; this.b.release(.25); if (this.b.clip) this.b.stop(.28); const e = this.b.eye.goal; e.lid = [.12, .05, 0]; e.iris = .5; e.heat = 0; e.focus = 0; this.b.eye.stare = false; this.b.eye.flare = 0; this.b.look.w = 1; this.b.look.tilt = 0; this.b.look.hz = this.b.look.quick = null; this.b.life = 1; this.b.tempo = 1; this.lock = 0; this.knee = null; const P = this.w.letters?.l.find(l => l.mode === 'press'); if (P) this.w.letters.let(P.i); this.now = ''; this.w.shadow?.(null) }
  next() { if (!this.script) return; const me = this.script; let q; try { q = me.next() } catch (e) { return this.oops(e) } const { value, done } = q; if (this.script !== me) return; if (done) { this.script = null; this.answer = null; this.lock = 0; const n = this.now; this.now = ''; this.focus = null; this.finished(n) } else { this.wait = value ?? 0; this.since = this.t } }
  // no two performances alike: tempo and size of a bit vary a little, unless it has to be exact
  *play(keys, o = {}) {
    const exact = o.rate != null, rate = o.rate ?? this.pace * this.r.in(.95, 1.06), a = this.r.in(.91, 1.10), big = keys.some(k => Math.abs(k.head?.[0] || 0) > 90); if (!exact && !big) keys = keys.map(k => { const q = { ...k }; for (const c of ['chest', 'head']) if (q[c]) q[c] = q[c].map(v => v * a); if (q.tilt) q.tilt *= a; return q })
    const k = this.b.play(keys, { ...o, rate }); for (const [t, f] of o.on || []) this.cue(t / rate, f); this.rest(keys, rate); yield () => this.b.track !== k || k.rel >= 0 || k.t >= (o.until ?? 1e9) }
  // a hand that comes to rest on him is heard: the fist on the hip, the hand at the helmet or over the lens. Two at once are one sound
  rest(keys, rate) { const on = h => h[0] === 'p' ? 'hip' : h[0] === 'h' && Math.abs(h[2]) < .27 && h[3] < .3 ? 'helmet' : null; let was = this.fists, at = -1; for (const { t, hL, hR } of keys) { const now = [hL, hR].map((h, i) => h ? on(h) : was?.[i]), new_ = now.find((v, i) => v && v !== was?.[i]); if (new_ && t - at > .15) this.cue((at = t) / rate, () => this.emit('tap', { name: new_, strength: .3 })); was = now } this.fists = was }
  *clip(name, o = {}) { this.b.start(name, o); for (const [t, f] of o.on || []) this.cue(t / 30 / (o.speed ?? 1), f); yield () => !this.b.clip || this.b.clip.done || this.b.clip.f >= (o.until ?? 1e9) }
  *listen(max) { if (!this.w.speaking?.()) return; const end = this.t + max; yield () => !this.w.speaking() || this.t > end; yield .25 } // lets him finish his sentence
  *stand(name, yaw, time) { this.b.take(name, yaw); yield time ?? (() => this.settled) }
  soon(max) { const t = this.t; return () => this.settled || this.t - t > max } // settled, but somebody who keeps shoving him cannot hold him up for ever
  get settled() { const b = this.b; return !b.feet.L.step && !b.feet.R.step && b.queue <= 0 && Math.abs(b.s.root.x[2] - b.root[2]) < 7 && Math.hypot(b.s.root.x[0] - b.root[0], b.s.root.x[1] - b.root[1]) < .05 && 'LR'.split('').every(s => { const [x, z] = b.stand(s); return Math.hypot(b.feet[s].x - x, b.feet[s].z - z) < .06 }) }
  // longer ways he walks, he does not glide
  *goto(x, z, gait = 'easy') { const R = this.b.root; if (Math.hypot(x - R[0], z - R[1]) > .46) yield* walk(this, [x, z], { gait }); else { R[0] = x; R[1] = z } }
  // his voice has to start before some movements are there: what a cue is going to emit is announced (soon {event, name, in})
  cue(t, f) { this.cues.push({ t, f }); if (t > 0) for (const [, event, d = ''] of String(f).matchAll(/emit\(\s*['"](\w+)['"](?:\s*,\s*\{([^{}]*))?/g)) this.emit('soon', { event, name: /\b(?:name|what):\s*['"](\w+)/.exec(d)?.[1], in: t }) }
  // shuffle bag: everything comes once before anything comes twice, and never the same twice in a row
  // luck with a memory, also from one visit to the next: what has been seen becomes less likely, what has never been seen comes first
  draw(bag, list, bias = {}) { const key = (x, i) => typeof x === 'string' ? x : bag + '#' + i, K = list.map(key), n = K.map(k => this.seen.of(k)), low = Math.min(...n), last = this.last[bag], many = new Set(K).size > 1
    const w = K.map((k, i) => many && k === last ? 0 : (bias[k] ?? 1) / (1 + (n[i] - low)) ** 5); let x = this.r() * w.reduce((a, b) => a + b, 0), i = 0; while (i < w.length - 1 && (x -= w[i]) >= 0) i++; while (!w[i]) i = (i + w.length - 1) % w.length
    this.last[bag] = K[i]; this.seen.add(K[i]); this.drawn = K[i]; return list[i] }
  // ---------- coming and going
  names() { return [...Object.keys(ALL()), 'sulk', 'lesson', 'straighten', 'whistle', 'innocent', 'throw', 'doubleTake', 'triumph', 'flee:edge', 'flee:letters', 'dodge:head', 'dodge:above', 'dodge:body', 'dodge:arm_L', 'dodge:arm_R', 'dodge:leg_L', 'dodge:leg_R', 'parry:head', 'parry:leg', 'parry:chest', ...['breath', 'flinch', 'wipe', 'shakeOff', 'shutter', 'dodge', 'rap', 'lean', 'butt', 'counter', 'bluff', 'punch', 'blinks', 'beaten', 'wins', 'enough'].map(n => 'duel:' + n), 'part:head', 'part:chest', 'part:belly', 'part:shoulder_L', 'part:shoulder_R', 'part:arm_L', 'part:arm_R', 'part:leg_L', 'part:leg_R'] }
  // a gag that goes wrong must never take the menu with it: say so, forget the gag, stand in the poster
  oops(e) { console.error('home screen gag "' + (this.now || '?') + '":', e); const b = this.b; this.script = null; try { this.stop() } catch { /* it was broken anyway */ } this.now = ''; this.lock = 0; this.cues.length = 0; this.close = null; this.hiding = null; this.mess = null; this.idleFor = 4; b.track = null; b.clip = null; b.auto = true; b.carry = null; b.take(this.stance); b.root[0] = b.home[0]; b.root[1] = b.home[1]; this.w.nearTo = 0; try { if (this.w.prop) { this.w.prop.clear(); this.w.prop = null } this.w.tint?.(null); this.w.front?.(false) } catch { this.w.prop = null } }
  begin() { try { this.start() } catch (e) { this.oops(e) } }
  start() {
    const b = this.b; b.yaw = b.base.yaw; b.root = [b.home[0], b.home[1], b.base.yaw]; b.reset(); this.input = this.t; this.said = 0; this.idleFor = this.r.in(1.6, 3.2) * (1 + .5 * this.temper.sleepy)
    const T = this.w.test || {}; if (T.temper) this.born(T.temper); if (T.move || T.mood) { this.idleFor = 1e9; this.held = true; return this.cue(.4, () => this.perform(T.move, T.mood)) }
    // now and then somebody finds him late for work, or asleep
    if (!this.w.calm() && !this.greeted && this.r() < .11) { const n = this.draw('rare', ['asleep', 'late'], { asleep: .6 + this.temper.sleepy }); this.run(RARE[n].call(this), { name: n }) } this.greeted = true
  }
  perform(move, mood) {
    if (mood) { const l = LEVELS.find(l => l[0] === mood || l[0][0] === mood); if (l) { this.anger = l[1] * this.scale + 6; return this.react(true) } move = mood }
    if (!move) return; if (isNew(move) && this.w.calm()) return; const [name, kind] = move.split(':'), all = ALL(), say = (g, lock = 0) => this.run(g, { name, lock })
    if (name === 'lesson') return say(lesson.call(this)); if (name === 'straighten') { this.w.letters?.crook(1, 6); return say(straighten.call(this)) } if (name === 'sulk') return say(SULK.call(this)); if (name === 'whistle') return say(whistle.call(this)); if (name === 'innocent') { this.innocent = true; return say(innocence.call(this)) } if (name === 'doubleTake') return say(doubleTake.call(this)); if (name === 'triumph') return say(triumph.call(this))
    if (name === 'flee') return say(flee.call(this, kind), 1); if (name === 'breath') return this.run(confront.call(this, 'breath'), { name: 'confront', lock: 2 }); if (name === 'shatter' && this.w.calm()) return this.run(lightsOut.call(this), { name: 'lightsOut', lock: 2 }); if (name === 'shatter') return this.run(confront.call(this, 'shatter'), { name: 'confront', lock: 2 })
    if (name === 'throw') return this.run(fling.call(this, kind), { name: 'throw', lock: 2 }); if (name === 'colour') return say(colour.call(this, kind), 1)
    if (name === 'dodge') { // teaches him the part and lets a finger creep up to it, for checks
      const g = !kind ? 'leg_L' : /^(leg|arm)$/.test(kind) ? kind + '_L' : kind, W = this.wary; W.m[g] = { n: 3, known: true, trust: -9, t: this.t }; const m = this.w.mouse, p = this.w.homeOf(g); Object.assign(m, { x: p[0], y: p[1], in: true, type: 'mouse', moved: this.t }); W.lx = p[0]; W.ly = p[1]; W.until = this.t + 3.2; return } // stays for three seconds, then goes away
    if (name === 'parry') return this.run(parry.call(this, kind || 'head', { p: [this.b.root[0] - .1, 1, .3] }, [0, 0, -1]), { name: 'parry' })
    if (all[name]) return say(all[name].call(this, kind), BURST[name] ? 1 : 0); if (name === 'duel') this.run(confront.call(this, kind), { name: 'confront', lock: 2 }) }
  end() { this.stop(); this.cues.length = 0; this.b.track = null; this.b.clip = null; this.anger = 0; this.close = null; this.b.take('poster'); this.b.shift = [0, 0]; this.sulking = false; this.wary.forget(); this.nerve = 0; this.hiding = null; this.w.front?.(false) }
  // after the big bang: the same home, a new life
  reborn() { const P = this.w.prop?.thrown ? this.w.prop : null; this.end(); this.innocent = true; const h = this.held, g = this.greeted; this.greeted = true; const T = this.w.test; this.w.test = {}; this.begin(); this.w.test = T; this.held = h; this.greeted = g; this.emit('restart', { strength: .5 }); this.run(P ? ashamed.call(this, P.i) : whistle.call(this, true), P ? { name: 'throw', lock: 2 } : { name: 'whistle' }) }
  finished(n) {
    const b = this.b; b.release(.35); this.emit('bitEnd', { name: n }); if (Math.hypot(b.root[0] - b.home[0], b.root[1] - b.home[1]) > .46 && n !== 'back') { this.was = n; return this.run(this.homeward(), { name: 'back' }) } if (n !== 'confront') { b.root[0] = b.home[0]; b.root[1] = b.home[1] } // a small way off: he shifts back by himself, a step or two
    if (n === 'back') n = this.was; b.root[0] = b.home[0]; b.root[1] = b.home[1]
    // the loser of a duel may be proud of the winner; offended he only is when nobody has won, or after an outburst
    if ((BURST[n] && n !== 'colour' && this.r() < .4 || n === 'confront' && this.lastEnd === 'enough' && this.r() < .5) && this.t - (this.lastPoke ?? -99) > 2 && !this.w.calm() && !this.held && !this.broken) { this.emit('mood', { name: 'sulk', strength: .5 }); return this.run(SULK.call(this), { name: 'sulk' }) }
    if (b.posture !== this.stance) b.take(this.stance); if (b.clip) b.stop(.4); this.idleFor = (this.anger > 20 ? this.r.in(3, 5) : this.r.in(2.4, 6.5)) * (1 + .5 * this.temper.sleepy) }
  *homeward() { const b = this.b; this.focus = 'user'; yield* this.goto(b.home[0], b.home[1]) }
  heard(n, d) { this.emit(n, d); if (n === 'step' && d.strength > .6) this.w.letters?.jump(true, d.strength * .22, null) }
  menu(name) { this.input = this.t; this.said = 0; if (name) this.emit('menu', { name }); this.hops = [...(this.hops || []).filter(t => this.t - t < 5), this.t]; if (this.hops.length > 5) { this.hops = []; this.emit('menuDither', {}) } if (this.close || this.lock > 1) return; this.glance = { until: this.t + this.r.in(.5, .9), from: this.t + this.r.in(.08, .2) } }
  leaveMe() { if (this.now === 'throw' && this.w.prop && !this.w.prop.thrown) { this.w.unthrow(); return true } if (this.now !== 'confront') return false; if (this.close) { if (this.close.done) return false; this.close.leave = true } else this.shoo = true; return true }
  // ---------- a running scene may have its own answer to what the visitor does, so that he can play along instead of only interrupting.
  // The scene sets this.answer = { poke(h, v, px), move(mouse, speed, dt), thing(px, v), max } and clears nothing: that happens when it ends.
  // thing(px, v): is the click for a thing of the scene? Then true, and he himself is not touched.
  // poke: h = what was hit (null = past him), v = push, px = place on the page. True = the scene goes on, its way. Nothing = the normal reaction follows.
  // wary: true = he goes on ducking away from the pointer while the scene runs.
  // A hard shove, or more than `max` pokes in six seconds, is never offered to it, and his anger counts up all the same.
  answered(h, v, px) {
    const A = this.answer; if (!A?.poke || !this.script || this.lock > 1) return false; const at = A.at = (A.at || []).filter(t => this.t - t < 6); if (h && (Math.hypot(...v) > .85 || at.length >= (A.max ?? 3))) return false
    let yes; try { yes = A.poke(h, v, px) } catch (e) { this.oops(e); return true } if (!yes) return false; if (h) at.push(this.t); this.emit('answer', { name: this.now, part: h?.part, nth: at.length, strength: .5 }); return true }
  heed(dt) { const A = this.answer, m = this.w.mouse; if (!A || A.wary || this.wary.any && /^(hiccup|screw)$/.test(this.now)) return this.wary.tick(dt); /* what comes after shoves does not make him forget where he was annoyed */ this.wary.near = null; const v = m.in && A.x != null ? Math.hypot(m.x - A.x, m.y - A.y) / (this.w.l?.ppm || 250) / dt : 0; A.x = m.in ? m.x : null; A.y = m.y; A.speed = Math.max(v, (A.speed || 0) * Math.exp(-dt * 7)); A.move?.(m, A.speed, dt) }
  // ---------- a shove
  poke(h, v, px) {
    this.lesson = false; this.input = this.t; this.said = 0; { const H = this.hiding; if (H && px && !/^(run|out|home)$/.test(H.state) && (h || this.w.seen(px.x, px.y) < .45)) H.near = 1 } /* found: he jumps out at once and comes home */ if (this.close) return this.close.poke(h, v, px)
    if (px && this.lock < 2 && !(h && Math.hypot(...v) > .85) && this.answer?.thing?.(px, v)) return this.emit('answer', { name: this.now, part: 'thing', strength: .5 }) // not him: something that he has in his hands, or that flies in front of him
    if (this.mess) this.mess.hit = 1; const W = this.wary, near = px && W.any && this.w.reach
    if (!h && this.answered(h, v, px)) return
    if (!h) { // past him. If only because he took it away in time: ha
      const g = W.busy && near ? Object.keys(W.m).find(g => W.known(g) && this.w.reach(g, px.x, px.y) < .14) : null; if (!g) return
      this.emit('miss', { part: g }); this.anger += 5; this.lastPoke = this.t; this.calmT = 0; W.m[g].t = this.t; W.touched(g, px.x, px.y); if (this.anger < this.top && this.r() < .45 + .25 * this.temper.vain) { W.rest = 1.4; this.run(triumph.call(this), { name: 'triumph' }) } else if (this.anger >= this.top) this.enough(); return }
    if (this.hiding) this.hiding.poked = 1
    const n = unit([(h.p[0] - h.axis[0]) * 1.7, (h.p[1] - h.axis[1]) * .5, Math.max(.05, h.p[2] - h.axis[2])]), sp = Math.min(1, Math.hypot(...v)), k = .72 + .55 * sp, kind = h.part.split('_')[0], b = this.b
    // pushed from straight ahead he would only get smaller. So a plain click also sends him away from the side it hit; dead centre, the side is luck
    const off = h.p[0] - b.rig.at(kind === 'head' ? 'head' : 'spine_03')[0], sd = Math.abs(v[0]) > .12 ? Math.sign(v[0]) : Math.abs(off) > .018 ? -Math.sign(off) : this.r() < .5 ? -1 : 1, J = add(mul(n, -.75), [v[0] * 1.3 + sd * mix(.72, 0, smooth(sp / .5)), v[1] * .5, -.35])
    const _ = this.hurtAt = { part: h.part, t: this.t }, same = this.pokes.filter(p => this.t - p.t < 6 && p.kind === kind).length; this.pokes = [...this.pokes.filter(p => this.t - p.t < 8), { t: this.t, kind }]; this.calmT = 0; W.hit(h.part); if (px) W.touched(PART(h.part), px.x, px.y)
    // the same spot again and again: now and then he is simply faster
    if (this.anger > 30 && same >= 2 && !this.lock && !W.busy && this.r() < .22 + .2 * this.temper.brave && !this.parried && !this.answer) { this.parried = true; this.anger += 4; this.lastPoke = this.t; this.emit('block', { part: h.part, strength: .6 }); return this.run(parry.call(this, kind, h, J), { name: 'parry' }) }
    this.parried = false; const F = mul(unit(J), k); b.shove(h.part, h.p, F); b.blink(); b.eye.iris.v[0] -= 5
    // a tap moves him a hand, a swipe two steps
    const far = mix(.15, .45, smooth((sp - .12) / .75)) * (/arm/.test(kind) ? .5 : /leg/.test(kind) ? .55 : 1), l = Math.hypot(F[0], F[2]) || 1; if (!this.hiding) b.stagger(F[0] / l * far, F[2] / l * far * .75, far > .28 ? 1.5 : 1.25, .06 + .06 * (kind === 'chest'))
    this.emit('shove', { part: h.part, strength: k }); if (this.inhaling) this.gasp = 1; if (this.lock > 1) return
    this.taps = (this.t - (this.lastPoke ?? -99) > 22 ? 0 : this.taps || 0) + 1; if (this.taps > this.fuse - 6) this.anger = Math.max(this.anger, this.top - (this.fuse - this.taps) * 5) // he may run away once or twice, but his patience is counted
    this.anger = Math.min(this.top * 1.15, this.anger + HURT[kind] * this.r.in(.8, 1.2) * (this.sulking ? .7 : 1) * (this.t - (this.lastPoke || -9) < 1.1 ? 1.1 : 1)); const was = this.lastPoke; this.lastPoke = this.t
    // before he comes to the glass he has his outburst, however fast the clicks come: the letters are to suffer first
    if (this.level >= 3 && !this.raged && !this.lock && !this.hiding && !this.w.calm()) { this.raged = true; this.must = false; this.anger = Math.min(this.anger, this.top - 8); if (this.script) this.stop(); this.sulking = false; this.lock = 1; this.burstAt = this.t; this.rage = this.outburst(); this.letterRage = /tantrum|spinner/.test(this.rage); this.cues = this.cues.filter(c => !c.re); this.shocked = this.t + .4; this.idleFor = 9; this.cue(.4, () => this.react(true)); return }
    if (this.anger >= this.top) return this.enough(); if (this.lock) return
    if (this.answered(h, v, px)) return
    if (this.level > (this.shown ?? -1)) this.must = true
    if (this.script) this.stop(); this.sulking = false
    if (!b.clip && !this.w.calm()) this.ouch(kind, h.part, sd, k); this.knee = kind === 'leg' && !this.w.calm() ? { s: h.part.slice(-1), from: this.t + .30, until: this.t + 1.25 } : null
    if (kind === 'belly' && !b.clip && !this.w.calm()) { const q = { hL: ['p', .27, .11, .15], hR: ['p', .29, -.09, .10], eL: [-.4, 1, -.5], eR: [-.4, 1, -.5], gL: OPEN, gR: OPEN, aL: ['p', 0, -1, 0, -1, 0, 0], aR: ['p', 0, 1, 0, -1, 0, 0] }; this.cue(.2, () => this.emit('tap', { strength: .4 })); b.play([{ t: .20, m: 'hit', ...q }, { t: 1.1, ...q }], { out: .4 }) } // both hands to where it hurts
     this.idleFor = 9; this.shocked = this.t + .4; this.sore = this.t + ({ head: 1.0, chest: .8, belly: .9, shoulder: .75, arm: .6, leg: 1.2 }[kind] ?? .5); this.cues = this.cues.filter(c => !c.re); this.cues.push({ t: ({ arm: .75, belly: 1.15, head: 1.30, chest: 1.05, shoulder: .95, leg: 1.35 }[kind] ?? .75) * this.r.in(.88, 1.2), re: 1, f: () => this.react() }) }
  // What a plain click looks like on him, readable from the front in a single frame. The springs in body.js do the physics, this is what he does with his arms
  ouch(kind, part, s, k) { // s = which way he goes on the screen
    const b = this.b, P = b.base, y = Math.cos(b.yaw * Math.PI / 180), own = part.endsWith('_L') ? 'L' : part.endsWith('_R') ? 'R' : s > 0 ? 'R' : 'L', o = own === 'L' ? 'R' : 'L', g = own === 'L' ? 1 : -1, a = this.r.in(.9, 1.12), f = x => -x * a * s
    b.cut(.5) // the blow itself is in the springs and stays as fast as it is; only what he does about it with his arms gets a little time when they come from far away
    if (kind === 'head') { this.cue(.50, () => this.emit('tap', { strength: .5 })); this.cue(.74, () => this.emit('rub', { strength: .35 })) }
    if (kind === 'head') b.play([ // the helmet rings: over to one side, the shoulders come up, and a hand goes to where it hurts
      { t: .09, m: 'hit', chest: [P.chest[0], P.chest[1] - 5, f(7)], hip: [P.hip[0], P.hip[1] - s * .02, P.hip[2] - .02], tilt: f(9), uL: [0, 9], uR: [0, 9], lid: [.9, .8, 0], sn: 2 },
      { t: .30, chest: [P.chest[0], P.chest[1] + 3, f(10)], tilt: f(13), lid: [.7, .55, 0], ['h' + own]: ['c', .16, .54, .06], ['e' + own]: [.1, 1, 0], ['g' + own]: OPEN, sn: 1.2 },
      { t: .52, m: 'hit', ['h' + own]: ['h', .02, g * .25, .12], ['e' + own]: [.15, 1, .1], ['a' + own]: ['h', .10, -g, .42, 0, -g * .42, -1], ['g' + own]: [.2, .15, .15, .15, .2], chest: [P.chest[0], P.chest[1] + 7, f(6)], tilt: f(15), sn: 1.5 },
      { t: .74, ['h' + own]: ['h', -.05, g * .25, .13], tilt: f(9) }, { t: .94, ['h' + own]: ['h', .04, g * .25, .11], tilt: f(12), lid: [.35, .2, 0] }, { t: 1.25, ['h' + own]: ['c', .22, .58, -.10], tilt: f(4), chest: P.chest }], { out: .4, rate: 1 })
    else if (kind === 'chest') b.play([ // both shoulders go back, both arms fly open, and it takes a step to catch that
      { t: .12, m: 'hit', chest: [P.chest[0] + 4, P.chest[1] - 13, f(7)], hip: [P.hip[0] + .03, P.hip[1], P.hip[2] - .02], uL: [-15, 11], uR: [-15, 11], hL: ['c', .04, .72, -.12], hR: ['c', .04, .72, -.12], eL: [-.5, 1, -.3], eR: [-.5, 1, -.3], gL: OPEN, gR: OPEN, aL: ['c', .2, 1, .2, 1, -.2, 0], aR: ['c', .2, 1, .2, 1, -.2, 0], lid: [0, 0, -7], iris: .95, sn: 2.1 },
      { t: .34, chest: [P.chest[0] + 2, P.chest[1] - 15, f(9)], hL: ['c', -.02, .70, -.04 + s * .10], hR: ['c', -.02, .70, -.04 - s * .10], sn: 1.2 },
      { t: .66, chest: [P.chest[0], P.chest[1] + 11, f(-3)], hip: [P.hip[0], P.hip[1], P.hip[2] - .06], uL: [6, 0], uR: [6, 0], hL: ['c', .24, .56, -.32], hR: ['c', .24, .56, -.32], aL: 0, aR: 0, lid: [.1, .1, 0] }, { t: 1.0, chest: P.chest, hip: P.hip, hL: P.hL, hR: P.hR }], { out: .4, rate: 1 })
    else if (kind === 'shoulder') b.play([ // the shoulder goes back and the whole trunk turns after it like a door
      { t: .12, m: 'hit', chest: [P.chest[0] + g * 24, P.chest[1] - 3, f(5)], pel: [P.pel[0] + g * 7, P.pel[1], P.pel[2]], ['u' + own]: [-16, 5], ['h' + own]: ['c', -.12, .54, -.40], ['h' + o]: ['c', .34, .40, -.20], ['g' + o]: LOOSE, sn: 2 },
      { t: .40, chest: [P.chest[0] + g * 27, P.chest[1], f(6)] }, { t: .78, chest: [P.chest[0] - g * 6, P.chest[1] + 3, 0], ['u' + own]: [6, 9], ['h' + own]: ['c', .26, .48, -.34] }, { t: 1.0, chest: P.chest, pel: P.pel, ['u' + own]: P['u' + own], ['h' + own]: P['h' + own] }], { out: .4, rate: 1 })
    else if (kind === 'leg') { const w = -s * y, out = (x, u) => ['c', .06, x, u]; b.play([ // one knee is gone: the trunk tips over to that side, both arms go out like a tightrope walker's, he catches himself and looks what is the matter down there
      { t: .13, m: 'hit', chest: [P.chest[0], P.chest[1] + 5, f(-9)], hip: [P.hip[0], P.hip[1] + w * .05, P.hip[2] - .06], hL: out(.70, .02 + w * .16), hR: out(.70, .02 - w * .16), eL: [-.3, 1, -.1], eR: [-.3, 1, -.1], gL: OPEN, gR: OPEN, uL: [0, 11], uR: [0, 11], lid: [0, 0, -7], iris: .95, sn: 2.2 },
      { t: .36, chest: [P.chest[0], P.chest[1] + 9, f(11)], hip: [P.hip[0], P.hip[1] + w * .07, P.hip[2] - .10], hL: out(.70, -.02 - w * .16), hR: out(.70, -.02 + w * .16), sn: 1.5 },
      { t: .60, chest: [P.chest[0], P.chest[1] + 15, f(3)], hip: [P.hip[0], P.hip[1], P.hip[2] - .07], hL: out(.60, -.22), hR: out(.60, -.22), lid: [.12, .05, 0], sn: 1.1 }, { t: 1.05, chest: [P.chest[0], P.chest[1] + 17, 0], hip: [P.hip[0], P.hip[1], P.hip[2] - .06], hL: out(.52, -.34), hR: out(.52, -.34), iris: .2 }, { t: 1.35, chest: P.chest, hip: P.hip, hL: P.hL, hR: P.hR, gL: P.gL, gR: P.gR }], { out: .4, rate: 1 }) }
    else if (kind === 'arm') b.play([ // the arm is knocked away, swings back, and he looks where it went
      { t: .11, m: 'hit', ['h' + own]: ['c', -.18, .70, -.28], ['g' + own]: LOOSE, ['u' + own]: [-10, 6], chest: [P.chest[0] + g * 9, P.chest[1], g * 4], sn: 2.2 }, { t: .38, ['h' + own]: ['c', .34, .40, -.38], chest: [P.chest[0] - g * 3, P.chest[1], 0], sn: 1.2 }, { t: .62, ['h' + own]: ['c', .10, .50, -.42] }, { t: .85, ['h' + own]: P['h' + own], chest: P.chest }], { out: .35, rate: 1 }) }
  // the last straw. An outburst that has only just begun is allowed to be seen first
  enough() { if (this.lock > 1 || this.hiding || this.mess) return; const wait = this.lock ? Math.max(.45, (this.letterRage ? 4.6 : 2.6) - (this.t - (this.burstAt ?? -9))) : .45; this.lock = 2; this.cues = this.cues.filter(c => !c.re); if (wait < .5) this.cues.length = 0; const go = () => { if (this.letterRage && this.script && /tantrum|spinner/.test(this.now) && this.t - this.burstAt < 9 && this.t - (this.letterHit ?? this.t) < .8) return this.cue(.1, go); this.react() }; this.cue(wait, go) } // not before the letter has come down
  get level() { let l = 0; LEVELS.forEach(([, a], i) => { if (this.anger >= a * this.scale) l = i }); return l }
  react(sure) {
    const l = this.level, T = this.temper; this.must = false; this.shown = l; this.emit('mood', { name: LEVELS[l][0], strength: l / 4 })
    if (this.w.calm()) { if (l > 2) { this.anger = 55; if (sure === undefined && (this.tried = (this.tried || 0) + 1) > 2) { this.tried = 0; if (wants(this)) return this.run(fling.call(this), { name: 'throw', lock: 2 }); return this.run(lightsOut.call(this), { name: 'lightsOut', lock: 2 }) } } const n = this.draw('quiet', Object.keys(QUIET)); return this.run(QUIET[n].call(this), { name: n }) }
    if (l === 4) { this.raged = this.letterRage = false; this.taps = 0; const n = this.ending(); this.ends = n === 'confront' ? 0 : (this.ends ?? 0) + 1
      if (n !== 'confront' && n !== 'throw') this.anger = 24; return this.act(n) }
    // one bag with every reaction he has, whatever his mood: pure luck, and what has been shown becomes a rare guest until the others have had their turn
    const all = { ...PUZZLED, ...WARN, ...ANNOYED, ...BURST }, hit = this.hurtAt && this.t - this.hurtAt.t < 4 ? this.hurtAt.part.split('_')[0] : '', bias = this.odds(); for (const n of FIRST[hit] || []) bias[n] = 2
    if (this.anger < 30 * this.scale) bias.throw = 0 // the long one with the letter needs a little more than a single tap
    const n = l === 3 ? this.rage || this.outburst() : this.draw('react', [...Object.keys(all), 'flee', 'throw'], bias); if (l === 3) this.raged = true; this.rage = null; this.act(n, all) }
  act(n, all = BURST) {
    if (n === 'throw' || n === 'confront') this.seen.add(n, 3) // the two long scenes count four times, so they stay something special
    if (n === 'throw') return this.run(fling.call(this), { name: n, lock: 2 }); if (n === 'confront') { this.frontAt = this.t; return this.run(confront.call(this), { name: n, lock: 2 }) } if (n === 'flee') { this.fled = this.t + 12; return this.run(flee.call(this), { name: n, lock: 1 }) }
    if (BURST[n]) { this.burstAt = this.t; this.letterRage = /tantrum|spinner/.test(n); this.letterHit = null } this.run(all[n].call(this), { name: n, lock: BURST[n] ? 1 : 0 }) }
  odds() { return { throw: canThrow(this) ? 1 : 0, colour: this.mess || this.t - (this.paintAt ?? -99) < 40 ? 0 : 1.5, flee: this.t - (this.fled ?? -99) > 25 ? 1 : 0, confront: this.frontAt == null || this.t - this.frontAt > 180 && this.ends >= 2 ? 1 : 0 } }
  // his patience is at an end. To the glass he comes rarely: three minutes and two other endings lie between two visits there
  ending() { return this.draw('end', ['confront', 'throw', 'colour', 'tantrum', 'spinner', 'swat', 'flee'], this.odds()) }
  outburst() { if (this.paintAt == null) { this.seen.add('colour'); return 'colour' } return this.draw('burst', ['tantrum', 'spinner', 'colour', 'swat'], this.odds()) }
  // ---------- a broken letter: his duty, whatever else happens
  get broken() { return damaged(this.w.letters).length > 0 }
  vandal(i, what) { this.input = this.t; this.said = 0; this.smashed = this.t; this.calmT = 0; this.lastPoke = this.t; const again = this.now === 'repair'; this.anger = Math.min(this.top * 1.1, this.anger + (again ? 13 : 7) * this.r.in(.8, 1.2)); this.emit('vandal', { what, i, strength: again ? 1 : .6 })
    if (this.lock || this.close || this.hiding || this.w.calm()) return; if (this.anger >= this.top) return this.enough(); if (this.script && !again && !/^(back|dodge)$/.test(this.now)) this.stop(); this.sulking = false }
  itch() { // a letter that has hung crooked for a while is pushed straight, as soon as he has nothing else to do
    const l = this.w.letters?.leaning[0]; if (!l || l.leanT < l.leanFor || this.t - (this.lastPoke ?? -9) < 1.5) return; if (this.w.calm()) { l.lean = 0; return } this.run(straighten.call(this), { name: 'straighten' }) }
  duty(dt) { if (this.script || this.cues.length || this.close || this.hiding || this.held || !this.broken) { this.freeT = 0; if (!this.script && !this.cues.length && !this.close && !this.hiding && !this.held && !this.lock && !this.mess) this.itch(); return } this.freeT = (this.freeT || 0) + dt; if (this.freeT < .35 || this.t - (this.smashed ?? -9) < .75) return; this.freeT = 0; if (this.w.calm()) return this.w.letters.reset(); this.run(repair.call(this), { name: 'repair' }) }
  // ---------- every step
  tick(dt) {
    this.t += dt; const b = this.b; this.calmT += dt; if (!this.close && this.calmT > 3 && !this.hiding) { this.anger = Math.max(0, this.anger - dt * (this.calmT > 9 ? 7 : 3)); this.nerve = Math.max(0, this.nerve - dt * .15); if (this.anger < 5) this.shown = -1 }
    for (const c of [...this.cues]) if ((c.t -= dt) <= 0) { const i = this.cues.indexOf(c); if (i >= 0) { this.cues.splice(i, 1); try { c.f() } catch (e) { this.oops(e) } } }
    this.heed(dt); this.duty(dt)
    if (this.script) { if (typeof this.wait === 'function') { let go; try { go = this.wait() } catch (e) { return this.oops(e) } if (go || this.t - this.since > 9) this.next() } else if ((this.wait -= dt) <= 0) this.next() }
    else if (!this.held && !this.broken && (this.idleFor -= dt) < 0 && !this.cues.length) { if (this.w.calm()) this.idleFor = 20; else this.idle() }
    this.close?.tick(dt); this.visit(dt); this.watch(dt); if (!this.script) { const g = b.eye.goal, a = clamp(this.anger / 100), s = this.temper.sleepy > .7 ? .14 : 0; g.lid = [mix(.12, .30, a) + s, mix(.05, .16, a) + s * .5, mix(0, 9, a)]; g.heat = 0 }
  }
  get untaught() { return !this.seen.of('lesson') && !this.w.calm() } // he shows it once in a visitor's life, and only to somebody who has not found out by himself
  // the stomp that breaks the colour also comes without anybody touching him: early in every visit, then every minute and a half or so
  idle() { if (!this.lesson && this.w.tint && this.t > (this.paintNext ??= this.t + this.r.in(6, 22))) { this.seen.add('colour'); return this.run(colour.call(this, 'idle'), { name: 'colour', lock: 1 }) } if (this.lesson) { this.lesson = false; if (this.untaught && this.w.letters) return this.run(lesson.call(this), { name: 'lesson' }) } const n = this.pickShow(); this.run(SHOW[n].call(this), { name: n }) }
  pickShow() { const v = this.temper.vain > .7 ? 1.5 : 1; return this.shows = this.draw('show', Object.keys(SHOW), { admire: v, flex: v, polish: v, selfie: v, grab: this.pointer() ? 1 : 0, statue: this.pointer() ? 1 : 0 }) }
  // what goes on with the visitor: is he there, does he do anything
  visit(dt) {
    const m = this.w.mouse, was = this.hadMouse; this.hadMouse = m.in; if (m.moved != null && m.moved > (this.seenMove ?? -1)) { this.seenMove = m.moved; this.input = this.t; this.said = 0 }
    for (const [i, s] of [20, 35, 45].entries()) if (this.said === i && this.t - this.input > s) { this.said = i + 1; this.emit('idle', { name: String(s) }) }
    if (was && !m.in) { this.goneAt = this.t; this.emit('pointerGone', {}) }
    if (!was && m.in && this.goneAt != null && m.type !== 'touch') { const away = this.t - this.goneAt; if (away > 2) { this.emit('return', { duration: away }); if (!this.script && !this.cues.length && !this.held && !this.w.calm() && this.t - (this.took ?? -99) > 14) { this.took = this.t; return this.run(doubleTake.call(this), { name: 'doubleTake' }) } } }
    const d = m.in && m.type !== 'touch' && !this.close && this.w.seen ? this.w.seen(m.x, m.y) : 9, over = d < .02; this.over = over ? (this.over || 0) + dt : 0; if (this.over > 3 && this.over - dt <= 3) this.emit('hoverBody', { name: '3' })
    if (this.innocent && !this.w.calm()) { const near = d < .22; if (near && !this.wasNear && this.t - (this.whist ?? -99) > 9) { if (this.now === 'whistle') { this.whist = this.t; this.emit('pointerNear', { strength: .4 }) } else if (!this.answer && !this.lock && !this.cues.length && !this.b.clip && this.anger < 5) { this.whist = this.t; this.run(innocence.call(this), { name: 'innocent' }) } } this.wasNear = near }
  }
  // ---------- attention: pointer, menu, user, surroundings; interest fades and comes back
  user() { const c = this.w.cam, p = [c.x, c.y, c.z]; return this.w.under?.(p) ?? p }
  watch(dt) {
    const m = this.w.mouse, a = this.att, L = this.b.look, touch = m.type === 'touch', since = this.t - (m.moved ?? -99), f = this.focus; let goal = null
    if (this.glance && this.t > this.glance.from && !f) { if (this.t < this.glance.until) { const g = this.w.menuAt; if (g) goal = this.w.point(g.x, g.y, 1.9) } else this.glance = null }
    if (goal) { /* the menu entry in focus */ } else if (f) goal = typeof f === 'function' ? f() : f === 'user' ? this.user() : f === 'pointer' ? this.pointer() || this.user() : f
    else {
      // a finger that shoots across half the screen: the head is after it at once and a little too far. Only the sleepy one takes his time
      if (m.in) { if (a.tx == null) { a.tx = m.x; a.ty = m.y } const D = this.w.l.W, far = Math.hypot(m.x - a.tx, m.y - a.ty); a.tx += (m.x - a.tx) * Math.min(1, dt * 6); a.ty += (m.y - a.ty) * Math.min(1, dt * 6); if (far > D * .38 && (this.temper.sleepy < .7 || far > D * .5) && !a.far) { a.far = true; L.snap = .55; if (a.what !== 'pointer') { a.what = 'pointer'; a.until = this.t + this.r.in(3.5, 8); a.move = 0; a.jump = null; a.peek = this.t + .7; a.px = m.x; a.py = m.y } } else if (far < D * .12) a.far = false } else a.tx = null
      const jump = m.in && m.moved !== a.seen ? a.px == null ? 1e4 : Math.hypot(m.x - a.px, m.y - a.py) : 0; if (!m.in) a.px = null; else { a.seen = m.moved; a.px = m.x; a.py = m.y } if (jump > this.w.l.W * .05 && a.what !== 'pointer') { a.jump = this.t + this.r.in(.14, .24); a.peek = this.t + .7 }
      if (m.in && a.jump && this.t > a.jump || m.in && since < .12 && a.what !== 'pointer' && (a.move = (a.move || 0) + dt) > .16) { a.jump = null; a.what = 'pointer'; a.until = this.t + this.r.in(3.5, 8); a.move = 0 }
      if (this.t > a.until) { a.move = 0; const r = this.r(); if (this.keen && m.in) { const look = a.what !== 'pointer' || since < 1.5 || r < .5; a.what = look ? 'pointer' : 'user'; a.until = this.t + (look ? this.r.in(4, 8) : this.r.in(.5, .9)) } else if (m.in && since < 1.2 && r < .72) { a.what = 'pointer'; a.until = this.t + this.r.in(3, 7) } else { a.what = r < .45 ? 'user' : 'around'; a.until = this.t + this.r.in(1.1, 2.8); a.at = [this.r.in(-2.4, 1.8), this.r.in(.8, 2.4), this.r.in(1.6, 4)]; if (r > .90) a.at = [this.r.pick([-1.2, 1.4]), 1.6, -.9] } }
      if (touch && (since < 3 || this.keen)) a.what = 'pointer'; goal = a.what === 'pointer' ? this.pointer() || this.user() : a.what === 'user' ? this.user() : a.at
      if (this.shocked > this.t) goal = this.user(); const K = this.knee; if (K && this.t > K.from) { if (this.t < K.until) { goal = this.b.rig.at('shin_' + K.s); L.hz = 2.8 } else { this.knee = null; L.hz = null } } // first the knee, then who it was
      L.tilt = mix(L.tilt, a.what === 'pointer' && since > 1.2 ? 9 * Math.sign(noise(this.t * .15, 5)) : 0, dt * 2)
    }
    L.glimpse = !f && a.peek > this.t && this.b.eyeAt ? this.pointer() : null; L.goal = goal
    // when something interesting stays far to one side he turns his feet
    if (!this.script && !this.cues.length && this.b.posture === this.stance) { const y = L.aim[0], Y = this.b.base.yaw; this.turnT = a.what === 'pointer' && m.in && Math.abs(y) > .55 ? (this.turnT || 0) + dt : 0; if (this.turnT > .55) { this.turnT = 0; this.b.root[2] = clamp(this.b.root[2] + (y > 0 ? 26 : -30), Y - 67, Y + 27) } else if (Math.abs(y) < .25 && Math.abs(this.b.root[2] - this.b.base.yaw) > 4 && this.r() < dt * .25) this.b.root[2] = this.b.base.yaw }
  }
  pointer() { const m = this.w.mouse; return m.in || m.type === 'touch' && m.moved != null ? (p => this.w.under?.(p) ?? p)(this.w.point(m.x, m.y, this.close ? this.w.cam.z - .30 : 1.5)) : null }
}
