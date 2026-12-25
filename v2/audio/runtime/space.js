// Where a sound sits on screen. The listener is the camera: pan follows the
// picture, and zooming in counts as coming closer, because the fight camera
// always stands 7 m away and changes its lens instead.
import { clamp, curve, dB, smooth } from './core.js'
const REF = Math.tan((28.6 / 2) * (Math.PI / 180))       // lens at fight start, CONTRACT.md section 1

export class Space {
  constructor(def = {}) { this.def = { distance: 7, rolloff: 0.5, lowpass: [[8, 20000], [16, 11000], [40, 3500]], pan: 0.7, ...def }; this.mono = false; this.set({ eye: [0, 2.2, 7], target: [0, 1.23, 0], fovy: 2 * Math.atan(REF) }, 16 / 9) }
  set({ eye, target, fovy }, aspect) {
    const f = target.map((v, i) => v - eye[i]), n = Math.hypot(...f) || 1; this.f = f.map((v) => v / n)
    const r = Math.hypot(this.f[0], this.f[2]) || 1; this.r = [-this.f[2] / r, 0, this.f[0] / r]      // forward x up
    this.eye = eye; this.tan = Math.tan(fovy / 2); this.aspect = aspect
  }
  // -> pan -1..1, gain in dB, cutoff in Hz for a world position
  at(x, y = 1, z = 0) {
    const d = [x - this.eye[0], y - this.eye[1], z - this.eye[2]], side = d[0] * this.r[0] + d[2] * this.r[2], depth = d[0] * this.f[0] + d[1] * this.f[1] + d[2] * this.f[2]
    const far = Math.max(0.5, Math.hypot(...d)) * (this.tan / REF), wide = Math.max(1, this.aspect) * this.tan * Math.max(1, depth)
    return { pan: this.mono ? 0 : clamp(side / wide, -1, 1) * this.def.pan, db: clamp(dB(this.def.distance / far) * this.def.rolloff, -40, 4), cutoff: curve(this.def.lowpass, far) }
  }
}

// The gameplay part of v1's camera, for the bench and until the engine reports its own.
export function framing(state, aspect = 16 / 9) {
  const [ax, ay, bx, by] = [state[8], state[9], state[27], state[28]], h = Math.max(ay, by)
  const scale = Math.min(3.95, (14 * aspect) / (Math.abs(ax - bx) + 2.26), 3.92 - 1.04 * h), y = 1.23 + 0.44 * h - (aspect < 1 ? 1.95 / scale : 0), x = (ax + bx) / 2
  return { eye: [x, y + 7 * Math.max((0.49 - y) / 7, 0.15), 7], target: [x, y, 0], fovy: 2 * Math.atan(1 / scale) }
}
export const introBlend = (delay) => smooth((delay - 22) / 31)
