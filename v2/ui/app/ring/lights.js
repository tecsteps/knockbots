// Lights in fights. Only the arena with the strobe (arena.lights: Overdrive) warns and has two versions, chosen before the first fight there at
// /fight/<you>/<them>/<arena>/lights, later there from Pause or in Settings, Picture (prefs.strobe): soft = no strobe, dimmer lights; full = as made.
// All other arenas start without a question and look as made (the owner's decision). Counted, they reach 7 to 9 flashes a second in the
// hardest moments, our own limit is 3 (engine/test/flash.mjs); mostly moving robots, the light itself stays at 3 or less. Reduce motion, in the system or in the settings, means soft in every arena, with the
// flash limiter of the engine. ?lights=soft|full is for tests, in the strobe arena only: full by link still asks. Soft is no guarantee: never promise more than the texts below.
const system = matchMedia('(prefers-reduced-motion:reduce)')
let now = null, asked = null      // the choice of this visit; what the address asked for
const still = (prefs) => system.matches || prefs.calm
const RISK = 'the flashing, but we cannot rule out a risk.'
export const flash = {
  open(prefs, q, arena) {
    if (!arena.lights) return false
    const l = q.get('lights'); if (l && l !== asked) { asked = l; now = l === 'soft' ? 'soft' : null }
    const chosen = now || prefs.strobe; if (!chosen) return true; if (still(prefs)) return false      // the first time everybody reads it, also with Reduce motion
    return asked === 'full' && !now && prefs.strobe !== 'full'
  },
  level(prefs, arena) { return still(prefs) ? 'soft' : arena?.lights ? now || prefs.strobe || 'soft' : 'normal' },
  choose(prefs, v) { if (v !== 'soft' && still(prefs)) return; now = prefs.strobe = v },
  // the engine: limiter, strobe and camera shake, flash of the effects
  apply(m, prefs, arena) {
    const soft = this.level(prefs, arena) === 'soft', open = !soft; m._kb_lights(open ? 1 : 0); m._kb_fx_options(open ? 1 : .12, 1, 1); m._kb_soft?.(soft && !arena?.lights ? 1 : 0); m._kb_show_dim?.(soft ? 1 : 0)
  },
  show(e, prefs, live) {
    const s = still(prefs), l = now || prefs.strobe; for (const b of e.querySelectorAll('[data-flash]')) { b.disabled = s && b.dataset.flash !== 'soft'; b.toggleAttribute('aria-current', live && b.dataset.flash === (s ? 'soft' : l)) }
    e.querySelector('.more').textContent = (s ? `Reduce motion is on, so the lights stay soft. That lowers ${RISK}` : `Full strobe goes far over our own limit of 3 flashes a second. Soft lights have no strobe. That lowers ${RISK}`) + ' If flashing light affects you, do not play the fights. You can change your choice in Settings, Picture.'; e.querySelector('.back').hidden = live
  },
  settings(prefs) {
    const s = still(prefs), l = s ? 'soft' : now || prefs.strobe
    return `<div class="row wide"><b id="l-f">Lights in Overdrive</b><div class="seg" role="radiogroup" aria-labelledby="l-f">${[['soft', 'Soft'], ['full', 'Full strobe']].map(([v, n]) => `<button role="radio" data-nav data-flash="${v}" aria-checked="${l === v}" ${s && v !== 'soft' ? 'disabled' : ''}>${n}</button>`).join('')}</div><small>${s ? 'Soft while Reduce motion is on. ' : ''}Full strobe goes far over our own limit of 3 flashes a second. Soft has no strobe and lowers ${RISK} Reduce motion softens the lights in every arena.</small></div>`
  },
}
export const warning = (arena, back, other) => !arena.lights ? '' : `<section class="ask" hidden role="dialog" aria-modal="true" aria-labelledby="ask-t" aria-describedby="ask-d"><a class="back" data-nav href="${back}"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M12 3 5 10l7 7"/></svg>Fighters</a>
  <h2 id="ask-t">Strobe lights</h2><p id="ask-d">This arena contains strobe lights and other flashing light. This can cause seizures in people with photosensitive epilepsy.</p>
  <nav><button class="btn" data-nav data-flash="soft">Soft lights</button><button class="btn second" data-nav data-flash="full">Full strobe</button><a class="btn second" data-nav href="${other}">Other arena</a></nav><p class="more"></p></section>`
