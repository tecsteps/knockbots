// Who works here: what the room has to know about each of the ten. Everything that can be measured on body, clips or rules is measured (kit), only taste stands in the table.
import * as THREE from 'three'
import { FIGHTERS } from '../data.js'
import { RULES } from '../rules.js'
import { Turn } from '../turn.js'
import { Leap } from '../leap.js'
import { Reach } from './reach.js'
import { Touch } from './touch.js'
import { Mate } from './mate.js'
import { Gaze } from './gaze.js'
import { dress, SIGNATURE } from './clips.js'
// duo: small scenes for two when nobody touches a key: what the big one does, and what the small one answers after so many seconds
// heft: how far his blows throw the small one. girth: how thick he is, for the balls nobody flies through. come: how he comes in. hello: what the small one does when he sees him
// sig: height the signature touches at, where it lands, how hard, how near the rules need the small one (0: it finds him by itself, over the floor), and how far away it still looks like a hit
export const WHO = {
  volt: { heft: 1, girth: 1, come: 'hop', hello: ['cheer'], bits: ['fists', 'nod', 'shrug', 'tilt'], sig: { y: .62, zone: 'chest', power: 1, near: 1.3, counts: 1.8 } },
  ronin: { heft: 1.05, girth: 1, come: 'walk', hello: ['bow'], bits: ['bow', 'nod', 'tilt'], duo: [['bow', .7, 'bow'], ['chin', .9, 'copy'], ['nod', .5, 'salute']], sig: { zone: 'chest', power: 1, near: 0 } },
  halo: { heft: .95, girth: .9, come: 'glide', hello: ['gaze'], bits: ['nod', 'tilt', 'hips'], duo: [['look', .5, 'gaze'], ['point', .6, 'dust'], ['hips', 1, 'polish']], sig: { y: .75, zone: 'chest', power: .75, near: .95, counts: 1.55 } },
  titan: { up: .24, meek: 1, heft: 1.5, girth: 1.35, come: 'stomp', hello: ['tremble'], bits: ['fists', 'shrug', 'nod'], duo: [['back', .5, 'shrug'], ['pat', .35, 'shiver'], ['big', .5, 'hide']], sig: { y: .8, zone: 'head', power: 1, near: 1.2, counts: RULES.fistReach } },
  viper: { heft: .9, girth: .88, come: 'hop', hello: ['count'], bits: ['tilt', 'hips', 'nod'], duo: [['look', .6, 'count'], ['chin', .8, 'tremble'], ['point', .5, 'peek']], sig: { y: .14, zone: 'leg', power: .6, near: 1.05, counts: 1.65 } },
  echo: { heft: 1, girth: .92, come: 'hop', hello: ['love'], bits: ['hips', 'tilt', 'shrug'], duo: [['big', .5, 'clap'], ['hips', .7, 'love'], ['point', .4, 'copy']], sig: { y: .85, zone: 'chest', power: .7, near: 1.25, counts: 1.85 } },
  frost: { heft: 1.15, girth: 1.1, come: 'walk', hello: ['salute'], bits: ['nod', 'fists'], duo: [['write', 1.4, 'peek'], ['nod', .5, 'salute'], ['point', .7, 'dust']], sig: { zone: 'leg', power: .7, near: 0 } },
  anubis: { heft: 1.1, girth: 1, come: 'walk', hello: ['kneel'], bits: ['tilt', 'nod'], duo: [['weigh', 1.2, 'puzzled'], ['big', .7, 'kneel'], ['chin', .8, 'tremble']], sig: { zone: 'chest', power: .7, near: 0 } },
  brass: { up: .06, meek: .45, heft: 1.45, girth: 1.35, come: 'stomp', hello: ['warm'], bits: ['shrug', 'fists', 'nod'], duo: [['drum', .7, 'punch'], ['pat', .5, 'cheer'], ['shrug', .6, 'warm']], sig: { y: .75, zone: 'chest', power: 1, near: 1.5, counts: 2.05 } },
  onyx: { heft: 1.05, girth: 1.08, come: 'hop', hello: ['copycat'], bits: ['tilt', 'fists'], duo: [['look', .5, 'copycat'], ['tilt', .7, 'puzzled'], ['point', .3, 'hide']], sig: { y: .7, zone: 'chest', power: .8, near: 1.2, counts: 1.65 } },
}
export const IDS = FIGHTERS.map(f => f.id), known = id => IDS.includes(id)
const SAME = [['jab_L', 5, 1.05], ['jab_R', 5, 1.05], ['jab_hook_L', 5, 1.05], ['jab_hook_R', 5, 1.05], ['jab_over_L', 5, 1.05], ['jab_over_R', 5, 1.05], ['boot_R', 12, .62], ['low_L', 5, .5], ['low_R', 5, .5], ['sweep', 13, .1], ['dive_R', 13, .4], ['upper', 9, .9], ['airjab_L', 11, .7], ['airjab_R', 11, .7], ['roundhouse', 17, 1.05], ['headbutt', 12, 1.2], ['backfist_R', 14, 1.05]] // clip, contact frame, height he is hit at
const EXTRA = { titan: ['sig_aftershock_fists', 0], onyx: ['sig_rift_second', 9], halo: ['sig_encore', 13] } // the second touch of a signature: 0 = on the frame of the first

