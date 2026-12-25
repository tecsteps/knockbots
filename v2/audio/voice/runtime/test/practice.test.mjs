import test from 'node:test'; import assert from 'node:assert/strict'
import { Coach, RULES, TOPICS } from '../practice.js'; import { DOC, seeded } from './tools.mjs'
const LINES = DOC.lines.filter(l => l.group === 'practice')
test('practice: every line has a topic and every topic a line', () => { assert.deepEqual([...new Set(LINES.map(l => l.cue.event.slice(8)))].sort(), [...TOPICS].sort()); assert.ok(LINES.length >= 45) })
// twenty minutes of a busy player, at 20 looks a second
function visit(seed, memory = [], say = l => ({ at: .25, length: l.max })) {
  const random = seeded(seed), said = [], strikes = [], heavy = []; let t = 0, busy = 0, news = 0, open = null
  const c = new Coach({ lines: LINES, random, memory, busy: () => t < busy, hush: () => { if (open && t < open.to) { if (t < open.from) said.pop(); else open.to = t } open = null }, say: l => { const s = say(l); if (s) said.push(open = { id: l.id, asked: t, from: t + s.at, to: t + s.at + s.length }); return s } }); c.enter(0)
  const go = (n, d = {}) => { if (/^(partOff|heap|mend|wrong|ready|pot|potSlip|letters|act|whiff|throwOff|juggle)$/.test(n)) news++; c.event(n, { strength: .5, ...d }, t) }
  const M = ['jab', 'kick', 'signature', 'sweep', 'throw']; let next = 2, hit = 0, m = 'jab', pause = 0
  for (; t < 1200; t += .05) { if (t >= next) { if (random() < .75) m = M[Math.floor(random() * 5)]; go('move', { move: m }); strikes.push([t, t + .5]); busy = t + .5; hit = t + .25; next = t + .4 + random() * 3 + (random() < .1 ? 12 : 0) }
    if (hit && t >= hit) { hit = 0; const k = m === 'jab' ? .3 : m === 'signature' ? 1 : .7; if (random() < .15) go('whiff'); else { go('hit', { move: m, strength: k }); if (random() < .2) go('partOff', { part: ['head', 'arm_L', 'pot', 'bolt'][Math.floor(random() * 4)] }); if (random() < .05) { go('heap'); heavy.push(t) } if (random() < .2) go('juggle', { count: 4 }) } }
    if (random() < .012) go(['act', 'mend', 'ready', 'pot'][Math.floor(random() * 4)], { name: ['parry', 'nap', 'copy'][Math.floor(random() * 3)], parts: 3 }); c.tick(t) }
  return { said, strikes, heavy, news, c } }
test('practice: now and then, with a gap, never the same soon again, never into a strike or over a heavy blow', () => {
  let n = 0, news = 0; for (let s = 1; s <= 12; s++) { const { said, strikes, heavy, news: w } = visit(s); n += said.length; news += w
    for (let i = 0; i < said.length; i++) { const l = said[i]; assert.ok(!strikes.some(([a, b]) => l.from > a + .06 && l.from < b - .06), 'starts during a strike'); assert.ok(!heavy.some(h => h > l.from && h < l.to - .06), 'over a heavy blow'); if (i) assert.ok(l.asked - said[i - 1].to >= RULES.gap / 2 - .3, 'too close'); assert.ok(!said.slice(Math.max(0, i - RULES.most), i).some(x => x.id === l.id), 'again too soon') } }
  console.log('practice: lines a minute', (n / 240).toFixed(2), 'one line for so many events', (news / n).toFixed(1)); assert.ok(n / 240 > .8 && n / 240 < 4); assert.ok(news / n > 4) })
test('practice: muted he says nothing, and nothing is remembered', () => { const { said, c } = visit(3, [], () => null); assert.equal(said.length, 0); assert.equal(c.memory.length, 0) })
test('practice: what he said last time is rare this time', () => { let old = 0, all = 0; for (let s = 1; s <= 60; s++) { const c = new Coach({ lines: LINES, random: seeded(s), memory: ['prc_in_1', 'prc_in_2', ...LINES.filter(l => !/In$/.test(l.cue.event)).slice(0, 8).map(l => l.id)], say: () => null, hush() {} }), l = c.pick('In'); all++; if (/in_[12]/.test(l.id)) old++ } assert.ok(old / all < .35, old + '/' + all) })
test('practice: the player who stands still hears one bored line at most, and before Dent begins to tease', () => { const at = []; let t = 0; const c = new Coach({ lines: LINES, random: () => 0, hush() {}, say: l => { at.push([l.id, t]); return { at: .2, length: 2 } } }); for (; t < 40; t += .05) c.tick(t); assert.equal(at.length, 1); assert.ok(at[0][1] < 10 && /bored/.test(at[0][0])); c.event('teaseContact', { name: 'poke' }, t); c.tick(t); assert.match(at[1][0], /poke/)
  t += 30; c.event('teaseResult', { name: 'trip', result: 'fell' }, t); c.tick(t); assert.match(at[2][0], /trip/); t += 30; c.event('teaseStart', { name: 'poke' }, t); c.event('teaseCaught', { name: 'poke' }, t); c.tick(t); assert.equal(at.length, 3, 'the player is back: the joke is over') })
