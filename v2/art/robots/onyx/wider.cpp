// The same opening as wider.py, on the cooked model: only the places of the vertices change, everything else stays byte for byte.
//   c++ -O2 -std=c++20 -I engine/src -I engine/third_party/meshoptimizer/src wider.cpp engine/third_party/meshoptimizer/src/*.cpp -o wider;  wider IN.kbm OUT.kbm
// Run it once: a second run opens it further.
#include "asset/format.h"
#include "meshoptimizer.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
using namespace kb::fmt;
static float s(float a, float b, float x) { float t = std::clamp((x - a) / (b - a), 0.f, 1.f); return t * t * (3 - 2 * t); }
static float apart(float q, float reach, float soft, float open) { return open * std::tanh(q / soft) * std::exp(-(q / reach) * (q / reach)); }
int main(int n, char** a) {
  FILE* f = n > 2 ? fopen(a[1], "rb") : nullptr; if (!f) return 1;
  std::vector<uint8_t> d; fseek(f, 0, SEEK_END); d.resize(size_t(ftell(f))); rewind(f); if (fread(d.data(), 1, d.size(), f) != d.size()) return 1; fclose(f);
  ModelHeader H; memcpy(&H, d.data(), sizeof H); std::vector<Prim> P(H.prims.count); memcpy(P.data(), d.data() + H.prims.offset, H.prims.raw); std::vector<Module> M(H.modules.count); memcpy(M.data(), d.data() + H.modules.offset, H.modules.raw);
  std::vector<VertexA> A(H.vertexCount); if (meshopt_decodeVertexBuffer(A.data(), A.size(), 16, d.data() + H.vertexA.offset, H.vertexA.bytes)) return 2;
  size_t moved = 0;
  for (auto& p : P) {
    const std::string m = M[p.module].name; if (m != "core" && m != "head") continue;
    for (uint32_t v = 0; v < p.vertexCount; v++) {
      auto& q = A[p.baseVertex + v].p; float x[3]; for (int k = 0; k < 3; k++) x[k] = p.qmin[k] + float(q[k]) / 65535.f * p.qscale[k];
      const int k = m == "core" ? 2 : 1; const float z = std::abs(x[2]);
      const float by = k == 2 ? apart(x[2] + .022f, .115f, .020f, .026f) * s(1.335f, 1.42f, x[1]) * (1 - s(1.565f, 1.64f, x[1])) * s(.03f, .08f, x[0])
                              : apart(x[1] - (1.730f - .10f * (z - .030f)), .032f, .008f, .0075f) * s(.135f, .165f, x[0]) * s(.004f, .012f, z) * (1 - s(.050f, .068f, z));
      if (std::abs(by) > 1e-4f) q[k] = uint16_t(std::lround(std::clamp((x[k] + by - p.qmin[k]) / p.qscale[k], 0.f, 1.f) * 65535.f)), moved++;
    }
  }
  std::vector<uint8_t> b(meshopt_encodeVertexBufferBound(A.size(), 16)); meshopt_encodeVertexVersion(d[H.vertexA.offset] & 15); b.resize(meshopt_encodeVertexBuffer(b.data(), b.size(), A.data(), A.size(), 16)); while (b.size() % 16) b.push_back(0);      // a little air behind it is allowed
  const size_t next = H.vertexB.offset; if (next < H.vertexA.offset || H.indices.offset < next) return 3; size_t end = H.vertexA.offset + b.size(); const long by = long(end) - long(next); std::vector<uint8_t> tail(d.begin() + long(next), d.end());
  d.resize(H.vertexA.offset); d.insert(d.end(), b.begin(), b.end()); d.insert(d.end(), tail.begin(), tail.end()); H.vertexA.bytes = uint32_t(meshopt_encodeVertexBuffer(b.data(), b.size(), A.data(), A.size(), 16)); if (!H.vertexA.bytes) H.vertexA.bytes = uint32_t(b.size()); H.vertexB.offset = uint32_t(long(H.vertexB.offset) + by); H.indices.offset = uint32_t(long(H.indices.offset) + by); memcpy(d.data(), &H, sizeof H);
  f = fopen(a[2], "wb"); if (!f) return 5; fwrite(d.data(), 1, d.size(), f); fclose(f); printf("%zu points moved, %zu bytes\n", moved, d.size()); return 0;
}
