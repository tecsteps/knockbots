// The one decision of each signature move, heard. Events: ../runtime/sig.js, clips: tools/make_signatures.py. Called at the end of mix.mjs.
// Every sound sits in a slot of its robot, so it travels in that robot's own pack. An event without a slot for a robot is silent for him on purpose (SILENT).
// Variants of a blow ('hit.signature.titan.fists') play what the blow plays anyway and one sound more; only Onyx's second claw replaces the three rips of the first.
const n = (r, k, c) => Array.from({ length: c }, (_, i) => `mix/sig/${r}_${k}_${i + 1}`)
export const SILENT = ['anubis released', 'volt choice', 'halo choice', 'onyx choice']          // his pull or push follows at once; the uppercut, the dive and the claw are heard as sig.encore and sig.claw
export function signatures(c) {
  const { sounds: S, robots: R, events: E } = c, by = (param, ...curve) => ({ param, curve })
  const add = (r, slot, clips, gain, sound = {}, layer = {}) => { const id = `sig.${r}.${slot}`; S[id] = { bus: 'impacts', priority: 68, max: 1, at: 'self', follow: true, ...sound, layers: [{ clips, gain, gainRange: [-1, 1], pitchRange: [-0.7, 0.7], ...layer }] }; R[r].slots['sig_' + slot] = id; return S[id].layers }
  // What leads up to a blow (loaded, encore, claw) is cut to the length the rules give, so it starts with its event and is over at the contact
  const blow = { at: 'event', follow: false, priority: 87 }, strong = { align: 'hit', by: { gain: by('energy', [0.3, -5], [0.7, 0], [1.2, 2]) } }, floor = { at: 'event', follow: false }

  // VOLT: contactor after contactor, the coil hums higher with each; at the third the bank is full and spits
  add('volt', 'coil', n('volt', 'coil', 4), -5, { priority: 62, max: 2 }, { delay: 0.02, by: { gain: by('step', [1, -3], [3, 1]), pitch: by('step', [1, -1.5], [2, 0.5], [3, 2.5]) } }).push({ clips: n('volt', 'full', 2), gain: -3, gainRange: [-1, 1], pitchRange: [-0.6, 0.6], delay: 0.02, when: { step: [3, null] } })
  add('volt', 'loaded', n('volt', 'load', 2), -2, { until: 'contact', fadeOut: 0.06 })
  add('volt', 'encore', n('volt', 'finale', 3), -7, { priority: 74, until: 'contact', fadeOut: 0.08 })
  add('volt', 'finale', n('volt', 'bang', 3), 1, blow, { align: 'hit' })
  add('volt', 'pose', n('volt', 'coil', 4), -14, { priority: 45 }, { pitch: -5 })
  // RONIN: the thumb frees the blade, the steel stands under tension, then it runs out; an iron fist slides off along it
  add('ronin', 'held', n('ronin', 'thumb', 3), -4, { priority: 66 })
  add('ronin', 'released', n('ronin', 'draw', 3), -4, { priority: 72, until: 'action' })
  add('ronin', 'turned', n('ronin', 'glance', 4), -1, { ...blow, at: 'self' }, { align: 'hit' })
  // HALO
  add('halo', 'steer', n('halo', 'steer', 3), -9, { priority: 60, cooldown: 0.2 })
  add('halo', 'encore', n('halo', 'turn', 3), -4, { priority: 74, until: 'contact', fadeOut: 0.08 })
  add('halo', 'heel', n('halo', 'heel', 3), 0, blow, { align: 'hit' })
  // TITAN: the fists meet steel, no floor and no wave
  add('titan', 'fists', n('titan', 'fists', 4), 6, blow, strong)
  add('titan', 'arms', n('titan', 'arms', 3), 0, { priority: 80 })
  add('titan', 'step', n('titan', 'stride', 3), -3, { priority: 64 })
  // VIPER
  add('viper', 'choice', n('viper', 'through', 3), -7, { priority: 74, until: 'action', fadeOut: 0.1 })
  add('viper', 'side', n('viper', 'legs', 3), -7, { priority: 60 })
  add('viper', 'out', n('viper', 'up', 3), -10, { priority: 62 })
  S['signature.viper.charge'].layers[0].clips = n('viper', 'charge', 3); S['signature.viper.release'].layers[0].clips = n('viper', 'release', 3)          // a row of belly plates over concrete instead of one evened-out scrape
  // ECHO
  add('echo', 'choice', n('echo', 'kick', 3), -1, { priority: 74 })
  add('echo', 'back', n('echo', 'back', 3), -3, { priority: 68 })
  add('echo', 'side', n('echo', 'over', 3), -10, { priority: 60 })
  // FROST: heard from the place of the ice, not from him
  add('frost', 'ice_grows', n('frost', 'grow', 3), -11, floor, { lowpass: 6000, pitch: -2 })
  add('frost', 'ice_creaks', n('frost', 'creak', 5), -8, { ...floor, priority: 57, max: 2 }, { by: { gain: by('energy', [0.35, -4], [0.8, 0]) }, pitchRange: [-2, 1.5] })
  add('frost', 'ice_melts', n('frost', 'melt', 2), -18, { ...floor, priority: 40 })
  // ANUBIS
  add('anubis', 'choice', n('anubis', 'palm', 3), -5, { cooldown: 0.3 })
  add('anubis', 'held', n('anubis', 'palm', 3), -11, { priority: 58, cooldown: 0.3 }, { pitch: -3 })
  add('anubis', 'pull', n('anubis', 'pull', 3), -3, { ...blow, at: 'event' })
  add('anubis', 'push', n('anubis', 'push', 3), 4, blow, strong)
  // Steam is a low push of air out of a thick pipe, never a hiss: the hiss was the one sound of his that nobody liked, and with five steps on the gauge it never stopped.
  // BRASS: valve, stroke, needle; the higher the gauge the more hisses from him, and all of it leaves with the blow
  add('brass', 'gauge', n('brass', 'gauge', 4), -5, { priority: 60, max: 2 }, { delay: 0.02, lowpass: 2600, by: { gain: by('step', [1, -3], [5, 1]), pitch: by('step', [1, -2], [5, 2]) } }).push({ clips: n('brass', 'full', 2), gain: -5, lowpass: 2400, gainRange: [-1, 1], pitchRange: [-0.6, 0.6], delay: 0.02, when: { step: [5, null] } })
  add('brass', 'loaded', n('brass', 'load', 3), -6, { until: 'contact', fadeOut: 0.06 }, { lowpass: 1800, by: { gain: by('energy', [0.2, -8], [1, 0]), pitch: by('energy', [0.2, -2], [1, 1]) } })
  add('brass', 'steam', n('brass', 'steam', 3), -1, { priority: 84 }, { by: { gain: by('energy', [0.2, -11], [0.6, -4], [1, 0]), pitch: by('energy', [0.2, 3], [1, -1]) } })
  add('brass', 'step', n('brass', 'gauge', 4), -10, { priority: 55 }, { pitch: -4 })
  // ONYX
  add('onyx', 'claw', n('onyx', 'claw', 3), -1, { priority: 74, until: 'contact', fadeOut: 0.08 }, { by: { delay: by('lead', [0.3, 0], [0.5, 0.2]) } })      // after a guard it is out later: the clip swells for the nine ticks of a hit
  add('onyx', 'second', n('onyx', 'second', 3), 5, blow, strong)
  add('onyx', 'heals', n('onyx', 'heal', 2), -2, { priority: 64 }, { delay: 0.02 })

  const own = ['choice', 'held', 'released', 'turned', 'side', 'out', 'back', 'steer', 'step', 'gauge', 'coil', 'loaded', 'steam', 'claw', 'heals', 'encore', 'pose']
  for (const k of [...own, 'ice_grows', 'ice_creaks', 'ice_melts']) { E['sig.' + k.replace('ice_', 'ice.')] = ['@self.sig_' + k]; R.default.slots['sig_' + k] = null }
  const more = (event, slot, from) => { E[event] = [...from, '@self.sig_' + slot]; R.default.slots['sig_' + slot] = null }
  for (const [kind, all] of [['hit', E['hit.signature']], ['block', E['block.signature']]]) { more(kind + '.signature.titan.fists', 'fists', all); more(kind + '.signature.anubis.push', 'push', all); more(kind + '.upper.finale', 'finale', E[kind + '.upper'] ?? E[kind]); more(kind + '.dive.encore', 'heel', E[kind + '.dive'] ?? E[kind]) }
  more('hit.signature.anubis.pull', 'pull', E['hit.signature']); more('hit.signature.onyx.second', 'second', ['@other.armour', 'impact.push', 'impact.weight', '@other.loose']); more('block.signature.onyx.second', 'second', E['block.signature'])
  more('swing.signature.titan.fists', 'arms', ['@self.latch']); E['swing.signature.titan.close'] = ['@self.signature_release', '@self.latch']

  // What runs as long as it is loaded or held
  const alive = [by('alive', [0, -80], [1, 0]), by('fight', [0, -40], [1, 0])], loop = (r, id, clip, gain, param, curve, more_) => R[r].loops.push({ id, clip: `mix/sig/${r}_${clip}`, gain, xfade: 0.25, wet: 0.5, ...more_, by: { gain: [by(param, ...curve), ...alive], ...more_.by } })
  loop('volt', 'coil', 'hum', -17, 'gauge', [[0, -90], [0.33, -10], [0.67, -5], [1, 0]], { attack: 0.25, release: 0.3, by: { pitch: by('gauge', [0.33, -3], [1, 2]) } })
  loop('brass', 'pressure', 'press', -21, 'gauge', [[0, -90], [0.2, -13], [0.6, -5], [1, 0]], { attack: 0.3, release: 0.12, by: { lowpass: by('gauge', [0.2, 700], [1, 2200]) } })
  loop('ronin', 'edge', 'edge', -8, 'held', [[0, -90], [0.04, -16], [0.5, -5], [1, 0]], { attack: 0.08, release: 0.05, by: { lowpass: by('held', [0, 700], [1, 4500]), pitch: by('held', [0, -1], [1, 0]) } })
  loop('anubis', 'draw', 'draw', 0, 'held', [[0, -90], [0.04, -12], [0.5, -3], [1, 0]], { attack: 0.1, release: 0.08, by: { pitch: by('held', [0, -3], [1, 1]) } })
  Object.assign(c.clips, { 'mix/sig/*': { kbps: 40 } }); for (const r of ['titan', 'brass', 'anubis', 'volt', 'onyx']) c.clips[`mix/sig/${r}_*`] = { kbps: 32 }      // little above 6 kHz in them
  for (const [r, k] of [['volt', 'hum'], ['brass', 'press'], ['ronin', 'edge'], ['anubis', 'draw']]) c.clips[`mix/sig/${r}_${k}`] = { kbps: 32, trim: false }
}

