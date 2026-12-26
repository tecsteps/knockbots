// The controls on the glass. Left thumb: a pad to slide on, from one direction into the next without lifting. Right thumb: five buttons.
// A finger belongs to the side it came down on until it leaves the glass, wherever it slides. It holds the button that is nearest; between two buttons it stays with the one it has.
// Layout and numbers were chosen with a simulated thumb: ui/tool/thumbcheck.mjs
import { coarse } from './wide.js'
const L = 1, R = 2, U = 4, D = 8, JAB = 16, GUARD = 128
const EIGHT = [R, R | U, U, L | U, L, L | D, D, R | D] // from the right, against the clock
const ROLL = 130 // ms: a thumb that rolls from Guard to Jab still holds Guard, that is the backfist
const arrow = (k, d) => `<i data-key="${k}"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="${d}"/></svg></i>`
export const glass = `<div class="touch"><div class="pad" role="img" aria-label="Pad: slide to walk, jump and duck"><b></b>${arrow(4, 'm4 13 6-7 6 7')}${arrow(1, 'm13 4-7 6 7 6')}${arrow(2, 'm7 4 7 6-7 6')}${arrow(8, 'm4 7 6 7 6-7')}</div>
    <div class="acts"><button data-key="256">Special</button><button data-key="64">Throw</button><button data-key="128">Guard</button><button data-key="16">Jab</button><button data-key="32">Kick</button></div></div>`

export class Touch {
  constructor(o) { // o: on(): does the fight listen now, first(): a new finger, tap(bits): newly pressed, change(held): something is pressed or let go, prefs
    Object.assign(this, o); this.fingers = new Map(); this.held = 0; this.mode = 'mixed'
    for (const n of ['pointerdown', 'pointermove', 'pointerup', 'pointercancel']) addEventListener(n, e => this.event(e), { passive: true })
    // No scrolling, zooming, selecting, pulling down or swiping back while a fight runs. Links and panels keep their touches
    addEventListener('touchstart', e => { if (this.on() && e.cancelable && !e.target.closest?.('a, .pause, .ask, .turn')) e.preventDefault() }, { passive: false })
    addEventListener('touchmove', e => { if (this.on() && e.cancelable) e.preventDefault() }, { passive: false })
    for (const n of ['touchend', 'touchcancel']) addEventListener(n, e => { if (!e.touches.length && this.fingers.size) { this.fingers.clear(); this.sum() } }, { passive: true }) // nobody touches the glass: nothing is held
    addEventListener('contextmenu', e => { if (coarse.matches && this.on()) e.preventDefault() })
  }
  event(e) {
    const f = this.fingers.get(e.pointerId), up = e.type === 'pointerup' || e.type === 'pointercancel'
    if (up) { if (f) { this.fingers.delete(e.pointerId); this.sum() } return }
    if (!f) { if (!this.on() || !coarse.matches || e.type === 'pointermove' && !e.buttons || e.target.closest?.('a')) return // a finger that was down before the fight listened joins with its first move
      if (e.type === 'pointerdown') this.first()
      const g = this.down(e.clientX, e.clientY); if (!g) return; this.fingers.set(e.pointerId, g) } else if (f.side) this.move(f, e.clientX, e.clientY); else this.press(f, e.clientX, e.clientY)
    this.sum()
  }
  down(x, y) {
    const pad = document.querySelector('.touch .pad')?.getBoundingClientRect(); if (!pad?.width) return null
    if (x < innerWidth * .46 && ![...this.fingers.values()].some(f => f.side)) { // near the pad it is a cross under the thumb; anywhere else on this side the pad comes to the thumb
      const r = pad.width / 2, cx = pad.left + r - (this.dx || 0), cy = pad.top + r - (this.dy || 0), near = this.mode === 'fixed' || this.mode === 'mixed' && Math.hypot(x - cx, y - cy) < r * 1.2
      const f = { side: 1, k: 0, r, cx, cy, ox: near ? cx : x, oy: near ? cy : y }; this.move(f, x, y); return f }
    const f = { k: 0 }; this.press(f, x, y); return f.k ? f : null
  }
  move(f, x, y) {
    let dx = x - f.ox, dy = y - f.oy, l = Math.hypot(dx, dy); if (l > f.r) { f.ox += dx * (1 - f.r / l); f.oy += dy * (1 - f.r / l); dx *= f.r / l; dy *= f.r / l; l = f.r } // the pad follows the thumb: the way back is always short
    f.x = f.ox + dx; f.y = f.oy + dy; if (l < f.r * (f.k ? .17 : .24)) { f.k = 0; f.n = null; return }
    const a = (Math.atan2(-dy, dx) / Math.PI * 4 + 8) % 8, off = Math.abs((a - (f.n ?? a) + 12) % 8 - 4); if (f.n == null || off > .6) f.n = Math.round(a) % 8 // a little past the border before it changes, so it never flickers
    f.k = EIGHT[f.n]
  }
  press(f, x, y) {
    let best = null, score = 1e9, own = 1e9, size = 60; for (const b of document.querySelectorAll('.acts button')) { const r = b.getBoundingClientRect(), d = Math.hypot(x - r.left - r.width / 2, y - r.top - r.height / 2) - r.width / 2; if (+b.dataset.key === f.k) own = d; if (d < score) { score = d; best = b; size = r.width } }
    if (!best || !f.k && score > size * .5) return; const k = +best.dataset.key; if (k === f.k || f.k && (score > 0 || score > own - 8)) return
    f.roll = f.k === GUARD && k === JAB ? performance.now() + ROLL : 0; f.k = k
  }
  sum() {
    const now = performance.now(), was = this.held; let k = 0, pad = null; for (const f of this.fingers.values()) { k |= f.k; if (f.roll > now) k |= GUARD; if (f.side) pad = f } this.held = k
    const fresh = k & ~was; if (fresh) { this.tap?.(fresh); if (this.prefs.buzz !== false && !document.hidden) try { navigator.vibrate?.(fresh & 15 ? 6 : 12) } catch {} }
    if (k !== was) this.change?.(k, fresh); if (k !== was) for (const b of document.querySelectorAll('.touch [data-key]')) b.classList.toggle('on', !!(k & b.dataset.key)); this.show(pad)
  }
  show(f) { // the pad under the thumb
    const e = document.querySelector('.touch .pad'); if (!e) return; this.dx = f ? f.ox - f.cx : 0; this.dy = f ? f.oy - f.cy : 0; e.classList.toggle('held', !!f)
    e.style.transform = f ? `translate(${this.dx.toFixed(1)}px,${this.dy.toFixed(1)}px)` : ''; e.firstChild.style.transform = f ? `translate(${((f.x - f.ox) * .62).toFixed(1)}px,${((f.y - f.oy) * .62).toFixed(1)}px)` : ''
  }
  read() { if (this.fingers.size && [...this.fingers.values()].some(f => f.roll && f.roll <= performance.now() && !(f.roll = 0))) this.sum(); return this.held } // once in every picture
  release() { this.fingers.clear(); if (this.held || this.dx || this.dy) { this.held = 0; this.sum() } }
}
