#!/usr/bin/env node
// Encodes the segments with the game's own packer into encoded/ (webm files and music.json).
// usage: encode.mjs CLIPS_DIR WORK_DIR
import { cpSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
const me = join(dirname(fileURLToPath(import.meta.url)), '..'), [clips, work] = process.argv.slice(2).map((p) => resolve(p)), c = join(work, 'content'), out = join(me, 'encoded')
rmSync(c, { recursive: true, force: true }); mkdirSync(c, { recursive: true }); cpSync(join(me, 'content'), c, { recursive: true }); for (const f of ['mix', 'events', 'robots/default', 'arenas/default']) { mkdirSync(dirname(join(c, f)), { recursive: true }); writeFileSync(join(c, f + '.json'), '{}') }
execFileSync('node', [join(me, '../../runtime/tools/pack.mjs'), c, join(work, 'pack'), '--clips', clips], { stdio: 'inherit' })
const p = JSON.parse(readFileSync(join(work, 'pack/content.json'))); rmSync(out, { recursive: true, force: true }); cpSync(join(work, 'pack/music'), join(out, 'music'), { recursive: true }); writeFileSync(join(out, 'music.json'), JSON.stringify({ music: p.music, clips: p.clips }))
const size = (f) => statSync(join(out, f)).size, kb = (n) => Math.round(n / 1024); let all = 0; const rows = {}
for (const [n, m] of Object.entries(p.music)) { if (/_(win|lose|draw)$/.test(n)) { const b = size(p.clips[m.stems.base[0]].file.opus); all += b; rows[n] = `${kb(b)} KB ending`; continue } const per = Object.fromEntries(Object.entries(m.stems).map(([k, s]) => [k, s.reduce((t, id) => t + size(p.clips[id].file.opus), 0)])), sum = Object.values(per).reduce((a, b) => a + b, 0), first = Object.values(m.stems).reduce((t, s) => t + size(p.clips[s[0]].file.opus), 0); all += sum; rows[n] = `${kb(sum)} KB in ${readdirSync(join(clips, 'music', n)).length} files, ${kb(first)} KB to start, ${(sum / (m.stems.base.length * m.length) / 1024).toFixed(0)} KB/s` }
console.log(rows); console.log((all / 1048576).toFixed(1) + ' MB in all'); writeFileSync(join(out, 'sizes.json'), JSON.stringify({ files: rows, totalMB: +(all / 1048576).toFixed(1) }, null, 1))
