// contacts.cc saw the falls, this finds the moments: which part comes to rest low, when, how fast.   node contacts.mjs falls.json falls.js [-v]
import { readFileSync, writeFileSync } from 'node:fs'
const all = JSON.parse(readFileSync(process.argv[2])), PART = ['body', 'head', 'hand', 'hand', 'knee', 'knee', 'foot', 'foot', 'arm'], LIM = [.14, .07, .09, .09, .22, .22, .03, .03, .06], W = { body: 1, head: .65, hand: .5, arm: .55, knee: .7, foot: .55 }, G = .0085
const NAMES = { throw: 'thrown', trip: 'tripped', upper: 'launched', ko_jab: 'ko', ko_throw: 'koThrown', ko_trip: 'koTripped', ko_upper: 'koLaunched', ko_lame: 'koSunk' }, out = {}
for (const c of all) { const name = NAMES[c.case]; if (!name) continue; const ko = name.startsWith('ko'); let s
  const fr = []; for (const p of c.p) { if (p.length > 41) s = p.at(-1); fr.push({ t: p[0] + p[1] / 2, act: s[31], f: s[32], y: s[28], vy: s[35], frz: p[2], h: p.slice(4, 13) }) }
  const act = { thrown: 12, tripped: 30 }[name] ?? 13; let live, at
  if (name === 'launched') { let a = -1; for (let i = 1; i < fr.length; i++) if (fr[i].y <= 0 && fr[i - 1].y > .01) a = i; live = fr.slice(a - 10, a + 40); live.forEach((x, i) => { x.u = (i - 10) / 2 }) }
  else { const i0 = fr.findIndex((x) => x.act === act); live = fr.slice(i0 - 8).filter((x, i, l) => !x.frz || i === 8 || (x.act === act && 0)); let last = null, first = Math.max(0, live.findIndex((x) => x.act === act))
    // the picture's own count of the state's frame: the states come slower after a knockout
    live.forEach((x, i) => { x.u = x.act === act ? x.f : -9 }); for (let i = first; i < live.length; i++) if (live[i].act === act) { let n = 0; while (live[i + n] && live[i + n].f === live[i].f && live[i + n].act === act) n++; for (let k = 0; k < n; k++) live[i + k].u += k / n; i += n - 1 } }
  let shift = 0; if (name === 'koTripped' || name === 'koLaunched') { const k = live.find((x) => x.act === 13), i = fr.indexOf(k), y = fr[i - 2]?.y ?? 0; let v = k.vy; if (name === 'koTripped') v = Math.max(v, .061); shift = (v + Math.sqrt(v * v + 2 * G * y)) / G; c.info = [y, v, shift] }
  if (live.findIndex((x) => x.act === act) < 0 && name !== "launched") { console.log("none", name, c.who); continue } const L = []; PART.forEach((n, k) => { for (let i = 8; i < live.length - 6; i++) { if (live[i].u < (name === 'launched' ? .4 : -1)) continue; if (live[i].u === -9) continue
    const h = live[i].h[k]; if (h > 5) continue; const v = Math.max(live[i - 2].h[k] - h, live[i - 3].h[k] - live[i - 1].h[k], live[i - 4].h[k] - live[i - 2].h[k]) * 1000, was = Math.max(...live.slice(Math.max(0, i - 24), i).map((x) => x.h[k]))
    if (h < LIM[k] && was > h + .07 && live[i - 1].h[k] > h + .004 && Math.min(...live.slice(i + 1, i + 5).map((x) => x.h[k])) > h - .012) { L.push({ u: live[i].u - shift, n, v }); i += 7 } } })
  L.sort((a, b) => a.u - b.u); (out[name] ??= {})[c.who] = L; if (process.argv.includes('-v')) console.log(name, c.who, c.info?.map((v) => +v.toFixed(3)) ?? '', L.map((o) => `${o.u.toFixed(1)}:${o.n}(${Math.round(o.v)})`).join(' ')) }
