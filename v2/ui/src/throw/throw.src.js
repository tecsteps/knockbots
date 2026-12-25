// The second way to break the screen. Red eye, he tears a letter out of the name and throws it at the user. The screen bursts, and when the page is back
// the letter is missing. He cannot believe that this was him. He runs out past the user, comes back with the pieces, mends them and puts the letter back.
// Prop = the letter as a solid thing: its outline, its pieces, who holds it. The hands follow the letter (solved last, on the finished pose), so they touch it.
import * as THREE from 'three'
import { D, TAU, clamp, mix, smooth, smoother, add, sub, mul, mad, dot, len, unit, qmul, qinv, rot, qaxis, qvec, qlog, slerp, ypr, Spring } from './math.js'
import { POSTURE, FIST, OPEN, LOOSE, POINT, FLAT, CLAW, curve } from './body.js'
import { walk, until } from './walk.js'

// outlines of the seven letters (Archivo, weight 900) at the widths 62, 100 and 125; in between they are mixed, exactly as the font does it.
// per contour: which points lie on the curve, then x, y per width, 1000 units to the em
/*GLYPHS*/
const WALL = -1, X = [1, 0, 0], Y = [0, 1, 0], Z = [0, 0, 1], TOP = 'kb.top'

// ================================================================= how often
// About one in six of the times he reaches the top, never the first time in a session, never twice in one visit
export function wants(br) {
  if (br.threw) return false; let n = br.tops = (br.tops || 0) + 1; try { n = +(sessionStorage.getItem(TOP) || 0) + 1; sessionStorage.setItem(TOP, n) } catch { /* no storage: this visit counts for itself */ }
  const c = br.seen.of('throw'); if (!(n > 1 && br.r() < Math.max(.09, .34 / (1 + 1.5 * c)) && choices(br.w).length > 0)) return false; br.seen.add('throw'); return true // never seen: one in three; later rarer and rarer
}
// letters he can take down standing: the lower edge between his belt and his chin, he himself still in the picture
function choices(w) {
  const S = w.wallS, e = [w.edge(-1, -.5) + .55, w.edge(1, -.5) - .55]; return (w.glyphs || []).map((g, i) => { const x = (g.x + g.w / 2 - w.wx) / S, h = g.cap / S, y = (w.wy - g.y - g.cap) / S, wide = g.w / S; return { i, x, y, h, wide, ch: g.ch } })
    .filter(c => G[c.ch] && (w.letters?.l[c.i].mode ?? 'fix') === 'fix' && c.y > .92 && c.y < 1.72 && c.x > e[0] && c.x < e[1] && (!/[CS]/.test(c.ch) || c.wide < c.h * 1.1))
}
const pickLetter = (br, want) => { const l = choices(br.w); if (!l.length) return null; if (want != null && want !== '' && br.w.glyphs[+want]) { const g = br.w.glyphs[+want], x = (g.x + g.w / 2 - br.w.wx) / br.w.wallS; return l.find(c => c.i === +want) || l.sort((a, b) => Math.abs(a.x - x) - Math.abs(b.x - x))[0] } const like = c => (/[OT]/.test(c.ch) ? 1 : .4) / (.8 + Math.abs(c.x)) ** 2; let s = l.reduce((a, c) => a + like(c), 0) * br.r(); return l.find(c => (s -= like(c)) <= 0) || l[0] } // rather one that leaves his eye free

// ================================================================= the letter as a thing
const VERT = 'attribute float kind;varying vec3 n,w,l;varying float k;void main(){k=kind;l=position;n=normalize(mat3(modelMatrix)*normal);vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}'
const FRAG = `varying vec3 n,w,l;varying float k;uniform vec3 ink;uniform float free,clip,deep,dry;
void main(){if(clip>.5&&w.z<-1.002)discard;vec3 N=normalize(n),E=normalize(cameraPosition-w),K=normalize(vec3(-5.4,4.7,6.2)),R=reflect(-E,N);if(dot(N,E)<0.)N=-N;
float key=max(dot(N,K),0.),sky=.5+.5*N.y,rim=max(dot(N,normalize(vec3(5.,3.,-4.5))),0.)+max(dot(N,normalize(vec3(-5.,3.6,-4.5))),0.),spec=pow(max(dot(R,K),0.),26.);
vec3 c;if(k<.5)c=ink+free*(vec3(.006,.005,.004)*sky+vec3(.10,.095,.085)*spec+vec3(.014)*key*key);
else if(k<1.5){float e=smoothstep(.5,.40,abs(abs(l.z)/deep-.0));c=ink*1.2+vec3(.155,.125,.080)*(.22+.95*key+.35*sky)+vec3(.30,.28,.24)*(spec*.6+rim*.30)+(1.-e)*vec3(.10,.09,.07)*(.3+key);}
else c=vec3(.42,.33,.20)*(.22+.75*key+.25*sky)*(.82+.18*sin(l.y*160.+l.z*230.));
gl_FragColor=vec4(mix(c,ink,dry),1.);
#include <colorspace_fragment>
}`

