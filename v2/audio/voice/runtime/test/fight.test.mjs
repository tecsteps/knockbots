import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'fs'
import { Corner, RULES, SOFT, HELD, spoken, room, plan } from '../fight.js'; import { SCRIPT, DOC, seeded } from './tools.mjs'
const json = f => JSON.parse(fs.readFileSync(new URL(f, import.meta.url), 'utf8')), CREW = json('../../clips/crew.json'), TEXT = json('../../crew/lines.json').robots, VOLT = spoken(SCRIPT).map(l => ({ ...l, who: 'volt' })), ALL = [...VOLT, ...spoken(CREW)], WHO = [...new Set(ALL.map(l => l.who))]
const clip = new Map([...SCRIPT.clips, ...CREW.clips].map(c => [c.id, c])), length = l => clip.get(l.id).length
const VICTORY = fs.readFileSync(new URL('../../../../docs/VICTORY.md', import.meta.url), 'utf8'), SECONDS = Object.fromEntries([...VICTORY.matchAll(/^\| `(\w+)` \| \w+ \| ([\d.]+) \|/gm)].map(m => [m[1], +m[2]])), MOVES = []
{ let robot; for (const l of fs.readFileSync(new URL('../../../../engine/assets/fighters/clips/victory.txt', import.meta.url), 'utf8').split('\n')) { const [k, a, b, c] = l.split(' '); if (k === 'robot') robot = a; if (k === 'move') MOVES.push({ robot, move: a, beats: [] }); if (k === 'beat') MOVES.at(-1).beats.push({ name: b, at: a / 30, strength: +c }) } }
const BUILT = new Set(MOVES.map(m => m.robot)) // the others follow: their scenes are only written in docs/VICTORY.md
for (const l of CREW.lines) if (!BUILT.has(l.who)) for (const m of [].concat(l.move || [])) if (!MOVES.some(x => x.robot === l.who && x.move === m)) MOVES.push({ robot: l.who, move: m, beats: [{ name: 'step', at: .8, strength: 1 }] })
// a fight without a page: blows from both sides, one arm, the K.O., the scene of the winner beat by beat
function fight(c, said, clock, you, them, random, win = random() < .5 ? 0 : 1) {
  const go = (n, d) => c.event(n, d, clock.t), first = said.length; clock.t += 30; go('begin', { you, them }); go('greet', {}); clock.t += 4; const health = [150, 150]
  for (let k = 0; k < 40; k++) { clock.t += .3 + random() * 2; const side = random() < .5 ? win : 1 - win; health[side] -= side === win ? 3 : 6; go('hit', { side, strength: random() < .5 ? .4 : 1, low: health[side] < 38 }); if (k === 20) go('partLost', { side: 1 - win, part: 'arm_L' }) }
  const ko = clock.t; go('ko', { side: 1 - win }); clock.t += 2.5; const mine = MOVES.filter(m => m.robot === (win ? them : you)), m = mine[Math.floor(random() * mine.length)], t0 = clock.t; go('victory', { at: 'start', side: win, seconds: SECONDS[m?.move] ?? 4, ...m })
  for (const b of m?.beats || []) { clock.t = t0 + b.at; go('victory', { at: 'beat', side: win }) } clock.t = t0 + 9; go('leave', {}); return { S: said.slice(first), ko, win, move: m?.move, beats: (m?.beats || []).map(b => t0 + b.at) }
}
const table = (random, lines = ALL) => { const said = [], clock = { t: 0 }; const c = new Corner({ lines, length, random, say: (l, wait) => { const at = Math.max(0, l.cue.offset + wait); said.push({ l, from: clock.t + at, to: clock.t + at + length(l) }); return { at, length: length(l) } }, hush: () => { const s = said.at(-1); if (s && s.to > clock.t) s.to = Math.max(s.from, clock.t) } }); return { c, said, clock } }

