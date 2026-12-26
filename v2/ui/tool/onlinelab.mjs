// What ui/tool/onlinecheck.mjs works with: the real server code under wrangler (v2/net), a line between page and server that can be slow, silent or cut, players without a browser, players with one.
import http from 'node:http'
import fs from 'node:fs'; import net from 'node:net'; import os from 'node:os'; import path from 'node:path'; import { spawn, execFileSync } from 'node:child_process'; import { fileURLToPath } from 'node:url'
import { serve } from './serve.mjs'; import { Match } from '../app/net/match.js'; import version from '../../net/version.mjs'
const V2 = fileURLToPath(new URL('../../', import.meta.url)), wait = t => new Promise(ok => setTimeout(ok, t)); export { wait, version }
export const module = await WebAssembly.compile(fs.readFileSync(path.join(V2, 'engine/web/gen/fight2.wasm')))
const free = () => new Promise(ok => { const s = net.createServer().listen(0, '127.0.0.1', () => { const { port } = s.address(); s.close(() => ok(port)) }) })
const running = new Set(); process.on('exit', () => { for (const c of running) try { process.kill(-c.pid, 'SIGKILL') } catch {} }); for (const s of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(s, () => process.exit(130))

const wrangler = () => { if (process.env.WRANGLER) return process.env.WRANGLER; const d = path.join(os.homedir(), '.npm/_npx'), l = fs.existsSync(d) ? fs.readdirSync(d).map(x => path.join(d, x, 'node_modules/wrangler')).filter(x => fs.existsSync(x + '/package.json')).map(x => [JSON.parse(fs.readFileSync(x + '/package.json')).version.split('.').map(Number), x]).filter(([v]) => v[0] === 4).sort(([a], [b]) => a[1] - b[1] || a[2] - b[2]) : []; if (!l.length) throw Error('no wrangler here: npx --yes wrangler@4 --version'); return l.at(-1)[1] + '/bin/wrangler.js' }
// the worker as it goes online, in Cloudflare's own runtime on this computer
export class Server {
  constructor() { this.dir = fs.mkdtempSync(path.join(os.tmpdir(), 'knockbots-net-')) }
  async start() {
    this.port ??= await free(); this.log = ''; const inspect = await free(); const c = this.child = spawn(process.execPath, [wrangler(), 'dev', '--config', process.env.NET_CONFIG || path.join(V2, 'net/wrangler.toml'), '--local', '--ip', '127.0.0.1', '--port', this.port, '--inspector-port', inspect, '--persist-to', this.dir, '--show-interactive-dev-session=false'], { detached: true, stdio: ['ignore', 'pipe', 'pipe'], env: { ...process.env, WRANGLER_SEND_METRICS: 'false', CI: '1' } }); running.add(c)
    for (const s of [c.stdout, c.stderr]) s.on('data', d => { this.log = (this.log + d).slice(-20000) })
    for (let i = 0; i < 150; i++) { try { const r = await fetch(`http://127.0.0.1:${this.port}/api/version`); if (r.ok) { this.said = await r.json(); return this } } catch {} if (c.exitCode !== null) break; await wait(200) } throw Error('the server did not start\n' + this.log)
  }
  async stop() { const c = this.child; if (!c) return; this.child = null; await new Promise(ok => { c.on('exit', ok); try { process.kill(-c.pid, 'SIGTERM') } catch { ok() } setTimeout(() => { try { process.kill(-c.pid, 'SIGKILL') } catch {} ok() }, 2500) }); running.delete(c); await wait(200) }
  get cpu() { try { const all = execFileSync('ps', ['-axo', 'pid=,pgid=,time=,comm='], { encoding: 'utf8' }).split('\n').map(l => l.trim().split(/\s+/)); return all.filter(p => +p[1] === this.child.pid && /workerd/.test(p[3])).reduce((s, p) => s + p[2].split(':').reduce((a, x) => a * 60 + parseFloat(x), 0), 0) } catch { return NaN } } // seconds of the runtime alone
  async end() { await this.stop(); fs.rmSync(this.dir, { recursive: true, force: true }) }
}
// A line of its own for one player: delay in ms for both ways together, jitter on top, silence, a cut
export class Line {
  constructor(to) { this.to = to; this.delay = 0; this.jitter = 0; this.quiet = 0; this.shut = false; this.all = new Set() }
  async start() { this.s = net.createServer(a => this.pipe(a)).listen(0, '127.0.0.1'); await new Promise(ok => this.s.on('listening', ok)); this.host = '127.0.0.1:' + this.s.address().port; return this }
  pipe(a) { if (this.shut) return a.destroy(); const b = net.connect(this.to, '127.0.0.1'), pair = [a, b]; this.all.add(pair); const end = () => { this.all.delete(pair); a.destroy(); b.destroy() }; for (const [x, y] of [[a, b], [b, a]]) { x.setNoDelay(true); let last = 0; const queue = []; x.on('error', end); x.on('close', end); x.on('data', d => { const at = last = Math.max(last, performance.now() + this.delay / 2 + Math.random() * this.jitter, this.quiet), left = at - performance.now(); queue.push(d); const go = () => { const d = queue.shift(); if (!y.destroyed) y.write(d) }; setTimeout(go, Math.max(0, left)) }) /* a queue: two timers may swap, the bytes must not */ } }
  silence(ms) { this.quiet = performance.now() + ms } cut(for_ = 0) { for (const [a, b] of this.all) { a.destroy(); b.destroy() } if (for_) { this.shut = true; setTimeout(() => { this.shut = false }, for_) } }
  stop() { this.cut(); this.s.close() }
}
// a player without a browser
export class Fake {
  constructor(port, { name, code, origin = 'http://127.0.0.1:1', rules = version, play = true } = {}) { Object.assign(this, { got: [], play, closed: null }); const s = this.ws = new WebSocket(`ws://127.0.0.1:${port}/api/league`, { headers: { Origin: origin } }); s.onopen = () => { if (name || code) this.say({ type: 'hello', version: rules, name, code }) }; s.onmessage = e => { if (e.data === 'pong') return this.got.push({ type: 'pong' }); const m = JSON.parse(e.data); this.got.push(m); this.on(m) }; s.onclose = e => { this.closed = e.code; this.off?.() }; s.onerror = () => { this.closed ??= 1006 } }
  say(m) { if (this.ws.readyState === 1) this.ws.send(typeof m === 'string' ? m : JSON.stringify(m)) }
  on(m) {
    if (m.type === 'profile') { this.code = m.code; this.me = m } if (m.type === 'start') { this.m = new Match(module, m, (keys, seq) => this.say({ type: 'input', keys, seq })); this.result = null; if (this.play) this.say({ type: 'ready' }) } if (m.type === 'go') { this.m.on = true; this.m.held = false; this.m.last = -1 } if (m.type === 'hold') this.m.held = true
    if (m.type === 'frames') { this.m.push(m); while (this.m.frames.length) this.m.step(this.held || 0) } if (m.type === 'result') this.result = m }
  async until(type, ms = 8000, from = 0) { const t = performance.now(); for (;;) { const m = this.got.slice(from).findLast?.(x => x.type === type); if (m) return m; if (performance.now() - t > ms) return null; await wait(10) } }
  get n() { return this.got.length }
  // random keys, mostly forward and blows
  fight(rate = 60) { const h = setInterval(() => { if (this.result || this.closed !== null) return clearInterval(h); if (Math.random() < .5) { this.held = pick(); this.m?.input(this.held) } }, rate); this.off = () => clearInterval(h) }
  close() { this.off?.(); this.ws.close() }
}
const BLOWS = [16, 16, 32, 64, 128, 256, 4, 8 | 32, 2 | 32, 1]; const pick = () => { const r = Math.random(); return r < .35 ? 2 : r < .42 ? 0 : (Math.random() < .5 ? 2 : 0) | BLOWS[Math.random() * BLOWS.length | 0] }

/* ---------- players with a browser ---------- */
export const KEYS = ['KeyJ', 'KeyJ', 'KeyJ', 'KeyK', 'KeyK', 'KeyL', 'KeyI', 'KeyW', 'KeyS', 'Space']
export async function browser() { const pw = (await import('../../tools/playwright.mjs')).default; return pw.chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--use-angle=metal', '--enable-unsafe-webgpu', '--mute-audio', '--disable-audio-output', '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows', '--disable-renderer-backgrounding'] }) }
export const PHONE = { viewport: { width: 915, height: 412 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 }, UPRIGHT = { ...PHONE, viewport: { width: 412, height: 780 } }
export class Player {
  constructor(b, url, host, name, o = {}) { Object.assign(this, { b, url, host, name, o, errors: [] }) }
  async open(at = '/online') {
    this.c ??= await this.b.newContext({ viewport: { width: 960, height: 540 }, ...this.o, init: undefined }); this.p = await this.c.newPage(); const p = this.p; p.on('pageerror', e => this.errors.push(String(e).slice(0, 300))); p.on('console', m => { if (m.type() === 'error' && !/ERR_CONNECTION|WebSocket connection|404|Failed to load resource/.test(m.text())) this.errors.push(m.text().slice(0, 300)) })
    if (this.o.init) await p.addInitScript(this.o.init); await p.addInitScript(([h, q]) => { if (h) window.arenaHost = h; try { const s = JSON.parse(localStorage.getItem('knockbots2.settings') || '{}'); if (!s.quality) localStorage.setItem('knockbots2.settings', JSON.stringify({ ...s, quality: q, strobe: 'soft' })) } catch {} }, [this.host, this.o.quality || 'low']); await p.goto(this.url + at); await this.until('window.kb?.ready || kb?.route', 60e3); return this
  }
  until(js, t = 30e3) { return this.p.waitForFunction(js, null, { timeout: t, polling: 30 }).then(() => true, () => false) }
  eval(js, x) { return this.p.evaluate(js, x) } get at() { return new URL(this.p.url()).pathname }
  async sign() { const p = this.p; await this.until("document.querySelector('input[name=who],.me,.picks')"); if (await p.locator('input[name=who]').count()) { await p.locator('input[name=who]').fill(this.name); await p.keyboard.press('Enter') } return this.until("kb.online.state==='in'") }
  live(t = 90e3) { return this.until("kb.fight?.net?.on && kb.fight.phase==='fight' && kb.fight.delay<0", t) }
  async fight(ms = 1e9) { // random real keys until the fight is over: towards the other one, and blows
    const k = this.p.keyboard, end = Date.now() + ms; let way = ''; this.stopped = false; const go = async w => { if (w === way) return; if (way) await k.up(way); if (w) await k.down(w); way = w }
    try { while (Date.now() < end && !this.stopped) { const d = await this.eval("kb.fight?.phase==='fight' ? kb.fight.p[1][0]-kb.fight.p[0][0] : null"); if (d === null) break
      await go(Math.abs(d) > 1.1 ? d > 0 ? 'KeyD' : 'KeyA' : Math.random() < .3 ? d > 0 ? 'KeyA' : 'KeyD' : ''); const x = KEYS[Math.random() * KEYS.length | 0]; await k.down(x); await wait(30 + Math.random() * 60); await k.up(x); await wait(20 + Math.random() * 60) } } catch (e) { if (!/closed|destroyed|navigation/i.test(e.message)) throw e } finally { if (way) await k.up(way).catch(() => {}) } }
  // what both have seen and heard: blows with their tick, the sides as this player sees them
  watch() { return this.eval(() => { window.hits = []; if (window.watched) return; window.watched = true; kb.listeners.add((n, d) => { const m = kb.fight?.net; if (m && ['hit', 'blocked', 'clash', 'ko', 'partLost'].includes(n)) window.hits.push([n, m.tick, m.side ? 1 - d.side : d.side].join(':')) }) }) }
  state() { return this.eval(() => { const m = kb.online.match, f = kb.fight; return { path: location.pathname, phase: f?.phase, end: m?.end, sum: m?.result?.sum, winner: m?.result?.winner, side: m?.side, forfeit: m?.result?.forfeit, elo: kb.online.me?.elo, change: m?.result?.change, tick: m?.tick, stats: m && (({ stalls, steps, fixes, delays, jumps }) => { const q = (a, x) => { const s = [...a].sort((u, v) => u - v); return s.length ? +s[Math.min(s.length - 1, s.length * x | 0)].toFixed(3) : 0 }; return { stalls, steps, jumps, stood: Math.round(m.stats.stood || 0), lag: +m.lag.toFixed(1), fixed: +(fixes.filter(x => x > .02).length / Math.max(1, fixes.length)).toFixed(3), worst: q(fixes, 1), p95: q(fixes, .95), delay: [q(delays, .5), q(delays, .95)] } })(m.stats) } }) }
  async close() { await this.c?.close().catch(() => {}) }
}
export async function lab({ pages = true, n = 2, names = ['Test Bot A', 'Test Bot B'], server = true } = {}) { // everything for one part of the check
  const s = server ? await new Server().start() : null, site = pages && !process.env.URL ? await serve(0) : null, b = pages ? await browser() : null, lines = []; const L = { s, b, url: process.env.URL || site?.url, lines, players: [], async player(name, o) { const l = s && await new Line(s.port).start(); if (l) lines.push(l); const p = new Player(b, L.url, l?.host, name, o); p.line = l; L.players.push(p); return p }, async end() { for (const p of L.players) await p.close(); await b?.close(); for (const l of lines) l.stop(); site?.s.close(); site?.s.closeAllConnections?.(); await s?.end() } }; return L
}
// the same site, but the robot of the menus arrives `late` ms later. A server and not page.route(): with that Chrome also held back the engine
export async function lateSite(url) { const u = new URL(url), o = { late: 0 }, s = http.createServer(async (q, r) => { if (o.late && /\.glb/.test(q.url)) await wait(o.late); http.request({ host: u.hostname, port: u.port, path: q.url, method: q.method, headers: q.headers }, x => { r.writeHead(x.statusCode, x.headers); x.pipe(r) }).on('error', () => r.destroy()).end() }).listen(0, '127.0.0.1'); s.unref(); await new Promise(f => s.on('listening', f)); o.url = 'http://127.0.0.1:' + s.address().port; return o }
// one opens a fight, the other one takes it. ranked: through the list, else through the invitation link
export async function meet(a, b, { ranked = true, robots = ['volt', 'ronin'], arena = 'neon_heights' } = {}) {
  await a.eval(u => kb.go(u), `/online/${ranked ? 'ranked' : 'friend'}?robot=${robots[0]}&arena=${arena}`); await a.p.locator('[data-do=create]').click(); if (!await a.until('kb.online.room')) return 'no room'; const id = await a.eval('kb.online.room.id')
  if (ranked) { await b.eval("kb.go('/online')"); const l = b.p.locator(`.rooms a[href*="${id}"]`); await l.click({ timeout: 15e3 }) } else await b.eval(u => kb.go(u), `/online/invite/${id}`)
  if (!await b.until("document.querySelector('[data-do=join]')")) return 'the fight cannot be taken'; await b.p.locator(`.picks a[href*="robot=${robots[1]}"]`).click(); await b.p.locator('[data-do=join]').click(); const [x, y] = await Promise.all([a.live(), b.live()]); return x && y ? '' : `did not begin: ${x} ${y} ${JSON.stringify([await a.state(), await b.state()])}`
}
