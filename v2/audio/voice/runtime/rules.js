// What the words in lines.json mean to the machine: every entry of `needs` and of `silent` has exactly one rule here (test/lines.test.mjs checks it).

// m = the mind, e = the event that calls for the line: { name, id, d, t }, l = the line
const n3 = (m, part) => m.shoves.filter(s => s.kind === part && m.t - s.t <= 8).length >= 3
const before = (m, bit) => m.memory.seen.includes(bit), clicked = m => m.shoves.at(-1)
export const NEEDS = {
  // sound
  'first sound ever': m => !m.memory.sound, 'first sound of the visit': m => m.fresh, 'that click hit Volt': m => m.fresh, 'click did not hit Volt': (m, e) => !e.d.hit,
  'none of the last five greetings': (m, e, l) => !m.memory.hellos.includes(l.id),
  // the visitor
  'no shove yet this visit': m => !m.count.shove, '1 shove or more': m => m.count.shove > 0, 'pointer rests on him for 3 s': (m, e) => e.name === 'hoverBody',
  'pointer is a mouse, not a finger': m => m.world.pointer !== 'touch', 'the pointer came near and left again without a click': (m, e) => !e.d.interrupted && !(clicked(m)?.t >= m.bit.from) && !m.bit.missed, 'player has not moved or clicked since he arrived': m => m.still > 2.4,
  'local time 23:00 to 05:00': m => m.world.hour >= 23 || m.world.hour < 5, 'five entries passed within 4 s': (m, e) => e.name === 'menuDither', 'the entry names Ronin as the opponent': m => m.world.opponent === 'ronin',
  'tab was hidden for more than 60 s': (m, e) => e.d.hidden > 60, 'the player left the page while a line was playing': (m, e) => !!e.d.midLine, 'came home from a lost fight as Volt': (m, e) => e.id === 'lost',
  // what came before
  'circ_1 just played': m => m.just('circ_1'), 'adm_2 just played': m => m.just('adm_2'), 'lean_1 just played': m => m.just('lean_1'), 'wind_1 just played': m => m.just('wind_1'), 'hic_2 just played': m => m.just('hic_2'), 'grab_1 just played': m => m.just('grab_1'), 'scr_1 just played': m => m.just('scr_1'), 'wary_3 just played': m => m.just('wary_3'), 'wins_fx just played': m => m.just('wins_fx'),
  'wind_1 not in this run': m => !m.just('wind_1'), 'none of the other regrets in this run': m => !['regret_1', 'glass_1', 'glass_2', 'glass_3'].some(i => m.just(i)), 'better after chest_1': () => true,
  'stare_1 heard before': m => m.heard('stare_1'), 'blinks_1 heard before': m => m.heard('blinks_1'), 'beaten_2 heard before': m => m.heard('beaten_2'), 'enough_1 heard before': m => m.heard('enough_1'), 'col_user1 heard before': m => m.heard('col_user1'),
  'he has not said "Still glass." yet': m => !m.heard('glass_2') && !m.heard('glass_3'), 'he has said "That is glass." before': m => m.heard('glass_1'),
  'dbrk_1 played this visit': m => m.told('dbrk_1'), 'shoulder_1 played': m => m.told('shoulder_1'), 'flee_1 played': m => m.told('flee_1'), 'count_3 played': m => m.streak.said === 'count_3', 'count_4 played': m => m.streak.said === 'count_4', 'count_5 played': m => m.streak.said === 'count_5',
  'forgave before in this visit': m => m.told('forgive_1'),
  'flex seen before': m => before(m, 'flex'), 'flex seen this visit': m => m.seen.has('flex'), 'shadow seen this visit': m => m.seen.has('shadow'),
  // his body
  'now the opposite shoulder': (m, e) => m.shoulder && e.id.startsWith('shoulder') && e.id !== m.shoulder,
  'third shove on the belly within 8 s': m => n3(m, 'belly'), 'third shove on the chest within 8 s': m => n3(m, 'chest'), 'third shove on a shoulder within 8 s': m => n3(m, 'shoulder'), 'third shove on a leg within 8 s': m => n3(m, 'leg'),
  'third shove in a row, gaps under 12 s': m => m.streak.n >= 3, 'he said nothing at 1 and 2': m => !m.streak.said, 'no counting in the last two visits': m => !(m.memory.counted > m.memory.visits - 3), 'fourth in a row': m => m.streak.n >= 4, 'fifth in a row': m => m.streak.n >= 5, 'sixth in a row': m => m.streak.n >= 6,
  'first shove after a complete count or a walk to the screen': m => m.streak.n === 1 && m.recount,
  'parried once before in this visit': m => m.parries > 1,
  // scenes
  'a dance was interrupted earlier in the visit': m => m.danceCut, 'this one was not': m => m.bit?.name === 'dance', 'shove during dance': m => m.bit?.name === 'dance', 'shove while he sulks': m => m.bit?.name === 'sulk', 'second shove while he sulks': m => m.sulkShoves > 1,
  'the remembered part is an arm': (m, e) => e.id === 'arm', 'the remembered part is a leg': (m, e) => e.id === 'leg', 'the click missed because he dodged': (m, e) => e.name === 'triumph',
  'he hides behind the letters': m => m.hiding === 'letters', 'he looks through a ring': (m, e) => e.id === 'O', 'found at most once': m => m.found <= 1,
  'shove during inhale or hold': (m, e) => e.name === 'splutter', 'clicked next to him while he fills the picture': m => m.close && !m.result, 'second walk back of the visit or later': m => m.count.lookBack > 1,
  'first head-butt of the visit': (m, e) => !m.butts && !e.id, 'a second head-butt has hit the screen': m => m.butts === 2, 'a third head-butt has hit the screen': m => m.butts > 2, 'first crack on the screen': m => m.cracks === 1,
  'first colour break': m => m.count.colourBreak === 1, 'the wrong colour is pink or mint': (m, e) => /^(pink|mint)$/.test(e.id), "the player's own click brought the yellow back": (m, e) => e.id === 'user',
  'first punch at the screen': m => m.t - m.punchAt < .1 && m.count.punchGlass === 1, 'the player clicks on the cracked screen': m => m.cracks > 0, 'the player goes on clicking after fin_2, or fin_2 heard before': m => m.heard('fin_2'),
  'screen shattered this visit': m => m.count.shatter > 0, 'first shove after the restart': m => m.afterBang,
}
// true at the moment of the event, but not for ever: asked again just before he opens his mouth
export const LIVE = new Set(['player has not moved or clicked since he arrived'])

