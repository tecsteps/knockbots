// Flash count: plays an arena picture by picture and counts flashes as WCAG 2.3.1 defines them (test/flashcount.mjs, checked by flashcount.test.mjs).
//   node test/flash.mjs [route] [lights=soft|normal|full] [hits=none|fight|storm] [sections=in,groove,...] [sec=30] [json=OUT] [fps=60]   (30, 60 or 120)
//     hits   none: both robots stand still, fight: buttons at random and a strong opponent, storm: four heavy blows a second on top, until the K.O.: nobody hits the one on the floor, and arcs drawn on him every quarter second counted as flashes
//     sec    arenas without a light show have no sections: the introduction, seconds of fight instead, and the win with its cameras (scenes=intro,fight,win)
//     scenes also: storm (10 s), signature (15 s, side 0 uses its signature as often as it may), moves (every victory move of the two robots), show (Overdrive: the whole track). What really ran is printed.
//     K.O.   every victory starts with the real last 1.5 seconds of its fight. The fight before it in this test does not lead there: that cut exists only here,
//            so a victory is counted on its own pictures, and what the cut itself gives is printed below the table (cuts=join counts it in, as before).
//   To separate causes, always the same fight for the same seed:
//     seed=1  cam=still (the camera stops after half a second)  life=still|off (ambient lamps stopped | as baked)  fx=0..1 (flash of the effects)  look=DIR (every picture as JPEG)  limiter=off (soft without the last pass)
// General flash: a pair of opposing changes of relative luminance of at least 10 % where the darker state is below 0.80.
// Red flash: a pair of opposing changes, each of (R-G-B)*320 by more than 20, with a saturated red (R/(R+G+B) >= .8) on one side.
// Area: 25 % of any 10 degree field = 25 % of any window of a third of the picture in width and height (341 x 256 of 1024 x 768), in one piece or many.
// Three counts, all must stay at 3 or less:
//   same moment  a quarter of a window turns the same way within 100 ms, wherever the places are, and turns back before the next one
//   same place   a quarter of a window flashes that often, each place at its own moment of the second: slow swells, moving bodies
//   red          the higher of the two, for saturated red
// Movement counts like light: the rule does not excuse it. Two columns only tell them apart. "light" counts what turns one way as a whole and leaves out
// bodies moving in front of light and shade, which turn places both ways at once; "patch": the mean of a whole quarter window (a lamp moves it, an arm hardly).
import { mkdirSync, writeFileSync } from 'node:fs'
import { open, visit, info } from './lib.mjs'
import { lights, patches, places, together, turns } from './flashcount.mjs'
const rest = process.argv.slice(2), route = rest.find((a) => !a.includes('=')) || 'volt/volt/overdrive', o = Object.fromEntries(rest.filter((a) => a.includes('=')).map((a) => a.split(/=(.*)/s)))
const NAMES = ['in', 'groove', 'build', 'drop', 'peak', 'break', 'build2', 'strip', 'last', 'ko', 'after', 'drop2', 'peak2'], hits = o.hits || 'fight', FPS = +(o.fps || 60), BEAT = 60 / 132, LEAD = 1.5
const s = await open(), reply = await fetch(`${s.server.url}/assets/arenas/${route.split('/')[2]}_music/track.json`), track = reply.ok ? await reply.json() : null
const LIGHTS = o.lights || (track ? 'soft' : 'normal')      // the setting of the game: Lights in fights
const table = await (await fetch(`${s.server.url}/assets/fighters/clips/victory.txt`)).text(), MOVES = {}; { let who; for (const l of table.split('\n')) { const w = l.split(' '); if (w[0] === 'robot') MOVES[who = w[1]] = []; else if (w[0] === 'move') MOVES[who].push(w[1]) } }
const show = () => (o.sections ? o.sections.split(',') : [...track.order, 'last', 'ko', 'after']).map((n) => [n, NAMES.indexOf(n), track.sections[n] * BEAT, hits])
const parts = (o.scenes || (track ? 'show' : 'intro,fight,win')).split(','), list = parts.flatMap((n) => n === 'show' ? show() : n === 'fight' ? Array.from({ length: Math.ceil((o.sec || 30) / 10) }, (_, i) => [`${i * 10} s`, track ? 1 : -1, 10, hits])
  : n === 'moves' ? [...new Set(route.split('/').slice(0, 2))].flatMap((who) => MOVES[who].map((k) => [k, track ? 9 : -1, 9 + LEAD, 'win', k])) : [[n, track ? { intro: 0, win: 9, storm: 4, signature: 3 }[n] : -1, { win: 10 + LEAD, storm: 10, signature: 15 }[n] || 5, { storm: 'storm', signature: 'signature', win: 'win' }[n] || hits]])
