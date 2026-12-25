// Sway 8, sparks: every card is a point that flies along its normal, falls, dies and starts again. seed: byte 2; uv1: speed / 24, life / 4.
// Returns place and brightness; the card lies along the flight and never gets thinner than a pixel.
fn hash1(x: f32) -> f32 { return fract(sin(x * 12.9898) * 43758.547); }
fn forgeSpark(p0: vec3f, n: vec3f, corner: vec2f, uv1: vec2f, seed: f32, t: f32) -> vec4f {
  let life = max(uv1.y * 4., .1) * (.55 + .9 * hash1(seed + .37)); let x = t / life + hash1(seed * 1.7 + 3.1); let turn = floor(x); let a = (x - turn) * life; let s = seed + (turn % 97.) * 7.13;
  let v0 = (n + (vec3f(hash1(s), hash1(s + 1.3), hash1(s + 2.9)) - .5) * .75) * uv1.x * 24. * (.45 + .75 * hash1(s + 5.1));
  let drag = exp(-a * .9); let vel = v0 * drag + vec3f(0., -8.2, 0.) * a; var p = p0 + v0 * (1. - drag) / .9 + vec3f(0., -4.1, 0.) * a * a;
  let e = view.eye.xyz - p; let d = length(e); let side = normalize(cross(vel, e) + vec3f(1e-5, 0., 0.)); let w = max(.011, d * .00075) * (.6 + .8 * hash1(s + 8.)); let len = max(w, min(length(vel) * .035, .5));
  p += side * (corner.x - .5) * w * 2. + normalize(vel + vec3f(0., 1e-5, 0.)) * (corner.y - .5) * len;
  return vec4f(p, (1. - a / life) * smoothstep(0., .04, a) * (.5 + .9 * hash1(s + 11.)));
}
// Sway 10: a grain of dust where there is no air. A clean parabola in the gravity of the Moon, no drag, no billowing.
fn moonGrain(p0: vec3f, n: vec3f, corner: vec2f, uv1: vec2f, seed: f32, t: f32) -> vec4f {
  let life = max(uv1.y * 8., .1) * (.6 + .8 * hash1(seed + .37)); let x = t / life + hash1(seed * 1.7 + 3.1); let turn = floor(x); let a = (x - turn) * life; let s = seed + (turn % 97.) * 7.13;
  let v0 = (n + (vec3f(hash1(s), hash1(s + 1.3), hash1(s + 2.9)) - .5) * .30) * uv1.x * 12. * (.5 + .7 * hash1(s + 5.1));
  let vel = v0 + vec3f(0., -1.62, 0.) * a; var p = p0 + v0 * a + vec3f(0., -.81, 0.) * a * a;
  let e = view.eye.xyz - p; let d = length(e); let side = normalize(cross(vel, e) + vec3f(1e-5, 0., 0.)); let w = max(.006, d * .00032) * (.5 + 1.0 * hash1(s + 8.)); let len = max(w, min(length(vel) * .018, .12));
  p += side * (corner.x - .5) * w * 2. + normalize(vel + vec3f(0., 1e-5, 0.)) * (corner.y - .5) * len * 2.;
  return vec4f(p, smoothstep(0., .06, a / life) * smoothstep(1., .8, a / life) * (.4 + .6 * hash1(s + 11.)));
}
