// The movements of the nine robots besides Volt, read straight from the packs the fight itself plays (engine/assets/fighters/clips/*.kba, 0.3 to 0.4 MB each).
// Nothing is baked for this page: whoever cooks the packs again (engine/src/anim/cook_clips.py) has the new movements here too.
// Layout: engine/src/anim/format.h. Turns are kept relative to the resting body, so a pack fits every new version of its robot.
import * as THREE from 'three'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { qmul, qnorm, qinv, rot } from './num.js'
const URL_ = id => `/assets/fighters/clips/${id}.kba`, packs = new Map(), HIP = 1e-4
export const SIGNATURE = { volt: 'sig_circuit_breaker', ronin: 'sig_crimson_arc', halo: 'sig_ascension', titan: 'sig_aftershock', viper: 'sig_sidewinder', echo: 'sig_rebound', frost: 'sig_cold_snap', anubis: 'sig_gravity_well', brass: 'sig_boiler_punch', onyx: 'sig_rift_claw' }
const WANT = /^(idle|walk_[fb]|duck(_in)?|block(_in|_low|_hit|_low_hit|_perfect)?|jab_.*|boot_R|roundhouse|sweep|upper|headbutt|backfist_R|low_[LR]|jump(_[fb])?|land(_[fb]|_hard)?|dive_R|airjab_[LR]|hit_(high|mid|low|heavy|launch)|throw(_lift.*)?|win_[ab]|intro|select|tripped|sig_.*)$/

export function fetchPack(id) { let p = packs.get(id); if (!p) { p = fetch(URL_(id)).then(async r => { if (!r.ok) throw Error(`clips of ${id}: ${r.status}`); await MeshoptDecoder.ready; return read(await plain(await r.arrayBuffer())) }); p.catch(() => packs.delete(id)); packs.set(id, p) } return p }
// a published copy stores the packs compressed (ui/tool/pack.mjs)
const plain = b => { const [x, y] = new Uint8Array(b, 0, 2); return x === 0x1f && y === 0x8b ? new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : b }
function read(buf) {
  const D = new DataView(buf), u = o => D.getUint32(o, true), text = (o, n) => { let s = ''; for (let i = 0; i < n; i++) { const c = D.getUint8(o + i); if (!c) break; s += String.fromCharCode(c) } return s }
  if (u(0) !== 0x3141424b || u(4) !== 2) throw Error('not a clip pack of this version'); const [joints, tracks, clips, spans, events, keys, , rotBytes, hipBytes] = Array.from({ length: 9 }, (_, i) => u(8 + i * 4)); let at = 48
  const J = Array.from({ length: joints }, () => { const n = text(at, 24); at += 56; return n }), T = Array.from({ length: tracks }, (_, i) => J[D.getUint16(at + i * 2, true)]); at += 2 * (tracks + (tracks & 1))
  const C = {}; for (let i = 0; i < clips; i++, at += 88) { const i16 = o => D.getInt16(at + o, true); C[text(at, 32)] = { last: D.getUint16(at + 32, true), startup: i16(36), active: i16(38), duration: i16(40), flip: i16(42), first: u(at + 44) } }
  at += spans * 8 + events * 20; const all = new Uint8Array(buf), rot_ = new Uint8Array(keys * tracks * 8), hip = new Uint8Array(keys * 8)
  MeshoptDecoder.decodeGltfBuffer(rot_, keys * tracks, 8, all.subarray(at, at + rotBytes), 'ATTRIBUTES', 'QUATERNION'); MeshoptDecoder.decodeGltfBuffer(hip, keys, 8, all.subarray(at + rotBytes, at + rotBytes + hipBytes), 'ATTRIBUTES')
  return { T, C, rot: new Int16Array(rot_.buffer), hip: new Int16Array(hip.buffer) }
}
// Everything a body can do, as actions of its own mixer. The twist bones share the turn of the joint behind them, like in the engine (anim/rig.cpp, driven)
export async function dress(bot, id, pause) {
  if (bot.dressed) return bot.dressed; const P = await fetchPack(id); if (bot.dressed) return bot.dressed; const info = {}, B = bot.bones, hips = B.hips, n = P.T.length, rest = o => bot.rest.get(o)
  let up = [0, 0, 0, 1], size = 1; for (let o = hips.parent; o && o !== bot.root; o = o.parent) { up = qmul(rest(o)?.q || o.quaternion.toArray(), up); size *= o.scale.x } const back = qinv(qnorm(up)), h0 = rest(hips).p
  const twist = [], cap = []; for (const k in B) { const m = /^(upperarm|forearm|thigh|shin)_twist_([LR])$/.exec(k); if (m && B[k].isBone) twist.push([k, P.T.indexOf({ upperarm: 'forearm', forearm: 'hand', thigh: 'shin', shin: 'foot' }[m[1]] + '_' + m[2])]); const c = /^kneecap_([LR])$/.exec(k); if (c && B[k].isBone) cap.push([k, P.T.indexOf('shin_' + c[1])]) }
  for (const name in P.C) {
    if (!WANT.test(name)) continue; await pause?.(); const c = P.C[name], N = c.last + 1, times = Float32Array.from({ length: N }, (_, i) => i / 60), tr = [], base = c.first * n, key = (t, f) => { const o = (base + t * N + f) * 4, R = P.rot; return qnorm([R[o], R[o + 1], R[o + 2], R[o + 3]]) }
    const add = (bone, f) => { const o = B[bone], r = rest(o)?.q; if (!r) return; const v = new Float32Array(N * 4); let was = null; for (let i = 0; i < N; i++) { let q = qmul(r, f(i)); if (was && q[0] * was[0] + q[1] * was[1] + q[2] * was[2] + q[3] * was[3] < 0) q = q.map(x => -x); v.set(was = q, i * 4) } tr.push(new THREE.QuaternionKeyframeTrack(bone + '.quaternion', times, v)) }
    P.T.forEach((b, t) => { if (B[b]) add(b, i => key(t, i)) })
    for (const [b, t] of twist) if (t >= 0) add(b, i => { let [, y, , w] = key(t, i); if (w < 0) y = -y, w = -w; if (Math.hypot(y, w) < 1e-4) return [0, 0, 0, 1]; const a = Math.atan2(y, w) / 2; return [0, Math.sin(a), 0, Math.cos(a)] })
    for (const [b, t] of cap) if (t >= 0) add(b, i => { const q = key(t, i), s = q[3] < 0 ? -1 : 1; return qnorm([q[0] * s, q[1] * s, q[2] * s, q[3] * s + 1]) })
    const v = new Float32Array(N * 3); for (let i = 0; i < N; i++) { const o = (c.first + i) * 4, d = rot(back, [P.hip[o] * HIP / size, P.hip[o + 1] * HIP / size, P.hip[o + 2] * HIP / size]); v.set([h0[0] + d[0], h0[1] + d[1], h0[2] + d[2]], i * 3) } tr.push(new THREE.VectorKeyframeTrack('hips.position', times, v))
    const as = /^throw_lift_/.test(name) ? 'throw_lift' : name; bot.act[name]?.stop(); bot.act[as] = bot.mixer.clipAction(new THREE.AnimationClip(as, c.last / 60, tr)); info[as] = c
  }
  if (bot.act.jab_hook_R && bot.cur) { bot.cur = bot.old = null } return bot.dressed = info
}
