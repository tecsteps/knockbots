#include "physics/bodies.h"
#include <algorithm>
namespace kb::phys {
namespace { constexpr float kStep = 1 / 120.f, kGravity = 20, kBounce = .28f, kFriction = .6f; }
int Bodies::add(std::vector<Ball> balls, vec3 v, vec3 spin) {
  if (balls.empty()) return -1; Body b; float m = 0; vec3 c(0); for (auto& s : balls) { if (s.m <= 0) s.m = s.r * s.r * s.r; float k = s.m; m += k; c += s.p * k; } c /= m; mat3 I(0);
  for (auto& s : balls) { s.p -= c; float k = s.m / m, d = glm::dot(s.p, s.p) + .4f * s.r * s.r; for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) I[i][j] += k * ((i == j ? d : 0) - s.p[i] * s.p[j]); }
  b.invI = glm::inverse(I); b.balls = std::move(balls); b.x0 = b.x = b.px = c; b.v = v; b.w = spin; int at = int(body_.size()); if (at >= kMax) { at = 0; for (int i = 1; i < kMax; i++) if (body_[size_t(i)].asleep && !body_[size_t(at)].asleep) at = i; body_[size_t(at)] = std::move(b); } else body_.push_back(std::move(b)); return at;
}
void Bodies::step(float dt, const std::vector<Ball>& pushers) { acc_ += std::clamp(dt, 0.f, .1f); while (acc_ >= kStep) { acc_ -= kStep; for (auto& b : body_) tick(b, kStep, pushers); } }
void Bodies::tick(Body& b, float h, const std::vector<Ball>& pushers) {
  b.px = b.x; b.pq = b.q;
  if (b.behind) for (auto& p : pushers) for (auto& s : b.balls) { vec3 c = b.x + b.q * s.p, d = c - p.p; d.y = 0; float l = glm::length(d), r = p.r + s.r; if (l < r && std::fabs(c.y - p.p.y) < r) { vec3 n = l > 1e-3f ? d / l : vec3(0, 0, -1); n = glm::normalize(n + vec3(0, 0, -.8f)); float a = glm::dot(b.v, n); if (a < 1.6f) b.v += n * (1.6f - a) * .35f, b.asleep = false, b.calm = b.down = 0; } }
  if (b.asleep) return;
  b.v.y -= kGravity * h; b.v *= 1 - .05f * h; b.w *= 1 - .4f * h; if (float w = glm::length(b.w); w > 30) b.w *= 30 / w;
  if (b.x.z < limits.front - .05f) b.behind = true;
  mat3 R = glm::mat3_cast(b.q), J = R * b.invI * glm::transpose(R);
  // Contacts with the floor. The limits at the sides are no walls anybody sees: they turn the whole piece back, so nothing ever leans on them.
  struct Contact { vec3 r, n; float depth, push, bounce; float in = 0; vec2 slip{0}; }; Contact c[48]; int n = 0; const vec3 N[5] = {{0, 1, 0}, {1, 0, 0}, {-1, 0, 0}, {0, 0, 1}, {0, 0, -1}}; const float D[5] = {0, -limits.x, -limits.x, limits.back, -limits.front};
  float out[5] = {}; for (auto& s : b.balls) { vec3 r = R * s.p, p = b.x + r; for (int k = 1; k < (b.behind ? 5 : 4); k++) out[k] = std::max(out[k], D[k] + s.r - glm::dot(p, N[k])); float d = p.y - s.r; if (d < .004f && n < 48) { vec3 a = r - N[0] * s.r; float vn = glm::dot(b.v + glm::cross(b.w, a), N[0]); c[n++] = {a, N[0], -d, 0, vn < -.7f ? -kBounce * vn : 0.f}; b.hit = std::max(b.hit, -vn); } }
  for (int k = 1; k < 5; k++) if (out[k] > 0) { float vn = glm::dot(b.v, N[k]); if (vn < 0) b.v -= N[k] * vn * (vn < -.7f ? 1 + kBounce : 1.f); b.x += N[k] * std::min(out[k] * .06f, .010f); }
  for (int it = 0; it < 8 && n; it++) for (int i = 0; i < n; i++) {
    auto& k = c[i]; vec3 rn = glm::cross(k.r, k.n); float m = 1 / (1 + glm::dot(rn, J * rn)), vn = glm::dot(b.v + glm::cross(b.w, k.r), k.n), dj = (k.bounce + std::min(0.f, k.depth) / h - vn) * m, was = k.in; k.in = std::max(0.f, was + dj); dj = k.in - was; b.v += k.n * dj; b.w += J * (rn * dj);
    vec3 t0 = std::fabs(k.n.y) > .5f ? vec3(1, 0, 0) : vec3(0, 1, 0), t1 = glm::cross(k.n, t0); for (int q = 0; q < 2; q++) { vec3 t = q ? t1 : t0, rt = glm::cross(k.r, t); float mt = 1 / (1 + glm::dot(rt, J * rt)), jt = -glm::dot(b.v + glm::cross(b.w, k.r), t) * mt, lim = kFriction * k.in, w0 = k.slip[q]; k.slip[q] = std::clamp(w0 + jt, -lim, lim); jt = k.slip[q] - w0; b.v += t * jt; b.w += J * (rt * jt); }
  }
  bool floor = false; float deep = 0; int side = -1; for (int i = 0; i < n; i++) { floor |= c[i].n.y > .5f; if (c[i].depth > deep) deep = c[i].depth, side = i; }
  if (floor) { b.w *= 1 - std::min(.9f, 3.f * h); b.v.x *= 1 - .8f * h; b.v.z *= 1 - .8f * h; }                 // rolling resistance: machined shells are not balls
  b.x += b.v * h; if (side >= 0) for (int i = 0; i < n; i++) if (float over = c[i].depth - .002f; over > 0) b.x += c[i].n * (over * .25f / float(n) + (i == side ? over * .25f : 0));
  float w = glm::length(b.w); if (w > 1e-5f) b.q = glm::normalize(glm::angleAxis(w * h, b.w / w) * b.q);
  // Rest only on something that carries: the centre of mass has to stand over the area between the contacts. If it does not, the piece is balancing
  // and gets a small push the way it leans. After six seconds on the floor it is held for good, so nothing trembles for ever.
  if (!floor) { b.calm = 0; return; }
  b.down++; if (b.down > 360) { float hold = std::min(1.f, float(b.down - 360) / 360) * 8 * h; b.w *= 1 - hold; b.v.x *= 1 - hold; b.v.z *= 1 - hold; }
  if (glm::length(b.v) < .09f && w < .35f) {
    float least = 9; vec3 lean(1, 0, 0); for (int k = 0; k < 16; k++) { float a = float(k) * kPi / 8; vec3 u(std::cos(a), 0, std::sin(a)); float far = -9; for (int i = 0; i < n; i++) if (c[i].depth > -.004f) far = std::max(far, glm::dot(c[i].r, u)); if (far < least) least = far, lean = u; }
    if (least > .006f || b.down > 720) { if (++b.calm > 40) b.asleep = true, b.v = b.w = vec3(0), b.px = b.x, b.pq = b.q; } else { b.calm = 0; b.w += glm::cross(vec3(0, 1, 0), lean) * (2.5f * h); }
  } else b.calm = 0;
}
mat4 Bodies::motion(int i) const {
  auto& b = body_[size_t(i)]; float u = saturate(acc_ / kStep); vec3 x = glm::mix(b.px, b.x, u); quat q = glm::normalize(glm::dot(b.pq, b.q) < 0 ? -b.pq * (1 - u) + b.q * u : b.pq * (1 - u) + b.q * u); return glm::translate(mat4(1), x) * glm::mat4_cast(q) * glm::translate(mat4(1), -b.x0);
}
}  // namespace kb::phys
