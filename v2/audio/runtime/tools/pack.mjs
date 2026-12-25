#!/usr/bin/env node
// Turns a content folder into what the game downloads.
//   node pack.mjs <content dir> <out dir> [--clips <dir>]... [--mp3] [--budget 4] [--check]
// Reads mix.json, events.json, sounds/*.json, robots/*.json, arenas/*.json, music/*.json,
// clips.json (settings per path pattern) and clips/**/*.{wav,flac,aif}. Writes content.json,
// packs/*.kba and music/*. Unchanged clips come from <out>/.cache. --check only validates.
import { execFile } from 'node:child_process'
import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { basename, extname, join, relative } from 'node:path'
import { promisify } from 'node:util'
import { groups, validate } from '../content.js'
const run = promisify(execFile), RATE = 48000
const argv = process.argv.slice(2), dirs = [], roots = [], o = { budget: 4 }
for (let i = 0; i < argv.length; i++) argv[i] === '--clips' ? roots.push(argv[++i]) : argv[i] === '--budget' ? (o.budget = +argv[++i]) : argv[i].startsWith('--') ? (o[argv[i].slice(2)] = true) : dirs.push(argv[i])
const [src, out] = dirs; if (!src || (!out && !o.check)) { console.error('usage: pack.mjs <content dir> <out dir> [--clips dir] [--mp3] [--budget MB] [--check]'); process.exit(2) }
const read = (f) => { try { return JSON.parse(readFileSync(f)) } catch (e) { console.error(`${f}: ${e.message}`); process.exit(1) } }
const walk = (d) => (existsSync(d) ? readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.name[0] === '.' ? [] : e.isDirectory() ? walk(join(d, e.name)) : [join(d, e.name)])) : [])
const each = (d) => Object.fromEntries(walk(join(src, d)).filter((f) => f.endsWith('.json')).sort().map((f) => [basename(f, '.json'), read(f)]))

const content = { mix: read(join(src, 'mix.json')), events: read(join(src, 'events.json')), sounds: Object.assign({}, ...Object.values(each('sounds'))), robots: each('robots'), arenas: each('arenas'), music: each('music') }
const files = {}; for (const r of [join(src, 'clips'), ...roots]) for (const f of walk(r)) if (/^\.(wav|flac|aiff?)$/i.test(extname(f))) files[relative(r, f).slice(0, -extname(f).length)] = f
content.clips = files
const rules = existsSync(join(src, 'clips.json')) ? read(join(src, 'clips.json')) : {}
const { errors, warnings } = validate(content)
for (const w of warnings) console.log('note   ' + w)
for (const e of errors) console.log('ERROR  ' + e)
if (errors.length) process.exit(1)
const owner = groups(content), unused = Object.keys(files).filter((f) => !owner.has(f)); if (unused.length) console.log(`note   ${unused.length} clip(s) not used: ${unused.slice(0, 5).join(', ')}${unused.length > 5 ? ' …' : ''}`)
if (o.check) { console.log(`ok     ${Object.keys(content.sounds).length} sounds, ${owner.size} clips`); process.exit(0) }

// Later patterns win. level: loudest 50 ms of every clip is matched to this RMS, so that
// "gain": 0 means the same loudness for each take; false keeps the file's own level.
const DEFAULTS = { kbps: 64, channels: 0, level: -18, trim: true }
const setting = (id) => { const s = { ...DEFAULTS }; for (const [p, v] of Object.entries(rules)) if (new RegExp('^' + p.replace(/[.+^${}()|[\]\\]/g, '\\$&').replace(/\*+/g, '.*') + '$').test(id)) Object.assign(s, v); return s }
const cache = join(out, '.cache'); for (const d of [cache, join(out, 'packs'), join(out, 'music')]) mkdirSync(d, { recursive: true })
const CODECS = { opus: { ext: 'webm', args: (k) => ['-c:a', 'libopus', '-b:a', k + 'k', '-vbr', 'on', '-application', 'audio', '-f', 'webm'] }, ...(o.mp3 && { mp3: { ext: 'mp3', args: (k) => ['-c:a', 'libmp3lame', '-b:a', Math.max(96, k * 1.5) + 'k', '-f', 'mp3'] } }) }
const quiet = ['-hide_banner', '-loglevel', 'error', '-y'], exact = ['-map_metadata', '-1', '-fflags', '+bitexact', '-flags:a', '+bitexact']
async function encode(id) {
  const s = setting(id), hash = createHash('sha256').update(readFileSync(files[id])).update(JSON.stringify([s, Object.keys(CODECS), 4])).digest('hex').slice(0, 24), meta = join(cache, hash + '.json')
  if (existsSync(meta)) return { hash, info: read(meta) }
  const channels = Math.min(2, s.channels || +(await run('ffprobe', ['-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=channels', '-of', 'csv=p=0', files[id]])).stdout.trim() || 1)
  const raw = (await run('ffmpeg', [...quiet, '-i', files[id], '-ac', channels, '-ar', RATE, '-f', 'f32le', '-'], { encoding: 'buffer', maxBuffer: 2 ** 30 })).stdout
  const x = new Float32Array(raw.buffer.slice(raw.byteOffset, raw.byteOffset + (raw.length & ~3))), n = x.length / channels; if (!n) throw Error(id + ' is empty')
  let top = 0, at = 0; for (let i = 0; i < x.length; i++) if (Math.abs(x[i]) > top) { top = Math.abs(x[i]); at = Math.floor(i / channels) }
  let first = 0; while (first < n && !Array.from({ length: channels }, (_, c) => Math.abs(x[first * channels + c])).some((v) => v > top * 0.01)) first++
  // The strike itself: first millisecond within 12 dB of the loudest one, whatever noise comes before it.
  const ms = Array.from({ length: Math.ceil(n / 48) }, (_, k) => { let s = 0; for (let i = k * 48 * channels; i < Math.min(x.length, (k + 1) * 48 * channels); i++) s += x[i] * x[i]; return s }), most = Math.max(...ms), hit = ms.findIndex((v) => v >= most / 16) * 48
  const W = Math.min(n, RATE / 20); let e = 0, best = 0; for (let i = 0; i < n; i++) { for (let c = 0; c < channels; c++) { e += x[i * channels + c] ** 2; if (i >= W) e -= x[(i - W) * channels + c] ** 2 } if (e > best) best = e }
  const rms = 10 * Math.log10(best / W / channels + 1e-12), info = { duration: +(n / RATE).toFixed(5), channels, peak: +(20 * Math.log10(top + 1e-9)).toFixed(1), rms: +rms.toFixed(1), peakAt: +(at / RATE).toFixed(5), hitAt: +(hit / RATE).toFixed(5) }
  if (s.trim) info.onset = +Math.max(0, first / RATE - 0.0005).toFixed(5)
  if (s.level !== false) info.gain = +Math.max(-30, Math.min(30, s.level - rms)).toFixed(1)
  for (const c of Object.values(CODECS)) await run('ffmpeg', [...quiet, '-i', files[id], '-ac', channels, '-ar', RATE, ...exact, ...c.args(s.kbps * channels ** 0.6), join(cache, `${hash}.${c.ext}`)])
  writeFileSync(meta, JSON.stringify(info)); return { hash, info }
}
const ids = [...owner.keys()].sort(), done = {}, queue = [...ids]
await Promise.all([1, 2, 3].map(async () => { for (let id; (id = queue.shift()); ) done[id] = await encode(id) }))

