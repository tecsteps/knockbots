// What hangs, dangles and rattles on the ten bodies in the menus: chains, cords, plates, scarf, cape, tail, ears, antennas. The same rules and numbers as in the fights
// (engine/src/physics/secondary.cpp), in world space on top of whatever the clip does. One thing is stricter here: chains and cords (Chain) are real pendulums, held by their
// hook alone. In the engine a weak spring still pulls them to their drawn direction. Called by stage.js, after every pose and offset of the picture; undo() right after it is drawn.
const KEYED = 0, ARMOUR = 1, SPRING = 2, SOFT = 3, HINGE = 4, CLOTH = 5, CHAIN = 6, TAU = Math.PI * 2
const KIND = { recoil: KEYED, shutter: KEYED, scarf: CLOTH, tasset: HINGE, sode: HINGE, rope: CHAIN, mane: CHAIN, wing: KEYED, feather: KEYED, flap: KEYED, hatch: KEYED, brace: KEYED, hood: KEYED, fang: KEYED, damper: KEYED, heel: KEYED, crest: KEYED, valve: KEYED, cape: CLOTH, loin: CLOTH, collar: HINGE, gauge: KEYED, flywheel: KEYED, crosshead: KEYED, shoulder: HINGE, vent: KEYED } // every other x_ bone is a spring
const SAID = { anubis: { ear: SOFT, collar: SOFT, loin: SOFT, cape: SOFT, eye: KEYED }, viper: { tail: SOFT }, halo: { ring: KEYED }, brass: { stack: KEYED }, echo: { ear: SOFT }, ronin: { scarf: SOFT }, titan: { hook: KEYED, chain: CHAIN } }
// swings a second, damping, gravity, furthest way from the drawn direction (radians)
const NUM = { [ARMOUR]: [8, .30, 0, .065], [SPRING]: [5, .16, 0, .40], [SOFT]: [5, .6, 0, .314], [HINGE]: [2.4, .28, 5, .95], [CLOTH]: [1.1, .45, 18, 1.7] }
const G = 9.81, STEEL = [.5, 3], CORD = [2, 5] // chain: what the air takes a second, and what the joints rub
// Where a chain lies on its body: bone, one end, other end, radius at each, in the bone's space. Measured on the model
const LIES = { onyx: [...[[.50, -.17], [.40, -.16], [.30, -.11], [.20, -.07], [.10, -.03], [0, -.04]].map(([y, z]) => ['spine_03', -.17, y, z, .17, y, z, .12, .12]) /* the plates of the back, flat from side to side */, ['spine_03', 0, .58, -.29, 0, .10, -.08, .10, .09] /* the ridge */, ['spine_03', -.08, .50, -.14, .08, .50, -.14, .12, .12], ['hips', 0, .10, -.05, 0, 0, -.05, .14, .14], ['pauldron_R', .08, .06, -.08, .08, .06, .08, .13, .13], ['pauldron_R', -.06, .15, -.09, -.06, .15, .09, .08, .08], ['pauldron_R', -.15, .19, -.07, -.15, .19, .07, .07, .07] /* the shoulder and its three plates */] }
export const kindOf = (n, id) => { if (n.startsWith('pauldron_')) return ARMOUR; if (!n.startsWith('x_')) return KEYED; const m = n.slice(2).split('_')[0]; return SAID[id]?.[m] ?? KIND[m] ?? SPRING }

