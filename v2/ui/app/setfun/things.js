// What he holds and wears on the settings page, and what he does to the page itself. All of it only looks: no setting is ever touched from here.
import * as THREE from 'three'
import { Kit, metal, box } from '../alive/more.js'
import { add, clamp, mix, rot, smooth } from '../alive/math.js'
const INK = '#17140e', PAPER = '#f6f1e3', $ = s => document.querySelector(s)
const grip = (B, s, d = .10) => add(B.rig.at('hand_' + s), rot(B.rig.G[B.rig.i['hand_' + s]], [0, d, 0]))
// the writing: as large as it fits, lines under each other; small = a second, thinner line
function paint(c, lines, small, mark) {
  const g = c.getContext('2d'), W = c.width, H = c.height; g.fillStyle = PAPER; g.fillRect(0, 0, W, H); g.lineWidth = H * .045; g.strokeStyle = INK; g.strokeRect(H * .07, H * .07, W - H * .14, H - H * .14); g.fillStyle = INK; g.textAlign = 'center'; g.textBaseline = 'alphabetic'
  const n = lines.length, room = H * (small ? .56 : .72), f = s => `900 ${s}px Archivo, sans-serif`; g.fontStretch = 'semi-condensed'; let s = room / n / .80; for (const l of lines) { g.font = f(100); s = Math.min(s, 100 * W * (small ? .54 : .80) / g.measureText(l).width) }
  const y0 = H * (small ? .42 : .5) - (n - 1) * s * .44 + s * .35; g.font = f(s); lines.forEach((l, i) => g.fillText(l, W / 2, y0 + i * s * .88)); if (mark) { g.strokeStyle = '#b3261e'; g.lineWidth = H * .035; g.beginPath(); g.moveTo(W * .5, y0 + s * .13); for (let i = 0; i <= 8; i++) g.lineTo(W * (.5 + i * .043), y0 + s * (.13 + (i % 2) * .07)); g.stroke() }
  if (small) { g.font = `600 ${H * .15}px Archivo, sans-serif`; g.fillText(small, W / 2, H * .84) } }
