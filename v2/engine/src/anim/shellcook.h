// Body shapes out of a cooked model: a distance field of trunk and hips, and points on the metal of the arms.
#pragma once
#include "anim/arms.h"
#include "anim/rigfile.h"
#include "asset/format.h"
#include "meshoptimizer.h"
#include <cmath>
#include <string>
namespace kb::anim::cookshell {
struct Mesh { std::vector<Bone> bones; Rig rig; std::vector<vec3> pos; std::vector<int> bone; std::vector<int> prim; std::vector<uint32_t> ix; std::vector<std::string> module; std::vector<fmt::Prim> prims; std::vector<char> solid; };
inline bool read(const std::string& file, Mesh& m) {
  auto d = slurp(file); if (d.size() < sizeof(fmt::ModelHeader)) return false; fmt::ModelHeader h; memcpy(&h, d.data(), sizeof h); if (h.magic != fmt::kModelMagic || h.version != fmt::kVersion) return false;
  m.bones = modelBones(file); if (!m.rig.set(m.bones)) return false; m.prims.resize(h.prims.count); memcpy(m.prims.data(), d.data() + h.prims.offset, h.prims.count * sizeof(fmt::Prim));
  std::vector<fmt::Material> mats(h.materials.count); memcpy(mats.data(), d.data() + h.materials.offset, mats.size() * sizeof(fmt::Material)); for (uint32_t i = 0; i < h.modules.count; i++) { fmt::Module q; memcpy(&q, d.data() + h.modules.offset + i * sizeof q, sizeof q); m.module.push_back(q.name); }
  std::vector<fmt::VertexA> a(h.vertexCount); m.ix.resize(h.indexCount); if (meshopt_decodeVertexBuffer(a.data(), a.size(), 16, d.data() + h.vertexA.offset, h.vertexA.bytes) || meshopt_decodeIndexBuffer(m.ix.data(), m.ix.size(), 4, d.data() + h.indices.offset, h.indices.bytes)) return false;
  m.pos.resize(a.size()); m.bone.assign(a.size(), -1); m.prim.assign(a.size(), -1);
  for (size_t p = 0; p < m.prims.size(); p++) { auto& q = m.prims[p]; m.solid.push_back(!(mats[q.material].flags & (fmt::Blend | fmt::AlphaMask))); for (uint32_t i = 0; i < q.vertexCount; i++) { size_t v = q.baseVertex + i; for (int c = 0; c < 3; c++) m.pos[v][c] = q.qmin[c] + float(a[v].p[c]) / 65535.f * q.qscale[c]; int b = 0; for (int c = 1; c < 4; c++) if (a[v].w[c] > a[v].w[b]) b = c; m.bone[v] = a[v].j[b]; m.prim[v] = int(p); } }
  return true;
}
// Whose body a vertex belongs to: trunk and hips themselves; parts with a bone of their own (tails, wings, tassets, stacks) are left out.
inline int group(const Mesh& m, size_t v) { if (m.prim[v] < 0 || !m.solid[size_t(m.prim[v])] || m.module[m.prims[size_t(m.prim[v])].module] != "core") return -1; int b = m.bone[v]; for (int r : {Hips, Spine1, Spine2, Spine3}) if (b == m.rig.id[r]) return r == Spine3 ? Spine3 : r == Hips ? Hips : Spine2; return -1; }
struct Field { vec3 min; float h; ivec3 n; std::vector<float> d; float at(vec3 p) const { vec3 q = (p - min) / h; if (q.x < 0 || q.y < 0 || q.z < 0 || q.x >= float(n.x - 1) || q.y >= float(n.y - 1) || q.z >= float(n.z - 1)) return .25f; ivec3 i(q); vec3 f = q - vec3(i); float s = 0; for (int c = 0; c < 8; c++) { ivec3 o(c & 1, c >> 1 & 1, c >> 2); float w = (o.x ? f.x : 1 - f.x) * (o.y ? f.y : 1 - f.y) * (o.z ? f.z : 1 - f.z); s += w * d[size_t(((i.z + o.z) * n.y + i.y + o.y) * n.x + i.x + o.x)]; } return s; } };
inline void edt(std::vector<float>& f, ivec3 n) {      // squared distance to the zero cells, in cells (Felzenszwalb)
  std::vector<float> a, z, o; std::vector<int> v; for (int axis = 0; axis < 3; axis++) { int L = n[axis], stride = axis == 0 ? 1 : axis == 1 ? n.x : n.x * n.y, A = axis == 0 ? n.y : n.x, B = axis == 2 ? n.y : n.z, sa = axis == 0 ? n.x : 1, sb = axis == 2 ? n.x : n.x * n.y; a.resize(size_t(L)); o.resize(size_t(L)); z.resize(size_t(L) + 1); v.resize(size_t(L));
    for (int b = 0; b < B; b++) for (int c = 0; c < A; c++) { size_t s = size_t(b) * size_t(sb) + size_t(c) * size_t(sa); for (int i = 0; i < L; i++) a[size_t(i)] = f[s + size_t(i * stride)]; int k = 0; v[0] = 0; z[0] = -1e9f; z[1] = 1e9f;
      for (int q = 1; q < L; q++) { float x; while (true) { int p = v[size_t(k)]; x = ((a[size_t(q)] + float(q * q)) - (a[size_t(p)] + float(p * p))) / float(2 * q - 2 * p); if (x <= z[size_t(k)] && k > 0) k--; else break; } k++; v[size_t(k)] = q; z[size_t(k)] = x; z[size_t(k) + 1] = 1e9f; }
      k = 0; for (int q = 0; q < L; q++) { while (z[size_t(k) + 1] < float(q)) k++; int p = v[size_t(k)]; o[size_t(q)] = float((q - p) * (q - p)) + a[size_t(p)]; } for (int i = 0; i < L; i++) f[s + size_t(i * stride)] = o[size_t(i)]; } }
}
// Solid = everything the outside cannot flood into; gaps between plates up to 2 cells are closed.
inline Field field(const Mesh& m, int role, float h = .008f) {
  Field F; F.h = h; vec3 lo(1e9f), hi(-1e9f); std::vector<uint32_t> tri; for (size_t p = 0; p < m.prims.size(); p++) { auto& q = m.prims[p]; for (uint32_t i = 0; i + 2 < q.lod[0].count; i += 3) { uint32_t t[3]; bool in = false; for (int c = 0; c < 3; c++) t[c] = m.ix[q.lod[0].first + i + uint32_t(c)], in |= group(m, t[c]) == role; if (in) for (uint32_t v : t) tri.push_back(v), lo = glm::min(lo, m.pos[v]), hi = glm::max(hi, m.pos[v]); } }
  if (tri.empty()) return F; const float pad = .12f; F.min = lo - pad; F.n = ivec3((hi - lo + 2 * pad) / h) + 2; const size_t N = size_t(F.n.x) * size_t(F.n.y) * size_t(F.n.z); const float far = 1e8f; std::vector<float> s(N, far); auto id = [&](ivec3 c) { return size_t((c.z * F.n.y + c.y) * F.n.x + c.x); };
  for (size_t i = 0; i < tri.size(); i += 3) { vec3 a = m.pos[tri[i]], b = m.pos[tri[i + 1]], c = m.pos[tri[i + 2]]; float l = std::max({glm::distance(a, b), glm::distance(b, c), glm::distance(c, a)}); int n = int(l / (h * .6f)) + 1; for (int u = 0; u <= n; u++) for (int v = 0; v + u <= n; v++) s[id(ivec3((a + (b - a) * (float(u) / float(n)) + (c - a) * (float(v) / float(n)) - F.min) / h + .5f))] = 0; }
  std::vector<float> near = s; edt(near, F.n); std::vector<char> out(N, 0); std::vector<ivec3> todo{ivec3(0)}; out[0] = 1; const float close = 2.01f * 2.01f;
  while (!todo.empty()) { ivec3 c = todo.back(); todo.pop_back(); for (int a = 0; a < 3; a++) for (int d : {-1, 1}) { ivec3 q = c; q[a] += d; if (q[a] < 0 || q[a] >= F.n[a]) continue; size_t j = id(q); if (!out[j] && near[j] > close) out[j] = 1, todo.push_back(q); } }
  std::vector<float> o(N); for (size_t i = 0; i < N; i++) o[i] = out[i] ? 0 : far; edt(o, F.n); std::vector<char> in(N); for (size_t i = 0; i < N; i++) in[i] = o[i] > close;   // the closing taken back
  std::vector<float> a(N), b(N); for (size_t i = 0; i < N; i++) a[i] = in[i] ? 0 : far, b[i] = in[i] ? far : 0; edt(a, F.n); edt(b, F.n); F.d.resize(N); for (size_t i = 0; i < N; i++) F.d[i] = h * (in[i] ? .5f - std::sqrt(b[i]) : std::sqrt(std::min(a[i], 1e4f)) - .5f); return F;
}
// Points on an arm: every vertex of the bone, thinned to `most` that are as far from each other as possible.
inline std::vector<vec3> metal(const Mesh& m, int side, bool hand, size_t most) {
  std::vector<vec3> all; const int o = side * kSide; for (size_t v = 0; v < m.pos.size(); v++) { if (m.prim[v] < 0 || !m.solid[size_t(m.prim[v])] || m.module[m.prims[size_t(m.prim[v])].module].starts_with("cap")) continue; int b = m.bone[v]; bool in = false; if (b == m.rig.id[ForearmL + o]) in = !hand; else if (hand) for (int j = b; j >= 0; j = m.bones[size_t(j)].parent) if (j == m.rig.id[HandL + o]) in = true; if (in) all.push_back(m.pos[v]); }
  if (all.size() <= most) return all; std::vector<vec3> out; std::vector<float> d(all.size(), 1e9f); size_t at = 0; vec3 mid(0); for (vec3 p : all) mid += p / float(all.size()); for (size_t i = 0; i < all.size(); i++) if (glm::distance(all[i], mid) > glm::distance(all[at], mid)) at = i;
  while (out.size() < most) { out.push_back(all[at]); size_t next = 0; for (size_t i = 0; i < all.size(); i++) { d[i] = std::min(d[i], glm::distance(all[i], all[at])); if (d[i] > d[next]) next = i; } at = next; } return out;
}
// The outermost points of every bone in 26 directions; parts that swing by themselves are left out.
inline std::vector<LowPoint> ends(const Mesh& m) {
  std::map<int, std::vector<vec3>> by; for (size_t v = 0; v < m.pos.size(); v++) if (m.prim[v] >= 0 && m.solid[size_t(m.prim[v])] && !m.module[m.prims[size_t(m.prim[v])].module].starts_with("cap")) by[m.bone[v]].push_back(m.pos[v]); std::vector<LowPoint> out;
  for (auto& [j, all] : by) { const std::string& n = m.bones[size_t(j)].name; if ((n.starts_with("x_") && !n.starts_with("x_fang") && !n.starts_with("x_brace")) || all.size() < 12) continue; std::vector<size_t> had;
    for (int q = 0; q < 26; q++) { float y = 1 - 2 * (float(q) + .5f) / 26, a = float(q) * 2.39996f, r = std::sqrt(1 - y * y); vec3 d(r * std::cos(a), y, r * std::sin(a)); size_t best = 0; for (size_t k = 1; k < all.size(); k++) if (glm::dot(all[k], d) > glm::dot(all[best], d)) best = k; if (std::find(had.begin(), had.end(), best) == had.end()) had.push_back(best), out.push_back({j, all[best]}); } }
  return out;
}
}  // namespace kb::anim::cookshell
