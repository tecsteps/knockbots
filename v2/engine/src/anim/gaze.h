// Eyes and head on the opponent's real head: where it is drawn in this picture, whether he crouches, jumps, flies or lies.
// A layer on top of the clip: only the error between the head's own direction and the way to him is corrected, slowly
// enough that nodding and swaying of the clip stay. What the neck cannot do or has not done yet is left to the light in
// the optics (`eyes`), so the eyes go first and the head follows. Model axes: +X ahead, yaw round +Y, pitch up.
#pragma once
#include "anim/rig.h"
#include <algorithm>
namespace kb::anim {
// up, down, side: how far the head goes away from the chest (radians). neck: its share. late: ticks the head stays behind.
struct Neck_ { float up, down, side, neck, late; };
constexpr Neck_ kNecks[10] = {
  {.70f, .75f, 1.05f, .40f, 2.6f},   // volt
  {.75f, .80f, 1.15f, .45f, 2.2f},   // ronin
  {.85f, .85f, 1.25f, .45f, 2.0f},   // halo
  {.62f, .62f, .85f, .35f, 3.6f},    // titan: hardly a neck
  {.95f, 1.0f, 1.30f, .55f, 1.7f},   // viper
  {.90f, .90f, 1.30f, .45f, 1.6f},   // echo
  {.70f, .75f, 1.05f, .40f, 3.0f},   // frost
  {.75f, .80f, 1.10f, .50f, 2.6f},   // anubis
  {.65f, .62f, .92f, .35f, 3.3f},    // brass
  {.60f, .65f, .95f, .40f, 3.0f}};   // onyx
struct Gaze {
  vec2 turn{0}, eyes{0}; float w = 0;                                       // yaw and pitch added to the head, and left to the eyes; how much of it is on
  static vec2 angles(vec3 d) { return {std::atan2(-d.z, d.x), std::atan2(d.y, std::hypot(d.x, d.z))}; }
  static quat aim(vec2 a) { return glm::angleAxis(a.x, vec3(0, 1, 0)) * glm::angleAxis(a.y, vec3(0, 0, 1)); }
  static float wrap(float a) { return a - 2 * kPi * std::round(a / (2 * kPi)); }
  static vec3 eye(const Solve& s) { float k = s.rig->hipHeight / .92f; return s.at(Head) + s.delta(Head) * vec3(.10f * k, .11f * k, 0); }
  static vec3 skull(const Solve& s) { float k = s.rig->hipHeight / .92f; return s.at(Head) + s.delta(Head) * vec3(.03f * k, .11f * k, 0); }
  void reset() { turn = eyes = vec2(0); w = 0; }
  void flip() { turn.x = -turn.x; eyes.x = -eyes.x; }                         // the root's reflection turned over
  // to: the opponent's head in model axes. free: the pose leaves the head to the aim. awake: the eyes work. ticks: 0 in a hit stop. turning: comes round through the camera's side.
  void apply(Solve& s, const Neck_& n, vec3 to, bool free, bool awake, float ticks, bool turning, bool fresh) {
    auto step = [&](float t) { return fresh ? 1.f : 1 - std::pow(.5f, ticks / t); };
    w += (float(free) - w) * step(free ? 3.f : 1.2f);
    // Thrown on his back, head over heels: yaw and pitch turn over where a head looks straight up, so near there it stays with the body.
    const float up = saturate((std::min((s.delta(Spine3) * vec3(0, 1, 0)).y, (s.delta(Head) * vec3(0, 1, 0)).y) - .12f) / .55f), upright = up * up * (3 - 2 * up);
    const vec3 d = to - eye(s); const vec2 now = angles(s.delta(Head) * vec3(1, 0, 0)), chest = angles(s.delta(Spine3) * vec3(1, 0, 0)), want = angles(d);
    float side = wrap(want.x - chest.x); if (std::fabs(side) > 2.4f) side = turning ? 1.f : -1.f;      // behind him: over the shoulder that shows his face
    const vec2 can(chest.x + std::clamp(side, -n.side, n.side), chest.y * .5f + std::clamp(want.y - chest.y * .5f, -n.down, n.up));
    const float flat = saturate(std::hypot(d.x, d.z) / .35f);                 // right above or below him there is no side to look to
    vec2 miss(std::clamp(wrap(can.x - now.x), -1.4f, 1.4f) * flat, std::clamp(can.y - now.y, -1.1f, 1.1f)); 
    vec2 go = (miss * w * upright - turn) * step(n.late); if (float l = glm::length(go), most = .20f * std::max(ticks, .01f); !fresh && free && l > most) go *= most / l; turn += go;      // a head has weight
    if (const vec2 by = turn * upright; std::fabs(by.x) + std::fabs(by.y) > 1e-4f) { quat q = glm::normalize(aim(now + by) * glm::conjugate(aim(now))), a = exp(log(q) * n.neck); s.turn(s.rig->id[Neck], a); s.turn(s.rig->id[Head], glm::normalize(q * glm::conjugate(a))); }
    vec2 left(wrap(want.x - now.x - turn.x * upright) * flat, want.y - now.y - turn.y * upright); left = glm::clamp(left, vec2(-.6f), vec2(.6f)); eyes += (left * float(awake) - eyes) * step(.7f);
  }
};
}  // namespace kb::anim
