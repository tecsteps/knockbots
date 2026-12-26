// His power switch: the round light in his chest. One click and the current is gone: the light flickers, the strength leaves him limb by limb, he goes down
// like the ton of metal he is and stays there, for as long as nobody touches him. Any click on him wakes him up again.
// While he is not 'on' the brain stands still (its clock, too), so no joke, no timer and no look can come from it. The three collapses and the way up from each
// of them are baked clips (falls.js, made by art/anim/power.py: rigid bodies under gravity whose muscles let go one after the other).
// kb.home.power.state: 'on' | 'falling' | 'off' | 'waking', and 'asleep': on his feet, as long as the browser blocks all sound (doze)
import { D, clamp, mix, smooth, smoother, add, sub, mul, dot, len, cross, unit, rot, ypr, qmul, qinv, qaxis, qlog, qvec, slerp, noise } from './math.js'
import { OPEN, LOOSE, FIST, FLAT } from './body.js'
import { walk } from './walk.js'

const FPS = 30, NAMES = ['knees', 'seat', 'face'], MOODS = ['groggy', 'offended', 'nap'], P = [-1, -1, 1, 1]
const flipQ = q => q.map((v, i) => v * P[i]), flipV = v => [v[0], v[1], -v[2]], other = n => /_L$/.test(n) ? n.slice(0, -1) + 'R' : /_R$/.test(n) ? n.slice(0, -1) + 'L' : n
const ease2 = (o, v, dt, w) => { const h = dt / 2; for (let n = 0; n < 2; n++) for (let i = 0; i < 3; i++) { v[i] += (-w * w * o[i] - 2 * w * v[i]) * h; o[i] += v[i] * h } }

export class Power {
  constructor(home) {
    this.h = home; this.state = 'on'; this.clock = 0; this.t = 0; this.level = 1; this.glow = 0; this.kept = null; this.last = {}; this.parried = false; this.guard = { next: 0, until: -9 }; this.clips = {}
    this.light = []; const own = new Map(); home.bot.root.traverse(o => { if (!o.isMesh || !/core/.test(o.name)) return; const M = [].concat(o.material); if (!M.some(m => /light|glow/.test(m.name))) return
      const N = M.map(m => { if (!/light|glow/.test(m.name)) return m; if (!own.has(m)) { const c = m.clone(); own.set(m, c); this.light.push({ m: c, e: c.emissiveIntensity ?? 1, c: c.color.clone(), o: c.opacity, glow: c.transparent }) } return own.get(m) }); o.material = Array.isArray(o.material) ? N : N[0]; if (!this.mesh || /glow/.test(o.name)) this.mesh = o })
    this.ready = import('./falls.js').then(m => { this.data = m }).catch(e => console.error('the collapses are missing', e))
    // for the keyboard and for screen readers: a button in the order of the page. It shows itself when it has the focus
    document.addEventListener('click', e => { const b = e.target.closest?.('[data-power]'); if (this.early) { this.early = false; if (b) e.stopPropagation(); return } if (b) { e.stopPropagation(); this.toggle() } }) // the click that belongs to the press that woke him switches nothing off
    // audio/home/runtime/start.js: 'kb-wake' comes inside the first press anywhere, together with the sound. The press itself goes on to where it was meant for
    addEventListener('kb-wake', () => { if (this.state === 'asleep') { this.early = true; this.rouse() } }); addEventListener('kb-sound', e => { if (this.state !== 'asleep') return; if (e.detail === 'blocked') this.label(); else if (e.detail !== 'unknown') this.rouse() })
  }
  get r() { return this.h.lead.r }
  get b() { return this.h.body }
  get off() { return this.state !== 'on' }
  emit(n, d = {}) { this.h.bus(n, d) }
  label() { const Z = this.state === 'asleep' && window.kb?.sound === 'blocked'; const O = this.state === 'off' && this.clock - this.offAt > 3; if (!Z && !O) this.sign(false); for (const b of document.querySelectorAll('[data-power]')) { b.classList.toggle('asleep', Z || O); b.classList.toggle('quiet', O); if (!Z && !O) b.style.cssText = ''; const t = Z || O ? (matchMedia('(pointer: coarse)').matches ? 'Tap' : 'Click') + (Z ? ' to wake him up' : ' to switch him on') : this.state === 'off' || this.state === 'falling' ? 'Switch Volt on' : 'Switch Volt off'; if (b.textContent !== t) b.textContent = t } }
  set(s) { this.state = s; this.label() }

  // ---------- the clips: numbers from falls.js as rows of rotations; a mirrored one falls the other way
  clip(name, flip) {
    const key = name + (flip ? '*' : ''); if (this.clips[key]) return this.clips[key]
    const r = this.b.rig, F = this.data.FALLS[name], B = this.data.BONES, raw = atob(F.data), u = new Uint8Array(raw.length); for (let i = 0; i < raw.length; i++) u[i] = raw.charCodeAt(i); const v = new Int16Array(u.buffer), n = F.n; let at = 0; const Q = r.names.map(() => null)
    B.forEach((b, i) => { const rows = [], c = F.moving[i] ? n + 1 : 1; for (let f = 0; f < c; f++) { const q = [v[at], v[at + 1], v[at + 2], v[at + 3]], l = Math.hypot(...q); rows.push(q.map(x => x / l)); at += 4 } if (r.i[b] != null) Q[r.i[b]] = rows })
    let hips = []; for (let f = 0; f <= n; f++) hips.push(F.hips.slice(f * 3, f * 3 + 3)); let c = { n, Q, hips, hits: F.hits.map(([f, part, side, k, x, y]) => ({ f, part, side: flip ? other('_' + side).slice(1) : side, k, x, y: flip ? -y : y })), turn: (F.turn || 0) * (flip ? -1 : 1), off: F.off && [F.off[0], F.off[1] * (flip ? -1 : 1)], end: F.end || 0 }
    if (flip) { // mirrored: every part takes the reflected attitude of its partner on the other side
      const R = r.names.map(() => null), G = [], A = []; for (let k = 0; k < Q.length; k++) if (Q[k]) R[k] = []
      for (let f = 0; f <= n; f++) { for (let k = 0; k < Q.length; k++) { const l = Q[k] ? Q[k][Math.min(f, Q[k].length - 1)] : r.q[k]; G[k] = r.par[k] < 0 ? r.B[k] : qmul(G[r.par[k]], l) } for (let k = 0; k < Q.length; k++) { const j = r.i[other(r.names[k])] ?? k; A[k] = qmul(flipQ(qmul(G[j], r.Bi[j])), r.B[k]) } for (let k = 0; k < Q.length; k++) if (R[k]) R[k].push(r.par[k] < 0 ? r.q[k] : qmul(qinv(A[r.par[k]]), A[k])) }
      c = { ...c, Q: R, hips: hips.map(flipV) } }
    return this.clips[key] = c }
  sample(c, f) { const n = c.Q.length, o = { q: [], hips: null }; f = clamp(f, 0, c.n); const a = Math.floor(f), b = Math.min(c.n, a + 1), k = f - a; for (let j = 0; j < n; j++) { const q = c.Q[j]; o.q[j] = q ? k ? slerp(q[Math.min(a, q.length - 1)], q[Math.min(b, q.length - 1)], k) : q[Math.min(a, q.length - 1)] : this.b.rig.q[j] } o.hips = c.hips[a].map((v, i) => mix(v, c.hips[b][i], k)); return o }
  // from whatever he was doing into the clip: the difference dies away, with the speed it had
  blend(time) { this.join = { w: 4.7 / time, t: 0, time, need: true } }
  pose(root, c, f, dt, extra) {
    const b = this.b, r = b.rig, s = this.sample(c, f), J = this.join; let q = s.q, hips = s.hips
    if (J) { const L = this.shown; if (J.need) { J.need = false; if (!L) this.join = null; else { J.o = q.map((x, j) => r.free[j] ? null : [qlog(qmul(L.q[j], qinv(x))), (L.v?.[j] || [0, 0, 0]).map(v => clamp(v, -9, 9))]); const w = add(L.root3, rot(ypr(L.yaw), L.hips)), h = rot(ypr(-root[2]), sub(w, [root[0], 0, root[1]])); J.h = [sub(h, hips), [0, 0, 0]]; const turn = ypr(L.yaw - root[2]), k = r.i.hips, g = qmul(qmul(turn, qmul(r.B[0], L.q[k])), qinv(qmul(r.B[0], q[k]))); J.o[k] = null; J.g = [qlog(g), [0, 0, 0]] } }
      if (this.join) { J.t += dt; ease2(...J.h, dt, J.w); ease2(...J.g, dt, J.w); hips = add(hips, J.h[0]); q = q.map((x, j) => { const o = J.o[j]; if (!o) return x; ease2(o[0], o[1], dt, J.w); return qmul(qvec(o[0]), x) }); const k = r.i.hips; q[k] = qmul(r.Bi[0], qmul(qvec(J.g[0]), qmul(r.B[0], q[k]))); if (J.t > J.time * 2.2) this.join = null } }
    r.fk(root, hips, q, extra); r.R = ypr(root[2]); r.C = r.frame('spine_03'); r.P = r.frame('hips'); r.HD = r.frame('head'); r.finish(b.out); b.rootNow = [...root]; b.hipsNow = hips; b.headNow = r.HD; b.eyeAt = add(r.at('head'), rot(r.HD, [.16, .10, 0])); this.keep(q, hips, root, dt) }
  keep(q, hips, root, dt) { const L = this.shown, r = this.b.rig, v = L && dt ? q.map((x, j) => r.free[j] ? null : mul(qlog(qmul(x, qinv(L.q[j]))), 1 / dt)) : null; this.shown = { q: q.map(x => x), hips: [...hips], root3: [root[0], 0, root[1]], yaw: root[2], v } }

