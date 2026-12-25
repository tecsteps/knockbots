// node tool/pack.mjs <folder> [cooked assets]   a runnable copy of the whole game: ui, ai, engine page, assets, Knockbots 1. Writes assets/manifest.json with sizes.
import fs from 'fs'; import path from 'path'; import { execFileSync } from 'child_process'; import { gzipSync } from 'zlib'; import { fileURLToPath } from 'url'
const v2 = path.join(path.dirname(fileURLToPath(import.meta.url)), '../..'), repo = path.join(v2, '..'), to = process.argv[2], from = process.argv[3] || process.env.KB_ASSETS || path.join(v2, 'engine/assets'); if (!to) throw Error('where to?')
const cp = (a, b) => { fs.mkdirSync(path.dirname(b), { recursive: true }); fs.cpSync(a, b, { recursive: true, force: true, filter: f => !/\.DS_Store|\/shots(\/|$)/.test(f) }) }
for (const d of ['ui/app', 'ai', 'engine/web']) { fs.rmSync(path.join(to, 'v2', d), { recursive: true, force: true }); cp(path.join(v2, d), path.join(to, 'v2', d)) }
// sound: player, final mix, credits. Never a mix that uses one of the recordings whose licence did not hold
const mix = path.join(v2, 'audio/mix'), out_ = path.join(to, 'v2/audio'), licence = fs.readFileSync(path.join(mix, 'licences.json'), 'utf8') + fs.readFileSync(path.join(mix, 'dist/content.json'), 'utf8')
const EXCLUDED = ['huge_hammer_01', 'rusty_squeak_02', 'quench_01', 'quench_02', 'quench_03', 'quench_05', 'fork_02']
for (const n of EXCLUDED) if (new RegExp('[/"]' + n + '\\b').test(licence)) throw Error('the mix uses an excluded recording: ' + n)
for (const f of fs.readdirSync(path.join(from, 'arenas'))) if (f.endsWith('_music')) { // the same for the track of an arena; one that does not say what it is made of stops too
  const used = JSON.parse(fs.readFileSync(path.join(from, 'arenas', f, 'track.json'))).samples; if (!used?.length) throw Error(`arenas/${f}/track.json does not name its recordings`)
  for (const n of used) if (EXCLUDED.includes(n.split('/').pop())) throw Error(`the track arenas/${f} uses an excluded recording: ${n}`)
}
if (JSON.parse(fs.readFileSync(path.join(mix, 'licences.json'))).summary.faults.length) throw Error('the mix has licence faults')
fs.rmSync(out_, { recursive: true, force: true }); for (const f of fs.readdirSync(path.join(v2, 'audio/runtime'))) if (/^[a-z]+\.js$/.test(f)) cp(path.join(v2, 'audio/runtime', f), path.join(out_, 'runtime', f))
for (const f of ['content.json', 'packs', 'music']) cp(path.join(mix, 'dist', f), path.join(out_, 'mix/dist', f)); cp(path.join(v2, 'audio/home/runtime'), path.join(out_, 'home/runtime')); cp(path.join(v2, 'audio/home/dist'), path.join(out_, 'home/dist')); cp(path.join(v2, 'audio/CREDITS.md'), path.join(out_, 'CREDITS.md'))
execFileSync(process.execPath, [path.join(v2, 'audio/voice/runtime/pack.mjs'), path.join(to, 'v2/ui/app/voice')], { stdio: 'inherit' }) // Volt's voice, flat, at /voice/
cp(path.join(v2, 'ui/tool/serve.mjs'), path.join(to, 'v2/ui/tool/serve.mjs'))
for (const f of fs.readdirSync(repo)) if (/^([a-z]+\.js|index\.html|style\.css|fight\.wasm)$/.test(f)) cp(path.join(repo, f), path.join(to, f))
for (const f of fs.readdirSync(path.join(repo, 'art'))) if (/\.(png|svg)$/.test(f) && !/concept/.test(f)) cp(path.join(repo, 'art', f), path.join(to, 'art', f))
// assets: every arena and fighter that is not a stand-in of the tests
const out = path.join(to, 'v2/engine/assets'), m = { fighters: {}, arenas: {}, files: {} }, skip = /^(testbay|mannequin)/, list = (dir, n) => fs.readdirSync(path.join(from, dir)).filter(f => (f.startsWith(n + '.') || f.startsWith(n + '_')) && !f.endsWith('_music')).map(f => `${dir}/${f}`)
const LATE = JSON.parse(fs.readFileSync(path.join(from, 'manifest.json'))).late || {}, late = new Set(Object.values(LATE).flat().map(x => x[1])) // full-size maps of the robots: after the start, so not in the list of what a fight needs
// models, light and clips are stored compressed, 10 to 60 % smaller: no server does that for them, and the engine unpacks them (assets.cpp, js_fetch)
const put = x => { const a = path.join(from, x), b = path.join(out, x); if (!/\.(kbm|kbe|kba|bin|txt)$/.test(x)) return cp(a, b); fs.mkdirSync(path.dirname(b), { recursive: true }); fs.writeFileSync(b, gzipSync(fs.readFileSync(a), { level: 9 })) }
cp(path.join(from, 'detail.ktx2'), path.join(out, 'detail.ktx2')); for (const f of fs.readdirSync(path.join(from, 'fighters/clips'))) if (!f.startsWith('.')) put('fighters/clips/' + f)
for (const [kind, ext] of [['fighters', '.kbm'], ['arenas', '.kbe']]) for (const f of fs.readdirSync(path.join(from, kind))) { if (!f.endsWith(ext) || skip.test(f)) continue; const n = f.slice(0, -4); m[kind][n] = `${kind}/${f}`; m.files[n] = list(kind, n).map(x => { put(x); return [x, fs.statSync(path.join(out, x)).size] }).filter(([x]) => !late.has(x)); if (LATE[n]) (m.late ??= {})[n] = LATE[n] }
// music of an arena with a light show: arenas/<arena>_music, its track.json names the parts
m.shows = {}; for (const f of fs.readdirSync(path.join(from, 'arenas'))) if (f.endsWith('_music')) { cp(path.join(from, 'arenas', f), path.join(out, 'arenas', f)); m.shows[f.slice(0, -6)] = `arenas/${f}/track.json` }
fs.writeFileSync(path.join(out, 'manifest.json'), JSON.stringify(m, null, 1)); console.log(Object.keys(m.fighters).join(' '), '|', Object.keys(m.arenas).join(' '), '|', Object.entries(m.files).map(([n, l]) => `${n} ${l.length} files ${(l.reduce((a, x) => a + x[1], 0) / 1e6).toFixed(1)} MB`).join(', '))
