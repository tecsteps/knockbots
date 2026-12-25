//#include "_common.wgsl"
struct Post {
  size: vec4f,            // source width, height, inverse
  out: vec4f,             // output width, height, inverse
  p: vec4f,               // bloom, vignette, sharpen, frame seed
  q: vec4f,               // first bloom mip flag, radius, shutter, flash
}
@group(1) @binding(0) var<uniform> post: Post;
@group(1) @binding(1) var tA: texture_2d<f32>;
@group(1) @binding(2) var tB: texture_2d<f32>;
@group(1) @binding(3) var tC: texture_3d<f32>;
@group(1) @binding(4) var sL: sampler;
@group(1) @binding(5) var tV: texture_2d<f32>;

struct Full { @builtin(position) p: vec4f, @location(0) uv: vec2f }
@vertex fn vs_full(@builtin(vertex_index) i: u32) -> Full {
  let q = vec2f(f32(i & 1u) * 2., f32(i >> 1u) * 2.);
  return Full(vec4f(q.x * 2. - 1., 1. - q.y * 2., 0., 1.), q);
}
// Undo the tone weighting of the MSAA resolve.
@fragment fn fs_unweight(v: Full) -> @location(0) vec4f {
  let i = vec2i(v.p.xy); var c = textureLoad(tA, i, 0).rgb; let top = max(c.r, max(c.g, c.b));
  if (top > .62) {      // a wet edge as thin as a pixel: brighter than all around it, it is held back, or the outline breaks into white steps
    var s = 0.; let hi = vec2i(post.size.xy) - 1; for (var k = 0; k < 9; k++) { let q = textureLoad(tA, clamp(i + vec2i(k % 3, k / 3) - 1, vec2i(0), hi), 0).rgb; s += max(q.r, max(q.g, q.b)); }
    c *= min(1., max(.62, (s - top) * .125 * 2.2) / top);
  }
  return vec4f(c / max(1. - max(c.r, max(c.g, c.b)), .004), 1.);
}
// One invalid pixel would come out of the bloom chain as a black square a third of the picture wide. Bit test: the compiler may assume that there are no such numbers and drop any other one.
fn sound(c: vec3f) -> vec3f { return select(c, vec3f(0.), (bitcast<vec3u>(c) & vec3u(0x7f800000u)) == vec3u(0x7f800000u)); }
fn k4(c: vec3f) -> f32 { return 1. / (1. + max(c.r, max(c.g, c.b))); }
@fragment fn fs_down(v: Full) -> @location(0) vec4f {   // 13 taps, Jimenez 2014
  let t = post.size.zw;
  let u = v.uv;
  let a = textureSampleLevel(tA, sL, u + t * vec2f(-2., -2.), 0.).rgb; let b = textureSampleLevel(tA, sL, u + t * vec2f(0., -2.), 0.).rgb;
  let c = textureSampleLevel(tA, sL, u + t * vec2f(2., -2.), 0.).rgb; let d = textureSampleLevel(tA, sL, u + t * vec2f(-2., 0.), 0.).rgb;
  let e = textureSampleLevel(tA, sL, u, 0.).rgb; let f = textureSampleLevel(tA, sL, u + t * vec2f(2., 0.), 0.).rgb;
  let g = textureSampleLevel(tA, sL, u + t * vec2f(-2., 2.), 0.).rgb; let h = textureSampleLevel(tA, sL, u + t * vec2f(0., 2.), 0.).rgb;
  let i = textureSampleLevel(tA, sL, u + t * vec2f(2., 2.), 0.).rgb; let j = textureSampleLevel(tA, sL, u + t * vec2f(-1., -1.), 0.).rgb;
  let k = textureSampleLevel(tA, sL, u + t * vec2f(1., -1.), 0.).rgb; let l = textureSampleLevel(tA, sL, u + t * vec2f(-1., 1.), 0.).rgb;
  let m = textureSampleLevel(tA, sL, u + t * vec2f(1., 1.), 0.).rgb;
  let m0 = (j + k + l + m) * .25; let m1 = (a + b + d + e) * .25; let m2 = (b + c + e + f) * .25; let m3 = (d + e + g + h) * .25; let m4 = (e + f + h + i) * .25;
  if (post.q.x > 0.) {   // firefly weighting on the first mip only
    let g0 = sound(m0); let g1 = sound(m1); let g2 = sound(m2); let g3 = sound(m3); let g4 = sound(m4);
    let w = vec4f(k4(g1), k4(g2), k4(g3), k4(g4)) * .125; let w0 = k4(g0) * .5;
    return vec4f((g0 * w0 + g1 * w.x + g2 * w.y + g3 * w.z + g4 * w.w) / (w0 + dot(w, vec4f(1.))), 1.);
  }
  return vec4f(m0 * .5 + (m1 + m2 + m3 + m4) * .125, 1.);
}
@fragment fn fs_up(v: Full) -> @location(0) vec4f {      // 3x3 tent, blended over the finer mip
  let t = post.size.zw;
  var s = vec3f(0.);
  for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) {
    s += textureSampleLevel(tA, sL, v.uv + t * vec2f(f32(x), f32(y)), 0.).rgb * f32((2 - abs(x)) * (2 - abs(y)));
  } }
  return vec4f(s / 16., post.q.y);
}
// Mirror chain keeps premultiplied coverage in alpha.
@fragment fn fs_mirror(v: Full) -> @location(0) vec4f {
  let t = post.size.zw;
  var s = textureSampleLevel(tA, sL, v.uv, 0.) * 2.;
  s += textureSampleLevel(tA, sL, v.uv + t * vec2f(-1.5, -.5), 0.) + textureSampleLevel(tA, sL, v.uv + t * vec2f(.5, -1.5), 0.);
  s += textureSampleLevel(tA, sL, v.uv + t * vec2f(1.5, .5), 0.) + textureSampleLevel(tA, sL, v.uv + t * vec2f(-.5, 1.5), 0.);
  return s / 6.;
}
// Motion blur: fastest velocity per 16 px tile, then a short gather along it.
@fragment fn fs_tile(v: Full) -> @location(0) vec4f {
  let o = vec2i(v.p.xy) * 16;
  let hi = vec2i(textureDimensions(tA)) - 1;
  var m = vec2f(0.); var l = 0.;
  for (var y = 0; y < 16; y += 2) { for (var x = 0; x < 16; x += 2) {
    let q = textureLoad(tA, min(o + vec2i(x, y), hi), 0).xy; let k = dot(q, q);
    if (k > l) { l = k; m = q; }
  } }
  return vec4f(m, 0., 1.);
}
// Every tap is one moment of the open shutter: what moves far enough to stand on this pixel at that moment covers it, else
// the pixel keeps its own colour. The share of covered moments is the opacity of the smear, so its edge fades out evenly.
// One tap per pixel of travel and filtered reads: no dither pattern is needed, and none can show up as dots.
fn reach(v: vec2f, dir: vec2f, d: f32) -> f32 { return clamp(abs(dot(v, dir)) * .5 - d + .75, 0., 1.); }
@fragment fn fs_blur(v: Full) -> @location(0) vec4f {
  let i = vec2i(v.p.xy); let t = i / 16; let th = vec2i(textureDimensions(tB)) - 1;
  let c = textureLoad(tA, i, 0);
  var m = vec2f(0.); var l = 0.;
  for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) {
    let q = textureLoad(tB, clamp(t + vec2i(x, y), vec2i(0), th), 0).xy * post.size.xy; let k = dot(q, q);
    if (k > l) { l = k; m = q; }
  } }
  let shutter = post.q.z; let longest = post.size.y * .026;     // 28 px at 1080 lines
  m *= shutter; l = length(m);
  if (l < 1.) { return c; }
  m *= min(1., longest / l); l = min(l, longest);
  let px = post.size.xy * shutter;
  // The velocity buffer has one sample per pixel, the colour has four: on an outline the fastest neighbour counts.
  var own = textureLoad(tV, i, 0).xy; let last = vec2i(post.size.xy) - 1;
  for (var k = 0; k < 4; k++) { let q = textureLoad(tV, clamp(i + vec2i((k & 1) * 2 - 1, (k & 2) - 1), vec2i(0), last), 0).xy; if (dot(q, q) > dot(own, own)) { own = q; } }
  own *= px; let o = length(own); own *= min(1., longest / max(o, .001));
  let n = i32(clamp(ceil(l), 4., 28.));
  var s = vec3f(0.);
  for (var k = 0; k < n; k++) {
    // Pixels that move themselves look along their own path on every second tap: hand and shoulder smear in different directions.
    let path = select(m, own, o > 1. && (k & 1) == 1);
    let f = (f32(k) + .5) / f32(n) - .5; let way = path * f; let d = length(way); let dir = path / max(length(path), .001);
    let uv = v.uv + way * post.size.zw;
    let a = max(reach(textureSampleLevel(tV, sL, uv, 0.).xy * px, dir, d), reach(own, dir, d));
    s += mix(c.rgb, textureSampleLevel(tA, sL, uv, 0.).rgb, a);
  }
  return vec4f(s / f32(n), 1.);
}
// Tone map, grade (both inside the 3D table), vignette. Output is gamma-encoded.
@fragment fn fs_tone(v: Full) -> @location(0) vec4f {
  var c = textureLoad(tA, vec2i(v.p.xy), 0).rgb;
  if (post.p.z > .5) { return vec4f(c, 1.); }       // debug views: raw 0..1 values
  c = mix(c, textureSampleLevel(tB, sL, v.uv, 0.).rgb, post.p.x);
  if (post.q.x > 0.) { c = max(c, textureSampleLevel(tV, sL, v.uv, 0.).rgb * post.q.x); }      // light show: the last flash still stands in the eye
  let q = (v.uv - .5) * vec2f(1., .82);
  c *= mix(1., 1. - smoothstep(.12, .62, dot(q, q) * 2.1), post.p.y);
  c *= 1. + post.p.w;
  let s = clamp((log2(max(c, vec3f(1e-6))) + 12.) / 17., vec3f(0.), vec3f(1.));
  return vec4f(textureSampleLevel(tC, sL, s * (47. / 48.) + .5 / 48., 0.).rgb, 1.);
}
// Contrast-adaptive sharpening (FSR 1 RCAS, MIT) plus dither to 8 bits.
fn ld(p: vec2i) -> vec3f { return textureLoad(tA, clamp(p, vec2i(0), vec2i(post.size.xy) - 1), 0).rgb; }
fn srgb(o: vec3f) -> vec3f { return select(1.055 * pow(max(o, vec3f(1e-6)), vec3f(1. / 2.4)) - .055, o * 12.92, o <= vec3f(.0031308)); }
fn ign(p: vec2f) -> f32 { return fract(52.9829189 * fract(dot(p, vec2f(.06711056, .00583715)))); }
// A pixel that at most one of its eight neighbours resembles is no detail but a dot: a line thinner than a pixel that broke up. It takes the mean of its surroundings. Two neighbours alike are a line and stay.
// Not in front of black: stars are dots.
fn undot(e: vec3f, i: vec2i, b: vec3f, d: vec3f, f: vec3f, h: vec3f) -> vec3f {
  let L = vec3f(.299, .587, .114); let y = dot(e, L); let c = vec4f(dot(b, L), dot(d, L), dot(f, L), dot(h, L));
  if (dot(vec4f(c >= vec4f(y)), vec4f(1.)) > 1.5 && dot(vec4f(c <= vec4f(y)), vec4f(1.)) > 1.5) { return e; }      // two above it and two below: no dot, and most of the picture is done
  let j = ld(i + vec2i(-1, -1)); let k = ld(i + vec2i(1, -1)); let l = ld(i + vec2i(-1, 1)); let q = ld(i + vec2i(1, 1)); let g = vec4f(dot(j, L), dot(k, L), dot(l, L), dot(q, L));
  // the second brightest and the second darkest of the eight
  let up = max(c, g); let dn = min(c, g); let t = max(up.xy, up.zw); let s = min(up.xy, up.zw); let u = min(dn.xy, dn.zw); let r = max(dn.xy, dn.zw);
  let hi = max(min(t.x, t.y), max(max(s.x, s.y), max(max(dn.x, dn.y), max(dn.z, dn.w)))); let lo = min(max(u.x, u.y), min(min(r.x, r.y), min(min(up.x, up.y), min(up.z, up.w))));
  let m = (b + d + f + h + j + k + l + q) * .125; let far = y - dot(m, L);
  return mix(e, m, clamp(max(y - hi, lo - y) / max(abs(far), 2e-3), 0., 1.) * smoothstep(.03, .10, lo) * .85);
}
@fragment fn fs_sharpen(v: Full) -> @location(0) vec4f {
  let i = vec2i(v.p.xy);
  let b = ld(i + vec2i(0, -1)); let d = ld(i + vec2i(-1, 0)); let f = ld(i + vec2i(1, 0)); let h = ld(i + vec2i(0, 1)); let e = undot(ld(i), i, b, d, f, h);
  let mn = min(min(b, d), min(f, h)); let mx = max(max(b, d), max(f, h));
  let hitMin = mn / (4. * mx + 1e-4);
  let hitMax = (1. - mx) / (4. * mn - 4. - 1e-4);
  let lobe3 = max(-hitMin, hitMax);
  let lobe = max(-.1875, min(max(lobe3.r, max(lobe3.g, lobe3.b)), 0.)) * post.p.z;
  var c = (lobe * (b + d + f + h) + e) / (4. * lobe + 1.);
  if (post.q.x > 0.) {
    // soft lights: a field that is held back keeps its colour and its highlights, only its mean comes down
    let y = clamp(v.uv.y * .5, .5 / 72., 35.5 / 72.); let s = textureSampleLevel(tV, sL, vec2f(v.uv.x, y + .5), 0.); let k = select(1., s.b, s.b > 0.);
    if (k < .995) {
      let m = max(s.g, .004); let q = lin(max(c, vec3f(0.))); let Y = dot(q, vec3f(.2126, .7152, .0722)); let h = 1. - k;
      let Z = Y * k * pow(clamp(Y / m, .1, 6.), .5 * h) * (1. - .2 * h); let o = max(mix(vec3f(Z), q * (Z / max(Y, 1e-4)), 1. + .2 * h), vec3f(0.));
      c = srgb(o);
    }
    // soft lights: red stays just below what counts as saturated (R / (R + G + B) = .8), so a red leaf in the wind is no red flash
    let q = lin(clamp(c, vec3f(0.), vec3f(1.))); let x = max(q.r - .74 * (q.r + q.g + q.b), 0.) * .8;
    if (x > 0.) { let o = q + vec3f(-x, .6 * x, .4 * x); let l = vec3f(.2126, .7152, .0722); c = srgb(o * (dot(q, l) / max(dot(o, l), 1e-5))); }
  }
  return vec4f(c + (ign(v.p.xy) - .5) / 255., 1.);
}
// Soft lights, the last word about flashes (WCAG 2.3.1), whatever made them: lamps, blows, sparks, a robot running past a lamp.
// The picture is watched in 64 x 36 fields. A field may turn brighter by a step only while it and its surroundings (a third of the
// picture, about 10 degrees) have not flashed too often in the last second; otherwise it stays dim, and rises slowly instead.
// State, two halves of one small texture: extreme since the last turn, direction, turns counted, gain | turns not yet counted, mean, even gain
// What is shown is never the gain of a field alone, its edges would be seen in a sky as soon as the camera moves, but the even gain of fs_even.
// post.q.y: 0 in a light show, 1 elsewhere. There no lamp flashes, only bodies move, so there is room for a wider step and one more turn.
const CALM_STEP = .075;
fn lin(c: vec3f) -> vec3f { return select(pow((c + .055) / 1.055, vec3f(2.4)), c / 12.92, c <= vec3f(.04045)); }
@fragment fn fs_calm(v: Full) -> @location(0) vec4f {
  let at = vec2i(v.p.xy); let i = vec2i(at.x, at.y % 36); let dt = post.q.x; let was = textureLoad(tB, i, 0); let room = post.q.y; let step = mix(CALM_STEP, .082, room);
  var L = 0.; for (var y = 0; y < 8; y++) { for (var x = 0; x < 8; x++) { L += dot(lin(textureSampleLevel(tA, sL, (vec2f(i) + (vec2f(f32(x), f32(y)) + .5) / 8.) / vec2f(64., 36.), 0.).rgb), vec3f(.2126, .7152, .0722)); } } L /= 64.;
  var around = 0.; var n = 0.; for (var y = -6; y <= 6; y += 3) { for (var x = -9; x <= 9; x += 3) { let q = i + vec2i(x, y); if (all(q >= vec2i(0)) && all(q < vec2i(64, 36))) { around += textureLoad(tB, q, 0).b; n += 1.; } } } around /= n;
  var fresh = textureLoad(tB, i + vec2i(0, 36), 0).r; let moved = fresh * (1. - exp(-dt / .04)); fresh -= moved; var count = was.b * exp(-dt) + moved;
  var ext = was.r; var dir = was.g; var gain = 1.;
  if (dir > .5) { ext = max(ext, L); if (ext - L >= step) { dir = -1.; ext = L; } }
  else {
    ext = min(ext + .25 * dt, L);
    if (L - ext >= step) { if (around < mix(.07, .08, room) && count + fresh < mix(.5, .55, room)) { dir = 1.; ext = L; fresh += 1.; } else { gain = max((ext + step * mix(.8, .4, room)) / L, .1); } }
  }
  if (at.y >= 36) { return vec4f(fresh, L, textureLoad(tB, at, 0).b, 1.); }
  return vec4f(ext, dir, count, gain);
}
// The even gain: the lowest of a field and its neighbours, softened over two fields. Down at once, up again within about two thirds of a second.
fn low(p: vec2i) -> f32 { var g = 1.; for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) { g = min(g, textureLoad(tB, clamp(p + vec2i(x, y), vec2i(0), vec2i(63, 35)), 0).a); } } return g; }
@fragment fn fs_even(v: Full) -> @location(0) vec4f {
  let at = vec2i(v.p.xy); let was = textureLoad(tB, at, 0); if (at.y < 36) { return was; }
  var s = 0.; var n = 0.; for (var y = -2; y <= 2; y++) { for (var x = -2; x <= 2; x++) { let w = exp(-f32(x * x + y * y) / 2.88); s += w * log(low(clamp(vec2i(at.x + x, at.y - 36 + y), vec2i(0), vec2i(63, 35)))); n += w; } }
  let g = exp(s / n); let k = select(1., was.b, was.b > 0.);
  return vec4f(was.rg, select(k + (g - k) * (1. - exp(-post.q.x / .35)), g, g < k), 1.);
}
// Edge-adaptive upscale (FSR 1 EASU, MIT, Copyright (c) 2021 AMD).
fn easuTap(ac: ptr<function, vec3f>, aw: ptr<function, f32>, off: vec2f, dir: vec2f, len: vec2f, lob: f32, clp: f32, c: vec3f) {
  let v = vec2f(dot(off, dir), dot(off, vec2f(-dir.y, dir.x))) * len;
  let d2 = min(dot(v, v), clp);
  var wb = .4 * d2 - 1.; var wa = lob * d2 - 1.;
  wb *= wb; wa *= wa; wb = 1.5625 * wb - .5625;
  let w = wb * wa;
  *ac += c * w; *aw += w;
}
fn easuSet(dir: ptr<function, vec2f>, len: ptr<function, f32>, w: f32, lA: f32, lB: f32, lC: f32, lD: f32, lE: f32) {
  let dc = lD - lC; let cb = lC - lB;
  var lx = clamp(abs(lD - lB) / max(max(abs(dc), abs(cb)), 1e-5), 0., 1.);
  (*dir).x += (lD - lB) * w; lx *= lx; *len += lx * w;
  let ec = lE - lC; let ca = lC - lA;
  var ly = clamp(abs(lE - lA) / max(max(abs(ec), abs(ca)), 1e-5), 0., 1.);
  (*dir).y += (lE - lA) * w; ly *= ly; *len += ly * w;
}
fn lm(c: vec3f) -> f32 { return c.b * .5 + (c.r * .5 + c.g); }
@fragment fn fs_easu(v: Full) -> @location(0) vec4f {
  let pp = v.p.xy * post.size.xy * post.out.zw - .5;
  let fp = floor(pp); let p = pp - fp; let i = vec2i(fp);
  let b = ld(i + vec2i(0, -1)); let c = ld(i + vec2i(1, -1));
  let e = ld(i + vec2i(-1, 0)); let f = ld(i); let g = ld(i + vec2i(1, 0)); let h = ld(i + vec2i(2, 0));
  let ii = ld(i + vec2i(-1, 1)); let j = ld(i + vec2i(0, 1)); let k = ld(i + vec2i(1, 1)); let l = ld(i + vec2i(2, 1));
  let n = ld(i + vec2i(0, 2)); let o = ld(i + vec2i(1, 2));
  var dir = vec2f(0.); var len = 0.;
  easuSet(&dir, &len, (1. - p.x) * (1. - p.y), lm(b), lm(e), lm(f), lm(g), lm(j));
  easuSet(&dir, &len, p.x * (1. - p.y), lm(c), lm(f), lm(g), lm(h), lm(k));
  easuSet(&dir, &len, (1. - p.x) * p.y, lm(f), lm(ii), lm(j), lm(k), lm(n));
  easuSet(&dir, &len, p.x * p.y, lm(g), lm(j), lm(k), lm(l), lm(o));
  let d2 = dot(dir, dir);
  if (d2 < 1. / 32768.) { dir = vec2f(1., 0.); } else { dir *= inverseSqrt(d2); }
  len = len * .5; len *= len;
  let st = dot(dir, dir) / max(abs(dir.x), abs(dir.y));
  let len2 = vec2f(1. + (st - 1.) * len, 1. - .5 * len);
  let lob = .5 + (.25 - .04 - .5) * len;
  let clp = 1. / lob;
  var ac = vec3f(0.); var aw = 0.;
  easuTap(&ac, &aw, vec2f(0., -1.) - p, dir, len2, lob, clp, b); easuTap(&ac, &aw, vec2f(1., -1.) - p, dir, len2, lob, clp, c);
  easuTap(&ac, &aw, vec2f(-1., 1.) - p, dir, len2, lob, clp, ii); easuTap(&ac, &aw, vec2f(0., 1.) - p, dir, len2, lob, clp, j);
  easuTap(&ac, &aw, vec2f(0., 0.) - p, dir, len2, lob, clp, f); easuTap(&ac, &aw, vec2f(-1., 0.) - p, dir, len2, lob, clp, e);
  easuTap(&ac, &aw, vec2f(1., 1.) - p, dir, len2, lob, clp, k); easuTap(&ac, &aw, vec2f(2., 1.) - p, dir, len2, lob, clp, l);
  easuTap(&ac, &aw, vec2f(2., 0.) - p, dir, len2, lob, clp, h); easuTap(&ac, &aw, vec2f(1., 0.) - p, dir, len2, lob, clp, g);
  easuTap(&ac, &aw, vec2f(1., 2.) - p, dir, len2, lob, clp, o); easuTap(&ac, &aw, vec2f(0., 2.) - p, dir, len2, lob, clp, n);
  let lo = min(min(f, g), min(j, k)); let hi = max(max(f, g), max(j, k));
  return vec4f(clamp(ac / aw, lo, hi), 1.);
}
