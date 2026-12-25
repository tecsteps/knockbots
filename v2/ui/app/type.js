// Exact type: every line fills a given width. The width axis of the font does the fitting (62 to 125), so letters keep their stem weight and are never stretched.
import { ease } from './stage.js'
const AX = [62, 68, 75, 82, 90, 100, 110, 118, 125], CAP = .686, probe = document.createElement('span'), memo = {}
probe.style.cssText = 'position:absolute;visibility:hidden;white-space:nowrap;font:900 200px/1 Archivo;font-kerning:none;letter-spacing:0;left:0;top:0'
// measured inside an empty box: loose on the page, the wide sample makes phones lay everything out at its width
const box = document.createElement('div'); box.style.cssText = 'position:fixed;left:0;top:0;width:0;height:0;overflow:hidden'; box.append(probe)
export const vs = (w, g = 900) => `"wdth" ${w.toFixed(2)},"wght" ${g}`
const widths = t => memo[t] ??= (document.body.append(box), AX.map(w => { probe.style.fontVariationSettings = vs(w); probe.textContent = t; const r = probe.getBoundingClientRect().width / 200; return r }))
// Side bearings of the first and last letter, read from the font, so that stems and not boxes meet the margin.
const KW = [[62.5, 'extra-condensed'], [75, 'condensed'], [87.5, 'semi-condensed'], [100, 'normal'], [112.5, 'semi-expanded'], [125, 'expanded']], ctx = document.createElement('canvas').getContext('2d'), side = {}
const bear = c => side[c] ??= KW.map(([, k]) => { ctx.font = '900 1000px Archivo'; ctx.fontStretch = k; const m = ctx.measureText(c); return [-m.actualBoundingBoxLeft / 1000, (m.width - m.actualBoundingBoxRight) / 1000] })
const at = (c, ax, n) => { const b = bear(c); let i = 1; while (i < 5 && KW[i][0] < ax) i++; const k = Math.max(0, Math.min(1, (ax - KW[i - 1][0]) / (KW[i][0] - KW[i - 1][0]))); return b[i - 1][n] + (b[i][n] - b[i - 1][n]) * k }
export function fit(text, w, cap) {
  const n = widths(text), a = text[0], z = text.at(-1); let l = at(a, 90, 0), r = at(z, 90, 1), out
  for (let k = 0; k < 3; k++) { out = solve(n, w, cap, l, r); l = at(a, out.ax, 0); r = at(z, out.ax, 1) }
  // no width left on the axis: open the spacing instead, as far as it takes: both margins must match in every window
  const more = out.ax === 125 && text.length > 1 ? Math.max(0, (w - (n.at(-1) - l - r) * out.fs) / (text.length - 1)) : 0
  return { ...out, ls: more, l: l * out.fs, r: r * out.fs, cap: out.fs * CAP }
}
// Where one letter ends and the next begins, in pixels from the left edge of the line
export function cuts(text, w, cap) { const z = fit(text, w, cap), at = t => { const n = widths(t); let i = 1; while (i < AX.length - 1 && AX[i] < z.ax) i++; return (n[i - 1] + (n[i] - n[i - 1]) * (z.ax - AX[i - 1]) / (AX[i] - AX[i - 1])) * z.fs + z.ls * t.length - z.ls / 2 - z.l }; return [...text].slice(1).map((_, i) => at(text.slice(0, i + 1))) }
function solve(n, w, cap, l, r) {
  let fs = cap / CAP, need = w / fs + l + r, ax
  if (need <= n[0]) { ax = AX[0]; fs = w / (n[0] - l - r) } else if (need >= n.at(-1)) ax = 125
  else { let i = 1; while (n[i] < need) i++; ax = AX[i - 1] + (AX[i] - AX[i - 1]) * (need - n[i - 1]) / (n[i] - n[i - 1]) }
  return { fs, ax }
}
// Two stacked lines that both reach the full width: the shorter word gets more of the height when the axis runs out.
export function stack(texts, w, h, gap) {
  const c = (h - gap) / 2, all = h - gap, least = t => { const n = widths(t); return (w / (n.at(-1) - at(t[0], 125, 0) - at(t.at(-1), 125, 1))) * CAP }, need = texts.map(least)
  if (need[0] + need[1] > all) return need.map(x => x * all / (need[0] + need[1])); if (need[1] > c) return [all - need[1], need[1]]; if (need[0] > c) return [need[0], all - need[0]]; return [c, c]
}
export class TypeLayer {
  constructor(el) { this.el = el; this.lines = new Map() }
  // lines: {id, text, x, y, w, cap, ink, align}
  set(lines, time = .75) {
    const seen = new Set()
    for (const l of lines) {
      const id = l.id + l.text; seen.add(id); let o = this.lines.get(id)
      if (!o) { const e = document.createElement('div'); e.className = 'line'; for (const c of l.text) { const g = document.createElement('i'); g.textContent = c; e.append(g) } this.el.append(e); o = { e, from: { ...l, w: l.w * .42, x: l.align === 'right' ? l.x + l.w * .58 : l.x, in: 0 }, now: null }; o.now = { ...o.from }; this.lines.set(id, o) }
      else o.from = { ...o.now }
      o.to = { ...l, in: 1 }; o.t = time ? 0 : 1; o.time = time; o.out = false; if (o.t === 1) this.draw(o, 1)
    }
    for (const [id, o] of this.lines) if (!seen.has(id) && !o.out) { if (!time) { o.e.remove(); this.lines.delete(id) } else { o.from = { ...o.now }; o.to = { ...o.now, in: 0 }; o.out = true; o.t = 0; o.time = time * .45 } }
  }
  draw(o, k) {
    const f = o.from, t = o.to, m = n => (f[n] ?? t[n]) + (t[n] - (f[n] ?? t[n])) * k, n = o.now = { ...t, x: m('x'), y: m('y'), w: m('w'), cap: m('cap'), in: m('in') }
    const z = fit(t.text, Math.max(8, n.w), n.cap), s = o.e.style, top = n.y + (n.cap - z.cap) * (t.base ?? 0) + z.cap - .834 * z.fs
    s.fontSize = z.fs + 'px'; s.letterSpacing = z.ls ? z.ls + 'px' : '0'; if (z.ls) z.r += z.ls; s.fontVariationSettings = vs(z.ax); s.color = t.ink
    const left = n.align === 'right' ? null : n.x - z.l; if (left == null) { s.left = ''; s.right = this.W - (n.x + n.w) - z.r + 'px' } else { s.right = ''; s.left = left + 'px' }
    s.top = top + 'px'; const c = (1 - n.in) * 104; s.clipPath = c > .1 ? `inset(${o.out ? 0 : c}% -10% ${o.out ? c : 0}% -10%)` : 'none'
  }
  // the letters of a title, with their place on the screen, for whoever wants to push them around
  glyphs(id) { const out = []; for (const o of this.lines.values()) if (o.now.id === id && !o.out) { const fs = parseFloat(o.e.style.fontSize), x = o.e.offsetLeft, y = o.e.offsetTop; for (const e of o.e.children) if (!('copy' in e.dataset)) out.push({ e, ch: e.textContent, x: x + e.offsetLeft, w: e.offsetWidth, y: y + .148 * fs, top: .148 * fs, cap: fs * CAP }) } return out }
  get still() { for (const o of this.lines.values()) if (o.t < 1) return false; return true }
  frame(dt) { for (const [id, o] of this.lines) if (o.t < 1) { o.t = Math.min(1, o.t + dt / o.time); this.draw(o, ease(o.t)); if (o.t === 1 && o.out) { o.e.remove(); this.lines.delete(id) } } }
}
