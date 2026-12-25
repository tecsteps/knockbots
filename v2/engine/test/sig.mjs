// Pictures of the signature moves, every case of rules/CONTRACT.md at the ticks one asks for.
//   node test/sig.mjs OUTDIR CASE[,CASE...] TICKS [--run left|right|left-wall|right-wall] [--arena testbay] [--other ROBOT] [--size 1280x720] [--columns 5] [--full]
//   node test/sig.mjs --list                      all cases
//   node test/sig.mjs --camera [CASE,...]         how far the camera moves sideways in a tick, for all four runs. Fails when the point it looks at, or the camera
//                                                 later than five ticks after a contact, is faster than LIMIT, or the kick of a contact is stronger than in the game before the signature moves
// CASE: a name, a robot ("viper"), or "all". TICKS: 0-40 or 0-60/3 or 8,16,19. Writes OUTDIR/<case>.<run>.png, one sheet; --full keeps the single pictures too.
// By hand: node tools/serve.mjs 4730, then /fight/viper/frost/testbay?case=viper-through&run=left-wall&shot=20 (without shot it plays in real time)
import { mkdirSync, readFileSync, rmSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { open, visit } from './lib.mjs'
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d }, all = JSON.parse(readFileSync(new URL('../web/gen/cases.json', import.meta.url)))
const pick = (s) => s === 'all' ? Object.keys(all) : s.split(',').flatMap((n) => { const l = Object.keys(all).filter((c) => c === n || all[c].robot === n); if (!l.length) throw Error('no case ' + n); return l })
if (process.argv.includes('--list')) { for (const [k, c] of Object.entries(all)) console.log(k.padEnd(16), `${c.robot} against ${c.other}, ${c.d} m apart: ${c.name}`); process.exit() }
const camera = process.argv.includes('--camera'), [width, height] = arg('size', camera ? '640x360' : '1280x720').split('x').map(Number), arena = arg('arena', 'testbay')
const LIMIT = .182                                                                 // the fastest sideways step before the signature moves had a decision, metres a tick
const KICK = .232                                                                  // the same for the camera itself in the first ticks of a contact (Circuit Breaker, version of 2026-12-24)
const names = camera ? pick(process.argv[3] && !process.argv[3].startsWith('--') ? process.argv[3] : 'viper-through,echo-over') : pick(process.argv[3]), s = await open(); let bad = 0
const url = (c, run) => `${s.server.url}/fight/${all[c].robot}/${all[c].other}/${arena}?case=${c}&run=${run}&shot=0&hud=0${arg('other') ? '&other=' + arg('other') : ''}`
if (camera) {
  for (const c of names) for (const run of ['left', 'right', 'left-wall', 'right-wall']) {
    const { page, errors, context } = await visit(s.browser, url(c, run), { width, height })
    const r = await page.evaluate(async () => { const at = []; for (let t = 1; t <= 90; t++) { kb.m._kb_advance(1, 0); kb.m._kb_draw(1 / 30); const a = kb.audio().camera; at.push([a.eye[0], a.target[0], kb.m._kb_clock(2)]) } return at })
    let eye = 0, look = 0, when = 0, kick = 0; for (let i = 1; i < r.length; i++) { const e = Math.abs(r[i][0] - r[i - 1][0]), l = Math.abs(r[i][1] - r[i - 1][1]); if (r[i][2] <= 5) kick = Math.max(kick, e); else if (e > eye) eye = e, when = i; look = Math.max(look, l) }
    const ok = Math.max(eye, look) <= LIMIT && kick <= KICK && !errors.length; if (!ok) bad++; console.log(ok ? 'ok   ' : 'FAIL ', c.padEnd(16), run.padEnd(11), `eye ${eye.toFixed(3)} m a tick (tick ${when}), target ${look.toFixed(3)}, in a contact ${kick.toFixed(3)}`, errors[0] || ''); await context.close()
  }
} else {
  const dir = process.argv[2], ticks = process.argv[4].split(',').flatMap((p) => { const [r, step = 1] = p.split('/'), [a, b = a] = r.split('-').map(Number), l = []; for (let t = a; t <= b; t += +step) l.push(t); return l }), run = arg('run', 'left'), columns = +arg('columns', 5)
  mkdirSync(dir, { recursive: true })
  for (const c of names) {
    const { page, errors, context } = await visit(s.browser, url(c, run), { width, height }), one = join(dir, `${c}.${run}`); mkdirSync(one, { recursive: true })
    await page.addStyleTag({ content: '#panel,#hud,#call,#note{display:none!important}#tick{position:fixed;left:12px;top:8px;font:600 26px system-ui;color:#fff;text-shadow:0 0 6px #000}' }); await page.evaluate(() => document.body.append(Object.assign(document.createElement('div'), { id: 'tick' })))
    for (const [i, t] of ticks.entries()) { await page.evaluate(async (t) => { await kb.goto(t); document.getElementById('tick').textContent = t }, t); await page.screenshot({ path: join(one, String(i).padStart(3, '0') + '.png') }) }
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', join(one, '%03d.png'), '-vf', `scale=640:-2,tile=${columns}x${Math.ceil(ticks.length / columns)}:padding=4`, '-frames:v', '1', '-update', '1', one + '.png'])
    if (!process.argv.includes('--full')) rmSync(one, { recursive: true }); if (errors.length) bad++; console.log(errors.length ? 'FAIL ' : 'ok   ', one + '.png', [...new Set(errors)].join('\n')); await context.close()
  }
}
await s.close(); process.exit(bad ? 1 : 0)
