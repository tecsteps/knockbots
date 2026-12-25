// The ten fighting minds, after v2/docs/CHARACTERS.md. m is the Mind: m.d distance, m.me own body, m.foe the other
// one as seen (late), m.ready signature charged, m.high the other one stands in his guard.
//
// near, mid: favourite answer at arm's length and at kicking distance; mid2: takes its place one time in three. air: what it does about a jump. duck: share of high
// blows seen before that it lets pass overhead instead of guarding. keep: metres. every: ticks between decisions. guard, punish: percent at Normal before the level's factor.
// step: the shortest step in ticks, longer for the heavy ones, so that no feet are nervous. swap: last word on a plan before it starts. In a blow, flow: no rest
// after it, long: a longer rest.
// quiet: ticks of peace after an own attack. rivals: a
// blow it likes 10 points more against that fighter (engine number). tells: ticks at Easy, Normal, Hard. The table TUNE at the end holds, per
// level: pace (below 1 = busier), cover (share of idle time close by behind the guard, or
// crouching: Viper and Onyx), sense (guard and punish), polite (how often it lets
// somebody who is coming in go first, and needs a moment after a blow).
// decide: the plan when it is the robot's turn. open: the first plan of a fight. habit: what shows its tell. siege: the way
// through somebody who only guards. mash: its own answer to one and the same button again and again (else usual() in mind.js).
// wise: notices the same button sooner. sees: the same as guard, for a signature. defend, counter: a blow is coming, a blow went past. rest: what it does while the other one has his turn.
// Found by trying values against the scripted players and the other brains (test/tune.mjs), then by hand, so that no robot is far stronger than the others.
import { GUARD, DOWN, FWD, BACK, hit, then, go, away, hold, tell, leap, only, guard, duck, bait, meet, MOVE } from './mind.js'
const J = () => hit('jab'), LO = () => hit('low')

const volt = { // in and out: entrance, act, bow
  option: m => m.me.held ? 'again' : null, // only with a full coil
  rivals: { 1: 'round' }, near: 'jab', mid: 'boot', mid2: 'round', air: 'guard', duck: 0.35, keep: [2.25, 2.55], every: 16, step: 9, guard: 35, punish: 45, quiet: 20, tells: { coil: [28, 20, 15], pose: [38, 35, 28] },
  after(m, last, out, over) { if (over && m.streak >= 2 && last !== 'sig') { m.mem.pose = true; m.drop() } else if (over && out === 2 && (last === 'boot' || last === 'round') && !m.wall) { m.drop(); m.start([away(2.35, 18)]) } },
  habit(m) {
    if (m.ready && !m.quiet && m.d < 2.4 && m.d > 1.25 && !m.down && m.habit('coil', 110)) return m.trap('throw') ? [tell('coil', m.ticks('coil')), go(1.3, 24), hit('throw')] : [tell('coil', m.ticks('coil')), hit('sig')]
    if (m.mem.pose) { m.mem.pose = false; if (m.d < 2.1 && !m.down && m.habit('pose', 0)) return [away(1.95, 8), tell('pose', m.ticks('pose'))] }
  },
  siege(m) { return m.chance(.3) ? [go(1.38, 50), LO(), hit('sweep')] : null },
  decide(m) {
    const { d } = m; if (m.wall && d < 2) return m.chance(.5) ? [hold(GUARD, 16), J(), then('jab'), only('hit'), go(1.4, 20)] : [J(), then('jab'), then('jab')]
    if (d > 1.75 && !m.chance(.72 - (m.hurt ? .1 : 0))) return d < 2.3 ? m.pick([[30, 'boot', [go(1.86, 14), hit('boot')]], [m.ahead ? 45 : 14, 'round', [go(2.15, 10), hit('round')]]]) : null
    const third = m.behind || m.hurt, act = m.pick([
      [46, 'jab', third ? [J(), then('jab'), then('jab')] : m.ready && m.level && m.chance(.4) ? [J(), then('jab'), then('sig')] : [J(), then('jab')]],
      [m.high ? 30 : 8, 'sweep', [LO(), then('low'), then('sweep')]], [m.high ? 26 : 9, 'throw', [go(1.35, 10), hit('throw')]],
      [m.ahead ? 26 : 9, 'backfist', [hit('backfist')]], [m.ahead ? 20 : 6, 'round', [hit('round')]], [12, 'low', [LO(), then('jab')]]])
    return [go(1.36, 34), ...act, away(2.2, 22)]
  },
  defend(m, k) { return m.chance(.3) && !m.wall && k !== 'sig' ? [away(2.4, 14)] : null },
  counter(m, k, left) { return left >= 7 && m.d < 1.4 && m.can('throw') && m.chance(.25) ? [hit('throw')] : null },
  mash(m, k) { return m.d > 1.75 && m.comes ? [meet(m.chance(.75) ? 'boot' : 'round')] : k !== 'throw' && !m.wall && m.chance(.35) ? [bait(k)] : null },
  answer(m) { return m.chance(.35) ? [away(2.3, 18)] : null },
}

