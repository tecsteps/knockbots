// Group 2: everything a lit surface or particle needs. FX may include this file.
struct Rect { pos: vec3f, w: f32, right: vec3f, h: f32, up: vec3f, soft: f32, color: vec3f, shadow: f32 }
struct Refl { pos: vec3f, blend: f32, bmin: vec3f, a: f32, bmax: vec3f, luma: f32 }
struct Point { pos: vec3f, radius: f32, color: vec3f, p: f32 }
struct Lamp { pos: vec3f, reach: f32, dir: vec3f, cosOut: f32, color: vec3f, cosIn: f32, haze: f32, back: f32, spill: f32, own: f32 }   // a robot's headlamp, see _lamps.wgsl
struct Glow { pos: vec3f, radius: f32, color: vec3f, air: f32 }
struct Frame {
  key: Rect, rim: Rect,
  refl: array<Refl, 4>,
  points: array<Point, 16>,
  shadow: array<mat4x4f, 3>,      // key x fighter 0, key x fighter 1, rim x both
  shadowInfo: array<vec4f, 3>,    // near, far, tan(half fov), light radius
  probeMin: vec3f, reflCount: f32,
  probeInv: vec3f, pointCount: f32,   // 1 / extent
  probeDim: vec3f, exposure: f32,
  fogColor: vec3f, fogDensity: f32,
  fogHeight: f32, fogFalloff: f32, floorY: f32, mirrorOn: f32,
  ambient: vec3f, screenMask: f32,    // multiplier for dramatic dimming (intro, KO)
  flags: vec4f,                       // x: coat allowed, y: rim on fighters, z: detail, w: lightmap scale
  life: vec4f,                        // x: some sign is not at full light, y: entries in dim, z: rain
  loss: array<vec4f, 8>,              // light missing per lightmap layer and share channel
  dim: array<vec4f, 4>, dimGain: vec4f,   // direction and cosine of dimmed signs in the reflection captures
  sign: array<mat4x4f, 2>,            // shadow views of the first two arena lights, both fighters in one map
  signInfo: array<vec4f, 2>,          // near, far, tan(half fov), light radius; radius 0: no such light
  signPos: array<vec4f, 2>,           // w: index in points
  signShare: array<vec4f, 4>,         // light x lightmap layer: colour of its baked share, w: channel of the share picture, -1 none
  street: vec4f,                      // light of the street lamps on moving things below height w
  fogSun: vec4f, floorMap: vec4f, sunInfo: vec4f,      // haze towards the key light and its power; place in the world -> lightmap of the floor; x: channel of the key mask with leaves in it, -1 none
  lamps: array<Lamp, 2>, burst: Point, glow: array<Glow, 4>,
  lampInfo: vec4f,                    // robot lights: x on, y density of the air. Their shadows use the maps of the key (0, 1) and of the rim (2: burst)
  show: array<vec4f, 41>,             // light show: _led.wgsl
  looseShadow: mat4x4f, looseInfo: vec4f,      // parts lying around, seen from the key light (as shadow, shadowInfo; radius 0: none)
  looseCount: vec4f, loose: array<vec4f, 24>,  // x: how many; centre and radius of the balls that stand for them
}
@group(2) @binding(0) var<uniform> frame: Frame;
@group(2) @binding(1) var tShadow: texture_depth_2d_array;
@group(2) @binding(2) var sCmp: sampler_comparison;
@group(2) @binding(3) var tMask: texture_2d<f32>;        // r key, g rim, b ambient occlusion
@group(2) @binding(4) var tSh: texture_3d<f32>;
@group(2) @binding(5) var tRefl: texture_cube_array<f32>;
@group(2) @binding(6) var tLut: texture_2d_array<f32>;   // 0 LTC matrix, 1 LTC/DFG terms
@group(2) @binding(7) var tDetail: texture_2d_array<f32>;
@group(2) @binding(8) var tMirror: texture_2d<f32>;
@group(2) @binding(9) var tLightmap: texture_2d_array<f32>;
@group(2) @binding(10) var tKeyMask: texture_2d<f32>;
@group(2) @binding(11) var sLin: sampler;                // linear, clamp
@group(2) @binding(12) var sRep: sampler;                // linear, repeat, anisotropic

@group(2) @binding(14) var tShare: texture_2d<f32>;      // what up to four signs per layer add to the lightmaps, layers below each other
fn lightmapLoss(uv: vec2f, layer: i32) -> vec3f {
  let s = textureSampleLevel(tShare, sLin, vec2f(uv.x, (uv.y + f32(layer)) * .5), 0.);
  let q = s * s;
  let k = layer * 4;
  return frame.loss[k].rgb * q.r + frame.loss[k + 1].rgb * q.g + frame.loss[k + 2].rgb * q.b + frame.loss[k + 3].rgb * q.a;
}

