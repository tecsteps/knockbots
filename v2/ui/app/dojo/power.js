// The nine signatures besides Volt's (his: course.js). The rules decide everything (engine/rules/CONTRACT.md); this file shows it: which clip runs at which moment (the same choice
// as engine/src/anim/sig/*.h), what it does to the small one, and what is seen on the floor and in the air: crescent, wave, ice, rings, steam, claw marks. Flat, in the paint of the page.
import * as THREE from 'three'
import { RULES } from '../rules.js'
import { clamp, mix, smooth } from './num.js'
import { Steam } from '../alive/steam.js'
const SIG = 16, DIVE = 10, STAGE = 75, HOLD = 76, CHARGE = 77, ICE = 78, MELT = 79, USED = 8 + 15, R = RULES
const row = n => ({ start: R.moves[n][0], active: R.moves[n][1], last: R.moves[n][2], reach: R.moves[n][5] })
export const front = (n, f) => { const m = row(16 + n); return 1.35 + (m.reach - 1.35) * clamp((f - m.start) / (m.active - 1)) } // how far crescent, wave and ice have come

export class Power {
  constructor(room) { this.r = room; this.show = null; this.reset() }
  reset() { this.act = -1; this.stage = 0; this.from = 0; this.hit = this.near = this.fists = this.stepped = false; this.held = 0; this.push = 0; this.slipT = 0; this.turned = false; this.at = 0; this.mark = 0; this.claw = null; this.show?.clear() }
  get id() { return this.r.id } get n() { return this.r.K?.n ?? 0 }
  get encore() { const p = this.r.pl?.[0]; return this.id === 'halo' && !!p && p[4] === DIVE && this.r.g[STAGE] === 2 }
  get on() { return this.id !== 'volt' && this.r.pl?.[0][4] === SIG }
  get crossing() { return this.on && this.r.g[STAGE] === 2 && (this.id === 'viper' || this.id === 'echo') } // he is under or over the small one: nobody pushes anybody
  get charge() { return this.id === 'brass' ? this.r.g[CHARGE] : 0 }
  get ice() { return this.id === 'frost' && this.r.g[MELT] > 0 ? this.r.g[ICE] : null }
  onIce(x, more = 0) { return this.ice !== null && Math.abs(x - this.ice) < R.iceHalf + more }
  // does the blow look for him by itself (over the floor), or is it metal that has to touch him?
  alone(a) { return this.on && (this.id === 'ronin' || this.id === 'frost' || this.id === 'anubis' || this.id === 'titan' && !this.fists) }
  window(A, a) { return this.on && this.id === 'onyx' && this.r.g[STAGE] === 2 ? [this.r.g[HOLD], 5] : [A[1], A[2]] } // Onyx' second claw has a time of its own
  meet(a, T) { // before the rules: Titan's fists or his wave? They ask the same question at the same distance
    if (!this.on || this.id !== 'titan') return; const P = T.core().p, d = (P[0] - a[0]) * a[2]; if (a[5] < row(19).start) this.fists = d > -.2 && d - .04 * Math.max(0, 9 - a[5]) * (a[7] * a[2] > .02 ? 1 : 0) < R.fistReach + .12 }
  // ---------- once in every tick, after the rules
  step(a, b) {
    if (this.id === 'volt') return; const G = this.r.g, T = this.r.toy, act = a[4], stage = G[STAGE], I = this.r.i, now = act === SIG, room = this.r; if (now && this.act !== SIG) { this.stage = 0; this.from = 0; this.hit = this.stepped = this.turned = false; this.held = 0; this.mark = 0; this.dist = T ? Math.abs(T.core().p[0] - a[0]) : 9; this.steam = this.id === 'brass' ? G[HOLD] : 0; room.emit('power', { move: this.id, at: 'start', strength: .6 }) }
    if (now) { if (this.id === 'ronin' || this.id === 'anubis') this.held = Math.max(this.held, G[HOLD]); if (this.id === 'titan' && a[7] * a[2] > .03 && a[5] < 14) this.stepped = true; const s = row(16 + this.n).start; if (a[5] >= s && !this.mark) { this.mark = 1; this.out(a) } }
    if (stage !== this.stage) { this.stage = stage; this.from = a[5]; if (stage === 2) this.second(a, b, T) }
    if (this.encore && T && T.state !== 'up' && !room.landed) { const P = T.core().p, vx = clamp((a[0] + a[2] * .6 - P[0]) * 7, -3, 3); for (const b of T.W.bodies) if (b.live && T.held(b)) { b.v[0] += (vx - b.v[0]) * .4; if (b.v[1] < .3 && P[1] < 1.3) b.v[1] += (.3 - b.v[1]) * .4 } } // he hangs in the air for as long as she needs to come down: who presses Kick in time hits
    if (this.id === 'frost') { const v = G[MELT] > 0; if (v && !this.iced) { this.show_.ice(G[ICE]); room.emit('power', { move: 'frost', at: 'ice', strength: .8 }) } this.iced = v; if (this.slipT > 0) this.slipT--; if (v && T?.state === 'up' && !(T.stun > 0) && T.air.y <= 0 && this.slipT <= 0 && !now && this.onIce(T.x, -.08) && T.hold > .9) this.slip(T, Math.sign(T.x - a[0]) || 1) }
    if (this.act === SIG && !now) room.emit('power', { move: this.id, at: 'end', strength: .3 }); this.act = act }
  out(a) { // the moment it leaves him
    const S = this.show_, d = a[2], x = a[0], room = this.r, q = room.calm() ? .3 : 1; if (this.id === 'ronin') S.crescent(x, d, this.held); else if (this.id === 'titan') { room.shake[1].v += (this.fists ? 60 : 120) * q; if (!this.fists) S.wave(x, d); room.fx.dust(x + d * .8, .2, .8) } else if (this.id === 'anubis') S.rings(x + d * .7, 1.35, d, this.stage === 2 ? 1 : -1); else if (this.id === 'brass') S.pipes(2 + this.steam); else if (this.id === 'frost') S.lance(x, d); else if (this.id === 'halo') room.fx.dust(x, .1, .5); room.emit('power', { move: this.id, at: this.id === 'titan' ? this.fists ? 'fists' : 'wave' : this.id === 'anubis' ? this.stage === 2 ? 'push' : 'pull' : 'out', strength: .9 }) }
  second(a, b, T) { // the choice has been made
    const room = this.r; if (this.id === 'viper') { room.emit('power', { move: 'viper', at: 'through', strength: .7 }); room.fx.dust(a[0], .1, .6, a[2]); if (T) { T.stun = Math.max(T.stun, .9); T.straddle = { t: 0, len: 16 / 30 }; T.fooled = T.t + 1.5; T.face.set('oh', 1); T.air.v = 2.1; T.say('hop', { strength: .5 }) } }
    else if (this.id === 'echo') { room.emit('power', { move: 'echo', at: 'over', strength: .7 }); if (T) { T.stun = Math.max(T.stun, 1.25); T.fooled = T.t + 1.7; T.act = null; T.do('dizzy'); T.watch = { t: T.t + .8, p: () => [room.me.x, room.me.y + 1.4, .4] } } }
    else if (this.id === 'onyx') { this.mark = 1; room.own(room.g[HOLD], 5); room.landed = false; room.swing = 'signature'; room.told = false; room.zone = 'head'; room.emit('power', { move: 'onyx', at: 'second', strength: .8 }) } else if (this.id === 'ronin') room.emit('power', { move: 'ronin', at: 'turned', strength: 1 }) }
  // ---------- contact: what becomes of the small one. Goes with the hit (toy.js, special)
  how() { const G = this.r.g; switch (this.id) { case 'ronin': return { how: 'cut' }; case 'halo': return { how: 'rise' }; case 'titan': return { how: this.fists ? 'fists' : 'wave' }; case 'viper': return { how: 'slide' }; case 'echo': return { how: 'spring' }; case 'frost': return { how: 'ice' }; case 'anubis': return { how: this.stage === 2 ? 'push' : 'pull', way: Math.max(0, this.dist - .95) }; case 'brass': return { how: 'boil', steam: this.steam }; case 'onyx': return { how: this.stage === 2 ? 'claw2' : 'claw' } } return {} }
  struck() { this.hit = true; const a = this.r.pl[0]; if (this.id === 'onyx') this.show_.claw(this.r.aimAt?.p, a[2], this.stage === 2) ; if (this.id === 'brass') this.show_.steam(a[0] + a[2] * .9, 1.3, 2 + this.steam) }
  slip(T, d) { this.slipT = 75; const room = this.r; room.emit('power', { move: 'frost', at: 'slip', strength: .7, x: T.x }); T.slip(d); room.master.fell() }
  // holds him where the rules have him. true: the room leaves him alone in this tick
  leads(a, b, T) { if (this.id === 'anubis' && this.hit && T.state === 'up' && T.stun > 0) { const s = Math.sign(T.x - a[0]) || 1, x = a[0] + s * Math.max(.98, (b[0] - a[0]) * s); T.x = T.tx = clamp(mix(T.x, x, .8), -4.5, 4.5); T.dodge = null; return true } if (this.crossing) { T.tx = T.x; T.dodge = null; b[0] = T.x; b[7] = 0; return true } return false }
  // ---------- which clip, which frame. After engine/src/anim/sig/*.h
  clip(al) {
    const r = this.r, a = r.pl[0], act = a[4], info = r.bot.dressed, encore = this.id === 'halo' && act === DIVE && r.g[STAGE] === 2; if (this.id === 'volt' || !info || act !== SIG && !encore) return null
    if (encore) return ['sig_encore', this.time('sig_encore', row(DIVE), a[5] + al, a[6]), 3.5]
    const stands = r.prev[0].act === SIG && r.prev[0].frame === a[5], f = a[5] + (stands ? 0 : al), b = row(16 + this.n), len = Math.max(b.last, a[6]), m = { ...b, last: len }, main = r.K.sig, S = this.stage, e = f - this.from, plain = (c = main, bl = 4) => [c, this.time(c, m, f, len), bl]
    switch (this.id) {
      case 'ronin': { if (S !== 2) return plain(); const h = r.g[HOLD], lead = R.roninDelay - b.start, at = h < 0 ? lead + this.from + h + (stands ? al : 0) : lead + f; return at < 14 ? ['sig_turned', clamp(at, 0, 13.9), 3] : plain(main, 4) }
      case 'titan': { if (this.stepped && f < 13) return ['sig_aftershock_step', f, 4]; return this.fists ? plain('sig_aftershock_fists') : plain() }
      case 'viper': { if (S !== 2) return plain(); const turn = len - 8, t = f < turn ? Math.min(19.99, 20 * (f - this.from) / Math.max(1, turn - this.from)) : 20 + (f - turn); return this.flip('sig_sidewinder_through', t, 20, 3) }
      case 'echo': { if (S < 2) return plain(); if (S === 2) return this.flip('sig_rebound_over', e * 34 / Math.max(1, len - this.from), 26, 3); return ['sig_rebound_back', e * 28 / Math.max(28, len - this.from), 3] }
      case 'frost': { const back = this.back(a); if (f < 14) this.near = back; return plain(this.near ? 'sig_cold_near' : main, 5) }
      case 'anubis': { if (S === 2) return plain('sig_gravity_push', 5); if (stands) return ['sig_gravity_hold', Math.min(r.g[HOLD] + al, R.anubisHold - .1), 9]; return plain() }
      case 'onyx': return S === 2 ? ['sig_rift_second', this.time('sig_rift_second', { start: r.g[HOLD] - this.from, active: 5, last: len - this.from }, e), 5] : plain()
    } return plain() }
  back(a) { return !!(this.r.i[20] & (a[2] > 0 ? 1 : 2)) }
  flip(c, t, cut, bl) { const a = this.r.pl[0]; this.faced ??= a[2]; if (this.fromSeen !== this.from) { this.fromSeen = this.from; this.faced = a[2] } const done = a[2] !== this.faced; return [c, done ? Math.max(cut, t) : Math.min(cut - .01, t), done !== this.wasDone ? (this.wasDone = done, 0) : bl] }
  time(c, m, f) { const k = this.r.bot.dressed[c]; if (!k || k.startup < 0) return f; const s = m.start, e = s + m.active, S = k.startup, E = S + k.active, D = k.last; return f < s ? f * S / s : f < e ? S + (f - s) * (E - S) / (e - s) : E + (f - e) * (D - E) / Math.max(1, m.last - e) }
  get show_() { return this.show ??= new Show(this.r.stage.scene, this.r) }
  tick(dt) { this.show?.tick(dt, this.id === 'frost' ? this.r.g[MELT] : 0); if (this.id === 'brass' && this.r.live && this.charge > 0) { this.puff = (this.puff || 0) - dt * this.charge; if (this.puff < 0) { this.puff = 1.6; this.show_.pipes(1) } } }
}

