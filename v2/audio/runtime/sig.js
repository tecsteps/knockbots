// What the signature moves add to the fight, read from words 75 to 86 of the rules (v2/engine/rules/CONTRACT.md). No Web Audio here.
// director.js calls sig(director, i) once per side and tick, and how(director, a) at every contact. The sounds: ../mix/signatures.mjs.
// Tags always: move 'signature.<robot>', robot, other, floor. b: the robot now, p: a tick before. Every number of the rules comes from rules.js.
// Besides the events it keeps two parameters for the running machines: sides[i].gauge (Volt's coil, Brass's pressure) and sides[i].held (Ronin's and Anubis's held pose), 0 to 1.
export const SIG_EVENTS = {
  'sig.choice': 'the player has taken the choice of his move (all but Ronin: hold and turning aside have their own)',
  'sig.held': 'Ronin or Anubis begins to hold the pose; energy grows no more, params.ticks: how long it can last',
  'sig.released': 'the held pose is let go; params.ticks: how long it was held, energy 0 to 1 of the longest',
  'sig.turned': 'Ronin turns a blow aside: together with parry.<move> of the contact; params.wait: ticks until his cut',
  'sig.side': 'the two have changed sides: Viper under, Echo over the other one',
  'sig.out': 'Viper is through and gets up behind the other one',
  'sig.back': 'Echo springs back off the other one: the choice was not taken',
  'sig.steer': 'Halo steers her landing after the hit',
  'sig.step': 'Titan or Brass begins to step forward during the wind-up',
  'sig.ice.grows': 'Frost\'s patch of ice grows, x: its middle; params.ticks: until it has melted',
  'sig.ice.creaks': 'the other robot moves on the ice, x: where he stands; energy: his speed',
  'sig.ice.melts': 'its last second begins, x: its middle; params.ticks: until it is gone',
  'sig.gauge': 'Brass: one step more on the pressure gauge, params.step 1 to 5, energy step / 5',
  'sig.coil': 'Volt: one step more on the coil, params.step 1 to 3 (3 = full), energy step / 3',
  'sig.loaded': 'Volt sets off with a full coil, Brass with pressure (energy 0 to 1): what was stored is let into the blow, params.lead: seconds until it is out',
  'sig.steam': 'Brass: the pressure leaves the cylinder with the blow, energy = pressure / 5',
  'sig.claw': 'Onyx: the second claw starts, params.lead: seconds until it is out',
  'sig.heals': 'Onyx: the second claw has given him health back',
  'sig.encore': 'Halo turns over into her dive, Volt into his uppercut: the added blow begins; tags.blow, params.lead: seconds until it is out',
  'sig.pose': 'Volt stands in the pose after his finale',
}
const TICK = 1 / 30, SIG = 16, VOLT = 0, RONIN = 1, HALO = 2, TITAN = 3, VIPER = 4, ECHO = 5, FROST = 6, ANUBIS = 7, BRASS = 8, ONYX = 9
const THAW = 26, CREAK = 7                               // ticks before the end at which the ice is heard to go; shortest time between two creaks
const word = (i) => 75 + 6 * i, far = (d, i) => Math.abs(d.bot(i).x - d.bot(1 - i).x)
export function sig(d, i) {
  const { g, o } = d, s = word(i), b = d.bot(i), p = d.bot(i, o), v = 1 - i, id = b.type, k = d.sides[i], R = d.rules, on = b.act === SIG, was = p.act === SIG, M = R.moves[SIG + id]
  const fire = (name, q = {}) => d.fire(name, i, { ...q, tags: { move: 'signature.' + (d.robots[i]?.name ?? id), ...q.tags } })
  const stage = g[s], hold = g[s + 1], charge = g[s + 2], ice = g[s + 3], melt = g[s + 4], chosen = stage === 2 && o[s] !== 2, begins = on && (!was || b.frame < p.frame)
  if (chosen) { if (id === RONIN) fire('sig.turned', { energy: 0.8, wait: -hold }); else fire('sig.choice', { energy: 0.6 }); if (id === ONYX) fire('sig.claw', { energy: 0.8, lead: Math.max(0, hold - b.frame) * TICK }) }
  if ((b.act === 10 || b.act === 15) && was && stage === 2) fire('sig.encore', { energy: 0.8, lead: Math.max(0, R.moves[b.act][0] - b.frame) * TICK, tags: { blow: b.act === 10 ? 'dive' : 'upper' } })
  if (id === RONIN || id === ANUBIS) {
    const most = id === RONIN ? R.roninHold : R.anubisHold, held = on && was && b.frame === p.frame && hold > 0 && hold > o[s + 1]
    if (held) { if (!k.held) fire('sig.held', { energy: 0.4, ticks: most }); k.held = hold / most; k.ticks = hold } else if (k.held && !(on && b.frame === p.frame)) { fire('sig.released', { energy: k.held, ticks: k.ticks }); k.held = 0 }
  }
  if (id === VOLT) {
    if (charge > o[s + 2]) fire('sig.coil', { energy: charge / R.coil, step: charge })
    if (begins && hold === 1) fire('sig.loaded', { energy: 1, lead: Math.max(0, M[0] - b.frame) * TICK })
    if (b.act === 15 && stage === 2 && p.act === 15 && p.frame < R.moves[15][2] && b.frame >= R.moves[15][2]) fire('sig.pose', { energy: 0.5 })
    k.gauge = charge / R.coil
  }
  if (id === BRASS) {
    if (charge > o[s + 2]) fire('sig.gauge', { energy: charge / R.gauge, step: charge })
    if (begins && hold > 0) fire('sig.loaded', { energy: hold / R.gauge, lead: Math.max(0, M[0] - b.frame) * TICK })
    if (on && hold > 0 && b.frame === M[0] && p.frame < M[0]) fire('sig.steam', { energy: hold / R.gauge })
    k.gauge = Math.max(charge, on && b.frame < M[0] ? hold : 0) / R.gauge
  }
  if ((id === TITAN || id === BRASS) && on) { const go = b.frame < M[0] && (b.x - p.x) * b.face > (id === TITAN ? 0.03 : 0.004); if (go && !k.going) fire('sig.step', { energy: 0.6, y: 0 }); k.going = go } else k.going = false
  // Titan's fists come down on the other one: no wave runs, and the floor is not hit when they meet him
  if (id === TITAN && on && b.frame === M[0] && far(d, i) <= R.fistReach) for (const e of d.events) if (e.name === 'swing.signature.titan' && e.side === i) e.name += g[3] !== o[3] && g[7] === i ? '.fists' : '.close'
  if (id === HALO) { const bend = b.vx - p.vx, steer = on && was && b.used === 1 && b.y > 0 && !g[1] && !o[1] && Math.abs(bend) < 0.02 /* a jolt is the wall's */ ? Math.sign(Math.round(bend * 1000)) : 0; if (steer && steer !== k.steer) fire('sig.steer', { energy: 0.5 }); k.steer = steer || (on ? k.steer : 0) }
  if (id === ECHO && stage === 3 && o[s] !== 3) fire('sig.back', { energy: 0.5 })
  if (id === VIPER && on && stage === 2 && hold === 0 && o[s] === 2 && o[s + 1] > 0) fire('sig.out', { energy: 0.6, y: 0 })
  if ((id === VIPER || id === ECHO) && on && stage === 2) { const now = Math.sign(b.x - d.bot(v).x), then = Math.sign(p.x - d.bot(v, o).x); if (now && then && now !== then) fire('sig.side', { energy: 0.7 }) }
  if (id === ONYX && stage === 2) { const at = d.events.findIndex((e) => e.side === i && e.name === 'miss.signature.onyx'); if (at >= 0) d.events.splice(at, 1) }      // the first claw has touched, the second is still on its way
  if (id === ONYX && b.hp > p.hp + 0.5 && stage === 2) fire('sig.heals', { energy: 0.7 })
  if (id === FROST) {
    const t = d.bot(v), u = d.bot(v, o), speed = Math.abs(t.x - u.x), under = melt > 0 && !g[2] && !t.y && !u.y && t.act !== 12 && t.act !== 13 && Math.abs(t.x - ice) <= R.iceHalf
    if (melt > o[s + 4]) { fire('sig.ice.grows', { x: ice, y: 0, energy: 0.6, ticks: melt }); k.creak = d.count + 4 } else if (melt <= THAW && o[s + 4] > THAW) fire('sig.ice.melts', { x: ice, y: 0, energy: 0.3, ticks: melt })
    if (under && speed > 0.008 && d.count >= (k.creak ?? 0)) { fire('sig.ice.creaks', { x: t.x, y: 0, energy: Math.min(1, 0.35 + speed * 8) }); k.creak = d.count + CREAK + (d.count * 5) % 6 }
  }
}
// The variant of a blow that has touched, as a last part of the event name ('hit.signature.titan.fists'); without a sound of its own it plays the usual one.
export function how(d, a) {
  const { g, o } = d, s = word(a), A = d.bot(a), p = d.bot(a, o), id = A.type, act = g[6] === 1 ? (g[2] ? p.act : A.act) : g[6], taken = (g[2] ? o : g)[s] === 2 || o[s] === 2
  if (act === 15 && id === VOLT && taken) return '.finale'
  if (act === 10 && id === HALO && taken) return '.encore'
  if (act !== SIG) return ''
  if (id === TITAN) return p.frame + 1 < d.rules.moves[SIG + TITAN][0] + d.rules.fistFrames && far(d, a) <= d.rules.fistReach + 0.01 ? '.fists' : ''
  if (id === ONYX) return o[s] === 2 ? '.second' : ''
  if (id === ANUBIS) return (g[2] ? o : g)[s] === 2 ? '.push' : '.pull'
  return ''
}
