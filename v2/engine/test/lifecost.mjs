// What ambient life costs: the same view with and without it, taken in turns so that other programs on the GPU hit both alike.
//   node test/lifecost.mjs [route] [query]        CPU: time inside kb_draw + kb_life_step; GPU: 30 frames submitted back to back
import { open, visit } from './lib.mjs'
const s = await open({}), [route = 'volt/titan/neon_heights', q = '', base = '1', test = '0'] = process.argv.slice(2)      // base, test: 1 off, 2 without weather, 4 without traffic and people
const { page, errors } = await visit(s.browser, `${s.server.url}/fight/${route}?shot=160&hud=0&life=20&${q}`, { init: () => { const f = GPUAdapter.prototype.requestDevice; GPUAdapter.prototype.requestDevice = async function (d) { return (window.__device = await f.call(this, d)) } } })
const r = await page.evaluate(async (mode) => {
  const m = kb.m, out = [[], []], cpu = [[], []], N = 30
  for (let k = 0; k < 40; k++) for (const off of k & 1 ? [0, 1] : [1, 0]) {
    m._kb_life(1, 0, mode[off]); m._kb_draw(1 / 60); await __device.queue.onSubmittedWorkDone(); const a = performance.now()
    for (let i = 0; i < N; i++) { if (!(mode[off] & 1)) m._kb_life_step(1 / 60); m._kb_draw(1 / 60) }
    const b = performance.now(); await __device.queue.onSubmittedWorkDone(); out[off].push((performance.now() - a) / N); cpu[off].push((b - a) / N)
  }
  const pick = (a) => { a.sort((x, y) => x - y); return [a[0], a[a.length >> 2], a[a.length >> 1]] }
  return { on: pick(out[0]), off: pick(out[1]), cpuOn: pick(cpu[0]), cpuOff: pick(cpu[1]) }
}, [Number(test), Number(base)])
const t = (a) => a.map((v) => v.toFixed(3)).join('  '), d = (a, b) => t(a.map((v, i) => v - b[i]))
console.log(`ms per frame          fastest  quarter  median\nframe with life       ${t(r.on)}\nframe without         ${t(r.off)}\n  difference          ${d(r.on, r.off)}\nCPU with life         ${t(r.cpuOn)}\nCPU without           ${t(r.cpuOff)}\n  difference          ${d(r.cpuOn, r.cpuOff)}`)
for (const e of new Set(errors)) console.log('ERROR ' + e); await s.close(); process.exit(0)
