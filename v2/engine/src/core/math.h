#pragma once
#define GLM_FORCE_RADIANS
#include <glm/glm.hpp>
#include <glm/gtc/matrix_transform.hpp>
#include <glm/gtc/quaternion.hpp>
#include <glm/gtc/type_ptr.hpp>
#include <cstdint>
#include <cmath>

// World: metres, Y up, fight axis X, camera side +Z, right-handed. Floor y = 0.
namespace kb {
using glm::vec2; using glm::vec3; using glm::vec4; using glm::mat3; using glm::mat4; using glm::quat;
constexpr float kPi = 3.14159265358979f;

inline float saturate(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
inline float smooth(float x) { x = saturate(x); return x * x * (3 - 2 * x); }
inline float lerp(float a, float b, float t) { return a + (b - a) * t; }
inline mat4 trs(vec3 t, quat r, vec3 s = vec3(1)) { mat4 m = glm::mat4_cast(r); m[0] *= s.x; m[1] *= s.y; m[2] *= s.z; m[3] = vec4(t, 1); return m; }

// Affine transform as three rows, the GPU bone layout.
struct Rows { vec4 r[3]; };
inline Rows rows(const mat4& m) { mat4 t = glm::transpose(m); return {{t[0], t[1], t[2]}}; }

// Reverse-Z, infinite far plane: near maps to 1, infinity to 0.
inline mat4 perspectiveRev(float fovy, float aspect, float near) {
  float f = 1 / std::tan(fovy / 2); mat4 m(0);
  m[0][0] = f / aspect; m[1][1] = f; m[2][3] = -1; m[3][2] = near; return m;
}
}  // namespace kb
