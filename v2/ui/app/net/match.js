// One fight online, without the page: replays the key pairs of the server in the rules (fight2.wasm), so its state is the server's, bit by bit.
// The page always sees itself on the left: view() turns the state round for the second player. Nothing but the picture is turned, the rules run as on the server.
import { WORDS } from '../rules.js'
export const RATE = 30, AHEAD = 6 // ticks a second; the own robot is shown at most this many ticks ahead of the server
export const sum = b => { let h = 0x811c9dc5; for (const x of b) h = Math.imul(h ^ x, 0x01000193); return (h >>> 0).toString(16).padStart(8, '0') } // as in v2/net/league.mjs
export const flip = k => k & ~3 | (k & 1) << 1 | (k & 2) >> 1 // left and right change places
// where every word of the state lies when the sides change (engine/rules/CONTRACT.md), and which are directions
const FROM = [...Array(WORDS).keys()], NEG = [4, 8, 10, 15, 27, 29, 34, 49, 50, 51, 52, 78, 84], BITS = [20, 21, 39, 40, 80, 86]
const swap = (a, b, n) => { for (let i = 0; i < n; i++) { FROM[a + i] = b + i; FROM[b + i] = a + i } }
swap(8, 27, 19); swap(47, 48, 1); swap(53, 54, 1); swap(55, 58, 3); swap(61, 62, 1); swap(63, 64, 1); swap(65, 66, 1); swap(67, 68, 1); swap(69, 72, 3); swap(75, 81, 6)
export function turned(from, to) { // two Float32Arrays; whole numbers are copied as they are, bit by bit
  const a = new Int32Array(from.buffer, from.byteOffset, WORDS), b = new Int32Array(to.buffer, to.byteOffset, WORDS); for (let i = 0; i < WORDS; i++) b[i] = a[FROM[i]]
  for (const i of NEG) to[i] = 0 - to[i]; for (const i of BITS) b[i] = flip(b[i]); if (to[2] === 1 || to[2] === 2) to[2] = 3 - to[2]; if (to[3]) to[7] = 1 - to[7]
}
const rules = module => { const w = new WebAssembly.Instance(module).exports, s = w.state(); return { w, g: new Float32Array(w.memory.buffer, s, WORDS), bytes: new Uint8Array(w.memory.buffer, s, WORDS * 4) } }
const HIT = [11, 12, 13, 14, 30] // hit, thrown, knocked out, winner, tripped: the server decides

export class Match {
  // setup: the server's "start": id, seed, names, elos, fighters, stage, public, side. send(keys, seq)
  constructor(module, setup, send, now = () => performance.now()) {
    Object.assign(this, setup); this.setup = setup; this.now = now; this.real = rules(module); this.shadow = rules(module); this.send = send; this.me = this.side; this.foe = 1 - this.side
    this.real.w.reset(...this.fighters, -1, this.seed); this.shadow.w.reset(...this.fighters, -1, this.seed); this.ahead = new Float32Array(WORDS); this.guess = new Float32Array(WORDS); this.on = false; this.held = false; this.result = null; this.tick = 0
    this.stats = { stalls: 0, steps: 0, fixes: [], delays: [], jumps: 0 }; this.clear(); if (setup.snapshot) this.restore(setup)
  }
  clear() { this.frames = []; this.sent = []; this.seq = 0; this.last = -1; this.remote = 0; this.log = Array(AHEAD).fill(0); this.lag = 2; this.waits = []; this.room = 18; this.guesses = new Map() }
  restore({ snapshot, tick }) { this.clear(); this.real.bytes.set(snapshot); this.tick = tick; this.resumed = true } // back in a running fight
  get g() { return this.real.g } get sum() { return sum(this.real.bytes) }
  view(to) { if (this.side) turned(this.real.g, to); else to.set(this.real.g) }

  /* keys: as the page has them, so left is left on the screen */
  input(keys) {
    if (!this.on || this.held || this.result || this.g[2]) return; const k = this.side ? flip(keys) : keys; if (k === this.last) return
    this.last = k; this.send(k, ++this.seq); this.sent.push({ seq: this.seq, at: this.now() }); if (this.sent.length > 64) this.sent.shift()
  }
  push({ keys, ack }) { const at = this.now(); for (let i = 0; i < keys.length; i += 2) this.frames.push({ a: keys[i], b: keys[i + 1], ack: i + 2 >= keys.length ? ack : 0, at }) }
  get ready() { return this.g[2] ? Infinity : this.frames.length }
  // one tick; own: what the player holds now. false: the server's keys are not here yet
  step(own = 0) {
    const f = this.frames.shift(); if (!f) { if (!this.g[2]) { this.stats.stalls++; return false } this.real.w.step(0, 0); return true } // after the last blow the robots only fall and cheer
    const now = this.now(); this.waits.push(now - f.at); this.room = Math.max(18, this.room - .03); if (this.waits.length > 60) this.waits.shift()
    while (this.sent.length && this.sent[0].seq <= f.ack) { const d = now - this.sent.shift().at; this.lag += (Math.min(30, d * RATE / 1000) - this.lag) * .2; this.stats.delays.push(d) }
    this.real.w.step(f.a, f.b); this.remote = this.side ? f.a : f.b; this.tick++; this.stats.steps++; if (this.g[2]) this.end = this.sum; this.log.push(this.side ? flip(own) : own); if (this.log.length > AHEAD) this.log.shift()
    const was = this.guesses.get(this.tick), b = 8 + 19 * this.side; if (was) { this.guesses.delete(this.tick); if (!HIT.includes(this.g[b + 4]) && !this.g[2]) this.stats.fixes.push(Math.abs(was.x - this.g[b])) } return true
  }
  // The own robot as he will stand when the keys that are pressed now have come back from the server. Only his pose: blows, sparks and sounds wait for the server.
  // Fills this.ahead with the state to draw, or returns false when nothing may be guessed.
  predict() {
    const n = Math.min(AHEAD, Math.round(this.lag)), g = this.g, b = 8 + 19 * this.side, foe = 8 + 19 * this.foe; if (!n || !this.on || this.held || g[2] || HIT.includes(g[b + 4])) return false
    const s = this.shadow; s.bytes.set(this.real.bytes); for (const k of this.log.slice(-n)) this.side ? s.w.step(this.remote, k) : s.w.step(k, this.remote)
    this.guesses.set(this.tick + n, { x: s.g[b] }); if (this.guesses.size > 40) this.guesses.delete(this.guesses.keys().next().value)
    if (s.g[2] || s.g[b + 3] !== g[b + 3] || HIT.includes(s.g[b + 4]) || s.g[foe + 4] === 12 || g[foe + 4] === 12) return false
    this.view(this.ahead); const from = this.side ? (turned(s.g, this.guess), this.guess) : s.g; new Int32Array(this.ahead.buffer).set(new Int32Array(from.buffer, from.byteOffset + 32, 19), 8); new Int32Array(this.ahead.buffer).set(new Int32Array(from.buffer, from.byteOffset + 300, 6), 75); return true
  }
  // how fast the clock of the page should run, so that a frame waits about 20 ms for its turn. Every time the picture had to stand they wait longer (room), and slowly less again
  get rate() { if (this.g[2] || this.waits.length < 8) return 1; const late = Math.min(...this.waits) - this.room; return 1 + Math.max(-.04, Math.min(late > 250 ? .7 : .25, late * .0015)) }
}
