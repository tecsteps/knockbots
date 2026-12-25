// node test/shot.mjs OUT.png [route] [key=value ...]    one deterministic picture
//   node test/shot.mjs /tmp/a.png volt/titan/testbay shot=140 input=112:16 view=shadow size=1920x1080
import { open, visit, info } from './lib.mjs'
const [out, ...rest] = process.argv.slice(2)
const route = rest.find((a) => !a.includes('=')) || 'volt/ronin/testbay'
const q = new URLSearchParams(rest.filter((a) => a.includes('=')).map((a) => [a.slice(0, a.indexOf('=')), a.slice(a.indexOf('=') + 1)]))
const [width, height] = (q.get('size') || '1920x1080').split('x').map(Number); q.delete('size')
if (!q.has('shot')) q.set('shot', '112')
const s = await open()
const { page, errors } = await visit(s.browser, `${s.server.url}/fight/${route}?${q}`, { width, height })
const i = await info(page)
await page.screenshot({ path: out })
if (i) { const { passes, gpuErrors, ...r } = i; console.log(JSON.stringify(r)); console.log('contended GPU ms:', JSON.stringify(passes)); errors.push(...gpuErrors) }
for (const e of new Set(errors)) console.log('ERROR ' + e)
await s.close(); process.exit(errors.length ? 1 : 0)
