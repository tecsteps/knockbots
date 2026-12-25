#!/usr/bin/env node
// make_generated_music.mjs WORK_DIR   encodes what make_generated_music.py wrote (same WORK_DIR) with the game's own packer into ../music/gen: webm files and music.json
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
const me = join(dirname(fileURLToPath(import.meta.url)), '..'), work = resolve(process.argv[2]), c = join(work, 'content'), out = join(me, 'music/gen')
for (const f of ['mix', 'events', 'robots/default', 'arenas/default']) { mkdirSync(dirname(join(c, f)), { recursive: true }); writeFileSync(join(c, f + '.json'), '{}') }
writeFileSync(join(c, 'clips.json'), JSON.stringify({ 'music/*': { level: false, trim: false, channels: 2, kbps: 62 } }))
// recorded endings that stay (made by design/music) are only named here: a moment of silence keeps the packer content and is thrown away again
const kept = readdirSync(join(c, 'music')).flatMap((f) => JSON.parse(readFileSync(join(c, 'music', f))).stems.base).filter((id) => !existsSync(join(work, 'clips', id + '.flac')))
for (const id of kept) execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'lavfi', '-i', 'anoisesrc=a=0.001:r=48000:d=1', '-ac', '2', join(work, 'clips', id + '.flac')])
execFileSync('node', [join(me, '../runtime/tools/pack.mjs'), c, join(work, 'pack'), '--clips', join(work, 'clips')], { stdio: 'inherit' })
const p = JSON.parse(readFileSync(join(work, 'pack/content.json')))
for (const id of kept) { rmSync(join(work, 'pack', p.clips[id].file.opus)); rmSync(join(work, 'clips', id + '.flac')); delete p.clips[id] }
rmSync(out, { recursive: true, force: true }); cpSync(join(work, 'pack/music'), join(out, 'music'), { recursive: true }); writeFileSync(join(out, 'music.json'), JSON.stringify({ music: p.music, clips: p.clips }))
