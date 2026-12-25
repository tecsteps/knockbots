//#include "_common.wgsl"
//#include "_light.wgsl"
// Dust motes: position from the clock, lit by the probe volume and the key light.
struct P { pos: vec4f, look: vec4f }
@group(1) @binding(0) var<storage, read_write> outP: array<P>;
@compute @workgroup_size(64) fn cs(@builtin(global_invocation_id) g: vec3u) {
  let i = f32(g.x);
  let h = fract(sin(vec3f(i * 12.9898, i * 78.233, i * 37.719)) * 43758.5453);
  let t = view.eye.w;
  outP[g.x] = P(vec4f((h.x - .5) * 7. + sin(t * .2 + i) * .3, fract(h.y + t * .01) * 3., (h.z - .5) * 5., .006 + .010 * h.x), vec4f(1., 1., 1., .35));
}
@group(1) @binding(0) var<storage, read> inP: array<P>;
struct V { @builtin(position) pos: vec4f, @location(0) uv: vec2f, @location(1) p: vec3f, @location(2) c: vec4f }
@vertex fn vs(@builtin(vertex_index) k: u32, @builtin(instance_index) i: u32) -> V {
  let q = inP[i];
  let c = vec2f(f32(k & 1u), f32(k >> 1u)) * 2. - 1.;
  let r = transpose(mat3x3f(view.view[0].xyz, view.view[1].xyz, view.view[2].xyz));      // camera right and up in the world
  let w = q.pos.xyz + (r[0] * c.x + r[1] * c.y) * q.pos.w;
  return V(view.viewProj * vec4f(w, 1.), c, w, q.look);
}
@group(2) @binding(13) var tDepth: texture_depth_2d;
@fragment fn fs(v: V) -> @location(0) vec4f {
  let scene = view.proj.z / max(textureLoad(tDepth, vec2i(v.pos.xy), 0), 1e-6);          // metres
  let soft = clamp((scene - view.proj.z / v.pos.z) * 8., 0., 1.);
  let a = smoothstep(1., .2, length(v.uv)) * v.c.a * soft;
  let s = probeAt(v.p);
  let light = vec3f(s.r.x, s.g.x, s.b.x) + frame.key.color * .012 * shadowCheap(v.p, 0) * shadowCheap(v.p, 1);
  return vec4f(v.c.rgb * light * a, a);
}