  // ---------- the switch itself: where it is on the screen, whether the pointer is on it
  core() {
    const r = this.b.rig, h = this.h; if (!this.b.eyeAt || !h.cam) return null
    if (!this.local) { const m = this.mesh; let k = r.i.spine_03, p = [.2, 0, 0]; if (m) { const g = m.geometry; g.computeBoundingBox(); const c = g.boundingBox.getCenter(g.boundingBox.min.clone()), s = g.boundingBox.getSize(g.boundingBox.min.clone()); this.R = clamp(Math.max(s.x, s.y, s.z) / 2, .035, .09); if (m.isSkinnedMesh) { const a = g.attributes.skinIndex, w = g.attributes.skinWeight, n = {}; for (let i = 0; i < a.count; i++) for (const q of ['X', 'Y', 'Z', 'W']) { const x = a['get' + q](i); n[x] = (n[x] || 0) + w['get' + q](i) } const best = +Object.keys(n).sort((x, y) => n[y] - n[x])[0]; c.applyMatrix4(m.bindMatrix).applyMatrix4(m.skeleton.boneInverses[best]); k = r.i[m.skeleton.bones[best].name] } else { let o = m; while (o && !o.isBone) { o.updateMatrix(); c.applyMatrix4(o.matrix); o = o.parent } if (o) k = r.i[o.name] } p = c.toArray() } this.R ??= .06; this.local = { k, p } }
    const { k, p } = this.local, at = h.over ? h.over(add(r.X[k], rot(r.G[k], p))) : add(r.X[k], rot(r.G[k], p)), face = rot(r.frame('spine_03'), [1, 0, 0]), c = h.cam, to = unit(sub([c.x, c.y, c.z], at)); return { at, s: h.screen(at), open: dot(face, to) } }
  // the light itself and a few pixels, for a finger no more than for a mouse: a tap on his belly is a shove; beside it he is shoved as ever
  over(px, py, hit) {
    const c = this.core(); if (!c || c.open < .2) return false; const k = c.s[2], r = .052 * k + 3; if (Math.hypot(px - c.s[0], py - c.s[1]) > r) return false
    if (hit === undefined) hit = this.h.hit(px, py); if (this.covering) return true; const o = this.h.cam, e = len(sub(c.at, [o.x, o.y, o.z])); return !(hit && /^(arm|head|shoulder)/.test(hit.part) && hit.t < e - .06) } // an arm in front of it is an arm
  // is he being hammered at, or beside himself? Then a finger on the light is one more shove. A mouse that has come to rest on it means it (the light glows, the pointer is a finger),
  // and the button for the keyboard and for screen readers always works
  get furious() { const B = this.h.lead; return B.level > 1 || !!B.close || B.lock > 0 && /^(tantrum|spinner|swat|colour|confront|throw|flee)$/.test(B.now) }
  // every press on the scene comes here first. True = it was for the switch
  press(px, py) {
    const h = this.h, beside = this.beside; this.beside = false; if (h.broken) return true; if (h.room) return false; const hit = h.hit(px, py)
    if (this.state === 'asleep' || this.stage === 'stand') { if (hit) this.emit('touch', { part: hit.part, x: px, y: py }); return true } // the press that wakes him is no shove
    // somebody who hammers at him may land on the light by chance: that is one more shove, unless the pointer has come to rest there
    if (this.state === 'on') { const quick = !this.covering && !(this.dwell > .3) && (this.clock - (this.shoved ?? -9) < (h.mouse.type === 'touch' ? 1.5 : .45) || this.furious); if (beside || quick || !this.over(px, py, hit)) { if (hit) this.shoved = this.clock; return false } h.event('touch', { part: 'chest', x: px, y: py })
      if (this.covering && !this.parried && !h.calm() && this.r() < .6) { this.parried = true; this.slap = this.clock; this.emit('coreParry'); return true } this.parried = false; this.shut(); return true }
    const him = !!hit || this.over(px, py, null); if (!him) { if (h.letters && !h.room) this.letter(px, py); return true }
    if (this.state === 'off') { this.emit('touch', { part: hit?.part || 'chest', x: px, y: py }); this.emit('offKnock', { part: (hit?.part || 'chest').split('_')[0], strength: .6 }); this.nudge = { t: 0, part: hit?.part || 'chest' }; this.shoved = this.clock; this.wake(); return true }
    this.emit('touch', { part: hit?.part || 'chest', x: px, y: py })
    if (this.state === 'falling') { if (this.t > .8) this.again = true; return true } // he is still on his way down: he gets up when he has arrived
    const again = h.mouse.type === 'touch' && this.clock - (this.shoved ?? -9) < 1.5; this.shoved = this.clock; if (this.t > .8 && !again && this.over(px, py, hit)) this.shut(); else if (this.stage === 'floor') this.hurry = 1.5; return true } // a tap while he gets up: yes, yes, he is coming
  letter(px, py) { const h = this.h, B = h.lead, v = B.vandal; B.vandal = () => {}; const a = { ...B.att }; try { h.letterPoke(px, py) } finally { delete B.vandal; if (B.vandal !== v) B.vandal = v; Object.assign(B.att, a) } } // the letters are still loose things; he does not mind
  toggle() { if (!this.h.active || this.h.broken || this.stage === 'stand') return; if (this.state === 'asleep') return this.rouse(); if (this.state === 'on') { this.parried = false; this.shut() } else if (this.state === 'off') this.wake(); else if (this.t > .8) this.state === 'falling' ? this.again = true : this.shut() }

