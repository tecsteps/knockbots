#include "texture.h"
#include "encoder/jpgd.h"
#include "encoder/pvpngreader.h"
#include <cmath>
#include <cstdio>
#include <mutex>
#include <stdexcept>
using namespace basisu;
namespace cook {
static float toLin(float c) { return c <= .04045f ? c / 12.92f : std::pow((c + .055f) / 1.055f, 2.4f); }
static float toSrgb(float c) { return c <= .0031308f ? c * 12.92f : 1.055f * std::pow(c, 1 / 2.4f) - .055f; }
static uint8_t u8(float v) { return uint8_t(std::min(255.f, std::max(0.f, v * 255.f + .5f))); }

bool load(const std::string& p, image& o) { return load_image(p, o); }
bool loadMemory(const void* d, size_t n, image& o) {
  auto b = (const uint8_t*)d;
  if (n > 3 && b[0] == 0xFF && b[1] == 0xD8) return load_jpg(b, n, o);
  return load_png(b, n, o);
}

struct F4 { float v[4]; };
struct Plane { int w, h; std::vector<F4> p; F4& at(int x, int y) { return p[size_t(y) * w + x]; } const F4& at(int x, int y) const { return p[size_t(y) * w + x]; } };

static Plane half(const Plane& a) {
  Plane b{std::max(1, a.w / 2), std::max(1, a.h / 2), {}};
  b.p.resize(size_t(b.w) * b.h);
  parallel(b.h, [&](int y) { for (int x = 0; x < b.w; x++) {
    F4 s{}; int n = 0;
    int x0 = x * a.w / b.w, x1 = std::max(x0 + 1, (x + 1) * a.w / b.w), y0 = y * a.h / b.h, y1 = std::max(y0 + 1, (y + 1) * a.h / b.h);
    for (int j = y0; j < y1; j++) for (int i = x0; i < x1; i++) { for (int c = 0; c < 4; c++) s.v[c] += a.at(i, j).v[c]; n++; }
    for (float& c : s.v) c /= n;
    b.at(x, y) = s;
  }});
  return b;
}
static Plane resample(Plane a, int w, int h) {
  while (a.w >= w * 2 && a.h >= h * 2) a = half(a);
  if (a.w == w && a.h == h) return a;
  Plane b{w, h, std::vector<F4>(size_t(w) * h)};
  for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
    float fx = (x + .5f) * a.w / w - .5f, fy = (y + .5f) * a.h / h - .5f;
    int ix = int(std::floor(fx)), iy = int(std::floor(fy)); fx -= ix; fy -= iy;
    auto g = [&](int i, int j) -> const F4& { return a.at((i % a.w + a.w) % a.w, (j % a.h + a.h) % a.h); };
    for (int c = 0; c < 4; c++) b.at(x, y).v[c] = (g(ix, iy).v[c] * (1 - fx) + g(ix + 1, iy).v[c] * fx) * (1 - fy) + (g(ix, iy + 1).v[c] * (1 - fx) + g(ix + 1, iy + 1).v[c] * fx) * fy;
  }
  return b;
}
// Power of two, then rounded to the 6x6 block grid for the first mips (2040, 1020, 510):
// WebGPU wants the base size to be a multiple of the block.
static int fit(int v, int maxSize) { int p = 4; while (p * 2 <= v + v / 3 && p * 2 <= maxSize) p *= 2; return p >= 512 ? p / 512 * 510 : p >= 12 ? p - p % 6 : p; }

