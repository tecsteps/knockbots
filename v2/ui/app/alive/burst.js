// The screen breaks. The page as it stands (field, letters, robot, cracks, menu) is copied into one picture, cut into shards around the point of
// impact and thrown at the user as real pieces of glass. The page itself stays where it is underneath: nothing is reloaded, the menu is only covered.
import * as THREE from 'three'
import { clamp, TAU, smooth } from './math.js'

const KW = [[62.5, 'extra-condensed'], [75, 'condensed'], [87.5, 'semi-condensed'], [100, 'normal'], [112.5, 'semi-expanded'], [125, 'expanded']]
const wdth = e => +(getComputedStyle(e).fontVariationSettings.match(/"wdth"\s+([\d.]+)/)?.[1] ?? 100), nearest = w => KW.reduce((a, b) => Math.abs(b[0] - w) < Math.abs(a[0] - w) ? b : a)[1]

// The whole page on one canvas. Text is set again in the same font and brought to the same width.
export function photo(home, layers) {
  const { W, H } = home.l, d = Math.min(2, Math.max(1, home.stage.pr)), c = document.createElement('canvas'), x = c.getContext('2d'); c.width = W * d; c.height = H * d; x.scale(d, d)
  const css = getComputedStyle(document.documentElement), paint = css.getPropertyValue('--paint').trim(), ink = css.getPropertyValue('--ink').trim(); x.fillStyle = paint; x.fillRect(0, 0, W, H); x.textBaseline = 'alphabetic'
  const text = (t, left, base, width, size, weight, w, colour) => { x.font = `${weight} ${size}px Archivo`; x.fontStretch = nearest(w); const m = x.measureText(t).width || 1; x.save(); x.fillStyle = colour; x.translate(left, base); x.scale(width / m, 1); x.fillText(t, 0, 0); x.restore() }
  const L = home.letters?.l; (home.type?.glyphs('home') || []).forEach((g, i) => { if (g.e.style.visibility === 'hidden') return; const fs = g.cap / .686, l = L?.[i]; x.save(); if (l) { const ox = g.x + l.px * g.w, oy = g.y + l.py * g.cap; x.translate(ox + l.x * g.cap, oy + l.y * g.cap); x.rotate(l.r * Math.PI / 180); x.translate(-ox, -oy) } text(g.ch, g.x, g.y + g.cap, g.w, fs, 900, wdth(g.e.parentNode), ink); x.restore() })
  const glass = layers.find(l => l?.id === 'glass'); for (const l of layers) if (l && l !== glass) x.drawImage(l, 0, 0, W, H)
  const bar = document.querySelector('.third'); if (bar) { const r = bar.getBoundingClientRect(); x.fillStyle = paint; x.fillRect(0, r.top, W, H - r.top); x.fillStyle = ink; x.fillRect(r.left, r.top, r.width, parseFloat(getComputedStyle(bar).borderTopWidth) || 0)
    for (const a of document.querySelectorAll('.third .cell')) { const q = a.getBoundingClientRect(); if (a.classList.contains('on')) { x.fillStyle = ink; x.fillRect(q.left, q.top, q.width, q.height) } }
    const door = document.querySelector('.door2'); if (door) { const q = door.getBoundingClientRect(); x.fillStyle = ink; x.fillRect(q.left, q.top, q.width, q.height) }
    for (const e of document.querySelectorAll('.third .cell b,.third .cell.on span,.door2 b,.door2 span,.foot a,.foot button')) { const s = getComputedStyle(e), size = parseFloat(s.fontSize); if (s.display === 'none') continue; const R = document.createRange(); R.selectNodeContents(e); const q = R.getBoundingClientRect(); if (q.width) text(e.textContent, q.left, q.top + q.height / 2 + size * .345, q.width, size, s.fontWeight, wdth(e), s.color) } }
  if (glass) x.drawImage(glass, 0, 0, W, H) // the cracks run over the menu, too
  return c
}
const cut = (poly, a, b, c) => { const out = []; poly.forEach((p, i) => { const q = poly[(i + 1) % poly.length], u = a * p[0] + b * p[1] + c, v = a * q[0] + b * q[1] + c; if (u >= 0) out.push(p); if (u * v < 0) { const k = u / (u - v); out.push([p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k]) } }); return out }
const area = p => p.reduce((s, a, i) => { const b = p[(i + 1) % p.length]; return s + a[0] * b[1] - b[0] * a[1] }, 0) / 2