function outline(ch, wdth, scale) { // contours in metres, still from the font's own origin
  const [a, b, k] = wdth < 100 ? [1, 2, clamp((wdth - 62) / 38)] : [2, 3, clamp((wdth - 100) / 25)]
  return G[ch].slice(1).map(c => { const on = c[0], A = c[a], B = c[b], n = on.length, P = Array.from(on, (_, i) => [mix(A[i * 2], B[i * 2], k) * scale, mix(A[i * 2 + 1], B[i * 2 + 1], k) * scale]), out = []
    for (let i = 0; i < n; i++) { const p = P[i], q = P[(i + 1) % n]; if (on[i] === '1') { out.push(p); continue } const o = P[(i + n - 1) % n], s = on[(i + n - 1) % n] === '1' ? o : [(o[0] + p[0]) / 2, (o[1] + p[1]) / 2], e = on[(i + 1) % n] === '1' ? q : [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2]; for (let j = on[(i + n - 1) % n] === '1' ? 1 : 0; j < 7; j++) { const t = j / 7, u = 1 - t; out.push([u * u * s[0] + 2 * u * t * p[0] + t * t * e[0], u * u * s[1] + 2 * u * t * p[1] + t * t * e[1]]) } } return out })
}
// a soup of triangles: [x, y, z, nx, ny, nz, kind]
function solid(cs, d) {
  const out = [], V = p => new THREE.Vector2(p[0], p[1]), [o, ...holes] = cs, all = [...o, ...holes.flat()]
  for (const f of THREE.ShapeUtils.triangulateShape(o.map(V), holes.map(h => h.map(V)))) { const t = f.map(i => all[i]), a = (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[2][0] - t[0][0]) * (t[1][1] - t[0][1]), c = a < 0 ? [t[0], t[2], t[1]] : t; out.push(c.map(p => [p[0], p[1], d / 2, 0, 0, 1, 0]), [c[0], c[2], c[1]].map(p => [p[0], p[1], -d / 2, 0, 0, -1, 0])) }
  for (const c of cs) { const n = c.length, N = c.map((p, i) => { const q = c[(i + 1) % n], l = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1; return [(p[1] - q[1]) / l, (q[0] - p[0]) / l] }), at = (i, j) => { const a = N[(i + n) % n], b = N[(j + n) % n]; if (a[0] * b[0] + a[1] * b[1] < .82) return a; const l = Math.hypot(a[0] + b[0], a[1] + b[1]); return [(a[0] + b[0]) / l, (a[1] + b[1]) / l] }
    for (let i = 0; i < n; i++) { const p = c[i], q = c[(i + 1) % n], u = at(i, i - 1), v = at(i, i + 1), A = [p[0], p[1], d / 2, ...u, 0, 1], B = [p[0], p[1], -d / 2, ...u, 0, 1], C = [q[0], q[1], -d / 2, ...v, 0, 1], E = [q[0], q[1], d / 2, ...v, 0, 1]; out.push([A, C, B], [A, E, C]) } }
  return out
}
const slice = (poly, f) => { const out = []; poly.forEach((p, i) => { const q = poly[(i + 1) % poly.length], u = f(p), v = f(q); if (u >= 0) out.push(p); if (u * v < 0) { const k = u / (u - v); out.push(p.map((x, j) => x + (q[j] - x) * k)) } }); return out }
// one side of a zigzag line [[a, b] ...] (b rising); the axes a, b are given so that the line may also run across the letter
function half(soup, line, side, A, B) {
  const a = p => p[0] * A[0] + p[1] * A[1], b = p => p[0] * B[0] + p[1] * B[1], out = []
  for (const t of soup) for (let i = 0; i < line.length - 1; i++) { const [a0, b0] = line[i], [a1, b1] = line[i + 1]; let q = t; if (i) q = slice(q, p => b(p) - b0); if (i < line.length - 2 && q.length) q = slice(q, p => b1 - b(p)); if (q.length) q = slice(q, p => side * ((a(p) - a0) - (a1 - a0) * (b(p) - b0) / (b1 - b0))); for (let j = 1; j < q.length - 1; j++) out.push([q[0], q[j], q[j + 1]]) }
  return out
}
// the raw surface of the break: wherever the line runs through the letter
function scar(cs, line, side, A, B, d) {
  const out = [], P = line.map(([a, b]) => [A[0] * a + B[0] * b, A[1] * a + B[1] * b]), inside = p => { let c = false; for (const o of cs) for (let i = 0, j = o.length - 1; i < o.length; j = i++) { const u = o[i], v = o[j]; if ((u[1] > p[1]) !== (v[1] > p[1]) && p[0] < (v[0] - u[0]) * (p[1] - u[1]) / (v[1] - u[1]) + u[0]) c = !c } return c }
  for (let i = 0; i < P.length - 1; i++) { const p = P[i], q = P[i + 1], T = [0, 1], r = [q[0] - p[0], q[1] - p[1]], l = Math.hypot(...r), N = [side * -r[1] / l, side * r[0] / l]
    for (const o of cs) o.forEach((u, k) => { const v = o[(k + 1) % o.length], s = [v[0] - u[0], v[1] - u[1]], den = r[0] * s[1] - r[1] * s[0]; if (Math.abs(den) < 1e-9) return; const t = ((u[0] - p[0]) * s[1] - (u[1] - p[1]) * s[0]) / den, m = ((u[0] - p[0]) * r[1] - (u[1] - p[1]) * r[0]) / den; if (t > 0 && t < 1 && m >= 0 && m < 1) T.push(t) })
    T.sort((x, y) => x - y); for (let k = 0; k < T.length - 1; k++) { const x = t => [p[0] + r[0] * t, p[1] + r[1] * t], m = x((T[k] + T[k + 1]) / 2); if (T[k + 1] - T[k] < 1e-6 || !inside(m)) continue; const a = x(T[k]), b = x(T[k + 1]), V = (c, z) => [c[0], c[1], z, N[0], N[1], 0, 2]; out.push([V(a, d / 2), V(a, -d / 2), V(b, -d / 2)], [V(a, d / 2), V(b, -d / 2), V(b, d / 2)]) } }
  return out
}
const geometry = soup => { const g = new THREE.BufferGeometry(), pos = [], nor = [], kind = []; for (const t of soup) for (const v of t) { pos.push(v[0], v[1], v[2]); nor.push(v[3], v[4], v[5]); kind.push(v[6]) } g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('kind', new THREE.Float32BufferAttribute(kind, 1)); return g }