const clamp = (x, a, b) => x < a ? a : x > b ? b : x, sat = x => x < 0 ? 0 : x > 1 ? 1 : x, smooth = x => (x = sat(x), x * x * (3 - 2 * x)), len = v => Math.hypot(v[0], v[1], v[2]), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
const V = () => new Float64Array(3), H = V(), T = V(), D = V(), W = V(), Y = V(), Z = V(), A = V(), M = new Float64Array(12), K = new Float64Array(12)
const unit = (v, or) => { const l = len(v); if (l > 1e-6) for (let k = 0; k < 3; k++) v[k] /= l; else v.set(or); return v }
// matrices: three columns and the place, twelve numbers from o on
const take = (m, o, e) => { m[o] = e[0]; m[o + 1] = e[1]; m[o + 2] = e[2]; m[o + 3] = e[4]; m[o + 4] = e[5]; m[o + 5] = e[6]; m[o + 6] = e[8]; m[o + 7] = e[9]; m[o + 8] = e[10]; m[o + 9] = e[12]; m[o + 10] = e[13]; m[o + 11] = e[14] }
const at = (out, m, o, x, y, z) => { for (let k = 0; k < 3; k++) out[k] = m[o + k] * x + m[o + 3 + k] * y + m[o + 6 + k] * z + m[o + 9 + k]; return out }
const local = (m, o, q, p) => { const { x, y, z, w } = q; m[o] = 1 - 2 * (y * y + z * z); m[o + 1] = 2 * (x * y + z * w); m[o + 2] = 2 * (x * z - y * w); m[o + 3] = 2 * (x * y - z * w); m[o + 4] = 1 - 2 * (x * x + z * z); m[o + 5] = 2 * (y * z + x * w); m[o + 6] = 2 * (x * z + y * w); m[o + 7] = 2 * (y * z - x * w); m[o + 8] = 1 - 2 * (x * x + y * y); m[o + 9] = p.x; m[o + 10] = p.y; m[o + 11] = p.z }
const times = (out, a, i, b, j) => { for (let c = 0; c < 4; c++) for (let k = 0; k < 3; k++) out[c * 3 + k] = a[i + k] * b[j + c * 3] + a[i + 3 + k] * b[j + c * 3 + 1] + a[i + 6 + k] * b[j + c * 3 + 2] + (c === 3 ? a[i + 9 + k] : 0) }
// turns the three columns of m by the shortest way from a to b
const turn = (m, a, b) => { const c = dot(a, b); let x = a[1] * b[2] - a[2] * b[1], y = a[2] * b[0] - a[0] * b[2], z = a[0] * b[1] - a[1] * b[0], f = 1 / (1 + c)
  if (c < -.9999) { x = -a[1]; y = a[0]; z = 0; if (x * x + y * y < .01) { x = 0; y = -a[2]; z = a[1] } const l = Math.hypot(x, y, z); x /= l; y /= l; z /= l; for (let o = 0; o < 9; o += 3) { const d = 2 * (m[o] * x + m[o + 1] * y + m[o + 2] * z); m[o] = d * x - m[o]; m[o + 1] = d * y - m[o + 1]; m[o + 2] = d * z - m[o + 2] } return }
  for (let o = 0; o < 9; o += 3) { const p = m[o], q = m[o + 1], r = m[o + 2], d = (p * x + q * y + r * z) * f; m[o] = p * c + y * r - z * q + x * d; m[o + 1] = q * c + z * p - x * r + y * d; m[o + 2] = r * c + x * q - y * p + z * d } }
// no further than `limit` from the drawn direction
const within = (d, dir, limit) => { const c = dot(d, dir), m = Math.cos(limit); if (c >= m) return; for (let k = 0; k < 3; k++) W[k] = d[k] - dir[k] * c; const l = len(W), s = Math.sin(limit) / l; if (l > 1e-5) for (let k = 0; k < 3; k++) d[k] = dir[k] * m + W[k] * s; else d.set(dir) }
const over = (d, y) => { const flat = Math.hypot(d[0], d[2]), k = Math.sqrt(1 - y * y) / flat; if (flat > 1e-4) { d[0] *= k; d[2] *= k } else { d[0] = Math.sqrt(1 - y * y); d[2] = 0 } d[1] = y } // the floor is stronger than any joint
// Anubis's cape hangs while he stands: see hung() in the engine
const hung = (d, stand, most) => { const out = Math.acos(clamp(-d[1], -1, 1)), from = .52, flat = Math.hypot(d[0], d[2]); if (stand <= 0 || out <= from || flat < 1e-4) return; const a = out + (from + (most - from) * (1 - Math.exp(-(out - from) / (most - from))) - out) * stand, k = Math.sin(a) / flat; d[0] *= k; d[2] *= k; d[1] = -Math.cos(a) }

