// Online play of version 2: profiles, open fights, and the fights themselves. The server alone steps the rules (engine/web/gen/fight2.wasm), 30 ticks a second;
// both browsers replay the key pairs that it sends and get exactly its state. Nobody can win by changing his page.
// A lobby costs nothing while nobody does anything: all that has to outlive the sleep of the object lies in SQLite (names, ratings) or on the sockets (socket.keep).
// Only a running fight lives in memory, and it keeps the object awake by itself.
// socket: { send(text), close(code, reason), keep(object), kept } - worker.mjs and the tests wrap their own kind.
import version from './version.mjs'
export const WORDS = 87, RATE = 30, INTRO = 112 // the picture engine counts 112 ticks before the first blow (engine/src/fight/match.cpp)
export const GRACE = 15000 /* a slow phone needs that for a reload */, LOAD = 60000, HELLO = 15000, PLAYERS = 100, STAGES = 7, DROPS = 4
const NAME = /^[a-zA-Z0-9][a-zA-Z0-9 _-]{1,15}$/, ID = /^[a-f0-9]{32}$/
const whole = (n, size) => Number.isInteger(n) && n >= 0 && n < size, fresh = () => crypto.randomUUID().replaceAll('-', '')
const hash = async code => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(code)))].map(b => b.toString(16).padStart(2, '0')).join('')
// one number for a whole state: both browsers and the server compare it at the end of a fight (the same function: ui/app/net/match.js)
export const sum = bytes => { let h = 0x811c9dc5; for (const b of bytes) h = Math.imul(h ^ b, 0x01000193); return (h >>> 0).toString(16).padStart(8, '0') }
const send = (p, m) => { try { p.socket.send(JSON.stringify(m)) } catch { /* closing: its own event follows */ } }
const error = (p, code, message) => send(p, { type: 'error', code, message })

export class League {
  constructor({ sql, transaction, combat, sockets = [], now = Date.now }) {
    Object.assign(this, { transaction, combat, now }); this.sql = (q, ...a) => [...sql(q, ...a)]; this.players = new Map(); this.rooms = new Map()
    this.sql('CREATE TABLE IF NOT EXISTS players (id INTEGER PRIMARY KEY, token TEXT UNIQUE, name TEXT UNIQUE COLLATE NOCASE, elo INTEGER DEFAULT 1200, played INTEGER DEFAULT 0, wins INTEGER DEFAULT 0)'); this.sql('CREATE INDEX IF NOT EXISTS ranking ON players(elo DESC, wins DESC, id)')
    for (const s of sockets) { const k = s.kept || {}, p = this.seat(s); Object.assign(p, k.me, { last: k.last }); if (k.room) this.rooms.set(k.room.id, p.room = { ...k.room, seats: [p] }) } // awake again
  }
  seat(socket) { const p = { socket, since: 0, packets: 0, keys: 0, tap: 0, seq: 0 }; this.players.set(socket, p); return p }
  keep(p) { p.socket.keep({ me: p.id ? { id: p.id, name: p.name, elo: p.elo } : undefined, last: p.last, room: p.room && !p.room.game ? { id: p.room.id, public: p.room.public, stage: p.room.stage, fighter: p.room.fighter } : undefined }) }
  get waiting() { let n = 0; for (const r of this.rooms.values()) if (r.public && !r.game) n++; return n }

  /* ---------- sockets ---------- */
  connect(socket) {
    if (this.players.size >= PLAYERS) return socket.close(1013, 'Lobby full')
    const p = this.seat(socket); p.hello = setTimeout(() => { if (!p.id) this.end(p, 1008, 'No profile') }, HELLO)
  }
  end(p, code, why) { p.socket.close(code, why); this.closed(p.socket) }
  closed(socket) { const p = this.players.get(socket); if (!p) return; this.players.delete(socket); clearTimeout(p.hello); this.over(p); this.dropped(p) }
  message(socket, data) {
    const p = this.players.get(socket), t = this.now(); if (!p) return
    if (t - p.since >= 1000) { p.since = t; p.packets = 0 } if (typeof data !== 'string' || data.length > 512 || ++p.packets > 120) return this.end(p, 1008, 'Input limit')
    let m; try { m = JSON.parse(data) } catch { return error(p, 'invalid', 'Invalid request') } if (!m || typeof m !== 'object' || Array.isArray(m)) return
    if (p.id) return this.handle(p, m); if (m.type !== 'hello' || p.busy) return
    if (m.version !== version) return error(p, 'old', 'The game was updated. Reload the page to play online.')
    p.busy = true; return this.login(p, m).catch(() => error(p, 'profile', 'The profile could not be opened. Try again.')).finally(() => { p.busy = false })
  }

