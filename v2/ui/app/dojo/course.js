// Volt's signature as a lesson: three clean jabs charge the coil, then the rush, then the second press, and the uppercut comes (rules of version 2).
// While its row is chosen, jabs and rush are steps of it and do not change the row. The rules decide everything; this only watches them and tells the page.
// The coil itself burns in every row: three lamps on each forearm, one per clean jab.
import * as THREE from 'three'
import { RULES } from '../rules.js'
import { clamp, mix, smooth } from './num.js'
export const ID = 'full-coil', COIL = RULES.coil
const UPPER = 15, SIG = 16, STEPS = { jab: 1, 'low-jab': 1, signature: 1 }, STAGE = 75, HOLD = 76, CHARGE = 77, USED = 8 + 15, K = { jab: 16, sig: 256 }

export class Course {
  constructor(room) { this.r = room; this.on = false; this.reset() }
  reset() { this.n = 0; this.act = 0; this.armed = this.open = this.hit = false; this.at = 'jab'; this.lamps?.dark() }
  choose(id) { const v = id === ID; if (v !== this.on) { this.on = v; this.tell(this.at) } }
  takes(id) { return this.on && !!STEPS[id] } // a step of the lesson: the row stays
  get finale() { const R = this.r; return R.pl[0][4] === UPPER && R.g[STAGE] === 2 }
  tell(at, more = {}) { this.at = at; this.r.ctx.onCourse?.(at, { n: this.n, own: !this.r.demo, on: this.on, ...more }) }
  // once in every tick, after the rules
  step() {
    const R = this.r, g = R.g, act = R.pl[0][4], n = g[CHARGE], hit = R.i[USED] === 1
    if (act === SIG && this.act !== SIG) { this.armed = g[HOLD] === 1; this.hit = false; if (!this.armed) this.tell('early') }
    if (n !== this.n) { const more = n > this.n; this.n = n; if (more) { R.emit('coil', { count: n, strength: n / COIL }); if (!R.calm()) R.fx.zap(() => this.lamps.spots(n - 1), .28, 2, .55); this.tell(n >= COIL ? 'full' : 'jab') } }
    if (act === SIG && this.armed && !this.open && !this.hit && hit) { this.open = this.hit = true; R.emit('second', { strength: .5 }); this.tell('again') }
    if (act === UPPER && this.finale && this.act !== UPPER) { this.open = this.armed = false; this.won = false; this.tell('finale') }
    if (this.act === UPPER && act !== UPPER && this.at === 'finale') this.tell('jab') // past him after all
    if (this.act === SIG && act !== SIG && this.armed) { this.armed = this.open = false; this.tell(this.hit ? 'late' : 'missed') }
    this.act = act }
  done() { if (this.won) return; this.won = true; const own = !this.r.demo; if (own) this.r.done.add(ID); this.tell('done') } // the uppercut has landed
  // ---------- shown on request: like a player, by what he sees and not by the clock. The small one hops and stumbles, so no fixed script would meet him
  play(D, a, b, ready, f, r) {
    const T = this.r.toy, d = Math.abs((T ? T.core().p[0] : b[0]) - a[0]), free = !a[6] && !a[1], full = this.n >= COIL, m = full ? 1.75 : 1.3; D.wait = (D.wait || 0) - 1; if (!D.seen) { D.seen = 1; if (this.at === 'done') this.tell('jab') } if (D.t > 1500) return null
    if (this.act === UPPER) { if (D.rushed) D.end = 1; return 0 } // an uppercut that was still under way when he was asked does not count
    if (D.end) return free && ++D.end > 26 ? null : 0
    if (this.act === SIG) { D.rushed = this.armed; if (!this.open) return 0; D.late = (D.late || 0) + 1; return D.late > 14 && D.late < 18 ? K.sig : 0 } // long enough that one sees: it is a second press
    if (D.tap > 0) { D.tap--; return D.key } D.late = 0; if (!free || !ready) return 0
    if (Math.abs(d - m) > .1) return d > m ? f : Math.abs(a[0]) < 4.4 ? r : 0
    if (D.wait > 0) return 0; D.key = full ? K.sig : K.jab; D.tap = 2; D.wait = this.n === COIL - 1 ? 34 : full ? 60 : 24; return D.key }
  // ---------- the lamps
  tick(dt) { (this.lamps ??= new Lamps(this.r.bot)).tick(dt, this.r.live ? Math.max(this.n, this.armed || this.finale ? COIL : 0) : 0, this.open) }
  hide() { this.lamps?.dark() }
}

