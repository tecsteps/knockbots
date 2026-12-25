// Getting from one place to another. One rhythm of steps for every gait: the feet are planted, the root glides between them, the bit on top gives the body its swing.
import { D, clamp, mix, smooth, rot, ypr, wrap } from './math.js'
import { FIST, LOOSE, CLAW, OPEN } from './body.js'

const L3 = (g, a, b) => g > 0 ? a : b
const GAIT = {
  // the heavy walk of a machine that has made up its mind
  heavy: { stride: .44, beat: .60, hard: .95, lift: .105, heel: 1.2, wide: .165,
    keys(t, b, g, f, last, w, back) { return [{ t: t + b * .42, hip: [.01, -g * .055 + w * .08, -.045], pel: [g * -5 * f, 5 + w * 6, -g * 3.4], chest: [g * 7 * f + w * 10, 9 + (back ? -8 : 0) + w * 8, g * 4 + w * 9], hL: ['c', .13 - g * .10 * f + w * .1, .45 + Math.abs(w) * .1, -.49 + Math.abs(w) * .25], hR: ['c', .13 + g * .10 * f - w * .1, .45 + Math.abs(w) * .1, -.49 + Math.abs(w) * .25], gL: FIST, gR: FIST },
      { t: t + b * .98, hip: [.02, -g * .015, last ? -.07 : -.115], pel: [g * 6 * f, 7, 0], chest: [-g * 6 * f, 14 + (back ? -10 : 0), g * 1.5], hL: ['c', .15 + g * .13 * f * (last ? .3 : 1), .43, -.49], hR: ['c', .15 - g * .13 * f * (last ? .3 : 1), .43, -.49] }] } },
  // nothing to see here: shoulders loose, arms swinging a little too far
  easy: { stride: .46, beat: .54, hard: .42, lift: .075, heel: 1.1, wide: .14,
    keys(t, b, g, f) { return [{ t: t + b * .45, hip: [.0, -g * .05, -.02], pel: [g * -4, 1, -g * 4], chest: [g * 6, -3, g * 4], head: [0, -2, g * 5], hL: ['c', .10 - g * .16, .38, -.52], hR: ['c', .10 + g * .16, .38, -.52], gL: LOOSE, gR: LOOSE }, { t: t + b * .98, hip: [.01, -g * .01, -.055], pel: [g * 5, 3, 0], chest: [-g * 7, -1, 0], head: [0, 0, 0], hL: ['c', .10 + g * .20, .38, -.50], hR: ['c', .10 - g * .20, .38, -.50] }] } },
  // away from here: low, elbows bent, knees up. A ton of metal in a hurry
  run: { stride: .50, beat: .25, hard: .8, lift: .20, heel: 1.6, wide: .12,
    keys(t, b, g, f) { return [{ t: t + b * .50, hip: [.05, -g * .03, -.05], pel: [g * -12, 15, -g * 3], chest: [g * 14, 27, g * 3], head: [0, -8, 0], hL: ['c', .20 - g * .30, .40, -.18 - g * .10], hR: ['c', .20 + g * .30, .40, -.18 + g * .10], eL: [-1, .5, -.6], eR: [-1, .5, -.6], gL: FIST, gR: FIST, sn: 1.7 }, { t: t + b * .98, hip: [.03, 0, -.13], pel: [g * 10, 17, 0], chest: [-g * 12, 31, 0], head: [0, -10, 0], hL: ['c', .20 + g * .26, .40, -.18 + g * .08], hR: ['c', .20 - g * .26, .40, -.18 - g * .08], sn: 1.7 }] } },
  // the burglar: high knees, on his toes, paws up. Every step is far too careful
  tip: { stride: .34, beat: .52, hard: .10, lift: .24, heel: .4, wide: .10, toe: 26,
    keys(t, b, g, f) { return [{ t: t + b * .50, hip: [-.03, -g * .055, .0], pel: [0, 8, -g * 6], chest: [g * 8, 16, g * 7], uL: [6, 12], uR: [6, 12], hL: ['c', .36, .24, g > 0 ? .10 : -.06], hR: ['c', .36, .24, g > 0 ? -.06 : .10], eL: [-.2, 1, -.6], eR: [-.2, 1, -.6], gL: CLAW, gR: CLAW, wL: [40, -30, 0], wR: [40, -30, 0] }, { t: t + b * .96, hip: [.03, 0, -.11], pel: [0, 10, 0], chest: [-g * 5, 22, 0], uL: [6, 8], uR: [6, 8], hL: ['c', .33, .24, -.02], hR: ['c', .33, .24, -.02] }] } },
}

