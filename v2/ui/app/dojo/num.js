// Small maths for the training room. Vectors are [x, y, z], quaternions [x, y, z, w]; x right, y up, z towards the camera.
export const D = Math.PI / 180, TAU = Math.PI * 2
export const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x
export const mix = (a, b, k) => a + (b - a) * k
export const smooth = x => { x = clamp(x); return x * x * (3 - 2 * x) }
export const wrap = a => a - TAU * Math.round(a / TAU)
export const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]]
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
export const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k]
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
export const len = a => Math.hypot(a[0], a[1], a[2])
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
export const unit = a => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l] }
export const vmix = (a, b, k) => [mix(a[0], b[0], k), mix(a[1], b[1], k), mix(a[2], b[2], k)]
export const Q0 = [0, 0, 0, 1]
export const qmul = (a, b) => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]]
export const qinv = q => [-q[0], -q[1], -q[2], q[3]]
export const qnorm = q => { const l = Math.hypot(q[0], q[1], q[2], q[3]) || 1; return [q[0] / l, q[1] / l, q[2] / l, q[3] / l] }
export const rot = (q, v) => { const tx = 2 * (q[1] * v[2] - q[2] * v[1]), ty = 2 * (q[2] * v[0] - q[0] * v[2]), tz = 2 * (q[0] * v[1] - q[1] * v[0]); return [v[0] + q[3] * tx + q[1] * tz - q[2] * ty, v[1] + q[3] * ty + q[2] * tx - q[0] * tz, v[2] + q[3] * tz + q[0] * ty - q[1] * tx] }
export const qaxis = (a, t) => { const s = Math.sin(t / 2); return [a[0] * s, a[1] * s, a[2] * s, Math.cos(t / 2)] }
export const slerp = (a, b, k) => { let d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3], s = 1; if (d < 0) { d = -d; s = -1 } let u = 1 - k, v = k * s; if (d < .9995) { const t = Math.acos(d), n = Math.sin(t); u = Math.sin(u * t) / n; v = Math.sin(k * t) / n * s } return qnorm([a[0] * u + b[0] * v, a[1] * u + b[1] * v, a[2] * u + b[2] * v, a[3] * u + b[3] * v]) }
export const between = (a, b) => { const d = dot(a, b); if (d < -.9999) { const x = Math.abs(a[2]) < .8 ? unit(cross(a, [0, 0, 1])) : [1, 0, 0]; return [x[0], x[1], x[2], 0] } const c = cross(a, b); return qnorm([c[0], c[1], c[2], 1 + d]) }
// yaw (left +), pitch (forward +), roll (to its right +) in degrees, for a body that faces +x
export const ypr = (y, p = 0, r = 0) => qmul(qmul(qaxis([0, 1, 0], y * D), qaxis([0, 0, 1], -p * D)), qaxis([1, 0, 0], r * D))
export const yawOf = q => { const f = rot(q, [1, 0, 0]); return Math.atan2(-f[2], f[0]) }
export function rng(seed) { let a = seed >>> 0; const r = () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 }; r.in = (x, y) => x + (y - x) * r(); r.pick = l => l[r() * l.length | 0]; r.chance = p => r() < p; r.mix = l => { l = [...l]; for (let i = l.length - 1; i > 0; i--) { const j = r() * (i + 1) | 0; [l[i], l[j]] = [l[j], l[i]] } return l }; return r }
const hash = (n, s) => { let t = Math.imul(n ^ s * 7919, 0x27d4eb2d); t = Math.imul(t ^ t >>> 15, 0x85ebca6b); return ((t ^ t >>> 13) >>> 0) / 2147483648 - 1 }
export const noise = (t, s = 0) => { const i = Math.floor(t), f = t - i, k = f * f * f * (f * (f * 6 - 15) + 10); return mix(hash(i, s), hash(i + 1, s), k) }
// one number on a spring: lags, overshoots, settles
export class Spring { constructor(x = 0, hz = 3, z = .5) { this.x = x; this.v = 0; this.hz = hz; this.z = z }
  step(to, dt) { const w = TAU * this.hz, n = Math.max(1, Math.ceil(dt * w / .35)), h = dt / n; for (let i = 0; i < n; i++) { this.v += (w * w * (to - this.x) - 2 * this.z * w * this.v) * h; this.x += this.v * h } return this.x } }
