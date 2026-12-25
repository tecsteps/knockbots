// Searches the rules (fight2.wasm) for situations that are hard to script by hand and prints
// the query for seq.mjs: node src/fx/test/find.mjs perfect|block|clash|break|loss|ko|throwko
import { readFileSync } from 'node:fs'
const repo = new URL('../../../web/gen/fight2.wasm', import.meta.url), sim = (await WebAssembly.instantiate(readFileSync(repo))).instance.exports
const NAMES = ['volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx'], want = process.argv[2] || 'perfect', p1 = NAMES.indexOf(process.argv[3] || 'volt'), p2 = NAMES.indexOf(process.argv[4] || 'ronin')
const g = () => new Float32Array(sim.memory.buffer, sim.state(), 87), START = 111
const startup = { 5: 5, 6: 12, 8: 5, 9: 13, 10: 13, 15: 9, 26: 11, 27: 17, 28: 12, 29: 14 }
let rng = 1; const rand = () => ((rng = (Math.imul(rng, 1103515245) + 12345) >>> 0) >>> 16) / 65536
for (let seed = 1; seed < 4000; seed++) {
  const difficulty = 3; sim.reset(p1, p2, difficulty - 1, seed); rng = seed * 7919; const script = []; let held = 0, last = 0, plan = 0, until = 0
  for (let k = 0; k < 5400; k++) {
    const s = g(), me = 8, foe = 27, d = Math.abs(s[me] - s[foe]), act = s[foe + 4], fr = s[foe + 5]; let key = 0
    if (want === 'perfect' || want === 'block') { const at = startup[act]; key = at && d < 2.2 && fr >= at - (want === 'block' ? 9 : 3) && fr < at + 6 ? 128 | (act === 9 ? 8 : 0) : d > 1.4 && !at ? 2 : 0 }
    else { if (k >= until) { const r = rand(); until = k + 4 + Math.floor(rand() * 10); plan = d > 1.6 ? 2 : want === 'throwko' ? (r < .6 ? 64 : r < .8 ? 16 : 32) : r < .25 ? 16 : r < .5 ? 32 : r < .6 ? 24 : r < .7 ? 26 : r < .8 ? 64 : r < .9 ? 128 : 40 } key = plan; if (until - k < 3) key &= 3 }
    if (key !== held) { script.push(`${START + k}:${key}`); held = key }
    const w0 = [...s.slice(55, 75)]; const ev = s[3], res = s[2]; sim.step(key, -1); const n = g(); let hit = false
    if (n[3] !== ev) { if (want === 'perfect') hit = n[6] === 1 && n[46] === 1; if (want === 'block') hit = n[6] === 1 && n[46] !== 1 && n[7] === 1 && [6, 27, 29].includes(n[27 + 4]); if (want === 'clash') hit = n[46] === 6; if (want === 'break') hit = n[46] === 4 }
    const lost = [n[55] >= 28 && w0[0] < 28, n[56] >= 28 && w0[1] < 28, n[69] >= 32 && w0[14] < 32, n[70] >= 32 && w0[15] < 32, n[58] >= 28 && w0[3] < 28, n[59] >= 28 && w0[4] < 28, n[72] >= 32 && w0[17] < 32, n[73] >= 32 && w0[18] < 32]
    if (want === 'loss') hit = lost.some(Boolean); if (want === 'ko') hit = n[2] && !res && n[0] && n[6] !== 7; if (want === 'throwko') hit = n[2] && !res && n[0] && n[6] === 7
    if (hit) { console.log(`${NAMES[p1]}/${NAMES[p2]}/testbay difficulty=${difficulty} seed=${seed} input=${script.join(',')} from=${START + k + 1}`); process.exit(0) }
    if (n[2]) break
  }
}
console.log('nothing found'); process.exit(1)
