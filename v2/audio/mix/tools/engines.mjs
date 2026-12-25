#!/usr/bin/env node
// Plays the shipped pack in other browser engines: node engines.mjs [chrome] [firefox] [webkit] [--json FILE]
// firefox: the installed Firefox, without a window, with a new empty profile that is deleted afterwards.
// webkit: Playwright's build of Safari's engine: PLAYWRIGHT_BROWSERS_PATH=DIR npx playwright install webkit, then the same variable here. Safari itself is not started.
import { spawn } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { createServer } from 'node:http'
import { tmpdir } from 'node:os'
import { extname, join, normalize } from 'node:path'
import { fileURLToPath } from 'node:url'
import { launch } from '../../test/browser.mjs'
const here = fileURLToPath(new URL('.', import.meta.url)), audio = join(here, '../..'), a = process.argv.slice(2), j = a.indexOf('--json'), json = j < 0 ? null : a.splice(j, 2)[1], kinds = a.length ? a : ['chrome', 'firefox', 'webkit'], all = {}
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm' }; let got
const server = createServer(async (q, r) => {
  const p = normalize(decodeURIComponent(new URL(q.url, 'http://x').pathname)); if (p === '/report') { let s = ''; for await (const d of q) s += d; r.end(); return got(JSON.parse(s)) }
  try { if (p === '/') { r.writeHead(200, { 'content-type': 'text/html' }); return r.end('<!doctype html><meta charset=utf-8><title>test</title><script type=module src=/engines.js></script>') }
    const f = p === '/gen/fight2.wasm' ? join(audio, '../engine/web/gen/fight2.wasm') : p.startsWith('/pack/') ? join(here, '../dist', p.slice(6)) : p.startsWith('/fights/') ? join(here, '..', p) : p === '/engines.js' ? join(here, 'engines.js') : /^\/(runtime|test)\//.test(p) ? join(audio, p) : null
    const d = readFileSync(f); r.writeHead(200, { 'content-type': types[extname(f)] || 'application/octet-stream', 'cache-control': 'no-store' }); r.end(d) } catch { r.writeHead(404).end() } })
await new Promise((y) => server.listen(0, '127.0.0.1', y)); const url = `http://127.0.0.1:${server.address().port}/`
for (const kind of kinds) {
  let last = null, stop; const done = new Promise((y) => { got = (o) => { last = o; if (o.step === 'done') y() }; setTimeout(y, 180000) })
  if (kind !== 'firefox') { const b = await launch(kind), page = await b.newPage(); await page.goto(url, { waitUntil: 'commit' }); const t = setInterval(() => page.mouse.click(20, 20).catch(() => {}), 1500); stop = () => { clearInterval(t); return b.close() } }      // sound starts with a click, as for a player
  else { const dir = mkdtempSync(join(tmpdir(), 'kb-ff-')); writeFileSync(join(dir, 'user.js'), ['media.autoplay.default", 0', 'media.volume_scale", "0.0"', 'browser.shell.checkDefaultBrowser", false', 'datareporting.policy.dataSubmissionEnabled", false', 'app.update.auto", false', 'browser.aboutwelcome.enabled", false'].map((s) => `user_pref("${s});`).join('\n')); const p = spawn('/Applications/Firefox.app/Contents/MacOS/firefox', ['--headless', '--no-remote', '--profile', dir, url], { stdio: 'ignore' }); stop = () => new Promise((y) => { p.on('exit', () => { rmSync(dir, { recursive: true, force: true }); y() }); p.kill() }) }
  await done; await stop(); all[kind] = last ?? 'no answer'; console.log(kind, JSON.stringify(last, null, 1))
}
server.close(); if (json) writeFileSync(json, JSON.stringify(all, null, 1)); process.exit(0)