const ronin = { // long nothing, one blow
  option: m => m.d > 2.1 && m.chance(m.level ? .4 : .2) ? 'hold' : null, // the held breath
  rivals: { 9: 'arc' }, near: 'low', mid: 'sweep', mid2: 'boot', air: 'guard', duck: 0.3, keep: [2.3, 2.6], every: 14, step: 12, guard: 58, punish: 48, sees: 110, quiet: 30, late: true, instead: ['sweep', 'boot'], tells: { guard: [60, 50, 42], thumb: [12, 11, 7] },
  habit(m) {
    if (m.down) return null // he never strikes before you stand
    const bored = (m.ahead ? 45 : 90) * (m.level === 1 ? 1.7 : 1); m.fidget = Math.min(1, m.calm / bored) // the thumb, for picture and sound
    if (m.calm > bored && m.habit('thumb', [320, 560, 320][m.level])) return [go(1.72, 40), tell('thumb', m.ticks('thumb')), hit('sweep')] // always the sweep: this is the one you can jump over
    if (m.comes && m.d < 2.2 && m.d > 1.5 && m.habit('guard', 170)) return m.level === 2 && (m.count.throw || 0) >= 2 && m.trap() ? [tell('guard', 10, GUARD), hit('sweep')] : [tell('guard', m.ticks('guard'), GUARD)]
  },
  // the answer to haste: a normal high or middle blow that arrives while his hand is on the hilt is turned aside
  defend(m, k, left) { return m.ready && k !== 'low' && k !== 'sweep' && k !== 'throw' && k !== 'sig' && MOVE[k].keys && left >= 5 && left <= 11 && m.chance([.1, .3, .5][m.level]) ? [hit('sig')] : null },
  siege(m) { return m.pick([[28, 'sweep', [go(1.72, 40), hit('sweep')]], [40, 'throw', m.can('throw') ? [go(1.4, 50), hit('throw')] : [go(1.4, 40), LO(), then('low')]], [32, 'wait', [away(2.4, 20)]]]) },
  decide(m) {
    const { d } = m; if (m.down) return [away(2.5, 10)]
    if (m.ready && d > 2.7 && d < 5.4 && (m.comes || m.retreat > 2 || d > 3.6) && m.chance([.4, .3, .64][m.level])) return [hit('sig')]
    if (m.wall && d < 2) return [hold(GUARD, 24), hit(m.chance(.5) ? 'sweep' : 'low')]
    if (d < 1.95) return m.pick([[26, 'sweep', [hit('sweep')]], [m.high ? 30 : 8, 'throw', [go(1.4, 14), hit('throw')]], [24, 'boot', [hit('boot')]], [m.ready ? 16 : 0, 'arc', [away(2.1, 8), hit('sig')]], [d < 1.5 ? 24 : 0, 'low', [LO(), then('low'), ...(m.ready && m.level ? [then('sig')] : [])]], [22, 'step', [away(2.4, 16)]]])
    if (m.high && m.guards > 40) return [go(1.4, 40), hit('throw')]
    return m.chance((m.ahead ? .5 : .32) * [1, .35, 1][m.level]) ? m.pick([[32, 'sweep', [go(1.72, 30), hit('sweep')]], [m.ready ? 34 : 0, 'arc', [hit('sig')]], [22, 'round', [go(2.15, 20), hit('round')]], [24, 'boot', [go(1.85, 20), hit('boot')]]]) : null
  },
  counter(m, k, left) { return left >= 14 && m.ready && (m.d > 1.76 || m.chance(.3)) ? [hit('sig')] : left >= 13 && m.d < 1.76 ? [hit(m.chance(.68) ? 'sweep' : 'boot')] : left >= 6 && m.d < 1.42 ? [LO(), then('low'), ...(m.ready ? [then('sig')] : [])] : null },
  // waits for it behind the guard; under a jab he sweeps
  mash(m, k) { if (m.d > 1.8) return m.ready && m.d > 2 && m.chance(.4) ? [hit('sig')] : m.comes ? [meet(m.chance(.5) ? 'sweep' : 'boot')] : null
    return k === 'throw' ? null : MOVE[k].high && k !== 'boot' && m.d > 1.35 && m.chance(.4) ? [hit('sweep')] : [guard(k)] },
  rest(m) { return m.d > 2.15 || m.high || !m.level ? 0 : m.sway < (m.count.throw ? 0 : m.level > 1 ? .65 : .2) ? m.guardKeys(m.lastKind) : m.wall ? 0 : BACK }, // he waits, but not with his arms down
  feet(m) { return m.down ? m.feet([2.5, 2.9]) : m.feet(m.behind && !m.hurt ? [1.95, 2.2] : this.keep) },
}

