// Pictures from the running engine: BRASS against VOLT in Neon Heights.
//   node engine_shots.mjs OUT_DIR ENGINE_DIR name[@tick]...
// ENGINE_DIR: private copy of v2/engine with brass.kbm and neon_heights.kbe cooked into its assets.
const [out, eng, ...want] = process.argv.slice(2)
const { open, visit, info } = await import(eng + '/test/lib.mjs')
const S = {
  arena: { t: 60 },
  arena_far: { t: 60, cam: [-.2, 1.25, 3.4, -.9, 1.02, 0, 40] },
  arena_front: { t: 60, cam: [1.7, 1.5, 2.6, -1.3, 1.02, 0, 38] },
  arena_kick: { t: 78, input: '0:2,40:0,62:32,66:0' }, arena_jab: { t: 74, input: '0:2,40:0,62:16,66:0' },
  arena_damage: { t: 90, wear: [[0, 30, 0], [16, 5, 28]], parts: [[0, 0, 0], [0, 0, 0]], hp: [60, 40] },
}
const s = await open()
for (const n of want) {
  const [k, t] = n.split('@'), q = { ...S[k] }; if (t) q.t = Number(t)
  const u = new URLSearchParams({ shot: '1', intro: '0', hud: '0' }); if (q.input) u.set('input', q.input); if (q.cam) u.set('cam', q.cam.join(','))
  const { page, context, errors } = await visit(s.browser, `${s.server.url}/fight/brass/volt/neon_heights?${u}`)
  await page.evaluate(async (q) => {
    const m = window.kb.m; await window.kb.goto(q.t)
    if (q.wear) { const f = Float32Array.from(window.kb.state()); q.wear.flat().forEach((v, i) => { f[55 + i] = v }); q.parts.flat().forEach((v, i) => { f[69 + i] = v }); q.hp.forEach((v, i) => { f[11 + 19 * i] = v }); window.kb.resume(f, 0, false) }
    for (let i = 0; i < (q.wear ? 150 : 12); i++) { m._kb_draw(1 / 60); await new Promise(requestAnimationFrame) }
    return 0
  }, q)
  await page.screenshot({ path: `${out}/${n.replace('@', '_')}.png` })
  const i = await info(page); console.log(n, JSON.stringify({ triangles: i?.triangles, draws: i?.draws, gpu: i?.gpuSpanMs, downloaded: i?.downloaded, gpuErrors: i?.gpuErrors?.length }), [...new Set(errors)].join(' | ').slice(0, 400))
  await context.close()
}
await s.close(); process.exit(0)
