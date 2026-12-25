// Node 22+. Only the packaged game goes to Pages. Run from the repository root.
import { readFileSync, mkdtempSync, writeFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { parseEnv } from 'node:util'
import { execFileSync } from 'node:child_process'
import { setTimeout as sleep } from 'node:timers/promises'
import { request } from 'node:https'
import { createHash, randomBytes } from 'node:crypto'
import version from '../net/version.mjs'
import assert from 'node:assert/strict'

const { CLOUDFLARE_API_TOKEN: token, CLOUDFLARE_ACCOUNT_ID: account } = parseEnv(readFileSync('.env', 'utf8'))
assert(token && /^[a-f0-9]{32}$/i.test(account), 'Check Cloudflare account ID and API token in .env')
const host = 'knockbots.com'
const html = readFileSync('Knockbots.html', 'utf8')
const marker = html.match(/window\.knockbotsBuild = "[a-f0-9]{12}"/)?.[0]
assert(marker && !html.includes(token) && html.includes('MIT License'), 'Check packaged game')
const env = {
  ...process.env,
  CLOUDFLARE_API_TOKEN: token,
  CLOUDFLARE_ACCOUNT_ID: account,
  WRANGLER_SEND_METRICS: 'false',
  CLOUDFLARE_LOAD_DEV_VARS_FROM_DOT_ENV: 'false',
}
assert.equal(
  createHash('sha256').update(readFileSync('fight.wasm')).digest('hex').slice(0, 16),
  version,
  'Run node package.mjs first',
)
assert(html.includes('window.combatVersion = "' + version + '"'), 'Repackage the matching browser game')

const accountApi = 'https://api.cloudflare.com/client/v4/accounts/' + account
async function getArenaHost() {
  const response = await fetch(accountApi + '/workers/subdomain', {
    headers: { Authorization: 'Bearer ' + token },
    redirect: 'error',
    signal: AbortSignal.timeout(15000),
  })
  if (!response.ok) throw Error('Workers subdomain lookup returned HTTP ' + response.status)
  const { result } = await response.json()
  assert(
    typeof result?.subdomain === 'string' && /^[a-z0-9-]+$/.test(result.subdomain),
    'Check your workers.dev subdomain',
  )
  return 'knockbots-arena.' + result.subdomain + '.workers.dev'
}

// Exercise the same origin check and Durable Object as a real browser, without creating an account.
async function probeArena(arenaHost) {
  // A stale Worker may silently ignore the engine parameter. Require a
  // negative control before accepting an upgrade with the expected version.
  for (const path of ['/api/arena', '/api/waiting']) {
    await probeSocket(arenaHost, path, 'mismatch')
    await probeSocket(arenaHost, path, version)
  }
}
function probeSocket(arenaHost, path, expected) {
  const key = randomBytes(16).toString('base64')
  const accept = createHash('sha1')
    .update(key + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11')
    .digest('base64')
  return new Promise((resolve, reject) => {
    const req = request('https://' + arenaHost + path + '?engine=' + expected, {
      signal: AbortSignal.timeout(8000),
      headers: {
        Origin: 'https://' + host,
        Connection: 'Upgrade',
        Upgrade: 'websocket',
        'Sec-WebSocket-Version': '13',
        'Sec-WebSocket-Key': key,
      },
    })
    req.on('error', reject)
    req.on('response', (res) => {
      if (res.statusCode === 409) {
        let actual = ''
        res.setEncoding('utf8')
        res.on('error', reject)
        res.on('data', chunk => { actual += chunk.slice(0, 64 - actual.length) })
        res.on('end', () => {
          if (expected !== version && actual === version) return resolve()
          reject(Error(path + ' expected engine ' + version + ', arena returned ' + JSON.stringify(actual)))
        })
        return
      }
      res.destroy()
      reject(Error(path + ' returned HTTP ' + res.statusCode + ' from ' + arenaHost))
    })
    req.on('upgrade', (res, socket) => {
      socket.destroy()
      if (res.statusCode !== 101 || res.headers['sec-websocket-accept'] !== accept)
        return reject(Error(path + ' invalid WebSocket upgrade (HTTP ' + res.statusCode + ')'))
      if (expected !== version)
        return reject(Error(path + ' is still serving an older arena (engine ' + (res.headers['x-knockbots-engine'] || 'unknown') + ').'))
      const header = res.headers['x-knockbots-engine']
      if (header && header !== version)
        return reject(Error(path + ' expected engine ' + version + ', upgrade reported ' + header))
      console.log('Verified wss://' + arenaHost + path, version)
      resolve()
    })
    req.end()
  })
}
async function deployArena() {
  execFileSync('npx', ['--yes', 'wrangler@4', 'deploy', '--config', 'wrangler.toml'], {
    stdio: 'inherit',
    env,
  })
  return waitForArena(await getArenaHost())
}

// Cloudflare may defer active Durable Object updates for 300 seconds.
// Do not redeploy the Worker while waiting for the object to catch up.
async function waitForArena(arenaHost) {
  const started = Date.now()
  const deadline = started + 360000
  let previous, loggedAt = 0
  console.log('Waiting for combat engine', version, 'on', arenaHost, '(up to 6 minutes)')
  for (;;) {
    try {
      await probeArena(arenaHost)
      return arenaHost
    } catch (err) {
      const now = Date.now()
      if (now >= deadline)
        throw Error(err.message + ' Pages unchanged. Resume with node tools/deploy.mjs --resume')
      if (previous !== err.message || now - loggedAt >= 30000) {
        console.log(Math.floor((now - started) / 1000) + 's · ' + err.message)
        previous = err.message
        loggedAt = now
      }
      await sleep(Math.min(5000, deadline - now))
    }
  }
}
const resume = process.argv.includes('--resume')
if (resume && (process.argv.includes('--check') || process.argv.includes('--arena-only')))
  throw Error('Use --resume alone to verify the existing Worker and publish Pages.')
if (process.argv.includes('--arena-only')) {
  if (process.argv.includes('--check')) await probeArena(await getArenaHost())
  else await deployArena()
  process.exit(0)
}
const endpoint = accountApi + '/pages/projects'
let project
for (let page = 1; page <= 100; page++) {
  const response = await fetch(endpoint + '?per_page=10&page=' + page, {
    headers: { Authorization: 'Bearer ' + token },
    redirect: 'error',
    signal: AbortSignal.timeout(15000),
  })
  if (!response.ok) throw Error('Pages project lookup returned HTTP ' + response.status)
  const { result, result_info: info } = await response.json()
  project = result.find((p) => p.domains?.includes(host))
  if (project || !result.length || page >= info?.total_pages || result.length < 10) break
}
assert(
  project && project.production_branch === 'main',
  'Expected an existing Pages project serving knockbots.com from main',
)
console.log('Cloudflare Pages project', project.name)
if (process.argv.includes('--check')) {
  await probeArena(await getArenaHost())
  process.exit(0)
}
const arenaHost = resume ? await waitForArena(await getArenaHost()) : await deployArena()
const config = 'window.arenaHost = ' + JSON.stringify(arenaHost)
assert(html.includes('window.arenaHost || location.host'), 'Rebuild with node package.mjs first')
// Keep the standalone icon embedded, but give browsers a cacheable site icon.
const favicon = readFileSync('art/favicon.ico')
const iconPath = '/favicon.ico?v=' + createHash('sha256').update(favicon).digest('hex').slice(0, 12)
const deployed = html.replace(marker, config + ';\n' + marker)
  .replace(/<link rel="icon" [^>]+>/, '<link rel="icon" href="' + iconPath + '">')
assert(deployed.includes(iconPath), 'Rebuild with node package.mjs to include the favicon')
const dir = mkdtempSync(join(tmpdir(), 'knockbots-pages-'))
try {
  writeFileSync(join(dir, 'index.html'), deployed)
  writeFileSync(join(dir, 'favicon.ico'), favicon)
  execFileSync(
    'npx',
    [
      '--yes',
      'wrangler@4',
      'pages',
      'deploy',
      dir,
      '--project-name=' + project.name,
      '--branch=main',
      '--commit-dirty=true',
    ],
    {
      cwd: tmpdir(),
      stdio: 'inherit',
      env,
    },
  )
} finally {
  rmSync(dir, { recursive: true, force: true })
}
for (let i = 0; i < 24; i++) {
  await sleep(5000)
  try {
    const live = await fetch('https://' + host + '/', {
      cache: 'no-store',
      signal: AbortSignal.timeout(20000),
    })
    const body = await live.text()
    if (live.ok && new URL(live.url).hostname === host && body.includes(marker) && body.includes(config) && body.includes(iconPath)) {
      const icon = await fetch('https://' + host + iconPath, {
        cache: 'no-store', signal: AbortSignal.timeout(8000),
      })
      if (!icon.ok || !favicon.equals(Buffer.from(await icon.arrayBuffer()))) continue
      console.log('Verified https://' + host + '/', marker)
      process.exit(0)
    }
  } catch {
    /* Retry during propagation. */
  }
}
throw Error('Deployment returned but knockbots.com did not serve the expected build')
