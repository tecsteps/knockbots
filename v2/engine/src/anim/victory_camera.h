// The picture while a winner performs: one calm move in towards him, then he stays in the middle until the
// next round. Takes over from the fight camera where that stands, so there is no cut. Keys: victory.h, Shot.
#pragma once
#include "anim/victory.h"
#include "render/renderer.h"
namespace kb::anim::victory {
class Lens {
  Camera from_; bool on_ = false; float t_ = 0;
 public:
  void reset() { on_ = false; }
  // f: frames since the move began. low: how much lower he is than his model (sitting without legs). lens: vertical field of view, radians.
  void frame(Camera& c, const std::vector<Shot>& keys, float f, float x, float face, float low, float ratio) {
    if (keys.empty()) return; if (!on_) on_ = true, from_ = c; constexpr float lens = .50f, kIn = 34;     // the move in takes a good second
    Shot s = at(keys, f); s.dist = std::max(s.dist, 1.75f / (2 * std::tan(lens / 2) * ratio)); float a = glm::radians(s.yaw) * face; vec3 to(x + face * s.aside, s.height - low, 0); to -= vec3(std::cos(a), 0, -std::sin(a)) * (.17f * saturate((ratio - 1.2f) / .4f) * s.dist * std::tan(lens / 2) * ratio); /* the result stands on the left, he on the right of it */ vec3 eye = to + vec3(std::sin(a), 0, std::cos(a)) * s.dist; eye.y = std::max(.35f, s.eye - low * .7f);
    float u = saturate(f / kIn); u = u * u * u * (10 + u * (6 * u - 15)); bool cut = c.cut;
    // Round the target, not straight through: distance and angle move separately.
    vec3 d0 = from_.eye - from_.target, d1 = eye - to; float y0 = std::atan2(d0.x, d0.z), y1 = std::atan2(d1.x, d1.z), r = glm::mix(std::hypot(d0.x, d0.z), std::hypot(d1.x, d1.z), u), y = glm::mix(y0, y1, u);
    c.target = glm::mix(from_.target, to, u); c.eye = c.target + vec3(r * std::sin(y), glm::mix(d0.y, d1.y, u), r * std::cos(y)); c.fovy = glm::mix(from_.fovy, lens, u); c.roll = 0; c.cut = cut;
  }
};
}  // namespace kb::anim::victory
