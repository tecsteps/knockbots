// Reads the 87 words of the rules (fight2.wasm) after every confirmed tick and says what
// happened (events) and how the machines are working (parameters). It has no
// Web Audio in it and never writes to the state, so node can test it.
import { TICK, clamp, smooth } from './core.js'
export const ROSTER = ['volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx']
import { FALLS } from './falls.js'
import { WORDS, RULES } from './rules.js'
import { how, sig } from './sig.js'
export const ACT = { Idle: 0, Walk: 1, Air: 2, Duck: 3, Block: 4, Jab: 5, Boot: 6, Throw: 7, Low: 8, Sweep: 9, Dive: 10, Hit: 11, Thrown: 12, KO: 13, Win: 14, Upper: 15, Signature: 16, AirJab: 26, Roundhouse: 27, Headbutt: 28, Backfist: 29, Tripped: 30 }
// name and working limb here; startup, active, duration and damage come from the rules (rules.js, built from engine/rules/fight2.cpp)
const M = (name, row, limb) => { const [startup, active, duration, damage] = RULES.moves[row]; return { name, startup, active, duration, damage, limb } }
export const MOVES = Object.fromEntries([[5, 'jab', 'arm'], [6, 'boot', 'leg'], [7, 'throw', 'arm'], [8, 'low', 'arm'], [9, 'sweep', 'leg'], [10, 'dive', 'leg'], [15, 'upper', 'arm'], [26, 'airjab', 'arm'], [27, 'roundhouse', 'leg'], [28, 'headbutt', 'torso'], [29, 'backfist', 'arm']].map(([row, name, limb]) => [row, M(name, row, limb)]))
export const SIGNATURES = ROSTER.map((n, i) => M('signature.' + n, 16 + i, i === 4 || i === 5 ? 'leg' : 'arm'))
export const moveOf = (act, type) => (act === ACT.Signature ? SIGNATURES[type] : MOVES[act])
const TAIL = 27                                          // ticks
const HEAVE = ['titan', 'frost', 'brass']                 // stop on one knee when they get up (engine/DESIGN.md 4j)
const WAVE = Object.fromEntries([1, 3, 6].map((i) => [i, RULES.moves[16 + i][5]]))   // reach of the travelling fronts
export const wavefront = (type, frame) => { const v = SIGNATURES[type]; return WAVE[type] ? 1.35 + (WAVE[type] - 1.35) * clamp((frame - v.startup) / (v.active - 1)) : 0 }
const STRIDE = Math.PI / 0.24                             // ticks between two footfalls, contract 8.3
const BREAKS = [['pauldron_L', 55, 13], ['pauldron_R', 56, 13], ['arm_L', 55, 28], ['arm_R', 56, 28], ['shin', 57, 26]]
const PARTS = [['head', 0], ['leg_L', 1], ['leg_R', 2]]
const HEIGHT = { head: 1.7, arm_L: 1.39, arm_R: 1.39, pauldron_L: 1.6, pauldron_R: 1.6, shin: 0.4, leg_L: 0.5, leg_R: 0.5 }

