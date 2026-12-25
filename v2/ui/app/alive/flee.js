// Enough is enough: he runs. Out of the picture and round the edge again with one eye, or behind the letters, which then really stand in front of him.
// The pointer finds him there. He is startled and moves on, and in the end he gives up. About twenty seconds, then he is back; sooner when nobody looks for him.
import { clamp, mix, unit } from './math.js'
import { FIST, OPEN, LOOSE, CLAW, FLAT, POINT } from './body.js'
import { walk, until } from './walk.js'

const BEHIND = -.60
export function* flee(kind) {
  const br = this, B = this.b, w = this.w, r = this.r, H = this.hiding = { found: 0, state: 'run', spot: null, poked: 0, near: 0, from: this.t, at: 1e9 }, g = B.eye.goal
  kind ??= this.draw('flee', ['edge', 'letters', 'letters']); if (!w.letters) kind = 'edge'; this.emit('flee', { name: kind, strength: .8 }); this.nerve = 0
  const m = w.mouse, sideOf = () => m.in && m.x > w.l.W * .5 ? -1 : m.in ? 1 : r() < .5 ? -1 : 1
  try {
    // a jump on the spot, a look for the way out, and off
    this.focus = 'pointer'; g.lid = [0, 0, -8]; g.iris = 1; B.look.quick = 18; let s = sideOf()
    yield* this.play([{ t: .12, hip: [0, 0, -.13], chest: [B.base.chest[0], 16, 0] }, { t: .24, m: 'hit', hip: [-.06, 0, .03], chest: [B.base.chest[0], -16, 0], hL: ['c', .30, .54, .16], hR: ['c', .30, .54, .16], gL: OPEN, gR: OPEN, uL: [0, 14], uR: [0, 14], fL: [...B.standKey('L').slice(0, 2), .09, B.standKey('L')[3], 12], fR: [...B.standKey('R').slice(0, 2), .09, B.standKey('R')[3], 12], sn: 1.8 }, { t: .35, fL: [...B.standKey('L').slice(0, 2), .05, B.standKey('L')[3], 6], fR: [...B.standKey('R').slice(0, 2), .05, B.standKey('R')[3], 6] }, { t: .43, m: 'hit', hip: [0, 0, -.18], chest: [B.base.chest[0], 20, 0], fL: B.standKey('L'), fR: B.standKey('R') }, { t: .55, hip: [0, 0, -.12] }], { hold: 1, until: .5, rate: 1, on: [[.28, () => B.plant()], [.38, () => { this.emit('step', { strength: .7, side: 'L' }); B.push.bump.v[0] -= .6 }]] })
    this.focus = [-s * 3, 1.3, 1]; yield .16; const out = z => w.edge(s, z) + s * .95
    this.focus = [s * 5, 1.3, 1]; H.state = 'run'; yield* walk(this, [out(.1), .1], { gait: 'run' }); B.take('front', s > 0 ? -180 : 0); H.state = 'out'; this.emit('hidden', { name: kind, strength: .5 }); B.auto = false; H.at = this.t; yield r.in(.3, .7)
    if (kind === 'letters') s = yield* letters.call(this, H, s); else s = yield* edges.call(this, H, s)
    // and home, as if he had only been to the shop
    w.front(false); H.state = 'home'; B.look.quick = null; B.root[0] = out(.1) * 1; B.root[0] = w.edge(s, .1) + s * .95; B.root[1] = .1; B.s.root.set([B.root[0], B.root[1], s > 0 ? -180 : 0]); B.yaw = B.root[2] = s > 0 ? -180 : 0; B.plant()
    if (this.anger >= this.top) { H.angry = true } g.lid = H.angry ? [.42, .2, 10] : [.12, .05, 0]; this.focus = H.angry ? 'user' : [-s * 3, 1.5, 1.5]
    yield* walk(this, [B.home[0], B.home[1]], { gait: H.angry ? 'heavy' : 'easy', stride: H.angry ? .56 : .60, beat: H.angry ? .44 : .44 })
    if (H.angry) return
    this.focus = 'user'; B.take('front', -84); yield () => this.settled
    if (H.found > 1 || H.near) yield* this.play([{ t: .45, m: 'hit', hL: ['c', .10, .52, .34], hR: ['c', .10, .52, .34], eL: [-.1, 1, -.4], eR: [-.1, 1, -.4], gL: OPEN, gR: OPEN, aL: ['c', 0, .2, 1, 1, 0, 0], aR: ['c', 0, .2, 1, 1, 0, 0], chest: [0, -4, 0], hip: [0, 0, -.02], tilt: 8 }, { t: 1.2, hL: ['c', .10, .52, .33], hR: ['c', .10, .52, .33], tilt: 10 }], { out: .6, on: [[.3, () => this.emit('giveUp', { strength: .6 })]] })
    else yield* this.play([{ t: .4, chest: [0, -9, 0], hL: ['c', .1, .4, -.5], hR: ['c', .1, .4, -.5], gL: LOOSE, gR: LOOSE }, { t: 1.0, chest: [6, -8, 4], tilt: 6 }], { out: .5 })
    this.wary.forget(); this.anger = Math.max(0, this.anger - 25)
  } finally { this.hiding = null; B.untrim(.4); w.front(false); B.look.quick = null; B.look.hz = null; B.tempo = 1 }
  if (H.angry) this.cue(.05, () => this.react())
}

