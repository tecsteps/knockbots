#!/usr/bin/env node
// Lets each robot move alone (scene.js) and writes a wav each: node render.mjs OUTDIR [robot ...]   DIST=folder of the packs (default mix/dist)   STEREO is what the speakers get, fader of the effects open
import { createRequire } from 'node:module'
import { createServer } from 'node:http'
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
const pw = (await import('../../../tools/playwright.mjs')).default, me = fileURLToPath(new URL('.', import.meta.url)), dist = process.env.DIST ?? join(me, '../../mix/dist')
const [out, ...only] = process.argv.slice(2), ROBOTS = only.length ? only : ['volt', 'brass', 'viper', 'halo', 'titan', 'echo', 'ronin', 'frost', 'anubis', 'onyx']; mkdirSync(out, { recursive: true })
const srv = createServer((q, r) => { try { const u = q.url.split('?')[0], f = u.startsWith('/run/') ? join(me, '../../runtime', u.slice(5)) : u.startsWith('/pack/') ? join(dist, u.slice(6)) : u === '/scene.js' ? join(me, 'scene.js') : null; r.setHeader('content-type', !f ? 'text/html' : f.endsWith('.js') ? 'text/javascript' : 'application/octet-stream'); r.end(f ? readFileSync(f) : '<title>x</title>') } catch { r.statusCode = 404; r.end() } }).listen(0, '127.0.0.1'); await new Promise((y) => srv.once('listening', y))
const b = await pw.chromium.launch({ channel: 'chrome', args: ['--mute-audio'] }), p = await b.newPage(); p.on('pageerror', (e) => console.log('ERROR', e.message)); await p.goto(`http://127.0.0.1:${srv.address().port}/`)
for (const robot of ROBOTS) {
  const r = await p.evaluate(async (robot) => {
    const { Moves } = await import('/run/moves.js'), { scene, LENGTH } = await import('/scene.js'), ctx = new OfflineAudioContext(2, 48000 * (LENGTH + 0.8), 48000), m = new Moves({ ctx, out: ctx.destination, robot, base: '/pack/', seed: 11 }), log = []; m.log = (e) => log.push(e); await m.load()
    let last = 0; const step = 1 / 60, run = (t) => ctx.suspend(t).then(() => { const { speed, feet } = scene(t); m.feel({ turned: speed.map((w) => w * (t - last)), feet }, t - last); last = t; if (t + step < LENGTH) run(t + step); ctx.resume() }); run(step)
    const a = await ctx.startRendering(), l = a.getChannelData(0), q = a.getChannelData(1), o = new Int16Array(l.length * 2); for (let i = 0; i < l.length; i++) { o[2 * i] = Math.max(-1, Math.min(1, l[i])) * 32767; o[2 * i + 1] = Math.max(-1, Math.min(1, q[i])) * 32767 } let s = ''; const u = new Uint8Array(o.buffer); for (let k = 0; k < u.length; k += 32768) s += String.fromCharCode(...u.subarray(k, k + 32768)); return { pcm: btoa(s), log, late: m.voices.stats }
  }, robot)
  const d = Buffer.from(r.pcm, 'base64'), h = Buffer.alloc(44); h.write('RIFF'); h.writeUInt32LE(36 + d.length, 4); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20); h.writeUInt16LE(2, 22); h.writeUInt32LE(48000, 24); h.writeUInt32LE(192000, 28); h.writeUInt16LE(4, 32); h.writeUInt16LE(16, 34); h.write('data', 36); h.writeUInt32LE(d.length, 40); writeFileSync(join(out, robot + '.wav'), Buffer.concat([h, d])); writeFileSync(join(out, robot + '.json'), JSON.stringify(r.log)); console.log(robot, JSON.stringify(r.late), Object.entries(r.log.filter((e) => e.type === 'event').reduce((o, e) => ({ ...o, [e.event]: (o[e.event] ?? 0) + 1 }), {})).join(' '))
}
await b.close(); srv.close(); process.exit(0)
