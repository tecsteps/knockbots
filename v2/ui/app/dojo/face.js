// The practice robot's face: two eyes and a mouth, drawn as simple light shapes. Redrawn only when something changes.
import * as THREE from 'three'
import { clamp, mix } from './num.js'
const S = 128, LIT = '#fff4dc'
// open: lid height, tilt: brow angle (+ = worried, - = determined), size: pupil; mouth: curve (+ smile), wide, gape
export const LOOKS = { calm: { open: .86, tilt: 0, size: .5, curve: .5, wide: .55, gape: 0 }, happy: { open: .8, tilt: .08, size: .58, curve: 1, wide: .8, gape: .35, arc: 0 }, joy: { open: 1, tilt: 0, size: .5, curve: 1, wide: .9, gape: .75, arc: 1 }, brave: { open: .62, tilt: -.34, size: .42, curve: -.15, wide: .5, gape: 0 }, scared: { open: 1, tilt: .3, size: .26, curve: -.6, wide: .6, gape: .3, shake: 1 }, ouch: { open: 1, tilt: 0, size: 0, curve: -.8, wide: .7, gape: .5, cross: 1 }, dizzy: { open: 1, tilt: 0, size: 0, curve: -.2, wide: .55, gape: .12, spiral: 1, shake: .6 }, sad: { open: .6, tilt: .4, size: .5, curve: -.8, wide: .45, gape: 0 }, odd: { open: .8, tilt: -.1, size: .45, curve: -.3, wide: .3, gape: 0, uneven: 1 }, sleepy: { open: .22, tilt: .1, size: .5, curve: .1, wide: .3, gape: .1 }, oh: { open: 1, tilt: .16, size: .34, curve: 0, wide: .26, gape: 1 } }
export class Face {
  constructor(toy) { this.toy = toy; this.now = { ...LOOKS.calm, cross: 0, spiral: 0, arc: 0, shake: 0, uneven: 0 }; this.want = LOOKS.calm; this.name = 'calm'; this.blink = 0; this.next = 2; this.gaze = [0, 0]; this.aim = [[0, 0], [0, 0]]; this.last = ''; this.hold = 0
    this.c = [0, 1, 2].map(() => { const c = document.createElement('canvas'); c.width = S; c.height = S; const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return { x: c.getContext('2d'), t } }) }
  bind(L, R, M) { [L, R, M].forEach((o, i) => o?.traverse(m => { if (!m.isMesh) return; m.material = new THREE.MeshBasicMaterial({ map: this.c[i].t, transparent: true, toneMapped: false, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1 }) })) }
  set(name, hold = 0) { if (this.hold > 0 && !hold) return; this.name = name; this.want = LOOKS[name] || LOOKS.calm; this.hold = hold }
  tick(dt, t, rand) {
    this.hold -= dt; const n = this.now, k = 1 - Math.exp(-dt * 20); for (const p of ['open', 'tilt', 'size', 'curve', 'wide', 'gape']) n[p] = mix(n[p], this.want[p], k); for (const p of ['cross', 'spiral', 'arc', 'shake', 'uneven']) n[p] = this.want[p] || 0
    if ((this.next -= dt) < 0) { this.next = rand.in(1.4, 4.8); this.blink = rand.chance(.2) ? .34 : .15 } this.blink -= dt; const b = this.blink > 0 && !(this.blink > .15 && this.blink < .2) ? .06 : 1, sh = n.shake ? Math.round(Math.sin(t * 47) * 2) * n.shake : 0, r = v => Math.round(v * 40), sig = [r(n.open * b), r(n.tilt), r(n.size), r(n.curve), r(n.wide), r(n.gape), r(this.gaze[0]), r(this.gaze[1]), n.cross, n.arc, n.uneven, sh, n.spiral ? r(t * 1.2) : 0].join()
    if (sig === this.last) return; this.last = sig; this.eye(0, b, sh, t); this.eye(1, b, sh, t); this.mouth(sh)
  }
  eye(i, b, sh, t) { // seen from the front his left eye is on the right
    const { x, t: T } = this.c[i], n = this.now, s = i ? 1 : -1; x.setTransform(1, 0, 0, 1, 0, 0); x.clearRect(0, 0, S, S); x.translate(64 + sh, 64); x.fillStyle = x.strokeStyle = LIT; x.lineCap = x.lineJoin = 'round'; x.lineWidth = 13
    if (n.cross) { x.beginPath(); x.moveTo(-26 * s, -28); x.lineTo(22 * s, 0); x.lineTo(-26 * s, 28); x.scale(-1, 1); x.stroke() }
    else if (n.spiral) { x.lineWidth = 8; x.rotate(t * 7 * s); x.beginPath(); for (let a = 0; a < 15; a += .3) x.lineTo(Math.cos(a) * a * 3, Math.sin(a) * a * 3); x.stroke() }
    else if (n.arc && b === 1) { x.lineWidth = 15; x.beginPath(); x.arc(0, 20, 36, Math.PI * 1.14, Math.PI * 1.86); x.stroke() }
    else { const o = clamp(n.open * b * (n.uneven && i ? .55 : 1), .05, 1), h = 54 * o; x.save(); x.beginPath(); const tl = n.tilt * 40 * s; x.moveTo(-64, 64); x.lineTo(64, 64); x.lineTo(64, 54 - 2 * h + tl); x.lineTo(-64, 54 - 2 * h - tl); x.clip(); x.beginPath(); x.ellipse(0, 0, 46, 54, 0, 0, 7); x.fill(); x.globalCompositeOperation = 'destination-out'; const p = 46 * n.size, gx = this.gaze[0] * 20, gy = -this.gaze[1] * 22; if (o > .2) { x.beginPath(); x.ellipse(gx, gy + 2, p * .86, p, 0, 0, 7); x.fill(); x.globalCompositeOperation = 'source-over'; x.beginPath(); x.ellipse(gx - p * .28, gy - p * .38, p * .26, p * .3, 0, 0, 7); x.fill() } x.restore() }
    T.needsUpdate = true }
  mouth(sh) { const { x, t } = this.c[2], n = this.now; x.setTransform(1, 0, 0, 1, 0, 0); x.clearRect(0, 0, S, S); x.translate(64 + sh, 60); x.scale(1, 2.2); x.fillStyle = x.strokeStyle = LIT; x.lineCap = 'round'; x.lineJoin = 'round'; x.lineWidth = 5; const w = 52 * n.wide, c = n.curve * 15, g = n.gape * 15; x.beginPath(); x.moveTo(-w, -c * .5); x.quadraticCurveTo(0, c * 1.1 - g * .2, w, -c * .5); if (n.gape > .06) { x.quadraticCurveTo(0, c * 1.1 + g * 2.2, -w, -c * .5); x.closePath(); x.fill() } x.stroke(); t.needsUpdate = true }
}
// The finished model brings its own face (assets/sparring-face.js). Same calls as above; its twelve looks are chosen here by feeling, some with a second choice.
const FELT = { calm: ['hopeful'], happy: ['proud', 'cheeky'], joy: ['delighted'], brave: ['brave'], scared: ['uhoh'], ouch: ['ouch'], dizzy: ['dizzy', 'knocked'], sad: ['sad'], odd: ['neutral'], sleepy: ['sleepy'], oh: ['shocked'], out: ['knocked'], wink: ['wink'] }
export class Drawn {
  blink() { this.f.blink() }
  constructor(Art, root, rand) { this.f = new Art(THREE, root); this.rand = rand; this.gaze = [0, 0]; this.aim = [[0, 0], [0, 0]] /* left and right pupil: outward and up, 1 is the rim */; this.hold = 0; this.name = 'calm' }
  set(name, hold = 0) { if (this.hold > 0 && !hold) return; this.hold = hold; if (name === this.name) return; this.name = name; this.f.set(this.rand.pick(FELT[name] || FELT.calm)) }
  tick(dt) { this.hold -= dt; const f = this.f, n = f.next; f.look(this.gaze[0], this.gaze[1]); const A = f.aim ??= [[9, 9], [9, 9]]; for (const i of [0, 1]) if (Math.hypot(A[i][0] - this.aim[i][0], A[i][1] - this.aim[i][1]) > .004) { A[i] = [...this.aim[i]]; f.dirty = true } f.update(dt); if (f.next !== n) f.next = f.t + (this.rand.chance(.18) ? .22 : this.rand.in(1.6, 5)) }
}
