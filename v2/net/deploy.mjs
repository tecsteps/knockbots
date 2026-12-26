#!/usr/bin/env node
// The server of online play on Cloudflare. Node 22+. Reads CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID from .env and never shows them.
//   node v2/net/deploy.mjs --check   only builds the worker (wrangler --dry-run)
//   node v2/net/deploy.mjs           puts it online, waits until it answers with the rules of this repository, and notes its address for v2/tools/release.mjs
//   node v2/net/deploy.mjs --look    which objects exist on Cloudflare and what the server says. Changes nothing
// Order: first the server, then the page (v2/tools/release.mjs --publish). A page with other rules than the server asks its player to reload.
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { spawnSync } from 'node:child_process'; import { parseEnv } from 'node:util'; import { fileURLToPath } from 'node:url'; import { setTimeout as sleep } from 'node:timers/promises'; import assert from 'node:assert/strict'
import { stamp } from './stamp.mjs'; import version from './version.mjs'
const here = path.dirname(fileURLToPath(import.meta.url)), config = path.join(here, 'wrangler.toml'), check = process.argv.includes('--check'), look = process.argv.includes('--look'), name = fs.readFileSync(config, 'utf8').match(/^name = "([\w-]+)"/m)[1]
const STATE = process.env.KB_RELEASE_STATE || path.join(os.homedir(), 'Library/Application Support/knockbots-release')
assert.equal(version, stamp(), 'version.mjs does not belong to these rules: node v2/net/stamp.mjs')
const quiet = { ...process.env, WRANGLER_SEND_METRICS: 'false', CLOUDFLARE_LOAD_DEV_VARS_FROM_DOT_ENV: 'false', CI: '1' }, wrangler = (a, env) => { const r = spawnSync('npx', ['--yes', 'wrangler@4', ...a, '--config', config], { cwd: os.tmpdir(), stdio: 'inherit', env: { ...quiet, ...env } }); assert.equal(r.status, 0, 'wrangler has stopped') }
if (check) { const out = fs.mkdtempSync(path.join(os.tmpdir(), 'knockbots-worker-')); try { wrangler(['deploy', '--dry-run', '--outdir', out]) } finally { fs.rmSync(out, { recursive: true, force: true }) } console.log('fine, rules ' + version + '. Nothing was put online.'); process.exit(0) }

const { CLOUDFLARE_API_TOKEN: token, CLOUDFLARE_ACCOUNT_ID: account } = parseEnv(fs.readFileSync(path.join(here, '../../.env'), 'utf8')); assert(token && /^[a-f0-9]{32}$/i.test(account || ''), 'Check Cloudflare account ID and API token in .env')
const api = async p => { const r = await fetch(`https://api.cloudflare.com/client/v4/accounts/${account}/workers/${p}`, { headers: { Authorization: 'Bearer ' + token }, redirect: 'error', signal: AbortSignal.timeout(20000) }); if (!r.ok) throw Error(`Cloudflare answered ${r.status} for ${p}`); return (await r.json()).result }
const { subdomain } = await api('subdomain'); assert(/^[a-z0-9-]+$/.test(subdomain || ''), 'no workers.dev address'); const host = `${name}.${subdomain}.workers.dev`
const says = async () => { const r = await fetch(`https://${host}/api/version`, { cache: 'no-store', signal: AbortSignal.timeout(8000) }); if (!r.ok) throw Error('state ' + r.status); return r.json() }
if (look) { console.log('rules here   ', version); console.log('server says  ', await says().catch(e => e.message)); const l = (await api('durable_objects/namespaces?per_page=100')).filter(n => n.script === name); console.log('objects      ', l.map(n => `${n.class} (${n.use_sqlite ? 'SQLite' : 'old store'})`).join(', ') || 'none'); process.exit(0) }
wrangler(['deploy'], { CLOUDFLARE_API_TOKEN: token, CLOUDFLARE_ACCOUNT_ID: account })
let good = 0; for (let i = 0; i < 60 && good < 3; i++) { try { const v = await says(); good = v.worker === version && v.league === version ? good + 1 : 0 } catch { good = 0 } if (good < 3) await sleep(1500) } assert(good === 3, 'the worker is online, but it does not answer with these rules after 90 seconds')
{ const r = await fetch(`https://${host}/api/waiting`, { headers: { Origin: 'https://knockbots.com' } }), bad = await fetch(`https://${host}/api/waiting`, { headers: { Origin: 'https://example.com' } }); assert(r.ok && Number.isInteger((await r.json()).waiting) && bad.status === 403, 'the number of waiting players is not answered as it should be') }
fs.mkdirSync(STATE, { recursive: true }); fs.writeFileSync(path.join(STATE, 'arena.json'), JSON.stringify({ host, version }) + '\n'); console.log(`ONLINE with the rules ${version}. Now the page: node v2/tools/release.mjs --publish`)
