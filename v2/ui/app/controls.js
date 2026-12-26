// Settings, Controls: which key does what, and /settings/controls/<action>, where the next key pressed becomes the key of that action.
import { ACTIONS, action, codeOf, label, spoken, text, assign, reset, standard } from './keymap.js'
const $ = (s, r = document) => r.querySelector(s)
const PAD = { left: 'Left', right: 'Right', jump: 'Up', duck: 'Down', jab: 'X', kick: 'A', throw: 'B', guard: 'RB', signature: 'Y' }, TOUCH = { left: 'Left', right: 'Right', jump: 'Up', duck: 'Down', jab: 'Jab', kick: 'Kick', throw: 'Throw', guard: 'Guard', signature: 'Special' }
const FIXED = [['Pause', 'Escape', 'Start', 'Pause'], ['Freeze the picture', 'KeyP'], ['Mute', 'KeyM'], ['Full screen', 'KeyF']]

export function controls(app) { // app: go, resume, route, mark, typing, padText, tell(what, code): for Volt, who stands beside it
  let said = '', was = null, here = null
  const url = (r, id) => `/settings/controls${id ? '/' + id : ''}${r.ask}`
  const row = (n, key, g = '', t = '') => `<tr><th scope="row">${n}</th><td>${key}</td><td>${g}</td><td class="tch">${t}</td></tr>`
  const cap = (r, a) => { const on = r.edit === a.id, k = codeOf(a.id); return `<a class="key${on ? ' wait' : ''}" data-nav data-id="${a.id}" href="${url(r, on ? '' : a.id)}" ${on ? `role="application" aria-label="${a.name}: press a key"` : `aria-label="${a.name}: ${text(spoken(k)).replace(/"/g, '&quot;')}, change"`}>${on ? 'Press a key' : text(label(k))}</a>` }
  addEventListener('kb-keys', () => { if (here && app.route() === here) show(here) }) // the letters of this keyboard have arrived
  addEventListener('keydown', e => { // before every other key of the page
    const r = app.route(); if (r?.name !== 'settings' || !r.edit || !$('.key.wait')) return
    if ((e.metaKey || e.ctrlKey || e.altKey) && !/^(Meta|OS|Control|Alt)/.test(e.code)) return // the browser's own, such as reload
    e.preventDefault(); e.stopImmediatePropagation(); if (e.repeat || !here) return; app.typing()
    app.tell('hand', e.code, e); if (e.code === 'Escape') { app.tell('cancel'); return close(r) }
    const old = codeOf(r.edit), swap = ACTIONS.some(a => a.id !== r.edit && codeOf(a.id) === e.code)
    here = null; const x = assign(r.edit, e.code); said = x.say; app.tell(!x.ok ? 'refused' : old === e.code ? 'same' : swap ? 'swap' : 'change', e.code); if (x.ok) close(r); else { here = r; bar(r) }
  }, true)
  const close = r => { was = r.edit; app.resume(url(r)) }
  function bar(r) { const b = $('.keybar'); if (!b) return; b.hidden = r.tab !== 'controls'; const a = r.edit && action(r.edit), t = b.hidden ? '' : said || (a ? `Press a key for ${a.name}. Esc cancels.` : 'Choose a key to change it.'); if (b.firstChild.textContent !== t) b.firstChild.textContent = t; $('[data-reset]', b).hidden = !!r.edit || standard() }
  function show(r, fresh) { // after the page has put the table there
    here = r.tab === 'controls' ? r : null; if (fresh || !here) said = ''; if (!here) { was = null; app.tell('list'); return bar(r) }
    if (fresh) app.tell('open'); if (!fresh) { const b = $('.sheet .body'), y = b.scrollTop; b.innerHTML = html(r); b.scrollTop = y }
    bar(r); const id = r.edit || was; was = null; if (id) { const e = $(`[data-id=${id}]`); app.mark(e); e.closest('tr').scrollIntoView({ block: 'nearest' }) }
    app.tell(r.edit ? 'wait' : 'list')
  }
  const html = r => `${app.extra()}<table class="keys"><thead><tr><th>Action</th><th>Keyboard</th><th>Gamepad</th><th class="tch">Touch</th></tr></thead><tbody>${ACTIONS.map(a => row(a.name, cap(r, a), PAD[a.id], TOUCH[a.id])).join('')}${FIXED.map(([n, k, g, t]) => row(n, `<kbd>${text(label(k))}</kbd>`, g, t)).join('')}</tbody></table><p class="note">Arrow keys also move, unless you give them another job.</p><p class="note" id="pad">${app.padText()}</p>`
  return {
    html, show, bar: '<div class="keybar" hidden><p role="status"></p><button class="btn small" data-reset data-nav hidden>Reset to standard keys</button></div>',
    esc(r) { if (!r.edit) return false; app.tell('cancel'); close(r); return true },
    click(a, r) { said = ''; if (a.dataset.reset !== undefined) { here = null; reset(); said = 'The standard keys are back.'; app.tell('reset'); was = 'left'; if (r.edit) return close(r); return show(r) } if (a.classList.contains('wait')) { app.tell('cancel'); return close(r) } app.go(a.getAttribute('href'), !!r.edit) },
  }
}
