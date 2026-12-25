// A robot that moves outside a fight is heard as in one: his steps, drives, valves and small parts, from the packs and definitions of the fights.
//   const m = new Moves({ ctx, out, robot: 'volt', floor: 'concrete' }); await m.load()
//   m.frame(bot, dt)                once per picture, after the pose is drawn. bot: { bones, rest, root } as in ui/app/stage.js. Teleports and pauses are allowed
//   lid: false                  somebody else lets his lids click (home/runtime/eye.js)
//   land: false                 somebody else plays the landing of a real jump (ui/app/dojo/knocks.js); a short hop between two steps stays a step
//   m.near(metres)              how far the camera is from him: the closer, the louder, up to 5 dB over the farthest it has been
//   m.duck(-6, 0.2)                 something more important sounds; m.level(v) volume 0..1; m.stop() he is gone or switched off; m.log = (e) => {}
import { Bank } from './bank.js'
import { RATE, clamp, gain, random } from './core.js'
import { expand, resolve, takes } from './content.js'
import { Layers } from './layers.js'
import { impulse } from './mixer.js'
import { Bones, Motion } from './motion.js'
import { Space } from './space.js'
import { Voices } from './voices.js'
const GO = { arm: 0, leg: 0, torso: -1, head: -5 }
const contents = {}, content = (base) => (contents[base] ??= fetch(base + 'content.json').then((r) => { if (!r.ok) throw Error('sound ' + r.status); return r.json() }).then(expand).catch((e) => { delete contents[base]; throw e }))