export class Burst {
  constructor(home, rand) { this.h = home; this.rand = rand; this.on = false; this.scene = new THREE.Scene(); this.scene.background = new THREE.Color(0); this.cam = new THREE.PerspectiveCamera(40, 1, .02, 20); this.bits = [] }
  start(picture, px, py) {
    const { W, H } = this.h.l, R = this.rand, A = W / H, D = .5 / Math.tan(20 * Math.PI / 180), ix = (px - W / 2) / H, iy = (H / 2 - py) / H; this.stop(); this.D = D; this.cam.position.set(0, 0, D); this.cam.aspect = A; this.cam.updateProjectionMatrix()
    const t = this.tex = new THREE.CanvasTexture(picture); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; const u = { t: { value: t }, paint: { value: new THREE.Color(getComputedStyle(document.documentElement).getPropertyValue('--paint').trim()) } }
    this.mat = new THREE.ShaderMaterial({ side: THREE.DoubleSide, toneMapped: false, uniforms: u, vertexShader: 'attribute float kind;varying vec2 q;varying vec3 n,e;varying float k;void main(){q=uv;k=kind;n=normalize(mat3(modelMatrix)*normal);vec4 w=modelMatrix*vec4(position,1.);e=normalize(cameraPosition-w.xyz);gl_Position=projectionMatrix*viewMatrix*w;}',
      fragmentShader: `varying vec2 q;varying vec3 n,e;varying float k;uniform sampler2D t;uniform vec3 paint;void main(){vec3 N=normalize(n);vec3 r=reflect(-e,N);float lamp=smoothstep(.86,.99,dot(r,normalize(vec3(-.45,.72,.52)))),strip=smoothstep(.10,.0,abs(r.x*.8+r.y*.35-.42))*step(0.,r.z),up=.5+.5*N.y;
      vec3 c;if(k<.5)c=texture2D(t,q).rgb*(.34+.66*clamp(N.z*.9+.12*N.y+.05,0.,1.))+vec3(.9,.95,1.)*(lamp*.42+strip*.13);else if(k<1.5)c=texture2D(t,q).rgb*(.16+.20*up)+vec3(.9,.95,1.)*(lamp*.34+strip*.10);else c=mix(vec3(.16,.30,.28),vec3(.80,.95,.92),pow(up,2.))*(.35+.8*lamp+.5*up);
      gl_FragColor=vec4(c,1.);
      #include <colorspace_fragment>
      }` })
    // rays from the point of impact, crossed by rings; what sticks out of the screen is cut off
    const far = Math.hypot(Math.abs(ix) + A / 2, Math.abs(iy) + .5) * 1.05, n = 12, rays = Array.from({ length: n }, (_, i) => (i + R.in(-.3, .3)) / n * TAU), rings = [0, .08, .20, .37, .62, .95, 1.35, far].filter((r, i, a) => r < far || i === a.length - 1), at = (i, j) => { const a = rays[(i + n) % n] + (i >= n ? TAU : 0), g = this.gr ??= {}, key = ((i + n) % n) + ',' + j, w = g[key] ??= [R.in(-.10, .10), j && j < rings.length - 1 ? R.in(.84, 1.18) : 1]; return [ix + Math.cos(a + w[0] * .6) * rings[j] * w[1], iy + Math.sin(a + w[0] * .6) * rings[j] * w[1]] }
    this.gr = null; const cells = []; for (let i = 0; i < n; i++) for (let j = 0; j < rings.length - 1; j++) { const q = j ? [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)] : [[ix, iy], at(i + 1, 1), at(i, 1)]; if (j > 1 && R() < .5) { const k = R() < .5 ? 0 : 1; cells.push([q[k], q[k + 1], q[(k + 2) % 4]], [q[(k + 2) % 4], q[(k + 3) % 4], q[k]]) } else cells.push(q) }
    for (let p of cells) { p = cut(p, 1, 0, A / 2); p = cut(p, -1, 0, A / 2); p = cut(p, 0, 1, .5); p = cut(p, 0, -1, .5); if (p.length < 3 || Math.abs(area(p)) < 2e-5) continue; if (area(p) < 0) p.reverse(); this.piece(p, ix, iy, A) }
    // a few late ones that come down in the dark
    for (let i = 0; i < 6; i++) { const s = R.in(.02, .045), x = R.in(-.36, .36) * A, a = R() * TAU, p = [0, 1, 2].map(k => [x + Math.cos(a + k * 2.1) * s * R.in(.6, 1.2), .30 + Math.sin(a + k * 2.1) * s]); if (area(p) < 0) p.reverse(); const b = this.piece(p, x, .3, A); Object.assign(b, { late: 1.02 + i * .11 + R.in(0, .05), v: [R.in(-.08, .08), -.5, R.in(-.1, .05)], w: R.in(5, 11) }); b.y0 = .62 }
    this.t = 0; this.on = true; this.said = {}; this.tick(0)
  }
  piece(p, ix, iy, A) {
    const R = this.rand, cx = p.reduce((s, q) => s + q[0], 0) / p.length, cy = p.reduce((s, q) => s + q[1], 0) / p.length, h = .006, pos = [], nor = [], uv = [], kind = [], tri = (a, b, c, N, k) => { for (const q of [a, b, c]) { pos.push(q[0] - cx, q[1] - cy, q[2]); nor.push(...N); uv.push(q[0] / A + .5, q[1] + .5); kind.push(k) } }
    for (let i = 1; i < p.length - 1; i++) { tri([...p[0], h], [...p[i], h], [...p[i + 1], h], [0, 0, 1], 0); tri([...p[0], -h], [...p[i + 1], -h], [...p[i], -h], [0, 0, -1], 1) }
    p.forEach((a, i) => { const b = p[(i + 1) % p.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, N = [(b[1] - a[1]) / l, (a[0] - b[0]) / l, 0]; tri([...a, h], [...a, -h], [...b, -h], N, 2); tri([...a, h], [...b, -h], [...b, h], N, 2) })
    const g = new THREE.BufferGeometry(); for (const [n, a, k] of [['position', pos, 3], ['normal', nor, 3], ['uv', uv, 2], ['kind', kind, 1]]) g.setAttribute(n, new THREE.Float32BufferAttribute(a, k)); const m = new THREE.Mesh(g, this.mat); m.frustumCulled = false; this.scene.add(m)
    const dx = cx - ix, dy = cy - iy, d = Math.hypot(dx, dy), f = 1 / (1 + d * 3.2), s = Math.min(1, Math.sqrt(Math.abs(area(p))) * 3), ax = new THREE.Vector3(-dy + R.in(-.3, .3) * (d + .1), dx + R.in(-.3, .3) * (d + .1), R.in(-.4, .4) * (d + .1)).normalize()
    const b = { m, x0: cx, y0: cy, late: .05 + d * .16 + R.in(0, .07), v: [dx * (1.1 + 2.2 * f) + R.in(-.12, .12), dy * (1.0 + 1.8 * f) + R.in(.0, .34), R.in(.30, .75) + 1.5 * f * f], ax, w: R.in(.7, 1.9) * (1.5 - s * .6) + 2.4 * f * f, d }; this.bits.push(b); return b
  }
  tick(dt) { // returns true when the picture is over
    if (!this.on) return true; this.t += dt; const t = this.t; if (t > .55 && !this.said.a) { this.said.a = 1; this.h.event('shardFall', { strength: .8, duration: .5 }) } if (t > .95 && !this.said.b) { this.said.b = 1; this.h.event('rumble', { strength: .8, duration: .85 }); if (!this.h.fixed) navigator.vibrate?.([60, 40, 130, 60, 40]) }
    for (const b of this.bits) { const u = Math.max(0, t - b.late), q = b.m; const g = 2.2, creak = b.x0 !== undefined ? clamp(t / .05) * .0025 / (.2 + b.d) : 0; q.visible = !(b.y0 > .6 && u <= 0); q.position.set(b.x0 + b.v[0] * u + creak * Math.sign(b.v[0]), b.y0 + b.v[1] * u - g * u * u / 2, b.v[2] * u); q.quaternion.setFromAxisAngle(b.ax, b.w * u + (u ? 0 : creak * 3 * Math.sign(b.w))); if (q.position.z > this.D - .06 || q.position.y < -1.6) q.visible = false; if (b.y0 > .6 && !b.said && q.position.y < -.5) { b.said = 1; this.h.event('shardFall', { name: 'late', strength: .25 }) } }
    if (this.h.speaking?.()) this.said.word = t; return t > 1.85 && t > (this.said.word ?? -1) + .3 || t > 3 // a word in the dark is said in the dark
  }
  render(r) { const s = r.shadowMap.autoUpdate; r.shadowMap.autoUpdate = false; r.setClearColor(0, 1); r.render(this.scene, this.cam); r.setClearColor(0, 0); r.shadowMap.autoUpdate = s }
  stop() { for (const b of this.bits) { this.scene.remove(b.m); b.m.geometry.dispose() } this.bits.length = 0; this.tex?.dispose(); this.mat?.dispose(); this.tex = null; this.on = false }
}