const HUG = [0, .06, .05, .06, .10], UNDER = [0, .14, .13, .14, .18], PALM = .07, REACH = .105 // from the wrist to the middle of the palm: towards the thing, and along the fingers
export class Prop {
  constructor(brain, i) {
    const w = this.w = brain.w, g = this.g = w.glyphs[i], S = w.wallS; this.br = brain; this.b = brain.b; this.i = i; this.ch = g.ch; this.parts = []; this.hold = { L: null, R: null }; this.bits = []; this.t = 0; this.sway = new Spring([0, 0, 0], 2.3, .30); this.err = { L: 0, R: 0 }; this.thrown = false; this.hurt = 0
    const wd = +(getComputedStyle(g.e.parentNode).fontVariationSettings.match(/"wdth"\s+([\d.]+)/)?.[1] ?? 100), cs = outline(g.ch, wd, g.cap / .686 / S / 1000), xs = cs[0].map(p => p[0]), ys = cs[0].map(p => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), cx = (x0 + x1) / 2, cy = (y0 + y1) / 2
    this.cs = cs.map(c => c.map(p => [p[0] - cx, p[1] - cy])); this.W = x1 - x0; this.H = y1 - y0; this.d = clamp(this.H * .15, .085, .13); this.home = [(g.x - w.wx) / S + cx, (w.wy - g.y - g.cap) / S + cy, WALL - this.d / 2 + .003]
    const ink = new THREE.Color(getComputedStyle(document.documentElement).getPropertyValue('--ink').trim()); this.u = { ink: { value: ink }, free: { value: 0 }, clip: { value: 1 }, deep: { value: this.d }, dry: { value: 0 } }; this.mat = new THREE.ShaderMaterial({ uniforms: this.u, vertexShader: VERT, fragmentShader: FRAG, toneMapped: false, side: THREE.DoubleSide }); this.soup = solid(this.cs, this.d); this.group = new THREE.Group(); w.stage.scene.add(this.group); this.b.carry = (r, dt) => this.solve(r, dt)
  }
  add(soup) { const m = new THREE.Mesh(geometry(soup), this.mat); m.frustumCulled = false; this.group.add(m); const p = { m, p: [...this.home], q: [0, 0, 0, 1], spec: null, t: 0, off: null, shade: false }; this.parts.push(p); return p }
  whole() { return this.add(this.soup) }
  // two pieces, broken along a zigzag line that stands upright when the letter is rolled by `roll` degrees. [0] = the one on the right as he holds it
  broken(roll) {
    const R = this.br.r, c = Math.cos(roll * D), s = Math.sin(roll * D), A = [c, -s], B = [s, c], turned = Math.abs(s) > .5, W = turned ? this.H : this.W, H = turned ? this.W : this.H, x0 = { K: -.12 * W * Math.sign(c || 1), N: .04 * W, O: .03 * W, B: .06 * W, T: 0 }[this.ch] ?? 0, n = 6, line = Array.from({ length: n + 1 }, (_, i) => [x0 + (i % 2 ? 1 : -1) * W * R.in(.025, .06) * (this.ch === 'T' ? .8 : 1), (i / n - .5) * (H + .04) + (i && i < n ? R.in(-.03, .03) * H : 0)])
    this.roll = roll; this.h = H; this.wd = W; this.line = line; this.A = A; this.B = B; return [1, -1].map(q => { const p = this.add([...half(this.soup, line, q, A, B), ...scar(this.cs, line, q, A, B, this.d)]); p.side = q; return p })
  }
  // the page's own letter: there or not there, and what is left behind on the wall
  gone(on) {
    this.missing = on; const l = this.w.letters?.l[this.i]; this.g.e.style.visibility = on ? 'hidden' : ''; if (l) Object.assign(l, { mode: on ? 'gone' : 'fix', x: 0, y: 0, r: 0, s: 0, vx: 0, vy: 0, vr: 0, vs: 0, px: .5, py: .5 })
    if (on && !this.ghost) { const g = this.ghost = new THREE.Group(), [x, y] = this.home, m = new THREE.Mesh(geometry(this.soup.filter(t => t[0][6] === 0 && t[0][5] > 0)), new THREE.MeshBasicMaterial({ color: '#5a3000', transparent: true, opacity: .11, depthWrite: false, toneMapped: false })), dot = (r, c, o, z) => { for (const [a, b] of this.screws()) { const q = new THREE.Mesh(new THREE.CircleGeometry(r, 18), new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: o, depthWrite: false, toneMapped: false })); q.position.set(a, b, z); q.renderOrder = -3; g.add(q) } }
      m.position.z = -this.d / 2; m.renderOrder = -4; g.add(m); dot(.034, '#5a3000', .35, .001); dot(.018, '#17130a', .95, .002); g.position.set(x, y, WALL + .002); this.w.stage.scene.add(g) }
    if (!on && this.ghost) { this.w.stage.scene.remove(this.ghost); this.ghost.traverse(o => { o.geometry?.dispose(); o.material?.dispose() }); this.ghost = null }
  }
  screws() { return this.sc ??= [[-1, 1], [1, 1], [-1, -1], [1, -1]].map(([a, b]) => { let best, s = -9; for (let i = 0; i <= 12; i++) for (let j = 0; j <= 12; j++) { const p = [(i / 12 - .5) * this.W, (j / 12 - .5) * this.H], c = this.room(p), v = Math.min(c, .055) * 14 + (a * p[0] / this.W + b * p[1] / this.H); if (c > .03 && v > s) { s = v; best = p } } return best || [0, 0] }) }
  // how far a point lies inside the letter (negative = outside)
  room(p) { let d = 9, c = false; for (const o of this.cs) for (let i = 0, j = o.length - 1; i < o.length; j = i++) { const u = o[i], v = o[j], e = [v[0] - u[0], v[1] - u[1]], t = clamp(((p[0] - u[0]) * e[0] + (p[1] - u[1]) * e[1]) / (e[0] * e[0] + e[1] * e[1] || 1)); d = Math.min(d, Math.hypot(p[0] - u[0] - e[0] * t, p[1] - u[1] - e[1] * t)); if ((u[1] > p[1]) !== (v[1] > p[1]) && p[0] < (v[0] - u[0]) * (p[1] - u[1]) / (v[1] - u[1]) + u[0]) c = !c } return c ? d : -d }
  // where a hand finds the edge: the outermost point in direction N (in the letter) on the line T = a. ok = does a point belong to the piece?
  edge(N, a, ok) { const T = [-N[1], N[0]]; let best = null; for (const o of this.cs) for (let i = 0, j = o.length - 1; i < o.length; j = i++) { const u = o[j], v = o[i], p = u[0] * T[0] + u[1] * T[1] - a, q = v[0] * T[0] + v[1] * T[1] - a; if (p * q > 0 || p === q) continue; const k = p / (p - q), c = [u[0] + (v[0] - u[0]) * k, u[1] + (v[1] - u[1]) * k], h = c[0] * N[0] + c[1] * N[1]; if ((!ok || ok(c)) && (!best || h > best.h)) best = { h, c } } return best }
  // the best place for a hand on the side N near T = a: far out, flat for the width of a hand, close to a
  grip(N, a, range, ok) { let best = null, s = -9; for (let i = -10; i <= 10; i++) { const x = a + range * i / 10, m = this.edge(N, x, ok), l = this.edge(N, x - .045, ok), r = this.edge(N, x + .045, ok); if (!m || !l || !r) continue; const v = m.h - 2.2 * Math.max(Math.abs(l.h - m.h), Math.abs(r.h - m.h)) - .55 * Math.abs(x - a); if (v > s) { s = v; best = m.c } } return best || this.edge(N, a, ok)?.c || [N[0] * this.W / 2, N[1] * this.H / 2] }
  inPiece(p, side) { const a = p[0] * this.A[0] + p[1] * this.A[1], b = p[0] * this.B[0] + p[1] * this.B[1], L = this.line; let i = 0; while (i < L.length - 2 && L[i + 1][1] < b) i++; const k = (b - L[i][1]) / (L[i + 1][1] - L[i][1]); return side * (a - mix(L[i][0], L[i + 1][0], k)) > .02 }

  // ---------- where a piece is going. spec: { s: 1, keys } = carried: [forward, left, up] from between the shoulders, then tilt (top towards him), roll, turn;
  //            { w: 1, keys } = on the stage: x, y, z, turns about x, y, z; or { f: t => ({ p, q }) }. The way from where it is now dies away in `time`
  go(part, spec, time = .3) { const n = { ...spec, time }; part.was = part.p && { p: [...part.p], q: [...part.q] }; part.spec = n; part.t = 0; part.fresh = true; return part }
  pose(part, t) {
    const s = part.spec; if (s.f) return s.f(t); const v = curve(s.keys, t); if (s.w) return { p: v.slice(0, 3), q: qmul(qmul(qaxis(Y, v[4] * D), qaxis(X, v[3] * D)), qaxis(Z, v[5] * D)) }
    const q = qmul(this.R, qmul(qmul(qmul(qaxis(Z, v[3] * D), qaxis(Y, v[5] * D)), s.out ? qinv(ypr(-90)) : qinv(ypr(90))), qaxis(Z, v[4] * D))); return { p: sub(add(this.M, rot(this.R, [v[0], v[2], -v[1]])), rot(q, s.pivot || [0, 0, 0])), q }
  }
  // hands. h: { part, c: point in the letter, n: from the palm into it, d: fingers (default: away from him, along its normal), g: fingers } or { f: () => ({ c, n, d }) } on the stage
  take(s, h, time = .28) { this.hold[s] = { g: UNDER, ...h, k: 0, time, on: true } }
  drop(s, time = .25) { const h = this.hold[s]; if (h) { h.on = false; h.time = time } }
  dropAll(t) { this.drop('L', t); this.drop('R', t) }
  at(part, c, z = 0) { return add(part.p, rot(part.q, [c[0], c[1], z])) }
  target(s) { const h = this.hold[s]; if (h.f) return h.f(); const q = h.part.q, n = rot(q, [h.n[0], h.n[1], h.n[2] || 0]); let d = h.d; if (!d) { const z = rot(q, Z), f = rot(this.R, X); d = mul(z, dot(z, f) < 0 ? -1 : 1) } else d = rot(q, d); return { c: this.at(h.part, h.c, h.z || 0), n, d } }
  wrist(t, h) { return sub(sub(t.c, mul(t.n, h.palm ?? PALM)), mul(t.d, h.reach ?? REACH)) }

  // called by the body on its finished pose: first the letter, then the hands go to it
  solve(r, dt) {
    this.t += dt; this.br.input = this.br.t; this.R = r.R; const M = mul(add(r.at('upperarm_L'), r.at('upperarm_R')), .5); if (this.M && dt) { const v = mul(sub(M, this.M), 1 / dt); if (this.V) { const a = sub(v, this.V); for (let i = 0; i < 3; i++) this.sway.v[i] -= clamp(a[i], -1.5, 1.5) * .30 } this.V = v } this.M = M; const sw = this.sway.step([0, 0, 0], dt).map(x => clamp(x, -.05, .05))
    for (const p of this.parts) { if (!p.spec) continue; p.t += dt; let o = this.pose(p, p.t)
      if (p.fresh) { p.fresh = false; const a = this.pose(p, 0); p.off = p.was ? { p: sub(p.was.p, a.p), r: qlog(qmul(p.was.q, qinv(a.q))) } : null }
      const k = p.off ? 1 - smoother(p.t / Math.max(1e-3, p.spec.time)) : 0; if (k > 0) o = { p: add(o.p, mul(p.off.p, k)), q: qmul(qvec(mul(p.off.r, k)), o.q) }; else p.off = null
      if (p.spec.keys && !p.spec.w) { const f = rot(this.R, X), l = rot(this.R, [0, 0, -1]), piv = add(o.p, rot(o.q, p.spec.pivot || [0, 0, 0])), q = qvec(add(mul(l, dot(sw, f) * -2.2), mul(f, dot(sw, l) * 2.2))); o.q = qmul(q, o.q); o.p = add(sub(piv, rot(o.q, p.spec.pivot || [0, 0, 0])), mul(sw, .6)) }
      p.p = o.p; p.q = o.q }
    if (this.fit) this.stoop()
    // too far away for an arm: the letter comes nearer, the hand does not let go
    for (let n = 0; n < 4; n++) for (const p of this.parts) if (p.spec?.keys && !p.spec.w) { let e = [0, 0, 0], c = 0; for (const s of 'LR') { const h = this.hold[s]; if (!h?.on || h.part !== p || h.k < 1) continue; const d = sub(this.wrist(this.target(s), h), r.at('upperarm_' + s)), l = len(d), m = l > .578 ? .578 : l < .352 ? .352 : l; if (m !== l) { e = add(e, mul(d, (m - l) / l)); c++ } } if (c) p.p = add(p.p, mul(e, 1 / c)) }
    if (this.fit) this.stoop()
    r.C = r.frame('spine_03'); const T = this.trim ??= [0, 0, 0]; let pull = [0, 0, 0], far = 0
    for (const s of 'LR') { const h = this.hold[s], S = this.b.s; if (!h) continue; h.k = clamp(h.k + (h.on ? dt : -dt) / Math.max(.02, h.time)); if (!h.on && h.k <= 0) { this.hold[s] = null; continue }
      const k = smooth(h.k), own = r.at('hand_' + s), t = this.target(s), W = this.wrist(t, h), G = S['g' + s].x, to = k < 1 ? add(mix3(own, W, k), mul(h.arc || [0, 0, 0], Math.sin(Math.PI * k))) : W
      r.armIK(s, to, { deep: true, el: { [s]: h.pole || S['e' + s].x }, up: { [s]: S['u' + s].x }, wr: { [s]: S['w' + s].x }, plate: S.plate.x[0], aim: { [s]: { dir: t.d, palm: t.n, k } }, grip: { [s]: G.map((g, i) => mix(g, h.g[i], k)) } })
      const got = r.at('hand_' + s); { const e = sub(W, got), l = len(e) * k; if (h.on && h.k > .4 && l > .004 && l > far) { far = l; pull = rot(qinv(this.R), e) } } this.err[s] = h.k >= 1 ? len(sub(got, W)) : 0; this.b.hand[s].x = this.b.toChest(got, s); this.b.hand[s].v = [0, 0, 0] }
    // and when it is he who is too far away, he leans over to it
    const ease = far ? 0 : Math.min(1, dt * 1.6), lean = [pull[0], -pull[2], pull[1]]; for (let i = 0; i < 3; i++) T[i] = clamp(T[i] * (1 - ease) + clamp(lean[i], -.12, .12) * dt * 11, i === 2 ? -.2 : -.24, i === 2 ? .06 : .24); this.b.trim = T
    for (const p of this.parts) { p.m.position.set(...p.p); p.m.quaternion.set(...p.q); if (p.shade !== (p.p[2] > WALL + .02)) { p.shade = !p.shade; p.m.layers[p.shade ? 'enable' : 'disable'](3) } }
  }
  // whatever he does with it, the letter stays in the picture: where its top would leave the page, it tips back over him, as far as it takes
  stoop() { for (const p of this.parts) { const s = p.spec; if (!s?.keys || s.w) continue; const L = rot(this.R, Z), piv = add(p.p, rot(p.q, s.pivot || [0, 0, 0])), rel = []; for (const c of this.cs[0]) for (const z of [-this.d / 2, this.d / 2]) rel.push(sub(this.at(p, c, z), piv))
      const top = a => { const q = qaxis(L, a); let y = 1e9; for (const v of rel) y = Math.min(y, this.w.screen(add(piv, rot(q, v)))[1]); return y }, want = Math.max(12, this.w.l.H * .022); if (top(0) >= want) continue; let a = 0, b = 52 * D; for (let i = 0; i < 9; i++) { const m = (a + b) / 2; if (top(m) < want) a = m; else b = m }
      const q = qaxis(L, b); p.q = qmul(q, p.q); p.p = sub(piv, rot(p.q, s.pivot || [0, 0, 0])) } }
  // ---------- small loose things: screws and splinters
  spit(p, n = 1, v = [0, .6, 1.4], screw = true) { const R = this.br.r; for (let i = 0; i < n; i++) { const g = screw ? new THREE.CylinderGeometry(.016, .010, .075, 8) : new THREE.TetrahedronGeometry(R.in(.018, .04)), m = new THREE.Mesh(g, this.mat); g.setAttribute('kind', new THREE.Float32BufferAttribute(new Float32Array(g.attributes.position.count).fill(1), 1)); m.frustumCulled = false; m.layers.enable(3); this.group.add(m); this.bits.push({ m, p: [...p], v: [v[0] + R.in(-.7, .7), v[1] + R.in(0, .9), v[2] + R.in(-.3, .5)], ax: unit([R.in(-1, 1), R.in(-1, 1), R.in(-1, 1)]), w: R.in(8, 18), a: 0, t: 0, screw }) } }
  tick(dt) {
    if (this.dry) this.u.dry.value = smooth((this.dry += dt) / .5) // on the wall again it turns into flat ink, before the page takes over
    for (const b of [...this.bits]) { b.t += dt; b.v[1] -= 6.5 * dt; b.p = mad(b.p, b.v, dt); b.a += b.w * dt; if (b.p[1] < .014 && b.v[1] < 0) { b.p[1] = .014; if (b.v[1] < -.7) this.br.emit('clink', { name: b.screw ? 'screw' : 'splinter', strength: clamp(-b.v[1] / 9) }); b.v = [b.v[0] * .55, b.v[1] * -.32, b.v[2] * .55]; b.w *= .5; if (Math.abs(b.v[1]) < .25) b.v = [0, 0, 0], b.w = 0 } b.m.position.set(...b.p); b.m.quaternion.setFromAxisAngle(new THREE.Vector3(...b.ax), b.a); const k = clamp((3.2 - b.t) / .4); b.m.scale.setScalar(k); if (!k) { this.group.remove(b.m); b.m.geometry.dispose(); this.bits.splice(this.bits.indexOf(b), 1) } }
    // somebody pokes him while he is busy being ashamed: caught. A look, a shrug, and on he goes
    const br = this.br, H = br.hiding, B = this.b; this.hurt = Math.max(0, this.hurt - dt); if (H?.poked && !this.thrown) { H.poked = 0; if (!this.hurt) { this.hurt = .75; const n = this.shame ? br.draw('caught', ['shrug', 'duck', 'wide']) : 'glare'; br.emit('caught', { name: n, strength: .4 }); if (br.focus !== 'user') { const f = br.focus; br.focus = 'user'; br.cue(.6, () => { if (br.focus === 'user' && br.hiding) br.focus = f }) } if (n === 'glare') { B.eye.lid.v[0] += 4; B.push.neck.v[2] -= .8 } else if (n === 'shrug') { B.s.uL.v[1] += 170; B.s.uR.v[1] += 170; B.blink(2) } else if (n === 'duck') { B.push.dip.v[0] -= 1.1; B.push.neck.v[2] -= 2.2 } else { B.eye.lid.v[0] -= 3; B.eye.iris.v[0] += 7 } } }
  }
  removeParts() { for (const p of this.parts) { this.group.remove(p.m); p.m.geometry.dispose() } this.parts.length = 0 }
  // everything as it was: called at the end, and whenever something interrupts
  clear() { this.gone(false); this.removeParts(); for (const b of this.bits) b.m.geometry.dispose(); this.bits.length = 0; this.w.stage.scene.remove(this.group); this.mat.dispose(); if (this.b.carry) { this.b.carry = null; this.b.untrim(.4) } if (this.w.prop === this) this.w.prop = null }
}
const mix3 = (a, b, k) => [mix(a[0], b[0], k), mix(a[1], b[1], k), mix(a[2], b[2], k)]
const key = (...k) => k // [t, values, mode]
// the same heading as a number between -180 and 180, for everything that carries one: he never unwinds a full turn
const unwind = B => { const k = -360 * Math.round(B.yaw / 360); if (!k) return; B.root[2] += k; B.yaw += k; B.s.root.x[2] += k; for (const s of 'LR') { const f = B.feet[s], t = f.step; f.yaw += k; if (t) { t.from.yaw += k; if (t.to && t.to !== f) t.to.yaw += k } } }
const slit = g => { g.heat = 1; g.lid = [.44, .24, 20]; g.iris = .04 }, pop = () => ({ sn: 2.4 })
const WIDE = { ...POSTURE.front, feet: { L: [.07, .25, 16], R: [-.07, -.25, -22] } } // for something heavy
const CAUGHT = [-.05, -.37, 0, -28, 0] // where his right foot has caught the swaying letter. There it still stands when the light comes back
const still = { L: b => b.standKey('L'), R: b => b.standKey('R') }
const under = (P, a = .36) => { const x = Math.min(a, P.W * .34); return { L: P.grip([0, -1], -x, .16), R: P.grip([0, -1], x, .16) } } // hands under the lower edge; L = left as seen by the user
const S = (keys, o = {}) => ({ s: 1, keys, ...o }), W = (keys, o = {}) => ({ w: 1, keys, ...o })