// did somebody find him? near = how close the pointer comes to what can be seen of him, in metres
const spotted = (br, near = .30) => { const w = br.w, m = w.mouse; if (br.hiding.poked) { br.hiding.poked = 0; return true } if (br.hiding.near) return true; if (!m.in || m.type === 'touch') return false; return w.seen(m.x, m.y) < near }

// enough hidden: his time is up, a click has landed right beside him, or nobody has moved the pointer for five seconds. Then he comes home
const over = (br, left = 0) => { const H = br.hiding; return H.near || br.t - H.from > 13.5 - left || br.t - Math.max(H.at, br.w.mouse.moved ?? -99) > 5 }

// ---------- round the edge of the picture
function* edges(H, s) {
  const B = this.b, w = this.w, r = this.r, g = B.eye.goal; let peeks = 0
  while (peeks < 3 && H.found < 3) {
    const low = r() < .45, z = .12, e = w.edge(s, z), base = s > 0 ? -78 : -100, reach = r.in(.9, 1.1); H.state = 'edge'; B.take('front', base); B.root[0] = e + s * .92; B.root[1] = z; B.s.root.set(B.root); B.yaw = base; B.plant(); B.auto = true; B.root[0] = e + s * (.42 - (w.tall ? .14 : 0)); g.lid = [.1, .3, 0]; g.iris = .8; this.focus = 'pointer'; B.look.quick = 14
    const hand = s > 0 ? 'R' : 'L', y = low ? .86 : 1.34, hold = ['w', e - s * .015, y, z + .24], A = ['w', -s * .8, .1, .1, 0, .25, -1], o = s > 0 ? 'R' : 'L', q = s > 0 ? 1 : -1 // his right hand is on the left of the picture
    // first four fingers, then, very slowly, the lens
    this.emit('peek', { name: 'edge', side: s > 0 ? 'R' : 'L', strength: .3 }); const lean = k => ({ hip: [0, q * (.10 - .44 * k), (low ? -.40 : -.05) - .05 * k], pel: [0, low ? 10 : 0, q * 5 * k], chest: [0, low ? 24 : 8, q * 38 * k * reach], head: [0, 0, q * 4 * k] })
    yield* this.play([{ t: .35, ['h' + hand]: hold, ['a' + hand]: A, ['g' + hand]: CLAW, ['e' + hand]: [-.1, 1, -.4], ...lean(.0) }, { t: .9, ...lean(.05), ['h' + hand]: hold }, { t: 1.9, ...lean(1), ['h' + hand]: hold }, { t: 6, ...lean(1.06), ['h' + hand]: hold }], { hold: 1, until: 1.1, rate: 1 })
    peeks++; let t = r.in(1.5, 2.6), hit = false; while (t > 0 && !hit) { yield 1 / 30; t -= 1 / 30; hit = spotted(this, .22); if (r() < .012) B.blink() }
    if (hit) { H.found++; this.emit('found', { strength: .8, nth: H.found }); g.lid = [0, 0, -8]; B.blink(1); yield* this.play([{ t: .10, ...lean(1.1), lid: [0, 0, -8] }, { t: .30, m: 'hit', ...lean(-.5), ['h' + hand]: ['c', .3, .3, .1], sn: 2.2 }], { hold: 1, until: .34, rate: 1 }) } else yield* this.play([{ t: .55, ...lean(-.35), ['h' + hand]: hold }, { t: .8, ['h' + hand]: ['c', .2, .3, -.2] }], { hold: 1, until: .8, rate: 1 })
    B.auto = true; B.root[0] = e + s * .92; H.state = 'out'; yield .4; if (H.found > 2 || over(this, 2) || (!hit && peeks > 1 && this.t - (this.lastPoke ?? -9) > 5)) break
    yield hit ? r.in(.5, .9) : r.in(.3, .6); if (hit || r() < .5) s = -s // round the back of the screen to the other side
  }
  return s
}

