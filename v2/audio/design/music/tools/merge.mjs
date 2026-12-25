#!/usr/bin/env node
// Adds the encoded music to a packed game folder (output of runtime/tools/pack.mjs). Needs no samples and no masters.
// usage: merge.mjs PACKED_DIR
import { cpSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
const enc = join(dirname(fileURLToPath(import.meta.url)), '../encoded'), out = resolve(process.argv[2]), f = join(out, 'content.json'), c = JSON.parse(readFileSync(f)), m = JSON.parse(readFileSync(join(enc, 'music.json')))
c.music = { ...c.music, ...m.music }; c.clips = { ...c.clips, ...m.clips }; cpSync(join(enc, 'music'), join(out, 'music'), { recursive: true }); writeFileSync(f, JSON.stringify(c)); console.log(`ok ${Object.keys(m.music).length} tracks, ${Object.keys(m.clips).length} segments`)
