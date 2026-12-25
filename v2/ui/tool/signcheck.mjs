// node tool/signcheck.mjs   does the answer to every sign of a signature (app/data.js, SIGNS) still work? Tried out in the rules themselves, no browser.
// If the values of the rules change and an answer stops working, this says so: change the text then, not the test.
import fs from 'fs'; import path from 'path'
const A = path.join(import.meta.dirname, '../app/'), load = async f => import('data:text/javascript,' + encodeURIComponent(fs.readFileSync(A + f, 'utf8'))), { SIGNS, FIGHTERS } = await load('data.js'), { WORDS, RULES } = await load('rules.js')
const W = (await WebAssembly.instantiate(fs.readFileSync(path.join(import.meta.dirname, '../../engine/web/gen/fight2.wasm')))).instance.exports, g = new Float32Array(W.memory.buffer, W.state(), WORDS), i = new Int32Array(W.memory.buffer, W.state(), WORDS), a = g.subarray(8, 27), b = g.subarray(27, 46)
const R = 2, U = 4, D = 8, J = 16, K = 32, T = 64, G = 128, S = 256; let bad = 0; const ok = (n, v, x) => { if (!v) bad++; console.log(v ? 'ok  ' : 'BAD ', n, JSON.stringify(x)) }
// left the robot with the signature, right the player. his(t): keys of the signature, mine(t): keys of the answer. Gives health lost by both
const fight = (id, d, his, mine, charge = 0) => { W.reset(FIGHTERS.findIndex(f => f.id === id), 0, -1, 1); for (let n = 0; n < 5; n++) W.step(0, 0); a[0] = -d / 2; b[0] = d / 2; g[77] = charge; for (let t = 0; t < 130; t++) W.step(his(t), mine(t)); return { signature: Math.round(150 - a[3]), player: Math.round(150 - b[3]) } }
const once = t => t === 1 ? S : 0, hold = t => t >= 1 && t < 60 ? S : 0, twice = t => t === 1 || t > 12 && t < 30 && t % 3 === 0 ? S : 0, at = (n, k, l = 3) => t => t >= n && t < n + l ? k : 0, keep = (n, k, to) => t => t >= n && t < to ? k : 0, and = (...f) => t => f.reduce((x, q) => x | q(t), 0)
// [robot, sign, how it is tried, distances, moments, keys of the signature, answer(moment), what has to come out, lights]
const safe = r => !r.player, wins = r => !r.player && r.signature > 0
const TRY = [ // after the guard one small step in: a perfect guard at the far end of the rush leaves him just out of reach
  ['volt', 'Guard, then throw', [1.4, 1.9, 2.4], [6, 8, 10], t => t === 1 || t > 14 && t < 40 && t % 3 === 0 ? S : 0, n => and(keep(n, G, 20), keep(20, 1, 26), at(26, T)), wins, RULES.coil],
  ['ronin', 'Throw or sweep him now', [1.3, 1.6], [14, 17], hold, n => at(n, T), wins], ['ronin', 'Throw or sweep him now', [1.3, 1.6], [14, 17], hold, n => at(n, D | K), wins],
  ['halo', 'Kick now', [1.1, 1.4], [16, 20, 24, 28], once, n => and(keep(4, G, 14), at(n, K)), wins],
  ['titan', 'Jump over the wave', [2.2, 3, 4], [8, 12, 16], once, n => at(n, U), safe], ['titan', 'Guard high', [1, 1.2, 1.4], [8, 12], once, n => keep(n, G, 40), safe],
  ['echo', 'Kick now', [1.1, 1.4], [24, 30, 36, 42], once, n => and(keep(6, G, 20), at(n, K)), wins], ['anubis', 'Guard until it ends', [1.4, 2, 2.6, 3.2], [8, 14, 20], hold, n => keep(n, G, 80), safe],
  ['brass', 'Jump over it, then kick', [1.2, 1.7], [7, 9, 11], once, n => and(at(n, U), at(n + 13, K)), wins, RULES.gauge], ['onyx', 'Guard both, then throw', [1.1, 1.3], [6, 9], twice, n => and(keep(n, G, 38), at(40, T)), wins],
]
for (const [id, text, ds, ns, his, answer, good, lights] of TRY) { const all = ds.flatMap(d => ns.map(n => ({ d, n, ...fight(id, d, his, answer(n), lights) }))), miss = all.filter(r => !good(r)); ok(`${id}: ${text}`, !miss.length && SIGNS[id].some(s => s.answer === text), miss.length ? miss.slice(0, 4) : `${all.length} tries`) }
{ const his = t => t === 1 ? S : t > 12 && t < 40 ? R : 0, slide = fight('viper', 1.4, his, () => 0).player, l = [36, 38, 40].map(n => ({ n, ...fight('viper', 1.4, his, t => t >= n && t % 6 < 3 ? J : 0) })); ok('viper: Jab at once', l.every(r => r.signature > 0 && slide > 0 && r.player === slide) && SIGNS.viper.some(s => s.answer === 'Jab at once'), l) } // the slide itself has hit, nothing more must
{ W.reset(6, 0, -1, 1); const go = (melt, keys) => { W.reset(6, 0, -1, 1); for (let n = 0; n < 5; n++) W.step(0, 0); a[0] = -4; b[0] = 2; g[78] = .6; g[79] = melt; for (let t = 0; t < 40; t++) W.step(0, keys(t)); return 2 - b[0] }, walk = go(0, () => 1), ice = go(100, () => 1), jump = go(100, t => 1 | (t >= 8 && t < 11 ? U : 0)); ok('frost: Jump over it or wait', ice < walk - .2 && jump > ice + .2 && SIGNS.frost.some(s => s.answer === 'Jump over it or wait'), { walk, ice, jump }) }
for (const f of FIGHTERS) ok(`${f.id}: short enough and in full sentences`, f.move.length < 100 && f.move.endsWith('.') && SIGNS[f.id]?.every(s => s.see.length <= 40 && s.answer.length <= 26), f.move.length)
console.log(bad ? bad + ' BAD' : 'all good'); process.exit(bad ? 1 : 0)
