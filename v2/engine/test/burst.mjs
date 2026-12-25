// Cost of a frame when the GPU is kept busy: node test/burst.mjs [query ...]
//   node test/burst.mjs tier=medium tier=low "tier=medium&hook=1"
// Submits 40 frames back to back, waits for the queue, repeats, and prints the
// fastest repeat per frame. Other programs may share the GPU, so a value is an
// upper bound for this machine and says nothing about another one.
import { open, visit } from './lib.mjs'
const s = await open({}), sets = process.argv.slice(2)
for (const q of sets.length ? sets : ['tier=phone', 'tier=low', 'tier=medium', 'tier=high']) {
  const { page, errors, context } = await visit(s.browser, `${s.server.url}/fight/volt/ronin/testbay?shot=140&hud=0&${q}`, { width: 1920, height: 1080,
    init: () => { const f = GPUAdapter.prototype.requestDevice; GPUAdapter.prototype.requestDevice = async function (d) { return (window.__device = await f.call(this, d)) } } })
  const r = await page.evaluate(async () => {
    const t = []
    for (let k = 0; k < 12; k++) {
      await __device.queue.onSubmittedWorkDone(); const a = performance.now()
      for (let i = 0; i < 40; i++) kb.m._kb_draw(1 / 60)
      await __device.queue.onSubmittedWorkDone(); t.push((performance.now() - a) / 40)
    }
    t.sort((x, y) => x - y); return [t[0], t[6], t[11], kb.info().width, kb.info().height]
  })
  console.log(`${q.padEnd(28)} ${r[3]}x${r[4]}  ms per frame, contended: fastest ${r[0].toFixed(2)}, median ${r[1].toFixed(2)}, slowest ${r[2].toFixed(2)}${errors.length ? '  ERRORS ' + errors.join(' ') : ''}`)
  await context.close()
}
await s.close(); process.exit(0)
