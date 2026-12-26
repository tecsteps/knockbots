// Every strike of the big one against Dent in every state he can be in, without a browser: nothing of the big one may go through him without a hit.
//   node v2/ui/tool/strikecheck.mjs [seed 1] [strike,strike] [state,state]      -v: every miss and every fault
import { practice, metal, inside, bot } from './bare.mjs'
const { LIST } = await import('../app/dojo/list.js')
const A = process.argv.slice(2).filter(a => a !== '-v'), V = process.argv.includes('-v'), SEED = +(A[0] || 1), pick = (s, l) => s && s !== 'all' ? s.split(',') : l
const heard = [], missed = [], room = await practice(SEED, (n, d) => heard.push([n, d.move || d.part || '']), { onMiss: (id, why) => missed.push([id, why]) }), T = room.toy, P = metal(bot), v = new (Object.getPrototypeOf(P[0][2]).constructor)(), DEEP = .045
const step = n => { for (let i = 0; i < n; i++) room.tick(1 / 60) }, until = (f, max = 300) => { for (let i = 0; i < max; i++) { if (f()) return true; step(1) } return false }
// a state, and the moment in it at which the key is pressed
const again = (go, f, n) => { for (let i = 0; i < 5; i++) { go(); if (until(f, n)) return true; until(() => T.state === 'up', 400) } return false }
const legless = () => { T.lose('leg_L', 1, 1); T.lose('leg_R', -1, 1) }
const STATES = {
  stands: () => step(5), sits: () => { T.do('sit'); return until(() => T.act?.n === 'sit' && T.act.t > 1) }, 'no head': () => { T.lose('head', 1, 2); step(20) }, 'one leg': () => { T.lose('leg_L', 1, 2); step(20) },
  'no legs': () => { legless(); step(25) }, mends: () => { T.collapse(1); return until(() => T.state === 'up', 400) && (step(35), true) }, heap: () => { T.collapse(1); step(30) },
  lies: () => { T.launch([.3, 1.2, 0], [0, 0, -4]); return until(() => T.state === 'down') }, rises: () => { T.launch([.3, 1.2, 0], [0, 0, 4]); return until(() => T.state === 'rise') && (step(8), true) },
  flies: () => { T.launch([.4, 4.2, 0], [0, 0, -3]); step(16) }, falls: () => { T.launch([.4, 3.6, 0], [0, 0, 3]); step(34) }, letters: () => again(() => { T.toLetters(.4, 1.2); if (T.wall) T.wall.pin = 1 }, () => T.pin, 90), enters: () => { T.drop(T.x, 1.2); step(14) }, sleeps: () => again(() => T.do('sleep'), () => T.asleep && T.state === 'down', 420) }
const names = LIST.filter(m => m.group !== 'Defence' && m.id !== 'full-coil').map(m => m.id), AWAY = [.95, 1.25, 1.55, 1.9], WAIT = [0, 12]
const table = {}; let trials = 0, through = 0, far = 0, ticks = 0, open = 0, worst = []
step(300) // he has walked on
for (const id of pick(A[1], names)) for (const st of pick(A[2], Object.keys(STATES))) for (const away of AWAY) for (const wait of WAIT) {
  const m = LIST.find(x => x.id === id); room.clear(); room.demo = null; room.kept = null; until(() => !room.now[0].act && !room.now[0].y && !room.g[1] && !room.grip && room.pl[1][4] !== 12, 200); T.pin = null; T.carry = null; T.reset(); const a = room.pl[0], b = room.pl[1]; a[0] = -.6; a[2] = 1; T.x = T.tx = b[0] = a[0] + 1.3; T.face1 = -1; T.reset(); step(12)
  if (STATES[st]() === false) { console.log('state not reached', st); continue } { const d = a[0] + away - T.core().p[0]; for (const q of T.W.bodies) q.p[0] += d; T.x += d; T.tx = T.x; b[0] += d; for (const s of 'LR') { const f = T.feet[s]; f.x += d; f.from = [f.from[0] + d, f.from[1]]; f.to = [f.to[0] + d, f.to[1]] } if (T.pin) T.pin.p[0] += d } step(1 + wait); room.done.clear(); heard.length = missed.length = 0; trials++
  const f = 2, codes = s => s.reduce((k, c) => k | ({ F: 2, B: 1, U: 4, D: 8, J: 16, K: 32, G: 64, S: 128, I: 256 })[c], 0); let n = 0, deep = 0, what = '', began = false, hit = -1, gap = 9, clear = false /* the state is set up where the two may overlap: until he has been free of him once, only a strike counts */
  for (let i = 0; i < 150; i++) { if (i % 2 === 0) { const s = m.script.find(x => n >= x[0] && n < x[1]), k = s ? codes(s[2]) : 0; if (k & ~room.keys) room.press(k & ~room.keys); if (room.keys & ~k) room.release(room.keys & ~k); n++ } step(1)
    const act = room.now[0].act; if (heard.some(h => h[0] === 'move')) began = true; if (hit < 0 && heard.some(h => /^(hit|grab|brush)$/.test(h[0]))) { hit = i; break } if (began && act < 5) break
    if (act < 5 && !room.now[0].y) continue; const c = T.b.chest.p; let now = 0, at = ''; for (const [name, bone, p] of P) { v.copy(p).applyMatrix4(bone.matrixWorld); if (Math.abs(v.x - c[0]) > .8 || Math.abs(v.y - c[1]) > .8) continue; const [d, part] = inside(T, [v.x, v.y, v.z]); if (d > now) { now = d; at = `${name} in ${part}, action ${act} frame ${room.now[0].frame}, ${T.state}` } } if (now <= DEEP) clear = true; if ((clear || act >= 5) && now > deep) { deep = now; what = at } }
  const bad = hit < 0 && deep > DEEP, done = room.done.has(id), t = table[id] ??= {}, r = t[st] ??= { n: 0, hit: 0, bad: 0, deep: 0 }; r.n++; r.hit += hit >= 0; if (hit < 0 && began) { far++; if (done) ticks++; if (!missed.length) open++ } if (bad) { through++; r.bad++; r.deep = Math.max(r.deep, deep); worst.push([deep, id, st, away, wait, what]) } if (V && bad) console.log('THROUGH', id, st, away, wait, (deep * 1000 | 0) + ' mm', what) }
const S = pick(A[2], Object.keys(STATES)); console.log('hits of tries, and in brackets how often he went through him\n' + ''.padEnd(12) + S.map(s => s.padStart(10)).join('')); for (const id in table) console.log(id.padEnd(12) + S.map(s => { const r = table[id][s]; return (r ? `${r.hit}/${r.n}${r.bad ? `(${r.bad})` : ''}` : '-').padStart(10) }).join(''))
worst.sort((a, b) => b[0] - a[0]); let failed = 0; const ok = (n, c, x) => { if (!c) failed++; console.log(c ? 'ok  ' : 'FAIL', n, x) }
ok('nothing goes through him without a hit', !through, `${through} of ${trials} tries${worst[0] ? ', deepest ' + (worst[0][0] * 1000 | 0) + ' mm: ' + worst[0].slice(1).join(' ') : ''}`); ok('a miss gets no tick', !ticks, `${ticks} of ${far} misses`); ok('every miss is explained', !open, `${open} of ${far} without a word`)
process.exit(failed ? 1 : 0)
