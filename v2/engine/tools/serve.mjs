// Development server: node tools/serve.mjs [port]. Unknown paths return the page
// (client-side routes); /classic/ is the WebGL 2 game at the repository root. No cross-origin isolation headers are needed.
import { createServer } from 'node:http'
import { readFile, stat } from 'node:fs/promises'
import { extname, join, normalize } from 'node:path'
import { fileURLToPath } from 'node:url'
const engine = fileURLToPath(new URL('..', import.meta.url)), repo = join(engine, '../..')
const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.wasm': 'application/wasm', '.json': 'application/json', '.ktx2': 'image/ktx2', '.png': 'image/png' }
export function serve(port = 0, { cache = false } = {}) {
  const s = createServer(async (req, res) => {
    const p = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname))
    const file = p === '/fight.wasm' ? join(repo, 'fight.wasm') : p.startsWith('/assets/') ? join(process.env.KB_ASSETS || join(engine, 'assets'), p.slice(8)) : p.startsWith('/classic/') ? join(repo, p.slice(9) || 'index.html') : join(engine, 'web', p)
    try {
      if (/(^|\/)\.|\.\.|\0/.test(p)) throw 0                // no dotfiles, no parent folders
      if (!(await stat(file)).isFile()) throw 0
      const data = await readFile(file), head = { 'content-type': types[extname(file)] || 'application/octet-stream', 'cache-control': cache ? 'max-age=600' : 'no-cache', 'accept-ranges': 'bytes' }
      const range = /^bytes=(\d+)-(\d*)$/.exec(req.headers.range || '')
      if (range && Number(range[1]) < data.length) {
        const a = Number(range[1]), b = Math.min(data.length - 1, range[2] ? Number(range[2]) : Infinity)
        res.writeHead(206, { ...head, 'content-range': `bytes ${a}-${b}/${data.length}` }); return res.end(data.subarray(a, b + 1))
      }
      res.writeHead(200, head); res.end(data)
    } catch {
      if (p.startsWith('/assets/') || p.startsWith('/classic/') || extname(p)) { res.writeHead(404); return res.end('not found') }
      res.writeHead(200, { 'content-type': 'text/html' }); res.end(await readFile(join(engine, 'web/index.html')))
    }
  })
  return new Promise((yes) => s.listen(port, '127.0.0.1', () => yes({ url: `http://127.0.0.1:${s.address().port}`, close: () => s.close() })))
}
if (process.argv[1] === fileURLToPath(import.meta.url)) console.log((await serve(Number(process.argv[2]) || 8123)).url)
