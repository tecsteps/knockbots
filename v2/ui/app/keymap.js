// The keys of a fight: the one place that knows which key does what, and what it is called on this keyboard.
// Kept as KeyboardEvent.code (the place of a key) in the settings, shown with the letter printed there. Event on window: kb-keys.
export const ACTIONS = [
  { id: 'left', bit: 1, name: 'Left', key: 'KeyA' }, { id: 'right', bit: 2, name: 'Right', key: 'KeyD' }, { id: 'jump', bit: 4, name: 'Jump', key: 'KeyW' }, { id: 'duck', bit: 8, name: 'Duck', key: 'KeyS' },
  { id: 'jab', bit: 16, name: 'Jab', key: 'KeyJ' }, { id: 'kick', bit: 32, name: 'Kick', key: 'KeyK' }, { id: 'throw', bit: 64, name: 'Throw', key: 'KeyL' }, { id: 'guard', bit: 128, name: 'Guard', key: 'Space' }, { id: 'signature', bit: 256, name: 'Special', key: 'KeyI' }]
// the letters that data.js and dojo/list.js write a move with; they stand for actions, whatever key does them
export const BIT = { A: 1, D: 2, W: 4, S: 8, J: 16, K: 32, L: 64, Space: 128, I: 256 }
const ARROWS = { ArrowLeft: 1, ArrowRight: 2, ArrowUp: 4, ArrowDown: 8 } // second keys to move with, unless they have another job
const TAKEN = { KeyP: 'freezes the picture', KeyM: 'mutes the sound', KeyF: 'is for full screen', Backquote: 'shows the frame rate', Enter: 'confirms in the menus', NumpadEnter: 'confirms in the menus', Backspace: 'goes back in the menus', Tab: 'moves through the menus', Escape: 'is for pause' }
const ALSO = { KeyQ: 'opens the arenas', KeyE: 'opens the arenas', KeyD: 'changes the difficulty', KeyB: 'changes whether robots break apart' } // on the choice page, where nobody fights
const FREE = /^(Key[A-Z]|Digit\d|Numpad(\d|Add|Subtract|Multiply|Divide|Decimal|Equal|Comma)|Arrow(Left|Right|Up|Down)|Space|Shift(Left|Right)|Minus|Equal|Bracket(Left|Right)|Backslash|Semicolon|Quote|Comma|Period|Slash|Intl(Backslash|Ro|Yen)|Home|End|Page(Up|Down)|Insert|Delete)$/
const US = { Minus: '-', Equal: '=', BracketLeft: '[', BracketRight: ']', Backslash: '\\', Semicolon: ';', Quote: "'", Comma: ',', Period: '.', Slash: '/', Backquote: '`', IntlBackslash: '<', IntlRo: '\\', IntlYen: '¥' }
const NAMED = { ArrowLeft: '←', ArrowRight: '→', ArrowUp: '↑', ArrowDown: '↓', ShiftLeft: 'Shift', ShiftRight: 'R Shift', PageUp: 'PgUp', PageDown: 'PgDn', Insert: 'Ins', Delete: 'Del', Escape: 'Esc', NumpadEnter: 'Enter', NumpadAdd: 'Num +', NumpadSubtract: 'Num -', NumpadMultiply: 'Num *', NumpadDivide: 'Num /', NumpadDecimal: 'Num .', NumpadEqual: 'Num =', NumpadComma: 'Num ,', ControlLeft: 'Ctrl', ControlRight: 'Ctrl', AltLeft: 'Alt', AltRight: 'Alt', MetaLeft: 'Cmd', MetaRight: 'Cmd', OSLeft: 'Win', OSRight: 'Win' }
const SPOKEN = { ArrowLeft: 'Left arrow', ArrowRight: 'Right arrow', ArrowUp: 'Up arrow', ArrowDown: 'Down arrow' }
const cap = s => { const u = s.toUpperCase(); return u.length === s.length ? u : s }, safe = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')

