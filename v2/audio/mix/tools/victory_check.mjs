#!/usr/bin/env node
// Is every beat of a victory move heard, and on its picture? Wins a real fight per move in a (muted) browser. Also records what is heard, if asked.
//   URL=http://127.0.0.1:4712 [OUT=folder for wavs] node victory_check.mjs volt [brass:whistle,valves ...]        ARENA=neon_heights LOSER=ronin
// Volt always takes his chance to speak here; his line must start after the last beat, whoever has won.
import { createRequire } from 'node:module'
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
const pw = (await import('../../../tools/playwright.mjs')).default, url = process.env.URL, out = process.env.OUT, arena = process.env.ARENA ?? 'neon_heights'; if (!url) throw Error('URL=<running copy>')
const b = await pw.chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=metal', '--enable-unsafe-webgpu', '--mute-audio'] }), p = await b.newPage({ viewport: { width: 960, height: 540 } }); let bad = 0; p.on('pageerror', (e) => { bad++; console.log('BAD  page error', e.message) }); if (out) mkdirSync(out, { recursive: true })
await p.route('**/packs/victory-*.kba', (r) => { got.push(r.request().url().split('/').pop()); r.continue() }); const got = []
for (const a of process.argv.slice(2)) {
  const [robot, list] = a.split(':'); let moves = list?.split(',')
  if (!moves) { const t = await (await fetch(`${url}/assets/fighters/clips/victory.txt`)).text().catch(() => ''); const at = t.split(/^robot /m).find((x) => x.startsWith(robot + '\n')); moves = [...(at ?? '').matchAll(/^move (\w+)/gm)].map((m) => m[1]) }
  if (!moves.length) { bad++; console.log('BAD  no moves for', robot) }
  for (const move of moves) {
    await p.goto(`${url}/fight/${robot}/${process.env.LOSER ?? 'ronin'}/${arena}?level=training&seed=5&lights=soft&victory=${move}`); await p.waitForFunction('window.kb&&kb.ready', null, { timeout: 60e3 }); await p.keyboard.press('ArrowRight'); await p.waitForFunction("kb.fight.sound.done&&kb.fight.sound.audio.ctx?.state==='running'&&kb.fight.phase==='fight'&&kb.fight.delay<0", null, { timeout: 60e3 })
    await p.evaluate(async (rec) => {
      const A = kb.fight.sound.audio; window.BT = []; window.VO = []; const V = kb.fight.voice; if (V?.corner) V.corner.random = () => 0
      addEventListener('kb-victory', (e) => { const d = e.detail; BT.push({ at: d.at, beat: d.beat, k: d.strength, p: performance.now(), t: A.ctx.currentTime, seconds: d.seconds, move: d.move }) })
      kb.fight.sound.log = (e) => { if (e.type === 'victory' || e.type === 'missing' || (e.type === 'voice' && e.event.startsWith('victory.'))) VO.push({ ...e, now: A.ctx.currentTime }) }
      if (rec) { const src = `registerProcessor('tape',class extends AudioWorkletProcessor{process(i){if(i[0][0])this.port.postMessage([i[0][0].slice(),(i[0][1]??i[0][0]).slice()]);return true}})`; await A.ctx.audioWorklet.addModule(URL.createObjectURL(new Blob([src], { type: 'text/javascript' }))); const n = new AudioWorkletNode(A.ctx, 'tape', { numberOfInputs: 1, channelCount: 2, channelCountMode: 'explicit' }); window.TAPE = []; n.port.onmessage = (e) => { TAPE.push(e.data) }; A.mixer.out.connect(n); const z = A.ctx.createGain(); z.gain.value = 0; n.connect(z); z.connect(A.ctx.destination) } }, !!out)
    await p.waitForFunction(`kb.fight.sound.audio.bank.packs.has('victory-${robot}')`, null, { timeout: 20e3 }).catch(() => {}); await p.waitForTimeout(700)
    for (let i = 0; i < 40 && await p.evaluate(() => kb.fight.phase === 'fight'); i++) { await p.evaluate(() => { kb.fight.p[1][3] = 1; kb.fight.p[0][3] = 150; kb.fight.p[0][0] = -0.6; kb.fight.p[1][0] = 0.6 }); await p.keyboard.press('j', { delay: 60 }); await p.waitForTimeout(250) }
    await p.waitForFunction(() => window.BT.length, null, { timeout: 15e3 }).catch(() => {}); const seconds = await p.evaluate(() => BT[0]?.seconds ?? 0); await p.waitForTimeout(seconds * 1000 + 1600)
    const r = await p.evaluate(() => { const f = [0, 1].map((c) => { const n = (window.TAPE ?? []).reduce((s, x) => s + x[c].length, 0); return n }); return { BT, VO, stats: kb.fight.sound.audio.stats(), n: f[0], rate: kb.fight.sound.audio.ctx.sampleRate, end: kb.fight.sound.audio.ctx.currentTime, says: (kb.fight.voice?.log ?? []).filter((x) => /Won|Lost/.test(x.group)) } })
    const start = r.BT.find((x) => x.at === 'start'), beats = r.BT.filter((x) => x.at === 'beat'), voices = r.VO.filter((x) => x.type === 'voice'), off = [], dumb = []
    for (const e of beats) { const v = voices.filter((x) => x.event === 'victory.' + e.beat && x.t > e.t - 0.03 && x.t < e.t + 0.12); if (v.length) off.push(1000 * (Math.min(...v.map((x) => x.t)) - e.t)); else dumb.push(e.beat) }
    const timed = [...new Set(voices.filter((x) => x.event === 'victory.' + move && start && !beats.some((e) => e.beat === move && x.t > e.t - 0.03 && x.t < e.t + 0.12)).map((x) => (x.t - start.t).toFixed(2)))]          // sounds without a beat of their own
    const miss = r.VO.filter((x) => x.type === 'missing').length, late = Math.max(0, ...off) > 50; if (miss || late || start?.move !== move) bad++; const say = r.says.at(-1), gap = say && beats.length && Math.round(say.at - beats.at(-1).p); if (gap < 0) bad++
    console.log(`${miss || late || start?.move !== move ? 'BAD' : 'ok '} ${robot} ${move.padEnd(12)} ${beats.length} beats, sound after picture ${Math.min(...off).toFixed(0)} to ${Math.max(...off).toFixed(0)} ms, missing ${miss}, refused ${r.stats.refused}, stolen ${r.stats.stolen}${timed.length ? ` | from the start of the move: ${timed.join(' ')} s` : ''}${dumb.length ? ' | without a sound: ' + dumb.join(' ') : ''}${say ? ` | ${say.id} ${gap} ms after the last beat${gap < 0 ? ' BAD' : ''}` : ''}`)
    if (out && start) {
      const n = r.n, bytes = Buffer.alloc(44 + n * 4), pcm = await p.evaluate(() => { const n = TAPE.reduce((s, x) => s + x[0].length, 0), o = new Int16Array(n * 2); let i = 0; for (const [l, q] of TAPE) for (let k = 0; k < l.length; k++) { o[i++] = Math.max(-1, Math.min(1, l[k])) * 32767; o[i++] = Math.max(-1, Math.min(1, q[k])) * 32767 } let s = ''; const u = new Uint8Array(o.buffer); for (let k = 0; k < u.length; k += 32768) s += String.fromCharCode(...u.subarray(k, k + 32768)); return btoa(s) })
      const d = Buffer.from(pcm, 'base64'), rate = r.rate, from = Math.max(0, d.length - Math.round((r.end - start.t + 0.4) * rate) * 4), cut = d.subarray(from - (from % 4)), h = Buffer.alloc(44); h.write('RIFF'); h.writeUInt32LE(36 + cut.length, 4); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20); h.writeUInt16LE(2, 22); h.writeUInt32LE(rate, 24); h.writeUInt32LE(rate * 4, 28); h.writeUInt16LE(4, 32); h.writeUInt16LE(16, 34); h.write('data', 36); h.writeUInt32LE(cut.length, 40); writeFileSync(`${out}/${robot}_${move}.wav`, Buffer.concat([h, cut]))
    }
  }
}
await b.close(); console.log(got.length + ' packs loaded during fights;', bad ? bad + ' BAD' : 'all good'); process.exit(bad ? 1 : 0)
