// The computer opponent of v2. Use it instead of w.step(keys, -1):
//
//   import { Opponent } from '/ai/opponent.js'
//   const foe = new Opponent(w, { level: 1, seed })      // after w.reset(p, c, level, seed); level -1 is Training
//                                                        // whole: true = the mode in which nothing comes off (step.js, hold)
//   foe.step(keys)                                       // once per engine tick, also during hit stop
//   foe.tell      // { name, left, of } while a habit shows, else null: picture and sound of the habit, see tells.js
//   foe.mood      // 'calm' | 'ahead' | 'behind' | 'hurt'
//   foe.fidget    // 0..1: Ronin's thumb, the needle on Brass's gauge
import { Mind } from './mind.js'
import { ROBOTS } from './robots.js'
import { fairStep, hold, WORDS } from './step.js'
export class Opponent {
  constructor(w, { level, seed = 1, whole = false }) {
    const s = w.state(); this.w = w; this.level = level; this.whole = whole; this.g = new Float32Array(w.memory.buffer, s, WORDS); this.n = new Int32Array(w.memory.buffer, s, WORDS)
    const id = this.g[38]; this.mind = new Mind(ROBOTS[id], id, level, seed)
  }
  step(keys) { const k = this.keys = this.mind.think(this.g, this.n); fairStep(this.w, this.g, this.n, keys, k, this.level); if (this.whole) hold(this.g) }
  get tell() { return this.mind.tell }
  get mood() { const m = this.mind; return m.hurt ? 'hurt' : m.ahead ? 'ahead' : m.behind ? 'behind' : 'calm' }
  get fidget() { return this.mind.fidget }
}