// A signature that lands leads alone: one blow, then its own tail, and room around both. Called last, on the finished mix.
// Why: broken bracket, bare armour, loose parts and "caught open" all threw the same nine short scrap clips after every heavy blow, so ten robots ended in one rattle.
// tail is 1 for 27 ticks after the contact of a signature (runtime/director.js): what only accompanies stays out of it or steps back.
export function alone(c) {
  const { sounds: S, robots: R, events: E } = c, names = Object.keys(R).filter((r) => S[`signature.${r}.hit`]), scrap = (l) => Array.isArray(l.clips) && /fragments|bolts/.test(l.clips[0])
  const free = (l) => (l.when = { ...l.when, tail: [null, 0.5] }), back = (l, db) => (l.by = { ...l.by, gain: [l.by?.gain ?? []].flat().concat({ param: 'tail', curve: [[0, 0], [1, -db]] }) })

  // Scrap: heard when something really comes off, lower and duller, and never behind a signature
  S['impact.open'].layers = [{ ...S['impact.open'].layers[0], clips: S['impact.open'].layers[0].clips.slice(0, 6), gain: -15, pitch: -6, lowpass: 2600 }]; free(S['impact.open'].layers[0])          // caught open: the plate gives way under the blow, nothing falls
  for (const id of ['break.small', 'break.arm', 'break.big', 'guard.break', 'ko.hit']) S[id].layers = S[id].layers.filter((l) => !scrap(l) || !S[id].layers.slice(0, S[id].layers.indexOf(l)).some((x) => scrap(x) && /bolts/.test(x.clips[0]) === /bolts/.test(l.clips[0])))          // one fall of splinters, not two or three
  for (const id of ['break.small', 'break.arm', 'break.big', 'guard.break', 'ko.hit']) for (const l of S[id].layers) if (scrap(l)) { Object.assign(l, { gain: l.gain - 4, pitch: -4, lowpass: 3500, chance: (l.chance ?? 1) * 0.6 }); free(l) } else if (id.startsWith('break')) back(l, id === 'break.small' ? 4 : 2)
  for (const id of ['break.wiring', 'break.hose']) for (const l of S[id].layers) back(l, 5)
  for (const r of names) {
    S[`loose.${r}`].layers.pop(); for (const l of S[`loose.${r}`].layers) { Object.assign(l, { gain: l.gain - 3, pitch: -3, lowpass: 4500, chance: (l.chance ?? 1) * 0.5 }); free(l) }
    // BRASS laughs when he is hit well: a good blow warms him. Not when his fire is low, not behind a signature. Fewer kinds of scrap make room for the three takes.
    // His steam was too much: it lay as a bright hiss over everything he does. It is damp now, the iron under it stays: a dull breath, not a spray.
    if (r === 'brass') {
      for (const [id, hz, db] of [['brass.go', 3200, 0], ['brass.effort', 3600, 0], ['brass.latch', 4200, 0], ['brass.air', 2200, -2], ['sig.brass.steam', 2400, -2], ['signature.brass.release', 5200, -1]]) for (const l of S[id].layers) Object.assign(l, { lowpass: Math.min(l.lowpass ?? 2e4, hz), gain: l.gain + db })
      const idle = R.brass.loops.find((l) => l.id === 'idle'); idle.by.lowpass = { param: 'load', curve: [[0.1, 2600], [0.35, 4200], [1, 7000]] }
    }
    if (r === 'brass') { const loose = S['loose.brass']; for (const l of loose.layers) l.clips = l.clips.filter((k) => !/_0[35689]$/.test(k))
      loose.layers.push({ clips: [1, 2, 3].map((k) => `mix/move/brass_laugh_${k}`), gain: -4, gainRange: [-1.5, 0.5], pitchRange: [-0.7, 0.7], delay: 0.2, delayRange: [0, 0.03], chance: 0.8, wet: 0.7, by: { gain: { param: 'energy', curve: [[0.3, -5], [0.6, 0], [1.1, 2]] } }, when: { energy: [0.3, null], critical: [null, 0.3], tail: [null, 0.5] } }) }
    S[`armour.${r}`].layers.forEach((l, i) => back(l, i < 2 ? 6 : 2)); for (const l of S[`${r}.latch`].layers) back(l, 9); for (const l of S[`body.${r}`].layers) back(l, 4)
  }
  E['attack.signature'] = E['attack.signature'].filter((x) => x !== '@self.drive_burst')          // the wind-up is a recording of its own, the usual burst of the drives lay over it

  for (const [id, f] of [['signature.anubis.release', 3000], ['sig.anubis.pull', 2600], ['frost.chill', 3500]]) for (const l of S[id].layers) l.lowpass = f          // his scales jangled over the pull, the cold sizzled over the ice

  S['signature.frost.hit'].layers[1].gain += 1.5

  // The own tail, from the clips each robot has anyway
  const sig = (r, k, x) => n(r, k, x), tail = {
    ronin: [[sig('ronin', 'glance', 4), 8, { delay: 0.05, start: 0.05, fadeIn: 0.02, pitch: -3 }]],                                                            // the blade rings out
    titan: [[S['signature.titan.wave'].layers[0].clips, -3, { delay: 0.03, fadeIn: 0.03, length: 0.8, fadeOut: 0.65, pitch: -5, lowpass: 320 }]],                // the floor goes on rolling: only its weight, the plates that jump in it were heard as chatter
    echo: [[sig('echo', 'back', 3), -5, { delay: 0.14, pitch: -4 }], [sig('echo', 'back', 3), -11, { delay: 0.31, pitch: -3 }]],                              // the heel spring bounces twice
    frost: [[sig('frost', 'creak', 5), -13, { delay: 0.36, delayRange: [0, 0.08], pitch: -6, lowpass: 3000 }]],                                               // one deep crack; the splinters are in the blow, more of them tinkled
    brass: [[sig('brass', 'steam', 3), -5, { delay: 0.09, start: 0.05, fadeIn: 0.05, lowpass: 1300, pitch: 1 }]],                                              // the cylinder empties, low and wide
    anubis: [[['mix/sig/anubis_draw'], -3, { delay: 0.05, fadeIn: 0.05, length: 1.1, fadeOut: 0.9, pitch: -3 }]],                                              // the well closes
    onyx: [[sig('onyx', 'heal', 2), -4, { delay: 0.1, start: 0.25, fadeIn: 0.05, length: 0.9, fadeOut: 0.6, pitch: -3 }]],                                    // the furnace behind the claws
  }          // viper slides on, halo's jets run down (signature.<robot>.release), volt's bank spits its last arcs in the blow itself
  for (const r of names) {
    const hit = S[`signature.${r}.hit`]; for (const [clips, gain, o] of tail[r] ?? []) hit.layers.push({ clips, gain, gainRange: [-1, 1], pitchRange: [-0.6, 0.6], wet: 1.6, ...o })
    for (const d of hit.duck) if (d.bus === 'music') d.hold = 0.7; else if (d.bus === 'machines') d.hold = 0.55
    S[`signature.${r}.charge`].duck = [{ bus: 'music', db: -3.5, attack: 0.15, hold: 0.45, release: 0.6 }]
  }
}