const halo = { // pause, flight, one blow, away again
  option: m => m.chance(.6) ? 'kick' : 'back', // an encore, or she lands well away
  rivals: { 8: 'empty' }, near: 'jab', mid: 'boot', air: 'upper', hops: true, duck: 0.1, keep: [3.1, 3.8], every: 18, step: 12, guard: 15, punish: 30, quiet: 18, tells: { encore: [12, 8, 8] },
  habit(m) {
    if (m.mem.dive && !m.down && !m.quiet && m.d > 2.5 && m.d < 3.6) { m.mem.dive--
      if (m.habit('encore', [300, 200, 160][m.level])) return m.trap('throw') ? [tell('encore', m.ticks('encore')), leap(FWD, { short: 1.5 }), go(1.36, 12), hit('throw')] : [tell('encore', m.ticks('encore')), leap(FWD, { kick: 'dive', at: -.075, short: .2, reach: .9 })] }
  },
  after(m, last, out) { if (last === 'dive' && out === 1) m.mem.dive = 1 },
  siege(m) { return m.d > 2.2 && m.can('jump') ? [leap(FWD, { short: 1.4 }), go(1.4, 14), hit('throw')] : m.chance(.5) ? null : [go(1.72, 40), hit('sweep')] },
  decide(m) {
    const { d } = m, dive = [leap(FWD, { kick: 'dive', at: m.chance(.5) ? .02 : -.04 }), ...(m.chance(.6) ? [leap(BACK)] : [away(3.2, 34)])], flee = [leap(BACK)]
    if (!m.can('jump')) return m.ready && d < 1.5 ? [hit('sig')] : d < 1.5 ? [LO(), then('low')] : [go(1.45, 30), hit('sig')]
    if (m.wall && d < 2) return m.ready && d < 1.45 ? [hit('sig')] : [leap(FWD, {})]
    if (d < 1.5) return m.pick([[m.ready ? 42 : 0, 'sig', [hit('sig')]], [40, 'flee', flee], [m.high ? 26 : 10, 'throw', [hit('throw')]], [18, 'jab', [J(), then('jab'), ...(m.ready ? [then('sig')] : [leap(BACK)])]], [10, 'low', [LO(), then('sweep')]]])
    if (d < 2.3) return m.pick([[44, 'flee', flee], [22, 'away', [away(3.2, 30)]], [5, 'boot', [go(1.86, 10), hit('boot'), leap(BACK)]], [26, 'dive', dive], [10, 'round', [hit('round'), leap(BACK)]]])
    if (m.foeWall || m.retreat > 12) return d < 3.6 ? dive : [go(3.2, 40), ...dive] // whoever runs from her is only further below
    return m.chance(m.behind ? .85 : .62) ? m.pick([[66, 'dive', dive], [m.high ? 34 : 14, 'empty', [leap(FWD, { short: 1.45 }), go(1.4, 14), hit('throw')]], [12, 'airjab', [leap(FWD, { kick: 'airjab', at: -.03 })]]]) : null
  },
  swap(m, plan) { if (!m.can('jump') || m.seen.dur && m.chance(.5)) return null; const i = plan.findIndex(s => s.name === 'boot' && !s.then); if (i < 0 || !m.chance(.75)) return null
    return m.d < 1.75 ? [leap(BACK)] : m.high && m.chance(.4) ? [leap(FWD, { short: 1.45 }), go(1.4, 14), hit('throw')] : m.d < 3.6 ? [leap(FWD, { kick: 'dive', at: .02 }), leap(BACK)] : null },
  defend(m, k) { return m.pushed && m.chance(.4) || m.chance(.35) ? [leap(BACK)] : null },
  answer(m) { return m.d < 1.5 && m.ready && m.chance(.4) ? [hit('sig')] : m.chance(.4) ? [leap(BACK)] : null },
  mash(m, k) { const { d } = m; if (!m.can('jump')) return null
    if (d < 1.45 && m.ready && k !== 'sweep' && m.chance(.4)) return [hit('sig')]
    return d < 1.9 ? k === 'sweep' && m.chance(.6) ? [leap(FWD, { kick: 'dive', at: 0 })] : m.wall ? null : m.chance(.5) ? [leap(BACK)] : null : d < 3.4 ? [leap(FWD, { kick: 'dive', at: m.chance(.5) ? .02 : -.04 })] : null },
  rest(m) { return m.d < 3 && !m.wall ? BACK : 0 },
  feet(m) { return m.feet(m.hurt ? [2.5, 3.1] : this.keep) },
}

const titan = { // step, guard, step, grab
  option: m => m.d < 2 && m.d > 1.25 ? 'fwd' : null, // steps into it: the fists
  near: 'throw', mid: 'boot', air: 'guard', duck: 0.15, keep: [1.2, 1.55], every: 22, step: 17, guard: 55, punish: 50, quiet: 20, instead: ['boot', 'headbutt'], tells: { hand: [36, 26, 20] },
  after(m, last, out) { const q = m.mem; if (last === 'throw' && out === 1) { q.sorry = true; q.twice = m.t - (q.threw || -999) < 260; q.threw = m.t; m.drop() } },
  habit(m) { const off = m.foe.arms + m.foe.legs + m.foe.head; if (off > (m.mem.off || 0)) m.mem.sorry = true; m.mem.off = off; if (m.mem.sorry && !m.down) { m.mem.sorry = false; if (m.habit('hand', 0) || m.mem.twice) return [tell('hand', m.level === 2 && m.behind ? 16 : m.ticks('hand'))] } },
  decide(m) {
    const { d } = m, soft = m.ahead ? .55 : m.behind ? 1.25 : 1
    if (m.down) return d > 2.4 ? [go(1.9, 20)] : null
    if (m.ready && d > 2.2 && d < 4.5 && m.chance((d > 2.9 ? .42 : .2) * soft + (m.hurt ? .15 : 0))) return [hit('sig')]
    if (d > 1.95) return m.chance(.45) ? [go(Math.max(1.3, d - .4), 16), hold(GUARD, 12)] : [go(1.42, 60)]
    if (!m.can('throw')) return m.pick([[40, 'boot', [hit('boot'), ...(m.ready ? [then('sig')] : [])]], [m.ready ? 24 : 0, 'sig', [hit('sig')]], [20, 'low', [LO()]], [20, 'headbutt', [hit('headbutt')]]])
    if (!m.chance(.72 * soft)) return [hold(GUARD, 22)]
    return m.pick([[44, 'throw', [hold(GUARD, 6), go(1.4, 16), hit('throw')]], [24, 'boot', [hit('boot'), ...(m.ready ? [{ ...then('sig'), late: 1 }] : [])]], [d < 1.5 ? 20 : 0, 'jab', [J(), then('low')]], [m.ready ? 8 : 0, 'sig', [hit('sig')]], [d < 1.5 ? 12 : 0, 'low', [LO()]], [d < 1.5 && !m.high ? 12 : 0, 'headbutt', [hit('headbutt')]]])
  },
  counter(m, k, left) { return left >= 7 && m.d < 1.44 && m.can('throw') ? [hit('throw')] : left >= 12 && m.d < 1.86 ? [hit('boot')] : null },
  mash(m, k) { return m.d > 1.8 && m.comes ? [meet('boot')] : null }, // his own way is the ordinary one: guard, then grab
  rest(m) { return m.d < 1.9 && !m.high && m.sway < .6 && m.level ? GUARD : 0 },
}

