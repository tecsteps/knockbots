// The one hint after he is awake: he can be clicked. A small label beside him with a line to his chest plate, above the light that switches him off (on a phone: to his knee). It follows him, and goes for good with the first
// touch that reaches him (a click on the label counts as one). Everything else, swiping, shaking, pulling, is for the visitor to find out
import { clamp } from './math.js'

const WAIT = 1.4
export class Nudge {
  constructor(home) { this.h = home; this.over = false; this.t = 0; this.box = null; this.was = 0 }
  // somebody touched him while he was awake
  done() { this.over = true; this.clear() }
  clear() { this.el?.remove(); this.el = this.box = null; this.t = 0 }
  // is this point of the page on the label? Then the place on him that it means
  at(x, y) { const b = this.box; return b && this.el?.isConnected && x >= b.x && x <= b.x + b.w && y >= b.y && y <= b.y + b.q ? this.aim : null }
  get free() { const h = this.h, B = h.brain; return h.active && !h.room && h.cam && h.power.state === 'on' && !h.broken && !h.flip && !B.hiding && !B.close && h.near < .05 && h.body.rig.X.length }
  draw() {
    if (this.over) return; const h = this.h, dt = clamp(h.time - this.was, 0, .1); this.was = h.time; if (!this.free) return this.clear(); if ((this.t += dt) < WAIT) return
    const R = h.body.rig, [x, low, k] = h.screen(R.at('spine_03')), y = low - k * .24, W = h.l.W, m = k * .3; if (x < m || x > W - m) return this.clear()
    if (!this.el?.isConnected) { const at = document.querySelector('[data-power]'); if (!at) return; const e = this.el = document.createElement('div'); e.id = 'nudge'; e.setAttribute('aria-hidden', 'true'); e.innerHTML = `<svg><path class="o"/><path class="i"/></svg><b>Go on, ${matchMedia('(pointer: coarse)').matches ? 'tap' : 'click'} him</b>`; at.after(e); this.box = null }
    const b = this.el.lastChild, w = b.offsetWidth, q = b.offsetHeight, up = W - x - k * .52 - 14 < w // no room beside him (a phone): in front of his shins, just above the menu
    const X = up ? clamp(x - w / 2, 14, Math.max(14, W - w - 14)) : clamp(x + k * .60, 10, W - w - 10), Y = up ? h.l.bar - q - 14 : clamp(y - q / 2 + k * .06, 10, h.l.bar - q - 12), B = this.box, s = !B || B.up !== up || h.calm() ? 1 : 1 - Math.exp(-dt * 5)
    this.box = { up, w, q, x: B ? B.x + (X - B.x) * s : X, y: B ? B.y + (Y - B.y) * s : Y }; b.style.transform = `translate(${this.box.x.toFixed(1)}px,${this.box.y.toFixed(1)}px)`; this.aim = [x, y]
    const [X1, Y1] = up ? ['shin_L', 'shin_R'].map(n => h.screen(R.at(n))).sort((p, q) => q[0] - p[0])[0] : this.aim, x0 = up ? clamp(X1, this.box.x + 14, this.box.x + w - 14) : this.box.x, y0 = up ? this.box.y : this.box.y + q / 2, a = Math.atan2(y0 - Y1, x0 - X1), r = k * (up ? .11 : .17), x1 = X1 + Math.cos(a) * r, y1 = Y1 + Math.sin(a) * r, l = Math.max(9, k * .04), p = c => `${(x1 + Math.cos(a + c) * l).toFixed(1)} ${(y1 + Math.sin(a + c) * l).toFixed(1)}`
    const d = `M${x0.toFixed(1)} ${y0.toFixed(1)}L${x1.toFixed(1)} ${y1.toFixed(1)}M${p(.6)}L${x1.toFixed(1)} ${y1.toFixed(1)}L${p(-.6)}`; for (const e of this.el.querySelectorAll('path')) e.setAttribute('d', d) }
}
