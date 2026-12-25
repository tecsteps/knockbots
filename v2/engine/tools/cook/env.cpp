// arena.json + EXR bakes to .kbe: SH probe volume, GGX-prefiltered reflection
// cubes, HDR lightmap array, key-visibility masks, light rig and grade.
#include "cook.h"
#include "json.h"
#include "meshoptimizer.h"
#include <cmath>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <sstream>
using namespace kb::fmt;
using basisu::imagef; using basisu::image; using basisu::vec4F;
namespace fs = std::filesystem;
namespace {
struct D3 { float x, y, z; };
D3 norm(D3 a) { float l = std::sqrt(a.x * a.x + a.y * a.y + a.z * a.z); return {a.x / l, a.y / l, a.z / l}; }
float dot(D3 a, D3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
// WebGPU cube faces +X -X +Y -Y +Z -Z; u right, v down in [-1,1].
D3 faceDir(int f, float u, float v) {
  switch (f) { case 0: return norm({1, -v, -u}); case 1: return norm({-1, -v, u}); case 2: return norm({u, 1, v}); case 3: return norm({u, -1, -v}); case 4: return norm({u, -v, 1}); default: return norm({-u, -v, -1}); }
}
void dirFace(D3 d, int& f, float& u, float& v) {
  float ax = std::fabs(d.x), ay = std::fabs(d.y), az = std::fabs(d.z);
  if (ax >= ay && ax >= az) { f = d.x > 0 ? 0 : 1; u = (d.x > 0 ? -d.z : d.z) / ax; v = -d.y / ax; }
  else if (ay >= az) { f = d.y > 0 ? 2 : 3; u = d.x / ay; v = (d.y > 0 ? d.z : -d.z) / ay; }
  else { f = d.z > 0 ? 4 : 5; u = (d.z > 0 ? d.x : -d.x) / az; v = -d.y / az; }
}
vec4F bil(const imagef& m, float x, float y, bool wrap) {
  int w = m.get_width(), h = m.get_height(); int ix = int(std::floor(x)), iy = int(std::floor(y)); float fx = x - ix, fy = y - iy;
  auto X = [&](int i) { return wrap ? (i % w + w) % w : std::min(w - 1, std::max(0, i)); }; auto Y = [&](int i) { return std::min(h - 1, std::max(0, i)); };
  vec4F r; for (int c = 0; c < 4; c++) r[c] = (m(X(ix), Y(iy))[c] * (1 - fx) + m(X(ix + 1), Y(iy))[c] * fx) * (1 - fy) + (m(X(ix), Y(iy + 1))[c] * (1 - fx) + m(X(ix + 1), Y(iy + 1))[c] * fx) * fy;
  return r;
}
using Cube = std::vector<std::vector<imagef>>;  // [face][mip]
void chain(std::vector<imagef>& m) {
  while (m.back().get_width() > 1) { imagef a = m.back(); int n = a.get_width() / 2; imagef b(n, n); for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) { vec4F s(0.f); for (int k = 0; k < 4; k++) s[k] = (a(x * 2, y * 2)[k] + a(x * 2 + 1, y * 2)[k] + a(x * 2, y * 2 + 1)[k] + a(x * 2 + 1, y * 2 + 1)[k]) / 4; b(x, y) = s; } m.push_back(b); }
}
Cube fromStrip(const imagef& e) {
  int n = e.get_height(); Cube c(6);
  for (int f = 0; f < 6; f++) { imagef m(n, n); for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) { m(x, y) = e(f * n + x, y); m(x, y)[3] = 1; } c[f].push_back(m); chain(c[f]); }
  return c;
}
Cube fromEquirect(const imagef& e, int size) {
  Cube c(6);
  for (int f = 0; f < 6; f++) {
    c[f].emplace_back(size, size);
    cook::parallel(size, [&, f](int y) { for (int x = 0; x < size; x++) {
      vec4F s(0.f); int ss = 3;
      for (int j = 0; j < ss; j++) for (int i = 0; i < ss; i++) {
        D3 d = faceDir(f, ((x + (i + .5f) / ss) / size) * 2 - 1, ((y + (j + .5f) / ss) / size) * 2 - 1);
        float u = std::atan2(d.x, -d.z) / 6.2831853f + .5f, v = .5f - std::asin(std::max(-1.f, std::min(1.f, d.y))) / 3.14159265f;
        vec4F t = bil(e, u * e.get_width() - .5f, v * e.get_height() - .5f, true); for (int k = 0; k < 3; k++) s[k] += std::min(t[k], 400.f);
      }
      for (int k = 0; k < 3; k++) s[k] /= float(ss * ss); s[3] = 1; c[f][0](x, y) = s;
    }});
    chain(c[f]);
  }
  return c;
}
vec4F sample(const Cube& c, D3 d, float lod) {
  int f; float u, v; dirFace(d, f, u, v); int n = int(c[f].size()); lod = std::max(0.f, std::min(float(n - 1), lod)); int l = int(lod); float t = lod - l;
  auto at = [&](int m) { auto& i = c[f][m]; int w = i.get_width(); return bil(i, (u * .5f + .5f) * w - .5f, (v * .5f + .5f) * w - .5f, false); };
  vec4F a = at(l); if (t > 0 && l + 1 < n) { vec4F b = at(l + 1); for (int k = 0; k < 4; k++) a[k] = a[k] * (1 - t) + b[k] * t; } return a;
}
// Mip m of kReflMips holds perceptual roughness m / (kReflMips - 1).
constexpr int kReflMips = 7;
std::vector<std::vector<imagef>> prefilter(const Cube& src, int size) {
  std::vector<std::vector<imagef>> out(6);
  float omegaP = 4 * 3.14159265f / (6.f * size * size);
  for (int f = 0; f < 6; f++) out[f].push_back(src[f][0]);
  for (int m = 1; m < kReflMips; m++) {
    int n = std::max(4, size >> m); if ((size >> m) < 4) throw std::runtime_error("reflection size too small"); float r = float(m) / (kReflMips - 1), a = r * r; const int N = 384;
    std::vector<std::array<float, 5>> smp;   // tangent-space light, weight, lod
    for (int i = 0; i < N; i++) { float x = (i + .5f) / N; uint32_t b = i; b = (b << 16) | (b >> 16); b = ((b & 0x55555555) << 1) | ((b & 0xAAAAAAAA) >> 1); b = ((b & 0x33333333) << 2) | ((b & 0xCCCCCCCC) >> 2); b = ((b & 0x0F0F0F0F) << 4) | ((b & 0xF0F0F0F0) >> 4); b = ((b & 0x00FF00FF) << 8) | ((b & 0xFF00FF00) >> 8);
      float y = b * 2.3283064365386963e-10f, c = std::sqrt((1 - x) / (1 + (a * a - 1) * x)), s = std::sqrt(1 - c * c), p = y * 6.2831853f;
      float lz = 2 * c * c - 1; if (lz <= 0) continue; float dd = c * c * (a * a - 1) + 1, D = a * a / (3.14159265f * dd * dd), pdf = D / 4;
      smp.push_back({2 * c * s * std::cos(p), 2 * c * s * std::sin(p), lz, lz, std::max(0.f, .5f * std::log2(1 / (N * pdf) / omegaP) + 1)}); }
    for (int f = 0; f < 6; f++) { out[f].emplace_back(n, n);
      cook::parallel(n, [&, f](int y) { for (int x = 0; x < n; x++) {
        D3 z = faceDir(f, (x + .5f) / n * 2 - 1, (y + .5f) / n * 2 - 1), up = std::fabs(z.y) < .99f ? D3{0, 1, 0} : D3{1, 0, 0};
        D3 t = norm({up.y * z.z - up.z * z.y, up.z * z.x - up.x * z.z, up.x * z.y - up.y * z.x}), b{z.y * t.z - z.z * t.y, z.z * t.x - z.x * t.z, z.x * t.y - z.y * t.x};
        vec4F s(0.f); float w = 0;
        for (auto& q : smp) { D3 l{t.x * q[0] + b.x * q[1] + z.x * q[2], t.y * q[0] + b.y * q[1] + z.y * q[2], t.z * q[0] + b.z * q[1] + z.z * q[2]}; vec4F c = sample(src, l, q[4]); for (int k = 0; k < 3; k++) s[k] += c[k] * q[3]; w += q[3]; }
        for (int k = 0; k < 3; k++) s[k] /= w; s[3] = 1; out[f][m](x, y) = s;
      }}); }
  }
  return out;
}
void rect(const Json& j, RectLight& r) {
  j["pos"].vec(r.pos, 3); j["right"].vec(r.right, 3); j["up"].vec(r.up, 3); j["color"].vec(r.color, 3);
  r.w = float(j["w"].n(1)); r.h = float(j["h"].n(1)); r.softness = float(j["softness"].n(1)); r.shadow = float(j["shadow"].n(1));
}
template <size_t N> void str(char (&d)[N], const std::string& s) { if (s.size() >= N) throw std::runtime_error("file name too long: " + s); memset(d, 0, N); memcpy(d, s.data(), s.size()); }
}  // namespace

