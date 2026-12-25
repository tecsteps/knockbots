// The arena Overdrive: the room around the track (clips: tools/make_overdrive.py). The track plays in the engine, so nothing here has a beat of its own that could fight it.
// Everything stays under the blows and under the voices. Called by mix.mjs.
const n = (k, x) => Array.from({ length: x }, (_, i) => `mix/overdrive/${k}_${i + 1}`)
export function overdrive(c) {
  const S = c.sounds, A = c.arenas, one = (layers, o = {}) => ({ bus: 'ambience', layers, ...o }), sign = (layers, priority) => ({ bus: 'impacts', at: 'center', priority, max: 1, layers })
  const cheer = (gain, o = {}) => ({ clips: n('cheer', 3), gain, gainRange: [-1.5, 1], pitchRange: [-1.5, 1], wet: 0.8, ...o }), lamps = (gain, o = {}) => ({ clips: n('lamp', 4), gain, pitchRange: [-2, 2], wet: 0.6, ...o })
  S['overdrive.crowd'] = one([cheer(-3, { gainRange: [-4, 0] })], { max: 1 })
  // The hall reacts as one: a swell of voices after what everybody has seen. Nothing constant gets louder. Won 4 of 4 blind comparisons on the same fights; a brighter bed with a larger room, and more single shouts, did not
  { const wow = (gain, delay) => cheer(gain, { delay, delayRange: [0, 0.12], fadeOut: 0.6 }); S['overdrive.wow'] = { bus: 'ambience', max: 1, priority: 30, cooldown: 1.6, layers: [wow(1, 0.28), { ...wow(-4, 0.5), pitch: -3 }] }; for (const e of ['slam.throw', 'slam.trip', 'wall', 'debris']) c.events[e] = [...c.events[e], '@arena.react'] ; for (const k of Object.keys(A)) (A[k].slots ??= {}).react ??= null }
  S['overdrive.truss'] = one([{ clips: n('truss', 3), gain: -7, gainRange: [-4, 0], pitchRange: [-2, 1], wet: 0.7 }], { max: 1 })
  S['overdrive.heads'] = one([{ clips: n('head', 6), gain: -9, gainRange: [-5, 0], pitchRange: [-2, 2], wet: 0.5 }], { max: 2 })
  S['overdrive.lamp'] = one([lamps(-9, { gainRange: [-5, 0] })], { max: 2 })
  S['overdrive.fog'] = one([{ clips: n('fog', 3), gain: -10, gainRange: [-3, 1], pitchRange: [-2, 1], wet: 0.6 }], { max: 1 })
  for (const k of ['slam', 'fall', 'part', 'wall']) { const o = (S[`floor.overdrive.${k}`] = JSON.parse(JSON.stringify(S[`floor.neon_heights.${k}`]))); for (const l of o.layers) if (Array.isArray(l.clips)) l.clips = l.clips.map((x) => x.replace('floors/neon_heights/', 'mix/overdrive/floor_')) }
  S['overdrive.ready'] = sign([{ clips: ['mix/overdrive/lamps'], gain: -8, wet: 1 }, lamps(-3)], 50)
  S['overdrive.start'] = sign([cheer(-1), lamps(0), lamps(-2, { delay: 0.12 }), { clips: n('fog', 3), gain: -4, delay: 0.05, wet: 0.7 }], 80)
  S['overdrive.ko'] = sign([cheer(2, { delay: 0.25 }), cheer(0, { delay: 1.1, pitch: -2 }), { clips: n('fog', 3), gain: -2, delay: 0.1, wet: 0.7 }, { clips: n('truss', 3), gain: -6, delay: 0.7, wet: 0.7 }], 85)
  S['overdrive.end'] = sign([lamps(1), lamps(0, { delay: 0.14 }), lamps(-1, { delay: 0.28 }), cheer(-3, { delay: 0.3 })], 92)
  S['overdrive.result'] = sign([cheer(-4)], 55)
  const scatter = (id, every, gap, at) => ({ id, mode: 'scatter', sound: `overdrive.${id}`, every, gap, at }), hall = (id, pan) => ({ id, clip: 'mix/overdrive/hall', gain: 2, xfade: 2, attack: 1.5, release: 1, pan })
  A.overdrive = { floor: 'concrete', reverb: { ir: 'mix/overdrive/ir', level: -9, predelay: 0 },
    slots: { ready: 'overdrive.ready', start: 'overdrive.start', ko: 'overdrive.ko', end: 'overdrive.end', result: 'overdrive.result', slam: 'floor.overdrive.slam', fall: 'floor.overdrive.fall', part_land: 'floor.overdrive.part', wall: 'floor.overdrive.wall', react: 'overdrive.wow' },
    loops: [hall('hallL', -0.7), hall('hallR', 0.7), scatter('crowd', 7, 5, [0, 1.5, -10, 14]), scatter('truss', 11, 6, [0, 6, -5, 10]), scatter('heads', 4, 1.6, [0, 5, -5, 12]), scatter('lamp', 5, 1.5, [0, 5, -6, 12]), scatter('fog', 16, 9, [0, 1, -5, 10])] }
  Object.assign(c.clips, { 'mix/overdrive/*': { kbps: 48 }, 'mix/overdrive/hall': { kbps: 28, trim: false }, 'mix/overdrive/cheer*': { kbps: 32 }, 'mix/overdrive/ir': { kbps: 64, trim: false, level: false } })
  const before = c.tune; c.tune = (p) => { before?.(p); p.arenas.overdrive.music = 'ironworks' }                    // named only because an arena needs one: the page starts the fight without it
}
