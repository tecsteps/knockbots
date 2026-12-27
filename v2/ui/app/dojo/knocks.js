// What you hear when Volt works on the practice robot: his steel and motors, its tin. Recordings only (audio/design/training/hits).
const BASE = '/audio/training/hits/', D = v => 10 ** (v / 20), R = (a, b) => a + Math.random() * (b - a), LEG = /kick|sweep|round|stomp/, HARD = /upper|head|back|signature|round|dive/
const BRIGHT = new Set(['bits', 'part', 'ring', 'anvil', 'squeak', 'spring', 'pot', 'bell', 'scrap', 'click', 'tin', 'spark', 'lock', 'shear', 'crunch']), SMALL = new Set(['bits', 'part', 'squeak', 'spring', 'lock', 'servo']); let calm = 0 // after a heavy blow the small stuff keeps quiet for a moment
const TRIM = { squeak: -6, bits: -4, scrap: -3, spring: -3, click: -3, part: -2, weight: 2.5, boom: 1.5, car: 1.5, crunch: -2 }
let ctx, out, wet, soft, live = 0, bufs, loading, steps, gone
const last = {}, at = {}
let his = null; export const own = o => { his = o }
export const heard = {} // how often each family has played, for tests
export function load() { // decoded before the first press, so that the very first blow is heard
  return loading ||= (async () => { const [d, b] = await Promise.all([fetch(BASE + 'hits.json').then(r => r.json()), fetch(BASE + 'hits.bin').then(r => r.arrayBuffer())]), o = new OfflineAudioContext(1, 1, 48000), m = {}
    await Promise.all(Object.entries(d).map(async ([k, l]) => { m[k] = await Promise.all(l.map(([i, n]) => o.decodeAudioData(b.slice(i, i + n)))) })); bufs = m })().catch(e => { loading = null; console.warn('hits:', e) })
}
export function open(c, dest) { // small bright room, and a limiter so that a heap of parts never crackles
  ctx = c; if (out) return; out = ctx.createGain(); const lim = ctx.createDynamicsCompressor(); lim.threshold.value = -9; lim.knee.value = 6; lim.ratio.value = 12; lim.attack.value = .002; lim.release.value = .12
  const n = ctx.sampleRate * .42 | 0, ir = ctx.createBuffer(2, n, ctx.sampleRate); for (let k = 0; k < 2; k++) { const x = ir.getChannelData(k); let y = 0; for (let i = 0; i < n; i++) { const t = i / ctx.sampleRate; y += ((Math.random() * 2 - 1) - y) * (.75 - t); x[i] = t < .006 ? 0 : y * Math.exp(-t * 13) } }
  soft = ctx.createBiquadFilter(); soft.type = 'highshelf'; soft.frequency.value = 3600; soft.gain.value = -7; soft.connect(out); wet = ctx.createConvolver(); wet.buffer = ir; const w = ctx.createGain(); w.gain.value = .30; wet.connect(w); w.connect(out); out.connect(lim); lim.connect(dest)
}
export function level(hits) { if (out) out.gain.value = hits * 1.0 }
// one take of a family, never the same one twice in a row
function play(fam, db = 0, { rate = 1, wait = 0, x = 0, low = 0, gap = .035, spread = .05, skip = 0 } = {}) { // skip: seconds of the take that swell too softly to be heard
  if (his && fam.startsWith('v_')) return his.fam(fam, db, wait, x) // one of the nine works here, with his own sounds (own.js)
  const l = bufs?.[fam]; if (!l || !ctx || ctx.state !== 'running' || live > 30) return; const t = ctx.currentTime + wait; if (Math.abs(t - (at[fam] ?? -9)) < gap || SMALL.has(fam) && t < calm) return; at[fam] = t
  let i = Math.random() * l.length | 0; if (i === last[fam]) i = (i + 1) % l.length; last[fam] = i; heard[fam] = (heard[fam] || 0) + 1
  const s = ctx.createBufferSource(), g = ctx.createGain(), p = ctx.createStereoPanner(); s.buffer = l[i]; s.playbackRate.value = rate * R(1 - spread, 1 + spread); g.gain.value = D(db + (TRIM[fam] || 0) + R(-1.2, 1.2)); p.pan.value = Math.max(-.6, Math.min(.6, x / 6)); let o = s
  if (low) { const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = low; s.connect(f); o = f } o.connect(g); g.connect(p); p.connect(BRIGHT.has(fam) ? soft : out); p.connect(wet); live++; s.onended = () => { live--; p.disconnect(); g.disconnect() }; s.start(t, skip)
}
const V = k => 14 * (Math.min(1, k) - 1) // strength 0..1 as decibels
const ON = {
  // ---- Volt
  move(d) { const id = d.move || '', leg = LEG.test(id), c = d.contact || .2, big = HARD.test(id); play(big ? 'v_heavy' : 'v_arm', big ? -8 : -11, { wait: Math.max(0, c - .45), rate: big ? .95 : 1.1 }); play(leg ? 'v_leg' : 'v_swing', big ? -1 : -4, { wait: Math.max(0, c - .20) }); if (id === 'signature' && !his) play('charge', -3) },
  stance: d => walks || play('v_joint', -4), jump: () => play('v_jump', -3), landFighter: () => { play('v_land', -2); play('floor', -9, { low: 2600 }) }, under: () => play('v_swing', -8, { skip: .15 }), fighterStamp: (d, x) => { play('v_land', 0, { x }); play('boom', -2, { x, rate: .9 }); play('floor', -4, { x, low: 2600 }) }, whiff: () => play('v_joint', -7, { wait: .08 }),
  fighterStep: d => play('v_step', -8 + V(d.strength ?? .8), { gap: .12 }), fists: () => { play('guard', -5) }, fighterAct: () => walks || play('v_joint', -7),
  // ---- the blow: his fist, the tin, the weight behind it
  hit(d, x) { const k = d.strength ?? .5, id = d.move || '', leg = LEG.test(id), big = k > .62; play(leg ? 'sole' : big ? 'fist_hard' : 'fist_light', V(k) * .5 + 3, { x }); play('weight', V(k) * .8 + 2, { x, rate: big ? .92 : 1.05 }); if (big) { play('boom', 4, { x, rate: .95 }); play('car', 0, { x, wait: .003, rate: .95 }) } else play('boom', -7, { x, rate: 1.25 }); if (big && ctx) calm = ctx.currentTime + .22; play(d.part === 'head' ? 'head' : big ? 'tin_big' : 'tin', V(k) * .9, { x, wait: .004, rate: d.part === 'head' ? 1.15 : 1.2 }); if (d.part === 'head' && big) play('ring', -9, { x, wait: .01, rate: 1.1 }); play('servo', 4, { x, wait: .1, rate: .8 }); if (big) play('bits', -4, { x, wait: R(.24, .34) }); if (id === 'signature') his ? his.slot('signature_hit', k, x) : play('arcs', 0, { x }); if (d.part === 'head' && k > .25) play('spring', k > .35 ? -13 : -16, { x, wait: big ? .26 : .1, rate: 1.7, gap: .4 }) }, // the antenna trembles after it
  dent: (d, x) => play('crunch', V(d.strength ?? .5) * .8 - 1, { x, wait: .012, rate: 1.1 }), juggle: d => play('ring', -9, { rate: .9 + .11 * Math.min(8, d.count || 1), spread: .005, wait: .03 }),
  stomp: (d, x) => { play('thud', 0, { x }); play('crunch', 0, { x, wait: .01, rate: .85 }) }, grab: () => { play('grab', 0); play('squeak', -4, { wait: .12 }) }, throwOff: () => { play('v_heavy', -1); play('v_swing', -2, { wait: .1 }) },
  // His swing at the big one. Block: steel takes it, the tin rebounds. Perfect: the forearm rings like an anvil and he flies. Ducked: the fist goes close over the helmet, he loses his balance; ducked in the last moment he spins once round himself
  defend(d, x) { const r = d.result, best = r === 'perfect'
    if (r === 'dodge' || best && d.move === 'duck') { play('v_swing', 3, { x, rate: 1.25, skip: .15 }); play('v_joint', -3, { x, rate: 1.15, wait: .02 }); play('spring', 1, { x, wait: .16, rate: 1.1 }); play('bits', 0, { x, wait: .24, rate: 1.1 }); if (best) { play('v_swing', -2, { x, wait: .2, rate: 1.7 }); play('head', 0, { x, wait: .42, rate: 1.2 }); play('anvil', -11, { x, wait: .425, rate: 1.5, spread: .01 }) } return }
    if (r === 'hit') { const low = d.move === 'low-block'; play(low ? 'sole' : 'fist_hard', 2, { x, rate: .95 }); play('weight', 1, { x, rate: .95 }); play('boom', 0, { x, rate: .95 }); play('head', 0, { x, wait: .004, rate: .85 }); play('crunch', -6, { x, wait: .012, rate: .9 }); if (ctx) calm = ctx.currentTime + .16; play('part', -7, { x, wait: .2, rate: 1.3 }); return } // it went through: his own steel gives, that is the heavy one
    play('guard', best ? 2 : -1, { x, rate: 1.1 }); play('part', best ? -7 : -5, { x, wait: .01, rate: 1.4 }); if (best) { play('weight', -2, { x, rate: 1.1 }); play('anvil', -3, { x, wait: .003, rate: 1.12, spread: .01 }); play('bits', -4, { x, wait: .2, rate: 1.2 }) } },
  brush: (d, x) => { play('tin', -6, { x, rate: 1.3 }); play('squeak', -8, { x, wait: .06, rate: 1.3 }) }, // only run into
  slam: (d, x) => { play('slam', V(d.strength ?? 1) * .8 + 1, { x, gap: .15 }); play('boom', V(d.strength ?? 1) + 4, { x, rate: .8, gap: .15 }); if (ctx) calm = ctx.currentTime + .25; play('tin_big', V(d.strength ?? 1), { x, wait: .008, rate: .9 }); play('scrap', -8, { x, wait: .28, gap: 1.2 }) },
  letters: (d, x) => { play('wall', V(d.strength ?? .5) - 1, { x, rate: .85, gap: .3 }) },
  // ---- the little one falls apart
  loose: (d, x) => play('squeak', -7, { x, rate: 1.1, gap: .9 }), partOff: (d, x) => { play('shear', V(d.strength ?? .8) * .6, { x }); play('spring', -5, { x, wait: .25, rate: 1.1, gap: .5 }); play('bits', -5, { x, wait: .3, gap: .4 }) },
  partLand: (d, x) => play(d.part === 'head' ? 'pot' : 'part', V(d.strength ?? .5) * 1.1 - 4, { x, rate: .95, gap: .13 }), partKick: (d, x) => { play('sole', -7, { x }); play('part', -2 + V(d.strength ?? .5) * .5, { x }) }, bounce: (d, x) => { play('floor', V(d.strength ?? .5), { x, gap: .06 }); play('tin', V(d.strength ?? .5) - 5, { x, rate: 1.1, gap: .14 }) },
  land: (d, x) => { play('floor', V(d.strength ?? .5) - 2, { x }); play('tin', V(d.strength ?? .5) - 4, { x, rate: 1.35 }) }, heap: (d, x) => { play('scrap', -2, { x }); play('part', -4, { x, wait: .3 }); play('ring', -9, { x, wait: .55, rate: 1.2 }) }, roll: (d, x) => play('bits', -12, { x, gap: .6, rate: .8 }),
  shock: (d, x) => { for (let i = 0, n = Math.max(3, (d.duration || .3) / .12 | 0); i < n; i++) play('spark', -6 - 7 * i / n, { x, wait: i * .12 + R(0, .05) }) }, // as long as the arcs are seen
  // ---- and puts itself together again
  mend: (d, x) => play('toy', -4, { x, rate: 1.3 }), snap: (d, x) => { play('snap', V(d.strength ?? .8) * .5, { x, rate: 1.15 }); play('lock', -4, { x, wait: .05 }) }, plop: (d, x) => { play('pop', -1, { x, rate: 1.5 }); play('spring', -8, { x, wait: .02, rate: 1.5 }) },
  ratchet: (d, x) => { for (let i = 0; i < 5; i++) play('click', -4, { x, wait: i * .085, rate: 1 + i * .03 }) }, tryOut: (d, x) => { play('click', -4, { x }); play('squeak', -6, { x, wait: .1 }) }, wrong: (d, x) => { play('wobble', -3, { x, rate: .8 }) }, fix: (d, x) => { play('snap', -2, { x }); play('bell', -3, { x, wait: .1 }) }, ready: (d, x) => { play('bell', 0, { x }); play('spring', -7, { x, wait: .12, rate: 1.3 }) },
  // ---- the full coil: a relay drops and sparks climb the arm; up there he paddles, then he falls
  power(d, x) { his?.power(d, d.x ?? kb.room?.me?.x ?? x); if (d.at === 'slip') { play('squeak', 1, { x, rate: 1.5 }); play('v_swing', -4, { x }) } if (d.at === 'heal') play('ring', -8, { rate: 1.3 }) },
  lesson: d => { const n = d.count || 1; play('ring', -5, { rate: .8 + .12 * n, spread: .004 }); if (d.at === 'done') { play('bell', -4, { wait: .12 }); play('ring', -6, { wait: .26, rate: 1.5, spread: .004 }) } },
  goes: () => play('v_swing', -8), comes: () => play('v_joint', -4),
  coil: d => { const n = d.count || 1; play('lock', -7, { rate: .8 + .1 * n, spread: .02 }); play('spark', -13, { wait: .03, rate: 1.1 + .1 * n }); if (n > 2) play('charge', -10, { wait: .06, rate: .85 }) }, second: () => play('v_joint', -4, { rate: .85 }),
  hover: (d, x) => { play('spring', -3, { x, rate: .75 }); play('servo', -6, { x, wait: .25, rate: 1.35 }) }, paddle: (d, x) => { for (let i = 0; i < 4; i++) play('v_swing', -17, { x, wait: i * .19, rate: 1.6 }); play('toy', -7, { x, rate: 1.5 }) }, drop: (d, x) => play('v_swing', -7, { x, rate: 1.25 }),
  ticked: () => play('bell', -11, { wait: .25, rate: 1.3 }), // one more line of the list
  hop: (d, x) => play('spring', V(d.strength ?? .5) * .6 - 5, { x, rate: 1.15, gap: .1 }), step: (d, x) => { const k = V(d.strength ?? .4) * .9; play('lock', k - 8, { x, rate: 1.25, gap: .07 }); play('squeak', k - 9, { x, wait: .025, rate: 1.75, spread: .16, gap: .16 }); play('part', k - 15, { x, wait: .01, rate: 1.7, spread: .1, gap: .1 }) }, // tin, and boots of old rubber
  paw: (d, x) => { play('squeak', -12, { x, rate: .8, low: 2400 }); play('bits', -10, { x, wait: .06, rate: .85, gap: .2 }) },
  getUp: (d, x) => { play('squeak', -6, { x, rate: 1.4 }); play('servo', 0, { x, wait: .05 }) }, tipOver: (d, x) => play('wobble', -2, { x }), look: (d, x) => play('servo', -2, { x, rate: 1.3 }), act: (d, x) => play('servo', 0, { x, rate: 1.15 }), wake: (d, x) => { play('toy', -2, { x, rate: 1.1 }); play('bell', -9, { x, wait: .3 }) }, learned: (d, x) => play('servo', -2, { x, rate: 1.5 }), spin: (d, x) => { for (let i = 0; i < 7; i++) play('click', -5 - i, { x, wait: i * (.05 + i * .008), rate: 1.4 }) },
  pot: (d, x) => { play('pot', 1, { x }); play('ring', -8, { x, wait: .01, rate: 1.1 }) }, potKnock: (d, x) => play('pot', -4, { x, rate: 1.2 }), potSlip: (d, x) => { play('squeak', 1, { x, rate: .9 }); play('pot', -6, { x, wait: .1, rate: .8 }) }, potUp: (d, x) => play('squeak', 0, { x, rate: 1.2 }), potRing: (d, x) => { play('pot', V(d.strength ?? .8) * .5 + 2, { x }); play('ring', -1, { x, rate: .95 }) }, allDone: (d, x) => { play('bell', 0); play('bell', 0, { wait: .22, rate: 1.12 }) },
  // ---- he teases the big one (tease.js): small, high and tinny against a lot of steel
  teaseContact(d, x) { const k = V(d.strength ?? .4) * .5, n = d.name; if (n === 'trip') { play('grab', k - 5, { x, rate: 1.35 }); return play('squeak', -5, { x, wait: .05, rate: 1.2 }) } if (n === 'bolt') { play('part', k + 1, { x, rate: 1.3 }); return play('ring', -10, { x, wait: .01, rate: 1.5 }) }
    if (n === 'headbutt') { play('pot', 1, { x, rate: 1.1 }); play('ring', -7, { x, wait: .01, rate: 1.1 }); return play('weight', -5, { x, rate: 1.2 }) } if (n === 'kick') { play('sole', k - 3, { x, rate: 1.4 }); play('tin', k - 1, { x, wait: .004, rate: 1.5 }); return play('spring', -7, { x, wait: .12, rate: 1.4 }) } play('tin', k - 2, { x, rate: n === 'drum' ? 1.55 : 1.75, gap: .05 }); play('click', k - 4, { x, rate: 1.2, gap: .05 }) },
  teaseResult(d, x) { if (d.result !== 'fell') return; const v = kb.room?.me?.x ?? 0; play('v_land', 0, { x: v }); play('boom', 1, { x: v, rate: .85 }); play('floor', -2, { x: v, low: 2600 }); play('v_joint', -6, { x: v, wait: .25 }) },
  teaseStart: (d, x) => { play('toy', -9, { x, rate: 1.7 }); play('servo', -4, { x, wait: .12, rate: 1.5 }) }, // he has a plan
  teaseUp: () => play('v_joint', -5), teaseCaught: (d, x) => play('squeak', -4, { x, rate: 1.5 }),
}
let on = false, walks = false
export const feetFrom = v => { walks = v } // his steps and joints come from the pictures now (band.js); until then from here
export function hear(n, d) { if (!on || d?.source !== 'dojo' || !ON[n]) return; const x = d.x ?? kb.room?.toy?.x ?? 0; ON[n](d, x) }
// what he does on his own, at the second the picture shows it. [second of the act, family, dB, options]. An act that is interrupted sounds no further. All of it below speech
const every = (a, b, step, f) => { const l = []; for (let t = a, i = 0; t <= b; t += step, i++) l.push([t, ...f(i)]); return l }
const RUB = i => ['squeak', -15, { rate: i % 2 ? 1.75 : 1.5, spread: .03, gap: .1 }], FEEL = i => ['servo', -8, { rate: i % 2 ? 1.1 : 1.3 }], JAB = ['v_swing', -9, { rate: 1.55 }]
const ACT = {
  clap: every(.242, 2.35, .2417, i => ['tin', -8 - (i % 2), { rate: 1.75, gap: .05 }]), // the arms meet at these moments (acts.js: sin(13 t))
  sit: [[.6, 'tin', -5, { rate: 1.1 }], [.61, 'spring', -8, { rate: .9 }], [.6, 'floor', -10, { low: 2600 }], [5.6, 'squeak', -10, { rate: 1.3 }], [5.85, 'servo', -6, {}]],
  nap: [[1, 'squeak', -15, { rate: .5, low: 1500 }], [4.1, 'squeak', -15, { rate: .55, low: 1500 }]], sleep: [[.9, 'squeak', -14, { rate: .5, low: 1500 }], [4.5, 'squeak', -14, { rate: .55, low: 1500 }]],
  dust: every(.3, 1.05, .15, i => ['bits', -14, { rate: 1.5, gap: .1 }]), polish: every(.75, 2.45, .285, RUB), tinker: every(.4, 1.9, .33, () => ['click', -9, { rate: 1.3 }]),
  punch: [[.2, 'servo', -5, { rate: .9 }], [.45, ...JAB], [.85, 'spring', -10, { rate: 1.2 }]], copy: [[2.12, ...JAB], [2.54, ...JAB]],
  brave: every(.3, 2, .34, () => ['bits', -17, { rate: 1.3 }]), hide: every(.16, .8, .2, () => ['bits', -14, { rate: 1.4, gap: .1 }]), bored: [[.45, 'servo', -5, { rate: .6 }]], grope: every(.4, 2.6, .55, FEEL), blind: every(.3, 1.4, .5, FEEL), salute: [[.2, 'pot', -11, { rate: 1.6 }]],
}
// the same for his pranks (tease.js): prank -> which of its poses -> list
const PRANK = {
  face: { 2: [[.1, ...RUB(0)], [.34, ...RUB(1)], [.58, ...RUB(0)]], 3: every(.32, 1.4, .217, i => ['spring', -14, { rate: i % 2 ? 1.5 : 1.3, gap: .1 }]) },
  dance: { 1: [[.6, ...JAB], [.84, ...JAB]] }, tap: { 4: [[.25, 'toy', -13, { rate: 1.7, spread: 0 }], [.8, 'toy', -13, { rate: 2, spread: 0 }]] }, // he has nothing to do with it
  bolt: { 1: every(.66, 1.05, .09, i => ['click', -5, { rate: 1.05 + i * .04 }]), 2: [[0, 'pop', -9, { rate: 1.6 }], [.01, 'spring', -9, { rate: 1.5 }]], 4: [[.02, ...JAB]] },
}
const now = { act: null, t: 0, pose: null, n: 0, pt: 0, prank: '', way: 0, vq: 0, carry: 0, pin: null }
function run(l, from, to, x) { if (l) for (const [t, fam, db, o] of l) if (t >= from && t < to) play(fam, db, { ...o, x }) }
function watch() {
  const r = kb.room, T = r?.toy; if (!on || !T) return; const x = T.b.pelvis.p[0], a = T.act
  if (a !== now.act) { now.act = a; now.t = 0 } if (a && a.t > now.t) { run(ACT[a.n], now.t, a.t, x); now.t = a.t }
  const P = r.tease, name = P?.name || ''; if (name !== now.prank) { now.prank = name; now.n = 0; now.pose = null } if (name && P.pose_ && P.pose_ !== now.pose) { now.pose = P.pose_; now.n++; now.pt = 0 } if (name && now.pose && P.pt > now.pt) { run(PRANK[name]?.[now.n], now.pt, P.pt, x); now.pt = P.pt }
  // carried over his head it squirms; on the wall it slides, and comes off with a pop
  if (T.carry) { if (performance.now() - now.carry > 260) { now.carry = performance.now(); play('squeak', -9, { x, rate: R(1, 1.5) }) } } if (T.pin && !now.pin) play('squeak', -7, { x, wait: .1, rate: .75 }); if (!T.pin && now.pin) play('pop', -6, { x, rate: 1.3 }); now.pin = T.pin
  const pot = T.potT != null; if (pot && !now.pot) play('v_swing', -15, { x, rate: 1.7 }); now.pot = pot // something falls from above
  // parts roll home: one small knock for every hand's breadth, so that it sounds as fast as it goes
  for (const j of T.mend?.live || []) { const b = j.st === 'roll' && j.bodies?.[0]; if (b) now.way += Math.min(4, Math.hypot(b.v[0], b.v[2])) * .016 } if (now.way > .16) { now.way = 0; play('part', -17, { x, rate: 1.5, gap: .05 }) }
  // the big word behind them stamps
  const q = Math.max(0, ...(r.letters?.l || []).map(g => g.vq || 0)); if (q > 1 && q > now.vq + .7) play('wall', -13, { rate: .8, gap: .35 }); now.vq = q
}
// his feet: a foot that has been in the air and comes down
function feet() { if (!on || walks || !kb.room?.bot) return; const r = kb.room, B = r.bot.bones, v = feet.v ??= B.foot_L.position.clone(); for (const n of ['foot_L', 'foot_R']) { B[n].getWorldPosition(v); const s = (gone[n] ??= { y: v.y, up: false, low: v.y }), dy = s.y - v.y; s.low = Math.min(s.low + .0006, v.y); if (v.y > s.low + .045) s.up = true; else if (s.up && v.y < s.low + .018) { s.up = false; hear('fighterStep', { source: 'dojo', strength: Math.min(1, .55 + dy * 8) }) } s.y = v.y } }
export function start() { on = true; gone = {}; load(); steps ??= setInterval(() => { feet(); watch() }, 16) }
export function stop() { on = false; clearInterval(steps); steps = undefined }