let prefs = {}, save = () => {}, map = {}, codes = {}, layout = null
export const label = code => NAMED[code] || (layout?.get(code) || prefs.keyNames?.[code] ? cap(layout?.get(code) || prefs.keyNames[code]) : US[code] || code.replace(/^(Key|Digit)/, '').replace(/^Numpad/, 'Num '))
export const spoken = code => SPOKEN[code] || label(code)
export const action = id => ACTIONS.find(a => a.id === id)
export const codeOf = id => map[id]
export const bitOf = code => codes[code] || 0
export const nameOf = bit => label(map[ACTIONS.find(a => a.bit === bit).id])
export const kbd = bit => `<kbd>${safe(nameOf(bit))}</kbd>`
export const text = safe
// 'S+J' as key caps; a fighter who faces left has forward and back the other way round
export const caps = (keys, left) => keys.split('+').map(k => kbd(left && BIT[k] < 3 ? 3 - BIT[k] : BIT[k])).join('<u>+</u>')
export const standard = () => ACTIONS.every(a => map[a.id] === a.key)

function build() { codes = { ...ARROWS }; for (const a of ACTIONS) codes[map[a.id]] = a.bit }
const tell = () => dispatchEvent(new Event('kb-keys'))
function keep() { build(); const own = Object.fromEntries(ACTIONS.filter(a => map[a.id] !== a.key).map(a => [a.id, map[a.id]])); if (Object.keys(own).length) prefs.keys = own; else delete prefs.keys; save(); tell() }
export const reset = () => { map = Object.fromEntries(ACTIONS.map(a => [a.id, a.key])); keep() }
// Gives an action a key. { ok, say }: what happened, or why not, in one line
export function assign(id, code) {
  const a = action(id), n = label(code)
  if (TAKEN[code]) return { ok: false, say: `${n} ${TAKEN[code]}. Press another key.` }
  if (!FREE.test(code)) return { ok: false, say: `${/^F\d+$/.test(code) || NAMED[code] ? n + ' belongs to the browser' : 'This key cannot be used'}. Press another key.` }
  const old = map[id], other = ACTIONS.find(x => x !== a && map[x.id] === code); if (old === code) return { ok: true, say: `${a.name} stays ${n}.` }
  map[id] = code; if (other) map[other.id] = old
  const was = !other && ARROWS[code] && ARROWS[code] !== a.bit ? ' and no longer moves you' : ''; keep()
  return { ok: true, say: `${a.name} is now ${n}${other ? `, ${other.name} is now ${label(old)}` : was}.${ALSO[code] ? ` On the choice page ${n} still ${ALSO[code]}.` : ''}` }
}
export function init(p, write) {
  prefs = p; save = write; const own = p.keys && typeof p.keys === 'object' ? p.keys : {}
  map = Object.fromEntries(ACTIONS.map(a => [a.id, FREE.test(own[a.id]) && !TAKEN[own[a.id]] ? own[a.id] : a.key])); if (new Set(Object.values(map)).size < ACTIONS.length) map = Object.fromEntries(ACTIONS.map(a => [a.id, a.key])) // two actions on one key: somebody else wrote that
  if (!p.keyNames || typeof p.keyNames !== 'object') delete p.keyNames; build(); read(); addEventListener('focus', read)
  // Browsers that do not tell the layout: a key says its letter the first time it is pressed
  addEventListener('keydown', e => { if (layout || e.shiftKey || e.altKey || e.ctrlKey || e.metaKey || !US[e.code] && !/^(Key|Digit)/.test(e.code) || e.key?.length !== 1 || cap(e.key) === label(e.code)) return; prefs.keyNames = { ...prefs.keyNames, [e.code]: e.key }; save(); tell() }, true)
}
const read = () => navigator.keyboard?.getLayoutMap?.().then(m => { const was = ACTIONS.map(a => nameOf(a.bit)).join(); layout = m.size ? m : null; if (was !== ACTIONS.map(a => nameOf(a.bit)).join()) tell() }).catch(() => {})
