// Shared by every geometry pass. Group 0 = scene, 1 = material, 2 = lighting.
struct View {
  viewProj: mat4x4f, prevViewProj: mat4x4f, invViewProj: mat4x4f, view: mat4x4f,
  eye: vec4f,            // w: time in seconds
  size: vec4f,           // render width, height, 1/width, 1/height
  proj: vec4f,           // p00, p11, near, 0 (reverse Z, infinite far)
  misc: vec4f,           // x: mirror pass, y: floor height, z: tier, w: debug view
  life: vec4f,           // ambient time now and in the last frame (seconds), window period, share of lit windows
  air: vec4f,            // wind, m/s; w: drift of the sky picture, turns per second
}
// One draw is five rows of four numbers (DrawU in renderer.cpp). They are read row by row and never as a struct: some phone drivers
// (seen on an Adreno 750) hand over wrong values when a struct is loaded whole and goes on through functions.
//   0: qmin, bones   1: qscale, flags   2: uvMin, uvScale   3: lightmap, fighter, mirror, wear   4: chan, tint, 0, 0
struct Dent { at: vec4f, dir: vec4f }       // bind space: centre + radius, direction + depth
struct Fighter { dents: array<Dent, 8>, count: vec4f, tint: vec4f, flash: vec4f, body: array<vec4f, 16>,
  hit: vec4f, hitTone: vec4f,                 // the last blow: place + radius in the world; colour of its glow, w: 0 glowing dent, 1 light along the edges of the guard
  eye: vec4f,                                 // colour of optics and lamps, w: amount
  soles: array<vec4f, 4>,                     // per foot: heel and toe on the floor (x, z, x, z); height of the sole, half width, 0, 0
  stamps: array<vec4f, 4>,
  own: vec4f, key: vec4f, tone: vec4f, lens: vec4f, gaze: vec4f,
  soot: array<vec4f, 5> }                     // tone.w: height in the wear order that is bare at half health; soot: burnt places where a part is gone, rest pose + radius (0: none)
                   // steps into the wet floor: x, z, age in seconds, strength
    // count.y: spheres in body (centre, radius), for the soft shade a robot leaves around it

@group(0) @binding(0) var<uniform> view: View;
@group(0) @binding(1) var<storage, read> bones: array<vec4f>;       // 3 rows per bone
@group(0) @binding(2) var<storage, read> prevBones: array<vec4f>;
@group(0) @binding(3) var<storage, read> draws: array<vec4u>;
fn row(id: u32, k: u32) -> vec4u { return draws[id * 5u + k]; }
fn uvOf(id: u32, uv: vec2f) -> vec2f { let r = bitcast<vec4f>(row(id, 2u)); return r.xy + uv * r.zw; }
@group(0) @binding(4) var<uniform> fighters: array<Fighter, 2>;

const PI = 3.14159265;
const F_SKINNED = 1u;
const F_LIGHTMAP = 2u;
const F_LIFE = 4u;             // scenery with ambient life: joints are node, emissive channel, sway, kind of sway
@group(0) @binding(5) var<storage, read> gains: array<f32>;

struct VIn {
  @location(0) p: vec4f, @location(1) j: vec4u, @location(2) w: vec4f,
  @location(3) nt: vec4f, @location(4) uv: vec2f, @location(5) uv1: u32,
  @builtin(instance_index) id: u32,
}
struct DIn {
  @location(0) p: vec4f, @location(1) j: vec4u, @location(2) w: vec4f,
  @builtin(instance_index) id: u32,
}

