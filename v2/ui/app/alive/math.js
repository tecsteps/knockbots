// Small maths for the living home screen. Plain arrays, no engine types: vectors [x, y, z], quaternions [x, y, z, w].
// Space as in the contract: x right, y up, z towards the camera. A robot at rest faces +x, its left is -z.
export const D = Math.PI / 180, TAU = Math.PI * 2
export const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x
export const mix = (a, b, k) => a + (b - a) * k
export const smooth = x => { x = clamp(x); return x * x * (3 - 2 * x) }
export const smoother = x => { x = clamp(x); return x * x * x * (x * (x * 6 - 15) + 10) }
export const soft = (x, lim) => lim * Math.tanh(x / lim)                       // a joint limit that is felt before it is hit
export const wrap = a => a - TAU * Math.round(a / TAU)
export const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
export const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k], mad = (a, b, k) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k]
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], len = a => Math.hypot(a[0], a[1], a[2])
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
export const unit = a => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l] }
export const vmix = (a, b, k) => a.map((x, i) => x + (b[i] - x) * k)
export const perp = (v, y) => mad(v, y, -dot(v, y))
export const Q0 = [0, 0, 0, 1]
export const qmul = (a, b) => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]]
export const qinv = q => [-q[0], -q[1], -q[2], q[3]]
export const qnorm = q => { const l = Math.hypot(q[0], q[1], q[2], q[3]) || 1; return [q[0] / l, q[1] / l, q[2] / l, q[3] / l] }
export const rot = (q, v) => { const x = q[0], y = q[1], z = q[2], w = q[3], a = 2 * (y * v[2] - z * v[1]), b = 2 * (z * v[0] - x * v[2]), c = 2 * (x * v[1] - y * v[0]); return [v[0] + w * a + y * c - z * b, v[1] + w * b + z * a - x * c, v[2] + w * c + x * b - y * a] }
export const qaxis = (a, r) => { const s = Math.sin(r / 2); return [a[0] * s, a[1] * s, a[2] * s, Math.cos(r / 2)] }
export const qvec = v => { const l = len(v); return l < 1e-7 ? [v[0] / 2, v[1] / 2, v[2] / 2, 1] : qaxis([v[0] / l, v[1] / l, v[2] / l], l) } // rotation vector, radians
export const qlog = q => { const s = q[3] < 0 ? -1 : 1, l = Math.hypot(q[0], q[1], q[2]); if (l < 1e-7) return [0, 0, 0]; const a = 2 * Math.atan2(l, q[3] * s) * s / l; return [q[0] * a, q[1] * a, q[2] * a] }
export const slerp = (a, b, k) => { if (k <= 0) return a; if (k >= 1) return b; let d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3], s = 1; if (d < 0) { d = -d; s = -1 } let u, v; if (d > .9995) { u = 1 - k; v = k * s } else { const t = Math.acos(d), n = Math.sin(t); u = Math.sin((1 - k) * t) / n; v = Math.sin(k * t) / n * s } return qnorm([a[0] * u + b[0] * v, a[1] * u + b[1] * v, a[2] * u + b[2] * v, a[3] * u + b[3] * v]) }
export const between = (a, b) => { const d = dot(a, b); if (d < -.99999) { const x = Math.abs(a[0]) < .8 ? unit(cross(a, [1, 0, 0])) : unit(cross(a, [0, 1, 0])); return [x[0], x[1], x[2], 0] } const c = cross(a, b); return qnorm([c[0], c[1], c[2], 1 + d]) }
export function basis(y, z) { // rotation whose y axis is y and whose z axis leans to z
  y = unit(y); const x = unit(cross(y, z)); z = cross(x, y)
  const m = x[0], n = y[1], o = z[2], t = m + n + o; let q
  if (t > 0) { const s = Math.sqrt(t + 1) * 2; q = [(y[2] - z[1]) / s, (z[0] - x[2]) / s, (x[1] - y[0]) / s, s / 4] }
  else if (m > n && m > o) { const s = Math.sqrt(1 + m - n - o) * 2; q = [s / 4, (y[0] + x[1]) / s, (z[0] + x[2]) / s, (y[2] - z[1]) / s] }
  else if (n > o) { const s = Math.sqrt(1 + n - m - o) * 2; q = [(y[0] + x[1]) / s, s / 4, (z[1] + y[2]) / s, (z[0] - x[2]) / s] }
  else { const s = Math.sqrt(1 + o - m - n) * 2; q = [(z[0] + x[2]) / s, (z[1] + y[2]) / s, s / 4, (x[1] - y[0]) / s] }
  return qnorm(q)
}
// yaw (left +), pitch (forward +), roll (to its right +) in degrees, for a body that faces +x
export const ypr = (y, p = 0, r = 0) => qmul(qmul(qaxis([0, 1, 0], y * D), qaxis([0, 0, 1], -p * D)), qaxis([1, 0, 0], r * D))
export const yawOf = q => { const f = rot(q, [1, 0, 0]); return Math.atan2(-f[2], f[0]) }

// Seeded random numbers, and slow noise that never repeats
export function rng(seed) { let a = seed >>> 0; const r = () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 }; r.in = (a, b) => a + (b - a) * r(); r.pick = l => l[r() * l.length | 0]; return r }
const hash = (n, s) => { let t = Math.imul(n ^ s * 7919, 0x27d4eb2d); t = Math.imul(t ^ t >>> 15, 0x85ebca6b); return ((t ^ t >>> 13) >>> 0) / 2147483648 - 1 }
export const noise = (t, s = 0) => { const i = Math.floor(t), f = t - i, k = f * f * f * (f * (f * 6 - 15) + 10); return mix(hash(i, s), hash(i + 1, s), k) }

// Second-order follower: lags, overshoots and settles like a driven mass. hz = tempo, z = damping (1 = no overshoot)
export class Spring {
  constructor(x, hz = 3, z = .7) { this.x = [...x]; this.v = x.map(() => 0); this.hz = hz; this.z = z }
  set(x) { this.x = [...x]; this.v.fill(0) }
  step(goal, dt, hz = this.hz, z = this.z) { const w = TAU * hz, n = Math.max(1, Math.ceil(dt * w / .35)), h = dt / n; for (let i = 0; i < this.x.length; i++) { let x = this.x[i], v = this.v[i]; const g = goal[i]; for (let k = 0; k < n; k++) { v += (w * w * (g - x) - 2 * z * w * v) * h; x += v * h } this.x[i] = x; this.v[i] = v } return this.x }
}
