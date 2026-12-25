#!/usr/bin/env node
// Renders one sound definition at rising energy and prints what can be measured.
//   node audition.mjs --content <packed dir> <sound id> [--energy .25,.5,.8,1.1] [--gap 2] [--param mass=900] [--tag material=ceramic] [--arena ironworks] [--out out]
// Without --arena it is dry. Writes <id>.wav and a spectrogram <id>.png.
import { execFileSync } from 'node:child_process'
import { mkdirSync, readFileSync, rmSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { launch, open, serve } from './browser.mjs'
const here = fileURLToPath(new URL('.', import.meta.url)), o = { params: {}, tags: {} }, a = process.argv.slice(2); let pack, id, out = join(here, 'out')
for (let i = 0; i < a.length; i++) { const v = () => a[++i]; switch (a[i]) { case '--content': pack = resolve(v()); break; case '--energy': o.energies = v().split(',').map(Number); break; case '--gap': o.gap = +v(); break; case '--arena': o.arena = v(); o.dry = false; break; case '--out': out = resolve(v()); break; case '--param': { const [k, n] = v().split('='); o.params[k] = +n; break } case '--tag': { const [k, n] = v().split('='); o.tags[k] = n; break } default: id = a[i] } }
if (!pack || !id) { console.error('usage: audition.mjs --content <packed dir> <sound id>'); process.exit(2) }
mkdirSync(out, { recursive: true }); const server = await serve({ pack, out }), browser = await launch('chrome'), { page, errors } = await open(browser, server.url)
const log = await page.evaluate(([i, p]) => window.audition(i, p, i), [id, o]); await browser.close(); server.close()
const raw = join(out, id + '.f32'), b = readFileSync(raw), x = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), R = 48000, gap = o.gap ?? 2, db = (v) => 10 * Math.log10(v + 1e-12), r = (v, n = 1) => +v.toFixed(n)
execFileSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'f32le', '-ar', R, '-ac', '2', '-i', raw, '-c:a', 'pcm_f32le', join(out, id + '.wav')]); rmSync(raw)
execFileSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-i', join(out, id + '.wav'), '-lavfi', 'aformat=channel_layouts=mono,showspectrumpic=s=1600x700:scale=log:fscale=log:start=30:stop=20000', join(out, id + '.png')])
// Power spectrum of 8192 samples from the onset, plain radix-2.
function spectrum(m) { const N = 8192, re = new Float64Array(N), im = new Float64Array(N); for (let i = 0; i < N; i++) { let j = 0; for (let k = 0, v = i; k < 13; k++, v >>= 1) j = (j << 1) | (v & 1); re[j] = (m[i] || 0) * (0.5 + 0.5 * Math.cos((Math.PI * i) / N)) } for (let s = 2; s <= N; s *= 2) for (let k = 0; k < N; k += s) for (let j = 0; j < s / 2; j++) { const w = (-2 * Math.PI * j) / s, c = Math.cos(w), d = Math.sin(w), q = k + j + s / 2, u = re[q] * c - im[q] * d, v = re[q] * d + im[q] * c; re[q] = re[k + j] - u; im[q] = im[k + j] - v; re[k + j] += u; im[k + j] += v } return Array.from({ length: N / 2 }, (_, i) => re[i] ** 2 + im[i] ** 2) }
const rows = (o.energies ?? [0.25, 0.5, 0.8, 1.1]).map((energy, i) => {
  const from = Math.round((i * gap + 0.05) * R), m = Float32Array.from({ length: Math.round(gap * R) - 2400 }, (_, k) => (x[2 * (from + k)] + x[2 * (from + k) + 1]) / 2); let peak = 0, at = 0; m.forEach((v, k) => { if (Math.abs(v) > peak) { peak = Math.abs(v); at = k } })
  let start = m.findIndex((v) => Math.abs(v) > peak * 0.1); if (start < 0) start = 0; const env = Array.from({ length: Math.floor((m.length - start) / 240) }, (_, k) => { let s = 0; for (let j = 0; j < 240; j++) s += m[start + k * 240 + j] ** 2; return db(s / 240) }), hot = env.indexOf(Math.max(...env)), drop = (n) => { let k = env.length - 1; while (k > hot && env[k] < env[hot] - n) k--; return (k - hot) * 5 }
  let loud = -99; for (let k = 0; k + 10 <= env.length; k++) loud = Math.max(loud, db(env.slice(k, k + 10).reduce((s, v) => s + 10 ** (v / 10), 0) / 10)); const p = spectrum(m.subarray(start)); let e = 0, c = 0, low = 0; p.forEach((v, k) => { const f = (k * R) / 8192; e += v; c += v * f; if (f < 200) low += v })
  return { energy, takes: log.filter((l) => l.type === 'voice' && Math.abs(l.t - i * gap - 0.05) < gap / 2).map((l) => l.clip.split('/').pop()).join(' '), onsetMs: r((start / R) * 1000), attackMs: r(((at - start) / R) * 1000), peakDb: r(2 * db(peak)), rms50Db: r(loud), crestDb: r(2 * db(peak) - loud), decay20Ms: drop(20), decay40Ms: drop(40), centroidHz: Math.round(c / e), below200HzPercent: Math.round((100 * low) / e) }
})
console.table(rows); console.log(join(out, id + '.wav')); if (errors.length) { console.log(errors); process.exitCode = 1 }
