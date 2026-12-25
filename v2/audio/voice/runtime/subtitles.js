// What he says as text. A part appears when he says it, never before: the second half is often the joke.
const CSS = `.volt-says{position:fixed;left:50%;bottom:var(--volt-says,180px);transform:translateX(-50%);max-width:min(92vw,44em);padding:.35em .8em .4em;background:rgba(20,17,12,.86);color:#fffaf0;font:600 clamp(17px,1.5vw,24px)/1.35 Archivo,system-ui,sans-serif;text-align:center;pointer-events:none;z-index:40}.volt-says[data-who]::before{content:attr(data-who) ': ';opacity:.7}.volt-says[hidden]{display:none}`
export class Subtitles {
  constructor(root = document.body) { const s = document.createElement('style'); s.textContent = CSS; document.head.append(s); this.el = document.createElement('div'); this.el.className = 'volt-says'; this.el.hidden = true; this.el.setAttribute('aria-live', 'off'); root.append(this.el); this.on = false; this.key = '' }
  show(item, time) {
    if (!this.on) { if (this.key) this.clear(); return } const sub = item?.clip.sub
    if (!sub) { if (this.key && time > this.until) this.clear(); return }
    const parts = cut(sub, item.clip.beats.length), n = Math.max(1, (item.beat ?? 0) + 1), text = parts.slice(0, n).join(' '), key = item.id + text; this.until = time + .7; if (key === this.key) return; this.key = key; this.el.textContent = text; this.el.hidden = false
  }
  clear() { this.key = ''; this.el.hidden = true; this.el.textContent = '' }
}
// "You can hear me? ...You missed a lot." has two parts, "I. Am. Per." six
export function cut(sub, n) { if (n < 2) return [sub]; let p = sub.split(/\s+(?=\.\.\.)/); if (p.length !== n) p = sub.split(/(?<=[.!?\]-])\s+/); if (p.length <= n) return p; return [...p.slice(0, n - 1), p.slice(n - 1).join(' ')] }
