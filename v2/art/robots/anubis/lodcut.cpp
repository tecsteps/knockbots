// Second pass over the LODs of a cooked .kbm. kbcook cannot make small closed parts coarser (bolts, spring turns, wires of the stumps), so
// they pile up. Here LOD1 and LOD2 are made again from LOD0: parts too small to be seen at that distance go, the rest is simplified
// one connected part at a time. Vertices, materials, modules and LOD0 stay bit for bit.
//   c++ -O2 -std=c++20 -I engine/src -I engine/third_party/meshoptimizer/src lodcut.cpp engine/third_party/meshoptimizer/src/*.cpp -o lodcut
//   lodcut IN.kbm OUT.kbm [min1 err1 min2 err2 uv]      smallest part and largest error in metres
#include "asset/format.h"
#include "meshoptimizer.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <numeric>
#include <string>
#include <vector>
using namespace kb::fmt;
using std::vector;
int main(int n, char** a) {
  FILE* f = fopen(a[1], "rb"); if (!f) return 1;
  vector<uint8_t> d; fseek(f, 0, SEEK_END); d.resize(size_t(ftell(f))); rewind(f); if (fread(d.data(), 1, d.size(), f) != d.size()) return 1; fclose(f);
  ModelHeader H; memcpy(&H, d.data(), sizeof H);
  vector<Prim> P(H.prims.count); memcpy(P.data(), d.data() + H.prims.offset, H.prims.raw);
  vector<VertexA> A(H.vertexCount); if (meshopt_decodeVertexBuffer(A.data(), A.size(), 16, d.data() + H.vertexA.offset, H.vertexA.bytes)) return 2;
  vector<VertexB> B(H.vertexCount); if (meshopt_decodeVertexBuffer(B.data(), B.size(), 16, d.data() + H.vertexB.offset, H.vertexB.bytes)) return 2;
  const float uvw = n > 7 ? float(atof(a[7])) : 1.f; const uint32_t light = n > 8 ? uint32_t(atoi(a[8])) : 3;                  // light: number of the material with the eyes
  vector<uint32_t> I(H.indexCount); if (meshopt_decodeIndexBuffer(I.data(), I.size(), 4, d.data() + H.indices.offset, H.indices.bytes)) return 3;
  float mn[3] = {0, n > 3 ? float(atof(a[3])) : .012f, n > 5 ? float(atof(a[5])) : .034f}, er[3] = {0, n > 4 ? float(atof(a[4])) : .003f, n > 6 ? float(atof(a[6])) : .011f};
  vector<Joint> Js(H.joints.count); memcpy(Js.data(), d.data() + H.joints.offset, H.joints.raw);
  size_t was[3] = {}, now[3] = {}; vector<uint32_t> out; vector<std::array<vector<uint32_t>, 3>> L(P.size());
  for (size_t k = 0; k < P.size(); k++) {
    Prim& p = P[k]; const uint32_t* s = I.data() + p.lod[0].first; size_t c = p.lod[0].count; L[k][0].assign(s, s + c); for (int l = 0; l < 3; l++) was[l] += p.lod[l].count / 3;
    vector<std::array<float, 3>> X(p.vertexCount); for (size_t v = 0; v < X.size(); v++) for (int q = 0; q < 3; q++) X[v][q] = float(p.qmin[q] + A[p.baseVertex + v].p[q] / 65535. * p.qscale[q]);
    vector<std::array<float, 2>> T(X.size()); for (size_t v = 0; v < T.size(); v++) for (int q = 0; q < 2; q++) T[v][q] = B[p.baseVertex + v].uv[q] / 65535.f * p.uvScale[q];
    vector<uint32_t> up(X.size()); std::iota(up.begin(), up.end(), 0u); auto root = [&](uint32_t v) { while (up[v] != v) v = up[v] = up[up[v]]; return v; };
    std::map<std::array<uint16_t, 3>, uint32_t> at; for (uint32_t v = 0; v < X.size(); v++) { auto& q = A[p.baseVertex + v].p; auto it = at.try_emplace({q[0], q[1], q[2]}, v); if (!it.second) up[root(v)] = root(it.first->second); }
    for (size_t i = 0; i < c; i += 3) for (int q = 1; q < 3; q++) up[root(s[i + q] - p.baseVertex)] = root(s[i] - p.baseVertex);
    std::map<uint32_t, vector<uint32_t>> G; for (size_t i = 0; i < c; i += 3) for (int q = 0; q < 3; q++) G[root(s[i] - p.baseVertex)].push_back(s[i + q] - p.baseVertex);
    for (auto& [r, g] : G) {
      float lo[3] = {1e9f, 1e9f, 1e9f}, hi[3] = {-1e9f, -1e9f, -1e9f}; for (auto v : g) for (int q = 0; q < 3; q++) lo[q] = std::min(lo[q], X[v][q]), hi[q] = std::max(hi[q], X[v][q]);
      float ext[3] = {hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]}, big = std::max({ext[0], ext[1], ext[2]}), area = 0;
      for (size_t i = 0; i < g.size(); i += 3) { float u[3], w[3]; for (int q = 0; q < 3; q++) u[q] = X[g[i + 1]][q] - X[g[i]][q], w[q] = X[g[i + 2]][q] - X[g[i]][q]; area += .5f * std::sqrt(std::pow(u[1] * w[2] - u[2] * w[1], 2.f) + std::pow(u[2] * w[0] - u[0] * w[2], 2.f) + std::pow(u[0] * w[1] - u[1] * w[0], 2.f)); }
      for (int l = 1; l < 3; l++) {
        if (big < mn[l] || area < mn[l] * mn[l] * .9f) continue;
        float whole = 0; for (int q = 0; q < 3; q++) whole = std::max(whole, p.bmax[q] - p.bmin[q]);
        vector<uint32_t> o(g.size()); size_t want = size_t(double(g.size()) * (l == 1 ? .30 : .10) / 3) * 3;
        float ends = meshopt_simplifyScale(X[0].data(), X.size(), 12), e = er[l] / std::max(ends, 1e-4f);
        // the waist springs carry the silhouette and the lamps the face: both keep more. A wire is known by its box: little plate, far from its middle
        const std::string on = Js[A[p.baseVertex + g[0]].j[0]].name; const bool lamp = l == 2 && p.material == light;
        float mid[3], thin = 1e9f; for (int q = 0; q < 3; q++) mid[q] = (lo[q] + hi[q]) * .5f; for (auto v : g) { float s = 0; for (int q = 0; q < 3; q++) if (q != 1) s += (X[v][q] - mid[q]) * (X[v][q] - mid[q]); thin = std::min(thin, std::sqrt(s)); }
        const bool coil = l == 2 && on.starts_with("act_waist") && g.size() > 600 && thin > .009f;
        if (coil) want = size_t(double(g.size()) * .75 / 3) * 3;
        if (lamp) want = size_t(double(g.size()) * .5 / 3) * 3;
        const bool rim = l == 2 && (on.starts_with("x_loin") || on.starts_with("x_ear")) && big > .06f;      // the loin panel and the ears are read by their outline
        if (rim) want = size_t(double(g.size()) * .5 / 3) * 3;
        const float w[2] = {uvw, uvw};
        size_t m = l == 1 ? meshopt_simplify(o.data(), g.data(), g.size(), X[0].data(), X.size(), 12, want, e, meshopt_SimplifyPermissive, nullptr)
                          : meshopt_simplifyWithAttributes(o.data(), g.data(), g.size(), X[0].data(), X.size(), 12, T[0].data(), 8, w, 2, nullptr, want, coil ? e * .2f : lamp ? e * .15f : rim ? e * .22f : e, meshopt_SimplifyPermissive, nullptr);
        if (getenv("LODCUT") && l == 2 && (g.size() > 90 || lamp)) printf("%s %zu -> %zu  big %.3f thin %.3f prim %zu material %u %s\n", coil ? "coil" : lamp ? "lamp" : "part", g.size() / 3, m / 3, big, thin, k, p.material, on.c_str());
        o.resize(m);
        meshopt_optimizeVertexCache(o.data(), o.data(), m, X.size()); for (auto v : o) L[k][l].push_back(v + p.baseVertex);
      }
    }
  }
  for (int l = 0; l < 3; l++) for (size_t k = 0; k < P.size(); k++) { P[k].lod[l] = {uint32_t(out.size()), uint32_t(L[k][l].size())}; out.insert(out.end(), L[k][l].begin(), L[k][l].end()); now[l] += L[k][l].size() / 3; }
  vector<uint8_t> b(meshopt_encodeIndexBufferBound(out.size(), A.size())); meshopt_encodeIndexVersion(1); b.resize(meshopt_encodeIndexBuffer(b.data(), b.size(), out.data(), out.size()));
  memcpy(d.data() + H.prims.offset, P.data(), H.prims.raw); if (H.indices.offset + H.indices.bytes + 16 < d.size()) return 4;      // the indices are the last section
  d.resize(H.indices.offset); d.insert(d.end(), b.begin(), b.end()); H.indexCount = uint32_t(out.size()); H.indices.bytes = uint32_t(b.size()); H.indices.count = H.indexCount; H.indices.raw = H.indexCount * 4; memcpy(d.data(), &H, sizeof H);
  f = fopen(a[2], "wb"); if (!f) return 5; fwrite(d.data(), 1, d.size(), f); fclose(f);
  printf("triangles per LOD %zu %zu %zu -> %zu %zu %zu\n", was[0], was[1], was[2], now[0], now[1], now[2]); return 0;
}
