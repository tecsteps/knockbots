#include "gpu/gpu.h"
#include <emscripten/emscripten.h>
#include <algorithm>
#include <cstdio>
#include <cstring>

namespace kb {
Gpu gpu;
GpuTimer gpuTimer;
using namespace wgpu;

EM_JS(void, js_gpu_error, (const char* m), { (Module['onGpuError'] || console.error)(UTF8ToString(m)) });
EM_JS(void, js_gpu_lost, (int reason, const char* m), { if (Module['onDeviceLost']) Module['onDeviceLost'](reason, UTF8ToString(m)) });
EM_JS(int, js_canvas_format, (), { return navigator.gpu.getPreferredCanvasFormat() === 'rgba8unorm' ? 1 : 0 });

void initGpu(const char* canvas, std::function<void(bool, const char*)> done) {
  static std::function<void(bool, const char*)> cb; cb = std::move(done);
  static std::string sel; sel = canvas;
  gpu.instance = CreateInstance();
  if (!gpu.instance) return cb(false, "WebGPU is not available");
  RequestAdapterOptions o; o.powerPreference = PowerPreference::HighPerformance;
  gpu.instance.RequestAdapter(&o, CallbackMode::AllowSpontaneous, [](RequestAdapterStatus s, Adapter a, StringView) {
    if (s != RequestAdapterStatus::Success) return cb(false, "No graphics adapter");
    gpu.adapter = a;
    std::vector<FeatureName> f;
    auto want = [&](FeatureName n, bool& flag) { flag = a.HasFeature(n); if (flag) f.push_back(n); };
    bool d32 = false, filt = false;
    want(FeatureName::TimestampQuery, gpu.timestamps); want(FeatureName::TextureCompressionBC, gpu.bc); want(FeatureName::TextureCompressionASTC, gpu.astc);
    want(FeatureName::RG11B10UfloatRenderable, gpu.rg11); want(FeatureName::IndirectFirstInstance, gpu.indirectFirst); (void)d32; (void)filt;
    static std::vector<FeatureName> keep; keep = f;
    DeviceDescriptor d; d.requiredFeatureCount = keep.size(); d.requiredFeatures = keep.data(); d.label = "knockbots";
    d.SetDeviceLostCallback(CallbackMode::AllowSpontaneous, [](const Device&, DeviceLostReason r, StringView m) { gpu.lost = true; js_gpu_lost(int(r), std::string(std::string_view(m)).c_str()); });
    d.SetUncapturedErrorCallback([](const Device&, ErrorType, StringView m) { gpu.errors++; js_gpu_error(std::string(std::string_view(m)).c_str()); });
    a.RequestDevice(&d, CallbackMode::AllowSpontaneous, [](RequestDeviceStatus s, Device v, StringView m) {
      if (s != RequestDeviceStatus::Success) return cb(false, "No graphics device");
      gpu.device = v; gpu.queue = v.GetQueue();
      EmscriptenSurfaceSourceCanvasHTMLSelector c; c.selector = sel.c_str(); SurfaceDescriptor sd; sd.nextInChain = &c;
      gpu.surface = gpu.instance.CreateSurface(&sd);
      gpu.canvasFormat = js_canvas_format() ? TextureFormat::RGBA8Unorm : TextureFormat::BGRA8Unorm;
      gpuTimer.init();
      cb(true, "");
    });
  });
}

Buffer Gpu::buffer(const char* label, uint64_t size, BufferUsage usage) const { BufferDescriptor d; d.label = label; d.size = (size + 15) & ~15ull; d.usage = usage | BufferUsage::CopyDst; return device.CreateBuffer(&d); }
Buffer Gpu::buffer(const char* label, const void* data, uint64_t size, BufferUsage usage) const { Buffer b = buffer(label, size, usage); write(b, 0, data, size); return b; }
ShaderModule Gpu::shader(const char* label, const char* code) const { ShaderSourceWGSL w; w.code = code; ShaderModuleDescriptor d; d.nextInChain = &w; d.label = label; return device.CreateShaderModule(&d); }
Texture Gpu::texture(const char* label, uint32_t w, uint32_t h, TextureFormat f, TextureUsage usage, uint32_t mips, uint32_t samples, uint32_t layers, TextureDimension dim) const {
  TextureDescriptor d; d.label = label; d.usage = usage; d.dimension = dim; d.size = {std::max(1u, w), std::max(1u, h), layers}; d.format = f; d.mipLevelCount = mips; d.sampleCount = samples; return device.CreateTexture(&d);
}
void Gpu::writeTexture(const Texture& t, const void* data, size_t bytes, uint32_t row, uint32_t rows, Extent3D size, uint32_t mip, uint32_t layer) const {
  TexelCopyTextureInfo i; i.texture = t; i.mipLevel = mip; i.origin = {0, 0, layer}; TexelCopyBufferLayout l; l.bytesPerRow = row; l.rowsPerImage = rows; queue.WriteTexture(&i, data, bytes, &l, &size);
}

BindGroupLayout makeLayout(const char* label, std::initializer_list<Bind> bs) {
  std::vector<BindGroupLayoutEntry> e;
  for (auto& b : bs) {
    BindGroupLayoutEntry x; x.binding = b.slot; x.visibility = b.stage; using D = TextureViewDimension; using S = TextureSampleType;
    auto tex = [&](S s, D d) { x.texture.sampleType = s; x.texture.viewDimension = d; };
    switch (b.kind) {
      case Bind::Uniform: x.buffer.type = BufferBindingType::Uniform; x.buffer.minBindingSize = b.minSize; break;
      case Bind::UniformDynamic: x.buffer.type = BufferBindingType::Uniform; x.buffer.hasDynamicOffset = true; x.buffer.minBindingSize = b.minSize; break;
      case Bind::StorageRead: x.buffer.type = BufferBindingType::ReadOnlyStorage; break;
      case Bind::StorageRW: x.buffer.type = BufferBindingType::Storage; break;
      case Bind::Tex: tex(S::Float, D::e2D); break;
      case Bind::TexNoFilter: tex(S::UnfilterableFloat, D::e2D); break;
      case Bind::Depth: tex(S::Depth, D::e2D); break;
      case Bind::DepthArray: tex(S::Depth, D::e2DArray); break;
      case Bind::Tex3D: tex(S::Float, D::e3D); break;
      case Bind::TexArray: tex(S::Float, D::e2DArray); break;
      case Bind::CubeArray: tex(S::Float, D::CubeArray); break;
      case Bind::Sampler: x.sampler.type = SamplerBindingType::Filtering; break;
      case Bind::SamplerPoint: x.sampler.type = SamplerBindingType::NonFiltering; break;
      case Bind::SamplerCmp: x.sampler.type = SamplerBindingType::Comparison; break;
      case Bind::Image: x.storageTexture.access = StorageTextureAccess::WriteOnly; x.storageTexture.format = b.format; x.storageTexture.viewDimension = D::e2D; break;
    }
    e.push_back(x);
  }
  BindGroupLayoutDescriptor d; d.label = label; d.entryCount = e.size(); d.entries = e.data(); return gpu.device.CreateBindGroupLayout(&d);
}
BindGroup makeGroup(const char* label, const BindGroupLayout& l, std::initializer_list<Res> r) {
  std::vector<BindGroupEntry> e; for (auto& x : r) e.push_back(x.e);
  BindGroupDescriptor d; d.label = label; d.layout = l; d.entryCount = e.size(); d.entries = e.data(); return gpu.device.CreateBindGroup(&d);
}
PipelineLayout makePipelineLayout(std::initializer_list<BindGroupLayout> l) { PipelineLayoutDescriptor d; d.bindGroupLayoutCount = l.size(); d.bindGroupLayouts = l.begin(); return gpu.device.CreatePipelineLayout(&d); }

void GpuTimer::init() {
  if (!gpu.timestamps) return;
  QuerySetDescriptor q; q.type = QueryType::Timestamp; q.count = kMax * 2; set_ = gpu.device.CreateQuerySet(&q);
  resolve_ = gpu.buffer("timer resolve", kMax * 16, BufferUsage::QueryResolve | BufferUsage::CopySrc);
  for (auto& s : slots_) { BufferDescriptor d; d.size = kMax * 16; d.usage = BufferUsage::MapRead | BufferUsage::CopyDst; s.buf = gpu.device.CreateBuffer(&d); }
}
const PassTimestampWrites* GpuTimer::scope(const char* name) {
  if (!set_ || !enabled || names_.size() >= kMax) return nullptr;
  uint32_t i = uint32_t(names_.size()); names_.push_back(name); w_[i].querySet = set_; w_[i].beginningOfPassWriteIndex = i * 2; w_[i].endOfPassWriteIndex = i * 2 + 1; return &w_[i];
}
void GpuTimer::resolve(const CommandEncoder& e) {
  cur_ = -1; if (names_.empty()) return;
  for (int i = 0; i < kSlots; i++) if (!slots_[i].busy) { cur_ = i; break; }
  if (cur_ < 0) { names_.clear(); return; }
  uint32_t n = uint32_t(names_.size()); e.ResolveQuerySet(set_, 0, n * 2, resolve_, 0); e.CopyBufferToBuffer(resolve_, 0, slots_[cur_].buf, 0, n * 16);
  slots_[cur_].names = std::move(names_); names_.clear();
}
void GpuTimer::collect() {
  if (cur_ < 0) return;
  Slot* s = &slots_[cur_]; s->busy = true;
  s->buf.MapAsync(MapMode::Read, 0, s->names.size() * 16, CallbackMode::AllowSpontaneous, [this, s](MapAsyncStatus st, StringView) {
    s->busy = false; if (st != MapAsyncStatus::Success) return;
    auto t = (const uint64_t*)s->buf.GetConstMappedRange(0, s->names.size() * 16); uint64_t lo = ~0ull, hi = 0;
    if (t) for (size_t i = 0; i < s->names.size(); i++) {
      float ms = t[i * 2 + 1] > t[i * 2] ? float(t[i * 2 + 1] - t[i * 2]) * 1e-6f : 0; lo = std::min(lo, t[i * 2]); hi = std::max(hi, t[i * 2 + 1]);
      auto h = std::find_if(hist_.begin(), hist_.end(), [&](auto& p) { return p.first == s->names[i]; });
      if (h == hist_.end()) { hist_.push_back({s->names[i], {}}); h = hist_.end() - 1; }
      h->second.push_back(ms); if (h->second.size() > 64) h->second.erase(h->second.begin());
    }
    if (hi > lo) total_ = float(hi - lo) * 1e-6f; s->buf.Unmap();
  });
}
std::string GpuTimer::json() const {
  std::string o = "{"; char b[96];
  for (auto& [n, v] : hist_) { if (v.empty()) continue; auto c = v; std::sort(c.begin(), c.end()); snprintf(b, sizeof b, "%s\"%s\":%.3f", o.size() > 1 ? "," : "", n.c_str(), c[c.size() / 2]); o += b; }
  return o + "}";
}
}  // namespace kb
