// What picture and sound have to show for every tell of the ten brains, after v2/docs/CHARACTERS.md, section 12.
// A habit can only be punished by a player who notices it: without these cues it is nothing but a pause.
// opponent.tell gives { name, left, of } while a tell shows; opponent.fidget (0 to 1) drives the two slow ones at the end.
// after: the tell follows the blow, and the guard is open as long as it lasts. All others announce what comes next.
export const TELLS = {
  coil: { robot: 'volt', see: 'the coil on the forearm burns', hear: 'rising hum, relay' },
  pose: { robot: 'volt', see: 'good shoulder to the camera, guard down', hear: 'relay clack, fans up', after: true },
  guard: { robot: 'ronin', see: 'brim drops, hand comes up into the guard', hear: 'one tick of the strips' },
  thumb: { robot: 'ronin', see: 'the thumb stops, he sinks', hear: 'the pats run together' },
  encore: { robot: 'halo', see: 'feathers fold from front to back', hear: 'the same three turbine notes' },
  hand: { robot: 'titan', see: 'one hand stretched out, no guard', hear: 'revs fall to a guilty idle', after: true },
  slide: { robot: 'viper', see: 'tail stops, hood lies flat', hear: 'all servos fall silent' },
  hood: { robot: 'viper', see: 'hood shut, the body is suddenly small', hear: 'one clack', after: true },
  silence: { robot: 'echo', see: 'ears sink step by step', hear: 'hops get quieter, the last one is missing' },
  three: { robot: 'echo', see: 'two hops on the spot', hear: '"One. Two.", or two springs' },
  warning: { robot: 'frost', see: 'a flat hand, then one finger', hear: 'compressor runs on' },
  nod: { robot: 'frost', see: 'looks at the forearm and nods', hear: 'one knock of the compressor' },
  interrupted: { robot: 'frost', see: 'from behind the guard: the flat hand again, looks at the forearm, has to start over', hear: 'compressor cuts out, sighs' },
  palm: { robot: 'anubis', see: 'palm up, collar spreads', hear: 'a stone starts to slide' },
  hands: { robot: 'anubis', see: 'both hands open', hear: 'one bronze bearing' },
  point: { robot: 'brass', see: 'one hand points at you, the arm turns', hear: 'chuffs run together, a valve' },
  clank: { robot: 'brass', see: 'both fists before the face, knees bare', hear: 'clank' },
  answer: { robot: 'onyx', see: 'seams flare', hear: 'hammered plate, one gasp of the bellows' },
}
export const FIDGETS = {
  ronin: { see: 'the thumb on the blade rail', hear: 'soft leather pats, faster towards 1' },
  brass: { see: 'the needle on the chest gauge, red at 1', hear: 'chuffs, faster towards 1' },
}
