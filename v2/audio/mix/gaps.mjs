// Moments that are seen but had no sound: the swing of a throw, the cold that slows, two beats of HALO's victory, and what passes over Neon Heights.
// Clips of the same pack where possible; two of its own for the shrine (tools/make_gaps.py). Called by mix.mjs.
const n = (k, x) => Array.from({ length: x }, (_, i) => `mix/gaps/${k}_${i + 1}`)
export function gaps(c) {
  const S = c.sounds, R = c.robots, copy = (o) => JSON.parse(JSON.stringify(o))
  // frame 14 of a throw: the other one is swung down. The thrower's own air, lower and heavier
  c.events['throw.drop'] = ['@self.drop']; R.default.slots.drop = null
  for (const [r, o] of Object.entries(R)) if (S[`${r}.air`]) { const x = (S[`${r}.drop`] = copy(S[`${r}.air`])); x.priority = 56; /* his own joints must not push it out */ delete x.until; x.layers = x.layers.slice(0, 1); for (const l of x.layers) { delete l.when; delete l.by; delete l.align; Object.assign(l, { gain: (l.gain ?? 0) + 4, pitch: (l.pitch ?? 0) - 4 }) } o.slots.drop = `${r}.drop` }
  // FROST's cold gets into the other one's joints
  if (S['frost.stall']) { const x = (S['frost.chill'] = copy(S['signature.frost.wave'])); Object.assign(x, { max: 1, priority: 58, cooldown: 0.5 }); delete x.at; delete x.until; delete x.follow; for (const l of x.layers) Object.assign(l, { gain: (l.gain ?? 0) - 5, pitch: -5, length: 0.9, fadeOut: 0.5 }); R.default.slots.chill = null; R.frost.slots.chill = 'frost.chill'; c.events.chill = ['@other.chill'] }
  const v = R.halo?.victory?.on; if (v) { v.let_go = [{ play: 'win.halo.brush' }]; v.waver = [{ play: 'win.halo.stutter' }] }
  {
  // HALO's jets push off again, BRASS's chimneys puff once more after the last beat: the engine shows these without telling it, so the times are those of victory.txt
  if (v) { S['win.halo.push'] = copy(S['win.halo.thrust']); for (const l of S['win.halo.push'].layers) Object.assign(l, { gain: l.gain - 7, length: 0.45, fadeOut: 0.3 }); v.noground = [{ play: 'win.halo.push', after: 1.1 }, { play: 'win.halo.push', after: 2.43 }]; v.onefoot = [{ play: 'win.halo.push', after: 1.5 }]; (v.ascend ??= []).push({ play: 'win.halo.push', after: 1.5 }) }
  const w = R.brass?.victory?.on; if (w) { w.whistle = [{ play: 'win.brass.chuff', after: 4.73, energy: 0.4 }]; w.crank = [{ play: 'win.brass.chuff', after: 0.8, energy: 0.4 }] }
  // Blackout: hook and drums are heard when they swing, not by chance (a few of their swings: whole multiples of the periods in life.json); the lamp goes out with a click of its relay
  const dark = c.arenas.blackout
  if (dark?.life) {
    dark.loops = dark.loops.filter((l) => l.id !== 'knock' && l.id !== 'strain'); S['blackout.lamp'] = copy(S['blackout.alarm']); Object.assign(S['blackout.lamp'], { cooldown: 0.3 }); for (const l of S['blackout.lamp'].layers) Object.assign(l, { gain: -7, pitch: -9, length: 0.09, fadeOut: 0.06 })
    dark.life.on['alarm.out'] = [{ play: 'blackout.lamp', at: 'event' }]
    dark.life.beat = [{ period: 20, keys: [1.25], play: 'blackout.strain', at: [2.6, 6, -16.6] }, { period: 19, phase: 0.06, keys: [0.95], play: 'blackout.knock', at: [0.6, 0.5, -8.7] }, { period: 27.9, keys: [0.78, 2.33], play: 'blackout.knock', at: [-4.6, 0.5, -10] }]
  }
  }
  // Ironworks: the smith holds the piece under the press, so his ring comes with every real blow of it and never by chance. The stoker rakes twice every twenty seconds; welder and grinder spark while their light is on (periods and keys: assets/arenas/ironworks/life.json)
  const iron = c.arenas.ironworks
  if (iron?.life) {
    iron.loops = iron.loops.filter((l) => l.id !== 'smith' && l.id !== 'sparks'); S['iron.ring'] = { ...copy(S['iron.smith']), max: 1, priority: 22 }; for (const l of S['iron.ring'].layers) l.gain -= 4
    iron.life.on.press.push({ play: 'iron.ring', at: [-6.2, 0, -23.8], after: 0.05 })
    iron.life.beat = [{ period: 13, keys: [4.3, 5.7, 7.2], play: 'iron.sparks', at: [2, 1, -20] }, { period: 11, keys: [2.2, 3.4, 4.6], play: 'iron.sparks', at: [4.7, 0.5, -11.6] }, { period: 20, phase: 0.55, keys: [4.7, 6.9], play: 'iron.rake', at: [9.9, -1.5, -24.7] }]
    const hoist = [-4.3, 5.35, 9.9].map((x, i) => ({ play: 'iron.hoist', at: [x, 6, -6.9], after: 0.25 + 0.3 * i, least: 0.6 })); iron.life.on.slam = hoist; iron.life.on.ko = hoist.map((x) => ({ ...x, free: true }))
    S['iron.hoist'] = { bus: 'ambience', priority: 21, max: 3, layers: [{ clips: n('hoist', 2), gain: -13, gainRange: [-3, 0], pitchRange: [-2, 1] }] }
    S['iron.rake'] = { bus: 'ambience', priority: 13, max: 1, layers: [{ clips: ['mix/gaps/rake_1', 'mix/gaps/rake_2'], gain: -12, gainRange: [-3, 0], pitchRange: [-1.5, 1.5] }] }
  }
  // Sunset Shrine: the keeper's broom passes his feet every 0.85 s (a swing of 1.7 s), and the chimes answer a fall
  const shrine = c.arenas.sunset_shrine
  if (shrine?.life) {
    S['shrine.broom'] = { bus: 'ambience', priority: 8, max: 2, layers: [{ clips: n('broom', 4), gain: -21, gainRange: [-4, 0], pitchRange: [-1.5, 1.5] }] }
    S['shrine.chimes'] = { bus: 'ambience', priority: 23, max: 3, layers: [{ clips: n('chime', 3), gain: -11, gainRange: [-4, 0], pitchRange: [-1, 1], wet: 0.6 }] }
    shrine.life.beat = [{ period: 1.7, keys: [0.68, 1.53], play: 'shrine.broom', at: [0, 0, -5.7] }]
    const ring = (after, x) => ({ play: 'shrine.chimes', at: [10 + x, 2.6, -1], after }); shrine.life.on.slam.push(ring(0.12, 0), ring(0.4, 1)); shrine.life.on.ko.push(ring(0.12, 0), ring(0.38, 1), ring(0.75, 2), ring(1.3, 0))
  }
  // Room in the first download: what is heard once in ten seconds or less often comes a moment after the start of the fight
  for (const [k, ids] of Object.entries({ lost_circuit: ['birds', 'ruinbirds', 'bubbles', 'pool'], sunset_shrine: ['insect', 'timber', 'wood', 'plaques'], earthrise: ['knocks', 'strain', 'relays', 'ticks'], ironworks: ['clang', 'steam'] })) for (const l of c.arenas[k]?.loops ?? []) if (ids.includes(l.id)) l.late = true
  Object.assign(c.clips, { 'mix/gaps/*': { kbps: 32 } })
  const on = c.arenas.neon_heights?.life?.on
  if (on) {
    const far = (gain, pitch, cooldown) => { const x = copy(S['neon.pass']); Object.assign(x, { priority: 14, max: 1, cooldown }); for (const l of x.layers) Object.assign(l, { gain: (l.gain ?? 0) + gain, pitch, lowpass: 1800 }); return x }
    S['neon.plane'] = far(-7, -7, 20); S['neon.drone'] = far(-11, 6, 8); S['neon.signal'] = copy(S['neon.flicker']); Object.assign(S['neon.signal'], { cooldown: 6, priority: 12 }); for (const l of S['neon.signal'].layers) Object.assign(l, { gain: (l.gain ?? 0) - 5, pitch: -3, length: 0.12, fadeOut: 0.05 })
    on.plane = [{ play: 'neon.plane', at: [0, 30, -40] }]; on.drone = [{ play: 'neon.drone', at: 'event' }]; on.signal = [{ play: 'neon.signal', at: [6, 4, -12] }]
  }
}
