// Ten more scenes, and all of them can be played with while they run. Here: the tools and the small ones. The bigger ones are in more2.js.
// Forced start: ?move=hiccup | grab | fly | screw | statue          (small)
//               ?move=selfie | rope | gym | hoop | battery          (bigger)
//
// What the visitor can do while they run (brain.js: answered() and heed() hand it over; nothing here = the normal reaction)
//   hiccup   a click is a fright: it cures him, or makes it worse       grab     move away and he misses; a click makes him let go
//   fly      the pointer drives it away, a click on it brings it down   screw    a click makes something else fall out of him
//   statue   he moves only while the pointer is still                   selfie   a click on him is a photo bomb, and he takes it again
//   rope     a click makes him lose his grip; the line can be plucked   gym      a click makes him wobble, the pointer on the letter is weight
//   hoop     a click on the rolling letter gives it a push              battery  shaking the pointer gives him power, a click a last flicker
//
// EVENTS for sound and voice (all with strength 0..1), besides step, shake, letter, clank, rub, ting, sigh, servo, clap, tick, puff:
//   bit / bitEnd {name}  as always           answer {name, part, nth}  the scene has taken a click of the visitor and goes on
//   beatNow {name, scene}  a good moment for a spoken line; the names stand at the scenes. Until the next event of the scene he has nothing else to say
//   hiccup    hiccup {nth, name: small|big|last}   fright {name}   holdBreath {duration}   splutter   exhale
//   grab      snatch {nth}   caught {name: pointer}   empty
//   fly       buzz {on}   buzzLand   swatSelf   flyDown   flyUp
//   screw     screwDrop {nth}   partDrop {name, nth}   clink {name, nth}   screwTry {name, nth}   screwTurn {duration}   whistle
//   statue    creep {nth}   freeze {nth}   wobble   touched {name: pointer}
//   selfie    phone {name: out|away}   pose {nth}   flash {nth}   photo {name: good|bombed}
//   rope      grabLine   strain {nth, duration}   twang {name: pluck|slip}   sitDown
//   gym       grab {letter, i}   lift {nth, letter}   strain {nth | name: pointer}   wobble   roar   whistle   letter {what: click, i}
//   hoop      letter {what: push|loose|land|click, i}   roll {on}   bump {i}
//   battery   batteryLow {nth}   crank {on}   flicker   rummage {duration}   plugOut {name: pull when he tears it out}   plugIn   charge {on, duration}   fullPower
//
// beatNow names, in order:
//   hiccup oops hold gone last | grab got empty | fly where ow you respect | screw what right more | statue start held tag bored | selfie ready look bomb mine
//   rope strong down | gym ready one two three casual | hoop proud planned | battery low plug full
import * as THREE from 'three'
import { D, clamp, mix, smooth, add, sub, mul, len, unit, rot, noise, Spring } from './math.js'
import { FIST, OPEN, LOOSE, POINT, TWO, THUMB, FLAT, CLAW } from './body.js'
import { walk } from './walk.js'
import { BIG } from './more2.js'

// ================================================================= tools
// Things he holds or meets. They hang on his bones or stand on the stage, and all of them go when the scene goes, however it ends
export class Kit {
  constructor(br) { this.br = br; this.w = br.w; this.list = []; this.undo = []; this.on = null; this.w.prop?.clear(); this.w.prop = this }
  add(o, bone) { (bone ? this.w.bot.bones[bone] : this.w.stage.scene).add(o); o.traverse(m => { if (m.isMesh) { m.frustumCulled = false; if (!m.userData.light) { m.castShadow = m.receiveShadow = true; m.layers.enable(3) } } }); this.list.push(o); return o }
  tick(dt) { this.on?.(dt) }
  end() { this.over = true; this.clear() }
  clear() { if (this.gone) return; this.gone = true; for (const f of this.undo) f(); for (const o of this.list) { o.parent?.remove(o); o.traverse(m => { m.geometry?.dispose(); if (m.material && !m.material.keep) { m.material.map?.dispose(); m.material.dispose() } }) } if (this.w.prop === this) this.w.prop = null
    if (!this.over) { const b = this.br, n = b.now; b.cue(0, () => { if (b.now === n) { b.stop(); b.finished(n) } }) } } // the page has changed its size under him: he leaves it at that
}
const mats = {}
export const metal = (c, rough = .4, m = .85) => mats[c + rough + m] ??= Object.assign(new THREE.MeshStandardMaterial({ color: c, roughness: rough, metalness: m }), { keep: true })
export const box = (w, h, d, r, mat) => { const s = new THREE.Shape(), a = w / 2 - r, b = h / 2 - r, e = Math.min(r * .5, d * .3); s.absarc(a, b, r - e, 0, Math.PI / 2); s.absarc(-a, b, r - e, Math.PI / 2, Math.PI); s.absarc(-a, -b, r - e, Math.PI, Math.PI * 1.5); s.absarc(a, -b, r - e, Math.PI * 1.5, Math.PI * 2); const g = new THREE.ExtrudeGeometry(s, { depth: d - 2 * e, bevelSize: e, bevelThickness: e, bevelSegments: 3, curveSegments: 5 }); g.translate(0, 0, -d / 2 + e); return new THREE.Mesh(g, mat) }
export const at = (o, x, y, z, rx = 0, ry = 0, rz = 0) => { o.position.set(x, y, z); o.rotation.set(rx, ry, rz); return o }

// He listens while he plays. on.poke(h, v, px, S) may answer itself (true / false); without it a click on him is an event that cuts the running part short
export function hear(br, on = {}) { const S = { br, ev: null, deaf: false }; br.answer = { max: on.max ?? 3, poke: (h, v, px) => { const q = on.poke?.(h, v, px, S); if (q != null) return q; if (!h) return false; if (!S.deaf) S.ev = { h, v, px }; return true }, thing: (px, v) => on.thing?.(px, v, S), move: (m, sp, dt) => { S.speed = sp; on.move?.(m, sp, dt, S) } }; return S }
// a part of the scene: like play(), but what he held in the part before he goes on holding, and it comes back early with what the visitor did (not while S.deaf)
const HELD = ['hip', 'pel', 'chest', 'hL', 'hR', 'eL', 'eR', 'aL', 'aR', 'gL', 'gR', 'uL', 'uR', 'wL', 'wR', 'puff', 'plate', 'fL', 'fR']
export function* act(S, keys, o = {}) {
  const br = S.br, had = S.held || {}, has = new Set(keys.flatMap(k => Object.keys(k))); keys = keys.map(k => ({ ...k })); for (const c of HELD) if (had[c] != null && !has.has(c) && br.b.track) keys[0][c] = had[c]
  S.held = Object.assign({}, br.b.track ? had : {}); for (const k of keys) for (const c of HELD) if (k[c] != null) S.held[c] = k[c]
  const was = new Set(br.cues), g = br.play(keys, o), end = g.next().value, mine = br.cues.filter(c => !was.has(c)); yield () => S.ev && !S.deaf || end(); const e = S.deaf ? null : S.ev; S.ev = null; if (e) br.cues = br.cues.filter(c => !mine.includes(c)); return e }
export function* rest(S, time) { const t = S.br.t + time; yield () => S.ev || S.br.t >= t; const e = S.ev; S.ev = null; return e }
export const beat = (br, name) => br.emit('beatNow', { name, scene: br.now, strength: .5 })
export const eyes = (br, lid = [.12, .05, 0], iris = .5) => { const g = br.b.eye.goal; g.lid = lid; g.iris = iris }
export const near = (br, p, px, r) => { const s = br.w.screen(p); return Math.hypot(s[0] - px.x, s[1] - px.y) < r * s[2] }
export const hands = B => mul(add(B.rig.at('hand_L'), B.rig.at('hand_R')), .5)
export const fronts = { hL: ['c', .16, .44, -.44], hR: ['c', .16, .44, -.44], gL: LOOSE, gR: LOOSE }
export const hipsKey = { hL: ['p', .10, .30, .06], hR: ['p', .10, -.30, .06], eL: [-.25, 1, .1], eR: [-.25, 1, .1], gL: FIST, gR: FIST, aL: 0, aR: 0 }
const UP = ['c', 0, 0, 1, 1, 0, 0]

