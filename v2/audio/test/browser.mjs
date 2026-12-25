// Local server and browser start, shared by bench.mjs and live.mjs.
import { execSync } from 'node:child_process'
import { createServer } from 'node:http'
import { readFile, writeFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { extname, join, normalize, basename } from 'node:path'
import { fileURLToPath } from 'node:url'
const audio = fileURLToPath(new URL('..', import.meta.url)), types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm' }
export function serve({ pack, out }) {
  const s = createServer(async (req, res) => {
    const p = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname))
    try {
      if (/(^|\/)\.|\0/.test(p)) throw 0
      if (req.method === 'POST' && p.startsWith('/save/') && out) { const parts = []; for await (const c of req) parts.push(c); await writeFile(join(out, basename(p)), Buffer.concat(parts)); return res.end('ok') }
      const file = p === '/gen/fight2.wasm' ? join(audio, '../engine/web/gen/fight2.wasm') : p.startsWith('/pack/') ? join(pack, p.slice(6)) : /^\/(runtime|test)\//.test(p) ? join(audio, p) : null
      const data = await readFile(file); res.writeHead(200, { 'content-type': types[extname(file)] || 'application/octet-stream', 'cache-control': 'no-store' }); res.end(data)
    } catch { res.writeHead(404); res.end() }
  })
  return new Promise((yes) => s.listen(0, '127.0.0.1', () => yes({ url: `http://127.0.0.1:${s.address().port}`, close: () => s.close() })))
}
export async function launch(kind = 'chrome', extra = []) {
  const require = createRequire(import.meta.url); let pw
  for (const from of [process.env.KB_PLAYWRIGHT, 'playwright', execSync('npm root -g').toString().trim() + '/playwright']) if (from && !pw) try { pw = require(from) } catch {}
  if (!pw) throw Error('Playwright not found: npm i -g playwright, or set KB_PLAYWRIGHT to its folder')
  if (kind === 'chrome') return pw.chromium.launch({ channel: 'chrome', args: ['--mute-audio', ...extra] })
  if (kind === 'firefox') return pw.firefox.launch({ firefoxUserPrefs: { 'media.volume_scale': '0.0' } })
  return pw.webkit.launch()
}
export async function open(browser, url) {
  const page = await browser.newPage(), errors = []; page.on('pageerror', (e) => errors.push(String(e.stack || e))); page.on('console', (m) => m.type() === 'error' && !/favicon/.test(m.location().url) && errors.push(m.text()))
  await page.goto(url + '/test/page.html'); await page.waitForFunction('window.ready', null, { timeout: 20000 }); return { page, errors }
}
