// Picture wall and light tubes of a show arena (material extra kb_led: 1 wall, 2 tubes). All pictures come from the beat.
// frame.show: 0 beat, section, energy, kick | 1 picture, level, soft, place in the section | 2, 3 colours | 4 last blow: x, y, age, power | 5 tube pattern, level, strobe, seconds | 6 colour of the lamps on the pillars (6 bits a channel, square root coded), key light on the floor (0 = no show), middle and half width of the pool of light | 7 light from the wall behind, height of the laser line on the armour (2.w slope, 3.w level)
// 8 to 39: sixteen lights on the floor, two entries each: place x z, radius, stretch | colour, direction. The first eight are pools of beams, the others dots of lasers | 40 wash that never goes out: colour, level on the wall
fn stageFloor(p: vec3f) -> vec3f {
  var c = vec3f(0.);
  for (var i = 8; i < 40; i += 2) {
    let a = frame.show[i]; if (a.z <= 0.) { continue; } let b = frame.show[i + 1]; let q0 = p.xz - a.xy; if (dot(q0, q0) > 9.) { continue; }
    let e = vec2f(cos(b.w), sin(b.w)); let q = vec2f(dot(q0, e) / a.w, dot(q0, vec2f(-e.y, e.x))) / a.z; let r = dot(q, q);
    c += b.rgb * (exp(-r * r * .9) * .75 + exp(-sqrt(r) * 1.6) * .25);
  }
  return c;
}
// The steady light of a show arena is a pool around the two fighters; the hall behind them belongs to the show.
fn stagePool(p: vec3f) -> f32 { let s = frame.show[6]; let q = vec2f((abs(p.x - s.z) - s.w) * .8, p.z - .3); let r = length(vec2f(max(q.x, 0.), q.y)); return (1. - smoothstep(.2, 3.9, r)) * smoothstep(-4.4, -3., p.z) * s.y; }
fn s_soft() -> f32 { return frame.show[1].z; }
// 1 where the camera sees a place right behind the two fighters: the hall steps back there, so that nobody drowns in the crowd.
fn calmBehind(p: vec3f) -> f32 { let e = view.eye.xyz; if (e.z < 1.) { return 0.; } let s = frame.show[6]; let h = e + (p - e) * (e.z / (e.z - p.z)); return smoothstep(2.2, .2, abs(h.x - s.z) - s.w) * smoothstep(3.4, 1.8, h.y); }
// Behind the crowd stands a wall of light: everybody in front of it is a dark shape with a bright edge. Its colour fades and pales on the way to the camera.
// The other colour of the part comes from a lamp on each side wall: it cuts the crowd out of the wall and draws pools on concrete and loudspeakers.
fn stageBack(p: vec3f, n: vec3f, nv: f32) -> vec3f {
  if (p.z > -3.4) { return vec3f(0.); }
  let s = frame.show; let l = normalize(vec3f(p.x * .4, 5.5, -20.) - p); let q = p - vec3f(clamp(p.x, -7., 7.), 4., -21.); let fall = 1. / (1. + .014 * dot(q, q));
  let wash = mix(vec3f(dot(s[40].rgb, vec3f(.3, .5, .2))), s[40].rgb, .55 + .45 * fall) * (.10 + .90 * fall);
  let c = i32(s[6].x); let e = vec3f(vec3i(c >> 12u, c >> 6u, c) & vec3i(63)) / 63.; var side = 0.;
  for (var k = -1.; k < 2.; k += 2.) { let d = vec3f(k * 15.5, 6.2, -8.5 - 1.5 * k) - p; let d2 = dot(d, d); let c1 = max(dot(n, d) * inverseSqrt(d2), 0.); side += c1 * c1 * (.75 + .25 * k * s[2].w * 4.5) / (1. + .020 * d2); }
  return (s[7].rgb * (max(dot(n, l) + .15, 0.) * pow(1. - nv, 1.6)) + e * e * (side * STAGE_SIDE * mix(.22, 1., smoothstep(-18., -11., p.z))) + wash * (max(n.y, 0.) * .26 + max(dot(n, l), 0.) * .7 + pow(1. - nv, 3.) * .25)) * smoothstep(-3.4, -4.4, p.z) * (1. - .55 * calmBehind(p));
}
const STAGE_SIDE = 5.2;
// A laser fan from the pillars wanders up and down over the armour.
fn stageLine(p: vec3f, n: vec3f) -> vec3f { let s = frame.show; let d = p.y - s[7].w - p.x * s[2].w; let side = max(dot(n, normalize(vec3f(sign(p.x - s[6].z) * 12., 1.5, -2.5))), 0.); return s[3].rgb * (s[3].w * smoothstep(0., .25, side) * (exp(-d * d / .00009) * 5. + exp(-abs(d) * 26.) * .18)); }
fn ledHash(p: vec2f) -> f32 { let q = fract(p * vec2f(.1031, .1030)); let r = q + dot(q, q.yx + 33.33); return fract((r.x + r.y) * r.x); }
fn ledLine(x: f32, w: f32) -> f32 { return smoothstep(w, w * .5, abs(x)); }
fn ledPicture(kind: i32, uv: vec2f, b: f32) -> vec2f {       // how much of the first and the second colour
  let p = (uv - .5) * vec2f(12., -6.85);                     // metres on the wall, y up
  let beat = floor(b); let f = fract(b); let k = frame.show[0].w;
  switch (kind) {
    case 1: {                                                // thin bars that step aside with the beat
      let c = floor(uv.x * 40.); let t = beat + f32(i32(c) % 3); let on = step(.80, ledHash(vec2f(c, floor(t * .5))));
      let y = fract(uv.y * .5 + ledHash(vec2f(c, 3.)) + b * .125); return vec2f(on * smoothstep(.0, .5, y) * step(y, .98) * (.35 + .65 * exp(-f * 3.)), 0.); }
    case 2: {                                                // rings run out from the middle
      let r = length(p); let x = fract(r * .55 - b * .5); let g = fract(r * .55 - b * .5 + .5);
      return vec2f(smoothstep(.90, .97, x) * smoothstep(7., 1., r), smoothstep(.95, .99, g) * smoothstep(8., 2., r) * .8); }
    case 3: {                                                // a field of dots breathes in waves
      let q = p * 1.6; let c = floor(q); let d = length(q - c - .5); let w = .5 + .5 * sin(c.x * .55 + c.y * .8 - b * PI) * cos(c.x * .23 - b * PI * .25);
      let s = .06 + .36 * w * w; return vec2f(smoothstep(s, s - .10, d), smoothstep(s + .10, s, d) * smoothstep(.5, 1., w) * .5); }
    case 4: {                                                // columns of blocks
      let c = floor(uv.x * 32.); let h = mix(ledHash(vec2f(c, floor(b * 2.))), mix(ledHash(vec2f(c, floor(b * .5))), ledHash(vec2f(c, floor(b * .5) + 1.)), fract(b * .5)), frame.show[1].z) * .65 + .25 * (.5 + .5 * sin(c * .5 + b)); let y = 1. - uv.y; let block = step(fract(uv.x * 32.), .72) * step(fract(y * 28.), .72);
      let top = floor(h * 28.) / 28.; return vec2f(block * step(y, top) * .28 + block * step(abs(y - top - .018), .018), block * step(y, top) * step(top - .15, y) * .7); }
    case 5: {                                                // an eclipse
      let r = length(p - vec2f(0., .3)); let a = atan2(p.y - .3, p.x); let n = .5 + .5 * sin(a * 7. + b * .20) * sin(a * 3. - b * .13); return vec2f(smoothstep(.10, .0, abs(r - 2.1)) + smoothstep(2.05, 2.15, r) * exp(-(r - 2.1) * (1.6 + 1.2 * n)) * .55, 0.); }
    case 6: {                                                // frames fly towards us, faster and faster
      let q = frame.show[1].w; let r = max(abs(p.x) / 1.75, abs(p.y)); let z = log2(max(r, .02)) * 1.6 - b * (.5 + step(.5, q) * .5 * (1. - frame.show[1].z)); let x = fract(z); return vec2f(smoothstep(.80, .95, x) * smoothstep(.05, .6, r), 0.); }
    case 7: { let y = sin(b * PI / 8.) * 2.6; return vec2f(exp(-abs(p.y - y) * 14.) + exp(-abs(p.y - y) * 2.) * .10, 0.); }      // one line
    case 8: {                                                // shutters close in: time runs out
      let q = 1. - fract(b / 16.); let gap = 5.6 * q + .15; let side = abs(p.x); let bar = step(fract(p.y * 2.2 + b * sign(p.x) * .5), .5);
      return vec2f(step(gap, side) * bar * .55, ledLine(side - gap, .10) + step(side, gap) * ledLine(p.y, .05) * .8); }
    case 9: {                                                // two fields of lines beat against each other
      let a = b * PI / 32.; let u = p.x * cos(a) + p.y * sin(a); let v = p.x * cos(a * -1.3) + p.y * sin(a * -1.3); let m = smoothstep(.55, .9, sin(u * 9.) * sin(v * 9.4 + b));
      return vec2f(m * .9, smoothstep(.75, 1., sin(length(p) * 6. - b * PI)) * .5); }
    default: { return vec2f(0.); }
  }
}
fn ledAt(uv0: vec2f, p: vec3f, kind: f32) -> vec3f {
  let s = frame.show; let b = s[0].x;
  if (kind > 2.5) { let run = fract(b - max(p.y, 0.) * .05); let near = step(-12., p.z); return mix(mix(s[3].rgb, vec3f(1.), .12), s[7].rgb / max(max(s[7].r, max(s[7].g, s[7].b)), .01), near * .8) * (mix(2.2, 1.2, s[1].z) + 5. * near) * ((.10 + 1.8 * exp(-run * 4.5) * mix(1., .22, s[1].z)) * clamp(s[0].z, 0., 1.) * mix(1., .5, s[1].z)); }      // rings around the loudspeakers: the kick climbs up the wall
  if (kind > 1.5) {                                          // tubes: runs of light on the pillars
    let v = uv0.y; let id = floor(p.z * .2) * 2. + sign(p.x); var x = 0.; var c = s[2].rgb;
    switch (i32(s[5].x)) {
      case 1: { x = smoothstep(.72, .95, fract(v + b * .25 + id * .13)); }
      case 2: { x = step(v, 1.) * step(1. - v, s[1].w) * .8; }
      case 3: { x = smoothstep(.55, .9, fract(v * 1.5 - b * .5 + id * .25)); c = mix(s[2].rgb, s[3].rgb, step(.5, fract(floor(b * .25) * .5 + id * .25))); }
      case 4: { x = .35 + .25 * sin(b * PI / 8. + id + v * 3.); }
      case 5: { x = step(fract(v * 6. - b), .5); }
      default: {}
    }
    return c * (x * 2.4 * s[5].y * step(.02, s[1].y + step(.5, s[5].x)) + s[5].z * 4.);
  }
  let grid = vec2f(240., 137.); let g = uv0 * grid; let c = (floor(g) + .5) / grid;
  var q = ledPicture(i32(s[1].x), c, b) * s[1].y;
  // a blow: a ring from the place where it landed
  let at = (c - .5) * vec2f(12., -6.85) + vec2f(0., 4.17); let r = distance(at, vec2f(s[4].x * 1.9, 2.2)); let w = s[4].z * 11.;
  q.x += s[4].w * exp(-abs(r - w) * 3.2) * exp(-s[4].z * 3.) * mix(1., .5, s[1].z);
  let fw = length(fwidth(g)); let d = abs(fract(g) - .5); let dot_ = mix(smoothstep(.46, .26, max(d.x, d.y)) * 1.9, 1., clamp(fw * 1.6 - .25, 0., 1.));      // single diodes when close, an even field far away
  let run = b * PI / 32.; let wash = s[40].rgb * (s[40].w * (.55 + .45 * sin(uv0.x * 16. + run * 2. + 1.5 * sin(uv0.y * 3. - run))) * (.35 + 1.1 * exp(-3.2 * dot(uv0 - vec2f(.5, .72), uv0 - vec2f(.5, .72)) * 2.)));
  return (s[2].rgb * q.x + s[3].rgb * q.y + wash) * dot_ * (1.5 + .5 * s[0].w) + vec3f(.0035, .004, .005);
}
