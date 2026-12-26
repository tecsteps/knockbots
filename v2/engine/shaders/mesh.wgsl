//#include "_common.wgsl"
//#include "_material.wgsl"
//#include "_light.wgsl"
//#include "_lamps.wgsl"
//#include "_led.wgsl"
//#include "_sole.wgsl"
//#include "_sparks.wgsl"
override FIGHTER = false;      // skinned: LTC rim, dents, damage, screen mask
override COAT = false;
override ANISO = false;
override MASKED = false;
override PLANAR = false;       // floor with planar mirror
override UNLIT = false;
override SHAFT = false;
override WINDOWS = false;      // ambient life: window cells go on and off
override DRIFT = false;        // ambient life: sky moves with the wind
override LED = false;          // light show: picture wall and tubes
override LEAF = false;         // thin: the key light shines through
override LAKE = false;         // open water over a mirrored copy of the scenery
override SKY = false;          // sky picture: no fog over it
override MIRROR = false;       // cheap shading for the reflection pass
override WEIGHTED = true;      // tone-weighted colour for the MSAA resolve
override BLEND = false;        // transparent pass: premultiplied, highlights keep full strength
override MASK_TEX = true;      // screen-space shadow and AO available
override DEBUG = false;
override LAMPS = false;        // arena lit by the lamps of the robots
override LOOSE = false;        // a part of a robot that lies around (d.y = -2 - side): only these surfaces carry its colours, not every wall

struct VOut {
  @builtin(position) pos: vec4f,
  @location(0) p: vec3f,
  @location(1) @interpolate(perspective, centroid) n: vec3f,   // at the pixel centre it can lie outside the triangle and turn away from the eye: white dots on outlines
  @location(2) t: vec4f,
  @location(3) uv: vec4f,                         // uv, lightmap uv
  @location(4) @interpolate(flat) d: vec4i,       // lightmap layer, fighter, paint, seed of a window
  @location(6) l: vec3f,                          // place on the part, for what clings to it
  @location(7) down: vec3f,                       // where down is, seen from the part
  @location(5) c: vec4f,                          // curvature, occlusion, emissive gain, wear
}
@vertex fn vs(v: VIn) -> VOut {
  let base = row(v.id, 0u).w; let flags = row(v.id, 1u).w; let who = row(v.id, 3u); let more = row(v.id, 4u).xy;      // who: lightmap, fighter, mirror, wear; more: channel, paint
  let m = skin(base, v.j, v.w);
  var o: VOut;
  let lp = localPos(v.id, v.p); o.l = lp.xyz; o.down = -m.b.xyz;
  o.p = xf(m, lp);
  let life = (flags & F_LIFE) != 0u;
  if (life && v.j.w != 0u) { o.p += sway(v.j, o.p, view.life.x); }
  o.pos = view.viewProj * vec4f(o.p, 1.);
  o.n = xf(m, vec4f(octDecode(v.nt.xy), 0.));
  o.t = vec4f(xf(m, vec4f(octDecode(v.nt.zw), 0.)), (v.p.w * 2. - 1.) * bitcast<f32>(who.z));
  o.uv = vec4f(uvOf(v.id, v.uv), unpack2x16unorm(v.uv1));
  o.d = vec4i(bitcast<i32>(who.x), bitcast<i32>(who.y), select(0, bitcast<i32>(more.y), life && v.j.w == 4u), i32(v.j.z));
  o.c = select(vec4f(.5, 1., 1., 0.), vec4f(unpack4x8unorm(v.uv1).xy, 1., bitcast<f32>(who.w)), (flags & F_SKINNED) != 0u);
  if (life) { o.c.z = gains[more.x + v.j.y]; }
  if (life && v.j.w == 8u) { let s = forgeSpark(xf(m, lp), o.n, v.uv, unpack2x16unorm(v.uv1), f32(v.j.z), view.life.x); o.p = s.xyz; o.c.z *= s.w; o.pos = view.viewProj * vec4f(o.p, 1.); o.n = normalize(view.eye.xyz - o.p); }
  if (life && v.j.w == 10u) { let s = moonGrain(xf(m, lp), o.n, v.uv, unpack2x16unorm(v.uv1), f32(v.j.z), view.life.x); o.p = s.xyz; o.c.z *= s.w; o.pos = view.viewProj * vec4f(o.p, 1.); o.n = normalize(view.eye.xyz - o.p); }
  if (life && v.j.w == 9u) { o.uv.y += view.life.x * f32(v.j.z) / 255. * 4.; }      // flows along v, turns per second * 4
  return o;
}

const RIM_BODY = .6; const RIM_SHINE = .22; const RIM_AIR = 1.6; const RIM_CAP = .10;
struct Mask { key: f32, rim: f32, ao: f32, signs: vec2f, lamps: vec3f }   // lamps: shadow of lamp 0, lamp 1 and of the light of a blow
// The mask is 1x while the colour pass is 4x: at a silhouette take the
// neighbour whose depth matches this surface, so no background shadow bleeds in.
@group(2) @binding(13) var tDepth: texture_depth_2d;
fn screenMask(p: vec2f, z: f32) -> Mask {
  let i = vec2i(p);
  let hi = vec2i(view.size.xy) - 1;
  var at = i;
  var best = abs(textureLoad(tDepth, i, 0) - z) / z;
  if (best > .004) {
    var o = array(vec2i(1, 0), vec2i(-1, 0), vec2i(0, 1), vec2i(0, -1), vec2i(1, 1), vec2i(-1, 1), vec2i(1, -1), vec2i(-1, -1));
    for (var k = 0; k < 8; k++) {
      let q = clamp(i + o[k], vec2i(0), hi);
      let e = abs(textureLoad(tDepth, q, 0) - z) / z;
      if (e < best) { best = e; at = q; }
    }
  }
  let m = textureLoad(tMask, at, 0);
  // Nothing of this surface in the mask: rather too little light than a bright dot.
  let known = 1. - smoothstep(.02, .05, best);
  if (LAMPS) { return Mask(1., 1., m.b, vec2f(1.), select(m.rag, vec3f(m.ra * mix(.5, 1., known), 1.), FIGHTER)); }
  if (FIGHTER) { return Mask(m.r * mix(.5, 1., known), m.g * known, m.b, vec2f(1.), vec3f(1.)); }
  return Mask(m.r, 1., m.b, m.ga, vec3f(1.));
}

fn specOcclusion(nv: f32, ao: f32, rough: f32) -> f32 { return clamp(pow(nv + ao, exp2(-16. * rough - 1.)) - 1. + ao, 0., 1.); }

fn ggxPoint(n: vec3f, v: vec3f, l: vec3f, a: f32, f0: vec3f) -> vec3f {
  let h = normalize(l + v);
  let nh = max(dot(n, h), 0.); let nl = max(dot(n, l), 0.); let nv = max(dot(n, v), 1e-3); let lh = max(dot(l, h), 0.);
  let a2 = a * a;
  let d = nh * nh * (a2 - 1.) + 1.;
  let g = .5 / (nl * sqrt(nv * nv * (1. - a2) + a2) + nv * sqrt(nl * nl * (1. - a2) + a2) + 1e-5);
  let f = f0 + (1. - f0) * pow(1. - lh, 5.);
  return f * (a2 / (PI * d * d + 1e-7) * g * nl);
}

// Planar mirror with a lobe that widens with the distance behind the floor.
// Near grazing the lobe is a tall ellipse, which gives floors their streaks.
fn mirrorAt(uv: vec2f, rough: f32, dist: f32, nv: f32) -> vec4f {
  let near = textureSampleLevel(tMirror, sLin, uv, 2.).a;
  let hit = 1. / max(near, .03) - 1.;
  let size = vec2f(textureDimensions(tMirror));
  let r = rough * rough * 1.5 * hit / (hit + dist) * view.proj.y * .5 + 1.3 / size.y;      // half height of the lobe, in screen heights; never less than the grid of the picture
  let lod = log2(max(r * size.y * max(nv, .25) * 1.2, 1.));
  var s = vec4f(0.);
  var w = 0.; var seen = 0.;
  for (var i = -4; i <= 4; i++) {
    let x = f32(i) / 4.;
    let q = uv + vec2f(0., x * r);
    let k = exp(-2.2 * x * x);
    // Rays that leave the screen are answered by the probe instead.
    let on = k * clamp((1.02 - q.y) * 12., 0., 1.);
    s += textureSampleLevel(tMirror, sLin, q, lod) * on;
    seen += on;
    w += k;
  }
  return vec4f(s.rgb / max(s.a, 1e-4), seen / w * smoothstep(.0, .02, s.a / w));
}
fn finish(c: vec3f, a: f32) -> vec4f {
  let q = clamp(select(c, vec3f(0.), (bitcast<vec3u>(c) & vec3u(0x7f800000u)) == vec3u(0x7f800000u)), vec3f(0.), vec3f(200.));      // an invalid number never leaves the shader (bit test: any other one may be optimised away)
  if (WEIGHTED) { return vec4f(q / (1. + max(q.r, max(q.g, q.b))), 1.); }
  return vec4f(q, a);
}

fn hash2(p: vec2f) -> vec3f { let q = fract(vec3f(p.xyx) * vec3f(.1031, .1030, .0973)); let r = q + dot(q, q.yxz + 33.33); return fract((r.xxy + r.yzz) * r.zyx); }
// Slope of a puddle: slow wavelets of the wind and the rings of single drops. Waves smaller than a pixel fade out.
fn ripples(p: vec2f, fw: f32) -> vec2f {
  let t = view.life.x; let w = view.air.xz;
  var s = vec2f(0.);
  let k0 = vec2f(9., 4.); let k1 = vec2f(-5., 13.); let k2 = vec2f(17., -7.);
  s += (k0 * cos(dot(p, k0) + t * 1.7) * .00042 + k1 * cos(dot(p, k1) + t * 2.1) * .00030 + k2 * cos(dot(p, k2) - t * 2.6) * .00018) * (.4 + min(length(w), 2.)) * (1. - smoothstep(.06, .2, fw));
  if (frame.life.z <= 0. || fw > .036) { return s; }
  let fade = 1. - smoothstep(.010, .036, fw);
  for (var l = 0; l < 3; l++) {        // one drop per cell and layer, its ring never leaves the cell: no search in the neighbours
    let size = .46 + .07 * f32(l); let q = p / size + f32(l) * vec2f(17.31, 9.57); let id = floor(q);
    let h0 = hash2(id + f32(l) * 71.); let life = t / (.95 + h0.x * .5) + h0.y; let age = fract(life);
    let h = hash2(id + floor(life) * 13.7 + f32(l) * 71.);
    if (h.z > frame.life.z) { continue; }
    let d = (q - id - .4 - h.xy * .2) * size; let r = length(d); let R = age * .17; let e = (r - R) / .018;
    s += d / max(r, 1e-3) * sin(e * 2.2) * exp(-e * e * .5) * .19 * (1. - age) * (1. - age) * smoothstep(0., .06, age) * fade;
  }
  return s;
}

