// Neutral measuring signals for the runtime tests: noise bursts and bands with
// known onsets. They are NOT game sounds and never ship. Every clip a test
// definition names is generated, so the folder holds no binary files.
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { random } from '../runtime/core.js'
const RATE = 48000, [content, out] = process.argv.slice(2)
// centre Hz, decay s, length s, silence in front s
const KIND = { hit_steel: [2400, 0.05, 0.5], hit_ceramic: [5200, 0.02, 0.25], thud: [140, 0.07, 0.45], ring: [1700, 0.4, 1.4], scrape: [3200, 0.12, 0.5], debris: [4300, 0.05, 0.5, 0.04], step_rubber: [420, 0.03, 0.2], step_steel: [1500, 0.04, 0.3], latch: [2800, 0.008, 0.08], fault: [3600, 0.03, 0.3], air: [900, 0, 0.32], servo: [700, 0, 0.6], loop_idle: [180, 0, 3], loop_legs: [500, 0, 2.5], loop_air: [350, 0, 6], sweep: [0, 0, 3], music_a: [300, 0, 4.3], music_b: [1200, 0, 4.3] }
const ids = new Set(); for (const f of readdirSync(content, { recursive: true })) if (String(f).endsWith('.json')) for (const [, id] of readFileSync(join(content, String(f)), 'utf8').matchAll(/"(neutral\/\w+?)"/g)) ids.add(id)
for (const id of ids) {
  const [, kind, no] = /neutral\/(\w+?)_?(\d*)$/.exec(id), [f0, decay, length, lead = 0] = KIND[kind] ?? KIND[kind + '_']; const n = Math.round(length * RATE), rng = random([...id].reduce((h, c) => h * 31 + c.charCodeAt(0), 7)), x = new Float32Array(n), from = Math.round(lead * RATE)
  const f = (f0 || 1) * (1 + 0.06 * (Number(no) - 2 || 0)), q = decay ? 3 : 2; let b1 = 0, b2 = 0
  for (let i = from; i < n; i++) {
    const t = (i - from) / RATE, w = (2 * Math.PI * Math.min(9000, f0 ? f : 200 * 14 ** (t / length))) / RATE, a = Math.sin(w) / (2 * q), v = (rng() * 2 - 1) * a          // band-pass, state variable form
    const y = (v - (-2 * Math.cos(w)) * b1 - (1 - a) * b2) / (1 + a); b2 = b1; b1 = y
    const edge = kind === 'air' || kind === 'servo' ? Math.sin((Math.PI * t) / length) ** 2 : decay ? Math.exp(-t / decay) : 1
    x[i] = y * edge
  }
  if (decay) { const k = Math.min(48, n - from); for (let i = 0; i < k; i++) x[from + i] += (rng() * 2 - 1) * 1.2 * (1 - i / k) }      // sharp first millisecond: the onset is sample `from`
  let top = 0; for (const v of x) top = Math.max(top, Math.abs(v))
  const b = Buffer.alloc(44 + n * 2); b.write('RIFF', 0); b.writeUInt32LE(36 + n * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(RATE, 24); b.writeUInt32LE(RATE * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 2, 40)
  for (let i = 0; i < n; i++) b.writeInt16LE(Math.round((x[i] / top) * 0.7 * 32767), 44 + i * 2)
  const file = join(out, id + '.wav'); mkdirSync(dirname(file), { recursive: true }); writeFileSync(file, b)
}
console.log(ids.size + ' neutral clips')
