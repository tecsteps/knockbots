// Look-ahead limiter with 4x inter-sample peak detection, plus optional meters.
// This is the only AudioWorklet: a DynamicsCompressorNode can neither hold a
// ceiling nor see peaks between samples. Without worklets mixer.js falls back to one.
const TAPS = 12, PHASES = 3            // three points between samples; the sample itself is the fourth
const fir = (() => {
  const h = new Float32Array(PHASES * TAPS)
  for (let p = 0; p < PHASES; p++) {
    let sum = 0
    for (let i = 0; i < TAPS; i++) {
      const x = i - (TAPS / 2 - 1) - (p + 1) / 4, w = 0.5 + 0.5 * Math.cos((Math.PI * x) / (TAPS / 2))
      sum += h[p * TAPS + i] = (x === 0 ? 1 : Math.sin(Math.PI * x) / (Math.PI * x)) * w
    }
    for (let i = 0; i < TAPS; i++) h[p * TAPS + i] /= sum
  }
  return h
})()
class Limiter extends AudioWorkletProcessor {
  constructor({ processorOptions: o = {} }) {
    super()
    this.ceiling = 10 ** ((o.ceiling ?? -1.3) / 20)
    this.hold = Math.round(sampleRate * (o.lookahead ?? 0.002))       // window of the gain minimum
    this.delay = this.hold - 1 + TAPS / 2                              // the detector reads TAPS / 2 ahead
    this.release = 1 - Math.exp(-1 / (sampleRate * (o.release ?? 0.09)))
    this.size = 1024; this.mask = this.size - 1                       // > delay, power of two
    this.ring = [new Float32Array(this.size), new Float32Array(this.size)]
    this.want = new Float32Array(this.size).fill(1)                    // gain each sample needs
    this.low = new Float32Array(this.size).fill(1)                     // minimum over the window, averaged below
    this.sum = this.hold; this.n = 0; this.env = 1; this.alive = true
    this.every = o.meter ? Math.round((sampleRate * o.meter) / 128) : 0
    this.blocks = 0; this.peak = 0; this.reduced = 1; this.energy = 0
    this.port.onmessage = ({ data }) => { if (data === 'stop') this.alive = false }
  }
  process([input], [output]) {
    const { ring, want, low, mask, hold, delay, ceiling } = this
    const frames = output[0].length, L = input[0], R = input[1] || L, a = ring[0], b = ring[1]
    let n = this.n
    for (let i = 0; i < frames; i++, n++) {
      const at = n & mask
      a[at] = L ? L[i] : 0; b[at] = R ? R[i] : 0
      // Peak around sample n - TAPS / 2, including three points between samples.
      let top = Math.max(Math.abs(a[(n - TAPS / 2) & mask]), Math.abs(b[(n - TAPS / 2) & mask]))
      if (top > ceiling * 0.5 || Math.abs(a[at]) > ceiling * 0.5 || Math.abs(b[at]) > ceiling * 0.5)
        for (let p = 0; p < PHASES; p++) {
          let x = 0, y = 0
          for (let k = 0; k < TAPS; k++) { const h = fir[p * TAPS + k], j = (n - TAPS + 1 + k) & mask; x += h * a[j]; y += h * b[j] }
          x = Math.abs(x); y = Math.abs(y); if (x > top) top = x; if (y > top) top = y
        }
      if (top > this.peak) this.peak = top
      want[at] = top > ceiling ? ceiling / top : 1
      let m = 1
      for (let k = 0; k < hold; k++) { const w = want[(n - k) & mask]; if (w < m) m = w }
      // Instant attack inside the window, exponential release, then a box average as long as the window.
      this.env = m < this.env ? m : this.env + (m - this.env) * this.release
      this.sum += this.env - low[(n - hold) & mask]; low[at] = this.env
      const g = Math.min(1, this.sum / hold), from = (n - delay) & mask
      const l = a[from] * g, r = b[from] * g
      output[0][i] = l; if (output[1]) output[1][i] = r
      if (g < this.reduced) this.reduced = g
      this.energy += l * l + r * r
    }
    this.n = n
    if (n > 1e9) this.n = n & mask
    if ((this.blocks++ & 511) === 0) { let s = 0; for (let k = 0; k < hold; k++) s += low[(n - 1 - k) & mask]; this.sum = s }   // no rounding drift
    if (this.every && this.blocks % this.every === 0) {
      this.port.postMessage({ peak: this.peak, reduction: this.reduced, rms: Math.sqrt(this.energy / (this.every * frames * 2)) })
      this.peak = 0; this.reduced = 1; this.energy = 0
    }
    return this.alive
  }
}
registerProcessor('kb-limiter', Limiter)
