//#include "_common.wgsl"
//#include "_light.wgsl"
// Light in the haze. Beams are integrated along the line of sight, so they have soft edges, fill the lens when they
// point at it, and end at whatever stands in them. Everything is additive.
struct Beam { at: vec4f, dir: vec4f, color: vec4f, look: vec4f }
@group(1) @binding(0) var<storage, read> beams: array<Beam>;
@group(2) @binding(13) var tDepth: texture_depth_2d;
struct V { @builtin(position) pos: vec4f, @location(0) p: vec3f, @location(1) @interpolate(flat) id: u32, @location(2) uv: vec2f, @location(3) k: f32 }
fn axes(d: vec3f) -> mat3x3f { let u = normalize(cross(d, select(vec3f(0., 1., 0.), vec3f(1., 0., 0.), abs(d.y) > .9))); return mat3x3f(u, cross(d, u), d); }
fn h3(p: vec3f) -> f32 { let q = fract(p * vec3f(.1031, .1030, .0973)); let r = q + dot(q, q.yzx + 33.33); return fract((r.x + r.y) * r.z); }
fn noise(p: vec3f) -> f32 {
  let i = floor(p); let f = fract(p); let u = f * f * (3. - 2. * f);
  return mix(mix(mix(h3(i), h3(i + vec3f(1., 0., 0.)), u.x), mix(h3(i + vec3f(0., 1., 0.)), h3(i + vec3f(1., 1., 0.)), u.x), u.y),
             mix(mix(h3(i + vec3f(0., 0., 1.)), h3(i + vec3f(1., 0., 1.)), u.x), mix(h3(i + vec3f(0., 1., 1.)), h3(i + vec3f(1., 1., 1.)), u.x), u.y), u.z);
}
fn haze(p: vec3f) -> f32 { let t = frame.show[5].w; return .35 + .85 * noise(p * .55 + vec3f(t * .16, -t * .05, t * .10)) * (.5 + noise(p * 1.7 - vec3f(t * .30, t * .05, 0.))); }
// No beam stands between the camera and the fighters, nor right on them.
fn room(p: vec3f) -> f32 { return max(smoothstep(-1.6, -4., p.z), smoothstep(2.5, 4., p.y)); }
// Lasers step back where the camera sees them right behind the two fighters: where this line of sight crosses the plane of the fight.
fn behind(p: vec3f) -> f32 { let e = view.eye.xyz; let w = p - e; if (p.z > -1. || e.z < 1.) { return 1.; } let h = e + w * (e.z / -w.z); let s = frame.show[6]; return 1. - .58 * smoothstep(1.7, .7, abs(h.x - s.z) - s.w) * smoothstep(2.9, 2.1, h.y); }
fn sceneDist(pos: vec4f) -> f32 { return view.proj.z / max(textureLoad(tDepth, vec2i(pos.xy), 0), 1e-6); }     // along the view axis

