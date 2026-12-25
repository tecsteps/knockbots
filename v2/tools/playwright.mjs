// Playwright for the browser checks: the folder in PLAYWRIGHT, an installed package, or the global one (npm i -g playwright).
import { createRequire } from 'node:module'
import { execSync } from 'node:child_process'
const require = createRequire(import.meta.url), given = process.env.PLAYWRIGHT || process.env.KB_PLAYWRIGHT || process.env.PW
const load = () => { if (given) return require(given); try { return require('playwright') } catch { return require(execSync('npm root -g').toString().trim() + '/playwright') } }
export default load()
