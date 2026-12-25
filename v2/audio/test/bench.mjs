#!/usr/bin/env node
// Renders a scripted fight through the shipped runtime and measures the result.
//   node bench.mjs --content <packed dir> [--fight fights/brawl.json] [--out out] [--fighters a,b] [--arena x]
//                  [--seconds n] [--no-worklet] [--stems] [--spectrogram] [--fps 30] [--neutral]
// --neutral packs the measuring signals of test/content first. Exit code 1 when a limit is broken.
import { execFileSync, spawnSync } from 'node:child_process'
import { mkdirSync, readFileSync, writeFileSync, rmSync, existsSync } from 'node:fs'
import { basename, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { launch, open, serve } from './browser.mjs'
const here = fileURLToPath(new URL('.', import.meta.url)), a = process.argv.slice(2), get = (k, d) => (a.includes('--' + k) ? a[a.indexOf('--' + k) + 1] : d), has = (k) => a.includes('--' + k)
const out = resolve(get('out', join(here, 'out'))); mkdirSync(out, { recursive: true })
let pack = get('content') && resolve(get('content'))
if (has('neutral')) { pack = join(out, 'neutral'); execFileSync('node', [join(here, 'make-clips.mjs'), join(here, 'content'), join(out, 'clips')]); execFileSync('node', [join(here, '../runtime/tools/pack.mjs'), join(here, 'content'), pack, '--clips', join(out, 'clips')]) }
if (!pack || !existsSync(join(pack, 'content.json'))) { console.error('give --content <packed dir> or --neutral'); process.exit(2) }
const fight = JSON.parse(readFileSync(resolve(here, get('fight', 'fights/brawl.json')))), name = basename(get('fight', 'brawl.json'), '.json')
if (get('fighters')) fight.fighters = get('fighters').split(','); if (get('arena')) fight.arena = get('arena')
const base = { worklet: !has('no-worklet'), ...(get('seconds') && { seconds: +get('seconds') }), fps: +get('fps', 60) }

const server = await serve({ pack, out }), browser = await launch('chrome'), { page, errors } = await open(browser, server.url)
const take = async (file, options) => { const r = await page.evaluate(([f, o, n]) => window.bench(f, o, n), [fight, { ...base, ...options }, file]); return { ...r, wav: wav(file) } }
const wav = (file) => { const raw = join(out, file + '.f32'), w = join(out, file + '.wav'); execFileSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'f32le', '-ar', '48000', '-ac', '2', '-i', raw, '-c:a', 'pcm_f32le', w]); const b = readFileSync(raw), x = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); rmSync(raw); return { path: w, x } }
const mix = await take(name), dry = await take(name + '.impacts-dry', { solo: 'impacts', dry: true })
const loops = await take(name + '.loops', { loopsOnly: true, dry: true })
if (has('stems')) for (const bus of ['machines', 'impacts', 'ambience', 'music', 'ui']) await take(`${name}.${bus}`, { solo: bus })
await browser.close(); server.close()

