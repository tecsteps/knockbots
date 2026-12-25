// What every event of ui/app/alive sounds like. An event is in MAP or in SILENT, never in neither: ../test/events.test.mjs reads the code of alive/ and checks it.
// MAP: name -> (d, s) => ...    d = what the event tells, s = Home (s.play, s.loop, s.desk)    k = its strength 0 to 1
const k = (d, or = .5) => d.strength ?? or, loud = (d, top, range = 14) => top - range * (1 - Math.min(1, k(d)))
const one = (family, top = 0, range, more = {}) => (d, s) => s.play(family, { gain: loud(d, top, range), ...more })
const on = (family, gain, more = {}) => (d, s) => s.loop(family, d.on === false ? null : { gain: gain + 6 * (k(d) - .5), ...more })
const two = (...f) => (d, s) => f.forEach(x => x(d, s))
export const MAP = {
  // the pane between him and the visitor
  glass(d, s) { if (d.name === 'knock' || k(d) < .5) return s.play('rap', { gain: -5 }); const n = s.bangs = (s.bangs || 0) + 1; s.duck(.5); s.play('bang', { gain: -4 + Math.min(4, 1.6 * (n - 1)), semi: -Math.min(4, 1.2 * (n - 1)), front: true }) },
  crack(d, s) { const n = d.nth || 1; s.play('creep', { gain: -9 + 2 * n, delay: .16 }); if (n > 1) s.play('creep', { gain: -13 + 2 * n, semi: -1, delay: .75 }) },
  shatter(d, s) { s.desk.hush(.012); s.eye.stop(); s.bangs = 0; if (d.name === 'calm') return s.play('lamp', { gain: -4, semi: -5 }); s.play('burst', { gain: 3, semi: -1, front: true }) },
  shardFall: (d, s) => s.play('shards', { gain: d.name === 'late' ? -13 : -5 }), rumble: (d, s) => s.play('rumble', { gain: -8 }),
  heal: (d, s) => s.play('wipe', { gain: -19, semi: 5 }), // the cracks close again
  squeak: one('wipe', -8), pat: one('tap', -4), restart: (d, s) => s.play('rebirth', { gain: -3, front: true }), // the picture is whole again
  peek(d, s) { if (d.name !== 'edge') return s.play('tap', { gain: -12 }); s.play('fingers', { gain: -3 }); s.play('creak', { gain: -13, delay: .7 }) },
  // letters
  knock: one('knock', 0, 12), letter(d, s) { const w = d.what; if (s.clicked()) return; if (w === 'fall' || w === 'land') return s.play(w === 'land' ? 'crash' : 'creak', { gain: loud(d, w === 'land' ? -2 : -6) }); if (w === 'crack' || w === 'split') return s.play('rip', { gain: -4 }); if (w === 'back' || w === 'fixed') return s.play('clank', { gain: -8 }); if (w === 'notice') return; s.play(({ click: 'clank', bump: 'knock', spring: 'twang' })[w] || 'creak', { gain: loud(d, -8) }) },
  crash: one('crash', 0, 10), beat: one('tap', -8), vandal: (d, s) => s.play('shaken', { gain: -14 }), grab: one('clank', -10), lift: one('creak', -8), wrench: one('wrench', -5), tearOff: one('rip', 0), heave: two(one('strain', -8), one('creak', -8)), throw: one('bigswish', 1), fly: (d, s) => s.play('swish', { gain: -5, semi: -5, delay: .12 }),
  pieces: one('shaken', -6), 
  // what falls out of him: the thread lets go, it whirls down, hops and rolls out
  screwDrop: (d, s) => { s.rolled = false; s.turned = false; s.play('ping', { gain: 0 }); s.play('whirl', { gain: -7, delay: .1 }) }, partDrop: (d, s) => { s.rolled = false; s.play('ping', { gain: -3, semi: d.name === 'spring' ? 5 : 2 }); if (d.name === 'spring') s.play('twang', { gain: -7, semi: 7 }); s.play('whirl', { gain: -9, delay: .1 }) },
  clatter: one('crash', -4, 10), scrape: one('scrape', -6), clack: one('clank', -6), straighten: one('creak', -9), letterBack: one('knock', -2), letterFixed: (d, s) => k(d) < .9 && s.play('clank', { gain: -8 }), fist: one('knock', 0), bonk: (d, s) => { s.play('head', { gain: 0 }); s.play('knock', { gain: -6 }) }, catch: one('clap', -4), hup: one('strain', -12), screw: (d, s) => s.play(d.name === 'pop' ? 'ting' : 'screw', { gain: -8 }), screwTry: one('screw', -9), screwTurn: (d, s) => { s.turned = true; s.play('screwin', { gain: -1 }) },
  clink(d, s) { const small = d.name === 'splinter', v = k(d); if (v < .04) return; s.play(small ? 'clink' : 'hopmetal', { gain: loud(d, small ? -6 : 0, 13), semi: d.name === 'spring' ? 4 : d.name === 'washer' ? 2 : 0 }); if (d.name === 'spring') s.play('twang', { gain: -14, semi: 9 }); if (v < .3 && !small && !s.rolled) { s.rolled = true; s.play('rollout', { gain: -5, delay: .08 }) } }, roll(d, s) { s.wall.rolls = d.on !== false }, bump: one('crash', -7), grabLine: one('twang', -8), twang: (d, s) => s.play('twang', { gain: d.name === 'slip' ? -3 : -8, semi: d.name === 'slip' ? 0 : 5 }), sitDown: two(one('thud', -4), one('twang', -10)),
  // his body: what is loose in him, what he hits it with
  clank: one('clank', -5), creak: one('creak', -8), ting: (d, s) => { if (s.turned) { s.turned = false; return s.play('seat', { gain: -2 }) } s.play('ting', { gain: loud(d, -8) }) }, tick: one('tick', -10), stop: one('lidclose', -8), rattle: one('shaken', -6), tap: (d, s) => d.name === 'finger' ? s.play('tick', { gain: loud(d, -8), semi: -5 }) : d.name === 'helmet' ? s.play('helmet', { gain: -11 }) : s.play('tap', { gain: loud(d, -8) }), rub: one('rub', -8), scratch: one('rub', -6), clap: one('clap', -2), thud: one('thud', 0), block: one('clap', -7), swatSelf: one('belly', -2), caught: one('clap', -7), snatch: one('clap', -9), fail: one('slipgear', -4), dizzy: one('shaken', -12), wobble: one('shaken', -12), counter: one('swish', -5), bluff: (d, s) => s.play('laugh', { gain: -5, delay: .36, semi: 1 }), mock: (d, s) => s.play('laugh', { gain: -4, delay: .58 }), // he laughs without a voice: his shoulder plates do
  // the lens glows, and in the last moment before the blow it flares: only then a click helps. The most important warning of the duel. A bluff flares half as bright
  windup(d, s) { s.warn = d.name === 'hand' ? null : s.play('warn', { gain: -4 }); if (d.name === 'hand') s.play('tap', { gain: -10, delay: .58 }) }, flare(d, s) { if (s.warn) s.desk.drop(s.warn, .02); s.warn = null; s.play('flare', d.name === 'fake' ? { gain: -12, semi: -4 } : { gain: 0, front: true }) },
  spin: (d, s) => s.play('owl', { gain: -5 }), keys: (d, s) => s.menu?.key(d.name),
  wave: one('swish', -9), swing: one('swish', -4), jab: one('swish', -6), hook: one('swish', -4), upper: one('swish', -3), dodge: one('swish', -9), hop: one('creak', -14), runOut: one('swish', -8), cover: one('tap', -9), shakeOff: two(one('shaken', -4), one('twang', -14)), stomp: one('paint', 0, 8), colourBreak: (d, s) => s.play('spark', { gain: -5 }), colourTry: one('spark', -10), colourFixed: two(one('lamp', -7), one('ting', -8)),
  // breath: a machine under pressure
  sigh: one('puff', -9), puff: one('puff', -5), inhale: one('suck', -7), exhale: (d, s) => { s.loop('hiss', { gain: loud(d, -8, 8), rise: .06, fall: .2 }); s.later('hiss', d.duration || 1.2) }, exhaleEnd: (d, s) => s.loop('hiss', null), splutter: one('puff', -4), cough: one('puff', -5), snore: one('suck', -9), wake: two(one('clank', -7), one('suck', -8)), holdBreath(d, s) { s.play('suck', { gain: -5 }); s.play('strain', { gain: -14, semi: 4, delay: .5 }) }, hiccup: two(one('tick', -5), one('twang', -13)), gasp: one('suck', -9), strain: one('strain', -9),
  // things
  buzz: on('fly', -21, { fall: .05 }), guardCore: one('tap', -8), flyDown(d, s) { s.play('tick', { gain: -11, delay: .5 }); s.loop('fly', { gain: -25, fall: .05 }); s.later('fly', .4) }, // it lies on its back
  flyUp: one('swish', -15), phone: (d, s) => s.play('tap', { gain: -10 }), flash: one('flash', -5), photo: (d, s) => s.play(d.nth ? 'photo' : 'tick', { gain: -4 }), crank: on('crank', -9), flicker: one('spark', -8), batteryLow: one('lamp', -12), keysOpen: one('tick', -8), rummage: one('shaken', -7), plugOut(d, s) { s.play('plug', { gain: loud(d, -5) }); if (d.name === 'pull') { s.play('swish', { gain: -9, semi: 4, delay: .06 }); s.play('plug', { gain: -7, delay: .42 }) } }, plugIn: one('plug', -1), charge: on('charge', -9), fullPower: two(one('lamp', -4), one('paint', -9)),
  // the power switch
  powerOff(d, s) { s.desk.hush(.05); s.eye.stop(); s.dark = true; s.play('down', { gain: d.calm ? -6 : -3 }) }, coreOut: one('lensstop', -4), eyeOut: one('lidclose', -10),
  bodyContact(d, s) { const v = k(d), x = s.px(d.x), now = performance.now(); if (s.fell && now - s.fell.at < 75 && v <= s.fell.v + .15) return; s.fell = { at: now, v }; if (v > .7) s.play('drop', { gain: loud(d, 1), x }); else s.play('fall', { gain: loud(d, 0, 16), semi: d.part === 'hand' ? 4 : d.part === 'head' ? 2 : 0, x }); if (d.part === 'head') s.play('knock', { gain: -8, x }) },
  offDone(d, s) { s.desk.hush(.25) }, offKnock: (d, s) => s.play('dead', { gain: -1, front: true }), powerOn(d, s) { s.dark = false; if (!d.start) return s.play('up', { gain: -3 }); s.play('wakecore', { gain: 1, front: true }); s.music.hold = performance.now() / 1000 + 1.4 }, // start: the first press of the visit has woken him; the tune comes in behind it
  coreOn: one('lamp', -6), eyeOn: (d, s) => s.play(d.start ? 'wakeeye' : 'lidopen', { gain: d.start ? -4 : -7 }), limbTest: one('twitch', -5), pushUp: (d, s) => d.start ? s.play('wakelift', { gain: -4 }) : s.play('strain', { gain: loud(d, -3) }), powerUp: (d, s) => d.start ? s.play('wakestand', { gain: -1 }) : s.play('clank', { gain: loud(d, -8) }), coreParry: one('clap', -4),
}
// On purpose without a sound of this layer.
export const SILENT = {
  // the steps and joints come from the movement itself: ../../runtime/moves.js
  step: 1, servo: 1, walk: 1, walkBack: 1, walkBackwards: 1, creep: 1, sneak: 1, carry: 1, runBack: 1,
  // the click has its own sound: touch.js
  touch: 1, miss: 1, shove: 1, answer: 1,
  // shatter in the same moment, or the blow itself, is heard
  punchGlass: 1, shake: 1, combo: 1,
  // the two blows that follow are heard (clack)
  mount: 1,
  // his voice, or he only means it
  whistle: 1, rage: 1, roar: 1, cheer: 1, proud: 1, triumph: 1, idea: 1, sheepish: 1, shock: 1, fright: 1, notice: 1, late: 1, asleep: 1, giveUp: 1, found: 1, hidden: 1, empty: 1, pose: 1, flee: 1,
  // looks and thoughts; lens and lid are heard from the eye itself (eye.js)
  blink: 1, focus: 1, look: 1, stare: 1, doubleTake: 1, hold: 1, freeze: 1, lookBack: 1, touched: 1, buzzLand: 1,
  // the page, not him.
  mood: 1, bit: 1, bitEnd: 1, soon: 1, menu: 1, menuDither: 1, idle: 1, pointerGone: 1, pointerNear: 1, return: 1, hoverBody: 1, learned: 1, trust: 1, confront: 1, result: 1, finale: 1, beatNow: 1, room: 1, home: 1, leave: 1, throwStart: 1, throwEnd: 1,
}
