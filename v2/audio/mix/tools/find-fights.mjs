#!/usr/bin/env node
// Looks for seeds whose fight (test/clock.js brawler on both sides, rules of version 2, fight2.wasm) shows as much as possible in 45 to 75 s.
//   node find-fights.mjs [seeds]      writes fights/<arena>.json
import { readFileSync, writeFileSync } from 'node:fs'
import { Clock, brawler } from '../../test/clock.js'
import { Director, ROSTER } from '../../runtime/director.js'
import { TICK, random } from '../../runtime/core.js'
const wasm = await WebAssembly.compile(readFileSync(new URL('../../../engine/web/gen/fight2.wasm', import.meta.url)))
const FIGHTS = { neon_heights: ['volt', 'viper'], sunset_shrine: ['ronin', 'anubis'], ironworks: ['titan', 'echo'], earthrise: ['halo', 'onyx'], lost_circuit: ['frost', 'brass'] }
export async function run(f) {
  const sim = (await WebAssembly.instantiate(wasm)).exports, c = new Clock(sim, { ...f, fighters: f.fighters.map((n) => ROSTER.indexOf(n)), online: true }), p = f.fighters.map((_, i) => brawler(random((f.seed ?? 1) * 97 + i), i)), d = new Director(), ev = {}; d.begin(c.g, { robots: f.fighters.map((name) => ({ name, mass: 420 })) }); let k = 0
  for (; !c.over && k * TICK < 200; k++) { const keys = c.delay > 1 ? [0, 0] : p.map((q) => q(c.g, k)); if (c.tick(...keys)) d.tick(c.g); for (const e of d.events) { (ev[e.name] ??= []).push([+(k * TICK).toFixed(2), e.side]) } d.events.length = 0 }
  return { seconds: k * TICK, ev, result: c.g[2] }
}
if (process.argv[1].endsWith('find-fights.mjs')) for (const [arena, fighters] of Object.entries(FIGHTS)) {
  let best = null
  for (let seed = 1; seed <= +(process.argv[2] ?? 400); seed++) {
    const r = await run({ fighters, seed }), n = (x) => Object.entries(r.ev).filter(([k]) => k === x || k.startsWith(x + '.')).reduce((s, [, v]) => s + v.length, 0), sig = new Set(Object.entries(r.ev).filter(([k]) => /^hit\.signature/.test(k)).flatMap(([, v]) => v.map((x) => x[1]))).size
    if (r.seconds < 45 || r.seconds > 75 || r.result === 3 || !r.ev.ko) continue
    const kinds = new Set(Object.keys(r.ev).filter((k) => k.startsWith('hit.') && !k.includes('signature'))).size
    const score = 4 * sig + kinds + Math.min(4, 2 * n('slam')) + Math.min(3, n('wall')) + Math.min(4, 1.5 * n('parry')) + Math.min(4, n('block')) + 2 * Math.min(1, n('feedback.guardbreak')) + 2 * Math.min(2, n('break.arm_L') + n('break.arm_R')) + 2 * Math.min(2, n('break.head') + n('break.leg_L') + n('break.leg_R')) + 2 * Math.min(1, n('clash')) + Math.min(2, n('land')) - Math.abs(r.seconds - 58) / 6
    if (!best || score > best.score) best = { score, seed, r, sig, kinds }
  }
  const count = Object.fromEntries(Object.entries(best.r.ev).filter(([k]) => /^(hit|block|parry|clash|slam|wall|break|feedback|ko|result)/.test(k)).map(([k, v]) => [k, v.length]))
  console.log(arena, fighters.join(' v '), 'seed', best.seed, best.r.seconds.toFixed(1), 's', JSON.stringify(count))
  writeFileSync(new URL(`../fights/${arena}.json`, import.meta.url), JSON.stringify({ note: 'Both sides mix all moves until the knock-out. The seed was chosen by tools/find-fights.mjs.', fighters, arena, seed: best.seed, players: ['brawl', 'brawl'] }, null, 1))
}
