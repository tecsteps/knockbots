// Runtime assets: models (.kbm), arena light (.kbe), textures (.ktx2).
// Loading is asynchronous; objects exist at once and become ready() later.
#pragma once
#include "asset/format.h"
#include "core/math.h"
#include "gpu/gpu.h"
#include <memory>
#include <string>
#include <string_view>

namespace kb {
struct Skeleton {
  struct Joint { std::string name; int parent; mat4 invBind, bind; vec3 t; quat r; vec3 s; };
  std::vector<Joint> joints;                 // parents come before children
  int find(std::string_view name) const;     // -1 when missing
  int size() const { return int(joints.size()); }
};

struct TextureRes { wgpu::Texture tex; wgpu::TextureView view; bool ready = false, failed = false; uint32_t w = 0, h = 0, layers = 0, mips = 0, bytes = 0, full = 0, version = 0; bool refining = false, sharp = false; wgpu::Texture next; std::string url; fmt::TexKind kind = fmt::Data; wgpu::TextureViewDimension dim = wgpu::TextureViewDimension::e2D; };
using TexturePtr = std::shared_ptr<TextureRes>;

struct Material {
  fmt::Material data;
  TexturePtr tex[fmt::TexSlots];
  wgpu::Buffer uniform;
  wgpu::BindGroup group;        // rebuilt by the renderer when a texture arrives
  uint32_t readyMask = ~0u;     // textures (and their versions) included in group
};

struct Model {
  std::string url;
  bool ready = false, failed = false;
  fmt::ModelHeader head{};
  std::vector<Material> materials;
  std::vector<std::string> modules;          // names; a draw hides modules by bit
  std::vector<fmt::Prim> prims;              // sorted by material, then module
  Skeleton skeleton;
  wgpu::Buffer vertexA, vertexB, indices;
  uint64_t moduleBit(std::string_view name) const;             // 0 when missing
  uint64_t modulesWith(std::string_view prefix) const;
};
using ModelPtr = std::shared_ptr<Model>;

struct Environment {
  std::string url;
  bool ready = false, failed = false;
  fmt::EnvHeader head{};
  ModelPtr model;
  TexturePtr reflections, lightmaps, keymask, share;      // share: what single signs add to the lightmaps, see life/
  wgpu::Texture sh; wgpu::TextureView shView;
  std::vector<uint8_t> life;                 // raw block for Life (life/format.h), empty = still arena
  std::vector<float> shCpu;                  // dimZ*dimY*dimX*12, for CPU-side lookups
  vec3 irradiance(vec3 p, vec3 n) const;     // irradiance / pi
};
using EnvPtr = std::shared_ptr<Environment>;

namespace assets {
void init(int firstCap, int fullCap);         // largest texture edge at first load and after refine(); 0 = all
void refine();                                // call per frame once playable: loads the skipped mips, two files at a time
bool complete();                              // nothing in flight and nothing left to refine
ModelPtr model(const std::string& url);
EnvPtr environment(const std::string& url);
TexturePtr texture(const std::string& url, fmt::TexKind kind, wgpu::TextureViewDimension dim = wgpu::TextureViewDimension::e2D);
void bytes(const std::string& url, std::function<void(const uint8_t*, size_t)> done);   // null, 0 on failure
int pending();                                // requests in flight
int requested();
size_t downloaded();                          // bytes
// The full-size maps of the robots come after the fight has begun (web/late.js). The page fills a finer texture beside the one in use and offers it:
// offer keeps it ready, exchange puts all offered ones in place of the small ones, between two pictures. The app says when nobody can see it.
bool offered();
void exchange();
TexturePtr solid(uint8_t r, uint8_t g, uint8_t b, uint8_t a);
}  // namespace assets
}  // namespace kb
