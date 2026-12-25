// Rigid parts on joints, solved by position (XPBD with small substeps). Each part has muscles: a wish for its place and its turn, weak or strong.
// With the muscles off it is a rag doll, with a joint cut the part is simply free. No engine types, no allocation while it runs.
const MAXPUSH = 1.4
export class Body {
  constructor(name, m, r, balls) { this.name = name; this.im = 1 / m; this.m = m; this.ii = 1 / (.4 * m * r * r * 1.25); this.r = r; this.balls = balls; this.hull = []; this.p = [0, 0, 0]; this.q = [0, 0, 0, 1]; this.v = [0, 0, 0]; this.w = [0, 0, 0]; this.p0 = [0, 0, 0]; this.q0 = [0, 0, 0, 1]
    this.lift = 0; this.island = 0; this.touch = 0; this.rub = 0; this.wall = 0; this.slam = 0; this.drag = .12; this.spin = .5; this.mu = .7; this.e = .32; this.kick = false; this.rest = 0; this.live = true
    this.turn = { on: 0, f: 6, z: .8, rel: null, q: [0, 0, 0, 1] }   // wished orientation: in the world, or relative to another part
    this.pull = { on: 0, f: 6, z: .9, p: [0, 0, 0], at: [0, 0, 0], y: 1 } } // wished place of the point `at`
  push(x, y, z) { this.v[0] += x; this.v[1] += y; this.v[2] += z }
  whirl(x, y, z) { this.w[0] += x; this.w[1] += y; this.w[2] += z }
  speed() { return Math.hypot(this.v[0], this.v[1], this.v[2]) }
  at(l, o = [0, 0, 0]) { const q = this.q, x = l[0], y = l[1], z = l[2], tx = 2 * (q[1] * z - q[2] * y), ty = 2 * (q[2] * x - q[0] * z), tz = 2 * (q[0] * y - q[1] * x); o[0] = this.p[0] + x + q[3] * tx + q[1] * tz - q[2] * ty; o[1] = this.p[1] + y + q[3] * ty + q[2] * tx - q[0] * tz; o[2] = this.p[2] + z + q[3] * tz + q[0] * ty - q[1] * tx; return o }
}
const A = [0, 0, 0], B = [0, 0, 0], C = [0, 0, 0], X = [0, 0, 0], Y = [0, 0, 0]
const turn = (b, x, y, z) => { const q = b.q, k = .5, a = q[0], c = q[1], d = q[2], w = q[3]; q[0] += k * (x * w + y * d - z * c); q[1] += k * (y * w + z * a - x * d); q[2] += k * (z * w + x * c - y * a); q[3] -= k * (x * a + y * c + z * d); const l = 1 / Math.hypot(q[0], q[1], q[2], q[3]); q[0] *= l; q[1] *= l; q[2] *= l; q[3] *= l }
// move body b by an impulse P at the point r from its middle, in units of position
const shove = (b, rx, ry, rz, x, y, z) => { const p = b.p; p[0] += x * b.im; p[1] += y * b.im; p[2] += z * b.im; const i = b.ii; turn(b, (ry * z - rz * y) * i, (rz * x - rx * z) * i, (rx * y - ry * x) * i) }
const give = (b, rx, ry, rz, nx, ny, nz) => { const x = ry * nz - rz * ny, y = rz * nx - rx * nz, z = rx * ny - ry * nx; return b.im + b.ii * (x * x + y * y + z * z) }
// the turn from q0 to q as a vector
const diff = (q, q0, o) => { const a = -q0[0], b = -q0[1], c = -q0[2], d = q0[3]; let x = q[3] * a + q[0] * d + q[1] * c - q[2] * b, y = q[3] * b - q[0] * c + q[1] * d + q[2] * a, z = q[3] * c + q[0] * b - q[1] * a + q[2] * d, w = q[3] * d - q[0] * a - q[1] * b - q[2] * c; if (w < 0) { x = -x; y = -y; z = -z; w = -w } const s = Math.hypot(x, y, z), k = s < 1e-6 ? 2 : 2 * Math.atan2(s, w) / s; o[0] = x * k; o[1] = y * k; o[2] = z * k; return o }
const axis = (b, l, o) => { const q = b.q, x = l[0], y = l[1], z = l[2], tx = 2 * (q[1] * z - q[2] * y), ty = 2 * (q[2] * x - q[0] * z), tz = 2 * (q[0] * y - q[1] * x); o[0] = x + q[3] * tx + q[1] * tz - q[2] * ty; o[1] = y + q[3] * ty + q[2] * tx - q[0] * tz; o[2] = z + q[3] * tz + q[0] * ty - q[1] * tx; return o }