const viper = { // slow, slow, very fast
  option: m => m.wall || m.chance(.4) ? 'fwd' : null, // up behind you
  rivals: { 1: 'low2' }, near: 'low', mid: 'sweep', mid2: 'boot', air: 'away', duck: 0.4, keep: [2, 2.4], every: 12, step: 14, guard: 10, punish: 45, quiet: 16, crouch: true, instead: ['sweep', 'boot', 'low'], tells: { slide: [18, 15, 13], hood: [32, 26, 22] },
  after(m, last, out) { if (last === 'low' && (!out || m.perfect)) { m.mem.hood = true; m.drop() } },
  habit(m) {
    if (m.mem.hood) { m.mem.hood = false; if (m.habit('hood', 0)) return [tell('hood', m.ticks('hood'))] }
    if (m.ready && m.retreat > (m.level ? 5 : 1) && m.d > 1.6 && m.d < 2.5 && m.habit('slide', 70)) return m.trap('throw') ? [tell('slide', m.ticks('slide')), hold(0, 6), go(1.38, 26), hit('throw')] : [tell('slide', m.ticks('slide')), hit('sig')]
  },
  siege(m) { return m.ready && m.d < 2.4 && m.chance(.5) ? [hit('sig')] : m.chance(.75) ? [go(1.72, 40), hit('sweep')] : null },
  decide(m) {
    const { d } = m; if (m.wall && d < 2) return m.ready ? [hit('sig')] : [LO(), then('low'), away(2.2, 20)]
    if (m.down) return null
    const bite = m.pick([[34, 'low', m.ahead ? [LO(), then('jab')] : [LO()]], [(m.level ? 40 : 10) + (m.behind ? 25 : 0), 'low2', [LO(), then('low'), ...(m.ready ? [then('sig')] : [])]], [10, 'jab', [J(), then('low')]], [m.high ? 22 : 6, 'throw', [go(1.36, 8), hit('throw')]], [m.high ? 22 : 10, 'sweep', [hit('sweep')]]])
    if (m.hurt) return m.chance(.4) ? [go(1.42, 26), LO(), away(2.5, 26)] : null
    if (m.ready && d < 2.4 && d > 1.5 && m.high && m.chance(.4)) return [hit('sig')]
    return m.chance(m.ahead ? .72 : .58) || d < 1.6 ? [go(1.4, 26), ...bite, away(2.15, 22)] : null
  },
  open(m) { return m.pick([[30, 'low', [go(1.4, 40), LO(), away(2.2, 22)]], [24, 'sweep', [go(1.72, 40), hit('sweep'), away(2.3, 20)]], [24, 'feint', [go(1.7, 40), away(2.4, 20), go(1.4, 30), LO(), then('low')]], [22, 'sig', [go(2.3, 40), tell('slide', m.ticks('slide')), hit('sig')]]]) },
  defend(m, k, left) { return m.ready && MOVE[k].high && left > 2 && left < 11 ? [hit('sig')] : m.chance(.45) && !m.wall ? [away(2.6, 16)] : null },
  counter(m, k, left) { return m.d < 1.44 ? [LO(), then('low'), ...(m.ready ? [then('sig')] : [])] : left > 8 && m.ready && m.d < 2.4 ? [hit('sig')] : null },
  mash(m, k) { return m.ready && MOVE[k].high && m.d < 2.3 && m.chance(.5) ? [hit('sig')] : m.d > 1.75 && m.comes ? [meet(m.chance(.6) ? 'sweep' : 'boot')] : k !== 'throw' && !m.wall && m.chance(.6) ? [bait(k)] : null },
  answer(m) { return m.chance(.6) ? [away(2.3, 20)] : null },
  feet(m) { const w = m.t % 74; return m.d < 2.5 && m.d > 1.95 && !m.high ? w < 16 ? FWD : w > 37 && w < 53 ? BACK : 0 : m.feet(m.hurt ? [2.4, 2.75] : this.keep) },
}

