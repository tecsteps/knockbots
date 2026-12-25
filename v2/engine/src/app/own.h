// What a robot with its own body brings beyond clips: its finish (how it takes water, rim light and a second paint)
// and Brass's instruments. Stand-ins in Volt's body and Volt keep the neutral values of FighterLook.
#pragma once
#include "modules.h"
namespace kb::own {
struct Finish { vec4 own; vec4 key; vec3 tone; float eyes, stump; };   // own, key, tone: FighterLook. eyes: gain of the optics, stump: least glow of a fracture, as a share of the fresh one
inline const Finish* finish(const Fighter& f) {
  static const Finish brass{{1, .75f, 1.1f, 0}, {.29f, .053f, .012f, 1}, {1, 1, 1}, 1.25f, .06f}, viper{{1, .85f, 1.9f, 0}, {.02f, .25f, .14f, 1}, {1.35f, 1.35f, 1.35f}, 1.2f, .06f}, halo{{1, .06f, .8f, .8f}, {.70f, .71f, .72f, 1}, {.80f, .81f, .84f}, 2.6f, .30f}, titan{{1, .97f, .16f, 0}, {.069f, .080f, .026f, 2}, {1.28f, 1.42f, 1.20f}, 1.6f, .10f}, echo{{1, .70f, 1.1f, 0}, {.36f, .011f, .105f, 1}, {.95f, .95f, .95f}, 1.3f, .08f}, ronin{{1, .90f, .05f, .35f}, {.235f, .0085f, .0085f, 1}, {1.f, 1.f, 1.f}, 1.2f, .25f}, anubis{{1, .15f, .55f, 0}, {.017f, .058f, .265f, 1.12f}, {1.f, 1.f, 1.f}, 1.5f, .10f}, frost{{1, .55f, .7f, .3f}, {.074f, .252f, .418f, 1.25f}, {1.05f, 1.05f, 1.05f}, 1.3f, .1f}, onyx{{1.6f, .86f, .30f, 0}, {.062f, .0042f, .0056f, 1.42f}, {.92f, .92f, .92f}, 4.0f, .16f};
  return f.name == "brass" ? &brass : f.name == "viper" ? &viper : f.name == "halo" ? &halo : f.name == "titan" ? &titan : f.name == "echo" ? &echo : f.name == "ronin" ? &ronin : f.name == "anubis" ? &anubis : f.name == "frost" ? &frost : f.name == "onyx" ? &onyx : nullptr;
}
inline float charge(const BotState& b) { return 1 - saturate(b.cooldown / 225.f); }
// After Effects::update: that one knows about a dying lamp and a fresh wound.
inline vec4 lens(const std::string& n) {      // measured on the models: height, distance from the middle, half height, half width
  return n == "volt" ? vec4(1.756f, .082f, .045f, .076f) : n == "ronin" ? vec4(1.776f, .040f, .008f, .026f) : n == "halo" ? vec4(1.870f, .043f, .008f, .026f) : n == "titan" ? vec4(1.718f, .060f, .024f, .023f) : n == "viper" ? vec4(1.825f, .070f, .021f, .014f) : n == "echo" ? vec4(1.751f, .037f, .026f, .021f) : n == "brass" ? vec4(1.807f, .057f, .023f, .022f) : vec4(0);
}
inline void look(const Fighter& f, const BotState& b, float time, FighterLook& L, float fire = 1, vec2 eyes = vec2(0), float lamp = 1) {      // fire: gain a victory move asks for. eyes: Pose::eyes
  L.lens = lens(f.name); L.gaze = vec4(-3 * std::sin(eyes.x), 3 * std::sin(eyes.y), L.gaze.z, f.name == "volt" ? 1.f : f.name == "ronin" ? 2.f : f.name == "halo" ? 3.f : f.name == "frost" ? 4.f : f.name == "viper" ? 5.f : 0.f);      // z: rime from Frost's ice (fx/sig.cpp), w: who has a surface of his own in mesh.wgsl
  const Finish* q = finish(f); if (!q) return; L.own = q->own; L.key = q->key; L.tone = vec4(q->tone, 1); L.power *= q->eyes; L.heat = std::max(L.heat, q->stump);
  L.own.x *= lamp;
  if (b.action() == Win) L.own.z *= 1 + (f.name == "onyx" ? 2.4f : f.name == "anubis" ? 1.3f : f.name == "frost" ? .8f : 0.f) * smooth(b.frame / 40.f);      // the winner reads at a glance, dark body or not
  if (f.name == "brass") {        // the fire: high when the Boiler Punch is ready, low when the robot is beaten, out with the boiler
    float hp = saturate(b.hp / kMaxHp), draught = .92f + .08f * std::sin(time * 9.1f) * std::sin(time * 5.3f + 1); L.own.x = 1.5f * (.35f + 1.85f * (.35f + .65f * charge(b)) * (.35f + .65f * hp)) * draught * (b.hp <= 0 ? .25f : 1.f) * fire;
  }
}
// Brass's instruments, on top of what the clip does with them: left dial pressure (the charge), right dial water (health), the
// flywheel turns faster under pressure, the piston rod at the right elbow follows the elbow. Values: brass.json, "controls".
struct Instruments { float wheel = 0, pressure = .42f, lamp = 1, clock = 0, shaken = 9;  float fold = 0; };
// Titan's left lamp hangs on an old cable: weaker than the right one, now and then a dropout, a flutter after every hit, dark below a quarter of
// his health. soft: slow swells instead, one dip per hit, less than one a second. Two Titans are never in step.
inline void weakLamp(const BotState& b, float dt, Instruments& I, int side, bool soft) {
  I.clock += dt; I.shaken += dt; if (b.flash > 3 && I.shaken > (soft ? 1.3f : .12f)) I.shaken = 0; const float t = I.clock + 3.7f * float(side), out = smooth((b.hp / kMaxHp - .22f) / .05f); float g;
  if (soft) g = .92f + .08f * std::sin(t * 2.4f), g *= 1 - .6f * smooth(I.shaken / .25f) * (1 - smooth((I.shaken - .35f) / .75f));
  else { auto chance = [](uint32_t n) { n = (n ^ 61) ^ (n >> 16); n *= 9; n ^= n >> 4; n *= 0x27d4eb2d; n ^= n >> 15; return float(n & 0xffff) / 65535.f; }; const uint32_t cell = uint32_t(t * 15) + uint32_t(side) * 7919u, slow = uint32_t(t / 5.3f) + uint32_t(side) * 131u; const float at = std::fmod(t, 5.3f) - 4.4f * chance(slow);
    g = .94f + .06f * std::sin(t * 7.1f); if (I.shaken < .75f && chance(cell) < .6f * (1 - I.shaken)) g *= .12f; if ((at > 0 && at < .07f) || (at > .16f && at < .30f)) g *= .15f; }
  I.lamp = .6f * g * out;
}
inline void drive(const Fighter& f, const BotState& b, float dt, Instruments& I, Pose& P, int side = 0, bool soft = false, float pressure = 0) {      // pressure 0..1: Brass's gauge as the rules count it
  if (f.name == "titan") weakLamp(b, dt, I, side, soft); else I.lamp = 1;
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
