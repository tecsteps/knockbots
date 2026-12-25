// Flat effects in the same paint as the type: dust where something heavy lands, blue arcs that jump over metal, sparks. One draw call each.
import * as THREE from 'three'
import { smooth, clamp, mix } from './num.js'
const ARCS = 12, SEG = 7, PUFFS = 44, CREAM = new THREE.Color('#fff0bf'), BLUE = new THREE.Color('#1d5cff'), CORE = new THREE.Color('#f2fbff')

export class Fx {
  constructor(scene, rand) {
    this.rand = rand; this.zaps = []; this.puffs = []; this.t = 0
    const quads = ARCS * SEG * 2, g = this.g = new THREE.BufferGeometry(), idx = []; for (let i = 0; i < quads; i++) idx.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 2, i * 4 + 1, i * 4 + 3)
    g.setIndex(idx); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(quads * 12), 3)); g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(quads * 12), 3))
    this.arcs = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, toneMapped: false, side: 2 })); this.arcs.frustumCulled = false; this.arcs.visible = false; this.arcs.renderOrder = 3
    this.blobs = new THREE.InstancedMesh(new THREE.CircleGeometry(1, 20), new THREE.MeshBasicMaterial({ toneMapped: false, color: '#fff' }), PUFFS); this.blobs.frustumCulled = false; this.blobs.visible = false; this.M = new THREE.Matrix4(); this.blobs.setColorAt(0, CREAM); scene.add(this.arcs, this.blobs) }
  dispose() { for (const m of [this.arcs, this.blobs]) { m.removeFromParent(); m.geometry.dispose(); m.material.dispose() } }
  clear() { this.zaps.length = this.puffs.length = 0; this.arcs.visible = this.blobs.visible = false }
  dust(x, z, k, dir = 0, y = 0) { // rolls away along the floor to both sides
    const r = this.rand, n = Math.round(3 + 7 * k); for (let i = 0; i < n; i++) { const s = i % 2 ? 1 : -1, v = r.in(.5, 1.5) * (.6 + k) * (s === Math.sign(dir) ? 1.35 : 1); this.add({ x: x + s * r.in(.05, .22), y: y + r.in(.02, .07), z: z + r.in(-.45, .1), vx: s * v, vy: r.in(.12, .55) * (.5 + k), s: r.in(.026, .06) * (.7 + .6 * k), life: r.in(.26, .52), c: CREAM, drag: 3.6 }) } }
  spark(p, n = 3, c = BLUE) { const r = this.rand; for (let i = 0; i < n; i++) { const a = r.in(0, 6.28), v = r.in(.8, 2.2); this.add({ x: p[0], y: p[1], z: p[2] + .2, vx: Math.cos(a) * v, vy: Math.sin(a) * v + .5, s: r.in(.012, .026), life: r.in(.16, .34), c, drag: 1, g: 5 }) } }
  smoke(p) { const r = this.rand; this.add({ x: p[0] + r.in(-.02, .02), y: p[1], z: p[2] - .05, vx: r.in(-.12, .12), vy: r.in(.35, .6), s: r.in(.03, .055), life: r.in(.6, 1), c: SOOT, drag: .6 }) }
  rise(x, y, z) { const r = this.rand; this.add({ x: x + r.in(-.42, .42), y, z: z + r.in(-.3, .25), vx: 0, vy: r.in(.7, 1.5), s: r.in(.012, .03), life: r.in(.35, .65), c: CREAM, drag: .4 }) } // a grain that falls upwards
  add(p) { if (this.pale && p.c === CREAM) p.c = this.pale; if (this.puffs.length >= PUFFS) this.puffs.shift(); p.t = 0; this.puffs.push(p) }
  // points: () => list of [x, y, z] on the metal; n arcs at a time, for len seconds
  zap(points, len, n = 5, size = 1) { this.zaps.push({ points, len, t: 0, n, size, list: [] }) }
  bolt(P, size) { const r = this.rand, i = r() * P.length | 0; let k = i, t = 0; while (P[k] === P[i] && t++ < 5) k = r() * P.length | 0; const j = Array.from({ length: SEG + 1 }, (_, n) => n && n < SEG ? r.in(-.055, .055) * size : 0); return this.span({ i, k, j, bow: r.in(-.35, .35), t: 0, life: r.in(.05, .13), w: r.in(.7, 1.25) * size, o: [] }, P) }
  span(z, P) { const a = P[z.i], b = P[z.k]; if (!a || !b) return null; const d = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]), bow = z.bow * Math.min(d, .4), o = z.o; o.length = 0
    for (let i = 0; i <= SEG; i++) { const u = i / SEG, e = Math.sin(Math.PI * u), nx = -(b[1] - a[1]) / (d || 1), ny = (b[0] - a[0]) / (d || 1), q = bow * e + z.j[i]; o.push([mix(a[0], b[0], u) + nx * q, mix(a[1], b[1], u) + ny * q, mix(a[2], b[2], u) + .05 * e]) } return z } // hangs on the metal it jumped from and to, wherever that has moved
  tick(dt, calm) {
    this.t += dt; let k = 0; const P = this.g.attributes.position, C = this.g.attributes.color
    const strip = (o, w, c, z) => { for (let i = 0; i < SEG; i++) { const a = o[i], b = o[i + 1], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / l, ny = (b[0] - a[0]) / l, W = n => w * (.25 + .75 * Math.sin(Math.PI * clamp((n + .35) / (SEG + .7)))), w0 = W(i), w1 = W(i + 1), v = k * 4; P.setXYZ(v, a[0] - nx * w0, a[1] - ny * w0, a[2] + z); P.setXYZ(v + 1, a[0] + nx * w0, a[1] + ny * w0, a[2] + z); P.setXYZ(v + 2, b[0] - nx * w1, b[1] - ny * w1, b[2] + z); P.setXYZ(v + 3, b[0] + nx * w1, b[1] + ny * w1, b[2] + z); for (let q = 0; q < 4; q++) C.setXYZ(v + q, c.r, c.g, c.b); k++ } }
    for (let i = this.zaps.length - 1; i >= 0; i--) { const z = this.zaps[i]; z.t += dt; if (z.t > z.len) { this.zaps.splice(i, 1); continue } const pts = z.points(), many = Math.ceil(z.n * (calm ? .4 : 1) * (1 - smooth((z.t / z.len - .55) / .45) * .7)); for (const b of z.list) b.t += calm ? dt * .3 : dt; z.list = z.list.filter(b => b.t < b.life && pts?.length > 1 && this.span(b, pts)); if (pts?.length > 1) while (z.list.length < many) z.list.push(this.bolt(pts, z.size))
      for (const b of z.list) { if (k > (ARCS * 2 - 2) * SEG) break; const f = b.w * (b.t > b.life * .6 ? .6 : 1); strip(b.o, .030 * f, BLUE, 0); strip(b.o, .0115 * f, CORE, .012) } }
    this.arcs.visible = k > 0; if (k) { this.g.setDrawRange(0, k * 6); P.needsUpdate = C.needsUpdate = true }
    let n = 0; for (let i = this.puffs.length - 1; i >= 0; i--) { const p = this.puffs[i]; p.t += dt; const u = p.t / p.life; if (u >= 1) { this.puffs.splice(i, 1); continue } const e = Math.exp(-p.drag * dt); p.vx *= e; p.vy = p.vy * e - (p.g || 0) * dt; p.x += p.vx * dt; p.y = Math.max(.015, p.y + p.vy * dt); const s = p.s * smooth(u * 5) * (1 + u * 1.2) * (1 - smooth((u - .45) / .55)); this.M.makeScale(s, s, 1).setPosition(p.x, p.y, p.z); this.blobs.setMatrixAt(n, this.M); this.blobs.setColorAt(n, p.c); n++ }
    this.blobs.count = n; this.blobs.visible = n > 0; if (n) { this.blobs.instanceMatrix.needsUpdate = true; this.blobs.instanceColor.needsUpdate = true }
  }
}
const SOOT = new THREE.Color('#3a2c14')
