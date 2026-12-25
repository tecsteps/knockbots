// The top of the ladder. The glass is cracked and somebody keeps poking it: he looks at the cracks, looks at the user, winds up with his whole body and goes
// for it. The screen bursts, it is dark, it rumbles. And then he stands in his place again, hands behind his back, and whistles.
import { clamp, mix, add } from './math.js'
import { FIST, OPEN, LOOSE, POINT, CLAW } from './body.js'

export function* finale(D) {
  const B = this.b, g = B.eye.goal, w = this.w; this.emit('finale', { name: 'start', strength: 1 }); D.state = 'end'; D.hold = false
  // the damage, piece by piece, then the culprit
  const c = w.close, at = w.glass?.last, p = at ? w.point(at[0], at[1], w.cam.z - .3) : [c.x + .1, c.y, w.cam.z - .3]; B.look.hz = 2; g.lid = [.05, .05, -6]; g.iris = .3; g.heat = 0; this.focus = p; this.emit('look', { name: 'cracks', strength: .4 }); yield* this.play([{ t: .4, hip: [-.16, 0, -.14], chest: [0, 26, 0] }, { t: .9, tilt: 6 }], { hold: 1, until: .55, rate: 1 }); this.focus = [2 * c.x - p[0], p[1] + .08, p[2]]; yield .4
  this.focus = 'user'; B.look.hz = 1; g.lid = [.50, .30, 0]; g.iris = .10; yield .75; if (this.w.speaking?.()) { yield* this.listen(2.6); yield .5 } // whatever he is saying about the cracks, he says to the end
  // he steps back to have room, and takes everything he has
  this.emit('windup', { name: 'full', strength: 1 }); this.emit('soon', { event: 'shatter', in: 2.30 }); g.heat = 1; g.lid = [.44, .22, 20]; w.breathe?.('puff', .3); const z = w.cam.z - .44, S = w.point(w.l.W * .52, w.l.bar * .46, z)
  yield* this.play([{ t: .18, chest: [6, 30, 0], hip: [-.10, 0, -.19], sn: 1.2, tilt: 0 }, { t: .62, hR: ['c', -.24, .54, .10], eR: [-.7, .9, .2], gR: FIST, hL: ['c', .42, .22, -.02], gL: OPEN, eL: [-.1, 1, -.7], chest: [-46, 20, -8], pel: [-20, 10, 0], hip: [-.42, .05, -.24], head: [0, 0, 0], uR: [-16, 10], puff: .6, plate: 14, sn: 1 }, { t: 1.02, hR: ['c', -.28, .55, .12], chest: [-52, 19, -9], hip: [-.45, .05, -.23], pel: [-22, 6, 0], puff: .8 },
    // he holds it: one word, and then only the motors, for a whole second
    { t: 1.55, hR: ['c', -.30, .56, .13], chest: [-54, 18, -10], hip: [-.46, .05, -.24], pel: [-23, 6, 0], puff: .9 }, { t: 2.14, hR: ['c', -.31, .565, .135], chest: [-56, 18, -10], hip: [-.47, .05, -.245], pel: [-24, 6, 0], puff: 1 },
    { t: 2.27, m: 'hit', hR: ['w', ...S], aR: ['w', .05, .10, 1, 0, -1, .1], eR: [-.2, 1, -.2], hL: ['c', -.06, .52, -.30], gL: FIST, chest: [38, 24, 8], pel: [14, 14, 0], hip: [-.02, 0, -.13], puff: -.2, plate: 0, sn: 3.2 }, { t: 2.52, hR: ['w', ...S], chest: [40, 24, 8] }], { hold: 1, until: 2.30, rate: 1 })
  const s = w.screen(S); this.emit('punchGlass', { side: 'R', strength: 1 }); this.emit('shatter', { strength: 1, duration: 1.1 }); w.shatter(s[0], s[1]); yield () => false // the world goes on without him; view.js calls brain.reborn()
}

