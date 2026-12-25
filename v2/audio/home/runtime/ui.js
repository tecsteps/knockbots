// The switches of the menus: every entry clicks when it is reached and answers when it is chosen. Pause and result have the same sounds from ui/app/ring/sound.js.
const KIND = [['.back', 'uiback'], ['.start', 'uistart'], ['.chip,.door,.arena', 'uipick'], ['[data-level],[data-parts],[data-tab],[data-quality],[data-flash],[data-side],.tabs a,.moves a', 'uitab'], ['a,button', 'uiok']]
export class Menu {
  constructor(s) {
    this.s = s; let over = null, arrow = -1e9, moved = -1e9; const now = () => performance.now(), mine = e => !e.closest('.pause, .end, .keys') && document.body.dataset.view !== 'fight'
    const move = el => { if (now() - moved < 60 || !mine(el)) return; moved = now(); if (el.matches('.chip,.door') && now() - arrow < 200) return this.pick(el); this.say('uimove', -7) }
    document.addEventListener('pointerover', e => { const el = e.target.closest?.('[data-nav]'); if (el === over) return; over = el; if (el && e.pointerType === 'mouse') move(el) }, true)
    addEventListener('keydown', e => { if (/^(Arrow|Tab)/.test(e.key)) arrow = now(); if (e.code === 'Escape' || e.code === 'Backspace') { const at = location.href; setTimeout(() => { if (location.href !== at && !/^\/fight/.test(location.pathname)) this.say('uiback', -4) }) } }, true)
    document.addEventListener('focusin', e => { const el = e.target.closest?.('[data-nav]'); if (el && now() - arrow < 150) move(el) }) // only when somebody steps through the entries, not when a page sets its first one
    document.addEventListener('click', e => { const el = e.target.closest?.('a,button'); if (!el || !mine(el) || el.dataset.power !== undefined) return
      if (el.dataset.flip) return void setTimeout(() => this.say(el.getAttribute('aria-checked') === 'true' ? 'uion' : 'uioff', -3)); if (el.matches('.chip,.door')) return this.pick(el); this.say(KIND.find(([q]) => el.matches(q))[1], el.matches('.start') ? 0 : -3) }, true)
    document.addEventListener('input', e => { if (e.target.dataset?.pref && now() - moved > 45) { moved = now(); this.say('uislide', -6, (e.target.value - 50) / 25) } }, true)
  }
  say(f, gain = -4, semi = 0) { this.s.desk.play(f, { gain, semi: semi + .8 * (Math.random() - .5), out: this.s.desk.under }) }
  // the new fighter throws a hook at the visitor (main.js)
  pick(el) { this.say('uipick', -1); if (el.matches('.chip:not(.cur)')) { this.s.desk.play('swish', { gain: -5, delay: .16 }); this.s.desk.play('clank', { gain: -12, delay: .34 }) } }
  // the page of the keys (alive/desk.js): 'change', 'swap', 'same', 'refused', 'cancel', 'reset', or 'V', his favourite
  key(what) { const f = { change: 'uiok', same: 'uiok', V: 'uiok', swap: 'uion', refused: 'uino', cancel: 'uiback', reset: 'uishut' }[what]; if (f) this.say(f, -2) }
}
