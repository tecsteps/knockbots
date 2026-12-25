// One tick of version 2's fight engine with an outside opponent whose blows count as much as those of the engine's own cpu().
// The engine softens the computer's blows by itself only while cpu() plays (opponent < 0). soft(sides) tells it that the keys of a side
// come from a computer outside. test/damage.mjs compares every word of the state with the engine's own cpu(), tick by tick.
export const WORDS = 87 // size of struct Game in fight2.cpp: the 75 words of version 1, then for each side stage, hold, charge, ice, melt, lock
export const ATTACK = a => (a >= 5 && a <= 10) || a === 15 || a === 16 || (a >= 26 && a <= 29)
export const DURATION = { 5: 21, 6: 36, 7: 37, 8: 22, 9: 37, 10: 30, 15: 34, 26: 27, 27: 46, 28: 36, 29: 39 }
// The mode "stay whole": every damage counter waits just below the first limit at which something comes off (left and right arm
// 13, the shoulder armour; shin armour 26; head and legs 32). Call it after every tick, before anybody looks at the state: then no
// part is ever lost for the rules, the picture, the physics, the computer or the sound. One tick can carry at most one of the six
// over its limit, and only after the engine has asked for lost parts, so nothing of a loss shows up in the tick itself either.
const FIRST = [[55, 13], [56, 13], [57, 26], [69, 32], [70, 32], [71, 32]]
export const hold = g => { for (const [o, limit] of FIRST) for (const p of [o, o + 3]) if (g[p] > limit - .25) g[p] = limit - .25 }

// w: exports of the engine. attacker: the side played by the computer (1). opponent: its keys, 0 or more (less than 0: the engine's cpu()).
export function fairStep(w, g, n, keys, opponent, level, attacker = 1) { w.soft(level < 0 ? 0 : 1 << attacker); w.step(keys, opponent); w.soft(0) }