// Steps push rings into the film of water; they run out and die within a second.
fn footRings(p: vec2f) -> vec2f {
  var s = vec2f(0.);
  for (var f = 0; f < 2; f++) { for (var i = 0; i < 4; i++) {
    let k = fighters[f].stamps[i]; if (k.w <= 0.) { continue; }
    let d = p - k.xy; let r = length(d); let R = .10 + k.z * 1.15; let e = (r - R) / .055; if (abs(e) > 4.) { continue; }
    s += d / max(r, 1e-3) * sin(e * 2.6) * exp(-e * e * .35) * k.w * .16 * exp(-k.z * 3.2) * smoothstep(0., .04, k.z);
  } }
  return s;
}
// Rain on armour. Beads sit in a grid of the part itself, so they keep their place while it moves; streams run down it, whichever way down is.
// x: height of the water, y: film left behind by streams, z: bead
fn rainOn(l: vec3f, down: vec3f, fw: f32) -> vec3f {
  let t = view.life.x; let fine = 1. - smoothstep(.0045, .010, fw);
  let q = l / .016; let id = floor(q); let h = vec3f(hash3(id), hash3(id + 17.3), hash3(id + 41.9)); let own = hash3(id + 71.7);
  let r = (.16 + .26 * own) * (.7 + .3 * sin(t * (.2 + .5 * h.x) + own * 40.)); let d = length(q - id - (.34 + .32 * h)) / r;
  var o = vec3f(0.); if (own < .14 + .52 * frame.life.z) { let b = sqrt(max(1. - d * d, 0.)); o.x = b * r * .008 * fine; o.z = step(d, 1.) * fine; }
  let g = abs(down); var a: f32; var c: vec2f;
  if (g.y >= g.x && g.y >= g.z) { a = l.y * sign(down.y); c = l.xz; } else if (g.x > g.z) { a = l.x * sign(down.x); c = l.yz + 5.; } else { a = l.z * sign(down.z); c = l.xy + 9.; }
  c += sin(a * vec2f(31., 23.) + c.yx * 40.) * .004 + sin(a * vec2f(83., 71.)) * .0012;
  let cell = c / .046; let ci = floor(cell); let ch = hash2(ci + 3.1);
  if (ch.z < .38 + .50 * frame.life.z) {
    let x = length(cell - ci - .30 - ch.xy * .40) * .046; let w = .0055 + .0065 * ch.x; let run = fract((a / .55) - t * (.10 + .22 * ch.y) + ch.x * 7.);      // 1 at the head of the stream
    let body = 1. - smoothstep(w * .5, w * 1.25, x); let tail = smoothstep(.15, .97, run); let head = smoothstep(.93, .97, run) * smoothstep(1., .985, run);
    o.x = max(o.x, body * (.0020 * tail + .0046 * head) * fine); o.y = (1. - smoothstep(w, w * 2.6, x)) * (.35 + .65 * tail);
  }
  return o;
}
fn hash3(p: vec3f) -> f32 { let q = fract(p * vec3f(.1031, .1030, .0973)); let r = q + dot(q, q.yzx + 33.33); return fract((r.x + r.y) * r.z); }
// Someone comes home, someone goes to bed: every cell has its own rhythm.
fn windowLight(uv: vec2f, seed: i32) -> f32 {
  let cols = floor(mat.light.y / 100.);
  let cell = vec3f(floor(uv * vec2f(cols, mat.light.y - cols * 100.)), f32(seed) * 7.);
  let h = hash3(cell + 3.7);
  let x = view.life.x / (view.life.z * (.5 + h)) + h * 57.;
  return select(0., 1., hash3(cell + floor(x) * 1.37) < view.life.w);
}

