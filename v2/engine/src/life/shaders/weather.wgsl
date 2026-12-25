//#include "_common.wgsl"
//#include "_light.wgsl"
// Drizzle, rings and vapour. Written for Neon Heights by its arena builder; wind, amounts and vents come from the arena file.
struct Vent { at: vec4f, look: vec4f }
@group(1) @binding(0) var<uniform> vents: array<Vent, 8>;
@group(2) @binding(13) var tDepth: texture_depth_2d;
const SPEED = 7.5;
struct V { @builtin(position) pos: vec4f, @location(0) uv: vec2f, @location(1) p: vec3f, @location(2) k: vec4f, @location(3) @interpolate(flat) lit: vec3f }   // lit: light at the drop, looked up once and not per pixel
fn hash(i: f32) -> vec4f { return fract(sin(vec4f(i * 12.9898, i * 78.233, i * 37.719, i * 93.989) + 1.7) * 43758.5453); }
fn corner(k: u32) -> vec2f { return vec2f(f32(k & 1u), f32(k >> 1u)) * 2. - 1.; }
fn around(p: vec3f) -> vec3f {                                    // light from all sides, sign lights included
  let s = probeAt(p);
  var c = vec3f(s.r.x, s.g.x, s.b.x);
  for (var i = 0; i < i32(min(frame.pointCount, 4.)); i++) {
    let d = frame.points[i].pos - p;
    let q = dot(d, d);
    let w = clamp(1. - q / (frame.points[i].radius * frame.points[i].radius), 0., 1.);
    c += frame.points[i].color * w * w / (q + 1.) * .25;
  }
  return c;
}
fn keyAt(p: vec3f) -> vec3f { return frame.key.color * shadowCheap(p, 0) * shadowCheap(p, 1); }
fn softness(v: V) -> f32 { return view.proj.z / max(textureLoad(tDepth, vec2i(v.pos.xy), 0), 1e-6) - view.proj.z / v.pos.z; }

// A drop shows the lamp behind it: strongest when it hangs between the eye and a sign.
fn through(p: vec3f, e: vec3f) -> vec3f {
  var c = vec3f(0.);
  for (var i = 0; i < i32(min(frame.pointCount, 8.)); i++) {
    let d = frame.points[i].pos - p; let q = dot(d, d);
    let w = clamp(1. - q / (frame.points[i].radius * frame.points[i].radius), 0., 1.);
    c += frame.points[i].color * w * w / (q + 2.) * pow(max(dot(d * inverseSqrt(q), e), 0.), 3.);
  }
  return c;
}
@vertex fn vsRain(@builtin(vertex_index) k: u32, @builtin(instance_index) i: u32) -> V {
  let h = hash(f32(i));
  let v = SPEED * (.75 + .5 * h.w);
  let fall = view.life.x * v / 9. + h.y;
  let g = hash(f32(i) + floor(fall) * 1531.);
  // Three curtains: a few drops close to the lens, most around the ring, a fine veil over the railing.
  let far = f32(i % 5u); let z = select(select(-7. + g.z * 12., -26. + g.z * 17., far > 2.), 3.5 + g.z * 2.2, i % 23u == 0u);
  let gust = view.air.xyz * (.7 + .6 * h.x);
  let dir = normalize(vec3f(0., -v, 0.) + gust);
  let a = vec3f((g.x - .5) * (20. + max(-z, 0.) * 1.1), 9. - 9. * fract(fall), z) + gust * (fract(fall) - .5);
  let c = corner(k);
  let to = normalize(view.eye.xyz - a);
  let side = normalize(cross(dir, to));
  let dist = distance(view.eye.xyz, a);
  let px = dist * view.size.w * 2. / abs(view.proj.y);            // one pixel in metres
  let own = .0009 + .0008 * h.z; let w = max(own, px * .8);
  let long = v / 60. * (.55 + 1.1 * h.z);                         // half a streak
  let p = a + dir * c.y * long + side * c.x * w;
  let near = smoothstep(.9, 2.6, dist);
  let lit = around(a) * .9 + through(a, -to) * 1.6 + keyAt(a) * .00035;
  return V(view.viewProj * vec4f(p, 1.), c, p, vec4f(own / w * near * (.35 + .65 * h.x), 0., 0., 0.), lit);
}
@fragment fn fsRain(v: V) -> @location(0) vec4f {
  let along = v.uv.y * .5 + .5;                                   // soft head, long soft tail
  let a = v.k.x * smoothstep(0., .25, along) * (1. - along) * 1.6 * exp(-v.uv.x * v.uv.x * 2.2);
  return vec4f(v.lit * a, a * .12);
}

