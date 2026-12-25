// Guard, low block and duck need somebody who strikes. While one of the three rows is chosen the small one winds up, plain to see, and comes: with a flying
// punch over the fists at the face, in a slide with the boot at the front shin, or with a wide swing in the air at the head. The fight engine never hears of it:
// it only says how the big one stands at the moment of contact. Where mitt and boot meet the big one is measured on his real metal, picture by picture.
// The window for a perfect guard is the engine's own: the first four ticks of a fresh guard, and no second try within twelve ticks.
import * as THREE from 'three'
import { RULES } from '../rules.js'
import { add, clamp, mix, mul, rot, smooth, sub, len } from './num.js'
const KEYS = { guard: 128, 'low-block': 136, duck: 8 }, KIND = { guard: 'high', 'low-block': 'low', duck: 'wide' }
const HIT = .90, REST = .075, BACK = .46, S2 = ['L', 'R'] // seconds from the first sign to contact; how long mitt or boot stays on the metal; and until he stands again
const GO = { high: .44, wide: .44, low: .30 }, JUMP = 4.7 // how long before contact he sets off, and how hard he jumps: contact is the top of the jump
const PAUSE = [1.5, 3.5] // from one contact to the next first sign: never the same, or one learns the rhythm and not the eye
const arm = (p, s, a, f, k) => { for (let i = 0; i < 3; i++) { p['a' + s][i] = mix(p['a' + s][i], a[i], k); p['f' + s][i] = mix(p['f' + s][i], f[i], k) } }
const up = (t, a, b) => smooth((t - a) / (b - a)), hat = (t, a, b, c, d) => up(t, a, b) * (1 - up(t, c, d))
const METAL = { arms: [/^(forearm|hand|index|middle|ring|pinky|thumb)(_|$)/, 1500], head: [/^(head|jaw)$/, 700], shin: [/^(shin|kneecap)_L$/, 700] }

