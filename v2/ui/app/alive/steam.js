// White puffs from his vents. A handful of soft sprites, drawn with the robot.
import * as THREE from 'three'
const N = 90
export class Steam {
  constructor(scene, rand) {
    this.r = rand; this.p = Array.from({ length: N }, () => ({ t: 9, life: 1, x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, s: .1, a: 1 })); this.jets = []; this.i = 0
    const g = this.g = new THREE.BufferGeometry(); this.pos = new Float32Array(N * 3); this.inf = new Float32Array(N * 2); g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3)); g.setAttribute('info', new THREE.BufferAttribute(this.inf, 2)); this.u = { f: { value: 1000 }, tone: { value: new THREE.Color('#fff7e2') } }
    this.m = new THREE.Points(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, toneMapped: false, uniforms: this.u, vertexShader: 'attribute vec2 info;varying float a;uniform float f;void main(){vec4 p=viewMatrix*vec4(position,1.);a=info.y;gl_Position=projectionMatrix*p;gl_PointSize=info.x*f/-p.z;}', fragmentShader: 'varying float a;uniform vec3 tone;void main(){vec2 q=gl_PointCoord*2.-1.;float r=length(q),k=smoothstep(1.,.15,r);gl_FragColor=vec4(mix(tone*.82,tone,smoothstep(.6,-.7,q.y)),a*k*k);\n#include <colorspace_fragment>\n}' })); this.m.frustumCulled = false; this.m.renderOrder = 6; this.m.visible = false; scene.add(this.m)
  }
  // at: function that gives [place, direction]; speed m/s; for `time` seconds
  jet(at, time, { speed = 1.6, size = .10, rate = 26, a = .7 } = {}) { this.jets.push({ at, time, speed, size, gap: 1 / rate, n: 0, a }) }
  tick(dt) {
    const R = this.r; for (const j of [...this.jets]) { j.time -= dt; j.n -= dt; while (j.n <= 0) { j.n += j.gap; const [p, d] = j.at(), q = this.p[this.i = (this.i + 1) % N], k = j.speed * R.in(.7, 1.2); Object.assign(q, { t: 0, life: R.in(.35, .75), x: p[0], y: p[1], z: p[2], vx: d[0] * k + R.in(-.12, .12), vy: d[1] * k + R.in(-.1, .16), vz: d[2] * k + R.in(-.1, .1), s: j.size * R.in(.7, 1.3), a: j.a }) } if (j.time <= 0) this.jets.splice(this.jets.indexOf(j), 1) }
    let on = false; this.p.forEach((q, i) => { q.t += dt; const u = q.t / q.life; if (u < 1) { on = true; const f = Math.exp(-dt * 3.2); q.vx *= f; q.vy = q.vy * f + .5 * dt; q.vz *= f; q.x += q.vx * dt; q.y += q.vy * dt; q.z += q.vz * dt } this.pos.set([q.x, q.y, q.z], i * 3); this.inf[i * 2] = q.s * (1 + 2.6 * Math.min(1, u)); this.inf[i * 2 + 1] = u < 1 ? q.a * Math.min(1, u * 8) * (1 - u) ** 1.4 : 0 })
    this.m.visible = on; if (on) { this.g.attributes.position.needsUpdate = true; this.g.attributes.info.needsUpdate = true }
  }
  clear() { this.jets.length = 0; for (const q of this.p) q.t = 9; this.m.visible = false }
}
