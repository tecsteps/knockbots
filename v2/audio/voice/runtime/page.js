// Joins the voice and the page, so that main.js needs one line:
//   import('./voice/page.js').then(m => m.connect({ home, prefs, opponent: () => last.p2 })).catch(e => console.warn('Volt has no voice today', e))
// There is one set of sound settings, the page's own: kb.volume('voice') says how loud, 0 = muted, "kb-volume" that it has changed. Here only what nobody else needs: subtitles (prefs.subs) and the memory of the jokes.
import { createVoice } from './index.js'
export async function connect({ home, prefs, opponent, kb = window.kb, base = new URL('.', import.meta.url).href }) {
  const settings = () => { const volume = kb.volume('voice'); return { on: volume > 0, volume, subtitles: !!prefs.subs } }; let voice
  voice = await createVoice({ base, clock: () => home.time, body: s => home.voice(s), opponent, bar: () => home.l?.bar, settings: settings(), power: () => home.power?.state })
  kb.voice = voice; home.speaking = () => voice.speaking; home.mouth = () => voice.frame(); kb.listeners.add(voice.event); addEventListener('kb-volume', () => voice.use(settings()))
  if (home.room) { voice.event('room', { name: home.room }); if (document.querySelector('.keys')) voice.event('keysOpen') } // the page was quicker
  document.addEventListener('click', e => { const f = e.target.closest('[data-forget]'); if (f) { voice.forget(); f.textContent = 'Forgotten' } })
  return voice
}
