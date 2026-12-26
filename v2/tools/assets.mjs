// The large files of the game (robots, arenas, sounds, voices, built engine) are not in the repository. This fetches the ones the
// published game uses and puts them where ui/tool/serve.mjs looks for them.
//   node tools/assets.mjs get [https://knockbots.com]    about 300 MB; files that are already there and complete are kept, --force replaces them
//   node tools/assets.mjs list FOLDER                    for publishing: writes FOLDER/files.json for a packed copy (ui/tool/pack.mjs FOLDER)
import fs from 'node:fs'; import path from 'node:path'; import { createHash } from 'node:crypto'; import { gunzipSync } from 'node:zlib'; import { fileURLToPath } from 'node:url'
const v2 = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), [what, where] = process.argv.slice(2).filter(a => !a.startsWith('--')), force = process.argv.includes('--force')
const hash = b => createHash('sha256').update(b).digest('hex'), sha = f => hash(fs.readFileSync(f))
// the published copy keeps models, light and clips compressed (ui/tool/pack.mjs); the tools that build robots and arenas want them as they were
const plain = b => b[0] === 0x1f && b[1] === 0x8b ? gunzipSync(b) : b
// folder under v2 -> address, the reverse of find() in ui/tool/serve.mjs; the more special folder first
const PLACES = [['engine/web/gen/', '/gen/'], ['engine/assets/', '/assets/'], ['audio/mix/dist/', '/audio/fight/'], ['audio/home/dist/', '/audio/home/'], ['ui/app/', '/']]
const SOURCE = /^ui\/app\/.*\.(js|css|html|json|svg|woff2|webmanifest)$/          // what the repository has itself
if (what === 'list') {
  const base = path.join(where, 'v2'), files = []
  for (const f of fs.readdirSync(base, { recursive: true }).map(f => f.split(path.sep).join('/')).sort()) {
    const place = PLACES.find(([p]) => f.startsWith(p)), full = path.join(base, f); if (!place || SOURCE.test(f) || path.basename(f)[0] === '.' || !fs.statSync(full).isFile()) continue
    files.push({ path: f, url: place[1] + f.slice(place[0].length), bytes: fs.statSync(full).size, sha256: sha(full), ...(b => plain(b) !== b && { plain: hash(plain(b)) })(fs.readFileSync(full)) })
  }
  fs.writeFileSync(path.join(where, 'files.json'), JSON.stringify({ note: 'Files of Knockbots 2 that are not in the repository. Used by v2/tools/assets.mjs', files }, null, 0)); console.log(files.length, 'files,', (files.reduce((a, f) => a + f.bytes, 0) / 1e6).toFixed(0), 'MB')
} else if (what === 'get') {
  const site = (where || 'https://knockbots.com').replace(/\/$/, ''), r = await fetch(site + '/files.json'); if (!r.ok || !/json/.test(r.headers.get('content-type'))) throw Error(`${site}/files.json is not there (${r.status}): this copy of the game does not offer its files`)
  const { files } = await r.json(); let n = 0, kept = 0, mine = 0
  for (const f of files) if (!PLACES.some(([p]) => f.path.startsWith(p)) || f.path.split('/').includes('..')) throw Error('unexpected path in the list: ' + f.path)
  const next = async () => { for (let f; (f = files.shift());) {
    const to = path.join(v2, f.path)
    if (fs.existsSync(to) && !force) { if ([f.sha256, f.plain].includes(sha(to))) { kept++; continue } if (!f.path.endsWith('manifest.json')) { mine++; continue } }      // your own build is never replaced without --force
    const a = await fetch(site + f.url), b = Buffer.from(await a.arrayBuffer()); if (!a.ok || createHash('sha256').update(b).digest('hex') !== f.sha256) throw Error(`${f.url}: ${a.status}, not the file of the list`)
    fs.mkdirSync(path.dirname(to), { recursive: true }); fs.writeFileSync(to, f.plain ? plain(b) : b); if (++n % 50 === 0) console.log(n, 'files')
  } }
  await Promise.all(Array.from({ length: 6 }, next)); console.log(`${n} fetched, ${kept} were there${mine ? `, ${mine} are different here and were kept (--force replaces them)` : ''}`)
} else console.log('node tools/assets.mjs get [address] | list FOLDER')