const echo = { // light, in threes, never quiet
  option: m => m.wall || m.chance(.45) ? 'fwd' : null, // over your head
  rivals: { 0: 'show' }, near: 'low', mid: 'boot', mid2: 'round', air: 'away', hops: true, duck: 0.4, keep: [1.4, 3], every: 9, step: 9, guard: 5, punish: 35, quiet: 8, instead: ['boot', 'low'], tells: { silence: [37, 47, 57], three: [12, 12, 12] },
  after(m, last, out, over) { if (over && out === 2 && (last === 'boot' || last === 'round')) { m.drop(); m.start([m.can('jump') && m.chance(.6) ? leap(m.wall ? FWD : BACK) : away(2.7, 16)]) } },
  habit(m) { if (m.ready && m.calm > 14 && m.d < 2.3 && (m.high || m.seen.act === 0) && m.habit('silence', 60)) return [tell('silence', m.ticks('silence')), hit('sig')] },
  siege(m) { return m.chance(.75) ? [go(1.72, 40), hit('sweep')] : null },
  decide(m) {
    const { d } = m, boot = m.chance(.36) && m.can('jump') ? m.chance(.5) ? [leap(FWD, { kick: 'dive', back: true })] : [go(1.45, 20), J(), ...(m.ready && m.level ? [then('sig')] : [then('low')])] : [go(1.7, 24), ...(m.chance(m.L.habit) ? [tell('three', m.trap() ? 18 : m.ticks('three'))] : []), hit('boot')]
    if (!m.can('jump')) return d < 1.5 ? [LO(), then('low')] : [go(1.45, 24), J()]
    if (m.down) return m.chance(.3) ? [leap(BACK)] : null
    if (m.wall && d < 2) return [leap(FWD, {})]
    if (d < 1.55) return m.pick([[20, 'low', [LO(), then('jab')]], [22, 'jab', [J(), ...(m.ready && m.level ? [then('sig')] : [then('boot')])]], [22, 'back', [leap(BACK)]], [22, 'step', [away(2, 14)]], [14, 'boot', [hit('boot')]], [m.high ? 14 : 3, 'throw', [hit('throw')]], [14, 'horse', [leap(FWD, { kick: 'dive', back: true })]]])
    if (d < 2.4) return m.pick([[40, 'boot', boot], [m.hurt ? 4 : 17, 'dive', [leap(FWD, { kick: 'dive' })]], [m.hurt ? 0 : 13, 'horse', [leap(FWD, { kick: 'dive', back: true })]], [m.ahead ? 16 : 5, 'show', [leap(0)]], [14, 'jab', [go(1.45, 14), J(), then('low')]], [10, 'sweep', [go(1.7, 14), hit('sweep')]], [12, 'in', [go(1.5, 14)]], [10, 'out', [away(2.8, 14)]]])
    return m.pick([[34, 'in', [go(1.9, 24)]], [m.hurt ? 6 : 26, 'dive', [leap(FWD, { kick: 'dive' })]], [30, 'boot', boot], [m.ahead ? 14 : 3, 'show', [leap(0)]]])
  },
  defend(m) { return m.chance(.55) ? [leap(BACK)] : [away(2.6, 12)] },
  answer(m) { return m.chance(.4) ? [leap(BACK)] : null },
  // over it, and a kick on the way down
  mash(m, k) { const { d } = m; if (!m.can('jump')) return null; return d < 2.1 && k !== 'upper' && m.chance(k === 'sweep' ? .75 : .35) ? [leap(m.chance(.5) || m.wall ? FWD : 0, { kick: 'dive', at: .03, back: m.chance(.3) && d < 1.6 })] : d > 1.75 && m.comes ? [meet('boot')] : null },
  feet(m) { const w = m.t % 36; return m.d > 2.6 ? FWD : m.d < 1.5 && !m.wall ? BACK : w < 8 ? FWD : w > 17 && w < 26 ? BACK : 0 },
}

const frost = { // by the form
  option: m => m.d < 2.7 ? 'back' : null, // the marked area goes where you will come
  near: 'upper', mid: 'boot', air: 'upper', duck: 0.4, keep: [3.2, 4.4], every: 8, step: 14, guard: 60, punish: 50, wise: 1.8, quiet: 22, tells: { warning: [22, 20, 14], nod: [20, 14, 8], interrupted: [10, 10, 10] },
  habit() { return null },
  siege(m) { return m.chance(.6) ? [go(1.72, 40), hit('sweep')] : null },
  two(m, nod) { return [go(1.24, 64, true), tell('nod', nod), hit('upper', { flow: m.ready && m.level > 0, long: 1.7 }), ...(m.ready && m.level && m.chance(.5) ? [then('sig')] : [])] },
  after(m, last, out) { if (last === 'boot') m.mem.two = m.t; else if (last === 'upper') m.mem.two = 0 },
  answer(m) { return m.mem.two && m.t - m.mem.two < 130 && m.can('upper') && m.d < 2.6 ? this.two(m, m.ticks('nod')) : null },
  open(m) { return m.chance(.35) ? this.decide(m, true) : [m.chance(.5) ? go(m.int(20, 28) / 10, 30, true) : hold(0, m.int(1, 24)), ...this.decide(m)] }, // form B first, or form A from another distance
  decide(m, short) {
    const q = m.mem, { d } = m, nod = m.level === 2 ? m.int(8, 13) : m.ticks('nod'); q.forms = q.forms || 0
    if (m.wall && d < 1.6) return [hold(GUARD, 18), hit('upper')]
    if (m.down && !m.ahead) return null
    if (!m.can('upper')) return [go(1.84, 60), hit('boot'), go(1.55, 30), hit('headbutt')] // no arms: no form
    const rest = d2 => [go(d2, 60), hit('boot', { flow: true }), ...this.two(m, nod)]
    q.forms++; if (m.hurt) return rest(1.84)
    if (m.level === 2 && m.chance(.25)) return [go(1.75, 60), hit('sweep'), ...rest(1.84)]
    if (m.level && m.chance(.2)) return [go(1.9, 60), hold(GUARD, 16), ...rest(1.84)]
    if (m.high && m.guards > 50 && m.chance(.3)) return [go(1.4, 60), hit('throw'), ...rest(1.84)]
    return m.ready && !short && d > 1.5 && d < 4.9 ? [hit('sig'), ...rest(1.84)] : [tell('warning', m.behind ? 10 : m.ticks('warning')), ...rest(1.84)]
  },
  // the form is interrupted: flat hand from behind the guard, the blow is taken as prescribed, then the form goes on at step two
  mash(m, k) { return m.d > 1.75 ? null : k === 'throw' ? null : m.d < 2.1 && m.habit('interrupted', 420) ? [tell('interrupted', 10, GUARD), guard(k)] : [guard(k)] },
  counter(m, k, left) { return m.d < 1.34 && left >= 9 ? [hit('upper'), ...(m.ready ? [then('sig')] : [])] : m.d < 1.86 && left >= 12 ? m.sure === 2 && m.chance(.7) ? [hit('boot')] : [hit('boot'), go(1.2, 34, true), tell('nod', m.ticks('nod')), hit('upper')] : null },
}

