// What is heard when a robot moves: feet, limbs, small parts. Called at the end of mix.mjs. Clips: tools/make_moves.py.
//   Events   move.go, move.stop  a limb starts, arrives (tags.limb)      move.lid  something on him opens or shuts      move.own  something that hangs on him moves      scuff  a sole slides
//   They and the joint speeds come from the picture itself: runtime/motion.js, fed by the engine in fights and by the bones on the home page and in practice (runtime/moves.js).
import { existsSync } from 'node:fs'
const n = (id, k) => Array.from({ length: k }, (_, i) => `${id}_${i + 1}`)
// How loud a robot moves: go, stop, lid, own, scuff in dB, and how much its running drives (loops arm, leg) gain
export const LEVEL = { volt: [-3, -7, -13, -99, -13, 3], brass: [-1, -4, -9, -4, -10, 3], viper: [-5, -9, -10, -7, -16, 4], halo: [-4, -9, 0, -14, -17, 3], titan: [-1, -3, -9, -11, -4, 2], echo: [-4, -7, -14, -12, -15, 4], ronin: [-3, -8, -11, -12, -13, 3], frost: [-2, -6, -10, -14, -8, 3], anubis: [-3, -5, -11, -11, -11, 3], onyx: [-2, -5, -11, -10, -9, 3] }
// Steps: light robots would vanish beside heavy ones; the difference in weight stays, but smaller
const STEP = { volt: 4, brass: 1, viper: 5, halo: 6, titan: 0, echo: 5, ronin: 4.5, frost: 2.5, anubis: 3.5, onyx: 3.5 }
// What shakes on a robot at every step, after the thud: his own material. dB, delay
const SHAKE = { volt: ['own', 3, 0, 0.03], brass: ['stop', 3, -8, 0.05], viper: ['own', 3, -1, 0.01], halo: ['own', 3, -4, 0.02], titan: ['own', 3, -3, 0.05], echo: ['own', 3, 2, 0.02], ronin: ['own', 3, 0, 0.02], frost: ['own', 3, 1, 0.01], anubis: ['own', 3, -5, 0.02], onyx: ['own', 3, 0, 0.03] }
export function moves(c) {
  const S = c.sounds, R = c.robots, E = c.events, has = (r, k) => existsSync(new URL(`clips/mix/move/${r}_${k}_1.flac`, import.meta.url))
  for (const [r, all] of Object.entries(LEVEL)) {
    const [go, stop, lid, own, scuff, loops] = all.map((v) => v - 5)          // under the blows, measured in a fight; where nobody fights Moves gets more gain
   
    const s = (R[r].slots ??= {}), add = (id, count, gain, o, curve, l = {}) => { if (!has(r, id) || gain < -90) return void (s[id] = null); S[`${r}.${id}`] = { bus: 'machines', at: 'self', follow: true, ...o, layers: [{ clips: n(`mix/move/${r}_${id}`, count), gain, gainRange: [-1.5, 1], pitchRange: [-1.2, 1.2], ...l, by: { gain: { param: 'energy', curve }, ...l.by } }] }; s[id] = `${r}.${id}` }
    // A small gesture is only a breath of it, a big swing all of it: quieter, duller and a little higher
    add('go', 4, go, { priority: 40, max: 2, cooldown: 0.09 }, [[0.08, -13], [0.2, -6], [0.45, 0], [0.8, 3.5], [1.1, 5]], { by: { pitch: { param: 'energy', curve: [[0.1, 2.5], [0.5, 0.5], [1, -0.5]] }, lowpass: { param: 'energy', curve: [[0.1, 3200], [0.4, 7000], [0.8, 18000]] } } })
    add('stop', 3, stop, { priority: 32, max: 2, cooldown: 0.09 }, [[0.08, -13], [0.2, -6], [0.45, -1], [0.9, 3]])
    add('lid', 3, lid, { priority: 28, max: 1, cooldown: 0.22 }, [[0.1, -10], [0.5, -2], [1, 1]])
    add('own', 3, own, { priority: 24, max: 1, cooldown: 0.55 }, [[0.1, -12], [0.5, -3], [1, 1]])
    // BRASS: a rap on the glass and a needle that jumps are loud, a needle that climbs with a punch is not.
    if (r === 'brass') {
      S['brass.own'].layers[0].by.gain.curve = [[0.1, -40], [0.75, -22], [1.05, 0]]; S['brass.own'].cooldown = 0.2
    }
    add('scuff', 2, scuff, { priority: 30, max: 1, cooldown: 0.25, at: 'event' }, [[0.15, -10], [0.6, -2], [1, 0]])
    for (const l of R[r].loops) if (l.id === 'arm' || l.id === 'leg') { l.gain += loops; l.by.gain = l.by.gain.map((m) => (m.param === l.id ? { param: l.id, curve: [[0.03, -62], [0.09, -18], [0.25, -8], [0.55, -3], [1, 1]] } : m)) }
    // Frost: when his handwheel is thrown round (a hard blow; in the idle his compressor cuts out, and starts again under his fist) the machine behind it stalls: 'lid' faster than any blink. And the ice on him cracks when a big movement ends
    if (r === 'frost') {
      S['frost.lid'].layers.push({ clips: n('frost/stall', 3), gain: -4, pitch: -7, lowpass: 1300, gainRange: [-1, 1], pitchRange: [-1.5, 0], when: { energy: [1.05, null] } })
      S['frost.stop'].layers.push({ clips: n('mix/move/frost_own', 3), gain: stop + 1, gainRange: [-3, 0], pitchRange: [-5, -1], delay: 0.02, chance: 0.6, lowpass: 4500, when: { energy: [0.5, null] } })
    }
    // Steps: the weight sits below what a laptop can play. The same take a little higher and without its bass is the sole and the shell above it, and every robot has it in its own material.
    const step = S[`${r}.step`]
    for (const l of [...step.layers]) if (l.align === 'hit') { l.gainRange = [-1.8, 1.2]; l.gain += STEP[r] - 3; step.layers.push({ ...l, clips: [...l.clips], gain: l.gain, highpass: 420, pitch: 3, pitchRange: [-1.5, 2.5], delayRange: [0, 0.006] }) }
    const [shake, k, db, late] = SHAKE[r]; step.layers.push({ clips: n(`mix/move/${r}_${shake}`, k), gain: Math.min(step.layers[0].gain, 0) - 5 + db, gainRange: [-2, 1], pitchRange: [-1.5, 1.5], delay: late, by: { gain: { param: 'energy', curve: [[0.15, -9], [0.45, 0], [1.1, 4]] } } })
  }
  Object.assign(E, { 'move.go': ['@self.go'], 'move.stop': ['@self.stop'], 'move.lid': ['@self.lid'], 'move.own': ['@self.own'], scuff: ['@self.scuff'] })
  c.clips['mix/move/*'] = { kbps: 40 }; for (const k of ['stop', 'lid', 'scuff']) c.clips[`mix/move/*_${k}_*`] = { kbps: 32 }; for (const k of ['own', 'laugh']) c.clips[`mix/move/brass_${k}_*`] = { kbps: 24 }
}