// ================================================================= small
export const SMALL = {
  // Hiccup. It starts at the bottom, takes his feet off the floor and comes out at the top, by the antennas. Lines at: oops, hold, gone, last
  *hiccup() {
    const br = this, B = this.b, w = this.w, r = this.r, K = new Kit(this), A = ['L', 'R'].map(s => w.bot.bones['x_antenna_' + s]).filter(Boolean), home = A.map(a => a.position.clone()), jump = new Spring([0, 0], 4.2, .15); let nth = 0, fright = null
    K.on = dt => { jump.step([0, 0], dt); A.forEach((a, i) => { const y = jump.x[i]; a.position.copy(home[i]); a.position.y += Math.max(-.012, y * .6); a.scale.set(1 + Math.max(0, y) * 1.5, clamp(1 + y * 4, .7, 1.9), 1 + Math.max(0, y) * 1.5) }) }; K.undo.push(() => A.forEach((a, i) => { a.position.copy(home[i]); a.scale.set(1, 1, 1) }))
    const S = hear(this, { max: 4 }), hic = k => { nth++; jump.v[0] += 6.5 * k; jump.v[1] += 5.5 * k; B.push.neck.v[2] += 1.4 * k; B.blink(); this.emit('hiccup', { nth, name: k > 1.2 ? 'big' : k < .5 ? 'last' : 'small', strength: Math.min(1, k * .7) }); if (k > .5) { this.cue(.15, () => { w.letters?.jump(true, 1.0 * k, 2); this.emit('shake', { strength: .2 * k }); this.emit('step', { strength: .45 * k, side: 'R' }); B.push.bump.v[0] -= .5 * k }) } }
    const P = B.base, foot = (s, u) => { const f = B.standKey(s); return [f[0], f[1], u, f[3], u ? 18 : 0] }, feet = u => ({ fL: foot('L', u), fR: foot('R', u * .8) }), low = { hL: ['c', .17, .46, -.44], hR: ['c', .17, .46, -.44] }
    // no warning: he stands quite still, then everything goes up at once, and it all comes down one after the other
    const one = (k, o = {}) => [{ t: .10, m: 'hit', hip: [0, 0, .015 + .10 * k], ...feet(.13 * k), chest: [0, -12 * k, 2], uL: [0, 20 * k], uR: [0, 20 * k], hL: ['c', .20, .64, -.12], hR: ['c', .20, .64, -.12], eL: [-.3, 1, -.3], eR: [-.3, 1, -.3], gL: OPEN, gR: OPEN, lid: [0, 0, -9], iris: .95, tilt: 0, sn: 3, ...o }, { t: .21, m: 'hit', hip: [0, 0, -.17 * k], ...feet(0), chest: [0, 13 * k, 0], uL: [2, -4], uR: [2, -4], ...low, ...o, sn: 2 }, { t: .42, hip: [0, 0, -.05], ...feet(0), chest: [0, 2, 0], ...low, gL: LOOSE, gR: LOOSE, sn: 1 }]
    try {
      this.focus = 'user'; B.take('front', -84); let e = yield* act(S, [{ t: .2, chest: [0, -4, 0], ...low }, { t: .55, chest: [0, -6, 2] }], { hold: 1, until: .55 }); yield this.soon(.5)
      const belly = () => add(B.rig.at('hips'), [0, .15, .35]); if (!e) { this.cue(.01, () => hic(1)); e = yield* act(S, [...one(1), { t: .60, lid: [0, 0, -7] }], { hold: 1, until: .60 }) }
      // what was that? It came from down here
      if (!e) { this.focus = belly; beat(this, 'oops'); e = yield* act(S, [{ t: .32, chest: [0, 20, 0], hip: [-.04, 0, -.06], hR: ['c', .33, .17, -.36], aR: ['c', .2, -1, .1, -1, 0, 0], gR: FLAT, eR: [-.1, 1, -.4], hL: ['c', .20, .56, -.34], gL: OPEN, tilt: 9 }, { t: .80, chest: [0, 19, 0], tilt: 10 }], { hold: 1, until: .72 }) }
      if (!e) { this.focus = 'user'; this.cue(.01, () => hic(1.25)); e = yield* act(S, [...one(1.25, { hR: ['c', .33, .20, -.34] }), { t: .75, chest: [0, 6, 4], tilt: 8, lid: [.12, .3, -8] }, { t: 1.0, tilt: 9 }], { hold: 1, until: .9 }) }
      for (let n = 0; n < 4; n++) {
        if (e) { // somebody has given him a fright. That helps. Or it does not
          fright = fright === 'worse' || r() < .5 ? 'cure' : 'worse'; this.emit('fright', { name: fright, strength: .8 }); eyes(this, [0, 0, -9], 1); this.focus = 'user'; B.stagger(0, 0, .1); S.deaf = true
          if (fright === 'worse') { for (const k of [1.35, 1.1, 1.6]) { this.cue(.01, () => hic(k)); yield* act(S, one(Math.min(1.4, k)), { hold: 1, until: .44, rate: 1 }) } e = null; S.deaf = false }
          else { yield* act(S, [{ t: .12, m: 'hit', hip: [-.08, 0, .01], ...feet(0), chest: [0, -15, 0], hL: ['c', .26, .54, .10], hR: ['c', .26, .54, .10], aL: UP, aR: UP, gL: OPEN, gR: OPEN, uL: [0, 14], uR: [0, 14], sn: 2.4 }, { t: .55, chest: [0, -11, 0] }], { hold: 1, until: .6 }); S.deaf = false; break } }
        // breath in, as much as goes in, and not a gram of it out again
        const T = 1.5; w.breathe?.('in', .4); this.emit('holdBreath', { duration: T, strength: .6 }); if (n < 2) beat(this, 'hold'); const X = i => (i % 2 ? 1 : -1) * (1 + i * .35)
        eyes(this, [0, 0, -4], .1); this.focus = () => this.pointer() || this.user(); e = yield* act(S, [{ t: .42, chest: [0, -16, 0], uL: [-6, 22], uR: [-6, 22], puff: 1.3, plate: 16, hip: [0, 0, .005], ...feet(0), hL: ['c', .02, .60, -.34], hR: ['c', .02, .60, -.34], aL: 0, aR: 0, gL: FIST, gR: FIST, tilt: 0, lid: [.8, .6, 0] }, { t: .62, lid: [0, 0, -6] }, ...Array.from({ length: 9 }, (_, i) => ({ t: .68 + i * .085, chest: [X(i), -16 - i * .3, X(i) * .8], uL: [-6, 22 + i * .5], uR: [-6, 22 + i * .5] })), { t: T, chest: [0, -19, 0], uL: [-6, 27], uR: [-6, 27], lid: [0, 0, -10] }], { hold: 1, until: T, rate: 1 })
        if (e) { this.emit('splutter', { strength: .8 }); w.breathe?.('burst', .22); continue }
        w.breathe?.('out', .6); this.emit('exhale', { strength: .5, duration: .6 }); break }
      // is it gone? He listens into himself: left, right
      this.focus = [-3, 1.7, 2]; eyes(this, [.1, .05, -3], .7); e = yield* act(S, [{ t: .32, chest: [0, 17, 0], uL: [4, -8], uR: [4, -8], puff: -.4, plate: 0, ...low, aL: 0, aR: 0, gL: CLAW, gR: CLAW, hip: [-.03, 0, -.12] }, { t: .62, chest: [-10, 10, 4], hip: [-.03, .04, -.10] }, { t: 1.05, chest: [10, 10, -4], hip: [-.03, -.04, -.10] }], { hold: 1, until: 1.0, on: [[.58, () => { this.focus = [3, 1.7, 2] }]] })
      this.focus = 'user'; eyes(this, [.40, .28, 0]); beat(this, 'gone'); S.deaf = true; yield* act(S, [{ t: .36, ...hipsKey, chest: [0, -11, 0], uL: [0, 6], uR: [0, 6], hip: [0, 0, 0], tilt: 6 }, { t: .95, chest: [0, -12, 2], tilt: 8 }], { hold: 1, until: .95 })
      // of course it is not
      this.cue(.02, () => hic(.45)); eyes(this, [0, 0, -9], 1); yield* act(S, [{ t: .08, m: 'hit', uL: [0, 22], uR: [0, 22], ...feet(.035), hip: [0, 0, .05], tilt: 0, sn: 2.6 }, { t: .19, m: 'hit', uL: [0, 2], uR: [0, 2], ...feet(0), hip: [0, 0, -.05] }, { t: .8, ...feet(0) }], { hold: 1, until: .6 }); this.focus = [2.2, 3, 2.4]; eyes(this, [.2, .1, 0]); beat(this, 'last'); yield .7
    } finally { K.end() } },

  // He catches the pointer. He is quite sure of it. Lines at: got, empty
  *grab() {
    const B = this.b, w = this.w, r = this.r; let P0 = null, held = false
    const far = () => { const m = w.mouse, k = w.l.ppm; return P0 ? Math.hypot(m.x - P0[0], m.y - P0[1]) / k : 0 }, S = hear(this, { move(m, sp, dt, S) { if (held && far() > .45 && !S.deaf) S.ev = { fled: 1 } } })
    this.focus = () => this.pointer() || this.user(); B.look.quick = 16; B.take('front', -86); { const t = this.t + 8; yield () => this.pointer() || this.t > t } if (!this.pointer()) return
    for (let n = 0; n < 3; n++) {
      // like a cat: low, quite still, only the back end is moving
      const p0 = this.pointer() || [0, 1.5, 1.5], H = p0[0] < B.root[0] ? 'R' : 'L', o = H === 'R' ? 'L' : 'R', g = H === 'L' ? 1 : -1; eyes(this, [.40, .26, 6], .08); held = false; P0 = null; S.deaf = false
      yield* act(S, [{ t: .34, hip: [-.10, 0, -.17], pel: [0, 12, 0], chest: [g * 10, 24, 0], ['h' + H]: ['c', .16, .54, -.16], ['h' + o]: ['c', .34, .34, -.22], ['g' + H]: CLAW, ['g' + o]: CLAW, ['e' + H]: [-.5, 1, -.2], uL: [4, 6], uR: [4, 6] }, ...[0, 1, 2, 3].map(i => ({ t: .50 + i * .12, hip: [-.10, i % 2 ? .035 : -.035, -.175], pel: [i % 2 ? 6 : -6, 12, i % 2 ? 3 : -3] })), { t: 1.05, hip: [-.12, 0, -.20], chest: [g * 14, 24, 0] }], { hold: 1, until: 1.0 })
      const m = w.mouse, q = w.point(m.x, m.y, .46), d = clamp(Math.sign(q[0] - B.root[0]) * Math.max(0, Math.abs(q[0] - B.root[0]) - .62), w.edge(-1, .4) + .55 - B.root[0], w.edge(1, .4) - .55 - B.root[0]) * .9, c = [B.root[0] + d * .8 + g * .30, 1.40, B.root[1] + .06], v = sub(q, c), k = Math.min(1, .64 / len(v)), a = [c[0] + v[0] * k - g * .05, clamp(c[1] + v[1] * k + .10, .80, 1.98), Math.max(.42, c[2] + v[2] * k)]; P0 = [m.x, m.y]; S.deaf = true; this.emit('snatch', { nth: n + 1, strength: .8 }); if (Math.abs(d) > .1) B.stagger(clamp(d, -.5, .5), .06, 1.5)
      yield* act(S, [{ t: .07, chest: [g * 18, 20, 0], hip: [-.12, 0, -.21] }, { t: .19, m: 'hit', ['h' + H]: ['w', ...a], ['a' + H]: ['w', v[0], v[1], v[2] + .3, 0, -.6, 1], ['g' + H]: OPEN, chest: [-g * 24, 14, 0], pel: [-g * 8, 6, 0], hip: [.05, 0, -.08], sn: 3 }, { t: .25, m: 'hit', ['g' + H]: FIST, sn: 3 }, { t: .55, ['h' + H]: ['w', a[0], a[1] - .02, a[2]], ['g' + H]: FIST, sn: 1.2 }, ...(far() > .5 && n < 2 ? [] : [0, 1, 2].map(i => ({ t: .64 + i * .09, ['h' + H]: ['w', a[0] - g * (i % 2 ? 0 : .05), a[1] - (i % 2 ? .02 : .04), a[2]], chest: [-g * (i % 2 ? 24 : 16), 12, 0] })))], { hold: 1, until: .5 + (n > 1 ? .3 : 0),  rate: 1, on: [[.22, () => this.emit('clank', { strength: .3 })]] })
      S.deaf = false; if (far() > .5 && n < 2) { // too slow. That one did not count
        eyes(this, [.1, .05, -4], .6); yield* act(S, [{ t: .26, ['h' + H]: ['c', .38, .34, -.16], hip: [0, 0, -.06], chest: [0, 8, 0], tilt: 7 }, { t: .55, tilt: 8 }], { hold: 1, until: .5 }); continue }
      // the closed fist goes to his chest, the other hand comes over it, and he looks at you as if he had caught a lion
      held = true; const F = [.36, .10, -.27], G = { ['h' + H]: ['c', ...F], ['g' + H]: FIST, ['e' + H]: [-.1, 1, -.5], ['a' + H]: ['c', .2, -.75, .6, 0, -.3, -1] }; this.emit('caught', { name: 'pointer', strength: .7 }); this.focus = () => B.rig.at('hand_' + H); eyes(this, [0, 0, -5], .9)
      let e = yield* act(S, [{ t: .34, ...G, hip: [0, 0, -.05], chest: [0, 10, 0], pel: [0, 2, 0], sn: 1.3 }, { t: .6, ...G, ['h' + o]: ['c', .43, .06, -.20], ['e' + o]: [.0, 1, -.35], ['g' + o]: LOOSE, ['a' + o]: ['c', .3, -.9, .1, -.2, 0, -1] }], { hold: 1, until: .55 })
      if (!e) { this.focus = 'user'; eyes(this, [.42, .30, 0]); beat(this, 'got'); e = yield* act(S, [{ t: .3, chest: [0, -9, 3], uL: [0, 8], uR: [0, 8], tilt: 7 }, { t: .55, chest: [-4, -10, 4], tilt: 9 }, { t: .8, chest: [4, -9, -2], tilt: 5 }, { t: 1.15, chest: [0, -10, 3], tilt: 8 }], { hold: 1, until: 1.1 }) }
      const look = () => add(B.rig.at('hand_' + H), [0, .10, 0]), show = { ['h' + H]: ['c', .46, .22, .02], ['e' + H]: [-.1, .9, -.9], ['a' + H]: ['c', .1, -.1, 1, -1, .1, .1] }
      if (e?.h) { // a click: he drops it, whatever it was
        eyes(this, [0, 0, -9], 1); this.focus = look; held = false; yield* act(S, [{ t: .10, m: 'hit', ['g' + H]: OPEN, ['g' + o]: OPEN, ['h' + H]: ['c', .36, .30, -.02], ['h' + o]: ['c', .36, .40, .0], chest: [0, -8, 0], uL: [0, 14], uR: [0, 14], sn: 2.6 }, { t: .4, chest: [0, 6, 0] }], { hold: 1, until: .4, rate: 1 }) }
      else if (e?.fled) { // there it goes! And what is this in his hand, then?
        held = false; this.focus = 'pointer'; eyes(this, [0, 0, -9], 1); B.look.hz = 3.4; yield* act(S, [{ t: .14, m: 'hit', chest: [0, -4, 0], uL: [0, 10], uR: [0, 10], tilt: 0, sn: 2 }, { t: .5, chest: [0, 3, 0] }], { hold: 1, until: .42 }); this.focus = look; yield* act(S, [{ t: .3, ...show, ['g' + H]: FIST, ['h' + o]: ['c', .16, .46, -.38], ['a' + o]: 0, chest: [0, 10, 0] }], { hold: 1, until: .32 }); this.focus = 'pointer'; yield .3; this.focus = look; B.look.hz = null }
      // one finger. And one more
      const gr = v => [v[0] ? 0 : 1, v[1] ? 0 : 1, v[2] ? 0 : 1, v[3] ? 0 : 1, v[4] ? 0 : 1]; held = false; this.focus = look; if (!e?.h) { eyes(this, [.3, .2, 0], .1); yield* act(S, [{ t: .36, ...show, ['g' + H]: FIST, ['h' + o]: ['c', .18, .46, -.36], ['g' + o]: LOOSE, ['a' + o]: 0, chest: [0, 13, 0], uL: [0, 0], uR: [0, 0], tilt: 0 }, { t: .62, ['g' + H]: gr([0, 1, 0, 0, 0]), tilt: 9 }, { t: .95, tilt: -8, ['g' + H]: gr([0, 1, 1, 0, 0]) }], { hold: 1, until: .95, on: [[.5, () => this.emit('tick', { strength: .3 })], [.8, () => this.emit('tick', { strength: .3 })]] }) }
      const palm = { ['h' + H]: ['c', .40, .42, .06], ['e' + H]: [-.1, 1, -.7], ['a' + H]: ['c', .1, .15, 1, 1, 0, 0], ['g' + H]: OPEN }, back = { ...palm, ['a' + H]: ['c', .1, .15, 1, -1, .2, 0] }; this.emit('empty', { strength: .6 }); eyes(this, [0, 0, -5], .95); yield* act(S, [{ t: .2, m: 'hit', ...palm, chest: [g * 4, 2, 0], tilt: 0, sn: 1.8 }, { t: .5, ...palm }, { t: .72, ...back }, { t: .9, ...back, tilt: 8 }, { t: 1.1, ...palm }, { t: 1.3, ...palm, tilt: -7 }], { hold: 1, until: 1.3 })
      this.focus = 'pointer'; B.look.hz = 2.2; yield .5; eyes(this, [.44, .10, 0]); beat(this, 'empty'); yield* act(S, [{ t: .3, chest: [0, 3, 0], uL: [2, -7], uR: [2, -7], ['h' + H]: ['c', .22, .46, -.36], ['a' + H]: 0, ['g' + H]: LOOSE, tilt: 11 }, { t: .8, tilt: 12 }], { out: .5, on: [[.15, () => this.emit('sigh', { strength: .4 })]] }); return } },

  // Something small with wings. The pointer frightens it, a click on it brings it down. Lines at: where, ow, you, respect
  *fly() {
    const br = this, B = this.b, w = this.w, r = this.r, K = new Kit(this), s0 = r() < .5 ? -1 : 1, G = new THREE.Group(), dark = metal('#1b1714', .3, .5), wing = new THREE.MeshBasicMaterial({ color: '#fff8e4', transparent: true, opacity: .8, side: THREE.DoubleSide, toneMapped: false, depthWrite: false })
    const body = new THREE.Mesh(new THREE.SphereGeometry(.026, 14, 10), dark), head = new THREE.Mesh(new THREE.SphereGeometry(.017, 12, 8), metal('#c2261c', .25, .3)), W = [1, -1].map(q => { const g = new THREE.CircleGeometry(.036, 14); g.scale(.62, 1, 1); g.translate(0, .036, 0); const m = new THREE.Mesh(g, wing); m.userData.light = 1; m.position.set(q * .008, .014, -.004); G.add(m); return m }); body.scale.set(.85, .85, 1.35); head.position.z = .040; G.add(body, head); K.add(G); G.traverse(m => m.layers.disable(3)); G.scale.setScalar(w.tall ? 2.2 : 1.8)
    const F = { s: new Spring([w.edge(s0, .7) + s0 * .3, 1.75, .7], 1.5, .62), goal: () => [0, 1.6, .9], air: 1, t: 0, yaw: 0 }; G.position.set(...F.s.x); const p = () => [G.position.x, G.position.y, G.position.z], onHead = () => add(B.rig.at('head'), rot(B.rig.frame('head'), [.045, .29, .02])), kick = v => { for (let i = 0; i < 3; i++) F.s.v[i] += v[i] }
    K.on = dt => { F.t += dt; const g = F.goal(F.t), was = [...F.s.x]; if (F.hold) F.s.x = [...g]; else if (F.drop) { F.s.v[1] -= 5 * dt; F.s.x = F.s.x.map((x, i) => x + F.s.v[i] * dt); if (F.s.x[1] < .035) { F.s.x[1] = .035; F.s.v = [0, 0, 0] } } else F.s.step(g, dt, F.hz || 1.5); const a = F.air, x = F.s.x, j = .045 * a; G.position.set(x[0] + j * noise(F.t * 7, 3), x[1] + j * noise(F.t * 8, 4), x[2] + j * noise(F.t * 6, 5)); const v = sub(x, was); if (len(v) > 1e-4 && a) F.yaw = Math.atan2(v[0], v[2]); G.rotation.set(F.belly ? Math.PI : -.3 * a, F.yaw, F.belly ? Math.sin(F.t * 30) * .15 : .5 * noise(F.t * 5, 6) * a); W.forEach((m, i) => { m.rotation.z = (i ? 1 : -1) * (a ? .9 + .75 * Math.sin(F.t * 74) : F.belly ? 1.4 : .35); m.rotation.x = a ? 0 : -1.0 }); G.visible = !F.hidden }
    const S = hear(this, { max: 4, move: (m, sp) => { if (!m.in || F.drop || F.hidden || F.belly || F.leave) return; const q = w.screen(p()), dx = (q[0] - m.x) / q[2], dy = (m.y - q[1]) / q[2], d = Math.hypot(dx, dy) || .01; if (d < .22 && sp > .15) { if (F.hold) { S.ev = { flew: 1 } } else kick([dx / d * .55, dy / d * .4, .06]) } },
      thing: px => { if (!F.drop && !F.hidden && !F.belly && near(br, p(), px, .20)) { S.down = true; S.ev = { down: 1 }; F.drop = true; F.hold = false; F.air = 0; F.belly = true; F.s.v = [r.in(-.3, .3), .5, Math.max(.2, 1.0 - G.position.z)]; br.emit('buzz', { on: false }); br.emit('flyDown', { strength: .7 }); return true } } })
    const watch = () => { this.focus = p; B.look.quick = 18; B.look.hz = 2.9 }
    // the visitor hits him while he is hunting: that is where it must be
    function* slap(e) { if (!e?.h) return; const h = e.h, kind = h.part.split('_')[0], H = h.part.endsWith('_L') ? 'R' : h.part.endsWith('_R') ? 'L' : h.p[0] < B.rig.at('spine_03')[0] ? 'R' : 'L', g = H === 'L' ? 1 : -1, low = kind === 'leg', q = [h.p[0] + g * .10, h.p[1] - .02, h.p[2] + .07], A = ['w', -g * .9, .35, 0, -g * .2, 0, -1]; br.focus = 'user'; eyes(br, [0, 0, -7], .9); yield .06; br.focus = () => h.p
      yield* act(S, [{ t: .16, ['h' + H]: ['w', q[0] + g * .2, q[1] + .12, q[2] + .22], ['g' + H]: OPEN, ['a' + H]: A, chest: [0, low ? 34 : 10, 0], hip: [-.03, 0, low ? -.2 : -.06], sn: 1.7 }, { t: .26, m: 'hit', ['h' + H]: ['w', ...q], sn: 2.8 }, { t: .55, ['h' + H]: ['w', ...q] }, { t: .8, ['h' + H]: ['w', q[0] + g * .12, q[1] + .04, q[2] + .13], tilt: 8 }], { hold: 1, until: .8, rate: 1, on: [[.24, () => { br.emit('clank', { strength: .6 }); B.push.spine.v[0] += .8 }]] }); br.focus = p }
    function* felled() { // the visitor has it. He looks at it, he looks at you. Respect
      S.deaf = true; br.focus = p; eyes(br, [0, 0, -6], 1); yield* act(S, [{ t: .3, ...fronts, aL: 0, aR: 0, chest: [0, 12, 0], hip: [-.04, 0, -.08] }, { t: .8, chest: [clamp((G.position.x - B.root[0]) * 30, -20, 20), 34, 0], hip: [-.08, 0, -.16], hL: ['c', .30, .44, -.40], hR: ['c', .30, .44, -.40] }, { t: 1.2, tilt: 8 }], { hold: 1, until: 1.15 })
      br.focus = 'user'; eyes(br, [.05, .02, -6], .8); beat(br, 'respect'); yield* act(S, [{ t: .35, chest: [0, 4, 3], hip: [0, 0, -.04], hR: ['c', .46, .32, -.04], eR: [-.1, 1, -.6], gR: THUMB, aR: ['c', 1, -.2, .1, 0, -1, 0], tilt: 9 }, { t: .95, tilt: 9 }], { hold: 1, until: .9 })
      // it was only resting
      F.drop = F.belly = false; F.air = 1; F.leave = true; F.hz = .9; F.goal = () => [w.edge(-s0, 1) - s0 * .6, 2.3, 1.2]; F.s.v = [0, 3.4, .4]; br.emit('flyUp', { strength: .8 }); br.emit('buzz', { on: true, strength: .7 }); br.focus = p; eyes(br, [0, 0, -9], 1)
      yield* act(S, [{ t: .12, m: 'hit', chest: [0, -14, 0], hip: [-.07, 0, -.03], hR: ['c', .30, .56, .02], hL: ['c', .30, .56, .02], gL: OPEN, gR: OPEN, aR: UP, aL: UP, uL: [0, 12], uR: [0, 12], sn: 2.2 }, { t: .8, chest: [0, -6, 0], aL: 0, aR: 0 }], { out: .5, hold: 0 }); yield .3 }
    try {
      this.emit('buzz', { on: true, strength: .7 }); watch(); eyes(this, [.05, .02, -3], .5); B.take('front', -86); const c = () => [B.root[0], 1.62, B.root[1]]; F.goal = t => { const a = t * 2.6 * s0, k = c(); return [k[0] + .52 * Math.cos(a), k[1] + .12 * Math.sin(t * 3.7), k[2] + .52 + .22 * Math.sin(a)] }
      let e = yield* act(S, [{ t: .5, hL: ['c', .22, .46, -.30], hR: ['c', .22, .46, -.30], gL: LOOSE, gR: LOOSE, chest: [0, 4, 0] }, { t: 1.0, hip: [-.02, .05, -.06], chest: [0, -4, -3] }, { t: 1.5, hip: [-.02, -.05, -.05], chest: [0, 0, 4] }], { hold: 1, until: 1.5, on: [[.6, () => beat(this, 'where')]] })
      if (S.down) return yield* felled(); yield* slap(e); if (S.down) return yield* felled()
      // both hands, very slowly, and then
      F.goal = () => [B.root[0] + s0 * .10, 1.18, .98]; F.hz = 2.2; const palm = { L: ['w', .1, .95, .3, -1, 0, 0], R: ['w', -.1, .95, .3, 1, 0, 0] }, out = (o, dy = 0) => { const q = p(); const x = clamp(q[0], B.root[0] - .22, B.root[0] + .22), y = clamp(q[1], .98, 1.36), z = clamp(q[2] - .03, .70, .80); return { hL: ['w', x + o, y - .10 + dy, z], hR: ['w', x - o, y - .10 + dy, z] } }
      eyes(this, [.34, .22, 6], .1); e = yield* act(S, [{ t: .45, ...out(.36), aL: palm.L, aR: palm.R, gL: OPEN, gR: OPEN, eL: [-.1, 1, -.3], eR: [-.1, 1, -.3], hip: [-.03, 0, -.12], chest: [0, 13, 0] }, { t: .8, ...out(.40), hip: [-.04, 0, -.14] }], { hold: 1, until: .8 }); if (S.down) return yield* felled(); if (e?.h) yield* slap(e)
      { const a = out(.36), b = out(.075), z = -s0 * 2.4; yield* act(S, [{ t: .04, ...a, aL: palm.L, aR: palm.R }, { t: .15, m: 'hit', ...b, sn: 3.2 }, { t: .5, ...b, sn: 1.4 }], { hold: 1, until: .45, rate: 1, on: [[.10, () => { kick([z, 3.2, -.2]); const k = c(); F.goal = () => [k[0] - s0 * .30, 1.95, .75] }], [.14, () => { this.emit('clap', { strength: .9 }); this.emit('shake', { strength: .22 }); w.letters?.jump(true, .2, 2) }]] }) }
      // carefully: nothing. The buzzing has stopped, too
      this.focus = () => hands(B); eyes(this, [.2, .1, 0], .2); F.goal = onHead; F.hz = 2.6; e = yield* act(S, [{ t: .30, hL: ['c', .42, .10, -.12], hR: ['c', .42, .10, -.12], aL: ['c', .6, 0, .8, 0, -1, .2], aR: ['c', .6, 0, .8, 0, -1, .2], chest: [0, 12, 0], hip: [0, 0, -.06] }, { t: .6, hL: ['c', .42, .17, -.14], hR: ['c', .42, .17, -.14], aL: ['c', .8, .1, .4, 0, -.2, 1], aR: ['c', .8, .1, .4, 0, -.2, 1], gL: OPEN, gR: OPEN }], { hold: 1, until: .62 }); if (S.down) return yield* felled()
      F.hold = true; F.air = 0; F.yaw = 0; this.emit('buzz', { on: false }); this.emit('buzzLand', { strength: .2 }); if (e?.h) yield* slap(e)
      // he feels it. Only his eye moves, up
      B.look.up = 1.5; B.look.quick = null; B.look.hz = 1.6; this.focus = () => add(B.rig.at('head'), [0, .62, .62]); eyes(this, [0, .25, 0], .15); e = yield* act(S, [{ t: .35, ...fronts, aL: 0, aR: 0, chest: [0, 3, 0] }, { t: .55, hip: [0, 0, -.05] }, { t: 1.15, hR: ['h', .06, -.34, .42], eR: [0, 1, .1], gR: FLAT, aR: ['h', 0, .9, .3, 0, .3, -1], hip: [-.02, .02, -.17], chest: [0, 9, 0] }, { t: 1.4, hR: ['h', .06, -.36, .45], hip: [-.02, .02, -.18] }], { hold: 1, until: 1.38 }); if (S.down) return yield* felled(); const off = () => { F.hold = false; F.air = 1; kick([s0 * 2.2, 2.4, .8]); const k = c(); F.goal = () => [k[0] + s0 * .55, 1.7, .9]; F.hz = 1.7; this.emit('buzz', { on: true, strength: .7 }) }
      if (e) off(); if (e?.h) yield* slap(e)
      if (!e?.flew) { yield* act(S, [{ t: .09, m: 'hit', hR: ['h', .05, -.09, .285], aR: ['h', 0, 1, .02, 0, 0, -1], gR: FLAT, hip: [-.02, 0, -.21], chest: [0, 15, 0], sn: 3.4 }, { t: .34, hR: ['h', .05, -.10, .285], chest: [0, 18, 0], sn: 1.2 }], { hold: 1, until: .34, rate: 1, on: [[.05, () => { if (F.hold) off() }], [.08, () => { this.emit('clank', { strength: 1 }); this.emit('swatSelf', { strength: 1 }); this.emit('shake', { strength: .25 }); B.push.bump.v[0] -= .8; B.push.neck.v[2] += 1.8; this.spiral = 1; B.look.up = null }]] }); beat(this, 'ow') }
      B.look.up = null; eyes(this, [.1, .1, 0], .5); yield* act(S, [{ t: .3, chest: [0, 9, 9], hR: ['c', .20, .50, -.24], aR: 0, gR: LOOSE, head: [0, 6, -12], hip: [0, .04, -.07] }, { t: .62, chest: [0, 7, -8], head: [0, 6, 12], hip: [0, -.04, -.06] }], { hold: 1, until: .62 }); this.spiral = 0; if (S.down) return yield* felled(); B.blink(2)
      // and where does it go? To its friend
      const q = this.pointer(); F.leave = true; F.hz = 1.25; F.goal = q ? () => { const u = this.pointer() || q; return [u[0], u[1], 1.45] } : () => [w.edge(s0, 1) + s0 * .5, 2.2, 1]; watch(); { const t = this.t + 2; let n = 0; yield () => { if (S.down || this.t > t) return true; const g = F.goal(0); return len(sub(F.s.x, g)) < .10 && ++n > 6 } } if (S.down) { F.leave = false; return yield* felled() }
      this.emit('buzz', { on: false }); F.hidden = true; if (!q) { this.focus = 'user'; yield .6; return }
      this.focus = 'pointer'; eyes(this, [.46, .30, 8], .06); beat(this, 'you'); const own = { hR: ['h', .20, -.40, .02], aR: ['h', .12, 1, .30, -1, .1, 0], eR: [-.1, 1, -.5], gR: TWO }, u = this.pointer() || q, d = unit(sub(u, [B.root[0], 1.45, .3])), you = { hR: ['w', B.root[0] + d[0] * .5 - .06, clamp(1.40 + d[1] * .4, 1.05, 1.75), .72], aR: ['w', d[0], d[1], d[2] + .3, 0, -1, 0] }
      yield* act(S, [{ t: .4, ...own, chest: [0, 13, 0], hip: [.02, 0, -.09] }, { t: .66, ...own }, { t: .86, m: 'hit', ...you, chest: [clamp(d[0] * 20, -14, 14), 20, 0], hip: [.05, 0, -.10], sn: 1.8 }, { t: 1.5, ...you, tilt: 6 }], { out: .5 })
    } finally { this.emit('buzz', { on: false }); K.end() } },

  // Something has fallen out of him. It is put back where it surely came from. Something else falls out. Lines at: what, right, more
  *screw() {
    const br = this, B = this.b, w = this.w, r = this.r, K = new Kit(this), steel = metal('#cfd3da', .28, .95), dark = metal('#3a3d45', .4, .9), M = []; let nth = 0
    const bolt = () => { const g = new THREE.Group(); g.add(at(new THREE.Mesh(new THREE.CylinderGeometry(.050, .050, .042, 6), steel), 0, .050, 0), at(new THREE.Mesh(new THREE.CylinderGeometry(.024, .021, .115, 14), dark), 0, -.028, 0)); for (let i = 0; i < 4; i++) g.add(at(new THREE.Mesh(new THREE.TorusGeometry(.0245, .0045, 6, 16), steel), 0, -.004 - i * .021, 0, Math.PI / 2 + .12)); g.name = 'screw'; return g }
    const nut = () => { const g = new THREE.Group(), m = new THREE.Mesh(new THREE.TorusGeometry(.040, .017, 8, 6), steel); m.rotation.x = Math.PI / 2; g.add(m); g.name = 'washer'; return g }
    const coil = () => { const g = new THREE.Group(), c = new THREE.CatmullRomCurve3(Array.from({ length: 41 }, (_, i) => new THREE.Vector3(.032 * Math.cos(i * .95), -.07 + i * .0035, .032 * Math.sin(i * .95)))); g.add(new THREE.Mesh(new THREE.TubeGeometry(c, 90, .008, 6), steel)); g.name = 'spring'; return g }
    const drop = (g, p, v) => { K.add(g); g.scale.setScalar(1.55); g.position.set(...p); const o = { g, p: [...p], v, w: r.in(7, 13) * r.pick([-1, 1]), a: 0, low: g.name === 'screw' ? .07 : g.name === 'spring' ? .058 : .028, n: 0, free: true, x0: w.edge(-1, .5) + .30, x1: w.edge(1, .5) - .30 }; M.push(o); this.emit(g.name === 'screw' ? 'screwDrop' : 'partDrop', { name: g.name, nth: ++nth, strength: .5 }); return o }
    K.on = dt => { for (const o of M) { if (!o.free) continue; o.v[1] -= 6.5 * dt; o.p = o.p.map((x, i) => x + o.v[i] * dt); if (o.p[0] < o.x0 || o.p[0] > o.x1) { o.p[0] = clamp(o.p[0], o.x0, o.x1); o.v[0] *= -.4 } if (o.p[2] > .46) { o.p[2] = .46; o.v[2] = 0 } if (o.p[1] < o.low) { o.p[1] = o.low; if (o.v[1] < -.35) this.emit('clink', { name: o.g.name, nth: ++o.n, strength: clamp(-o.v[1] / 5) }); o.v = [o.v[0] * .55, o.v[1] < -.35 ? o.v[1] * -(o.g.name === 'spring' ? .62 : .38) : 0, o.v[2] * .5]; o.w *= .55 } o.a += o.w * dt; o.g.position.set(...o.p); o.g.rotation.set(o.g.name === 'washer' ? 0 : Math.PI / 2, o.g.name === 'washer' ? 0 : o.a * .3, o.g.name === 'washer' ? o.a * .2 * Math.min(1, o.p[1] * 8) : o.a) } }
    const from = (f, o, u, s) => B.rig.chestPoint([f, o, u], s), extra = () => { const s = r.pick(['L', 'R']); drop(r() < .5 ? nut() : coil(), from(.20, .16, -.12, s), [(s === 'L' ? 1 : -1) * r.in(.1, .4), .7, r.in(.35, .6)]); B.push.spine.v[2] += .5 }
    const S = hear(this, { max: 5, poke: h => { if (!h) return false; if (M.length < 7) extra(); S.ev = { h }; return true } }), rack = o => ({ hR: ['c', .06, .46, -.40], gR: LOOSE, aR: 0, hL: ['c', .10, .44, -.44], gL: LOOSE, aL: 0, ...o })
    try {
      this.focus = 'user'; B.take('front', -86); yield* act(S, [{ t: .4, ...rack(), chest: [0, -3, 0] }], { hold: 1, until: .5 })
      const A = drop(bolt(), from(.21, .20, .02, 'R'), [-.62, 1.7, .25]); B.push.spine.v[1] += .5; const bit = () => A.g.getWorldPosition(new THREE.Vector3()).toArray(); eyes(this, [0, 0, -8], 1); yield .34; this.focus = bit; B.look.quick = 14; beat(this, 'what')
      yield* act(S, [{ t: .22, chest: [0, 6, 0], hip: [-.04, 0, -.05], uL: [0, 10], uR: [0, 10] }, { t: .6, chest: [0, 16, 0], tilt: 8 }], { hold: 1, until: .62 })
      // down to it. It is a long way for somebody of his build
      S.deaf = true; const p = () => [A.p[0], A.p[1] + .14, A.p[2] - .02]; { const x = A.p[0] + .30; B.root[0] = clamp(x, w.edge(-1, .5) + .68, w.edge(1, .5) - .68); B.root[1] = clamp(A.p[2] - .46, -.1, .45); yield this.soon(.8) }
      const q = p(); eyes(this, [.1, .1, 0], .4); yield* act(S, [{ t: .42, hip: [-.16, 0, -.34], pel: [0, 26, 0], chest: [6, 40, 0], uL: [0, 0], uR: [0, 0], hR: ['w', q[0], q[1] + .22, q[2]], eR: [-.4, 1, .2], gR: CLAW, aR: ['w', 0, -1, .1, .3, 0, -1], hL: ['c', .20, .42, -.34] }, { t: .66, hip: [-.19, 0, -.42], pel: [0, 30, 0], chest: [8, 46, 0], hR: ['w', ...q], sn: 1.3 }, { t: .84, hR: ['w', ...q], gR: [.7, .6, .75, .9, .95] }], { hold: 1, until: .84 })
      A.free = false; { const b = w.bot.bones['hand_R']; b.attach(A.g); at(A.g, -.055, .19, .012, 0, 0, Math.PI) } this.emit('tick', { strength: .3 })
      // what is it, and which hole does it belong to
      const hold = { hR: ['c', .40, .22, .02], eR: [-.1, 1, -.6], aR: ['c', .15, .1, 1, -.5, -.7, 0], gR: [.7, .6, .75, .9, .95] }; eyes(this, [.2, .15, 0], .1); S.deaf = false; yield* act(S, [{ t: .45, ...hold, hip: [0, 0, -.05], pel: [0, 2, 0], chest: [0, 6, 0], hL: ['c', .10, .44, -.44], sn: 1.2 }, { t: .8, ...hold, tilt: 12 }], { hold: 1, until: .82 })
      const poke = function* (g, a, name, n) { br.emit('screwTry', { name, nth: n, strength: .4 }); yield* act(S, [{ t: .30, ...a }, { t: .42, m: 'hit', ...g, sn: 2 }, { t: .54, ...a }, { t: .66, m: 'hit', ...g, sn: 2 }, { t: .78, ...g }], { hold: 1, until: .74, on: [[.42, () => br.emit('tick', { strength: .4 })], [.66, () => br.emit('tick', { strength: .4 })]] }) }
      this.focus = [B.root[0] - 1.4, 2.1, 2.2]; eyes(this, [.15, .1, 0], .3); yield* poke({ hR: ['h', .10, -.375, .05], aR: ['h', 0, 1, 0, .2, 0, -1], eR: [-.1, 1, -.1], tilt: -9 }, { hR: ['h', .12, -.44, .04], aR: ['h', 0, 1, 0, .2, 0, -1], eR: [-.1, 1, -.1], tilt: -6 }, 'wrong', 1) // in the ear? No
      this.focus = bit; eyes(this, [.1, .05, -4], .3); yield* act(S, [{ t: .28, ...hold, tilt: 6, chest: [0, 10, 0] }], { hold: 1, until: .3 })
      const hole = ['c', .355, -.36, .06], out = ['c', .43, -.33, .08], in_ = { aR: ['c', -1, -.35, -.1, 0, 0, -1], eR: [.2, 1, -.5] }; yield* poke({ hR: hole, ...in_, chest: [0, 8, 0], tilt: 6 }, { hR: out, ...in_, chest: [0, 8, 0], tilt: 6 }, 'right', 2)
      this.emit('screwTurn', { strength: .5, duration: .6 }); S.deaf = true; yield* act(S, [0, 1, 2].flatMap(i => [{ t: .02 + i * .22, hR: hole, eR: [.2, 1, -.9], sn: 1.6 }, { t: .14 + i * .22, m: 'hit', hR: ['c', .345, -.36, .05], eR: [.2, .7, .2], sn: 1.8 }]), { hold: 1, until: .64 }); S.deaf = false
      { const b = w.bot.bones['spine_03']; b.attach(A.g); K.list.includes(A.g); A.g.visible = false } this.emit('ting', { strength: .5 })
      this.focus = 'user'; eyes(this, [.42, .30, 0], .6); beat(this, 'right'); const n0 = M.length; yield* act(S, [{ t: .32, ...hipsKey, chest: [0, -11, 3], hip: [0, 0, 0], tilt: 8, uL: [0, 5], uR: [0, 5] }, { t: .8, chest: [0, -12, 3], tilt: 9 }], { hold: 1, until: .82 })
      // and there goes the next one
      S.deaf = true; if (M.length === n0) drop(coil(), from(.19, .22, -.16, 'L'), [.42, 1.3, .28]); const Z = M.at(-1); yield .30; eyes(this, [0, 0, -9], .9); yield .28; this.focus = () => [...Z.p]; B.look.hz = 1.6; yield .75
      this.focus = 'user'; B.look.hz = null; beat(this, 'more'); yield .4
      // a foot is a big thing. Whoever stands on it has not lost it
      const f = Z.p, s = f[0] < B.root[0] ? 'R' : 'L', o = s === 'R' ? 'L' : 'R', F = B.standKey(s), G = B.standKey(o), g = s === 'L' ? 1 : -1, fx = clamp(f[2] - B.root[1] - .04, .05, .46), fl = clamp((f[0] - B.root[0]) * 1, -.42, .42); this.focus = [B.root[0] - g * 2, 2.6, 3]; eyes(this, [.3, .2, 0]); this.emit('whistle', { strength: .4 })
      yield* act(S, [{ t: .28, ['f' + s]: [(F[0] + fx) / 2, (F[1] + fl) / 2, .12, F[3], 10], ['f' + o]: G, hip: [.02, -g * .10, -.05], chest: [0, -2, g * 3] }, { t: .46, m: 'hit', ['f' + s]: [fx, fl, 0, F[3], 0], ['f' + o]: G, hip: [.06, -g * .02, -.10], sn: 1.8 }, { t: 1.3, ['f' + s]: [fx, fl, 0, F[3], 0], ['f' + o]: G, tilt: 8 }], { hold: 1, until: 1.35, on: [[.45, () => { this.emit('step', { side: s, strength: .4 }); Z.g.visible = false; for (const m of M) if (m !== Z && m !== A && Math.hypot(m.p[0] - Z.p[0], m.p[2] - Z.p[2]) < .16) m.g.visible = false }]] })
    } finally { K.end() } },

  // Grandmother's footsteps. He only moves while the pointer keeps still. Lines at: start, held, tag, bored
  *statue() {
    const br = this, B = this.b, w = this.w, r = this.r; this.focus = () => this.pointer() || this.user(); { const t = this.t + 8; yield () => this.pointer() || this.t > t } if (!this.pointer()) return; let moved = this.t, wob = 0, nth = 0; const T0 = this.t, S = hear(this, { max: 4, move: (m, sp) => { if (m.in && sp > .25) moved = this.t; if (!m.in) S.left = true }, poke: h => { if (!h) return false; wob = 1; return true } }), still = () => this.t - moved
    const G = [ // he has seen all of these in a museum
      { hR: ['h', .13, -.13, -.27], eR: [.2, .9, -.8], gR: FIST, aR: ['h', -.2, .3, 1, -1, 0, 0], hL: ['c', .10, .46, -.36], gL: FIST, chest: [14, 24, 0], hip: [-.05, 0, -.14], tilt: 6 },
      { hL: ['c', .20, .54, .16], eL: [-.2, 1, -.1], gL: POINT, aL: ['c', .5, .5, 1, 0, -1, 0], hR: ['c', -.12, .50, -.10], eR: [-.6, 1, -.4], gR: FIST, chest: [-24, -8, 8], hip: [.03, .03, -.05], tilt: 10 },
      { hR: ['h', .30, -.05, -.24], eR: [-.1, 1, -1], gR: FIST, aR: ['h', -.3, .3, 1, -1, 0, 0], hL: ['c', .34, -.10, -.36], eL: [0, 1, -.6], gL: FIST, chest: [6, 16, 0], hip: [-.04, 0, -.10], tilt: 12 },
      { hR: ['c', .50, .20, .16], eR: [-.1, 1, -.4], gR: OPEN, aR: ['c', 1, 0, .4, 0, 0, -1], hL: ['c', -.02, .60, .10], eL: [-.3, 1, -.2], gL: OPEN, aL: ['c', -.3, .8, .5, 0, 0, -1], chest: [-12, 10, -5], hip: [.05, 0, -.10], tilt: -8 }], order = [0, 1, 2, 3].sort(() => r() - .5)
    const frozen = function* () { const g = G[order[nth % 4]]; nth++; br.emit('freeze', { nth, strength: .6 }); B.auto = false; B.life = .03; br.focus = 'user'; B.look.hz = 3.6; eyes(br, [0, 0, -6], .9); br.cue(.45, () => { if (!B.auto) eyes(br, [.1, .05, 0], .35) }); br.emit('ting', { strength: .2 }); if (nth === 1) beat(br, 'held')
      const { chest, hip, tilt, gL, gR, aL, aR, ...arms } = g // caught: the trunk stops first, then the arms, the fingers last. Quick, but he has mass
      B.cut(.8); yield* act(S, [{ t: .16, m: 'hit', chest, hip, pel: [0, 0, 0], uL: [0, 0], uR: [0, 0], sn: 1.8 }, { t: .30, tilt, ...arms, wL: [0, 0, 0], wR: [0, 0, 0], sn: 1.8 }, { t: .36, gL, gR, ...(aL ? { aL } : {}), ...(aR ? { aR } : {}) }, { t: .60, ...g, sn: 1.5 }], { hold: 1, until: .55, rate: 1 }); const t0 = br.t
      while (still() < .55 && br.t - t0 < 4.5 && !S.left) { yield () => still() >= .55 || wob || br.t - t0 > 4.5 || S.left
        if (wob) { wob = 0; br.emit('wobble', { strength: .6 }); B.blink(); const c = g.chest; yield* act(S, [6, -7, 5, -4, 2, 0].map((x, i) => ({ t: .12 + i * .14, chest: [c[0] + x * .6, c[1], c[2] + x * 1.6], hip: [g.hip[0], x * .012, g.hip[2]], ...(i ? {} : { sn: 2 }) })), { hold: 1, until: .9, rate: 1 }) } }
      // is it looking away? His eye goes first, then he does
      br.focus = 'pointer'; eyes(br, [.42, .28, 8], .08); B.look.hz = null; if (still() >= .55) { const t = br.t + .22; yield () => br.t > t || still() < .1 } B.life = 1; B.auto = true }
    try {
      this.focus = 'pointer'; B.look.quick = 14; B.take('front', -86); eyes(this, [.42, .26, 8], .1); beat(this, 'start'); yield* act(S, [{ t: .32, hL: ['c', .36, .22, -.02], hR: ['c', .36, .22, -.02], eL: [-.2, 1, -.6], eR: [-.2, 1, -.6], gL: CLAW, gR: CLAW, chest: [0, 18, 0], hip: [-.03, 0, -.12], uL: [6, 10], uR: [6, 10] }, { t: .62, chest: [0, 20, 0] }], { hold: 1, until: .6 })
      const M = w.mouse; let done = false
      while (!done && this.t - T0 < 13 && !S.left) {
        if (still() < .30) { yield* frozen(); this.focus = 'pointer'; eyes(this, [.40, .26, 8], .08); continue }
        const q = w.point(M.x, M.y, .5), x = clamp(q[0], w.edge(-1, .5) + .62, w.edge(1, .5) - .62), z = .30, dx = x - B.root[0]; if (Math.abs(q[0] - B.root[0]) < .70) { done = true; break }
        const goal = x - Math.sign(dx) * Math.min(.58, Math.abs(dx) * .5); this.emit('creep', { nth: nth + 1, strength: .3 }); eyes(this, [.36, .22, 8], .1)
        const g = walk(this, [goal, z], { gait: 'tip', min: 1, stride: .36, beat: .44 }); let v = g.next(), cut = false; while (!v.done) { const got = yield v.value; if (still() < .12 || S.left) { cut = true; break } v = g.next(got) } if (cut) { g.return(); B.auto = true; B.tempo = 1; B.track && (B.track.hold = 1) } else yield () => this.settled || still() < .12
        S.held = null }
      B.auto = true; B.tempo = 1.5; B.take('front', -88); B.look.quick = null
      if (done) { // got you. Very gently, with one finger
        const q = w.point(M.x, M.y, .75), H = q[0] < B.root[0] ? 'R' : 'L', g = H === 'L' ? 1 : -1, c = [B.root[0] + g * .3, 1.40, B.root[1] + .08], v = sub(q, c), k = Math.min(1, .58 / len(v)), a = add(c, mul(v, k)), d = unit(v); a[2] = Math.max(a[2], .55); this.focus = 'pointer'; yield this.soon(.5); B.tempo = 1
        yield* act(S, [{ t: .34, ['h' + H]: ['w', mix(c[0], a[0], .7), a[1] + .03, mix(c[2], a[2], .7)], ['g' + H]: POINT, ['a' + H]: ['w', d[0], d[1], d[2] + .25, 0, -1, 0], ['h' + (H === 'L' ? 'R' : 'L')]: ['c', .14, .44, -.42], chest: [-g * 8, 12, 0], hip: [0, 0, -.06], uL: [0, 0], uR: [0, 0] }, { t: .7, ['h' + H]: ['w', a[0] - d[0] * .10, a[1] - d[1] * .1, a[2] - .08] }, { t: .80, m: 'hit', ['h' + H]: ['w', ...a], sn: 2.2 }, { t: .95, ['h' + H]: ['w', a[0] - d[0] * .06, a[1], a[2] - .05] }], { hold: 1, until: .95, on: [[.79, () => { this.emit('touched', { name: 'pointer', strength: .6 }); this.emit('ting', { strength: .5 }) }]] })
        this.focus = 'user'; eyes(this, [.42, .30, 0], .7); beat(this, 'tag'); yield* act(S, [0, 1, 2, 3].map(i => ({ t: .34 + i * .17, hL: ['c', .20, .56, i % 2 ? .14 : .22], hR: ['c', .20, .56, i % 2 ? .22 : .14], eL: [-.1, 1, -.2], eR: [-.1, 1, -.2], gL: FIST, gR: FIST, aL: 0, aR: 0, chest: [i % 2 ? 7 : -7, -6, i % 2 ? 4 : -4], hip: [0, i % 2 ? .04 : -.04, i % 2 ? -.02 : -.09], sn: i ? 1.5 : 1.1 })), { hold: 1, until: .93 }); yield .3 }
      else { yield this.soon(.6); B.tempo = 1; this.focus = 'user'; eyes(this, [.44, .12, 0], .4); beat(this, 'bored'); yield* act(S, [{ t: .3, ...hipsKey, chest: [0, 4, 0], hip: [0, 0, -.04], uL: [0, 0], uR: [0, 0], tilt: 10 }, { t: .9, chest: [0, 8, 0], tilt: 11 }], { hold: 1, until: .9, on: [[.3, () => this.emit('sigh', { strength: .5 })]] }) }
    } finally { B.life = 1; B.auto = true; B.tempo = 1; B.look.quick = null } },
}

