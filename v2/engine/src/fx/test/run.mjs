// node src/fx/test/run.mjs [--only NAME] : effects in the browser, no pictures kept.
// Checks: no GPU or console error, every effect really draws, two runs of one
// address give the same pixels, the density slider works, the pool empties.
// 960x540 pictures use the phone reduction, so counts are about half of 1080p.
import { createHash } from 'node:crypto'
import { open, visit, info } from '../../../test/lib.mjs'
const at = process.argv.indexOf('--only'), only = at > 0 ? process.argv[at + 1] : '', sha = (b) => createHash('sha256').update(b).digest('hex').slice(0, 12)
const s = await open(); let failed = 0; const NAMES = ['volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx']
async function test(name, f) { if (only && !name.includes(only)) return; try { console.log(`ok    ${name}  ${await f()}`) } catch (e) { failed++; console.log(`FAIL  ${name}\n      ${e.message || e}`) } }
const must = (v, m) => { if (!v) throw Error(m) }
async function run(who, q, ticks, { fx, shot, size = [960, 540] } = {}) {
  const { page, errors, context } = await visit(s.browser, `${s.server.url}/fight/${who}/testbay?${new URLSearchParams({ hud: 0, shot: ticks[0], ...q })}`, { width: size[0], height: size[1] })
  const peak = [0, 0, 0]; let last = []
  if (fx) await page.evaluate((v) => kb.m._kb_fx_options(...v), fx)
  for (let t = ticks[0]; t <= ticks[1]; t++) { last = await page.evaluate(async (t) => { await kb.goto(t); return [0, 1, 2].map((i) => kb.m._kb_fx_count(i)) }, t); last.forEach((v, i) => { peak[i] = Math.max(peak[i], v) }) }
  const png = shot ? sha(await page.screenshot()) : '', i = await info(page); errors.push(...(i?.gpuErrors || [])); await context.close()
  must(!errors.length && !i.errors, errors.join('\n') || i.errors + ' GPU errors'); return { peak, last, png }
}
const near = '112:2,148:0,152:256'
for (const n of NAMES) await test('signature ' + n, async () => { const { peak } = await run(n + '/' + (n === 'ronin' ? 'volt' : 'ronin'), { input: near }, [150, 190]); must(peak[0] > 60, 'only ' + peak[0] + ' particles'); return `${peak[0]} particles, ${peak[1]} draws` })
for (const [n, q, a, b] of [['kick', { input: '112:2,148:0,152:32' }, 150, 180], ['perfect guard', { difficulty: 3, seed: 1, input: '111:2,126:0,138:136' }, 136, 160], ['clash', { difficulty: 3, seed: 9, input: '111:2,132:16,136:0,138:24,143:0,145:26,148:2,150:64,157:0,159:16,164:0' }, 160, 180]]) await test(n, async () => { const { peak } = await run('volt/ronin', q, [a, b]); must(peak[0] > 20, 'only ' + peak[0] + ' particles'); return `${peak[0]} particles, ${peak[1]} draws` })
await test('losses and knock-out', async () => { const { peak } = await run('viper/onyx', { difficulty: 3, seed: 3 }, [960, 1240]); must(peak[0] > 100, 'only ' + peak[0]); return `${peak[0]} particles, ${peak[1]} draws, ${peak[2]} bursts` })
await test('same address, same pixels', async () => { const a = await run('titan/ronin', { input: near }, [170, 186], { shot: true }), b = await run('titan/ronin', { input: near }, [170, 186], { shot: true }); must(a.png === b.png, a.png + ' and ' + b.png); return a.png })
await test('density slider thins particles', async () => { const a = await run('volt/ronin', { input: near }, [150, 175]), b = await run('volt/ronin', { input: near }, [150, 175], { fx: [0, 0, 0] }); must(b.peak[0] < a.peak[0] * .6, /* bursts of 4 or fewer stay whole */ `${a.peak[0]} to ${b.peak[0]}`); return `${a.peak[0]} to ${b.peak[0]} particles` })
await test('pool empties after a fight pause', async () => { const { last, peak } = await run('halo/ronin', { input: near }, [150, 520]); must(last[0] < peak[0] / 4, `peak ${peak}, still ${last}`); return `peak ${peak.join(' ')}, 5 s later ${last.join(' ')}` })
await Promise.race([s.close(), new Promise((r) => setTimeout(r, 8000))]); console.log(failed ? failed + ' failed' : 'all passed'); process.exit(failed ? 1 : 0)
