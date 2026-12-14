// Node 22+. Only the packaged game goes to Pages. Run from the repository root.
import { readFileSync, mkdtempSync, writeFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { parseEnv } from 'node:util'
import { execFileSync } from 'node:child_process'
import { setTimeout as sleep } from 'node:timers/promises'
import assert from 'node:assert/strict'

const { CLOUDFLARE_API_TOKEN: token, CLOUDFLARE_ACCOUNT_ID: account } = parseEnv(readFileSync('.env','utf8'))
assert(token && /^[a-f0-9]{32}$/i.test(account), 'Check Cloudflare account ID and API token in .env')
const host = 'knockbots.com'
const html = readFileSync('Knockbots.html', 'utf8')
const marker = html.match(/window\.knockbotsBuild = "[a-f0-9]{12}"/)?.[0]
assert(marker && !html.includes(token) && html.includes('MIT License'), 'Check packaged game')
const endpoint = 'https://api.cloudflare.com/client/v4/accounts/' + account + '/pages/projects'
let project
for (let page = 1; page <= 100; page++) {
  const response = await fetch(endpoint + '?per_page=10&page=' + page, {
    headers: { Authorization: 'Bearer ' + token }, redirect: 'error', signal: AbortSignal.timeout(15000)
  })
  if (!response.ok) throw Error('Pages project lookup returned HTTP ' + response.status)
  const { result, result_info: info } = await response.json()
  project = result.find(p => p.domains?.includes(host))
  if (project || !result.length || page >= info?.total_pages || result.length < 10) break
}
assert(project && project.production_branch === 'main', 'Expected an existing Pages project serving knockbots.com from main')
console.log('Cloudflare Pages project', project.name)
if (process.argv.includes('--check')) process.exit(0)
const dir = mkdtempSync(join(tmpdir(), 'knockbots-pages-'))
try {
  writeFileSync(join(dir,'index.html'), html)
  execFileSync('npx', ['--yes', 'wrangler@4', 'pages', 'deploy', dir,
    '--project-name=' + project.name, '--branch=main', '--commit-dirty=true'], {
    cwd: tmpdir(), stdio: 'inherit',
    env: { ...process.env, CLOUDFLARE_API_TOKEN: token, CLOUDFLARE_ACCOUNT_ID: account,
      WRANGLER_SEND_METRICS: 'false' }
  })
} finally {
  rmSync(dir, { recursive:true, force:true })
}
for (let i=0; i<24; i++) {
  await sleep(5000)
  try {
    const live = await fetch('https://' + host + '/', { cache:'no-store', signal:AbortSignal.timeout(20000) })
    if (live.ok && new URL(live.url).hostname === host && (await live.text()).includes(marker)) {
      console.log('Verified https://' + host + '/', marker)
      process.exit(0)
    }
  } catch { /* Retry during propagation. */ }
}
throw Error('Deployment returned but knockbots.com did not serve the expected build')
