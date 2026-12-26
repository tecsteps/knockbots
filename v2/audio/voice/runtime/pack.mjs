// node pack.mjs            writes clips/script.json and clips/credits.json, which ui/tool/serve.mjs hands out while the game runs from the repository
// node pack.mjs <folder>   puts everything a page needs into one folder: the code, script.json (lines and clips in one file, without the notes for the actor), credits.json and the clips
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url'
const here = path.dirname(fileURLToPath(import.meta.url)), voice = path.join(here, '..'), json = f => JSON.parse(fs.readFileSync(path.join(voice, f), 'utf8'))
export const LOUD = -18, even = lufs => +Math.max(-3, Math.min(7, LOUD - lufs)).toFixed(1) // dB that bring a line to the common loudness, also the tender ones (bus.js)
export function script() {
  const doc = json('lines.json'), man = json('clips/manifest.json'), have = new Set(man.clips.map(c => c.id)), known = new Set(doc.lines.map(l => l.id)) // only what is written and recorded: a new line waits for its clip
  const lines = doc.lines.filter(l => have.has(l.id)).map(({ id, group, kind, bit, cue, part, needs, chance, again, pair, cutBy, vs }) => ({ id, group, kind, bit, cue, part, needs, chance, again, pair, cutBy, vs }))
  const clips = man.clips.filter(c => known.has(c.id)).map(({ id, take, file, load, lead, length, seconds, beats, words, level, sub, loop, kind, lufs, fit }) => ({ id, take, file, load, lead, length, seconds, fit: fit ?? (kind === 'line' ? even(lufs) : undefined), beats, words: words?.length ? words : undefined, level, sub, loop }))
  return { format: 1, levelHz: man.level_hz, lines, clips }
}
// who recorded what he is made of, for the credits page: one entry per page
export function credits() { const seen = new Set(); return { model: ['Qwen3-TTS VoiceDesign', 'Qwen team, Alibaba Cloud', 'https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign', 'Apache-2.0'], recordings: [...json('licences/recordings.json').recordings, ...json('licences/crew.json').recordings].filter(r => !seen.has(r.url) && seen.add(r.url)).map(r => [r.title, r.author, r.url, r.license]).sort((a, b) => a[1].localeCompare(b[1])) } }
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const text = { 'script.json': script(), 'credits.json': credits() }; if (!process.argv[2]) { for (const f in text) fs.writeFileSync(path.join(voice, 'clips', f), JSON.stringify(text[f])); process.exit() } const out = path.resolve(process.argv[2])
  fs.mkdirSync(path.join(out, 'clips'), { recursive: true }); const s = text['script.json']; for (const f in text) fs.writeFileSync(path.join(out, f), JSON.stringify(text[f])); let n = 0
  for (const f of ['page.js', 'index.js', 'player.js', 'mind.js', 'rules.js', 'subtitles.js', 'fight.js', 'practice.js', 'keys.js', 'bus.js']) fs.copyFileSync(path.join(here, f), path.join(out, f))
  const crew = fs.existsSync(path.join(voice, 'clips/crew.json')) ? json('clips/crew.json') : { format: 1, lines: [], clips: [] }; fs.writeFileSync(path.join(out, 'crew.json'), JSON.stringify(crew)); const have = new Set([...s.clips, ...crew.clips].map(c => c.file)); // the other robots: written by crew/ship.py
  for (const f of fs.readdirSync(path.join(out, 'clips'))) if (!have.has(f)) fs.unlinkSync(path.join(out, 'clips', f))
  for (const f of have) { fs.copyFileSync(path.join(voice, 'clips', f), path.join(out, 'clips', f)); n++ } console.log(`${n} clips, script.json ${fs.statSync(path.join(out, 'script.json')).size} bytes`)
}
