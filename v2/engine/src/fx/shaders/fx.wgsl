//#include "_common.wgsl"
//#include "_light.wgsl"
// Every particle is a function of its burst, its index and the clock.
struct Burst {
  pos: vec3f, birth: f32,
  dir: vec3f, cone: f32,
  speed: vec2f, drag: f32, grav: f32,
  life: vec2f, window: f32, end: f32,
  size: vec2f, grow: f32, stretch: f32,
  color: vec3f, gain: f32,
  ext: vec3f, shape: f32,
  kind: f32, seed: f32, count: f32, param: f32,
}
struct Fx { time: f32, shutter: f32, gloss: f32, warp: f32, opts: vec4f }
@group(1) @binding(0) var<storage, read> bursts: array<Burst>;
@group(1) @binding(1) var<storage, read> trail: array<vec4f>;      // 6 x 32: position, time (negative: empty)
@group(1) @binding(2) var<uniform> fx: Fx;
@group(1) @binding(3) var tPuffA: texture_2d<f32>;                 // light from right, left, top, bottom
@group(1) @binding(4) var tPuffB: texture_2d<f32>;                 // light from front, back; opacity
@group(1) @binding(5) var tScene: texture_2d<f32>;                 // resolved forward colour, tone weighted
@group(2) @binding(13) var tDepth: texture_depth_2d;
const NONE = vec4f(0., 0., 0., -1.);                               // clipped

// ------------------------------------------------------------------- noise
fn pcg(v0: vec3u) -> vec3u {
  var v = v0 * 1664525u + 1013904223u;
  v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
  v ^= v >> vec3u(16u);
  v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
  return v;
}
fn rnd(seed: f32, i: u32, k: u32) -> vec3f { return vec3f(pcg(vec3u(bitcast<u32>(seed), i, k)) >> vec3u(8u)) / 16777216.; }
fn ball(r: vec3f) -> vec3f {               // uniform in the unit ball
  let z = r.x * 2. - 1.; let a = r.y * 2. * PI; let q = sqrt(max(1. - z * z, 0.));
  return vec3f(q * cos(a), q * sin(a), z) * pow(r.z, .3333);
}
fn hash2(p: vec2i, s: u32) -> vec2f { return vec2f(pcg(vec3u(vec2u(p + 32768), s)).xy >> vec2u(8u)) / 16777216.; }
fn vnoise(p: vec2f) -> f32 {
  let i = vec2i(floor(p)); let f = fract(p); let u = f * f * (3. - 2. * f);
  return mix(mix(hash2(i, 1u).x, hash2(i + vec2i(1, 0), 1u).x, u.x), mix(hash2(i + vec2i(0, 1), 1u).x, hash2(i + vec2i(1, 1), 1u).x, u.x), u.y);
}
fn fbm2(p: vec2f) -> f32 { return vnoise(p) * .5 + vnoise(p * 2.03 + 11.) * .27 + vnoise(p * 4.1 + 5.) * .15 + vnoise(p * 8.3 + 3.) * .08; }
fn cells(p: vec2f) -> vec2f {              // distance to the nearest border, cell id
  let i = vec2i(floor(p)); var a = 9.; var b = 9.; var id = 0.;
  for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) {
    let q = i + vec2i(x, y); let h = hash2(q, 7u); let d = length(vec2f(q) + h - p);
    if (d < a) { b = a; a = d; id = h.x; } else if (d < b) { b = d; }
  } }
  return vec2f(b - a, id);
}

// ------------------------------------------------------------------ motion
struct Fly { p: vec3f, v: vec3f, tail: vec3f, bounces: f32, rest: f32 }    // rest: seconds since it came to rest, or -1
fn at(p: vec3f, v: vec3f, k: f32, g: f32, t: f32) -> vec3f {
  let e = 1. - exp(-k * t); let f = vec3f(0., -g / k, 0.);
  return p + (v - f) * (e / k) + f * t;
}
fn velocity(v: vec3f, k: f32, g: f32, t: f32) -> vec3f { let e = exp(-k * t); return v * e - vec3f(0., g / k, 0.) * (1. - e); }
// Time until the path meets the floor. The height is concave in time, so
// Newton from beyond the apex converges from the outside.
fn landing(h: f32, vy: f32, k: f32, g: f32) -> f32 {
  let apex = log(1. + k * max(vy, 0.) / g) / k;
  var t = max((vy + sqrt(max(vy * vy + 2. * g * h, 0.))) / g, apex + .004);
  for (var i = 0; i < 5; i++) {
    let e = exp(-k * t); let y = h + (vy + g / k) * (1. - e) / k - g * t / k; let d = vy * e - g / k * (1. - e);
    t = max(t - y / min(d, -.02), apex + .002);
  }
  return t;
}
fn fly(p0: vec3f, v0: vec3f, k: f32, g: f32, age: f32, back: f32, hits: i32, bounce: f32, slip: f32, r: vec3f) -> Fly {
  var p = p0; var v = v0; var t = age; let floorY = frame.floorY;
  p.y = max(p.y, floorY + .004);
  if (g <= .05) { return Fly(at(p, v, k, g, t), velocity(v, k, g, t), at(p, v, k, g, max(t - back, 0.)), 0., -1.); }
  for (var n = 0; n <= hits; n++) {
    let l = landing(p.y - floorY, v.y, k, g);
    if (t < l) { return Fly(at(p, v, k, g, t), velocity(v, k, g, t), at(p, v, k, g, max(t - back, 0.)), f32(n), -1.); }
    p = at(p, v, k, g, l); p.y = floorY + .003; let w = velocity(v, k, g, l); t -= l;
    let s = (fract(r * (3.7 + f32(n))) - .5) * length(w) * .35;
    v = vec3f(w.x * slip + s.x, -w.y * bounce * (.7 + .6 * fract(r.x * 9.1 + f32(n) * .37)), w.z * slip + s.z);
    if (n == hits || v.y < .25) { break; }
  }
  let q = p + vec3f(v.x, 0., v.z) * (1. - exp(-9. * t)) / 9.;             // slides out
  return Fly(q, vec3f(v.x, 0., v.z) * exp(-9. * t), q, 9., t);
}
struct Birth { ok: bool, age: f32, life: f32, p: vec3f, v: vec3f, r: vec3f, q: vec3f, size: f32 }
fn born(slot: u32, i: u32) -> Birth { let b = &bursts[slot];
  var o: Birth;
  o.r = rnd((*b).seed, i, 1u); o.q = rnd((*b).seed, i, 2u); let s = rnd((*b).seed, i, 3u); let e = rnd((*b).seed, i, 4u);
  o.age = fx.time - (*b).birth - (*b).window * s.x; o.life = mix((*b).life.x, (*b).life.y, s.y * s.y);
  o.ok = o.age >= 0. && o.age < o.life && !((*b).end > 0. && fx.time >= (*b).end);
  o.size = mix((*b).size.x, (*b).size.y, s.z * s.z);
  var u = ball(o.r); let speed = mix((*b).speed.x, (*b).speed.y, o.q.x * o.q.x * .6 + o.q.x * .4); let shape = i32((*b).shape);
  o.p = (*b).pos + (*b).ext * (e * 2. - 1.);
  if (shape == 1) { u.z *= .13; }                                         // flat towards the camera
  o.v = normalize((*b).dir + u * (*b).cone + vec3f(1e-5)) * speed;
  if (shape == 2) {                                                       // along the floor, all around
    let a = (f32(i) + o.r.x) / (*b).count * 2. * PI; let d = vec3f(cos(a), 0., sin(a));
    o.p = (*b).pos + d * (*b).ext.x * (.7 + .6 * o.r.y); o.v = d * speed + vec3f(0., (*b).dir.y * speed * o.r.z, 0.) + vec3f((*b).dir.x, 0., (*b).dir.z) * speed * .5;
  }
  if (shape == 3) {                                                       // a disc whose axis leans from (*b).dir to the camera
    let n = normalize(normalize(view.eye.xyz - (*b).pos) + (*b).dir * .55); let x = normalize(cross(vec3f(0., 1., 0.), n)); let y = cross(n, x); let a = (f32(i) + o.r.x) / (*b).count * 2. * PI;
    o.v = (x * cos(a) + y * sin(a)) * speed + u * (*b).cone * speed;
  }
  if (shape == 4) {                                                       // along the crescent, see arcPoint
    o.p = arcPoint((*b).pos, (*b).dir.x, (*b).param, o.r.x * 2. - 1., .92 + .16 * o.r.y) + (e - .5) * (*b).ext;
    o.v = vec3f((*b).dir.x, (*b).dir.y, 0.) * speed + u * (*b).cone * speed;
  }
  return o;
}
// The Crimson Arc: a blade-shaped arc, s = -1 bottom .. 1 top. front.x is its leading edge.
fn arcPoint(front: vec3f, face: f32, radius: f32, s: f32, k: f32) -> vec3f {
  let a = s * 1.32;
  return vec3f(front.x + face * radius * (cos(a) * k - 1.), front.y + radius * 1.02 * sin(a), front.z + .34 * radius * sin(a));
}