export class World {
  constructor(wall) { this.g = -10.5; this.wall = wall; this.bodies = []; this.joints = []; this.fists = []; this.on = () => {}; this.lo = -9; this.hi = 9; this.firm = -1; this.side = 1; this.limp = false; this.time = 0; this.slams = []; this.pre = new Float64Array(3) }
  // joint: {a, b, la, lb (anchors), soft (compliance), slack, cone (half angle), hinge: [min, max] about z, damp}
  join(j) { this.joints.push(j); this.isle(); return j }
  cut(j) { const i = this.joints.indexOf(j); if (i >= 0) { this.joints.splice(i, 1); this.isle() } }
  isle() { let n = 0; for (const b of this.bodies) b.island = 0; const go = (b, k) => { if (b.island) return; b.island = k; for (const j of this.joints) if (j.a === b) go(j.b, k); else if (j.b === b) go(j.a, k) }; for (const b of this.bodies) if (!b.island) go(b, ++n) }
  step(dt, tempo = 1) { const n = Math.max(1, Math.ceil(dt / .0024)), h = dt / n * tempo; if (h < 1e-7) return; for (let i = 0; i < n; i++) this.sub(h); for (const s of this.slams) this.on(s); this.slams.length = 0 }
  sub(h) {
    this.time += h; const bs = this.bodies, js = this.joints
    for (const b of bs) { if (!b.live) continue; const v = b.v, w = b.w, p = b.p, q = b.q, T = b.turn, P = b.pull
      v[1] += this.g * (1 - b.lift) * h; const kv = Math.max(0, 1 - b.drag * h), kw = Math.max(0, 1 - (b.spin + (b.touch > 0 ? b.rest : 0)) * h); v[0] *= kv; v[1] *= kv; v[2] *= kv; w[0] *= kw; w[1] *= kw; w[2] *= kw
      if (T.on > .001) { // muscle for the turn: implicit, so it can be as strong as it likes
        const f = 6.2832 * T.f * Math.sqrt(T.on), d = 2 * T.z * f, k = f * f; let t = T.q; if (T.rel) { const a = T.rel.q, c = T.q; X4[0] = a[3] * c[0] + a[0] * c[3] + a[1] * c[2] - a[2] * c[1]; X4[1] = a[3] * c[1] - a[0] * c[2] + a[1] * c[3] + a[2] * c[0]; X4[2] = a[3] * c[2] + a[0] * c[1] - a[1] * c[0] + a[2] * c[3]; X4[3] = a[3] * c[3] - a[0] * c[0] - a[1] * c[1] - a[2] * c[2]; t = X4 }
        diff(t, q, A); const u = h / (1 + d * h + k * h * h), r = T.rel ? T.rel.w : Z; for (let i = 0; i < 3; i++) w[i] += u * (k * A[i] - d * (w[i] - r[i] * .9)) }
      if (P.on > .001) { const f = 6.2832 * P.f * Math.sqrt(P.on), d = 2 * P.z * f, k = f * f, u = h / (1 + d * h + k * h * h); axis(b, P.at, A); const vx = v[0] + w[1] * A[2] - w[2] * A[1], vy = v[1] + w[2] * A[0] - w[0] * A[2], vz = v[2] + w[0] * A[1] - w[1] * A[0]
        v[0] += u * (k * (P.p[0] - p[0] - A[0]) - d * vx); v[1] += P.y * u * (k * (P.p[1] - p[1] - A[1]) - d * vy); v[2] += u * (k * (P.p[2] - p[2] - A[2]) - d * vz) }
      const s = v[0] * v[0] + v[1] * v[1] + v[2] * v[2]; if (s > 144) { const k = 12 / Math.sqrt(s); v[0] *= k; v[1] *= k; v[2] *= k } const o = w[0] * w[0] + w[1] * w[1] + w[2] * w[2]; if (o > 1600) { const k = 40 / Math.sqrt(o); w[0] *= k; w[1] *= k; w[2] *= k }
      b.p0[0] = p[0]; b.p0[1] = p[1]; b.p0[2] = p[2]; b.q0[0] = q[0]; b.q0[1] = q[1]; b.q0[2] = q[2]; b.q0[3] = q[3]; p[0] += v[0] * h; p[1] += v[1] * h; p[2] += v[2] * h; turn(b, w[0] * h, w[1] * h, w[2] * h); b.touch -= h; b.wall -= h; b.rub -= h; b.bn = 0; b.nv = 0 }
    for (let it = 0; it < 2; it++) for (const j of js) this.joint(j, h)
    for (const b of bs) if (b.live) this.ground(b, h)
    for (const b of bs) if (b.live && (b.kick || !this.held) && !b.past) this.fist(b, h) // past: he strikes at the big one (lesson.js), the measured metal stops him and not the rough spheres
    this.crowd(h); this.self(h)
    for (const j of js) this.joint(j, h); this.self(h, true)
    const i = 1 / h
    for (const b of bs) { if (!b.live) continue; const v = b.v, w = b.w, up = Math.max(v[1], .9, b.bn === 1 ? -b.nv * b.e : 0); v[0] = (b.p[0] - b.p0[0]) * i; v[1] = (b.p[1] - b.p0[1]) * i; v[2] = (b.p[2] - b.p0[2]) * i; if (b.touch > 0 && v[1] > up) v[1] = up /* lifted out of the floor in one tiny step, in the slow time of a hit: that is a place, not a speed. It threw him up to the big one's head */; diff(b.q, b.q0, w); w[0] *= i; w[1] *= i; w[2] *= i; const W = Math.hypot(w[0], w[1], w[2]); if (W > 17) { const k = 17 / W; w[0] *= k; w[1] *= k; w[2] *= k } // faster than this looks like a fault and turns into leaps on the floor
      const V = Math.hypot(v[0], v[1], v[2]), most = b.kick ? 5.6 : 8; if (V > most) { const k = most / V; v[0] *= k; v[1] *= k; v[2] *= k } // nothing leaves the stage: soft edges to both sides and to the front
      const free = b.kick && (b.p[0] < this.lo || b.p[0] > this.hi) && !this.fists.some(f => Math.abs(f.x - b.p[0]) < .7) // not squeezed between a foot and the edge
      if (free && b.p[0] < this.lo && v[0] < .9) v[0] += v[0] < -.3 ? -v[0] * 1.5 : 16 * h; else if (free && b.p[0] > this.hi && v[0] > -.9) v[0] += v[0] > .3 ? -v[0] * 1.5 : -16 * h // loose parts bounce off the edge of the picture
      const ex = Math.abs(b.p[0]) - 4.75, ez = b.p[2] - .42; if (ex > 0) { const g = Math.sign(b.p[0]); if (v[0] * g > 0) v[0] *= -.35; v[0] -= g * Math.min(ex, .5) * 40 * h } if (ez > 0) { if (v[2] > 0) v[2] *= -.3; v[2] -= Math.min(ez, .5) * 40 * h }
      if (b.nv < -.45) { const e = b.e * Math.min(1, (-b.nv - .45) / 1.2); if (b.bn === 1) v[1] = Math.max(v[1], -b.nv * e); else if (b.bn === 2) v[2] = Math.max(v[2], -b.nv * e) } }
    for (const j of js) if (j.damp) { const a = j.a.w, b = j.b.w, k = 1 - Math.exp(-j.damp * h), s = j.a.ii + j.b.ii, ka = k * j.a.ii / s, kb = k * j.b.ii / s; for (let n = 0; n < 3; n++) { const d = b[n] - a[n]; a[n] += d * ka; b[n] -= d * kb } if (j.soft) for (let n = 0; n < 3; n++) { const d = (j.b.v[n] - j.a.v[n]) * k * .5, s = j.a.im + j.b.im; j.a.v[n] += d * j.a.im / s; j.b.v[n] -= d * j.b.im / s } }
  }
  joint(j, h) {
    const a = j.a, b = j.b; axis(a, j.la, A); axis(b, j.lb, B); let x = b.p[0] + B[0] - a.p[0] - A[0], y = b.p[1] + B[1] - a.p[1] - A[1], z = b.p[2] + B[2] - a.p[2] - A[2], l = Math.hypot(x, y, z)
    if (l > 1e-7) { const far = j.most && l > j.most, c = Math.max(0, l - (far ? j.most : j.slack || 0)); x /= l; y /= l; z /= l; if (c > 0) { const k = c / (give(a, A[0], A[1], A[2], x, y, z) + give(b, B[0], B[1], B[2], x, y, z) + (far ? 0 : j.soft || 0) / (h * h)); shove(a, A[0], A[1], A[2], x * k, y * k, z * k); shove(b, B[0], B[1], B[2], -x * k, -y * k, -z * k) } }
    const s = a.ii + b.ii
    if (j.hinge) { // knee and elbow: turn about z only, within a range
      axis(a, ZZ, A); axis(b, ZZ, B); x = B[1] * A[2] - B[2] * A[1]; y = B[2] * A[0] - B[0] * A[2]; z = B[0] * A[1] - B[1] * A[0]; let k = (j.stiff ?? 1) / s; turn(a, -x * a.ii * k, -y * a.ii * k, -z * a.ii * k); turn(b, x * b.ii * k, y * b.ii * k, z * b.ii * k)
      axis(a, ZZ, A); axis(a, XX, X); axis(b, XX, Y); const sn = (X[1] * Y[2] - X[2] * Y[1]) * A[0] + (X[2] * Y[0] - X[0] * Y[2]) * A[1] + (X[0] * Y[1] - X[1] * Y[0]) * A[2], cs = X[0] * Y[0] + X[1] * Y[1] + X[2] * Y[2], t = Math.atan2(sn, cs), e = t < j.hinge[0] ? j.hinge[0] - t : t > j.hinge[1] ? j.hinge[1] - t : 0
      if (e) { k = clampE(e) / s; turn(a, -A[0] * a.ii * k, -A[1] * a.ii * k, -A[2] * a.ii * k); turn(b, A[0] * b.ii * k, A[1] * b.ii * k, A[2] * b.ii * k) } }
    else if (j.swing) this.swing(j, s)
    else if (j.cone) { diff(b.q, a.q, A); const t = Math.hypot(A[0], A[1], A[2]); if (t > j.cone) { const k = clampE(t - j.cone) / t / s; turn(b, -A[0] * b.ii * k, -A[1] * b.ii * k, -A[2] * b.ii * k); turn(a, A[0] * a.ii * k, A[1] * a.ii * k, A[2] * a.ii * k) } }
  }
  // shoulder and elbow: how far the limb may lean away from a middle direction, and how far it may twist about its own length. One limit for both together let an arm lock itself in for good after a tumble
  swing(j, s) { const { u, c, lim, tw } = j.swing, a = j.a, b = j.b; axis(a, c, A); axis(b, u, B); const d = A[0] * B[0] + A[1] * B[1] + A[2] * B[2], t = Math.acos(d > 1 ? 1 : d < -1 ? -1 : d)
    if (t > lim) { let x = A[1] * B[2] - A[2] * B[1], y = A[2] * B[0] - A[0] * B[2], z = A[0] * B[1] - A[1] * B[0]; const l = Math.hypot(x, y, z) || 1, k = clampE(t - lim) / s / l; turn(b, -x * b.ii * k, -y * b.ii * k, -z * b.ii * k); turn(a, x * a.ii * k, y * a.ii * k, z * a.ii * k); axis(b, u, B) }
    const p = a.q, q = b.q, x = p[3] * q[0] - p[0] * q[3] - p[1] * q[2] + p[2] * q[1], y = p[3] * q[1] + p[0] * q[2] - p[1] * q[3] - p[2] * q[0], z = p[3] * q[2] - p[0] * q[1] + p[1] * q[0] - p[2] * q[3], w = p[3] * q[3] + p[0] * q[0] + p[1] * q[1] + p[2] * q[2]; let g = 2 * Math.atan2(x * u[0] + y * u[1] + z * u[2], w); if (g > Math.PI) g -= 2 * Math.PI; else if (g < -Math.PI) g += 2 * Math.PI
    const o = g > tw ? g - tw : g < -tw ? g + tw : 0; if (o) { const k = clampE(o) * .5 / s; turn(b, -B[0] * b.ii * k, -B[1] * b.ii * k, -B[2] * b.ii * k); turn(a, B[0] * a.ii * k, B[1] * a.ii * k, B[2] * a.ii * k) } }
  plane(b, l, r, k, h) { // k = 1: floor, 2: the wall with the letters
    axis(b, l, C); const d = k === 1 ? r - b.p[1] - C[1] : r - (b.p[2] + C[2] + this.wall); if (d <= 0) return
    if (k === 1) C[1] -= r; else C[2] -= r
    const nv = k === 1 ? b.v[1] + b.w[2] * C[0] - b.w[0] * C[2] : b.v[2] + b.w[0] * C[1] - b.w[1] * C[0]; if (nv < b.nv) { b.nv = nv; b.bn = k } // as it came in
    if (nv < -.7 && (k === 1 ? b.touch : b.wall) < -.05) this.slams.push({ k, b, v: -nv, x: b.p[0] + C[0], y: b.p[1] + C[1], z: b.p[2] + C[2] })
    if (k === 1) b.touch = .06; else b.wall = .06
    const ny = k === 1 ? 1 : 0, nz = 1 - ny, L = d / give(b, C[0], C[1], C[2], 0, ny, nz); 
    // the same point one substep ago, for friction
    const q = b.q; Y[0] = C[0]; Y[1] = C[1]; Y[2] = C[2]; const ux = q[0], uy = q[1], uz = q[2], uw = q[3]; let tx = 2 * (-uy * Y[2] + uz * Y[1]), ty = 2 * (-uz * Y[0] + ux * Y[2]), tz = 2 * (-ux * Y[1] + uy * Y[0]); const lx = Y[0] + uw * tx - uy * tz + uz * ty, ly = Y[1] + uw * ty - uz * tx + ux * tz, lz = Y[2] + uw * tz - ux * ty + uy * tx
    const p = b.q0; tx = 2 * (p[1] * lz - p[2] * ly); ty = 2 * (p[2] * lx - p[0] * lz); tz = 2 * (p[0] * ly - p[1] * lx); const ox = b.p0[0] + lx + p[3] * tx + p[1] * tz - p[2] * ty, oy = b.p0[1] + ly + p[3] * ty + p[2] * tx - p[0] * tz, oz = b.p0[2] + lz + p[3] * tz + p[0] * ty - p[1] * tx
    let fx = b.p[0] + C[0] - ox, fy = k === 1 ? 0 : b.p[1] + C[1] - oy, fz = k === 1 ? b.p[2] + C[2] - oz : 0; shove(b, C[0], C[1], C[2], 0, L * ny, L * nz)
    const f = Math.hypot(fx, fy, fz); if (f > 1e-8) { fx /= f; fy /= f; fz /= f; const F = Math.min(f / give(b, C[0], C[1], C[2], fx, fy, fz), (k === 1 ? b.mu : .35) * L); shove(b, C[0], C[1], C[2], -fx * F, -fy * F, -fz * F) }
  }
  ground(b, h) { for (const l of [b.balls, b.hull]) for (const c of l) { if (b.p[1] < b.r * 2 + .2) this.plane(b, c, c[3], 1, h); if (b.p[2] < -this.wall + b.r * 2 + .2) this.plane(b, c, c[3], 2, h) } }
  // his own shape: arms, mitts, feet and the rim of the helmet stay outside of the belly and of the head, whether they hang on him or not
  self(h, last) { const S = this.shape; if (!S) return; for (const b of this.bodies) { if (!b.live || b.thru) continue; const own = b.island === S.chest.island, arm = b.arm; if (b === S.chest || b === S.pelvis || own && (b.tight || last && !arm)) continue; const p = b.p, g = S.chest.p; if ((p[0] - g[0]) ** 2 + (p[1] - g[1]) ** 2 + (p[2] - g[2]) ** 2 > .72) continue
    for (const l of [b.balls, b.hull]) for (const c of l) { if (own && c[4]) continue; this.out(b, c, S.chest, S, h); this.out(b, c, S.pelvis, S, h); if (b !== S.head && (arm || !own)) this.orb(b, c, S.head, S, h) } } }
  out(b, c, t, S, h) { axis(b, c, C); const q = t.q, X0 = b.p[0] + C[0] - t.p[0], Y0 = b.p[1] + C[1] - t.p[1], Z0 = b.p[2] + C[2] - t.p[2]; if (X0 * X0 + Y0 * Y0 + Z0 * Z0 > .3) return
    const u = 2 * (-q[1] * Z0 + q[2] * Y0), v = 2 * (-q[2] * X0 + q[0] * Z0), w = 2 * (-q[0] * Y0 + q[1] * X0); let x = X0 + q[3] * u - q[1] * w + q[2] * v, y = Y0 + q[3] * v - q[2] * u + q[0] * w, z = Z0 + q[3] * w - q[0] * v + q[1] * u // in the resting body
    x /= S.wide; z /= S.wide; y = y / S.tall + t.c[1]; if (t === S.chest ? y < S.cut : y >= S.cut) return
    const l = Math.sqrt(x * x + z * z) || 1e-6; if (l > .31 + c[3] * 3.2) return; const r = S.at(y, x, z); if (l - r > c[3] * 3.2) return; const e = .02, dy = (S.at(y + e, x, z) - S.at(y - e, x, z)) / (2 * e), tx = -z / l * e, tz = x / l * e, dt = (S.at(y, x + tx, z + tz) - S.at(y, x - tx, z - tz)) / (2 * e), k = 1 / Math.sqrt(1 + dy * dy + dt * dt), d = c[3] + .003 - (l - r) * k * S.wide; if (d <= 0) return
    X[0] = (x / l + z / l * dt) * k; X[1] = -dy * k; X[2] = (z / l - x / l * dt) * k; axis(t, X, Y); this.part2(b, t, Math.min(d, 2.4 * h), h) }
  orb(b, c, t, S, h) { axis(b, c, C); const o = S.orb, q = t.q, X0 = b.p[0] + C[0] - t.p[0], Y0 = b.p[1] + C[1] - t.p[1], Z0 = b.p[2] + C[2] - t.p[2]; if (X0 * X0 + Y0 * Y0 + Z0 * Z0 > .16) return
    const u = 2 * (-q[1] * Z0 + q[2] * Y0), v = 2 * (-q[2] * X0 + q[0] * Z0), w = 2 * (-q[0] * Y0 + q[1] * X0), x = X0 + q[3] * u - q[1] * w + q[2] * v - o[3], y = Y0 + q[3] * v - q[2] * u + q[0] * w - o[4], z = Z0 + q[3] * w - q[0] * v + q[1] * u
    const a = x / o[0], g = y / o[1], f = z / o[2], e = Math.hypot(a, g, f) || 1e-6; X[0] = a / o[0] / e; X[1] = g / o[1] / e; X[2] = f / o[2] / e; const G = Math.hypot(X[0], X[1], X[2]), d = c[3] + .003 - (e - 1) / G; if (d <= 0) return; X[0] /= G; X[1] /= G; X[2] /= G; axis(t, X, Y); this.part2(b, t, Math.min(d, 2.4 * h), h) }
  part2(b, t, d) { const n0 = Y[0], n1 = Y[1], n2 = Y[2], x = b.p[0] + C[0] - t.p[0], y = b.p[1] + C[1] - t.p[1], z = b.p[2] + C[2] - t.p[2], firm = t.island === this.firm && b.island !== this.firm, _ = b.rub = .12, k = d / (give(b, C[0], C[1], C[2], n0, n1, n2) + (firm ? 0 : give(t, x, y, z, n0, n1, n2))); shove(b, C[0], C[1], C[2], n0 * k, n1 * k, n2 * k); if (!firm) shove(t, x, y, z, -n0 * k, -n1 * k, -n2 * k) }
  // the big fighter's feet, shins and fists: solid, and not impressed
  // What still hangs on him is only ever pushed away from the big one, never lifted, and never faster than a quick step: his flight comes from the blow, not from limbs that swing back
  fist(b, h) { const own = !b.kick; let M = 0, F = null, V = 0, nx = 0, ny = 0, nz = 0; for (const f of this.fists) { if (own && this.limp && f.arm) continue; if (Math.abs(f.x - b.p[0]) > f.r + b.r + .25 || Math.abs(f.y - b.p[1]) > f.r + b.r + .25) continue
    for (const c of b.balls) { axis(b, c, C); let x = b.p[0] + C[0] - f.x, y = b.p[1] + C[1] - f.y, z = b.p[2] + C[2] - f.z, l = Math.hypot(x, y, z) || 1e-6; const d = f.r + c[3] - l; if (d <= 0) continue; x /= l; y /= l; z /= l; if (own) { const v = 2.8 - ((b.p[0] - b.p0[0]) * this.side * .9) / h, m = Math.min(d, Math.max(0, v) * h); if (m > M) { M = m; F = f; V = 0; nz = (z < 0 ? -1 : 1) * Math.min(.4, Math.abs(z)); nx = this.side * Math.sqrt(1 - nz * nz); ny = 0; X[0] = C[0]; X[1] = C[1]; X[2] = C[2] } continue } if (y < 0 && b.p[1] < .3) { y = 0; const s = Math.hypot(x, z) || 1; x /= s; z /= s } const vn = f.vx * x + f.vy * y + f.vz * z, m = Math.min(d, Math.max(MAXPUSH + Math.max(0, vn) * 1.25, Math.min(4, 1.25 * (vn - b.v[0] * x - b.v[1] * y - b.v[2] * z))) * h); if (m > M) { M = m; F = f; V = vn; nx = x; ny = y; nz = z; X[0] = C[0]; X[1] = C[1]; X[2] = C[2] } } }
    if (!F) return; const k = M / give(b, X[0], X[1], X[2], nx, ny, nz); shove(b, X[0], X[1], X[2], nx * k, ny * k, nz * k); if (V > .9 && b.kick && this.time - (b.kicked || -9) > .3) { b.kicked = this.time; this.slams.push({ k: 3, b, v: V, f: F, x: F.x, y: F.y, z: F.z }) } } // one push per part, the strongest: many at once would add up to a leap
  crowd(h) { // loose parts against each other and against the body they came from
    const bs = this.bodies, n = bs.length; for (let i = 0; i < n; i++) { const a = bs[i]; if (!a.live) continue; for (let k = i + 1; k < n; k++) { const b = bs[k]; if (!b.live || a.island === b.island || a.ghost || b.ghost) continue; const R = a.r + b.r + .12; if (Math.abs(a.p[0] - b.p[0]) > R || Math.abs(a.p[1] - b.p[1]) > R || Math.abs(a.p[2] - b.p[2]) > R) continue
      let O = 0, nx = 0, ny = 0, nz = 0; for (const c of a.balls) { axis(a, c, A); for (const d of b.balls) { axis(b, d, B); const x = b.p[0] + B[0] - a.p[0] - A[0], y = b.p[1] + B[1] - a.p[1] - A[1], z = b.p[2] + B[2] - a.p[2] - A[2], l = Math.hypot(x, y, z) || 1e-6, o = c[3] + d[3] - l; if (o > O) { O = o; nx = x / l; ny = y / l; nz = z / l; for (let n = 0; n < 3; n++) { X[n] = A[n]; Y[n] = B[n] } } } }
      if (O > 0) { const me = this.shape?.pelvis.island ?? this.firm, fa = a.island === me, fb = b.island === me; if ((fa || fb) && ny * (fa ? 1 : -1) < 0) { ny = 0; const l = Math.hypot(nx, nz) || 1; nx /= l; nz /= l } // neither standing nor lying is he lifted by what lies around: the loose part slides away. His own back plate under him was a springboard
        const m = Math.min(O * .3, .46 * h) / ((fa ? 0 : give(a, X[0], X[1], X[2], nx, ny, nz)) + (fb ? 0 : give(b, Y[0], Y[1], Y[2], nx, ny, nz))); if (!fa) shove(a, X[0], X[1], X[2], -nx * m, -ny * m, -nz * m); if (!fb) shove(b, Y[0], Y[1], Y[2], nx * m, ny * m, nz * m) } } } // only the deepest touch of a pair, or many small pushes add up to a leap
  }
}
const Z = [0, 0, 0], ZZ = [0, 0, 1], XX = [1, 0, 0], X4 = [0, 0, 0, 1], clampE = e => e > .12 ? .12 : e < -.12 ? -.12 : e
