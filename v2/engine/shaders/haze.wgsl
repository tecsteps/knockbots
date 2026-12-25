// The air of an arena with robot lights: beams with shadows in them, halos of small lamps, dust.
// Marched at half size with a 4x4 pattern, put back together by a depth-aware 4x4 average: no history needed.
//#include "_common.wgsl"
//#include "_light.wgsl"
//#include "_lamps.wgsl"
@group(1) @binding(0) var tZ: texture_depth_2d;
@group(1) @binding(1) var tN: texture_2d<f32>;      // a: over .16 on a robot
@group(1) @binding(2) var tHaze: texture_2d<f32>;
override STEPS = 16;
@vertex fn vs_full(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32(i & 1u) * 4. - 1., f32(i >> 1u) * 4. - 1., 0., 1.); }
fn dither4(p: vec2u) -> f32 {
  var m = array(0u, 8u, 2u, 10u, 12u, 4u, 14u, 6u, 3u, 11u, 1u, 9u, 15u, 7u, 13u, 5u);
  return (f32(m[(p.y & 3u) * 4u + (p.x & 3u)]) + .5) / 16.;
}
fn h31(p: vec3f) -> f32 { let q = fract(p * vec3f(.1031, .1030, .0973)); let r = q + dot(q, q.yzx + 33.33); return fract((r.x + r.y) * r.z); }
fn noise(p: vec3f) -> f32 {
  let i = floor(p); let f = fract(p); let u = f * f * (3. - 2. * f);
  let a = mix(mix(h31(i), h31(i + vec3f(1., 0., 0.)), u.x), mix(h31(i + vec3f(0., 1., 0.)), h31(i + vec3f(1., 1., 0.)), u.x), u.y);
  let b = mix(mix(h31(i + vec3f(0., 0., 1.)), h31(i + vec3f(1., 0., 1.)), u.x), mix(h31(i + vec3f(0., 1., 1.)), h31(i + vec3f(1.)), u.x), u.y);
  return mix(a, b, u.z);
}
fn thick(p: vec3f) -> f32 {          // slow swathes, thicker over the water
  let t = view.life.x * .11;
  let n = noise(p * vec3f(.75, 1.3, .75) + vec3f(t, -t * .3, t * .4)) * .65 + noise(p * vec3f(2.1, 3.2, 2.1) + vec3f(-t * 1.6, t * .5, 0.)) * .35;
  return (.26 + 1.75 * smoothstep(.32, .72, n)) * (.75 + .6 * exp(-max(p.y, 0.) * 1.1));
}
fn hg(c: f32, g: f32) -> f32 { return (1. - g * g) / (12.566 * pow(max(1. + g * g - 2. * g * c, 1e-3), 1.5)); }
fn halo(o: vec3f, d: vec3f, far: f32, at: vec3f, size: f32) -> f32 {     // light of a small lamp scattered along the ray, closed form
  let b = dot(at - o, d); let q = o + d * b - at; let h = sqrt(dot(q, q) + size * size);
  return (atan((far - b) / h) + atan(b / h)) / (h * (1. + h * h * 5.));      // the air swallows it: a halo, no veil over the hall
}

