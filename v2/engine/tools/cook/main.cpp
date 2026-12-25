#include "cook.h"
#include <cstdio>
#include <cstring>
#include <filesystem>
int main(int c, char** v) {
  auto usage = [] { puts("kbcook model in.glb out.kbm | env arena.json out.kbe | detail out.ktx2\n  --tex N (max texture size, 2048)  --rdo L (0.6)  --mode uastc|xuastc4|xuastc5|xuastc6|xuastc8  --quality 1..100  --fast  --force"); return 2; };
  if (c < 3) return usage();
  std::vector<std::string> a; ModelOptions o;
  for (int i = 1; i < c; i++) { std::string s = v[i]; if (s == "--tex" && i + 1 < c) o.tex.maxSize = atoi(v[++i]); else if (s == "--rdo" && i + 1 < c) o.tex.rdo = float(atof(v[++i])); else if (s == "--mode" && i + 1 < c) o.tex.mode = v[++i]; else if (s == "--quality" && i + 1 < c) o.tex.quality = atoi(v[++i]); else if (s == "--fast") o.tex.fast = true; else if (s == "--force") o.force = true; else a.push_back(s); }
  try {
    std::string out = a.back(); auto dir = std::filesystem::path(out).parent_path(); if (!dir.empty()) std::filesystem::create_directories(dir);
    if (a[0] == "model" && a.size() == 3) { auto s = cookModel(a[1], a[2], o); printf("model %s: %zu/%zu/%zu tris, %zu verts, %zu prims, %zu materials, %zu textures, %zu joints, %zu modules, %.2f MB\n", a[2].c_str(), s.tris[0], s.tris[1], s.tris[2], s.vertices, s.prims, s.materials, s.textures, s.joints, s.modules, s.bytes / 1048576.0); }
    else if (a[0] == "env" && a.size() == 3) cookEnv(a[1], a[2], o);
    else if (a[0] == "detail" && a.size() == 2) cookDetail("", a[1], o);
    else if (a[0] == "tex" && a.size() == 4) {   // tex color|normal|data in.png out.ktx2: codec experiments
      basisu::image in; if (!cook::load(a[2], in)) throw std::runtime_error("cannot read " + a[2]);
      std::vector<basisu::image> n, d; o.tex.stats = true;
      if (a[1] == "normal") cook::mipsNormalOrm(&in, nullptr, 1, 1, o.tex.maxSize, n, d); else if (a[1] == "data") cook::mipsNormalOrm(nullptr, &in, 1, 1, o.tex.maxSize, n, d); else n = cook::mipsColor(in, true, o.tex.maxSize);
      cook::writeLdr(a[3], a[1] == "data" ? d : n, a[1] == "normal" ? kb::fmt::NormalMap : a[1] == "data" ? kb::fmt::Data : kb::fmt::Color, o.tex);
    }
    else return usage();
  } catch (const std::exception& e) { fprintf(stderr, "kbcook: %s\n", e.what()); return 1; }
  return 0;
}
