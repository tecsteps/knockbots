// A broken letter is never left like that. Whatever came in between, he goes back to it, picks it up, hangs it, and bangs it tight with his fist.
import { clamp, mix, smooth } from './math.js'
import { FIST, OPEN, POINT } from './body.js'
// on a phone held upright the upper word hangs higher than his chest: there he holds a letter by its lower part, with his arms stretched out
const HIGH = 1.55, hold = (at, y, part = .34) => at.y <= HIGH ? y : clamp(at.y - at.h * part, HIGH, 1.98)
export const damaged = L => L ? L.l.filter(l => l.mode === 'hang' || l.mode === 'fall' || l.split) : []
// Once for every visitor, when he is awake and nobody has touched anything: he shows what this place is for. A finger against a letter, it gives way, and a look at the pointer: now you
export function* lesson() {
  const B = this.b, w = this.w, g = B.eye.goal, L = w.letters, at = w.letterNear(w.tall ? .55 : 1.0, 1.45); if (!at || !L) return; const y = clamp(1.44, at.y - at.h * .5 + .10, Math.min(1.70, at.y + at.h * .5 - .08)), X = clamp(at.x - at.w * .5 + .14, .45, w.edge(1, -.9) - .35), wall = [X, y, -1]
  this.focus = wall; g.lid = [.05, 0, 0]; yield .45; B.take('front', -96); { const [x, z] = B.root, n = Math.max(1, Math.ceil(Math.hypot(X - .66 - x, -.46 - z) / .28)); B.tempo = 1.35; for (let i = 1; i <= n; i++) { B.root[0] = mix(x, X - .66, i / n); B.root[1] = mix(z, -.46, i / n); yield .42 } } yield this.soon(1.2); B.tempo = 1
  const hand = (d, u = 0) => ['w', X - d * .5, y + u, -.86 + d], A = ['w', .35, .2, -.9, 0, -1, -.1], P = (d, o = {}) => ({ hL: hand(d), aL: A, eL: [-.2, 1, -.4], gL: POINT, hip: [0, .06, -.04], pel: [0, 0, 3], ...o }), tap = (deg, k) => () => { L.crook(at.i, deg * (/[OCS]/.test(at.ch) ? 2 : 1), k); /* a round one hardly shows it */ this.emit('letter', { what: 'bump', strength: .5, i: at.i }); this.emit('knock', { strength: .35, letter: at.ch }) }
  yield* this.play([{ t: .45, ...P(.22), chest: [10, 0, -4] }, { t: .62, ...P(.26), chest: [12, 0, -3] }, { t: .74, m: 'hit', ...P(0), chest: [3, 2, -8], sn: 2.2 }, { t: .92, ...P(.12), chest: [6, 0, -6], sn: 1.2 }, { t: 1.5, ...P(.16), tilt: 8 }], { hold: 1, until: 1.45, rate: 1, on: [[.73, tap(4, 1.5)]] })
  this.focus = 'pointer'; B.blink(); yield .75; this.focus = wall
  yield* this.play([{ t: .22, ...P(.24), tilt: 0, chest: [12, 0, -3] }, { t: .34, m: 'hit', ...P(-.02), chest: [1, 3, -9], sn: 2.4 }, { t: .52, ...P(.14), chest: [6, 0, -5], sn: 1.2 }, { t: .8, ...P(.16) }], { hold: 1, until: .75, rate: 1, on: [[.33, tap(7, 1.7)]] })
  // and the open hand to the visitor
  this.seen.add('lesson'); this.focus = 'pointer'; g.lid = [0, 0, -4]; yield* this.play([{ t: .42, m: 'hit', hL: ['c', .33, .52, -.17], aL: ['c', .7, .7, .1, 0, 0, 1], eL: [-.2, 1, -.5], gL: OPEN, hip: [0, 0, -.03], pel: [0, 0, 0], chest: [-6, 6, 3], uL: [0, 5], tilt: 10, sn: 1.4 }, { t: 1.4, hL: ['c', .34, .53, -.15], chest: [-6, 7, 3], tilt: 12 }], { out: .5, rate: 1 })
}
export function* repair() {
  const B = this.b, w = this.w, g = B.eye.goal, r = this.r; let first = true
  for (let n = 0; n < 12; n++) {
    const L = w.letters, bad = damaged(L); if (!bad.length) break
    const l = bad.sort((a, b) => Math.abs(w.letterAt(a.i).x - B.root[0]) - Math.abs(w.letterAt(b.i).x - B.root[0]))[0], at = w.letterAt(l.i), now = () => [at.x + l.x * at.h, at.y - l.y * at.h], low = () => clamp(now()[1] - (l.mode === 'hang' ? at.h * .25 : 0), .42, 1.62), user = l.by === 'user'
    this.focus = () => [...now(), -.9]; g.heat = 0
    if (first) { first = false; g.lid = [0, 0, -7]; g.iris = 1; B.look.hz = 3.2; this.emit('letter', { what: 'notice', i: l.i, strength: .5 })
      const quick = (this.fixes || 0) % 3 && !user // the first time he throws up his hands, later he only sighs
      yield* this.play(quick ? [{ t: .25, chest: [0, 14, 0], uL: [2, -7], uR: [2, -7] }, { t: .55, chest: [0, 10, 0] }] : [{ t: .16, m: 'hit', hL: ['c', .14, .52, .20], hR: ['c', .14, .52, .20], gL: OPEN, gR: OPEN, eL: [-.2, 1, -.3], eR: [-.2, 1, -.3], uL: [0, 12], uR: [0, 12], chest: [0, -7, 0], sn: 2 }, { t: .55, hL: ['c', .13, .54, .22], hR: ['c', .13, .54, .22], chest: [4, -4, 3] }, { t: .75, chest: [-4, -4, -3] }], { hold: 1, until: quick ? .5 : .8 })
      if (user) { this.focus = 'user'; g.lid = [.42, .2, 14]; yield* this.play([{ t: .22, hR: ['c', .44, .30, -.02], eR: [-.1, 1, -.5], gR: OPEN, aR: ['c', .6, .3, .5, 0, 0, -1], hL: ['c', .18, .48, -.40], chest: [5, 6, 0], tilt: 7 }, { t: .75, hR: ['c', .45, .32, -.02], tilt: 8 }], { hold: 1, until: .7 }); this.focus = () => [...now(), -.9] }
      B.look.hz = null; g.iris = .5; g.lid = [.18, .1, 0] }
    // beside it, half turned to the wall
    let s = B.root[0] < at.x ? -1 : 1; const lo = w.edge(-1, -.3) + .55, hi = w.edge(1, -.3) - .55; if (at.x + s * .5 < lo || at.x + s * .5 > hi) s = -s; const x = clamp(at.x + s * .5, lo, hi); B.release(.3)
    yield* this.goto(x, -.26); B.take('front', s < 0 ? 52 : 128); B.root[0] = x; B.root[1] = -.26; yield this.soon(.9); if (!damaged(w.letters).includes(l)) continue
    // down to it, both hands on it, and up with it
    const pose = (y, k) => { const d = clamp((1.15 - y) / .75), t = clamp((y - HIGH) / .3), c = now()[0], q = Math.min(.26, at.w * .32), a = clamp(c - q, B.root[0] - .60, B.root[0] + .60), b = clamp(c + q, B.root[0] - .60, B.root[0] + .60); return { hip: [.04 + .10 * t, 0, -.03 - .30 * d + .03 * t], pel: [0, 4 + 20 * d, 0], chest: [0, 4 + 30 * d - 6 * t, k], hL: ['w', a, y, -.80], hR: ['w', b, y - .05, -.80], gL: OPEN, gR: OPEN, eL: [-.3, .8, -.5], eR: [-.3, .8, -.5], aL: ['w', 0, .8, -.6, 0, 0, -1], aR: ['w', 0, .8, -.6, 0, 0, -1] } }
    const y0 = low(), y1 = hold(at, clamp(at.y, .62, HIGH)), up = (l.split ? .95 : .8) + (at.y > HIGH ? .35 : 0); g.lid = [.3, .2, 0]
    const far = at.y > HIGH ? .25 : 0 // from high up it lies further away: the hands are there before it goes up
    yield* this.play([{ t: .42 + far, ...pose(y0, 0) }, { t: .60 + far, m: 'hit', ...pose(y0 - .03, 3), sn: 1.5 }], { hold: 1, until: .62 + far })
    if (l.split) { this.emit('clank', { strength: .5 }); L.join(l.i); yield* this.play([{ t: .14, m: 'hit', ...pose(y0, 0), hip: [.04, 0, -.10], sn: 2 }, { t: .45, ...pose(y0, -4) }], { hold: 1, until: .42 }) } // first the two halves: squeezed together
    L.lift(l.i, up); this.emit('strain', { strength: .5 }); yield* this.play(at.y > HIGH ? [.2, .35, .5, .65, .8, 1].map(q => ({ t: up * q - .03, ...pose(mix(y0, y1, smooth(q)), q < .7 ? -5 : 2), sn: 2.4 })) /* a long way: the hands stay with the letter */ : [{ t: up * .5, ...pose(mix(y0, y1, .55), -5), sn: 1.2 }, { t: up, ...pose(y1, 2) }], { hold: 1, until: up + .05 }); if (l.mode !== 'fix' && l.mode !== 'lift') continue
    // it only stays if you hit it
    const p = [clamp(at.x, B.root[0] - .55, B.root[0] + .55), hold(at, clamp(at.y + .08, .8, 1.5), .26), -.82], H = s < 0 ? 'R' : 'L', o = H === 'R' ? 'L' : 'R', bang = () => { l.vq += .8; l.vr += s * 34; this.emit('clank', { strength: .8 }); this.emit('shake', { strength: .3 }) }
    yield* this.play([{ t: .26, ['h' + H]: ['c', -.02, .56, .10], ['g' + H]: FIST, ['e' + H]: [-.6, 1, 0], ['a' + H]: 0, ['h' + o]: ['c', .22, .46, -.30], ['g' + o]: OPEN, ['a' + o]: 0, chest: [s * 16, 2, 0] }, { t: .38, m: 'hit', ['h' + H]: ['w', ...p], chest: [-s * 8, 10, 0], sn: 2.6 }, { t: .56, ['h' + H]: ['w', ...p] }, { t: .74, ['h' + H]: ['c', .22, .46, -.28], chest: [0, 2, 0] }], { hold: 1, until: .8, on: [[.36, bang]] })
    l.by = null; l.hurt = 0; this.fixes = (this.fixes || 0) + 1; yield .15
  }
  for (const l of w.letters?.leaning || []) yield* straighten.call(this, l) // and while he is at it
  B.release(.35); B.take('front', -84); g.lid = [.1, .05, 0]; this.focus = 'user'; yield this.soon(1.2)
  // dusts his hands; and a look: that stays up now
  yield* this.play([{ t: .3, hR: ['c', .36, .06, -.10], hL: ['c', .36, .06, -.22], eL: [0, 1, -.3], eR: [0, 1, -.3], gL: OPEN, gR: OPEN, aL: ['c', .5, -1, .3, 0, -.3, 1], aR: ['c', .5, -1, -.1, 0, 0, -1] }, { t: .46, hR: ['c', .36, .06, -.22], hL: ['c', .36, .06, -.10] }, { t: .62, hR: ['c', .36, .06, -.10], hL: ['c', .36, .06, -.22] }, { t: .95, tilt: r() < .5 ? 9 : -9, chest: [0, -4, 0] }], { out: .5, on: [[.3, () => this.emit('rub', { strength: .4 })]] })
}
// One hangs crooked. Nothing is broken, but it has been itching him for a while: head to one side, just as crooked, then he pushes it straight with one hand and gives it a tap
export function* straighten(only) {
  const B = this.b, w = this.w, g = B.eye.goal, l = only || w.letters?.leaning[0], at = l && w.letterAt(l.i), tidy = () => l.lean && l.mode === 'fix'; if (!l || !at) return; const deg = l.lean, y = hold(at, clamp(at.y + at.h * .22, .62, 1.5), .26)
  this.focus = [at.x, at.y, -.9]; g.heat = 0; g.lid = [.18, .12, 0]; this.emit('letter', { what: 'notice', i: l.i, strength: .3 }); yield* this.play([{ t: .3, tilt: clamp(deg * 2.2, -17, 17), chest: [0, 2, clamp(deg * .8, -7, 7)] }, { t: .95, tilt: clamp(deg * 2.4, -18, 18) }], { hold: 1, until: only ? .55 : .95 }); if (!tidy()) return
  let s = B.root[0] < at.x ? -1 : 1; const lo = w.edge(-1, -.3) + .55, hi = w.edge(1, -.3) - .55; if (at.x + s * .5 < lo || at.x + s * .5 > hi) s = -s; const x = clamp(at.x + s * .5, lo, hi); B.release(.3)
  yield* this.goto(x, -.26); B.take('front', s < 0 ? 52 : 128); B.root[0] = x; B.root[1] = -.26; yield this.soon(.9); if (!tidy()) return
  // the hand that is nearer to the wall; pushing follows the way the letter has to go
  const H = s < 0 ? 'R' : 'L', way = Math.sign(deg), p = (dx, d) => ['w', clamp(at.x + dx, B.root[0] - .55, B.root[0] + .55), y, -.80 + d], push = u => { if (l.mode === 'fix' && l.lean) l.lean = deg * (1 - .82 * u) || 0 }, on = [.40, .48, .56, .64, .72].map((t, i) => [t, () => push((i + 1) / 5)])
  yield* this.play([{ t: .32, ['h' + H]: p(way * .10, .05), ['g' + H]: OPEN, ['e' + H]: [-.3, .8, -.5], ['a' + H]: ['w', 0, .8, -.6, 0, 0, -1], tilt: clamp(deg * 1.6, -12, 12), chest: [0, 4, 0] }, { t: .74, ['h' + H]: p(-way * .04, 0), tilt: 0, chest: [0, 6, -way * 4], sn: 1.2 }, { t: 1.05, ['h' + H]: p(-way * .02, .16), tilt: -way * 4 }], { hold: 1, until: 1.1, on: [...on, [.42, () => this.emit('creak', { strength: .3 })]] })
  yield* this.play([{ t: .16, ['h' + H]: p(0, .24), ['g' + H]: FIST }, { t: .27, m: 'hit', ['h' + H]: p(0, .02), sn: 2 }, { t: .45, ['h' + H]: p(0, .18), tilt: 0 }, { t: .8, tilt: way * 5 }], { hold: 1, until: .85, on: [[.26, () => { if (l.mode !== 'fix') return; l.lean = 0; l.vq += .6; this.emit('letter', { i: l.i, what: 'click', strength: .4 }); this.emit('clank', { strength: .35 }) }]] })
  if (only) return; B.release(.35); B.take('front', -84); g.lid = [.05, 0, 0]; this.focus = 'user'; yield this.soon(1.2) }