  // ---------- off
  shut(name) {
    if (!this.data) { this.ready.then(() => this.data && this.state === 'on' && this.h.active && this.shut(name)); return } const h = this.h, b = this.b, calm = h.calm(), up = this.state === 'waking' && this.stage !== 'brain' ? this.at : null
    const all = this.fitting(), pick = all.length > 1 ? all.filter(n => n !== this.last.fall) : all; name = NAMES.includes(name) ? name : up?.lying ? this.last.fall : pick[this.r() * pick.length | 0]; if (!up) this.shown = null; this.drop(); this.last.fall = name; this.set('falling'); this.t = 0; this.again = false; this.covering = false; this.coreGone = this.eyeGone = false; this.nudge = null
    this.emit('powerOff', { name, calm }); b.eye.stare = true; h.breathe(null); if (h.steam) h.steam.jets.length = 0
    if (calm) { this.run = this.fade('off'); return } if (up?.lying) { this.run = this.back(up); return } this.run = this.fall(name, !!up) }
  // whatever he was doing comes to a clean end: the scene closes, the glass heals, the colour comes back, what he holds falls down
  drop() {
    const h = this.h, B = h.brain, b = this.b, X = h.prop, was = b.last && { q: b.last.q, hips: b.hipsNow, v: b.last.v }; let L = null
    if (X && !h.room) { const i = X.i, g = h.glyphs?.[i]; try { const g3 = X.group?.position, p = g3 && (Math.abs(g3.x) + Math.abs(g3.y) + Math.abs(g3.z) > .01 ? [g3.x, g3.y, g3.z] : null) || (X.hold?.L || X.hold?.R ? mul(add(b.rig.at('hand_L'), b.rig.at('hand_R')), .5) : null); if (g) { const s = p && h.screen(p); L = { i, x: s ? clamp((s[0] - g.x - g.w / 2) / g.cap, -4, 4) : 0, y: s ? clamp((s[1] - g.y - g.cap / 2) / g.cap, -4, 4) : 0 } } } catch { L = L || { i, x: 0, y: 0 } } }
    B.stop(); h.prop?.clear(); b.track = null; b.clip = null; b.carry = null; b.look.key = 0; b.look.nod = null
    if (L && h.letters?.l[L.i]) { const l = h.letters.l[L.i], f = h.letterAt(L.i).floor; h.letters.fall(L.i, f, this.r() < .5 ? 1 : -1); l.x = L.x; l.y = Math.min(L.y, f); l.vy = 0 }
    B.close = null; B.hiding = null; B.mess = null; B.sulking = false; B.lock = 0; B.anger = 0; B.shown = -1; B.raged = B.letterRage = false; B.taps = 0; B.nerve = 0; B.glance = null; B.wary?.forget(); h.nearTo = 0; h.nearRate = .42; h.glass.fade(); if (h.wrong) h.tint(null, true); h.front(false); b.shift = [b.shift[0], b.shift[1]]; b.life = 0; b.tempo = 1; b.auto = true; b.look.goal = null; b.look.glimpse = null; b.look.hz = b.look.quick = null
    if (was) this.was = was }
  *wait(s) { const e = this.t + s; while (this.t < e) yield }
  // the brain is out; the body still answers for a moment. The runner gives it what walk() needs of a brain
  *steps(gen) { let w = 0; const me = this; for (;;) { const { value, done } = gen.next(); if (done) return; if (typeof value === 'function') { const e = this.t + 3; do yield; while (!value() && this.t < e) } else { w = value || 0; do { yield; w -= me.dt } while (w > 1e-6) } } }
  sag(k = 1) { const s = 1 - k; return { hip: [-.03, 0, -.03 - .04 * k], pel: [-2, 2 + 4 * k, 0], chest: [0, 3 + 11 * k, 2 * k], head: [4 * k, 4 + 26 * k, 6 * k], hL: ['c', .13 - .03 * k, .40 - .07 * k, -.47 - .09 * k], hR: ['c', .13 - .03 * k, .40 - .07 * k, -.47 - .09 * k], gL: LOOSE, gR: LOOSE, uL: [3 + 5 * k, 1 - 9 * k], uR: [3 + 5 * k, 1 - 9 * k], aL: 0, aR: 0, s } }
  *fall(name, sudden) {
    const h = this.h, b = this.b, d = this.plan(name)
    if (!sudden) { // the last strength goes into the feet: they carry him to where he is going to lie
      this.body = true; const R = b.root, g = b.eye.goal; R[0] = b.rootNow[0]; R[1] = b.rootNow[1]; b.shift = [0, 0]; b.shf?.set([0, 0]); b.s.root.x[0] = R[0]; b.s.root.x[1] = R[1]; g.lid = [.30, .12, 0]; g.iris = .7; g.heat = 0; const ctx = { b, w: h, emit: (n, o) => this.emit(n, o), get t() { return me.t } }, me = this, way = Math.hypot(d.x - R[0], d.z - R[1])
      if (way > .46) { const back = R[1] - d.z > .9, yaw = back ? -90 : undefined; yield* this.steps(walk(ctx, [d.x, d.z], { gait: 'heavy', back, side: yaw, stride: back ? .62 : .52, beat: back ? .33 : .40, wobble: .7 })) }
      b.take('front', d.yaw); R[0] = d.x; R[1] = d.z; b.tempo = Math.abs(((d.yaw - b.yaw + 540) % 360) - 180) > 25 ? 1.9 : 1.3; const K = this.sag(1); delete K.s; b.play([{ t: .16, chest: [0, 9, 3], head: [3, 20, 8], uL: [3, -3], uR: [3, -3] }, { t: .62, ...K }], { hold: 1, rate: 1 }); const T = this.t; yield* this.wait(.42); while (this.t - T < 1.4 && !this.nearly()) yield; b.tempo = 1; this.body = false }
    this.at = { root: sudden ? [this.shown.root3[0], this.shown.root3[2], this.shown.yaw] : [...b.rootNow], name, flip: d.flip, f: 0, fall: true }; this.blend(sudden ? .30 : .22)
    const c = this.clip(name, d.flip), A = this.at, speed = d.speed; let i = 0; b.look.key = 0
    while (A.f < c.n) { A.f = Math.min(c.n, A.f + this.dt * FPS * speed); while (i < c.hits.length && c.hits[i].f <= A.f) this.thud(c.hits[i++], A.root); this.pose(A.root, c, A.f, this.dt); yield }
    yield* this.rest() }
  nearly() { const b = this.b; return !b.feet.L.step && !b.feet.R.step && Math.abs(b.s.root.x[2] - b.root[2]) < 14 && Math.hypot(b.s.root.x[0] - b.root[0], b.s.root.x[1] - b.root[1]) < .10 } // he does not wait until he stands properly: that is the point
  // switched off again while he is only just coming round: the arms give way, and he lies where he lay
  *back(A) { const c = this.clip(A.name + '_up', A.flip); this.at = A; let v = 0; while (A.f > 0) { v = Math.min(v + this.dt * 130, 62); A.f = Math.max(0, A.f - v * this.dt); this.pose(A.root, c, A.f, this.dt); yield } if (v > 25) this.thud({ part: 'shoulder', side: '', k: .75, x: 0, y: 0 }, A.root); yield* this.wait(.5); this.lie(A.name, A.flip, A.from); yield* this.rest() }
  *rest() { while (this.t < 2.05) { this.hold(); yield } this.end() }
  end() { this.sleep(); this.emit('offDone'); if (this.again) { this.again = false; this.wake() } }
  hold() { const A = this.at; if (A) this.pose(A.root, this.clip(A.fall ? A.name : A.name + '_up', A.flip), A.f, this.dt, this.limp()) }
  // a narrow picture (a phone) has room for a fall on the spot only: the others would begin outside of it. What counts is the whole way down, not only where he lies in the end
  fitting() { const h = this.h; h.cam || h.camera(); const room = h.edge(1, .1) - h.edge(-1, .1) - .1, fit = NAMES.filter(n => { const p = this.path(this.clip(n, false), n === 'knees' ? -90 : -5); return p.x1 - p.x0 < room }); return fit.length ? fit : ['knees'] }
  path(c, yaw) { if (c.path?.[yaw]) return c.path[yaw]; const o = { x0: 9, x1: -9 }; for (let i = 0; i <= 16; i++) { const b = this.box({ ...c, box: null, sampled: c.n * i / 16 }, yaw); o.x0 = Math.min(o.x0, b.x0); o.x1 = Math.max(o.x1, b.x1) } return (c.path ??= {})[yaw] = o }
  // which way he goes down: there has to be room for all of him, across the picture, in front of the wall and behind the menu
  plan(name) {
    const h = this.h, b = this.b, R = b.rootNow || b.root, near = v => ({ yaw: v }), narrow = this.fitting().length < NAMES.length, out = [], lo = h.edge(-1, .1), hi = h.edge(1, .1), home = h.near > .3 || R[1] > .9 ? b.home : R
    for (const flip of [false, true]) for (const yaw of name === 'knees' ? [-90] : name === 'seat' ? [-5, -175] : [-6, -174]) { const c = this.clip(name, flip), B = this.box(c, yaw), W = narrow ? this.path(c, yaw) : B, gap = narrow ? .05 : .12, x0 = lo + gap - W.x0, x1 = hi - gap - W.x1, x = x0 > x1 ? (x0 + x1) / 2 : clamp(home[0], x0, x1), zz = clamp(home[1], -.52 - B.z0, .56 - B.z1), z = -.52 - B.z0 > .56 - B.z1 ? (.04 - B.z0 - B.z1) / 2 : zz; out.push({ yaw: near(yaw).yaw, flip, x, z: clamp(z, -.1, .42), cost: Math.abs(x - home[0]) * 2 + Math.abs(yaw - R[2]) / 160 + this.r() * .5 + (x0 > x1 ? 3 : 0) }) }
    const d = out.sort((a, q) => a.cost - q.cost)[0]; d.speed = this.r.in(.96, 1.05); return d }
  box(c, yaw) { if (c.box?.[yaw]) return c.box[yaw]; const r = this.b.rig, s = this.sample(c, c.sampled ?? c.n), G = r.G, X = r.X, R = r.R; r.G = r.G.map(q => q); r.X = r.X.map(p => p); r.fk([0, 0, yaw], s.hips, s.q); const o = { x0: 9, x1: -9, z0: 9, z1: -9 }; for (const [n, m] of [['head', .22], ['spine_03', .2], ['upperarm_L', .2], ['upperarm_R', .2], ['forearm_L', .12], ['forearm_R', .12], ['shin_L', .12], ['shin_R', .12], ['foot_L', .14], ['foot_R', .14], ['toe_L', .1], ['toe_R', .1]]) { const p = r.at(n); o.x0 = Math.min(o.x0, p[0] - m); o.x1 = Math.max(o.x1, p[0] + m); o.z0 = Math.min(o.z0, p[2] - m); o.z1 = Math.max(o.z1, p[2] + m) } r.G = G; r.X = X; r.R = R; (c.box ??= {})[yaw] = o; return o }
  // a part arrives on the floor: heard, felt in the picture, and it raises dust
  thud(e, root) {
    const h = this.h, p = add([root[0], 0, root[1]], rot(ypr(root[2]), [e.x, 0, -e.y])), k = e.k; if (e.part === 'foot') { if (k > .15) this.emit('step', { side: e.side || 'L', strength: k * .7, x: p[0], z: p[2] }); return }
    this.emit('bodyContact', { part: e.part, side: e.side, strength: k, x: p[0] }); const j = .28 * k * k; h.shake.v[1] += 260 * j; h.shake.v[0] += h.rand.in(-90, 90) * j; h.shake.v[2] += h.rand.in(-8, 8) * j; if (k > .55) h.letters?.jump(true, .16 * k, null); this.dust(p, k) }
  dust(p, k) { const h = this.h; if (k < .3 || h.calm()) return; for (const s of [-1, 1]) h.steam.jet(() => [[p[0] + s * .10 + h.rand.in(-.1, .1), .03, p[2] + .06], [s * .9, .22, .35]], .07 + .10 * k, { speed: .8 + 1.1 * k, size: .04 + .05 * k, rate: 34 + 40 * k, a: .30 + .30 * k }) }
  limp() { // a dull knock on dead metal: the arm that was hit gives a little and drops back
    const N = this.nudge; if (!N) return; N.t += this.dt; const k = N.t < .09 ? smooth(N.t / .09) : Math.max(0, 1 - ((N.t - .09) / .16) ** 2), s = /_L$/.test(N.part) ? 'L' : 'R'; if (N.t > .4) { this.nudge = null; return } return /^head/.test(N.part) ? this.lift({}, 'neck', 'head', 5 * k) : this.lift({}, 'forearm_' + s, 'hand_' + s, 9 * k) }
  // turns a limb about its joint so that its end comes up: for something that lies on the floor there is only this way
  lift(o, bone, end, deg) { const r = this.b.rig, d = sub(r.at(end), r.at(bone)), a = cross(d, [0, 1, 0]); if (deg > .01 && len(a) > 1e-3) { const q = qaxis(unit(a), deg * D); o[bone] = o[bone] ? qmul(q, o[bone]) : q } return o }