export class Moves {
  constructor({ ctx, out, robot, floor = 'concrete', base = '/audio/fight/', gain: db = 0, wet = -14, land = true, lid = true, seed, data }) {
    Object.assign(this, { ctx, robot, floor, base, land, lid, data }); this.rng = random(seed ?? (Math.random() * 2 ** 32) >>> 0); this.motion = new Motion(); this.on = false; this.count = 0; this.heard = {}
    const node = (v = 1, to) => { const g = ctx.createGain(); g.gain.value = v; if (to) g.connect(to); return g }
    this.db = db; this.out = node(1, out); this.vol = node(gain(db), this.out); this.dip = node(1, this.vol); this.node = node; this.wet = wet
  }
  // Only the clips this robot needs to move are decoded; the files are the ones the next fight wants anyway.
  async load() {
    const c = this.data ?? (await content(this.base)), r = c.robots[this.robot], S = c.sounds, ids = ['step', 'go', 'stop', 'lid', 'own', 'scuff', 'land'].map((k) => r.slots[k]).filter((k) => k && S[k]); this.content = c
    this.loops = r.loops.filter((l) => ['arm', 'leg', 'strain'].includes(l.id)); const want = new Set([...ids.flatMap((k) => S[k].layers.flatMap(takes)), ...this.loops.map((l) => l.clip), ...S['floor.step'].layers.flatMap((l) => l.clips[this.floor] ?? [])])
    const bank = (this.bank = new Bank(this.base, c, { rate: this.ctx.sampleRate ?? RATE })); await bank.probe()
    const first = new Set([...want].map((k) => c.clips[k]?.pack).filter(Boolean)); for (const p of first) await bank.some(p, want)
    const m = c.mix.buses.machines, { ctx, node } = this, room = ctx.createConvolver(); room.normalize = false; room.buffer = impulse({ rt60: 0.45, damping: 0.4, predelay: 6 }, null, ctx.sampleRate, (n, l, r) => ctx.createBuffer(n, l, r)); room.connect(node(gain(this.wet), this.dip))
    const bus = { in: node(gain(m.gain + 3), this.dip), send: node(gain(m.gain + 3), room), def: m }, mixer = { ctx, node, buses: { machines: bus, impacts: bus }, duck() {} }, space = new Space(c.mix.space)
    this.voices = new Voices({ content: c, bank, mixer, space, rng: this.rng, limits: { ...c.mix.voices, machines: 18 }, log: (e) => { if (e.type === 'voice') this.heard[e.clip] = (this.heard[e.clip] ?? 0) + 1; this.log?.(e) } })
    this.layers = new Layers({ bank, mixer, voices: this.voices, space, rng: this.rng }); this.side = { serial: 0, hits: 0, x: 0, y: 0, arm: 0, leg: 0, torso: 0, load: 0, alive: 1, critical: 0, mass: r.mass }; this.tags = { floor: this.floor, robot: this.robot, foot: r.materials?.foot ?? 'steel', limp: 'no' }; this.ready = true; return this
  }
  level(v) { this.out.gain.setTargetAtTime(v, this.ctx.currentTime, 0.03) }
  near(m) { if (!(m > 0.2)) return; this.far = Math.max(this.far ?? 0, m); this.vol.gain.setTargetAtTime(gain(this.db + clamp(12 * Math.log10(this.far / m), 0, 5)), this.ctx.currentTime, 0.08) }
  duck(db, seconds = 0.2) { const t = this.ctx.currentTime, g = this.dip.gain; g.cancelScheduledValues(t); g.setTargetAtTime(gain(db), t, 0.006); g.setTargetAtTime(1, t + seconds, 0.09) }
  play(name, energy, x, extra) { const e = { name, side: 0, tick: 0, x, y: name === 'step' ? 0 : 1.2, params: { energy, mass: this.side.mass }, tags: this.tags }, t = this.ctx.currentTime + 0.004; this.log?.({ type: 'event', t, event: name, energy, ...extra }); for (const id of name === 'land' ? [this.content.robots[this.robot].slots.land, 'floor.step'] : resolve(this.content, name, this.tags)) this.voices.play(id, e, t, this.side, { time: 1 }) }
  frame(bot, dt) {
    if (!bot?.bones?.foot_L) return
    if (this.bot !== bot) { this.bot = bot; this.bones = new Bones(bot); this.motion.reset(); this.on = false }
    this.feel(this.bones.read(), dt)
  }
  // seen: { turned, feet } as in motion.js
  feel(seen, dt) {
    const all = this.motion.frame(dt, seen); if (!this.ready || (this.ctx.state !== 'running' && !this.ctx.startRendering)) return
    const s = this.side, w = this.motion.speed, t = this.ctx.currentTime + 0.004; if (!this.on) { this.on = true; this.layers.set(0, this.loops); return }
    const ease = (k, to) => (s[k] += (to - s[k]) * (1 - Math.exp(-dt / (to > s[k] ? 0.02 : 0.09)))); s.x = (seen.feet[0][1] + seen.feet[1][1]) / 2
    ease('arm', clamp(Math.max(w.arm / 9, w.head / 14))); ease('leg', clamp(w.leg / 7)); ease('torso', clamp(w.torso / 4)); ease('load', clamp(0.06 + 0.5 * s.arm + 0.4 * s.leg + 0.3 * s.torso))
    for (const e of all) {
      if (e.name === 'step') { if (e.fly > (this.land ? 0.18 : 0.75)) { this.landed = t; if (this.land) this.play('land', clamp(0.35 + e.energy * 0.5), e.x); continue } if (t - (this.landed ?? -9) < 0.2) continue; this.play('step', e.energy, e.x, { foot: e.foot }) }
      else if (e.name === 'scuff') this.play('scuff', e.energy, e.x, { foot: e.foot })
      else if (e.group === 'lid' || e.group === 'own') { if (e.name === 'go' && (e.group !== 'lid' || this.lid)) this.play('move.' + e.group, e.energy, s.x) }
      else this.play('move.' + e.name, e.energy * 10 ** (GO[e.group] / 20), s.x, { group: e.group })
    }
    this.voices.frame(t, [s, s]); this.layers.frame(t, dt, [s, s], { time: 1, fight: 1 })
  }
  stop() { if (!this.on) return; this.on = false; this.motion.reset(); this.layers?.clear(0, 0.12); this.voices?.stopWhere(() => true, this.ctx.currentTime, 0.1) }
}
