// Counts what is played, anonymously: single events without a name, an ID or a link between them. Nothing is stored in the browser or read from its storage.
// The other end: v2/tools/count/worker.js. Read the numbers with: node v2/tools/stats.mjs
export const counts = (l = location, n = navigator) => l.hostname === 'knockbots.com' && !n.webdriver && !n.globalPrivacyControl && n.doNotTrack !== '1' // only the real site, no test browsers, nobody who objects
export function count(kb, on = counts(), send = b => fetch('/count', { method: 'POST', body: b, keepalive: true, credentials: 'omit', referrerPolicy: 'no-referrer' }).catch(() => {})) {
  if (!on) return
  let cast = null; const tell = (event, more) => send(JSON.stringify({ event, ...more }))
  tell('open')
  kb.listeners.add((n, d) => {
    if (n === 'begin') tell('fight', cast = { you: d.you, them: d.them, arena: d.arena, level: d.level })
    else if (n === 'over' && cast) { tell('result', { ...cast, won: d.won, how: d.how }); cast = null }
    else if (n === 'leave') cast = null
    else if (n === 'halt') tell('halt', { how: d.why })
    else if (n === 'practice') tell('practice', { you: d.you })
  })
}
