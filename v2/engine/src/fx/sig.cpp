// See sig.h. Every function below may be filled by its own developer without touching the others.
// Nothing here blinks: what glows follows a level that needs at least half a second for its whole way (`follow`), sparks and vapour are small and stay where they are made.
#include "fx/sig.h"
#include <algorithm>
#include <cmath>
namespace kb::fx::sig {
namespace {
float hash(uint32_t a, uint32_t b = 0, uint32_t c = 0) { uint32_t h = a * 0x9E3779B1u ^ (b + 0x7F4A7C15u) * 0x85EBCA6Bu ^ (c + 0x165667B1u) * 0xC2B2AE35u; h ^= h >> 15; h *= 0x2C1B3C6Du; h ^= h >> 12; h *= 0x297A2D39u; h ^= h >> 15; return float(h >> 8) / 16777216.f; }
constexpr float kDrum = 1.290f;      // lower end of the winding drums on Volt's back, rest pose
constexpr vec3 kSteam{.88f, .90f, .92f}, kFrost{.80f, .88f, .95f};
enum Slot { Level, Second, Start, Health, Tip, Place = 10, Was = 13, Then = 14, Now = 15 };      // of Cue::memory. Tip: 6 floats
// A level on its way to `want`: `up` and `down` ticks for a whole step of 1.
float follow(const Cue& c, int slot, float want, float up, float down) { float& v = c.memory[slot]; const float n = float(c.passed); v = want > v ? std::min(want, v + n / up) : std::max(want, v - n / down); return v; }
bool came(const Cue& c, float frame) { return c.memory[Then] < frame && c.memory[Now] >= frame; }      // the move has reached this frame since the last picture
float part(const Cue& c) { return c.stands ? 0 : saturate(c.frame - c.me.frame); }                      // how much of the present tick has gone by
// The ticks since the last picture, oldest first: f(tick, its moment on the effect clock).
template <class F> void ticks(const Cue& c, F&& f) { for (int k = std::min(c.passed, 12) - 1; k >= 0; k--) f(uint32_t(c.now - k), c.clock - float(k) / 60); }
int fist(const Cue& c) { return c.g.wear[c.side].right >= 28 ? 0 : 1; }                                 // the hand of the signature: right, or left when the right arm is gone
const char* pick(int right, const char* l, const char* r) { return right ? r : l; }
vec3 flip(vec3 p, int right) { return right ? p : vec3(p.x, p.y, -p.z); }                               // a rest point of the right side for either side
void aim(Burst& b, vec3 dir, float cone, float v0, float v1, float drag, float grav) { b.dir = glm::normalize(dir + vec3(0, 1e-5f, 0)); b.cone = cone; b.v0 = v0; b.v1 = v1; b.drag = drag; b.grav = grav; }
void last(Burst& b, float a, float z, float window = 0) { b.life0 = a; b.life1 = z; b.window = window; }
void size(Burst& b, float a, float z, float grow = 1, float stretch = 1) { b.s0 = a; b.s1 = z; b.grow = grow; b.stretch = stretch; }
Burst& wire(const Cue& c, Kit& k, vec3 a, vec3 z, float half, vec3 color, float gain, float lit = 1, float turns = 0) { const vec3 near(0, 0, .5f * half + .012f); Burst& b = k.put(Filament, a + near); b.birth = c.clock - 1e-3f; b.ext = z + near; b.s0 = half; b.s1 = lit * 1.16f; b.param = turns; b.color = color; b.gain = gain * (.45f + .55f * c.flash); return b; }
Burst& glint(Kit& k, vec3 p, float t, int n, vec3 dir, float cone, float v0, float v1, float gain, vec3 tint) { Burst& b = k.add(Spark, p, t, n); aim(b, dir, cone, v0, v1, 3.2f, 13); last(b, .08f, .42f); size(b, .0014f, .0042f); b.color = tint; b.gain = gain; return b; }
Burst& ember(Kit& k, vec3 p, float t, int n, vec3 dir, float cone, float v0, float v1) { Burst& b = k.add(Ember, p, t, n); aim(b, dir, cone, v0, v1, 2.2f, 1.2f); last(b, .15f, .7f); size(b, .0018f, .0045f); b.gain = 12; return b; }

// Volt: the coil, c.s.charge 0 to 3, 3 = full. Windings in both forearm bays and the drums of the power pack, a third with every clean jab: dull copper, hot, white.
// Full, short arcs jump over the bay. The charge stays in the metal during the rush, leaves it with the blow and cools through red.
float coil(const Cue& c, Kit& k) {
  const bool rush = c.on && c.s.hold == 1; const float want = !rush ? c.s.charge : c.added ? c.frame < 9 ? 3.f : 0.f : c.me.used == 1 && c.g.freeze <= 0 && c.s.stage != 2 && c.frame > 22 ? 0.f : 3.f;
  const float v = follow(c, Level, want, 9, 12), full = smooth(v - 2); if (v < .01f) return v;
  const vec3 cold(1, .36f, .10f), white(.62f, .84f, 1), amber(1, .72f, .34f), color = v < 2 ? mix(cold, amber, smooth(v - 1)) : mix(amber, white, smooth(v - 2)); const float gain = (.55f + .50f * v) * std::min(1.f, v * 1.5f);
  for (int r = 0; r < 2; r++) {
    if ((r ? c.g.wear[c.side].right : c.g.wear[c.side].left) < 28) for (float x : {-.026f, .026f}) { const vec3 out(0, .006f, .010f); wire(c, k, k.on(c.side, pick(r, "forearm_L", "forearm_R"), flip(vec3(x - .004f, 1.236f, .636f) + out, r)), k.on(c.side, pick(r, "forearm_L", "forearm_R"), flip(vec3(x - .004f, 1.158f, .688f) + out, r)), .0095f, color, gain, v / 3, 9); }
    const float z = r ? .1235f : -.1235f; vec3 a = k.on(c.side, "spine_03", vec3(-.186f, kDrum, z)), b = k.on(c.side, "spine_03", vec3(-.186f, kDrum + .150f, z)); wire(c, k, a, b, .031f, color, gain * .62f, v / 3, 11);
  }
  const int h = fist(c); const vec3 bay = k.on(c.side, pick(h, "forearm_L", "forearm_R"), flip(vec3(0, 1.21f, .70f), h));
  k.lamp(bay + vec3(0, 0, .12f), .75f, color * (.012f * v + .045f * v * v));
  if (full > .5f) ticks(c, [&](uint32_t n, float t) {      // one thin arc now and then, a hand long
    if (hash(n / 3, uint32_t(c.side) + 11) > .30f || n % 3) return; const vec3 knuckle = k.at(c.side, pick(h, "hand_L", "hand_R")); k.bolt(bay + vec3(hash(n, 1) - .5f, hash(n, 2) - .5f, .3f) * .10f, mix(bay, knuckle, .75f) + vec3(hash(n, 3) - .5f, hash(n, 4) - .5f, .6f) * .14f, t, k.energy(c.side), .55f * c.flash); });
  return v;
}
// Volt: the uppercut after the rush and the pose after it (c.added). What was in the coil runs up the arm; then the windings cool and smoke.
void finale(const Cue& c, Kit& k) {
  const int r = fist(c); const char* arm = pick(r, "forearm_L", "forearm_R"); const vec3 elbow = k.at(c.side, arm), hand = k.at(c.side, pick(r, "hand_L", "hand_R"));
  if (c.frame < 16) ticks(c, [&](uint32_t n, float t) {
    if (n % 2) return; const vec3 off(hash(n, 21) - .5f, hash(n, 22) - .5f, .8f); k.bolt(elbow + off * .16f, hand + off * .13f, t, k.energy(c.side), .9f * c.flash);
    Burst& e = k.add(Electric, hand, t, 4); aim(e, vec3(0, -.8f, .3f), .6f, .5f, 2.4f, 2.4f, 6); last(e, .08f, .30f); size(e, .0014f, .0030f); e.color = k.energy(c.side); e.gain = 9; });
  if (c.frame > 20) ticks(c, [&](uint32_t n, float t) { if (n % 5 == 0) for (float z : {-.1235f, .1235f}) k.puff(k.on(c.side, "spine_03", vec3(-.186f, kDrum + .16f, z)), t, 1, kSteam * .8f, .13f, .045f, .8f, vec3(0, 1, 0), .8f); });
}
// Ronin: the light on the blade grows while the pose is held (c.stands, c.s.hold 0 to rules::kRoninHold): from the root to the tip, dull red to bright.
void blade(const Cue& c, Kit& k, float level) {
  if (level < .01f || c.g.wear[c.side].right >= 28) return; const vec3 a = k.on(c.side, "x_fang_blade_R", vec3(-.066f, 1.052f, .528f)), z = k.on(c.side, "x_fang_blade_R", vec3(-.128f, 1.407f, .327f));
  const vec3 hue = mix(vec3(1, .20f, .04f), vec3(1, .62f, .30f), smooth(level)); Burst& b = wire(c, k, a, z, .0055f + .003f * level, hue, .5f + 1.2f * level + 3.4f * level * level, .15f + .85f * level); b.grow = 1.5f;
  k.lamp(mix(a, z, .3f + .3f * level) + vec3(0, .05f, .16f), .8f + .9f * level, hue * (.08f + .75f * level * level));
  if (level > .45f) ticks(c, [&](uint32_t n, float t) { if (n % 4 == 0) ember(k, mix(a, z, hash(n, 31)), t, 1, vec3(0, 1, .1f), .5f, .1f, .4f); });
}
void bladeLight(const Cue& c, Kit& k) {
  const float held = c.s.hold > 0 ? std::min(1.f, c.s.hold / float(rules::kRoninHold)) : 0, start = float(rules::kMoves[17].startup);
  const float level = follow(c, Level, c.frame < start + 3 ? .16f * smooth((c.frame - 3) / 6) + .84f * held : 0.f, 15, 12); blade(c, k, level);
  if (held <= 0 || !c.stands || c.g.wear[c.side].right >= 28) return;
  // The cut that is not made yet: the light runs on past the point, longer with every tick he waits; the dust of the floor and the glow of the steel are drawn to it.
  const vec3 a = k.on(c.side, "x_fang_blade_R", vec3(-.066f, 1.052f, .528f)), z = k.on(c.side, "x_fang_blade_R", vec3(-.128f, 1.407f, .327f)), d = glm::normalize(z - a); const float grown = smooth(saturate(level * 1.25f - .25f));
  if (grown > .02f) { Burst& b = wire(c, k, z - d * .02f, z + d * (.62f * grown), .0040f + .0030f * grown, mix(vec3(1, .06f, .02f), vec3(1, .24f, .08f), grown), 2.2f * grown, .5f + .5f * grown); b.grow = 2; }
  ticks(c, [&](uint32_t n, float t) {
    for (int i = 0; i < 2; i++) if (hash(n, uint32_t(i) + 41) < .35f + .65f * held) { const float turn = 6.2832f * hash(n, uint32_t(i) + 43), far = .65f + .75f * hash(n, uint32_t(i) + 47); const vec3 in(-std::cos(turn), 0, -.55f * std::sin(turn));
      Burst& p = k.puff(vec3(c.me.x - in.x * far, .035f, .10f - in.z * far), t, 1, k.soil(), .14f + .10f * held, .06f, .55f, in + vec3(0, .06f, 0), .9f + 1.5f * held); p.drag = 1.2f; p.grow = 2.2f; }
    if (held > .3f && n % 2 == 0) { const vec3 off(hash(n, 51) - .5f, hash(n, 52) - .3f, hash(n, 53) * .4f); ember(k, mix(a, z, hash(n, 54)) + off * .5f, t, 1, -off, .15f, .5f, 1.0f); } });
}
// Ronin: a blow has glanced off the sword (c.s.stage == 2, c.s.hold below 0 while he waits). Steel runs along steel, from the root to the tip; nothing bursts.
void turnedAside(const Cue& c, Kit& k) {
  float& at = c.memory[Start]; const vec3 a = k.on(c.side, "x_fang_blade_R", vec3(-.066f, 1.052f, .528f)), z = k.on(c.side, "x_fang_blade_R", vec3(-.128f, 1.407f, .327f)); const bool armed = c.g.wear[c.side].right < 28;
  if (at <= 0) { at = c.clock; c.memory[Place] = c.g.ex; c.memory[Place + 1] = c.g.ey; const vec3 p(c.g.ex, c.g.ey, .22f);
    Burst& s = glint(k, p, c.clock - .012f, 46, vec3(c.me.face * .35f, 1, .12f), .16f, 4, 12, 20, vec3(1, .88f, .72f)); s.stretch = 1.6f; s.shape = Fan; last(s, .10f, .5f);      // up along the edge, past his shoulder
    Burst& w = glint(k, p, c.clock - .012f, 18, vec3(-c.me.face * .7f, -.5f, .3f), .35f, 1.5f, 5, 15, vec3(1, .88f, .72f)); last(w, .1f, .45f); }
  const float age = (c.clock - at) * 60; if (armed && age < 7) ticks(c, [&](uint32_t, float t) { glint(k, mix(a, z, saturate(age / 6)), t, 9, glm::normalize(z - a) + vec3(0, .3f, .2f), .25f, 1.5f, 5, 15, vec3(1, .85f, .66f)); });
  const float start = float(rules::kMoves[17].startup), wait = c.s.hold < 0 ? 1 + c.s.hold / float(rules::kRoninDelay) : 1; blade(c, k, follow(c, Level, c.frame < start + 3 ? .15f + .60f * smooth(wait) : 0.f, 15, 12));
}
// Halo: she turns over and dives (c.added). The wing tips press the air into two thin threads of vapour, the calves burn once more.
void encore(const Cue& c, Kit& k) {
  static const vec3 tip[2] = {{-1.012f, 1.394f, .489f}, {-.904f, 1.173f, .433f}}; const bool falls = c.me.y > .03f && c.frame > 5; vec3 p[2]; const bool fresh = c.memory[Start] <= 0;
  for (int r = 0; r < 2; r++) p[r] = k.on(c.side, pick(r, "x_feather_01_L", "x_feather_01_R"), flip(tip[0], r));
  if (falls && !fresh && c.passed > 0) for (int r = 0; r < 2; r++) { const vec3 q(c.memory[Tip + r * 3], c.memory[Tip + 1 + r * 3], c.memory[Tip + 2 + r * 3]); const float way = glm::length(p[r] - q); if (way < .015f || way > 1.2f) continue;
    Burst& b = k.add(Filament, q, c.clock, 1); b.ext = p[r]; b.cone = 1; b.s0 = .055f + .025f * float(r); b.s1 = 1; b.life1 = .26f; b.color = vec3(.86f, .93f, 1); b.gain = .34f * std::min(1.f, way * 5); b.seed = float(r) + 3; b.grav = 0; }
  if (c.passed > 0 || fresh) { for (int r = 0; r < 2; r++) c.memory[Tip + r * 3] = p[r].x, c.memory[Tip + 1 + r * 3] = p[r].y, c.memory[Tip + 2 + r * 3] = p[r].z; c.memory[Start] = 1; }
  const float push = follow(c, Level, falls && c.frame < 15 ? 1.f : 0.f, 15, 10); if (push < .02f) return;
  for (int r = 0; r < 2; r++) { const vec3 foot = k.at(c.side, pick(r, "foot_L", "foot_R")), knee = k.at(c.side, pick(r, "shin_L", "shin_R")); const vec3 d = glm::normalize(knee - foot) + vec3(-c.me.face * .3f, .2f, 0); Burst& x = k.put(Jet, mix(foot, knee, .45f)); x.dir = glm::normalize(d); x.s0 = .036f; x.s1 = .20f + .16f * push; x.color = vec3(.30f, .55f, 1); x.gain = 2.6f * push * (.45f + .55f * c.flash); }
  k.lamp(k.at(c.side, "hips") + vec3(0, .2f, .3f), 1.6f, vec3(.45f, .68f, 1) * .7f * push);
}
// Titan: both fists come down close up, no wave (distance up to rules::kFistReach); before that the one heavy step in. Crack, slabs and wave are in fx.cpp.
void fists(const Cue& c, Kit& k) {
  const auto& m = rules::kMoves[19]; const float hit = float(m.startup), face = c.me.face, gap = std::fabs(c.foe.x - c.me.x); if (c.memory[Then] < 0) c.memory[Place] = c.me.x;
  const vec3 l = k.at(c.side, "foot_L"), r = k.at(c.side, "foot_R"), front = (l.x - r.x) * face > 0 ? l : r;
  if (came(c, 13) && (c.me.x - c.memory[Place]) * face > .25f) { k.dust(vec3(front.x, 0, front.z), c.clock, .95f, .20f, vec3(face * .5f, 0, 0)); Burst& s = k.add(Slab, vec3(front.x + face * .12f, .03f, front.z), c.clock, 7); aim(s, vec3(face * .4f, 1, .2f), .7f, .8f, 2.4f, .35f, 9.8f); last(s, 5, 9); size(s, .012f, .035f); s.ext = vec3(.16f, 0, .10f); s.color = k.slab(); }      // tons on one foot
  if (came(c, hit) && gap <= rules::kFistReach && c.me.used == 1) {      // the blow goes through him into the floor (not through a guard): dust jumps up around both, the ring is short
    k.dust(vec3(c.foe.x, 0, 0), c.clock, 1.2f, .30f, vec3(0)); Burst& s = k.add(Slab, vec3(c.foe.x - face * .1f, .03f, .06f), c.clock, 12); aim(s, vec3(face * .15f, 1, .1f), .6f, 1.2f, 3.4f, .35f, 9.8f); last(s, 6, 10); size(s, .014f, .05f); s.ext = vec3(.32f, 0, .26f); s.color = k.slab();
    Burst& d = k.puff(vec3(c.foe.x, .06f, 0), c.clock, 14, k.soil(), .24f, .15f, .8f, vec3(0, .15f, 0), 3.4f); d.shape = FloorRing; d.ext.x = .34f; d.drag = 4.2f; d.grow = 3; }
}
// Viper: the way through under the other one (c.s.stage == 2). His hip plate grinds on (fx.cpp); here the two walls of dust he parts, the scratch behind him and the turn on the other side.
void through(const Cue& c, Kit& k) {
  const vec3 hip = k.at(c.side, "hips"); const float left = c.s.hold / float(rules::kThrough); float& at = c.memory[Start]; if (at == 0) at = 1, c.memory[Place] = c.me.x;
  const float way = c.me.x - c.memory[Place], dir = way >= 0 ? 1.f : -1.f; if (c.g.freeze > 0) return;
  if (left > 0 && std::fabs(way) > .05f) ticks(c, [&](uint32_t n, float t) {
    for (float z : {-1.f, 1.f}) { Burst& d = k.puff(vec3(hip.x - dir * .1f, .05f, z * .20f + .04f), t, 2, k.soil(), .20f, .10f, .75f, vec3(-dir * .5f, .32f, z * 1.1f), 1.9f); d.drag = 3.6f; d.grow = 3; d.ext = vec3(.10f, .01f, .03f); }
    if (n % 2 == 0) { Burst& g = k.add(Flake, vec3(hip.x, .03f, .10f), t, 3); aim(g, vec3(-dir, .5f, .2f), .5f, 1, 3.4f, .5f, 9.8f); last(g, 2, 4); size(g, .004f, .010f); g.color = k.slab(); } });
  if (c.memory[Second] == 0 && left <= 0) { c.memory[Second] = 1;      // he is through: one hand and the heel take the speed out
    Burst& s = k.add(Scuff, vec3((c.memory[Place] + c.me.x) * .5f, 0, .08f), c.clock, 1); s.dir = vec3(1, 0, 0); s.ext = vec3(std::fabs(way) * .5f + .2f, 0, .12f); s.gain = .7f; s.life1 = 30;
    const vec3 l = k.at(c.side, "foot_L"), r = k.at(c.side, "foot_R"), f = (l.x - r.x) * dir > 0 ? l : r; k.dust(vec3(f.x, 0, f.z), c.clock, .75f, .14f, vec3(dir * .9f, 0, 0)); glint(k, vec3(f.x, .03f, f.z + .04f), c.clock, 22, vec3(dir, .35f, .2f), .4f, 1.5f, 6, 18, vec3(1, .90f, .74f)); }
}
// Echo: she kicks off him, back (stage 3) or over his head (stage 2). A dent of air under both soles, what lay on his armour flies off. Then he sways: his optics lose the picture, a loose contact sparks in the neck.
void kickOff(const Cue& c, Kit& k) {
  float& at = c.memory[Start]; const vec3 sole = (k.at(c.side, "foot_L") + k.at(c.side, "foot_R")) * .5f, chest = k.at(1 - c.side, "spine_03"); const float to = c.s.stage == 3 ? -c.me.face : c.me.face; if (c.g.freeze > 0) return;
  if (at <= 0) { at = c.clock; const vec3 p = mix(sole, chest, .35f) + vec3(0, 0, .12f), axis = glm::normalize(vec3(-to * .6f, -.8f, .1f));
    Burst& h = k.add(HazeRing, p, c.clock, 1); h.dir = axis; h.s0 = .08f; h.s1 = .52f; h.life1 = .20f; h.gain = .30f; h.ext.x = .16f; h.stretch = 1; h.color = k.soil() * 1.4f;
    Burst& w = k.add(WarpRing, p, c.clock, 1); w.dir = axis; w.s0 = .05f; w.s1 = .60f; w.life1 = .22f; w.gain = 9; w.stretch = 1;
    Burst& d = k.puff(p, c.clock, 10, k.soil(), .20f, .08f, .45f, axis, 2.6f); d.shape = ScreenRing; d.drag = 5; d.cone = .12f; glint(k, p, c.clock, 16, axis, .6f, 1, 5, 14, vec3(1, .92f, .84f)); }
}
void dizzy(const Cue& c, Kit& k) {
  const bool sways = c.me.action() == Signature && c.s.stage == 2 && c.foe.action() == Hit && c.frame > float(rules::kMoves[21].startup) + 8; const float v = follow(c, Level, sways ? 1.f : 0.f, 15, 15); if (v < .02f || c.g.parts[1 - c.side].head >= 32) return;
  const vec3 head = k.at(1 - c.side, "head"), neck = k.at(1 - c.side, "neck"); k.look(1 - c.side).power = std::min(k.look(1 - c.side).power, 1 - .72f * v);      // dark, not blinking
  Burst& w = k.put(WarpHaze, head + vec3(0, -.10f, .10f)); w.birth = c.clock - 1e-3f; w.dir = vec3(0, 1, 0); w.s0 = .15f; w.s1 = .50f; w.gain = 3.2f * v;
  ticks(c, [&](uint32_t n, float t) {
    if (hash(n / 2, 51) < .30f && n % 2 == 0) { Burst& e = k.add(Electric, neck + vec3((hash(n, 52) - .5f) * .16f, .06f, .10f), t, 8); aim(e, vec3(hash(n, 53) - .5f, .5f, .5f), .8f, .4f, 1.9f, 2.6f, 7); last(e, .06f, .26f); size(e, .0016f, .0034f); e.color = vec3(.75f, .88f, 1); e.gain = 8; }
    if (n % 4 == 0) k.puff(neck + vec3(0, .08f, .12f), t, 1, kSteam * .42f, .24f, .06f, .8f, vec3((hash(n, 54) - .5f) * .8f, 1, 0), .6f); });
}
// Frost: the patch of ice, c.s.ice its middle, c.s.melt ticks left of rules::kIceTicks, rules::kIceHalf its half width. Lies on when he does something else.
// The plate is as wide as the zone of the rules. It runs out in a third of a second, lies, then water stands in it, and with the last tick only the film is left, which dries.
constexpr float kDeep = .52f, kMargin = .10f, kGrow = 10, kThaw = 38;
Burst& plate(Burst& b, float seed, float grown, float melted) { b.dir = vec3(1, 0, 0); b.ext = vec3(rules::kIceHalf + kMargin, 0, kDeep + kMargin); b.s0 = rules::kIceHalf; b.s1 = kDeep; b.param = grown; b.stretch = melted; b.seed = seed; return b; }
void icePatch(const Cue& c, Kit& k) {
  float &place = c.memory[Place], &lay = c.memory[Start]; const float seed = 3 + std::fabs(place) * 1.7f; const bool frozen = c.g.freeze > 0;
  if (c.s.melt <= 0) { if (lay > 0) { Burst& b = plate(k.add(IcePatch, vec3(place, 0, .05f), c.clock, 1), seed, 1, .96f); b.life1 = 1.1f; } lay = 0; return; }
  if (lay <= 0 || std::fabs(place - c.s.ice) > .01f) { lay = c.clock + 1e-3f; place = c.s.ice; return icePatch(c, k); }
  const float left = std::max(0.f, c.s.melt - (frozen ? 0 : part(c))), age = float(rules::kIceTicks) - left, grown = std::min(1.f, age / kGrow), melted = .96f * std::pow(saturate((kThaw - left) / kThaw), 2.1f), solid = 1 - smooth(melted * 1.25f); const vec3 mid(place, 0, .05f);
  plate(k.put(IcePatch, mid), seed, 1 - (1 - grown) * (1 - grown), melted).birth = c.clock - 1e-3f;
  for (int i = 0; i < 4; i++) {      // low crystals where the plate ends, so that the edge also shows from the side: left, right and behind, none where one steps
    const bool behind = i >= 2; const float s = i % 2 ? 1.f : -1.f; Burst& q = k.put(Spike, behind ? mid + vec3(s * .26f, 0, -kDeep + .05f) : mid + vec3(s * (rules::kIceHalf - .055f), 0, -.06f)); q.birth = c.clock - std::max(0.f, age - 4 - float(i)) / 60;
    q.dir = vec3(s, 0, 0); q.count = behind ? 7 : 8; q.ext = behind ? vec3(.24f, 0, .05f) : vec3(.035f, 0, .38f); q.s0 = .035f * solid; q.s1 = (behind ? .15f : .10f) * solid; q.color = vec3(.80f, .91f, 1); q.grav = 0; q.v0 = q.v1 = 0; q.life0 = q.life1 = 6; q.seed = seed + 2.3f * float(i); }
  if (!frozen) ticks(c, [&](uint32_t n, float t) { if (n % (age < 14 ? 2 : 11) == 0) { Burst& b = k.puff(mid + vec3((hash(n, 61) - .5f) * 1.0f, .05f, (hash(n, 62) - .5f) * .7f), t, 1, kFrost, age < 14 ? .16f : .10f, .11f, 1.3f, vec3(hash(n, 63) - .5f, .10f, .1f), .25f); b.grav = .25f; } });
}
// The other robot on it: rime around the soles, a breath of cold at every ankle. Goes on with the slow steps, falls off when he is out.
void rime(const Cue& c, Kit& k) {
  const bool on = c.s.melt > 0 && c.foe.y <= 0 && std::fabs(c.foe.x - c.s.ice) < rules::kIceHalf; const float v = follow(c, Level, on ? 1.f : 0.f, 14, 18); if (v < .02f) return;
  const int o = 1 - c.side; if (std::max(c.g.parts[o].lead, c.g.parts[o].rear) >= 32) return;
  k.look(o).gaze.z = v;      // hoarfrost on boots and shins: mesh.wgsl
  for (int r = 0; r < 2; r++) { const vec3 a = k.at(o, pick(r, "foot_L", "foot_R")), t = k.at(o, pick(r, "toe_L", "toe_R")), shin = k.at(o, pick(r, "shin_L", "shin_R"));
    for (int i = 0; i < 3; i++) { Burst& b = k.put(Shard, i == 0 ? mix(a, t, .15f) : i == 1 ? mix(a, t, .85f) + vec3(0, .02f, 0) : mix(a, shin, .22f)); b.birth = c.clock - 1e-3f; b.count = 11; b.ext = i == 2 ? vec3(.055f, .05f, .065f) : vec3(.075f, .025f, .075f); b.s0 = .010f * v; b.s1 = .040f * v; b.v0 = b.v1 = 0; b.grav = 0; b.color = vec3(.86f, .94f, 1); b.seed = float(r * 7 + i * 3 + 5); }
    ticks(c, [&](uint32_t n, float w) { if ((n + uint32_t(r) * 5) % 10 == 0) { Burst& b = k.puff(a + vec3(0, .06f, .05f), w, 1, kFrost, .15f * v, .07f, .9f, vec3(0, -.2f, .2f), .3f); b.grav = .4f; } }); }
}
// Anubis: the palm, pull or push (stage 2), and the held pose (c.stands). A lens that bends the light, grit that circles it; round a dark core with a thin seam of gold, to be seen in front of a pale lake as well. Pull: dust runs to him over the floor. Push: it is thrown away from the hand.
void palm(const Cue& c, Kit& k) {
  // Held before his chest the pull sits in the free air between his hands (ahead).
  const int r = fist(c); const float face = c.me.face, hit = float(rules::kMoves[23].startup), held = c.stands || c.s.hold > 0 ? std::min(1.f, c.s.hold / float(rules::kAnubisHold)) : 0; const bool push = c.s.stage == 2; const char* hand = pick(r, "hand_L", "hand_R"); vec3 n = flip(vec3(0, -.53f, -.848f), r), well = k.on(c.side, hand, flip(vec3(0, .9988f, .5605f), r), &n);
  if (c.memory[Then] < 0) c.memory[Start] = c.clock; const float ahead = (well.x - c.me.x) * face; const vec3 p = well + n * .11f + vec3(face * std::max(0.f, .66f - ahead), 0, .04f); const float level = follow(c, Level, c.frame >= 2 && c.frame < hit + 5 ? 1.f : 0.f, 9, 5), turned = follow(c, Second, push ? 1.f : 0.f, 6, 6), v = level * (.72f + .28f * held); if (level < .01f) return;
  Burst& x = k.put(WarpLens, p); x.birth = c.clock - 1e-3f; x.s1 = .24f + .32f * v; x.gain = (turned > .5f ? 44 : 36) * v * x.s1 / .56f * (1 - 2 * turned); x.param = v * (1 - turned); x.cone = turned; x.color = vec3(1, .60f, .16f) * (2.6f * v);      // push: the picture bulges outwards and nothing is swallowed
  Burst& y = k.put(Orbit, p); y.v0 = .16f; y.v1 = .42f + .34f * v; y.s0 = .009f; y.s1 = .040f; y.count = 90 + 40 * held; y.life0 = 1.2f; y.life1 = 4; y.birth = c.memory[Start] - .05f; y.color = k.slab(); y.param = v * (1 - .5f * turned);
  k.lamp(p + vec3(0, .05f, .30f), 1.3f, mix(k.energy(c.side), vec3(1), .55f) * .17f * v);
  if (c.g.freeze > 0) return; const float reach = std::clamp(std::fabs(c.foe.x - c.me.x), 1.f, 3.4f);
  ticks(c, [&](uint32_t h, float t) {
    if (c.frame >= 2 && c.frame <= hit + 4 && !push) for (int i = 0; i < (held > 0 ? 2 : 1); i++) {
      vec3 g(c.me.x + face * (.5f + (reach - .4f) * hash(h, 71, uint32_t(i))), .04f, (hash(h, 72, uint32_t(i)) - .5f) * .9f); const float far = glm::length(p - g);
      Burst& d = k.puff(g, t, 2, k.soil() * 1.25f, .42f, .12f, .30f + .14f * far, p - g, 1.4f + 1.3f * far); d.cone = .06f; d.drag = 1.5f; d.grow = 1.2f; d.param = 1;
      Burst& f = k.add(Flake, g, t, 2); aim(f, p - g, .08f, 1.3f + far, 1.8f + 1.4f * far, .4f, 0); last(f, .28f, .46f); size(f, .010f, .034f); f.color = k.slab(); f.param = .2f; }
    // The scale tips: a rope of golden sand, twisted round the line between them, is drawn off the other one's breast into the palm; it needs the whole gap, so the reach can be seen.
    if (c.frame >= 2 && c.frame <= hit + 3 && !push) { const vec3 from = k.at(1 - c.side, "spine_03"), way = p - from; const float far = glm::length(way); if (far > .30f && far < 4.2f) { const vec3 d = way / far, u = glm::normalize(glm::cross(d, vec3(0, 1, .2f))), w = glm::cross(d, u);
      for (uint32_t i = 0; i < 6; i++) { const float q = hash(h, 81, i) * .82f, turn = q * 9.f - float(c.now) * .085f + float(i % 3) * 2.094f, wide = (.05f + .30f * (1 - q) * (1 - q)) * (.8f + .4f * hash(h, 82, i)), pace = 2.6f + 3.2f * q; const vec3 at = from + way * q + (u * std::cos(turn) + w * std::sin(turn)) * wide;
        Burst& g = k.add(Oil, at, t, 7); aim(g, (p - at) * 1.4f + (w * std::cos(turn) - u * std::sin(turn)) * wide * 2.f, .035f, pace * .85f, pace * 1.15f, .1f, 0); const float whole = glm::length(p - at) / pace; last(g, std::min(whole, .20f), std::min(whole, .42f), .016f); size(g, .0030f, .0085f); g.color = vec3(1.f, .68f, .26f); g.gain = .55f + .45f * v; } } }
    if (held > 0 && c.stands && h % 4 == 0) { const vec3 foot = k.at(1 - c.side, h % 8 ? "foot_L" : "foot_R"); if (foot.y < .25f) k.dust(vec3(foot.x, 0, foot.z), t, .14f, .06f, vec3(-face, 0, 0)); }      // his feet are drawn over the floor
    if (push && c.frame >= hit - 6 && c.frame <= hit + 5) { vec3 g(p.x + face * .1f, p.y + (hash(h, 73) - .5f) * .3f, p.z); Burst& d = k.puff(g, t, 3, k.soil(), .24f, .11f, .50f, vec3(face, -.10f, 0), 5.5f); d.cone = .34f; d.drag = 3; d.param = 1; Burst& f = k.add(Flake, g, t, 12); aim(f, vec3(face, .05f, .05f), .42f, 3, 9, 1.6f, 3); last(f, .3f, .8f); size(f, .008f, .032f); f.color = k.slab(); f.param = .2f; } });
  if (push && came(c, hit - 1)) { for (uint32_t i = 0; i < 14; i++) { const float q = (float(i) + hash(c.now, 84, i)) / 14 * 6.283f; const vec3 o(face * .35f, .95f * std::sin(q), .55f * std::cos(q)); Burst& g = k.add(Oil, p + o * .12f, c.clock, 16); aim(g, vec3(face * 1.6f, 0, 0) + o * .5f, .10f, 5.5f, 9.f, 1.8f, 2); last(g, .22f, .50f); size(g, .0030f, .0090f); g.color = vec3(1.f, .68f, .26f); g.gain = .9f; }      // the rope bursts and goes back
    Burst& w = k.add(WarpRing, p, c.clock, 1); w.dir = vec3(face, 0, 0); w.s0 = .10f; w.s1 = 1.45f; w.life1 = .32f; w.gain = 13; w.stretch = 1; const vec3 rear = k.at(c.side, "foot_L"); k.dust(vec3(c.me.x + face * .7f, 0, 0), c.clock, .8f, .30f, vec3(face * 1.2f, 0, 0)); k.dust(vec3(rear.x, 0, rear.z), c.clock, .35f, .12f, vec3(-face, 0, 0)); }
  if (came(c, hit + 5)) { Burst& f = k.add(Flake, p, c.clock, 26); aim(f, vec3(face * .4f, .4f, .2f), 1.4f, .5f, 2.6f, .9f, 9.8f); last(f, 5, 9); size(f, .006f, .018f); f.color = k.slab(); f.param = .35f; }      // what circled falls down
}
// Brass: steam and gauge, c.s.charge 0 to 5 in the fight, c.s.hold the pressure while the blow runs. The five marks of the dial light up one by one; the valves open one after the other:
// 1 a thread at the safety valve, 2 it blows, 3 the left shoulder, 4 the right one too, 5 all three stand open.
void steam(const Cue& c, Kit& k) {
  const float v = follow(c, Level, c.s.charge, 12, 5), blow = c.on ? c.s.hold : 0, fr = c.frame, hit = float(rules::kMoves[24].startup), left = follow(c, Second, c.on && fr < hit + 8 ? blow : 0.f, 4, 8); const bool head = c.g.parts[c.side].head < 32;
  if (v > .02f) { vec3 up = glm::normalize(vec3(-.16f, 1, 0)), right(0, 0, -1), out = glm::normalize(vec3(1, .16f, 0)); const vec3 mid = k.on(c.side, "spine_03", vec3(.322f, 1.407f, -.021f) + out * .021f, &up); k.on(c.side, "spine_03", vec3(0), &right); k.on(c.side, "spine_03", vec3(0), &out);
    Burst& g = k.put(Gauge, mid); g.birth = c.clock - 1e-3f; g.dir = right * .057f; g.ext = up * .057f; g.s0 = .13f; g.param = v; g.color = vec3(1, .50f, .12f); g.gain = 1.0f * (.45f + .55f * c.flash); k.lamp(mid + out * .16f, .7f, vec3(1, .42f, .12f) * .055f * v); }
  if (left > .02f) k.lamp(k.at(c.side, "spine_03") + vec3(c.me.face * .25f, -.15f, .28f), 1.5f, vec3(1, .45f, .12f) * .17f * left);
  if (c.me.hp <= 0) return; const vec3 valve(-.15f, 1.665f, 0), side(-.045f, 1.475f, .405f);
  auto jet = [&](const char* bone, vec3 at, vec3 d, float t, float q, bool wisp) { const vec3 p = k.on(c.side, bone, at, &d); Burst& b = k.puff(p, t, q > .3f ? 2 : 1, kSteam, .19f + .10f * q, .06f + .11f * q, .60f + .40f * q, d, 1.1f + 2.8f * q); b.cone = .13f + .10f * q; b.drag = 2.8f; b.grow = 3.2f; b.param = wisp; };
  ticks(c, [&](uint32_t n, float t) {
    if (v > .3f && head && n % (v < 1.5f ? 7 : v < 2.5f ? 4 : v < 4.5f ? 3 : 2) == 0) jet("spine_03", valve, vec3(0, 1, 0), t, .08f + .15f * v, true);
    for (int r = 0; r < 2; r++) if (v > (r ? 3.4f : 2.4f) && (n + uint32_t(r) * 2) % (v > 4.5f ? 3 : 6) == 0 && (r ? c.g.wear[c.side].right : c.g.wear[c.side].left) < 28) jet(pick(r, "clavicle_L", "clavicle_R"), flip(side, r), flip(vec3(-.32f, .45f, .85f), r), t, .10f + .11f * v, true);
    if (blow > 0 && c.g.freeze <= 0 && fr >= 3 && fr < hit) { const float q = blow / 5; if (n % (blow > 2 ? 1 : 2) == 0) jet("spine_03", valve, vec3(-.25f, 1, 0), t, .35f + .65f * q, true); if (blow > 1.5f) { const int r = int(n % 2); if ((r ? c.g.wear[c.side].right : c.g.wear[c.side].left) < 28) jet(pick(r, "clavicle_L", "clavicle_R"), flip(side, r), flip(vec3(-.32f, .30f, .90f), r), t, .25f + .60f * q, true); } } });
  if (c.on && blow > 0 && came(c, hit - 1)) { const int r = fist(c); const vec3 e = k.at(c.side, pick(r, "forearm_L", "forearm_R")); Burst& b = k.puff(e, c.clock, int(5 * blow), kSteam, .40f, .10f + .010f * blow, .8f + .08f * blow, vec3(-c.me.face, .25f, .2f), 5 + .7f * blow); b.cone = .42f; b.drag = 4; b.grow = 3.4f; }      // the piston lets go of all of it at once
}
// Onyx: the second claw comes down at frame c.s.hold (stage 2). The four cuts in the air are drawn by claw() in fx.cpp for both claws. The hand heats up on its way; badly hurt, the heat of the cut runs home into his chest.
void secondClaw(const Cue& c, Kit& k) {
  const int r = c.g.wear[c.side].left < 28 ? 0 : 1; const vec3 hand = k.at(c.side, pick(r, "middle_03_L", "middle_03_R")); const float v = follow(c, Second, c.frame < c.s.hold + float(rules::kSecondActive) ? 1.f : 0.f, 15, 10); if (v < .02f) return;
  k.lamp(hand + vec3(0, 0, .18f), 1.0f, vec3(1, .34f, .10f) * .55f * v); if (c.g.freeze <= 0) ticks(c, [&](uint32_t n, float t) { ember(k, hand, t, c.frame > c.s.hold - 3 ? 7 : 2, vec3(-c.me.face * .3f, .5f, .1f), .7f, .2f, 1.4f).ext = vec3(.05f); });
}
void heal(const Cue& c, Kit& k) {
  float &hp = c.memory[Health], &since = c.memory[Start]; if (hp > 0 && c.me.hp > hp + .5f) since = float(c.now); hp = c.me.hp; const float age = float(c.now) - since;
  const float v = follow(c, Level, since > 0 && age < 34 ? 1.f : 0.f, 18, 26); if (v < .02f) return; const vec3 chest = k.at(c.side, "spine_03") + vec3(c.me.face * .12f, -.06f, .12f);
  k.lamp(chest + vec3(0, 0, .16f), .95f, vec3(1, .30f, .09f) * .55f * v);
  if (c.g.freeze <= 0 && age < 30) ticks(c, [&](uint32_t n, float t) { const int r = c.g.wear[c.side].left < 28 ? 0 : 1; const vec3 from = mix(k.at(1 - c.side, "spine_03"), k.at(c.side, pick(r, "hand_L", "hand_R")), hash(n, 81)) + (vec3(hash(n, 82), hash(n, 83), hash(n, 84)) - .5f) * .25f; const float far = std::max(.3f, glm::length(chest - from));      // embers that fly to him instead of away
    Burst& e = k.add(Ember, from, t, 3); aim(e, chest - from, .07f, far * 2.6f, far * 3.2f, .4f, 0); last(e, .30f, .38f); size(e, .0025f, .0055f); e.gain = 11; });
}
}  // namespace
void picture(const Cue& c, Kit& k) {
  float* m = c.memory; m[Then] = c.on && m[Was] > 0 && m[Was] - 1 <= c.frame ? m[Was] - 1 : -1; m[Now] = c.on ? c.frame : -1; m[Was] = c.on ? c.frame + 1 : 0;      // Was: 0 = no move ran
  if (!c.on && c.id != 6 && c.id != 9) m[Start] = 0; if (!c.on && (c.id == 4)) m[Second] = 0;
  switch (c.id) {
    case 0: coil(c, k); if (c.added) finale(c, k); break;
    case 1: if (c.on && c.s.stage != 2) bladeLight(c, k); else if (c.on) turnedAside(c, k); else follow(c, Level, 0, 15, 12); break;
    case 2: if (c.added) encore(c, k); else m[Start] = m[Level] = 0; break;
    case 3: if (c.on) fists(c, k); break;
    case 4: if (c.on && c.s.stage == 2) through(c, k); break;
    case 5: if (c.on && c.s.stage >= 2) kickOff(c, k); dizzy(c, k); break;
    case 6: icePatch(c, k); rime(c, k); break;
    case 7: if (c.on) palm(c, k); else m[Level] = m[Second] = 0; break;
    case 8: steam(c, k); break;
    case 9: if (c.on && c.s.stage == 2) secondClaw(c, k); else m[Second] = 0; heal(c, k); break;
  }
}
}  // namespace kb::fx::sig