// Three short bars across the coil pack on the outside of each forearm. Dark they are nearly black; they come up over a quarter of a second and go out as slowly
class Lamps {
  constructor(bot) { this.bot = bot; this.k = [0, 0, 0]; this.l = []; this.v = new THREE.Vector3(); for (const s of 'LR') this.fit(s) }
  fit(s) { // where the metal is: the points of the forearm's skin that stand out furthest, at three places between elbow and wrist
    const bone = this.bot.bones['forearm_' + s], hand = this.bot.bones['hand_' + s], P = [], v = new THREE.Vector3(), M = new THREE.Matrix4(); this.bot.root.updateMatrixWorld(true)
    this.bot.root.traverse(m => { if (!m.isSkinnedMesh || !/arm_[LR]/.test(m.name) || /wound|cap_|decal/.test(m.name)) return; const i = m.skeleton.bones.findIndex(b => b === bone); if (i < 0) return; M.multiplyMatrices(m.skeleton.boneInverses[i], m.bindMatrix); const a = m.geometry.attributes; for (let n = 0; n < a.position.count; n += 2) for (let k = 0; k < 4; k++) if (a.skinIndex.getComponent(n, k) === i && a.skinWeight.getComponent(n, k) > .6) { v.fromBufferAttribute(a.position, n).applyMatrix4(M); P.push(v.toArray()) } })
    const W = bone.matrixWorld, q = new THREE.Quaternion(), inv = new THREE.Matrix4().copy(W).invert(), h = hand.getWorldPosition(new THREE.Vector3()).applyMatrix4(inv), len = h.length(), ax = h.clone().normalize(); this.bot.root.getWorldQuaternion(q)
    const out = new THREE.Vector3(0, 0, 1).transformDirection(inv).addScaledVector(ax, -new THREE.Vector3(0, 0, 1).transformDirection(inv).dot(ax)).normalize(), side = new THREE.Vector3().crossVectors(ax, out)
    this.l.push(...[.36, .52, .68].map((t, i) => { let far = .04; for (const p of P) { v.fromArray(p); const u = v.dot(ax); if (Math.abs(u - len * t) < .05 && Math.abs(v.dot(side)) < .06) far = Math.max(far, v.dot(out)) }
      const g = new THREE.Group(), mat = new THREE.MeshBasicMaterial({ color: DARK, toneMapped: false }), glow = new THREE.SpriteMaterial({ map: halo(), color: '#7cc4ff', transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }), bar = new THREE.Mesh(BAR(), mat), rim = new THREE.Mesh(RIM(), new THREE.MeshStandardMaterial({ color: '#23262d', metalness: .8, roughness: .45 })), sp = new THREE.Sprite(glow); rim.castShadow = true; sp.scale.setScalar(.2); sp.position.z = .02; g.add(rim, bar, sp)
      g.position.copy(ax).multiplyScalar(len * t).addScaledVector(out, far); g.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(side, ax, out)); g.visible = false; bone.add(g); return { g, mat, glow, i } })) }
  tick(dt, n, now) { let any = false; for (let i = 0; i < 3; i++) { this.k[i] = clamp(this.k[i] + (i < n ? dt : -dt) / .28); any ||= this.k[i] > 0 } for (const o of this.l) { const k = smooth(this.k[o.i]); o.g.visible = true; o.mat.color.copy(DARK).lerp(LIT, k); o.glow.opacity = .4 * k } this.any = any }
  spots(i) { const l = this.l.filter(o => o.i === Math.max(0, i)).map(o => o.g.getWorldPosition(this.v).toArray()), far = this.l.filter(o => o.i === 2).map(o => o.g.getWorldPosition(this.v).toArray()); return l.flatMap((p, k) => [p, [far[k][0] + .05, far[k][1] - .06, far[k][2]]]) }
  dark() { this.k.fill(0); for (const o of this.l) { o.g.visible = false; o.glow.opacity = 0; o.mat.color.copy(DARK) } }
}
const DARK = new THREE.Color('#10151d'), LIT = new THREE.Color('#a9dcff'); let bar_, rim_, halo_
const BAR = () => bar_ ??= new THREE.BoxGeometry(.074, .024, .014), RIM = () => rim_ ??= new THREE.BoxGeometry(.094, .042, .05).translate(0, 0, -.021)
const halo = () => { if (halo_) return halo_; const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, 'rgba(255,255,255,.8)'); g.addColorStop(.35, 'rgba(255,255,255,.25)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64); return halo_ = new THREE.CanvasTexture(c) }