std::vector<image> mipsColor(const image& src, bool srgb, int maxSize, float cutoff) {
  Plane a{int(src.get_width()), int(src.get_height()), {}};
  a.p.resize(size_t(a.w) * a.h);
  for (int y = 0; y < a.h; y++) for (int x = 0; x < a.w; x++) { auto c = src(x, y); for (int k = 0; k < 4; k++) { float v = c[k] / 255.f; a.at(x, y).v[k] = srgb && k < 3 ? toLin(v) : v; } }
  a = resample(std::move(a), fit(a.w, maxSize), fit(a.h, maxSize));
  auto coverage = [&](const Plane& p, float s) { size_t n = 0; for (auto& t : p.p) n += t.v[3] * s > cutoff; return float(n) / p.p.size(); };
  float want = cutoff > 0 ? coverage(a, 1) : 0;
  std::vector<image> out;
  for (;;) {
    float s = 1;
    if (cutoff > 0 && !out.empty()) { float lo = .5f, hi = 4; for (int i = 0; i < 12; i++) { s = (lo + hi) / 2; (coverage(a, s) < want ? lo : hi) = s; } }
    image m(a.w, a.h);
    for (int y = 0; y < a.h; y++) for (int x = 0; x < a.w; x++) { auto& v = a.at(x, y).v; m(x, y).set(srgb ? u8(toSrgb(v[0])) : u8(v[0]), srgb ? u8(toSrgb(v[1])) : u8(v[1]), srgb ? u8(toSrgb(v[2])) : u8(v[2]), u8(v[3] * s)); }
    out.push_back(m);
    if (a.w == 1 && a.h == 1) break;
    a = half(a);
  }
  return out;
}

void mipsNormalOrm(const image* normal, const image* orm, float scale, float rough, int maxSize, std::vector<image>& outN, std::vector<image>& outO) {
  const image& ref = normal ? *normal : *orm;
  int w = fit(int(ref.get_width()), maxSize), h = fit(int(ref.get_height()), maxSize);
  if (normal && orm) { w = std::max(w, fit(int(orm->get_width()), maxSize)); h = std::max(h, fit(int(orm->get_height()), maxSize)); }
  auto plane = [&](const image& s, bool n) {
    Plane a{int(s.get_width()), int(s.get_height()), {}}; a.p.resize(size_t(a.w) * a.h);
    for (int y = 0; y < a.h; y++) for (int x = 0; x < a.w; x++) { auto c = s(x, y); float v[4]; for (int k = 0; k < 4; k++) v[k] = c[k] / 255.f;
      if (n) { for (int k = 0; k < 3; k++) v[k] = v[k] * 2 - 1; float l = std::sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]); if (l < 1e-4f) { v[0] = v[1] = 0; v[2] = l = 1; } for (int k = 0; k < 3; k++) v[k] /= l; }
      for (int k = 0; k < 4; k++) a.at(x, y).v[k] = v[k]; }
    return resample(std::move(a), w, h);
  };
  Plane N, O;
  if (normal) N = plane(*normal, true);
  if (orm) { O = plane(*orm, false); for (auto& t : O.p) t.v[3] = t.v[1] * t.v[1] * t.v[1] * t.v[1]; }  // alpha^2 averages, not roughness
  for (;;) {
    int cw = normal ? N.w : O.w, ch = normal ? N.h : O.h;
    image n(cw, ch), o(cw, ch);
    for (int y = 0; y < ch; y++) for (int x = 0; x < cw; x++) {
      float var = 0;
      if (normal) {
        auto& v = N.at(x, y).v; float l = std::min(1.f, std::sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]));
        float i = 1 / std::max(l, 1e-4f); uint8_t X = u8(v[0] * i * .5f + .5f), Y = u8(v[1] * i * .5f + .5f);
        n(x, y).set(X, X, X, Y);
        if (!outN.empty()) var = std::min(.25f, (1 - l) / std::max(l, .2f) * scale * scale);
      }
      if (orm) { auto& v = O.at(x, y).v; float a2 = v[3] + 2 * var / std::max(rough * rough * rough * rough, .02f); o(x, y).set(u8(v[0]), u8(std::pow(std::min(1.f, a2), .25f)), u8(v[2]), 255); }
    }
    if (normal) outN.push_back(n);
    if (orm) outO.push_back(o);
    if (cw == 1 && ch == 1) break;
    if (normal) N = half(N);
    if (orm) O = half(O);
  }
}

