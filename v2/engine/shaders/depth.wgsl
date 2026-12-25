//#include "_common.wgsl"
//#include "_material.wgsl"
// Shadow maps (vs_shadow, optional fs_mask) and the 1x prepass.
@vertex fn vs_shadow(v: DIn) -> @builtin(position) vec4f {
  let d = draws[v.id];
  return view.viewProj * vec4f(world(d, v.p, v.j, v.w), 1.);
}
struct MaskV { @builtin(position) p: vec4f, @location(0) uv: vec2f }
@vertex fn vs_shadow_mask(v: VIn) -> MaskV {
  let d = draws[v.id];
  return MaskV(view.viewProj * vec4f(world(d, v.p, v.j, v.w), 1.), d.uvMin + v.uv * d.uvScale);
}
@fragment fn fs_shadow_mask(v: MaskV) { if (textureSample(tBase, sMat, v.uv).a * mat.base.a < mat.cutoff) { discard; } }

struct PreV {
  @builtin(position) p: vec4f,
  @location(0) n: vec3f, @location(1) cur: vec3f, @location(2) prev: vec3f, @location(3) uv: vec2f,
  @location(4) @interpolate(flat) fighter: f32,
}
@vertex fn vs_pre(v: VIn) -> PreV {
  let d = draws[v.id];
  let l = localPos(d, v.p);
  let m = skin(d.bones, v.j, v.w);
  var w = xf(m, l);
  var o: PreV;
  var q = vec4f(w, 1.);
  if ((d.flags & F_LIFE) != 0u && v.j.w != 0u) { w += sway(v.j, w, view.life.x); }
  o.p = view.viewProj * vec4f(w, 1.);
  o.n = xf(m, vec4f(octDecode(v.nt.xy), 0.));
  o.cur = o.p.xyw;
  if ((d.flags & (F_SKINNED | F_LIFE)) != 0u) { q = vec4f(xf(skinPrev(d.bones, v.j, v.w), l), 1.); }
  if ((d.flags & F_LIFE) != 0u && v.j.w != 0u) { q = vec4f(q.xyz + sway(v.j, q.xyz, view.life.y), 1.); }
  o.prev = (view.prevViewProj * q).xyw;
  o.uv = d.uvMin + v.uv * d.uvScale;
  o.fighter = f32(d.fighter + 1) / 3.;
  return o;
}
struct PreOut { @location(0) n: vec4f, @location(1) v: vec2f }
fn pre(v: PreV, front: bool) -> PreOut {
  let n = normalize(v.n) * select(-1., 1., front);
  let vel = (v.cur.xy / v.cur.z - v.prev.xy / v.prev.z) * vec2f(.5, -.5);   // uv per frame
  return PreOut(vec4f(octEncode(n) * .5 + .5, 0., v.fighter), vel);
}
@fragment fn fs_pre(v: PreV, @builtin(front_facing) f: bool) -> PreOut { return pre(v, f); }
@fragment fn fs_pre_mask(v: PreV, @builtin(front_facing) f: bool) -> PreOut {
  let a = textureSample(tBase, sMat, v.uv).a * mat.base.a;
  if (a < mat.cutoff) { discard; }
  return pre(v, f);
}
