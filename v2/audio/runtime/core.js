// Small helpers without Web Audio, shared by the runtime, the tools and the tests.
export const RATE = 48000                    // Opus is always 48 kHz; the context is asked for the same rate
// Seconds per engine tick. The game runs at half speed: 30 ticks per second (kGameSpeed in engine/src/fight/match.h).
export const SPEED = 0.5
export const TICK = 1 / (60 * SPEED)
export const clamp = (x, lo = 0, hi = 1) => (x < lo ? lo : x > hi ? hi : x)
export const lerp = (a, b, t) => a + (b - a) * t
export const smooth = (x) => { x = clamp(x); return x * x * (3 - 2 * x) }
export const gain = (db) => (db <= -96 ? 0 : 10 ** (db / 20))
export const dB = (g) => (g <= 1.6e-5 ? -96 : 20 * Math.log10(g))
export const ratio = (semitones) => 2 ** (semitones / 12)

// Seeded so that the test bench renders the same take twice.
export function random(seed) {
  let s = seed >>> 0
  const next = () => {
    s = (s + 0x6d2b79f5) >>> 0
    let t = Math.imul(s ^ (s >>> 15), 1 | s)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
  next.range = (r) => (r ? r[0] + (r[1] - r[0]) * next() : 0)
  return next
}

// Plays every take once in random order; the first of a new round is never the last of the old one.
export class Bag {
  constructor(items, rng) { this.items = items; this.rng = rng; this.left = []; this.last = undefined }
  next() {
    if (this.items.length < 2) return this.items[0]
    if (!this.left.length) {
      this.left = [...this.items]
      for (let i = this.left.length - 1; i > 0; i--) { const j = Math.floor(this.rng() * (i + 1)); [this.left[i], this.left[j]] = [this.left[j], this.left[i]] }
      const end = this.left.length - 1
      if (this.left[end] === this.last) [this.left[0], this.left[end]] = [this.left[end], this.left[0]]
    }
    return (this.last = this.left.pop())
  }
}

// Piecewise linear, held flat outside its ends. curve = [[in, out], ...] sorted by in.
export function curve(points, x) {
  if (x <= points[0][0]) return points[0][1]
  for (let i = 1; i < points.length; i++) {
    const [a, u] = points[i - 1], [b, v] = points[i]
    if (x <= b) return b === a ? v : u + ((v - u) * (x - a)) / (b - a)
  }
  return points[points.length - 1][1]
}

// by: { "param": "energy", "curve": [...] } or a list of them; results add up.
// Cutoffs combine to the strictest one instead.
export function modulate(by, read, cutoff = 0) {
  if (!by) return cutoff === -1 ? Infinity : 0
  let sum = 0, low = Infinity, high = 0
  for (const m of Array.isArray(by) ? by : [by]) { const v = curve(m.curve, read(m.param)); sum += v; if (v < low) low = v; if (v > high) high = v }
  return cutoff === -1 ? low : cutoff === 1 ? high : sum
}

// "hit.signature.volt" -> itself, then "hit.signature", then "hit".
export function* fallbacks(name) {
  for (let n = name; n; n = n.slice(0, Math.max(0, n.lastIndexOf('.')))) yield n
}