export class Loose {
  constructor(bot) {
    const id = this.id = bot.prefix.slice(0, -1), B = [], rest = new Map(); this.bot = bot; this.sim = []; this.key = []; this.live = false; this.kept = false
    bot.root.traverse(o => { if (bot.rest.has(o)) { B.push(o); const r = bot.rest.get(o), q = r.q, m = new Float64Array(12), l = new Float64Array(12); local(l, 0, { x: q[0], y: q[1], z: q[2], w: q[3] }, { x: r.p[0], y: r.p[1], z: r.p[2] }); const p = rest.get(o.parent); if (p) times(m, p, 0, l, 0); else m.set(l); rest.set(o, m) } })
    const named = n => B.find(o => o.name === n), key = o => { let i = this.key.indexOf(o); if (i < 0) i = this.key.push(o) - 1; return i * 12 }, off = o => bot.rest.get(o).p, hip = named('thigh_L'), k = hip ? rest.get(hip)[10] / .9 : 1
    this.body = []; const cap = (a, b, r) => { a = named(a); b = named(b); if (a && b) this.body.push({ a: key(a), b: key(b), r: r * k, o: [a, b], A: V(), D: V(), n: 0 }) }
    cap('hips', 'spine_02', .15); cap('spine_02', 'neck', .16); cap('neck', 'head', .10); for (const s of 'LR') { cap('thigh_' + s, 'shin_' + s, .10); cap('shin_' + s, 'foot_' + s, .08); cap('upperarm_' + s, 'forearm_' + s, .07) }
    this.lies = (LIES[id] || []).map(([n, ...v]) => ({ m: key(named(n)), a: v.slice(0, 3), b: v.slice(3, 6), r: v[6], q: v[7], A: V(), D: V(), n: 0 }))
    const of = new Map(), below = new Set()
    for (const o of B) { const kind = kindOf(o.name, id), up = of.get(o.parent), hangs = up || below.has(o.parent); if (kind === KEYED) { if (hangs) below.add(o); if (!hangs || !o.children.some(function f(c) { return kindOf(c.name, id) || c.children.some(f) })) continue } // a fixed part on a loose one, and only if it carries another loose one: three.js takes the others along
      const n = NUM[kind] || [0, 0, 0, 0], s = { o, kind, up: hangs ? of.get(o.parent) : null, from: hangs ? -1 : key(o.parent), hz: n[0], damp: up && up.kind ? Math.max(n[1], .4) : n[1], g: n[2], limit: n[3], m: new Float64Array(12), l: new Float64Array(12), q: o.quaternion.clone(), x: V(), v: V(), goal: V(), d: V(), rub: 0, r: [], trunk: -1, open: 0, me: kind === SOFT ? key(o) : -1, partner: null }; of.set(o, s); this.sim.push(s); if (!kind) continue
      const next = kind !== ARMOUR && o.children.find(c => c.name.startsWith('x_') && bot.rest.has(c) && Math.hypot(...off(c)) > .01); s.tip = next ? off(next) : [0, kind === ARMOUR ? .12 * k : Math.max(.05, up?.kind ? Math.hypot(...off(o)) : .10 * k), 0]
      if (kind === CHAIN) { if (up?.kind === CHAIN) { s.chain = up.chain; s.i = up.i + 1 } else { s.chain = { P: [V()], V: [V()], L: [0], O: [V()], hit: [false], R: [null], rub: /mane|x_chain/.test(o.name) ? STEEL : CORD }; s.i = 0 } const c = s.chain; c.P.push(V()); c.V.push(V()); c.O.push(V()); c.hit.push(false); c.L.push(Math.hypot(...s.tip)); c.R.push(s.r) }
      if (id === 'titan' && kind === ARMOUR) { s.hz = 4.6; s.damp = .24; s.limit = .085 } // crates of fifty kilos rock late and long
      if (id === 'anubis' && o.name.startsWith('x_cape')) { s.open = up ? up.open + 1 : 0; s.trunk = up ? up.trunk : s.from; s.stand = up ? up.stand : [1, 4, 7].map(i => rest.get(o.parent)[i]); s.hz = 2.9 - .28 * s.open; s.damp = .40; s.limit = .46 + .07 * s.open }
      at(H, rest.get(o), 0, ...s.tip); for (const c of this.body) { const a = rest.get(c.o[0]).subarray(9), b = rest.get(c.o[1]).subarray(9); s.r.push(Math.min(c.r, .94 * this.far(H, a, [b[0] - a[0], b[1] - a[1], b[2] - a[2]]))) } } // nothing is pushed out of its rest place
    for (const s of this.sim) if (s.kind && !s.o.name.startsWith('x_antenna_') && /_[LR]$/.test(s.o.name)) s.partner = this.sim.find(t => t !== s && t.o.name === s.o.name.slice(0, -1) + (s.o.name.endsWith('L') ? 'R' : 'L')) || null
    const n = this.key.length * 12; this.was = new Float64Array(n); this.now = new Float64Array(n); this.b = new Float64Array(n); this.place = V(); this.any = this.sim.some(s => s.kind)
  }
  far(p, a, d) { const u = sat(((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1] + (p[2] - a[2]) * d[2]) / Math.max(1e-6, dot(d, d))); return Math.hypot(p[0] - a[0] - d[0] * u, p[1] - a[1] - d[1] * u, p[2] - a[2] - d[2] * u) }
  undo() { if (this.kept) for (const s of this.sim) s.o.quaternion.copy(s.q); this.kept = false }
  // The robot's matrices are up to date. dt in seconds, 0 holds everything. calm: reduced motion, all of it hangs right and comes to rest at once
  step(dt, calm) {
    if (!this.any) return; const { sim, key, was, now, bot } = this, face = bot.face, e = bot.root.matrixWorld.elements; key.forEach((o, i) => take(now, i * 12, o.matrixWorld.elements)); this.size = Math.hypot(e[0], e[1], e[2])
    for (const s of sim) { s.q.copy(s.o.quaternion); local(s.l, 0, s.q, s.o.position) }
    if (!this.live) return this.rest()
    if (face !== this.face) { was.set(now); for (const s of sim) if (s.partner && s.o.name.endsWith('L')) for (const f of ['x', 'v', 'goal', 'd']) { const p = s[f]; s[f] = s.partner[f]; s.partner[f] = p } this.hop = true } // the sides changed names, the parts stayed where they are
    this.face = face; for (let k = 0; k < 3; k++) D[k] = e[12 + k] - this.place[k]
    if (len(D) > .7) { this.shift(D); for (let i = 0; i < was.length; i++) if (i % 12 > 8) was[i] += D[i % 12 - 9] } this.place.set([e[12], e[13], e[14]]) // placed anew, not moved
    this.run(Math.min(dt, 1 / 15), calm); was.set(now); this.put() }
  shift(d) { for (const s of this.sim) if (s.kind) { for (let k = 0; k < 3; k++) { s.x[k] += d[k]; s.goal[k] += d[k] } if (s.chain && !s.i) for (const p of s.chain.P) for (let k = 0; k < 3; k++) p[k] += d[k] } }
  // The first picture: everything has already fallen from its drawn place, where it is free of the body, and hangs as it would after a while
  rest() { const { sim, was, now, b, bot } = this, e = bot.root.matrixWorld.elements; was.set(now); b.set(now); this.live = true; this.face = bot.face; this.place.set([e[12], e[13], e[14]])
    for (const s of sim) { if (s.up) times(s.m, s.up.m, 0, s.l, 0); else times(s.m, now, s.from, s.l, 0); if (!s.kind) continue; at(s.x, s.m, 0, ...s.tip); s.goal.set(s.x); for (let k = 0; k < 3; k++) s.d[k] = s.x[k] - s.m[9 + k]; unit(s.d, [0, -1, 0]); s.v.fill(0); s.rub = 0
      if (s.chain) { const c = s.chain; if (!s.i) at(c.P[0], s.m, 9, 0, 0, 0), c.P[0].set(s.m.subarray(9)); c.P[s.i + 1].set(s.x); c.V[s.i + 1].fill(0) } }
    this.first = true; this.run(1.5, true); this.first = false; this.put() }
  put() { // back into the bones: their own turn in front of the parent
    for (const s of this.sim) { const p = s.up ? s.up.m : this.now, o = s.up ? 0 : s.from, m = s.m, k = 1 / (this.size * this.size), r = (i, j) => (p[o + i * 3] * m[j * 3] + p[o + i * 3 + 1] * m[j * 3 + 1] + p[o + i * 3 + 2] * m[j * 3 + 2]) * k; if (!s.kind) continue
      const a = r(0, 0), b = r(1, 1), c = r(2, 2), q = s.o.quaternion, t = a + b + c; if (t > 0) { const w = Math.sqrt(t + 1) * 2; q.set((r(2, 1) - r(1, 2)) / w, (r(0, 2) - r(2, 0)) / w, (r(1, 0) - r(0, 1)) / w, w / 4) } else if (a > b && a > c) { const w = Math.sqrt(1 + a - b - c) * 2; q.set(w / 4, (r(0, 1) + r(1, 0)) / w, (r(0, 2) + r(2, 0)) / w, (r(2, 1) - r(1, 2)) / w) } else if (b > c) { const w = Math.sqrt(1 + b - a - c) * 2; q.set((r(0, 1) + r(1, 0)) / w, w / 4, (r(1, 2) + r(2, 1)) / w, (r(0, 2) - r(2, 0)) / w) } else { const w = Math.sqrt(1 + c - a - b) * 2; q.set((r(0, 2) + r(2, 0)) / w, (r(1, 2) + r(2, 1)) / w, w / 4, (r(1, 0) - r(0, 1)) / w) } q.normalize() } this.kept = true }
  run(dt, calm) {
    const { sim, was, now, b, body, lies, size } = this, steps = dt > 0 ? Math.max(1, Math.ceil(dt * 120 - .01)) : 0, h = steps ? dt / steps : 0; let moving = false
    for (const c of body) moving ||= dt > 0 && Math.hypot(now[c.b + 9] - was[c.b + 9], now[c.b + 10] - was[c.b + 10], now[c.b + 11] - was[c.b + 11]) > .4 * dt
    for (let q = 1; q <= (steps || 1); q++) { const u = steps ? q / steps : 1; for (let i = 0; i < b.length; i++) b[i] = was[i] * (1 - u) + now[i] * u
      for (const c of body) for (let k = 0; k < 3; k++) { c.A[k] = b[c.a + 9 + k]; c.D[k] = b[c.b + 9 + k] - c.A[k] } for (const c of body) c.n = 1 / Math.max(1e-6, dot(c.D, c.D)); for (const c of lies) { at(c.A, b, c.m, ...c.a); at(c.D, b, c.m, ...c.b); for (let k = 0; k < 3; k++) c.D[k] -= c.A[k]; c.n = 1 / Math.max(1e-6, dot(c.D, c.D)) }
      for (const s of sim) { const m = s.m; if (s.up) times(M, s.up.m, 0, s.l, 0); else times(M, b, s.from, s.l, 0); m.set(M); if (!s.kind) continue; if (s.me >= 0) for (let k = 0; k < 9; k++) m[k] = b[s.me + k] // a soft link follows the direction its clip gives it in the world: the lag of eight links must not add up to a whip
        for (let k = 0; k < 3; k++) H[k] = m[9 + k]; at(T, m, 0, ...s.tip); for (let k = 0; k < 3; k++) D[k] = T[k] - H[k]; const L = len(D); if (L < 1e-5) continue; for (let k = 0; k < 3; k++) D[k] /= L
        if (s.o.swung) { s.d.set(D); s.x.set(T); s.goal.set(T); s.v.fill(0); continue } // somebody else swings this one: leap.js
        if (s.chain) { if (!s.i) this.chain(s.chain, H, h, calm, D); const c = s.chain; for (let k = 0; k < 3; k++) s.d[k] = c.P[s.i + 1][k] - c.P[s.i][k]; s.x.set(c.P[s.i + 1]); unit(s.d, D); turn(m, D, s.d); continue }
        const w = TAU * s.hz, z = calm ? Math.max(s.damp, 1) : s.damp, d = Y, x = s.x, v = s.v; if (!h) { s.goal.set(T); if (s.trunk >= 0) hung(D, this.stands(s), 1.02 - .10 * s.open); if (s.kind === SOFT) within(s.d, D, s.limit); at(T, m, 0, ...s.tip); for (let k = 0; k < 3; k++) D[k] = (T[k] - H[k]) / L; turn(m, D, s.d); for (let k = 0; k < 3; k++) x[k] = H[k] + s.d[k] * L; continue }
        if (s.kind === SOFT) { const most = 1.02 - .10 * s.open, stand = s.trunk < 0 ? 0 : this.stands(s); Z.set(D); if (stand > 0) hung(D, stand, most); for (let k = 0; k < 3; k++) { v[k] += (w * w * (D[k] - s.d[k]) - 2 * z * w * v[k]) * h; d[k] = s.d[k] + v[k] * h } unit(d, D); within(d, D, s.limit); this.floor(d, H, L)
          if (stand > 0) { hung(d, stand, most); for (let k = 0; k < 3; k++) A[k] = H[k] + d[k] * L; this.clear(A, s.r, stand); for (let k = 0; k < 3; k++) A[k] -= H[k]; if (len(A) > 1e-5) d.set(unit(A, d)) }
          for (let k = 0; k < 3; k++) { v[k] = (d[k] - s.d[k]) / h; s.d[k] = d[k]; x[k] = H[k] + d[k] * L } turn(m, Z, d); s.goal.set(T); continue }
        let most = 0, fast = 0; const drag = s.g > 0 ? s.kind === CLOTH ? 1.6 : .8 : 0; for (let k = 0; k < 3; k++) { const vg = (T[k] - s.goal[k]) / h; most += vg * vg; v[k] += (w * w * (T[k] - x[k]) - 2 * z * w * (v[k] - vg) - (k === 1 ? s.g : 0) - drag * v[k]) * h; fast += v[k] * v[k]; Z[k] = A[k] = x[k] + v[k] * h } most = Math.sqrt(Math.max(most, fast)); s.goal.set(T)
        if (s.kind >= HINGE) this.clear(A, s.r, 1); for (let k = 0; k < 3; k++) d[k] = A[k] - H[k]; unit(d, D); within(d, D, s.limit); const gap = () => Math.hypot(Z[0] - H[0] - d[0] * L, Z[1] - H[1] - d[1] * L, Z[2] - H[2] - d[2] * L)
        if (gap() > .002 || s.kind !== ARMOUR && H[1] + d[1] * L < .015) { s.rub = moving ? 0 : Math.min(s.rub + 1, 400); if (s.rub > 0) { const f = 1 / (1 + .12 * s.rub); for (let k = 0; k < 3; k++) A[k] = s.d[k] + (d[k] - s.d[k]) * f; if (len(A) > .1) d.set(unit(A, d)) } } else s.rub = Math.max(0, s.rub - .5) // contacts on several sides must not chatter
        const y = (.015 - H[1]) / L; if (s.kind !== ARMOUR && d[1] < y) over(d, Math.min(y, 0)); s.d.set(d); for (let k = 0; k < 3; k++) { const n = H[k] + d[k] * L; v[k] = (n - x[k]) / h; x[k] = n } if (gap() > .002) for (let k = 0; k < 3; k++) v[k] *= .92; const f = len(v), top = Math.min(25, most); if (f > top) for (let k = 0; k < 3; k++) v[k] *= top / f // corrections may turn the speed, not add to it
        turn(m, D, d) } this.hop = false } }
  stands(s) { const m = this.b, o = s.trunk, t = s.stand; return smooth(((m[o + 1] * t[0] + m[o + 4] * t[1] + m[o + 7] * t[2]) / this.size - .35) / .40) }
  floor(d, h, l) { const y = clamp((.015 - h[1]) / l, -1, .7); if (d[1] < y && Math.hypot(d[0], d[2]) > 1e-4) over(d, y) }
  clear(p, r, w) { let hit = false; const B = this.body; for (let i = 0; i < B.length; i++) hit = this.out(p, B[i], r[i] * this.size, r[i] * this.size, w) || hit; return hit } // out of trunk, arms and legs
  out(p, c, ra, rb, w) { const x = p[0] - c.A[0], y = p[1] - c.A[1], z = p[2] - c.A[2], D = c.D, u = sat((x * D[0] + y * D[1] + z * D[2]) * c.n), a = x - D[0] * u, b = y - D[1] * u, e = z - D[2] * u, l = a * a + b * b + e * e, r = ra + (rb - ra) * u; if (l >= r * r || l < 1e-10) return false; const k = (r / Math.sqrt(l) - 1) * w; p[0] += a * k; p[1] += b * k; p[2] += e * k; return true }
  // A chain: points of the same weight, held by the hook, links of fixed length. Air, rubbing joints, body and floor
  chain(c, hook, h, calm, way) {
    const { P, V, L, O, R, hit } = c, n = P.length - 1, S = this.size, air = Math.exp(-h * (calm ? 6 : c.rub[0])), rub = 1 - Math.exp(-h * (calm ? 8 : c.rub[1]))
    if (this.hop) { for (let k = 0; k < 3; k++) W[k] = hook[k] - P[0][k]; for (const p of P) for (let k = 0; k < 3; k++) p[k] += W[k] } // the hook changed its side with the reflection
    const tight = () => { for (let i = 1; i <= n; i++) { const a = P[i - 1], b = P[i], x = b[0] - a[0], y = b[1] - a[1], z = b[2] - a[2], l = Math.hypot(x, y, z), k = L[i] * S / l; if (l < 1e-6) { b[1] = a[1] - L[i] * S; continue } b[0] = a[0] + x * k; b[1] = a[1] + y * k; b[2] = a[2] + z * k } }
    const free = i => { const p = P[i]; let t = this.clear(p, R[i], 1); for (const q of this.lies) t = this.out(p, q, q.r * S, q.q * S, 1) || t; if (p[1] < .02) { p[1] = .02; t = true } return t }
    if (!h || this.hop) { P[0].set(hook); tight(); if (this.hop) for (let j = 0; j < 4; j++) { for (let i = 1; i <= n; i++) free(i); tight() } if (!h) return }
    for (let k = 0; k < 3; k++) { V[0][k] = this.first || this.hop ? 0 : (hook[k] - P[0][k]) / h; P[0][k] = hook[k] }
    for (let i = 1; i <= n; i++) { const p = P[i], v = V[i]; O[i].set(p); hit[i] = false; v[1] -= G * h; for (let k = 0; k < 3; k++) { v[k] = v[k] * air + (V[i - 1][k] - v[k]) * rub; p[k] += v[k] * h } }
    for (let j = 0; j < 8; j++) { for (let i = 1; i <= n; i++) { const a = P[i - 1], b = P[i], x = b[0] - a[0], y = b[1] - a[1], z = b[2] - a[2], l = Math.hypot(x, y, z) || 1e-6, f = (l - L[i] * S) / l * (i > 1 ? .5 : 1); b[0] -= x * f; b[1] -= y * f; b[2] -= z * f; if (i > 1) { a[0] += x * f; a[1] += y * f; a[2] += z * f } } if (j & 1) for (let i = 1; i <= n; i++) hit[i] = free(i) || hit[i] }
    for (let k = 0; k < 3; k++) A[k] = P[1][k] - hook[k]; within(unit(A, way), way, 1.7); for (let k = 0; k < 3; k++) P[1][k] = hook[k] + A[k] * L[1] * S // the eye on the plate lets the first link swing to every side, but not over the top
    tight(); for (let i = 1; i <= n; i++) { const v = V[i], f = hit[i] ? .98 : 1; for (let k = 0; k < 3; k++) v[k] = V[0][k] + ((P[i][k] - O[i][k]) / h - V[0][k]) * f; const l = Math.hypot(v[0] - V[0][0], v[1] - V[0][1], v[2] - V[0][2]); if (l > 9) for (let k = 0; k < 3; k++) v[k] = V[0][k] + (v[k] - V[0][k]) * 9 / l } }
}