// Hot air over the fires of an arena (its point lights, as bright as they are now): the hall behind trembles, robots never do.
// Stands in for fs_unweight; tHaze is the resolved picture there.
@fragment fn fs_hot(@builtin(position) p: vec4f) -> @location(0) vec4f {
  let i = vec2i(p.xy); let z = textureLoad(tZ, i, 0); let far = view.proj.z / max(z, 1e-6); var at = p.xy - .5;
  if (far > 10.) {
    let uv = p.xy * view.size.zw; let h = view.invViewProj * vec4f(uv.x * 2. - 1., 1. - uv.y * 2., max(z, 1e-4), 1.); let o = view.eye.xyz; let q = h.xyz / h.w - o; let l = length(q); let d = q / l;
    var w = 0.;
    for (var k = 0; k < i32(frame.pointCount); k++) { let L = frame.points[k]; if (L.pos.y < -100.) { continue; } let b = dot(L.pos - o, d); if (b < 0. || b > l + 1.) { continue; } let c = o + d * b - L.pos; w += min(dot(L.color, vec3f(.01, .005, 0.)), .85) * exp(-dot(c.xz, c.xz) * .30) * smoothstep(-2.5, .2, c.y) * exp(-max(c.y, 0.) * .22); }
    if (w > .02) {
      let t = view.life.x; let s = view.size.y / 1080.; let g = p.xy / (s * 26.);
      let n = vec2f(noise(vec3f(g.x, g.y * .55 + t * 3.4, t * 1.3)) + .5 * noise(vec3f(g.x * 2.3, g.y * 1.2 + t * 6.1, t * 2.)), noise(vec3f(g.x + 40., g.y * .55 + t * 3.4, t * 1.3 + 9.)) + .25) - .75;
      let to = at + n * vec2f(3.6, 2.2) * s * min(w, 1.); let hi = vec2f(view.size.xy) - 2.; let j = clamp(to, vec2f(0.), hi);
      if (view.proj.z / max(textureLoad(tZ, vec2i(j + .5), 0), 1e-6) > 10.) { at = j; }
    }
  }
  let f = floor(at); let r = at - f; let e = vec2i(f); let c = mix(mix(textureLoad(tHaze, e, 0).rgb, textureLoad(tHaze, e + vec2i(1, 0), 0).rgb, r.x), mix(textureLoad(tHaze, e + vec2i(0, 1), 0).rgb, textureLoad(tHaze, e + vec2i(1, 1), 0).rgb, r.x), r.y);
  return vec4f(c / max(1. - max(c.r, max(c.g, c.b)), .004), 1.);
}
@fragment fn fs_haze(@builtin(position) p: vec4f) -> @location(0) vec4f {
  let i = min(vec2i(p.xy) * 2, vec2i(view.size.xy) - 1);
  let z = textureLoad(tZ, i, 0);
  let uv = (vec2f(i) + .5) * view.size.zw;
  let h = view.invViewProj * vec4f(uv.x * 2. - 1., 1. - uv.y * 2., max(z, .0035), 1.);
  let o = view.eye.xyz; let q = h.xyz / h.w - o; let far = min(length(q), 45.); let d = normalize(q);
  let jit = dither4(vec2u(p.xy));
  let robot = textureLoad(tN, i, 0).a > .16;      // the beam lies in the air of the hall, not as milk on the armour: the last metre before a robot shows little of it
  var sum = vec3f(0.);
  for (var k = 0; k < 2; k++) {
    let L = frame.lamps[k];
    if (dot(L.color, vec3f(1.)) < .01) { continue; }
    // Part of the view ray inside the cone.
    let co = o - L.pos; let c2 = L.cosOut * L.cosOut; let dv = dot(d, L.dir); let cv = dot(co, L.dir);
    let A = dv * dv - c2; let B = 2. * (dv * cv - dot(d, co) * c2); let C = cv * cv - dot(co, co) * c2;
    let disc = B * B - 4. * A * C;
    if (disc > 0. && abs(A) > 1e-6) {
      let s = sqrt(disc); let ra = (-B - s) / (2. * A); let rb = (-B + s) / (2. * A); let lo = min(ra, rb); let hi = max(ra, rb);
      var t0 = lo; var t1 = hi;
      if (A > 0.) { if (dv > 0.) { t0 = hi; t1 = 1e3; } else { t0 = -1e3; t1 = lo; } }
      t0 = max(t0, .9); t1 = min(t1, far);
      if (t1 > t0 && dot(co + d * (t0 + t1) * .5, L.dir) > 0.) {
        t1 = min(t1, t0 + 24.);
        let n = STEPS; let dt = (t1 - t0) / f32(n); var a = vec3f(0.);
        for (var j = 0; j < n; j++) {
          let P = o + d * (t0 + (f32(j) + jit) * dt);
          let r = lampRay(k, P);
          let e = lampBeam(k, r) * lampFall(k, r.w);
          if (e < 1e-4) { continue; }
          var vis = 1.; let s2 = shadowPos(P, k); if (s2.inside) { vis = shadowTap(s2.uv, k, s2.z); }
          a += L.color * (e * vis * thick(P) * hg(dot(-r.xyz, -d), .50) * select(1., mix(.30, 1., smoothstep(.3, 1.5, far - distance(P, o))), robot));
        }
        sum += a * dt * L.haze * .75;
      }
    }
    // Looking into the glass: glare, only while nothing stands before it.
    let to = o - L.pos; let face = dot(normalize(to), L.dir);
    sum += L.color * (.0060 * smoothstep(L.cosOut - .85, 1., face) + .0007) * halo(o, d, far, L.pos + L.dir * .02, .05);
  }
  for (var k = 0; k < 4; k++) { let g = frame.glow[k]; if (g.air > 0.) { sum += g.color * (g.air * .055) * halo(o, d, far, g.pos, g.radius); } }
  if (dot(frame.burst.color, vec3f(1.)) > .01) { sum += frame.burst.color * (frame.burst.p * .055) * min(halo(o, d, far, frame.burst.pos + vec3f(0., 0., -.8), .55), 2.5); }
  return vec4f(sum * frame.lampInfo.y, view.proj.z / max(z, 1e-5));
}