// Splashes on the slab: a crown that opens for a moment and a few beads that fly from it. The rings are in the water itself (mesh.wgsl).
@vertex fn vsRing(@builtin(vertex_index) k: u32, @builtin(instance_index) i: u32) -> V {
  let h = hash(f32(i) + 77.);
  let t = view.life.x / (.30 + .12 * h.x) + h.w;
  let g = hash(f32(i) * 3. + floor(t) * 911.);
  let size = .006 + .024 * g.w * g.w * g.w;
  let c = corner(k);
  let o = vec3f((g.x - .5) * 15., .002, (g.z - .5) * 10.4);
  let r = normalize(vec3f(view.view[0].x, 0., view.view[2].x));
  let p = o + r * (c.x * size * (1.1 + 1.1 * g.x) + (c.y * .5 + .5) * size * (h.z - .5) * 1.4) + vec3f(0., (c.y * .5 + .5) * size * (.8 + 2.2 * h.x * h.x), 0.);
  let px = distance(view.eye.xyz, o) * view.size.w * 2. / abs(view.proj.y);
  return V(view.viewProj * vec4f(p, 1.), c, p, vec4f(fract(t), g.y, min(size / (px * 3.5), 1.), h.y * 9.), around(o) * .55 + through(o, normalize(o - view.eye.xyz)) * .5 + keyAt(o) * .00035);
}
@fragment fn fsRing(v: V) -> @location(0) vec4f {
  let t = v.k.x; let y = v.uv.y * .5 + .5; let kind = fract(v.k.w * 3.71); let x = v.uv.x + .10 * sin(v.uv.y * 3. + v.k.w * 5.);       // some only spit, some only push up a low wall, few make a whole crown let y = v.uv.y * .5 + .5;
  let open = mix(.25, .95, sqrt(t)); let up = 4. * t * (1. - t);
  let wall = exp(-pow((abs(x) - open * (.45 + .55 * y)) / .13, 2.)) * smoothstep(up * .75, up * .15, y);
  let foot = exp(-pow((y - .12) / .10, 2.)) * exp(-pow(x / max(open, .1) * 1.3, 4.)) * .4;
  var beads = 0.;
  for (var i = 0; i < 3; i++) { let s = f32(i) - 1. + .4 * sin(v.k.w + f32(i) * 2.); let q = vec2f(x - s * open * .8, (y - up * (.55 + .3 * sin(v.k.w * 1.7 + f32(i)))) * .8); beads += exp(-dot(q, q) * 170.); }
  let a = (wall * (.35 + .65 * smoothstep(-.4, .5, x * sin(v.k.w * 9.) + .3)) * .7 * smoothstep(.30, .55, kind) + foot * (1.3 - kind) + beads * .9 * smoothstep(.85, .5, kind)) * smoothstep(0., .1, y) * (1. - x * x) * (1. - t) * v.k.z * (.25 + .75 * v.k.y);
  return vec4f(v.lit * a, a * .12);
}

fn value(p: vec2f) -> f32 {
  let i = floor(p); let f = fract(p); let u = f * f * (3. - 2. * f);
  let a = fract(sin(dot(i, vec2f(127.1, 311.7))) * 43758.5); let b = fract(sin(dot(i + vec2f(1., 0.), vec2f(127.1, 311.7))) * 43758.5);
  let c = fract(sin(dot(i + vec2f(0., 1.), vec2f(127.1, 311.7))) * 43758.5); let d = fract(sin(dot(i + vec2f(1., 1.), vec2f(127.1, 311.7))) * 43758.5);
  return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}
@vertex fn vsVapour(@builtin(vertex_index) k: u32, @builtin(instance_index) i: u32) -> V {
  let h = hash(f32(i) + 311.);
  let q = vents[i / 20u];
  let t = fract(view.life.x / q.look.y + h.w + q.look.w);
  let at = q.at.xyz;
  let c = corner(k);
  let r = transpose(mat3x3f(view.view[0].xyz, view.view[1].xyz, view.view[2].xyz));
  let o = at + vec3f((h.x - .5) * .25 * q.at.w, t * q.look.x, (h.y - .5) * .2 * q.at.w) + view.air.xyz * vec3f(1., 0., .3) * t * t * 1.3;
  let p = o + (r[0] * c.x + r[1] * c.y) * mix(.16, 1.05, sqrt(t)) * q.at.w;
  return V(view.viewProj * vec4f(p, 1.), c, p, vec4f(t, h.x * 40., h.z * 40., q.look.z), around(o) * 1.2 + keyAt(o) * .0009 * .25);
}
@fragment fn fsVapour(v: V) -> @location(0) vec4f {
  let q = v.uv * 1.6 + v.k.yz + vec2f(0., -v.k.x * 2.);
  let n = value(q) * .55 + value(q * 2.1 + 3.) * .3 + value(q * 4.3) * .15;
  let m = smoothstep(1., .1, length(v.uv)) * smoothstep(.28, .75, n);
  let a = m * smoothstep(0., .12, v.k.x) * pow(1. - v.k.x, 1.5) * v.k.w * clamp(softness(v) * 2., 0., 1.);
  return vec4f(v.lit * a, a);
}
