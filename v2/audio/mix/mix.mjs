// Every decision of the final mix, as changes on top of the four tracks. tools/build.mjs applies them; the tracks themselves stay untouched.
import { bodies } from '../runtime/content.js'
import { moves } from './moves.mjs'
import { overdrive } from './overdrive.mjs'
import { gaps } from './gaps.mjs'
import { alone, signatures } from './signatures.mjs'
import { readFileSync } from 'node:fs'
const json = (f) => JSON.parse(readFileSync(new URL(f, import.meta.url))), swap = { ...json('clips/replaces.json'), ...json('clips/bot.json').replaces }
const n = (stem, count, from = 1) => Array.from({ length: count }, (_, i) => `${stem}_${i + from}`)
export function mix(c) {
  const { sounds: S, arenas: A, robots: R, mix: M } = c
  const louder = (id, db) => S[id].layers.forEach((l) => (l.gain = (l.gain ?? 0) + db)), loop = (o, id) => o.loops.find((l) => l.id === id)
  const weight = S['ko.hit'].layers[1].clips                               // ten heavy low blows, in every fight's core pack

  // ---- Levels. The four tracks left 6 LU of room; the bodies and the music come up more than the blows, which already fill the peaks.
  M.voices.impacts = 28; M.master.gain = 3; Object.assign(M.master.limiter, { lookahead: 0.004, release: 0.12 })
  Object.assign(M.buses.machines, { gain: -5 }); Object.assign(M.buses.music, { gain: -10.5 }); Object.assign(M.buses.ambience, { gain: -12.5 }); M.buses.impacts.gain = -1; M.buses.ui.gain = -9.5

  // The music made room for a hit in 5 ms and by up to 14 dB: alone, that sounds like somebody at the volume knob, and the hits lead by 15 dB and more anyway.
  for (const s of Object.values(S)) for (const d of s.duck ?? []) if (d.bus === 'music' && s.bus === 'impacts') Object.assign(d, { db: d.db * 0.55, attack: Math.max(d.attack, 0.03), release: (d.release ?? 0.2) * 1.6 })
  // Clips made again by tools/make_clips.py
  for (const s of Object.values(S)) for (const l of s.layers) { const to = (x) => x.map((k) => swap[k] ?? k); l.clips = Array.isArray(l.clips) ? to(l.clips) : Object.fromEntries(Object.entries(l.clips).map(([k, v]) => [k, to(v)])) }
  for (const r of Object.values(R)) for (const l of r.loops ?? []) if (swap[l.clip]) l.clip = swap[l.clip]

  c.clips['mix/tamed/*'] = { kbps: 56 }

  // ---- Events
  c.events.wall = ['@arena.wall', '@self.body', '@self.loose']             // stage edge: new event of the runtime
  c.events['ko.fall'] = ['@arena.slam', '@self.body', '@self.loose', 'ko.settle']   // only the fall: the signal and the lights belong to the blow itself, 1.1 s earlier

  // ---- Blows
  // A block is one dull thud and the sound of the defender's own plate; a hit is bright, rings and rattles.
  // Every take of guard_* holds a second strike after 80 ms. Heard over and over it became a "ka-chak" that a listener found in all five fights: only the first strike is left.
  // Then four blocks in a row were taken for doors and a punch bag: the defender's plate now leads, light ones are higher and thin, heavy ones press the plate in.
  const [strike, body] = S['guard.hit'].layers; Object.assign(strike, { gain: 0, gainRange: [-2, 1], pitchRange: [-1.5, 1.5], lowpass: 6500, wet: 0.35, length: 0.078, fadeOut: 0.03, by: { gain: { param: 'energy', curve: [[0.12, -4], [0.35, 0], [0.8, 3]] }, pitch: { param: 'energy', curve: [[0.15, 4], [0.4, 0], [0.8, -3]] } } })
  Object.assign(body, { gain: -1, gainRange: [-2, 1], pitch: 0, pitchRange: [-2, 2], lowpass: 2200, wet: 0.3, length: 0.4, fadeOut: 0.25, when: { energy: [0.25, null] }, by: { gain: { param: 'energy', curve: [[0.25, -7], [0.8, 4]] }, pitch: { param: 'mass', curve: [[180, 3], [420, 0], [900, -4]] } } })
  S['guard.hit'].layers.push({ clips: S['impact.open'].layers[0].clips, gain: -11, gainRange: [-3, 1], pitch: -3, pitchRange: [-2, 1], delay: 0.045, delayRange: [0, 0.04], lowpass: 4500, wet: 0.4, length: 0.5, fadeOut: 0.3, when: { energy: [0.33, null] } })
  for (const r of Object.keys(R)) if (S[`armour.${r}.block`]) S[`armour.${r}.block`].layers.forEach((l) => Object.assign(l, { gain: 0.5, gainRange: [-2, 1], pitch: -1, pitchRange: [-2, 2], lowpass: 7500, wet: 0.4, length: 0.6, fadeOut: 0.45 }))
  // Floors: a thrown machine weighs half a tonne.
  for (const [a, o] of Object.entries(A)) if (o.slots?.slam && a !== 'default') {
    const slam = S[o.slots.slam], fall = S[o.slots.fall]; louder(o.slots.slam, 1.5)
    slam.layers.push({ clips: weight, gain: 0, gainRange: [-1, 1], pitch: -5, pitchRange: [-0.7, 0.7], wet: 0.3, align: 'hit', by: { gain: { param: 'mass', curve: [[180, -7], [420, 0], [900, 3]] } } })
    fall.layers.push({ clips: weight, gain: -6, gainRange: [-1, 1], pitch: -4, pitchRange: [-0.7, 0.7], wet: 0.3, align: 'hit', by: { gain: { param: 'mass', curve: [[180, -7], [420, 0], [900, 3]] } } })
  }
  louder('signature.echo.hit', 3); louder('signature.echo.release', 3); louder('loose.frost', -3)
  S['loose.frost'].layers.forEach((l) => (l.chance = (l.chance ?? 1) * 0.7))
  S['armour.viper'].layers.forEach((l) => Object.assign(l, { length: 0.5, fadeOut: 0.35, wet: 0.4 }))     // the ring of the thin sheets had a clear pitch

  // The first three seconds: the same switches in all five arenas were too much in front of the arena's own signal.
  louder('round.ready', -6); for (const a of ['neon', 'shrine', 'iron', 'earth', 'jungle']) louder(`${a}.ready`, 2)

  for (const i of ['armour.anubis', 'body.anubis', 'body.ronin']) S[i]?.layers.forEach((l) => Object.assign(l, { length: 0.8, fadeOut: 0.6 }))   // bronze and thin steel rang like cookware
  S['floor.ironworks.slam'].layers[0].clips = S['floor.ironworks.slam'].layers[0].clips.filter((k) => !k.endsWith('slam_03'))   // one tone at 512 Hz holds a quarter of its energy
  S['floor.ironworks.slam'].layers[0].pitch = (S['floor.ironworks.slam'].layers[0].pitch ?? 0) - 3                                        // the grating sounded like a pot

  // ---- Machines
  for (const r of Object.keys(R)) if (S[`${r}.latch`]) louder(`${r}.latch`, -5)       // the joint that locks at the end of a blow, under the contact
  for (const [r, db] of [['halo', 3], ['brass', 2.5], ['volt', 2], ['anubis', 2.5]]) for (const id of ['arm', 'leg']) loop(R[r], id).gain += db
  // ONYX: the steam in fault_1 to fault_4 comes from recordings whose Freesound page is gone (405754, 405755), so nobody can check the licence there any more. Own takes instead: tools/make_clips.py.
  for (const s of Object.values(S)) for (const l of s.layers) if (Array.isArray(l.clips) && l.clips.includes('onyx/fault_2')) l.clips = [...n('mix/onyx_fault', 5), 'onyx/fault_5']

  // ---- Arenas
  // Ironworks: the hundred seconds of steelworks came back every 98 s. Now passages of 14 to 30 s from changing places.
  Object.assign(loop(A.ironworks, 'works'), { mode: 'grain', grain: { size: [14, 30], fade: 2.5 } }); delete loop(A.ironworks, 'works').xfade
  for (const l of A.ironworks.loops) if (l.gain !== undefined) l.gain += 1.5; loop(A.ironworks, 'hammer').every.curve[0][1] = 0.06      // a listener found the works too crowded under the fight
  louder('neon.drip', -14); louder('jungle.drop', -3)                      // single drops were taken for electronic plips
  // Knock-outs: the ruin was mostly below 200 Hz, the shrine too light.
  louder('jungle.ko', 3); S['jungle.ko'].layers.push({ clips: n('world/jungle/gate', 4), gain: 2, pitch: -4, pitchRange: [-0.7, 0.7], wet: 1 }, { clips: S['jungle.stone'].layers[0].clips, gain: 0, pitch: -3, delay: 0.35, delayRange: [0, 0.2], wet: 1 })
  louder('shrine.ko', 1.5); S['shrine.ko'].layers.push({ clips: n('world/shrine/drum', 4), gain: 4, pitch: -5, wet: 0.8 })
  louder('jungle.result', 3); S['jungle.result'].layers.push({ clips: n('world/jungle/gate', 4), gain: -7, pitch: -6, wet: 0.8 })

  // Time up: three strokes of the arena's own signal and the power going down. Until now it was the starting signal again.
  const strokes = (clips, gain, o = {}) => [0, 0.42, 0.84].map((delay, i) => ({ clips, gain: gain - (2 - i), delay, pitch: -2, pitchRange: [-0.2, 0.2], wet: 0.8, ...o }))
  const end = { neon_heights: strokes(n('world/neon/gong', 4), -2), ironworks: strokes(S['iron.smith'].layers[0].clips, 2, { pitch: -4 }), sunset_shrine: strokes(n('world/shrine/drum', 4), 5, { pitch: 1 }), earthrise: strokes(n('world/earth/hull_hit', 4), -1, { pitch: 2 }), lost_circuit: strokes(S['jungle.stone'].layers[0].clips, 4, { pitch: -2 }) }
  for (const [a, layers] of Object.entries(end)) { S[`${a}.end`] = { bus: 'impacts', at: 'center', priority: 92, max: 1, layers }; A[a].slots.end = `${a}.end` }

  // ---- Force, and three answers that can be told apart with closed eyes (clips: tools/make_hits.py)
  // Found by a blind listener: ordinary hits were sharp but without mass, one hollow knock came back all the time, a block sounded like a hit. Why: a jab had no low layer at all
  // (impact.weight began at energy .45), the old weights were 95 % below 200 Hz, where a laptop plays nothing, and four of the nine light fists were the same hollow thud.
  //   hit    fist or sole + mass + the body of the struck robot, which goes on sounding
  //   block  one dead, dry plate, then the damper lets air out: no mass, no debris, no ring
  //   parry  two hard bars that ring for a second, and everything else steps back
  const H = (k, c) => n(`mix/hit/${k}`, c), when = (l, w) => Object.assign({}, l.when, w), at = (param, ...curve) => ({ param, curve })
  for (const l of S['impact.contact'].layers) {
    if (l.clips[0].includes('/light_')) Object.assign(l, { clips: H('fist', 12), pitchRange: [-1.6, 1.6], gainRange: [-2, 1] }); else { l.pitchRange = [-1.4, 1.4]; if (l.clips[0].includes('/hard_')) l.gain += 1.5 }
    l.gain += l.clips[0].includes('/fist_') ? 5.5 : 3.5
  }
  const heavy = S['impact.weight'], push = { clips: H('push', 9), gain: 0.5, gainRange: [-1.5, 1], pitchRange: [-1.5, 1.5], align: 'hit', wet: 0.15 }, target = at('target', [180, -5], [300, -2], [420, 0], [900, 3])
  S['impact.push'] = { bus: 'impacts', priority: 86, max: 3, duck: [{ bus: 'music', db: -2, attack: 0.02, hold: 0.06, release: 0.35 }, { bus: 'machines', db: -4, attack: 0.005, hold: 0.06, release: 0.15 }], layers: [{ ...push, when: { energy: [null, 0.4499] }, by: { gain: [target, at('energy', [0.2, -4], [0.33, 0], [0.45, 2])], pitch: at('target', [180, 4], [420, 0], [900, -4]) } }] }
  heavy.layers = [{ clips: H('mass', 9), gain: -2, gainRange: [-1, 1], pitchRange: [-1, 1], align: 'hit', wet: 0.2, when: { energy: [0.45, null] }, by: { gain: [target, at('energy', [0.45, -4], [0.79, -1.5], [0.82, 1.5], [1.0, 4.5], [1.2, 6])], pitch: at('target', [180, 4], [420, 0], [900, -4]) } }]
  // Peaks of heavy blows already reach the limiter: more level would only be pressed flat. What makes the last step bigger is a second, deeper body just after the crack, and it lasts longer.
  heavy.layers.push({ clips: H('mass', 9), gain: 1, gainRange: [-1, 1], pitch: -5, pitchRange: [-1, 1], delay: 0.022, align: 'hit', wet: 0.35, when: { energy: [0.79, null] }, by: { gain: [target, at('energy', [0.8, 0], [1.2, 3])] } })
  for (const [e, l] of Object.entries(c.events)) if (l.includes('impact.weight')) c.events[e] = l.flatMap((x) => (x === 'impact.weight' ? ['impact.push', x] : [x]))
  for (const r of Object.keys(R)) if (S[`armour.${r}`]) S[`armour.${r}`].layers.push({ clips: H(`struct_${r}`, 5), gain: -5, gainRange: [-1.5, 1], pitchRange: [-1, 1], align: 'hit', wet: 0.4, by: { gain: at('energy', [0.2, -4], [0.33, -1], [0.6, 0], [1, 4]) } })

  // ANUBIS is hollow bronze on stone: a heavy blow sets the whole figure humming, low and for a second, and nothing on him rattles (clips: tools/make_robots.py)
  louder('anubis.step', 2); louder('anubis.effort', 1.5)      // was 3 dB softer than the lightest boxer, for the second heaviest walk
  S['armour.anubis'].layers.push({ clips: n('mix/bot/anubis_toll', 3), gain: -7, gainRange: [-1.5, 1], pitchRange: [-1, 1], align: 'hit', wet: 0.5, when: { energy: [0.33, null] }, by: { gain: at('energy', [0.33, -5], [0.6, 0], [1, 3]) } })
  // "Armour gone" was one and the same pool of seven dry, hollow knocks for all ten robots, and most hits of a fight land on bare spots: two of them came from a shed door. They step back behind the robot's own body.
  for (const r of Object.keys(R)) for (const l of S[`armour.${r}`]?.layers ?? []) if (l.clips.frame) Object.assign(l, { clips: { ...l.clips, frame: l.clips.frame.filter((k) => !/_0[26]$/.test(k)) }, pitchRange: [-2, 2], gainRange: [-3, 1], gain: l.gain - 2 })
  louder('frost.latch', -5)

  S['guard.hit'] = { ...S['guard.hit'], layers: [
    { clips: H('guard', 8), gain: 1.5, gainRange: [-1.5, 1], pitchRange: [-1.5, 1.5], align: 'hit', wet: 0.1, by: { gain: at('energy', [0.15, -3], [0.4, 0], [0.9, 3]), pitch: at('energy', [0.15, 2], [0.4, 0], [0.9, -2.5]) } },
    { clips: H('valve', 8), gain: -3, gainRange: [-1.5, 1], pitchRange: [-1.5, 1.5], delay: 0.05, delayRange: [0, 0.02], wet: 0.2, by: { gain: at('energy', [0.15, -3], [0.5, 0], [1, 3]) } }] }
  for (const r of Object.keys(R)) if (S[`armour.${r}.block`]) S[`armour.${r}.block`].layers.forEach((l) => Object.assign(l, { gain: -7, length: 0.12, fadeOut: 0.09, wet: 0.1 }))
  S['guard.parry'] = { ...S['guard.parry'], layers: [{ clips: H('parry', 8), gain: 3, gainRange: [-1.5, 1], pitchRange: [-2, 2], align: 'hit', wet: 0.8 }], duck: [{ bus: 'music', db: -9, attack: 0.02, hold: 0.4, release: 0.9 }, { bus: 'machines', db: -12, attack: 0.005, hold: 0.4, release: 0.5 }, { bus: 'ambience', db: -6, attack: 0.01, hold: 0.4, release: 0.6 }] }

  // Heard in two rounds as "a wet plop" and "bubbling": single drops that fall up to a second after a machine hit the wet roof. The splash itself stays.
  for (const k of ['slam', 'fall']) Object.assign(S[`floor.neon_heights.${k}`].layers[0], { length: k === 'slam' ? 0.5 : 0.32, fadeOut: 0.22, lowpass: 2600, gain: S[`floor.neon_heights.${k}`].layers[0].gain - 3 }), (S[`floor.neon_heights.${k}`].layers[1].gain += 4)
  // "A kitchen utensil": RONIN's locking joint is made from a pan. And FROST's wave of cold sprayed louder than the blow behind it.
  for (const l of S['ronin.latch'].layers) l.gain -= 4; for (const l of [...S['ronin.joint'].layers, ...S['ronin.effort'].layers]) Object.assign(l, { gain: l.gain - 3, lowpass: 3500 })
  S['signature.ronin.wave'].layers[0].clips = n('mix/bot/ronin_wave', 3)   // the old one was a wash that stood still for three quarters of a second; this one leaves him
  for (const l of S['signature.ronin.release'].layers) Object.assign(l, { lowpass: 4200, gain: l.gain - 2 })   // heard as a gunshot instead of a blade that sets off
  louder('signature.frost.wave', -4); louder('signature.frost.release', -2)

  // Music: 2 dB lower for good (buses above), and it steps back further for what is big.
  const room = (id, db, hold) => { for (const d of S[id]?.duck ?? []) if (d.bus === 'music') Object.assign(d, { db: Math.min(d.db, db), hold: Math.max(d.hold ?? 0, hold), attack: 0.02 }) }
  room('impact.weight', -5.5, 0.14); room('guard.break', -7, 0.3); room('ko.hit', -11, 1); room('round.ko', -11, 1); for (const r of Object.keys(R)) room(`signature.${r}.hit`, -8, 0.35)
  louder('ko.hit', 3); S['ko.hit'].layers[1].gain += 0.5
  for (const r of Object.keys(R)) if (S[`signature.${r}.hit`]) for (const l of S[`signature.${r}.hit`].layers) if (/weight_/.test(l.clips[0])) Object.assign(l, { gain: -0.5, by: { gain: at('mass', [180, -3], [420, 0], [900, 2]), pitch: l.by?.pitch } }); else if (l.align === 'hit') l.gain += 2.5
  for (const s of Object.values(S)) for (const l of s.layers) if (Array.isArray(l.clips)) { const old = l.clips.some((k) => /^impacts\/weight_/.test(k)); if (old) l.clips = H('mass', 9) }

  // ---- Robots: clips made again by tools/make_robots.py (swapped above). New: a drive that fails instead of a healthy motor with something loose beside it.
  for (const [r, o] of Object.entries(R)) if (json('clips/bot.json').sources[`mix/bot/${r}_sick`]) {
    const less = (id, db) => { const l = o.loops.find((x) => x.id === id); if (l) (l.by.gain = [l.by.gain].flat()).push(at('critical', [0, 0], [1, db])) }
    less('arm', -9); less('leg', -9); less('strain', -6); less('rev', -6); less('chuff', -14)
    loop(o, 'sag').gain += 4
    o.loops.push({ id: 'sick', clip: `mix/bot/${r}_sick`, gain: loop(o, 'leg').gain + (r === 'brass' || r === 'anubis' ? 4 : 1), xfade: 0.2, attack: 0.05, release: 0.3, wet: 0.6, by: { gain: [at('critical', [0, -62], [0.3, -10], [1, 0]), at('load', [0.08, -14], [0.3, -4], [0.8, 0]), at('alive', [0, -80], [1, 0])] } })
  }

  // ---- Time up: one signal for all arenas that nothing else in the game uses, a steam whistle as at the end of a shift. The arena's own strokes stay underneath, softer.
  S['time.up'] = { bus: 'impacts', at: 'center', priority: 93, max: 1, duck: [{ bus: 'music', db: -10, attack: 0.03, hold: 1.8, release: 1.6 }, { bus: 'machines', db: -8, attack: 0.02, hold: 1.8, release: 1 }], layers: [{ clips: ['mix/time_up'], gain: 1, wet: 0.7 }, { clips: ['mix/time_up'], gain: 2, delay: 0.95, pitch: -0.4, wet: 0.7 }] }
  c.events.timeup = ['round.end', 'time.up', '@arena.end']; for (const a of Object.keys(end)) louder(`${a}.end`, -7)

  // ---- Blackout: a dark flooded bunker hall, power off (clips: tools/make_blackout.py). Quiet, so that the robots are all there is, as in the picture.
  const B = (k, x) => n(`mix/blackout/${k}`, x), copy = (o) => JSON.parse(JSON.stringify(o)), own = (o) => { for (const l of o.layers) l.clips = l.clips.map((k) => k.replace('floors/neon_heights/', 'mix/blackout/floor_')); return o }
  const one = (layers, o = {}) => ({ bus: 'ambience', layers, ...o })
  S['blackout.drop'] = one([{ clips: B('drop', 7), gain: 0, gainRange: [-9, 2], pitchRange: [-2, 2] }]); S['blackout.knock'] = one([{ clips: B('knock', 6), gain: 1, gainRange: [-6, 1], pitchRange: [-2, 1] }]); S['blackout.strain'] = one([{ clips: B('strain', 4), gain: 2, gainRange: [-4, 1], pitchRange: [-2, 1] }])
  for (const k of ['slam', 'fall', 'part', 'wall']) S[`floor.blackout.${k}`] = own(copy(S[`floor.neon_heights.${k}`]))
  for (const [k, db] of [['slam', -5], ['fall', -8]]) S[`floor.blackout.${k}`].layers.push({ clips: B('splash', 5), gain: db, gainRange: [-2, 1], pitch: -3, pitchRange: [-1, 1], delay: 0.03, wet: 0.7 })
  S['blackout.wade'] = { bus: 'machines', priority: 30, max: 2, cooldown: 0.05, layers: [{ clips: B('wade', 5), gain: -15, gainRange: [-3, 1], pitchRange: [-3, 2], wet: 0.8, by: { gain: at('mass', [180, -4], [420, 0], [900, 3]), pitch: at('mass', [180, 2], [900, -4]) } }] }
  const sign = (layers, priority) => ({ bus: 'impacts', at: 'center', priority, max: 1, layers })
  S['blackout.ready'] = sign([{ clips: ['mix/blackout/lamps'], gain: -7, wet: 1 }], 50)                                         // the only light comes on
  S['blackout.start'] = sign([{ clips: B('door', 4), gain: -1, wet: 1 }, { clips: S['earth.start'].layers[0].clips, gain: -5, align: 'hit' }], 80)
  S['blackout.ko'] = sign([{ clips: B('door', 4), gain: 3, pitch: -3, wet: 1 }, { clips: B('strain', 4), gain: -6, delay: 1, wet: 1 }], 85); S['blackout.result'] = sign([{ clips: B('strain', 4), gain: -6, wet: 1 }], 55)
  S['blackout.end'] = sign(strokes(B('door', 4), -8), 92)
  const scatter = (id, every, gap, where) => ({ id, mode: 'scatter', sound: `blackout.${id}`, every, gap, at: where })
  c.tune = (p) => (p.arenas.blackout.music = 'earthrise')            // no piece of its own yet; set after the music is joined
  A.blackout = { floor: 'concrete', reverb: { ir: 'mix/blackout/ir', level: -7, predelay: 0 }, slots: { ready: 'blackout.ready', start: 'blackout.start', ko: 'blackout.ko', end: 'blackout.end', result: 'blackout.result', step: 'blackout.wade', slam: 'floor.blackout.slam', fall: 'floor.blackout.fall', part_land: 'floor.blackout.part', wall: 'floor.blackout.wall' },
    loops: [{ id: 'hall', clip: 'mix/blackout/hall', gain: 4, xfade: 2, attack: 1.5, release: 1 }, scatter('drop', 2.2, 0.5, [0, 3, -5, 16]), scatter('knock', 9, 4, [0, 3, -12, 18]), scatter('strain', 19, 10, [0, 4, -10, 14])] }
  for (const e of ['step', 'land', 'land.hurt']) c.events[e] = [...c.events[e], '@arena.step']

  // ---- What moves is what is heard (runtime/life.js; events and times: art/arenas/*/life.py; clips: tools/make_life.py). Chance keeps only what nobody can see.
  const life = (k, x) => (x ? n(`mix/life/${k}`, x) : [`mix/life/${k}`]), without = (a, ...ids) => (A[a].loops = A[a].loops.filter((l) => !ids.includes(l.id)))
  const run = (name, clip, gain, o = {}) => ({ id: name, clip: `mix/life/${clip}`, gain, follow: name, xfade: 1, attack: 0.5, release: 0.6, by: { gain: at(name, [0, -80], [0.12, -20], [1, 0]), pitch: at(name, [0, -9], [1, 0]) }, ...o })      // a drive that runs down when the works stop
  without('ironworks', 'hammer', 'pour', 'crane', 'plates')
  S['iron.press'] = { ...S['iron.hammer'], priority: 24, max: 1, layers: [{ ...S['iron.hammer'].layers[0], gain: 2, gainRange: [-3, 0], pitch: -3, pitchRange: [-1.5, 1], align: 'hit' }] }; delete S['iron.hammer']; delete S['iron.crane']; delete S['iron.plates']
  S['iron.ready'].layers[0].clips = ['world/iron/crane_1']; S['iron.pour'] = one([{ clips: life('pour_start'), gain: 1, gainRange: [-1, 0], pitchRange: [-1, 1] }], { priority: 22, max: 1 })
  S['iron.door'] = one([{ clips: life('door_open', 2), gain: 0, gainRange: [-2, 0], pitchRange: [-1, 1] }], { priority: 22, max: 2 }); S['iron.door.shut'] = one([{ clips: life('door_shut', 3), gain: 2, gainRange: [-2, 0], pitchRange: [-1, 1], align: 'hit' }], { priority: 23, max: 1 })
  const door = [11.6, 0, -27], slab = [[-21, 0.3, -8.2], [21, 0.3, -8.2]]
  A.ironworks.life = { hold: 6.5,
    on: { press: [{ play: 'iron.press', at: [-10.4, 0, -25] }], pour: [{ play: 'iron.pour', at: [3.8, 0, -39.4] }], door: [{ play: 'iron.door', at: door }, { play: 'iron.door', at: door, after: 8 }, { play: 'iron.door.shut', at: door, after: 8.88 }] },
    move: { pour: { on: 'pour', spans: [[0, 8.6]], path: [[3.8, 0, -39.4]] }, crane: { on: 'crane', spans: [[0, 16], [27, 43]], back: true, path: [[-9.5, 6, -70.6], [9.5, 6, -70.6]] }, slabA: { on: 'slab', every: 2, turn: 0, spans: [[0, 17.5]], path: slab }, slabB: { on: 'slab', every: 2, turn: 1, spans: [[0, 17.5]], path: slab } } }
  // At a K.O. the whole works stand still for 6.5 s and are silent; only the air of the hall stays. Then they start again, further back, because the fight is over.
  const still = [at('works', [0, -80], [0.12, -24], [0.6, -5], [1, 0]), at('over', [0, 0], [1, -5])]
  loop(A.ironworks, 'works').by = { gain: still }; loop(A.ironworks, 'ladle').by.gain = [loop(A.ironworks, 'ladle').by.gain, at('works', [0, -14], [1, 0])]; for (const h of ['hallL', 'hallR']) loop(A.ironworks, h).by = { gain: at('works', [0, -6], [1, 0]) }
  for (const l of A.ironworks.loops) if (l.mode === 'scatter' && l.id !== 'sparks') l.every = at('works', [0.95, 0], [1, { smith: 0.025, clang: 0.06, steam: 0.035 }[l.id]]); loop(A.ironworks, 'sparks').every = [loop(A.ironworks, 'sparks').every, at('works', [0, -1], [0.95, -1], [1, 0])]
  A.ironworks.loops.push(run('pour', 'pour', 2, { attack: 0.5, release: 0.9 }), run('crane', 'crane', 2, { attack: 1.2, release: 1 }), ...['slabA', 'slabB'].map((k) => run(k, 'slab', -6, { attack: 2, release: 1.5 })))

  // Sunset Shrine. Nobody strikes the bell in the picture: it swings after a K.O. and a little after a heavy fall, so it rings only then. Gusts come when the leaves fly.
  without('sunset_shrine', 'bell', 'visitor', 'gusts'); delete S['shrine.visitor']
  for (const l of S['shrine.ko'].layers) if (l.clips[0].includes('great_bell')) l.delay = 0.65
  Object.assign(S['shrine.bell'], { cooldown: 5 }); S['shrine.bell'].layers[0].gain = -4
  S['shrine.birds'] = one([{ clips: life('birds', 2), gain: 5, gainRange: [-2, 0], pitchRange: [-1.5, 1.5] }], { priority: 24, max: 1, cooldown: 4 })
  S['shrine.tread'] = one([{ clips: ['world/shrine/earth_1', 'world/shrine/earth_3', 'world/shrine/earth_4'], gain: 4, gainRange: [-2, 0], pitch: -6, pitchRange: [-1, 1], lowpass: 420, fadeIn: 0.03, wet: 1 }], { priority: 18, max: 2 })
  const bell = [11.6, 3.5, -2.4], leaves = [0, 3, -5]
  A.sunset_shrine.life = { gust: 0.75, on: {
    birds: [{ play: 'shrine.birds', at: 'event' }], slam: [{ play: 'shrine.bell', at: bell, least: 1 }, { play: 'shrine.gust', at: leaves, least: 1.2, after: 0.2 }], ko: [{ play: 'shrine.gust', at: leaves, after: 0.3 }], winner: [{ play: 'shrine.gust', at: leaves, after: 1 }], gust: [{ play: 'shrine.gust', at: leaves }],
    giant: [0, 1, 2, 3, 4, 5].map((i) => ({ play: 'shrine.tread', at: [-30 + 7 * i, 0, -120], after: 3.8 * i })) } }

  // Neon Heights: tubes that fail, and the train on its bridge. Blackout: the bats, the thing that crawls behind the drums, the lamp over the far gate.
  without('neon_heights', 'flicker', 'train'); S['neon.flicker'].cooldown = 2.5
  const tube = [{ play: 'neon.flicker', at: 'event' }]; A.neon_heights.life = { on: { train: [{ play: 'neon.train', at: [0, 3, -50], after: 3 }] } }
  for (const e of ['tube', ...['aoi', 'hotel', 'karaoke', 'kazemi', 'men', 'takane', 'tsuki', 'yakou', 'nh07', 'noktura'].map((s) => 'sign_' + s)]) for (const p of ['stutter', 'out', 'strike']) A.neon_heights.life.on[`${e}.${p}`] = tube
  S['blackout.bats'] = one([{ clips: life('bats'), gain: -5, gainRange: [-3, 0], pitchRange: [-2, 2] }], { priority: 22, max: 1 }); S['blackout.alarm'] = one([{ clips: life('alarm'), gain: 0, gainRange: [-3, 0], pitchRange: [-2, 2] }], { priority: 20, max: 1, cooldown: 2 })
  A.blackout.life = { on: { bats: [{ play: 'blackout.bats', at: 'event' }], 'alarm.strike': [{ play: 'blackout.alarm', at: 'event' }], 'alarm.stutter': [{ play: 'blackout.alarm', at: 'event' }] }, move: { crawler: { on: 'crawler', spans: [[0, 29]], path: [[-3, 0.3, -10.9], [15, 0.3, -10.9]] } } }
  A.blackout.loops.push(run('crawler', 'crawler', -8, { attack: 3, release: 2.5 }))

  // Earthrise, the Moon: "The Catcher". There is no air: what happens out there comes only through ground and deck, dull and low, or over the radio. So the bed is quieter than anywhere else and hits stand alone.
  without('earthrise', 'doors', 'airlock', 'valves', 'pumps'); for (const k of ['door', 'airlock', 'valve', 'pump']) delete S[`earth.${k}`]
  for (const k of ['airL', 'airR']) loop(A.earthrise, k).gain -= 9; for (const k of ['hullL', 'hullR']) loop(A.earthrise, k).gain -= 5; Object.assign(loop(A.earthrise, 'knocks'), { every: 22, gap: 8 }); loop(A.earthrise, 'relays').every = 40; loop(A.earthrise, 'strain').every = 40; loop(A.earthrise, 'ticks').every = 28          // emptiness: one deck sound at a time, seconds apart
  const moon = (id, clips, gain, o = {}, l = {}) => (S[`moon.${id}`] = one([{ clips, gain, gainRange: [-2, 0], pitchRange: [-1, 1], ...l }], { priority: 20, max: 1, ...o })), wire = { wet: 0, gainRange: [-1, 0], pitchRange: [0, 0] }, ear = [2, 2, 2]
  moon('catch', life('catch', 2), 9, { priority: 25 }); moon('set', life('set'), 5, { priority: 22 }); moon('bump', life('bump', 3), 1, { max: 2 }); moon('hop', life('bump', 3), -6, { max: 3 }, { pitch: 4 }); moon('wrench', life('wrench', 2), 2); moon('lock', life('lock'), 6); moon('touch', life('catch', 2), 8, {}, { pitch: -5, lowpass: 300 })
  moon('click', life('click', 2), -15, { cooldown: 8 }, wire); moon('nine', life('mark_nine'), -11, { max: 2 }, wire); moon('ten', life('mark_ten'), -10, { max: 2 }, wire); moon('four', life('mark_four'), -10, { max: 2 }, wire); moon('line', life('line'), -19, {}, wire); S['earth.lamp'] = one([{ ...S['earth.relay'].layers[0] }], { priority: 16, max: 1, cooldown: 14 })
  const hop = (after) => ({ play: 'moon.hop', at: [7, 0, -13], after, free: true })
  A.earthrise.life = { hold: 6.5,
    on: { puff: [{ play: 'moon.click', at: ear }], catch: [{ play: 'moon.catch', at: 'event' }], set: [{ play: 'moon.set', at: 'event' }], gaze: [{ play: 'moon.line', at: ear, after: 1 }],
      marks: [{ play: 'moon.nine', at: ear, x: [4, 6.35] }, { play: 'moon.ten', at: ear, x: [6.35, 7.65] }, { play: 'moon.four', at: ear, x: [7.65, 10] }], toss: [{ play: 'moon.wrench', at: [-9.5, -0.6, -24], after: 3.8 }],
      rover: [4.6, 5.9].map((after) => ({ play: 'moon.bump', at: [16, -5.9, -54], after, x: [20, 50] })).concat([3.7, 5.6, 7.1].map((after) => ({ play: 'moon.bump', at: [12, -5.9, -54], after, x: [-10, 20] }))),
      touchdown: [{ play: 'moon.touch', at: [-34, -4.1, -96] }], door: [{ play: 'moon.lock', at: [19, -6.1, -83] }], 'lamp.stutter': [{ play: 'earth.lamp', at: 'event' }], 'lamp.strike': [{ play: 'earth.lamp', at: 'event' }], ko: [hop(1.62), hop(1.7), hop(1.78)] },
    // Wheels are heard only while they touch the ground: a hop is silent until it lands.
    move: { roverIn: { on: 'rover', x: [20, 50], spans: [[1, 3.4], [4.6, 4.9], [5.9, 8.4]], path: [[34, -5.9, -54], [3, -5.9, -54]] }, roverOut: { on: 'rover', x: [-10, 20], spans: [[0.2, 2.6], [3.7, 4], [5.6, 5.9], [7.1, 8.4]], path: [[3, -5.9, -54], [34, -5.9, -54]] },
      ferryDown: { on: 'descend', spans: [[2, 8]], path: [[-34, -4.1, -96]] }, ferryUp: { on: 'liftoff', spans: [[0, 7]], path: [[-34, -4.1, -96]] } } }
  A.earthrise.loops.push(...['roverIn', 'roverOut'].map((k) => run(k, 'rover', 2, { attack: 0.12, release: 0.12 })), run('ferryDown', 'engine', 2, { attack: 5, release: 0.15 }), run('ferryUp', 'engine', 2, { attack: 0.3, release: 5 }))

  // Lost Circuit: the Sleeper, a giant of stone who moves when the guide looks away (art/arenas/lost_circuit/README.md). Quiet enough to be doubted, like in the picture; hits come first.
  without('lost_circuit', 'stone')
  const giant = (id, clips, gain, o = {}, l = {}) => (S[`jungle.${id}`] = one([{ clips, gain, gainRange: [-2, 0], pitchRange: [-0.8, 0.8], ...l }], { priority: 21, max: 1, ...o }))
  giant('eye', life('stone_eye'), -9); giant('drum', life('stone_drum', 2), -4, { max: 2 }); giant('freeze', life('stone_freeze'), -7); giant('scratch', life('stone_scratch'), -4); giant('shrug', life('stone_shrug'), 0); giant('doze', life('stone_doze'), -5); giant('thumb', life('stone_thumb'), 0, { priority: 25 }); giant('blow', life('blow'), -4); giant('heron', life('heron'), -9)
  A.lost_circuit.life = { on: { ...Object.fromEntries(['eye', 'drum', 'freeze', 'scratch', 'shrug', 'doze', 'thumb'].map((k) => [k, [{ play: `jungle.${k}`, at: 'event' }]])), bird: [{ play: 'jungle.heron', at: 'event' }], blow: [{ play: 'jungle.blow', at: 'event' }, { play: 'jungle.heron', at: 'event', after: 0.25 }] } }

  // ---- What the winner is heard doing (runtime/victory.js; the moves: docs/VICTORY.md; clips: tools/make_victory.py). Below the blows, above the machines at rest; nothing here is a voice.
  M.states.victory = { attack: 0.5, release: 1.5, music: { db: -10 }, ambience: { db: -3 } }          // the stage is his
  const forward = { volt: 5, brass: 5, halo: 4, viper: 4, titan: 5, echo: 4, ronin: 5, frost: 5, anubis: 5, onyx: 5 }
  for (const r of Object.keys(forward)) {
    const v = (id, gain, count = 1, l = {}, o = {}) => (S[`win.${r}.${id}`] = one([{ clips: count > 1 ? n(`mix/victory/${r}/${id}`, count) : [`mix/victory/${r}/${id}`], gain, ...(count > 1 ? { gainRange: [-1.5, 0.5], pitchRange: [-0.6, 0.6] } : {}), wet: 0.7, ...l }], { bus: 'machines', at: 'self', follow: true, priority: 46, max: 3, ...o }))
    const strong = (lo, hi, db) => ({ by: { gain: at('energy', [lo, -db], [hi, 0]) } }), on = { step_L: [{ play: 'step' }], step_R: [{ play: 'step' }] }, is = (beats, id, o = {}) => { for (const b of beats.split(' ')) (on[b] ??= []).push({ play: `win.${r}.${id}`, ...o }) }
    let bend = {}
    if (r === 'volt') {
      v('servo', -7, 3); v('servo_mid', -9, 2); v('servo_tiny', -11, 2); v('servo_long', -8, 2); v('flash', -7, 3); v('fists', -5); v('fans', -9); v('stomp', 1); v('slip', -6); v('thud', -1, 2); v('clank', -5, 3); v('inhale', -6, 2); v('exhale', -5, 3); v('breath', -7); v('sigh', -7); v('rub', -11, 3); v('ting', -12); v('kiss', -7, 2); v('loser', -16); v('relay', -11); v('knee', -4); v('clap', -3, 3)
      is('servo', 'servo'); is('polish.servo thankyou.servo stillthere.servo', 'servo_mid'); is('bow.bow', 'servo_long'); is('photocall.flash', 'flash'); is('everyside.fists_up', 'fists'); is('everyside.fists_up', 'fans', { after: 0.9 }); is('stomp', 'stomp'); is('slip', 'slip'); is('thud', 'thud'); is('clank', 'clank'); is('inhale', 'inhale'); is('exhale', 'exhale'); is('breath', 'breath'); is('sigh', 'sigh'); is('rub', 'rub'); is('ting', 'ting'); is('kiss', 'kiss'); is('loser_hum', 'loser', { who: 'other' }); is('thumb', 'servo_tiny'); is('relay', 'relay'); is('knee', 'knee'); is('clap', 'clap')
      // Three corrections, shorter and shorter.
      S['win.volt.good'] = one([[0.4, 1, 'servo', 3, -7], [0.25, 0.4, 'servo_mid', 2, -9], [0, 0.25, 'servo_tiny', 2, -11]].map(([lo, hi, k, c_, gain]) => ({ clips: n(`mix/victory/volt/${k}`, c_), gain, gainRange: [-1, 0], pitchRange: [-0.5, 0.5], wet: 0.7, when: { energy: [lo, hi] } })), { bus: 'machines', at: 'self', follow: true, priority: 46, max: 2 }); is('goodside.servo', 'good')
      bend = { stillthere: [[1.7, 0, 0], [2.2, -12, 0], [3.1, -12, 0], [3.7, 0, 0]] }        // he stops his own fans to listen
    } else if (r === 'brass') {
      v('whistle_L', -3); v('whistle_R', -3); v('whistle_out', -6); v('belly', -4, 8, { gainRange: [-1, 0], pitchRange: [0, 0], ...strong(0.45, 0.9, 5) }, { max: 5 }); v('bell', 0); v('shriek_1', -9); v('shriek_2', -7); v('shriek_3', -5); v('plug', -6); v('boom', 3); v('chuff', 0, 9, { gainRange: [-3, 1.5], pitchRange: [-2, 2], by: { gain: at('energy', [0.3, -8], [1, 0]), pitch: at('energy', [0.5, -2], [0.95, 2]) } }, { max: 4 }); v('chuff_big', 0, 2); v('rivet', -7); v('pat', -8, 3); v('crackle', -9); v('rub', -13, 2); v('servo', -8, 2); v('clap', -4, 3); v('crank', -3, 3, strong(0.4, 0.9, 5)); v('clank', -4, 2); v('knock', -6, 2); v('needle', -8); v('tick', -14, 3); v('exhale', -8); v('leak', -13); v('pfff', -7)
      is('whistle_L', 'whistle_L'); is('whistle_R', 'whistle_R'); is('belly', 'belly'); is('bell', 'bell'); for (const i of [1, 2, 3]) is(`shriek_${i}`, `shriek_${i}`); is('plug', 'plug'); is('boom', 'boom'); is('chuff', 'chuff'); is('quietfire.chuff', 'chuff_big'); is('rivet', 'rivet'); is('pat', 'pat'); is('crackle', 'crackle'); is('rub', 'rub'); is('servo', 'servo'); is('clap', 'clap'); is('crank.crank', 'crank'); is('whistle_out', 'whistle_out'); is('clank', 'clank'); is('gauge_knock', 'knock'); is('knockgauge.tick', 'needle'); is('tick', 'tick'); is('thumb', 'servo'); is('exhale', 'exhale'); is('steam', 'leak'); is('sitsteam.clank', 'servo'); is('sitsteam.clank', 'pfff')
      is('bellylaugh', 'chuff', { after: 4.47, every: 0.667, times: 4, fade: 0.2, energy: 0.75 }); is('warmhands', 'chuff', { after: 2.67, energy: 0.45 }); is('knockgauge', 'chuff', { after: 2.13, energy: 0.55 })          // puffs that the picture shows and nobody names
      bend = { cantear: [[0.2, 0, 0], [0.6, 5, 0], [2.3, 5, 0], [2.8, 0, 0]], valves: [[0.8, 0, 0], [3.2, 4, 3], [3.35, -12, -3], [4.8, 0, 0]], crank: [[2.3, 0, 0], [3, -8, -3], [3.6, -3, 0]], quietfire: [[0.5, 0, 0], [0.85, -48, -5], [3.15, -48, -5], [3.25, 3, 0], [4, 0, 0]], sitsteam: [[1.1, 0, 0], [1.8, 2, 0], [3.4, -9, -3]] }
    } else if (r === 'halo') {
      v('thrust', -10); v('feathers', -11); v('fan_shut', -12, 2); v('fan_open', -14); v('ring_tilt', -18); v('ring_spin', -16); v('ring_set', -13); v('snap', -13); v('tick', -19, 3); v('brush', -11); v('breath', -13); v('toe', -17); v('stop', -13); v('stutter', -9)
      for (const k of ['thrust', 'feathers', 'fan_shut', 'fan_open', 'ring_tilt', 'ring_spin', 'ring_set', 'snap', 'brush', 'breath', 'toe', 'stop', 'stutter']) is(k, k); is('feather_tick', 'tick')          // let_go: a feather makes no sound. waver: only her turbine
      bend = { ascend: [[1.2, 0, 0], [2.2, 3, 2.5], [4.5, 1, 2]], halospin: [[1.3, 0, 0], [3.25, -2, 0.4], [3.35, -10, 0.4], [4.4, -7, 0]], featheraway: [[1.4, 0, 0], [1.5, -11, 0], [3, -11, 0]], thirdleft: [[1.95, 0, 0], [2.05, -4, -1.2], [2.2, 1, 0.4], [2.35, -3, -0.9], [2.55, 0, 0]], twofingers: [[1.5, 0, 0], [1.65, 3, 1.5], [2.1, 0, 0]], noground: [[1, 0, 0], [2.3, -7, -4], [2.6, -7, -4], [3.1, 2, 1.5], [3.8, 0, 0]], endstill: [[1.14, 0, 0], [1.18, -45, -1]], onefoot: [[0.7, 0, 0], [1.15, 1, 1], [1.17, -20, -5], [1.24, 0, 0], [1.27, -24, -6], [1.36, -2, -1], [1.4, -16, -5], [1.6, -9, -3]] }
    } else if (r === 'titan') {      // what carries a joke is loud and clear, the rest is his own hydraulics
      v('rev', -3, 2); v('cough', -4, 3); v('clang', 2); v('hush', -9); v('ping', -9, 2); v('beep', -14, 4, { pitchRange: [0, 0] }); v('relay', -11); v('hiss', -6); v('sigh', -8); v('boom', -4, 3, strong(0.6, 0.8, 2)); v('thud', 0); v('creak', -10, 2); v('rattle', -6); v('grip', -7); v('winch_up', -6); v('winch_down', -8)
      for (const k of ['rev', 'cough', 'clang', 'ping', 'beep', 'relay', 'sigh', 'boom', 'hiss', 'thud', 'creak', 'rattle', 'grip', 'winch_up', 'winch_down']) is(k, k); is('ringing', 'hush', { after: 1.62, energy: 0.6 })
      S['win.titan.move'] = { ...S['titan.joint'], layers: S['titan.joint'].layers.map((l) => ({ ...l, gain: l.gain - 12, pitch: (l.pitch ?? 0) + 3 })) }; for (const b of 'arm_out wave_on pat hand_out closes offer hands_up hm nod top cheer'.split(' ')) on[b] = [{ play: 'win.titan.move' }]          // his joints groan like a horn when nothing covers them
      bend = { halfcheer: [[0.6, 0, 0], [0.8, 4, 4], [1.6, 3, 3], [2.4, -5, -3], [3.6, 0, 0]], snapped: [[1.2, 0, 0], [1.3, -14, 0], [3, -14, -1], [3.8, 0, 0]], wristhold: [[0.2, 0, 0], [0.4, 3, 1], [1.7, 3, 1], [1.9, -10, -2]], sitdown: [[0.9, 0, 0], [2.1, -5, -3], [4, -7, -4]], backaway: [[0.4, 0, 0], [0.8, -7, -2]] }
    } else if (r === 'echo') {
      v('spring', -4, 5, strong(0.3, 1, 6)); v('clap', -3, 3, strong(0.6, 1, 3)); v('squeak', -10, 3); v('rubber', -5, 8, strong(0.4, 0.88, 5), { max: 5 }); v('tss', -9); v('choke', -8); v('puff', -8, 2, strong(0.5, 0.8, 3)); v('air_out', -7); v('flop', -9, 2); v('pop', -3); v('bump', 0); v('creak', -7, 2)
      for (const k of ['spring', 'clap', 'squeak', 'rubber', 'tss', 'choke', 'puff', 'air_out', 'flop', 'pop', 'bump', 'creak']) is(k, k); is('winds', 'creak', { energy: 0.6 }); is('tap', 'rubber', { energy: 0.7 })
      on.land = [{ play: `${r}.land` }]; for (const b of 'boot_l boot_r'.split(' ')) on[b] = [{ play: 'step' }]; for (const b of 'hand_up lifts ear_sinks strain'.split(' ')) on[b] = [{ play: `${r}.joint` }]          // giggle, silence, nothing, waits: without a sound on purpose
      bend = { again: [[1.7, 0, 0], [1.9, -14, 0]], listenout: [[0.7, 0, 0], [0.9, -20, 0], [2.7, -20, 0], [2.8, -8, 0]], footforgotten: [[0.7, 0, 0], [0.9, -10, 0]] }
    } else if (r === 'ronin') {
      // small and exact: the blade is loud once, the rest is leather, cloth and the strips. silence, notices, back: without a sound on purpose
      v('grip', -9); v('draw', -4); v('sheathe', -5); v('wipe', -10); v('swish', -6, 2); v('tick', -10, 3); v('strips', -12, 2); v('rattle', -11); v('creak', -11); v('hand', -9); v('felt', -11, 2); v('cloth', -10); v('kneel', -5); v('breath', -9); v('sigh', -9); v('pat', -9, 6, strong(0.3, 0.9, 5), { max: 4 }); v('tap', -9, 6, strong(0.3, 0.9, 4), { max: 4 }); v('scrape', -7); v('settle', -8); v('gears', -8); v('stop', -7)
      for (const k of ['grip', 'swish', 'sheathe', 'wipe', 'tick', 'strips', 'creak', 'felt', 'cloth', 'kneel', 'breath', 'pat', 'tap', 'scrape', 'settle', 'gears', 'stop', 'hand']) is(k, k)
      is('sheathe.swish', 'draw'); is('catch', 'hand', { energy: 0.6 }); is('whoosh', 'swish'); is('close right', 'tick'); is('bow', 'cloth', { energy: 0.5 }); is('sheathe.tick', 'strips'); is('halfbreath.breath', 'sigh'); is('halfbreath.strips', 'rattle')
      S['win.ronin.look'] = { ...S['ronin.joint'], layers: S['ronin.joint'].layers.map((l) => ({ ...l, gain: l.gain - 5 })) }; on.look = on.right = [{ play: 'win.ronin.look' }]          // the neck
      bend = { sheathe: [[0.6, 0, 0], [0.8, -14, -1], [1.67, -14, -1], [2.2, 0, 0]], candle: [[0.9, 0, 0], [1.3, -8, -1], [3.3, -8, -1], [3.9, 0, 0]], lastbow: [[1.1, 0, 0], [1.4, -12, -1], [2.4, -12, -1], [3.2, 0, 0]], impatient: [[0.3, 0, 0], [0.6, -8, 0]], halfbreath: [[0.7, 0, 0], [1.0, -10, -2], [2, -4, -1]] }
    } else if (r === 'frost') {
      // exact and cold: gas, ice, one compressor. silence: without a sound on purpose, his machine stops instead
      v('scratch', -11, 3); v('breath', -9, 2); v('fog', -5); v('inhale', -11); v('stamp', -2); v('knock', -7, 3, strong(0.4, 0.8, 4)); v('line', -7); v('crackle', -10, 2, strong(0.4, 0.8, 5)); v('stop', -8); v('tick', -13, 4, {}, { max: 4 }); v('clap', -3); v('ting', -14, 4, {}, { max: 4 }); v('drip', -11); v('door', -7); v('creak', -8, 3, strong(0.5, 0.7, 3)); v('patter', -6); v('wipe', -13); v('wheel', -12, 2); v('off', -7)
      for (const k of ['scratch', 'breath', 'inhale', 'knock', 'crackle', 'stop', 'tick', 'clap', 'ting', 'creak', 'wipe']) is(k, k)
      is('thud', 'stamp'); is('hiss', 'line'); is('servo', 'wheel'); is('clack', 'door'); is('servos_down', 'off'); is('drop.ting', 'drip'); is('drop.knock', 'stop'); is('coldbreath.breath', 'fog'); is('defrost.crackle', 'patter')
      S['win.frost.look'] = { ...S['frost.joint'], layers: S['frost.joint'].layers.map((l) => ({ ...l, gain: l.gain - 5 })) }; on.servo.push({ play: 'win.frost.look' })
      bend = { freezeframe: [[0.77, 0, 0], [0.85, -30, 0], [2.9, -30, 0], [3.6, 0, 0]], finalwarning: [[2.2, 0, 0], [2.4, -12, 0], [3.4, -12, 0], [4, 0, 0]], clockout: [[2.1, 0, 0], [3.2, -18, -5]] }
    } else if (r === 'anubis') {
      // stone, bronze and sand, each with time to end. silence: on purpose without a sound, his machine holds still with him
      v('catch', -9, 2); v('sink', -9); v('ring', -9); v('leafring', -9); v('thinring', -13); v('leaf', -11, 6, strong(0.4, 0.8, 5), { max: 6 }); v('plates', -11, 2); v('block', -3); v('deep', -3); v('pour', -13); v('trickle', -16, 2); v('grain', -17); v('draw', -8); v('shut', -7); v('ball', -4); v('ear', -14, 3); v('lock', -5); v('tremble', -13)
      is('relay', 'catch'); is('ringing', 'ring'); is('collar.ringing', 'leafring'); is('straighten.ringing', 'thinring'); is('feather_tick', 'leaf'); is('clack', 'plates'); is('summon.clack', 'shut'); is('statue.clack', 'catch'); is('boom', 'block'); is('sinkhand.boom', 'deep'); is('scrape', 'pour'); is('statue.scrape hiss', 'trickle'); is('ting', 'grain'); is('inhale', 'draw'); is('thud', 'ball'); is('tick', 'ear'); is('stop', 'lock'); is('rattle', 'tremble'); is('creak', 'sink')
      S['win.anubis.look'] = { ...S['anubis.joint'], layers: S['anubis.joint'].layers.map((l) => ({ ...l, gain: l.gain - 5 })) }; on.servo = [{ play: 'win.anubis.look' }]
      const still = (from, to) => [[from, 0, 0], [from + 0.3, -16, 0], [to, -16, 0], [to + 0.8, 0, 0]]; bend = { lights: still(1.33, 3.3), collar: still(3.2, 5), silence: still(1.33, 5.6), straighten: still(1.8, 4), statue: still(1.7, 4) }
    } else if (r === 'onyx') {
      // fire behind a door, bellows, claws. What is terrible about it is when the fire stops: silence and quiet cut or lower it
      v('in', -7); v('out', -8); v('open', -5); v('cutroar', -1); v('claw', -5, 3); v('drive', -2); v('tap', -12, 4, strong(0.4, 0.7, 4), { max: 4 }); v('seam', -9, 4, strong(0.4, 0.7, 4), { max: 4 }); v('bent', -8, 2, strong(0.4, 0.8, 4)); v('plate', -7); v('taut', -3); v('chain', -12, 2); v('embers', -12, 2); v('quench', -5); v('steam', -11, 3); v('low', -12); v('tread', -11, 6, strong(0.2, 0.9, 6), { max: 4 })
      is('inhale', 'in'); is('exhale', 'out'); is('fan_open', 'open'); is('boom', 'cutroar'); is('tearfloor.boom', 'drive'); is('scratch', 'claw'); is('clack', 'tap'); is('closewound.clack', 'seam'); is('creak', 'bent'); is('clank', 'plate'); is('circle.clank', 'taut'); is('servo fists_up servos_down', 'chain'); is('crackle', 'embers'); is('tss', 'quench'); is('hiss', 'steam'); is('quiet', 'low'); on.boot_l = [{ play: 'step' }]; for (const b of ['step_L', 'step_R', 'boot_l']) on[b] = [...on[b], { play: 'win.onyx.tread' }]
      S['win.onyx.look'] = { ...S['onyx.joint'], layers: S['onyx.joint'].layers.map((l) => ({ ...l, gain: l.gain - 4 })) }; for (const b of ['servo', 'fists_up', 'servos_down']) on[b].push({ play: 'win.onyx.look' })
      const out = (from, to, db = -36) => [[from, 0, 0], [from + 0.06, db, 0], [to, db, 0], [to + 1, 0, 0]]; bend = { stillhungry: out(2.27, 3.5), roar: out(1.63, 6.6), almostcalm: out(1.13, 2.4), turnback: [[2.4, 0, 0], [2.7, -12, -1]], halves: [[2.67, 0, 0], [3, -10, -1]], circle: out(3.93, 5.2, -14), hornhide: out(1.13, 1.4, -14) }
    } else {
      v('servos_down', -10); v('servo', -14, 3); v('rib_1', -12); v('rib_2', -10); v('rib_3', -8); v('clack', -4); v('scratch', -4); v('tap', -7, 3); v('claw', -4); v('scrape', -15, 5); v('smooth', -16, 2); v('tail', -11)
      for (const k of ['servos_down', 'rib_1', 'rib_2', 'rib_3', 'clack', 'scratch', 'tap', 'scrape', 'smooth']) is(k, k); is('claw_down', 'claw'); is('circle_closed', 'tap', { energy: 0.5 }); is('nod look tuck point tilt', 'servo'); is('tail_tap', 'tail'); is('tail_up', 'servo')
      bend = { listen: [[2.1, 0, 0], [3.9, -30, -5]], coil: [[2.3, 0, 0], [4.1, -30, -6]], count: [[2.9, 0, 0], [3.2, -10, -2]], pointnext: [[1.4, 0, 0], [1.6, -18, -2]] }
    }
    for (const [id, s] of Object.entries(S)) if (id.startsWith(`win.${r}.`)) for (const l of s.layers) l.gain += forward[r]
    R[r].victory = { on, bend }
  }

  // Steps: ten takes each (five new ones from make_robots.py), and more room for chance.
  for (const r of Object.keys(R)) for (const id of [`${r}.step`, `${r}.push`]) for (const l of S[id]?.layers ?? []) if (Array.isArray(l.clips) && l.clips.includes(`mix/bot/${r}_step_1`)) Object.assign(l, { clips: n(`mix/bot/${r}_step`, 10), gainRange: [-4.5, 1.5], pitchRange: [-2, 1.5] })

  // ---- Falling, landing hard and getting up: every part that meets the floor (runtime/falls.js). The clips are the robot's own, all of them load with him anyway.
  bodies(c)
  c.events.touch = ['@self.limb', 'floor.step', '@arena.step']; c.events['touch.body'] = ['@self.heap', 'floor.step', '@arena.step']; c.events.getup = ['@self.drive_burst']
  // Thrown up by a blow he comes down in two beats: the landing on his feet, a tenth of a second later knee and hand. A lighter first beat laid the motors bare: they whined.
  c.events['land.hurt'] = ['@self.land', 'floor.step', '@arena.step']; c.events['land.knee'] = ['@self.limb', 'floor.step', '@arena.step']
  // A block pushes him back: the rear foot grinds over the floor.
  for (const e of ['block', 'block.signature']) c.events[e] = [...c.events[e], '@other.scuff']
  // Crimson Arc is wide now and stands for a moment where it has struck.
  Object.assign(S['signature.ronin.wave'], { fadeOut: 0.24 }); S['signature.ronin.wave'].layers.forEach((l) => Object.assign(l, { gain: l.gain + 4.5, pitch: -2.5 }))

  // ---- Weight of the files
  Object.assign(c.clips, { 'mix/hit/*': { kbps: 56 }, 'mix/hit/mass*': { kbps: 32 }, 'mix/hit/push*': { kbps: 32 }, 'mix/hit/struct*': { kbps: 40 }, 'mix/hit/parry*': { kbps: 64 }, 'mix/bot/*': { kbps: 48 }, 'mix/time_up': { kbps: 48 }, 'mix/blackout/*': { kbps: 48 }, 'mix/blackout/hall': { kbps: 28, trim: false }, 'mix/blackout/strain*': { kbps: 24 }, 'mix/blackout/knock*': { kbps: 24 }, 'mix/blackout/door*': { kbps: 32 }, 'mix/blackout/drop*': { kbps: 32 }, 'mix/blackout/ir': { kbps: 64, trim: false, level: false } })
  Object.assign(c.clips, { 'mix/life/*': { kbps: 40 }, 'mix/victory/*': { kbps: 48 } }); Object.assign(c.clips, { 'mix/life/stone*': { kbps: 22 }, 'mix/life/blow': { kbps: 22 }, 'mix/life/heron': { kbps: 22 } }); for (const k of ['slab', 'crane', 'pour', 'crawler', 'rover', 'engine']) c.clips[`mix/life/${k}`] = { kbps: 32, trim: false }
  for (const k of ['idle', 'sag', 'arm', 'leg', 'strain', 'spool', 'sick']) c.clips[`mix/bot/*_${k}`] = { kbps: k === 'sag' || k === 'sick' ? 40 : 48, trim: false }
  Object.assign(c.clips, { 'mix/bot/anubis_*': { kbps: 40 }, 'mix/bot/anubis_toll*': { kbps: 28 }, 'mix/bot/anubis_land*': { kbps: 32 } }); for (const [k, v] of [['idle', 36], ['sag', 32], ['arm', 40], ['leg', 36], ['strain', 36], ['sick', 36]]) c.clips[`mix/bot/anubis_${k}`] = { kbps: v, trim: false }      // stone and low bronze: little above 5 kHz in them
  // The new clips cost 200 KB per fight. Paid by 12 % less bit rate for the short dry sounds; loops and music keep theirs.
  for (const [k, v] of Object.entries(c.clips)) if (v.kbps >= 52 && v.trim !== false && !k.startsWith('world')) v.kbps = v.kbps >= 64 ? 54 : 46
  for (const k of ['light', 'heavy', 'latch', 'slam', 'effort', 'heave']) c.clips[`mix/bot/onyx_${k}_*`] = { kbps: 40 }      // nothing of his forge lies above 5 kHz
  overdrive(c); moves(c); gaps(c)
  {      // ECHO: her trainers and the springs in them were lost under the clicks of her own joints: a listener heard loose sheet metal. The joints step back, sole and spring come forward, and one hears her push off before she lands on somebody.
    const S = c.sounds, up = (id, db, is = () => true) => S[id].layers.filter(is).forEach((l) => (l.gain = (l.gain ?? 0) + db)), her = (l) => l.clips?.[0]?.startsWith?.('mix/bot/echo_step')
    up('echo.step', 6, her); up('echo.push', 3); up('echo.go', -7); up('echo.stop', -8); up('echo.own', 4); up('echo.land', 2)
    up('armour.echo', 5, (l) => l.clips?.[0]?.startsWith?.('mix/hit/struct_echo'))
    S['signature.echo.release'].layers.push({ clips: n('mix/bot/echo_jump', 3), gain: -2, gainRange: [-1, 1], pitchRange: [-1, 1] })
  }
  signatures(c); alone(c)
  const tidy = (o) => { for (const [k, v] of Object.entries(o)) if (typeof v === 'number') o[k] = Math.round(v * 1000) / 1000; else if (v && typeof v === 'object') tidy(v) }; tidy(c)
}
