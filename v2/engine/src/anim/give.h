// Two solid robots at arm's length: where a forearm, a fist or a shin would sink into the other one, it gives way.
// Picture only, after everything else is solved: contact points, reach and the state stay what they are.
#pragma once
#include "anim/rig.h"
#include <algorithm>
namespace kb::anim::give {
struct Rod { vec3 a, b; float r; };
// Closest points of two segments (Ericson): parameters along both.
inline vec2 closest(const Rod& p, const Rod& q) {
  vec3 d = p.b - p.a, e = q.b - q.a, w = p.a - q.a; float a = glm::dot(d, d), c = glm::dot(e, e), f = glm::dot(e, w), g = glm::dot(d, w), b = glm::dot(d, e), s = 0, t = 0;
  if (a < 1e-8f && c < 1e-8f) return {0, 0}; if (a < 1e-8f) return {0, saturate(f / c)}; if (c < 1e-8f) return {saturate(-g / a), 0};
  float den = a * c - b * b; s = den > 1e-8f ? saturate((b * f - g * c) / den) : .5f; t = (b * s + f) / c; if (t < 0) t = 0, s = saturate(-g / a); else if (t > 1) t = 1, s = saturate((b - g) / a); return {s, t};
}
// How deep p is inside q, and the way out for p.
inline float depth(const Rod& p, const Rod& q, vec3 fallback, vec3& out, float* where = nullptr) {
  vec2 u = closest(p, q); vec3 n = glm::mix(p.a, p.b, u.x) - glm::mix(q.a, q.b, u.y); float l = glm::length(n); out = l > 1e-3f ? n / l : fallback; if (where) *where = u.x; return p.r + q.r - l;
}
// The solids of a robot in the world.
struct Solid { Rod arm[2], trunk, head; };
inline Solid solid(const Solve& s, float x, float y, float face, float front) {
  const float k = s.rig->hipHeight / .92f; auto w = [&](vec3 p) { return vec3(x + face * p.x, y + p.y, p.z); }; Solid o; const float r = std::clamp(front, .16f, .24f);
  for (int h = 0; h < 2; h++) { int d = h * kSide; vec3 e = s.at(ForearmL + d), f = s.fist(h), c = s.at(HandL + d); o.arm[h] = {w(e), w(glm::mix(c, f, .5f)), std::clamp(s.rig->fist * .5f, .07f, .11f) * k}; }
  o.trunk = {w(s.at(Hips)), w(s.at(Spine3) + s.delta(Spine3) * vec3(0, .06f * k, 0)), r}; vec3 h = s.at(Head) + s.delta(Head) * vec3(.02f, .11f, 0) * k; o.head = {w(h), w(h + vec3(0, .001f, 0)), .13f * k}; return o;
}
}  // namespace kb::anim::give