// ================================================================= 1  he throws it
export function* fling(kind) {
  const br = this, B = this.b, w = this.w, g = B.eye.goal, r = this.r, pick = pickLetter(this, kind); if (!pick) return; if (w.calm()) return yield* quiet.call(this, pick)
  this.threw = true; this.hiding = { found: 0, poked: 0, state: 'throw' }; const P = w.prop = new Prop(this, pick.i), at = P.home, H = P.H, letter = { letter: P.ch, i: P.i }, it = () => [at[0], at[1], WALL]
  try {
    // red. Not at the glass this time: his lens goes slowly from the user to the name
    this.emit('throwStart', { ...letter, strength: 1 }); slit(g); this.focus = 'user'; B.life = .15; B.take('front', -86); this.emit('rage', { name: 'cold', strength: .6 })
    yield* this.play([{ t: .35, hL: ['c', .16, .46, -.40], hR: ['c', .16, .46, -.40], gL: FIST, gR: FIST, chest: [0, 15, 0], hip: [0, 0, -.07], uL: [0, 9], uR: [0, 9] }, { t: 1.0, chest: [0, 17, 0], uL: [0, 11], uR: [0, 11] }], { hold: 1, until: 1.0, rate: 1 })
    this.focus = it; B.look.hz = 1.3; this.emit('look', { name: 'letter', strength: .4 }); yield .42; B.look.hz = null; B.life = 1; B.tempo = 1.7
    const far = Math.hypot(at[0], .7), z = -.45, fast = far > 1.6; yield* walk(this, [clamp(at[0], w.edge(-1, z) + .64, w.edge(1, z) - .64), z], fast ? { gait: 'run', stride: .48, beat: .27 } : { gait: 'heavy', beat: .44, stride: .44, hard: .8 }); B.take('front', 90); B.tempo = 1.4; yield this.soon(.6); B.tempo = 1
    // both hands under the lower edge. It is screwed on, and it is meant to stay there
    const p = P.whole(), G = under(P), n = [0, 1], tip = th => { const a = -th * D, q = qaxis(X, a); return { p: add([at[0], at[1] + H / 2, WALL + .003], rot(q, [0, -H / 2, -P.d / 2])), q } }; let th = [[0, [0]]]; P.go(p, { f: t => tip(curve(th, t)[0]) }, 0); P.gone(true)
    P.take('L', { part: p, c: G.L, n, pole: [-.3, 1, -.6] }, .34); P.take('R', { part: p, c: G.R, n, pole: [-.3, 1, -.6] }, .34); g.lid = [.36, .2, 16]
    yield* this.play([{ t: .32, chest: [0, 15, 0], hip: [.05, 0, -.10], gL: CLAW, gR: CLAW }, { t: .5, chest: [0, 17, 0], hip: [.05, 0, -.14] }], { hold: 1, until: .40, rate: 1, on: [[.30, () => this.emit('grab', { ...letter, strength: .6 })]] })
    const pull = (t, deg, hold) => [[t, [deg], 'hit'], [t + hold * .25, [deg * .80]], [t + hold * .45, [deg * .96]], [t + hold * .62, [deg * .84]], [t + hold * .8, [deg * .98]], [t + hold, [deg * .7]]], T = B.standKey('L'), Q = B.standKey('R'), up = [.655, .15, .40, 4, -82]
    P.go(p, { f: t => tip(curve(th, t)[0]) }, 0); th = [[0, [0]], ...pull(.26, 3.5, .3), [1.0, [1.5]], ...pull(1.42, 8, .54), [2.06, [8]], [2.24, [19], 'hit']]; const over = at[0] > .3 ? 1 : at[0] < -.3 ? -1 : r.pick([-1, 1]), eyes = () => { this.focus = () => [B.root[0] - over * 2.2, 1.5, 7]; B.look.hz = 3.4; B.look.quick = 26; B.look.far = 3.2; g.lid = [.40, .22, 18]; this.emit('look', { name: 'over', strength: .5 }) }, twist = r.in(3, 7) * r.pick([-1, 1]), screw = (k, o) => () => { const [a, b] = P.screws()[k]; P.spit([at[0] + a, at[1] + b, WALL + .04], 1); this.emit('screw', { name: 'pop', nth: o, strength: .5 }) }, ex = r() < .5 ? [2, 3] : [3, 2]
    const strain = (t, d, a, h) => Array.from({ length: Math.round(d / .1) }, (_, i) => ({ t: t + i * .1, chest: [i % 2 ? twist : -twist, a, i % 2 ? 2 : -2], hip: h, fL: up, fR: Q }))
    yield* this.play([{ t: .10, chest: [0, 20, 0], hip: [.05, 0, -.17], fL: T, fR: Q }, { t: .28, m: 'hit', chest: [0, -3, 0], hip: [-.05, 0, -.17], sn: 1.8, fL: T, fR: Q }, { t: .44, chest: [twist, -7, 3], fL: T, fR: Q }, { t: .74, chest: [over * 38, 1, over * 4], pel: [over * 16, 0, 0], hip: [-.03, -.03, -.11], sn: 1.7, fL: T, fR: Q }, { t: 1.02, chest: [over * 40, 2, over * 4], pel: [over * 16, 0, 0], hip: [-.03, -.04, -.12], fL: T, fR: Q }, // it only creaks. A red look over the shoulder: what are you staring at? Then with a foot against the wall
      { t: 1.22, fL: up, fR: Q, hip: [-.07, -.13, -.09], chest: [0, 4, 0], pel: [0, 0, 0], sn: 1.3 }, { t: 1.34, fL: up, fR: Q, hip: [-.05, -.13, -.13], chest: [0, 6, 0] }, { t: 1.44, m: 'hit', fL: up, fR: Q, hip: [-.15, -.12, -.15], chest: [0, -9, 0], sn: 1.8 }, ...strain(1.54, .5, -12, [-.17, -.12, -.15]), { t: 2.10, fL: up, fR: Q, hip: [-.12, -.12, -.17], chest: [0, -4, 0] }, { t: 2.26, m: 'hit', fL: up, fR: Q, hip: [-.21, -.10, -.14], chest: [0, -16, 0], sn: 2.4 }], { hold: 1, until: 2.23, rate: 1, on: [[.46, eyes], [1.06, () => { this.focus = it; B.look.hz = 2.4; B.look.quick = B.look.far = null }], [.26, () => this.emit('wrench', { ...letter, nth: 1, strength: .6 })], [1.18, () => this.emit('step', { side: 'L', strength: .5 })], [1.40, () => this.emit('wrench', { ...letter, nth: 2, strength: .9 })], [1.58, screw(ex[0], 1)], [1.90, screw(ex[1], 2)], [2.1, () => this.emit('wrench', { ...letter, nth: 3, strength: 1 })]] })
    // off! The jolt sends him two steps back
    P.gone(true); this.emit('tearOff', { ...letter, strength: 1 }); this.emit('shake', { strength: .5 }); w.letters?.jump(true, .5, P.i); screw(0, 3)(); screw(1, 4)(); P.u.clip.value = 0; P.free = 1; B.shift = [0, 0]
    const piv = [0, (G.L[1] + G.R[1]) / 2, 0]; P.pivot = piv; P.fit = true; const thin = P.W < .62 && P.ch !== 'O', lean = thin ? 24 : 0, aside = thin ? .11 : 0; P.go(p, S([[0, [.42, 0, -.12, -4, 0, 0]], [.30, [.42, aside * .5, -.44, 4, r.in(-4, 4), 0]], [.7, [.40, aside, -.38, 4, lean, 0]]], { pivot: piv }), .22); P.sway.v[1] += .5; B.auto = true; B.tempo = 1.9; B.root[1] = -.14; B.base = WIDE; B.short = true; B.play([{ t: .16, m: 'hit', fL: [.20, .2, .10, 6, -10], hip: [-.10, 0, -.06], pel: [0, -8, 0], chest: [0, -18, 0], sn: 2 }], { out: .3, hold: 0 }); yield .2
    const heavy = (t, h, w = 0) => ({ t, pel: [0, -7, w * 2], chest: [w * 3, -16, w * 3], hip: [.05, w * .03, h] }); B.play([heavy(.16, -.12, 1), heavy(.34, -.21, -1), heavy(.6, -.13, 1)], { hold: 1, rate: 1 }); yield .22; B.tempo = 1 // the letter pulls forward, so he hangs back against it, on short, wide steps
    // and round with it. The letter swings after him
    slit(g); this.focus = 'user'; B.look.hz = 1.6; this.emit('servo', { strength: .5 }); B.tempo = 1.5; B.play(Array.from({ length: 11 }, (_, i) => heavy(.22 + i * .24, i % 2 ? -.12 : -.18, i % 2 ? 1 : -1)), { hold: 1, rate: 1 }); B.take('front', at[0] > 0 ? 270 : -90); B.base = WIDE; yield () => Math.abs(B.yaw - B.root[2]) < 30; unwind(B); B.tempo = 1.5
    const x = clamp(at[0] * .55, w.edge(-1, 0) + .9, w.edge(1, 0) - .9), z1 = .30; B.root[0] = w.tall ? 0 : x; B.root[1] = z1; B.look.hz = null; yield () => this.settled; B.tempo = 1.2; B.short = false
    // down, and up over his head. Under it the red eye comes into view
    const hi = w.tall ? .09 : 0, tl = w.tall ? 34 : 0; this.emit('heave', { ...letter, strength: 1, duration: 1.6 }); P.go(p, S([[0, [.40, aside, -.38, 4, lean, 0]], [.46, [.39, aside, -.42, 4, lean, 0]], [.60, [.39, aside, -.42, 4, lean, 0]], [.96, [.38, aside * .8, -.16, 8, lean, 0]], [1.18, [.38, aside * .8, -.22, 6, lean, 0]], [1.46, [.36, aside * .3, .10, 28, lean * .3, 0]], [1.72, [.29, 0, .42 + hi, 56 - tl, 0, 0], 'hit'], [1.92, [.28, 0, .37 + hi, 63 - tl, 0, 0]], [2.08, [.27, -.03, .40 + hi, 60 - tl, 5, 0]], [2.30, [.27, -.07, .40 + hi, 60 - tl, 12, 0]], [2.52, [.27, .05, .38 + hi, 62 - tl, -8, 0]], [2.76, [.27, -.02, .40 + hi, 60 - tl, 4, 0]], [3.0, [.27, 0, .39 + hi, 61 - tl, 0, 0]], [3.6, [.27, 0, .39 + hi, 62 - tl, 0, 0]]], { pivot: piv }), .2); const K = B.standKey('R'), K1 = CAUGHT, F0 = B.standKey('L'), F = [F0[0] - .20, F0[1] + .03, 0, 14, 0], stand = { fL: F0, fR: K }, stood = { fL: F, fR: K }, caught = { fL: F, fR: K1 }, shiver = Array.from({ length: 5 }, (_, i) => ({ t: 2.80 + i * .08, chest: [i % 2 ? 2.4 : -2.4, -18 - i * .8, 0], ...caught }))
    yield* this.play([{ t: .42, ...stand, hip: [-.08, 0, -.38], chest: [0, 26, 0], pel: [0, 14, 0], head: [0, -14, 0] }, { t: .60, ...stand, hip: [-.09, 0, -.39], chest: [0, 24, 0], pel: [0, 14, 0] }, { t: .94, ...stand, hip: [-.10, .02, -.19], chest: [3, -13, 2], pel: [0, 0, 0], sn: 1.2, uL: [0, 10], uR: [0, 10] }, { t: 1.18, ...stand, hip: [-.10, -.03, -.27], chest: [-3, -8, -3], eL: [-.1, 1, -.4], eR: [-.1, 1, -.4] }, // it is stuck at his chest, his knees give. Once more
      { t: 1.44, ...stand, m: 'hit', hip: [-.03, -.04, -.07], chest: [0, -9, 0], sn: 1.5, uL: [0, 14], uR: [0, 14] }, { t: 1.56, fL: [F0[0] - .08, F0[1] + .02, .09, 12, 6], fR: K, hip: [-.08, -.05, -.10], chest: [0, -15, 0], eL: [.2, 1, -.2], eR: [.2, 1, -.2] }, { t: 1.70, m: 'hit', ...stood, hip: [-.15, .02, -.20], chest: [2, -18, 2], head: [0, 8, 0] }, // over his head, and it takes him one step back
      { t: 1.94, ...stood, hip: [-.18, 0, -.42], chest: [0, -19, 0], pel: [0, -6, 0], head: [0, 14, 0], sn: 1 }, // it sways off to the side, he goes after it with one foot, it sways back
      { t: 2.12, ...stood, hip: [-.18, .05, -.38], chest: [-4, -18, 7] }, { t: 2.24, fL: F, fR: [K1[0], (K[1] + K1[1]) / 2, .08, K[3] - 3, 8], hip: [-.18, .03, -.39], chest: [-5, -18, 9], sn: 1.5 }, { t: 2.36, m: 'hit', ...caught, hip: [-.18, -.09, -.44], chest: [3, -17, 4] }, { t: 2.56, ...caught, hip: [-.18, -.03, -.40], chest: [3, -18, -6], sn: 1 }, { t: 2.74, ...caught, hip: [-.19, -.06, -.42], chest: [0, -18, 2] }, ...shiver.map(k => ({ ...k, hip: [-.20, -.05, -.42] }))], { hold: 1, until: 3.12, rate: 1, on: [[.50, () => this.emit('strain', { strength: .8 })], [1.24, () => this.emit('strain', { strength: .6 })], [1.70, () => { this.emit('step', { side: 'L', strength: .8 }); w.letters?.jump(true, .15, P.i) }], [2.34, () => this.emit('step', { side: 'R', strength: .7 })], [2.14, () => this.emit('strain', { strength: .5 })], [1.85, () => { g.lid = [.36, .22, 22]; this.emit('hold', { name: 'letter', strength: 1, duration: 1.2 }) }]] })
    // everything he has
    this.emit('throw', { ...letter, strength: 1 }); P.fit = false; P.go(p, S([[0, [.26, 0, .40 + hi, 60 - tl, 0, 0]], [.13, [.30, 0, .48 + hi * .6, 30 - tl * .4, 0, 0]], [.25, [.48, 0, .34, -18, 0, 0], 'lin']], { pivot: piv }), .1); const a = B.standKey('L'), b = K1, step = [.38, .20, 0, 6, 0]
    B.play([{ t: .10, chest: [0, -8, 0], hip: [.0, 0, -.16], fL: [.10, .22, .13, 10, 4], fR: b, sn: 3 }, { t: .19, fL: [.34, .20, .07, 7, -10] }, { t: .24, m: 'hit', chest: [0, 30, 0], pel: [0, 14, 0], hip: [.24, 0, -.09], fL: step, fR: [b[0], b[1], 0, b[3], 26], head: [0, -14, 0], hL: ['c', .54, .30, .20], hR: ['c', .54, .30, .20], gL: OPEN, gR: OPEN, sn: 3.2 }, { t: .42, chest: [0, 46, 0], pel: [0, 18, 0], hip: [.29, 0, -.25], fL: step, fR: [b[0], b[1], 0, b[3], 34], head: [0, -26, 0], hL: ['c', .44, .34, .24], hR: ['c', .44, .34, .20], aL: ['r', 1, .05, -.1, 0, 0, -1], aR: ['r', 1, .05, -.1, 0, 0, -1], sn: 2 }, { t: .9, chest: [0, 44, 0], pel: [0, 18, 0], hip: [.24, 0, -.21], fL: step, fR: [b[0], b[1], 0, b[3], 34], head: [0, -26, 0], hL: ['c', .42, .36, .14], hR: ['c', .42, .34, .08] }], { hold: 1, rate: 1 }); this.cue(.22, () => { this.emit('step', { side: 'L', strength: .9 }) }); yield .235
    P.dropAll(.14); const c = w.cam, zh = 5.7, px = w.l.W * r.in(.42, .58), py = w.l.bar * r.in(.42, .52), goal = w.point(px, py, zh), fly = .66, p0 = [...p.p], gr = 4.5, v = [0, 1, 2].map(k => (goal[k] - p0[k] + (k === 1 ? gr * fly * fly / 2 : 0)) / fly), end = qmul(qmul(qaxis(Z, r.in(-24, 24) * D), qaxis(Y, (180 + r.in(-20, 20)) * D)), qaxis(X, r.in(-26, -12) * D)), turns = w.tall ? 1.25 : 1
    P.go(p, { f: t => { const u = t / fly; return { p: [p0[0] + v[0] * t, p0[1] + v[1] * t - gr * t * t / 2, p0[2] + v[2] * t], q: qmul(qaxis(X, TAU * turns * (Math.min(1, u) - 1)), end) } } }, .3); this.emit('fly', { ...letter, duration: fly, strength: 1 }); g.lid = [.2, .1, 14]
    yield fly - 1 / 60; let hit = null; for (const c of P.cs[0]) { const q = P.at(p, c, 0); if (!hit || q[2] > hit[2]) hit = q } const hp = w.screen(hit), cx = clamp(hp[0], w.l.W * .15, w.l.W * .85), cy = clamp(hp[1], w.l.bar * .15, w.l.bar * .9); w.glass?.crack(cx, cy, 3); this.emit('punchGlass', { name: 'letter', ...letter, strength: 1 }); this.emit('shatter', { name: 'letter', strength: 1, duration: 1.1 }); P.thrown = true; P.stood = B.root[0]; w.shatter(cx, cy); yield () => false // view.js calls brain.reborn(), and that calls ashamed()
  } finally { B.auto = true; B.tempo = 1; B.short = false; B.look.far = null; if (!P.thrown) { P.clear(); this.hiding = null } }
}

