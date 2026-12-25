// Image loading, mip building and KTX2 encoding for the cooker.
#pragma once
#include "../../src/asset/format.h"
#include "encoder/basisu_comp.h"
#include <functional>
#include <string>
#include <vector>

namespace cook {
using Image = basisu::imagef;                       // linear float RGBA, also for data maps
template <class F> void parallel(int n, F f);

struct TexOptions {
  int maxSize = 2048;
  float rdo = 0.6f;       // UASTC rate-distortion lambda, 0 off
  bool fast = false;      // preview quality
  std::string mode = "xuastc6";  // uastc | xuastc4 | xuastc5 | xuastc6 | xuastc8
  int quality = 70;       // XUASTC only: 1..99 DCT quality, 100 lossless supercompression
  bool stats = false;     // print PSNR per mip
};

bool load(const std::string& path, basisu::image& out);
bool loadMemory(const void* data, size_t bytes, basisu::image& out);
// mips: level 0..n. kind decides swizzle and transfer function.
void writeLdr(const std::string& file, std::vector<basisu::image> mips, kb::fmt::TexKind kind, const TexOptions& o);
// layers[layer][mip]; cube: layers = 6 * cubes
void writeHdr(const std::string& file, const std::vector<std::vector<Image>>& layers, bool cube, const TexOptions& o);

void writeLdrArray(const std::string& file, const std::vector<std::vector<basisu::image>>& layers, const TexOptions& o);

std::vector<basisu::image> mipsColor(const basisu::image& src, bool srgb, int maxSize, float maskCutoff = 0);
// Builds normal and ORM chains together: normal variance lost in a mip goes
// into that mip's roughness, so distant panels do not sparkle.
void mipsNormalOrm(const basisu::image* normal, const basisu::image* orm, float normalScale, float roughness, int maxSize,
                   std::vector<basisu::image>& outN, std::vector<basisu::image>& outO);
}  // namespace cook

#include <atomic>
#include <thread>
template <class F> void cook::parallel(int n, F f) {
  std::atomic<int> next{0};
  std::vector<std::thread> t;
  int c = std::max(1u, std::min(6u, std::thread::hardware_concurrency()));  // shared machine
  for (int i = 0; i < c; i++) t.emplace_back([&] { for (int k; (k = next++) < n;) f(k); });
  for (auto& x : t) x.join();
}