// ------------------------------------------------------------------- light
fn exposed(c: vec3f) -> vec3f { return c / max(frame.exposure, .01); }   // brightness over display white, in scene units
// Hot steel: white-yellow, orange, red, dark. t: 1 fresh .. 0 cold.
fn heat(t: f32) -> vec3f { let q = clamp(t, 0., 1.); return vec3f(smoothstep(.0, .30, q), pow(q, 1.75) * .80, pow(q, 4.) * .52) * (q * q * 1.2 + .06); }
fn beamed(l: Rect, p: vec3f) -> vec4f {    // direction, irradiance / pi of a surface that faces the light
  let c = l.pos - p; let d2 = max(dot(c, c), .01); let d = c * inverseSqrt(d2);
  return vec4f(d, max(-dot(normalize(cross(l.right, l.up)), d), 0.) * 4. * l.w * l.h / (PI * d2));
}
fn glow(p: vec3f, i: i32) -> vec4f {       // point light: direction, falloff
  let q = frame.points[i]; let d = q.pos - p; let d2 = dot(d, d);
  let w = clamp(1. - d2 * d2 / (q.radius * q.radius * q.radius * q.radius), 0., 1.);
  return vec4f(d * inverseSqrt(max(d2, 1e-6)), w * w / max(d2, .03) / PI);
}
fn keyShadow(p: vec3f) -> f32 { return shadowCheap(p, 0) * shadowCheap(p, 1) * frame.screenMask; }
struct Lit { diffuse: vec3f, spec: vec3f }
fn litSurface(p: vec3f, n: vec3f, v: vec3f, rough: f32, f0: vec3f) -> Lit {
  let nv = clamp(dot(n, v), .03, 1.); let basis = viewBasis(n, v); let ltc = ltcSetup(basis, nv, rough); let brdf = f0 * ltc.dfg.x + (1. - f0) * ltc.dfg.y;
  let key = frame.key.color * keyShadow(p); let r = reflect(-v, n);
  var o = Lit(shIrradiance(probeAt(p), n) + frame.ambient + key * ltcRect(basis, frame.key, p), (reflection(p, r, rough).rgb + key * ltcRect(ltc.inv, frame.key, p)) * brdf);
  for (var i = 0; i < i32(frame.pointCount); i++) {
    let g = glow(p, i); let c = frame.points[i].color * g.w; o.diffuse += c * max(dot(n, g.xyz), 0.);
    o.spec += c * brdf * pow(max(dot(r, g.xyz), 0.), 2. / (rough * rough + .01)) * 2.;
  }
  return o;
}
fn sceneDistance(px: vec2f) -> f32 { return view.proj.z / max(textureLoad(tDepth, vec2i(px), 0), 1e-6); }
fn toEye(p: vec3f) -> vec3f { return normalize(view.eye.xyz - p); }
fn right() -> vec3f { return vec3f(view.view[0].x, view.view[1].x, view.view[2].x); }
fn up() -> vec3f { return vec3f(view.view[0].y, view.view[1].y, view.view[2].y); }
fn corner(k: u32) -> vec2f { return vec2f(f32(k & 1u), f32(k >> 1u)) * 2. - 1.; }
fn pixel(w: f32) -> f32 { return 2. * w / (view.size.y * view.proj.y); }   // metres per pixel at view distance w

// ------------------------------------------------------------------ sparks
struct SparkOut { @builtin(position) pos: vec4f, @location(0) uv: vec2f, @location(1) @interpolate(flat) c: vec3f, @location(2) p: vec3f, @location(3) @interpolate(flat) dark: f32 }
fn spark(k: u32, id: u32, mirrored: bool) -> SparkOut {
  let slot = id >> 12u; let b = &bursts[slot]; let i = id & 4095u; var o: SparkOut; o.pos = NONE; let s = born(slot, i);
  if (!s.ok) { return o; }
  let kind = i32((*b).kind); let x = s.age / s.life;
  var f = fly(s.p, s.v, (*b).drag, (*b).grav, s.age, fx.shutter * (*b).stretch, 2, .42, .62, s.r);
  if (kind == 1) {                         // embers ride the turbulence they are in
    let w = (sin(vec3f(3.1, 2.3, 2.7) * s.age * (2. + 2. * s.q) + s.r * 6.28) - sin(s.r * 6.28)) * .10 * min(s.age * 3., 1.); f.p += w; f.tail += w;
    f.p.y = max(f.p.y, frame.floorY + .004); f.tail.y = max(f.tail.y, frame.floorY + .004);
  }
  var c = heat(select(.72 + .28 * s.q.y, .50 + .22 * s.q.y, kind == 1) * exp(-s.age * (1.2 + 1.8 * s.q.z) / max((*b).life.y, .05)) * (1. - .55 * x));
  if (kind == 2) { c = vec3f(1.) * (1. - x) * step(.25, fract(s.r.x * 7. + s.age * 31.)); }
  let cold = kind == 0 && (*b).param > 0.; if (cold) { c = vec3f(pow(1. - x, 1.3)); }      // a guard strikes cold sparks with a dark edge, so that they read against a bright sky
  c *= (*b).color * (*b).gain * smoothstep(1., .78, x) * select(.55 + .9 * s.q.y, .22 + 1.9 * s.q.y * s.q.y * s.q.y, kind == 0) * select(1., .75, f.bounces > .5);
  if (kind == 0) { c *= mix(.22, 1., smoothstep(.02, .14, distance(f.p, (*b).pos))); }      // the many that are still in one place would burn a white hole over the contact
  if (mirrored) { let m = 2. * frame.floorY; f.p.y = m - f.p.y; f.tail.y = m - f.tail.y; }
  let clip = view.viewProj * vec4f(f.p, 1.); if (clip.w < .2) { return o; }
  let e = toEye(f.p); var a = f.p - f.tail; let l = length(a); a = select(up(), a / max(l, 1e-6), l > 1e-4);
  let side = normalize(cross(a, e) + vec3f(1e-6, 0., 0.));
  let half = s.size * .5 * mix(1., .55, x); let thin = max(half, pixel(clip.w) * .62); var wide = thin;
  if (mirrored) { let h = abs(f.p.y - frame.floorY); wide = thin + h * .035; c *= thin / wide * exp(-h * 1.1); }
  let q = corner(k); let w = select(f.tail - a * thin * 1.2, f.p + a * thin * 1.2, q.y > 0.) + side * q.x * wide * select(1.9, 3.6, cold);
  o.pos = view.viewProj * vec4f(w, 1.); o.uv = vec2f(q.x, q.y * .5 + .5); o.c = exposed(c) * half / thin; o.p = w; o.dark = select(0., (*b).param * smoothstep(1., .55, x) * half / thin, cold && !mirrored);
  return o;
}
fn sparkShape(uv: vec2f) -> f32 { let d = 1. - uv.x * uv.x; return d * d * (.35 + .65 * uv.y) * smoothstep(0., .18, uv.y) * smoothstep(1., .86, uv.y); }
@vertex fn vs_spark(@builtin(vertex_index) k: u32, @builtin(instance_index) id: u32) -> SparkOut { return spark(k, id, false); }
@fragment fn fs_spark(v: SparkOut) -> @location(0) vec4f {
  if (v.dark <= 0.) { return vec4f(v.c * sparkShape(v.uv), 0.); }
  let x = abs(v.uv.x); return vec4f(v.c * sparkShape(vec2f(min(x * 1.9, 1.), v.uv.y)), v.dark * smoothstep(1., .55, x) * smoothstep(0., .25, v.uv.y) * smoothstep(1., .9, v.uv.y));
}
// The same sparks seen in the floor. The planar mirror is drawn before the
// effects, so they are mirrored here and kept to pixels that show the floor.
@vertex fn vs_mirror(@builtin(vertex_index) k: u32, @builtin(instance_index) id: u32) -> SparkOut { return spark(k, id, true); }
@fragment fn fs_mirror(v: SparkOut) -> @location(0) vec4f {
  let d = v.p - view.eye.xyz; let s = (frame.floorY - view.eye.y) / min(d.y, -1e-4); let z = view.proj.z / v.pos.z * s;
  let on = 1. - smoothstep(.006, .02, abs(sceneDistance(v.pos.xy) / z - 1.));
  let f = .04 + .96 * pow(1. - abs(normalize(d).y), 5.);
  return vec4f(v.c * sparkShape(v.uv) * on * f * fx.gloss, 0.);
}

