#!/usr/bin/env node
// Does an arena sound come with its picture? Plays real fights in a (muted) browser and compares, for every named movement of the engine, its frame with the start of the sound.
//   URL=http://127.0.0.1:4712 node life_check.mjs ironworks:75 sunset_shrine:60 neon_heights:40 blackout:40        arena:seconds; K.O. after 40 % of the time
import { createRequire } from 'node:module'
const pw = (await import('../../../tools/playwright.mjs')).default, url = process.env.URL; if (!url) throw Error('URL=<running copy>')
const b = await pw.chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=metal', '--enable-unsafe-webgpu', '--mute-audio'] }), p = await b.newPage({ viewport: { width: 1280, height: 720 } }); let bad = 0; p.on('pageerror', (e) => { bad++; console.log('BAD  page error', e.message) })
for (const a of process.argv.slice(2)) {
  const [arena, secs] = a.split(':'); await p.goto(`${url}/solo/volt/ronin/${arena}?lights=soft`); await p.waitForFunction('window.kb&&kb.ready', null, { timeout: 60e3 }); await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowLeft'); await p.waitForFunction('kb.fight.sound.done', null, { timeout: 40e3 })
  await p.evaluate(() => {
    const E = () => kb.fight.host.E.m._kb_life_time(), A = kb.fight.sound.audio; window.EV = []; window.VO = []; window.KO = null; window.WORK = []
    addEventListener('kb-life', (e) => EV.push({ id: e.detail.name + (e.detail.phase === 'pass' ? '' : '.' + e.detail.phase), life: E(), ctx: A.ctx?.currentTime, works: window.W }))
    kb.listeners.add((n, d) => { if (d?.source === 'fight' && (n === 'ko' || n === 'slam' || n === 'winner')) EV.push({ id: n, life: E(), ctx: A.ctx.currentTime, strength: d.strength }) })
    kb.fight.sound.log = (e) => { if (e.type === 'life' || (e.type === 'voice' && (e.event.startsWith('life.') || /great_bell/.test(e.clip)))) VO.push({ ...e, life: E(), now: A.ctx.currentTime }) }
    window.W = 0; const f = A.life.frame.bind(A.life); A.life.frame = (t) => { const was = A.life.time; f(t); if (was !== null && t > was) W += Math.min(0.25, t - was) * A.life.pace; WORK.push([+(t ?? 0).toFixed(2), +A.life.pace.toFixed(2)]) }
  })
  await p.evaluate((u) => kb.go(u), `/fight/volt/ronin/${arena}?level=training&seed=5&lights=soft`); await p.waitForFunction("kb.fight.phase==='fight'&&kb.fight.delay<0", null, { timeout: 60e3 })
  const t0 = Date.now(), heal = () => p.evaluate(() => { for (const q of kb.fight.p) q[3] = 150; kb.fight.g[0] = Math.max(kb.fight.g[0], 3000) })
  while (Date.now() - t0 < secs * 400) { await heal(); await p.waitForTimeout(400) }
  for (let i = 0; i < 40 && await p.evaluate(() => kb.fight.phase === 'fight'); i++) { await p.evaluate(() => { kb.fight.p[1][3] = 1; kb.fight.p[0][0] = -0.6; kb.fight.p[1][0] = 0.6 }); await p.keyboard.press('j', { delay: 60 }); await p.waitForTimeout(250) }
  while (Date.now() - t0 < secs * 1000) await p.waitForTimeout(300)
  const r = await p.evaluate(() => ({ EV, VO, life: kb.fight.sound.audio.content.arenas[kb.fight.sound.audio.arenaName].life, stats: kb.fight.sound.audio.stats() }))
  console.log(`== ${arena}: ${r.EV.length} events`); const ko = r.EV.find((e) => e.id === 'ko'), row = {}
  for (const v of r.VO) if (v.type === 'voice') {
    const start = v.life + (v.t - v.now), id = v.event.slice(5), bell = /great_bell/.test(v.clip), cue = bell ? { after: 0.65 } : [...r.VO].reverse().find((x) => x.type === 'life' && x.event === id && x.life <= v.life + 1e-6), after = cue?.after ?? 0, src = [...r.EV].reverse().find((e) => e.id === (bell ? 'ko' : id) && e.life <= start - after + 0.05)
    if (!src) { if (id !== 'gust' && id !== 'beat') console.log('  no event for', v.event, v.life.toFixed(2)); (row[id] ??= []).push(null); continue }
    const across = ko && src.life <= ko.life && start > ko.life && r.life?.hold && !r.life.on[id]?.some((c) => c.free && c.after === after); (row[`${bell ? 'ko bell' : id} +${after}${across ? ' across the standstill' : ''}`] ??= []).push(1000 * (start - src.life - after - (across ? r.life.hold : 0)))
  }
  for (const [k, l] of Object.entries(row)) { const x = l.filter((v) => v !== null); if (!x.length) { console.log(`  ${k}: ${l.length} times`); continue } const top = Math.max(...x.map(Math.abs)), late = top > 66.7 && !/across/.test(k); if (late) bad++; console.log(`  ${late ? 'BAD' : 'ok '} ${k}: ${x.length} times, sound minus picture ${Math.min(...x).toFixed(0)} to ${Math.max(...x).toFixed(0)} ms`) }
  const press = r.EV.filter((e) => e.id === 'press'); if (press.length > 1) console.log('  works clock of the sound between two blows of the press (5 s):', press.slice(1).map((e, i) => (e.works - press[i].works).toFixed(2)).join(' '), '| by the arena clock', press.slice(1).map((e, i) => (e.life - press[i].life).toFixed(2)).join(' '))
  const silent = Object.entries(r.EV.reduce((o, e) => ((o[e.id] = (o[e.id] || 0) + 1), o), {})).map(([k, c]) => k + ' ' + c); console.log('  events:', silent.join(', '), '| missing', r.stats.missing, 'refused', r.stats.refused, 'stolen', r.stats.stolen)
}
await b.close(); console.log(bad ? bad + ' BAD' : 'all good'); process.exit(bad ? 1 : 0)
