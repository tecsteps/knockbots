// node src/fx/test/wgsl.mjs    compiles the generated fx shaders in Chrome and prints messages
import { readFileSync } from 'node:fs'
import { open } from '../../../test/lib.mjs'
const src = readFileSync(new URL('../../gen/shaders.h', import.meta.url), 'utf8'), mods = {}
for (const m of src.split('inline constexpr char ').slice(1)) { const name = m.slice(0, m.indexOf('[')); if (name.startsWith('fx')) mods[name] = [...m.matchAll(/R"WGSL\(([\s\S]*?)\)WGSL"/g)].map((x) => x[1]).join('') }
if (!Object.values(mods).length || Object.values(mods).some((c) => c.length < 500)) throw Error('shader text not found')
const s = await open(), page = await s.browser.newPage(); await page.goto(s.server.url + '/style.css')
const bad = await page.evaluate(async (mods) => {
  const d = await (await navigator.gpu.requestAdapter()).requestDevice(), out = []
  for (const [k, code] of Object.entries(mods)) for (const m of (await d.createShaderModule({ code }).getCompilationInfo()).messages) out.push(`${m.type} ${k}:${m.lineNum}:${m.linePos}: ${m.message}\n    ${(code.split('\n')[m.lineNum - 1] || '').slice(Math.max(0, m.linePos - 80), m.linePos + 80)}`)
  return out
}, mods)
console.log(Object.entries(mods).map(([k, c]) => `${k} ${c.length}`).join(', ')); console.log(bad.join('\n') || 'compiles'); await s.close(); process.exit(bad.some((b) => b.startsWith('error')) ? 1 : 0)