// ------------------------------------------------------------------- puffs
struct PuffOut {
  @builtin(position) pos: vec4f, @location(0) uv: vec2f, @location(1) p: vec3f, @location(2) @interpolate(flat) cell: vec3f, @location(3) @interpolate(flat) c: vec4f,
  @location(4) @interpolate(flat) r: vec3f, @location(5) @interpolate(flat) l: vec3f, @location(6) @interpolate(flat) t: vec3f, @location(7) @interpolate(flat) d: vec3f, @location(8) @interpolate(flat) f: vec3f, @location(9) @interpolate(flat) b: vec3f,
  @location(10) @interpolate(flat) key: vec3f, @location(11) @interpolate(flat) size: f32,
}
@vertex fn vs_puff(@builtin(vertex_index) k: u32, @builtin(instance_index) id: u32) -> PuffOut {
  let slot = id >> 12u; let b = &bursts[slot]; let i = id & 4095u; var o: PuffOut; o.pos = NONE; let s = born(slot, i);
  if (!s.ok) { return o; }
  let x = s.age / s.life; var p = at(s.p, s.v, (*b).drag, (*b).grav, s.age);
  p += (sin(vec3f(1.3, 1.9, 1.1) * s.age + s.r * 6.28) - sin(s.r * 6.28)) * (*b).stretch * .16;
  let size = s.size * (1. + ((*b).grow - 1.) * (1. - exp(-3.2 * x)) / .96);
  p.y = max(p.y, frame.floorY + size * .28);
  let a = s.q.x * 6.283 + (s.q.y - .5) * 1.1 * s.age; let ca = cos(a); let sa = sin(a);
  let n = toEye(p); let rx = normalize(cross(vec3f(0., 1., 0.), n)); let ry = cross(n, rx); let R = rx * ca + ry * sa; let U = ry * ca - rx * sa;
  let q = corner(k); let w = p + (R * q.x + U * q.y) * size;
  o.pos = view.viewProj * vec4f(w, 1.); if ((view.viewProj * vec4f(p, 1.)).w < size + .4) { o.pos = NONE; return o; }
  o.uv = vec2f(q.x, -q.y) * .5 + .5; o.p = w; o.size = size;
  o.cell = vec3f(min(x, .999) * 7., floor(s.q.z * 3.999) + 4. * (*b).param, 0.);
  let f = fog(p, view.eye.xyz);
  o.c = vec4f((*b).color, (*b).gain * smoothstep(0., .07, x) * pow(1. - x, 1.35) * f.a);
  // Light per side. Probes and far lights once per puff, the key with shadows per pixel.
  let sh = probeAt(p); var dir = array<vec3f, 6>(R, -R, U, -U, n, -n); var sum: array<vec3f, 6>;
  let rim = beamed(frame.rim, p);
  for (var j = 0; j < 6; j++) {
    sum[j] = (shIrradiance(sh, dir[j]) + frame.ambient) * .19;
    let c = max(dot(rim.xyz, dir[j]), 0.); sum[j] += frame.rim.color * (rim.w * c * c * .16 * frame.flags.y);
    for (var m = 0; m < i32(frame.pointCount); m++) { let g = glow(p, m); let e = max(dot(g.xyz, dir[j]), 0.); sum[j] += frame.points[m].color * (g.w * e * e * .6); }
  }
  o.r = sum[0]; o.l = sum[1]; o.t = sum[2]; o.d = sum[3]; o.f = sum[4]; o.b = sum[5];
  let key = beamed(frame.key, p); o.key = vec3f(dot(key.xyz, R), dot(key.xyz, U), dot(key.xyz, n)) * sqrt(key.w * .55);
  return o;
}
@fragment fn fs_puff(v: PuffOut) -> @location(0) vec4f {
  let uv = clamp(v.uv, vec2f(.006), vec2f(.994)); let c0 = floor(v.cell.x); let t = v.cell.x - c0;
  let u0 = (vec2f(c0, v.cell.y) + uv) / 8.; let u1 = (vec2f(min(c0 + 1., 7.), v.cell.y) + uv) / 8.;
  let a = mix(textureSampleLevel(tPuffA, sLin, u0, 0.), textureSampleLevel(tPuffA, sLin, u1, 0.), t);
  let b = mix(textureSampleLevel(tPuffB, sLin, u0, 0.), textureSampleLevel(tPuffB, sLin, u1, 0.), t);
  if (b.z < .004) { discard; }
  let gap = sceneDistance(v.pos.xy) - view.proj.z / v.pos.z; let soft = smoothstep(0., 1., gap / (v.size * .55) + .02);
  let k = v.key; let k2 = k * k;           // squared cosines: their sum over the sides is the key's strength
  let lit = select(a.y, a.x, k.x > 0.) * k2.x + select(a.w, a.z, k.y > 0.) * k2.y + select(b.y, b.x, k.z > 0.) * k2.z;
  let c = v.r * a.x + v.l * a.y + v.t * a.z + v.d * a.w + v.f * b.x + v.b * b.y + frame.key.color * lit * keyShadow(v.p);
  return vec4f(c * v.c.rgb, b.z) * v.c.a * soft;
}

