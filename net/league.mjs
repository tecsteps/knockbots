import version from './version.mjs'
// One coordinator for the demo. SQLite keeps ratings durable, while rooms
// and authoritative simulations live only as long as their sockets.
const valid = (n, size) => Number.isInteger(n) && n >= 0 && n < size
const send = (p, msg) => {
  if (p.socket.readyState !== 1) return
  try {
    p.socket.send(JSON.stringify(msg))
  } catch {
    /* Close handler removes the seat. */
  }
}
const error = (p, message) => send(p, { type: 'error', message })
const hash = async (code) =>
  Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(code))), (b) =>
    b.toString(16).padStart(2, '0'),
  ).join('')

export class League {
  constructor(storage, combat) {
    this.storage = storage
    this.combat = combat
    this.players = new Set()
    this.viewers = new Set()
    this.waiting = 0
    this.rooms = new Map()
    this.sql = (...args) => Array.from(storage.sql.exec(...args))
    this.sql(
      'CREATE TABLE IF NOT EXISTS players (id INTEGER PRIMARY KEY, token TEXT UNIQUE, name TEXT UNIQUE COLLATE NOCASE, elo INTEGER DEFAULT 1200, played INTEGER DEFAULT 0, wins INTEGER DEFAULT 0)',
    )
    this.sql('CREATE INDEX IF NOT EXISTS ranking ON players(elo DESC, wins DESC, id)')
  }
  // Homepage visitors receive only the count and never occupy a fighter slot.
  watch(socket) {
    if (this.viewers.size >= 500) return socket.close(1013, 'Busy')
    const viewer = { socket }
    this.viewers.add(viewer)
    const remove = () => this.viewers.delete(viewer)
    socket.addEventListener('close', remove)
    socket.addEventListener('error', remove)
    socket.addEventListener('message', () => socket.close(1008, 'Read only'))
    send(viewer, { waiting: this.waiting })
  }
  connect(socket) {
    const p = { socket, since: Date.now(), packets: 0 }
    if (this.players.size >= 100) {
      socket.close(1013, 'Lobby full')
      return
    }
    this.players.add(p)
    const close = () => {
      if (!this.players.delete(p)) return
      const r = p.room
      if(r?.game && r.tick >= 0 && !p.resumed && !r.pausedAt){
        r.pausedAt = Date.now()
        r.dropped = p
        for(const q of r.seats) {
          q.keys=q.tap=0
          if(q!==p) send(q,{type:'hold'})
        }
        r.grace=setTimeout(()=>this.leave(p),8000)
      } else if (r?.pausedAt) this.clear(r)
      else this.leave(p)
    }
    socket.addEventListener('close', close)
    socket.addEventListener('error', close)
    socket.addEventListener('message', (e) => {
      if (!this.players.has(p)) return
      if (Date.now() - p.since >= 1000) {
        p.since = Date.now()
        p.packets = 0
      }
      if (typeof e.data !== 'string' || e.data.length > 512 || ++p.packets > 120) {
        socket.close(1008, 'Input limit')
        close()
        return
      }
      try {
        const msg = JSON.parse(e.data)
        if (!msg || typeof msg !== 'object') return
        if (msg.type === 'hello' && !p.id && !p.busy) {
          if (msg.version !== version) return error(p, 'Game updated. Reload the page to play online.')
          this.login(p, msg)
            .catch(() => error(p, 'Unable to open profile'))
            .finally(() => (p.busy = false))
        } else if (p.id) this.handle(p, msg)
      } catch {
        error(p, 'Invalid request')
      }
    })
  }
  async login(p, { name, code }) {
    p.busy = true
    if (
      !code &&
      (typeof name !== 'string' || !/^[a-zA-Z0-9][a-zA-Z0-9 _-]{1,15}$/.test(name) || name.trim() !== name)
    )
      return error(p, 'Use 2–16 letters, numbers, spaces, dashes or underscores.')
    if (code && (typeof code !== 'string' || !/^[a-f0-9]{32}$/.test(code)))
      return error(p, 'Invalid recovery code')
    const key = code || crypto.randomUUID().replaceAll('-', '')
    const token = await hash(key)
    if (!this.players.has(p)) return
    if (!code) {
      if (this.sql('SELECT id FROM players WHERE name=?', name).length)
        return error(p, 'Name taken. Pick another name or use your recovery code.')
      this.sql('INSERT INTO players (token,name) VALUES (?,?)', token, name)
    }
    const [row] = this.sql('SELECT id,name,elo FROM players WHERE token=?', token)
    if (!row) return error(p, 'Unknown recovery code')
    if ([...this.players].some((q) => q.id === row.id)) return error(p, 'This profile is already online.')
    Object.assign(p, row)
    send(p, { type: 'profile', name: p.name, code: key, elo: p.elo })
    for (const r of this.rooms.values()){
      if (r.dropped?.id !== p.id) continue
      const side=r.seats.indexOf(r.dropped)
      clearTimeout(r.grace)
      r.start += Date.now()-r.pausedAt
      Object.assign(p,{room:r, fighter:r.dropped.fighter, keys:0,tap:0,resumed:true,seq:0})
      r.dropped.room=null
      r.seats[side]=p
      r.pausedAt=r.dropped=null
      // Preserve integer bit fields inside the otherwise floating-point state.
      const snapshot=Array.from(new Uint8Array(r.state.buffer,r.state.byteOffset,r.state.byteLength))
      send(p,{...r.setup,side,snapshot})
      send(r.seats[1-side],{type:'resume'})
      return
    }
    this.list(p)
  }
  list(p) {
    const rooms = []
    for (const [id, r] of this.rooms) {
      if (!r.public || r.game) continue
      const [host] = r.seats
      rooms.push({ id, name: host.name, elo: host.elo, fighter: host.fighter, stage: r.stage })
    }
    const board = (this.board ??= this.sql(
      'SELECT name,elo,played,wins FROM players WHERE played>0 ORDER BY elo DESC,wins DESC,id LIMIT 100',
    ))
    send(p, { type: 'list', rooms, board, elo: p.elo })
  }
  broadcast() {
    let count = 0
    for (const room of this.rooms.values()) if (room.public && !room.game) count++
    if (count !== this.waiting) {
      this.waiting = count
      for (const viewer of this.viewers) send(viewer, { waiting: count })
    }
    for (const p of this.players) if (p.id && !p.room) this.list(p)
  }
  handle(p, msg) {
    if (msg.type === 'leave') return this.leave(p)
    if (p.room) {
      if (msg.type === 'input' && p.room.game && !p.room.pausedAt && valid(msg.keys, 512)) {
        if (valid(msg.seq,1e8)) p.seq=msg.seq
        p.tap |= msg.keys & ~p.keys
        p.keys = msg.keys
      }
      return
    }
    if (!valid(msg.fighter, 10)) return error(p, 'Choose a fighter')
    p.fighter = msg.fighter
    if (msg.type === 'create' && valid(msg.stage, 5)) {
      if (Date.now() < p.nextCreate) return error(p, 'Wait a second before hosting again.')
      p.nextCreate = Date.now() + 1000
      const id = crypto.randomUUID().replaceAll('-', '')
      const room = { id, public: msg.public === true, stage: msg.stage, seats: [p] }
      this.rooms.set(id, room)
      p.room = room
      send(p, { type: 'waiting', id, public: room.public })
      if (room.public) this.broadcast()
    } else if (msg.type === 'join') {
      const r = this.rooms.get(msg.id)
      if (!r || r.game || r.public !== msg.public)
        return error(p, 'Room unavailable. It may have filled or closed.')
      p.room = r
      r.seats.push(p)
      this.start(r)
      this.broadcast()
    }
  }
  leave(p) {
    const r = p.room
    if (!r) return
    if (r.game && r.tick >= 0) return this.finish(r, r.seats[0] === p ? 2 : 1, true)
    this.clear(r)
    for (const q of r.seats) send(q, { type: 'cancelled' })
    this.broadcast()
  }
  clear(r) {
    clearInterval(r.timer)
    clearTimeout(r.grace)
    this.rooms.delete(r.id)
    for (const q of r.seats) q.room = null
  }
  start(r) {
    r.game = new WebAssembly.Instance(this.combat).exports
    r.state = new Float32Array(r.game.memory.buffer, r.game.state(), 75)
    const seed = crypto.getRandomValues(new Uint32Array(1))[0]
    const fighters = r.seats.map((p) => p.fighter)
    const names = r.seats.map((p) => p.name)
    r.game.reset(...fighters, -1, seed)
    r.tick = -112
    r.start = Date.now()
    r.setup = {type:'start',seed,names,fighters,stage:r.stage,public:r.public}
    r.seats.forEach((p, side) => {
      p.seq=0
      p.resumed=false
      p.keys = p.tap = 0
      send(p, { ...r.setup,side })
    })
    r.timer = setInterval(() => this.advance(r), 1000 / 30)
  }
  advance(r) {
    if (!this.rooms.has(r.id) || r.pausedAt) return
    const frames = []
    const stop = Math.min(r.tick + 8, Math.floor((Date.now() - r.start) * 0.06) - 112)
    while (r.tick < stop && !r.state[2]) {
      if (++r.tick < 0) continue
      const pair = r.seats.map((p) => {
        const k = p.keys | p.tap
        p.tap = 0
        return k
      })
      r.game.step(...pair)
      frames.push(...pair)
    }
    if (frames.length) for (const p of r.seats) send(p, { type: 'frames', frames, ack:r.seats.map(q=>q.seq) })
    if (r.state[2]) this.finish(r, r.state[2], false)
  }
  finish(r, winner, forfeit) {
    const [a, b] = r.seats
    const expected = 1 / (1 + 10 ** ((b.elo - a.elo) / 400))
    const delta = r.public ? Math.round(32 * ((winner === 3 ? 0.5 : winner === 1 ? 1 : 0) - expected)) : 0
    if (r.public) this.board = null
    if (r.public)
      this.storage.transactionSync(() => {
        for (const [i, p] of r.seats.entries())
          this.sql(
            'UPDATE players SET elo=elo+?,played=played+1,wins=wins+? WHERE id=?',
            i ? -delta : delta,
            Number(winner === i + 1),
            p.id,
          )
      })
    this.clear(r)
    r.seats.forEach((p, i) => {
      const change = i ? -delta : delta
      p.elo += change
      send(p, { type: 'result', winner, forfeit, elo: p.elo, change })
    })
    this.broadcast()
  }
}
