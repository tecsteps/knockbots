#!/usr/bin/env node
// Joins the four sound tracks into the one folder the game loads: mix/dist.
//   [GENERATED=0] [TO=folder] node build.mjs [--defs] [--mp3]   GENERATED=0: without the layer made with OpenAI Sound (../generated.mjs); TO: build there, not into mix/dist
//         --defs: only definitions changed, no clip is encoded again (pack.mjs caches anyway)
// 1. content/  world + impacts + machines (definitions only), then every change of mix.mjs
// 2. dist/     runtime/tools/pack.mjs encodes and packs them; the encoded music is added; sizes.json says what a first fight costs
import { execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync, copyFileSync, constants } from 'node:fs'
import { createHash } from 'node:crypto'
import { gzipSync } from 'node:zlib'
import { basename, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { fallbacks } from '../../runtime/core.js'
import { shorten, validate } from '../../runtime/content.js'
import { mix } from '../mix.mjs'
import { generated, themes } from '../generated.mjs'
const me = fileURLToPath(new URL('..', import.meta.url)), design = join(me, '../design'), to = process.env.TO, out = join(to ?? me, 'content'), dist = join(to ?? me, 'dist')
const TRACKS = ['world', 'impacts', 'machines'], root = (t) => join(design, t, 'content')
const read = (f) => (existsSync(f) ? JSON.parse(readFileSync(f)) : {}), folder = (d) => Object.fromEntries((existsSync(d) ? readdirSync(d) : []).filter((f) => f.endsWith('.json')).sort().map((f) => [basename(f, '.json'), read(join(d, f))]))

const c = { mix: read(join(root('world'), 'mix.json')), events: {}, sounds: {}, robots: {}, arenas: {}, clips: {} }
// The runtime plays only the most specific entry, so "attack.signature" of one track gets what another put on "attack".
const events = TRACKS.map((t) => read(join(root(t), 'events.json'))), play = (e, name) => { for (const n of fallbacks(name)) if (n in e) return [e[n]].flat(); return [] }
for (const n of [...new Set(events.flatMap(Object.keys))].sort()) c.events[n] = [...new Set(events.flatMap((e) => play(e, n)))]
for (const t of TRACKS) {
  Object.assign(c.clips, read(join(root(t), 'clips.json')))
  for (const s of Object.values(folder(join(root(t), 'sounds')))) for (const [k, v] of Object.entries(s)) { if (c.sounds[k]) throw Error(`sound ${k} is defined twice`); c.sounds[k] = v }
}
// Robots: impacts knows the armour, machines the drives; the world's robot is a stand-in. Arenas: the world's, plus the floors of impacts.
for (const t of ['impacts', 'machines']) for (const [n, r] of Object.entries(folder(join(root(t), 'robots')))) { const o = (c.robots[n] ??= { slots: {} }); for (const [k, v] of Object.entries(r)) if (k === 'slots') Object.assign(o.slots, v); else o[k] ??= v }
for (const [n, a] of Object.entries(folder(join(root('world'), 'arenas')))) c.arenas[n] = a
for (const [n, a] of Object.entries(folder(join(root('impacts'), 'arenas')))) Object.assign((c.arenas[n].slots ??= {}), a.slots)
mix(c); generated(c)

rmSync(out, { recursive: true, force: true }); const save = (f, o) => { mkdirSync(join(out, f, '..'), { recursive: true }); writeFileSync(join(out, f), JSON.stringify(o, null, 1)) }
save('mix.json', c.mix); save('events.json', c.events); save('clips.json', c.clips); save('sounds/all.json', c.sounds); for (const d of ['robots', 'arenas']) for (const [n, o] of Object.entries(c[d])) save(`${d}/${n}.json`, o)
const own = join(me, 'clips'); execFileSync('node', [join(me, '../runtime/tools/pack.mjs'), out, dist, ...TRACKS.flatMap((t) => ['--clips', join(root(t), 'clips')]), ...(existsSync(own) ? ['--clips', own] : []), '--budget', '99', ...(process.argv.includes('--mp3') ? ['--mp3'] : [])], { stdio: 'inherit' })

// Music: already encoded by its own build. Copied as a clone, so it takes no extra space on this disk.
const file = join(dist, 'content.json'), p = JSON.parse(readFileSync(file)), enc = join(design, 'music/encoded'), m = read(join(enc, 'music.json'))
const fix = join(me, 'music'), mf = read(join(fix, 'music.json'))                       // pieces rendered again by the mix, see music/README
for (const [k, v] of Object.entries(mf.music ?? {})) m.music[k] = v; for (const [k, v] of Object.entries(mf.clips ?? {})) m.clips[k] = v
const gen = join(me, 'music/gen'), made = themes(existsSync(join(gen, 'music.json')) ? read(join(gen, 'music.json')) : { music: {}, clips: {} })          // whole themes made with OpenAI Sound
for (const k of Object.keys(made.music)) for (const [id] of Object.entries(m.clips)) if (id.startsWith(`music/${k}/`) && !/\/(win|lose|draw)$/.test(id)) delete m.clips[id]
Object.assign(m.music, made.music); Object.assign(m.clips, made.clips)
p.music = m.music; Object.assign(p.clips, m.clips); for (const n of Object.keys(p.arenas)) if (p.music[n]) p.arenas[n].music = n
c.tune?.(p); rmSync(join(dist, 'music'), { recursive: true, force: true }); mkdirSync(join(dist, 'music')); for (const v of Object.values(m.clips)) { const f = v.file.opus, own = join(Object.values(made.clips).includes(v) ? gen : fix, f); copyFileSync(existsSync(own) ? own : join(enc, f), join(dist, f), constants.COPYFILE_FICLONE) }
const { errors } = validate(p); if (errors.length) { console.error(errors.join('\n')); process.exit(1) }
const strip = (o) => { if (o && typeof o === 'object') { delete o.note; Object.values(o).forEach(strip) } return o }; writeFileSync(file, JSON.stringify(strip(p)))
for (const k of ['rms', 'peak', 'channels']) for (const x of Object.values(p.clips)) delete x[k]; writeFileSync(file, JSON.stringify(p))      // measurements that only the tools need
// What only the winner needs is told in a file of its own, loaded during the fight (GameAudio.later).
const all = structuredClone(p.packs); p.later = {}
for (const [r, o] of Object.entries(p.robots)) if (o.victory) {
  const mine = (o_, test) => { const x = Object.fromEntries(Object.entries(o_).filter(([k, v]) => test(k, v))); for (const k of Object.keys(x)) delete o_[k]; return x }, name = 'victory-' + r
  const x = JSON.stringify({ victory: o.victory, sounds: mine(p.sounds, (k) => k.startsWith(`win.${r}.`)), clips: mine(p.clips, (k, v) => v.pack === name), packs: mine(p.packs, (k) => k === name) }); delete o.victory
  writeFileSync(join(dist, p.later[r] = `packs/${name}.${createHash('sha256').update(x).digest('hex').slice(0, 10)}.json`), x)
}
writeFileSync(file, JSON.stringify(shorten(structuredClone(p))))
const text = readFileSync(file), size = (n) => p.packs[n]?.opus.bytes ?? 0, kb = (n) => Math.round(n / 1024), robots = Object.keys(p.packs).filter((n) => n.startsWith('robot-')), arenas = Object.keys(p.packs).filter((n) => n.startsWith('arena-'))
const base = size('ui') + size('core') + text.length, fights = arenas.flatMap((a) => robots.flatMap((x, i) => robots.slice(i + 1).map((y) => ({ fight: [x, y, a].map((n) => n.replace(/^.*?-/, '')).join(' '), kb: kb(base + size(a) + size(x) + size(y)) })))).sort((a, b) => b.kb - a.kb)
const start = Object.fromEntries(arenas.map((a) => a.slice(6)).map((a) => [a, kb(Object.values(p.music[p.arenas[a].music].stems).reduce((s, l) => s + statSync(join(dist, p.clips[l[0]].file.opus)).size, 0))]))
const sizes = { unit: 'KB of 1024 bytes', limit: 4096, largestFirstFight: fights[0], smallestFirstFight: fights.at(-1), definitions: { plain: kb(text.length), gzip: kb(gzipSync(text).length) }, packs: Object.fromEntries(Object.keys(p.packs).map((n) => [n, kb(size(n))])), afterTheStart: Object.fromEntries([...Object.keys(p.packs).filter((n) => n.startsWith('late-')).map((n) => [n, kb(size(n))]), ...Object.keys(p.later).map((r) => ['victory-' + r, kb((all['victory-' + r]?.opus.bytes ?? 0) + statSync(join(dist, p.later[r])).size)])]), musicBeforeItStarts: start, musicTotal: kb(readdirSync(join(dist, 'music')).reduce((s, f) => s + statSync(join(dist, 'music', f)).size, 0)), clips: Object.keys(p.clips).length, sounds: Object.keys(p.sounds).length }
writeFileSync(join(dist, 'sizes.json'), JSON.stringify(sizes, null, 1)); console.log(JSON.stringify(sizes, null, 1)); if (fights[0].kb > 4096) { console.log('ERROR  first fight is over 4 MB'); process.exitCode = 1 }
