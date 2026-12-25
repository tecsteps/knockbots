#include "physics/pieces.h"
#include "physics/hulls.h"
#include <algorithm>
namespace kb::phys {
const char* const kModule[Parts] = {"arm_L", "arm_R", "leg_L", "leg_R", "head", "pauldron_L", "pauldron_R", "shin_L", "shin_R"};
const char* const kBone[Parts] = {"upperarm_L", "upperarm_R", "thigh_L", "thigh_R", "head", "pauldron_L", "pauldron_R", "shin_L", "shin_R"};
uint32_t lost(const FightState& g, int i) {
  auto& w = g.wear[i]; auto& p = g.parts[i]; uint32_t b = 0; auto on = [&](bool c, int part) { if (c) b |= 1u << part; };
  on(w.left >= 28, ArmL); on(w.right >= 28, ArmR); on(p.lead >= 32, LegL); on(p.rear >= 32, LegR); on(p.head >= 32, HeadPart); on(w.left >= 13, PauldronL); on(w.right >= 13, PauldronR); on(w.legs >= 26, ShinL); on(w.legs >= 26, ShinR); return b;
}
std::vector<Mark> outline(int robot, int part, vec3 lo, vec3 hi) {
  static constexpr const char* limb[2][4] = {{"upperarm", "forearm", "hand", ""}, {"thigh", "shin", "foot", "toe"}}; std::vector<Mark> o; if (robot < 0 || robot >= 10) return o; const HullPart& h = kHullParts[robot * Parts + part]; if (!h.count) return o;
  auto name = [&](int b) { return part < HeadPart ? limb[part >= LegL][b] + std::string(part & 1 ? "_R" : "_L") : std::string(kBone[part]); }; auto place = [&](const uint8_t* q) { return lo + (hi - lo) * vec3(q[0], q[1], q[2]) / 255.f; };
  for (int i = 0; i < h.count; i++) { const uint8_t* q = kHullPoints[h.first + i]; o.push_back({name(q[0]), place(q + 1)}); } o.push_back({name(part < HeadPart ? 1 : 0), place(h.centre)}); return o;
}
std::vector<Mark> farPoints(int robot) { std::vector<Mark> o; for (auto& f : kFar) if (f.robot == robot) for (auto& p : f.p) o.push_back({f.bone, vec3(p[0], p[1], p[2]) * .01f}); return o; }
std::vector<Ball> shape(const std::vector<anim::Bone>& bones, const std::vector<mat4>& bind, const std::vector<mat4>& world, int part, vec3 lo, vec3 hi, int robot) {
  if (auto marks = robot >= 0 && lo.x < hi.x ? outline(robot, part, lo, hi) : std::vector<Mark>(); !marks.empty()) {      // the real outline of the finished model: rim, dome, plates, knuckles
    const vec3 c = marks.back().p; constexpr float r = .010f; std::vector<Ball> o; bool whole = true;
    for (auto& m : marks) {
      size_t j = 0; while (j < bones.size() && bones[j].name != m.bone) j++; if (j == bones.size()) { whole = false; break; } const bool middle = &m == &marks.back(); vec3 p = m.p, in = c - p; if (float l = glm::length(in); l > r) p += in * (r / l);
      o.push_back({vec3(world[j] * glm::inverse(bind[j]) * vec4(p, 1)), middle ? r * .5f : r, middle ? 2 * float(marks.size()) * r * r * r : 0.f});      // the metal between the points never touches, it only weighs
    }
    if (whole) return o;
  }
  std::vector<Ball> o; auto find = [&](std::string n) { for (size_t i = 0; i < bones.size(); i++) if (bones[i].name == n) return int(i); return -1; }; const std::string s = part == HeadPart ? "" : std::string("_") + kModule[part][std::string_view(kModule[part]).size() - 1];
  auto at = [&](int j) { return vec3(world[size_t(j)][3]); }; int thigh = find("thigh_L"); const float k = thigh >= 0 ? bind[size_t(thigh)][3].y / .9f : 1;
  auto rod = [&](const char* a, const char* b, float r0, float r1, int n) { int i = find(a + s), j = find(b + s); if (i < 0 || j < 0) return; for (int q = 0; q < n; q++) { float u = float(q) / float(n); o.push_back({glm::mix(at(i), at(j), u), glm::mix(r0, r1, u) * k}); } };
  if (part == ArmL || part == ArmR) { rod("upperarm", "forearm", .075f, .06f, 3); rod("forearm", "hand", .065f, .05f, 3); int h = find("hand" + s), f = find("middle_01" + s); if (h >= 0) { o.push_back({at(h), .05f * k}); vec3 d = f >= 0 ? at(f) - at(h) : vec3(0); o.push_back({at(h) + d, .055f * k}); } }
  else if (part == LegL || part == LegR) {
    rod("thigh", "shin", .095f, .07f, 3); rod("shin", "foot", .075f, .055f, 3); int f = find("foot" + s), t = find("toe" + s);
    if (f >= 0 && t >= 0) { mat4 M = world[size_t(t)] * glm::inverse(bind[size_t(t)]), H = world[size_t(f)] * glm::inverse(bind[size_t(f)]); vec3 b = vec3(bind[size_t(t)][3]), a = vec3(bind[size_t(f)][3]); for (float z : {-.03f, .03f}) { o.push_back({vec3(M * vec4(b + vec3(.05f, .0f, z) * k, 1)), .032f * k}); o.push_back({vec3(H * vec4(vec3(a.x - .05f * k, b.y, a.z + z * k), 1)), .032f * k}); } }
  } else {                                               // shells: the corners and faces of the module's box
    int j = find(kBone[part]); if (j < 0) return o; mat4 M = world[size_t(j)] * glm::inverse(bind[size_t(j)]); vec3 c = bind[size_t(j)][3];
    if (lo.x > hi.x) { vec3 h = part == HeadPart ? vec3(.10f, .13f, .08f) : part <= PauldronR ? vec3(.10f, .08f, .08f) : vec3(.05f, .16f, .05f); if (part == HeadPart) c.y += .11f * k; else if (part >= ShinL) c.y -= .2f * k; lo = c - h * k; hi = c + h * k; }
    vec3 m = (lo + hi) * .5f, h = (hi - lo) * .5f; float r = std::clamp(.55f * std::min({h.x, h.y, h.z}), .012f, .06f); h -= r; for (int q = 0; q < 8; q++) o.push_back({vec3(M * vec4(m + h * .85f * vec3(q & 1 ? 1 : -1, q & 2 ? 1 : -1, q & 4 ? 1 : -1), 1)), r}); for (int a = 0; a < 3; a++) for (float g : {-1.f, 1.f}) { vec3 d(0); d[a] = g * h[a]; o.push_back({vec3(M * vec4(m + d, 1)), r}); }
  }
  return o;
}
Launch launch(const FightState& g, int side, int part, vec3 from, vec3 body) {
  uint32_t seed = uint32_t(g.ticks) * 73856093u ^ uint32_t(side + 1) * 19349663u ^ uint32_t(part + 1) * 83492791u; auto rnd = [&] { seed ^= seed << 13; seed ^= seed >> 17; seed ^= seed << 5; return float(seed & 0xffff) / 65535.f; };
  const bool armour = part >= PauldronL; float away = g.bot[side].x >= g.bot[1 - side].x ? 1.f : -1.f, up = (armour ? 1.7f : part == HeadPart ? 4.4f : part >= LegL && part <= LegR ? 2.6f : 3.6f) + 1.2f * rnd(), out = (armour ? 4.2f : 1.8f) + 1.4f * rnd();
  float T = (up + std::sqrt(up * up + 40 * std::max(0.f, from.y - .1f))) / 20, z = -.95f - .55f * rnd(), x = std::clamp(from.x + away * out * T, -5.f, 5.f);   // where it comes down
  Launch l; l.v = vec3((x - from.x) / T + .25f * std::clamp(body.x, -6.f, 6.f), up, (z - from.z) / T); l.spin = vec3(6 * rnd() - 3, 5 * rnd() - 2.5f, -away * (5 + 7 * rnd())) * (armour ? 1.5f : 1.f); return l;
}
}  // namespace kb::phys