@fragment fn fs_mix(@builtin(position) p: vec4f) -> @location(0) vec4f {
  let l = view.proj.z / max(textureLoad(tZ, vec2i(p.xy), 0), 1e-5);
  let hi = vec2i(textureDimensions(tHaze)) - 1;
  let b = vec2i(floor((p.xy - 1.) * .5)) - 1;
  var s = vec3f(0.); var w = 0.;
  for (var y = 0; y < 4; y++) { for (var x = 0; x < 4; x++) {
    let q = textureLoad(tHaze, clamp(b + vec2i(x, y), vec2i(0), hi), 0);
    let k = 1. / (1e-3 + abs(min(q.a, 60.) - min(l, 60.)) / min(l, 60.));
    let e = min(k, 60.);
    s += q.rgb * e; w += e;
  } }
  return vec4f(s / w, 0.);
}

// ------------------------------------------------------------------ dust and drips
struct V { @builtin(position) pos: vec4f, @location(0) uv: vec2f, @location(1) @interpolate(flat) lit: vec3f }
fn rnd(i: f32) -> vec4f { return fract(sin(vec4f(i * 12.9898, i * 78.233, i * 37.719, i * 93.989) + 1.7) * 43758.5453); }
fn lightIn(p: vec3f, e: vec3f) -> vec3f {
  var c = vec3f(0.);
  for (var k = 0; k < 2; k++) {
    let r = lampRay(k, p); let x = max(lampCone(k, r) - frame.lamps[k].spill, 0.) * lampFall(k, r.w);
    if (x > 2e-3) { c += frame.lamps[k].color * (x * shadowCheap(p, k) * (.02 + hg(dot(-r.xyz, -e), .7))); }
  }
  let b = frame.burst.pos - p; c += frame.burst.color * (.05 / (dot(b, b) + .4));
  return c;
}
@vertex fn vs_dust(@builtin(vertex_index) k: u32, @builtin(instance_index) i: u32) -> V {
  let h = rnd(f32(i)); let g = rnd(f32(i) + 500.); let t = view.life.x;
  let box_ = vec3f(17., 4.6, 10.);
  let sw = vec3f(sin(t * .31 + h.w * 40.), sin(t * .23 + g.x * 40.), sin(t * .27 + g.y * 40.)) * .22;
  let p = fract(h.xyz + vec3f(t * .006 * (g.x - .3), -t * .010 * (.3 + g.y), t * .004 * (g.z - .5))) * box_ - vec3f(8.5, 0., 6.6) + sw;
  let to = p - view.eye.xyz; let dist = length(to); let e = to / dist;
  let px = dist * view.size.w * 2. / abs(view.proj.y); let own = .0011 + .0032 * g.w * g.w * g.w; let w = max(own, px * .75);
  let lit = lightIn(p, e) * min(own * own / (w * w), 1.) * smoothstep(.8, 2., dist) * 13.;
  let c = vec2f(f32(k & 1u), f32(k >> 1u)) * 2. - 1.;
  let r = vec3f(view.view[0].x, view.view[1].x, view.view[2].x); let u = vec3f(view.view[0].y, view.view[1].y, view.view[2].y);
  var o = V(view.viewProj * vec4f(p + (r * c.x + u * c.y) * w * 1.5, 1.), c, lit);
  if (dot(lit, vec3f(1.)) < .002) { o.pos = vec4f(2., 2., 2., 1.); }
  return o;
}
// Water from the roof: a few fixed leaks, one drop at a time.
@vertex fn vs_drip(@builtin(vertex_index) k: u32, @builtin(instance_index) i: u32) -> V {
  let h = rnd(f32(i) * 7. + 31.); let every = 1.6 + 5. * h.w; let x = view.life.x / every + h.x; let n = rnd(floor(x) * 3.1 + f32(i) * 17.);
  let s = fract(x) * every; let y = 9. - 4.9 * s * s;
  let p = vec3f((h.y - .5) * 17., y, (h.z * 1.25 - 1.) * 9.) + vec3f(n.x - .5, 0., n.y - .5) * .05;
  let to = p - view.eye.xyz; let dist = length(to); let px = dist * view.size.w * 2. / abs(view.proj.y); let own = .0022; let w = max(own, px * .7);
  let c = vec2f(f32(k & 1u), f32(k >> 1u)) * 2. - 1.;
  let r = vec3f(view.view[0].x, view.view[1].x, view.view[2].x);
  let lit = lightIn(p, to / dist) * (own / w) * 9.;
  var o = V(view.viewProj * vec4f(p + r * c.x * w * 1.4 + vec3f(0., c.y * (.012 + 9.8 * s * .010), 0.), 1.), c, lit);
  if (y < 0. || dot(lit, vec3f(1.)) < .002) { o.pos = vec4f(2., 2., 2., 1.); }
  return o;
}
@fragment fn fs_dot(v: V) -> @location(0) vec4f { return vec4f(v.lit * exp(-dot(v.uv, v.uv) * 2.6), 0.); }
