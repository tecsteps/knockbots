// The server of online play: a Cloudflare Worker and one Durable Object. Put online with: node v2/net/deploy.mjs
import { DurableObject } from 'cloudflare:workers'
import version from './version.mjs'
import combat from '../engine/web/gen/fight2.wasm'
import { League } from './league.mjs'
const LOCAL = ['127.0.0.1', 'localhost', '[::1]'], SITE = 'https://knockbots.com', NAME = 'global'
const allowed = (origin, url) => { if (origin === SITE) return true; try { return LOCAL.includes(url.hostname) && LOCAL.includes(new URL(origin).hostname) } catch { return false } }
const json = (o, more) => Response.json(o, { headers: { 'Cache-Control': 'no-store', ...more } })
let count = 0, asked = 0 // how many wait: every copy of the worker asks the object at most once in ten seconds

export default {
  async fetch(request, env) {
    const url = new URL(request.url), origin = request.headers.get('Origin'), room = () => env.LEAGUE.getByName(NAME)
    if (request.method !== 'GET') return new Response('Only GET', { status: 405 })
    if (url.pathname === '/api/version') return json({ worker: version, league: await room().version() })
    if (url.pathname === '/api/waiting') { if (!allowed(origin, url)) return new Response('Origin rejected', { status: 403 }); if (Date.now() - asked > 1e4) { asked = Date.now(); count = await room().waiting() } return json({ waiting: count }, { 'Access-Control-Allow-Origin': origin, Vary: 'Origin' }) }
    if (url.pathname !== '/api/league' || request.headers.get('Upgrade')?.toLowerCase() !== 'websocket') return new Response('Not found', { status: 404 })
    return allowed(origin, url) ? room().fetch(request) : new Response('Origin rejected', { status: 403 })
  },
}

export class League2 extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env); ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair('ping', 'pong')) // answered without waking the object
    this.wraps = new WeakMap(); this.league = new League({ sql: (q, ...a) => ctx.storage.sql.exec(q, ...a), transaction: f => ctx.storage.transactionSync(f), combat, sockets: ctx.getWebSockets().filter(w => w.readyState === 1).map(w => this.wrap(w)) })
  }
  wrap(ws) { let s = this.wraps.get(ws); if (!s) this.wraps.set(ws, s = { send: t => ws.send(t), close: (c, r) => { try { ws.close(c, r) } catch {} }, keep: o => { try { ws.serializeAttachment(o) } catch {} }, get kept() { return ws.deserializeAttachment() } }); return s }
  version() { return version }
  waiting() { return this.league.waiting }
  fetch() { const [client, server] = Object.values(new WebSocketPair()); this.ctx.acceptWebSocket(server); this.league.connect(this.wrap(server)); return new Response(null, { status: 101, webSocket: client }) }
  webSocketMessage(ws, data) { return this.league.message(this.wrap(ws), data) }
  webSocketClose(ws, code) { this.league.closed(this.wrap(ws)); try { ws.close(code === 1005 || code === 1006 ? 1000 : code) } catch {} }
  webSocketError(ws) { this.league.closed(this.wrap(ws)) }
}

// Version 1's object. Cloudflare refuses a worker that no longer has a class whose data still exists. It answers nothing and touches nothing;
// it goes together with its data in the migration "v3" (wrangler.toml).
export class Arena extends DurableObject { fetch() { return new Response('The first Knockbots is gone. Play at ' + SITE, { status: 410 }) } }
