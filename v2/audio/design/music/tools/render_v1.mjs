#!/usr/bin/env node
// Renders v1's music (../../../../../audio.js, unchanged) offline as a comparison. usage: render_v1.mjs OUT_DIR [seconds]
import { readFileSync, writeFileSync } from 'node:fs'
import { execSync } from 'node:child_process'
import { createRequire } from 'node:module'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
const { chromium } = createRequire(import.meta.url)(process.env.KB_PLAYWRIGHT || join(execSync('npm root -g').toString().trim(), 'playwright'))
const out = process.argv[2], sec = +(process.argv[3] || 40), src = readFileSync(join(dirname(fileURLToPath(import.meta.url)), '../../../../../audio.js'), 'utf8').replace(/^export /gm, '')
const b = await chromium.launch({ channel: 'chrome', args: ['--mute-audio'] }), p = await b.newPage(); await p.goto('about:blank'); await p.addScriptTag({ content: src + ';window.V1=ArcadeAudio' })
for (const [i, n] of ['neon_heights', 'sunset_shrine', 'ironworks', 'earthrise', 'lost_circuit', 'menu'].entries()) {
  const wav = await p.evaluate(async ([i, sec]) => {
    const ctx = new OfflineAudioContext(2, sec * 48000, 48000), a = new V1(ctx), step = () => a.schedule(i, false)
    step(); for (let t = 0.09; t < sec; t += 0.09) ctx.suspend(t).then(() => { step(); ctx.resume() })
    const r = await ctx.startRendering(), L = r.getChannelData(0), R = r.getChannelData(1), v = new Int16Array(L.length * 2); for (let k = 0; k < L.length; k++) { v[2 * k] = Math.max(-1, Math.min(1, L[k])) * 32767; v[2 * k + 1] = Math.max(-1, Math.min(1, R[k])) * 32767 }
    const u = new Uint8Array(v.buffer); let s = ''; for (let k = 0; k < u.length; k += 32768) s += String.fromCharCode(...u.subarray(k, k + 32768)); return btoa(s)
  }, [i, sec])
  const d = Buffer.from(wav, 'base64'), h = Buffer.alloc(44); h.write('RIFF', 0); h.writeUInt32LE(36 + d.length, 4); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20); h.writeUInt16LE(2, 22); h.writeUInt32LE(48000, 24); h.writeUInt32LE(192000, 28); h.writeUInt16LE(4, 32); h.writeUInt16LE(16, 34); h.write('data', 36); h.writeUInt32LE(d.length, 40); writeFileSync(join(out, `v1_${n}.wav`), Buffer.concat([h, d])); console.log(n)
}
await b.close()