fn lump(p: vec3f) -> f32 {
  let i = floor(p); let f = fract(p); let u = f * f * (3. - 2. * f); let e = vec2f(0., 1.);
  return mix(mix(mix(hash3(i), hash3(i + e.yxx), u.x), mix(hash3(i + e.xyx), hash3(i + e.yyx), u.x), u.y), mix(mix(hash3(i + e.xxy), hash3(i + e.yxy), u.x), mix(hash3(i + e.xyy), hash3(i + e.yyy), u.x), u.y), u.z);
}
// Scattered points, one per cell of a grid: the two nearest and how far it is to the wall between them.
struct Shards { a: vec3f, b: vec3f, wall: f32 }
fn shards(p: vec3f) -> Shards {
  let i = floor(p); var o: Shards; var f = 9.; var g = 9.;
  for (var k = 0; k < 27; k++) { let c = i + vec3f(f32(k % 3), f32(k / 3 % 3), f32(k / 9)) - 1.; let x = c + .04 + .92 * vec3f(hash3(c), hash3(c + 31.7), hash3(c + 77.1)); let e = x - p; let l = dot(e, e); if (l < f) { g = f; o.b = o.a; f = l; o.a = x; } else if (l < g) { g = l; o.b = x; } }
  o.wall = (g - f) / (2. * max(distance(o.a, o.b), 1e-3)); return o;
}
// Halo's eye behind the slit: an iris that looks, wanders a little and rests, and a lid. Never quite open: she looks down at you. x: along the slit, y: up, both -1..1.
fn slitEye(q: vec2f, gaze: vec2f, t: f32) -> f32 {
  let n = floor(t / 1.7); let f = fract(t / 1.7); let go = smoothstep(0., .06, f); let a = hash3(vec3f(n - 1., 3.1, 7.7)) - .5; let b = hash3(vec3f(n, 3.1, 7.7)) - .5; let c = clamp(gaze.x * .55 + mix(a, b, go) * .34, -.62, .62);
  let w = fract(t / 5.3); let shut = smoothstep(0., .012, w) * (1. - smoothstep(.026, .062, w)); let x = q.x - c; return max(.012 + .62 * exp(-pow(x * x / .085, 2.)) - .66 * exp(-x * x / .0075) + .07 * exp(-pow((abs(x) - .56) / .04, 2.)), .006) * mix(1., .01, shut);
}
// Fine scratches over the paint, two sizes, one per cell. Thinner than a pixel they get paler instead of flickering.
fn scratches(uv: vec2f, fw: f32, d: f32) -> f32 {
  var s = 0.;
  for (var l = 0; l < 2; l++) {
    let n = 8. + 13. * f32(l); let q = uv * n + f32(l) * 3.7; let id = floor(q); let h = hash2(id + f32(l) * 53.); if (h.z > d * 1.25) { continue; }
    let k = hash2(id + 91.) ; let a = (k.x - .5) * 1.1 + .7 + 1.5 * step(.8, k.z); let e = vec2f(cos(a), sin(a)); let p = q - id - .42 - .16 * h.xy; let x = dot(p, e); let y = abs(p.x * e.y - p.y * e.x + x * x * (k.y - .5) * .5);
    let long = .22 + .26 * h.x; let w = (.0045 + .010 * k.z * k.z) * (1. - .75 * abs(x) / long) * (1. + f32(l)); let px = fw * n; s = max(s, (1. - smoothstep(w, w + max(px, .008), y)) * min(1., w * 1.6 / max(px, 1e-4)) * smoothstep(long, long * .5, abs(x)) * (.45 + .55 * h.y));
  }
  return s;
}
// What a head shows from the side, where the fight camera stands. Rest pose, metres. 1 Volt: the round cap at his ear is a small lamp of the same blue, and his lens spills onto the frame of the visor.
// 2 Ronin: the slits of the mask run on towards the temples; embers on the cheeks under them.
fn sideLight(l: vec3f, kind: f32) -> vec3f {
  let z = abs(l.z);
  if (kind < 1.5) {
    let r = length(l.xy - vec2f(.019, 1.762)); let ring = exp(-pow((r - .0245) / .0042, 2.)) + .85 * smoothstep(.0135, .0085, r) + .10 * smoothstep(.034, .020, r);
    let q = l - vec3f(.196, 1.756, sign(l.z) * .062); return vec3f(.055, .30, 1.) * (ring * smoothstep(.124, .130, z) * step(r, .05) * 1.5 + .55 * exp(-dot(q, q) / .0011) * smoothstep(.128, .150, l.x));
  }
  let y = l.y - 1.7765 - .10 * max(.074 - l.x, 0.); let slit = exp(-pow(y / .0042, 2.)) * smoothstep(.030, .058, l.x) * smoothstep(.110, .090, l.x) * smoothstep(.040, .060, z);
  let q = l - vec3f(.088, 1.768, sign(l.z) * .064); return vec3f(1., .30, .045) * (slit * 2.2 + .035 * exp(-dot(q, q) / .0012));
}
// Frost's porthole at the temple, the only eye one sees from the side: a dark glass, a thin pale ring as in a gauge, and the light behind it, which goes to where he looks. The iris is as cold and dim as his visor.
fn porthole(l: vec3f, gaze: vec2f) -> vec3f {
  let q = l.xy - vec2f(.0065, 1.8725); let r = length(q); let eye = length(q - vec2f(.0045 + .0022 * clamp(abs(gaze.x), 0., 1.), .0050 * clamp(gaze.y, -1., 1.)));
  return vec3f(.55, .80, 1.) * (step(.100, abs(l.z)) * step(r, .024) * (1.05 * smoothstep(.0105, .0070, eye) + .10 * exp(-eye * eye / .00016) + .30 * exp(-pow((r - .0185) / .0016, 2.))));
}
// Echo's eye: a picture of small lamps behind glass, with a pupil deeper down that looks where she looks. l: place on the head, slide: how far a deeper layer moves for one metre of depth.
fn echoEye(l: vec3f, slide: vec3f, gaze: vec2f, grain: f32) -> vec3f {
  let s = select(-1., 1., l.z > 0.); let at = vec2f(l.z - s * .0365, l.y - 1.751); let size = vec2f(.0205, .0262);
  let q = at / size; let r = pow(pow(abs(q.x), 2.7) + pow(abs(q.y), 2.7), 1. / 2.7);
  let p = (at - slide.zy * .009) / size - clamp(gaze * vec2f(.32, .30), vec2f(-.36), vec2f(.36)); let pr = length(p * vec2f(1., 1.12));
  let c = (at - slide.zy * .004) / .0031; let g = fract(c) - .5; let dots = mix(.30 + 1.15 * smoothstep(.46, .26, length(g)), .92, smoothstep(.25, .8, grain / .0031));
  let iris = smoothstep(.40, .50, pr) * (.34 + .40 * smoothstep(1.15, .45, pr) + .22 * smoothstep(.6, -.9, q.y)); let rim = smoothstep(.72, .90, r) * smoothstep(1.02, .94, r);
  let spark = smoothstep(.20, .11, length(p - vec2f(-.16, .20))) * .9 + smoothstep(.12, .06, length(p - vec2f(.15, -.17))) * .35;
  return (mix(vec3f(.05, .36, 1.), vec3f(.30, .78, 1.), smoothstep(1., .45, pr)) * iris * 1.9 + vec3f(.10, .50, 1.) * rim * 1.1) * dots + vec3f(.75, .95, 1.) * spark * 2.;
}
// Brass: a face that is alive from every side. The lamp fills its blackened tube and catches the brass lip and the hood over it (seen from the side the coil itself is hidden),
// and the fire in his belly shows between the bars of the jaw, as strong as the fire is (who.own.x).
fn boilerFace(l: vec3f, lamp: f32, fire: f32) -> vec3f {
  let e = l - vec3f(.107, 1.806, sign(l.z) * .059); let d = normalize(vec3f(1., -.03, sign(l.z) * .17)); let a = dot(e, d); let r = length(e - a * d) / .037;
  let tube = smoothstep(1.02, .93, r) * smoothstep(-.034, -.028, a) * smoothstep(.026, .018, a) * mix(.50, .07, smoothstep(-.024, .012, a)); let lip = smoothstep(.016, .022, a) * smoothstep(.037, .031, a) * smoothstep(1.32, 1.0, r) * step(.93, r) * smoothstep(.010, -.006, e.y) * .16;
  let q = length(vec2f((l.x - .011) / .133, l.z / .121)); let bed = smoothstep(.955, .87, q) * smoothstep(.74, .78, q) * smoothstep(.035, .060, l.x) * smoothstep(1.648, 1.658, l.y) * smoothstep(1.730, 1.716, l.y);
  let coal = .45 + .9 * lump(l * vec3f(90., 70., 90.)) * smoothstep(1.726, 1.664, l.y); return vec3f(.05, 1., .16) * ((tube + lip) * lamp) + vec3f(1., .235, .030) * (bed * coal * fire * 1.5);
}
const LAMP_BODY = .05; const LAMP_WALL = 1.2;
// Onyx: how near a place of the rest pose lies to a joint his fire shines through (shoulder, elbow, wrist, hip, knee, ankle, neck, waist). q.z: distance from the middle.
fn emberAt(q: vec3f) -> f32 {
  let a = q - vec3f(0., 1.55, .29); let b = q - vec3f(0., 1.262, .47); let c = q - vec3f(0., .978, .648); let d = q - vec3f(0., .93, .128); let e = q - vec3f(.012, .53, .148); let f = q - vec3f(0., .125, .168); let g = q - vec3f(.05, 1.62, 0.); let h = q - vec3f(0., 1.13, .05);
  return max(max(max(exp(-dot(a, a) * 100.), exp(-dot(b, b) * 150.)), max(exp(-dot(c, c) * 330.), exp(-dot(d, d) * 110.))), max(max(exp(-dot(e, e) * 150.), exp(-dot(f, f) * 280.)), max(.45 * exp(-dot(g, g) * 150.), .8 * exp(-dot(h, h) * 60.))));
}
@fragment fn fs(v: VOut, @builtin(front_facing) front: bool) -> @location(0) vec4f { return surface(v, front, 0.); }
// Leaves in the 4x pass: the edge of the alpha, about two pixels wide, decides how many samples the leaf covers. Neighbouring pixels begin with another sample.
struct Covered { @location(0) color: vec4f, @builtin(sample_mask) samples: u32 }
@fragment fn fs_cover(v: VOut, @builtin(front_facing) front: bool) -> Covered {
  let a = textureSample(tBase, sMat, v.uv.xy).a * mat.base.a; let c = clamp((a - mat.cutoff) / max(fwidth(a) * 1.8, .12) + .5, 0., 1.);
  let n = u32(c * 4. + .5); let turn = (u32(v.pos.x) + 2u * u32(v.pos.y)) & 3u; let m = (1u << n) - 1u;
  var o: Covered; o.color = surface(v, front, 1.); o.samples = ((m << turn) | (m >> (4u - turn))) & 15u; return o;
}
fn surface(v: VOut, front: bool, cover: f32) -> vec4f {
  var uv = v.uv.xy;
  if (DRIFT) { uv.x += view.life.x * view.air.w; }
  let toEye = view.eye.xyz - v.p;
  let dist = length(toEye);
  let V = toEye / dist;
  var base = textureSample(tBase, sMat, uv) * mat.base;
  if (MIRROR && v.p.y < view.misc.y - .002) { discard; }
  if (MASKED && cover < .5 && base.a < mat.cutoff) { discard; }
  if (BLEND && !LEAF && !MIRROR && !FIGHTER && v.uv.w > .999) { let z = textureLoad(tDepth, vec2i(v.pos.xy), 0); base.a *= v.uv.z * smoothstep(0., 1.4, view.proj.z / max(z, 1e-6) - view.proj.z / v.pos.z); }      // falls and foam: thin out at their ends and where they touch rock or water
  let grainUv = max(length(dpdx(uv)), length(dpdy(uv)));
  let restX = dpdx(v.l); let restY = dpdy(v.l);
  var emissive = textureSample(tEmissive, sMat, uv).rgb * mat.emissive * v.c.z;
  if (WINDOWS) { emissive *= windowLight(uv, v.d.w); }
  if (LED) { emissive = ledAt(uv, v.p, mat.light.y); }
  if (v.d.z != 0 && frame.show[6].y > 0. && !FIGHTER) { let own = bitcast<u32>(v.d.z) & 7u; emissive *= mix(vec3f(1.), frame.show[3].rgb, .9) * select(.25, 1.6, own > 2u); }      // eyes of the crowd take the colour of the part, some hardly glow
  if (!FIGHTER && v.d.z != 0) { base = vec4f(base.rgb * unpack4x8unorm(bitcast<u32>(v.d.z)).rgb, base.a); }
  if (LAKE) {                   // what lies below is the mirrored scenery; this layer decides how much of it is seen, and adds the tilted waves and the glitter
    let t = view.life.x; let q = v.p.xz; let w = view.air.xz * .5 + vec2f(.25, .1); let far = 1. / (1. + dist * .016);
    var s = vec2f(0.); var k = vec2f(.80, 1.20); var amp = .118; var fine = 0.;
    // short crests: each wave swells and fades along its own front (run)
    for (var i = 0; i < 8; i++) { let f = dot(q + w * t * .4, k) + t * (1.0 + .34 * f32(i)) + f32(i) * 1.7; let fade = 1. - smoothstep(.7, 2.8, length(k) * dist * dist * view.size.w * .075); let run = .5 + .5 * sin(dot(q, vec2f(-k.y, k.x)) * .31 + f * .17 + f32(i) * 2.3); let c = cos(f + .6 * sin(f * .43 + q.x * .09)) * (.35 + 1.05 * run); fine = mix(fine, c, .5 * fade); s += normalize(k) * c * amp * fade; k = vec2f(k.x * 1.15 - k.y * .88, k.x * .88 + k.y * 1.12); amp *= .87; }
    let calm = smoothstep(.35, .75, .5 + .5 * sin(q.x * .021 + sin(q.y * .017 + t * .02) * 2. + t * .013)); s *= mix(.55, 1.30, calm) * mix(.7, 1.3, gustAt(v.p, t));      // cat's paws and slicks
    let n = normalize(vec3f(-s.x, 1., -s.y)); let nv = max(dot(n, V), .015); let F = .02 + .98 * pow(1. - nv, 5.) * .92;
    let R = reflect(-V, n); let up = vec3f(R.x, max(R.y, .02), R.z);
    let sky_ = reflection(v.p, normalize(up), .12).rgb; let tilt = clamp(abs(s.y) * 5.5 + abs(s.x) * 2., 0., .72) * smoothstep(0., .25, up.y + .1);
    let h = normalize(V + normalize(frame.key.pos - v.p)); let nh = max(dot(n, h), 0.); let glint = frame.key.color * frame.key.w * frame.key.h * 4. / dot(frame.key.pos, frame.key.pos) * pow(nh, 900. * far + 60.) * (12. * far + 1.2) * F
      + sky_ * F * 5. * smoothstep(.40, .80, fine) * smoothstep(-.1, .9, dot(normalize(v.p.xz - view.eye.xz), normalize(frame.key.pos.xz))) * calm;      // sparks of the low sky on the small crests, more of them towards the sun
    let f = fog(v.p, view.eye.xyz); let col = mat.base.rgb * (shIrradiance(probeAt(v.p), vec3f(0., 1., 0.)) + frame.fogColor) * (1. - F) + sky_ * F * tilt + min(glint, vec3f(9.));
    return vec4f(col * f.a + f.rgb * (1. - F * (1. - tilt)), 1. - F * (1. - tilt));
  }
  if (UNLIT) {
    var f = fog(v.p, view.eye.xyz); if (SKY) { f = vec4f(0., 0., 0., 1.); }
    var a = base.a;
    if (MIRROR) { let h = max(v.p.y - view.misc.y, 0.); let k = 1. / (1. + dist * h / (h + view.eye.y - view.misc.y + 1e-3)); return vec4f((base.rgb + emissive) * k, k); }
    if (SHAFT) {          // additive card: fades near surfaces and when seen edge on
      let z = textureLoad(tDepth, vec2i(v.pos.xy), 0);
      let gap = view.proj.z / max(z, 1e-6) - view.proj.z / v.pos.z;
      let e = abs(dot(normalize(v.n), V));
      a *= clamp(gap * 1.6, 0., 1.) * smoothstep(0., .55, e) * smoothstep(.3, 1.6, dist);
      return vec4f((base.rgb * v.c.z + emissive) * a * f.a, 0.);
    }
    let q = (base.rgb + emissive) * f.a + f.rgb;
    return finish(select(q, q * a, BLEND), a);
  }

  // ---------------------------------------------------------------- surface
  let side = select(-1., 1., front || (LEAF && mat.light.y > .95));      // leaves of a crown carry the normal of the crown on both sides
  let ng = normalize(v.n) * side;
  let orm = textureSample(tOrm, sMat, uv).rgb;
  var rough = orm.g * mat.rough;
  var metalV = orm.b * mat.metal;
  var ao = mix(1., orm.r, mat.occlusion) * v.c.y;
  // Damage follows the baked wear order: edges and raised faces lose paint first.
  if (FIGHTER || LOOSE) {
    // A stand-in in another robot's colour: only yellow paint changes. Steel and brass are metal, rubber and dirt are not saturated.
    let who = &fighters[select(max(v.d.y, 0), -2 - v.d.y, LOOSE)];
    if ((*who).key.w > 0.) {          // its own body: the paint has its own colour, told by hue under the paint mask
      let paint = textureSampleLevel(tWear, sMat, uv, 1.).b; base = vec4f(base.rgb * mix(vec3f(1. - .45 * (*who).own.y), (*who).tone.rgb, paint), base.a);      // the machinery between the plates darker: it parts the limbs
      if ((*who).key.w > 1.36 && (*who).key.w < 1.5) {      // Onyx: everything that is not red is blackened steel. His model has shins, forearms and feet of a lighter one, white in the sun
        let y = max(luma(base.rgb), 1e-4); let red = smoothstep(.30, .60, (base.r - max(base.g, base.b)) / max(base.r, 1e-3)); let ground = smoothstep(.24, .46, y) * smoothstep(.44, .30, orm.g) * smoothstep(.5, .8, orm.b);      // plates stay black, only what the hammer or the floor has ground bare is bright: the edges draw him
        let steel = mix(vec3f(.95, .99, 1.06), vec3f(1.10, 1., .88), smoothstep(.06, .26, y)) * min(1., (.012 + .125 * y + .32 * ground) / y);
        let q = vec3f(v.l.xy, abs(v.l.z)); let near = max(emberAt(q), .0); let blued = smoothstep(.10, .34, near) * smoothstep(.75, .42, near) * (1. - red); let straw = smoothstep(.42, .80, near) * (1. - red);      // tempered by its own fire: blue, then straw towards the joint
        base = vec4f(mix(base.rgb * steel, base.rgb, red), base.a); base = vec4f(base.rgb * mix(vec3f(1.), vec3f(.66, .86, 1.45), blued * .60) * mix(vec3f(1.), vec3f(2.1, 1.12, .52), straw * .70), base.a);
      }
      if ((*who).tint.w > 0.) {
        let c = base.rgb; let k = (*who).key.rgb * (*who).tone.rgb; let hue = c / max(max(c.r, max(c.g, c.b)), 1e-3) - k / max(k.r, max(k.g, k.b));
        let same = (1. - smoothstep(.34, .60, length(hue))) * paint * smoothstep(.004, .02, luma(c));
        base = vec4f(mix(c, vec3f((*who).count.zw, (*who).tint.z) * min(luma(c) / luma(k), 1.5), same * (*who).tint.w), base.a);
        if ((*who).key.w > 1.36 && (*who).key.w < 1.5) {      // the second Onyx: his steel hump sheet, which the fight camera sees from the side and behind, is painted too
          let q = vec3f(v.l.xy, -v.l.z); let sheet = paint * smoothstep(.098, .104, q.z) * smoothstep(.474, .468, q.z) * smoothstep(1.340, 1.346, q.y) * step(q.x, -.03);
          base = vec4f(mix(base.rgb, vec3f((*who).count.zw, (*who).tint.z) * clamp(luma(c) / .036, .45, 1.1), sheet * (*who).tint.w), base.a); metalV *= 1. - sheet * (*who).tint.w; rough = mix(rough, max(rough, .5), sheet * (*who).tint.w);
        }
        if ((*who).key.w > 1.5) {      // his other coats too: turquoise becomes mustard, red primer slate
          let m = max(max(c.r, max(c.g, c.b)), 1e-3); let sea = smoothstep(.12, .30, (min(c.g, c.b) - c.r) / m) * smoothstep(.10, .50, paint); let red = smoothstep(.45, .62, (c.r - max(c.g, c.b)) / m) * smoothstep(.55, .9, paint);
          base = vec4f(base.rgb * mix(vec3f(1.), vec3f(.72, .70, .64), same * (*who).tint.w), base.a);
          base = vec4f(mix(mix(base.rgb, vec3f(1.28, .74, .10) * luma(c), sea), vec3f(.62, 1.02, 1.30) * luma(c), red), base.a);
        }
      }
    } else if ((*who).tint.w > 0.) {
      let c = base.rgb; let hi = max(c.r, max(c.g, c.b));
      let yellow = smoothstep(.45, .8, (hi - c.b) / max(hi, 1e-3)) * smoothstep(.03, .12, hi) * smoothstep(.22, .42, c.g / max(c.r, 1e-3)) * (1. - smoothstep(.25, .6, metalV));
      base = vec4f(mix(c, vec3f((*who).count.zw, (*who).tint.z) * min(hi * 1.15, 1.25), yellow * (*who).tint.w), base.a);
    }
  }
  var ice = 0.; var thick = 0.; var face = 0.; var glaze = 0.;      // Frost's ice and how deep it is; the face under Ronin's hat; Halo's porcelain
  if (FIGHTER) {
    let wm = textureSample(tWear, sMat, uv); let who = &fighters[max(v.d.y, 0)]; let px = dpdx(v.p); let py = dpdy(v.p); let lx = dpdx(v.l); let ly = dpdy(v.l);      // px .. ly: for Echo's eye
    let d = v.c.w; let china = (*who).gaze.w == 3.;
    // Every robot has its own spread of the wear order (tone.w), so the same share of the paint goes on all of them. Noise breaks the edge, a band of primer softens it.
    let used = select(smoothstep(0., .12, d), 0., china); var grain = .5; var blot = .5; var patchy = .5; var scar = 0.;
    if (d > .004) { grain = lump(v.l * 85.) * .7 + hash3(floor(v.l * 320.)) * .3; blot = lump(v.l * 31.); patchy = lump(v.l * 13.); scar = scratches(uv, grainUv, d) * wm.b * used; }      // nothing of it is worked out on a whole robot
    let t = (*who).tone.w + max(.5 - d, 0.) * .50 - max(d - .5, 0.) * .60 * (*who).tone.w; let order = wm.r + (grain - .5) * .16 * (.35 + (*who).tone.w) + (patchy * .55 + blot * .30 + grain * .15 - .5) * 1.5 * max(.62 - (*who).tone.w, 0.) * smoothstep(.10, .45, d);
    let bare = max(smoothstep(t, t + .11, order), scar * .6) * wm.b * used * (1. - .35 * (*who).own.y);
    let under = max(smoothstep(t - .11, t - .02, order), scar) * wm.b * used * (1. - .35 * (*who).own.y);
    base = vec4f(mix(base.rgb, mix(vec3f(.150, .142, .130), vec3f(luma(base.rgb)), .35), under * .72), base.a); rough = mix(rough, max(rough, .55), under);
    let old = (*who).key.w > 1.5; let rim = select(0., smoothstep(t - .10, t - .01, order) * wm.b * used, old); base = vec4f(mix(base.rgb, vec3f(.150, .043, .014), rim * .85), base.a);      // an old coat: rust creeps under it round every blow
    if ((*who).key.w > 1.36 && (*who).key.w < 1.5) { base = vec4f(mix(base.rgb, vec3f(.135, .046, .026), smoothstep(t - .07, t - .015, order) * wm.b * used * .9), base.a); }      // black steel under red lead: the primer shows round every blow
    // key.w between 1 and 1.5: the body is solid metal. A blow bares it bright, with a dark dent round the bite; under blue enamel lies copper
    let solid = (*who).key.w > 1.05 && (*who).key.w < 1.2; let blue = smoothstep(.02, .10, base.b - base.r);
    if (solid) { let dent = smoothstep(t - .09, t - .01, order) * wm.b * used; base = vec4f(base.rgb * (1. - .60 * dent), base.a); rough = mix(rough, .62, dent); }
    base = vec4f(mix(base.rgb, select(select(vec3f(.55, .53, .50), vec3f(.235, .205, .180), old), mix(vec3f(.80, .56, .30), vec3f(.72, .30, .16), blue), solid), bare) * (1. - d * .35 * wm.g), base.a);
    rough = mix(rough, .38, bare);
    metalV = mix(metalV, 1., bare);
    if (china && d > .004) {      // porcelain does not wear, it breaks along straight cracks into whole shards, soonest round the blows. The edge shows the thickness of the raw body, behind it lies the ribbed titanium that carries her
      let c = shards(vec3f(v.l.x + .35 * v.l.y, .68 * v.l.y, v.l.z - .30 * v.l.x) / .058); let low = textureSampleLevel(tWear, sMat, uv, 5.).r; var q = vec2f(0.);
      for (var k = 0; k < 2; k++) { let e = select(c.b, c.a, k == 0) * .058; let sy = e.y / .68; let sx = e.x - .35 * sy; let seed = vec3f(sx, sy, e.z + .30 * sx); var near = 0.; for (var i = 0; i < i32((*who).count.x); i++) { let at = fighters[max(v.d.y, 0)].dents[i].at; let o = seed - at.xyz; let r = at.w * 1.9; near = max(near, exp(-dot(o, o) / (r * r))); }
        q[k] = d * (.60 + .7 * (low - .45)) + .95 * near * smoothstep(0., .22, d) - hash3(floor(seed * 9000.)); }
      let gap = c.wall * .064; let px = max(length(abs(restX) + abs(restY)), 1e-5); let gone = step(0., q.x) * wm.b; let next = step(0., q.y); let sheet = wm.b * (1. - gone); let thin = min(1., .0011 / px);
      let crack = sheet * smoothstep(-.26, -.06, max(q.x, q.y)) * (1. - smoothstep(.0004, .0004 + max(px, .0005), gap)) * (.30 + .70 * thin); let flake = sheet * smoothstep(-.09, -.05, q.x + (grain - .5) * .04 - .12 * smoothstep(.003, .010, gap));
      let face_ = abs(normalize(cross(restX, restY) + vec3f(1e-9))); let g = vec2f(v.l.y, select(v.l.x, v.l.z, face_.x > face_.z)) / .017; let rib = min(min(abs(fract(g.x + .5) - .5), abs(fract(g.x * .5 + g.y * .866 + .5) - .5)), abs(fract(g.x * .5 - g.y * .866 + .5) - .5));
      let bars = 1. - smoothstep(.05, .05 + max(px / .021, .05), rib); let edge = gone * (1. - next) * (1. - smoothstep(.0022, .0022 + max(px, .0006), gap)); let deep = gone * (1. - .80 * (1. - next) * (1. - smoothstep(.002, .0085, gap)));
      base = vec4f(mix(base.rgb, vec3f(.44, .395, .34), flake * .85), base.a); base = vec4f(mix(base.rgb, vec3f(.050, .046, .044), crack * .9), base.a);
      base = vec4f(mix(base.rgb, mix(vec3f(.020, .021, .025), vec3f(.30, .305, .32), bars) * deep, gone * (1. - edge)), base.a); base = vec4f(mix(base.rgb, vec3f(.66, .60, .50), edge), base.a);
      rough = mix(mix(rough, .80, max(flake, edge)), mix(.75, .34, bars), gone * (1. - edge)); metalV = mix(metalV, bars * .95, gone) * (1. - edge); glaze -= 1.2 * max(gone, max(flake, crack));
    }
    if (china) { glaze = clamp(glaze + wm.b * smoothstep(.30, .50, base.g), 0., 1.); }
    var burnt = 0.;      // soot round the blows and where a part was torn off
    let me = max(v.d.y, 0);      // read in place: an index into the copy (who) would put all of it on the stack
    if (d > .004) { for (var i = 0; i < i32((*who).count.x); i++) { let at = fighters[me].dents[i].at; let q = v.l - at.xyz; let r = at.w * 1.5; burnt = max(burnt, .62 * exp(-dot(q, q) / (r * r))); }
    for (var i = 0; i < 5; i++) { let at = fighters[me].soot[i]; let r = at.w; if (r > 0.) { let q = v.l - at.xyz; burnt = max(burnt, .85 * exp(-dot(q, q) / (r * r))); } }
    }
    burnt = clamp(burnt * (.55 + .9 * blot), 0., .88); base = vec4f(base.rgb * mix(vec3f(1.), vec3f(.13, .12, .115), burnt), base.a); rough = mix(rough, .82, burnt); metalV *= 1. - .6 * burnt;
    if ((*who).own.w > 0.) { let g = max(base.r, 1e-3); base = vec4f(base.rgb * mix(vec3f(1.), vec3f(1.45, 1.05, .50), (*who).own.w * smoothstep(.22, .45, (base.r - base.b) / g) * smoothstep(.3, .7, metalV)), base.a); }      // gold fittings: read as gold from the camera
    metalV *= 1. - select(.7, 0., solid) * (*who).own.y * wm.b; rough = mix(rough, max(rough, .42), (*who).own.y); if (solid) { rough *= 1. - select(.32, .12, LAMPS) * metalV * smoothstep(.10, .25, base.g); }
    if ((*who).gaze.w == 4.) {      // his ice is marked in the wear map: order 1 without paint; green says how thick it stands
      ice = smoothstep(.40, .70, wm.r) * smoothstep(.45, .20, wm.b); thick = wm.g; rough = mix(rough, clamp(orm.g, .06, .6), ice); metalV *= 1. - ice;
    }
    if ((*who).gaze.w == 6.) {      // Brass: the black iron between the plates is drawn steel, so that hips, knees and elbows can be read, and he is worn where he is used
      let top = max(base.r, max(base.g, base.b)); let iron = metalV * smoothstep(.45, .25, (top - min(base.r, min(base.g, base.b))) / max(top, 1e-3)) * smoothstep(.13, .06, top) * step(v.l.y, 1.62);
      base = vec4f(mix(base.rgb, base.rgb * vec3f(1.75, 1.92, 2.15) + .012, iron), base.a); rough = mix(rough, rough * .82, iron);
      let g = lump(v.l * 95.) * .5 + lump(v.l * 31.) * .5; let hub = v.l.yz - vec2f(1.14, 0.); let r = length(hub); let ahead = smoothstep(.24, .34, v.l.x);
      let heat = ahead * smoothstep(.155, .165, r) * smoothstep(.245, .17, r + (g - .5) * .05);      // the shell round the fire door has been hot for sixty years: blue, then straw
      base = vec4f(mix(base.rgb, luma(base.rgb) * mix(vec3f(1.55, 1.05, .42), vec3f(.62, .72, 1.35), smoothstep(.215, .175, r)), heat * .72), base.a); rough = mix(rough, .36, heat * .6);
      let soot = ahead * smoothstep(.115, .02, abs(hub.y) - .10 * max(hub.x, 0.) + (g - .5) * .09) * smoothstep(.13, .19, hub.x) * smoothstep(.40, .20, hub.x);      // and every puff leaves soot above it
      let rub = smoothstep(.72, .38, length((v.l - vec3f(.40, 1.215, .235)) * vec3f(.7, 1., 1.)) / .15 + (g - .5) * .7);      // where the big fist drums the paint is gone
      let bare = rub * mix(1., smoothstep(.35, .55, g), .4); base = vec4f(mix(base.rgb * mix(1., .16, soot * .85), vec3f(.40, .262, .115) * (.55 + .8 * g), bare * .85), base.a); rough = mix(mix(rough, .82, soot * .8), .27, bare); metalV = mix(metalV * (1. - .6 * soot), 1., bare);
    }
    if ((*who).gaze.w == 2.) { face = smoothstep(.152, .136, length(v.l.xz)) * smoothstep(1.655, 1.68, v.l.y) * smoothstep(1.835, 1.815, v.l.y); }
    if ((*who).gaze.z > 0. && v.l.y < .42) {      // rime from Frost's ice: thick on the boots, thin on the shins, first in the grain of the metal
      let g = lump(v.l * 140.) * .35 + lump(v.l * 47.) * .30 + lump(v.l * 14.) * .35; let r = (*who).gaze.z * smoothstep(.42, .06, v.l.y + (g - .5) * .16); let on = smoothstep(.98 - r * .66, 1.38 - r * .62, g * .75 + .30);
      base = vec4f(mix(base.rgb, vec3f(.62, .70, .76), on * .78), base.a); rough = mix(rough, .55, on); metalV *= 1. - .9 * on;
    }
    if (!front && !BLEND) {          // plate backs show primer
      base = vec4f(.045, .043, .040, 1.); rough = .75; metalV = 0.;
    }
    if ((*who).eye.w > 0. && mat.light.x > .5 && mat.light.x < 1.5) { emissive = mix(emissive, (*who).eye.rgb * max(emissive.r, max(emissive.g, emissive.b)), (*who).eye.w); }
    if ((*who).gaze.w == 2. && mat.light.x > .5 && mat.light.x < 1.5) {      // Ronin: lids in front of the slits, the upper one does the work; behind them one bright point that looks where he looks
      let z = abs(v.l.z); let y = (v.l.y - 1.7725 - .010 * clamp((z - .012) / .058, 0., 1.)) / .0055; let u = -1.35 + 3.0 * (*who).lens.z / .008; let x = (v.l.z - sign(v.l.z) * .042) / .026 - clamp((*who).gaze.x * .22, -.55, .55);
      emissive *= (.34 + 1.9 * exp(-x * x / .07)) * (1. - smoothstep(u - .25, u + .25, y));
    } else if ((*who).gaze.w >= 5. && (*who).gaze.w < 6. && mat.light.x > .5 && mat.light.x < 1.5 && abs(v.l.y - (*who).lens.x) < .03 && v.l.x > .13) {      // Viper's eye: a slit that opens and closes, and a steel lid from below. gaze.w: 5 + (sixteenths: how narrow the slit is, rest: how far the lid is shut)
      let k = ((*who).gaze.w - 5.) * 16.; let tight = floor(k) / 15.; let shut = fract(k) / .9;
      let q = vec2f((v.l.x - .1585) / .0165, (v.l.y - (*who).lens.x) / .021) - vec2f(clamp(-(*who).gaze.x * .10, -.22, .22), clamp((*who).gaze.y * .10, -.18, .18));
      let r = length(q); let slit = mix(.40, .10, tight) * sqrt(max(0., 1. - q.y * q.y / .92)); let open_ = smoothstep(slit, slit + .13, abs(q.x));
      let ray = .74 + .26 * sin(atan2(q.y, q.x) * 23. + 3. * sin(q.y * 7.)); let iris = mix(vec3f(1.30, .80, .05), vec3f(.62, .80, .05), smoothstep(.30, .95, r)) * ray * (1. - .55 * smoothstep(.70, 1.05, r)) + vec3f(.85, .62, .08) * exp(-pow((abs(q.x) - slit - .10) / .09, 2.));
      let edge = (v.l.y - (*who).lens.x) / .021 - (-1.15 + 2.3 * shut) + .25 * q.x * q.x; let lid = smoothstep(.06, -.06, edge) * step(.01, shut);
      emissive = mix(iris * open_ * 2.0 + vec3f(.010, .014, .004), vec3f(0.), lid); base = vec4f(mix(vec3f(.006, .008, .004), vec3f(.30, .29, .27) * (.6 + .9 * exp(-pow(edge / .10, 2.))), lid), 1.); rough = mix(.12, .38, lid); metalV = lid;
    } else if ((*who).lens.w > 0. && mat.light.x > .5 && mat.light.x < 1.5) {      // the light moves in the lens to the side he looks to
      let q = vec2f(v.l.z - select(-1., 1., v.l.z > 0.) * (*who).lens.y, v.l.y - (*who).lens.x) / (*who).lens.wz; let in_ = 1. - smoothstep(1.3, 1.6, max(abs(q.x), abs(q.y))); let eye = select(clamp(1. + dot(q, (*who).gaze.xy), .22, 1.8), slitEye(q, (*who).gaze.xy, view.life.x), china); emissive *= mix(1., eye, in_); if (china) { base = vec4f(base.rgb * mix(1., clamp(eye, .03, 1.), in_), base.a); }
    }
    if (mat.light.x > .5) { emissive *= select(select((*who).tint.x, (*who).tint.y, mat.light.x > 1.5), (*who).own.x, mat.light.x > 2.5); }
    if ((*who).gaze.w > 0. && (*who).gaze.w < 2.5 && v.l.y > 1.64 && mat.light.x < .5 && !MIRROR) { let c = sideLight(v.l, (*who).gaze.w) * select(1., smoothstep(.0010, .0062, (*who).lens.z), (*who).gaze.w == 2.); emissive += mix(c, (*who).eye.rgb * luma(c), (*who).eye.w) * (*who).tint.x; }
    if ((*who).gaze.w == 4. && v.l.y > 1.84 && abs(v.l.x - .0065) < .026 && abs(v.l.z) > .100 && !MIRROR && mat.light.x < .5) {      // Frost's porthole: glass over a lamp
      let c = porthole(v.l, (*who).gaze.xy); let glass = smoothstep(.0225, .0205, length(v.l.xy - vec2f(.0065, 1.8725))); base = vec4f(mix(base.rgb, vec3f(.010, .016, .024), glass), base.a); rough = mix(rough, .10, glass); metalV *= 1. - glass;
      emissive += mix(c, (*who).eye.rgb * luma(c), (*who).eye.w) * (*who).tint.x;
    }
    if ((*who).gaze.w == 15. && v.l.y > 1.70 && !MIRROR) {      // Echo: her eyes, and what they throw on the glass round them
      if (mat.light.x > .5 && mat.light.x < 1.5) {
        let k = vec3f(dot(px, px), dot(px, py), dot(py, py)); let to = vec2f(dot(V, px), dot(V, py)) / max(abs(dot(V, ng)), .35); let det = max(k.x * k.z - k.y * k.y, 1e-16);
        let c = echoEye(v.l, clamp(((k.z * to.x - k.y * to.y) * lx + (k.x * to.y - k.y * to.x) * ly) / det, vec3f(-1.2), vec3f(1.2)), (*who).gaze.xy, max(length(lx), length(ly)));
        emissive = mix(c, (*who).eye.rgb * luma(c), (*who).eye.w) * (*who).tint.x; rough = .07;
      } else if (mat.light.x < .5 && v.l.x > .06) { let q = vec2f(abs(v.l.z) - .0365, v.l.y - 1.751); let c = vec3f(.05, .30, 1.) * .085 * exp(-dot(q, q) / .0011) * step(luma(base.rgb), .05); emissive += mix(c, (*who).eye.rgb * luma(c), (*who).eye.w) * (*who).tint.x; }
    }
    if ((*who).gaze.w == 6. && v.l.y > 1.64 && v.l.x > .02 && mat.light.x < .5 && !MIRROR) { let c = boilerFace(v.l, (*who).tint.x, (*who).own.x); emissive += mix(c, (*who).eye.rgb * luma(c), (*who).eye.w * step(c.r, c.g)); }
    if ((*who).key.w > 1.36 && (*who).key.w < 1.5 && mat.light.x < .5) {      // Onyx: the furnace shows in the gaps of the joints and on the plates round the tear. own.x: how high it burns, lens.x: how badly hurt (red to yellow)
      let q = vec3f(v.l.xy, abs(v.l.z)); let gap = 1. - smoothstep(.10, .42, orm.r); let coal = .16 + 1.2 * smoothstep(.40, .85, lump(v.l * 110.) * .6 + lump(v.l * 290.) * .4);      // embers with dark slag between them
      let hot = mix(vec3f(1., .125, .010), vec3f(1., .44, .075), (*who).lens.x); let w = v.l - vec3f(.13, 1.47, -.022);
      emissive += hot * (*who).own.x * select(1., 2.4, LAMPS) * (emberAt(q) * gap * coal * select(1., .12, v.l.z < 0. && q.z > .20 && v.l.y > 1.42) * .95 + .10 * exp(-w.y * w.y * 46. - w.z * w.z * 210.) * smoothstep(.02, .08, v.l.x) * orm.r);
    }
    if (LAMPS && (*who).key.w > 1.36 && (*who).key.w < 1.5) { emissive *= 2.6; }      // its fire is the lamp of the dark arena
  }
  let metal = metalV;
  let nt = textureSample(tNormal, sMat, uv);
  var nxy = (vec2f(nt.r, nt.a) * 2. - 1.) * mat.normalScale;
  if (mat.detailStrength * frame.flags.z > 0. && !MIRROR) {
    let q = textureSample(tDetail, sRep, uv * mat.detailScale, i32(mat.detailLayer));
    nxy += (q.rg * 2. - 1.) * mat.detailStrength;
    rough = clamp(rough + (q.b - .5) * mat.detailStrength * 1.2, .03, 1.);
    base = vec4f(base.rgb * mix(1., q.a * 2., mat.detailStrength), base.a);
    if (PLANAR) {        // the floor lies a hand's breadth from the lens: pores and stones between the painted map (4 mm) and the grain above, turned so that no tile shows
      let g = textureSample(tDetail, sRep, mat2x2f(.831, .556, -.556, .831) * uv * mat.detailScale * .36, i32(mat.detailLayer));
      nxy += (g.rg * 2. - 1.) * mat.detailStrength * .9;
      base = vec4f(base.rgb * mix(1., g.a * 2., .55), base.a);
    }
  }
  nxy *= 1. - .72 * ice;
  var bump2 = vec3f(0.);
  if (FIGHTER && !MIRROR && frame.life.z > 0. && frame.flags.z > 0.) {
    let fw = max(length(dpdx(v.l)), length(dpdy(v.l))); let r = rainOn(v.l, v.down, fw); let open = smoothstep(.35, .8, ao) * min(frame.life.z * 1.6, 1.); let top = smoothstep(-.2, .8, ng.y);
    let film = clamp(r.y * 1.2 + .26 + .45 * top, 0., 1.) * open; let dry = 1. - fighters[max(v.d.y, 0)].own.y;
    base = vec4f(base.rgb * mix(1., .68, film * (1. - metalV * .6)), base.a); rough = mix(rough, max(rough * .50, .09), film * dry); rough = mix(rough, .16, r.z * open * dry);
    // Bump from the height on screen (Mikkelsen): no tangent frame of the part needed.
    let px = dpdx(v.p); let py = dpdy(v.p); let hx = dpdx(r.x) * open; let hy = dpdy(r.x) * open; let r1 = cross(py, ng); let r2 = cross(ng, px); let det = dot(px, r1);
    bump2 = (r1 * hx + r2 * hy) / (abs(det) + 1e-9) * sign(det); bump2 *= min(1., .9 / max(length(bump2), 1e-4)) * dry;
  }
  // Water: fills the pores first, then becomes a flat film.
  var film = 0.; var wet = 0.; var water = vec2f(0.);
  if (PLANAR && mat.wet > 0.) {
    // One height field, three states: dry, soaked around the pools (dark, satin), standing water.
    let h = textureSample(tDetail, sRep, uv * .37, 4).b * .62 + orm.r * .22 + textureSample(tDetail, sRep, uv * .083, 2).b * .3;
    let some = smoothstep(.0, .5, mat.wet);
    // The water map has steep shores; a blurred copy of it gives the wide damp band around them.
    let far = textureSampleBias(tOrm, sMat, uv, 4.5).r; let h1 = h + (far - orm.r) * .22;
    let soaked = clamp(smoothstep(.80, .60, h1) * .6 + smoothstep(.70, .60, h) * .4, 0., 1.) * some;
    wet = smoothstep(.668, .505, h) * some;
    // Rain keeps a thin film on the whole slab: too thin to mirror, enough to carry the colours of what stands on it.
    film = some * min(frame.life.z * 1.5, 1.) * smoothstep(1.02, .66, h1);
    base = vec4f(base.rgb * mix(1., .70, soaked) * mix(1., .66, wet), base.a);
    rough = mix(mix(mix(rough, min(rough, .17), film), min(rough, .16), soaked), .04, wet * wet);
    base = vec4f(base.rgb * mix(1., .74, film * (1. - soaked)), base.a); nxy *= 1. - .72 * film;
    nxy *= (1. - .55 * soaked) * (1. - wet) * (1. - wet);
    let fw = length(fwidth(v.p.xz));
    if (wet > .02) { water = ripples(v.p.xz, fw) * wet; }
    water += footRings(v.p.xz) * max(wet, film * .7);
  } else if (mat.wet > 0.) {
    let h = textureSample(tDetail, sRep, uv * .37, 4).b * .62 + orm.r * .22 + textureSample(tDetail, sRep, uv * .083, 2).b * .3;
    wet = smoothstep(.62, .40, h) * smoothstep(.0, .5, mat.wet) + 0.;
    wet = clamp(wet * mat.wet * 1.35, 0., 1.);
    base = vec4f(base.rgb * mix(1., .46, wet), base.a);
    rough = mix(rough, .045, wet);
    nxy *= 1. - wet * .965;
  }
  let T0 = v.t.xyz;
  let T = normalize(T0 - ng * dot(T0, ng) + vec3f(1e-6, 0., 0.));
  let B = cross(ng, T) * v.t.w * side;
  var n = normalize(ng * sqrt(max(1. - dot(nxy, nxy), .04)) + T * nxy.x + B * nxy.y);
  if (PLANAR) { n = normalize(n - vec3f(water.x, 0., water.y)); }
  if (FIGHTER) { n = normalize(n - bump2); }
  // Tokuyoshi-Kaplanyan: curvature inside the pixel becomes roughness, that of the normal map too.
  let dx = dpdx(n); let dy = dpdy(n);
  let kernel = min(.5 * (dot(dx, dx) + dot(dy, dy)), select(.18, .30, FIGHTER)) * select(1., 1. - wet, PLANAR);
  rough = max(rough, .035);
  var a = sqrt(clamp(rough * rough * rough * rough + kernel, 0., 1.));
  rough = sqrt(a);
  if (FIGHTER) { if (fighters[max(v.d.y, 0)].gaze.w >= 5. && fighters[max(v.d.y, 0)].gaze.w < 6.) { let e = 1. - clamp(dot(n, V), 0., 1.); base = vec4f(base.rgb * mix(vec3f(1.), vec3f(.55, .95, 2.3), smoothstep(.25, .85, e) * smoothstep(.02, .09, base.g - base.r)), base.a); } }      // Viper: the scales turn from green to blue where they bend away
  if (FIGHTER) { if (fighters[max(v.d.y, 0)].gaze.w == 15.) { let e = 1. - clamp(dot(n, V), 0., 1.); base = vec4f(base.rgb * mix(vec3f(1.), mix(vec3f(1.16, 1., .92), vec3f(.50, .52, .92), smoothstep(.25, 1., e)), smoothstep(.04, .12, base.r - base.g) * (1. - metal)), base.a); } }      // Echo: candy paint, deep violet where it bends away
  let f0 = mix(vec3f(.04 + .075 * glaze) * (1. - wet * .5), base.rgb, metal);
  let albedo = base.rgb * (1. - metal);
  let nv = clamp(dot(n, V), select(.02, .30, LEAF), 1.);

  var mask = Mask(1., 1., 1., vec2f(1.), vec3f(1.));
  if (LAMPS && (MIRROR || !MASK_TEX)) { mask.lamps = vec3f(shadowCheap(v.p, 0), shadowCheap(v.p, 1), 1.); }
  else if (MIRROR) { mask.key = select(min(shadowCheap(v.p, 0), shadowCheap(v.p, 1)), shadowCheap(v.p, max(v.d.y, 0)), FIGHTER); }
  else if (MASK_TEX) { mask = screenMask(v.pos.xy, v.pos.z); }
  else { mask.key = min(shadowCheap(v.p, 0), shadowCheap(v.p, 1)); if (PLANAR) { let k = soleShade(v.p); mask.key *= k.x; mask.ao = k.y; } }
  ao = min(ao, mask.ao);
  ao = mix(ao, max(ao, .62), face);
  // Bright albedo bounces inside its own cavities (Jimenez).
  let aoc = max(vec3f(ao), ((ao * (2.0404 * albedo - .3324) + (-4.7951 * albedo + .6417)) * ao + (2.7552 * albedo + .6903)) * ao);

  // --------------------------------------------------------------- indirect
  var R = reflect(-V, n);
  if (ANISO) {
    let at = vec2f(cos(mat.anisoAngle), sin(mat.anisoAngle));
    let along = normalize(T * at.x + B * at.y);
    let across = cross(cross(along, V), along); let far = length(across);      // nothing when the brush strokes point at the eye
    let bent = mix(n, across / max(far, 1e-3), smoothstep(1e-3, .02, far));
    let m = mix(n, bent, mat.aniso * .75); R = reflect(-V, m / max(length(m), 1e-3));
  }
  R = normalize(mix(R, n, a * a * .6));
  let sh = probeAt(v.p + ng * .06);
  var irr = shIrradiance(sh, n);
  var keyStatic = 1.;
  if (v.d.x >= 0) {
    var lm = textureSampleLevel(tLightmap, sLin, v.uv.zw, v.d.x, 0.).rgb * frame.flags.w;
    if (frame.life.x > 0.) {      // the share is measured, not exact: where it takes more than there is, the rest turns grey instead of the opposite colour
      let loss = lightmapLoss(v.uv.zw, v.d.x); let part = loss / max(lm, vec3f(1e-4));
      lm = max(lm - loss, lm * .05); lm = mix(lm, vec3f(luma(lm)) * vec3f(.92, .98, 1.15), smoothstep(.55, 1., max(part.r, max(part.g, part.b))));
    }
    if (MASK_TEX && min(mask.signs.x, mask.signs.y) < .995) { 
      // Half of it as plain darkness: taken away alone, a magenta lamp leaves a green stain.
      let less = max(lm - signBlocked(v.uv.zw, v.d.x, mask.signs) * .9, lm * .12);
      lm = mix(less, lm * (luma(less) / max(luma(lm), 1e-5)), .6);
    }
    // Normal-map detail for a flat lightmap: relative change of the probe light.
    let flat_ = shIrradiance(sh, ng);
    irr = lm * clamp(irr / max(flat_, vec3f(1e-4)), vec3f(.35), vec3f(2.));
    let k = textureSampleLevel(tKeyMask, sLin, v.uv.zw, 0.);
    keyStatic = k[min(v.d.x, 3)];
    if (PLANAR) { keyStatic *= leafShade(v.uv.zw, v.p); }
    // Where a fighter stands in the key light its shadow also holds back part of the glow of the city.
    if (!FIGHTER) { irr *= 1. - .60 * (1. - mask.key) * mix(.75, 1., min(keyStatic * 1.6, 1.)); }
  }
  if (!FIGHTER && v.d.z != 0 && frame.show[6].y > 0.) { irr *= .18; }      // the crowd stands with its back to the light
  var corner = 1.; if (PLANAR && frame.show[6].y > 0.) { corner = mix(.26, 1., clamp(stagePool(v.p) / mix(.40, .58, s_soft()), 0., 1.)); irr *= corner; }      // the corners of the floor stay dark, whatever the hall does
  irr += frame.ambient;
  if (face > 0.) { irr += shIrradiance(sh, normalize(vec3f(n.x, -.35, n.z))) * 2.0 * face; }      // the floor throws light under the brim
  if (LEAF) { irr = mix(irr, shIrradiance(sh, -n), .45); }
  if (!FIGHTER && v.d.x < 0 && v.p.y < frame.street.w) { irr += frame.street.rgb * (.30 + .70 * max(n.y, 0.) + .25 * abs(n.x)); }      // cars and people in the street: far outside the probes
  let basis = viewBasis(n, V);
  let ltc = ltcSetup(basis, nv, rough);
  let brdf = f0 * ltc.dfg.x + (1. - f0) * ltc.dfg.y;
  let comp = 1. + f0 * (1. / max(ltc.dfg.x, .1) - 1.);
  let probe = reflection(v.p, R, rough);
  // A probe is captured at one point; rescale it by the light that is really here.
  let here = (sh.r.x * .2126 + sh.g.x * .7152 + sh.b.x * .0722);
  let local = clamp(here / max(probe.a, 1e-4), .25, 2.2);
  var refl = probe.rgb * mix(1., local, .3 + .7 * rough);
  if (glaze > 0.) { let y = luma(refl); refl *= mix(1., clamp(pow(y / max(luma(irr), 1e-3), 1.), .45, 3.4), glaze); }      // a glaze shows lamps and sky as clear shapes, and the dark between them
  let horizon = clamp(1. + 1.4 * dot(R, ng), 0., 1.);
  let so = specOcclusion(nv, ao, rough) * horizon * horizon;
  if (PLANAR && frame.mirrorOn > 0.) {
    let suv = v.pos.xy * view.size.zw;
    let bump = (view.view * vec4f(n - ng, 0.)).xy;
    let m = mirrorAt(suv + bump * vec2f(.10, .16), rough, dist, nv);
    refl = mix(refl, m.rgb * (1. + 2.2 * film * (1. - wet) / (1. + 2. * luma(m.rgb))), m.a * (1. - smoothstep(.42, .70, rough)));
  }
  var diffuse = irr * aoc;
  var spec = refl * brdf * comp * so;

  // ----------------------------------------------------------- area lights
  var coatN = n; var coat = 0.; var coatF = 0.; var coatSpec = vec3f(0.);
  var coatLtc: Ltc; var coatBasis = basis;
  if (COAT) {
    coat = mat.coat * frame.flags.x;
    coatN = normalize(mix(n, ng, .7));
    let cnv = clamp(dot(coatN, V), .02, 1.);
    let ca = sqrt(clamp(pow(max(mat.coatRough, .04), 4.) + kernel, 0., 1.));
    coatBasis = viewBasis(coatN, V);
    coatLtc = ltcSetup(coatBasis, cnv, sqrt(ca));
    coatF = (.04 * coatLtc.dfg.x + .96 * coatLtc.dfg.y) * coat;
    let cr = reflect(-V, coatN);
    let ch = clamp(1. + 1.4 * dot(cr, ng), 0., 1.);
    coatSpec = reflection(v.p, cr, sqrt(ca)).rgb * local * coatF * specOcclusion(cnv, ao, sqrt(ca)) * ch * ch;
  }
  if (FIGHTER) { keyStatic = keyAbove(v.p); }
  var keyVis = mask.key * keyStatic * frame.screenMask;
  if (!FIGHTER && frame.show[6].y > 0.) { keyVis *= stagePool(v.p); }
  if (!LAMPS && keyVis > .002) {
    let c = frame.key.color * keyVis;
    diffuse += c * ltcRect(basis, frame.key, v.p);
    spec += c * ltcRect(ltc.inv, frame.key, v.p) * brdf * comp;
    if (LEAF) { diffuse += c * ltcRect(viewBasis(-n, V), frame.key, v.p) * mat.light.y * mix(vec3f(.14, .095, .035) + .75 * albedo, vec3f(1.9, 1.75, .8) * albedo, v.uv.w); }
    if (COAT) { coatSpec += c * ltcRect(coatLtc.inv, frame.key, v.p) * coatF; }
  }
  var rimOut = 1.; if (FIGHTER) { rimOut = .40 * smoothstep(.50, .95, ao); }      // the two thin edge lights: on every plate at full strength they made a robot of glass
  if (ice > .01 && !MIRROR) {      // light goes through: what lies behind, bent, and the key lamp when it stands behind him. The deeper the ice, the bluer
    let deep = exp(-vec3f(2.4, .82, .30) * (.15 + 1.6 * thick)); var through = reflection(v.p, refract(-V, n, .77), .22).rgb * local; through = mix(through, vec3f(luma(through)), .25);
    if (!LAMPS) { through += frame.key.color * (keyStatic * (.4 + .6 * mask.key) * frame.screenMask) * ltcRect(viewBasis(-n, V), frame.key, v.p) * mix(1.9, .7, thick); }
    let clear = smoothstep(.75, .12, orm.g); let edge = pow(1. - clamp(dot(n, V), 0., 1.), 2.5);
    diffuse *= 1. - mix(.30, .62, clear) * ice; emissive += through * (deep * .85 + vec3f(.34, .62, .85) * edge * .55) * ice * clear * mix(.35, 1., ao);
  }
  if (FIGHTER && frame.flags.y > 0.) {
    // The rim light stands for the glow of the city behind: it takes the colour of the light that arrives from there,
    // and it is much weaker in the highlight, where the reflection captures already show the real signs.
    let behind = shIrradiance(sh, normalize(frame.rim.pos - v.p));
    // Engraved lines and bevels narrower than a pixel: their lit wall came out as a row of dots, as many of the four samples hit it here and none there. This lamp does not reach into a groove.
    let black = fighters[max(v.d.y, 0)].key.w > 1.36 && fighters[max(v.d.y, 0)].key.w < 1.5;
    var c = frame.rim.color * mask.rim * mix(1., smoothstep(.45, .92, ao), .8) * frame.flags.y * min(mix(vec3f(1.), behind / max(luma(behind), 1e-4), .8), vec3f(2.5));
    // A thin line of the air behind it along the outline: it lifts a robot off the city and off the other one, and it is there for both.
    if (!MIRROR) { let edge = pow(1. - nv, 3.5) * smoothstep(-.35, .4, ng.y + .25) * rimOut; spec += shIrradiance(sh, -V) * edge * RIM_AIR * frame.flags.y * ao * fighters[max(v.d.y, 0)].own.z; }
    if (black) { c *= .38; }      // the lamp from behind lay as grey dust on black steel
    let who_ = &fighters[max(v.d.y, 0)]; let shine = select(RIM_SHINE * min(1., 1.25 * (*who_).own.z), RIM_SHINE, (*who_).key.w > 1.5);      // red lacquer keeps its red against the rim lamp: Ronin takes little of it, everybody else all
    if (mask.rim > .002) {
      if (!MIRROR) { diffuse += c * ltcRect(basis, frame.rim, v.p) * RIM_BODY; }
      // Its highlight belongs on the outline. On a whole face that lies or leans towards the lamp (a fallen robot) it would be pale frost over the paint: there it is weak and has a ceiling.
      var gl = c * ltcRect(ltc.inv, frame.rim, v.p) * brdf * comp * (shine * mix(.22, 1., smoothstep(.45, .95, 1. - nv))); spec += gl / (1. + luma(gl) / RIM_CAP);
      if (COAT) { gl = c * ltcRect(coatLtc.inv, frame.rim, v.p) * coatF * shine; coatSpec += gl / (1. + luma(gl) / RIM_CAP); }
    }
  }
  if (!MIRROR || (LAMPS && FIGHTER)) {
    for (var i = 0; i < i32(frame.pointCount); i++) {
      let q = frame.points[i];
      let d = q.pos - v.p;
      let d2 = dot(d, d);
      let w = clamp(1. - d2 * d2 / (q.radius * q.radius * q.radius * q.radius), 0., 1.);
      if (w <= 0.) { continue; }
      let l = d * inverseSqrt(max(d2, 1e-6));
      var c = q.color * w * w / max(d2, .02);
      if (LAMPS && FIGHTER) { c = mix(c, vec3f(luma(c)), .4); }
      if (!FIGHTER && v.d.z != 0 && frame.show[6].y > 0.) { c *= .12; } if (PLANAR) { c *= corner * select(1., .40, frame.show[6].y > 0.); }      // crowd of a light show: dark shapes against the light
      if (!FIGHTER) { if (i == i32(frame.signPos[0].w)) { c *= mask.signs.x; } else if (i == i32(frame.signPos[1].w)) { c *= mask.signs.y; } }
      diffuse += c * max(dot(n, l), 0.) / PI * select(1., .16, LAMPS && !FIGHTER);      // robot lights: the floor shows them as reflections, not as a pool
      // widen the lobe: these are flames and flashes, not points
      spec += c * ggxPoint(n, V, l, max(a, .06), f0) * comp * (1. - wet);      // water mirrors the lamp itself
    }
  }

  if (PLANAR && frame.show[6].y > 0. && !MIRROR) { diffuse += stageFloor(v.p) * ao; }
  if (LAMPS) {
    for (var i = 0; i < 2; i++) {
      let r = lampRay(i, v.p);
      var c = lampAt(i, r) * mask.lamps[i];
      if (FIGHTER && v.d.y != i) { c += frame.lamps[i].color * (lampFall(i, r.w) * .085 * smoothstep(.55, .93, -dot(r.xyz, frame.lamps[i].dir))); }      // the outer ring of the reflector, too weak for the floor: legs and feet
      if (FIGHTER) { c = mix(c, vec3f(luma(c)), .5); }      // the full colour stays in the air: under a red lamp a yellow robot is still yellow
      if (FIGHTER && v.d.y == i) { c *= frame.lamps[i].own; }        // its own fists stand close to the lamp
      if (FIGHTER) { let who = &fighters[max(v.d.y, 0)]; if ((*who).key.w > 1.36 && (*who).key.w < 1.5) { c = mix(c, vec3f(luma(c)), .35) * .20; } }      // and before the headlamps of Blackout
      // Light saturates: pale armour does not burn out, and a wall far behind the fight is never so bright that the shadow of an arm switches it on and off.
      let y = dot(c, vec3f(.2126, .7152, .0722)); if (FIGHTER) { c /= 1. + y * LAMP_BODY; } else { c /= 1. + y * LAMP_WALL * smoothstep(2.5, 6., r.w); }
      if (max(c.r, max(c.g, c.b)) < 1e-4) { continue; }
      diffuse += c * max(dot(n, r.xyz), 0.) / PI;
      spec += c * ggxPoint(n, V, r.xyz, max(a, .05), f0) * comp * (1. - wet);
      if (COAT) { coatSpec += c * ggxPoint(coatN, V, r.xyz, .05, vec3f(.04)) * coat; }
    }
    if (FIGHTER) {      // weak light of nobody's lamp: a thin edge and a little from above the camera, so that a robot is never lost. It grows on him whom no lamp reaches (robotlights.cpp)
      let lift = select(frame.lampInfo.z, frame.lampInfo.w, v.d.y == 1); let l = normalize(V + vec3f(0., 1.1, 0.)); let c = vec3f(.80, .91, 1.) * lift * mask.ao;
      spec += c * vec3f(.10, .12, .14) * pow(1. - nv, 2.5) * 1.5 * (.35 + .65 * smoothstep(-.4, .7, n.y)) * rimOut;
      diffuse += c * .19 * (.25 + .75 * max(dot(n, l), 0.)); spec += c * ggxPoint(n, V, l, max(a, .30), f0) * comp * .16;
    } else if (PLANAR) {      // and a faint patch on the floor where he stands or lies
      for (var i = 0; i < 2; i++) { let q = v.p.xz - fighters[i].body[0].xz; diffuse += vec3f(.72, .87, 1.) * (select(frame.lampInfo.z, frame.lampInfo.w, i == 1) * .05 * exp(-dot(q, q) * 1.3)) * ao; }
    }
    let d = frame.burst.pos - v.p; let d2 = dot(d, d);
    let w = clamp(1. - d2 / (frame.burst.radius * frame.burst.radius), 0., 1.);
    let c = frame.burst.color * w * w * (1. - .7 * smoothstep(.5, 3.5, v.p.z)) * mask.lamps.z / (d2 * .16 + 1.5) * select(1., .32, FIGHTER);
    if (max(c.r, c.b) > 1e-4) {
      let l = normalize(d);
      diffuse += c * max(dot(n, l), 0.) / PI; if (!MIRROR) { spec += c * ggxPoint(n, V, l, max(a, .12), f0) * comp * (1. - wet); }
    }
  }
  if (FIGHTER || LOOSE) {        // an edge finer than a pixel must not flash on every second one. A part that lies around keeps the colours it had on the body
    let mine = select(max(v.d.y, 0), -2 - v.d.y, LOOSE); let own = fighters[mine].own;
    let solidBody = fighters[mine].key.w > 1.05 && fighters[mine].key.w < 1.2;      // gold stays gold: most of the hue of the light is taken back, and a plate that faces the key lamp saturates instead of burning white
    if (solidBody) {
      spec = mix(spec, f0 * (luma(spec) / max(luma(f0), 1e-3)), .72 * metal); var y = luma(spec);
      // Polished gold is not one even yellow: it is bright where it sees a light and deep and warm where it does not. The black steel between takes little of the headlamps.
      let gold = metal * smoothstep(.12, .28, luma(f0)); spec *= mix(vec3f(1.), clamp(pow(y / .25, .75), .42, 2.4) * mix(vec3f(1.14, .95, .66), vec3f(1.), smoothstep(.04, .45, y)), gold);
      if (LAMPS) { let dark = mix(.12, 1., smoothstep(.08, .20, luma(f0))); spec *= dark; coatSpec *= dark; }
      y = luma(spec + coatSpec); let hold = select(1., (.6 + (y - .6) / (1. + (y - .6) * 1.65)) / max(y, 1e-3), y > .6); spec *= hold; coatSpec *= hold;
    }
    let thin = 1. - mix(.6, .92, own.y) * smoothstep(mix(.06, .015, own.y), mix(.30, .12, own.y), kernel); spec *= thin; coatSpec *= thin * (1. - .5 * own.y);
    if (abs(fighters[mine].key.w - 1.25) < .05) {      // Frost: his paint stays blue under pink neon. Warm light (red over green over blue: a low sun, a furnace) he takes like everything else in the hall, or he looks pasted in
      let warm = smoothstep(-.04, .13, (diffuse.g - diffuse.b) / max(diffuse.r, 1e-4)); let sheen = smoothstep(-.04, .13, (spec.g - spec.b) / max(spec.r, 1e-4));
      diffuse = mix(diffuse, vec3f(luma(diffuse)), mix(.80, .22, warm)); spec = mix(spec, vec3f(luma(spec)), mix(.55, .10, sheen));
    }
    if (fighters[mine].key.w > 1.5) { diffuse = mix(diffuse, vec3f(luma(diffuse)), .75); }      // rust and olive stay what they are under coloured neon: most of the hue of the light is taken back, never its strength
    let who = &fighters[mine]; if ((*who).key.w > 1.36 && (*who).key.w < 1.5) { diffuse = mix(diffuse, vec3f(luma(diffuse)), .60); spec = mix(spec, vec3f(luma(spec)), .55) * .62; coatSpec = mix(coatSpec, vec3f(luma(coatSpec)), .35) * .70; }      // black steel stays black under coloured light
    if (glaze > 0.) { diffuse = mix(diffuse, vec3f(luma(diffuse)), .50 * glaze); }      // white stays white in a violet evening
    if (own.w > 0.) { diffuse *= mix(1., (.26 - .04 * glaze + (.74 + .04 * glaze) * smoothstep(-.35, .85, dot(n, normalize(frame.key.pos - v.p)))) * mix(ao, 1., .35), own.w); }      // a white body needs its shadow side
  }
  let body = select(1., base.a, BLEND);
  var col = diffuse * albedo * body;
  if (LEAF) { spec *= smoothstep(-.1, .5, dot(n, V)) * mix(1., clamp(luma(albedo) * 3., 0., .6), v.uv.w); if (mat.light.y > .95) { col *= mix(vec3f(1.), mix(vec3f(.26, .15, .15), vec3f(.13, .19, .17), v.uv.w), v.uv.z); } }      // seen from behind a leaf does not shine; deep in the crown it is dark (second UV)
  col = (col + spec) * (1. - coatF) + coatSpec + emissive * body;
  if (FIGHTER) {
    let k = u32(max(v.d.y, 0));
    let fl = fighters[k].flash;
    let ht = fighters[k].hitTone;
    if (max(ht.r, ht.b) > .002 && !MIRROR) {      // metal that has just given way: the torn rim of the dent glows, its middle is bare. On a guard the light runs along the edges instead
      let hq = v.p - fighters[k].hit.xyz; let hr = length(hq) / fighters[k].hit.w;
      if (ht.w > .5) { col += ht.rgb * smoothstep(1., .25, hr) * pow(1. - nv, 4.) * 2.; }
      else if (hr < 2.4) {
        let ja = atan2(hq.y, hq.x + hq.z * .4); let jag = sin(ja * 5. + hq.z * 40.) * .15 + sin(ja * 13. + hq.z * 90.) * .10; let he = hr - .85 - jag;
        col += ht.rgb * (exp(-he * he * 90.) + .06 * exp(-hr * 1.6));
      }
    }
    if (fl.a > 0.) { col += fl.rgb * fl.a * (.06 + pow(1. - nv, 3.)) * body; }
  }
  if (MIRROR) {     // premultiplied by nearness: 1 at the floor contact, falling with the path behind the mirror
    let h = max(v.p.y - view.misc.y, 0.);
    let k = 1. / (1. + dist * h / (h + view.eye.y - view.misc.y + 1e-3));
    return vec4f(min(col, vec3f(24.)) * k, k);
  }
  if (frame.show[6].y > 0. && !MIRROR && !LED) { if (FIGHTER) { col += stageLine(v.p, n); } else { col += stageBack(v.p, n, nv) * (albedo + .10); } }
  let f = fog(v.p, view.eye.xyz);
  col = col * f.a + f.rgb * body;
  if (DEBUG) {
    let m = i32(view.misc.w);
    switch (m) {
      case 1: { col = n * .5 + .5; }
      case 2: { col = base.rgb; }
      case 3: { col = vec3f(rough); }
      case 4: { col = vec3f(metal); }
      case 5: { col = vec3f(ao); }
      case 6: { col = vec3f(mask.key, mask.rim, mask.key); }
      case 7: { col = irr; }
      case 8: { col = refl; }
      case 9: { col = diffuse * albedo; }
      case 10: { col = spec + coatSpec; }
      case 11: { col = vec3f(keyStatic); }
      default: {}
    }
  }
  return finish(col, base.a);
}
