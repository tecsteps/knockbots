// The load of a throw rests on the thrower. The engine's arc is one height for all ten bodies; this fits the picture to the
// two that are there: up to the release the trunk lies on hands (hoist), back (shoulder) or soles (vault), then one clean
// arc down to the engine's own landing, on the engine's own tick. Made once per throw out of the two clips, picture only.
#pragma once
#include "anim/arms.h"
#include <algorithm>
namespace kb::anim {
struct Carry {
  static constexpr int kSlam = 24, kTop = 11;                             // frames of the victim: the slam; from here on it lies on the other one
  static constexpr int kDown = 30;                                        // a vault: the thrower is on his feet again
  bool on = false; float leave = 16, y[kSlam + 1] = {}, down[kDown] = {}, dx[kSlam + 1] = {}, dz[kSlam + 1] = {};
  // A body seen from the side: its upper or lower outline over x, bone by bone, in the lane where the two can touch.
  static inline bool fits = true;      // for the test
  struct Outline {
    static constexpr int kCells = 64; static constexpr float kCell = .05f; float v[kCells]; float x0 = 0;
    void clear(float mid, float to) { x0 = mid - kCell * kCells / 2; std::fill(v, v + kCells, to); }
    void bone(std::vector<vec2>& p, bool top) {                           // hull of one bone's outermost points
      if (p.size() < 2) return; const float s = top ? 1.f : -1.f; std::sort(p.begin(), p.end(), [](vec2 a, vec2 b) { return a.x < b.x || (a.x == b.x && a.y < b.y); }); std::vector<vec2> h;
      for (vec2 q : p) { while (h.size() > 1 && s * ((h.back().x - h[h.size() - 2].x) * (q.y - h[h.size() - 2].y) - (h.back().y - h[h.size() - 2].y) * (q.x - h[h.size() - 2].x)) >= 0) h.pop_back(); h.push_back(q); }
      for (size_t i = 0; i + 1 < h.size(); i++) for (int c = std::max(0, int(std::ceil((h[i].x - x0) / kCell))); c < kCells && x0 + float(c) * kCell <= h[i + 1].x; c++) { float u = (x0 + float(c) * kCell - h[i].x) / std::max(1e-5f, h[i + 1].x - h[i].x), at = lerp(h[i].y, h[i + 1].y, u); v[c] = top ? std::max(v[c], at) : std::min(v[c], at); }
    }
  };
  static void draw(const Solve& s, const Shell& sh, float x, float face, bool top, uint32_t bones, Outline& o) {      // bones: a bit per role
    const Rig& r = *s.rig; std::vector<vec2> p; int last = -1; mat3 m(1); bool take = false;
    auto done = [&] { o.bone(p, top); p.clear(); };
    for (auto& q : sh.low) { const size_t j = size_t(q.bone); if (q.bone != last) { done(); last = q.bone; take = false; for (int k = 0; k < Roles && k < 32; k++) take = take || ((bones >> k & 1) && r.id[k] == q.bone); if (take) m = glm::mat3_cast(s.R[j] * glm::conjugate(r.restR[j])); } if (!take) continue; vec3 w = s.X[j] + m * (q.p - r.restT[j]); if (std::fabs(w.z) < .34f) p.push_back({x + face * w.x, w.y}); }
    done();
  }
  // How high the upper body has to be drawn so that it touches the lower one; -1: they are not above each other.
  static float rest(const Outline& low, const Outline& high) { float y = -1; for (int c = 0; c < Outline::kCells; c++) if (low.v[c] > -1 && high.v[c] < 50) y = std::max(y, low.v[c] - high.v[c]); return y; }
  // Outlines are hulls, and a narrow body may pass between two feet: from there down until metal meets metal.
  static float meet(const Solve& a, const Shell& sa, uint32_t under, vec2 at, const Solve& b, const Shell& sb, uint32_t trunk, vec2 bt, float y) {      // at, bt: x and face
    const Solve* s[2] = {&a, &b}; const Shell* sh[2] = {&sa, &sb}; const vec2 w[2] = {at, bt}; const uint32_t mask[2] = {under, trunk}; struct Way { std::vector<vec3> p; const Shell::Grid* g; quat q; vec3 o; vec3 up; }; std::vector<Way> ways;
    for (int k = 0; k < 2; k++) { std::vector<vec3> p; const Rig& r = *s[k]->rig; for (auto& q : sh[k]->low) { bool take = false; for (int n = 0; n < Roles && n < 32; n++) take = take || ((mask[k] >> n & 1) && r.id[n] == q.bone); if (!take) continue; const size_t j = size_t(q.bone); vec3 x = s[k]->X[j] + s[k]->R[j] * glm::conjugate(r.restR[j]) * (q.p - r.restT[j]); p.push_back({(w[k].x + w[k].y * x.x - w[1 - k].x) * w[1 - k].y, x.y, x.z}); }      // in the other one's axes
      const Rig& o = *s[1 - k]->rig; for (auto& g : sh[1 - k]->grids) { if (!(mask[1 - k] >> g.role & 1)) continue; const size_t j = size_t(o.id[g.role]); quat q = o.restR[j] * glm::conjugate(s[1 - k]->R[j]); ways.push_back({{}, &g, q, o.restT[j], q * vec3(0, k ? 1.f : -1.f, 0)}); for (vec3 x : p) ways.back().p.push_back(q * (x - s[1 - k]->X[j]) + o.restT[j]); } }
    auto air = [&](float h) { float d = .25f; for (auto& W : ways) for (vec3 x : W.p) d = std::min(d, W.g->at(x + W.up * h)); return d; };
    for (int n = 0; n < 14; n++) { float d = air(y); if (d < .008f) break; y -= std::clamp(d * .8f, .01f, .05f); } return y;
  }
  // How far b has to move away from a (forward along a's face) until the two trunks are at most 5 cm in each other. They face each other, so that is forward for both.
  static float into(const Solve& a, const Shell& sa, vec2 at, const Solve& b, const Shell& sb, vec2 bt, float y, uint32_t bones) {
    const Solve* s[2] = {&a, &b}; const Shell* sh[2] = {&sa, &sb}; const vec2 w[2] = {at, bt}; const float up[2] = {0, y}; float push = 0;
    for (int k = 0; k < 2; k++) { const Rig &r = *s[k]->rig, &o = *s[1 - k]->rig; struct To { const Shell::Grid* g; mat3 q; vec3 x, t; }; std::vector<To> to; for (auto& g : sh[1 - k]->grids) { const size_t j = size_t(o.id[g.role]); to.push_back({&g, glm::mat3_cast(o.restR[j] * glm::conjugate(s[1 - k]->R[j])), s[1 - k]->X[j], o.restT[j]}); }
      int last = -1; bool take = false; mat3 m(1);
      for (auto& q : sh[k]->low) { const size_t j = size_t(q.bone); if (q.bone != last) { last = q.bone; take = false; for (int n = 0; n < Roles && n < 32; n++) take = take || ((bones >> n & 1) && r.id[n] == q.bone); if (take) m = glm::mat3_cast(s[k]->R[j] * glm::conjugate(r.restR[j])); } if (!take) continue;
        vec3 x = s[k]->X[j] + m * (q.p - r.restT[j]); x = vec3((w[k].x + w[k].y * x.x - w[1 - k].x) * w[1 - k].y, x.y + up[k] - up[1 - k], x.z);
        for (auto& t : to) while (push < .5f && t.g->at(t.q * (x + vec3(push, 0, 0) - t.x) + t.t) < -.05f) push += .04f; } }      // one push for all points: it only grows
    return push;
  }
  // How far b has to go along n, from where it is, until there is this much air between the two (negative: metal in metal). Points of a in the bodies of b, and of b (if any are named) in those of a.
  static float apart(const Solve& a, const Shell& sa, uint32_t ma, vec3 pa, vec3 fa, const Solve& b, const Shell& sb, uint32_t mb, vec3 pb, vec3 fb, vec3 n, float air, float most) {
    struct Way { const Shell::Grid* g; std::vector<vec3> p; vec3 up; }; std::vector<Way> ways; const Solve* s[2] = {&a, &b}; const Shell* sh[2] = {&sa, &sb}; const uint32_t m[2] = {ma, mb}; const vec3 at[2] = {pa, pb}, f[2] = {fa, fb};
    for (int k = 0; k < 2; k++) { const Rig &r = *s[k]->rig, &o = *s[1 - k]->rig; std::vector<vec3> p; for (auto& q : sh[k]->low) { bool take = false; for (int x = 0; x < Roles && x < 32; x++) take = take || ((m[k] >> x & 1) && r.id[x] == q.bone); if (!take) continue; const size_t j = size_t(q.bone); p.push_back(at[k] + f[k] * (s[k]->X[j] + s[k]->R[j] * glm::conjugate(r.restR[j]) * (q.p - r.restT[j]))); }
      if (p.empty()) continue; for (auto& g : sh[1 - k]->grids) { const size_t j = size_t(o.id[g.role]); const quat q = o.restR[j] * glm::conjugate(s[1 - k]->R[j]); ways.push_back({&g, {}, q * (f[1 - k] * n) * (k ? 1.f : -1.f)}); for (vec3 x : p) ways.back().p.push_back(q * (f[1 - k] * (x - at[1 - k]) - s[1 - k]->X[j]) + o.restT[j]); } }
    float t = 0; for (; t < most; t += .02f) { float d = .25f; for (auto& W : ways) for (vec3 x : W.p) d = std::min(d, W.g->at(x + W.up * t)); if (d >= air) break; } return t;
  }
  // Lifted in front of the chest and only then over the head: how far forward, frame by frame, evenly in and out again.
  void clear(const float* want, float dir) {
    float a[kTop + 1]; for (int f = 0; f <= kTop; f++) a[f] = want[f] * smooth(float(f) / 2); a[0] = a[kTop] = 0; for (int f = kTop - 1; f > 0; f--) a[f] = std::min(a[f], a[f + 1] + .18f); for (int f = 1; f < kTop; f++) a[f] = std::min(a[f], a[f - 1] + .15f);
    for (int n = 0; n < 1; n++) { float b[kTop + 1]; std::copy(a, a + kTop + 1, b); for (int f = 1; f < kTop; f++) a[f] = .25f * b[f - 1] + .5f * b[f] + .25f * b[f + 1]; } for (int f = 0; f <= kTop; f++) dx[f] += dir * a[f];
  }
  static float lowest(const Solve& s, const Shell& sh, uint32_t bones) {
    const Rig& r = *s.rig; float y = 9; int last = -1; bool take = false; quat m(1, 0, 0, 0);
    for (auto& q : sh.low) { const size_t j = size_t(q.bone); if (q.bone != last) { last = q.bone; take = false; for (int k = 0; k < Roles && k < 32; k++) take = take || ((bones >> k & 1) && r.id[k] == q.bone); m = s.R[j] * glm::conjugate(r.restR[j]); } if (take) y = std::min(y, (s.X[j] + m * (q.p - r.restT[j])).y); } return y;
  }
  // low: his lowest point per frame. Down to the floor while he lies; springing up he may leave it again. Without legs only up out of the floor.
  void settle(const float* low, bool legless) {
    for (int f = 0; f < kDown; f++) { float d = 0; if (low) { const float a = low[std::max(0, f - 1)], b = low[f], c = low[std::min(kDown - 1, f + 1)]; d = std::min(.25f * a + .5f * b + .25f * c, b + .01f); if (legless) d = std::min(d, 0.f); else d *= 1 - smooth((float(f) - 14) / 4); } down[f] = d; }
  }
  // The clip changes its axes at the change of sides and stops there for two frames: the hips go over in one even way.
  void way(const float* hip) { float a[kSlam + 1], b[kSlam + 1]; std::copy(hip, hip + kSlam + 1, a); for (int n = 0; n < 6; n++) { std::copy(a, a + kSlam + 1, b); for (int f = 6; f < 20; f++) a[f] = .25f * b[f - 1] + .5f * b[f] + .25f * b[f + 1]; } for (int f = 0; f <= kSlam; f++) dx[f] = a[f] - hip[f]; }
  float along(float f) const { f = std::clamp(f, 0.f, float(kSlam)); int i = std::min(kSlam - 1, int(f)); return lerp(dx[i], dx[i + 1], f - float(i)); }
  float aside(float f) const { f = std::clamp(f, 0.f, float(kSlam)); int i = std::min(kSlam - 1, int(f)); return lerp(dz[i], dz[i + 1], f - float(i)); }
  float sink(float f) const { if (f < 0 || f >= kDown - 1) return 0; int i = int(f); return lerp(down[i], down[i + 1], f - float(i)); }
  // at: height of rest per frame (-1 unknown), engine: the engine's arc, under: how far the trunk hangs below the root.
  void fit(const float at[kSlam + 1], const float engine[kSlam + 1], const float under[kSlam + 1], float release, bool legless) {
    on = true; leave = release; float h[kSlam + 1]; const int R = int(release); for (int f = 0; f <= kSlam; f++) h[f] = at[f];
    if (h[kTop] < 0) h[kTop] = engine[kTop]; for (int f = kTop + 1; f <= kSlam; f++) if (h[f] < 0) h[f] = h[f - 1];
    float s[kSlam + 1]; for (int n = 0; n < (legless ? 6 : 2); n++) { for (int f = kTop; f <= R; f++) s[f] = f == kTop ? h[f] : .25f * h[f - 1] + .5f * h[f] + .25f * h[f + 1]; for (int f = kTop; f <= R; f++) h[f] = legless ? s[f] : std::max(s[f], h[f] - .03f); }
    const float up = h[kTop] / std::max(.1f, engine[kTop]); for (int f = 0; f < kTop; f++) y[f] = engine[f] * up; for (int f = kTop; f <= R; f++) y[f] = h[f];
    const float T = float(kSlam - R), v = std::clamp(y[R] - y[R - 1], -.08f, .05f), g = 2 * (y[R] + v * T) / (T * T); for (int f = R; f <= kSlam; f++) { float t = float(f - R); y[f] = std::max(0.f, y[R] + v * t - g * t * t / 2); }
    for (int f = kTop; f < kSlam - 1; f++) y[f] = std::max(y[f], under[f]);
    if (legless) for (int n = 0; n < 4; n++) { std::copy(y, y + kSlam + 1, s); for (int f = kTop - 4; f < kSlam; f++) y[f] = .25f * s[f - 1] + .5f * s[f] + .25f * s[f + 1]; }      // over a thrower who has no legs left the arc is low
  }
  float height(float f) const { f = std::clamp(f, 0.f, float(kSlam)); int i = std::min(kSlam - 1, int(f)); return lerp(y[i], y[i + 1], f - float(i)); }
};
}  // namespace kb::anim
