// A hanging chain or cord: points of the same weight, held by the hook alone, with links of fixed length between them. Gravity, a little air, rubbing joints, contact with
// capsules and with the floor; nothing pulls it to its drawn shape. The model is the kind CHAIN of ui/app/loose.js. Steps are always 1/240 s, whatever the display does.
#pragma once
#include "core/math.h"
#include <algorithm>
#include <vector>
namespace kb::phys {
struct Capsule { vec3 a, d; float ra, rb; vec3 va{0}, vd{0}; };      // one end, way to the other end, radius at each; how fast the one end moves, and the other against it
struct Chain {
  static constexpr float kStep = 1 / 240.f, kGravity = 9.81f, kFloor = .02f, kSwing = 1.7f, kFast = 9.f;
  float air = .5f, rub = 3;                                           // a second: what the air takes, what the joints rub away. A cord: 2, 5
  std::vector<float> len{0}; std::vector<vec3> x{vec3(0)}, v{vec3(0)}, was, seen; std::vector<char> hit{0};     // [0] is the hook; was, seen: from the hook, one step ago and as drawn
  std::vector<std::vector<float>> thick;                              // [link][capsule], for the capsules that are thinner here than elsewhere (the first ones)
  int links() const { return int(len.size()) - 1; }
  void link(float l, std::vector<float> r) { len.push_back(l); x.push_back(vec3(0)); v.push_back(vec3(0)); hit.push_back(0); thick.push_back(std::move(r)); }
  // Lets it fall from its drawn place, heavily damped: the first picture shows it hanging.
  void settle(vec3 hook, vec3 way, const std::vector<Capsule>& body) { x[0] = hook; for (int i = 1; i <= links(); i++) x[i] = x[i - 1] + way * len[i]; for (auto& s : v) s = vec3(0); for (int i = 0; i < 360; i++) step(hook, way, body, true); keep(); show(hook, 1, body); }
  void move(vec3 d) { for (auto& p : x) p += d; }                     // placed anew, not moved
  void free(const std::vector<Capsule>& body) { for (int k = 0; k < 6; k++) { rods(); touch(body); } lay(body); }      // out of a body that is suddenly somewhere else
  void keep() { was.resize(x.size()); for (size_t i = 0; i < x.size(); i++) was[i] = x[i] - x[0]; }
  void step(vec3 hook, vec3 way, const std::vector<Capsule>& body, bool calm = false) {
    const float h = kStep, slow = std::exp(-h * (calm ? 6 : air)), stiff = 1 - std::exp(-h * (calm ? 8 : rub)); const int n = links();
    from_ = x; std::fill(hit.begin(), hit.end(), 0); const vec3 v0 = calm ? vec3(0) : (hook - x[0]) / h; x[0] = hook; v[0] = v0;
    float had = 0, has = 0, high = 0; for (int i = 1; i <= n; i++) had += .5f * glm::dot(v[i] - v0, v[i] - v0);      // seen from the hook
    for (int i = 1; i <= n; i++) { v[i].y -= kGravity * h; v[i] *= slow; v[i] += (v[i - 1] - v[i]) * stiff; x[i] += v[i] * h; }
    rods(); if (touch(body)) { for (int k = 0; k < 4; k++) { rods(); if (!touch(body)) break; } rods(); }
    bool met = false; if (vec3 d = x[1] - hook; glm::dot(d, way) < std::cos(kSwing) * glm::length(d)) { met = true;      // the eye lets the first link swing to every side, but not over the top
      vec3 a = glm::normalize(d), side = a - way * glm::dot(a, way); if (float l = glm::length(side); l > 1e-5f) x[1] = hook + (way * std::cos(kSwing) + side * (std::sin(kSwing) / l)) * len[1]; }
    const float shove = lay(body, v0);
    for (int i = 1; i <= n; i++) { met |= hit[i] != 0; vec3 q = (x[i] - from_[i]) / h - v0; if (hit[i] & 1) q *= kRubs; if (hit[i] & 2) q = (q + v0) * kDrags - v0; if (float l = glm::length(q); l > kFast) q *= kFast / l; v[i] = q; has += .5f * glm::dot(q, q); high += kGravity * (x[i].y - from_[i].y - v0.y * h); }
    if (!met) { for (int i = 1; i <= n; i++) v[i] += v0; return; }
    // A hook and a body at rest give nothing: what the chain has after the step it had before, in speed or in height. A body that moves gives what it has itself.
    const float most = std::max(0.f, had + shove - high), k = has > most ? std::sqrt(most / has) : 1; for (int i = 1; i <= n; i++) v[i] = v0 + v[i] * k;
  }
  // The picture lies between the last two steps, u of the way, on the hook and outside the body where they are now.
  void show(vec3 hook, float u, const std::vector<Capsule>& body) { seen.resize(x.size()); seen[0] = hook; for (int i = 1; i <= links(); i++) { vec3 a = glm::mix(was[i - 1], x[i - 1] - x[0], u), b = glm::mix(was[i], x[i] - x[0], u); float l = glm::length(b - a); seen[i] = seen[i - 1] + (l > 1e-6f ? (b - a) * (len[i] / l) : vec3(0, -len[i], 0)); } std::swap(x, seen); lay(body); std::swap(x, seen); }
 private:
  static constexpr float kRubs = .99f, kDrags = .95f;                 // what a link keeps of its speed in one step on a body, on the floor
  std::vector<vec3> from_, n_; std::vector<float> c_, e_;
  // All links back to their length at once: the pull along every link from one system of equations, so a long chain is as stiff as a short one.
  void rods() {
    const int n = links(); n_.resize(n + 1); c_.resize(n + 1); e_.resize(n + 1);
    for (int k = 0; k < 2; k++) {
      for (int i = 1; i <= n; i++) { vec3 d = x[i] - x[i - 1]; float l = glm::length(d); n_[i] = l > 1e-6f ? d / l : vec3(0, -1, 0); c_[i] = l - len[i]; }
      for (int i = 1; i <= n; i++) { float w = i > 1 ? 2.f : 1.f; if (i > 1) { const float o = -glm::dot(n_[i - 1], n_[i]); w -= o * e_[i - 1]; c_[i] -= o * c_[i - 1]; } c_[i] /= w; e_[i] = i < n ? -glm::dot(n_[i], n_[i + 1]) / w : 0; }
      for (int i = n - 1; i >= 1; i--) c_[i] -= e_[i] * c_[i + 1];
      for (int i = 1; i <= n; i++) x[i] += n_[i] * -c_[i] + (i < n ? n_[i + 1] * c_[i + 1] : vec3(0));
    }
  }
  // The end of a step, link by link from the hook: right length, and turned about its upper end until its lower end is out of the body and above the floor. Returns the energy of the bodies it met.
  float lay(const std::vector<Capsule>& body, vec3 v0 = vec3(0)) {
    float shove = 0; for (int i = 1; i <= links(); i++) { vec3 d = x[i] - x[i - 1]; float l = glm::length(d); d = l > 1e-6f ? d / l : vec3(0, -1, 0); auto& r = thick[i - 1];
      auto turn = [&](vec3 m, float e) { vec3 t = m - d * glm::dot(m, d); if (float q = glm::dot(t, t); q > .02f) d = glm::normalize(d * len[i] + t * std::min(e / q, .5f * len[i] / std::sqrt(q))); };
      for (int k = 0; k < 12; k++) { bool clear = true; for (size_t c = 0; c < body.size(); c++) if (vec3 m; float e = in(body[c], c < r.size() ? r[c] : -1, x[i - 1] + d * len[i], m)) { hit[i] |= 1; if (e > 1e-5f) turn(m, e), clear = false; }
        if (float e = kFloor - x[i - 1].y - d.y * len[i]; e > 1e-6f) { hit[i] |= 2; turn(vec3(0, 1, 0), e); clear = false; } if (clear) break; }
      x[i] = x[i - 1] + d * len[i];
      if (hit[i] & 1) for (size_t c = 0; c < body.size(); c++) { const Capsule& b = body[c]; vec3 m; if (in(b, (c < r.size() ? r[c] : b.ra) + .01f, x[i], m)) { vec3 s = b.va + b.vd * .5f - v0; shove += glm::dot(s, s) + .25f * glm::dot(b.vd, b.vd); } } }
    return shove;
  }
  // How deep a point is in a capsule, and the way out. w: its radius, below 0 the capsule's own.
  static float in(const Capsule& b, float w, vec3 p, vec3& m) { vec3 o = p - b.a; const float u = saturate(glm::dot(o, b.d) / std::max(1e-6f, glm::dot(b.d, b.d))); if (w < 0) w = b.ra + (b.rb - b.ra) * u; o -= b.d * u; const float q = glm::dot(o, o); if (q >= w * w || q < 1e-10f) return 0; const float l = std::sqrt(q); m = o / l; return w - l; }
  bool touch(const std::vector<Capsule>& body) {
    bool any = false; for (int i = 1; i <= links(); i++) { auto& r = thick[i - 1];
      for (size_t c = 0; c < body.size(); c++) if (vec3 m; float e = in(body[c], c < r.size() ? r[c] : -1, x[i], m)) { x[i] += m * e; hit[i] |= 1; any = true; }
      if (x[i].y < kFloor) { x[i].y = kFloor; hit[i] |= 2; any = true; } }
    return any;
  }
};
}  // namespace kb::phys
