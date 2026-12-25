// Pictures from the running engine: ANUBIS against ANUBIS in Neon Heights.
//   node engine_shots.mjs OUT_DIR ENGINE_DIR name[@tick]...
// ENGINE_DIR: private copy of v2/engine with anubis.kbm and neon_heights.kbe cooked into its assets.
const [out, eng, ...want] = process.argv.slice(2)
const { open, visit, info } = await import(eng + '/test/lib.mjs')
const S = {
  arena: { t: 60 },
  well_up: { t: 70, input: '0:0,60:256,64:0' }, well: { t: 76, input: '0:0,60:256,64:0' }, well_pull: { t: 83, input: '0:0,60:256,64:0' }, boot: { t: 74, input: '0:2,40:0,62:32,66:0' }, bo_well: { t: 76, input: '0:0,60:256,64:0', arena: 'blackout' },
  bo_far: { t: 60, arena: 'blackout' }, bo_front: { t: 60, arena: 'blackout', cam: [1.7, 1.5, 2.6, -1.3, 1.02, 0, 38] }, bo_head: { t: 60, arena: 'blackout', cam: [.35, 1.7, 1.6, -1.3, 1.72, 0, 22] },
  arena_far: { t: 60, cam: [-.2, 1.25, 3.4, -.9, 1.02, 0, 40] },
  beaten: { t: 900, who: 'volt/anubis', input: Array.from({ length: 60 }, (_, i) => `${i * 45}:2,${i * 45 + 30}:32,${i * 45 + 34}:0`).join(',') },       // Volt kicks until he falls
  idle_pour: { t: 262, dt: 0, cam: [-.6, 1.55, 2.3, -1.25, 1.15, 0, 34] }, walk: { t: 30, input: '0:2' }, block: { t: 70, input: '0:0,40:128' }, boblk: { t: 60, arena: 'blackout', cam: [-.6, 1.55, 2.3, -1.25, 1.15, 0, 34] }, boot_side: { t: 78, input: '0:2,40:0,62:32,66:0', cam: [-1.0, 1.25, 3.6, -.7, 1.0, 0, 42] },
  arena_front: { t: 60, cam: [1.7, 1.5, 2.6, -1.3, 1.02, 0, 38] },
  arena_kick: { t: 78, input: '0:2,40:0,62:32,66:0' }, arena_jab: { t: 74, input: '0:2,40:0,62:16,66:0' },
  duel_worn: { t: 60, cam: [1.7, 1.5, 2.6, -1.3, 1.02, 0, 38], hp: [20, 20], full: 1 },
  duel_half: { t: 60, cam: [1.7, 1.5, 2.6, -1.3, 1.02, 0, 38], hp: [75, 75], full: 1 },
  fightcam_worn: { t: 60, hp: [20, 150], full: 1 },
  fightcam_new: { t: 60 },
  blackout: { t: 60, arena: 'blackout' }, ironworks: { t: 60, arena: 'ironworks' },
  close: { t: 60, cam: [1.1, 1.5, 2.2, -1.35, 1.25, 0, 30] }, head: { t: 60, cam: [.35, 1.7, 1.6, -1.3, 1.72, 0, 22] },
  mirror: { t: 60, who: 'anubis/anubis' },
  shrine: { t: 60, arena: 'sunset_shrine', cam: [1.7, 1.5, 2.6, -1.3, 1.02, 0, 38] },
  stump_arm: { t: 60, cam: [-2.9, 1.7, 1.5, -1.4, 1.45, .1, 30], hp: [30, 150], full: 1, lost: 56 },
  stump_leg: { t: 60, cam: [-2.6, 1.0, 1.7, -1.35, .95, .1, 30], hp: [30, 150], full: 1, lost: 71 },
  lod_far: { t: 60, cam: [-.2, 1.25, 3.4, -.9, 1.02, 0, 40] },
  lost_arm: { t: 60, cam: [-.6, 1.55, 2.3, -1.25, 1.15, 0, 34], hp: [30, 150], full: 1, lost: 56 },
  lost_leg: { t: 60, cam: [-.6, 1.25, 2.3, -1.25, .95, 0, 34], hp: [30, 150], full: 1, lost: 71 },
  lost_head: { t: 60, cam: [-.2, 1.75, 2.2, -1.25, 1.45, 0, 34], hp: [30, 150], full: 1, lost: 69 },
  arena_damage: { t: 90, wear: [[0, 30, 0], [16, 5, 28]], parts: [[0, 0, 0], [0, 0, 0]], hp: [60, 40] },
}
const s = await open()
for (const n of want) {
  const [k, t] = n.split('@'), q = { ...S[k] }; if (t) q.t = Number(t)
  const u = new URLSearchParams({ shot: '1', intro: '0', hud: '0' }); if (q.input) u.set('input', q.input); if (q.cam) u.set('cam', q.cam.join(','))
  const { page, context, errors } = await visit(s.browser, `${s.server.url}/fight/${q.who || "anubis/volt"}/${q.arena || 'neon_heights'}?${u}`)
  if (!await page.evaluate(() => !!window.kb?.m)) { console.log(n, "engine did not start", errors.join(" | ").slice(0, 1500)); await context.close(); continue }
  await page.evaluate(async (q) => {
    const m = window.kb.m; await window.kb.goto(q.t)
    if (q.wear) { const f = Float32Array.from(window.kb.state()); q.wear.flat().forEach((v, i) => { f[55 + i] = v }); q.parts.flat().forEach((v, i) => { f[69 + i] = v }); q.hp.forEach((v, i) => { f[11 + 19 * i] = v }); window.kb.resume(f, 0, false) }
    if (q.full) { const f = Float32Array.from(window.kb.state()); q.hp.forEach((v, i) => { f[11 + 19 * i] = v }); if (q.lost != null) f[q.lost] = 34; window.kb.resume(f, 0, false); }
    for (let i = 0; i < (q.wear || q.full ? 150 : 12); i++) { m._kb_draw(q.dt ?? 1 / 60); await new Promise(requestAnimationFrame) }
    return 0
  }, q)
  await page.screenshot({ path: `${out}/${n.replace('@', '_')}.png` })
  const i = await info(page); console.log(n, JSON.stringify({ triangles: i?.triangles, draws: i?.draws, gpu: i?.gpuSpanMs, downloaded: i?.downloaded, gpuErrors: i?.gpuErrors?.length }), [...new Set(errors)].join(' | ').slice(0, 400))
  await context.close()
}
await s.close(); process.exit(0)
