// node ui/tool/icons.mjs   the icons of the installed app, from ui/app/assets/icon.svg. Writes ui/app/icons: icon-192, icon-512, icon-maskable-512 and apple-touch-icon (180). Run it again when the sign is new
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url'
import pw from '../../tools/playwright.mjs'
const app = path.join(path.dirname(fileURLToPath(import.meta.url)), '../app'), out = path.join(app, 'icons'), svg = fs.readFileSync(path.join(app, 'assets/icon.svg'), 'utf8'), paint = /fill="(#\w+)" d="M0 0h32v32H0z"/.exec(svg)[1]; fs.mkdirSync(out, { recursive: true })
const b = await pw.chromium.launch({ channel: 'chrome' }), p = await b.newPage()
// maskable: a phone may cut the picture to a circle of 80 % of its width, so the sign is smaller there
for (const [name, n, size] of [['icon-192', 192, 1], ['icon-512', 512, 1], ['icon-maskable-512', 512, .82], ['apple-touch-icon', 180, 1]]) {
  await p.setViewportSize({ width: n, height: n }); await p.setContent(`<style>html,body{margin:0;height:100%;background:${paint}}svg{position:absolute;inset:0;margin:auto;width:${n * size}px;height:${n * size}px}</style>${svg}`)
  await p.screenshot({ path: path.join(out, name + '.png') }); console.log(name, fs.statSync(path.join(out, name + '.png')).size)
}
await b.close()