// ------------------------------------------------- chips, slabs, ice, flakes
struct ChipOut { @builtin(position) pos: vec4f, @location(0) p: vec3f, @location(1) @interpolate(flat) c: vec4f, @location(2) @interpolate(flat) kind: vec2f, @location(3) l: vec3f }
fn turn(axis: vec3f, a: f32) -> vec4f { return vec4f(axis * sin(a * .5), cos(a * .5)); }
fn rotate(q: vec4f, v: vec3f) -> vec3f { return v + 2. * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
fn boxCorner(k: u32, seed: f32, i: u32, rough: f32) -> vec3f {
  let f = k / 6u; let a = f / 2u; let s = select(1., -1., (f & 1u) == 1u);
  var o = array<u32, 6>(0u, 1u, 2u, 2u, 1u, 3u); let c = o[k % 6u]; var u = f32(c & 1u) * 2. - 1.; let w = f32(c >> 1u) * 2. - 1.; u *= s;
  var p = vec3f(0.); p[a] = s; p[(a + 1u) % 3u] = u; p[(a + 2u) % 3u] = w;
  let id = u32(p.x > 0.) + u32(p.y > 0.) * 2u + u32(p.z > 0.) * 4u;
  return p + (rnd(seed, i, 20u + id) - .5) * rough * 2.;
}
fn spikePoint(k: u32, r: vec3f) -> vec3f {     // six-sided crystal, base at y = 0, tip at y = 1
  var next = array<u32, 9>(0u, 1u, 0u, 0u, 1u, 1u, 0u, 1u, 0u); var ring = array<u32, 9>(0u, 0u, 1u, 1u, 0u, 1u, 1u, 1u, 2u); let j = k % 9u;
  if (ring[j] == 2u) { return vec3f((r.x - .5) * .5, 1., (r.y - .5) * .5); }
  let a = f32((k / 9u + next[j]) % 6u); let g = a / 6. * 2. * PI + r.z; let high = ring[j] == 1u;
  let rad = (.8 + .4 * fract(r.y * 5. + a * .61)) * select(1., .84, high);
  return vec3f(cos(g) * rad, select(0., .70 + (fract(r.z * 3. + a * .43) - .5) * .18, high), -sin(g) * rad);
}
@vertex fn vs_chip(@builtin(vertex_index) k: u32, @builtin(instance_index) id: u32) -> ChipOut {
  let slot = id >> 12u; let b = &bursts[slot]; let i = id & 4095u; var o: ChipOut; o.pos = NONE; let kind = i32((*b).kind); let s = born(slot, i);
  if (!s.ok) { return o; }
  let out = smoothstep(1., .9, s.age / s.life); var l: vec3f; var w: vec3f; let tint = rnd((*b).seed, i, 5u);
  if (kind == 24) {                            // grows out of the floor, leaning along the wave
    let e = clamp(s.age * 13., 0., 1.); let g = 1. - pow(1. - e, 3.) + .06 * sin(e * PI); let h = s.size * g; let wide = s.size * (.13 + .10 * s.q.z) * (.45 + .55 * g);
    l = spikePoint(k, s.r); let lean = normalize(vec3f((*b).dir.x * (.25 + .5 * s.q.x) + (s.r.x - .5) * .5, 1., (s.r.y - .5) * .9));
    let x = normalize(cross(lean, vec3f(0., 0., 1.))); let z = cross(x, lean);
    w = vec3f(s.p.x, frame.floorY - .01, s.p.z) + x * l.x * wide + lean * l.y * h + z * l.z * wide;
  } else {
    var dims = vec3f(1., .09, .62); var rough = .30;
    if (kind == 21) { dims = vec3f(1., .20 + .26 * s.q.y * s.q.y, .55 + .3 * s.q.z); rough = .52; } if (kind == 23) { dims = vec3f(1., .34, .42); rough = .55; }
    l = boxCorner(k, (*b).seed, i, rough) * dims * s.size * .5 * out;
    var c = s.p; var rest = -1.;
    let axis = normalize(ball(s.q.zxy) + vec3f(1e-4)); let spin = mix(9., 34., s.r.z) * select(1., .32, kind == 21) * s.age;
    var q = turn(axis, spin + s.q.x * 6.28);
    if (kind == 22) {                          // circles the palm and falls inwards; param: strength 0..1
      let rad = ((*b).speed.x + ((*b).speed.y - (*b).speed.x) * s.q.x) * (1. - .75 * s.age / s.life); let sp = 5.5 / sqrt(max(rad, .05)); let a = s.r.x * 6.28 + s.age * sp;
      let tilt = (s.r.y - .5) * 1.5; let d = vec3f(cos(a), sin(a) * sin(tilt), sin(a) * cos(tilt)); c = (*b).pos + d * rad * vec3f(1., 1., .9); l *= (*b).param;
    } else {
      let f = fly(s.p, s.v, (*b).drag, (*b).grav, s.age, 0., 2, select(.34, .16, kind == 21), .58, s.r); c = f.p; rest = f.rest;
      if (rest >= 0.) { q = normalize(mix(q, turn(vec3f(0., 1., 0.), s.q.y * 6.28), smoothstep(0., .07, rest))); c.y += dims.y * s.size * .5 * smoothstep(0., .07, rest); }
    }
    w = c + rotate(q, l);
  }
  o.pos = view.viewProj * vec4f(w, 1.); o.p = w; o.l = l; o.kind = vec2f((*b).kind, tint.y);
  // A share of the flakes shows its bare back.
  o.c = vec4f((*b).color * (.8 + .4 * tint.x), select(0., 1., tint.z < (*b).param && kind == 20)); if (kind == 24) { o.kind.y = l.y; }
  return o;
}
@fragment fn fs_chip(v: ChipOut) -> @location(0) vec4f {
  let e = toEye(v.p); var n = normalize(cross(dpdx(v.p), dpdy(v.p))); n = select(n, -n, dot(n, e) < 0.); let kind = i32(v.kind.x); let f = fog(v.p, view.eye.xyz);
  if (kind >= 23) {                            // ice: clear edges, cloudy core, never a light source
    var d = litSurface(v.p, n, e, .10, vec3f(.03)); let t = refract(-e, n, 1. / 1.31);      // as cold in a sunset as in a cold store, like Frost himself
    d.diffuse = mix(d.diffuse, vec3f(luma(d.diffuse)), .80); d.spec = mix(d.spec, vec3f(luma(d.spec)), .55);
    let cloud = select(.35, mix(.62, .12, smoothstep(.05, .9, v.kind.y)) + .28 * vnoise(v.p.xy * 34.), kind == 24);
    let behind = reflection(v.p, t, .28 + cloud * .5).rgb; let through = mix(behind, vec3f(luma(behind)), .65) * v.c.rgb; let edge = pow(1. - max(dot(n, e), 0.), 2.);
    let body = through * (1. - cloud) * .8 + d.diffuse * vec3f(.80, .89, .96) * (cloud * .8 + .12); let a = clamp(.52 + cloud * .5 + edge * .3, 0., .97);
    let own = exposed(vec3f(.42, .62, .78)) * (.15 + .30 * edge) * (.55 + .45 * cloud);      // as in icePatch: an edge to see in a dark hall
    return vec4f(((max(body, own) * a + d.spec * 1.6) * f.a + f.rgb * a), a);
  }
  let bare = max(v.c.a, select(0., 1., kind == 22 && v.kind.y > .55)); let slab = kind == 21; let rough = select(mix(.42, .30, bare), .92, slab); let f0 = mix(vec3f(.04), vec3f(.56, .53, .50), bare);
  let grain = select(1., .72 + .5 * fbm2((v.l.xy + v.l.zx) * 60.), slab); let d = litSurface(v.p, n, e, rough, f0);
  return vec4f((d.diffuse * v.c.rgb * grain * (1. - bare) + d.spec) * f.a + f.rgb, 1.);
}

// ------------------------------------------------------------------- fluid
struct DropOut { @builtin(position) pos: vec4f, @location(0) uv: vec2f, @location(1) p: vec3f, @location(2) @interpolate(flat) c: vec4f, @location(3) @interpolate(flat) k: vec4f }
@vertex fn vs_drop(@builtin(vertex_index) k: u32, @builtin(instance_index) id: u32) -> DropOut {
  let slot = id >> 12u; let b = &bursts[slot]; let i = id & 4095u; var o: DropOut; o.pos = NONE; let s = born(slot, i); let water = i32((*b).kind) == 31;
  if (!s.ok) { return o; }
  if (i32((*b).kind) == 32) {                     // the shade a slab or crystal of the same seed throws on the floor
    var c = s.p; var r = s.size * .62; if ((*b).grav > 0.) { c = fly(s.p, s.v, (*b).drag, (*b).grav, s.age, 0., 2, .16, .58, s.r).p; } else { r = s.size * .26 * clamp(s.age * 13., 0., 1.); }
    let h = max(c.y - frame.floorY, 0.); let e = r * (1. + h * 1.6); let u = corner(k); o.pos = view.viewProj * vec4f(c.x + u.x * e, frame.floorY + .002, c.z + u.y * e, 1.); o.uv = u; o.c = vec4f(0., 0., 0., (*b).gain * smoothstep(1., .9, s.age / s.life) / (1. + h * 5.)); o.k.x = 2.; return o;
  }
  let q = corner(k); let p = vec3f(s.p.x, max(s.p.y, frame.floorY + .004), s.p.z); let l = landing(p.y - frame.floorY, s.v.y, (*b).drag, (*b).grav); var w: vec3f;
  if (s.age < l) {
    let c = at(p, s.v, (*b).drag, (*b).grav, s.age); let t = at(p, s.v, (*b).drag, (*b).grav, max(s.age - fx.shutter * .7, 0.)); var a = c - t; let n = length(a); a = select(vec3f(0., 1., 0.), a / max(n, 1e-6), n > 1e-4);
    let own = s.size * .5; let half = max(own, pixel((view.viewProj * vec4f(c, 1.)).w) * .75); o.c.a = own / half; let side = normalize(cross(a, toEye(c)) + vec3f(1e-6, 0., 0.)); w = select(t - a * half, c + a * half, q.y > 0.) + side * q.x * half;
    o.k = vec4f(0., s.r.x, 1., select(0., -1., water));
  } else {
    if (water) { return o; }
    let c = at(p, s.v, (*b).drag, (*b).grav, l); let v = velocity(s.v, (*b).drag, (*b).grav, l); let sp = length(v.xz); let d = select(vec3f(1., 0., 0.), vec3f(v.x, 0., v.z) / max(sp, 1e-4), sp > .1);
    let r = s.size * (1.6 + 1.7 * s.q.y) * (1. - exp(-(s.age - l) * 26.)); let long = 1. + min(sp * .55, 1.7);
    w = vec3f(c.x, frame.floorY + .0025 + .0004 * s.r.z, c.z) + d * q.x * r * long + vec3f(-d.z, 0., d.x) * q.y * r;
    o.k = vec4f(1., s.r.x, smoothstep(1., .85, s.age / s.life), long);
  }
  o.pos = view.viewProj * vec4f(w, 1.); o.uv = q; o.p = w; o.c = vec4f((*b).color, (*b).gain * select(1., o.c.a, o.c.a > 0.)); return o;
}
@fragment fn fs_drop(v: DropOut) -> @location(0) vec4f {
  let r = length(v.uv); if (v.k.x > 1.5) { return vec4f(0., 0., 0., v.c.a * (1. - smoothstep(.15, 1., r))); }
  let e = toEye(v.p); var n: vec3f; var a: f32;
  if (v.k.x < .5) {
    if (abs(v.uv.x) > 1.) { discard; } n = normalize(right() * v.uv.x + up() * v.uv.y * .4 + e * sqrt(max(1. - v.uv.x * v.uv.x, .05))); a = smoothstep(1., .7, r * .8 + abs(v.uv.x) * .2);
  } else {
    let g = atan2(v.uv.y, v.uv.x); let edge = .74 + .20 * (vnoise(vec2f(cos(g), sin(g)) * 2.3 + v.k.y * 40.) - .5) * 2.; let h = clamp((edge - r) / .22, 0., 1.);
    if (h <= 0.) { discard; } a = smoothstep(0., .35, h); let t = normalize(v.uv + vec2f(1e-4)) * (1. - h) * .55; n = normalize(vec3f(t.x, 1., t.y));
  }
  let d = litSurface(v.p, n, e, .09, vec3f(.04)); let o = a * v.c.a * v.k.z;
  if (v.k.w < -.5) { let s = probeAt(v.p); return vec4f((d.diffuse * v.c.rgb + vec3f(s.r.x, s.g.x, s.b.x) * .30 * v.c.rgb) * a * v.c.a * .75 + (d.spec * 1.6 * min(v.c.a * 1.6, 1.) + reflection(v.p, refract(-e, n, .75), .12).rgb * .42 * v.c.a) * a, a * v.c.a * .5); }      // thrown water is full of air: it scatters
  return vec4f(d.diffuse * v.c.rgb * o + d.spec * a * v.k.z, o);
}

// ------------------------------------------------------------ floor decals
struct DecalOut { @builtin(position) pos: vec4f, @location(0) uv: vec2f, @location(1) p: vec3f, @location(2) @interpolate(flat) id: u32 }
@vertex fn vs_decal(@builtin(vertex_index) k: u32, @builtin(instance_index) id: u32) -> DecalOut {
  let slot = id >> 12u; let b = &bursts[slot]; var o: DecalOut; o.pos = NONE; if (fx.time < (*b).birth || fx.time > (*b).birth + (*b).life.y) { return o; }
  let q = corner(k); let d = normalize(vec3f((*b).dir.x, 0., (*b).dir.z) + vec3f(1e-5, 0., 0.));
  let w = vec3f((*b).pos.x, frame.floorY + select(.0045, .010, i32((*b).kind) == 44), (*b).pos.z) + d * q.x * (*b).ext.x + vec3f(-d.z, 0., d.x) * q.y * (*b).ext.z;
  o.pos = view.viewProj * vec4f(w, 1.); o.uv = q; o.p = w; o.id = id >> 12u; return o;
}
// Frost's ice on the floor. size: half width and half depth of the plate, the rest of the quad is margin. param: grown 0..1, stretch: melted 0..1.
fn icePatch(v: DecalOut, slot: u32, m: vec2f, o: vec2f) -> vec4f { let b = &bursts[slot];
  let big = fbm2(m * 3.1 + o); let n = fbm2(m * 9. + o + 3.); let r = .20; let w = max(abs(m) - (*b).size + r, vec2f(0.)); let melt = (*b).stretch;
  let sd = length(w) - r + min(max(abs(m.x) - (*b).size.x, abs(m.y) - (*b).size.y) + r, 0.) + (big - .5) * .11 + (n - .5) * .035;      // metres to the edge, inside negative; the edge wavers by a few centimetres around the zone of the rules
  let fern = cells(m * vec2f(9., 7.) + o + n * 1.3); let young = 1. - (*b).param; let s = sd + young * (.62 + .55 * (n - .5) + .30 * (fern.y - .5));      // it runs out from the middle in needles
  let hole = smoothstep(0., .10, melt * 1.25 - .22 - (big * .55 + n * .45) * 1.15 + smoothstep(-.10, 0., sd) * -.10);      // melting: water stands in more and more holes
  let film = smoothstep(.030, -.010, s); if (film <= 0.) { return vec4f(0.); }
  let ice = smoothstep(.004, -.008, s) * (1. - hole); let rim = smoothstep(-.075, -.004, s) * ice; let sg = sign(m) * (w + vec2f(1e-4)); let out = sg / length(sg);
  let bump = vec2f(vnoise(m * 26. + o), vnoise(m * 26. + o + 17.)) - .5; let tilt = out * rim * .85 + bump * mix(.10, .03, hole) + (vec2f(vnoise(m * 5. + o), vnoise(m * 5. + o + 7.)) - .5) * .12;
  let e = toEye(v.p); let u = normalize(vec3f(tilt.x, 1., tilt.y)); let d = litSurface(v.p, u, e, mix(.16, .06, hole), vec3f(.03));
  let c1 = cells(m * 3.3 + o + (n - .5) * .5); let c2 = cells(m * 8.1 + o + 5.); let crack = (smoothstep(.05, .0, c1.x) + .45 * smoothstep(.06, .0, c2.x) * step(.45, c1.y)) * (1. - melt);
  let bubble = smoothstep(.62, .80, vnoise(m * 44. + o)) * smoothstep(.45, .65, big); let needle = smoothstep(.30, .0, fern.x) * smoothstep(-.30, -.02, s);
  let cloud = clamp(.20 + .42 * smoothstep(.35, .75, big) + .30 * crack + .22 * bubble + .34 * needle + .40 * rim + young * .3, 0., 1.);
  let grey = mix(d.diffuse, vec3f(luma(d.diffuse)), .55); let a = ice * mix(cloud * .92 + .06, .30, melt * .4);
  let own = exposed(vec3f(.42, .62, .78)) * (.030 + .12 * cloud + .15 * rim) * ice;      // light that goes round inside the ice: next to nothing in a lit hall, enough to find the edge in a dark one
  let wet = film * (1. - ice); let water = wet * .34 * smoothstep(1., .97, melt); let edge = smoothstep(.030, .004, s) * (1. - smoothstep(.004, -.012, s)) * .40;      // the plate throws a hair of shade on the floor around it
  let shine = mix(d.spec, vec3f(luma(d.spec)), .35) * (ice * 1.25 + wet * .8); let alpha = clamp(a + (1. - a) * max(water, edge), 0., .96);
  return vec4f(max(grey * vec3f(.80, .90, .98) * (.42 + .52 * cloud), own / max(a, .1)) * a + shine, alpha);
}
@fragment fn fs_decal(v: DecalOut) -> @location(0) vec4f {
  let slot = v.id; let b = &bursts[slot]; let kind = i32((*b).kind); let age = fx.time - (*b).birth; let life = smoothstep((*b).life.y, (*b).life.y * .8, age); let m = v.uv * (*b).ext.xz; let r = length(v.uv); let o = vec2f((*b).seed * 7.13, (*b).seed * 3.7);
  if (kind == 40) { let a = smoothstep(1., .1, r + (fbm2(m * 7. + o) - .5) * .9) * (*b).gain * life; return vec4f(vec3f(.012) * a, a); }
  if (kind == 41) {                            // plates cracked by a blow: fine dark gaps, wider near the centre, a few crushed cells
    let q = m + (vec2f(vnoise(m * 9. + o), vnoise(m * 9. + o + 19.)) - .5) * .09; let c = cells(q * 5.2 + o); let f = cells(q * 13. + o + 5.);
    let fade = smoothstep(1., .25, r + (vnoise(m * 4. + o) - .5) * .5); let w = .05 * fade;
    let gap = max(smoothstep(w, w * .3, c.x) * step(.38, fract(c.y * 7.) + fade * .5), smoothstep(.05, .01, f.x) * smoothstep(.55, .95, fade)); let powder = fade * fade * .30 * vnoise(m * 30.);
    let a = gap * fade; let e = toEye(v.p); let l = shIrradiance(probeAt(v.p), vec3f(0., 1., 0.)) + frame.key.color * beamed(frame.key, v.p).w * .8 * keyShadow(v.p);
    let g = (a + powder * (1. - a)) * (*b).gain * life; return vec4f((vec3f(.010) * a + (*b).color * l * powder * (1. - a)) * (*b).gain * life, g);
  }
  if (kind == 42) {                            // frost creeping along a lane; param: metres the front has covered
    let along = (v.uv.x * .5 + .5) * (*b).ext.x * 2.; let n = fbm2(m * 6. + o); let c = cells(m * 11. + o + n * 1.4); let front = (*b).param - along + (n - .5) * .5;
    let a0 = smoothstep(0., .35, front) * smoothstep(0., .45, along + (n - .5) * .3) * smoothstep(1., .35, abs(v.uv.y) + (n - .5) * 1.1); let fern = smoothstep(.22, .02, c.x) * .5 + .5 * smoothstep(.35, .75, n); let a = a0 * (.25 + .6 * fern) * (*b).gain * life;
    let u = normalize(vec3f((vnoise(m * 60. + o) - .5) * .35, 1., (vnoise(m * 60. + o + 9.) - .5) * .35)); let d = litSurface(v.p, u, toEye(v.p), .34, vec3f(.04)); return vec4f(d.diffuse * vec3f(.74, .82, .88) * a + d.spec * a, a);
  }
  if (kind == 44) { return icePatch(v, slot, m, o) * life; }
  // Scuff: rubber and bare scratches along the slide.
  let streak = smoothstep(.42, .78, vnoise(vec2f(m.x * 3., m.y * 85.) + o)) * (.5 + .5 * vnoise(vec2f(m.x * 11., m.y * 170.) + o));
  let a = streak * smoothstep(1., .3, abs(v.uv.x)) * smoothstep(1., .4, abs(v.uv.y)) * (*b).gain * life; return vec4f(vec3f(.016) * a, a);
}

// ------------------------------------------ flash, rings, arcs, jets, sheets
struct SheetOut { @builtin(position) pos: vec4f, @location(0) uv: vec2f, @location(1) p: vec3f, @location(2) @interpolate(flat) id: u32, @location(3) k: vec4f }
fn boltPoint(a: vec3f, b: vec3f, s: f32, seed: f32, amp: f32) -> vec3f {
  let d = b - a; let x = normalize(cross(d, vec3f(.13, .3, 1.))); let y = normalize(cross(d, x)); var o = vec2f(0.); var f = 3.; var g = amp;
  for (var i = 0u; i < 4u; i++) {
    let q = s * f; let c = floor(q); let t = q - c; let r0 = rnd(seed, u32(c), 30u + i).xy; let r1 = rnd(seed, u32(c) + 1u, 30u + i).xy; o += (mix(r0, r1, t) - .5) * g; f *= 2.3; g *= .52;
  }
  return a + d * s + (x * o.x + y * o.y) * length(d) * smoothstep(0., .08, s) * smoothstep(1., .92, s);
}
fn trailPoint(t: u32, x: f32) -> vec4f {
  let i = clamp(u32(x), 0u, 30u); let f = x - f32(i); let base = t * 32u; let b = trail[base + i]; let c = trail[base + i + 1u]; if (b.w < 0. || c.w < 0.) { return vec4f(0., 0., 0., -1.); }
  var a = trail[base + max(i, 1u) - 1u]; var d = trail[base + min(i + 2u, 31u)]; if (a.w < 0. || i == 0u) { a = 2. * b - c; } if (d.w < 0. || i == 30u) { d = 2. * c - b; }
  return vec4f(.5 * (2. * b.xyz + (c.xyz - a.xyz) * f + (2. * a.xyz - 5. * b.xyz + 4. * c.xyz - d.xyz) * f * f + (3. * b.xyz - a.xyz - 3. * c.xyz + d.xyz) * f * f * f), mix(b.w, c.w, f));
}
fn discAxes(slot: u32) -> mat3x3f { let b = &bursts[slot];             // stretch 0: flat on the floor, 1: facing the camera, leaning along dir
  if ((*b).stretch < .5) { return mat3x3f(vec3f(1., 0., 0.), vec3f(0., 0., -1.), vec3f(0., 1., 0.)); }
  let n = normalize(toEye((*b).pos) + (*b).dir * .55); let x = normalize(cross(vec3f(0., 1., 0.), n)); return mat3x3f(x, cross(n, x), n);
}
fn ringSize(slot: u32, x: f32) -> f32 { let b = &bursts[slot]; return mix((*b).size.x, (*b).size.y, 1. - pow(1. - x, 2.6)); }
@vertex fn vs_sheet(@builtin(vertex_index) k: u32, @builtin(instance_index) id: u32) -> SheetOut {
  let slot = id >> 12u; let b = &bursts[slot]; let i = id & 4095u; let kind = i32((*b).kind); var o: SheetOut; o.pos = NONE; o.id = id >> 12u; let age = fx.time - (*b).birth; let x = age / (*b).life.y;
  if (kind != 55 && (age < 0. || x >= 1.)) { return o; }
  var w: vec3f; let q = corner(k); let side = f32(k & 1u) * 2. - 1.; let step = f32(k >> 1u); o.k = vec4f(x, 0., 0., 0.);
  if (kind == 50) { let e = toEye((*b).pos); w = (*b).pos + e * .10 + (right() * q.x + up() * q.y) * (*b).size.y; o.uv = q; }
  else if (kind == 51 || kind == 57) { let a = step / 64. * 2. * PI; let m = discAxes(slot); let r = ringSize(slot, x); let band = select((*b).ext.x * (1. - x * .5), r * (*b).ext.x, kind == 57); w = (*b).pos + (m[0] * cos(a) + m[1] * sin(a)) * (r + side * band); if ((*b).stretch < .5) { w.y = max(w.y, frame.floorY + .01); } o.uv = vec2f(side, a); }
  else if (kind == 52) {                       // instance 0 is the main arc, the others branch off it; the path changes every 2 ticks
    let sd = (*b).seed + floor(age * 30.) * 1.37; var a = (*b).pos; var z = (*b).ext; let s = step / 32.; var amp = (*b).cone; var wd = (*b).size.x;
    if (i > 0u) { let r = rnd(sd, i, 40u); let at0 = .12 + .72 * r.x; let d = z - a; let p = boltPoint(a, z, at0, sd, amp); z = p + (d * .35 + (r.yzx - .5) * length(d) * .75) * (.3 + .6 * r.z); a = p; amp *= 1.3; wd *= .45; }
    let p = boltPoint(a, z, s, sd + f32(i), amp); let n = boltPoint(a, z, min(s + .03, 1.), sd + f32(i), amp); let l = boltPoint(a, z, max(s - .03, 0.), sd + f32(i), amp);
    let c = normalize(cross(n - l, toEye(p)) + vec3f(1e-6, 0., 0.)); let px = pixel((view.viewProj * vec4f(p, 1.)).w); let h = max(wd * 9., px * 5.); w = p + c * side * h; if ((*b).grav > .5) { w = vec3f(p.x, frame.floorY + .012, p.z) + normalize(vec3f(-(n - l).z, 0., (n - l).x) + vec3f(0., 0., 1e-6)) * side * h; } o.uv = vec2f(side, s); o.k = vec4f(x, h / max(wd * .5, px * .55), min(wd * .5 / (px * .55), 1.), select(1., .45, i > 0u) * (1. - select(0., s, i > 0u)));
  }
  else if (kind == 53) { let e = toEye((*b).pos); let c = normalize(cross((*b).dir, e)); let s = q.y * .5 + .5; w = (*b).pos + (*b).dir * s * (*b).size.y + c * q.x * (*b).size.x * (.55 + .9 * s); o.uv = vec2f(q.x, s); }
  else if (kind == 54) { let s = step / 48. * 2. - 1.; let t = pow(max(1. - s * s, 0.), .7); let kk = side * .5 + .5; w = arcPoint((*b).pos, (*b).dir.x, (*b).param, s, 1. - (1. - kk) * (*b).size.x * t / (*b).param); o.uv = vec2f(1. - kk, s); }
  else if (kind == 58) {                       // a hot wire or a wisp from pos to ext. size: half width, share that is lit; param: turns of a winding; cone: 0 wire, 1 soft wisp
    let s = q.y * .5 + .5; let p = mix((*b).pos, (*b).ext, s); let e = toEye(p); let c = normalize(cross((*b).ext - (*b).pos + vec3f(1e-5, 0., 0.), e)); let px = pixel((view.viewProj * vec4f(p, 1.)).w); let own = max((*b).size.x, px * .6); let h = own * select(6., 1., (*b).cone > .5);
    w = p + c * q.x * h * mix(1., mix(1., .35, s), (*b).grow - 1.); o.uv = vec2f(q.x, s); o.k = vec4f(x, h / own, (*b).size.x / own, 0.);
  }
  else if (kind == 56) {                       // the lit part of a dial. dir: right, ext: up, both as long as the radius; size.x: half width as a share; the scale runs over 264 degrees
    let s = step / 64.; let a = (s - .5) * 4.608; w = (*b).pos + ((*b).ext * cos(a) + (*b).dir * sin(a)) * (1. + side * (*b).size.x); o.uv = vec2f(side, s);
  }
  else {                                       // glowing cut: param = trail index, gain falls with the age of each point
    let t = u32((*b).param); let s = step / 5.; let p = trailPoint(t, s); if (p.w < 0.) { return o; } let n = trailPoint(t, min(s + .2, 30.99)); let l = trailPoint(t, max(s - .2, 0.)); if (n.w < 0. || l.w < 0.) { return o; }
    let a = fx.time - p.w; let d = n.xyz - l.xyz; let c = normalize(cross(d + vec3f(1e-5, 0., 0.), toEye(p.xyz))); let h = (*b).size.x * (1. - .5 * clamp(a / (*b).life.y, 0., 1.)); w = p.xyz + c * side * h; o.uv = vec2f(side, s); o.k = vec4f(a / (*b).life.y, clamp(length(d) * 12., 0., 1.), 0., 0.);
  }
  o.pos = view.viewProj * vec4f(w, 1.); o.p = w; return o;
}
@fragment fn fs_sheet(v: SheetOut) -> @location(0) vec4f {
  let slot = v.id; let b = &bursts[slot]; let kind = i32((*b).kind); let x = min(v.k.x, 1.);      // interpolated: a hair beyond 1 makes pow() invalid
  let gap = sceneDistance(v.pos.xy) - view.proj.z / v.pos.z;
  if (kind == 58) {
    let near = smoothstep(-.03, .01, gap); let fade = (1. - x) * (1. - x);
    if ((*b).cone > .5) { let e = 1. - v.uv.x * v.uv.x; let n = .45 + .9 * vnoise(vec2f(v.p.x + v.p.y, v.p.z - v.p.y) * 9. + (*b).seed); let a = clamp(e * e * n * (*b).gain * fade * near, 0., .8); let sh = probeAt(v.p); var l = vec3f(sh.r.x, sh.g.x, sh.b.x) * 1.4; for (var i = 0; i < i32(frame.pointCount); i++) { let g = glow(v.p, i); l += frame.points[i].color * g.w * .4; } return vec4f((l + exposed((*b).color) * .10) * (*b).color * a, a * .5); }
    let d = abs(v.uv.x) * v.k.y; let core = exp(-d * d * 1.1); let halo = max(1. / (1. + d * d * 1.4) - 1. / (1. + v.k.y * v.k.y * 1.4), 0.) * .30; let lit = smoothstep((*b).size.y + .02, (*b).size.y - .16, v.uv.y) * smoothstep(0., .03, v.uv.y) * smoothstep(1., .96, v.uv.y);
    let turn = select(1., .35 + .65 * pow(.5 + .5 * cos((v.uv.y * (*b).param + v.uv.x * .25) * 6.2832), 1.5), (*b).param > .5);
    return vec4f(exposed((mix((*b).color, vec3f(1., .97, .92), .35 * core) * core * turn + (*b).color * halo) * (*b).gain * lit * v.k.z * near), 0.);
  }
  if (kind == 56) {
    let k = v.uv.y * 5.; let cell = fract(k); let on = clamp((*b).param - floor(k), 0., 1.); let e = 1. - v.uv.x * v.uv.x; let gapless = smoothstep(.03, .10, cell) * smoothstep(.97, .90, cell);
    let lit = sqrt(max(e, 0.)) * gapless * on * smoothstep(-.02, .01, gap); return vec4f(exposed(mix((*b).color, vec3f(1., .10, .02), smoothstep(3.4, 4.2, k)) * (*b).gain) * lit, lit * .85);      // amber film over a pale dial: it covers what it outshines. On the rim of the band the interpolated uv.x lies a hair beyond 1: the root of that was the black square round Brass
  }
  if (kind == 50) {
    let r = length(v.uv); if (r > 1.) { discard; } let a = atan2(v.uv.y, v.uv.x); let ray = .55 + .9 * vnoise(vec2f(cos(a), sin(a)) * 4.5 + (*b).seed * 9.); let e = 1. - r;
    let c = exp(-r * r * 95.) * 9. + exp(-r * 13. / ray) * 1.5 + exp(-r * 5.) * .10; let fade = (1. - x) * (1. - x) * smoothstep(-.35, .05, gap);
    return vec4f(exposed(mix((*b).color, vec3f(1.), exp(-r * 14.) * .7) * c * e * e * (*b).gain * fade), 0.);
  }
  if (kind == 57) {                            // pressure wave: it presses the haze and the rain together into a thin lit wall
    let e = 1. - v.uv.x * v.uv.x; let dir = vec2f(cos(v.uv.y), sin(v.uv.y)); let n = smoothstep(.22, .85, vnoise(dir * 3.1 + (*b).seed)) * (.45 + 1.1 * vnoise(dir * 17. + vec2f((*b).seed * 3., v.uv.x * 1.5))); let u = v.uv.x; let wall = smoothstep(-1., .55, u) * smoothstep(-1., .55, u) * smoothstep(1., .62, u) * (.45 + .55 * vnoise(dir * 41. + u * 2.));
    let a = clamp((*b).gain * wall * n * pow(1. - x, 1.35), 0., 1.) * smoothstep(-.05, .25, gap); let s = probeAt(v.p); var l = vec3f(s.r.x, s.g.x, s.b.x) * 1.5;
    for (var i = 0; i < i32(frame.pointCount); i++) { let g = glow(v.p, i); l += frame.points[i].color * g.w * .45; }
    return vec4f(l * (*b).color * a, a * .35);
  }
  if (kind == 51 && (*b).param > 0.) {            // the ring of a plain guard: a thin broken line of light inside a dark one
    let u = abs(v.uv.x); let n = 1.3 * smoothstep(.30, .72, vnoise(vec2f(cos(v.uv.y), sin(v.uv.y)) * 2.6 + (*b).seed)) * (.6 + .6 * vnoise(vec2f(cos(v.uv.y), sin(v.uv.y)) * 14. + (*b).seed)); let f = pow(1. - x, 1.4) * n * smoothstep(-.02, .06, gap); let line = max(1. - u * 2.2, 0.);
    return vec4f(exposed((*b).color * (*b).gain * line * line * f), clamp((*b).param * smoothstep(1., .45, u) * f, 0., 1.));
  }
  if (kind == 51) { let e = 1. - v.uv.x * v.uv.x; let n = .55 + .9 * vnoise(vec2f(cos(v.uv.y), sin(v.uv.y)) * 5. + (*b).seed); return vec4f(exposed((*b).color * (*b).gain * e * e * e * n * pow(1. - x, 1.8) * smoothstep(-.02, .06, gap)), 0.); }
  if (kind == 52) {
    let d = abs(v.uv.x) * v.k.y; let core = exp(-d * d * .7); let halo = (1. / (1. + d * d * .9) - 1. / (1. + v.k.y * v.k.y * .9)) * .20; let f = v.k.w * (1. - x * x) * v.k.z;
    return vec4f(exposed((vec3f(1.) * core * 3. + (*b).color * halo * 2.) * (*b).gain * f * smoothstep(-.12, .01, gap)), 0.);
  }
  if (kind == 53) {                            // burning jet with shock diamonds
    let s = v.uv.y; let y = abs(v.uv.x); let n = vnoise(vec2f(v.uv.x * 2.5, s * 5. - fx.time * 34.)); let edge = smoothstep(1., .15, y * (1. + s * .8) + (n - .5) * .55 * s);
    let cell = fract(s * 5.2); let diamond = smoothstep(.36, .0, abs(cell - .5) * .72 + y * 1.35) * exp(-s * 3.4); let core = exp(-y * y * 9.) * exp(-s * 2.6);
    let c = (*b).color * (edge * exp(-s * 3.0) * .55 + core * .9) + vec3f(1., .93, .85) * diamond * 2.6; return vec4f(exposed(c * (*b).gain * smoothstep(0., .05, s) * smoothstep(1., .7, s) * smoothstep(-.02, .10, gap)), 0.);
  }
  if (kind == 54) {                            // the blade of hot metal: a dark rim in front, a white-hot line, crimson behind it, torn into streaks
    let u = v.uv.x; let s = v.uv.y; let flow = fx.time * 5.; let n = fbm2(vec2f(s * 7. + (*b).seed, u * 2.4 - flow)); let grain = vnoise(vec2f(s * 120., u * 9. - fx.time * 24.)); let gust = vnoise(vec2f(s * 3.3 + 7., flow * .8));
    let ends = smoothstep(1., .62, abs(s + .08)) * mix(.65, 1., smoothstep(-.9, .5, s)); let near = smoothstep(-.02, .10, gap); let q = max(u - .075, 0.) / .925; let on = smoothstep(.055, .085, u);
    let wear = (*b).size.y; let line = q * (1.2 - .45 * gust) * .92 + wear * .42; let torn = smoothstep(line - .08, line + .16, n + .12) * smoothstep(1., .75, q) * (.55 + .6 * grain); let core = exp(-q * 30.) * (.75 + .5 * n) * mix(1., smoothstep(.30, .55, vnoise(vec2f(s * 9. + (*b).seed, 3.))), wear * .85);
    let body = torn * exp(-q * 2.2) * (.45 + .9 * grain * grain); let c = vec3f(1., .80, .58) * core * 1.5 + mix(vec3f(.62, .022, .012), vec3f(1., .20, .035), exp(-q * 7.)) * body * .85;
    let rim = smoothstep(0., .03, u) * smoothstep(.12, .07, u); let a = clamp(max(rim * .62, torn * exp(-q * 1.3) * .66 * on), 0., .9);
    return vec4f(exposed(c * (*b).color * (*b).gain * on), a * min((*b).gain * .5, 1.)) * ends * near;
  }
  let e = 1. - v.uv.x * v.uv.x; let t = 1. - x; if (t <= 0.) { discard; }    // the cut cools in the air
  let n = .6 + .8 * vnoise(vec2f(v.uv.y * 3.1, v.uv.x * 2. + (*b).seed)); return vec4f(exposed(heat(t * t * .98) * (*b).color * (pow(max(e, 0.), 3.) * 1.2 + pow(max(e, 0.), 14.) * 2.5 * t) * n * v.k.y * (*b).gain * smoothstep(-.01, .03, gap)), 0.);
}

// ------------------------------------------------- refraction of the picture
struct WarpOut { @builtin(position) pos: vec4f, @location(0) uv: vec2f, @location(1) p: vec3f, @location(2) @interpolate(flat) id: u32, @location(3) d: vec4f }
@vertex fn vs_warp(@builtin(vertex_index) k: u32, @builtin(instance_index) id: u32) -> WarpOut {
  let slot = id >> 12u; let b = &bursts[slot]; let kind = i32((*b).kind); var o: WarpOut; o.pos = NONE; o.id = id >> 12u; let age = fx.time - (*b).birth; let x = age / (*b).life.y; if (age < 0. || x >= 1.) { return o; }
  let q = corner(k); let side = f32(k & 1u) * 2. - 1.; let step = f32(k >> 1u); var w: vec3f; var d = vec3f(0.);
  if (kind == 60) { let a = step / 64. * 2. * PI; let m = discAxes(slot); d = m[0] * cos(a) + m[1] * sin(a); let r = ringSize(slot, x); w = (*b).pos + d * (r + side * r * .24); w.y = max(w.y, frame.floorY + .01); o.uv = vec2f(side, a); }
  else if (kind == 63) { let s = step / 48. * 2. - 1.; let kk = side * .5 + .5; w = arcPoint((*b).pos, (*b).dir.x, (*b).param, s, .72 + .36 * kk); d = vec3f((*b).dir.x * cos(s), sin(s), 0.); o.uv = vec2f(side, s); }
  else if (kind == 62) { let e = toEye((*b).pos); let c = normalize(cross((*b).dir, e)); let s = q.y * .5 + .5; w = (*b).pos + (*b).dir * s * (*b).size.y + c * q.x * (*b).size.x * (.6 + s); o.uv = vec2f(q.x, s); }
  else { w = (*b).pos + (right() * q.x + up() * q.y) * (*b).size.y; o.uv = q; }
  o.pos = view.viewProj * vec4f(w, 1.); o.p = w; let c = view.viewProj * vec4f(d, 0.); o.d = vec4f(normalize(vec2f(c.x, -c.y) + vec2f(1e-6)), x, 0.); return o;
}
@fragment fn fs_warp(v: WarpOut) -> @location(0) vec4f {
  let slot = v.id; let b = &bursts[slot]; let kind = i32((*b).kind); let x = v.d.z; var o = vec2f(0.); var m = 1.; var dark = 1.; var seam = vec3f(0.); let px = (*b).gain * fx.warp * view.size.y / 1080.;
  if (kind == 60) { let e = 1. - v.uv.x * v.uv.x; o = v.d.xy * e * e * px * pow(1. - x, 1.5); m = smoothstep(0., .25, e); }
  else if (kind == 63) { let e = (1. - v.uv.x * v.uv.x) * (1. - v.uv.y * v.uv.y); o = v.d.xy * e * px * (.6 + .8 * vnoise(vec2f(v.uv.y * 14., fx.time * 20.))); m = smoothstep(0., .2, e); }
  else if (kind == 62) { let e = (1. - v.uv.x * v.uv.x) * smoothstep(0., .1, v.uv.y) * (1. - v.uv.y); let q = vec2f(v.uv.x * 3., v.uv.y * 6. - fx.time * 9.); o = (vec2f(vnoise(q), vnoise(q + 31.)) - .5) * 2. * e * px; m = smoothstep(0., .2, e); }
  else {                                       // lens: pulls the background inwards around a core that swallows light
    let r = length(v.uv); if (r >= 1.) { discard; } let e = 1. - r * r; o = -normalize(v.uv * vec2f(1., -1.) + vec2f(1e-5)) * e * e * px * r * 2.2 / (r + .12); m = smoothstep(0., .18, 1. - r);
    // A hole as wide as two hands, a thin seam of gold where the light only just gets round it, and arms of darkened air that wind into it. cone: 1 when it pushes, then it opens and lets go
    let hole = mix(.34, .62, (*b).cone); let q = v.uv / max(r, 1e-3); let w = fx.time * 2.6 + 1.5 * log(max(r, .08)); let turned = vec2f(q.x * cos(w) - q.y * sin(w), q.x * sin(w) + q.y * cos(w)); let n = vnoise(turned * 1.9 + 7.); let arm = smoothstep(.35, .75, n);
    let shut = 1. - min(1., (*b).param * 1.8); dark = (1. - (1. - shut * shut) * .985 * smoothstep(hole + .05, hole - .09, r)) * (1. - (*b).param * .50 * arm * smoothstep(.96, hole + .1, r));
    let d = (r - hole - .035) * 30.; seam = exposed((*b).color) * max((*b).param, .55 * (*b).cone) * exp(-d * d) * (.45 + .75 * smoothstep(.2, .7, vnoise(turned * 2.7 + 21.)));
  }
  if (view.proj.z / v.pos.z > sceneDistance(v.pos.xy) + .25 || (kind == 60 && frame.lampInfo.x > 0.)) { discard; }      // the copied picture has no lit air in it: a ring would show as a hole
  if (kind == 60) { m *= smoothstep(.4, 3., length(o)); }                  // where nothing is bent, nothing is replaced
  let c = textureSampleLevel(tScene, sLin, (v.pos.xy + o) * view.size.zw, 0.).rgb; let u = c / max(1. - max(c.r, max(c.g, c.b)), max(.004, 1. - dark)); return vec4f((u * dark + seam) * m, m);      // 1 - dark: a lake in the sun is stored near white, some hundred times as bright; three hundredths of that were still white
}