// Moments without words, in the order of `silent` in lines.json. from/until: [event, { name, nth, min, off }]; off = seconds after it, on = only then
export const SILENT = [
  null, null, // the first shove of a visit and the second in a row: Mind.words()
  { bit: 'knock', from: ['knock', { nth: 3, off: .9 }], until: [['letter', { name: 'loose', off: .8 }]] },
  { bit: 'flex', from: ['fail', { nth: 1 }], until: [['fail', { nth: 1, off: .6 }]] },
  { bit: 'nearMiss', from: ['step', { min: .75, nth: 1, off: .4 }], until: [['step', { min: .75, nth: 1, off: 4 }]] },
  { bit: 'owl', from: ['stop', {}], until: [['clank', { off: .5 }]] },
  { bit: 'tantrum', from: ['letter', { name: 'fall' }], until: [['letter', { name: 'land', nth: 1, off: .85 }]] },
  { bit: 'swat', from: ['clap', { nth: 2, off: .95 }], until: [['sigh', {}]] },
  { bit: 'tapping', from: ['tap', { nth: 1 }], until: [['sigh', { off: -.15 }]] },
  { bit: 'confront', from: ['confront', {}], until: [['servo', { nth: 1, off: .5 }]] },
  { bit: 'confront', from: ['hold', {}], until: [['exhale', {}], ['splutter', {}]] },
  { bit: 'confront', from: ['focus', { nth: 1 }], until: [['focus', { nth: 1, off: 1.1 }]] },
  { bit: 'confront', from: ['stare', {}], until: [['stare', { off: 2.5 }], ['shove', {}], ['miss', {}], ['bit', {}], ['windup', {}], ['punchGlass', {}], ['look', {}], ['block', {}], ['dodge', {}], ['result', {}]] },
  { bit: 'confront', from: ['windup', {}], on: (m, e) => m.butts > 0 && !e.id, until: [['glass', {}], ['counter', {}], ['block', {}], ['bluff', {}], ['shatter', {}]] },
  { bit: 'confront', from: ['glass', { name: 'butt', off: .3 }], until: [['dizzy', { off: 1.1 }]] },
  { bit: 'confront', from: ['result', { name: 'user' }], until: [['thud', {}], ['blink', {}]] },
  { bit: 'sulk', from: ['sigh', { off: 2.1 }], until: [['sigh', { off: 2.7 }]] },
  { bit: 'colour', from: ['colourBreak', { off: .5 }], until: [['colourBreak', { off: 2.5 }]] },
  null, // at most two of the attempts at the colour get a word: Mind.words()
  { bit: 'confront', from: ['windup', { name: 'full', off: .3 }], until: [['shatter', {}]] },
  { bit: 'confront', from: ['shatter', {}], until: [['rumble', { off: .1 }]] },
  { bit: '', from: ['restart', {}], until: [['whistle', {}], ['look', { name: 'gap' }], ['throwEnd', {}]] },
  null, // half of all show moves without words: that is what `chance` does
]