const BEHIND = { hL: ['p', -.24, .05, .10], hR: ['p', -.25, -.04, .04], eL: [-.7, 1, 0], eR: [-.7, 1, 0], aL: ['p', -.1, -1, -.2, -1, 0, 0], aR: ['p', -.1, 1, -.2, -1, 0, 0], gL: LOOSE, gR: LOOSE, uL: [-12, 2], uR: [-12, 2] }
const sway = (n, beat, t0 = 0) => Array.from({ length: n }, (_, i) => ({ t: t0 + (i + 1) * beat, hip: [0, i % 2 ? .035 : -.035, i % 2 ? 0 : -.012], chest: [i % 2 ? 4 : -4, -8, i % 2 ? 4 : -4], head: [0, -4, i % 2 ? 6 : -6], ...BEHIND }))
// Everything as new. He looks up into the air and whistles. A quick guilty glance in the middle
// new = the light has only just come on: he is already standing there like this, and has been all along
export function* whistle(fresh) {
  const B = this.b, g = B.eye.goal, up = [1.0, 3.4, 2.2], up2 = [-1.2, 3.2, 2.4]; this.innocent = true; this.anger = 0; B.take('front', -80); this.focus = up; g.lid = [.14, .04, -6]; g.iris = .5; B.life = .6
  if (fresh === true) { const on = B.on; B.on = () => {}; B.yaw = -80; B.reset(); B.look.goal = up; B.play([{ t: 0, ...BEHIND, chest: [2, -8, 2], head: [0, -4, 3] }, { t: .01, ...BEHIND, chest: [2, -8, 2], head: [0, -4, 3] }], { hold: 1, rate: 1 }); for (let i = 0; i < 90; i++) B.tick(1 / 60); B.on = on; B.eye.next = 1.6; yield .8 }
  else yield* this.play([{ t: .01, ...BEHIND, chest: [0, -8, 0], head: [0, -4, 0] }, { t: .8, ...BEHIND, chest: [2, -8, 2], head: [0, -4, 3] }], { hold: 1, until: .8, rate: 1 })
  // two bars. In the second one he shifts his weight, and one foot draws a small circle on the floor
  const l = B.standKey('L'), q = B.standKey('R'), tune = [[.5, -1], [1.0, 1], [1.5, -1], [2.0, 1]].map(([t, s]) => ({ t, hip: [0, s * .04, s > 0 ? 0 : -.014], chest: [s * 4, -8, s * 4], head: [0, -4, s * 6], jaw: s > 0 ? 3 : 9, ...BEHIND }))
  const scuff = [{ t: 2.35, fL: l, fR: q, hip: [0, .11, -.035], pel: [0, 0, 5], chest: [4, -6, -5], jaw: 9 }, { t: 2.60, fL: l, fR: [q[0] - .03, q[1] - .02, .035, q[3] - 4, 30], jaw: 3 }, { t: 2.95, fL: l, fR: [q[0] + .13, q[1] - .05, .02, q[3] - 14, 22], hip: [0, .12, -.05], head: [0, -4, 6], jaw: 9 }, { t: 3.30, fL: l, fR: [q[0] + .10, q[1] + .05, .02, q[3] + 10, 24], hip: [0, .11, -.03], chest: [-3, -8, -4], jaw: 3 }, { t: 3.60, fL: l, fR: [q[0], q[1], .03, q[3], 12], jaw: 9 }, { t: 3.80, m: 'hit', fL: l, fR: q, hip: [0, .02, -.03], pel: [0, 0, 0] }, { t: 4.05, hip: [0, -.04, -.01], chest: [-3, -8, -3], head: [0, -4, -5], jaw: 3, fL: l, fR: q, ...BEHIND }]
  this.emit('whistle', { name: 'start', bars: 2, duration: 4, strength: .6 }); this.cue(2.2, () => { if (this.now === 'whistle') this.focus = up2 }); yield* this.play([...tune, ...scuff], { hold: 1, until: 4, rate: 1, on: [.25, 1.25, 2.25, 3.25].map(t => [t, () => this.emit('beat', { name: 'whistle', strength: .3 })]) })
  // did the user notice anything?
  this.emit('whistle', { name: 'rest', duration: 1.4, strength: 0 }); this.focus = 'user'; B.look.hz = 3.2; g.lid = [.05, .02, -10]; g.iris = .8; yield* this.play([{ t: .3, ...BEHIND, chest: [0, -4, 0], uL: [-10, 9], uR: [-10, 9], head: [0, 0, 0] }, { t: 1.0, ...BEHIND, chest: [0, -4, 0], uL: [-10, 9], uR: [-10, 9] }], { hold: 1, until: .85, rate: 1, on: [[.45, () => B.blink(2)]] }); yield* this.listen(2.5)
  // no. A last little phrase up on his toes, and down on the heels with the final note
  this.focus = up; g.lid = [.14, .04, -6]; yield .35; B.look.hz = null; const L = p => [l[0], l[1], 0, l[3], p], Q = p => [q[0], q[1], 0, q[3], p]
  this.emit('whistle', { name: 'again', bars: 1, duration: 1.6, strength: .6 }); yield* this.play([{ t: .30, ...BEHIND, hip: [.03, 0, .0], chest: [3, -9, 3], head: [0, -5, 5], fL: L(18), fR: Q(18), jaw: 9 }, { t: .75, hip: [-.01, 0, -.04], chest: [-3, -7, -3], fL: L(0), fR: Q(0), jaw: 3 }, { t: 1.15, hip: [.03, 0, .01], chest: [2, -9, -2], head: [0, -5, -5], fL: L(22), fR: Q(22), jaw: 9 }, { t: 1.55, m: 'hit', hip: [-.01, 0, -.05], chest: [0, -5, 0], head: [0, 0, 0], fL: L(0), fR: Q(0), jaw: 0, ...BEHIND }], { out: .7, until: 1.6, rate: 1, on: [[1.2, () => { if (this.now === 'whistle') this.focus = 'user' }]] })
}
// for the rest of the visit: whenever the pointer comes near, a little too innocent
export function* innocence() { const B = this.b, g = B.eye.goal; this.emit('pointerNear', { strength: .4 }); this.focus = this.r.pick([[1.2, 3.3, 2.2], [-1.4, 3.2, 2.4]]); B.look.hz = 2.8; g.lid = [.14, .04, -6]; B.take('front', -80); const K = sway(6, .46); K.unshift({ t: .3, ...BEHIND, chest: [0, -8, 0] }); yield* this.play(K.map((k, i) => ({ ...k, t: i ? k.t + .3 : k.t, jaw: i % 2 ? 3 : 9 })), { out: .6, on: [[.35, () => this.emit('whistle', { name: 'short', duration: 1.6, strength: .5 })], [1.7, () => { this.focus = 'user' }], [2.1, () => { this.focus = [1.2, 3.3, 2.2] }]] }) }

// the same ending for people who asked for less motion: he only narrows his eye, and the light goes out
export function* lightsOut() { this.focus = 'user'; this.b.eye.goal.lid = [.45, .3, 12]; yield 1.1; this.emit('shatter', { name: 'calm', strength: .3, duration: 1.5 }); this.w.shatter(0, 0); yield () => false }