void cookEnv(const std::string& json, const std::string& out, const ModelOptions& opt) {
  std::ifstream i(json); std::stringstream ss; ss << i.rdbuf(); Json j = Json::parse(ss.str());
  std::string in = fs::path(json).parent_path().string() + "/", stem = fs::path(out).stem().string(), dir = fs::path(out).parent_path().string() + "/";
  EnvHeader H{}; H.magic = kEnvMagic; H.version = kVersion; H.grade = Grade{};
  str(H.model, j["model"].s());
  rect(j["key"], H.key); rect(j["rim"], H.rim);
  auto& P = j["probes"]; P["min"].vec(H.probeMin, 3); P["max"].vec(H.probeMax, 3); H.dimX = uint32_t(P["dim"][0].n()); H.dimY = uint32_t(P["dim"][1].n()); H.dimZ = uint32_t(P["dim"][2].n());
  size_t cells = size_t(H.dimX) * H.dimY * H.dimZ; std::vector<float> sh(cells * 12);
  { std::ifstream f(in + P["file"].s(), std::ios::binary); f.read((char*)sh.data(), sh.size() * 4); if (size_t(f.gcount()) != sh.size() * 4) throw std::runtime_error("probe file size does not match dim"); }
  // file: [z][y][x][coefficient 1,x,y,z][rgb]; runtime: three stacked slabs (R,G,B) of half4.
  std::vector<uint16_t> half(cells * 12);
  if (P["format"].s("") == "irradiance") for (size_t c = 0; c < cells; c++) for (int k = 3; k < 12; k++) sh[c * 12 + size_t(k)] *= .5f;   // already convolved with the cosine and divided by pi
  for (size_t c = 0; c < cells; c++) for (int k = 0; k < 4; k++) for (int ch = 0; ch < 3; ch++) half[(cells * ch + c) * 4 + k] = meshopt_quantizeHalf(sh[c * 12 + k * 3 + ch]);
  auto luma = [](const float* c) { return c[0] * .2126f + c[1] * .7152f + c[2] * .0722f; };
  int size = int(j["reflectionSize"].n(256)); std::vector<std::vector<imagef>> layers;
  auto& R = j["reflections"]; H.reflProbes = uint32_t(R.size()); if (R.size() > 4) throw std::runtime_error("at most 4 reflection probes");
  for (size_t k = 0; k < R.size(); k++) {
    imagef e; int ch; if (!basisu::read_exr((in + R[k]["file"].s()).c_str(), e, ch)) throw std::runtime_error("cannot read " + R[k]["file"].s());
    printf("  reflection %zu (%ux%u)\n", k, e.get_width(), e.get_height()); fflush(stdout);
    R[k]["pos"].vec(H.refl[k].pos, 3); R[k]["min"].vec(H.refl[k].bmin, 3); R[k]["max"].vec(H.refl[k].bmax, 3); H.refl[k].blend = float(R[k]["blend"].n(1.5));
    bool strip = e.get_width() == e.get_height() * 6;   // six faces side by side, or a 2:1 panorama
    if (strip && int(e.get_height()) != size) throw std::runtime_error("cube strip height must equal reflectionSize");
    Cube c = strip ? fromStrip(e) : fromEquirect(e, size); float avg[3] = {}; for (int f = 0; f < 6; f++) { auto& t = c[f].back()(0, 0); for (int q = 0; q < 3; q++) avg[q] += t[q] / 6; } H.refl[k].luma = luma(avg);
    for (auto& f : prefilter(c, size)) layers.push_back(f);
  }
  if (!layers.empty()) { str(H.reflFile, stem + "_refl.ktx2"); cook::writeHdr(dir + H.reflFile, layers, true, opt.tex); H.reflSize = uint32_t(fs::file_size(dir + H.reflFile)); }
  auto& L = j["lightmaps"]; H.lightmaps = uint32_t(L.size()); H.lightmapScale = 1;
  if (L.size()) { std::vector<std::vector<imagef>> lm;
    for (size_t k = 0; k < L.size(); k++) { imagef e; int ch; if (!basisu::read_exr((in + L[k].s()).c_str(), e, ch)) throw std::runtime_error("cannot read " + L[k].s()); printf("  lightmap %zu\n", k); fflush(stdout);
      std::vector<imagef> m{e}; while (m.back().get_width() > 32) { auto& a = m.back(); int w = a.get_width() / 2, h = a.get_height() / 2; imagef b(w, h); for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) for (int q = 0; q < 4; q++) b(x, y)[q] = (a(x * 2, y * 2)[q] + a(x * 2 + 1, y * 2)[q] + a(x * 2, y * 2 + 1)[q] + a(x * 2 + 1, y * 2 + 1)[q]) / 4; m.push_back(b); }
      lm.push_back(m); }
    str(H.lightmapFile, stem + "_light.ktx2"); cook::writeHdr(dir + H.lightmapFile, lm, false, opt.tex); H.lightmapSize = uint32_t(fs::file_size(dir + H.lightmapFile)); }
  auto& K = j["keymasks"]; H.keymasks = uint32_t(std::min<size_t>(4, K.size()));
  if (K.size()) {   // up to four atlases, one per channel
    std::vector<image> m; image first; for (size_t k = 0; k < H.keymasks; k++) { image e; if (!cook::load(in + K[k].s(), e)) throw std::runtime_error("cannot read " + K[k].s()); if (!k) { first = image(e.get_width(), e.get_height()); for (uint32_t y = 0; y < e.get_height(); y++) for (uint32_t x = 0; x < e.get_width(); x++) first(x, y).set(255, 255, 255, 255); } for (uint32_t y = 0; y < e.get_height(); y++) for (uint32_t x = 0; x < e.get_width(); x++) first(x, y)[k] = e(x, y).r; }
    str(H.keymaskFile, stem + "_key.ktx2"); cook::writeLdr(dir + H.keymaskFile, cook::mipsColor(first, false, 2048), Data, opt.tex); }
  auto& F = j["fog"]; F["color"].vec(H.fogColor, 3); H.fogDensity = float(F["density"].n(0)); H.fogHeight = float(F["height"].n(3)); H.fogFalloff = float(F["falloff"].n(.35)); H.floorY = float(j["floorY"].n(0));
  auto& G = j["grade"]; Grade& g = H.grade; auto num = [&](const char* k, float& v) { if (G.has(k)) v = float(G[k].n()); };
  num("exposure", g.exposure); num("contrast", g.contrast); num("saturation", g.saturation); num("temperature", g.temperature); num("tint", g.tint); num("vignette", g.vignette); num("bloom", g.bloom); num("bloomRadius", g.bloomRadius); num("sharpen", g.sharpen); num("robotLights", g.robotLights);
  if (G.has("lift")) G["lift"].vec(g.lift, 3); if (G.has("gamma")) G["gamma"].vec(g.gamma, 3); if (G.has("gain")) G["gain"].vec(g.gain, 3);
  auto& Q = j["points"]; H.pointLights = uint32_t(std::min<size_t>(8, Q.size())); for (uint32_t k = 0; k < H.pointLights; k++) { Q[k]["pos"].vec(H.points[k].pos, 3); Q[k]["color"].vec(H.points[k].color, 3); H.points[k].radius = float(Q[k]["radius"].n(4)); }
  H.sh = {uint32_t(sizeof H), uint32_t(half.size() * 2), uint32_t(cells), uint32_t(half.size() * 2)};
  std::vector<uint8_t> life; if (std::string l = in + j["life"].s("life.json"); fs::exists(l)) { life = cookLife(l, stem, dir, opt); half.resize((half.size() + 7) & ~size_t(7)); H._p2 = uint32_t(sizeof H + half.size() * 2); }
  std::ofstream o(out, std::ios::binary); o.write((char*)&H, sizeof H); o.write((char*)half.data(), half.size() * 2); o.write((char*)life.data(), life.size());
  printf("env %s: %ux%ux%u probes, %u reflections, %u lightmaps\n", out.c_str(), H.dimX, H.dimY, H.dimZ, H.reflProbes, H.lightmaps);
}