// Baked light of the two sign lights that a fighter keeps from this place.
fn signBlocked(uv: vec2f, layer: i32, vis: vec2f) -> vec3f {
  let s = textureSampleLevel(tShare, sLin, vec2f(uv.x, (uv.y + f32(layer)) * .5), 0.);
  let q = s * s; let a = frame.signShare[layer]; let b = frame.signShare[2 + layer];
  var o = vec3f(0.);
  if (a.w >= 0.) { o += a.rgb * q[i32(a.w)] * (1. - vis.x); }
  if (b.w >= 0.) { o += b.rgb * q[i32(b.w)] * (1. - vis.y); }
  return o;
}

fn luma(c: vec3f) -> f32 { return dot(c, vec3f(.2126, .7152, .0722)); }

// L1 probes with Geomerics' non-linear reconstruction: no negative lobes and
// a directional light keeps its contrast. Returns irradiance / pi.
struct Sh { r: vec4f, g: vec4f, b: vec4f }
fn probeAt(p: vec3f) -> Sh {
  let q = clamp((p - frame.probeMin) * frame.probeInv, vec3f(0.), vec3f(1.));
  let t = (q * (frame.probeDim - 1.) + .5) / frame.probeDim;
  let z = t.z / 3.;
  return Sh(textureSampleLevel(tSh, sLin, vec3f(t.xy, z), 0.), textureSampleLevel(tSh, sLin, vec3f(t.xy, z + 1. / 3.), 0.), textureSampleLevel(tSh, sLin, vec3f(t.xy, z + 2. / 3.), 0.));
}
fn shChannel(c: vec4f, n: vec3f) -> f32 {
  let l = length(c.yzw);
  let r = min(l / max(c.x, 1e-5), .98);
  let q = .5 + .5 * dot(c.yzw, n) / max(l, 1e-6);
  let p = 1. + 2. * r;
  let a = (1. - r) / (1. + r);
  return c.x * (a + (1. - a) * (p + 1.) * pow(max(q, 0.), p));
}
fn shIrradiance(s: Sh, n: vec3f) -> vec3f { return vec3f(shChannel(s.r, n), shChannel(s.g, n), shChannel(s.b, n)); }

const REFL_MIPS = 6.;
// Up to four box-projected probes, blended by how deep the point sits in each box.
fn reflection(p: vec3f, r: vec3f, rough: f32) -> vec4f {   // a: mean luminance of the used probes
  var sum = vec4f(0.);
  var total = 0.;
  for (var i = 0; i < i32(frame.reflCount); i++) {
    let b = frame.refl[i];
    let e = min(p - b.bmin, b.bmax - p);
    let w = clamp(min(e.x, min(e.y, e.z)) / b.blend + 1., .004, 1.) / (.2 + distance(p, b.pos));
    let t = max((b.bmax - p) / r, (b.bmin - p) / r);
    let d = p + r * max(min(t.x, min(t.y, t.z)), 0.) - b.pos;
    // Parallax fades out with roughness, where the box is only a guess.
    let c = textureSampleLevel(tRefl, sLin, mix(normalize(d), r, rough * rough), i, rough * REFL_MIPS).rgb;
    sum += vec4f(c, b.luma) * w;
    total += w;
  }
  sum /= max(total, 1e-4);
  for (var i = 0; i < i32(frame.life.y); i++) {      // captures were taken with every sign on
    let q = frame.dim[i];
    let k = smoothstep(q.w - .06 - rough * .5, q.w + .01, dot(r, q.xyz)) * (1. - .7 * rough);
    sum = vec4f(sum.rgb * mix(1., frame.dimGain[i], k), sum.a);
  }
  return sum;
}

fn fog(p: vec3f, eye: vec3f) -> vec4f {   // rgb in-scattered, a transmittance
  let d = p - eye;
  let l = length(d);
  let k = frame.fogFalloff;
  let dy = select(d.y, 1e-3, abs(d.y) < 1e-3);
  let h = exp(-k * (eye.y - frame.fogHeight)) * (1. - exp(-k * dy)) / (k * dy);
  let t = exp(-frame.fogDensity * l * min(h, 40.));
  var c = frame.fogColor;
  if (frame.fogSun.r > 0.) { c += frame.fogSun.rgb * pow(clamp(dot(d / l, normalize(frame.key.pos - eye)) * .5 + .5, 0., 1.), frame.fogSun.w); }
  return vec4f(c * (1. - t), t);
}