const anubis = { // glides between two long stops
  option: m => m.wall || m.hurt && m.d < 1.7 || m.chance(.12) ? 'back' : m.chance([.1, .25, .4][m.level]) ? 'hold' : null, // too light, or he lets you wait
  rivals: { 9: 'throw' }, near: 'throw', mid: 'boot', mid2: 'round', air: 'guard', duck: 0.2, keep: [2.3, 2.7], every: 20, step: 13, guard: 45, punish: 45, quiet: 24, tells: { palm: [34, 28, 22], hands: [18, 14, 12] },
  habit(m) {
    if (!m.ready || m.quiet || m.d > 2.72 || m.d < 1.7 || m.down) return null
    if (m.t - m.usedSig < 60 && m.usedSig || m.chance(.06)) if (m.habit('palm', 90)) return m.trap() ? [tell('palm', m.ticks('palm')), hold(GUARD, 26), J()] : [tell('palm', m.ticks('palm')), hit('sig'), only('hit'), ...this.grab(m)]
  },
  swap(m, plan) { if (m.seen.dur) return null; const i = plan.findIndex(s => s.name === 'boot' && !s.then); if (i < 0 || !m.chance(.6) || m.d > 2.4) return null
    return m.can('throw') && m.chance(.8) ? [go(1.36, 30), ...(m.chance(m.L.habit) ? [tell('hands', m.ticks('hands'))] : []), hit('throw')] : m.can('low') ? [go(1.36, 24), LO(), then('low')] : null },
  grab(m) { return m.foe.y > .2 && m.d < 1.6 ? [hit('upper')] : [go(1.38, 26), hit('throw')] },
  siege(m) { return !m.can('throw') ? null : [go(1.36, 50), tell('hands', m.ticks('hands')), hit('throw')] },
  decide(m) {
    const { d } = m, rude = m.behind || m.hurt, open = !m.can('throw') ? m.can('low') && m.chance(.6) ? [go(1.38, 34), LO(), then('low')] : [go(2.1, 34), hit(m.chance(.4) ? 'boot' : 'round')] : [go(1.36, 34), ...(m.chance(m.L.habit) ? [tell('hands', m.ticks('hands'))] : []), hit('throw')]
    if (m.down) return null
    if (m.wall && d < 1.9) return [go(1.36, 14), hit('throw')]
    if (d < 1.9) return m.pick([[30, 'throw', open], [22, 'low', [LO(), then('low'), ...(m.ready && m.level ? [then('sig')] : [])]], [12, 'jab', [J(), then('jab')]], [7, 'boot', [hit('boot')]], [m.ready ? 16 : 0, 'well', [hit('sig'), only('hit'), go(1.3, 20), hit('upper')]], [32, 'out', [away(2.45, 26)]]])
    return m.chance(m.ahead ? .3 : rude ? .62 : .42) ? m.pick([[44, 'throw', rude ? [...open, only('hit'), go(1.36, 40), hit('throw')] : open], [9, 'boot', [go(1.86, 20), hit('boot')]], [m.ready && d < 2.72 ? 20 : 0, 'well', [hit('sig'), only('hit'), go(1.3, 20), hit('upper')]], [18, 'round', [go(2.15, 14), hit('round')]], [16, 'low', [go(1.4, 30), LO(), then('low')]]]) : null
  },
  counter(m, k, left) { return m.chance(.5) ? [away(2.45, 20)] : left >= 7 && m.d < 1.44 && m.can('throw') ? [hit('throw')] : null },
  open(m) { return m.chance(.5) ? this.decide(m) : m.pick([[30, 'wait', [hold(0, 40)]], [30, 'throw', [go(1.36, 60), tell('hands', m.ticks('hands')), hit('throw')]], [24, 'round', [go(2.15, 40), hit('round')]]]) },
  // guards once, then steps out of reach and lets it come
  mash(m, k) { if (m.d > 1.8) return m.ready && m.d < 2.6 && m.chance(.35) ? [hit('sig'), only('hit'), ...this.grab(m)] : m.comes ? [meet(m.chance(.6) ? 'boot' : 'round')] : null
    if (k === 'throw') return null; m.mem.once = !m.mem.once; return m.mem.once || m.wall ? [guard(k)] : [away(2.45, 22)] },
  answer(m) { return m.hurt && m.ready && m.d < 2.7 && m.chance(.4) ? [tell('palm', m.ticks('palm')), hit('sig'), only('hit'), ...this.grab(m)] : null },
}

