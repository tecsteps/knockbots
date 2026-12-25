// Shared by the tests: one engine per call, seeded numbers, a fight between any two sides.
import { readFileSync } from 'node:fs'
import { fairStep, WORDS } from '../step.js'
export const NAMES = ['volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx']
export const LEVELS = ['Easy', 'Normal', 'Hard']
const bytes = readFileSync(process.env.ENGINE || new URL('../../engine/web/gen/fight2.wasm', import.meta.url)), mod = new WebAssembly.Module(bytes)
export function engine() {
  const w = new WebAssembly.Instance(mod).exports, s = w.state()
  // everything the engine remembers: the state and the private numbers of cpu() around it
  return { w, g: new Float32Array(w.memory.buffer, s, WORDS), n: new Int32Array(w.memory.buffer, s, WORDS), all: new Uint8Array(w.memory.buffer, s - 512, 2048) }
}
export const random = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 }
export const pct = (a, b) => (100 * a / Math.max(1, b)).toFixed(0).padStart(3)