export class Director {
  // robots[i] = { name, mass, materials: { head, body, legs, fist, foot, bare } }
  constructor({ timing = {} } = {}) {
    this.rules = RULES; this.timing = { debris: 27, koFall: 34, ...timing }
    this.g = new Float32Array(WORDS); this.o = new Float32Array(WORDS); this.gi = new Int32Array(this.g.buffer); this.oi = new Int32Array(this.o.buffer)
    this.robots = [{}, {}]; this.floor = 'concrete'; this.local = 0
    this.has = { feet: false, debris: false, joints: false }       // set once the engine delivers them
    this.sides = [{}, {}]; this.world = {}; this.events = []; this.live = false
  }
  begin(state, { robots, floor, local = 0, resume = false } = {}) {
    if (state.length !== WORDS) throw Error(`the sound knows ${WORDS} words of the fight, it was given ${state.length}`)
    if (robots) this.robots = robots
    if (floor) this.floor = floor
    this.g.set(state); this.o.set(state); this.local = local; this.live = true; this.started = resume; this.count = this.tail = 0; this.later = []; this.events = []
    this.has.feet = this.has.debris = this.has.joints = false
    this.sides = [0, 1].map(() => ({ load: 0, arm: 0, leg: 0, torso: 0, speed: 0, stride: 0, serial: 0, hits: 0, gauge: 0, held: 0 }))
    // The intro camera shows fighter 1 first and reaches fighter 2 after about 42 ticks.
    if (!resume) { this.fire('round.ready', -1); this.fire('intro', 0, { energy: 0.7, delay: 6 * TICK }); this.fire('intro', 1, { energy: 0.7, delay: 45 * TICK }) }
    this.params(1 / 60)
  }
  bot(i, s = this.g) { const k = 8 + 19 * i; return { x: s[k], y: s[k + 1], face: s[k + 2], hp: s[k + 3], act: s[k + 4], frame: s[k + 5], duration: s[k + 6], vx: s[k + 7], vy: s[k + 8], type: s[k + 11], used: (s === this.g ? this.gi : this.oi)[k + 15], airUsed: (s === this.g ? this.gi : this.oi)[k + 16], cooldown: s[k + 18] } }
  mass(i) { return this.robots[i]?.mass ?? 420 }
  material(i, zone) { const m = this.robots[i]?.materials || {}, g = this.g; const bare = zone === 'legs' ? g[57 + 3 * i] >= 26 : zone === 'body' && Math.max(g[55 + 3 * i], g[56 + 3 * i]) >= 13; return (bare && m.bare) || m[zone] || m.body || 'steel' }
  // energy 0..1.2 = how hard; mass = kg behind it; x, y in metres
  fire(name, side, { x, y, energy = 0.5, mass, tags = {}, ...params } = {}) {
    const b = side >= 0 ? this.bot(side) : null
    const e = { name, side, tick: this.count, x: x ?? b?.x ?? 0, y: y ?? (b ? b.y + 1 : 1), params: { energy, mass: mass ?? (side >= 0 ? this.mass(side) : 420), tail: this.count < this.tail ? 1 : 0, ...params }, tags: { floor: this.floor, robot: this.robots[side]?.name, other: this.robots[1 - side]?.name, ...tags } }
    this.events.push(e); return e
  }
  tick(state) {
    if (!this.live) return
    const { g, o } = this, same = state.length >= WORDS && [0, 1, 3, 13, 32].every((k) => state[k] === g[k])
    if (same) return                                              // delivered twice: nothing new
    const jump = state[3] < g[3] || state[3] > g[3] + 1 || state[0] > g[0] || state[0] < g[0] - 1
    o.set(g); g.set(state); this.count++
    if (jump) { o.set(g); this.later = []; return }              // snapshot after a reconnect: take it over silently
    if (!this.started) { this.started = true; this.fire('round.fight', -1) }
    // A signature that lands owns the next 0.9 s, or the time to the next blow: everything that happens in it carries tail = 1, so that scrap and joints can stay out of its way (mix/signatures.mjs)
    if (g[3] !== o[3]) this.tail = g[46] !== 6 && ((g[6] === 1 ? this.bot(g[7]).act : g[6]) === ACT.Signature || how(this, g[7])) ? this.count + TAIL : 0
    for (const i of [0, 1]) { this.side(i); sig(this, i) }
    if (g[3] !== o[3]) this.contact()
    if (g[2] && !o[2]) this.finish()
    if (g[2] && g[13] === 25) { const r = g[2]; this.fire(r === 3 ? 'result.draw' : r === this.local + 1 ? 'result.win' : 'result.lose', r === 3 ? -1 : r - 1) }
    if (!g[2] && g[0] <= 600 && g[0] % 60 === 0 && g[0] !== o[0] && g[0] > 0) this.fire('clock', -1, { energy: 1 - g[0] / 600 })
    this.later = this.later.filter((l) => l.at > this.count || void l.go())
  }
  after(ticks, go) { this.later.push({ at: this.count + ticks, go }) }
  side(i) {
    const { g, o } = this, b = this.bot(i), p = this.bot(i, o), s = this.sides[i], over = g[2] && !o[2]
    const move = moveOf(b.act, b.type), mass = this.mass(i)
    if (b.act !== p.act || b.frame < p.frame) {
      s.serial++; s.stride = 0
      if (move) { this.fire('attack.' + move.name, i, { energy: Math.min(1.2, move.damage / 23), lead: Math.max(0, move.startup - b.frame) * TICK, tags: { move: move.name, limb: move.limb } }); if (!this.has.joints && b.act !== ACT.Signature && b.frame === 0) this.fire('step.push', i, { y: 0, energy: 0.2 + move.damage / 40, tags: { foot: this.material(i, 'foot') } }) }
      else if (b.act === ACT.Air && !p.y) this.fire('jump', i, { y: 0, energy: 0.6 })
      else if (this.has.joints) {} else if (b.act === ACT.Duck) this.fire('duck', i, { energy: 0.3 })
      else if (b.act === ACT.Block && !b.duration) this.fire('guard', i, { energy: 0.3 })
      else if (p.act === ACT.Duck || p.act === ACT.Tripped) this.fire('rise', i, { energy: 0.4 })
      if (b.act === ACT.Win) this.fire('pose.win', i)
    }
    if (move && b.frame !== p.frame) {
      if (b.frame === move.startup) this.fire('swing.' + move.name, i, { energy: Math.min(1.2, move.damage / 23), x: b.x + b.face * 0.6, tags: { move: move.name, limb: move.limb } })
      if (b.frame === move.startup + move.active && !b.used) this.fire('miss.' + move.name, i, { energy: Math.min(1.2, move.damage / 23), tags: { move: move.name } })
    }
    if (b.act === ACT.Air && p.act === ACT.Air && b.vy > p.vy + 0.05) this.fire('jump.double', i, { energy: 0.7 })
    if (b.act === ACT.Thrown && b.frame !== p.frame) { if (b.frame === 3) this.fire('throw.lift', 1 - i, { energy: 0.7, load: mass }); if (b.frame === 14) this.fire('throw.drop', 1 - i, { energy: 0.8, load: mass }) }
    if (b.act === ACT.Hit && (b.y > 0 || b.vy > 0)) s.knocked = true; else if (b.y > 0 && b.vy > p.vy + 0.01) s.knocked = false       // a blow took him off his feet; a second jump saves him
    if (!b.y && p.y > 0) s.landed = this.count
    if (!b.y && p.y > 0 && !over) {
      const slam = p.act === ACT.Thrown || p.act === ACT.Tripped, v = clamp(Math.abs(p.vy) / 0.15)
      if (slam) this.fire(p.act === ACT.Thrown ? 'slam.throw' : 'slam.trip', i, { y: 0, energy: p.act === ACT.Thrown ? 1.1 : 0.75, tags: { material: this.material(i, 'body') } })
      else if (s.knocked) { this.fire('land.hurt', i, { y: 0, energy: 0.3 + 0.5 * v, tags: { foot: this.material(i, 'foot') } }); s.fall = { list: this.falls('launched', i), from: this.count, n: 0, act: ACT.Idle } }      // his feet, then knee and hand
      else this.fire('land', i, { y: 0, energy: 0.3 + 0.5 * v, tags: { foot: this.material(i, 'foot') } })
    }
    if (!b.y) s.knocked = false
    this.fall(i, b, p)
    // Knocked against the edge of the stage (|x| = 4.6 in the rules), not merely leaning on it.
    const push = Math.max(Math.abs(p.vx), Math.abs(b.x - p.x))
    if (!g[2] && Math.abs(b.x) > 4.5999 && Math.abs(p.x) < 4.5999 && push >= 0.045 && (b.act === ACT.Hit || b.act === ACT.Tripped)) this.fire('wall', i, { energy: Math.min(1, 0.3 + (push - 0.045) * 5), tags: { material: this.material(i, 'body') } })
    if (!this.has.feet && b.act === ACT.Walk && !g[2]) { const n = Math.floor((b.frame + STRIDE / 2) / STRIDE); if (n > s.stride) { s.stride = n; this.step(i, n & 1, 0.45) } }
    for (const [part, at, limit] of BREAKS) if (g[at + 3 * i] >= limit && o[at + 3 * i] < limit) this.lost(i, part, limit === 13 ? 0.4 : part === 'shin' ? 0.6 : 0.9)
    for (const [part, at] of PARTS) if (g[69 + 3 * i + at] >= 32 && o[69 + 3 * i + at] < 32) this.lost(i, part, 1)
    if (b.hp < 97.5 && p.hp >= 97.5) this.fire('damage.servos', i)
    if (b.hp <= 52.5 && p.hp > 52.5 && b.hp > 0) this.fire('damage.critical', i, { energy: 0.8 })
    if (p.cooldown > 0 && b.cooldown <= 0 && !g[2]) this.fire('signature.ready', i, { energy: 0.3 })
    if (g[65 + i] > 0 && o[65 + i] <= 0) this.fire('chill', i, { energy: 0.7 })
  }
  // ---- What meets the floor when he falls, lands hard or gets up (falls.js): the engine draws it, the state says only when it began.
  falls(kind, i) { return FALLS[kind]?.[this.robots[i]?.name] }
  fall(i, b, p) {
    const { g } = this, s = this.sides[i], thrown = b.act === ACT.Thrown, down = thrown || b.act === ACT.Tripped, legs = [71, 72].map((k) => g[k + 3 * i - 1] >= 32)
    if (b.act !== p.act || b.frame < p.frame) {
      if (down) s.fall = { list: this.falls(thrown ? 'thrown' : 'tripped', i), from: 0, n: 0, act: b.act }
      else if (b.act === ACT.KO) {
        const hit = g[0] > 0, kind = p.act === ACT.Thrown ? 'koThrown' : hit && (p.act === ACT.Tripped || g[6] === 9) ? 'koTripped' : hit && (p.y > 0.45 || b.vy > 0.045) ? 'koLaunched' : legs[0] && legs[1] ? 'koSunk' : 'ko'
        const v = kind === 'koTripped' && p.act !== ACT.Tripped ? Math.max(b.vy, 0.061) : b.vy, land = kind === 'koTripped' || kind === 'koLaunched' ? (v + Math.sqrt(v * v + 2 * 0.0085 * p.y)) / 0.0085 : 0
        s.fall = { list: this.falls(kind, i), from: Math.round(land), n: 0, act: b.act, sunk: kind === 'koSunk' }
      } else if (s.fall && s.fall.act !== ACT.Idle) s.fall = null
    }
    const f = s.fall; if (f?.list) {
      const now = f.act === ACT.Idle ? this.count - f.from : b.frame - f.from
      for (; f.n < f.list.length && f.list[f.n][0] <= now; f.n++) { const [, part, energy] = f.list[f.n]; if (f.act !== ACT.Idle || b.act === ACT.Idle || b.act === ACT.Hit) this.touch(i, part, energy, f) }     // moving on at once he does not go down on his knee
    }
    // The heavy ones stop on one knee, then heave themselves up.
    if (down && !legs[0] && !legs[1] && HEAVE.includes(this.robots[i]?.name) && b.act === p.act && p.frame < (thrown ? 36 : 28) && b.frame >= (thrown ? 36 : 28)) this.fire('getup', i, { energy: 0.62, lead: 4 * TICK })
  }
  touch(i, part, energy, f = {}) {
    if (f.act === ACT.Idle && part === 'body') part = 'knee'; const zone = part === 'head' ? 'head' : part === 'body' || part === 'fall' ? 'body' : part === 'hand' || part === 'arm' ? 'fist' : part === 'foot' ? 'foot' : 'legs', tags = { part, material: this.material(i, zone) }, was = f.act === ACT.Idle && part !== 'hand'      // the hand beside the knee sounds like a hand
    if (part === 'fall' && !f.sunk) this.fire('ko.fall', i, { y: 0, energy: 1.1, tags })
    else this.fire(was ? 'land.knee' : part === 'body' || part === 'head' || part === 'fall' ? 'touch.body' : 'touch', i, { y: 0, energy, tags })
  }
  step(i, foot, energy, x) { this.fire('step', i, { x, y: 0, energy, speed: this.sides[i].speed, tags: { foot: this.material(i, 'foot'), limp: this.g[57 + 3 * i] >= 26 ? 'yes' : 'no' } }) }
  lost(i, part, energy) {
    this.fire('break.' + part, i, { y: this.bot(i).y + HEIGHT[part], energy, tags: { part, material: this.material(i, part === 'head' ? 'head' : /leg|shin/.test(part) ? 'legs' : 'body') } })
    const x = this.bot(i).x - this.bot(i).face * 0.7
    this.after(this.timing.debris, () => { if (!this.has.debris) this.debris({ side: i, part, x, energy: energy * 0.8 }) })
  }
  debris({ side, part = '', x, y = 0.05, z = 0, energy = 0.5, mass, material }) { this.fire('debris', side, { x, y, z, energy, mass: mass ?? this.mass(side) * (/leg/.test(part) ? 0.16 : /arm/.test(part) ? 0.11 : part === 'head' ? 0.07 : 0.03), tags: { part, material: material ?? this.material(side, 'body') } }) }
  contact() {
    const { g } = this, a = g[7], v = 1 - a; this.sides[0].hits++; this.sides[1].hits++
    const  A = this.bot(a), V = this.bot(v), move = moveOf(g[6] === 1 ? A.act : g[6], A.type), name = move?.name ?? 'jab', at = { x: g[4], y: g[5] }   // on the last hit both already play Win and KO
    if (g[46] === 6) return void (this.fire('clash', a, { ...at, energy: 0.8, mass: (this.mass(0) + this.mass(1)) / 2, tags: { material: this.material(v, 'fist'), striker: this.material(a, 'fist') } }).contact = true)
    const up = g[5] - (g[2] ? this.bot(v, this.o).y : V.y), zone = up >= 1.6 ? 'head' : up < 0.95 ? 'legs' : 'body', limb = move?.limb
    const tags = { move: name, limb, zone, material: this.material(v, zone), striker: this.material(a, limb === 'leg' ? 'foot' : limb === 'torso' ? 'head' : 'fist'), robot: this.robots[a]?.name, other: this.robots[v]?.name }
    // Energy follows the engine's damage, then the striker's mass: a TITAN jab lands harder than a HALO jab.
    const lost = Math.max(0, this.bot(v, this.o).hp - V.hp), energy = clamp(((move?.damage ?? 6) + (g[6] === 1 ? 0 : 0.3 * lost)) / 24, 0.15, 1.2) * (this.mass(a) / 420) ** 0.25
    const kind = g[6] === 1 ? (g[46] === 1 ? 'parry' : 'block') : 'hit'
    const e = this.fire(kind + '.' + name + how(this, a), a, { ...at, energy: kind === 'block' ? energy * 0.7 : energy, mass: this.mass(a), target: this.mass(v), combo: g[8 + 19 * v + 9], tags }); e.contact = true
    const extra = ['', '', 'punish', 'antiair', 'guardbreak', 'counter'][g[46]]
    if (extra) this.fire('feedback.' + extra, a, { ...at, energy, tags })
  }
  finish() {
    const { g } = this, end = g[0] ? 'ko' : 'timeup'
    this.fire(g[2] === 3 ? end + '.draw' : end, g[2] === 3 ? -1 : g[2] === 1 ? 1 : 0, { x: g[4], y: g[5], energy: 1.2 })
    // After a throw the loser already lies on the floor.
    for (const i of [0, 1]) if (g[12 + 19 * i] === ACT.KO && !(g[6] === 7 && g[0]) && !this.falls('ko', i)) this.after(this.timing.koFall, () => this.fire('ko.fall', i, { y: 0, energy: 1.1, tags: { material: this.material(i, 'body') } }))
  }
  // Physical contacts reported by the engine: { kind: 'foot' | 'debris', side, foot, part, x, y, z, energy, mass, material }
  report(c) {
    if (c.kind === 'foot') { this.has.feet = true; if ([ACT.Walk, ACT.Idle, ACT.Block].includes(this.bot(c.side).act) || c.any) this.step(c.side, c.foot, clamp(c.energy ?? 0.45, 0, 1.2), c.x) }
    else { this.has.debris = true; this.debris(c) }
  }
  // Seen in the picture (motion.js): { name: 'step' | 'scuff' | 'go' | 'stop', group, foot, energy, x }. From then on nothing is guessed from the state any more.
  move(i, e) {
    const b = this.bot(i), s = this.sides[i], lies = b.act === ACT.KO || (b.act === ACT.Thrown && b.frame < 26), rolls = (b.act === ACT.Thrown && b.frame < 36) || (b.act === ACT.Tripped && b.frame < 28), bare = e.foot === undefined || this.g[70 + 3 * i + e.foot] < 32
    if (e.name === 'step' || e.name === 'scuff') { if (lies || rolls || !bare || b.y > 0.05 || this.count - (s.landed ?? -99) < 8) return; return e.name === 'step' ? this.step(i, e.foot, e.energy, e.x) : void this.fire('scuff', i, { x: e.x, y: 0, energy: e.energy, tags: { foot: this.material(i, 'foot') } }) }
    if (lies || (e.name === 'stop' && (e.group === 'lid' || e.group === 'own'))) return
    this.fire('move.' + (e.group === 'lid' || e.group === 'own' ? e.group : e.name), i, { y: b.y + (e.group === 'leg' ? 0.5 : 1.3), energy: e.energy, tags: { limb: e.group } })
  }
  // Continuous parameters, once per picture. joints[i] = { arm, leg, torso } in rad/s when the engine reports them.
  params(dt, { joints, slowmo = 1, frozen, distance } = {}) {
    const { g } = this, gone = (v, n) => v >= n
    this.sides.forEach((s, i) => {
      const b = this.bot(i), m = moveOf(b.act, b.type), ko = b.act === ACT.KO, w = 55 + 3 * i, q = 69 + 3 * i
      // Work of the drives when no joint speeds arrive: up to the contact, a stop, then the way back.
      let arm = 0.04, leg = 0.04, torso = 0.05, load = 0.08
      if (m) {
        const u = b.frame / m.startup, r = clamp((b.frame - m.startup - m.active) / Math.max(1, b.duration - m.startup - m.active))
        const go = b.frame < m.startup ? 0.25 + 0.75 * smooth(u) : b.frame < m.startup + m.active ? 0.5 : 0.45 * Math.sin(Math.PI * r)
        load = clamp(go * (0.5 + m.damage / 30)); torso = go * 0.7; if (m.limb === 'arm') arm = go; else if (m.limb === 'leg') leg = go; else torso = go
      } else if (b.act === ACT.Walk) { leg = 0.4 + 0.2 * Math.abs(Math.sin(b.frame * 0.24)); load = 0.3 } else if (b.act === ACT.Block) { arm = b.frame < 4 ? 0.6 : 0.06; load = b.duration ? 0.8 : 0.3 } else if (b.act === ACT.Duck) { leg = b.frame < 7 ? 0.6 : 0.05; load = 0.3 } else if (b.act === ACT.Hit) { torso = 0.5 * (1 - b.frame / Math.max(1, b.duration)); load = 0.5 } else if (b.act === ACT.Air) { leg = 0.3; load = 0.2 } else if (b.act === ACT.Tripped) { const u = b.frame - 22; leg = u > 0 ? 0.7 : 0.1; load = u > 0 ? 0.7 : 0.1 }
      if (this.bot(1 - i).act === ACT.Thrown && this.bot(1 - i).frame < 24) { load = 1; torso = 0.8; arm = 0.7 }
      if (joints?.[i]) { this.has.joints = this.has.feet = true; arm = clamp(joints[i].arm / 9); leg = clamp(joints[i].leg / 7); torso = clamp(joints[i].torso / 4); load = clamp(Math.max(load * 0.6, 0.5 * arm + 0.4 * leg + 0.3 * torso)) }
      if (ko) arm = leg = torso = load = 0
      const ease = (key, to, up = 0.02, down = 0.09) => (s[key] += (to - s[key]) * (1 - Math.exp(-dt / (to > s[key] ? up : down))))
      ease('arm', arm); ease('leg', leg); ease('torso', torso); ease('load', load); ease('speed', clamp(Math.abs(b.vx) / 0.07), 0.05, 0.12)
      const lost = Number(gone(g[w], 28)) + gone(g[w + 1], 28) + gone(g[q], 32) + gone(g[q + 1], 32) + gone(g[q + 2], 32)
      Object.assign(s, { x: b.x, y: b.y, height: clamp(b.y / 2), air: b.y > 0 ? 1 : 0, hp: b.hp / 150, damage: 1 - b.hp / 150, critical: b.hp <= 52.5 ? 1 : 0, wear: clamp(Math.max(g[w], g[w + 1], g[w + 2]) / 28), lost, guard: b.act === ACT.Block ? 1 : 0, strain: g[61 + i] / 48, charge: b.act === ACT.Signature ? clamp(b.frame / m.startup) * (b.frame > m.startup + m.active ? 1 - clamp((b.frame - m.startup - m.active) / 12) : 1) : 0, ready: b.cooldown > 0 ? 0 : 1, chill: clamp(g[65 + i] / 118), hurt: b.act === ACT.Hit || b.act === ACT.Thrown || b.act === ACT.Tripped ? 1 : 0, alive: ko ? 0 : 1, mass: this.mass(i), wave: b.act === ACT.Signature ? b.x + b.face * wavefront(b.type, b.frame) : b.x, frame: b.frame })
    })
    const [a, b] = this.sides, time = frozen ? 0 : slowmo
    this.world = { time, slow: 1 - slowmo, frozen: frozen ? 1 : 0, distance: distance ?? Math.abs(a.x - b.x), clock: g[0] / 5400, low: 1 - Math.min(a.hp, b.hp), intensity: clamp(Math.max(1 - Math.min(a.hp, b.hp) * 1.35, g[0] < 900 ? 1 - g[0] / 1800 : 0)), over: g[2] ? 1 : 0, fight: this.started && !g[2] ? 1 : 0 }
  }
}
