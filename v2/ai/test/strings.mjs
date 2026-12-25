// Two or three buttons in a fixed order, then behind the low guard, and again. The robots have to win at least as often as
// today's cpu(). Then people who do nothing: a fight with them must end before the bell. node test/strings.mjs [fights]
import { Opponent } from '../opponent.js'
import { Player } from './players.mjs'
import { engine, NAMES, LEVELS } from './lib.mjs'
const D = 8, P = 16, K = 32, G = 64, Q = 128, J = 4, l = D | P, s = D | K, E = engine(), { w, g, n } = E
const string = (keys, pause = 18, see = 12, slop = 5) => class extends Player { constructor(seed) { super(seed, see); this.wait = 0 }
  play() { if (this.d > 1.4) return this.f; if (this.me.dur) return 0; if (this.wait-- > 0) return D | Q; this.wait = pause * (1 + this.r() * .6) | 0; keys.forEach((k, i) => this.q.push([k, 1], [k & D, i < keys.length - 1 ? 6 + this.r() * slop | 0 : 1])); return 0 } }
export const STRINGS = { 'low, low, sweep': string([l, l, s], 12, 9, 2), 'low, low, sweep, sloppy': string([l, l, s]), 'jab, sweep': string([P, s]), 'low, sweep': string([l, s]), 'jab, jab, sweep': string([P, P, s]) }
const idle = f => class extends Player { play() { return f(this) } }
export const IDLE = { 'hops on the spot': idle(p => p.t % 2 ? J : 0), 'walks back and guards': idle(p => p.foe.act > 4 && p.foe.act < 11 || p.foe.act > 14 ? Q : p.b), 'low guard': idle(() => Q | D), 'high guard': idle(() => Q) }
export function versus(c, level, Who, N, cpu, off = 0) { let won = 0, t = 0, bell = 0; for (let i = 0; i < N; i++) { w.reset((i * 3 + c) % 10, c, level, i * 29 + c + off); const p = new Who(i * 7 + c + off), o = cpu ? null : new Opponent(w, { level, seed: i * 29 + c + off }); while (!g[2]) { const k = p.keys(g, n); o ? o.step(k) : w.step(k, -1); t++ } won += g[2] === 2; bell += !g[0] } return { win: 100 * won / N, sec: t / N / 30, bell } }
if (process.argv[1]?.endsWith('strings.mjs')) { const N = +process.argv[2] || 20
  for (const level of [0, 1, 2]) for (const [list, key] of [[STRINGS, 'win'], [IDLE, 'sec']]) for (const k in list) { const a = NAMES.map((_, c) => versus(c, level, list[k], N)), b = NAMES.map((_, c) => versus(c, level, list[k], N >> 1, true)), m = x => (x.reduce((q, y) => q + y[key], 0) / 10).toFixed(0)
    console.log(LEVELS[level], k.padEnd(24), key === 'win' ? 'robots win %' : 'seconds', m(a), `(cpu() ${m(b)})`, a.map((x, i) => NAMES[i] + ' ' + x[key].toFixed(0)).join(', '), key === 'sec' ? '| to the bell ' + a.reduce((q, x) => q + x.bell, 0) : '') } }
