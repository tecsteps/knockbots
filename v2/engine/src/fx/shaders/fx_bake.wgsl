// Smoke atlas, built once at start-up. Per cell: a density volume, the light
// that reaches each voxel from six sides, then a march towards the camera.
@group(0) @binding(0) var<uniform> cell: vec4f;                    // shape 0..7, age 0..1, column, row
@group(0) @binding(1) var outDensity: texture_storage_3d<rgba8unorm, write>;
@group(0) @binding(2) var density3: texture_3d<f32>;
@group(0) @binding(3) var smp: sampler;
@group(0) @binding(4) var outL0: texture_storage_3d<rgba8unorm, write>;
@group(0) @binding(5) var outL1: texture_storage_3d<rgba8unorm, write>;
@group(0) @binding(6) var l0: texture_3d<f32>;
@group(0) @binding(7) var l1: texture_3d<f32>;
@group(0) @binding(8) var outA: texture_storage_2d<rgba8unorm, write>;
@group(0) @binding(9) var outB: texture_storage_2d<rgba8unorm, write>;

fn hash3(p: vec3i) -> vec3f {
  var v = vec3u(p + 4096) * 1664525u + 1013904223u;
  v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
  v ^= v >> vec3u(16u);
  v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
  return vec3f(v & vec3u(0xffffu)) / 32767.5 - 1.;
}
fn gnoise(p: vec3f) -> f32 {
  let i = vec3i(floor(p)); let f = fract(p); let u = f * f * f * (f * (f * 6. - 15.) + 10.);
  var r = 0.;
  for (var k = 0; k < 8; k++) {
    let o = vec3i(k & 1, (k >> 1) & 1, k >> 2);
    let w = mix(1. - u, u, vec3f(o));
    r += dot(hash3(i + o), f - vec3f(o)) * w.x * w.y * w.z;
  }
  return r;
}
fn fbm(p: vec3f) -> f32 { return gnoise(p) * .55 + gnoise(p * 2.03 + 7.1) * .28 + gnoise(p * 4.1 + 3.7) * .14; }
fn billow(p: vec3f) -> f32 { return abs(gnoise(p)) * .60 + abs(gnoise(p * 2.07 + 5.3)) * .30 + abs(gnoise(p * 4.2 + 1.9)) * .16 + abs(gnoise(p * 8.3 + 8.7)) * .08; }

@compute @workgroup_size(4, 4, 4) fn density(@builtin(global_invocation_id) g: vec3u) {
  let p = (vec3f(g) + .5) / 64. * 2. - 1.;
  let shape = cell.x; let t = cell.y;
  let o = vec3f(shape * 17.3, shape * 5.9 + t * .55, shape * 11.7);
  let r = length(p);
  let edge = smoothstep(1., .82, r);
  var d = 0.;
  if (shape < 3.5) {                       // rolling puffs: dust, steam, smoke
    let w = vec3f(gnoise(p * 1.5 + o), gnoise(p * 1.5 + o + 31.), gnoise(p * 1.5 + o + 57.)) * (.22 + .28 * t);
    let q = p + w;
    let n = billow(q * (2.1 - .5 * t) + o);
    let k = .50 + .24 * t - length(q * vec3f(1., 1.08, 1.)) + (n - .20) * .95;
    d = smoothstep(0., .30 + .35 * t, k) * mix(1., .34, t);
    d *= mix(1., smoothstep(-.28, .22, fbm(q * 2.4 + o.zxy)), t);
  } else {                                 // wisps: vapour, thin smoke
    let w = vec3f(fbm(p * 1.2 + o), fbm(p * 1.2 + o + 31.), fbm(p * 1.2 + o + 57.)) * (.9 + .7 * t);
    let q = p + w;
    let ridge = 1. - abs(gnoise(q * vec3f(1.7, .9, 1.7) + o.yzx)) * 2.6;
    let fine = 1. - abs(gnoise(q * vec3f(3.6, 2., 3.6) + o.zxy)) * 2.2;
    d = pow(max(ridge, 0.), 2.4) * (.55 + .45 * max(fine, 0.)) * smoothstep(.62 + .32 * t, .05, r) * mix(.62, .26, t);
  }
  textureStore(outDensity, g, vec4f(d * edge));
}

fn sample(p: vec3f) -> f32 { return textureSampleLevel(density3, smp, p * .5 + .5, 0.).r; }
@compute @workgroup_size(4, 4, 4) fn light(@builtin(global_invocation_id) g: vec3u) {
  let p = (vec3f(g) + .5) / 32. * 2. - 1.;
  var dirs = array<vec3f, 6>(vec3f(1., 0., 0.), vec3f(-1., 0., 0.), vec3f(0., 1., 0.), vec3f(0., -1., 0.), vec3f(0., 0., 1.), vec3f(0., 0., -1.));
  var o: array<f32, 6>;
  for (var i = 0; i < 6; i++) {
    var s = 0.;
    for (var k = 0; k < 12; k++) { let q = p + dirs[i] * (f32(k) + .6) * .11; if (any(abs(q) > vec3f(1.))) { break; } s += sample(q); }
    let tau = s * .11 * 5.;
    o[i] = exp(-tau) * .72 + exp(-tau * .28) * .28;      // second term stands for light scattered more than once
  }
  textureStore(outL0, g, vec4f(o[0], o[1], o[2], o[3]));
  textureStore(outL1, g, vec4f(o[4], o[5], 0., 0.));
}

@compute @workgroup_size(8, 8) fn march(@builtin(global_invocation_id) g: vec3u) {
  let uv = (vec2f(g.xy) + .5) / 128. * 2. - 1.;
  var trans = 1.; var a = vec4f(0.); var b = vec2f(0.);
  for (var k = 0; k < 56; k++) {
    let p = vec3f(uv.x, -uv.y, 1. - (f32(k) + .5) / 28.);
    let d = sample(p); if (d < .003) { continue; }
    let s = trans * (1. - exp(-d * 6.5 / 28.));
    let q = p * .5 + .5;
    a += textureSampleLevel(l0, smp, q, 0.) * s; b += textureSampleLevel(l1, smp, q, 0.).xy * s;
    trans -= s;
  }
  let at = vec2i(g.xy) + vec2i(cell.zw) * 128;
  let e = smoothstep(1., .96, max(abs(uv.x), abs(uv.y)));
  textureStore(outA, at, a * e); textureStore(outB, at, vec4f(b, 1. - trans, 1.) * e);
}
