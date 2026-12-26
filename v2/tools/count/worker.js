// Cloudflare Pages runs this only for /count (_routes.json); every other address is a plain file.
// Takes one event of ui/app/count.js and writes it to Workers Analytics Engine. Only words from the lists below get through. IP address and browser name are not written.
const LISTS = /*LISTS*/{}, EVENTS = ['open', 'fight', 'result', 'halt', 'practice'], HOW = ['ko', 'time', 'gpu', 'version', 'files'], WON = ['you', 'them', 'draw']
const none = (status = 204) => new Response(null, { status, headers: { 'Cache-Control': 'no-store' } })
export default {
  async fetch(q, env) {
    const u = new URL(q.url); if (u.pathname !== '/count') return env.ASSETS.fetch(q)
    if (q.method !== 'POST') return none(405)
    if (q.headers.get('Origin') !== u.origin) return none(403)
    if (+q.headers.get('Content-Length') > 400) return none(413)
    let d; try { const t = await q.text(); if (t.length > 400) return none(413); d = JSON.parse(t) } catch { return none(400) }
    if (!d || !EVENTS.includes(d.event)) return none(400)
    const one = (list, x) => list?.includes(x) ? x : '', phone = /Mobi|Android/i.test(q.headers.get('User-Agent') || '')
    // blob1 event, 2 you, 3 them, 4 arena, 5 level, 6 won, 7 how, 8 country, 9 phone or computer
    env.COUNT?.writeDataPoint({ indexes: [d.event], blobs: [d.event, one(LISTS.fighters, d.you), one(LISTS.fighters, d.them), one(LISTS.arenas, d.arena), one(LISTS.levels, d.level), one(WON, d.won), one(HOW, d.how), q.cf?.country || '', phone ? 'phone' : 'computer'], doubles: [1] })
    return none()
  }
}