// ---------------------------------------------------------------- measure
const db = (v) => 20 * Math.log10(v + 1e-9), round = (v, n = 1) => +v.toFixed(n)
function loudness(path) { const t = spawnSync('ffmpeg', ['-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-']).stderr.toString(), s = t.slice(t.lastIndexOf('Summary:')), v = (re) => { const m = re.exec(s); return m ? +m[1] : null }; return { lufs: v(/I:\s+(-?[\d.]+)/), range: v(/LRA:\s+(-?[\d.]+)/), truePeak: v(/Peak:\s+(-?[\d.]+)/) } }
const events = mix.log.filter((e) => e.type === 'event'), voices = mix.log.filter((e) => e.type === 'voice')
// Onset of each contact: where the impacts-only render first leaves what was there before.
const contacts = dry.log.filter((e) => e.type === 'event' && e.contact).map((e) => {
  const x = dry.wav.x, at = Math.round(e.picture * 48000), abs = (i) => Math.max(Math.abs(x[2 * i] || 0), Math.abs(x[2 * i + 1] || 0)); let before = 0, after = 0
  for (let i = at - 480; i < at; i++) before = Math.max(before, abs(Math.max(0, i))); for (let i = at; i < at + 2880; i++) after = Math.max(after, abs(i))
  let i = at; const limit = Math.max(before * 1.6, after * 0.1); while (i < at + 2880 && abs(i) < limit) i++
  const mine = dry.log.filter((v) => v.type === 'voice' && v.event === e.event && v.tick === e.tick), scheduled = mine[0]
  return { event: e.event, tick: e.tick, frame: round(e.picture * 60, 2), scheduledMs: scheduled ? round((scheduled.t - e.picture) * 1000, 2) : null, onsetMs: i < at + 2880 && after > before * 1.6 ? round(((i - at) / 48000) * 1000, 2) : null, peakDb: round(db(after)), takes: mine.map((v) => v.clip) }
})
const measured = contacts.map((c) => c.onsetMs).filter((v) => v !== null).sort((p, q) => p - q), silent = contacts.filter((c) => c.scheduledMs === null)
const x = mix.wav.x; let peak = 0, sum = 0; for (const v of x) { peak = Math.max(peak, Math.abs(v)); sum += v * v }
// Clicks in the continuous layers alone: 5 ms windows whose bend is far above their neighbours'.
const clicks = (() => { const y = loops.wav.x, n = Math.floor(y.length / 480), w = new Float64Array(n), found = []; for (let i = 0; i < n; i++) for (let j = Math.max(2, i * 240); j < (i + 1) * 240; j++) w[i] = Math.max(w[i], Math.abs(y[2 * j] - 2 * y[2 * j - 2] + y[2 * j - 4])); for (let i = 12; i < n - 12; i++) { const near = [...w.subarray(i - 10, i - 1), ...w.subarray(i + 2, i + 11)].sort((p, q) => p - q); if (w[i] > 1e-4 && w[i] > 3.5 * near[near.length - 2]) found.push(round(i / 200, 3)) } return found })()
const content = JSON.parse(readFileSync(join(pack, 'content.json'))), target = content.mix.target ?? { lufs: -18, tolerance: 2, truePeak: -1 }, loud = loudness(mix.wav.path), i = mix.info
const count = {}; for (const e of events) count[e.event] = (count[e.event] || 0) + 1
const unheard = Object.keys(count).filter((n) => !voices.some((v) => v.event === n))
const report = {
  fight: { file: name, fighters: fight.fighters, arena: fight.arena, seconds: round(i.seconds, 2), result: i.result },
  loudness: { ...loud, target: target.lufs, samplePeakDb: round(db(peak)), crestDb: round(db(peak) - 10 * Math.log10(sum / x.length)), masterGainForTarget: round((content.mix.master?.gain ?? 0) + target.lufs - loud.lufs) },
  loopClicks: { count: clicks.length, atSeconds: clicks.slice(0, 10) },
  contacts: { total: contacts.length, measured: measured.length, withoutSound: silent.length, onsetMs: measured.length ? { min: measured[0], median: measured[measured.length >> 1], max: measured.at(-1) } : null, late: contacts.filter((c) => c.onsetMs > 1000 / 60).map((c) => `${c.event} at tick ${c.tick}: ${c.onsetMs} ms, ${c.takes.join(' ')}`) },
  voices: { played: i.played, peak: i.peakVoices, loopsPeak: i.peakLoops, stolen: i.stolen, refused: i.refused, missing: i.missing },
  cost: { realtimeFactor: round((i.seconds * 1000) / i.wallMs), renderMsPerSecond: round(i.wallMs / i.seconds, 2), scriptMsPerPicture: round(i.jsMs / (i.seconds * base.fps), 3), scriptWorstMs: round(i.jsWorstMs, 2), downloadedKB: i.downloadedKB, decodedMB: i.memoryMB },
  runtime: { codec: i.codec, decoderLeadMs: round(i.decoderLead * 1000, 3), limiter: i.limiter }, events: count, eventsWithoutSound: unheard, files: { mix: mix.wav.path, log: join(out, name + '.log.json') }, pageErrors: errors,
}
writeFileSync(join(out, name + '.log.json'), JSON.stringify({ report, contacts, log: mix.log }, null, 1)); writeFileSync(join(out, name + '.report.json'), JSON.stringify(report, null, 1))
if (has('spectrogram')) execFileSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-i', mix.wav.path, '-lavfi', 'aformat=channel_layouts=mono,showspectrumpic=s=1600x700:scale=log:fscale=log:start=30:stop=20000', join(out, name + '.png')])
console.log(JSON.stringify(report, null, 1))
const fail = []; if (errors.length) fail.push('page errors'); if (loud.truePeak > target.truePeak) fail.push(`true peak ${loud.truePeak} dBTP over ${target.truePeak}`); if (!has('neutral') && Math.abs(loud.lufs - target.lufs) > target.tolerance) fail.push(`loudness ${loud.lufs} LUFS, target ${target.lufs} +- ${target.tolerance}`)
const late = report.contacts.late.length; if (late > 0.1 * measured.length) fail.push(late + ' contacts sound later than their own frame'); if (contacts.some((c) => c.scheduledMs > 1000 / 60)) fail.push('a contact was scheduled after its frame'); if (silent.length) fail.push(silent.length + ' contact(s) without sound'); if (has('neutral') && clicks.length) fail.push(clicks.length + ' click(s) in the loops'); if (i.missing) fail.push('clips were missing')
console.log(fail.length ? 'FAILED: ' + fail.join('; ') : 'ALL OK'); process.exitCode = fail.length ? 1 : 0