  // ---------- on
  wake(mood) {
    const h = this.h, pick = MOODS.filter(n => n !== this.last.mood); mood = MOODS.includes(mood) ? mood : pick[this.r() * pick.length | 0]; this.last.mood = mood; this.mood = mood; this.set('waking'); this.stage = 'floor'; this.hurry = this.haste = 1; this.told = false; this.quick = this.rose1; this.rose1 = true; this.t = 0; this.coreBack = this.eyeBack = false; const calm = h.calm(); this.emit('powerOn', { name: mood, calm }); if (calm || !this.at) { this.run = this.fade('on'); return } this.run = this.rise(mood) }
  *rise(mood) {
    const h = this.h, b = this.b, A0 = this.at, name = A0.name, flip = A0.flip, fall = A0.fall ? A0 : A0.from, c = this.clip(name + '_up', flip), R = fall.root, q = rot(ypr(R[2]), [c.off[0], 0, -c.off[1]]), root = [R[0] + q[0], R[1] + q[2], R[2] + c.turn], g = b.eye.goal
    const S = { groggy: { core: 1.0, eye: 1.55, go: 2.55, rate: .92, lid: [.62, .34, 0], tests: [[1.35, 'arm', 'R', 15], [1.95, 'leg', 'L', 13], [2.35, 'head', '', 9]] }, offended: { core: .55, eye: .85, go: 1.45, rate: 1.12, lid: [.42, .22, 13], tests: [[.80, 'arm', 'L', 20], [1.05, 'arm', 'R', 20]] }, nap: { core: .8, eye: 1.5, go: 2.4, rate: 1.02, lid: [.5, .3, 0], tests: [[1.15, 'arm', 'R', 11], [1.55, 'arm', 'L', 14], [1.95, 'leg', 'R', 11]] } }[mood]
    // the whole performance only the first time; whoever plays with the switch gets him back on his feet in three to four seconds
    if (this.quick) Object.assign(S, { core: .6, eye: .55, go: .75, rate: 1.42, tests: [[.12, S.tests[0][1], S.tests[0][2], S.tests[0][3]]] })
    this.eyeOn = S.eye; this.coreAt = S.core; const A = this.at = { name, flip, root, f: 0, from: fall, lying: true }, done = new Set(), pose = () => { const o = this.limp() || {}; for (const [t, what, s, a] of S.tests) { const u = (this.t - t) / .62; if (u <= 0 || u >= 1) continue; if (!done.has(t)) { done.add(t); this.emit('limbTest', { part: what, side: s, strength: a / 20 }) } const k = Math.sin(Math.PI * u) ** 2 * (1 + .25 * Math.sin(u * 26) * (1 - u)) * a; what === 'arm' ? this.lift(o, 'forearm_' + s, 'hand_' + s, k) : what === 'leg' ? this.lift(o, 'shin_' + s, 'foot_' + s, k) : this.lift(o, 'neck', 'head', k) } this.pose(root, c, A.f, this.dt, o) }
    this.blend(.2); g.lid = [.9, .7, 0]; g.iris = .1
    while (this.t < S.go) { if (this.t > S.eye) { const u = this.t - S.eye; g.lid = u < .16 ? [.75, .5, 0] : S.lid; g.iris = u < .3 ? 1 : .55; b.look.eye.step([.30 * Math.sin(u * 5.2) * (mood === 'offended' ? .4 : 1), -.16 * Math.sin(u * 3.1 + .5)], this.dt) } pose(); yield }
    // up: the groggy one gets it wrong at first and sinks back
    // he is heavy: slow where the trunk leaves the floor and where the hips come up over the boots
    const L = { knees: [19, 62], seat: [42, 76], face: [21, 70] }[name], load = f => 1 - .42 * Math.exp(-(((f - L[0]) / 7) ** 2)) - .5 * Math.exp(-(((f - L[1]) / 7) ** 2))
    const go = function* (to, rate, soft = .25) { let v = 0; const from = A.f, dir = Math.sign(to - from); while (dir * (to - A.f) > .01) { v = Math.min(1, v + this.dt / soft); A.f = dir > 0 ? Math.min(to, A.f + this.dt * FPS * rate * v * load(A.f)) : Math.max(to, A.f - this.dt * FPS * rate * v); A.lying = A.f < (name === 'seat' ? 62 : 44); while (i < c.hits.length && c.hits[i].f <= A.f) { const e = c.hits[i++]; if (e.k > .12) this.touch(e, root) } pose(); b.look.eye.step([.12 * noise(this.t * 1.3, 4), .05], this.dt); yield } }; let i = 0
    if (mood === 'groggy' && !this.quick) { this.emit('pushUp', { strength: .5 }); yield* go.call(this, 25, .8); yield* go.call(this, 6, 1.9, .10); this.thud({ part: 'chest', side: '', k: .34, x: .1, y: 0 }, root); g.lid = [.8, .5, 0]; const e = this.t + .55; while (this.t < e) { pose(); yield } g.lid = S.lid; i = c.hits.findIndex(e => e.f > 6); if (i < 0) i = c.hits.length }
    this.emit('pushUp', { strength: mood === 'offended' ? 1 : .8 }); let half = false, strain = false; const K = go.call(this, c.n - 9, S.rate); for (;;) { const { done } = K.next(); if (done) break; if (!half && A.f > (name === 'seat' ? 74 : 52)) { half = true; this.emit('pushUp', { strength: .6 }) } if (name === 'seat' && !strain && A.f > 33) { strain = true; this.emit('strain', { strength: .5 }); h.breathe('puff', .4) } yield }
    this.stand(root, c); this.stage = 'brain'; this.run = null; const B = h.brain; B.hadMouse = h.mouse.in; B.goneAt = null; B.att.until = 0; if (h.room) { this.up(); B.begin(); return } B.input = B.t; B.said = 0; B.innocent = false; if (this.quick) this.up(true); B.run(woke.call(B, mood, this), { name: 'woke', lock: this.quick ? 0 : 2 }) } // the second time he can be shoved again as soon as he stands: what he has to say about it he says all the same, if he is let
  touch(e, root) { const p = add([root[0], 0, root[1]], rot(ypr(root[2]), [e.x, 0, -e.y])); if (e.part === 'foot') this.emit('step', { side: e.side || 'L', strength: Math.max(.25, e.k * .8), x: p[0], z: p[2] }); else this.emit('bodyContact', { part: e.part, side: e.side, strength: Math.min(.5, e.k * .6), x: p[0] }) }
  // back to the performer of every day, in the place and the pose in which the clip leaves him
  stand(root, c) {
    const b = this.b, f = rot(ypr(root[2]), [c.end, 0, 0]), L = this.shown, x = root[0] + f[0], z = root[1] + f[2]; let yaw = root[2]; while (yaw > 90) yaw -= 360; while (yaw <= -270) yaw += 360
    b.track = null; b.clip = null; b.posture = 'front'; b.take('front', yaw); b.root = [x, z, yaw]; b.yaw = yaw; b.life = 1; b.tempo = 1; b.auto = true; b.reset(); const h = sub(L.hips, [c.end, 0, 0]); b.last = { q: L.q, hips: h, v: null, hv: [0, 0, 0] }; b.inert(.30); b.look.w = 1; b.eye.stare = false; b.eye.dead = 0; b.look.aim = [0, 0]; b.look.head.set([0, 0]); b.look.chest.set([0, 0]); this.at = null; this.join = null }
  up(quiet) { if (this.state !== 'on') { this.set('on'); this.stage = null; this.level = 1; this.lights(true); this.b.eye.dead = 0; this.guard = { next: this.clock + 3, until: this.clock + 150, left: 3 } } if (!quiet && !this.told) { this.told = true; this.emit('powerUp', { name: this.mood }) } }
  // reduced motion: no fall and no climb. He fades, and lies there; he fades, and stands
  *fade(to) {
    const h = this.h, b = this.b, c = h.stage.canvas; const set = v => { c.style.opacity = v }; let T = this.t
    if (to === 'off') { this.body = !this.at || !this.shown; while (this.t - T < .5) yield; this.body = false } else { this.eyeOn = .7; this.coreAt = .3; while (this.t - T < .5) yield }
    T = this.t; while (this.t - T < .35) { set(1 - smooth((this.t - T) / .35)); yield } h.near = h.nearTo = 0
    if (to === 'off') { this.lie(this.last.fall) } else { this.at = null; b.look.w = 1; b.life = 1; b.eye.stare = false; b.track = null; b.clip = null; b.root = [...b.home, -84]; b.yaw = -84; b.take('front', -84); b.reset(); b.tick(0) }
    yield; T = this.t; while (this.t - T < .4) { set(smooth((this.t - T) / .4)); if (to === 'on') b.tick(this.dt); else this.hold(); yield } set('')
    if (to === 'off') { this.emit('bodyContact', { part: 'seat', side: '', strength: .3, x: b.rootNow[0] }); yield* this.rest(); return } this.run = null; this.up(); const B = h.brain; h.room ? B.begin() : B.run((function* () { this.focus = 'user'; yield .8; this.b.take(this.stance) }).call(B), { name: 'woke' }) }
  // straight into the pose on the floor, for reduced motion and when the page comes back
  lie(name, flip, fall) { const d = fall ? null : this.plan(name), root = fall ? fall.root : [d.x, d.z, d.yaw], f = fall ? flip : flip ?? d.flip, c = this.clip(name, f); this.join = null; this.shown = null; this.at = { root, name, flip: f, f: c.n, fall: true }; this.pose(root, c, c.n, 0) }