const LONG = track ? NAMES.map((n) => track.sections[n]) : []
const { page, errors } = await visit(s.browser, `${s.server.url}/fight/${route}?shot=1&hud=0&difficulty=${hits === 'none' ? 0 : 3}&lights=${LIGHTS}${o.life === 'off' ? '&life=off' : ''}${o.q ? '&' + o.q : ''}`, { width: 768, height: 432 })
if (o.look) mkdirSync(o.look, { recursive: true })
const run = (name, sec, from, to, first, hits, move) => page.evaluate(async ({ name, sec, from, to, first, hits, move, LONG, o, FPS, BEAT, LEAD }) => {
  const m = kb.m, view = document.getElementById('view'), GX = 48, GY = 27, W = GX * 5, H = GY * 5, N = GX * GY, n = to - from, PER = FPS / 30
  const S = window.F ??= (() => { const c = document.createElement('canvas'), e = document.createElement('canvas'); c.width = W; c.height = H; e.width = 384; e.height = 216; let k = Math.imul(+(o.seed || 1), 2654435761) >>> 0; if (o.fx) m._kb_fx_options(+o.fx, 1, 1)
    return { n: 0, x: c.getContext('2d', { willReadFrequently: true }), e, ex: e.getContext('2d'), rnd: () => (k = (Math.imul(k, 1664525) + 1013904223) >>> 0) / 4294967296, lin: Float32Array.from({ length: 256 }, (_, i) => { const v = i / 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4 }) } })()
  const L = new Float32Array(n * N), Q = new Float32Array(n * N), U = new Uint8Array(n * N), look = [], ko = sec === 9 || sec === 10 || hits === 'win'; if (!window.RAN) { window.RAN = []; addEventListener('kb-victory', (e) => { if (e.detail.at === 'start') RAN.push('win:' + e.detail.robot + ':' + e.detail.move) }) } m.victory = move || ''; if (o.limiter === 'off') m._kb_soft(0)
  if (first && (S.n === 0 || name === 'intro')) kb.rematch(sec === 0 || name === 'intro'); if (first && hits === 'win') kb.rematch(false); const down = () => kb.state()[2] && kb.state()[0]
  if (first && hits === 'win') { let k = 0; while (k < 20000 && !down()) { m._kb_advance(1, 0); k++ } if (k >= 20000 || k < LEAD * 30) throw new Error('no K.O. to lead up to: ' + k); kb.rematch(false); for (let i = 0; i < k - LEAD * 30; i++) m._kb_advance(1, 0); if (down()) throw new Error('the fight did not repeat') }      // unseen until somebody falls, then the same fight again up to 1.5 seconds before
  else if (first && sec === 9) for (let i = 0; i < 20000 && !down(); i++) { if (kb.state()[2]) kb.rematch(false); m._kb_advance(1, 0) }
  for (let f = from; f < to; f++, S.n++) {
    if (ko ? 0 : kb.state()[2] || m._kb_clock(1)) kb.rematch(false)      // as in the game: a K.O. always calls its own scene, and only the first scene has the camera flight of the introduction
    if (sec >= 0) { let c = sec, b = f / FPS / BEAT; if (hits === 'win') { b -= LEAD / BEAT; if (b < 0) { c = 8; b += LONG[8] } else if (b >= LONG[9]) { c = 10; b -= LONG[9] } } m._kb_show(c, b % LONG[c]) } if (f % PER === 0) { const go = S.rnd() < 0.3 && hits !== 'win', b = (S.rnd() * 7) | 0; const g = kb.state(), was = [g[12], g[31]], d = g[27] - g[8]; m._kb_advance(1, hits === 'signature' && g[26] <= 0 ? (Math.abs(d) > 1.3 ? (d > 0 ? 2 : 1) : 256) : go && hits !== 'none' ? [16, 32, 18, 34, 64, 256, 2][b] : 0); const z = kb.state(); [z[12], z[31]].forEach((a, i) => { if (a === 16 && was[i] !== 16) RAN.push(`signature:${i}`) }) }
    if (hits === 'storm' && !(kb.state()[2]) && f % (FPS / 4 | 0) === 3) m._kb_test_event(0, f / (FPS / 4 | 0) & 1, f % (4 * (FPS / 4 | 0)) === 3 ? 16 : 2, 1.4, (kb.state()[8] + kb.state()[27]) / 2)      // more than any fight has, between the two robots
    if (o.life !== 'still') m._kb_life_step(1 / FPS)
    m._kb_between(f % PER / PER); m._kb_draw(1 / FPS); S.x.drawImage(view, 0, 0, W, H); const d = S.x.getImageData(0, 0, W, H).data
    if (o.look) { S.ex.drawImage(view, 0, 0, 384, 216); look.push(S.e.toDataURL('image/jpeg', 0.9).slice(23)) }
    if (o.cam === 'still' && S.n === FPS / 2) { const p = m._malloc(36); m._kb_audio(p); const c = [...m.HEAPF32.subarray(p >> 2, (p >> 2) + 7)]; m._kb_camera(1, ...c.slice(0, 6), c[6] * 180 / Math.PI) }
    for (let cy = 0, i = (f - from) * N; cy < GY; cy++) for (let cx = 0; cx < GX; cx++, i++) { let r = 0, g = 0, b = 0; for (let y = 0; y < 5; y++) { let p = ((cy * 5 + y) * W + cx * 5) * 4; for (let x = 0; x < 5; x++, p += 4) { r += S.lin[d[p]]; g += S.lin[d[p + 1]]; b += S.lin[d[p + 2]] } } r /= 25; g /= 25; b /= 25; L[i] = 0.2126 * r + 0.7152 * g + 0.0722 * b; Q[i] = Math.max(0, r - g - b) * 320; U[i] = r > 0.8 * (r + g + b) ? 1 : 0 }
    if (f % 4 === 0) await new Promise((y) => setTimeout(y))
  }
  const text = (u) => new Promise((y) => { const r = new FileReader(); r.onload = () => y(r.result.slice(r.result.indexOf(',') + 1)); r.readAsDataURL(new Blob([u])) })
  return { L: await text(L), Q: await text(Q), U: await text(U), look, ran: RAN.splice(0) }
}, { name, sec, from, to, first, hits, move, LONG, o, FPS, BEAT, LEAD })
const marks = [], film = { L: [], Q: [], U: [] }; let n = 0
for (const [name, sec, seconds, how, move] of list) {
  const ran = []; const count = Math.round(seconds * FPS), from = n
  for (let a = 0; a < count; a += 300) { const r = await run(name, sec, a, Math.min(count, a + 300), a === 0, how, move); ran.push(...r.ran); for (const k in film) film[k].push(Buffer.from(r[k], 'base64')); r.look.forEach((j, i) => writeFileSync(`${o.look}/${String(n + i).padStart(5, '0')}.jpg`, Buffer.from(j, 'base64'))); n += Math.min(300, count - a) }
  marks.push({ name, from, to: n, cut: how === 'win' && o.cuts !== 'join' }); console.log(name, n, 'pictures', ran.join(' '))
}
const seen = await info(page), join = (k, T) => { const b = Buffer.concat(film[k]); return new T(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)) }, L = join('L', Float32Array), { log, red } = turns(L, join('Q', Float32Array), join('U', Uint8Array), n), N = L.length / n
const mean = Array.from({ length: n }, (_, t) => { let v = 0; for (let i = t * N; i < (t + 1) * N; i++) v += L[i]; return +(v / N).toFixed(4) }), at = (r) => +(r.t / FPS).toFixed(2)
const own = (a, from) => { const r = []; for (let i = 0; i < a.length; i += 3) if (a[i] > from) r.push(a[i], a[i + 1], a[i + 2]); return r }, all = [log, red]
const rows = marks.map(({ name, from, to, cut }) => { const m = mean.slice(from, to), [log, red] = cut ? all.map((a) => own(a, from)) : all; return { section: name, moment: together(log, n, FPS, from, to), place: places(log, n, FPS, from, to), red: [together(red, n, FPS, from, to), places(red, n, FPS, from, to)].sort((a, b) => b.flashes - a.flashes)[0], patch: patches(L, n, FPS, from, to), light: lights(log, n, FPS, from, to), first: together(log, n, FPS, from, to, { back: false }).flashes, darkest: Math.min(...m), brightest: Math.max(...m) } })
console.log('\nsection        same moment   same place    red  | light  patch  first form  mean luminance   seconds of the worst'); for (const r of rows) console.log(r.section.padEnd(14), String(r.moment.flashes).padEnd(13), String(r.place.flashes).padEnd(13), String(r.red.flashes).padEnd(4), '|', String(r.light.flashes).padEnd(6), String(r.patch.flashes).padEnd(6), String(r.first).padEnd(11), r.darkest, '-', r.brightest, '  ', at(r.moment), at(r.place))
const joined = marks.filter((m) => m.cut && m.from).map((m) => [m.name, together(log, n, FPS, m.from, m.from + FPS).flashes, places(log, n, FPS, m.from, m.from + FPS).flashes]); if (joined.length) console.log('\nOnly in this test, first second after a cut from another scene (same moment / same place): ' + joined.map((j) => `${j[0]} ${j[1]}/${j[2]}`).join(', '))
const top = (f) => Math.max(...rows.map(f)), A = top((r) => r.moment.flashes), B = top((r) => r.place.flashes), C = top((r) => r.red.flashes), ok = Math.max(A, B, C) <= 3
console.log(`\n${n} pictures, lights=${LIGHTS}, hits=${hits}, ${FPS} pictures a second. Most flashes in any second over a quarter of any 10 degree field: ${A} at the same moment (100 ms), ${B} at the same place at any moment, ${C} red. Limit 3: ${ok ? 'PASS' : 'FAIL'}`)
if (o.json) writeFileSync(o.json, JSON.stringify({ rows, marks, mean, log, red })); errors.push(...(seen?.gpuErrors || [])); for (const e of new Set(errors)) console.log('ERROR ' + e)
await Promise.race([s.close(), new Promise((y) => setTimeout(y, 1e4))]); process.exit(ok && !errors.length ? 0 : 1)