const brass = { // a slow train
  option: m => m.d > 1.45 ? 'fwd' : null,
  rivals: { 3: 'headbutt' }, near: 'headbutt', mid: 'boot', mid2: 'headbutt', air: 'guard', duck: 0.05, keep: [1.14, 1.38], every: 22, step: 13, guard: 20, punish: 40, quiet: 12, never: true, highOnly: true, instead: ['headbutt', 'boot'], tells: { point: [12, 10, 9], clank: [30, 24, 20] },
  red: m => m.ready && m.blows + (m.mem.stoked || 0) - (m.mem.from || 0) >= 4, // what a guard has stopped warms him twice
  after(m, last, out) { const q = m.mem; if (last === 'sig') { q.from = m.blows + (q.stoked || 0); q.insults = 0 } else if (out === 2) { q.insults = (q.insults || 0) + 1; q.stoked = (q.stoked || 0) + 1 } }, // a hit in between does not make up for it
  habit(m) {
    const q = m.mem; m.fidget = Math.min(1, (m.blows + (q.stoked || 0) - (q.from || 0)) / 4) * (m.ready ? 1 : .8) // the needle, for the picture
    if (q.insults >= (m.level ? 2 : 1) && this.red(m) && m.d < 1.8) { q.insults = 0; if (m.habit('point', 0)) return m.trap('throw') ? [tell('point', m.ticks('point')), go(1.38, 14), hit('throw')] : [tell('point', m.ticks('point')), hit('sig')] }
  },
  siege(m) { return m.chance(.5) ? [go(1.5, 40), hit('headbutt'), go(1.5, 20), hit('headbutt')] : null },
  decide(m) {
    const { d } = m; if (d > 2.1) return m.chance(.1) ? [go(2.1, 30), hit('round')] : null
    if (d > 1.62) return m.retreat ? [hit('boot')] : m.pick([[40, 'boot', [hit('boot')]], [50, 'in', [go(1.4, 14)]], [m.ahead ? 14 : 4, 'round', [hit('round')]]])
    if (this.red(m) && m.level && m.chance(.35)) return [J(), then('sig')]
    if (m.wall) return [hit('headbutt')]
    if (!m.chance(.8)) return m.chance(.5) ? [tell('clank', m.ticks('clank'), GUARD)] : null
    return m.pick([[m.ahead ? 14 : 34, 'jab', [J()]], [m.behind ? 34 : 8, 'jabs', [J(), then('jab')]], [m.ahead ? 40 : 28, 'headbutt', [hit('headbutt')]], [m.ahead ? 24 : 12, 'boot', [hit('boot')]], [m.high ? 40 : 9, 'throw', [go(1.4, 8), hit('throw')]], [8, 'backfist', [hit('backfist')]]])
  },
  // a sweep is no reason to stop: walks in and throws, or the head comes first
  mash(m, k) { if (k !== 'sweep') return m.d > 1.6 && m.comes ? [meet('boot')] : null
    return m.can('throw') && m.d < 1.44 && m.chance(.6) ? [hit('throw')] : m.d < 1.5 ? [J(), then('jab')] : m.comes && m.chance(.4) ? [meet(m.chance(.5) ? 'headbutt' : 'boot')] : [go(1.42, 20), hit(m.can('throw') && m.chance(.7) ? 'throw' : 'jab')] },
  counter(m, k, left) { return left >= 12 && m.d < 1.55 ? [hit('headbutt')] : left >= 6 && m.d < 1.5 ? [J(), then('jab')] : null },
}

