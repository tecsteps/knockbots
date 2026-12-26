// What a robot with its own body brings beyond clips: its finish (how it takes water, rim light and a second paint)
// and Brass's instruments. Stand-ins in Volt's body and Volt keep the neutral values of FighterLook.
#pragma once
#include "modules.h"
namespace kb::own {
struct Finish { vec4 own; vec4 key; vec3 tone; float eyes, stump; };   // own, key, tone: FighterLook. eyes: gain of the optics, stump: least glow of a fracture, as a share of the fresh one
inline const Finish* finish(const Fighter& f) {
  static const Finish brass{{1, .35f, 1.35f, .60f}, {.29f, .053f, .012f, 1}, {1.12f, 1.10f, 1.08f}, 2.1f, .06f}, viper{{1, .58f, 1.7f, 0}, {.02f, .25f, .14f, 1}, {1.35f, 1.35f, 1.35f}, 1.2f, .06f}, halo{{1, .06f, .8f, .8f}, {.70f, .71f, .72f, 1}, {.80f, .81f, .84f}, 2.6f, .30f}, titan{{1, .97f, .16f, 0}, {.069f, .080f, .026f, 2}, {1.50f, 1.66f, 1.40f}, 1.6f, .10f}, echo{{1, .14f, .9f, 0}, {.36f, .011f, .105f, 1}, {.92f, .92f, .92f}, 1.3f, .08f}, ronin{{1, .90f, .05f, .35f}, {.235f, .0085f, .0085f, 1}, {1.f, 1.f, 1.f}, 1.2f, .25f}, anubis{{1, .15f, .55f, 0}, {.017f, .058f, .265f, 1.12f}, {1.f, 1.f, 1.f}, 1.9f, .10f}, frost{{1, .55f, .7f, .3f}, {.074f, .252f, .418f, 1.25f}, {1.05f, 1.05f, 1.05f}, 1.3f, .1f}, onyx{{1.6f, .86f, .42f, 0}, {.062f, .0042f, .0056f, 1.42f}, {.92f, .92f, .92f}, 4.0f, .16f};
  return f.name == "brass" ? &brass : f.name == "viper" ? &viper : f.name == "halo" ? &halo : f.name == "titan" ? &titan : f.name == "echo" ? &echo : f.name == "ronin" ? &ronin : f.name == "anubis" ? &anubis : f.name == "frost" ? &frost : f.name == "onyx" ? &onyx : nullptr;
}
inline float charge(const BotState& b) { return 1 - saturate(b.cooldown / 225.f); }
// After Effects::update: that one knows about a dying lamp and a fresh wound.
inline vec4 lens(const std::string& n) {      // measured on the models: height, distance from the middle, half height, half width
  return n == "volt" ? vec4(1.756f, .082f, .045f, .076f) : n == "ronin" ? vec4(1.776f, .040f, .008f, .026f) : n == "halo" ? vec4(1.870f, .043f, .008f, .026f) : n == "titan" ? vec4(1.928f, .096f, .044f, .044f) : n == "viper" ? vec4(1.825f, .070f, .021f, .014f) : n == "echo" ? vec4(1.751f, .037f, .026f, .021f) : n == "brass" ? vec4(1.807f, .057f, .023f, .022f) : n == "frost" ? vec4(1.857f, .056f, .010f, .040f) : vec4(0);
}
// Viper's eye, for mesh.wgsl: 0 .. 0.99. The slit is wide while she waits and shuts to a line when she has decided or is struck; the lid comes up from below,
// slowly, about every five seconds and half when she is hit, further the weaker she is.
inline float slit(const BotState& b, float time) {
  const Act a = b.action(); const bool calm = a == Idle || a == Walk || a == Win, hurt = a == Hit || a == Thrown || a == Tripped; const float f = float(b.frame), hp = saturate(b.hp / kMaxHp);
  const float tight = calm ? .22f + .16f * std::sin(time * 1.1f) + (a == Walk ? .25f : 0.f) : a == Duck || a == Block ? .7f : 1.f;
  const float t = std::fmod(time + 1.7f, 4.9f), blink = calm ? smooth(t / .16f) * (1 - smooth((t - .22f) / .20f)) : 0.f;
  const float lid = std::max({blink, hurt ? .62f * (1 - smooth((f - 6) / 12)) : 0.f, a == KO ? .25f + .6f * smooth((f - 30) / 40) : 0.f, a == Block ? .30f : 0.f, .34f * smooth((.42f - hp) / .25f)});
  return (std::floor(saturate(tight) * 15 + .5f) + .9f * std::min(.97f, lid)) / 16;
}
// Ronin's lids, 0 shut to 1 open: narrow behind the guard and while he waits with the blade, wide when he is hit, heavy when he is nearly beaten; a slow blink about every five seconds.
inline float lids(const BotState& b, float time) {
  if (b.hp <= 0) return .30f; const Act a = b.action(); const float t = std::fmod(time, 5.3f), u = std::fmod(time, 13.1f), wink = std::max(saturate(1 - std::fabs(t - 2.2f) / .16f), saturate(1 - std::fabs(u - 7.9f) / .16f));
  float open = a == Block ? .52f : a == Signature ? .46f : a == Hit || a == Thrown ? 1.f : .86f; if (b.hp < 52.5f && a != Hit) open *= .74f; return open * (1 - .95f * smooth(wink) * float(a == Idle || a == Walk || a == Duck));
}
inline void look(const Fighter& f, const BotState& b, float time, FighterLook& L, float fire = 1, vec2 eyes = vec2(0), float lamp = 1) {      // fire: gain a victory move asks for. eyes: Pose::eyes
  L.lens = lens(f.name); L.gaze = vec4(-3 * std::sin(eyes.x), 3 * std::sin(eyes.y), L.gaze.z, f.name == "volt" ? 1.f : f.name == "ronin" ? 2.f : f.name == "halo" ? 3.f : f.name == "frost" ? 4.f : f.name == "viper" ? 5.f : f.name == "brass" ? 6.f : f.name == "echo" ? 15.f : 0.f);      // z: rime from Frost's ice (fx/sig.cpp), w: who has a surface of his own in mesh.wgsl
  if (f.name == "viper") L.gaze.w += slit(b, time);
  const Finish* q = finish(f); if (!q) return; L.own = q->own; L.key = q->key; L.tone = vec4(q->tone, 1); L.power *= q->eyes; L.heat = std::max(L.heat, q->stump);
  L.own.x *= lamp;
  if (f.name == "ronin") L.lens.z = .008f * lids(b, time + .37f * b.face);      // mesh.wgsl, kind 2: how far the slits of the mask are open
  if (b.action() == Win) L.own.z *= 1 + (f.name == "onyx" ? 2.4f : f.name == "anubis" ? 1.3f : f.name == "frost" ? .8f : 0.f) * smooth(b.frame / 40.f);      // the winner reads at a glance, dark body or not
  if (f.name == "onyx") {         // a forge: the bellows fan it slowly, air is drawn in before a blow, a hit makes it jump. Badly hurt it goes quiet and yellow, and it goes out last
    const float hp = saturate(b.hp / kMaxHp), rage = smooth((.42f - hp) / .17f), slow = std::sin(time * 1.31f), breath = .90f + .17f * slow + .05f * std::sin(time * 5.7f + 2 * slow); const Act a = b.action();
    const bool blow = a == Jab || a == Boot || a == Low || a == Sweep || a == Dive || a == Upper || a == Signature || (a >= AirJab && a <= Backfist);
    const float draught = !blow ? 1.f : b.frame < 5 ? 1 - .20f * smooth(b.frame / 4.f) : .80f + .50f * smooth((b.frame - 4) / 7.f) - .30f * smooth((b.frame - 13) / 16.f), jump = a == Hit || a == Tripped ? .38f * smooth(b.frame / 7.f) * (1 - smooth((b.frame - 8) / 20.f)) : 0;
    const float burn = (a == KO ? 1 - .93f * smooth((b.frame - 14) / 80.f) : breath * draught + jump) * fire; L.power *= .55f + .45f * burn; L.own.x = q->own.x * burn * (1 + .5f * rage) * lamp; L.lens = vec4(rage, 0, 0, 0);
  }
  if (f.name == "brass") {        // the fire: high when the Boiler Punch is ready, low when the robot is beaten, out with the boiler
    float hp = saturate(b.hp / kMaxHp), draught = .92f + .08f * std::sin(time * 9.1f) * std::sin(time * 5.3f + 1); L.own.x = 1.5f * (.35f + 1.85f * (.35f + .65f * charge(b)) * (.35f + .65f * hp)) * draught * (b.hp <= 0 ? .25f : 1.f) * fire;
  }
}
// Brass's instruments, on top of what the clip does with them: left dial pressure (the charge), right dial water (health), the
// flywheel turns faster under pressure, the piston rod at the right elbow follows the elbow. Values: brass.json, "controls".
// Anubis's eyes: two balls with a lit iris and two gold lids each. He blinks slowly, narrows them before a blow, a hit throws them open, and they sink shut when the current goes.
constexpr float kLid = -1;     // the way round in which the upper lid of the left eye comes down
struct Gaze { float lid = 0, low = 0, clock = 0, next = 3, shut = 9, hit = 9, still = 1.5f; vec2 dart{0}, at{0}; };
struct Instruments { Gaze gaze; float wheel = 0, pressure = .42f, lamp = 1, clock = 0, shaken = 9;  float fold = 0; };
// Titan's left lamp hangs on an old cable: weaker than the right one, now and then a dropout, a flutter after every hit, dark below a quarter of
// his health. soft: slow swells instead, one dip per hit, less than one a second. Two Titans are never in step.
inline void weakLamp(const BotState& b, float dt, Instruments& I, int side, bool soft) {
  I.clock += dt; I.shaken += dt; if (b.flash > 3 && I.shaken > (soft ? 1.3f : .12f)) I.shaken = 0; const float t = I.clock + 3.7f * float(side), out = smooth((b.hp / kMaxHp - .22f) / .05f); float g;
  if (soft) g = .92f + .08f * std::sin(t * 2.4f), g *= 1 - .6f * smooth(I.shaken / .25f) * (1 - smooth((I.shaken - .35f) / .75f));
  else { auto chance = [](uint32_t n) { n = (n ^ 61) ^ (n >> 16); n *= 9; n ^= n >> 4; n *= 0x27d4eb2d; n ^= n >> 15; return float(n & 0xffff) / 65535.f; }; const uint32_t cell = uint32_t(t * 15) + uint32_t(side) * 7919u, slow = uint32_t(t / 5.3f) + uint32_t(side) * 131u; const float at = std::fmod(t, 5.3f) - 4.4f * chance(slow);
    g = .94f + .06f * std::sin(t * 7.1f); if (I.shaken < .75f && chance(cell) < .6f * (1 - I.shaken)) g *= .12f; if ((at > 0 && at < .07f) || (at > .16f && at < .30f)) g *= .15f; }
  I.lamp = .6f * g * out;
}
inline void watch(const Fighter& f, const BotState& b, float dt, Gaze& G, Pose& P, int side) {
  const Skeleton& S = f.skeleton(); const int h = S.find("head"); if (h < 0 || S.find("x_eye_L") < 0) return; const Act a = b.action(); const bool beaten = b.hp <= 0 || a == KO, blow = b.attacking();
  auto chance = [&](int n) { uint32_t q = uint32_t(G.clock * 60) * 0x9E3779B1u ^ uint32_t(side * 7919 + n) * 0x85EBCA6Bu; q ^= q >> 15; q *= 0x2C1B3C6Du; q ^= q >> 13; return float(q & 0xffff) / 65535.f; };
  G.clock += dt; G.shut += dt; G.hit += dt; if (b.flash > 3 && G.hit > .2f) G.hit = 0; if ((G.next -= dt) < 0) G.next = 3.4f + 3.2f * chance(1), G.shut = 0;
  if ((G.still -= dt) < 0) G.still = .7f + 2.4f * chance(2), G.dart = chance(3) < .45f ? vec2(0) : vec2((chance(4) - .5f) * .26f, (chance(5) - .6f) * .16f);      // the eye never rests on one point
  const float blink = G.shut < .62f ? smooth(G.shut / .15f) * (1 - smooth((G.shut - .22f) / .40f)) : 0, hurt = smooth(1 - b.hp / kMaxHp * 2);
  float up = .25f + .08f * hurt, low = .06f + .10f * hurt; if (blow) up = .36f, low = .34f; if (a == Block) up = .33f, low = .24f; if (a == Win) up = .22f, low = .10f; if (a == Signature) up = .02f, low = .16f; if (G.hit < .55f) up = G.hit < .10f ? .55f : -.12f, low = G.hit < .10f ? .5f : -.05f;
  if (beaten) up = .82f * smooth((b.frame - 14) / 26.f), low = .38f * smooth((b.frame - 14) / 26.f); else up = glm::mix(up, .82f, blink), low = glm::mix(low, .38f, blink);
  const float k = 1 - std::exp(-dt * (beaten ? 4 : 26)); G.lid += (up - G.lid) * k; G.low += (low - G.low) * k; const vec2 want = beaten ? vec2(0, -.25f) : P.eyes + G.dart; G.at += (glm::clamp(want, vec2(-.42f, -.30f), vec2(.42f, .30f)) - G.at) * (1 - std::exp(-dt * 24));
  const mat3 H(P.world[size_t(h)]); const vec3 top = glm::normalize(H[1]), over = glm::normalize(H[0]);
  for (int r = 0; r < 2; r++) {
    auto turn = [&](const char* n, vec3 ax, float q) { if (int i = S.find(n); i >= 0) { mat4& M = P.world[size_t(i)]; const vec4 at = M[3]; M[3] = vec4(0, 0, 0, 1); M = glm::rotate(mat4(1), q, ax) * M; M[3] = at; } };
    const char *eye = r ? "x_eye_R" : "x_eye_L", *u = r ? "x_shutter_01_R" : "x_shutter_01_L", *l = r ? "x_shutter_02_R" : "x_shutter_02_L"; turn(eye, top, G.at.x); turn(eye, over, -G.at.y);
    if (int i = S.find(u); i >= 0) { const float s = r ? -1.f : 1.f; const vec3 ax = glm::normalize(vec3(P.world[size_t(i)][1])); turn(u, ax, s * kLid * G.lid); turn(l, ax, -s * kLid * G.low); }
  }
}
inline void drive(const Fighter& f, const BotState& b, float dt, Instruments& I, Pose& P, int side = 0, bool soft = false, float pressure = 0) {      // pressure 0..1: Brass's gauge as the rules count it
  if (f.name == "titan") weakLamp(b, dt, I, side, soft); else I.lamp = 1;
  if (f.name == "anubis") watch(f, b, dt, I.gaze, P, side);
  if (f.name != "brass") return; const Skeleton& S = f.skeleton(); auto turn = [&](const char* n, float a) { if (int i = S.find(n); i >= 0) P.world[size_t(i)] = P.world[size_t(i)] * glm::rotate(mat4(1), a, vec3(0, 1, 0)); };
  const float full = glm::radians(264.f), want = .16f + .68f * pressure, hp = saturate(b.hp / kMaxHp); I.pressure += (want - I.pressure) * (1 - std::exp(-dt * 6)); I.wheel = std::fmod(I.wheel + dt * 2 * kPi * (.4f + 1.8f * charge(b)) * (.4f + .6f * hp), 2 * kPi);
  turn("x_gauge_L", -full * (I.pressure - .42f)); turn("x_gauge_R", -full * (.08f + .80f * hp - .42f)); turn("x_flywheel", I.wheel);
  int c = S.find("x_crosshead_R"), up = S.find("upperarm_R"), low = S.find("forearm_R"); if (c >= 0 && up >= 0 && low >= 0) { float bend = std::acos(glm::clamp(glm::dot(glm::normalize(vec3(P.world[size_t(up)][1])), glm::normalize(vec3(P.world[size_t(low)][1]))), -1.f, 1.f)); P.world[size_t(c)] = P.world[size_t(c)] * glm::translate(mat4(1), vec3(0, .030f - .058f * saturate(bend / 2.3f), 0)); }
}
// Anubis without a head: the twelve leaves of his collar stand up one after the other and close over the neck.
inline void cover(const Fighter& f, bool headless, float dt, Instruments& I, Pose& P) {
  if (f.name != "anubis") return; I.fold = headless ? std::min(1.f, I.fold + dt * 1.8f) : 0; if (I.fold <= 0) return;
  const Skeleton& S = f.skeleton(); char n[] = "x_collar_01_L";
  for (int s = 0; s < 2; s++) for (int k = 0; k < 6; k++) {
    n[10] = char('1' + k); n[12] = s ? 'R' : 'L'; int i = S.find(n); if (i < 0) continue;
    vec3 y = glm::normalize(vec3(glm::inverse(S.joints[size_t(i)].invBind)[1])); float u = saturate(I.fold * 1.5f - .08f * float(k)); u = u * u * (3 - 2 * u);
    P.world[size_t(i)] = P.world[size_t(i)] * glm::rotate(mat4(1), u * (glm::radians(k % 2 ? 114.f : 124.f) - std::asin(glm::clamp(y.y, -1.f, 1.f))), vec3(1, 0, 0));
  }
}
}  // namespace kb::own