  /* ---------- profiles ---------- */
  async login(p, { name, code }) {
    if (code ? typeof code !== 'string' || !ID.test(code) : typeof name !== 'string' || !NAME.test(name) || name.trim() !== name) return code ? error(p, 'code', 'This is not a recovery code. It has 32 letters and numbers.') : error(p, 'name', 'Use 2 to 16 letters, numbers, spaces, dashes or underscores.')
    const key = code || fresh(), token = await hash(key); if (!this.players.has(p.socket)) return
    if (!code) { if (this.sql('SELECT id FROM players WHERE name=?', name).length) return error(p, 'taken', 'This name is taken. Choose another one, or use your recovery code.'); this.sql('INSERT INTO players (token,name) VALUES (?,?)', token, name) }
    const [row] = this.sql('SELECT id,name,elo FROM players WHERE token=?', token); if (!row) return error(p, 'unknown', 'Nobody has this recovery code.')
    // The newest page counts. The older one may be a connection that died without a word, and then nobody could come back into his fight
    for (const q of [...this.players.values()]) if (q !== p && q.id === row.id) { send(q, { type: 'elsewhere' }); this.end(q, 4001, 'Opened elsewhere') }
    clearTimeout(p.hello); p.id = row.id; p.name = row.name; p.elo = row.elo; this.keep(p); send(p, { type: 'profile', name: p.name, code: key, elo: p.elo })
    for (const r of this.rooms.values()) { const side = r.game ? r.seats.findIndex(q => q.gone && q.id === p.id) : -1; if (side >= 0) return this.returned(r, side, p) }
    this.list(p)
  }
  list(p) {
    const rooms = []; for (const r of this.rooms.values()) if (r.public && !r.game && rooms.length < 50) rooms.push({ id: r.id, name: r.seats[0].name, elo: r.seats[0].elo, fighter: r.fighter, stage: r.stage })
    this.board ??= this.sql('SELECT name,elo,played,wins FROM players WHERE played>0 ORDER BY elo DESC,wins DESC,id LIMIT 100'); send(p, { type: 'list', rooms, board: this.board, elo: p.elo, online: this.players.size })
  }
  broadcast() { for (const p of this.players.values()) if (p.id && !p.room) this.list(p) }