export function enrol(SHOW, PUZZLED, ANNOYED) { Object.assign(SHOW, SMALL, BIG); for (const n of ['hiccup', 'screw']) if (SMALL[n]) PUZZLED[n] = SMALL[n]; for (const n of ['grab']) ANNOYED[n] = SMALL[n] }
export const isNew = n => n in SMALL || n in BIG // with reduced motion none of these runs, not even with ?move=

// ================================================================= older scenes with one small answer of their own
// The shove itself moves him as always (body.js); here only what he makes of it. The first click he takes in his stride, the next one is the normal reaction
const ALONG = {
  flex(br, B) { eyes(br, [.34, .14, 7], .8); B.push.L.v[1] += 3; B.push.R.v[1] += 3; B.push.dip.v[0] -= .7; br.emit('servo', { strength: .8 }) }, // you want to feel it? He tenses once more
  admire(br, B) { eyes(br, [.30, .18, 9], .2); B.push.neck.v[1] += 1.2; br.emit('servo', { strength: .3 }) }, // do not disturb us two
  owl(br, B) { eyes(br, [0, 0, -7], 1); B.blink(3); br.emit('creak', { strength: .5 }) }, // careful, that is loose just now
}
export const along = (br, name) => { const f = ALONG[name]; if (!f || br.w.calm()) return null; return { max: 1, wary: true, poke: h => {
  const B = br.b; if (!h || B.clip || !B.track) return false; const old = br.focus; f(br, B); if (name !== 'owl') { br.focus = 'user'; br.cue(.7, () => { if (br.now === name && br.focus === 'user') br.focus = old }) } br.cue(.9, () => { if (br.now === name) eyes(br) }); return true } } }
