import version from '../net/version.mjs'
import { createHash } from 'node:crypto'
import { strict as assert } from 'node:assert'
import { DatabaseSync } from 'node:sqlite'
import { readFileSync } from 'node:fs'
import { League } from '../net/league.mjs'
const combat = new WebAssembly.Module(readFileSync(new URL('../fight.wasm', import.meta.url)))
assert.equal(
  createHash('sha256')
    .update(readFileSync(new URL('../fight.wasm', import.meta.url)))
    .digest('hex')
    .slice(0, 16),
  version,
)
const db = new DatabaseSync(':memory:')
const storage = {
  sql: { exec: (q, ...args) => db.prepare(q).all(...args) },
  transactionSync(fn) {
    db.exec('BEGIN')
    try {
      fn()
      db.exec('COMMIT')
    } catch (e) {
      db.exec('ROLLBACK')
      throw e
    }
  },
}
let league = new League(storage, combat)
class Client extends EventTarget {
  readyState = 1
  messages = []
  send(data) {
    this.messages.push(JSON.parse(data))
  }
  post(type, data = {}) {
    this.dispatchEvent(new MessageEvent('message', { data: JSON.stringify({ type, ...data }) }))
  }
  close() {
    this.readyState = 3
    this.dispatchEvent(new Event('close'))
  }
  last(type) {
    return this.messages.findLast((m) => m.type === type)
  }
  async login(data) {
    league.connect(this)
    this.post('hello', { version, ...data })
    for (let i = 0; i < 100 && !this.messages.length; i++) await new Promise((r) => setTimeout(r, 1))
    return this
  }
}
const viewer = new Client()
league.watch(viewer)
assert.deepEqual(viewer.messages, [{ waiting: 0 }])
const a = await new Client().login({ name: 'Red' })
const b = await new Client().login({ name: 'Blue' })
const c = await new Client().login({ name: 'Green' })
const code = a.last('profile').code
assert.match(code, /^[a-f0-9]{32}$/)
assert.equal(db.prepare('select count(*) as n from players where token=?').get(code).n, 0)
assert.match((await new Client().login({ code })).last('error').message, /already online/)
assert.match((await new Client().login({ name: 'red' })).last('error').message, /taken/)
function match(ranked) {
  Array.from(league.players).find((p) => p.socket === a).nextCreate = 0
  a.post('create', { public: ranked, stage: 3, fighter: 0 })
  assert.deepEqual(viewer.messages.at(-1), { waiting: Number(ranked) })
  const id = a.last('waiting').id
  assert.equal(b.last('list').rooms.length, ranked ? 1 : 0)
  assert(!JSON.stringify(b.messages).includes(code))
  b.post('join', { id, fighter: 1, public: !ranked })
  assert.equal(league.rooms.get(id).seats.length, 1)
  b.post('join', { id, fighter: 1, public: ranked })
  assert.deepEqual(viewer.messages.at(-1), { waiting: 0 })
  assert.equal(c.last('list').rooms.length, 0)
  c.post('join', { id, fighter: 2, public: ranked })
  assert.match(c.last('error').message, /unavailable/)
  assert.equal(b.last('start').side, 1)
  assert.equal(a.last('start').side, 0)
  return league.rooms.get(id)
}
function run(ranked) {
  const r = match(ranked)
  const offset = a.messages.length
  const other = b.messages.length
  b.post('result', { winner: 2 })
  b.post('input', { keys: -1 })
  assert.equal(r.seats[1].keys, 0)
  r.start -= 100000
  for (let i = 0; i < 650 && league.rooms.has(r.id); i++) {
    // Alternate approach and kick. Drive time directly, without sleeping through a minute.
    league.handle(r.seats[0], { type: 'input', keys: 2 | (i % 5 === 0 ? 32 : 0) })
    league.advance(r)
  }
  assert.equal(a.last('result').winner, 1)
  assert.equal(a.last('result').change, ranked ? 16 : 0)
  const frames = a.messages.slice(offset).filter((m) => m.type === 'frames')
  assert.deepEqual(
    frames,
    b.messages.slice(other).filter((m) => m.type === 'frames'),
  )
  const replay = new WebAssembly.Instance(combat).exports
  const m = a.last('start')
  replay.reset(...m.fighters, -1, m.seed)
  for (const { frames: batch } of frames)
    for (let i = 0; i < batch.length; i += 2) replay.step(batch[i], batch[i + 1])
  assert.deepEqual(new Float32Array(replay.memory.buffer, replay.state(), 75), r.state)
}
run(false)
assert.deepEqual(c.last('list').board, [])
run(true)
assert.equal(c.last('list').board[0].elo, 1216)
match(true)
b.post('leave')
assert.equal(a.last('list').board[0].played, 1)
const r = match(true)
r.start -= 3000
while (r.tick < 0) league.advance(r)
a.close()
assert.ok(b.last('hold'))
const pausedTick=r.tick
league.advance(r)
assert.equal(r.tick,pausedTick)
const resumed=await new Client().login({code})
assert.deepEqual(resumed.last('start').snapshot,Array.from(new Uint8Array(r.state.buffer,r.state.byteOffset,300)))
assert.ok(b.last('resume'))
assert.equal(r.seats[0].id,1)
resumed.close()
assert.equal(b.last('result').forfeit, true)
assert.equal(b.last('result').winner, 2)
assert.equal(league.rooms.size, 0)
assert.equal(
  c.last('list').board.reduce((sum, v) => sum + v.elo, 0),
  2400,
)
league = new League(storage, combat)
const recovered = await new Client().login({ code })
assert.equal(recovered.last('profile').name, 'Red')
assert.equal(recovered.last('profile').elo, 1199)
assert.equal(recovered.last('list').board[0].played, 2)
console.log('Guest recovery, room isolation, full WASM replay, scoring, forfeits and persistence passed')