// a board; hold: 'L' | 'R' = on a stick in that fist, 'both' = between two hands
export class Board extends Kit {
  constructor(br, { w = .70, h = .38, hold = 'R', lines = [''], small, mark }) {
    super(br); const G = this.g = new THREE.Group(), c = this.c = document.createElement('canvas'); c.width = 768; c.height = Math.round(768 * h / w); paint(c, lines, small, mark); const t = this.t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8
    const slab = box(w, h, .020, .014, metal('#d8cfb8', .7, .02)), face = new THREE.Mesh(new THREE.PlaneGeometry(w * .985, h * .97), new THREE.MeshStandardMaterial({ map: t, roughness: .75, metalness: 0 })); face.position.z = .0108; G.add(slab, face); this.wide = w; this.h = h; this.hold = hold; this.k = this.kTo = 0; this.turn = 0; this.turnTo = 0; this.roll = 0; this.sway = 0; this.vs = 0; this.was = null
    if (hold !== 'both') { const s = new THREE.Mesh(new THREE.CylinderGeometry(.012, .012, .34, 10), metal('#5b4630', .8, .05)); s.position.y = -h / 2 - .13; G.add(s) }
    this.add(G); G.visible = false; this.on = dt => this.follow(dt) }
  write(lines, small, mark) { paint(this.c, lines, small, mark); this.t.needsUpdate = true }
  // cut off while he holds it: it drops out of his hand and is gone behind the edge of the page
  lose() { const f = this.br; if (this.g.visible && !this.done && !f.calm && !f.leaving) { this.list = this.list.filter(o => o !== this.g); f.falling.push({ g: this.g, vy: .5, w: (this.hold === 'L' ? 1 : -1) * 2.4, t: 0 }) } this.end() }
  show(on = true) { this.g.visible = on; this.was = null }
  follow(dt) {
    const B = this.br.b, G = this.g, both = this.hold === 'both', a = grip(B, both ? 'L' : this.hold), b = both ? grip(B, 'R') : a, k = smooth(this.k += clamp(this.kTo - this.k, -dt * 4, dt * 4)), fold = (1 - k) * 1.5, l0 = this.wide / 2 - .05, p = both ? [mix(a[0] - Math.cos(fold) * l0, (a[0] + b[0]) / 2, k), mix(a[1], (a[1] + b[1]) / 2, k) + this.h * .27, mix(a[2] + Math.sin(fold) * l0, Math.max(a[2], b[2]) + .02, k)] : add(a, [0, this.h / 2 + .13, .012])
    const v = this.was && dt ? (p[0] - this.was) / dt : 0; this.was = p[0]; this.vs += (-120 * (this.sway - clamp(-v * .18, -.4, .4)) - 9 * this.vs) * dt; this.sway += this.vs * dt; this.turn += clamp(this.turnTo - this.turn, -dt * 9, dt * 9)
    const slope = both && k > .9 ? (k - .9) * 10 * Math.atan2(a[1] - b[1], a[0] - b[0]) : 0, R = this.sway * (both ? .3 : 1) + slope * .9 + this.roll; if (both) G.position.set(...p); else { const l = this.h / 2 + .13; G.position.set(a[0] - Math.sin(R) * l, a[1] + Math.cos(R) * l, a[2] + .012) } G.rotation.set(0, this.turn + (both ? fold : .06), R) }
}
export function drop(list, dt, all) { return list.filter(f => { f.t += dt; f.vy -= 9.8 * dt; f.g.position.y += f.vy * dt; f.g.position.z += .5 * dt; f.g.rotation.z += f.w * dt; if (!all && f.t < 1.1) return true; f.g.parent?.remove(f.g); f.g.traverse(m => { m.geometry?.dispose(); if (m.material && !m.material.keep) { m.material.map?.dispose(); m.material.dispose() } }); return false }) }
// One dark glass for one eye. It stays on his helmet for as long as the full light is chosen and he stands at the page of the picture
export class Glass1 {
  constructor(fun) { this.f = fun; this.on = false; this.k = 0; this.hand = false }
  build() { const G = this.g = new THREE.Group(), dark = new THREE.MeshStandardMaterial({ color: '#08080c', roughness: .08, metalness: .6, transparent: true, opacity: .93 }), rim = metal('#e9e4d6', .3, .5), lens = new THREE.Mesh(new THREE.CylinderGeometry(.080, .080, .014, 40), dark), ring = new THREE.Mesh(new THREE.TorusGeometry(.081, .0095, 12, 44), rim)
    lens.rotation.z = Math.PI / 2; ring.rotation.y = Math.PI / 2; G.add(lens, ring); for (const s of [-1, 1]) { const m = new THREE.Mesh(new THREE.BoxGeometry(.19, .014, .008), rim); m.position.set(-.085, .012, s * .128); m.rotation.y = s * .42; G.add(m) } for (const [y, w] of [[.022, .020], [-.012, .008]]) { const s = new THREE.Mesh(new THREE.PlaneGeometry(w, .105), new THREE.MeshBasicMaterial({ color: '#cfd6e2', transparent: true, opacity: .55 })); s.position.set(.0085, y * .7 + .012, y); s.rotation.set(0, Math.PI / 2, 0); s.rotateZ(-.6); G.add(s) } G.traverse(o => { if (o.isMesh) { o.castShadow = true; o.frustumCulled = false; o.layers.enable(3) } }); this.f.w.stage.scene.add(G) }
  set(on) { this.on = on; if (on && !this.g) this.build(); if (this.g) this.g.visible = on } // on = to be seen at all; hand: he carries it, otherwise it sits before his eye
  tick() { if (!this.on || !this.g) return; const B = this.f.b, q = B.headNow, e = B.eyeAt; if (!q || !e) return; const p = add(e, rot(q, [.075, -.004, 0])); if (this.hand) { const h = grip(B, 'R', .16); this.g.position.set(...h) } else this.g.position.set(...p); this.g.quaternion.set(...q) }
}
// ---------- the page
export const reach = on => document.body.classList.toggle('reach', !!on) // he stands in front of the paper while his hand is on it
export const lift = v => { const s = $('.sheet'); if (!s) return; s.classList.toggle('lifted', v > .02); s.style.setProperty('--lift', v.toFixed(2)); if (v <= .02) s.style.removeProperty('--lift') }
// the knob looks moved by px, the value stays what it is
export const nudge = (el, px) => { if (!el) return; if (Math.abs(px) < .3) { el.style.removeProperty('--nudge'); el.style.setProperty('--v', el.value + '%') } else { el.style.setProperty('--nudge', px.toFixed(1) + 'px'); el.style.setProperty('--v', `calc(${el.value}% + ${px.toFixed(1)}px)`) } }
export const knob = el => { const r = el.getBoundingClientRect(), k = (el.value - el.min) / (el.max - el.min); return [r.x + 7 + k * (r.width - 14), r.y + r.height / 2] }
export const seen = el => { const r = el?.getBoundingClientRect(), b = $('.sheet .body')?.getBoundingClientRect(); return !!r && !!b && r.top > b.top - 4 && r.bottom < b.bottom - 30 }
// rings of loudness that leave the slider and run through him: only for the slider of all sound, never with less motion
export class Waves {
  constructor() { this.l = []; this.next = 0 }
  tick(dt, x, y, k) {
    if (k > 0 && (this.next -= dt) < 0) { this.next = mix(.40, .24, k); this.l.push({ t: 0, k }) } if (!this.l.length) { if (this.e?.isConnected) this.e.remove(); return }
    const e = this.e ??= Object.assign(document.createElement('div'), { id: 'setwave' }); if (!e.isConnected) { e.setAttribute('aria-hidden', 'true'); $('#scene').before(e) } this.l = this.l.filter(o => (o.t += dt) < 1.1); while (e.children.length < this.l.length) e.append(document.createElement('i')); while (e.children.length > this.l.length) e.lastChild.remove()
    this.l.forEach((o, i) => { const u = o.t / 1.1, s = e.children[i].style; s.opacity = (.8 * o.k * Math.sin(Math.PI * Math.min(1, u * 1.15)) ** .8 * (u < .87 ? 1 : 0)).toFixed(3); s.transform = `translate(${(x + u * innerWidth * .46).toFixed(1)}px,${y.toFixed(1)}px) scale(${(.7 + 2.4 * u).toFixed(3)})` }); if (!this.l.length) e.remove() }
  end() { this.l = []; this.e?.remove() }
}
