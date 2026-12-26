// The connection to the server of online play (v2/net). One socket for everything, opened only when somebody wants to play online. The page listens to changed(what).
import { Match } from './match.js'
const LOCAL = /^(127\.0\.0\.1|localhost|\[::1\])$/
export class Online {
  constructor({ store, changed, module, version }) { Object.assign(this, { store, changed, module, version }); this.state = 'off'; this.code = store.get('guest')?.code || null; this.rooms = []; this.board = []; this.rooms_ = new Map(); this.waitingCount = 0; addEventListener('online', () => this.state === 'lost' && this.connect()); document.addEventListener('visibilitychange', () => { if (!document.hidden && this.state === 'lost' && this.wanted) this.connect() }) }
  get host() { return window.arenaHost || (LOCAL.test(location.hostname) ? location.host : null) }
  url(ws) { const h = this.host, plain = LOCAL.test(h.replace(/:\d+$/, '')); return (ws ? plain ? 'ws://' : 'wss://' : plain ? 'http://' : 'https://') + h }
  // how many wait for an opponent, for the start page: one plain question, no socket
  async count() { if (!this.host || !this.hosted) return null; try { const r = await fetch(this.url() + '/api/waiting', { credentials: 'omit', referrerPolicy: 'no-referrer', signal: AbortSignal.timeout(6000) }), n = (await r.json()).waiting; return this.waitingCount = Number.isInteger(n) && n >= 0 ? n : 0 } catch { return null } }
  get hosted() { return !!window.arenaHost }

  /* ---------- the socket ---------- */
  connect(who) { // who: { name } a new profile, { code } an old one; without it the one of this browser
    clearTimeout(this.retry); who ??= this.who || this.code && { code: this.code }; this.who = who; if (!who) { this.state = 'off'; return this.changed('state') } this.wanted = true; this.problem = null; this.drop(); this.state = 'connecting'; this.changed('state')
    if (!this.hosted) { this.state = 'lost'; this.problem = { code: 'server', message: 'The server for online play cannot be reached. Everything else in the game works without it.' }; return this.changed('state') }
    const s = this.ws = new WebSocket(this.url(true) + '/api/league'); let open = false; this.heard = performance.now(); this.slow = setTimeout(() => { if (this.ws === s && this.state === 'connecting') { this.closed(s, open, 0) } }, 8000)
    s.onopen = async () => { open = true; this.heard = performance.now(); const version = await this.version(); if (this.ws === s) this.send({ type: 'hello', version, ...who }) }
    s.onmessage = e => { if (this.ws !== s) return; this.heard = performance.now(); if (e.data !== 'pong') this.receive(JSON.parse(e.data)) }
    s.onclose = e => this.closed(s, open, e.code)
    clearInterval(this.beat); this.beat = setInterval(() => { // a connection can die without a word
      const quiet = performance.now() - this.heard, m = this.playing; if (m?.on && !m.held && !document.hidden && quiet > 4000 || quiet > 40000) return this.closed(s, open, 0); if (this.ws === s && s.readyState === 1 && ++this.beats % 20 === 0) s.send('ping') }, 1000); this.beats = 0
  }
  drop() { const s = this.ws; this.ws = null; clearInterval(this.beat); clearTimeout(this.slow); if (s) { s.onclose = s.onmessage = null; try { s.close() } catch {} } }
  closed(s, open, code) {
    if (this.ws !== s) return; this.drop(); if (this.state === 'elsewhere') return; const m = this.playing; this.state = 'lost'; if (this.problem?.code !== 'old') this.problem = code === 1013 ? { code: 'full', message: 'The lobby is full. Try again in a moment.' } : open ? { code: 'lost', message: 'The connection was lost.' } : { code: 'server', message: 'The server for online play cannot be reached. Everything else in the game works without it.' }
    if (m) { m.on = false; m.held = true; m.gone ??= performance.now(); if (performance.now() - m.gone < 20000) { this.retry = setTimeout(() => this.connect(), 300 + 900 * Math.random()); return this.changed('cut') } this.finishLost(m) }
    else if (this.problem.code === 'lost' || this.problem.code === 'full') this.retry = setTimeout(() => { if (this.wanted && !document.hidden) this.connect() }, 1500 + 3000 * Math.random())
    this.changed('state')
  }
  finishLost(m) { this.match = null; m.lost = true; this.notice = 'The connection was gone for too long. The fight has ended without you.'; this.changed('over', m) }
  get playing() { const m = this.match; return m && !m.result && !m.lost ? m : null }
  send(m) { if (this.ws?.readyState === 1) this.ws.send(JSON.stringify(m)) }
  // leaves the pages of online play: nobody needs the connection any more
  rest() { if (this.playing) return; this.wanted = false; this.who = null; clearTimeout(this.retry); this.match = null; this.room = null; this.notice = null; this.problem = null; this.drop(); this.state = 'off' }