// scenes in which a shove gets a grunt and no small talk
export const BUSY = new Set(['tantrum', 'spinner', 'swat', 'confront', 'flee', 'throw', 'colour', 'lightsOut', 'asleep', 'late'])
// Scenes that he plays to the end whatever is clicked: a shove does not cut a sentence of the scene (it does as soon as he stands at the glass and answers every click)
export const HOLDS = new Set(['tantrum', 'spinner', 'swat', 'colour', 'flee', 'throw', 'confront'])
// Shoves lead to these. The rules that keep him quiet for somebody who clicks fast do not hold for the first sentence here: it is the answer to the clicks
export const ANSWERS = new Set([...HOLDS, 'finger', 'dust', 'tapping', 'knuckles', 'stomp', 'sulk'])
// a cue without nth means the first of its kind in the scene, except for these: they are answered every time
export const EVERY = new Set(['shove', 'miss', 'glass', 'windup', 'dizzy', 'counter', 'block', 'bit', 'bitEnd', 'menu', 'menuDither', 'idle', 'hop', 'splutter', 'punchGlass', 'whistle', 'dodge', 'rattle', 'look', 'crack', 'peek', 'sneak', 'home', 'return', 'pointerGone', 'hoverBody', 'soundOn', 'inhale', 'exhale', 'exhaleEnd', 'triumph', 'trust', 'beatNow', 'shatter', 'rumble'])
// lines that tell a story go before everything else and need no pause before them
export const STORY = new Set(['hello', 'count', 'danceBroken', 'breath', 'sulk', 'finale'])
// and these end a running loop (the whine of the staring contest)
export const LOOP_END = new Set(['result', 'blink', 'shove', 'miss', 'windup', 'bitEnd', 'glass', 'dodge', 'leave'])
// scenes that hold the lines of several others: their sounds have to be ready when the scene begins
export const WITHIN = { confront: ['confront', 'breath', 'walk', 'staring contest', 'close', 'headbutt', 'end', 'walkBack', 'shatter'], whistle: ['shatter'], innocent: ['shatter'], dodge: ['dodge', 'triumph'] }
