// Half-resolution ground-truth AO, full-resolution soft shadows, then one
// depth-aware 4x4 resolve. The sample pattern repeats every 4x4 pixels, so the
// resolve averages all 16 rotations and leaves no noise without any history.
//#include "_common.wgsl"
//#include "_light.wgsl"
//#include "_lamps.wgsl"
//#include "_sole.wgsl"
@group(1) @binding(0) var tZ: texture_depth_2d;
@group(1) @binding(1) var tN: texture_2d<f32>;
@group(1) @binding(2) var tAo: texture_2d<f32>;
@group(1) @binding(3) var tRaw: texture_2d<f32>;
@group(1) @binding(4) var sPoint: sampler;
@group(1) @binding(5) var tSign: texture_depth_2d_array;   // both fighters seen from the two sign lights
override STEPS = 4;
override BLOCKERS = 8;
override TAPS = 10;
override SIGNS = true;
override LAMPS = false;        // r, a: shadows in the light of the two robots' lamps, g: in the light of a blow

@vertex fn vs_full(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f {
  return vec4f(f32(i & 1u) * 4. - 1., f32(i >> 1u) * 4. - 1., 0., 1.);
}
fn lin(z: f32) -> f32 { return view.proj.z / max(z, 1e-6); }
fn viewPos(uv: vec2f, z: f32) -> vec3f {   // camera space, +z away from the eye
  let l = lin(z);
  return vec3f((uv.x * 2. - 1.) / view.proj.x * l, (1. - uv.y * 2.) / view.proj.y * l, l);
}
fn worldPos(uv: vec2f, z: f32) -> vec3f {
  let h = view.invViewProj * vec4f(uv.x * 2. - 1., 1. - uv.y * 2., z, 1.);
  return h.xyz / h.w;
}
fn dither4(p: vec2u) -> f32 {              // 4x4 Bayer, 0..1
  var m = array(0u, 8u, 2u, 10u, 12u, 4u, 14u, 6u, 3u, 11u, 1u, 9u, 15u, 7u, 13u, 5u);
  return (f32(m[(p.y & 3u) * 4u + (p.x & 3u)]) + .5) / 16.;
}
fn normalAt(i: vec2i) -> vec4f { let q = textureLoad(tN, i, 0); return vec4f(octDecode(q.xy * 2. - 1.), q.a); }

// A robot takes away the light of everything behind it: soft shade from spheres along its body, strongest on the
// side away from where most of the baked light comes from. Screen-space AO cannot see that far.
fn bodyShade(P: vec3f, N: vec3f) -> f32 {
  let s = probeAt(P + N * .1);
  let v = s.r.yzw * .2126 + s.g.yzw * .7152 + s.b.yzw * .0722;
  let l0 = s.r.x * .2126 + s.g.x * .7152 + s.b.x * .0722;
  let D = normalize(v + N * (.15 * l0 + 1e-4)); let lead = clamp(length(v) / max(l0, 1e-4), .25, .8);
  var open = 1.;
  for (var f = 0; f < 2; f++) {
    let n = i32(fighters[f].count.y);
    if (n == 0) { continue; }
    let mid = fighters[f].body[0].xyz - P;
    if (dot(mid, mid) > 16.) { continue; }
    for (var i = 0; i < n; i++) {
      let b = fighters[f].body[i]; let d = b.xyz - P; let d2 = max(dot(d, d), b.w * b.w * 1.02); let l = d * inverseSqrt(d2);
      let sa = b.w * b.w / d2;                                    // sine squared of the half angle it covers
      let up = clamp(dot(N, l) + .12, 0., 1.);
      let cone = clamp((dot(D, l) - .55 + .5 * sqrt(sa)) / .45, 0., 1.);
      open *= 1. - min(sa * (up * .85 + cone * 2.4 * lead), .92);
    }
  }
  return open;
}

@fragment fn fs_ao(@builtin(position) p: vec4f) -> @location(0) vec4f {
  let i = vec2i(p.xy) * 2;
  let z = textureLoad(tZ, i, 0);
  if (z <= 0.) { return vec4f(1.); }
  let uv = (vec2f(i) + .5) * view.size.zw;
  let P = viewPos(uv, z);
  if (P.z > 26.) { return vec4f(1.); }
  let N0 = (view.view * vec4f(normalAt(i).xyz, 0.)).xyz;
  let N = vec3f(N0.xy, -N0.z);             // camera space with +z forward
  let V = -normalize(P);
  let radius = .55;
  let rpx = min(radius * view.proj.y * .5 * view.size.y / P.z, 180.);
  let d = dither4(vec2u(p.xy));
  let d2 = dither4(vec2u(p.yx) + 1u);
  var vis = 0.;
  const SLICES = 2;
  for (var s = 0; s < SLICES; s++) {
    let phi = (f32(s) + d) * PI / f32(SLICES);
    let o = vec2f(cos(phi), sin(phi));
    let dir = vec3f(o, 0.);
    let ortho = dir - dot(dir, V) * V;
    let axis = normalize(cross(ortho, V));
    let proj = N - axis * dot(N, axis);
    let pl = length(proj);
    let cn = clamp(dot(proj, V) / max(pl, 1e-4), -1., 1.);
    let gamma = sign(dot(ortho, proj)) * acos(cn);
    var h: vec2f;
    for (var k = 0; k < 2; k++) {
      let sg = f32(k) * 2. - 1.;
      let low = cos(gamma + sg * PI * .5);
      var hc = low;
      for (var j = 0; j < STEPS; j++) {
        let t = (f32(j) + .15 + .85 * d2) / f32(STEPS);
        let q = uv + sg * o * vec2f(1., -1.) * (1.5 + rpx * t * t) * view.size.zw;
        if (any(q < vec2f(0.)) || any(q > vec2f(1.))) { continue; }
        let zq = textureLoad(tZ, vec2i(q * view.size.xy), 0);
        let D = viewPos(q, zq) - P;
        let l = length(D);
        // Falloff keeps thin limbs from shading the wall far behind them.
        let w = clamp(1.35 - 1.35 * l / radius, 0., 1.);
        hc = max(hc, mix(low, dot(D, V) / max(l, 1e-4), w));
      }
      h[k] = sg * acos(clamp(hc, -1., 1.));
    }
    let a0 = gamma + clamp(h.x - gamma, -PI * .5, PI * .5);
    let a1 = gamma + clamp(h.y - gamma, -PI * .5, PI * .5);
    vis += pl * .25 * ((cn + 2. * a0 * sin(gamma) - cos(2. * a0 - gamma)) + (cn + 2. * a1 * sin(gamma) - cos(2. * a1 - gamma)));
  }
  var ao = clamp(vis / f32(SLICES), 0., 1.);
  let nn = normalAt(i);
  if (nn.a < .16) { ao *= bodyShade(worldPos(uv, z), nn.xyz); }
  return vec4f(mix(ao, 1., smoothstep(16., 26., P.z)), 0., 0., 1.);
}

// One light layer: percentage-closer soft shadow with a 4x4 rotated spiral.
fn pcss(map: texture_depth_2d_array, m: mat4x4f, info: vec4f, P: vec3f, N: vec3f, layer: i32, rot: f32, light: vec3f) -> f32 {
  let L = light - P;
  let dl = length(L);
  let nl = dot(N, L / dl);
  if (nl < -.15) { return 1.; }            // LTC already gives no light here
  let size = f32(textureDimensions(map).x);
  let texel = 2. * info.z * dl / size;
  let s = shadowIn(m, P + N * (texel * 2.2 + .0025) + L / dl * .002);
  if (!s.inside) { return 1.; }
  let near = info.x; let far = info.y;
  let search = info.w * .5 / (s.lin * info.z) * clamp((s.lin - near) / near, 0., 1.);
  var sum = 0.; var hits = 0.;
  for (var i = 0; i < BLOCKERS; i++) {
    let r = sqrt((f32(i) + .5) / f32(BLOCKERS));
    let a = f32(i) * 2.399963 + rot;
    let q = s.uv + vec2f(cos(a), sin(a)) * r * min(search, .045);
    let z = textureLoad(map, vec2i(q * size), layer, 0);
    if (z < s.z - .00002) { sum += near * far / (far - z * (far - near)); hits += 1.; }
  }
  if (hits < .5) { return 1.; }
  let zb = sum / hits;
  let pen = clamp(info.w * (s.lin - zb) / zb / (2. * info.z * s.lin), .0009, .042);
  var vis = 0.;
  for (var i = 0; i < TAPS; i++) {
    let r = sqrt((f32(i) + .5) / f32(TAPS));
    let a = f32(i) * 2.399963 + rot * 1.7;
    vis += textureSampleCompareLevel(map, sCmp, s.uv + vec2f(cos(a), sin(a)) * r * pen, layer, s.z - pen * .004 * r);
  }
  return vis / f32(TAPS);
}

@fragment fn fs_shadow(@builtin(position) p: vec4f) -> @location(0) vec4f {
  let i = vec2i(p.xy);
  let z = textureLoad(tZ, i, 0);
  if (z <= 0.) { return vec4f(1.); }
  let uv = p.xy * view.size.zw;
  let P = worldPos(uv, z);
  let nn = normalAt(i);
  let N = nn.xyz;
  let fighter = nn.a > .16;
  let rot = dither4(vec2u(p.xy)) * 6.2831853;
  if (LAMPS) {
    var o = vec4f(1.);
    for (var k = 0; k < 2; k++) {
      let r = lampRay(k, P);
      if (frame.lamps[k].color.r + frame.lamps[k].color.b < .01 || -dot(r.xyz, frame.lamps[k].dir) < frame.lamps[k].cosOut || r.w > frame.lamps[k].reach) { continue; }
      o[k * 2] = pcss(tShadow, frame.shadow[k], frame.shadowInfo[k], P, N, k, rot, frame.lamps[k].pos);
    }
    if (!fighter && frame.shadowInfo[2].w > 0.) { o.y = pcss(tShadow, frame.shadow[2], frame.shadowInfo[2], P, N, 2, rot, frame.burst.pos); }
    return vec4f(o.xyz, 1.);
  }
  var key = min(pcss(tShadow, frame.shadow[0], frame.shadowInfo[0], P, N, 0, rot, frame.key.pos), pcss(tShadow, frame.shadow[1], frame.shadowInfo[1], P, N, 1, rot, frame.key.pos));
  if (!fighter && frame.looseInfo.w > 0. && key > .01) { key = min(key, pcss(tSign, frame.looseShadow, frame.looseInfo, P, N, 2, rot, frame.key.pos)); }
  // Second channel: rim on fighters, first sign light on scenery. Third: second sign light on scenery.
  var rim = 1.; var sign = 1.;
  if (fighter) { if (frame.flags.y > 0.) { rim = pcss(tShadow, frame.shadow[2], frame.shadowInfo[2], P, N, 2, rot, frame.rim.pos); } }
  else if (SIGNS) {
    if (frame.signInfo[0].w > 0.) { rim = pcss(tSign, frame.sign[0], frame.signInfo[0], P, N, 0, rot, frame.signPos[0].xyz); }
    if (frame.signInfo[1].w > 0.) { sign = pcss(tSign, frame.sign[1], frame.signInfo[1], P, N, 1, rot, frame.signPos[1].xyz); }
  }
  // Contact shadow: a short march through the depth buffer towards the key.
  // Scenery away from the fighters has this in its baked key mask already.
  if (key > .01 && (fighter || shadowPos(P, 0).inside || shadowPos(P, 1).inside || (frame.looseInfo.w > 0. && shadowIn(frame.looseShadow, P).inside))) {
    let L = normalize(frame.key.pos - P);
    let len = .11;
    let jitter = dither4(vec2u(p.yx) + 2u);
    var occ = 0.;
    let c0 = view.viewProj * vec4f(P + N * .004, 1.);
    let c1 = view.viewProj * vec4f(L * len, 0.);
    for (var k = 0; k < 7; k++) {
      let t = (f32(k) + .3 + .7 * jitter) / 7.;
      let c = c0 + c1 * t;
      let q = c.xy / c.w * vec2f(.5, -.5) + .5;
      if (any(q < vec2f(0.)) || any(q > vec2f(1.))) { break; }
      let dz = c.w - lin(textureLoad(tZ, vec2i(q * view.size.xy), 0));
      if (dz > .006 && dz < .07) { occ = 1. - t * .6; break; }
    }
    key *= 1. - occ * .85;
  }
  return vec4f(key, rim, sign, 1.);
}

@fragment fn fs_resolve(@builtin(position) p: vec4f) -> @location(0) vec4f {
  let i = vec2i(p.xy);
  let z = textureLoad(tZ, i, 0);
  if (z <= 0.) { return vec4f(1.); }
  let l = lin(z);
  let hi = vec2i(view.size.xy) - 1;
  // Plane distance: accept neighbours on the same surface at grazing angles.
  // A pixel's view ray is linear in x and y, so its height over the plane is
  // depth * (g.x * x + g.y * y + g.z) minus the same value here.
  let Nw = (view.view * vec4f(normalAt(i).xyz, 0.)).xyz;
  let g2 = vec2f(2., -2.) * view.size.zw / view.proj.xy * Nw.xy;
  let g1 = dot((p.xy * view.size.zw * vec2f(2., -2.) + vec2f(-1., 1.)) / view.proj.xy, Nw.xy) - Nw.z;
  let here = l * g1;
  let sharp = 1. / (1. + l * .1);
  let reach = .12 + l * .02;
  var s = vec3f(0.); var w = 0.;
  for (var y = -2; y < 2; y += 2) { for (var x = -2; x < 2; x += 2) {       // 4x4 texels in four gathers
    let o = vec2i(x, y);
    let c = (vec2f(clamp(i + o, vec2i(0), hi - 1)) + 1.) * view.size.zw;
    let d = vec2f(clamp(i + o, vec2i(0), hi - 1) - i);
    let lz = view.proj.z / max(textureGather(tZ, sPoint, c), vec4f(1e-6));
    let ox = d.x + vec4f(0., 1., 1., 0.); let oy = d.y + vec4f(1., 1., 0., 0.);        // gather order
    let e = lz * (g1 + ox * g2.x + oy * g2.y) - here;
    // A bevel narrower than a pixel has no neighbour in its own plane: it borrows a little from what lies right beside it.
    // Without that it keeps the raw 4x4 pattern, which shows up as a dotted outline.
    let k = exp(-abs(e) * 220. * sharp) * step(abs(lz - l), vec4f(reach)) + .07 * step(abs(lz - l), vec4f(.03 + l * .004)) + 1e-5;
    s += vec3f(dot(textureGather(0, tRaw, sPoint, c), k), dot(textureGather(1, tRaw, sPoint, c), k), dot(textureGather(2, tRaw, sPoint, c), k));
    w += dot(k, vec4f(1.));
  } }
  s /= w;
  let hq = vec2i(textureDimensions(tAo)) - 1;
  let b = i / 2;
  var ao = 0.; var aw = 0.;
  for (var y = -2; y < 2; y++) { for (var x = -2; x < 2; x++) {
    let q = clamp(b + vec2i(x, y) + (i & vec2i(1)), vec2i(0), hq);
    let c = min(q * 2, hi);
    let d = vec2f(c - i);
    let e = lin(textureLoad(tZ, c, 0)) * (g1 + dot(d, g2)) - here;
    let k = exp(-abs(e) * 120. * sharp) + .05 * step(abs(lin(textureLoad(tZ, c, 0)) - l), .03 + l * .004) + 1e-5;
    ao += textureLoad(tAo, q, 0).r * k; aw += k;
  } }
  var a = ao / aw; let nf = normalAt(i);
  if (nf.a < .16 && nf.y > .8) {
    let P = worldPos(p.xy * view.size.zw, z);
    if (abs(P.y - frame.floorY) < .03) { let k = soleShade(P); s *= k.x; a *= k.y; }
  }
  return vec4f(s.xy, a, s.z);
}