  /* ---------- what the server says ---------- */
  receive(m) {
    switch (m.type) {
      case 'profile': this.me = { name: m.name, elo: m.elo }; this.code = m.code; this.who = null; this.stored = this.save(); this.state = 'in'; this.problem = null; clearTimeout(this.slow); this.changed('state'); break
      case 'list': { this.rooms = m.rooms; this.board = m.board; this.me.elo = m.elo; this.here = m.online; const p = this.playing; if (p) { p.lost = true; this.match = null; this.notice = 'You were away for too long. The fight has ended without you.'; this.changed('over', p) } this.changed('list'); break }
      case 'error': if (this.state !== 'in') { this.who = null; this.state = m.code === 'old' ? 'lost' : 'off'; clearTimeout(this.slow); if (m.code === 'unknown' || m.code === 'code') { if (this.code && !this.asking) this.forget() } } this.problem = m; this.changed('error'); break
      case 'elsewhere': { const p = this.playing; this.state = 'elsewhere'; this.problem = { code: 'elsewhere', message: 'Online play is open in another window with this profile.' }; this.match = null; this.drop(); if (p) { p.lost = true; this.changed('over', p) } this.changed('state'); break }
      case 'waiting': this.room = m; this.changed('waiting'); break
      case 'room': this.rooms_.set(m.id, m.room); this.changed('room'); break
      case 'cancelled': { const p = this.match; this.room = null; this.match = null; if (m.why !== 'left' || p) this.notice = { left: 'The other player has left before the fight began. Nothing was counted.', gone: 'The other player has lost the connection. Nothing was counted.', slow: 'The fight did not load in time. Nothing was counted.', both: 'Both players lost the connection. Nothing was counted.' }[m.why]; if (p?.quit) this.notice = null; if (p) p.lost = true; this.changed('over', p); break }
      case 'start': {
        const was = this.playing; this.room = null; this.notice = null; if (was?.id === m.id && m.snapshot) { was.restore(m); was.gone = null; this.changed('restored', was); break }
        if (was?.id === m.id) { was.gone = null; was.held = false; if (was.loaded) this.send({ type: 'ready' }); this.changed('restored', was); break }
        this.match = new Match(this.module(), m, (keys, seq) => this.send({ type: 'input', keys, seq })); this.changed('start', this.match); break }
      case 'go': { const p = this.playing; if (!p) break; p.on = true; p.held = false; p.away = false; p.last = -1; this.changed('go', p); break }
      case 'frames': this.playing?.push(m); break
      case 'hold': { const p = this.playing; if (p) { p.held = p.away = true; this.changed('hold', p) } break }
      case 'back': { const p = this.playing; if (p) { p.away = false; this.changed('hold', p) } break }
      case 'result': { const p = this.match; if (!p || p.id !== m.id) break; p.result = m; this.me.elo = m.elo; this.changed('result', p); break }
      case 'again': { const p = this.match; if (p) { p.again = m.by; this.changed('again', p) } break }
      case 'deleted': this.forget(); this.notice = 'Your profile is deleted.'; this.changed('state'); break
    }
  }
  save() { this.store.set('guest', { code: this.code }); return this.store.get('guest')?.code === this.code } // false: the browser keeps nothing, the player has to note the code
  forget() { this.code = null; this.me = null; this.store.set('guest', null); this.wanted = false; clearTimeout(this.retry); this.drop(); this.state = 'off'; this.rooms = []; this.room = null }
  ready(m) { m.loaded = true; this.send({ type: 'ready' }) }
}