  // ---------- the page
  // the home screen is back: who was switched off, still is. True = nobody has to begin anything
  enter() { if (this.sleepy) { this.doze(); return true } this.label(); if (!this.kept || this.h.room) return false; this.kept = false; const h = this.h, b = this.b; b.track = null; b.clip = null; b.shift = [0, 0]; b.rootNow = [...b.home, b.root[2]]; b.eye.stare = true; b.puff = 0; this.last.fall ??= 'seat'; h.cam || h.camera(); this.lie(this.last.fall); this.sleep(); return true }
  size() { if (this.state === 'off') { this.b.rootNow = [...this.b.home, 0]; this.h.camera(); this.lie(this.at?.name || this.last.fall) } } // a new window size: he has to fit in again
  sleep() { this.run = null; this.body = false; this.level = 0; this.b.eye.dead = 1; this.offAt = this.clock; this.lights(true); this.set('off') }
  // on the other pages he is an actor like the rest, with his lights on
  leave() { this.hover(false); this.h.stage.canvas.style.opacity = ''; if (this.state === 'asleep' || this.stage === 'stand') { const b = this.b; b.look.w = 1; b.life = 1; b.eye.stare = false; b.track = null; this.run = null; this.body = false; if (this.stage) this.rose(); this.stage = null; this.level = 1; this.set('on'); this.lights(true); b.eye.dead = 0; return } if (this.state === 'on') { this.covering = false; return } const b = this.b; this.kept = this.state !== 'waking'; this.run = null; this.body = false; this.join = null; this.at = null; this.shown = null; b.eye.stare = false; b.life = 1; b.look.w = 1; b.track = null; b.puff = 0; this.mood ??= 'nap'; this.emit('powerOn', { name: this.mood, calm: true }); this.up() }
  middle() { if (!this.at || this.state === 'on') return null; const p = this.b.rig.X[0]; return p && [p[0], p[1], p[2]] } // where the lamp aims at: his middle, also when he lies
  // ---------- asleep on his feet: the browser lets nobody sound before the first press, so he sleeps until then and wakes together with the sound
  get sleepy() { const h = this.h, S = window.kb?.sound; return !h.room && !this.slept && !this.kept && h.test?.sleep && !h.test.move && !h.test.mood && (S === 'blocked' || S === 'unknown') }
  nap(over = {}) { return { hip: [-.05, .012, -.085], pel: [-3, 8, 1], chest: [2, 17, 3], head: [6, 34, 8], hL: ['c', .11, .335, -.565], hR: ['c', .09, .325, -.575], gL: LOOSE, gR: LOOSE, uL: [9, -10], uR: [10, -11], aL: 0, aR: 0, ...over } }
  doze() {
    const h = this.h, b = this.b, on = b.on; this.slept = true; h.lead.greeted = true; h.cam || h.camera(); b.track = b.clip = null; b.root = [...b.home, -84]; b.yaw = -84; b.take('front', -84); b.reset(); b.eye.stare = true; b.eye.dead = 1; b.look.w = 0; b.look.goal = null; b.life = h.calm() ? 0 : .75; b.eye.goal.lid = [.92, .72, 0]
    b.play([{ t: 0, ...this.nap() }], { hold: 1, rate: 1 }); b.on = () => {}; for (let i = 0; i < 150; i++) b.tick(1 / 60); b.on = on; this.level = .2; this.closer = this.call = 0; this.twitchAt = 0; this.t = 0; this.next = 5; this.set('asleep'); this.lights(true) }
  // he breathes, he sways, and he feels it when somebody comes near him. The core beats every two seconds; every now and then he nods right off and catches himself
  snooze(dt) {
    const h = this.h, b = this.b, m = h.mouse, calm = h.calm(), near = m.in && m.type !== 'touch' && h.seen(m.x, m.y) < .24; b.servo.next = 9; b.look.goal = null; b.look.w = 0; b.tick(dt); this.closer += ((near ? 1 : 0) - this.closer) * Math.min(1, dt * 5); this.call = Math.max(0, this.call - dt / 3)
    this.level = calm ? .45 + .3 * this.closer : Math.min(1.15, .16 + .62 * Math.exp(-(this.t % 2.1) * 3.2) + .35 * this.closer + .35 * smooth(this.call)); this.lights()
    if (near && this.clock > this.twitchAt && !calm) { this.twitchAt = this.clock + h.rand.in(1.6, 3.4); const k = h.rand() < .5 ? 'L' : 'R', d = k === 'L' ? -1 : 1; h.event('limbTest', { strength: .2 }); b.shove('shoulder_' + k, b.rig.at('upperarm_' + k), [d * .30, .1, -.22]); if (h.rand() < .6) b.shove('head', b.rig.at('head'), [d * -.22, .05, -.18]) }
    if (!calm && this.t > this.next) { this.next = this.t + 9; this.call = 1; const N = this.nap.bind(this); b.play([{ t: .95, ...N({ chest: [1, 9, 1], head: [3, 20, 3], uL: [4, 7], uR: [4, 7], hip: [-.04, 0, -.05] }) }, { t: 1.45, ...N({ chest: [2, 10, 2], head: [3, 22, 4], uL: [4, 6], uR: [4, 6], hip: [-.04, 0, -.055] }) }, { t: 1.85, m: 'hit', ...N({ chest: [4, 22, 5], head: [9, 44, 12], uL: [11, -13], uR: [12, -13], hip: [-.06, .03, -.12] }) }, { t: 2.15, m: 'hit', ...N({ chest: [0, 11, 0], head: [2, 22, 2], uL: [2, 2], uR: [2, 2] }) }, { t: 3.1, ...N() }], { hold: 1, rate: 1 }); this.puffAt = this.t + 1.0; const e = this.button; e?.classList.remove('nudge'); void e?.offsetWidth; e?.classList.add('nudge') }
    if (this.puffAt && this.t > this.puffAt) { this.puffAt = 0; h.breathe('snore', .5) } }
  // the hint: a label beside him with a line to the light in his chest, and a ring that spreads from there
  get button() { return document.querySelector('[data-power]') }
  sign(on = true) {
    let S = this.hint; if (!on) { S?.remove(); this.hint = null; return } const h = this.h, e = this.button, C = this.core(); if (!e?.classList.contains('asleep') || !C) return
    if (!S?.isConnected) { S = this.hint = document.createElement('div'); S.id = 'hint'; S.setAttribute('aria-hidden', 'true'); S.innerHTML = '<svg><path class="o"/><path class="i"/></svg><i></i>'; e.after(S); this.signed = '' }
    if (this.state === 'off') return this.above(S, e)
    const [x, y, k] = C.s, key = [h.l.W, h.l.bar, Math.round(k), e.offsetWidth].join(); if (this.signed !== key) { this.signed = key; const w = e.offsetWidth, q = e.offsetHeight, up = h.l.W - x - k * .52 - 14 < w; /* no room beside him (a phone): in front of his shins, just above the menu, so that the title stays free. The line goes straight up to the light */ this.tag = up ? { up, x: clamp(x - w / 2, 14, Math.max(14, h.l.W - w - 14)), y: h.l.bar - q - 14, h: q, w } : { x: clamp(x + k * .58, 10, h.l.W - w - 10), y: clamp(y - q * .5 - k * .02, 10, h.l.bar - q - 12), h: q }; e.style.left = this.tag.x + 'px'; e.style.top = this.tag.y + 'px'; this.signed = [h.l.W, h.l.bar, Math.round(k), e.offsetWidth].join() }
    const T = this.tag, r = k * .085, x0 = T.up ? clamp(x + k * .30, T.x + 16, T.x + T.w - 16) : T.x, y0 = T.up ? T.y : T.y + T.h / 2, a = Math.atan2(y0 - y, x0 - x), x1 = x + Math.cos(a) * r, y1 = y + Math.sin(a) * r, p = (b, l) => `L${(x1 + Math.cos(a + b) * l).toFixed(1)} ${(y1 + Math.sin(a + b) * l).toFixed(1)}`, l = k * .06, d = `M${x0} ${y0}L${x1.toFixed(1)} ${y1.toFixed(1)}M${(x1 + Math.cos(a + .6) * l).toFixed(1)} ${(y1 + Math.sin(a + .6) * l).toFixed(1)}L${x1.toFixed(1)} ${y1.toFixed(1)}${p(-.6, l)}`; for (const q of S.querySelectorAll('path')) q.setAttribute('d', d)
    const u = this.t % 2.1 / 1.5, i = S.lastChild; i.style.transform = `translate(${x}px,${y}px) scale(${((h.calm() ? 1.3 : .7 + 2.6 * (1 - (1 - Math.min(1, u)) ** 2)) * k * .06 / 20).toFixed(3)})`; i.style.opacity = h.calm() ? .9 : Math.max(0, 1 - u) }
  // switched off: a smaller one over him as he lies there, without a ring
  above(S, e) {
    const h = this.h, r = this.b.rig, key = [h.l.W, h.l.bar, e.offsetWidth, ...r.X[0].map(v => v.toFixed(2))].join(); if (this.signed === key) return; this.signed = key; S.lastChild.style.opacity = 0; const P = ['hips', 'spine_03', 'head', 'shin_L', 'shin_R', 'hand_L', 'hand_R'].map(n => h.screen(r.at(n))), k = P[0][2], x = P[1][0], top = Math.min(...P.map((p, i) => p[1] - k * (i === 2 ? .36 : .18))), w = e.offsetWidth, q = e.offsetHeight, X = clamp(x - w / 2, 12, h.l.W - w - 12), Y = Math.max(10, top - q - k * .22), a = clamp(x, X + 16, X + w - 16)
    e.style.left = X + 'px'; e.style.top = Y + 'px'; for (const p of S.querySelectorAll('path')) p.setAttribute('d', `M${a} ${Y + q}L${a} ${top}M${a - 9} ${top - 9}L${a} ${top}L${a + 9} ${top - 9}`) }
  // about two seconds: the core kicks in, he straightens up under load, stands, and the eye opens. Every event has its own sound (start: true)
  rouse(how) {
    const h = this.h, V = ['heave', 'startle', 'stretch'], calm = h.calm(); how = V.includes(how) ? how : V[Math.floor(Math.random() * 3)]; this.how = how; this.stage = 'stand'; this.coreAt = .34; this.eyeOn = calm ? .5 : 1.25; this.coreBack = this.eyeBack = true; this.t = 0; this.body = true; h.steam.jets.length = 0; this.set('waking'); this.emit('powerOn', { name: how, calm, start: true }); this.run = this.straighten(how, calm) }
  rose() { this.emit('powerUp', { name: this.how, start: true }) }
  *straighten(how, calm) {
    const h = this.h, b = this.b, g = b.eye.goal, UP = { hip: [-.02, 0, -.02], pel: [-2, 1, 0], head: [0, 2, 0], gL: LOOSE, gR: LOOSE }, arms = (x, u, f = .13) => ({ hL: ['c', f, x, u], hR: ['c', f, x, u] })
    if (calm) { b.play([{ t: .9, ...UP, chest: [0, 3, 0], ...arms(.40, -.47), uL: [0, 0], uR: [0, 0] }], { hold: 1, rate: 1 }); yield* this.wait(.5); this.emit('eyeOn', { name: how, start: true }); g.lid = [.12, .05, 0]; yield* this.wait(.6); this.rose(); return this.awake() }
    // the core hits him like a fist from inside
    b.life = .3; const bang = { t: .10, m: 'hit', chest: [2, 11, 1], head: [3, 24, 4], uL: [2, 3], uR: [2, 3], sn: 2 }, low = { t: .27, chest: [2, 18, 3], head: [6, 33, 8], uL: [9, -7], uR: [9, -7], gL: FIST, gR: FIST, sn: 1.4 }
    const K = how === 'heave' ? [ // joint by joint, and once it is almost too much
      { t: .52, hip: [-.05, .03, -.10], chest: [-7, 13, -4], head: [2, 26, -5], uL: [2, 4], uR: [9, -7] }, { t: .72, chest: [8, 9, 4], head: [-2, 22, 5], uR: [2, 6], hip: [-.04, -.03, -.06] }, { t: .84, chest: [6, 12, 3], hip: [-.04, -.02, -.075] }, { t: 1.08, m: 'hit', ...UP, chest: [0, -11, 0], ...arms(.60, -.36, .02), uL: [-12, 9], uR: [-12, 9], gL: FIST, gR: FIST, head: [0, 4, 0], sn: 1.9 }, { t: 1.45, chest: [0, 4, 0], ...arms(.42, -.45), uL: [0, 0], uR: [0, 0], sn: 1 }]
      : how === 'startle' ? [ // the body stands before the head knows about it
      { t: .58, hip: [-.02, 0, -.03], chest: [0, 2, 0], head: [4, 36, 7], uL: [-3, 11], uR: [-3, 11], ...arms(.50, -.40) }, { t: .92, chest: [0, -3, 0], head: [2, 33, 5], ...arms(.54, -.34, .20) }, { t: 1.08, m: 'hit', ...UP, chest: [0, -8, 0], head: [0, -7, 0], ...arms(.56, -.16, .26), eL: [-.3, 1, -.2], eR: [-.3, 1, -.2], gL: OPEN, gR: OPEN, hip: [-.06, 0, -.05], sn: 2.2 }, { t: 1.30, shake: 0 }, { t: 1.42, shake: 12 }, { t: 1.56, shake: -11 }, { t: 1.72, shake: 0, chest: [0, 4, 0], ...arms(.42, -.45), gL: LOOSE, gR: LOOSE, uL: [0, 0], uR: [0, 0], hip: [-.02, 0, -.02], sn: 1 }]
      : [ // both arms go up as far as the hydraulics allow
      { t: .62, hip: [-.03, .02, -.05], chest: [6, 6, 5], head: [3, 18, 5], ...arms(.62, -.20, .16), eL: [-.2, 1, -.1], eR: [-.2, 1, -.1] }, { t: 1.08, m: 'hit', ...UP, chest: [0, -15, 0], head: [0, -10, 0], ...arms(.62, .26, .04), eL: [-.3, 1, .1], eR: [-.3, 1, .1], gL: FIST, gR: FIST, uL: [-6, 12], uR: [-6, 12], jaw: 13, sn: 1.7 }, { t: 1.32, chest: [3, -16, 4], jaw: 15 }, { t: 1.72, chest: [0, 4, 0], jaw: 0, ...arms(.42, -.45), uL: [0, 0], uR: [0, 0], gL: LOOSE, gR: LOOSE, head: [0, 2, 0], sn: 1 }]
    b.play([bang, low, ...K], { hold: 1, rate: 1 }); h.shake.v[1] += 26; let n = 0
    const at = [[.25, () => this.emit('pushUp', { strength: 1, start: true })], [1.10, () => { this.rose(); h.breathe('burst', .32); h.shake.v[1] += 60; h.letters?.jump(true, .10, null) }], [1.25, () => { this.emit('eyeOn', { name: how, start: true }); g.lid = how === 'startle' ? [0, 0, -6] : [.05, 0, 0]; g.iris = 1; b.eye.iris.v[0] += 6 }], [1.5, () => { g.iris = .5 }]]
    while (this.t < 1.78) { while (n < at.length && this.t >= at[n][0]) at[n++][1](); yield } this.awake() }
  // and from here he is as always
  awake() { const h = this.h, b = this.b, B = h.lead; this.run = null; this.body = false; this.stage = null; b.release(.5); b.life = 1; b.look.w = 1; b.eye.stare = false; b.eye.dead = 0; b.eye.goal.lid = [.12, .05, 0]; b.eye.goal.iris = .5; b.take(B.stance); this.level = 1; this.set('on'); this.lights(true); B.input = B.t; B.said = 0; B.hadMouse = h.mouse.in; B.goneAt = null; B.idleFor = 3.5; B.focus = null; if (B.untaught) { B.lesson = true; B.idleFor = 7.6 } Object.assign(B.att, { what: 'user', until: B.t + 1.6 }) }
  // one step. True = the rest of him has nothing to do
  tick(dt) {
    this.clock += dt; const h = this.h, b = this.b; if (this.state === 'on') { this.watch(dt); this.level = 1; this.lights(); return false }
    if (this.state === 'waking' && this.stage === 'brain') { this.t += dt; this.lights(); if (!h.brain.script && !h.brain.cues.length || h.brain.now !== 'woke' && h.brain.now) this.up(); return false } // the last part of the waking is a scene like any other
    if (this.stage === 'floor') dt *= this.haste += ((this.hurry || 1) - this.haste) * Math.min(1, dt * 5); this.dt = dt; this.t += dt // a tap makes him hurry
    if (this.state === 'off') { this.still(dt); return true }
    if (this.state === 'asleep') { this.snooze(dt); return true }
    if (this.run) { let r; try { r = this.run.next() } catch (e) { console.error('power switch:', e); this.rescue(); return true } if (this.body && this.run) { const up = this.stage === 'stand' && this.t > this.eyeOn; b.look.goal = up ? h.lead.user() : null; b.look.w = up ? Math.min(1, b.look.w + dt * 3) : Math.max(0, b.look.w - dt * 2.2); b.tick(dt); this.keep(b.last.q, b.hipsNow, b.rootNow, dt); if (b.last.v) this.shown.v = b.last.v } else if (!r.done && b.rig.X.length) b.antennae(dt) }
    if (this.state !== 'on' && this.stage !== 'brain' && this.stage !== 'stand') { const s = b.eye.stare; b.eye.stare = true; b.eyeKey = null; b.eyes(dt); b.eye.stare = s; b.puff = (b.puff || 0) * Math.exp(-dt * 5) } this.lights(); return true }
  // nothing moves but what has not come to rest yet: the antenna, the last of the dust
  still(dt) { if (this.clock - this.offAt > 3 && this.clock - this.offAt - dt <= 3) this.label(); const b = this.b, a = Math.max(...['L', 'R'].map(s => len(b.ant[s].x) + len(b.ant[s].v) * .1)); if (a > .004 && this.clock - this.offAt < 6) b.antennae(dt); else for (const s of 'LR') { b.ant[s].v = [0, 0, 0] } }
  rescue() { const b = this.b, h = this.h; this.run = null; this.body = false; this.at = null; this.join = null; h.stage.canvas.style.opacity = ''; b.look.w = 1; b.life = 1; b.eye.stare = false; b.eye.dead = 0; this.mood ??= 'nap'; this.emit('powerOn', { name: this.mood }); this.up(); h.brain.oops(new Error('power switch')) }
  // light: two flickers, then it runs down. On the way up it catches at the third try
  lights(sure) {
    const t = this.t, b = this.b; let k = this.level, e = b.eye.dead; if (!sure) {
      if (this.state === 'falling') { const d = clamp((t - .30) / 1.25); k = (1 - smooth(d)) * (t > .10 && t < .17 || t > .33 && t < .42 || t > .70 && t < .75 || t > 1.02 && t < 1.12 ? .12 : 1); if (t > 1.55) k = 0; e = Math.max(e > .98 ? 1 : 0, smooth((t - .55) / 1.2)); if (t > .33 && t < .42) e = Math.max(e, .7); if (k <= 0 && !this.coreGone) { this.coreGone = true; this.emit('coreOut') } if (t > 1.75 && !this.eyeGone) { this.eyeGone = true; this.emit('eyeOut') } if (t > .6) b.eye.goal.lid = [mix(.30, .62, clamp((t - .6) / 1.1)), mix(.12, .34, clamp((t - .6) / 1.1)), 0] }
      else if (this.state === 'waking') { const c = this.coreAt ?? .4, y = this.eyeOn ?? .7, u = t / c; k = u >= 1 ? 1 : this.quick && this.stage === 'floor' ? mix(.04, 1, smooth(u)) : u > .30 && u < .38 ? .5 : u > .56 && u < .70 ? .75 : u > .82 ? .35 : .04; e = t < y ? 1 : t < y + .08 ? .2 : t < y + .16 ? .8 : 0; if (u >= 1 && !this.coreBack) { this.coreBack = true; this.emit('coreOn') } if (t >= y && !this.eyeBack) { this.eyeBack = true; this.emit('eyeOn', { name: this.mood }) } }
      else if (this.state === 'on') { k = 1; e = 0 } else if (this.state === 'asleep') { k = this.level; e = 1 } else { k = 0; e = 1 } }
    this.level = k; if (this.state !== 'on' || sure) b.eye.dead = e; const p = 1 + this.glow * (.42 + .22 * Math.sin(this.clock * 7)); for (const l of this.light) { l.m.emissiveIntensity = l.e * k * p; if (!l.m.emissive || l.glow) { if (l.glow) l.m.opacity = l.o * Math.min(1, k * p); else l.m.color.copy(l.c).multiplyScalar(mix(.03, 1, k) * p) } } }
  // the pointer on the switch: it glows a little brighter and there is a finger instead of the open hand
  hover(on) { if (this.on_ !== on) { this.on_ = on; document.body.classList.toggle('core', on) } }
  draw() { if (/asleep|off/.test(this.state)) this.sign(); const h = this.h, m = h.mouse, u = m.in && m.type !== 'touch' && !h.broken; let on = false; if (u) on = this.state === 'on' ? !h.room && this.over(m.x, m.y) : /off|asleep/.test(this.state) ? !!h.hit(m.x, m.y) : false; this.hover(on); this.lit = on && this.state === 'on'; return on || this.state === 'off' && false }
  // somebody who has been switched off keeps an eye on his switch: when the pointer comes near it, the hand goes over it
  watch(dt) {
    this.dwell = this.lit ? (this.dwell || 0) + dt : 0; this.glow += ((this.lit ? 1 : 0) - this.glow) * Math.min(1, dt * 9); const G = this.guard, h = this.h, B = h.brain, m = h.mouse; if (h.room || h.calm() || !G.left || this.clock > G.until || this.clock < G.next || !m.in || m.type === 'touch' || B.script || B.cues.length || B.held || B.broken || B.close || h.near > 0 || this.b.clip) return
    const c = this.core(); if (!c || c.open < .5) return; const d = Math.hypot(m.x - c.s[0], m.y - c.s[1]) / c.s[2]; if (d > .30) { this.fresh = true; return } if (!this.fresh) return; this.fresh = false; G.next = this.clock + 5; if (this.r() < .3) return; G.left--; G.next = this.clock + this.r.in(9, 16); B.run(guard.call(B, this), { name: 'guard' }) }
}

