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

// What every mesh of the game needs, drawn into 16 x 2 numbers and read back: a storage buffer in the vertex stage, packed corners through an index
// buffer, and the number of the draw. Upper row: the number as first instance. Lower row: out of a vertex buffer.
static const char* kMeasure = R"(
@group(0) @binding(0) var<storage, read> draws: array<vec4u>;
struct V { @builtin(position) p: vec4f, @location(0) @interpolate(flat) c: vec4u }
fn spot(p: vec4f, j: vec4u, id: u32) -> V { return V(vec4f(p.xy * 4. - 1., .5, 1.), draws[id * 5u] ^ draws[id * 5u + 3u].wzyx ^ j); }
@vertex fn first(@location(0) p: vec4f, @location(1) j: vec4u, @builtin(instance_index) id: u32) -> V { return spot(p, j, id); }
@vertex fn number(@location(0) p: vec4f, @location(1) j: vec4u, @location(7) id: u32) -> V { return spot(p, j, id); }
@fragment fn fs(v: V) -> @location(0) vec4u { return v.c; })";
constexpr uint32_t kSpots = 16;
static void measure(int pretend, std::function<void(int)> done) {      // 0 good, 1 only with numbers, 2 wrong
  struct Run { Buffer back; uint32_t want[kSpots * 4]; std::function<void(int)> done; int pretend; }; auto* r = new Run; r->done = std::move(done); r->pretend = pretend;
  uint32_t draws[kSpots * 20]; uint32_t x = 2463534242u; for (auto& d : draws) { x ^= x << 13; x ^= x >> 17; x ^= x << 5; d = x; }
  struct Corner { uint16_t p[4]; uint8_t j[4]; uint32_t pad; } c[3] = {{{0, 0, 0, 0}, {1, 2, 3, 4}, 0}, {{65535, 0, 0, 0}, {1, 2, 3, 4}, 0}, {{0, 65535, 0, 0}, {1, 2, 3, 4}, 0}}; const uint32_t ix[4] = {0, 1, 2, 0};
  for (uint32_t i = 0; i < kSpots; i++) for (uint32_t k = 0; k < 4; k++) r->want[i * 4 + k] = draws[i * 20 + k] ^ draws[i * 20 + 15 - k] ^ (k + 1);
  Buffer bDraws = gpu.buffer("measure draws", draws, sizeof draws, BufferUsage::Storage), bCorner = gpu.buffer("measure corners", c, sizeof c, BufferUsage::Vertex), bIndex = gpu.buffer("measure index", ix, sizeof ix, BufferUsage::Index);
  BindGroupLayout l = makeLayout("measure", {{0, Bind::StorageRead, kVS}}); BindGroup g = makeGroup("measure", l, {{0, bDraws}}); PipelineLayout pl = makePipelineLayout({l}); ShaderModule m = gpu.shader("measure", kMeasure);
  const VertexAttribute at[] = {{.format = VertexFormat::Unorm16x4, .offset = 0, .shaderLocation = 0}, {.format = VertexFormat::Uint8x4, .offset = 8, .shaderLocation = 1}};
  const VertexBufferLayout vb[2] = {{.stepMode = VertexStepMode::Vertex, .arrayStride = 16, .attributeCount = 2, .attributes = at}, gpu.numbers()};
  Texture t = gpu.texture("measure", kSpots, 2, TextureFormat::RGBA32Uint, TextureUsage::RenderAttachment | TextureUsage::CopySrc); RenderPipeline p[2];
  for (int i = 0; i < 2; i++) {
    RenderPipelineDescriptor d; d.label = "measure"; d.layout = pl; d.vertex.module = m; d.vertex.entryPoint = i ? "number" : "first"; d.vertex.bufferCount = i ? 2 : 1; d.vertex.buffers = vb;
    ColorTargetState cs; cs.format = TextureFormat::RGBA32Uint; FragmentState f; f.module = m; f.entryPoint = "fs"; f.targetCount = 1; f.targets = &cs; d.fragment = &f; p[i] = gpu.device.CreateRenderPipeline(&d);
  }
  CommandEncoder e = gpu.device.CreateCommandEncoder(); RenderPassColorAttachment a; a.view = view(t); a.loadOp = LoadOp::Clear; a.storeOp = StoreOp::Store; a.clearValue = {0, 0, 0, 0};
  RenderPassDescriptor rd; rd.colorAttachmentCount = 1; rd.colorAttachments = &a; RenderPassEncoder q = e.BeginRenderPass(&rd); q.SetBindGroup(0, g); q.SetIndexBuffer(bIndex, IndexFormat::Uint32); q.SetVertexBuffer(0, bCorner);
  for (int i = 0; i < 2; i++) { q.SetPipeline(p[i]); for (uint32_t k = 0; k < kSpots; k++) { q.SetViewport(float(k), float(i), 1, 1, 0, 1); if (i) { gpu.bindNumbers(q, 1, k, 1); q.DrawIndexed(3, 1, 0, 0, 0); } else q.DrawIndexed(3, 1, 0, 0, k); } }
  q.End(); BufferDescriptor bd; bd.size = 512; bd.usage = BufferUsage::MapRead | BufferUsage::CopyDst; r->back = gpu.device.CreateBuffer(&bd);
  TexelCopyTextureInfo from; from.texture = t; TexelCopyBufferInfo to; to.buffer = r->back; to.layout.bytesPerRow = 256; to.layout.rowsPerImage = 2; Extent3D size{kSpots, 2, 1}; e.CopyTextureToBuffer(&from, &to, &size);
  CommandBuffer cb = e.Finish(); gpu.queue.Submit(1, &cb);
  r->back.MapAsync(MapMode::Read, 0, 512, CallbackMode::AllowSpontaneous, [r](MapAsyncStatus s, StringView) {
    int verdict = r->pretend; auto got = s == MapAsyncStatus::Success ? (const uint8_t*)r->back.GetConstMappedRange(0, 512) : nullptr;
    // nothing could be read back: that says nothing about the card, so the game starts as always
    if (got) verdict = !r->pretend && !memcmp(got, r->want, sizeof r->want) ? 0 : r->pretend < 2 && !memcmp(got + 256, r->want, sizeof r->want) ? 1 : 2;
    r->back.Unmap(); auto f = std::move(r->done); delete r; f(verdict);
  });
}