// ================================================================= 2  what has he done
export function* ashamed(i) {
  const br = this, B = this.b, w = this.w, g = B.eye.goal, r = this.r; const stood = w.prop?.stood || 0; w.prop?.clear(); if (!w.glyphs?.[i]) return yield 0
  const P = w.prop = new Prop(this, i), at = P.home, H = this.hiding = { found: 0, poked: 0, state: 'shame' }, letter = { letter: P.ch, i }, gap = () => [at[0], at[1], WALL], hands = () => mul(add(B.rig.at('hand_L'), B.rig.at('hand_R')), .5), front = (y = -86) => B.take('front', y); this.innocent = true; this.anger = 0; P.gone(true); P.shame = true
  try {
    // he stands as he let go of it. Nothing moves
    B.take('front', -90); B.root[0] = stood; B.root[1] = .30; B.yaw = -90; B.reset(); const b = CAUGHT, step = [.38, .20, 0, 6, 0], back = [b[0], b[1], 0, b[3], 34], after = { chest: [0, 40, 0], pel: [0, 17, 0], hip: [.22, 0, -.21], fL: step, fR: back, head: [0, -24, 0], hL: ['c', .42, .36, .14], hR: ['c', .42, .34, .08], aL: ['r', 1, .05, -.25, 0, 0, -1], aR: ['r', 1, .05, -.35, 0, 0, -1], gL: OPEN, gR: OPEN }
    B.life = .05; this.focus = 'user'; g.heat = 0; g.lid = [.30, .18, 14]; g.iris = .15; B.eye.next = 9; this.emit('shock', { name: 'still', ...letter, duration: 1.2, strength: .2 }); B.play([{ t: 0, ...after }, { t: .01, ...after }], { hold: 1, rate: 1 }); for (let n = 0; n < 40; n++) B.tick(1 / 60) // already in the pose when the light comes on
    yield r.in(.85, 1.0); g.lid = [.0, .0, -6]; g.iris = .9; B.blink(1); yield .32
    // up, slowly. The gap. The user. His own hands
    B.look.hz = 1.5; B.look.quick = 6; this.focus = gap; this.emit('look', { name: 'gap', strength: .4 }); const L = B.standKey('L'), turn = clamp((stood - at[0]) * 40, -30, 30); yield* this.play([{ t: .34, chest: [turn * .6, 24, 0], hip: [.10, 0, -.14], fL: step, fR: back, hL: ['c', .34, .34, -.22], hR: ['c', .34, .34, -.24], aL: ['c', .8, 0, -.5, 0, -1, -.4], aR: ['c', .8, 0, -.5, 0, -1, -.4] }, { t: .62, fL: [.2, .2, .07, 8, 0], fR: [b[0], b[1], 0, b[3], 0], chest: [turn, 8, 0], hip: [0, -.05, -.07] }, { t: .82, fL: L, fR: b, chest: [turn * 1.3, 2, 0], hip: [0, 0, -.05] }, { t: 1.5, chest: [turn * 1.3, 0, 0], fL: L, fR: b }], { hold: 1, until: .92, rate: 1, on: [[.8, () => this.emit('step', { side: 'L', strength: .25 })]] })
    this.focus = 'user'; B.look.hz = 2; yield* this.play([{ t: .35, chest: [0, 0, 0] }, { t: .5, chest: [0, 0, 0] }], { hold: 1, until: .34, rate: 1 }); this.focus = hands; g.iris = .3; this.emit('look', { name: 'hands', strength: .4 }); yield* this.play([{ t: .32, hL: ['c', .40, .20, -.12], hR: ['c', .40, .20, -.12], aL: ['c', .7, .2, .6, -.3, 0, 1], aR: ['c', .7, .2, .6, -.3, 0, 1], gL: OPEN, gR: OPEN, eL: [-.1, 1, -.8], eR: [-.1, 1, -.8], chest: [0, 9, 0], head: [0, 8, 0] }, { t: .75, hL: ['c', .41, .21, -.11], hR: ['c', .41, .21, -.11] }], { hold: 1, until: .46, rate: 1 })
    this.focus = 'user'; g.lid = [0, 0, -12]; g.iris = 1; yield .28
    // both hands to his head
    this.emit('gasp', { ...letter, strength: 1 }); const head = (o = {}) => ({ hL: ['h', .02, .252, .13], hR: ['h', .02, -.252, .13], eL: [.15, 1, .15], eR: [.15, 1, .15], aL: ['h', .10, -1, .42, 0, -.42, -1], aR: ['h', .10, 1, .42, 0, .42, -1], gL: [.2, .15, .15, .15, .2], gR: [.2, .15, .15, .15, .2], ...o }); B.life = .3
    yield* this.play([{ t: .17, m: 'hit', ...head(), chest: [0, -9, 0], hip: [-.05, 0, .0], uL: [0, 14], uR: [0, 14], sn: 2.2 }, { t: .5, ...head(), chest: [0, 4, 0], hip: [-.02, 0, -.15], sn: 1 }, { t: 1.1, ...head(), chest: [0, 5, 0], hip: [-.02, 0, -.16] }], { hold: 1, until: .66, rate: 1 })
    // did anybody notice?
    const order = r() < .5 ? 1 : -1, q = this.draw('shock', ['around', 'cover', 'around']); B.look.hz = 3; B.look.quick = 14; g.lid = [.05, .05, -8]; g.iris = .6
    for (const [n, s] of (q === 'cover' ? [order] : [order, -order]).entries()) { this.focus = [s * 4, 1.5, 2.2]; this.emit('look', { name: 'around', strength: .3, nth: n + 1 }); B.play([{ t: .22, ...head(), chest: [-s * 13, 6, s * 3], hip: [-.02, -s * .03, -.17] }, { t: .6, ...head(), chest: [-s * 15, 6, s * 3], hip: [-.02, -s * .03, -.17] }], { hold: 1, rate: 1 }); yield r.in(.34, .42) }
    this.focus = 'user'; yield .2
    if (q === 'cover') { // in front of the gap. Nothing to see here
      const x = clamp(at[0], w.edge(-1, 0) + .8, w.edge(1, 0) - .8); this.emit('cover', { ...letter, strength: .5 }); B.play([{ t: .3, hL: ['c', .10, .50, -.30], hR: ['c', .10, .50, -.30], chest: [0, -4, 0], hip: [0, 0, -.05] }], { hold: 1, rate: 1 }); B.tempo = 1.7; B.root[0] = x; B.root[1] = -.05; { const t = this.t + .5; yield () => this.settled || this.t > t } B.tempo = 1; g.lid = [.16, .12, -6]
      yield* this.play([{ t: .25, m: 'hit', hL: ['c', -.02, .60, .16], hR: ['c', -.02, .60, .16], eL: [-.2, 1, -.2], eR: [-.2, 1, -.2], aL: ['c', 0, .9, .5, 1, 0, 0], aR: ['c', 0, .9, .5, 1, 0, 0], gL: OPEN, gR: OPEN, chest: [0, -6, 0], hip: [0, 0, -.03], sn: 1.5 }, { t: .55, tilt: 8, chest: [3, -6, 4] }, { t: .85, tilt: -8, chest: [-3, -6, -4] }], { hold: 1, until: .38, rate: 1 }) }
    // an idea
    g.lid = [0, 0, -4]; this.emit('idea', { strength: .6 }); yield* this.play([{ t: .16, m: 'hit', hR: ['c', .24, .36, .26], eR: [-.1, .8, -.8], gR: POINT, aR: ['c', 0, 0, 1, 1, 0, 0], hL: ['c', .12, .42, -.42], gL: LOOSE, aL: 0, chest: [0, -6, 0], hip: [0, 0, .01], sn: 1.9, tilt: 6 }, { t: .46, hR: ['c', .24, .36, .25], chest: [0, -5, 0], tilt: 6 }], { hold: 1, until: .34, rate: 1 })
    // out past the user
    const s = w.tall ? r.pick([-1, 1]) : r() < .6 ? -Math.sign(at[0]) || 1 : Math.sign(at[0]) || 1, zOut = 6.7, x1 = w.edge(s, zOut) + s * .95; H.state = 'out'; this.focus = [x1 * 1.5, 1.2, 12]; this.emit('runOut', { side: s > 0 ? 'R' : 'L', strength: 1 }); yield* walk(this, [x1, zOut], { gait: 'run', stride: .70, beat: .225, hard: .9 }); B.auto = false
    // nobody here. Something is being looked for, somewhere behind the user
    this.focus = null; const noise = (t, n, k, d) => this.cue(t, () => { this.emit(n, { name: 'off', strength: k, ...d }); if (k > .6) this.emit('shake', { strength: k * .22 }) }); noise(-.01, 'rummage', .5, { duration: .7 }); noise(.36 + r.in(-.06, .06), 'clatter', .7, { nth: 1 }); noise(.62, 'clatter', .9, { nth: 2 }); yield r.in(.72, .82)
    yield* mend.call(this, P, s, x1, zOut, letter)
  } finally { P.clear(); this.hiding = null; B.auto = true; B.tempo = 1; B.life = 1; B.look.hz = B.look.quick = null }
}
/*MEND*/
