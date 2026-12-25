//#include "_common.wgsl"
//#include "_light.wgsl"
// Leaves (litter.cpp), their shadows on the floor, and dust in the key light.
struct Leaf { p: vec4f, x: vec4f, y: vec4f, c: vec4f }
@group(1) @binding(0) var<storage, read> leaves: array<Leaf>;
@group(2) @binding(13) var tDepth: texture_depth_2d;
struct V { @builtin(position) pos: vec4f, @location(0) uv: vec2f, @location(1) p: vec3f, @location(2) @interpolate(flat) c: vec4f, @location(3) @interpolate(flat) lit: vec3f, @location(4) n: vec3f }
fn hash(i: f32) -> vec4f { return fract(sin(vec4f(i * 12.9898, i * 78.233, i * 37.719, i * 93.989) + 1.7) * 43758.5453); }
fn keyHere(p: vec3f) -> f32 { return shadowCheap(p, 0) * shadowCheap(p, 1); }

// Three rows of two: the leaf is folded along its middle and curls at the tip.
fn leafVertex(k: u32, l: Leaf) -> V {
  let c = vec2f(f32(k & 1u) * 2. - 1., f32(k >> 1u) - 1.); let N = cross(l.y.xyz, l.x.xyz);
  let bend = l.x.w * (abs(c.x) * .28 + c.y * c.y * .30); let p = l.p.xyz + (l.x.xyz * c.x + l.y.xyz * c.y + N * bend * sign(N.y + 1e-3)) * l.p.w;
  return V(view.viewProj * vec4f(p, 1.), c, p, l.c, vec3f(0.), normalize(N + l.y.xyz * c.y * l.x.w * .5));
}
@vertex fn vsLeaf(@builtin(vertex_index) k: u32, @builtin(instance_index) i: u32) -> V {
  let l = leaves[i]; var o = leafVertex(k, l); let s = probeAt(l.p.xyz + vec3f(0., .06, 0.)); let lit = keyHere(l.p.xyz + vec3f(0., .02, 0.));
  o.lit = vec3f(s.r.x, s.g.x, s.b.x) * mix(1., 1.2, l.y.w) ; o.c.a = lit + floor(l.c.a * 64.) * 2.; return o;      // key light and seed in one number
}
// Outline of the leaf in polar form: seven lobes. Below 0 inside.
fn shape(q: vec2f) -> f32 {
  let p = vec2f(q.x, q.y + .28) ; let r = length(p) / 1.18; let a = atan2(p.x, p.y);
  let lobe = abs(fract(a / .74 + .5) - .5) * 2.; let long = 1. - .30 * smoothstep(.4, 1.6, abs(a)) - .75 * smoothstep(1.7, 2.7, abs(a));
  let edge = long * mix(1., .30, pow(lobe, .62)); let stalk = max(abs(p.x) - .035, abs(p.y + .42) - .40);
  return min(r - edge, stalk);
}
@fragment fn fsLeaf(v: V, @builtin(front_facing) front: bool) -> @location(0) vec4f {
  let d = shape(v.uv); let a = clamp(.5 - d / max(fwidth(d), 1e-4), 0., 1.); if (a <= .01) { discard; }
  let seed = floor(v.c.a * .5) / 64.; let lit = v.c.a - floor(v.c.a * .5) * 2.;
  let L = normalize(frame.key.pos - v.p); let e = view.eye.xyz - v.p; let E = normalize(e); var n = normalize(v.n); n *= sign(dot(n, E) + 1e-4);
  let sun = frame.key.color * (frame.key.w * frame.key.h * 4. / dot(frame.key.pos - v.p, frame.key.pos - v.p)) * lit * keyAbove(v.p);
  let vein = 1. + .35 * smoothstep(.06, .0, abs(v.uv.x) ) ; let nl = dot(n, L); let col = v.c.rgb * vein * (.8 + .4 * seed);
  let body = col * (v.lit + sun * (max(nl, 0.) + max(-nl, 0.) * (.55 + col * 1.2)) / PI) + sun * pow(max(dot(n, normalize(L + E)), 0.), 24.) * .05;
  let f = fog(v.p, view.eye.xyz); return vec4f((body * f.a + f.rgb) * a, a);
}
// The low sun throws the shadow of a flying leaf far over the stone.
@vertex fn vsShade(@builtin(vertex_index) k: u32, @builtin(instance_index) i: u32) -> V {
  let l = leaves[i]; let L = normalize(frame.key.pos - l.p.xyz); let h = l.p.y - frame.floorY; var o = V(vec4f(0., 0., 2., 1.), vec2f(0.), vec3f(0.), vec4f(0.), vec3f(0.), vec3f(0.));
  let at = l.p.xyz - L * (h / max(L.y, .08)); if (h > 1.6 || at.z < -7.2) { return o; }
  let c = vec2f(f32(k & 1u), f32(k >> 1u)) * 2. - 1.; let long = normalize(vec3f(-L.x, 0., -L.z)); let side = vec3f(long.z, 0., -long.x); let soft = 1. + h * .8;
  let p = vec3f(at.x, frame.floorY + .003, at.z) + (side * c.x + long * c.y * mix(1.25, 2.6, 1. - l.y.w)) * l.p.w * soft + long * l.p.w * .5 * l.y.w;
  o.pos = view.viewProj * vec4f(p, 1.); o.uv = c; o.p = p; o.c = vec4f(0., 0., 0., .52 / (soft * soft) * keyHere(p) * keyAbove(p)); return o;
}
@fragment fn fsShade(v: V) -> @location(0) vec4f { let r = length(v.uv); return vec4f(0., 0., 0., v.c.a * smoothstep(1., .25, r)); }

// Dust: seen only against the light.
@vertex fn vsMote(@builtin(vertex_index) k: u32, @builtin(instance_index) i: u32) -> V {
  let h = hash(f32(i) + 5.); let t = view.life.x; let box = vec3f(15., 4.2, 12.); let w = view.air.xyz * .22 + vec3f(0., -.015 + .03 * h.w, 0.);
  let q = fract(h.xyz + w * t / box) * box - vec3f(7.5, -.05, 8.5); let p = q + vec3f(sin(t * .7 + h.x * 30.), sin(t * .9 + h.y * 30.), cos(t * .6 + h.z * 30.)) * .10;
  let c = vec2f(f32(k & 1u), f32(k >> 1u)) * 2. - 1.; let e = p - view.eye.xyz; let dist = length(e); let px = dist * view.size.w * 2. / abs(view.proj.y); let own = .0016 + .0026 * h.w * h.w; let r = max(own, px * .9);
  let right = view.view * vec4f(0.); let R = transpose(mat3x3f(view.view[0].xyz, view.view[1].xyz, view.view[2].xyz)); let P = p + (R[0] * c.x + R[1] * c.y) * r + right.xyz;
  let sun = frame.key.color * (frame.key.w * frame.key.h * 4. / dot(frame.key.pos, frame.key.pos)); let phase = .10 + pow(max(dot(e / dist, normalize(frame.key.pos - p)), 0.), 3.) * 1.6;
  let glow = own * own / (r * r) * phase * keyHere(p) * keyAbove(p) * smoothstep(1.2, 2.6, dist) * (.5 + .5 * sin(t * (1. + 2. * h.x) + h.y * 40.)); return V(view.viewProj * vec4f(P, 1.), c, P, vec4f(1.), sun * glow * .55, vec3f(0.));
}
@fragment fn fsMote(v: V) -> @location(0) vec4f { return vec4f(v.lit * exp(-dot(v.uv, v.uv) * 2.6), 0.); }
