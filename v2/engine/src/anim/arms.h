// Arms stay out of the robot's own body. The clips are made on one body; on a wide one a forearm dips into the chest.
// The elbow swings out round the line from shoulder to wrist, so the hand stays where the clip, the blow or the grip has it.
// What is left is given away by the hand itself, but never by a hand that is about to hit or that holds somebody.
// Picture only, the last layer on the pose. The body shapes come from the models (cook_shells.py -> clips/shell_<robot>.bin).
#pragma once
#include "anim/rig.h"
#include <algorithm>
#include <cstring>
#include <map>
namespace kb::anim {
using glm::ivec3;
struct LowPoint { int32_t bone; vec3 p; };
struct Shell {
  // Distance to the surface around one bone, rest pose, model axes; negative inside. 2 mm per step of the byte.
  struct Grid { int role = 0; vec3 min{0}; float step = 0; ivec3 n{0}; std::vector<int8_t> d;
    float at(vec3 p) const {
      vec3 q = (p - min) / step; if (q.x < 0 || q.y < 0 || q.z < 0 || q.x >= float(n.x - 1) || q.y >= float(n.y - 1) || q.z >= float(n.z - 1)) return .25f; ivec3 i(q); vec3 f = q - vec3(i);
      auto v = [&](int x, int y, int z) { return float(d[size_t(((i.z + z) * n.y + i.y + y) * n.x + i.x + x)]); }; auto row = [&](int y, int z) { return lerp(v(0, y, z), v(1, y, z), f.x); };
      return .002f * lerp(lerp(row(0, 0), row(1, 0), f.y), lerp(row(0, 1), row(1, 1), f.y), f.z);
    }
    vec3 out(vec3 p) const { const float e = step; vec3 g(at(p + vec3(e, 0, 0)) - at(p - vec3(e, 0, 0)), at(p + vec3(0, e, 0)) - at(p - vec3(0, e, 0)), at(p + vec3(0, 0, e)) - at(p - vec3(0, 0, e))); float l = glm::length(g); return l > 1e-5f ? g / l : vec3(1, 0, 0); }
  };
  std::vector<Grid> grids; std::vector<vec3> fore[2], hand[2];              // points on the metal of forearm and hand, rest pose
  std::vector<LowPoint> low;                                                // the ends of every bone, for the floor (floor.h)
};
struct SmallPoint { int16_t p[3]; }; struct SmallLow { int16_t bone, p[3]; };      // in the file: tenths of a millimetre
struct ShellHeader { char magic[4]; uint32_t robots; };
struct ShellEntry { char name[16]; uint32_t grids, fore[2], hand[2], low; };
struct ShellGrid { int32_t role; float min[3], step; int32_t n[3]; };
inline std::map<std::string, Shell> shells(const uint8_t* p, size_t size) {
  std::map<std::string, Shell> out; const uint8_t* end = p + size; auto take = [&](void* to, size_t n) { if (size_t(end - p) < n) return false; memcpy(to, p, n); p += n; return true; };
  ShellHeader h; if (!take(&h, sizeof h) || memcmp(h.magic, "KBS2", 4) || h.robots > 32) return out;
  for (uint32_t i = 0; i < h.robots; i++) {
    ShellEntry e; if (!take(&e, sizeof e) || e.grids > 8) return {}; e.name[15] = 0; Shell s;
    for (uint32_t g = 0; g < e.grids; g++) { ShellGrid q; if (!take(&q, sizeof q)) return {}; for (int n : q.n) if (n < 2 || n > 128) return {}; if (q.role < 0 || q.role >= Roles) return {}; Shell::Grid r; r.role = q.role; r.min = glm::make_vec3(q.min); r.step = q.step; r.n = glm::make_vec3(q.n); r.d.resize(size_t(q.n[0] * q.n[1] * q.n[2])); if (!take(r.d.data(), r.d.size())) return {}; s.grids.push_back(std::move(r)); }
    for (auto* v : {&s.fore[0], &s.fore[1], &s.hand[0], &s.hand[1]}) { uint32_t n = v == &s.fore[0] ? e.fore[0] : v == &s.fore[1] ? e.fore[1] : v == &s.hand[0] ? e.hand[0] : e.hand[1]; if (n > 4096) return {}; v->resize(n); for (auto& x : *v) { SmallPoint q; if (!take(&q, sizeof q)) return {}; x = vec3(q.p[0], q.p[1], q.p[2]) * 1e-4f; } }
    if (e.low > 8192) return {}; s.low.resize(e.low); for (auto& x : s.low) { SmallLow q; if (!take(&q, sizeof q) || q.bone < 0) return {}; x = {q.bone, vec3(q.p[0], q.p[1], q.p[2]) * 1e-4f}; }
    out[e.name] = std::move(s);
  }
  return out;
}
// One arm. swing: turn of the elbow, radians; push: way of the hand, model axes.
struct Clear {
  float swing = 0; vec3 push{0}; vec3 was[2]{}; bool had = false; float held = 0, saw = 0;      // held, saw: for the tests
  static constexpr float kFree = .008f, kSpan = 1.28f;
  struct Body { const Shell* shell; mat3 to[4]; vec3 from[4], rest[4]; int n = 0;
    Body(const Shell& sh, const Solve& s) : shell(&sh) { for (auto& g : sh.grids) if (n < 4) { to[n] = glm::transpose(glm::mat3_cast(s.delta(g.role))); from[n] = s.at(g.role); rest[n] = s.rig->restT[size_t(s.rig->id[g.role])]; n++; } }
    // How deep a point is, and in which bone's body.
    float depth(vec3 p, int* which = nullptr) const { float d = -1; for (int i = 0; i < n; i++) if (float e = -shell->grids[size_t(i)].at(to[i] * (p - from[i]) + rest[i]); e > d) { d = e; if (which) *which = i; } return d; }
    vec3 out(vec3 p, int i) const { return glm::transpose(to[i]) * shell->grids[size_t(i)].out(to[i] * (p - from[i]) + rest[i]); } };
  static void metal(const std::vector<vec3>& rest, const Solve& s, int role, std::vector<vec3>& out) { mat3 m = glm::mat3_cast(s.delta(role)); vec3 a = s.at(role), r = s.rig->restT[size_t(s.rig->id[role])]; out.clear(); for (vec3 p : rest) out.push_back(a + m * (p - r)); }
  static float deepest(const Body& b, const std::vector<vec3>& v, vec3* at = nullptr, int* which = nullptr) { float d = -1; for (vec3 p : v) { int w = 0; if (float e = b.depth(p, &w); e > d) { d = e; if (at) *at = p; if (which) *which = w; } } return d; }
  void flip() { had = false; swing = -swing; push.x = -push.x; }
  // on: this arm may be moved. hold: 1 the hand has to stay (contact, grip), 0 it may give way. ticks: since the last picture. sudden: no memory.
  void apply(Solve& s, const Shell& sh, int side, bool on, float hold, float ticks, bool sudden, float most = 2 * kSpan) {
    const Rig& r = *s.rig; const int o = side * kSide, U = r.id[UpperarmL + o], F = r.id[ForearmL + o], H = r.id[HandL + o]; const float k = r.hipHeight / .92f; static thread_local std::vector<vec3> fore, hand, all;
    const vec3 S = s.X[size_t(U)], wrist = s.X[size_t(H)]; held = on ? hold : -1; saw = 0; const float reach = glm::length(wrist - S); float want = 0; vec3 give(0); const Body body(sh, s);
    // Where the pose itself jumps (a hit takes him), the correction may jump along with it.
    const quat trunk = glm::conjugate(s.delta(Spine3)); const vec3 now[2] = {trunk * (s.X[size_t(F)] - s.at(Spine3)), trunk * (wrist - s.at(Spine3))}; const float leap = had ? glm::smoothstep(.04f, .16f, std::max(glm::distance(now[0], was[0]), glm::distance(now[1], was[1])) / k) : 0.f; was[0] = now[0]; was[1] = now[1]; had = true;
    if (on && reach > .05f) {
      metal(sh.fore[side], s, ForearmL + o, fore); const vec3 a = (wrist - S) / reach; const float outward = side ? 1.f : -1.f;
      auto cost = [&](float q) {                                          // millimetres; a turned elbow has its price, a lifted one a high price: a forearm that rests on the belly looks better than a wing
        const mat3 m = glm::mat3_cast(glm::angleAxis(q, a)); float d = -1; for (vec3 p : fore) d = std::max(d, body.depth(S + m * (p - S))); vec3 e = m * (s.X[size_t(F)] - S); float inward = std::max(0.f, -(e.z * outward - (s.X[size_t(F)] - S).z * outward)) / k, lift = std::max(0.f, e.y - (s.X[size_t(F)] - S).y) / k;
        return 1000 * std::max(0.f, d - kFree) + 9 * std::fabs(q) + 45 * q * q + 5 * std::fabs(q - swing) + 25 * inward + 450 * lift; };
      float best = cost(0); saw = best * .001f; if (best > 0 || std::fabs(swing) > .01f) { for (float q = -kSpan; q <= kSpan + .01f; q += .16f) if (float c = cost(q); c < best) best = c, want = q; for (float e = .08f; e > .01f; e *= .5f) for (float q : {want - e, want + e}) if (float c = cost(q); c < best) best = c, want = q; }
    }
    if (sudden) swing = want; else { float go = (want - swing) * lerp(1 - std::pow(.5f, ticks / .7f), 1.f, leap), m = .30f * ticks + most * leap; swing += std::clamp(go, -m, m); }
    if (std::fabs(swing) > .002f && reach > .05f) { const quat q = s.R[size_t(H)]; s.turn(U, glm::angleAxis(swing, (wrist - S) / reach)); s.place(H, q); }
    if (on && hold < 1) {
      Solve t = s; for (int n = 0; n < 8; n++) {      // what the elbow cannot do: the whole arm out of the body, the shortest way
        metal(sh.fore[side], t, ForearmL + o, all); metal(sh.hand[side], t, HandL + o, hand); all.insert(all.end(), hand.begin(), hand.end()); vec3 p; int w = 0; float d = deepest(body, all, &p, &w); if (d < kFree * 2) break;
        const float along = std::clamp(glm::dot(p - t.X[size_t(F)], t.X[size_t(H)] - t.X[size_t(F)]) / std::max(1e-4f, glm::dot(t.X[size_t(H)] - t.X[size_t(F)], t.X[size_t(H)] - t.X[size_t(F)])), .35f, 1.f); give += body.out(p, w) * ((d - kFree) / along); if (float l = glm::length(give); l > .11f * k) give *= .11f * k / l;
        t = s; t.limb(U, F, H, wrist + give); }
      give *= 1 - hold;
    }
    if (sudden) push = give; else { vec3 go = (give - push) * lerp(1 - std::pow(.5f, ticks / .8f), 1.f, leap); if (float l = glm::length(go), m = k * (.035f * std::max(ticks, .01f) + .32f * leap); l > m) go *= m / l; push += go; }
    if (hold >= 1) push = vec3(0); if (glm::length(push) > 5e-4f) s.limb(U, F, H, wrist + push);
  }
};
}  // namespace kb::anim
