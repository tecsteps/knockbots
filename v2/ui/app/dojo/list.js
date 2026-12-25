// The playable list. Names, keys and hints come from the game's own move list; the two strikes from a jump are added here.
// d: distance at which a shown move connects. script: [from tick, to tick, keys], F = forward, B = back.
import { MOVES } from '../data.js'
import { ID } from './course.js'
import { LESSONS } from './master.js'
import { by, FIGHTERS } from '../data.js'
const AIR = [{ id: 'air-jab', touch: 'Jump, then Jab', name: 'Air jab', keys: 'W,J', group: 'In the air', tip: 'Jump first, then punch on the way down.' }, { id: 'dive-kick', touch: 'Jump, then Kick', name: 'Dive kick', keys: 'W,K', group: 'In the air', tip: 'Jump first. The kick pulls you down onto the target.' }]
// Volt's signature with its second press (course.js): behind the plain one. show: what the list prints instead of the keys one after the other
const COIL = { id: ID, touch: 'Jab 3 times, Special twice', name: 'Full coil', keys: 'J,J,J,I,I', show: [['J', 3], ['I', 2]], group: 'Strikes', tip: 'Three clean jabs charge it up. Rush in, and if the punch lands, press again for an uppercut.', lesson: true }
const HOW = { jab: [1.3, [[0, 3, 'J']]], kick: [1.55, [[0, 3, 'K']]], throw: [1.2, [[0, 3, 'G']]], signature: [1.9, [[0, 3, 'I']]], uppercut: [1.18, [[0, 6, 'DFJ']]], backfist: [1.5, [[0, 4, 'SJ']]], roundhouse: [1.85, [[0, 4, 'BK']]], headbutt: [1.3, [[0, 4, 'BJ']]], 'low-jab': [1.22, [[0, 3, 'D'], [3, 8, 'DJ'], [8, 24, 'D']]], sweep: [1.5, [[0, 3, 'D'], [3, 7, 'DK']]], 'air-jab': [1.6, [[0, 4, 'U'], [4, 14, ''], [14, 17, 'J']]], 'dive-kick': [1.75, [[0, 4, 'U'], [4, 16, ''], [16, 19, 'K']]], guard: [0, [[0, 30, 'S']]], 'low-block': [0, [[0, 30, 'DS']]], duck: [0, [[0, 30, 'D']]] }
const WORDS = { uppercut: 'UPPER CUT', backfist: 'BACK FIST', roundhouse: 'ROUND HOUSE', headbutt: 'HEAD BUTT' } // two storeys of type fill the wall better than one long line
const TIPS = { signature: 'Rushes in and lets the current loose.' } // here it is always charged
export const GROUPS = ['Special move', 'Strikes', 'Low', 'In the air', 'Defence']
const lists = {}, make = who => GROUPS.flatMap(g => [...MOVES.flatMap(m => m.id === 'signature' ? who === 'volt' ? [m, COIL] : [{ ...m, name: by(FIGHTERS, who).sig, tip: by(FIGHTERS, who).move }, LESSONS[who]] : [m]), ...AIR].map(m => m.id === 'signature' || m.lesson ? { ...m, group: 'Special move' } : m).filter(m => m.group === g)).map(m => ({ ...m, tip: who === 'volt' && TIPS[m.id] || m.tip, d: HOW[m.id]?.[0] ?? 1.3, script: (HOW[m.id]?.[1] || [[0, 3, 'J']]).map(([a, b, k]) => [a, b, [...k]]), words: m.words || (WORDS[m.id] || m.name.toUpperCase()).split(' ') }))
// Every robot has the same sixteen rows; his own are the signature under its real name and, behind it, his lesson (master.js)
export const listFor = who => lists[who] ??= make(who), LIST = listFor('volt')
export const move = (id, who = 'volt') => { const l = listFor(who); return l.find(m => m.id === id) || (LIST.some(m => m.lesson && m.id === id) || Object.values(LESSONS).some(m => m.id === id) ? l.find(m => m.lesson) : l.find(m => m.id === 'jab')) } // a lesson of another robot: his own
