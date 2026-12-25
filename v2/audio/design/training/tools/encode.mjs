#!/usr/bin/env node
// Encodes with the game's own packer into encoded/ (training.json and webm files) and reports sizes.   usage: encode.mjs WORK_DIR
// The packer only looks for clips under `stems`; clips of the repair loop and the cues are shown to it as tracks of their own.
// `by` is left out for it: the runtime's check knows only the fight's parameters, not head, arm_L, arm_R, legs, thrash, order, hush.
import { cpSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
const me = join(dirname(fileURLToPath(import.meta.url)), '..'), work = resolve(process.argv[2]), c = join(work, 'content'), out = join(me, 'encoded'), J = (p) => JSON.parse(readFileSync(p)), W = (p, o) => { mkdirSync(dirname(p), { recursive: true }); writeFileSync(p, JSON.stringify(o)) }
rmSync(c, { recursive: true, force: true }); cpSync(join(me, 'content'), c, { recursive: true }); for (const f of ['mix', 'events', 'robots/default', 'arenas/default']) W(join(c, f + '.json'), {})
const d = J(join(me, 'content/music/training.json')); W(join(c, 'music/training.json'), { length: d.length, stems: d.stems }); W(join(c, 'music/training_repair.json'), { length: d.repair.length, stems: d.repair.stems }); W(join(c, 'music/training_alt.json'), { length: d.length, stems: { alt: Object.values(d.alt.tune) } }); W(join(c, 'music/training_cues.json'), { length: 4, stems: { cue: Object.values(d.cues).flat().map((q) => q.clip) } })
execFileSync('node', [join(me, '../../runtime/tools/pack.mjs'), c, join(work, 'pack'), '--clips', join(work, 'clips')], { stdio: 'inherit' })
const p = J(join(work, 'pack/content.json')), clips = Object.fromEntries(Object.entries(p.clips).filter(([k]) => k.startsWith('music/'))); rmSync(out, { recursive: true, force: true }); cpSync(join(work, 'pack/music'), join(out, 'music'), { recursive: true }); writeFileSync(join(out, 'training.json'), JSON.stringify({ music: { training: d }, clips }))
const size = (ids) => ids.reduce((t, id) => t + statSync(join(out, clips[id].file.opus)).size, 0) / 1024, s = Object.values(d.stems), json = statSync(join(out, 'training.json')).size / 1024, row = { startKB: Math.round(json + size(s.map((l) => l[0]))), repairAndCuesKB: Math.round(size([...Object.values(d.repair.stems).flat(), ...Object.values(d.cues).flat().map((q) => q.clip)])), secondSegmentKB: Math.round(size(s.map((l) => l[1]))), allKB: Math.round(json + size(Object.keys(clips))), KBperSecond: +(size(s.flat()) / (s[0].length * d.length)).toFixed(1) }
row.firstLoadKB = row.startKB + row.repairAndCuesKB; writeFileSync(join(out, 'sizes.json'), JSON.stringify(row, null, 1)); console.log(row); if (row.firstLoadKB > 900) { console.log('TOO BIG for the first load'); process.exit(1) }
