// The shade right under a sole: hard where it stands, wide and faint while it is lifted. x: for lamps, y: for the light from all around.
fn soleShade(p: vec3f) -> vec2f {
  var o = vec2f(1.);
  for (var f = 0; f < 2; f++) {
    for (var i = 0; i < 2; i++) {
      let s = fighters[f].soles[i * 2]; let k = fighters[f].soles[i * 2 + 1];
      if (k.y <= 0. || k.x > .6) { continue; }
      let e = s.zw - s.xy; let q = p.xz - s.xy; let d = length(q - e * clamp(dot(q, e) / max(dot(e, e), 1e-5), 0., 1.)) - k.y;
      if (d > .6) { continue; }
      let near = (1. - smoothstep(-.035, .022 + k.x * .45, d)) * exp(-k.x * 9.); let wide = exp(-max(d, 0.) / (.05 + k.x * .5)) * exp(-k.x * 4.);
      o *= vec2f(1. - .48 * near, (1. - .58 * near) * (1. - .26 * wide));
    }
  }
  // And under parts lying around, as wide as they are and the darker the closer they come.
  for (var i = 0; i < i32(frame.looseCount.x); i++) {
    let b = frame.loose[i]; let q = p.xz - b.xz; let r = b.w; let h = max(b.y - p.y - r, 0.); let d2 = dot(q, q); let R = r * 1.15 + h * .8; if (d2 > R * R * 4. || h > .7) { continue; }
    let k = exp(-d2 / (R * R)) * exp(-h * 6.); o *= vec2f(1. - .30 * k, 1. - .58 * k);
  }
  return o;
}
