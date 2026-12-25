// Is it worth learning the habits? The same good player with and without the answers from CHARACTERS.md, in whole
// fights: how often they win, and how much more health than the robot they have left. The student sees each tell 12 ticks late (9 on Hard), answers it, and otherwise plays like the good player.
import { Opponent } from '../opponent.js'
import { HABITS } from './habits.mjs'
import { PLAYERS } from './players.mjs'
import { engine, NAMES, LEVELS, pct } from './lib.mjs'
const E = engine(), { g, n } = E
export class Student extends PLAYERS.good {
  watch(name, book) { this.tells ??= []; this.tells.push(name); if (this.tells.length > this.see) { const seen = this.tells.shift(); if (seen && seen !== this.was && book[seen]) { this.recipe = book[seen]; this.a = 0; this.hp = g[11]; this.q = []; this.blocked = false; this.near = undefined; this.foeHp = g[30] } this.was = seen } }
  play() { const { log, see } = this; if (this.recipe) { this.blocked = this.blocked || this.a > 0 && this.me.act === 4 && this.me.dur > 0; const v = log.length > 1 ? log[1] : log[0]; this.foe.vy = v[1] - log[0][1]; this.ahead = Math.abs(this.foe.x + (v[0] - log[0][0]) * see - this.me.x); if (this.a > 60 || g[11] < this.hp || g[30] < this.foeHp - 9) this.recipe = null; else return this.recipe(this, this.a++) } return super.play() }
}
export function students(level, N, who = NAMES.map((_, c) => c)) { return who.map(c => { const book = Object.fromEntries(HABITS.filter(h => h[0] === c).map(h => [h[1], h[4]])), r = [0, 0, 0, 0]
  for (const k of [0, 1]) for (let s = 0; s < N; s++) { E.w.reset((s * 3 + c) % 10, c, level, s + 1); const o = new Opponent(E.w, { level, seed: s * 91 + c }), p = new (k ? Student : PLAYERS.good)(s * 13 + c, level === 2 ? 9 : 12); while (!g[2]) { if (k) p.watch(o.tell?.name, book); o.step(p.keys(g, n)) } r[k] += g[2] === 1; r[k + 2] += (g[11] - g[30]) / 150 } return r.map(x => 100 * x / N) }) }
if (process.argv[1]?.endsWith('student.mjs')) for (const level of [1, 2]) if (process.argv[3]) console.log(LEVELS[level], students(level, +process.argv[2], [+process.argv[3]])); else console.log(LEVELS[level], 'player wins without / with the answers:', students(level, +process.argv[2] || 20).map((r, i) => `${NAMES[i]} ${r[0].toFixed(0)}/${r[1].toFixed(0)} (health lead ${r[2].toFixed(0)}/${r[3].toFixed(0)} %)`).join(', '))