static std::once_flag once;
static void run(basis_compressor_params& p, const std::string& file, bool stats = false) {
  std::call_once(once, [] { basisu_encoder_init(); });
  job_pool jobs(6);
  p.m_pJob_pool = &jobs;
  p.m_multithreading = true; p.m_status_output = false; p.m_print_stats = false; p.m_compute_stats = stats;
  p.m_mip_gen = false; p.m_check_for_alpha = true;
  p.m_create_ktx2_file = true; p.m_ktx2_uastc_supercompression = basist::KTX2_SS_ZSTANDARD; p.m_ktx2_zstd_supercompression_level = 15;
  p.m_write_output_basis_or_ktx2_files = true; p.m_out_filename = file;
  basis_compressor c;
  if (!c.init(p)) throw std::runtime_error("basisu init failed: " + file);
  if (c.process() != basis_compressor::cECSuccess) throw std::runtime_error("basisu encode failed: " + file);
  if (stats) for (size_t i = 0; i < std::min<size_t>(3, c.get_stats().size()); i++) { auto& s = c.get_stats()[i]; printf("  mip %zu: rgb %.2f dB, a %.2f dB\n", i, s.m_basis_rgb_avg_psnr, s.m_basis_a_avg_psnr); }
}

void writeLdr(const std::string& file, std::vector<image> mips, kb::fmt::TexKind kind, const TexOptions& o) {
  basis_compressor_params p;
  using F = basist::basis_tex_format;
  bool srgb = kind == kb::fmt::Color;
  if (o.mode == "uastc") p.set_format_mode(F::cUASTC_LDR_4x4);
  else p.set_format_mode_and_quality_effort(o.mode == "xuastc4" ? F::cXUASTC_LDR_4x4 : o.mode == "xuastc5" ? F::cXUASTC_LDR_5x5 : o.mode == "xuastc8" ? F::cXUASTC_LDR_8x8 : F::cXUASTC_LDR_6x6, o.quality, o.fast ? 1 : 4);
  p.set_srgb_options(srgb);
  p.m_source_images.push_back(mips[0]);
  p.m_source_mipmap_images.resize(1);
  for (size_t i = 1; i < mips.size(); i++) p.m_source_mipmap_images[0].push_back(mips[i]);
  p.m_pack_uastc_ldr_4x4_flags = o.fast ? cPackUASTCLevelFastest : cPackUASTCLevelDefault;
  if (o.rdo > 0 && !o.fast) { p.m_rdo_uastc_ldr_4x4 = true; p.m_rdo_uastc_ldr_4x4_quality_scalar = kind == kb::fmt::NormalMap ? o.rdo * .5f : o.rdo; }
  run(p, file, o.stats);
}

void writeLdrArray(const std::string& file, const std::vector<std::vector<image>>& layers, const TexOptions& o) {
  basis_compressor_params p;
  p.set_format_mode(basist::basis_tex_format::cUASTC_LDR_4x4);
  p.set_srgb_options(false);
  p.m_tex_type = basist::cBASISTexType2DArray;
  p.m_source_mipmap_images.resize(layers.size());
  for (size_t l = 0; l < layers.size(); l++) { p.m_source_images.push_back(layers[l][0]); for (size_t m = 1; m < layers[l].size(); m++) p.m_source_mipmap_images[l].push_back(layers[l][m]); }
  p.m_pack_uastc_ldr_4x4_flags = o.fast ? cPackUASTCLevelFastest : cPackUASTCLevelDefault;
  if (o.rdo > 0 && !o.fast) { p.m_rdo_uastc_ldr_4x4 = true; p.m_rdo_uastc_ldr_4x4_quality_scalar = o.rdo; }
  run(p, file);
}

void writeHdr(const std::string& file, const std::vector<std::vector<Image>>& layers, bool cube, const TexOptions& o) {
  basis_compressor_params p;
  p.set_format_mode(basist::basis_tex_format::cUASTC_HDR_4x4);
  p.m_uastc_hdr_4x4_options.set_quality_level(o.fast ? 0 : 2);
  p.m_tex_type = cube ? basist::cBASISTexTypeCubemapArray : basist::cBASISTexType2DArray;
  p.m_ktx2_and_basis_srgb_transfer_function = false; p.m_perceptual = false;
  p.m_source_mipmap_images_hdr.resize(layers.size());
  for (size_t l = 0; l < layers.size(); l++) {
    p.m_source_images_hdr.push_back(layers[l][0]);
    for (size_t m = 1; m < layers[l].size(); m++) p.m_source_mipmap_images_hdr[l].push_back(layers[l][m]);
  }
  run(p, file);
}
}  // namespace cook
