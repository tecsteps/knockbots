#!/usr/bin/env node
// Renders the robot voices through the shipped runtime, scene by scene, and the same scenes with v1's audio.js.
//   node render.mjs [--content ../dist] [--out ../review] [--scenes a,b] [robot ...]     scenes: idle joints steps jump strikes faults power demo rest
// The state parameters are scripted here instead of coming from fight.wasm, so that every robot performs
// exactly the same movements ('demo' excepted). No reverb, machines bus only, one common gain for all v2 files.
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { launch, open, serve } from '../../../test/browser.mjs'
const here = fileURLToPath(new URL('.', import.meta.url)), a = process.argv.slice(2), opt = (k, d) => { const i = a.indexOf('--' + k); return i < 0 ? d : a.splice(i, 2)[1] }
const pack = resolve(here, opt('content', '../dist')), out = resolve(here, opt('out', '../review')), scenes = opt('scenes', '').split(',').filter(Boolean)
const ROSTER = ['volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx'], robots = a.length ? a : ROSTER
const tmp = join(out, '.raw'); mkdirSync(tmp, { recursive: true })
const server = await serve({ pack, out: tmp }), browser = await launch('chrome'), { page, errors } = await open(browser, server.url)
await page.addScriptTag({ content: readFileSync(join(here, '../../../../../audio.js'), 'utf8') + '\nwindow.ArcadeAudio = ArcadeAudio' })