test('crew: every text has its recording or is missing on purpose, and nothing is loaded that nobody says', () => {
  const missing = []; for (const [who, r] of Object.entries(TEXT)) for (const l of r.lines) if (!CREW.lines.some(x => x.id === who + '_' + l.id)) missing.push(who + '_' + l.id); console.log('without a recording:', missing.join(', ') || 'none')
  for (const l of CREW.lines) { const c = clip.get(l.id); assert.ok(TEXT[l.who]?.lines.some(x => l.who + '_' + x.id === l.id), l.id); assert.ok(fs.existsSync(new URL('../../clips/' + c.file, import.meta.url)), c.file); assert.ok(c.length > .2 && c.length < 5.6 && c.lead < .6 && c.sub, l.id); if (l.vs) assert.ok(TEXT[l.vs] || l.vs === 'volt', l.id); for (const m of [].concat(l.move || [])) assert.ok(BUILT.has(l.who) ? MOVES.some(x => x.move === m && x.robot === l.who) : m in SECONDS, `${l.id}: ${l.who} has no move ${m}`) }
  const files = fs.readdirSync(new URL('../../clips', import.meta.url)).filter(f => f.endsWith('.webm')); assert.deepEqual(files.filter(f => ![...SCRIPT.clips, ...CREW.clips].some(c => c.file === f)), [])
})
test('fight: few lines from both corners together, one after the other, with a gap, never over the K.O., the right one at the end', () => {
  let fights = 0, lines = 0, greeted = 0, last = ''; const by = {}
  for (const you of WHO) for (const them of [...WHO, 'nobody']) for (let seed = 1; seed <= 24; seed++) { const random = seeded(seed * 31 + you.length * 7 + them.length), T = table(random)
    for (let f = 0; f < 3; f++) { const { S, ko, win } = fight(T.c, T.said, T.clock, you, them, random), heard = S.filter(s => s.to > s.from); fights++; lines += heard.length; greeted += S.some(s => s.l.cue.event === 'fightStart') ? 1 : 0
      assert.ok(heard.length <= RULES.most, 'too many'); for (const s of heard) { by[s.l.who] = (by[s.l.who] || 0) + 1; assert.ok(s.to <= ko + .001 || s.from >= ko + 2.4, 'over the K.O.'); assert.ok([you, them].includes(s.l.who)); if (s.l.vs) assert.ok([you, them].includes(s.l.vs) && s.l.vs !== s.l.who) }
      const open = heard.filter(s => s.from < ko); for (let i = 1; i < open.length; i++) assert.ok(open[i].from - open[i - 1].to >= RULES.gap - 1, 'too close'); for (let i = 1; i < heard.length; i++) assert.ok(heard[i].from >= heard[i - 1].to - .001, 'two at once')
      const end = S.filter(s => /Won|Lost/.test(s.l.cue.event)); assert.ok(end.length < 2); if (end[0]) assert.equal(end[0].l.who, (end[0].l.cue.event === 'fightWon') === !win ? you : them) } }
  console.log('lines per fight', (lines / fights).toFixed(2), 'before the bell', (greeted / fights).toFixed(2), JSON.stringify(by)); assert.ok(lines / fights > .8 && lines / fights < 2.4); assert.ok(greeted / fights < .45)
  const mute = new Corner({ lines: ALL, say: () => assert.fail('nobody here has a voice'), hush() {}, random: () => 0 }); mute.event('begin', { you: 'nobody', them: 'juno' }, 0); mute.event('greet', {}, 0); mute.event('hit', { side: 0, strength: 1 }, 5); mute.event('victory', { at: 'start', side: 0 }, 9)
})
test('fight: every line can be heard, and none comes twice running', () => {
  const heard = new Set(); for (const you of WHO) for (const them of [...WHO, 'nobody']) for (let seed = 1; seed <= 40; seed++) { const random = seeded(seed * 17 + them.length), T = table(random); for (let f = 0; f < 5; f++) fight(T.c, T.said, T.clock, you, them, random); T.said.forEach((s, i) => { heard.add(s.l.id); assert.ok(!i || s.l.id !== T.said[i - 1].l.id || ALL.filter(l => l.who === s.l.who && l.cue.event === s.l.cue.event).length < 3 || s.l.move, 'twice: ' + s.l.id) }) }
  assert.deepEqual(ALL.map(l => l.id).filter(i => !heard.has(i)), [])
})
test('fight: a line without a recording does not exist, neither one whose sound has not arrived', () => {
  const L = id => ({ id, group: 'fight', cue: { event: 'fightHurt', offset: 1 } }); assert.deepEqual(spoken({ lines: [L('a'), L('b')], clips: [{ id: 'b', file: 'b.webm' }] }).map(l => l.id), ['b']); assert.deepEqual(spoken({ lines: [L('a')], clips: [] }), [])
  const c = new Corner({ lines: VOLT, ready: () => false, say: () => assert.fail('not loaded'), hush() {}, random: () => 0 }); c.event('begin', { you: 'volt', them: 'x' }, 0); c.event('greet', {}, 0); c.event('partLost', { side: 0, part: 'arm_L' }, 20); c.event('victory', { at: 'start', side: 0, move: 'x', beats: [] }, 30)
})
test('fight: the blow that takes his arm does not cut the line about it, the next one does', () => {
  const run = later => { let cut = 0; const said = [], c = new Corner({ lines: VOLT, random: () => 0, say: l => { said.push(l.cue.event); return { at: .5, length: 1.5 } }, hush: () => { cut++ } }); c.event('begin', { you: 'volt', them: 'ronin' }, 0); cut = 0; c.event('partLost', { side: 0, part: 'arm_L' }, 20); c.event('hit', { side: 0, strength: 1 }, 20); if (later) c.event('hit', { side: 0, strength: 1 }, 20.3); return [said.join(), cut] }
  assert.deepEqual(run(false), ['fightPart', 0]); assert.deepEqual(run(true), ['fightPart', 1])
})
test('fight: after a win somebody speaks only where the scene leaves room, for every move of every robot', () => {
  assert.ok(MOVES.filter(m => m.robot === 'volt').length === 10); const none = []
  for (const m of MOVES) for (const need of [1.6, 2.6, 3.8]) { const seconds = SECONDS[m.move] ?? 4, p = plan({ ...m, need, seconds }); if (!p) continue; const at = p[0] < 0 ? p[1] : m.beats[p[0]].at + p[1]; assert.ok(at <= seconds, `${m.move}: begins after the scene`)
    for (const b of m.beats) assert.ok(SOFT.test(b.name) || b.at > seconds && b.strength <= HELD || b.at <= at - .1 || b.at >= at + need, `${m.move}: over ${b.name} at ${b.at}`) } // in the pose he holds afterwards only faint beats may lie under a sentence
  for (const l of ALL.filter(l => l.move)) for (const m of MOVES.filter(m => [].concat(l.move).includes(m.move))) if (room({ ...m, seconds: SECONDS[m.move] ?? 4, need: length(l) + .1 }) === null) none.push(l.id); assert.deepEqual(none, [], 'their scene has no room for them')
  const asked = []; let now = 0; const c = new Corner({ lines: VOLT, random: () => 0, say: (l, w) => { asked.push([l.cue.event, now, +(w + l.cue.offset).toFixed(2)]); return { at: .3, length: 1.5 } }, hush() {} }); c.event('begin', { you: 'volt', them: 'ronin' }, 0); c.event('victory', { at: 'start', side: 0, move: 'x', seconds: 5, beats: [{ at: 1 }, { at: 2 }, { at: 2.5 }] }, now); for (now of [3, 4, 6]) c.event('victory', { at: 'beat', side: 0 }, now); assert.deepEqual(asked, [['fightWon', 6, .3]], 'a late picture: he waits for the beat')
  const held = strength => plan({ move: 'x', seconds: 3, need: 3, beats: [{ name: 'step', at: 1, strength: .5 }, { name: 'clank', at: 2.5, strength: 1 }, { name: 'tick', at: 5, strength }] }); assert.deepEqual(held(.4), [1, .4]); assert.equal(held(.5), null, 'a clear sound of the held pose is not talked over')
  assert.equal(room({ move: 'bow', beats: [{ at: 1 }], seconds: 9 }), null); assert.equal(room({ move: 'goodside', beats: [{ at: 1 }], seconds: 9 }), null)
})

test('fight: a sentence that is due just after a heavy blow waits until the blow has rung out', () => {
  const said = [], c = new Corner({ lines: VOLT, random: () => 0, say: (l, w) => { said.push(l.cue.offset + w); return { at: l.cue.offset + w, length: 1.5 } }, hush() {} }); c.event('begin', { you: 'volt', them: 'ronin' }, 0); c.event('partLost', { side: 0, part: 'arm_L' }, 20); assert.equal(said.length, 1); const due = 20 + said[0]
  c.event('hit', { side: 1, strength: 1 }, due - .2); assert.equal(said.length, 2); assert.ok(due - .2 + said[1] >= due + .2); assert.equal(c.n, 1)
})