export class Lesson {
  constructor(room) { this.r = room; this.reset() }
  reset() { this.stop(); this.id = null; this.wait = 1; this.idle = 0; this.lock = 0; this.held = 0; this.brace = 0; this.give = null; this.lean = null; this.guest = null } // guest: a blow asked for by a lesson (master.js), high or wide
  get what() { return this.guest ? this.guest === 'wide' ? 'duck' : 'guard' : this.id }
  get turns() { const R = this.r, a = R.pl[0]; return this.guest && R.id === 'ronin' && a[4] === 16 && !R.g[75] && a[5] >= 4 && a[5] <= 12 && R.g[76] <= 3 } // the rules' own window for turning a blow aside (fight2.cpp, `turned`)
  choose(id) { const was = this.id; this.id = KEYS[id] ? id : null; if (was === this.id) return; this.stop(); this.idle = 0; this.wait = 1 }
  wake() { this.idle = 0 } // a key: somebody is there
  get on() { return !!this.at }
  stop() { const T = this.r.toy, was = this.at; this.at = null; if (!T || !was) return; T.busy = T.close = false; T.side = null; T.tz = 0; T.tense = false; T.b['fore_' + was.s].pull.on = 0; for (const b of T.W.bodies) b.past = false; for (const s of S2) if (T.feet?.[s]) T.feet[s].free = null; if (T.act?.n === 'lesson') T.act = null; T.idleAt = T.calmT + .8 }
  ready() { const R = this.r, T = R.toy, a = R.now[0]; return T && T.state === 'up' && !T.enter && T.hold >= .95 && !T.mend && !T.top && !T.asleep && !T.flip && !T.backward && T.potT == null && T.has('head') && T.legs().length === 2 && S2.some(s => T.has('arm_' + s)) && !(a.act >= 5) && !a.y && !R.grip && !R.tease.on && !R.tease.down && !R.g[1] }
  begin() {
    const R = this.r, T = R.toy, d = Math.sign(T.x - R.me.x) || 1, far = d > 0 ? 'L' : 'R', s = T.has('arm_' + far) ? far : far === 'L' ? 'R' : 'L', kind = KIND[this.what], at = this.at = { t: 0, d, s, k: far, z: s === 'L' ? 1 : -1, kind, go: HIT - GO[kind], left: false, done: false, spot: null } // the arm and the leg on the viewer's side
    if (this.guest) R.master.swings(); T.busy = true; T.queue.length = 0; T.side = 20; T.act = { n: 'lesson', a: { len: 1e9, go: p => this.pose(p) }, t: 0, s, hop: 0, beat: 0 }; T.face.set('brave', 1.6); if (kind === 'low') this.slide(at); else this.tuck(at) }
  // ---------- the wished pose
  pose(p) { // a big wind-up behind his back, a stop at the top of it, then all of him goes with it
    const A = this.at; if (!A) return; const { t, s, z, kind, go } = A, o = s === 'L' ? 'R' : 'L', off = A.off ?? 0, w = up(t, 0, .3) * (1 - up(t, HIT - .24, HIT - .10)), fly = up(t, go - .02, go + .18) * (1 - up(off, .02, .26)), h = up(t, HIT - .24, HIT - .08) * (1 - up(off, .08, .34)), shake = Math.sin(t * 44) * .05 * w * up(t, .26, .4), load = hat(t, .12, go - .10, go - .07, go + .03)
    if (kind === 'low') { // one boot scrapes backwards, then he lets himself fall and slides in on the other, boot first
      const w = up(t, 0, .3) * (1 - up(t, go, go + .12)), k = up(t, go - .02, go + .16) * (1 - up(off, .12, .40)); for (const q of S2) { arm(p, q, [-.55, .30 + shake, .85], [-.35, .75, .5], w); arm(p, q, [-.45, .15, .95], [-.75, .25, .55], k) }
      p.y -= .085 * w + .165 * k; p.ch[1] += 17 * w - 50 * k; p.pel[1] += 11 * w - 38 * k; p.hd[1] += -8 * w + 26 * k; p.ch[0] += 14 * z * k; return }
    const wide = kind === 'wide'; arm(p, s, wide ? [-.5, .25 + shake, 1] : [-.75, .75 + shake, .45], wide ? [-.6, .5, .9] : [-.3, 1, .3], w); arm(p, s, [1, .35, 0], [1, .25, -.05], h)
    p.y -= .12 * load; p.ch[0] += (wide ? 40 : 34) * z * w - (wide ? 40 : 30) * z * h; p.ch[1] += -9 * w * (1 - fly) + 12 * load + 13 * fly; p.pel[1] += 7 * w + 4 * fly; p.hd[1] -= 6 * w * (1 - fly); arm(p, o, [.55, -.2, .7], [.5, .5, .2], w * (1 - fly)); arm(p, o, [-.75, -.15, .55], [-.8, -.1, .35], fly) }
  tuck(A) { // in the air he pulls his boots up behind him: they pass over the fists
    const T = this.r.toy; for (const s of S2) T.feet[s].free = () => { const g = T.footHome(s), f = T.feet[s], k = up(A.t, A.go + .06, A.go + .26) * (1 - up(A.off ?? 0, .05, .30)); if (!A.left && A.t < A.go) return A.t < .05 || Math.hypot(g[0] - f.x, g[1] - f.z) < .05 ? [f.x, 0, f.z, 0] : [mix(f.x, g[0], .16), .025, mix(f.z, g[1], .16), 8]; return [g[0] + A.d * (s === A.k ? .13 : .07) * k, (s === A.k ? .13 : .09) * k, g[1], 46 * k] } }
  slide(A) { // the slide: which boot is where. Everything in the room, from what he is aiming at
    const T = this.r.toy, o = A.k === 'L' ? 'R' : 'L', d = A.d
    T.feet[A.k].free = () => { const g = T.footHome(A.k), w = up(A.t, .05, .3), k = up(A.t, A.go - .04, A.go + .14), back = up(A.off ?? 0, REST, REST + .2), S = A.boot || [g[0], .2, g[1]], scrape = A.t < A.go - .04 ? .05 * Math.max(0, Math.sin((A.t - .22) * 17)) : 0, w0 = [g[0] + d * (.10 * w + scrape), .055 * w, g[1], 30 * w], lie = [T.x - d * .17, .12, S[2], -62], q = up(A.t, HIT - .12, HIT), to = lie.map((x, i) => mix(x, i === 3 ? -70 : i === 1 ? S[1] - T.R.foot_L[1] : S[i], q)); return w0.map((x, i) => mix(mix(x, to[i], k), [g[0], 0, g[1], 0][i], back)) }
    T.feet[o].free = () => { const g = T.footHome(o), k = up(A.t, A.go, A.go + .14) * (1 - up(A.off ?? 0, REST + .04, REST + .24)); return [g[0] + d * .07 * k, .012 * k, g[1] - .04 * k, 24 * k] } }
  // ---------- the big one's metal
  metal(kind) { // points of his skin in the space of the bone that carries them, thin enough for every picture
    const C = this.shell ??= {}; if (C[kind]) return C[kind]; const [own, many] = METAL[kind], b = this.r.bot, v = new THREE.Vector3(), M = new THREE.Matrix4(), l = []; b.root.updateMatrixWorld(true)
    b.root.traverse(m => { if (!m.isSkinnedMesh || /wound|cap_|decal/.test(m.name)) return; const a = m.geometry.attributes, B = m.skeleton.bones, want = B.map(o => own.test(o.name)); if (!want.includes(true)) return
      for (let i = 0; i < a.position.count; i++) { let k = 0; for (let j = 1; j < 4; j++) if (a.skinWeight.getComponent(i, j) > a.skinWeight.getComponent(i, k)) k = j; const n = a.skinIndex.getComponent(i, k); if (!want[n]) continue; v.fromBufferAttribute(a.position, i).applyMatrix4(M.multiplyMatrices(m.skeleton.boneInverses[n], m.bindMatrix)); l.push([B[n], v.clone()]) } })
    const step = Math.max(1, l.length / many); return C[kind] = Array.from({ length: Math.min(many, l.length) }, (_, i) => l[i * step | 0]) }
  points(kind) { const v = this.v ??= new THREE.Vector3(), l = this.metal(kind), o = (this.now ??= {})[kind] ??= l.map(() => [0, 0, 0]); l.forEach(([b, p], i) => { v.copy(p).applyMatrix4(b.matrixWorld); o[i][0] = v.x; o[i][1] = v.y; o[i][2] = v.z }); return o }
  front(P, d, y, z, near) { let x = null; for (const p of P) if (Math.abs(p[1] - y) < near && Math.abs(p[2] - z) < near && (x === null || (p[0] - x) * d > 0)) x = p[0]; return x } // how far he stands out there
  // how he meets what is coming: with the arms, with nothing, or he is not there any more
  stance(A) { const R = this.r, act = R.now[0].act, low = !!(R.i[20] & 8); return act === 16 && this.guest && R.id === 'ronin' || act === 4 && (A.kind !== 'low' || low) ? 'block' : act === 3 && A.kind === 'wide' ? 'duck' : 'open' }
  ahead(b, balls, o, d) { let e = 0; const a = b.at(o); for (const c of balls) { const p = b.at(c); e = Math.max(e, (a[0] - p[0]) * d + c[3]) } return e } // from a point of his to the foremost point of the same part
  find(A, dt) { // the point on the metal he is going for, a little smoothed: arms that come up take it along
    const T = this.r.toy, d = A.d, low = A.kind === 'low', st = A.end ?? this.stance(A), P = this.points(low ? 'shin' : st === 'block' ? 'arms' : 'head'), sh = this.shoulder(A), was = A.spot; let y, z
    if (low) { let a = 0, n = 0; for (const p of P) if (p[1] > .2 && p[1] < .36) { a += p[2]; n++ } z = (n ? a / n : -.1 * d) + .045 /* on the viewer's half of the shin: seen, not hidden behind it */; y = .27 }
    else { let lo = 9, hi = 0, b = null; for (const p of P) { if (p[1] < lo) lo = p[1]; if (p[1] > hi) hi = p[1] } y = st === 'block' ? clamp(sh[1] - .10, lo + .08, hi - .12) : mix(lo, hi, .5); for (const p of P) if (Math.abs(p[1] - y) < .07 && (!b || (p[0] - b[0]) * d > 0)) b = p; z = b ? b[2] : 0 }
    const k = !was || was.st !== st && !A.done ? 1 : 1 - Math.exp(-dt * 14); if (was) { y = mix(was.p[1], y, k); z = mix(was.p[2], z, k) } const x = this.front(P, d, y, z, .055) ?? was?.p[0] ?? this.r.me.x + d * .5; A.spot = { st, p: [x, y, z] }; if (A.done && st === 'open') { A.met ??= x; A.spot.p[0] = d > 0 ? Math.max(x, A.met - .05) : Math.min(x, A.met + .05) } /* he goes with the head for a hand's breadth, not after it */ return A.spot }
  shoulder(A) { const T = this.r.toy, c = T.b.chest; return c.at(sub(T.R['arm_' + A.s], c.c)) }
  // ---------- in every picture, after the big one's pose is settled and before the small one moves
  aim(dt) {
    const A = this.at, R = this.r, T = R.toy; if (!A || T?.state !== 'up') return; const { t, d, kind, go } = A, me = R.me.x, F = T.b['fore_' + A.s], off = A.off ?? -1; for (const b of T.W.bodies) b.past = T.held(b) && t > go && off < REST + .02; T.tz = kind === 'low' || t < go || off > .2 ? 0 : .10; T.tzv = 1.2; T.tense = t > go && off < REST
    if (t < go) { T.tx = clamp(me + d * 1.5, -4.5, 4.5); F.pull.on = 0; return }
    if (!A.left) { A.left = true; A.x0 = T.x; T.close = true; if (kind === 'low') { R.fx.dust(T.x, .1, .35, -d); T.say('paw', { strength: .8 }) } else { A.flat = R.now[0].act === 4; T.air.v = JUMP * (A.flat ? .89 : 1) /* against raised arms he comes in flat, over open fists he has to climb */; T.say('hop', { strength: .8 }) } }
    const S = this.find(A, dt), low = kind === 'low', u = clamp((t - go) / (HIT - go)), P = T.b.pelvis.p
    if (A.flat && !A.done && S.st !== 'block') { A.flat = false; T.air.v += 1.1 }
    if (!low && !A.done && S.st === 'block' && R.i[20] & 8) T.air.y = mix(T.air.y, Math.min(T.air.y, .84), 1 - Math.exp(-dt * 16)) // the arms are held low: he comes lower too, or his own do not reach
    if (off < REST) { // on his way, and on the metal: the body comes so close that the arm is nearly straight
      let x; if (low) { const O = T.b['foot_' + A.k], an = sub(T.R['foot_' + A.k], O.c), e = this.ahead(O, O.balls, an, d); A.boot = [S.p[0] + d * (e - .004), S.p[1], S.p[2]]; x = A.boot[0] + d * .20; if (u > .15 && u < .95 && (A.puff = (A.puff || 0) + dt) > .06) { A.puff = 0; R.fx.dust(P[0] + d * .1, .12, .05, d) } }
      else { const c = F.balls[0], e = this.ahead(F, F.balls.slice(0, 5), c, d), m = [S.p[0] + d * (e - (A.done && S.st === 'block' ? .045 : .02)), S.p[1], S.p[2]] /* it presses on, the arms give */, sh = this.shoulder(A), l = .93 * (len(sub(T.R['fore_' + A.s], T.R['arm_' + A.s])) + len(sub(add(c, F.c), T.R['fore_' + A.s]))), dy = m[1] - sh[1], dz = m[2] - sh[2], far = Math.sqrt(Math.max(.02, l * l - dy * dy - dz * dz)); x = P[0] + m[0] + d * far - sh[0] - (S.st === 'block' && R.i[20] & 8 ? d * .10 : 0)
        const w = up(t, HIT - .22, HIT - .12), v = 1 - clamp((t - HIT + .20) / .185) ** 1.6, wide = kind === 'wide'; let q; if (S.st === 'duck') { const n = smooth((t - HIT + .12) / .24); q = [me + d * mix(.62, .52, n), 1.58, mix(.5, -.45, n)]; x = me + d * 1.04 } else q = add(m, mul(wide ? [d * .16, .05, .30] : [d * .32, .07, .06], v))
        F.pull.on = w; F.pull.f = A.done ? 26 : 18; F.pull.z = .9; F.pull.y = 1; F.pull.at = c.slice(0, 3); F.pull.p = q }
      if (!low && S.st === 'block' && !(R.i[20] & 8)) x = d * Math.max(d * x, d * S.p[0] + .44) // his head stays behind his mitt
      x = clamp(x, -4.6, 4.6); if (!A.done || S.st === 'block') A.x = A.x === undefined ? x : mix(A.x, x, 1 - Math.exp(-dt * 13)) /* the body follows the arm with a delay: without this it swings to and fro */; T.x = T.tx = mix(A.x0, A.x, low ? u * (2 - u) : u ** 1.45) }
    else { F.pull.on = 0; const r = A.back ?? .42; T.x = T.tx = clamp(A.x + d * r * (1 - Math.exp(-(off - REST) * 9)), -4.6, 4.6) } // and off again
  }
  touch() { const A = this.at || this.last, p = A?.spot?.p; return p && A.kind === 'low' ? [p[0], p[1] + .05, p[2]] : p } // where they meet
  // once in every tick of the fight engine, after its own
  step(a, b) {
    const act = a[4]; if (act === 4) { this.held++; this.lock = this.held >= 4 ? 12 : this.lock } else { if (this.held) this.lock = 12; else if (this.lock > 0) this.lock--; this.held = 0 }
    const A = this.at, T = this.r.toy; if (!A || T?.state !== 'up') return; T.dodge = null; b[0] = T.x; if (!A.done && A.t >= HIT - .02) this.meet(a) } // a tick lasts two pictures
  keys() { const A = this.at; return A && A.t > HIT - .1 && A.t < HIT + .3 ? KEYS[this.what] : 0 } // the big one shows how it is done
  meet(a) { // contact: how does he stand?
    const R = this.r, A = this.at, T = R.toy, act = a[4], low = !!(R.i[20] & 8), block = act === 4, duck = act === 3, id = this.what, d = A.d, guest = this.guest, turned = this.turns, under = guest && R.id === 'viper' && act === 16 && a[5] >= 2 && a[5] < 24; A.done = true; A.off = 0; A.end = this.stance(A); this.last = A
    const ok = turned || under ? true : id === 'guard' ? block : id === 'low-block' ? block && low : duck, stopped = block && (low || A.kind !== 'low'), perfect = ok && !turned && !under && (block ? !a[6] && a[5] < 4 && this.lock <= 0 : a[5] < 6), fore = T.b['fore_' + A.s], own = !R.demo, legs = A.kind === 'low'
    this.wait = R.rand.in(...PAUSE); const q = R.calm() ? .25 : 1; if (own) this.idle++
    const star = s => { const m = this.touch() || R.tease.mitt(A.s); R.pop = { t: 0, x: m[0], y: m[1], z: m[2], s, r: R.rand() * 6, of: () => this.touch() } }
    if (turned) { R.g[75] = 2; R.g[76] = -(RULES.roninDelay - (14 - a[5])); R.i[8 + 15] = 0; star(.4); R.fx.spark([...R.pop.of()], 6, CREAM); R.shake[0].v += d * 20 * q; this.stop(); T.top = { v: d * 1500, t: 0 }; T.b.chest.push(d * 1.2, 0, 0); T.x = T.tx = T.x + d * .25; T.face.set('oh', 1.4) } // the sword goes round, and he with it
    else if (under) { T.face.set('oh', .8); A.back = .1 }
    else if (stopped) { star((perfect ? .5 : .33) * (legs ? 1.5 : 1)); R.fx.spark([...R.pop.of()], perfect ? 5 : 3); R.shake[0].v -= d * (perfect ? 26 : 14) * q; this.give = { t: 0, k: (perfect ? 1 : .85) * (R.calm() ? .5 : 1), legs }; T.squash.v += perfect ? 8 : 6; T.face.set('ouch', .8)
      A.then = () => { if (perfect) { this.stop(); T.launch([d * 2.5, 2.2, 0], [0, 0, -d * 5]); T.b.head.whirl(0, 0, -d * 8) } else if (legs) { T.air.v = 1.5; T.b.chest.push(d * 1.4, .3, 0) } else { fore.push(d * 3.6, 1.2, 0); T.b.chest.push(d * 1.6, 0, 0); T.b.head.push(d * 1.2, .3, 0) } } }
    else if (ok && !perfect) { T.squash.v += 4; T.face.set('odd', .8); A.back = .3 } // through the air, and he looks for him
    else if (ok) { this.stop(); T.top = { v: d * 1750, t: 0 }; T.b.chest.push(d * 1.8, 0, 0); T.b.head.push(d * 1.2, 0, 0); T.tx = T.x + d * .4; T.face.set('oh', .8) } // nothing there: it turns him round himself
    else { const k = (R.calm() ? .4 : 1) * (HEAVY[R.id] || 1); star(legs ? .5 : .42); R.fx.spark([...R.pop.of()], 4, CREAM); R.shake[0].v -= d * 34 * q; R.shake[1].v += 30 * q; T.face.set('joy', 1.4); A.back = .5; this.give = null
      if (legs) { R.tease.lift('L', .10 * k, .5, { push: -.26 * k }); R.tease.react([0, { hx: .05 * k, hy: -.085 * k, chest: .17 * k, pitch: .10 * k, roll: .10 * k, nod: .26 * k }, { hy: -1.4 * k, chest: 2 * k, nod: 2.6 * k, up: 9 * k }], [.24, {}]) } // the front leg goes from under him, and he pitches forward over it
      else { R.gaze.shut(.3); if (k === 1 && R.id !== 'titan') R.tease.push = { f: 0, dir: -d, k: .5, len: 19, clip: 'hit_high' }; R.tease.react([0, { hx: -.10 * k, hy: -.03 * k, chest: -.42 * k, twist: -.16 * k, nod: -.5 * k }, { hx: -2.6 * k, chest: -8 * k, nod: -9 * k }], [.20, {}]) } // head and chest go back, and half a step with them
      this.brace = .8 }
    if (stopped) this.brace = .5; if (R.id === 'brass' && !ok) R.g[77] = Math.min(RULES.gauge, R.g[77] + 1); else if (R.id === 'brass' && block) R.g[77] = Math.min(RULES.gauge, R.g[77] + 1) // taken or guarded: steam, as in the rules
    if (!ok && !stopped && R.id === 'titan') T.later2(.25, () => T.state === 'up' && T.do('rub')) // hitting Titan hurts
    if (guest) { R.master.meet({ ok, perfect, own, result: turned ? 'turned' : under ? 'under' : ok ? 'ok' : stopped ? 'block' : 'open' }); R.emit('defend', { move: id, result: turned ? 'perfect' : under ? 'dodge' : ok ? perfect ? 'perfect' : 'block' : stopped ? 'block' : 'hit', strength: turned || perfect ? .9 : .5 }); return }
    R.emit('defend', { move: id, result: ok ? perfect ? 'perfect' : duck ? 'dodge' : 'block' : stopped ? 'block' : 'hit', strength: perfect ? .9 : .5 }); if (ok && own) R.done.add(id); R.ctx.onDefend?.(id, { ok, perfect, own, stopped, high: block && !low }) }
  // the big one takes the blow on his arms: they come a hand's breadth towards him, chest and knees give, the rear foot slides. After a quarter of a second he stands as before
  body(dt) {
    const G = this.give, R = this.r; this.lean = null; if (!G) return; const t = G.t; G.t += dt; if (t > .34 || R.now[0].act !== 4) { this.give = null; return } if (!t) R.tease.lift('R', 0, .34, { push: -.09 * G.k })
    const e = G.k * (up(t, -.01, .08) * (1 - up(t, .10, .28)) - .10 * hat(t, .21, .26, .28, .34)); this.lean = G.legs ? { hx: -.10 * e, hy: -.075 * e, chest: .15 * e, nod: .24 * e } : { hx: -.085 * e, hy: -.055 * e, chest: -.10 * e, nod: .10 * e }
    if (!G.legs) for (const s of S2) { const p = R.reach.at(R.bot.bones['hand_' + s])[0]; R.mate.hand(s, [p[0] - .075 * e, p[1] + .008 * e, p[2]], 1, 6) } }
  tick(dt) {
    const R = this.r, T = R.toy; this.brace = Math.max(0, this.brace - dt); if (!T || !this.id && !this.guest) return; const A = this.at, away = this.idle >= 3 && !R.demo && !this.guest; if (!away || A) R.tease.idle = 0 // three swings and nobody answers: he stops, and gets ideas of his own
    if (!A) { if (away) return; this.wait -= dt; if (this.wait <= (R.demo ? .7 : 0) && this.ready()) { const d = Math.abs(T.x - R.me.x); if (d < 1.75 && !(this.guest && R.master.phase === 'joy')) this.begin() } return }
    if (T.state !== 'up' || T.act?.n !== 'lesson' || R.now[0].act >= 5 && !(this.guest && R.now[0].act === 16) || R.grip || R.now[0].y > .05) { this.wait = 1; return this.stop() } // hit, thrown, or the other one is busy
    A.t += dt; if (A.t > A.go) this.brace = Math.max(this.brace, .1); if (A.done) { A.off += dt; if (A.off >= REST && A.then) { const f = A.then; A.then = null; f(); if (!this.at) return } }
    if (A.done && A.off > BACK) { const hit = T.face.name === 'joy'; this.wait -= A.off; this.stop(); if (hit) T.do('cheer') } }
}
const HEAVY = { titan: .12, brass: .45, frost: .8 } // how much of a blow from the small one is seen on them
const CREAM = new THREE.Color('#fff8e6')