  /* ---------- lobby ---------- */
  handle(p, m) {
    if (m.type === 'leave') return this.leave(p); const r = p.room
    if (r) {
      if (!r.game) return; if (m.type === 'ready') return this.ready(r, p)
      if (m.type === 'input' && !r.held && whole(m.keys, 512)) { if (whole(m.seq, 1e8) && m.seq > p.seq) p.seq = m.seq; p.tap |= m.keys & ~p.keys; p.keys = m.keys } return }
    if (m.type === 'list') return this.list(p); if (m.type === 'rematch') return this.rematch(p); if (m.type === 'done') return this.over(p)
    if (m.type === 'delete') { this.over(p); this.sql('DELETE FROM players WHERE id=?', p.id); this.board = null; send(p, { type: 'deleted' }); this.end(p, 1000, 'Deleted'); return this.broadcast() }
    if (m.type === 'peek') { const o = this.rooms.get(m.id); return send(p, { type: 'room', id: String(m.id).slice(0, 32), room: o && !o.game ? { name: o.seats[0].name, elo: o.seats[0].elo, fighter: o.fighter, stage: o.stage, public: o.public } : null }) }
    if (m.type === 'create') {
      if (!whole(m.fighter, 10) || !whole(m.stage, STAGES)) return error(p, 'invalid', 'Choose a robot and an arena.'); if (this.now() < p.next) return error(p, 'wait', 'Wait a second, then try again.'); p.next = this.now() + 1000
      const id = ID.test(m.id) && !this.rooms.has(m.id) ? m.id : fresh(); this.over(p) // the same number again after a reload: the invitation that was sent stays good
      this.rooms.set(id, p.room = { id, public: m.public === true, stage: m.stage, fighter: m.fighter, seats: [p] }); this.keep(p); send(p, { type: 'waiting', id, public: p.room.public, fighter: m.fighter, stage: m.stage }); if (p.room.public) this.broadcast()
    } else if (m.type === 'join') {
      if (!whole(m.fighter, 10)) return error(p, 'invalid', 'Choose a robot.'); const o = this.rooms.get(m.id); if (!o || o.game || o.seats[0].id === p.id) return error(p, 'room', 'This fight is no longer open. Somebody else was faster, or it was closed.')
      this.over(p); p.room = o; o.seats.push(p); this.begin(o, [o.fighter, m.fighter]) }
  }
  // the pair of the last fight, as long as both stay with its result
  over(p) { const l = p.last; if (!l) return; p.last = null; if (this.players.has(p.socket)) this.keep(p); const q = this.other(l, p); if (q) send(q, { type: 'again', by: 'gone' }) }
  other(l, p) { for (const q of this.players.values()) if (q !== p && q.last?.id === l.id) return q }
  rematch(p) {
    const l = p.last, q = l && this.other(l, p); if (!q || q.room) return send(p, { type: 'again', by: 'gone' }); l.want = true; this.keep(p); if (!q.last.want) return send(q, { type: 'again', by: 'foe' })
    const r = { id: fresh(), public: l.public, stage: l.stage, fighter: q.last.fighter, seats: [q, p] }, who = [q.last.fighter, l.fighter]; p.last = q.last = null; p.room = q.room = r; this.rooms.set(r.id, r); this.begin(r, who) // the sides change
  }

