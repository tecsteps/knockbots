// Does the metal of the big one touch the small one, and where? Asked in every picture of a strike that has not landed yet (room.js), whatever the small one is doing:
// standing, sitting, lying, flying, half repaired. A few hundred points of the big one's skin against the balls and corners the solver knows the small one by.
import * as THREE from 'three'
const SOLID = /^(head|jaw|neck|spine_0\d|hips|pauldron|upperarm|forearm|hand|(?:index|middle|pinky|thumb)_0\d|thigh|shin|kneecap|foot|toe)(_[LR])?$/, EACH = 26, V = new THREE.Vector3(), Q = [0, 0, 0]
export class Touch {
  constructor(bot, slow) { this.parts = []; const G = this.learn(bot); if (slow) this.more = G; else for (const _ of G); }
  *learn(bot) { // the points of every part in the space of its bone, spread over the whole part; in pieces, for who.js
    const by = new Map(), M = new THREE.Matrix4(); bot.root.updateMatrixWorld(true)
    const skins = []; bot.root.traverse(m => { if (m.isSkinnedMesh && !/wound|cap_|decal/.test(m.name)) skins.push(m) }); for (const m of skins) { const a = m.geometry.attributes, B = m.skeleton.bones, want = B.map(o => SOLID.test(o.name)); for (let i = 0; i < a.position.count; i += 2) { if (i % 1500 === 0) yield; let k = 0; for (let j = 1; j < 4; j++) if (a.skinWeight.getComponent(i, j) > a.skinWeight.getComponent(i, k)) k = j; const n = a.skinIndex.getComponent(i, k); if (!want[n]) continue; V.fromBufferAttribute(a.position, i).applyMatrix4(M.multiplyMatrices(m.skeleton.boneInverses[n], m.bindMatrix)); if (!by.has(B[n])) by.set(B[n], []); by.get(B[n]).push(V.clone()) } }
    for (const [bone, l] of by) { yield; const P = [l[0]], far = l.map(p => p.distanceToSquared(l[0])); while (P.length < Math.min(EACH, l.length)) { let k = 0; for (let i = 1; i < l.length; i++) if (far[i] > far[k]) k = i; P.push(l[k]); l.forEach((p, i) => far[i] = Math.min(far[i], p.distanceToSquared(l[k]))) } this.parts.push({ bone, P, r: Math.max(...P.map(p => p.length())) }) } }
  // the deepest touch: how deep (metres), at which point of the room, which of his parts, with what
  find(T) {
    const L = this.now ??= []; L.length = 0; for (const b of T.W.bodies) { if (!b.live || !T.held(b)) continue; b.wide ??= Math.max(...[...b.balls, ...b.hull].map(c => Math.hypot(c[0], c[1], c[2]) + c[3])); L.push(b) }
    let deep = 0, p = null, part = '', by = ''; for (const { bone, P, r } of this.parts) { const e = bone.matrixWorld.elements; for (const b of L) { if (Math.hypot(e[12] - b.p[0], e[13] - b.p[1], e[14] - b.p[2]) > r + b.wide) continue
      for (const q of P) { V.copy(q).applyMatrix4(bone.matrixWorld); const x = V.x - b.p[0], y = V.y - b.p[1], z = V.z - b.p[2]; if (x * x + y * y + z * z > b.wide * b.wide) continue; for (const l of [b.balls, b.hull]) for (const c of l) { b.at(c, Q); const d = c[3] - Math.hypot(V.x - Q[0], V.y - Q[1], V.z - Q[2]); if (d > deep) { deep = d; p = [V.x, V.y, V.z]; part = b.name; by = bone.name } } } } }
    return p && { d: deep, p, part, by } }
}