void initGpu(const char* canvas, int pretend, std::function<void(bool, const char*)> done) {
  static int wrong; wrong = pretend;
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
      measure(wrong, [](int verdict) { gpu.numbered = verdict == 1; verdict == 2 ? cb(false, "The graphics card draws wrongly") : cb(true, ""); });
    });
  });
}

Buffer Gpu::buffer(const char* label, uint64_t size, BufferUsage usage) const { BufferDescriptor d; d.label = label; d.size = (size + 15) & ~15ull; d.usage = usage | BufferUsage::CopyDst; return device.CreateBuffer(&d); }
Buffer Gpu::buffer(const char* label, const void* data, uint64_t size, BufferUsage usage) const { Buffer b = buffer(label, size, usage); write(b, 0, data, size); return b; }
ShaderModule Gpu::shader(const char* label, const char* code) const { ShaderSourceWGSL w; w.code = code; ShaderModuleDescriptor d; d.nextInChain = &w; d.label = label; return device.CreateShaderModule(&d); }
ShaderModule Gpu::shaderFrom(const char* label, const char* code) const {
  if (!numbered) return shader(label, code);
  const std::string from = "@builtin(instance_index)"; std::string s = code; for (size_t i = 0; (i = s.find(from, i)) != std::string::npos;) s.replace(i, from.size(), "@location(7)"); return shader(label, s.c_str());
}
const VertexBufferLayout& Gpu::numbers() const {
  static const VertexAttribute a{.format = VertexFormat::Uint32, .offset = 0, .shaderLocation = 7}; static const VertexBufferLayout l{.stepMode = VertexStepMode::Instance, .arrayStride = 4, .attributeCount = 1, .attributes = &a}; return l;
}
void Gpu::bindNumbers(const RenderPassEncoder& p, uint32_t slot, uint32_t first, uint32_t count) {
  if (first + count > idCount) { idCount = std::max(first + count, std::max(8192u, idCount * 2)); std::vector<uint32_t> v(idCount); for (uint32_t i = 0; i < idCount; i++) v[i] = i; ids = buffer("numbers", v.data(), v.size() * 4, BufferUsage::Vertex); }
  p.SetVertexBuffer(slot, ids, first * 4ull, count * 4ull);
}
void Gpu::draw(const RenderPassEncoder& p, uint32_t slot, uint32_t vertices, uint32_t count, uint32_t first) { if (!numbered) return p.Draw(vertices, count, 0, first); bindNumbers(p, slot, first, count); p.Draw(vertices, count); }
void Gpu::drawIndexed(const RenderPassEncoder& p, uint32_t slot, uint32_t indices, uint32_t count, uint32_t from, uint32_t first) { if (!numbered) return p.DrawIndexed(indices, count, from, 0, first); bindNumbers(p, slot, first, count); p.DrawIndexed(indices, count, from, 0, 0); }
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
