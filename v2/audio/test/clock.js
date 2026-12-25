// Test double for the engine's Match (v2/engine/src/fight/match.cpp): decides when
// the rules step, keeps the KO freeze and slow motion, and reports each picture.
import { smooth } from '../runtime/core.js'
import { WORDS } from '../runtime/rules.js'
export class Clock {
  constructor(sim, { fighters, difficulty = 1, seed = 1, intro = true, online = false }) {
    this.sim = sim; this.g = new Float32Array(sim.memory.buffer, sim.state(), sim.soft ? WORDS : 75 /* version 1, only mix/tools/v1.js */); this.online = online
    sim.reset(...fighters, online ? -1 : difficulty, seed); this.delay = intro ? 112 : 1; this.freezeKO = 0; this.endBeat = 0; this.over = false; this.steps = 0
  }
  tick(keys, opponent = -1) {                          // -> true when a confirmed step happened
    const { g } = this; if (this.over) return false
    if (g[2]) { if (this.freezeKO > 0) { this.freezeKO--; return false } if (g[13] < 22 && g[0]) { this.endBeat += 0.42; if (this.endBeat < 1) return false; this.endBeat-- } }
    if (this.delay > 1) { this.delay--; return false }
    const before = g[2]; this.sim.step(keys, opponent); this.delay--; this.steps++
    if (g[2] && !before) this.freezeKO = g[0] ? 7 : 0
    if (g[2] && g[13] > 146) this.over = true
    return true
  }
  get frozen() { return this.freezeKO > 0 || (this.g[1] > 0 && !this.g[2]) }
  get slowmo() { const f = this.g[13]; return !this.g[2] || !this.g[0] || f >= 32 ? 1 : 0.42 + 0.58 * smooth(f / 32) }
}
// Plays like a person who mixes everything: approaches, attacks, guards. Deterministic.
export function brawler(rng, side) {
  let hold = 0, keys = 0
  return (g) => {
    if (hold-- > 0) return keys
    const me = 8 + 19 * side, foe = 27 - 19 * side, d = Math.abs(g[me] - g[foe]), fwd = g[me + 2] > 0 ? 2 : 1, back = fwd ^ 3, r = rng()
    if (keys & ~3) { keys = 0; hold = 3 + Math.floor(rng() * 9); return keys }          // let go, or the next press does not count
    if (d > 1.75) { keys = r < 0.08 ? fwd | 4 : r < 0.12 ? 256 : fwd; hold = r < 0.12 ? 2 : 10 } else { const list = [16, 16, 16, 32, 32, 64, 8 | 16, 8 | 32, 8 | fwd | 16, back | 32, back | 16, 128 | 16, 256, 128, 128, back, 4]; keys = list[Math.floor(r * list.length)]; hold = keys === 128 ? 18 : keys === back ? 12 : 2 }
    return keys
  }
}
// [[tick, keys], ...]: keys held from that tick on.
export const scripted = (list = []) => { let i = 0, k = 0; return (g, tick) => { while (i < list.length && list[i][0] <= tick) k = list[i++][1]; return k } }
