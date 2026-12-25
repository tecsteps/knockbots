// AgX display transform with a per-arena grade, evaluated on the CPU into a 3D
// table. Matrices and curve fit: AgX by Troy Sobotka, minimal fit by B. Wrensch (MIT).
#pragma once
#include "asset/format.h"
#include "core/math.h"
#include <vector>
namespace kb {
constexpr int kLutSize = 48;
inline vec3 agx(vec3 c, float sat, float power) {
  static const mat3 in(0.842479062253094f, 0.0423282422610123f, 0.0423756549057051f, 0.0784335999999992f, 0.878468636469772f, 0.0784336f, 0.0792237451477643f, 0.0791661274605434f, 0.879142973793104f);
  static const mat3 out(1.19687900512017f, -0.0528968517574562f, -0.0529716355144438f, -0.0980208811401368f, 1.15190312990417f, -0.0980434501171241f, -0.0990297440797205f, -0.0989611768448433f, 1.15107367264116f);
  c = in * glm::max(c, vec3(0));
  c = glm::clamp((glm::log2(glm::max(c, vec3(1e-10f))) + 12.47393f) / (4.026069f + 12.47393f), vec3(0), vec3(1));
  vec3 x2 = c * c, x4 = x2 * x2;
  c = 15.5f * x4 * x2 - 40.14f * x4 * c + 31.96f * x4 - 6.868f * x2 * c + .4298f * x2 + .1191f * c - .00232f;
  c = glm::pow(glm::max(c, vec3(0)), vec3(power));
  float l = glm::dot(c, vec3(.2126f, .7152f, .0722f)); c = l + sat * (c - l);
  return glm::clamp(out * c, vec3(0), vec3(1));
}
inline std::vector<uint8_t> gradeLut(const fmt::Grade& g) {
  std::vector<uint8_t> o(size_t(kLutSize) * kLutSize * kLutSize * 8); auto p = (uint16_t*)o.data();
  // Small-shift white balance in linear Rec.709: + warm, tint + magenta.
  vec3 wb(1 + g.temperature * .22f, 1 - g.tint * .12f, 1 - g.temperature * .26f); wb /= glm::dot(wb, vec3(.2126f, .7152f, .0722f));
  auto half = [](float v) { uint32_t u; __builtin_memcpy(&u, &v, 4); int e = int(u >> 23 & 255) - 112; return uint16_t(e <= 0 ? 0 : (e << 10) | (u >> 13 & 1023)); };
  for (int b = 0; b < kLutSize; b++) for (int r = 0; r < kLutSize; r++) for (int q = 0; q < kLutSize; q++) {
    vec3 c = glm::exp2(vec3(q, r, b) / float(kLutSize - 1) * 17.f - 12.f);
    c *= g.exposure * wb * glm::make_vec3(g.gain) * g.gain0;
    c = .18f * glm::pow(glm::max(c / .18f, vec3(1e-6f)), vec3(g.contrast));
    c = agx(c, g.saturation * 1.16f, 1.10f);
    c = c + glm::make_vec3(g.lift) * (1.f - c);
    c = glm::pow(glm::clamp(c, vec3(0), vec3(1)), 1.f / glm::make_vec3(g.gamma));
    for (int k = 0; k < 3; k++) *p++ = half(c[k]); *p++ = half(1);
  }
  return o;
}
}  // namespace kb