// ================================================================= the last part of the waking, on his feet: he turns to you, shakes himself, and says what he thinks of it
export function* woke(mood, S) {
  const B = this.b, g = B.eye.goal, r = this.r, SH = (a, t0 = 0) => [1, -1, .75, -.6, .35, -.15, 0].map((k, i) => ({ t: t0 + .10 + i * .095, chest: [a * k, 7 - 3 * Math.abs(k), a * .22 * k], pel: [-a * .35 * k, 3, 0], shake: -a * .9 * k, hL: ['c', .13 + .05 * k, .44 + .05 * Math.abs(k), -.46], hR: ['c', .13 - .05 * k, .44 + .05 * Math.abs(k), -.46], gL: LOOSE, gR: LOOSE, sn: 2.1 }))
  const shake = function* (a) { yield* this.play([...SH(a), { t: .95, chest: [0, 3, 0], pel: [-2, 2, 0], shake: 0, sn: 1 }], { rate: 1, until: .85, on: [[.08, () => { this.emit('shakeOff', { strength: a / 16 }); S.dust([B.root[0], 0, B.root[1] + .1], .5) }]] }) }, turn = function* (max) { B.tempo = mood === 'offended' ? 1.7 : 1.25; B.take('front', -84); yield this.soon(max); B.tempo = 1 }
  try {
    if (mood === 'groggy') { // where is up? A hand to the helmet, one step to catch himself, and only then he sees you
      g.lid = [.55, .30, 0]; g.iris = .8; B.look.hz = 1.2; this.focus = 'user'; const w = (t, k) => ({ t, hip: [-.02, .055 * k, -.06], chest: [5 * k, 10, 7 * k], pel: [0, 3, 4 * k], tilt: 9 * k, hR: ['h', .15, -.17, .16], eR: [.05, 1, .1], gR: FLAT, aR: ['h', .05, 1, .3, -1, 0, 0], hL: ['c', .16, .52 + .06 * k, -.36], gL: OPEN }); yield* turn.call(this, 1.6); this.cue(.55, () => B.stagger(-.11, .02, .7)); yield* this.play([w(.45, .6), w(1.0, -1), w(1.55, .8), w(2.0, -.35)], { until: 1.95, rate: 1 }); yield* shake.call(this, 13); g.lid = [.34, .16, 0]; g.iris = .45; B.blink(2); yield .35; S.up(); yield* this.play([{ t: .4, tilt: 11, chest: [0, 6, 3] }, { t: 1.6, tilt: 12 }], { out: .5, rate: 1 }); g.lid = [.18, .08, 0] }
    else if (mood === 'offended') { // hands on the hips. You know exactly what you did
      g.lid = [.44, .22, 15]; g.iris = .3; this.focus = 'user'; yield* turn.call(this, 1.0); yield* shake.call(this, 17); g.lid = [.46, .24, 16]; const hips = { hL: ['p', .10, .30, .06], hR: ['p', .10, -.30, .06], eL: [-.25, 1, .1], eR: [-.25, 1, .1], gL: FIST, gR: FIST, aL: 0, aR: 0 }; this.cue(.42, () => S.up()); yield* this.play([{ t: .30, m: 'hit', ...hips, chest: [8, -6, 0], hip: [-.03, .04, -.05], sn: 1.6 }, { t: .7, ...hips, chest: [8, 6, 0], nod: 8 }, { t: 1.1, nod: 0 }, { t: 1.5, ...hips, chest: [26, -8, -3], tilt: -5 }, { t: 2.3, ...hips, chest: [28, -9, -3], tilt: -6 }], { until: 1.35, rate: 1 }); this.focus = [2.4, 1.9, 2.0]; yield 1.0; this.focus = 'user'; yield .7; B.release(.5); g.lid = [.34, .16, 10] }
    else { // asleep? He? He was only resting his lens. A stretch, a look round, a little dusting off
      g.lid = [.42, .22, 0]; this.focus = 'user'; yield* turn.call(this, 1.5); yield* this.play([{ t: .55, hL: ['c', .10, .60, .30], hR: ['c', .10, .60, .30], eL: [-.3, 1, .1], eR: [-.3, 1, .1], gL: FIST, gR: FIST, chest: [0, -14, 0], hip: [.02, 0, .0], uL: [-4, 12], uR: [-4, 12], jaw: 12, lid: [.75, .5, 0] }, { t: 1.1, hL: ['c', .04, .62, .36], hR: ['c', .04, .62, .36], chest: [6, -17, 5], jaw: 15, lid: [.85, .6, 0] }, { t: 1.5, chest: [-5, -15, -5], jaw: 8 }, { t: 1.9, hL: ['c', .13, .42, -.46], hR: ['c', .13, .42, -.46], chest: [0, 3, 0], jaw: 0, uL: [0, 0], uR: [0, 0], lid: [.1, 0, -4], gL: LOOSE, gR: LOOSE }], { until: 1.85, rate: 1, on: [[.5, () => this.emit('creak', { strength: .4 })]] }); yield* shake.call(this, 10); this.focus = [-2.2, 1.7, 2]; yield .45; this.focus = [2.2, 1.7, 2]; yield .45; this.focus = 'user'; g.lid = [.08, 0, -4]; yield .25; S.up(); yield* this.play([{ t: .35, uL: [0, 11], uR: [0, 11], hL: ['c', .24, .52, -.26], hR: ['c', .24, .52, -.26], gL: OPEN, gR: OPEN, aL: ['c', .7, .7, .1, 0, 0, 1], aR: ['c', .7, .7, .1, 0, 0, 1], tilt: 9 }, { t: 1.0, tilt: 10 }, { t: 1.35, uL: [0, 0], uR: [0, 0], hL: ['c', .13, .42, -.46], hR: ['c', .13, .42, -.46], aL: 0, aR: 0, tilt: 0 }], { out: .5, rate: 1 }) }
    this.lock = 0; yield .3
  } finally { B.tempo = 1; B.look.hz = null; if (S.state !== 'on' && S.state !== 'falling' && S.state !== 'off') S.up() }
}
// The hand over the switch, and one eye on the pointer. It is no lock: a click goes through, or is swatted away once
function* guard(S) {
  const B = this.b, g = B.eye.goal, w = this.w, m = w.mouse, near = d => { const c = S.core(); return c && m.in && Math.hypot(m.x - c.s[0], m.y - c.s[1]) / c.s[2] < d }, at = (o = 0, u = 0) => { const c = S.core(), l = c ? B.toChest(add(c.at, mul(rot(B.rig.frame('spine_03'), [1, 0, 0]), .135)), 'R') : [.36, 0, -.25]; return ['c', Math.max(.30, l[0]), l[1] + .11 + o, l[2] + .02 + u] }, P0 = at(), hold = { hR: P0, eR: [-.05, 1, -.35], gR: FLAT, aR: ['c', .1, -1, .12, -1, 0, 0] }
  this.answer = { max: 9 }; this.focus = 'pointer'; g.lid = [.34, .16, 9]; g.iris = .3
  try {
    S.emit('guardCore'); yield* this.play([{ t: .34, m: 'hit', ...hold, chest: [12, 7, 0], hip: [-.05, 0, -.05], sn: 1.5 }, { t: .8, ...hold, chest: [14, 8, 0] }], { hold: 1, until: .3, rate: 1 }); S.covering = true; S.slap = null; const from = this.t; let seen = this.t
    while (this.t - from < 6 && this.t - seen < .9) { yield 0; if (near(.45)) seen = this.t; if (S.slap != null) { S.slap = null; g.lid = [.10, 0, 12]; yield* this.play([{ t: .07, ...hold, hR: [P0[0], P0[1] + .10, P0[2] + .13, P0[3] - .02].map((v, i) => i === 0 ? 'c' : [P0[1] + .10, P0[2] + .16, P0[3] + .02][i - 1]), sn: 3 }, { t: .2, m: 'hit', ...hold, chest: [16, 10, 0], sn: 2 }, { t: .4, shake: 8 }, { t: .6, shake: -8 }, { t: .8, shake: 0, ...hold }], { hold: 1, until: .8, rate: 1 }); seen = this.t } }
  } finally { S.covering = false; B.release(.4); g.lid = [.12, .05, 0] }
}