await page.evaluate(async () => {
  const { GameAudio } = await import('/runtime/index.js'), { resolve } = await import('/runtime/content.js'), R = 48000
  const text = await (await fetch('/pack/content.json')).text()
  const bump = (t, a, b, up = 0.25) => { const u = (t - a) / (b - a); return u <= 0 || u >= 1 ? 0 : u < up ? (u / up) ** 1.5 : 1 - (u - up) / (1 - up) }
  // scene: seconds, params(t) -> what changes, events [[t, name, params, tags]]
  const { TICK } = await import('/runtime/core.js'), F = 60 * TICK                       // 2 while the game runs at half speed
  const walk = (t) => ({ leg: 0.4 + 0.2 * Math.abs(Math.sin((t / TICK) * 0.24)), load: 0.3, speed: 1 }), steps = (from, n) => Array.from({ length: n }, (_, i) => [from + i * 0.218 * F, 'step', { energy: 0.45 }])
  const hit = (t, move, lead, energy, limb) => [[t, 'attack.' + move, { energy, lead }, { move, limb }], [t, 'step.push', { energy: 0.2 + energy * 0.55 }], [t + lead, 'swing.' + move, { energy }, { move, limb }]]
  const blows = [[0.4, 'jab', 0.167, 0.26, 'arm'], [1.2, 'jab', 0.167, 0.26, 'arm'], [2.1, 'upper', 0.3, 0.57, 'arm'], [3.4, 'boot', 0.4, 0.61, 'leg'], [4.9, 'roundhouse', 0.567, 0.78, 'leg'], [6.7, 'signature', 0.467, 0.8, 'arm']], back = { jab: 0.4, upper: 0.63, boot: 0.6, roundhouse: 0.8, signature: 0.85 }
  const S = {
    idle: { s: 4, p: () => ({}) },
    rest: { s: 30, wet: true, p: () => ({}) },                                                          // long idle, only on request (--scenes rest)
    joints: { s: 6, p: (t) => { const arm = Math.max(bump(t, 0.3, 1.9, 0.6), bump(t, 2.2, 2.5), bump(t, 2.6, 2.9)), leg = Math.max(bump(t, 3.1, 4.7, 0.6), bump(t, 4.9, 5.3)); return { arm, leg, load: Math.max(0.08, 0.75 * arm, 0.85 * leg) } } },
    steps: { s: 5.4, p: (t) => (t < 4.6 ? walk(t) : {}), e: steps(0.1, 11) },
    jump: { s: 5.6, p: (t) => ((t > 0.3 && t < 1.5) || (t > 3 && t < 4.2) ? { leg: 0.3, load: 0.2 } : (t >= 1.5 && t < 1.8) || (t >= 4.2 && t < 4.5) ? { leg: 0.6, load: 0.6 } : {}), e: [[0.3, 'jump', { energy: 0.6 }], [1.5, 'land', { energy: 0.65 }], [3, 'jump', { energy: 0.6 }], [4.2, 'land', { energy: 0.8 }]] },
    strikes: { s: 8.6, p: (t) => { let v = 0, l = 0, a = 0; for (const [at, move, lead, en, limb] of blows) { const g = t < at ? 0 : t < at + lead ? 0.25 + (0.75 * (t - at)) / lead : t < at + lead + 0.16 ? 0.5 : Math.max(0, 0.45 * Math.sin(Math.PI * Math.min(1, (t - at - lead - 0.16) / back[move]))); v = Math.max(v, g * (0.5 + en * 0.77)); if (limb === 'arm') a = Math.max(a, g); else l = Math.max(l, g) } return { load: Math.max(0.08, Math.min(1, v)), arm: Math.max(0.04, a), leg: Math.max(0.04, l) } }, e: blows.flatMap((b) => hit(...b)) },
    faults: { s: 8.5, p: (t) => ({ hp: 0.15, damage: 0.88, critical: 1, wear: 1, lost: 2, ...(t > 1.5 && t < 5 ? walk(t) : t > 6 ? { arm: bump(t, 6, 7.4), load: Math.max(0.08, bump(t, 6, 7.4)) } : {}) }), e: [[0.2, 'damage.critical', { energy: 0.8 }], ...steps(1.5, 8).map((e) => [...e, { limp: 'yes' }])] },
    power: { s: 9, p: (t) => (t < 2.6 ? { fight: 0 } : t > 5 ? { alive: 0, over: 1, fight: 0, load: 0, arm: 0, leg: 0 } : {}), e: [[0.1, 'intro', { energy: 0.7 }], [5, 'ko', { energy: 1.2 }]] },
  }
  // A turn of free sparring for listening: order and pauses differ per robot, moves and lengths are the engine's. With arena reverb.
  const demo = (robot) => { let q = [...robot].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7); const rnd = () => ((q = (q * 1103515245 + 12345) % 2147483648) / 2147483648), e = [], w = []; let t = 1.6 + rnd()
    const strike = (move, lead, en, limb) => { e.push(...hit(t, move, lead, en, limb)); w.push([t, lead, en, limb, back[move]]); t += lead + 0.16 + back[move] + 0.25 + 0.5 * rnd() }
    const acts = [() => { const n = 3 + Math.floor(rnd() * 4); e.push(...steps(t + 0.2, n)); w.push([t, t + n * 0.436, 'walk']); t += n * 0.436 + 0.5 }, () => { strike('jab', 0.167, 0.26, 'arm'); t -= 0.5; strike('upper', 0.3, 0.57, 'arm') }, () => strike('roundhouse', 0.567, 0.78, 'leg'), () => strike('signature', 0.467, 0.8, 'arm'), () => { e.push([t, 'jump', { energy: 0.6 }], [t + 1.2, 'land', { energy: 0.75 }]); w.push([t, t + 1.2, 'air']); t += 2.2 }]
    for (let i = acts.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [acts[i], acts[j]] = [acts[j], acts[i]] } acts.forEach((f) => f())
    return { s: Math.min(20, t + 0.8), wet: true, e, p: (x) => { let v = 0.08, a = 0.04, l = 0.04; for (const [at, lead, en, limb, b] of w) { if (en === 'walk') { if (x > at && x < lead) { const k = walk(x - at); l = Math.max(l, k.leg); v = Math.max(v, k.load) } continue } if (en === 'air') { if (x > at && x < lead) { l = Math.max(l, 0.3); v = Math.max(v, 0.2) } else if (x >= lead && x < lead + 0.3) { l = v = 0.6 } continue }
      const g = x < at ? 0 : x < at + lead ? 0.25 + (0.75 * (x - at)) / lead : x < at + lead + 0.16 ? 0.5 : Math.max(0, 0.45 * Math.sin(Math.PI * Math.min(1, (x - at - lead - 0.16) / b))); v = Math.max(v, g * (0.5 + en * 0.77)); if (limb === 'arm') a = Math.max(a, g); else l = Math.max(l, g) } return { load: Math.min(1, v), arm: a, leg: l } } } }
  window.SCENES = [...Object.keys(S).filter((k) => k !== 'rest'), 'demo']
  const save = async (name, buf) => { const L = buf.getChannelData(0), Q = buf.getChannelData(1); await fetch('/save/' + name + '.f32', { method: 'POST', body: Float32Array.from(L, (v, i) => (v + Q[i]) / 2) }) }
  window.v2 = async (robot, name, file) => {
    const sc = name === 'demo' ? demo(robot) : S[name], c = JSON.parse(text), ctx = new OfflineAudioContext(2, Math.round(sc.s * R), R); if (!sc.wet) for (const b of Object.values(c.mix.buses)) b.send = -96; c.mix.buses.machines.gain = 0
    const log = [], audio = new GameAudio({ base: '/pack/', content: c, context: ctx, seed: 3 + [...robot].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7) % 9973, log: (e) => log.push(e) }); await audio.init(); await audio.prepare({ fighters: [robot, robot], arena: 'default' })
    const mass = audio.robots[0].mass, side = { load: 0.08, arm: 0.04, leg: 0.04, torso: 0.05, speed: 0, x: 0, y: 0, height: 0, air: 0, hp: 1, damage: 0, critical: 0, wear: 0.06, lost: 0, guard: 0, strain: 0, charge: 0, ready: 0, chill: 0, hurt: 0, alive: 1, mass, serial: 0, hits: 0, wave: 0 }, base = { ...side }, world = { time: 1, slow: 0, frozen: 0, distance: 2, clock: 1, low: 0, intensity: 0, over: 0, fight: 1 }, w0 = { ...world }
    audio.layers.set(0, audio.robots[0].loops); const events = [...(sc.e || [])].sort((a, b) => a[0] - b[0]); let k = 0
    const picture = () => { const t = ctx.currentTime + 0.004, at = k / 60, p = sc.p(at); for (const [q, v] of Object.entries({ ...w0, ...base, ...p })) if (q in w0) world[q] = v; else if (['arm', 'leg', 'load', 'torso'].includes(q)) side[q] += (v - side[q]) * (1 - Math.exp(-1 / 60 / (v > side[q] ? 0.02 : 0.09))); else side[q] = v
      while (events.length && events[0][0] <= at + 0.0084) { const [, n, params, tags = {}] = events.shift(); if (/^attack/.test(n)) side.serial++; const e = { name: n, side: 0, tick: 0, x: 0, y: 1, params: { mass, ...params }, tags: { robot, other: robot, floor: 'concrete', ...(n === 'step' && { limp: 'no' }), ...tags } }; for (const id of resolve(c, n, e.tags, 'default')) audio.voices.play(id, e, t, side, world) }
      audio.voices.frame(t, [side, side]); audio.layers.frame(t, 1 / 60, [side, side], world); audio.mixer.sweep(t); k++ }
    const next = () => { const when = (Math.ceil((k / 60) * R / 128) * 128) / R; if (when < sc.s - 0.01) ctx.suspend(when).then(() => { picture(); next(); ctx.resume() }) }
    next(); await save(file, await ctx.startRendering()); return { ...audio.voices.stats, voices: log.filter((v) => v.type === 'voice').map((v) => `${v.t.toFixed(2).padStart(6)} s  ${v.event.padEnd(18)} ${v.clip.padEnd(20)} ${v.db.toFixed(1).padStart(6)} dB  rate ${v.rate}`) }
  }
  // v1 has no idle, no joints and no footsteps. What it plays for the same moments:
  const V1 = { jump: { s: 5.6, e: [[0.3, 'jump'], [1.5, 'land'], [3, 'jump'], [4.2, 'land']] }, strikes: { s: 8.6, e: blows.map(([t, m]) => [t, m === 'signature' ? 'special' : 'swing']) }, faults: { s: 4, e: [[0.2, 'short'], [1.9, 'short'], [3.2, 'short']] }, power: { s: 9, e: [[0.1, 'pick'], [5, 'ko']] } }
  window.v1 = async (voice, name, file) => { const sc = V1[name]; if (!sc) return null; const ctx = new OfflineAudioContext(2, sc.s * R, R), m = new window.ArcadeAudio(ctx); let s = 7; Math.random = () => ((s = (s * 16807) % 2147483647) / 2147483647); for (const [t, cue] of sc.e) ctx.suspend((Math.round((t * R) / 128) * 128) / R).then(() => { m.cue(cue, 0, voice); ctx.resume() }); await save(file, await ctx.startRendering()); return 1 }
})
const wav = (raw, dst, db) => { execFileSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'f32le', '-ar', '48000', '-ac', '1', '-i', join(tmp, raw + '.f32'), '-af', `volume=${db}dB`, '-c:a', 'pcm_s16le', '-fflags', '+bitexact', '-flags:a', '+bitexact', dst]) }
for (const r of robots) { mkdirSync(join(out, r), { recursive: true }); let note = ''
  for (const s of scenes.length ? scenes : await page.evaluate(() => window.SCENES)) {
    const st = await page.evaluate(([r, s]) => window.v2(r, s, r + '_' + s), [r, s]); wav(`${r}_${s}`, join(out, r, `${s}_v2.wav`), 0); if (s === 'demo') writeFileSync(join(out, r, 'demo.voices.txt'), st.voices.join('\n') + '\n'); note += ` ${s}:${st.played}${st.missing ? ' MISSING ' + st.missing : ''}`
    if (await page.evaluate(([v, s, f]) => window.v1(v, s, f), [ROSTER.indexOf(r), s, r + '_v1'])) wav(r + '_v1', join(out, r, `${s}_v1.wav`), 0)
  }
  console.log(r + note)
}
await browser.close(); server.close(); rmSync(tmp, { recursive: true }); if (errors.length) { console.error(errors.join('\n')); process.exit(1) }