// Decoder check: one click 0.1 s into 0.2 s of silence.
const click = Buffer.alloc(9600 * 4); [0.35, 0.9, 0.35].forEach((v, i) => click.writeFloatLE(v, (4799 + i) * 4)); writeFileSync(join(cache, 'click.f32'), click)
content.codecs = {}; for (const [name, c] of Object.entries(CODECS)) { const f = join(cache, 'click.' + c.ext); await run('ffmpeg', [...quiet, '-f', 'f32le', '-ar', RATE, '-ac', '1', '-i', join(cache, 'click.f32'), ...exact, ...c.args(64), f]); content.codecs[name] = { ext: c.ext, click: 0.1, probe: readFileSync(f).toString('base64') } }

content.clips = {}; content.packs = {}; const packs = {}
for (const d of ['packs', 'music']) for (const f of readdirSync(join(out, d))) rmSync(join(out, d, f))
for (const id of ids) {
  const { hash, info } = done[id], pack = owner.get(id); content.clips[id] = { ...info }
  if (pack === 'music') { content.clips[id].file = {}; for (const [n, c] of Object.entries(CODECS)) { const f = `music/${hash}.${c.ext}`; writeFileSync(join(out, f), readFileSync(join(cache, `${hash}.${c.ext}`))); content.clips[id].file[n] = f } } else { content.clips[id].pack = pack; (packs[pack] ??= []).push(id) }
}
for (const [name, list] of Object.entries(packs)) for (const [codec, c] of Object.entries(CODECS)) {
  let at = 0; const index = {}, parts = list.map((id) => { const b = readFileSync(join(cache, `${done[id].hash}.${c.ext}`)); index[id] = [at, b.length]; at += b.length; return b })
  const head = Buffer.from(JSON.stringify(index)), pre = Buffer.alloc(8); pre.write('KBA1', 'latin1'); pre.writeUInt32LE(head.length, 4); const body = Buffer.concat([pre, head, ...parts])
  // The hash in the name lets the server cache packs forever.
  const file = `packs/${name}.${createHash('sha256').update(body).digest('hex').slice(0, 10)}${codec === 'opus' ? '' : '.' + codec}.kba`; writeFileSync(join(out, file), body); (content.packs[name] ??= {})[codec] = { file, bytes: body.length }
}
writeFileSync(join(out, 'content.json'), JSON.stringify(content))

const kb = (n) => (n / 1024).toFixed(0).padStart(6) + ' KB', size = (n) => content.packs[n]?.opus.bytes || 0, of = (p) => Object.keys(content.packs).filter((n) => n.startsWith(p)).sort((a, b) => size(b) - size(a))
for (const n of Object.keys(content.packs)) { const sec = packs[n].reduce((s, id) => s + content.clips[id].duration * content.clips[id].channels, 0); console.log(`${kb(size(n))}  ${n.padEnd(16)} ${String(packs[n].length).padStart(4)} clips  ${(sec * RATE * 4 / 1048576).toFixed(1)} MB decoded`) }
const defs = statSync(join(out, 'content.json')).size, first = size('ui') + size('core') + of('robot-').slice(0, 2).reduce((s, n) => s + size(n), 0) + size(of('arena-')[0]) + defs
console.log(`${kb(first)}  first fight at most (definitions, ui, core, two largest robots, largest arena), limit ${o.budget} MB`)
for (const id of ids) if (done[id].info.onset > 0.03 && owner.get(id) !== 'music') console.log(`note   ${id}: ${(done[id].info.onset * 1000).toFixed(0)} ms of silence in front, skipped at playback`)
if (first > o.budget * 1048576) { console.log('ERROR  over the download limit'); process.exitCode = 1 }
