// node test/run.mjs a & node test/run.mjs b     two parts for two processes, about a minute each on a free machine
// a: damage proof, fair play, the two modes (whole.mjs), habits and their answers, students, one button only, trembling, nervous feet, damage in a row, openings.
// b: strength against scripted players, cpu(), each other, standoffs, fixed strings, people who do nothing, style.
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { NAMES, LEVELS } from './lib.mjs'
const bad = [], assert = { ok: (yes, why) => { if (!yes) { bad.push(why); console.log('     FAIL', why) } } } // go on, list everything at the end
const part = process.argv[2] || 'ab', t0 = Date.now(), say = (...x) => console.log(((Date.now() - t0) / 1000).toFixed(0).padStart(4) + ' s ', ...x), mean = l => l.reduce((a, b) => a + b, 0) / l.length, show = l => l.map((x, i) => `${NAMES[i]} ${x.toFixed(0)}`).join(', ')
assert.ok(createHash('sha1').update(readFileSync(new URL('../../../fight.wasm', import.meta.url))).digest('hex') === 'a50f04f6b82158842f95bc5198aee185a2bcffd1', 'fight.wasm of version 1 has changed')
if (part.includes('a')) {
  const { damage } = await import('./damage.mjs'), { fair } = await import('./fair.mjs'), { habits } = await import('./habits.mjs'), { students } = await import('./student.mjs')
  say('damage equal to cpu(), all 87 words, every tick', damage(1500)); say('fair play', fair(3000))
  const { whole } = await import('./whole.mjs'); for (const l of whole(2)) say('two modes,', l)
  const all = habits(30), best = r => Math.max(...all.filter(q => q.robot === r.robot && q.level === r.level && q.habit.split(',')[0] === r.habit.split(',')[0]).map(q => q.won / Math.max(1, q.shown)))
  for (const r of all) { const works = r.won / Math.max(1, r.shown); say(r.robot, r.habit, LEVELS[r.level], `comes in ${r.shown} of ${r.trials} fights, the answer works ${(100 * works).toFixed(0)} %, damage ${r.damage.toFixed(0)}`); assert.ok(r.shown >= r.trials * .3, `${r.robot} ${r.habit} is not seen`); assert.ok(works >= .5 && best(r) >= (r.level === 2 ? .55 : .65), `the answer to ${r.robot} ${r.habit} does not work`) }
  for (const level of [1, 2]) { const s = students(level, 20), a = mean(s.map(x => x[0])), b = mean(s.map(x => x[1])), lead = mean(s.map(x => x[3] - x[2])); say(LEVELS[level], 'a good player wins', a.toFixed(0), '%, and', b.toFixed(0), `% if he knows the habits (${lead.toFixed(0)} % more health left):`, s.map((x, i) => `${NAMES[i]} ${x[0].toFixed(0)} > ${x[1].toFixed(0)}`).join(', ')); assert.ok(b >= a && lead > 5, 'learning the habits must pay') }
  // nobody wins with one button: at a human pace, on Normal and Hard
  const { spoil, MASH } = await import('./mash.mjs')
  for (const [level, least, mean_] of [[1, 50, 75], [2, 75, 90]]) for (const k of MASH.slice(0, 5)) { const x = NAMES.map((_, c) => spoil(c, level, k, 16).win); say(LEVELS[level], `robot wins against ${k} ${mean(x).toFixed(0)} %:`, show(x)); assert.ok(Math.min(...x) >= least && mean(x) >= mean_, `${k} is enough to win`) }
  const { jitter } = await import('./jitter.mjs')
  for (const level of [0, 1, 2]) { const x = NAMES.map((_, c) => jitter(c, level)); say(LEVELS[level], 'trembling, changes of mind within 4 ticks a minute:', show(x)); assert.ok(Math.max(...x) < 40, 'it trembles') }
  const { feet } = await import('./feet.mjs')
  for (const level of [0, 1, 2]) { const x = NAMES.map((_, c) => Math.max(...feet(c, level, 5).map(q => q.turns))); say(LEVELS[level], 'nervous feet, quick turns a minute against the worst of three players:', x.map((v, i) => NAMES[i] + ' ' + v.toFixed(1)).join(', ')); assert.ok(Math.max(...x) <= 8, 'nervous feet') }
  const { variety } = await import('./variety.mjs')
  for (const level of [0, 1, 2]) { const v = variety(level, 30); say(LEVELS[level], 'most damage in a row', show(v.map(x => x.row)), '| while the player strikes into it', show(v.map(x => x.long)), '| most frequent opening %', show(v.map(x => x.first)), '| same three in a row %', show(v.map(x => x.triple))); assert.ok(Math.max(...v.map(x => x.row)) <= [40, 48, 62][level], 'too much damage without a turn') }
}
if (part.includes('b')) {
  const { cell } = await import('./rates.mjs'), { versusCpu, roundRobin } = await import('./arena.mjs'), { style, line } = await import('./style.mjs'), who = ['masher', 'blocker', 'jumper', 'good', 'casual'], one = ['jabber', 'lowJabber', 'kicker']
  for (const level of [0, 1, 2]) { const N = 16, rate = (list, N, cpu) => NAMES.map((_, c) => mean(list.map(k => cell(c, level, k, N, cpu).win))), now = rate(who, N), was = mean(rate(who, 10, true)), fast = rate(one, 8), fastWas = mean(rate(one, 8, true))
    say(LEVELS[level], `wins against five who use everything ${mean(now).toFixed(0)} % (cpu() ${was.toFixed(0)} %):`, show(now)); assert.ok(Math.abs(mean(now) - was) < 11, 'the level has changed'); for (const x of now) assert.ok(Math.abs(x - mean(now)) < 20, 'one robot is out of line')
    say(LEVELS[level], `wins against three who hammer one button ${mean(fast).toFixed(0)} % (cpu() ${fastWas.toFixed(0)} %):`, show(fast)); assert.ok(!level || mean(fast) > fastWas - 5, 'hammering one button is enough')
    for (const k of ['passive', 'turtle']) { const r = NAMES.map((_, c) => cell(c, level, k, 6)); say('   against', k, show(r.map(x => x.win)), 'seconds', r.map(x => x.sec.toFixed(0)).join(' ')); assert.ok(mean(r.map(x => x.win)) > 90) } 
    const c = versusCpu(level, 18), r = roundRobin(level, 3); say('   against cpu()', show(c.map(x => x.win))); say('   each other', show(r.win), `| ${r.sec.toFixed(0)} s a fight, longest pause ${r.quiet.toFixed(0)} s, ${r.late.toFixed(0)} % to the bell`); assert.ok(r.quiet < 20, 'a standoff'); if (level) for (const x of r.win) assert.ok(x > 18 && x < 82, 'far too strong or weak') /* Easy brains give way to each other: only shown */ }
  // standoffs: longest time without a touch against players who avoid the fight. The runner needs six seconds from wall to wall
  const { spoil, AWAY } = await import('./mash.mjs')
  for (const level of [0, 1, 2]) for (const k of AWAY) { const x = NAMES.map((_, c) => spoil(c, level, k, 8)); say(LEVELS[level], `longest time without a touch against the ${k} (s):`, show(x.map(q => q.longest))); assert.ok(Math.max(...x.map(q => q.longest)) < (k === 'runner' ? level ? 50 : 100 : level ? 25 : 32), `a standoff with the ${k}`) }
  // a fixed order of two or three buttons is no way to win, and who does nothing does not drag the fight to the bell
  const { STRINGS, IDLE, versus } = await import('./strings.mjs')
  for (const level of [1, 2]) for (const k in STRINGS) { const x = NAMES.map((_, c) => versus(c, level, STRINGS[k], 12).win), was = mean(NAMES.map((_, c) => versus(c, level, STRINGS[k], 10, true).win)); say(LEVELS[level], `robot wins against "${k}" ${mean(x).toFixed(0)} % (cpu() ${was.toFixed(0)} %):`, show(x)); assert.ok(mean(x) >= was - 3 && mean(x) >= [0, 30, 65][level], `"${k}" is enough to win`) }
  for (const level of [0, 1, 2]) for (const k in IDLE) { const x = NAMES.map((_, c) => versus(c, level, IDLE[k], 5)), bells = x.reduce((a, q) => a + q.bell, 0); say(LEVELS[level], `seconds against somebody who ${k}:`, show(x.map(q => q.sec)), '| to the bell', bells); assert.ok(bells <= (level ? 0 : 5) && mean(x.map(q => q.win)) > 95, `${k}: drags the fight to the bell`) }
  for (const s of style(1, 8)) say(line(s))
}
say('PASS', part)
console.log(bad.length ? `${bad.length} FAILED` : 'ALL PASSED'); process.exitCode = bad.length ? 1 : 0
