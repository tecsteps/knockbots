// When the sound may start. Browsers keep a page silent until its visitor has pressed something, unless they allow this site to sound. So:
//   it is tried at once, and where it is allowed everything sounds without a press. Otherwise Volt sleeps, and the very first press anywhere wakes him and the sound together.
//   kb.sound      'unknown' (the first moment) | 'blocked' | 'runs' | 'muted' (the visitor's own choice)      "kb-sound"  event of the window for every change, detail = the state
//   kb.awake      undefined at first, then false, or true as soon as the browser lets us sound, on every page, until the game is closed            "kb-awake"  once, at that moment: whoever has an AudioContext of his own starts it then (voice, practice, fights)
//   "kb-wake"     the first press that counts, sent inside that press: for who must know before the clock of the sound runs
//   ctx           the context of the home page; the others make their own
const kb = window.kb
export const ctx = new AudioContext({ latencyHint: 'interactive' })
const loud = () => ['music', 'effects', 'voice'].some(k => kb.volume(k) > 0), resume = () => { if (ctx.state !== 'running' && !document.hidden) ctx.resume().catch(() => {}) }
let asked = false, late = false; kb.sound = 'unknown'; kb.awake = undefined
function state() { const s = !loud() ? 'muted' : kb.awake ? 'runs' : late ? 'blocked' : 'unknown'; if (s === kb.sound) return; kb.sound = s; dispatchEvent(new CustomEvent('kb-sound', { detail: s })) }
function runs() { if (ctx.state !== 'running' || kb.awake) return; kb.awake = true; dispatchEvent(new Event('kb-awake')); state() }
// which presses count differs: a mouse button when it goes down, a finger when it lifts, most keys. Trying with the wrong one does no harm
function press() { resume(); if (!asked && !kb.awake && navigator.userActivation?.hasBeenActive !== false) { asked = true; dispatchEvent(new Event('kb-wake')) } }
for (const n of ['pointerdown', 'mousedown', 'pointerup', 'touchend', 'click', 'keydown']) addEventListener(n, press, { capture: true, passive: true })
ctx.addEventListener('statechange', runs); addEventListener('kb-volume', state)
document.addEventListener('visibilitychange', () => { if (document.hidden) { if (kb.awake) ctx.suspend() } else resume() })
resume(); runs(); state(); setTimeout(() => { late = true; kb.awake ??= false; state() }, 400)