// ---------- behind the letters
function* letters(H, s) {
  const B = this.b, w = this.w, r = this.r, g = B.eye.goal; w.front(true); const at = x => [x, BEHIND]
  // the places worth hiding: rings to look through, a stem to be as thin as, a letter to stand behind
  const every = w.places(BEHIND), mid = w.mid(BEHIND), half = every.filter(p => s * (p.x - mid) > -.45), all = half.length > 1 && half.some(p => p.ring || p.thin) ? half : every, /* on the side he comes in: the way in and out again is short */ rings = all.filter(p => p.ring), stems = all.filter(p => p.thin), rest = all.filter(p => !p.ring && !p.thin), tour = [r.pick(rings.length ? rings : all)], more = [...stems, ...rings, ...rest].filter(p => p !== tour[0] && Math.abs(p.x - tour[0].x) > .3); if (more.length) tour.push(r() < .55 && stems.length ? r.pick(stems) : r.pick(more)); tour.sort((a, b) => s * (b.x - a.x)) /* two places, in the order of his way: he does not run back and forth */
  const z = BEHIND; B.root[0] = w.edge(s, z) + s * .8; B.root[1] = z; B.s.root.set([B.root[0], z, s > 0 ? -180 : 0]); B.root[2] = B.yaw = s > 0 ? -180 : 0; B.plant(); g.lid = [.1, .1, -4]; g.iris = .9; this.focus = 'pointer'
  for (const p of tour) {
    H.state = 'tiptoe'; this.emit('sneak', { strength: .3 }); const x = p.x, d = Math.sign(x - B.root[0]) || 1; this.focus = r() < .5 ? 'pointer' : 'user'; yield* walk(this, at(x), { gait: 'tip', beat: H.found ? .33 : .38, stride: H.found ? .48 : .44, stop: () => H.near }); if (H.near) { yield* caught(this); break } H.state = 'behind'; const low = clamp(p.eye - 1.78, -.62, .03)
    if (p.thin) { // as thin as a T: on his toes, arms along the seams, belly in
      B.tempo = 1.6; B.take('front', d > 0 ? 6 : -186); yield () => this.settled; B.tempo = 1; this.focus = 'user'; const toes = s => { const k = B.standKey(s); return [k[0], k[1] * .55, .0, k[3], 24] }
      yield* this.play([{ t: .4, hip: [0, 0, -.06], chest: [0, 6, 0] }, { t: .75, m: 'hit', fL: toes('L'), fR: toes('R'), hip: [0, 0, .07], pel: [0, -6, 0], chest: [0, -8, 0], hL: ['c', -.02, .27, -.60], hR: ['c', -.02, .27, -.60], eL: [-1, .3, 0], eR: [-1, .3, 0], gL: FLAT, gR: FLAT, uL: [0, 13], uR: [0, 13], puff: -.7, lid: [.5, .4, 0], sn: 1.4 }, { t: 6, hip: [0, 0, .06], puff: -.6, chest: [0, -7, 1], fL: toes('L'), fR: toes('R') }], { hold: 1, until: .9, rate: 1 }) }
    else { B.tempo = 1.6; B.take('front', -86); yield () => this.settled; B.tempo = 1; this.focus = 'pointer'; const small = w.tall // on a phone the ring is hardly bigger than his head: arms down and close, and the lens is steered into the middle of it
 if (p.ring) this.emit('peek', { name: p.ch, strength: .3 })
      yield* this.play([{ t: .5, hip: [-.03, 0, low - .05], pel: [0, 6, 0], chest: [0, clamp(-low * 26, 4, 20), 0], hL: small ? ['c', .16, .24, -.52] : ['c', .34, .30, p.ring ? .08 : -.05], hR: small ? ['c', .16, .24, -.52] : ['c', .34, .30, p.ring ? .08 : -.05], gL: OPEN, gR: OPEN, eL: [-.2, 1, -.7], eR: [-.2, 1, -.7], aL: small ? 0 : UP, aR: small ? 0 : UP, uL: [4, 9], uR: [4, 9], lid: [.1, .3, 0] }, { t: 1.0, hip: [-.01, 0, low], lid: [.1, .1, 0], iris: .4, focus: 1 }, { t: 1.4, focus: -.3, hip: [-.01, 0, low] }, { t: 7, hip: [-.01, .01, low] }], { hold: 1, until: 1.0, rate: 1 }) }
    const aim = () => { if (!p.ring || !B.eyeAt) return; const e = w.point(...w.screen(B.eyeAt).slice(0, 2), z), c = p.at(); B.trim[1] = clamp(B.trim[1] + (c[0] - e[0]) * .2, -.3, .3); B.trim[2] = clamp(B.trim[2] + (c[1] - e[1]) * .2, -.45, .12) } // the lens into the very middle of the ring, wherever that is just now
    let t = p === tour[0] ? r.in(1.2, 2.1) : r.in(.9, 1.6), hit = false, side = 0; while (t > 0 && !hit) { yield 1 / 30; aim(); t -= 1 / 30; side += 1 / 30; hit = spotted(this, p.thin ? .20 : .26); if (r() < .014) B.blink() } B.untrim(.55)
    if (hit) { H.found++; const me = w.letterNear(B.root[0], p.eye); this.emit('found', { strength: .8, nth: H.found }); g.lid = [0, 0, -8]; B.auto = true
      yield* this.play([{ t: .11, m: 'hit', hip: [-.05, 0, .06], chest: [0, -14, 0], hL: ['c', .28, .5, .24], hR: ['c', .28, .5, .24], gL: OPEN, gR: OPEN, uL: [0, 15], uR: [0, 15], sn: 2, lid: [0, 0, -8] }, { t: .42, m: 'hit', hip: [0, 0, -.20], chest: [0, 18, 0] }], { hold: 1, until: .5, rate: 1, on: [[.10, () => { if (me) { w.letters?.ring(me.i, .6); this.emit('letter', { what: 'bump', strength: .5, i: me.i }) } }]] }) }
    if (H.found > 2 || this.anger >= this.top || over(this, 1.5)) break
  }
  H.state = 'tiptoe'; const near = B.root[0] > w.mid(BEHIND) ? 1 : -1; this.focus = 'user'; yield* walk(this, at(w.edge(near, BEHIND) + near * .85), { gait: H.found > 2 || H.near ? 'run' : 'tip', beat: H.found > 2 || H.near ? .29 : .32, stride: H.found > 2 || H.near ? .60 : .56 }); H.state = 'out'; yield .3; return near
}
// a click right beside him while he was still on his way there
function* caught(br) { const B = br.b, H = br.hiding; H.found++; br.emit('found', { strength: .8, nth: H.found }); B.eye.goal.lid = [0, 0, -8]; br.focus = 'pointer'; B.blink(1)
  yield* br.play([{ t: .11, m: 'hit', hip: [-.05, 0, .04], chest: [0, -12, 0], hL: ['c', .28, .5, .24], hR: ['c', .28, .5, .24], gL: OPEN, gR: OPEN, uL: [0, 15], uR: [0, 15], sn: 2, lid: [0, 0, -8] }, { t: .42, m: 'hit', hip: [0, 0, -.18], chest: [0, 16, 0] }], { hold: 1, until: .5, rate: 1 }) }
const UP = ['c', .2, .1, 1, 1, 0, 0]