fn octDecode(e: vec2f) -> vec3f {
  var n = vec3f(e, 1. - abs(e.x) - abs(e.y));
  let t = max(-n.z, 0.);
  n.x += select(t, -t, n.x >= 0.);
  n.y += select(t, -t, n.y >= 0.);
  return normalize(n);
}
fn octEncode(n: vec3f) -> vec2f {
  let p = n.xy / (abs(n.x) + abs(n.y) + abs(n.z));
  let s = vec2f(select(-1., 1., p.x >= 0.), select(-1., 1., p.y >= 0.));
  return select((1. - abs(p.yx)) * s, p, n.z >= 0.);
}
struct Rows { a: vec4f, b: vec4f, c: vec4f }
fn skin(base: u32, j: vec4u, w: vec4f) -> Rows {
  let i = base + j * 3u;
  if (w.x > .996) { return Rows(bones[i.x], bones[i.x + 1u], bones[i.x + 2u]); }
  return Rows(
    bones[i.x] * w.x + bones[i.y] * w.y + bones[i.z] * w.z + bones[i.w] * w.w,
    bones[i.x + 1u] * w.x + bones[i.y + 1u] * w.y + bones[i.z + 1u] * w.z + bones[i.w + 1u] * w.w,
    bones[i.x + 2u] * w.x + bones[i.y + 2u] * w.y + bones[i.z + 2u] * w.z + bones[i.w + 2u] * w.w);
}
fn skinPrev(base: u32, j: vec4u, w: vec4f) -> Rows {
  let i = base + j * 3u;
  if (w.x > .996) { return Rows(prevBones[i.x], prevBones[i.x + 1u], prevBones[i.x + 2u]); }
  return Rows(
    prevBones[i.x] * w.x + prevBones[i.y] * w.y + prevBones[i.z] * w.z + prevBones[i.w] * w.w,
    prevBones[i.x + 1u] * w.x + prevBones[i.y + 1u] * w.y + prevBones[i.z + 1u] * w.z + prevBones[i.w + 1u] * w.w,
    prevBones[i.x + 2u] * w.x + prevBones[i.y + 2u] * w.y + prevBones[i.z + 2u] * w.z + prevBones[i.w + 2u] * w.w);
}
// One wind for everything: gusts that travel over the place, 0..1.
fn gustAt(p: vec3f, t: f32) -> f32 {
  let w = normalize(view.air.xz + vec2f(1e-4, 0.)); let s = dot(p.xz, w) * .17 - t * .83; let c = dot(p.xz, vec2f(-w.y, w.x)) * .11;
  return clamp(.42 + .30 * sin(s + c) + .22 * sin(s * 2.17 - c * 1.7 + 1.3) + .14 * sin(s * .37 + t * .05) , 0., 1.);
}
// Things the wind moves. t: ambient time, so the same function gives the last frame for motion vectors.
fn sway(j: vec4u, p: vec3f, t: f32) -> vec3f {
  let a = f32(j.z) / 255.;
  if (j.w == 1u) { let f = t * 1.7 + p.x * .35 + p.z * .2; return vec3f(.35 * sin(f) + .15 * sin(f * 1.73 + 1.), .14 * sin(f * 1.31), .8 * sin(f * .83 + .6)) * a * .16; }
  if (j.w == 2u) {
    let f = t * 3.3 - p.y * 2.4 + (p.x + p.z) * 1.1;
    let gust = .55 + .3 * sin(t * .61 + p.x * .2) + .15 * sin(t * 1.37 + p.z * .3);
    return (view.air.xyz * .30 * gust + vec3f(.16 * sin(f), .05 * sin(f * .7), .16 * sin(f * .9 + 1.3))) * a;
  }
  if (j.w == 5u) {              // spray of leaves: the branch leans with the gust, the leaves tremble
    let g = gustAt(p, t); let f = t * (5.2 + 2. * sin(p.x * 3.1 + p.z * 4.7)) + p.x * 5. + p.y * 7. + p.z * 3.;
    return (view.air.xyz * (.05 + .22 * g) + vec3f(.055 * sin(t * 1.3 + p.x * .9 + p.z * .6), .035 * sin(t * 1.7 + p.z * 1.1), .045 * sin(t * 1.1 + p.x * .5)) + vec3f(sin(f), .7 * sin(f * 1.31 + 1.), cos(f * .87)) * (.006 + .022 * g)) * a;
  }
  if (j.w == 6u) { let f = p.y * 1.9 + t * 1.6 + p.z * .13; return vec3f(.16 * sin(f) + .10 * sin(f * 2.7 + p.x * .2 + 2.), .05 * sin(f * 1.4), 0.) * (.35 + .65 * a) * clamp(-p.z * .02, .6, 5.); }
  if (j.w == 7u) {              // banner: waves run from the pole (or the rope) to the loose edge
    let g = gustAt(p, t); let f = t * (4.2 + 2.2 * g) - p.y * 2.1 - p.x * 2.6; let w = view.air.xyz;
    return (w * (.10 + .34 * g) + vec3f(.05 * sin(f * .7), .03 * sin(f), .20 * sin(f) + .08 * sin(f * 1.9 + 1.)) * (.35 + g)) * a;
  }
  if (j.w == 3u) { let f = t * .07 + p.x * .05 + p.z * .11; return vec3f(sin(f) + .4 * sin(f * 2.3), .25 * sin(f * 1.4 + 1.), 0.) * a * 10.; }
  return vec3f(0.);
}
fn xf(m: Rows, p: vec4f) -> vec3f { return vec3f(dot(m.a, p), dot(m.b, p), dot(m.c, p)); }

// Local impact dents, applied before skinning so they travel with the plate.
fn dent(who: i32, p0: vec3f) -> vec3f {
  var p = p0;
  if (who < 0) { return p; }
  let n = u32(fighters[who].count.x);
  for (var i = 0u; i < n; i++) {
    let at = fighters[who].dents[i].at; let dir = fighters[who].dents[i].dir;
    let r = length(p0 - at.xyz) / at.w;
    if (r < 1.) { let k = 1. - r * r; p += dir.xyz * dir.w * k * k; }
  }
  return p;
}
fn localPos(id: u32, p: vec4f) -> vec4f { return vec4f(dent(bitcast<i32>(row(id, 3u).y), bitcast<vec3f>(row(id, 0u).xyz) + p.xyz * bitcast<vec3f>(row(id, 1u).xyz)), 1.); }
fn world(id: u32, p: vec4f, j: vec4u, w: vec4f) -> vec3f { return xf(skin(row(id, 0u).w, j, w), localPos(id, p)); }

// Material: textures are optional, C++ binds 1x1 defaults.
struct Material {
  base: vec4f,
  emissive: vec3f, rough: f32,
  metal: f32, normalScale: f32, occlusion: f32, cutoff: f32,
  coat: f32, coatRough: f32, aniso: f32, anisoAngle: f32,
  detailScale: f32, detailStrength: f32, wet: f32, detailLayer: f32,
  light: vec4f,          // x: 0 steady, 1 power, 2 heat
}
