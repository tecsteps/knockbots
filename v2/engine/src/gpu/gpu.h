// Thin wrapper around webgpu_cpp.h. All other modules reach WebGPU through here.
#pragma once
#include <webgpu/webgpu_cpp.h>
#include <cstdint>
#include <functional>
#include <initializer_list>
#include <span>
#include <string>
#include <utility>
#include <vector>

namespace kb {
struct Gpu {
  wgpu::Instance instance;
  wgpu::Adapter adapter;
  wgpu::Device device;
  wgpu::Queue queue;
  wgpu::Surface surface;
  wgpu::TextureFormat canvasFormat = wgpu::TextureFormat::BGRA8Unorm;
  bool timestamps = false, bc = false, astc = false, rg11 = false, transient = false, indirectFirst = false;
  uint32_t errors = 0;       // uncaptured validation errors since start
  bool lost = false;
  // How a draw tells its shader its number. Normally as the first instance; on a graphics card that hands that over wrongly (measured once at
  // start, gpu.cpp, measure) the number comes out of a vertex buffer with 0, 1, 2 ... instead.
  bool numbered = false;

  wgpu::Buffer buffer(const char* label, uint64_t size, wgpu::BufferUsage usage) const;
  wgpu::Buffer buffer(const char* label, const void* data, uint64_t size, wgpu::BufferUsage usage) const;
  wgpu::ShaderModule shader(const char* label, const char* wgsl) const;
  wgpu::ShaderModule shaderFrom(const char* label, const char* wgsl) const;      // for shaders whose draws start at another instance than 0
  const wgpu::VertexBufferLayout& numbers() const;                               // numbered only: the last vertex buffer of their pipelines
  void draw(const wgpu::RenderPassEncoder& p, uint32_t slot, uint32_t vertices, uint32_t count, uint32_t first);      // slot: where numbers() stands
  void drawIndexed(const wgpu::RenderPassEncoder& p, uint32_t slot, uint32_t indices, uint32_t count, uint32_t from, uint32_t first);
  void bindNumbers(const wgpu::RenderPassEncoder& p, uint32_t slot, uint32_t first, uint32_t count);
  wgpu::Buffer ids; uint32_t idCount = 0;
  wgpu::Texture texture(const char* label, uint32_t w, uint32_t h, wgpu::TextureFormat f, wgpu::TextureUsage usage, uint32_t mips = 1, uint32_t samples = 1, uint32_t layers = 1,
                        wgpu::TextureDimension dim = wgpu::TextureDimension::e2D) const;
  void write(const wgpu::Buffer& b, uint64_t at, const void* d, uint64_t n) const { if (n) queue.WriteBuffer(b, at, d, (n + 3) & ~3ull); }
  void writeTexture(const wgpu::Texture& t, const void* data, size_t bytes, uint32_t row, uint32_t rows, wgpu::Extent3D size, uint32_t mip = 0, uint32_t layer = 0) const;
};
extern Gpu gpu;

// Requests adapter and device and measures that they draw; done(ok, message) runs later on the main thread.
// pretend, for the tests: 1 the first instance is wrong here, 2 nothing is right here
void initGpu(const char* canvasSelector, int pretend, std::function<void(bool, const char*)> done);

inline wgpu::TextureView view(const wgpu::Texture& t, wgpu::TextureViewDimension d = wgpu::TextureViewDimension::Undefined, uint32_t mip = 0, uint32_t mips = wgpu::kMipLevelCountUndefined, uint32_t layer = 0, uint32_t layers = wgpu::kArrayLayerCountUndefined) {
  wgpu::TextureViewDescriptor v{.dimension = d, .baseMipLevel = mip, .mipLevelCount = mips, .baseArrayLayer = layer, .arrayLayerCount = layers};
  return t.CreateView(&v);
}

// Compact bind group layouts and groups.
struct Bind {
  enum Kind { Uniform, UniformDynamic, StorageRead, StorageRW, Tex, TexNoFilter, Depth, DepthArray, Tex3D, TexArray, CubeArray, Sampler, SamplerPoint, SamplerCmp, Image };
  uint32_t slot; Kind kind; wgpu::ShaderStage stage; uint64_t minSize = 0; wgpu::TextureFormat format = wgpu::TextureFormat::Undefined;
};
constexpr auto kVS = wgpu::ShaderStage::Vertex, kFS = wgpu::ShaderStage::Fragment, kCS = wgpu::ShaderStage::Compute;
wgpu::BindGroupLayout makeLayout(const char* label, std::initializer_list<Bind> b);
struct Res {
  wgpu::BindGroupEntry e;
  Res(uint32_t s, const wgpu::Buffer& b, uint64_t size = wgpu::kWholeSize, uint64_t at = 0) { e.binding = s; e.buffer = b; e.size = size; e.offset = at; }
  Res(uint32_t s, const wgpu::TextureView& t) { e.binding = s; e.textureView = t; }
  Res(uint32_t s, const wgpu::Sampler& t) { e.binding = s; e.sampler = t; }
};
wgpu::BindGroup makeGroup(const char* label, const wgpu::BindGroupLayout& l, std::initializer_list<Res> r);
wgpu::PipelineLayout makePipelineLayout(std::initializer_list<wgpu::BindGroupLayout> l);

// GPU time per named pass through timestamp queries. Safe no-op without them.
class GpuTimer {
 public:
  void init();
  // Valid until the next begin(); pass it to PassTimestampWrites. Null when off.
  const wgpu::PassTimestampWrites* scope(const char* name);
  void resolve(const wgpu::CommandEncoder& e);    // after the last pass
  void collect();                                 // after submit
  std::string json() const;                       // {"pass":ms,...} medians of the last 64 frames
  float total() const { return total_; }
  void reset() { hist_.clear(); }
  bool enabled = true;
 private:
  static constexpr int kMax = 40, kSlots = 4;
  struct Slot { wgpu::Buffer buf; bool busy = false; std::vector<std::string> names; };
  wgpu::QuerySet set_; wgpu::Buffer resolve_; Slot slots_[kSlots]; int cur_ = -1; std::vector<std::string> names_;
  wgpu::PassTimestampWrites w_[kMax]; std::vector<std::pair<std::string, std::vector<float>>> hist_; float total_ = 0;
};
extern GpuTimer gpuTimer;
}  // namespace kb