// What the signatures leave in the room. Few flat shapes, made once
class Show {
  constructor(scene, room) { this.room = room; this.l = []; const mat = (c, o = 1) => new THREE.MeshBasicMaterial({ color: c, toneMapped: false, transparent: true, opacity: o, side: 2, depthWrite: false }), add = m => { m.visible = false; m.frustumCulled = false; scene.add(m); return m }
    this.cres = add(new THREE.Mesh(crescent(.78, .30), mat('#ffe9d2'))); this.cres2 = add(new THREE.Mesh(crescent(.70, .13), mat('#d11a24')))
    const o = blot(1, 26, .09), i = blot(.86, 26, .07); this.patch = add(new THREE.Mesh(o, mat('#f4fbff', .95))); this.patch2 = add(new THREE.Mesh(i, mat('#bfe4fb', .95))); for (const m of [this.patch, this.patch2]) { m.rotation.x = -Math.PI / 2; m.renderOrder = -3 } this.shine = add(new THREE.Mesh(new THREE.PlaneGeometry(.34, .05), mat('#ffffff', .9))); this.shine.rotation.x = -Math.PI / 2; this.shine.rotation.z = .5; this.shine.renderOrder = -2
    this.ring = [0, 1, 2].map(() => add(new THREE.Mesh(new THREE.RingGeometry(.88, 1, 40), mat('#fff3cf')))); this.stone = Array.from({ length: 9 }, (_, n) => add(new THREE.Mesh(spike(n), mat(n % 2 ? '#fbf8ea' : '#8d8468')))); this.ices = Array.from({ length: 7 }, (_, n) => add(new THREE.Mesh(spike(n + 3), mat(n % 2 ? '#ffffff' : '#bfe4fb')))); this.stars = [0, 1, 2, 3].map(n => add(new THREE.Mesh(star4(n % 2 ? .055 : .075), mat(n % 2 ? '#fff6d8' : '#ffc928')))); this.cuts = [0, 1, 2].map(() => add(new THREE.Mesh(claw(), mat('#ffe9d2')))) }
  clear() { this.vapour?.clear(); this.l.length = 0; for (const m of this.all()) m.visible = false; this.melt = 0 }
  all() { return [this.cres, this.cres2, this.patch, this.patch2, this.shine, ...this.ring, ...this.stone, ...this.ices, ...this.cuts, ...this.stars] }
  add(len, f) { this.l.push({ t: 0, len, f }); f(0, 0) }
  crescent(x, d, held) { const [n, s] = [1, row(17)], k = .85 + .3 * clamp(held / R.roninHold); this.add(s.active / 30 + .12, (t, u) => { const far = front(n, s.start + t * 30), fade = 1 - smooth((u - .7) / .3); for (const [m, z, q] of [[this.cres, .30, 1], [this.cres2, .32, 1]]) { m.visible = u < 1; m.position.set(x + d * (far - .55), 1.02, z); m.scale.set(d * k * q, k * q * (.9 + .2 * u), 1); m.material.opacity = fade } }) }
  wave(x, d) { const s = row(19); this.stone.forEach((m, i) => { const at = 1.1 + i * .42, t0 = clamp((at - 1.35) / (s.reach - 1.35)) * (s.active - 1) / 30; let puffed = false; this.add(t0 + .5, t => { const u = clamp((t - t0) / .5), h = smooth(u * 5) * (1 - smooth((u - .35) / .65)); m.visible = u > 0 && u < 1; m.position.set(x + d * at, 0, .12 + .16 * (i % 3) - .16); m.scale.set(.9 + .06 * i, (.34 + .05 * (i % 4)) * h, 1); if (u > 0 && !puffed) { puffed = true; this.room.fx.dust(x + d * at, .2, .22, d) } }) }) }
  lance(x, d) { const s = row(22); this.ices.forEach((m, i) => { const at = 1.2 + i * .5, t0 = clamp((at - 1.35) / (s.reach - 1.35)) * (s.active - 1) / 30; this.add(t0 + .55, t => { const u = clamp((t - t0) / .55), h = smooth(u * 6) * (1 - smooth((u - .4) / .6)); m.visible = u > 0 && u < 1; m.position.set(x + d * at, 0, .1 + .12 * (i % 3) - .12); m.scale.set(.8, (.26 + .06 * (i % 3)) * h, 1) }) }) }
  ice(x) { this.x = x; this.melt = 1; this.iceT = 0 }
  rings(x, y, d, way) { const T = this.room.toy, far = clamp(T ? Math.abs(T.core().p[0] - x) + .25 : 1.2, .7, 2.4), c = this.room.cam, w = c ? this.room.ctx.layout().w / c.ppm / 2 - .22 : 9; this.ring.forEach((m, i) => this.add(.62 + i * .1, t => { const u = clamp((t - i * .1) / .62), k = way > 0 ? u : 1 - u; m.visible = u > 0 && u < 1; const X = x + d * (.1 + far * k), out = c ? 1 - smooth((Math.abs(X - c.x) - w) / .18) : 1; m.position.set(X, y - .25 * k, .35); m.scale.set(.09 + .13 * k, .20 + .38 * k, 1); m.material.opacity = Math.sin(Math.PI * clamp(u)) * out; m.visible &&= out > .02 })) }
  // Brass: soft white steam, the same as on the home page. Out of his two pipes, and in a cloud where the punch lands
  get fog() { return this.vapour ??= new Steam(this.room.stage.scene, this.room.rand) }
  pipes(n) { const B = this.room.bot.bones, q = this.room.calm() ? .4 : 1; for (const s of 'LR') { const b = B['x_stack_' + s]; if (b) this.fog.jet(() => { const v = b.getWorldPosition(this.v ??= new THREE.Vector3()); return [[v.x, v.y + .12, v.z], [0, 1, 0]] }, .22 + .07 * n, { speed: 1.1 + .22 * n, size: .075 + .012 * n, rate: 24 * q, a: .55 }) } }
  steam(x, y, n) { const r = this.room.rand, q = this.room.calm() ? .4 : 1; this.fog.jet(() => { const a = r.in(-.6, 3.7); return [[x + r.in(-.08, .08), y + r.in(-.08, .08), r.in(.05, .3)], [Math.cos(a), Math.sin(a), 0]] }, .10 + .03 * n, { speed: 1.3 + .2 * n, size: .10, rate: 70 * q, a: .6 }) }
  claw(p, d, down) { if (!p) return; this.cuts.forEach((m, i) => this.add(.26, (t, u) => { const k = smooth(u * 4); m.visible = u < 1; m.position.set(p[0] - d * .05 + d * (i - 1) * .13, p[1] + (down ? .1 : -.1), .42); m.rotation.z = d * (down ? -.35 : .35); m.scale.set(d * 1, (down ? -1 : 1) * k, 1); m.material.opacity = 1 - smooth((u - .4) / .6) })) }
  dizzy(dt) { // he does not know where he is: stars round his head
    const T = this.room.toy, on = T && T.state === 'up' && T.has('head') && /^(totter|dizzy)$/.test(T.act?.n) && !this.room.course.on; this.spun = clamp((this.spun || 0) + (on ? dt * 7 : -dt * 5)); this.at = (this.at || 0) + dt; const p = T?.b.head.p
    this.stars.forEach((m, i) => { m.visible = this.spun > .02 && !!p; if (!m.visible) return; const a = this.at * 5.2 + i * Math.PI / 2; m.position.set(p[0] + Math.cos(a) * .36, p[1] + .30 + .05 * Math.sin(a * 2 + i), p[2] + Math.sin(a) * .30); m.rotation.z = this.at * 2.4 + i; m.scale.setScalar(this.spun * (1 + .22 * Math.sin(a))) }) }
  tick(dt, melt) {
    this.dizzy(dt); if (this.vapour) { const st = this.room.stage; this.vapour.u.f.value = st.h * st.pr / 2 / Math.tan(st.cam.fov * Math.PI / 360); this.vapour.tick(dt) }
    for (let i = this.l.length - 1; i >= 0; i--) { const e = this.l[i]; e.t += dt; const u = Math.min(1, e.t / e.len); e.f(e.t, u); if (u >= 1) { this.l.splice(i, 1); e.f(9, 1) } }
    const on = melt > 0; for (const m of [this.patch, this.patch2, this.shine]) m.visible = on; if (on) { this.iceT = (this.iceT || 0) + dt; const k = smooth(this.iceT / .22) * (.55 + .45 * smooth(melt / 40)) * smooth(melt / 8), w = R.iceHalf + .08; this.patch.position.set(this.x, .006, .1); this.patch2.position.set(this.x, .009, .1); this.patch.scale.set(w * k, .42 * k, 1); this.patch2.scale.copy(this.patch.scale); this.shine.position.set(this.x - .18 * k, .012, .02); this.shine.scale.setScalar(k) } }
}
function crescent(r, w) { const s = new THREE.Shape(), a = 1.15; s.absarc(0, 0, r, -a, a, false); s.absarc(-w * 1.25, 0, Math.hypot(r * Math.cos(a) + w * 1.25, r * Math.sin(a)), Math.atan2(r * Math.sin(a), r * Math.cos(a) + w * 1.25), -Math.atan2(r * Math.sin(a), r * Math.cos(a) + w * 1.25), true); const g = new THREE.ShapeGeometry(s, 24); g.translate(-r * .7, 0, 0); return g }
function blot(r, n, e) { const s = new THREE.Shape(); for (let i = 0; i <= n; i++) { const a = i / n * Math.PI * 2, q = r * (1 - e * (((i % n) * 7 % 5) / 4)); s[i ? 'lineTo' : 'moveTo'](Math.cos(a) * q, Math.sin(a) * q) } return new THREE.ShapeGeometry(s) }
function spike(n) { const s = new THREE.Shape(), k = (n * 37 % 10) / 10 - .5; s.moveTo(-.17, 0); s.lineTo(-.08 + .05 * k, .62); s.lineTo(.02 + .1 * k, 1); s.lineTo(.09, .5); s.lineTo(.18, 0); return new THREE.ShapeGeometry(s) }
function star4(r) { const s = new THREE.Shape(); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, q = i % 2 ? r * .42 : r; s[i ? 'lineTo' : 'moveTo'](Math.cos(a) * q, Math.sin(a) * q) } return new THREE.ShapeGeometry(s) }
function claw() { const s = new THREE.Shape(); s.moveTo(0, -.42); s.quadraticCurveTo(.16, 0, 0, .46); s.quadraticCurveTo(.07, 0, 0, -.42); return new THREE.ShapeGeometry(s) }
