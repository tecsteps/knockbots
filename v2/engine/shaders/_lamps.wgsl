// Lights the robots carry (src/render/robotlamps.h). Needs _light.wgsl.
// Radiant intensity of lamp k that reaches p, over the softened square of the distance; no shadow.
fn lampRay(k: i32, p: vec3f) -> vec4f {   // xyz: unit vector to the lamp, w: distance
  let d = frame.lamps[k].pos - p; let l = max(length(d), 1e-3);
  return vec4f(d / l, l);
}
fn lampCone(k: i32, r: vec4f) -> f32 {
  let q = frame.lamps[k];
  let c = -dot(r.xyz, q.dir);
  let x = clamp((c - q.cosOut) / (q.cosIn - q.cosOut), 0., 1.);
  let e = smoothstep(0., .22, x);                                    // the edge of the reflector
  return e * (.20 + .55 * x * x + .25 * smoothstep(.75, 1., x)) + q.spill * smoothstep(-.1, .9, c);
}
fn lampBeam(k: i32, r: vec4f) -> f32 {   // what the air shows of it: the core, with an edge one can see
  let q = frame.lamps[k]; let x = clamp((-dot(r.xyz, q.dir) - q.cosOut) / (q.cosIn - q.cosOut), 0., 1.);
  return smoothstep(.10, .42, x) * (.35 + .65 * x);
}
fn lampFall(k: i32, l: f32) -> f32 {
  let q = frame.lamps[k]; let w = clamp(1. - l * l / (q.reach * q.reach), 0., 1.);
  return 9. * w * w / ((l + q.back) * (l + q.back));                 // 9: the table gives the light three metres behind the virtual source
}
fn lampAt(k: i32, r: vec4f) -> vec3f { return frame.lamps[k].color * (lampCone(k, r) * lampFall(k, r.w)); }