// ---- beams: a tapered box around the cone, back faces only
const BOX = array<vec3f, 14>(vec3f(-1., 1., 1.), vec3f(1., 1., 1.), vec3f(-1., -1., 1.), vec3f(1., -1., 1.), vec3f(1., -1., 0.), vec3f(1., 1., 1.), vec3f(1., 1., 0.), vec3f(-1., 1., 1.), vec3f(-1., 1., 0.), vec3f(-1., -1., 1.), vec3f(-1., -1., 0.), vec3f(1., -1., 0.), vec3f(-1., 1., 0.), vec3f(1., 1., 0.));
@vertex fn vsBeam(@builtin(vertex_index) k: u32, @builtin(instance_index) i: u32) -> V {
  let b = beams[i]; var box = BOX; let q = box[k]; let r = (b.at.w + q.z * b.dir.w * b.color.w) * 1.75; let p = b.at.xyz + axes(b.dir.xyz) * vec3f(q.xy * r, q.z * b.dir.w);
  return V(view.viewProj * vec4f(p, 1.), p, i, vec2f(0.), 0.);
}
@fragment fn fsBeam(v: V) -> @location(0) vec4f {
  let b = beams[v.id]; let eye = view.eye.xyz; let to = v.p - eye; let far = length(to); let w = to / far; let d = b.dir.xyz;
  let end = min(far, sceneDist(v.pos) * far / viewDepth(v.p));
  let e = eye - b.at.xyz; let c = dot(w, d); let den = max(1. - c * c, 1e-3); let tc = (c * dot(e, d) - dot(e, w)) / den;      // nearest point of the two lines
  let s0 = clamp(dot(e, d) + tc * c, 0., b.dir.w); let half = min(1.6 * (b.at.w + s0 * b.color.w) / sqrt(den), b.dir.w);
  let t0 = max(tc - half, 0.); let t1 = min(tc + half, end); if (t1 <= t0) { discard; }
  var sum = 0.; let n = 7; let step = (t1 - t0) / f32(n);
  for (var i = 0; i < n; i++) {
    let p = e + w * (t0 + (f32(i) + .5) * step); let s = dot(p, d); if (s < 0. || s > b.dir.w) { continue; }
    let r = b.at.w + s * b.color.w; let q = dot(p, p) - s * s;
    sum += exp(-2.6 * q / (r * r)) / (r * r) * exp(-s * .19) * 1.25 * (1. - smoothstep(.55, 1., s / b.dir.w)) * room(p + b.at.xyz);
  }
  let g = max(dot(w, -d), 0.); let phase = .55 + 2.2 * pow(g, 6.);      // haze throws light forward: beams that come at us are brighter
  let mid = eye + w * clamp(tc, t0, t1); let jet = b.look.x == 1.; let puff = noise(mid * vec3f(2.6, 1.6, 2.6) - vec3f(0., frame.show[5].w * 9., 0.)) * .7 + noise(mid * vec3f(6., 4., 6.) - vec3f(0., frame.show[5].w * 15., 0.)) * .5; let l = sum * step * .0105 * select(phase * haze(mid), 1.6 * puff * puff, jet);
  return vec4f(b.color.rgb * min(l, 1.6), 0.);
}
// ---- laser lines: never thinner than a pixel, then paler instead
@vertex fn vsLine(@builtin(vertex_index) k: u32, @builtin(instance_index) i: u32) -> V {
  let b = beams[i]; let end = f32(k >> 1u); let a = b.at.xyz + b.dir.xyz * (b.dir.w * end); 
  // keep the far end in front of the camera
  let z = dot(a - view.eye.xyz, normalize(vec3f(-view.view[0].z, -view.view[1].z, -view.view[2].z))); let zs = dot(b.at.xyz - view.eye.xyz, normalize(vec3f(-view.view[0].z, -view.view[1].z, -view.view[2].z)));
  var p = a; if (z < .4) { p = mix(b.at.xyz, a, clamp((zs - .4) / max(zs - z, 1e-3), 0., 1.)); }
  let dist = distance(p, view.eye.xyz); let px = dist * view.size.w * 2. / view.proj.y; let wide = max(b.at.w, px * .9);
  let side = normalize(cross(b.dir.xyz, p - view.eye.xyz)); p += side * (f32(k & 1u) * 2. - 1.) * wide * 2.5;
  return V(view.viewProj * vec4f(p, 1.), p, i, vec2f((f32(k & 1u) * 2. - 1.) * 2.5, end), b.at.w / wide);
}
@fragment fn fsLine(v: V) -> @location(0) vec4f {
  let b = beams[v.id]; let x = v.uv.x; let core = exp(-x * x * 1.6) + .16 * exp(-abs(x) * 1.1);
  let on = smoothstep(-.05, .15, sceneDist(v.pos) - viewDepth(v.p)); let g = max(dot(normalize(view.eye.xyz - v.p), b.dir.xyz), 0.);
  if (b.look.x == 1.) { return vec4f(b.color.rgb * (core * v.k * on), 0.); }      // a light bar in somebody's hand
  return vec4f(b.color.rgb * (core * sqrt(v.k) * (.35 + haze(v.p * 1.6)) * (.30 + .9 * pow(g, 3.)) * on * room(v.p) * behind(v.p)), 0.);
}
fn viewDepth(p: vec3f) -> f32 { return -(view.view * vec4f(p, 1.)).z; }
// ---- laser sheets: a plane of light, the smoke draws in it. at.w length, dir.w half angle, look.x roll
@vertex fn vsSheet(@builtin(vertex_index) k: u32, @builtin(instance_index) i: u32) -> V {
  let b = beams[i]; let seg = 12u; let q = k / 3u; let c = k % 3u; let d = b.dir.xyz; let r = normalize(cross(vec3f(0., 1., 0.), d)); let u = r * cos(b.look.x) + cross(d, r) * sin(b.look.x);
  let a = (f32(q + select(0u, 1u, c == 2u)) / f32(seg) * 2. - 1.) * b.dir.w; let e = d * cos(a) + u * sin(a); let l = select(b.at.w, 0., c == 0u); let p = b.at.xyz + e * l;
  return V(view.viewProj * vec4f(p, 1.), p, i, vec2f(a, l), 0.);
}
@fragment fn fsSheet(v: V) -> @location(0) vec4f {
  let b = beams[v.id]; let d = b.dir.xyz; let r = normalize(cross(vec3f(0., 1., 0.), d)); let n = cross(d, r * cos(b.look.x) + cross(d, r) * sin(b.look.x)); let e = v.p - b.at.xyz; let l = length(e); let V_ = normalize(v.p - view.eye.xyz);
  let a = atan2(dot(e, cross(n, d)), dot(e, d)); let t = frame.show[5].w; let q = v.p * vec3f(.9, 1., .9) + vec3f(t * .35, 0., t * .22);
  let smoke = noise(q) * .6 + noise(q * 2.7 + 7.) * .3 + noise(q * 6.1) * .15; let body = pow(clamp(smoke * 1.5 - .28, 0., 1.), 1.7);
  let edge = smoothstep(1., .92, abs(a) / b.dir.w); let on = smoothstep(0., .4, sceneDist(v.pos) - viewDepth(v.p)); let thin = 1. / max(abs(dot(V_, n)), .06);
  return vec4f(b.color.rgb * (body * edge * on * min(thin, 7.) * .10 * (1. / (1. + l * .10)) * (.5 + 1.2 * pow(max(dot(-V_, e / l), 0.), 2.)) * room(v.p)), 0.);
}
// ---- glows: the lamp itself, seen through haze and lens. at.w size, dir.w 0 moving head, 1 laser, 2 strobe panel
@vertex fn vsGlow(@builtin(vertex_index) k: u32, @builtin(instance_index) i: u32) -> V {
  let b = beams[i]; let c = vec2f(f32(k & 1u), f32(k >> 1u)) * 2. - 1.; let to = view.eye.xyz - b.at.xyz; let dist = length(to); let f = max(dot(to / dist, b.dir.xyz), 0.); let kind = b.dir.w;
  let look = select(select(.05 + .95 * pow(f, 24.) + .25 * pow(f, 4.), .15 + .85 * pow(f, 40.), kind > .5), .25 + .75 * f, kind > 1.5); let size = b.at.w * select(.45 + 1.5 * pow(f, 16.), 1., kind > .5);
  let p = b.at.xyz + (vec3f(view.view[0].x, view.view[1].x, view.view[2].x) * c.x + vec3f(view.view[0].y, view.view[1].y, view.view[2].y) * c.y) * size; var o = V(view.viewProj * vec4f(p, 1.), b.at.xyz, i, c, look); return o;
}
@fragment fn fsGlow(v: V) -> @location(0) vec4f {
  let b = beams[v.id]; let r = length(v.uv); if (r > 1.) { discard; }
  let on = smoothstep(-.35, .15, sceneDist(v.pos) - viewDepth(v.p)); let s = exp(-r * r * 60.) * 2. + exp(-r * 7.) * .35 + exp(-r * 3.) * .035; return vec4f(b.color.rgb * (s * (1. - r) * v.k * on), 0.);
}
