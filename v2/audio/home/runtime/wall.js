// The letters of the title are heavy steel on springs (ui/app/alive/letters.js). What they do is heard from their own movement, whoever has caused it.
export class Wall {
  constructor(s) { this.s = s; this.was = []; this.rattled = 0 }
  frame(letters, dt) {
    const L = letters?.l, s = this.s; if (!L) { if (this.whirl) this.stop(); this.was = []; return } const now = performance.now(); let jump = 0, whirl = 0, slide = false
    let run = 0; L.forEach((l, i) => {
      const w = this.was[i] ??= { mode: l.mode, vy: l.vy, vr: l.vr }, x = s.px(s.home.glyphs?.[i] && s.home.glyphs[i].x + s.home.glyphs[i].w / 2)
      if (l.mode === 'fix' && w.mode === 'fix' && l.vy - w.vy < -.12) jump = Math.max(jump, w.vy - l.vy)          // all of them hop in their screws
      if (l.mode !== w.mode) { if (w.mode === 'spin' && l.mode === 'fix') s.play('clank', { gain: -3 }); if (l.by === 'user') { if (l.mode === 'hang') { s.play('ping', { gain: -4 }); s.play('creak', { gain: -4, delay: .05 }) } if (l.mode === 'fall') s.play('rip', { gain: -2, semi: 2 }) } }
      if (l.split && !w.split) s.play('rip', { gain: -1, semi: 4 })
      if (l.mode === 'hang' && Math.abs(l.vr) < 400 && l.vr * w.vr < 0 && now - (w.creak || 0) > 350 && Math.abs(l.r - (l.px < .5 ? 38 : -38)) > 3) { w.creak = now; s.play('creak', { gain: -17 + Math.min(9, Math.abs(l.r - (l.px < .5 ? 38 : -38)) * .3), semi: 3 }) }
      if (this.rolls && w.x != null) run = Math.max(run, Math.abs(l.x - w.x) / Math.max(dt, .004)); w.x = l.x; if (l.mode === 'spin') whirl = Math.max(whirl, Math.abs(l.vs)); if (l.mode === 'lift') slide = true
      w.mode = l.mode; w.vy = l.vy; w.vr = l.vr; w.split = l.split })
    if (jump && now - this.rattled > 260) { this.rattled = now; const g = Math.min(0, -14 + 14 * Math.min(1, jump)); s.play('wall', { gain: g - 2 }) }
    if (whirl) { this.whirl = true; s.loop('whirr', { gain: -16 + 9 * Math.min(1, whirl / 1300), semi: 12 * Math.log2(Math.max(.25, whirl / 1000)), rise: .05 }) } else if (this.whirl) this.stop()
    // the O that he rolls away: as loud and as fast as it goes
    this.pace = (this.pace || 0) + (run - (this.pace || 0)) * Math.min(1, dt * 12); if (this.pace > .06) { this.rolling = true; s.loop('roll', { gain: -22 + 13 * Math.min(1, this.pace / 1.4), semi: 7 * Math.min(1.2, this.pace / 1.4) - 5 }) } else if (this.rolling) { this.rolling = false; s.loop('roll', null) }
    if (slide !== !!this.slide) { this.slide = slide; s.loop('drag', slide ? { gain: -9, rise: .08 } : null) }
  }
  stop() { this.whirl = false; this.s.loop('whirr', null) }
}