const onyx = { // bursts of three
  option: () => 'again', // up, then down
  rivals: { 0: 'backfist', 7: 'throw' }, near: 'upper', mid: 'backfist', mid2: 'round', air: 'upper', duck: 0.9, keep: [1.2, 1.7], every: 10, step: 9, guard: 32, punish: 45, quiet: 6, never: true, crouch: true, instead: ['headbutt', 'boot'], tells: { answer: [12, 10, 8] },
  touched(m, hurt) { m.mem.touched = hurt ? 2 : 1 },
  habit(m) {
    if (m.mem.touched) { const real = m.mem.touched > 1; m.mem.touched = 0; if (m.me.hp > 52.5 && m.d < 2.1 && (real || !m.level) && m.habit('answer', m.level ? 100 : 40)) return [tell('answer', m.ticks('answer')), m.ready && m.trap('sig') ? hit('sig') : hit('upper')] }
  },
  siege(m) { return m.chance(.6) ? [go(1.72, 40), hit('sweep')] : null },
  decide(m) {
    const { d } = m, q = m.mem, uneven = m.foe.arms > 0, wild = m.hurt; if (m.down) return d > 2.2 ? [go(1.8, 30)] : null
    if (wild && !q.wild) { q.wild = true; return [hold(0, 15)] } // it gets quiet, then dangerous
    if (m.ready && d > 1.5 && d < 2.65 && m.chance(m.high ? .15 : wild ? .65 : .5)) return [hit('sig')]
    const up = () => [go(1.32, 12), hit('upper'), ...(m.ready ? [then('sig')] : [])]
    if (wild) return m.wall && m.ready ? [hit('sig')] : m.pick([[52, 'upper', up()], [14, 'low', [LO(), then('low')]], [m.high ? 30 : 6, 'throw', [go(1.38, 12), hit('throw')]], [18, 'wait', [hold(0, 15)]]])
    if (d > 1.9) return m.chance(.8) ? [go(1.75, 30)] : [go(2.15, 10), hit('round')]
    if (m.me.arms === 2) return [...m.pick([[60, 'headbutt', [go(1.55, 20), hit('headbutt')]], [m.high ? 45 : 24, 'sweep', [go(1.7, 20), hit('sweep')]], [20, 'boot', [hit('boot')]]]), hold(0, 6)] // headbutt after headbutt
    const one = () => uneven ? m.pick([[44, 'low', [go(1.36, 12), LO(), then('low'), then('low')]], [30, 'sweep', [hit('sweep')]], [22, 'upper', up()], [m.high ? 30 : 5, 'throw', [hit('throw')]]])
      : m.pick([[m.high ? 16 : 40, 'backfist', [go(1.74, 14), hit('backfist')]], [m.ready ? 34 : 0, 'claw', [hit('sig')]], [m.high ? 14 : 28, 'upper', up()], [26, 'jab', [go(1.42, 12), J(), then('low'), then('jab')]], [m.high ? 26 : 8, 'sweep', [hit('sweep')]], [m.high ? 34 : 6, 'throw', [go(1.4, 8), hit('throw')]]])
    const low = n => hold(DOWN, m.behind ? 2 : m.int(4, n)) // between blows it hangs close to the ground, under the high ones
    return [low(12), ...one(), low(12), go(1.6, 14), ...one(), low(12), go(1.6, 14), ...one(), hold(DOWN, m.level === 2 ? m.int(6, 16) : m.level ? m.int(26, 46) : m.int(24, 40))]
  },
  open(m) { return [hold(0, m.int(7, 24)), ...m.pick([[34, 'claw', [go(2.6, 26, true), hit('sig')]], [34, 'backfist', [go(1.74, 34, true), hit('backfist'), go(1.4, 14), hit('upper')]], [32, 'jab', [go(1.42, 34, true), J(), then('low'), then('jab')]]])] },
  // no guard: it sinks under high blows and comes up with the horn, or strikes at the same moment; only a second sweep is guarded
  defend(m, k) { return MOVE[k].high ? [{ op: 'duck', kind: k }] : k === 'sweep' ? null : [hit('jab')] },
  mash(m, k) { return k === 'sweep' ? m.d < 1.9 ? [guard(k)] : m.ready ? [hit('sig')] : m.comes ? [meet('backfist')] : null : k === 'throw' ? null : MOVE[k].high && m.d < 1.8 ? [duck(k)] : null },
  counter(m, k, left) { return left >= 11 && m.ready && (k === 'sweep' || m.d > 1.4) ? [hit('sig')] : null },
  feet(m) { return m.d > 1.34 ? FWD : 0 },
}
export const ROBOTS = [volt, ronin, halo, titan, viper, echo, frost, anubis, brass, onyx]
// per robot: [pace, cover, sense, polite] at Easy, Normal, Hard
export const TUNE = [
  [[1.778, 0.4, 0.497, 0.389, 0.907], [2.094, 0.353, 0.417, 0.196, 0.612], [2.3, 0, 0.38, 0.411, 0.5]], // volt
  [[1.095, 0.037, 0.549, 0.327, 1.087], [1.103, 0, 0.3, 0.21, 1.138], [1.471, 0.275, 0.36, 0.8, 0.612]], // ronin
  [[1.105, 0.4, 2.2, 0.114, 0.988], [1.243, 0.348, 2.194, 0, 0.5], [2.193, 0.309, 2.063, 0.629, 0.919]], // halo
  [[0.798, 0.243, 0.3, 0.8, 0.5], [1.934, 0.4, 0.335, 0.021, 0.626], [2.3, 0.106, 0.3, 0.46, 1.9]], // titan
  [[1.571, 0.4, 0.3, 0.256, 0.836], [1.053, 0, 0.387, 0.8, 1.031], [2.3, 0, 0.841, 0.777, 1.9]], // viper
  [[0.93, 0, 2.2, 0.595, 0.5], [0.773, 0.249, 0.899, 0.151, 0.769], [0.6, 0.296, 2.2, 0.169, 1.746]], // echo
  [[2.111, 0.4, 2.2, 0.8, 1.607], [2.09, 0.224, 1.711, 0.8, 0.521], [2.3, 0.035, 0.3, 0.8, 0.879]], // frost
  [[1.433, 0.4, 0.505, 0.8, 1.346], [2.3, 0.4, 0.338, 0.316, 0.5], [2.3, 0.326, 0.3, 0.66, 0.744]], // anubis
  [[1.41, 0.324, 1.824, 0, 0.5], [1.598, 0.4, 1.328, 0.032, 1.283], [0.639, 0.4, 0.313, 0.8, 0.675]], // brass
  [[2.3, 0, 0.62, 0.618, 0.5], [1.872, 0, 0.978, 0.493, 0.773], [2.131, 0.166, 0.75, 0.495, 0.964]], // onyx
]
ROBOTS.forEach((r, i) => { r.tune = TUNE[i] })