const TRUNK = ['body', 'head'], T = {}
for (const [name, robots] of Object.entries(out)) for (const [who, list] of Object.entries(robots)) {
  const ko = name.startsWith('ko'), limit = { thrown: [25.6, 35.6], tripped: [0, 27.6] }[name], L = []
  for (const o of list) { if (o.v < (ko ? (TRUNK.includes(o.n) ? 14 : o.u > 20 ? 40 : 20) : 20)) continue; if (limit && (o.u < limit[0] || (o.n === 'foot' && o.u > limit[1]))) continue
    if (name === 'tripped' && o.u > 13.6 && o.u < 17.6) continue                      // the slam has it
    if (name === 'launched' && (o.u < 1 || (o.n === 'foot' && o.u > 4) || o.u > 5)) continue
    if (name === 'launched' && o.n === 'foot') continue; if (ko && o.u > 46) continue
    const e = Math.min(1, W[o.n] * (.3 + o.v / 420)), was = L.find((q) => (q.n === o.n || (TRUNK.includes(q.n) && TRUNK.includes(o.n))) && Math.abs(q.u - o.u) < 1.6); if (was) { if (e > was.e) was.e = e, was.n = o.n; continue } L.push({ u: o.u, n: o.n, e }) }
  if (ko) for (const o of L) o.e = Math.min(1, o.e * 1.25)                          // the picture runs slower then, the floor is as hard
  if (ko && name !== 'koThrown') { L.sort((a, b) => a.u - b.u); const from = name === 'ko' ? 20 : -2, main = L.find((o) => TRUNK.includes(o.n) && o.u >= from) ?? L.filter((o) => o.u >= from).sort((a, b) => b.e - a.e)[0]; const m = name === 'koSunk' ? L[0] : main; if (m) m.n = 'fall' }
  if (name === 'launched' && !L.length) L.push({ u: 3, n: 'knee', e: .62 })          // no plate touches, his weight still arrives
  if (name === 'koThrown' && !L.length) L.push({ u: 3, n: 'body', e: .3 })          // a small bounce after the slam (Ronin, 5 cm): too low to count, he still settles
  // what comes together is one sound of the heavier part
  L.sort((a, b) => b.e - a.e); const K = []; for (const o of L) if (!K.some((q) => Math.abs(q.u - o.u) < (q.n === 'fall' || o.n === 'fall' ? 2.1 : 1.1))) K.push(o); else if (o.n === 'fall') { const i = K.findIndex((q) => Math.abs(q.u - o.u) < (q.n === 'fall' || o.n === 'fall' ? 2.1 : 1.1)); K[i] = o }
  K.sort((a, b) => a.u - b.u); (T[name] ??= {})[who] = K.map((o) => [Math.round(o.u - .1), o.n, +o.e.toFixed(2)]) }
for (const [k, v] of Object.entries(T)) for (const [r, l] of Object.entries(v)) console.log(k, r, l.map((o) => o.join(' ')).join(' | '))
let s = `// Which part of a falling robot meets the floor when, and how hard. Made by audio/moves/tools/contacts.sh from the engine's own bodies and clips: do not edit, run it again after a
// change of a fall, a get-up or a robot's shape (engine/DESIGN.md 4j).
//   thrown, tripped: frame of the action.  launched: ticks after his feet are down.  ko, koThrown, koSunk: frame of the knockout.  koTripped, koLaunched: frames after he comes down.
//   per robot, in the order of the roster: frame, part, energy in percent.   F = the whole robot
const PART = { F: 'fall', b: 'body', h: 'head', a: 'arm', n: 'hand', k: 'knee', f: 'foot' }, ROSTER = ['volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx']
const DATA = {\n`
const K = { fall: 'F', body: 'b', head: 'h', arm: 'a', hand: 'n', knee: 'k', foot: 'f' }, ORDER = ['volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx']
for (const [k, v] of Object.entries(T)) s += `  ${k}: '${ORDER.map((r) => (v[r] ?? []).map(([u, n, e]) => u + K[n] + Math.round(e * 100)).join(' ')).join('|')}',\n`
s += `}
export const FALLS = Object.fromEntries(Object.entries(DATA).map(([k, all]) => [k, Object.fromEntries(all.split('|').map((one, i) => [ROSTER[i], [...one.matchAll(/(-?\\d+)(\\w)(\\d+)/g)].map(([, at, p, e]) => [+at, PART[p], e / 100])]))]))\n`; writeFileSync(process.argv[3], s)
