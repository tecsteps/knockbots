// The fight's clips strike at the height of an equal opponent. This bends a strike down to a small one: the whole path of the fist or foot is shifted by
// the same amount, a little from the back and the rest from the limb, so that the swing keeps its shape. Worked out in the robot's own unmirrored space.
import * as THREE from 'three'
import { clamp, smooth, sub, add, mul, dot, len, vmix, rot, qmul, qinv, qnorm, qaxis, slerp, between, unit, Q0 } from './num.js'
const HAND = s => [['forearm_' + s, .35], ['upperarm_' + s, .8], ['spine_03', .3], ['spine_02', .25], ['spine_01', .25]], FOOT = s => [['shin_' + s, .4], ['thigh_' + s, .95], ['hips', .10]], HEAD = [['neck', .3], ['spine_03', .5], ['spine_02', .5], ['spine_01', .55]]
const V = new THREE.Vector3(), KNUCKLES = .15 /* from the wrist to the top of the fist */
export class Reach {
  constructor(bot) { this.bot = bot; this.tip = {}; this.kept = new Map() }
  undo() { for (const [o, q] of this.kept) o.quaternion.copy(q); this.kept.clear() } // the mixer only writes what changed, so the bent bones go back before the next pose
  // bone in the robot's own space: [place, turn]
  at(b) { let p = [0, 0, 0], q = Q0; for (; b && b !== this.bot.root; b = b.parent) { const k = [b.quaternion.x, b.quaternion.y, b.quaternion.z, b.quaternion.w], s = b.scale.x; p = add(rot(k, mul(p, s)), b.position.toArray()); q = qmul(k, q) } return [p, q] }
  learn(list) { // which limb reaches furthest when the strike lands
    const b = this.bot, B = b.bones; for (const [clip, f, y] of list) { if (!b.act[clip]) continue; b.pose(clip, f, 0, 0, true); let best = null; for (const n of ['hand_L', 'hand_R', 'foot_L', 'foot_R', 'head']) { const p = this.at(B[n])[0], x = p[0] - (n === 'head' ? /head/.test(clip) ? -.5 : .5 : n[0] === 'f' && !/boot|round|sweep|dive/.test(clip) ? .8 : 0); if (!best || x > best.x) best = { n, x, p } } best.front = this.skin(best.n, best.p); this.tip[clip] = best; this.aim(clip, f, f, 4, b.root.localToWorld(new THREE.Vector3(best.p[0] + best.front, y, 0)).toArray()); best.far = this.at(B[best.n])[0][0] + best.front; this.undo() } }
  skin(n, p) { // how far the real metal stands out in front of the bone: knuckles, sole, brow
    const b = this.bot, own = n === 'head' ? /^(head|jaw)$/ : n[0] === 'h' ? RegExp('^(hand|index|middle|ring|pinky)_.*' + n.at(-1) + '$') : RegExp('^(foot|toe)_' + n.at(-1)), v = new THREE.Vector3(); let far = -9; b.root.updateMatrixWorld(true)
    b.root.traverse(m => { if (!m.isSkinnedMesh || !m.visible) return; const a = m.geometry.attributes, B = m.skeleton.bones, is = B.map(o => own.test(o.name)); for (let i = 0; i < a.position.count; i += 7) { let k = 0; for (let j = 1; j < 4; j++) if (a.skinWeight.getComponent(i, j) > a.skinWeight.getComponent(i, k)) k = j; if (!is[a.skinIndex.getComponent(i, k)]) continue; m.getVertexPosition(i, v); b.root.worldToLocal(v.applyMatrix4(m.matrixWorld)); if (Math.abs(v.z - p[2]) < .2) far = Math.max(far, v.x - p[0]) } }); return far > 0 ? Math.min(far, .34) : .13 }
  touch(clip) { // the point in the room where this strike really touches: knuckles, sole or brow as they are drawn now
    const t = this.tip[clip]; if (!t) return null; const p = this.at(this.bot.bones[t.n])[0], v = V.set(p[0] + t.front * (clip === 'upper' ? .35 : .8), p[1] + (clip === 'upper' ? .11 : 0), p[2]); this.bot.root.localToWorld(v); return v.toArray() }
  reach(clip) { const t = this.tip[clip]; return t ? t.far : 0 } // from his middle to the point that touches
  // clip and frame now showing, contact frames of the move, the point on the other one's surface that is to be touched
  aim(clip, f, start, active, goal) {
    const t = this.tip[clip], on = t && goal ? smooth((f - start * .35) / (start * .6)) * (1 - smooth(clip === 'upper' ? (f - start - .9) / 3.6 /* the uppercut goes on upwards, over his head */ : (f - start - active) / 9)) : 0; if (on <= .001) return 0
    const b = this.bot, B = b.bones, g = V.set(...goal); b.root.worldToLocal(g); let d = [g.x - t.front - t.p[0], g.y - t.p[1], g.z - t.p[2]]; d[0] = clamp(d[0], -.4, /air/.test(clip) ? .4 : .26); d[1] = clamp(d[1], -.95, .3); d[2] = clamp(d[2], -.3, .3)
    const chain = t.n === 'head' ? HEAD : t.n[0] === 'h' ? HAND(t.n.at(-1)) : FOOT(t.n.at(-1)), want = add(this.at(B[t.n])[0], mul(d, on))
    for (const [n] of chain) if (!this.kept.has(B[n])) this.kept.set(B[n], B[n].quaternion.clone()); for (let it = 0; it < 4; it++) for (const [n, k] of chain) { const o = B[n], [p, q] = this.at(o), e = this.at(B[t.n])[0], a = sub(e, p), c = sub(want, p); const R = slerp(Q0, between(unit(a), unit(c)), k * (it ? .7 : 1)), par = this.at(o.parent)[1], l = qnorm(qmul(qinv(par), qmul(R, q))); o.quaternion.set(...l) }
    const e = this.at(B[t.n])[0]; this.left = [g.x - t.front - e[0], g.y - e[1]]; return on // what the limb could not do
  }
  // The uppercut against a small one: he bends down over his hips, the elbow stays low and bent, and the knuckles come up from below to the point `chin`. w: how much of it
  scoop(chin, w) {
    const t = this.tip.upper; if (!t || w < .002) return 0; const b = this.bot, B = b.bones, s = t.n.at(-1), keep = n => { if (!this.kept.has(B[n])) this.kept.set(B[n], B[n].quaternion.clone()) }, turn = (n, R) => { keep(n); const q = this.at(B[n])[1], par = this.at(B[n].parent)[1]; B[n].quaternion.set(...qnorm(qmul(qinv(par), qmul(R, q)))) }
    for (const n of ['spine_01', 'spine_02', 'spine_03']) turn(n, qaxis([0, 0, 1], -.15 * w)); const U = 'upperarm_' + s, F = 'forearm_' + s, H = 'hand_' + s, P = n => this.at(B[n])[0], S = P(U), E = P(F), W = P(H), l1 = len(sub(E, S)), l2 = len(sub(W, E)), g = V.set(...chin); b.root.worldToLocal(g)
    let G = [g.x, g.y, g.z], up = [.5, .86, 0], el = E; for (let i = 0; i < 3; i++) { G = vmix(W, sub([g.x, g.y, g.z], mul(up, KNUCKLES)), w); const v = sub(G, S), d = clamp(len(v), .12, l1 + l2 - .012), u = unit(v), a = (l1 * l1 - l2 * l2 + d * d) / 2 / d, h = Math.sqrt(Math.max(0, l1 * l1 - a * a)), side = q => sub(q, mul(u, dot(q, u))), bend = unit(vmix(unit(side(sub(E, S))), unit(side([.25, -1, .1])), w)); el = add(S, add(mul(u, a), mul(bend, h))); up = unit(sub(add(S, mul(u, d)), el)) }
    turn(U, between(unit(sub(E, S)), unit(sub(el, S)))); const e = P(F); turn(F, between(unit(sub(P(H), e)), unit(sub(G, e)))); const r = P(H); this.left = [G[0] - r[0], G[1] - r[1]]; return w }
}