// Moving shadow of leaves on the floor. The key mask holds it in a channel of its own; the wind shifts the place where it is read.
fn leafShade(uv: vec2f, p: vec3f) -> f32 {
  if (frame.sunInfo.x < 0.) { return 1.; }
  let t = view.life.x; let g = gustAt(p, t);
  let o = vec2f(sin(t * 1.9 + p.x * 1.1 + p.z * .7) + .5 * sin(t * 3.7 + p.x * 2.3), cos(t * 1.6 + p.x * .8 - p.z * 1.3) * .6) * (.02 + .05 * g);
  return textureSampleLevel(tKeyMask, sLin, uv + o * frame.floorMap.yw, 0.)[i32(frame.sunInfo.x)];
}
// The key light at any place above the floor: what lies between it and the light also shades the point of the floor behind it on the same ray.
fn keyAbove(p: vec3f) -> f32 {
  if (frame.floorMap.y == 0.) { return 1.; }
  let l = normalize(frame.key.pos - p); let q = p - l * ((p.y - frame.floorY) / max(l.y, .05));
  let uv = vec2f(frame.floorMap.x + frame.floorMap.y * q.x, frame.floorMap.z + frame.floorMap.w * q.z);
  if (any(uv < vec2f(.002)) || any(uv > vec2f(.998))) { return 1.; }
  return textureSampleLevel(tKeyMask, sLin, uv, 0.).r * mix(1., leafShade(uv, q), .55);      // a fighter keeps some sun under the tree
}

// ------------------------------------------------- linearly transformed cosines
fn ltcUv(nv: f32, rough: f32) -> vec2f { return vec2f(rough, sqrt(1. - nv)) * (63. / 64.) + .5 / 64.; }
fn edge(a: vec3f, b: vec3f) -> vec3f {
  let x = dot(a, b);
  let y = abs(x);
  let n = .8543985 + (.4965155 + .0145206 * y) * y;
  let d = 3.4175940 + (4.1616724 + y) * y;
  let v = n / d;
  let t = select(.5 * inverseSqrt(max(1. - x * x, 1e-7)) - v, v, x > 0.);
  return cross(a, b) * t;
}
// Emits towards cross(right, up). m: tangent-space (or inverse LTC) matrix.
fn ltcRect(m: mat3x3f, l: Rect, p: vec3f) -> f32 {
  let c = l.pos - p;
  if (dot(cross(l.right, l.up), c) >= 0.) { return 0.; }
  let r = l.right * l.w;
  let u = l.up * l.h;
  let a = normalize(m * (c - r - u));
  let b = normalize(m * (c + r - u));
  let d = normalize(m * (c + r + u));
  let e = normalize(m * (c - r + u));
  var f = edge(a, b) + edge(b, d) + edge(d, e) + edge(e, a);
  f = select(-f, f, dot(f, m * c) > 0.);
  let len = length(f);          // horizon clipping through the equivalent sphere (Hill)
  return max((len * len + f.z) / (len + 1.), 0.);
}
struct Ltc { inv: mat3x3f, dfg: vec2f }
fn ltcSetup(basis: mat3x3f, nv: f32, rough: f32) -> Ltc {   // basis: rows T, B, N already transposed
  let uv = ltcUv(nv, rough);
  let a = textureSampleLevel(tLut, sLin, uv, 0, 0.);
  let b = textureSampleLevel(tLut, sLin, uv, 1, 0.);
  return Ltc(mat3x3f(vec3f(a.x, 0., a.y), vec3f(0., 1., 0.), vec3f(a.z, 0., a.w)) * basis, b.xy);
}
fn viewBasis(n: vec3f, v: vec3f) -> mat3x3f {
  let t = normalize(v - n * dot(v, n) + vec3f(1e-5, 0., 0.));
  return transpose(mat3x3f(t, cross(n, t), n));
}

// ------------------------------------------------------------ direct shadows
fn shadowTap(uv: vec2f, layer: i32, z: f32) -> f32 { return textureSampleCompareLevel(tShadow, sCmp, uv, layer, z); }
struct ShadowPos { uv: vec2f, z: f32, lin: f32, inside: bool }
fn shadowPos(p: vec3f, layer: i32) -> ShadowPos { return shadowIn(frame.shadow[layer], p); }
fn shadowIn(m: mat4x4f, p: vec3f) -> ShadowPos {
  let c = m * vec4f(p, 1.);
  let q = c.xyz / c.w;
  let uv = q.xy * vec2f(.5, -.5) + .5;
  return ShadowPos(uv, min(q.z, .999999), c.w, c.w > 0. && all(uv > vec2f(.004)) && all(uv < vec2f(.996)));
}
// Four taps, for tiers without the screen-space mask and for particles.
fn shadowCheap(p: vec3f, layer: i32) -> f32 {
  let s = shadowPos(p, layer);
  if (!s.inside) { return 1.; }
  let r = 1.6 / 1024.;
  return .25 * (shadowTap(s.uv + vec2f(-r, -.4 * r), layer, s.z) + shadowTap(s.uv + vec2f(.4 * r, -r), layer, s.z) + shadowTap(s.uv + vec2f(r, .4 * r), layer, s.z) + shadowTap(s.uv + vec2f(-.4 * r, r), layer, s.z));
}
