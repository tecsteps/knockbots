// The user's screen, as far as he can hurt it: cracks in the glass, and his hand that wipes them away again.
import { clamp, TAU } from './math.js'
export class Glass {
  constructor(rand) { this.rand = rand; this.c = document.createElement('canvas'); this.c.id = 'glass'; this.c.setAttribute('aria-hidden', 'true'); this.x = this.c.getContext('2d'); this.on = false; document.querySelector('#scene').after(this.c) }
  size(w, h) { const d = Math.min(2, devicePixelRatio || 1); if (this.w === w && this.h === h && this.d === d) return; Object.assign(this, { w, h, d }); this.c.width = w * d; this.c.height = h * d; this.c.style.cssText = `width:${w}px;height:${h}px`; this.x.setTransform(d, 0, 0, d, 0, 0); this.on = false }
  crack(px, py, n = 1) {
    const x = this.x, R = this.rand, u = clamp(Math.min(this.w, this.h) / 720, .4, 1), S = Math.min(this.w, this.h) * (.26 + .15 * n); this.on = true; this.out = 0; this.c.style.opacity = 1; px += R.in(-.05, .05) * S; this.last = [px, py]; const rays = 10 + n * 2, A = Array.from({ length: rays }, (_, i) => (i + R.in(-.32, .32)) / rays * TAU), path = [], far = Math.hypot(this.w, this.h), reach = [.34, .6, .85][Math.min(3, Math.max(1, n)) - 1] // with every bang more of them run on to the edge of the screen
    for (const a of A) { const l = R() < reach ? far : S * R.in(.55, 1.5), pts = [[px, py]]; let g = a, r = 0; while (r < l) { r += Math.min(l * R.in(.12, .24), S * R.in(.22, .42)); g += R.in(-.09, .09); pts.push([px + Math.cos(g) * r, py + Math.sin(g) * r]) } path.push(pts) }
    const line = (p, w, c, o = 0) => { x.strokeStyle = c; x.lineWidth = w; x.beginPath(); p.forEach(([a, b], i) => i ? x.lineTo(a + o, b + o) : x.moveTo(a + o, b + o)); x.stroke() }; x.lineJoin = x.lineCap = 'round'
    const at = (p, r) => { let d = 0; for (let i = 1; i < p.length; i++) { const l = Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); if (d + l >= r) { const k = (r - d) / l; return [p[i - 1][0] + (p[i][0] - p[i - 1][0]) * k, p[i - 1][1] + (p[i][1] - p[i - 1][1]) * k] } d += l } return null }
    // splinters between the rays: a few catch the light, a few throw a shadow
    for (const f of [.10, .22, .40, .66, ...(n > 1 ? [1.05, 1.6] : []), ...(n > 2 ? [2.3] : [])]) path.forEach((p, i) => { const q = path[(i + 1) % rays], a = at(p, S * f * R.in(.85, 1.15)), b = at(q, S * f * R.in(.85, 1.15)); if (!a || !b || R() < .22) return; const m = R(); if (m < .34) { x.fillStyle = m < .2 ? `rgba(255,255,255,${R.in(.10, .34)})` : `rgba(10,8,4,${R.in(.10, .26)})`; x.beginPath(); x.moveTo(px, py); x.lineTo(...a); x.lineTo(...b); x.fill() } line([a, b], 1.3 * u, 'rgba(12,10,6,.75)'); line([a, b], u, 'rgba(255,255,255,.75)', -1.2 * u) })
    for (const p of path) { for (let i = 1; i < p.length; i++) { const w = (3.4 * (1 - i / p.length) + .8) * u; line([p[i - 1], p[i]], w, 'rgba(12,10,6,.85)'); line([p[i - 1], p[i]], Math.max(.8 * u, w * .45), 'rgba(255,255,255,.95)', -w * .5) } }
    x.fillStyle = 'rgba(255,255,255,.9)'; for (let i = 0; i < 26; i++) { const a = R() * TAU, r = S * .10 * R() ** .6; x.beginPath(); x.moveTo(px + Math.cos(a) * r, py + Math.sin(a) * r); for (let k = 0; k < 3; k++) x.lineTo(px + Math.cos(a) * r + R.in(-5, 5) * u, py + Math.sin(a) * r + R.in(-5, 5) * u); x.fill() }
  }
  wipe(px, py, r) { const x = this.x; if (!this.on) return; x.save(); x.globalCompositeOperation = 'destination-out'; const g = x.createRadialGradient(px, py, r * .5, px, py, r); g.addColorStop(0, 'rgba(0,0,0,.8)'); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(px - r, py - r, 2 * r, 2 * r); x.restore() }
  fade() { if (this.on && !this.out) this.out = .001 }
  tick(dt) { if (!this.out) return; this.out += dt / .9; this.c.style.opacity = clamp(1 - this.out); if (this.out >= 1) this.clear() }
  clear() { this.x.clearRect(0, 0, this.w || 0, this.h || 0); this.on = false; this.last = null; this.out = 0; this.c.style.opacity = 1 }
}
