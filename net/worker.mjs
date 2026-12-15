import { DurableObject } from 'cloudflare:workers'
import version from './version.mjs'
import combat from '../fight.wasm'
import { League } from './league.mjs'

export default {
  async fetch(request, env) {
    const url = new URL(request.url)
    if (url.pathname === '/api/version' && request.method === 'GET') {
      let arena = null
      try {
        arena = await env.ARENA.getByName('global-v1').engineVersion()
      } catch {
        // Older active objects do not yet expose the diagnostic RPC.
      }
      return Response.json({ worker: version, arena }, { headers: { 'Cache-Control': 'no-store' } })
    }
    if (
      !['/api/arena', '/api/waiting'].includes(url.pathname) ||
      request.headers.get('Upgrade')?.toLowerCase() !== 'websocket'
    )
      return new Response('Expected an arena WebSocket', { status: 404 })
    const origin = request.headers.get('Origin')
    const local = ['127.0.0.1', 'localhost', '[::1]'].includes(url.hostname)
    if (origin !== 'https://knockbots.com' && !(local && origin === url.origin))
      return new Response('Origin rejected', { status: 403 })
    return env.ARENA.getByName('global-v1').fetch(request)
  },
}

export class Arena extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env)
    this.league = new League(ctx.storage, combat)
  }
  engineVersion() {
    return version
  }
  fetch(request) {
    // Check inside the same Durable Object that runs combat, before upgrading.
    const url = new URL(request.url)
    const expected = url.searchParams.get('engine')
    if (expected !== null && expected !== version)
      return new Response(version, { status: 409, headers: { 'Cache-Control': 'no-store' } })
    const [client, server] = Object.values(new WebSocketPair())
    server.accept()
    if (url.pathname === '/api/waiting') this.league.watch(server)
    else this.league.connect(server)
    return new Response(null, {
      status: 101,
      headers: { 'X-Knockbots-Engine': version },
      webSocket: client,
    })
  }
}
