// Counts flashes in a film of 48 x 27 fields (mean relative luminance of each field per picture), as WCAG 2.3.1 defines them.
export const GX = 48, GY = 27
// Turning points of at least .1 with the darker side below .8: each one is half a flash. Same for saturated red.
export function turns(L, Q, U, n) {
  const N = GX * GY, log = [], red = [], lo = new Float32Array(N).fill(9), hi = new Float32Array(N), dir = new Int8Array(N), rlo = new Float32Array(N).fill(1e9), rhi = new Float32Array(N), rdir = new Int8Array(N), sat = new Uint8Array(N)
  for (let t = 0, p = 0; t < n; t++) for (let i = 0; i < N; i++, p++) {
    const v = L[p]; lo[i] = Math.min(lo[i], v); hi[i] = Math.max(hi[i], v)
    if (dir[i] <= 0 && v - lo[i] >= 0.1 && lo[i] < 0.8) { dir[i] = 1; hi[i] = v; log.push(t, i, 1) } else if (dir[i] >= 0 && hi[i] - v >= 0.1 && v < 0.8) { dir[i] = -1; lo[i] = v; log.push(t, i, -1) }
    if (dir[i] > 0) lo[i] = hi[i]; if (dir[i] < 0) hi[i] = lo[i]
    if (!Q) continue; const q = Q[p]; sat[i] |= U[p]; rlo[i] = Math.min(rlo[i], q); rhi[i] = Math.max(rhi[i], q)
    if (rdir[i] <= 0 && q - rlo[i] > 20 && U[p]) { rdir[i] = 1; rhi[i] = q; red.push(t, i, 1) } else if (rdir[i] >= 0 && rhi[i] - q > 20 && sat[i]) { rdir[i] = -1; rlo[i] = q; sat[i] = 0; red.push(t, i, -1) }
    if (rdir[i] > 0) rlo[i] = rhi[i]; if (rdir[i] < 0) rhi[i] = rlo[i]
  }
  return { log, red }
}
// Same moment: a quarter of a window turns the same way within 100 ms, each place after the opposite change less than a second before.
// Between two flashes at least a quarter of the window must have turned back, at whatever pace: without an opposing change there is no
// second flash. back: false is the first form of this count, which had no such condition and counted one wave several times.
export function together(log, n, FPS, a = 0, b = n, { now = FPS / 10, back = true, dx = 4, dy = 3 } = {}) {
  const SEC = FPS, per = Array.from({ length: n + 1 }, () => []), prev = new Map(), w = GX / 3, h = GY / 3, need = w * h / 4; let best = { flashes: 0, t: 0, x: 0, y: 0, s: 0, list: [] }
  for (let i = 0; i < log.length; i += 3) { const [t, c, s] = [log[i], log[i + 1], log[i + 2]], p = prev.get(c); per[t].push([c, s, p !== undefined && t - p <= SEC]); prev.set(c, t) }
  for (const s of [1, -1]) for (let y = 0; y + h <= GY; y += dy) for (let x = 0; x + w <= GX; x += dx) {
    const pool = new Map(), hits = []; let opposite = new Set(), last = -1e9
    for (let t = Math.max(0, a - SEC); t < b; t++) {
      const here = per[t].filter(([c]) => { const cx = c % GX, cy = (c / GX) | 0; return cx >= x && cx < x + w && cy >= y && cy < y + h })
      for (const [c, d] of here) if (d !== s) opposite.add(c)
      for (const [c, d, pair] of here) if (d === s && pair && (!back || t >= last + now || opposite.size >= need)) pool.set(c, t)      // what still turns right after a wave belongs to that wave
      for (const [c, q] of pool) if (q <= t - now) pool.delete(c)
      if (pool.size >= need && (!back || last < 0 || opposite.size >= need)) { hits.push(t); last = t; pool.clear(); opposite = new Set() } while (hits.length && hits[0] <= t - SEC) hits.shift()
      if (t >= a && hits.length > best.flashes) best = { flashes: hits.length, t, x, y, s, list: [...hits] }
    }
  }
  return best
}
// How often does a quarter of a window flash, each place at its own moments of the second?
export function places(log, n, FPS, a = 0, b = n, { dx = 4, dy = 3 } = {}) {
  const SEC = FPS, per = Array.from({ length: n + 1 }, () => []); for (let i = 0; i < log.length; i += 3) per[log[i]].push(log[i + 1])
  const c = new Uint8Array(GX * GY), w = GX / 3, h = GY / 3; let best = { flashes: 0, t: 0, x: 0, y: 0 }
  for (let t = Math.max(0, a - SEC); t < b; t++) {
    for (const i of per[t]) c[i]++; if (t - SEC >= Math.max(0, a - SEC)) for (const i of per[t - SEC]) c[i]--; if (t < a || !per[t].length) continue
    for (let y = 0; y + h <= GY; y += dy) for (let x = 0; x + w <= GX; x += dx) { const v = []; for (let j = 0; j < h; j++) for (let k = 0; k < w; k++) v.push(c[(y + j) * GX + x + k]); v.sort((p, q) => q - p); const m = v[Math.ceil(v.length * .25) - 1] / 2; if (m > best.flashes) best = { flashes: m, t, x, y } }
  }
  return best
}
// For information, to tell light from movement: flashes of a whole patch, the mean of 8 x 5 neighbouring fields (a quarter of a window).
// A lamp or a flash lights the patch as one; an arm that crosses it leaves the mean nearly alone.
export function patches(L, n, FPS, a = 0, b = n) {
  const W = 8, H = 5, best = { flashes: 0, t: 0, x: 0, y: 0, swing: 0 }
  for (let y = 0; y + H <= GY; y += 2) for (let x = 0; x + W <= GX; x += 2) {
    let lo = 9, hi = -9, dir = 0; const at = []
    for (let t = Math.max(0, a - FPS); t < b; t++) {
      let v = 0; for (let j = 0; j < H; j++) for (let k = 0, p = (t * GY + y + j) * GX + x; k < W; k++) v += L[p + k]; v /= W * H; lo = Math.min(lo, v); hi = Math.max(hi, v)
      if (dir <= 0 && v - lo >= .1 && lo < .8) { dir = 1; hi = v; at.push(t) } else if (dir >= 0 && hi - v >= .1 && v < .8) { dir = -1; lo = v; at.push(t) }
      if (dir > 0) lo = hi; if (dir < 0) hi = lo; while (at.length && at[0] <= t - FPS) at.shift(); if (t >= a && at.length / 2 > best.flashes) Object.assign(best, { flashes: at.length / 2, t, x, y })
    }
  }
  return best
}
// For information, light apart from movement: as together(), but in the 100 ms of a flash the places that turn the same way must outnumber
// those that turn the other way by a quarter of the window. A lamp turns a wall one way; a body in front of light and shade turns places both ways at once.
export function lights(log, n, FPS, a = 0, b = n, { now = FPS / 10, dx = 4, dy = 3 } = {}) {
  const SEC = FPS, per = Array.from({ length: n + 1 }, () => []), w = GX / 3, h = GY / 3, need = w * h / 4; let best = { flashes: 0, t: 0, x: 0, y: 0, s: 0, list: [] }
  for (let i = 0; i < log.length; i += 3) per[log[i]].push([log[i + 1], log[i + 2]])
  for (let y = 0; y + h <= GY; y += dy) for (let x = 0; x + w <= GX; x += dx) {
    const from = Math.max(0, a - SEC), sum = []; let net = 0, dir = 0; const turns = []
    for (let t = from; t < b; t++) {
      let d = 0; for (const [c, s] of per[t]) { const cx = c % GX, cy = (c / GX) | 0; if (cx >= x && cx < x + w && cy >= y && cy < y + h) d += s }
      sum.push(d); net += d; if (sum.length > now) net -= sum[sum.length - 1 - now]
      if (Math.abs(net) >= need && Math.sign(net) !== dir) { dir = Math.sign(net); turns.push(t) } while (turns.length && turns[0] <= t - SEC) turns.shift()
      if (t >= a && turns.length / 2 > best.flashes) best = { flashes: turns.length / 2, t, x, y, s: dir, list: [...turns] }
    }
  }
  return best
}
