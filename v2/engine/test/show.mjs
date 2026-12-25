// Frames of a light show, deterministic: node test/show.mjs OUT.png [route] [key=value ...]
//   section=drop from=0 beats=8 every=.5 [cols=4] [lights=full] [cam=ex,ey,ez,tx,ty,tz,fov]   a sheet of pictures; hits: beat:strength (2 = signature, 3 = KO)
import { writeFileSync } from 'node:fs'
import { open, visit, info } from './lib.mjs'
const [out, ...rest] = process.argv.slice(2), route = rest.find((a) => !a.includes('=')) || 'volt/volt/overdrive', o = Object.fromEntries(rest.filter((a) => a.includes('=')).map((a) => a.split(/=(.*)/s)))
const NAMES = ['in', 'groove', 'build', 'drop', 'peak', 'break', 'build2', 'strip', 'last', 'ko', 'after', 'drop2', 'peak2']
const [width, height] = (o.size || '960x540').split('x').map(Number), s = await open()
const { page, errors } = await visit(s.browser, `${s.server.url}/fight/${route}?shot=${o.tick || 130}&hud=0&difficulty=2&lights=${o.lights || 'soft'}${o.q ? '&' + o.q : ''}`, { width, height })
if (o.cam) await page.evaluate((c) => kb.m._kb_camera(1, ...c), o.cam.split(',').map(Number))      // ex,ey,ez,tx,ty,tz,fov
const pics = await page.evaluate(async ({ sec, from, beats, every, lead, W, H, fps, input }) => {
  const m = kb.m, view = document.getElementById('view'), c = document.createElement('canvas'); c.width = W; c.height = H; const x = c.getContext('2d'), out = [], dt = 1 / fps, step = dt * 132 / 60; let n = 0, next = from
  for (let b = from - lead; b < from + beats + 1e-6; b += step) {
    if (b >= 0) m._kb_show(sec, b); else m._kb_show(sec, 0)
    if (n % Math.round(fps / 30) === 0) m._kb_advance(1, input); m._kb_between(fps === 60 && n % 2 ? 0.5 : 0); m._kb_draw(dt); n++
    if (b >= next - 1e-6) { x.drawImage(view, 0, 0, W, H); out.push([b, c.toDataURL('image/png')]); next += every }
    if (n % 4 === 0) await new Promise(requestAnimationFrame)
  }
  return out
}, { sec: NAMES.indexOf(o.section || 'drop'), from: +(o.from || 0), beats: +(o.beats || 8), every: +(o.every || 1), lead: +(o.lead || 2), W: width, H: height, fps: +(o.fps || 60), input: +(o.input || 0) })
const i = await info(page); if (i) { const { passes, gpuErrors, ...r } = i; console.log(JSON.stringify(r)); console.log(JSON.stringify(passes)); errors.push(...gpuErrors) }
const cols = +(o.cols || Math.min(4, pics.length)), sheet = await s.browser.newPage({ viewport: { width: cols * width, height: Math.ceil(pics.length / cols) * height } })
await sheet.setContent(`<body style="margin:0;background:#000;display:grid;grid-template-columns:repeat(${cols},${width}px)">` + pics.map(([b, d]) => `<div style="position:relative;height:${height}px"><img src="${d}" style="display:block"><b style="position:absolute;left:6px;top:4px;font:700 22px sans-serif;color:#fff;text-shadow:0 0 4px #000">${b.toFixed(2)}</b></div>`).join(''))
await sheet.screenshot({ path: out }); for (const e of new Set(errors)) console.log('ERROR ' + e); await s.close(); process.exit(errors.length ? 1 : 0)
