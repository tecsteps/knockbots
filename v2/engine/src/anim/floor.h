// Nothing goes through the floor: toes, hands, blades and backs of the real bodies, whatever clip, size or missing leg.
// Toes and hands bend first, then the limb gives, last the whole body rises. And soles that touch while he goes down grip.
// Picture only, after the arms. Uses the ends of every bone from clips/shell_<robot>.bin.
#pragma once
#include "anim/arms.h"
namespace kb::anim {
struct Floor {
  enum Part : uint8_t { Trunk, Upper, Toe, Foot, Hand, Fore }; struct Kind { Part part = Trunk; int8_t side = 0; };      // side of an upper arm: 2, 3
  std::vector<Kind> kind; float up = 0; vec2 grip[2]{}; vec3 sole[2]{}; bool touched[2] = {}, had = false;
  void reset() { up = 0; had = false; for (int f = 0; f < 2; f++) grip[f] = vec2(0), touched[f] = false; }
  void flip() { std::swap(grip[0], grip[1]); std::swap(touched[0], touched[1]); for (auto& g : grip) g.x = -g.x; had = false; }
  void setup(const Rig& r) {
    kind.assign(r.bones.size(), {}); for (size_t j = 0; j < r.bones.size(); j++) for (int b = int(j); b >= 0; b = r.bones[size_t(b)].parent) {
      bool found = true; for (int s = 0; s < 2; s++) {
        const int o = s * kSide; const int8_t h = int8_t(s); found = true;
        if (b == r.id[ToeL + o]) kind[j] = {Toe, h}; else if (b == r.id[FootL + o]) kind[j] = {Foot, h}; else if (b == r.id[ShinL + o] || b == r.id[ThighL + o]) kind[j] = {Upper, h};
        else if (b == r.id[HandL + o]) kind[j] = {Hand, h}; else if (b == r.id[ForearmL + o]) kind[j] = {Fore, h}; else if (b == r.id[UpperarmL + o]) kind[j] = {Upper, int8_t(2 + s)}; else found = false;
        if (found) break; }
      if (found) break; }
  }
  static inline bool grips = true;      // for the test
  struct Low { float d = 0; vec3 p{0}; };
  // floor: its height in model axes. hold: this hand is hitting or holding. falls: he is going down. root: his place in the arena, model axes.
  void apply(Solve& s, const Shell& sh, float floor, const bool goneLeg[2], const bool goneArm[2], const float hold[2], bool falls, float root, float ticks) {
    const Rig& r = *s.rig; if (kind.size() != r.bones.size()) setup(r); const float k = r.hipHeight / .92f; constexpr float kSkin = .004f;
    auto lowest = [&](auto&& take) { Low w; int last = -1; mat3 m(1); for (auto& q : sh.low) { const size_t j = size_t(q.bone); if (j >= kind.size() || !take(kind[j])) continue; if (q.bone != last) m = glm::mat3_cast(s.R[j] * glm::conjugate(r.restR[j])), last = q.bone; vec3 x = s.X[j] + m * (q.p - r.restT[j]); if (floor - x.y > w.d) w.d = floor - x.y, w.p = x; } return w; };
    // A joint bends until its deepest end is out: about the level axis across the way to it.
    auto bend = [&](int role, Part part, int side, float most) {
      float used = 0; for (int n = 0; n < 4; n++) { Low w = lowest([&](Kind q) { return q.part == part && q.side == side; }); if (w.d < kSkin) return; vec3 o = s.at(role), a(w.p.x - o.x, 0, w.p.z - o.z); float l = glm::length(a); if (l < .02f * k) return;
        float q = std::min(std::atan2(w.d, l) * 1.15f, most - used); if (q < .003f) return; used += q; s.turn(r.id[role], glm::angleAxis(q, glm::normalize(glm::cross(a, vec3(0, 1, 0))))); } };
    for (int f = 0; f < 2; f++) if (!goneLeg[f]) {
      const int o = f * kSide; bend(ToeL + o, Toe, f, .9f); if (Low w = lowest([&](Kind q) { return (q.part == Toe || q.part == Foot) && q.side == f; }); w.d > kSkin) s.limb(r.id[ThighL + o], r.id[ShinL + o], r.id[FootL + o], s.at(FootL + o) + vec3(0, w.d - kSkin * .5f, 0)); }
    // Going down, a sole that touches keeps its place under him instead of sliding along with a leg made for another body.
    for (int f = 0; f < 2; f++) {
      const int o = f * kSide; const vec3 p = s.at(ToeL + o) + vec3(root, 0, 0); float y = 1; if (falls) for (auto& q : sh.low) if (const size_t j = size_t(q.bone); j < kind.size() && (kind[j].part == Toe || kind[j].part == Foot) && kind[j].side == f) y = std::min(y, (s.X[j] + (s.R[j] * glm::conjugate(r.restR[j])) * (q.p - r.restT[j])).y - floor);
      const bool touch = grips && falls && !goneLeg[f] && y < .010f; if (touch && touched[f] && had) grip[f] -= vec2(p.x - sole[f].x, p.z - sole[f].z) * .85f; else grip[f] *= std::pow(.5f, ticks / 4); if (float l = glm::length(grip[f]); l > .16f * k) grip[f] *= .16f * k / l;
      sole[f] = p; touched[f] = touch; if (!goneLeg[f] && glm::length(grip[f]) > 5e-4f) s.limb(r.id[ThighL + o], r.id[ShinL + o], r.id[FootL + o], s.at(FootL + o) + vec3(grip[f].x, 0, grip[f].y));
    }
    { Low w = lowest([&](Kind q) { return q.part == Trunk || (q.part == Upper && q.side < 2 && !goneLeg[q.side]); }); const float want = w.d > kSkin ? w.d - kSkin * .5f : 0; up = want > up ? want : up + (want - up) * (1 - std::pow(.5f, ticks / 3)); if (up > 1e-4f) for (auto& x : s.X) x.y += up; }
    for (int h = 0; h < 2; h++) if (!goneArm[h] && hold[h] < 1) {
      const int o = h * kSide, U = r.id[UpperarmL + o], F = r.id[ForearmL + o], H = r.id[HandL + o]; const quat was = s.R[size_t(H)]; bend(HandL + o, Hand, h, 1.1f); if (hold[h] > 0) s.place(H, nlerp(s.R[size_t(H)], was, hold[h]));
      for (int n = 0; n < 5; n++) {
        Low w = lowest([&](Kind q) { return ((q.part == Hand || q.part == Fore) && q.side == h) || (q.part == Upper && q.side == 2 + h); }); if (w.d < kSkin) break; const vec3 S = s.X[size_t(U)], E = s.X[size_t(F)], W = s.X[size_t(H)]; const float along = glm::dot(w.p - E, W - E) / std::max(1e-4f, glm::dot(W - E, W - E));
        if (along > .35f) { s.limb(U, F, H, W + vec3(0, (w.d - kSkin * .5f) / std::min(1.f, along) * (1 - hold[h]), 0)); continue; }
        const vec3 a = glm::normalize(W - S); const float rise = glm::cross(a, E - S).y; if (std::fabs(rise) < .02f * k) break;      // the elbow: round the line from shoulder to wrist
        const quat keep = s.R[size_t(H)]; s.turn(U, glm::angleAxis(std::clamp(w.d / rise, -.35f, .35f) * (1 - hold[h]), a)); s.place(H, keep); }
    }
    had = true;
  }
};
}  // namespace kb::anim