// How many steps. If he already stands at his goal, the length of a step can be 0: without a limit he would plan endless steps until the memory of the page is full.
export const stepsFor = (dist, stride, min = 2) => { const n = Math.round(dist / Math.abs(stride)); return Math.max(min, Number.isFinite(n) ? Math.min(n, 60) : 0) }
// to: a depth z (then sideways place x1), or [x, z]. away = he shows his back; back = backwards; side = keeps this heading while he goes
export function* walk(brain, to, o = {}) {
  const G = GAIT[o.gait || 'heavy'], { away = false, x1 = 0, stride = G.stride, beat = G.beat, hard = G.hard, back = false, wobble = 0, lookBack = -1, min = 2, lean = 0 } = o
  const B = brain.b, x0 = B.root[0], z0 = B.root[1], [xe, ze] = Array.isArray(to) ? to : [x1, to], dx = xe - x0, dz = ze - z0, dist = Math.hypot(dx, dz) || 1e-3, n = stepsFor(dist, stride, min), st = dist / n
  const head = Math.atan2(-dz, dx) / D, yaw = B.root[2] + wrap(((o.side ?? (away ? 90 : Array.isArray(to) ? head + (back ? 180 : 0) : -90)) - B.root[2]) * D) / D, f = back ? -1 : 1, K = []
  const tempo = B.tempo, hurry = o.gait === 'run'; { const T = B.track; if (T?.hold && T.rel < 0 && (T.ch.fL || T.ch.fR)) B.release(.2) } B.root[2] = yaw; // feet that a bit still holds would be dragged round with him
  if (Math.abs(yaw - B.yaw) > 40) { B.auto = true; B.tempo = hurry ? 2.4 : Math.max(tempo, 1.25); yield () => Math.abs(yaw - B.yaw) < 30 && !B.feet.L.step && !B.feet.R.step } // first he turns, then he goes
  if (Math.abs(yaw - B.yaw) < 12) B.yaw = yaw; B.auto = false; if (hurry) B.tempo = 2.6
  const swing = Math.abs(wrap((yaw - head) * D)) > 1 && !back && o.side != null ? 0 : f
  for (let i = 0; i <= n; i++) { const s = i % 2 ? 'L' : 'R', g = s === 'L' ? 1 : -1, w = wobble * Math.sin(i * 2.3), k = G.keys(i * beat, beat, g, swing, i === n, w, back); if (lean) for (const q of k) q.chest[1] += lean; // something heavy in his arms: he leans against it
    if (lookBack === i) Object.assign(k[1], { chest: [46, 6, -4], look: 1 }); if (lookBack === i - 1) k[1].chest = [10, 8, 0]; K.push(...k) }
  B.play(K, { hold: 1 }); brain.emit(back ? 'walkBackwards' : away ? 'walkBack' : 'walk', { name: o.gait || 'heavy', steps: n + 1, beat, strength: hard })
  const left = rot(ypr(yaw), [0, 0, -1]), along = v => clamp(v), P = k => [mix(x0, xe, along(k)), mix(z0, ze, along(k))]
  for (let i = 0; i <= n; i++) { const s = i % 2 ? 'L' : 'R', g = s === 'L' ? 1 : -1, last = i === n, p = last ? [xe, ze] : P(Math.min(1, (i * st + st * (back ? 1.22 : 1.5) - .07) / dist)), w = wobble * .06 * Math.sin(i * 1.9)
    B.step(s, { x: p[0] + left[0] * g * G.wide + w, z: p[1] + left[2] * g * G.wide, yaw: yaw + g * 9 }, { dur: beat * (hurry ? .95 * B.tempo : .70), pre: hurry ? 0 : beat * .24, lift: back ? .06 : G.lift, hard: last ? hard * .6 : hard, heel: back ? -.4 : G.heel, toe: last ? 0 : G.toe })
    if (lookBack === i) brain.emit('lookBack', { strength: .4 })
    for (let t = 0; t < beat; ) { const u = t / beat, k = (i + (hurry ? mix(smooth(u), u, i ? .85 : .3) : smooth(u))) / n; [B.root[0], B.root[1]] = P(k); t += yield* tick(brain) } if (o.stop?.(i)) break }
  if (!o.stop) { B.root[0] = xe; B.root[1] = ze } B.tempo = tempo; B.auto = true; B.release(.5)
}
export function* tick(brain) { const t = brain.t; yield 0; return brain.t - t }
export function* until(brain, time, test) { const e = brain.t + time; while (brain.t < e && !test?.()) yield 0; return brain.t < e }