// Everything one body needs in this room. Measured once and kept with the body: it goes when the body goes (bodies.js, trim)
// All of it takes a tenth of a second, so it is done in slices of a few milliseconds and the picture keeps moving; bigger slices when somebody waits for him (rush)
export function ready(id, bot, w, emit, stage, rush) { const J = bot.making ??= {}; J.rush ||= rush; return J.done ??= (async () => { let t = performance.now(); const rest = () => performance.now() - t < (J.rush ? 9 : 4) ? null : new Promise(ok => setTimeout(ok)).then(() => { t = performance.now() })
  if (id !== 'volt') await dress(bot, id, rest); const G = fitting(id, bot, w, emit); let r; while (!(r = G.next()).done) await rest(); if (stage) await show(stage, bot, rest); return r.value })().catch(e => { bot.making = null; throw e }) }
export function fit(...a) { const G = fitting(...a); let r; while (!(r = G.next()).done); return r.value }
// Everything the graphics card needs for his first picture: programs, then the shape, mesh by mesh into a picture of four pixels
async function show(stage, bot, rest) {
  const { r, scene, cam } = stage, l = []; bot.root.traverse(o => { if (o.isMesh) l.push(o) }); for (const m of l) { if (m.isSkinnedMesh && !m.boundingSphere) { m.computeBoundingSphere(); await rest() } } try { await r.compileAsync(bot.root, cam, scene) } catch { return } await rest()
  const eye = stage.eye7 ??= cam.clone(), to = stage.tiny ??= new THREE.WebGLRenderTarget(4, 4), flat = stage.flat ??= new THREE.MeshBasicMaterial(); eye.layers.set(7)
  for (const m of l) { const was = [r.getRenderTarget(), scene.overrideMaterial, r.shadowMap.autoUpdate, bot.root.visible], up = []; if (!m.isSkinnedMesh) continue; for (let o = m; o; o = o.parent) if (!o.visible) { o.visible = true; up.push(o) } m.layers.enable(7); scene.overrideMaterial = flat; r.shadowMap.autoUpdate = false; r.setRenderTarget(to)
    try { r.render(scene, eye) } finally { r.setRenderTarget(was[0]); scene.overrideMaterial = was[1]; r.shadowMap.autoUpdate = was[2]; m.layers.disable(7); for (const o of up) o.visible = false } await rest() } }
function* fitting(id, bot, w, emit) {
  if (bot.dojo) return bot.dojo
  const me = WHO[id], n = IDS.indexOf(id), clip = SIGNATURE[id], start = RULES.moves[16 + n][0], root = bot.root, was = { p: root.position.clone(), s: root.scale.clone(), r: root.rotation.y }; root.position.set(0, 0, 0); root.scale.setScalar(1); root.rotation.y = 0; bot.setLost([])
  const reach = new Reach(bot), list = [...SAME]; if (me.sig.y) list.push([clip, start, me.sig.y]); const x = EXTRA[id]; if (x) list.push([x[0], x[1] || start, me.sig.y])
  for (const x of list) { reach.learn([x]); yield } const touch = new Touch(bot, true); yield* touch.more; const turn = bot.turn ??= new Turn(bot, id); turn.style(id); const leap = bot.leap ??= new Leap(bot, turn), mate = new Mate(bot, reach, turn, emit), gaze = new Gaze(bot, reach, turn, id === 'volt'); yield; for (const n of ['walk_f', 'walk_b']) { turn.pace(n); yield }
  yield; if (bot.dojo) return bot.dojo; bot.pose('idle', 0, 0, 0, true); root.updateMatrixWorld(true); let tall = 0; for (const { bone, P } of touch.parts) for (const p of P) tall = Math.max(tall, p.clone().applyMatrix4(bone.matrixWorld).y)
  const goes = ways(w, n); mate.tall = id === 'volt' ? 1 : (tall + .12) / 2.12; const K = bot.dojo = { id, n, bot, who: me, sig: clip, reach, touch, turn, leap, mate, gaze, tall: id === 'volt' ? 2.12 : tall + .12, goes, shells: {} }
  root.position.copy(was.p); root.scale.copy(was.s); root.rotation.y = was.r; return K
}
// how far the rules carry him forward between a tick of the strike and its contact: asked of the rules themselves, on an empty stage. The fight that may be running is put back afterwards
function ways(w, n) {
  const all = new Uint8Array(w.memory.buffer), keep = all.slice(); try { return measure(w, n) } finally { all.set(keep) }
}
function measure(w, n) {
  const s = new Float32Array(w.memory.buffer, w.state(), 100), out = {}, keys = { headbutt: [28, 16 | 1], roundhouse: [27, 32 | 1], signature: [16, 256] }
  for (const id in keys) { const [act, k] = keys[id]; w.reset(n, 0, -1, 1); s[8] = 0; s[27] = 4.4; const l = []; for (let i = 0; i < 40; i++) { w.step(i < 3 ? k : 0, 0); if (s[12] === act) l[s[13]] = s[8] } const end = RULES.moves[act === 16 ? 16 + n : act][0]; out[id] = Array.from({ length: end + 1 }, (_, i) => +((l[i] ?? l[1] ?? 0) - (l[0] ?? l[1] ?? 0)).toFixed(3)) }
  return out
}
