// Runs in the browser. The same fight with v1's sounds: audio.js from the repository root, unchanged, driven by a port of tick()
// in game.js and of spill()/wreckage() in arena.js. Only the clock differs from v1: 30 ticks per second, as in v2, so that both versions run in step.
import { ROSTER } from '../runtime/director.js'
import { TICK, random } from '../runtime/core.js'
import { Clock, brawler, scripted } from '../test/clock.js'
const RATE = 48000, bytes = await (await fetch('/fight.wasm')).arrayBuffer(), ARENAS = ['neon_heights', 'sunset_shrine', 'ironworks', 'earthrise', 'lost_circuit']
window.v1fight = async (fight, name) => {
  const make = async () => { const sim = (await WebAssembly.instantiate(bytes)).instance.exports; return new Clock(sim, { ...fight, fighters: fight.fighters.map((n) => ROSTER.indexOf(n)), online: !fight.players.includes('cpu') && fight.difficulty !== -1 }) }
  const players = () => fight.players.map((p, i) => (p === 'brawl' ? brawler(random((fight.seed ?? 1) * 97 + i), i) : scripted(p)))
  let ticks = 0; { const c = await make(), p = players(); while (!c.over && ticks < 6000) { const k = c.delay > 1 ? [0, 0] : p.map((f) => f(c.g, ticks)); c.tick(...k); ticks++ } }
  const stay = Math.random; { const r = random(7); Math.random = r }
  const ctx = new OfflineAudioContext(2, Math.round((ticks * TICK + 1.5) * RATE), RATE), mix = new window.V1(ctx), clock = await make(), input = players(), g = clock.g, bot = (i) => g.subarray(8 + 19 * i, 27 + 19 * i), stage = ARENAS.indexOf(fight.arena), spills = []
  let k = 0, event = g[3], focus = 0
  const cue = (n, b, part = -1) => mix.cue(n, b ? Math.tanh((b[0] - focus) * 0.35) : 0, b?.[11] || 0, part)
  const step = () => {
    const [p, c] = [bot(0), bot(1)], was = [p, c].map((b) => [b[4], b[1]]), wear = Float32Array.from([...g.subarray(55, 61), ...g.subarray(69, 75)]), waiting = clock.delay, result = g[2]
    focus = (p[0] + c[0]) / 2
    if (k === 0) cue('ready')
    const moved = clock.tick(...(clock.delay > 1 ? [0, 0] : input.map((f) => f(g, k)))); k++
    if (moved && waiting === 1) cue('fight')
    if (moved) {
      ;[p, c].forEach((b, i) => {
        const [act, y] = was[i]
        if (b[4] !== act || ((b[4] === 5 || b[4] === 8) && !b[5] && !g[1])) { if (!(b[4] === 27 && b[5] > 0) && ((b[4] >= 5 && b[4] <= 10) || b[4] === 15 || (b[4] >= 26 && b[4] <= 29))) cue(b[4] === 29 ? 'backfist' : 'swing', b); if (b[4] === 2 && !y) cue('jump', b) }
        if (!b[1] && y > 0) cue([12, 30].includes(act) ? 'floor' : 'land', b)
        if (!g[2] && b[3] <= 52.5 && (-clock.delay + b[11] * 37) % 103 === 0) cue('short', b)
      })
      if (p[4] === 16 && was[0][0] !== 16) cue('special', p); if (c[4] === 16 && was[1][0] !== 16) cue('special', c)
      if (g[2] && !result) cue('ko', g[2] === 1 ? c : p)
      if (g[2] && p[5] === 25) cue(['', 'win', 'loss', 'draw'][g[2]], g[2] === 2 ? c : p)
      if (event !== g[3]) {
        event = g[3]; const v = 1 - g[7], victim = v ? c : p; let part = -1
        if (g[6] !== 1) {
          const lost = [0, 1, 2].findIndex((i) => g[69 + 3 * v + i] >= 32 && wear[6 + 3 * v + i] < 32), broke = lost >= 0 ? lost + 3 : [0, 1, 2].findIndex((i) => g[55 + 3 * v + i] >= (i === 2 ? 26 : 28) && wear[3 * v + i] < (i === 2 ? 26 : 28)); part = broke
          const height = victim[1] + (broke === 3 ? 1.72 : broke === 2 || broke >= 4 ? 0.49 : broke >= 0 ? 1.39 : g[5] - victim[1]), module = broke !== 3 && broke !== 2 && (broke >= 0 || !victim[3])
          if (module) { const vy = 0.3 + Math.random() * 4; spills.push({ at: k + Math.round(((vy + Math.sqrt(vy * vy + 18 * height)) / 9) * 60), b: [victim[0], , , , , , , , , , , victim[11]] }) }
        }
        if (part >= 0) cue('break', victim, part)
        cue(g[46] === 1 ? 'perfect' : g[6] === 1 ? 'block' : g[6] === 7 ? 'throw' : g[6] === 9 ? 'sweep' : g[6] === 28 ? 'headbutt' : g[6] === 15 ? 'launcher' : [5, 8, 26].includes(g[6]) ? 'jab' : 'slam', g[7] ? c : p)
      }
    }
    for (let i = spills.length - 1; i >= 0; i--) if (spills[i].at <= k) { cue('debris', spills[i].b); spills.splice(i, 1) }
    mix.schedule(!g[2] ? stage : -1, Math.min(p[3], c[3]) < 46)
  }
  // Music looks 0.105 s ahead, so it needs a call between two ticks at the latest every 0.1 s; ticks are 0.033 s apart.
  const at = (n) => (Math.ceil((n * TICK * RATE) / 128) * 128) / RATE, next = () => { if (k < ticks) ctx.suspend(at(k)).then(() => { step(); next(); ctx.resume() }) }
  next(); const b = await ctx.startRendering(); Math.random = stay
  const pcm = new Float32Array(b.length * 2); for (let ch = 0; ch < 2; ch++) b.getChannelData(ch).forEach((v, i) => (pcm[2 * i + ch] = v)); await fetch('/save/' + name + '.f32', { method: 'POST', body: pcm }); return { seconds: b.duration, ticks }
}
window.v1ready = true
