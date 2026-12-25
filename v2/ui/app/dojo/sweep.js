// The page takes the colour of the next robot along one edge that travels over the whole picture: field, big letters, list and texts are the old ones on its one side and
// the new ones on the other, so nothing jumps and every word can be read all the time. The old page is a copy that takes no clicks. Where the edge is, the room says (room.js, tint)
import { clamp, mix, smooth } from './num.js'
const PARTS = '.mvs,.say,.back,.chord,.steps,.cue', VARS = ['--paint', '--ink', '--paint2', '--ink2'], $ = s => document.querySelector(s), root = document.documentElement
const DIR = { left: '90deg', right: '270deg', top: '180deg' }
export class Sweep {
  constructor(stage) { this.stage = stage; this.on = false }
  lamps() { const s = this.stage; return [s.hemi.color, s.hemi.groundColor, s.shadeMat.color] }
  // from: the side the new colour comes from, or 'fade'. change(): makes the page the new one, at once
  begin(from, change) {
    this.end(); this.from = from; this.t = this.at = 0; this.on = true; this.late = 0; const ui = $('#ui'), type = $('#type'), was = VARS.map(v => `${v}:${root.style.getPropertyValue(v)}`).join(';'), bg = root.style.getPropertyValue('--paint'), layer = (e, after) => { e.removeAttribute('id'); e.className = 'past'; e.style.cssText = was; e.ariaHidden = 'true'; e.inert = true; after.after(e); return e }
    const copy = document.createDocumentFragment(); for (const e of ui.children) { if (e.matches('.touch,.sr')) continue; const c = e.cloneNode(!e.matches('.room')); if (e.matches('.room')) for (const x of e.children) if (!x.matches('.crew,.sr')) c.append(x.cloneNode(true)); copy.append(c) }
    for (const e of copy.querySelectorAll('.hit,[id]')) { e.classList.remove('hit'); e.removeAttribute('id') } const U = document.createElement('div'); U.append(copy); layer(U, ui); const m = $('#ui .mvs'); U.querySelector('.mvs').scrollTop = m.scrollTop
    const F = document.createElement('b'); F.className = 'past'; F.style.background = bg; $('#field').append(F); this.old = [F, layer(type.cloneNode(true), type), U]; if (from === 'fade') this.old.push(this.shot())
    const l = this.lamps(), a = l.map(c => c.clone()); change(); this.tone = l.map((c, i) => [c, a[i], c.clone()]); this.parts = [...document.querySelectorAll(PARTS.split(',').map(s => '#ui ' + s).join())].map(e => { const r = e.getBoundingClientRect(); return { e, r } }); this.type = type; this.put(0) }
  shot() { // reduced motion: the last picture of the two robots stays for a moment and fades
    const c = this.stage.canvas, n = document.createElement('canvas'); n.width = c.width; n.height = c.height; n.className = 'past'; n.style.cssText = 'width:100%;height:100%'; this.stage.r.render(this.stage.scene, this.stage.cam); n.getContext('2d').drawImage(c, 0, 0); c.after(n); return n }
  // k: how much of the picture is the new one, 0 to 1. It never goes back
  put(k) {
    k = this.at = Math.max(this.at, clamp(k)); for (const [c, a, b] of this.tone) c.copy(a).lerp(b, smooth(k)); if (k >= 1) return this.end(); const f = this.from, [F, T, U, C] = this.old
    if (f === 'fade') { for (const e of [F, T, U, C]) e.style.opacity = 1 - k; for (const { e } of this.parts) e.style.opacity = k; this.type.style.opacity = k; return }
    const W = innerWidth, H = innerHeight, p = Math.round(k * (f === 'top' ? H : W)), out = f === 'left' ? `inset(0 0 0 ${p}px)` : f === 'right' ? `inset(0 ${p}px 0 0)` : `inset(${p}px 0 0 0)`; F.style.clipPath = T.style.clipPath = U.style.clipPath = out; this.type.style.clipPath = f === 'left' ? `inset(0 ${W - p}px 0 0)` : f === 'right' ? `inset(0 0 0 ${W - p}px)` : `inset(0 0 ${H - p}px 0)`
    for (const o of this.parts) { const { r, e } = o, a = Math.max(0, p - (f === 'left' ? r.left : f === 'right' ? W - r.right : r.top)), full = a >= (f === 'top' ? r.height : r.width); if (o.a === (full ? -1 : a)) continue; o.a = full ? -1 : a; e.style.maskImage = full ? '' : `linear-gradient(${DIR[f]},#000 ${a}px,#0000 ${a}px)` } } // a mask, not a clip: the list can be clicked all the time
  tick(dt, k) { if (!this.on) return; this.t += dt; if (this.from === 'fade') return this.put(this.t / .28); if (this.hurry) this.late += dt / .13; this.put(mix(k, 1, clamp(this.late))) }
  end() { if (!this.on) return; this.on = this.hurry = false; for (const e of this.old) e.remove(); for (const { e } of this.parts) e.style.maskImage = e.style.opacity = ''; this.type.style.clipPath = this.type.style.opacity = ''; for (const [c, , b] of this.tone) c.copy(b) }
}
