// node tool/serve.mjs [port]   the whole game under one address. Every path without a file answers with the page.
//   /                 ui/app                       /ai/            ai (the ten fighting minds)
//   /engine.js ...    engine/web                   /assets/        ui/app/assets, then engine/assets (or KB_ASSETS)
//   /audio/runtime/ /audio/fight/ /audio/CREDITS.md   v2/audio: player, the final mix, who recorded it; /audio/training/ is part of ui/app
//   /voice/           ui/app/voice, or v2/audio/voice when the game runs from the repository: Volt's voice
//   /gen/fight2.wasm  the rules of version 2       /fight.wasm     those of version 1, for /classic/ and online play
//   /about /how-to-play /robots /robots/<id>   ui/tool/pages.mjs, made when the server starts
//   /manifest.webmanifest /icons/   ui/app: the game as an installed app, in full screen
//   /classic/       Knockbots 1, for browsers without WebGPU
import http from 'http'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url'
const here = path.dirname(fileURLToPath(import.meta.url)), app = path.join(here, '../app'), v2 = path.join(here, '../..'), v1 = path.join(v2, '..'), web = path.join(v2, 'engine/web'), cooked = process.env.KB_ASSETS || path.join(v2, 'engine/assets')
const type = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.woff2': 'font/woff2', '.webp': 'image/webp', '.wasm': 'application/wasm', '.glb': 'model/gltf-binary', '.png': 'image/png', '.svg': 'image/svg+xml', '.webm': 'audio/webm', '.ico': 'image/x-icon', '.jpg': 'image/jpeg', '.webmanifest': 'application/manifest+json' }
const words = await import('./pages.mjs').then(async P => { const d = await P.data(app), share = { url: '/share.jpg', alt: 'Two robots fighting in Knockbots' }, m = new Map(P.pages(d, share)); m.set('/', fs.readFileSync(path.join(app, 'index.html'), 'utf8').replace('<!--about-->', () => P.about(d))); return m }).catch(e => { console.warn('without the pages about the game:', e.message); return new Map() }) // a packed copy has only this file
const V1 = /^(index\.html|style\.css|fight\.wasm|[a-z]+\.js|art\/[\w.-]+\.(png|svg|ico))$/
const isFile = f => { try { return fs.statSync(f).isFile() } catch { return false } }
function find(p) {
  if (p === '/classic' || p === '/classic/') return path.join(v1, 'index.html')
  if (p.startsWith('/classic/')) return V1.test(p.slice(9)) ? path.join(v1, p.slice(9)) : null
  if (p === '/fight.wasm') return path.join(v1, 'fight.wasm')
  if (/^\/audio\/(runtime\/[a-z]+\.js|CREDITS\.md)$/.test(p)) return path.join(v2, p)
  if (/^\/audio\/home\/[\w-]+\.(js|json|bin|webm)$/.test(p)) return path.join(v2, 'audio/home', p.endsWith('.js') ? 'runtime' : 'dist', p.slice(12))
  if (/^\/audio\/fight\/(content\.json|(packs|music)\/[\w.-]+)$/.test(p)) return path.join(v2, 'audio/mix/dist', p.slice(13))
  if (/^\/voice\/([a-z]+\.js|(script|crew|credits)\.json|clips\/[\w.-]+)$/.test(p) && !isFile(path.join(app, p))) return path.join(v2, 'audio/voice', p.endsWith('.js') ? 'runtime' : p.endsWith('.json') ? 'clips' : '', p.slice(7))
  if (p.startsWith('/ai/')) return path.join(v2, p)
  if (p.startsWith('/assets/')) { const own = path.join(app, p); return isFile(own) ? own : path.join(cooked, p.slice(8)) }
  if (/^\/(gen\/.*|(engine|show|late)\.js|basis-worker\.js)$/.test(p)) return path.join(web, p)
  return path.join(app, p)
}
export const serve = (port = 0) => new Promise(ok => { const s = http.createServer((q, r) => {
  let p; try { p = path.posix.normalize(decodeURIComponent(q.url.split('?')[0])) } catch { return r.writeHead(400).end() }
  if (/(^|\/)\.|\0/.test(p)) return r.writeHead(404).end() // no dotfiles, no parent folders
  const game = p => { const h = words.get(p); if (h) { r.writeHead(200, { 'content-type': type['.html'], 'cache-control': 'no-cache' }); q.method === 'HEAD' ? r.end() : r.end(h) } return !!h }; if (game(p === '/index.html' ? '/' : p)) return // the pages about the game, and the home page with its text
  let f = find(p); if (!f || !isFile(f)) { if (path.extname(p) || p.startsWith('/classic/')) return r.writeHead(404).end(); if (game('/')) return; f = path.join(app, 'index.html') }
  const st = fs.statSync(f), tag = `"${st.size.toString(36)}-${Math.round(st.mtimeMs).toString(36)}"`
  const head = { 'content-type': type[path.extname(f)] || 'application/octet-stream', etag: tag, 'accept-ranges': 'bytes', 'cache-control': /_[0-9a-f]{12}\.ktx2$|\.[0-9a-f]{10}\.kba$|dist\/music\/[0-9a-f]{24}\.webm$/.test(f) ? 'max-age=31536000, immutable' : 'no-cache' }
  const range = /^bytes=(\d+)-(\d*)$/.exec(q.headers.range || ''), a = range ? +range[1] : 0
  if (range && a < st.size) { const b = Math.min(st.size - 1, range[2] ? +range[2] : Infinity); r.writeHead(206, { ...head, 'content-length': b - a + 1, 'content-range': `bytes ${a}-${b}/${st.size}` }); return fs.createReadStream(f, { start: a, end: b }).pipe(r) }
  if (q.headers['if-none-match'] === tag) return r.writeHead(304, head).end()
  r.writeHead(200, { ...head, 'content-length': st.size }); q.method === 'HEAD' ? r.end() : fs.createReadStream(f).pipe(r) })
  s.on('error', e => { console.error(e.message); process.exit(1) }); s.listen(port, '127.0.0.1', () => ok({ s, url: `http://127.0.0.1:${s.address().port}` })) })
if (process.argv[1] === fileURLToPath(import.meta.url)) serve(+process.argv[2] || 4173).then(x => console.log(x.url))
