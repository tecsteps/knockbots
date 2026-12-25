// node test/wgsl.mjs    compiles every generated shader module in Chrome and prints messages
import { readFileSync } from 'node:fs'
import { open } from './lib.mjs'
const src = readFileSync(new URL('../src/gen/shaders.h', import.meta.url), 'utf8'), mods = {}
for (const m of src.matchAll(/inline constexpr char (\w+)\[\] =([\s\S]*?);\n(?=inline|\})/g)) mods[m[1]] = [...m[2].matchAll(/R"WGSL\(([\s\S]*?)\)WGSL"/g)].map((x) => x[1]).join('')
const s = await open(), page = await s.browser.newPage()
await page.goto(s.server.url + '/style.css')
const bad = await page.evaluate(async (mods) => {
  const d = await (await navigator.gpu.requestAdapter()).requestDevice(), out = []
  for (const [k, code] of Object.entries(mods)) for (const m of (await d.createShaderModule({ code }).getCompilationInfo()).messages) out.push(`${m.type} ${k}:${m.lineNum}: ${m.message}\n    ${code.split('\n')[m.lineNum - 1]}`)
  return out
}, mods)
console.log(Object.keys(mods).join(' ')); console.log(bad.join('\n') || 'all modules compile'); await s.close(); process.exit(bad.some((b) => b.startsWith('error')) ? 1 : 0)