  /* ---------- fights ---------- */
  begin(r, fighters) {
    r.game = new WebAssembly.Instance(this.combat).exports; r.state = new Float32Array(r.game.memory.buffer, r.game.state(), WORDS); r.bytes = new Uint8Array(r.game.memory.buffer, r.game.state(), WORDS * 4)
    const seed = crypto.getRandomValues(new Uint32Array(1))[0]; r.game.reset(...fighters, -1, seed); Object.assign(r, { tick: 0, started: false, held: 0, isReady: [false, false], drops: [0, 0], late: [], grace: [] })
    r.setup = { type: 'start', id: r.id, seed, names: r.seats.map(p => p.name), elos: r.seats.map(p => p.elo), fighters, stage: r.stage, public: r.public }
    r.seats.forEach((p, side) => { p.keys = p.tap = p.seq = 0; this.keep(p); this.loads(r, side) }); r.seats.forEach((p, side) => send(p, { ...r.setup, side })); this.broadcast()
  }
  loads(r, side) { r.isReady[side] = false; clearTimeout(r.late[side]); r.late[side] = setTimeout(() => this.leave(r.seats[side], 'slow'), LOAD) } // whoever never gets his picture must not keep the other one waiting
  ready(r, p) {
    const side = r.seats.indexOf(p); if (r.isReady[side]) return; r.isReady[side] = true; clearTimeout(r.late[side]); if (!r.isReady.every(Boolean)) return
    if (!r.started) { r.started = true; r.start = this.now() } else r.start += this.now() - r.held // the clock stood still
    r.held = 0; for (const q of r.seats) { q.keys = q.tap = 0; send(q, { type: 'go' }) } this.clock(r)
  }
  due(r) { return Math.floor((this.now() - r.start) * RATE / 1000) - INTRO }
  clock(r) { clearTimeout(r.timer); r.timer = setTimeout(() => { this.advance(r); if (this.rooms.has(r.id) && !r.held) this.clock(r) }, Math.max(1, Math.min(1000, r.start + (r.tick + 1 + INTRO) * 1000 / RATE - this.now() + 1))) }
  advance(r) {
    if (!this.rooms.has(r.id) || r.held) return; const keys = [], stop = Math.min(r.tick + 8, this.due(r))
    while (r.tick < stop && !r.state[2]) { r.tick++; const pair = r.seats.map(p => { const k = p.keys | p.tap; p.tap = 0; return k }); r.game.step(...pair); keys.push(...pair) }
    if (keys.length) r.seats.forEach(p => send(p, { type: 'frames', keys, ack: p.seq })); if (r.state[2]) this.finish(r, r.state[2], false)
  }
  // A connection broke. A room that waits is closed; a fight stands still for a moment
  dropped(p) {
    const r = p.room; if (!r) return; if (!r.game) { this.clear(r); return this.broadcast() }
    const side = r.seats.indexOf(p), foe = r.seats[1 - side]; p.gone = true; clearTimeout(r.late[side]); r.isReady[side] = false
    if (++r.drops[side] > DROPS) return this.leave(p, 'gone')
    if (r.started && !r.held) { r.held = this.now(); clearTimeout(r.timer); r.isReady[1 - side] = !foe.gone /* who stayed has his picture already */ } if (!foe.gone) send(foe, { type: 'hold', seconds: GRACE / 1000 })
    r.grace[side] = setTimeout(() => { if (r.seats[1 - side].gone) return this.cancel(r, 'both'); this.leave(p, 'gone') }, GRACE)
  }
  returned(r, side, p) {
    clearTimeout(r.grace[side]); r.seats[side].room = null; r.seats[side] = p; Object.assign(p, { room: r, keys: 0, tap: 0, seq: 0 }); this.loads(r, side)
    send(p, { ...r.setup, side, ...(r.started && { snapshot: [...r.bytes], tick: r.tick }) }); const foe = r.seats[1 - side]; if (foe.gone) send(p, { type: 'hold', seconds: GRACE / 1000 }); else send(foe, { type: 'back' })
  }
  leave(p, why = 'left') {
    const r = p.room; if (!r) return; if (!r.game) { this.clear(r); send(p, { type: 'cancelled', why }); return this.broadcast() }
    if (r.started && r.tick > 0) return this.finish(r, r.seats[0] === p ? 2 : 1, true, why); this.cancel(r, why) // before the first blow nothing is counted
  }
  cancel(r, why) { this.clear(r); for (const q of r.seats) send(q, { type: 'cancelled', why }); this.broadcast() }
  clear(r) { clearTimeout(r.timer); for (const t of [...(r.late || []), ...(r.grace || [])]) clearTimeout(t); this.rooms.delete(r.id); for (const q of r.seats) { q.room = null; if (this.players.has(q.socket)) this.keep(q) } }
  finish(r, winner, forfeit, why) {
    const [a, b] = r.seats, expected = 1 / (1 + 10 ** ((b.elo - a.elo) / 400)), delta = r.public ? Math.round(32 * ((winner === 3 ? .5 : winner === 1 ? 1 : 0) - expected)) : 0
    if (r.public) { this.board = null; this.transaction(() => r.seats.forEach((p, i) => this.sql('UPDATE players SET elo=elo+?,played=played+1,wins=wins+? WHERE id=?', i ? -delta : delta, Number(winner === i + 1), p.id))) }
    const end = sum(r.bytes); r.seats.forEach((p, i) => { p.elo += i ? -delta : delta; if (!forfeit) p.last = { id: r.id, public: r.public, stage: r.stage, fighter: r.setup.fighters[i] } }); this.clear(r)
    r.seats.forEach((p, i) => send(p, { type: 'result', id: r.id, winner, forfeit, why, elo: p.elo, change: i ? -delta : delta, tick: r.tick, sum: end })); if (!forfeit) for (const p of r.seats) if (!this.players.has(p.socket)) this.over(p)
    this.broadcast()
  }
}
