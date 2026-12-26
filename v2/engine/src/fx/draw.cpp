#include "fx/draw.h"
#include "gen/shaders.h"
#include <emscripten/console.h>
#include <algorithm>
#include <cstring>
namespace kb::fx {
using namespace wgpu;
namespace {
constexpr size_t kMaxBursts = 448;
constexpr uint32_t kCells = 8, kCellPx = 128, kDensity = 64, kLight = 32;
struct FxU { float time, shutter, gloss, warp; vec4 opts; };
enum Pipe { PDecal, PWarp, PDrop, PMirror, PChip, PPuff, PSheet, PSpark, PipeCount };
int pipeOf(int kind) { static const int p[] = {PSpark, PPuff, PChip, PDrop, PDecal, PSheet, PWarp}; return p[kind / 10]; }
uint32_t vertices(int kind) {
  switch (kind) {
    case Flake: case Slab: case Orbit: case Shard: return 36;
    case Spike: return 54;
    case Ring: case HazeRing: case WarpRing: case Gauge: return 130;
    case Bolt: return 66;
    case Crescent: case WarpCrescent: return 98;
    case Trail: return 2 * (kTrailPoints - 1) * 5;
    default: return 4;
  }
}
// The resolved forward picture is an optional member of FrameContext (see
// README.md). Without it refraction is skipped and everything else still draws.
template <class C> TextureView sceneColor(const C& c) { if constexpr (requires { c.color; }) return c.color; else return {}; }
}  // namespace

struct Painter::Impl {
  Buffer bursts, trail, uniform; BindGroupLayout layout; PipelineLayout pl; BindGroup group; ShaderModule module; RenderPipeline pipe[PipeCount]; bool asked[PipeCount]{};
  Texture puffA, puffB; Sampler lin; TextureView vA, vB, vBlack; WGPUTextureView seen = nullptr; bool made = false, baked = false, warpOk = false;
  std::vector<Burst> live; vec4 points[kTrails][kTrailPoints]{}; View view; int submitted = 0, calls = 0;
  struct Run { int pipe; uint32_t vertices, count, first; }; std::vector<Run> runs;

  RenderPipelineDescriptor describe(int p, ColorTargetState& t, BlendState& b, FragmentState& f, DepthStencilState& z, const FrameContext& c) {
    static const char* const vs[] = {"vs_decal", "vs_warp", "vs_drop", "vs_mirror", "vs_chip", "vs_puff", "vs_sheet", "vs_spark"};
    static const char* const fs[] = {"fs_decal", "fs_warp", "fs_drop", "fs_mirror", "fs_chip", "fs_puff", "fs_sheet", "fs_spark"};
    RenderPipelineDescriptor d; d.label = vs[p]; d.layout = pl; d.vertex.module = module; d.vertex.entryPoint = vs[p]; if (gpu.numbered) { d.vertex.bufferCount = 1; d.vertex.buffers = &gpu.numbers(); }
    d.primitive.topology = p == PChip ? PrimitiveTopology::TriangleList : PrimitiveTopology::TriangleStrip; d.primitive.cullMode = p == PChip ? CullMode::Back : CullMode::None;
    b.color = {BlendOperation::Add, BlendFactor::One, BlendFactor::OneMinusSrcAlpha}; b.alpha = {BlendOperation::Add, BlendFactor::Zero, BlendFactor::One};
    t.format = c.hdr; t.blend = &b; f.module = module; f.entryPoint = fs[p]; f.targetCount = 1; f.targets = &t; d.fragment = &f;
    z.format = c.depth; z.depthWriteEnabled = OptionalBool::False; z.depthCompare = p == PMirror ? CompareFunction::Always : CompareFunction::GreaterEqual; d.depthStencil = &z; return d;
  }
  void build(int p, const FrameContext& c, bool now) {
    ColorTargetState t; BlendState b; FragmentState f; DepthStencilState z; auto d = describe(p, t, b, f, z, c);
    if (now) { pipe[p] = gpu.device.CreateRenderPipeline(&d); return; }
    if (asked[p]) return; asked[p] = true;
    gpu.device.CreateRenderPipelineAsync(&d, CallbackMode::AllowSpontaneous, [this, p](CreatePipelineAsyncStatus s, RenderPipeline r, StringView m) { if (s == CreatePipelineAsyncStatus::Success) { if (!pipe[p]) pipe[p] = r; } else { gpu.errors++; emscripten_console_error(("fx pipeline: " + std::string(std::string_view(m))).c_str()); } });
  }
  void make(const FrameContext& c) {
    made = true; using U = BufferUsage;
    bursts = gpu.buffer("fx bursts", kMaxBursts * sizeof(Burst), U::Storage); trail = gpu.buffer("fx trails", sizeof points, U::Storage); uniform = gpu.buffer("fx frame", sizeof(FxU), U::Uniform);
    auto both = kVS | kFS;
    layout = makeLayout("fx", {{0, Bind::StorageRead, both}, {1, Bind::StorageRead, kVS}, {2, Bind::Uniform, both}, {3, Bind::Tex, kFS}, {4, Bind::Tex, kFS}, {5, Bind::Tex, kFS}});
    pl = makePipelineLayout({c.sceneLayout, layout, c.lightLayout}); module = gpu.shaderFrom("fx", wgsl::fx);
    auto use = TextureUsage::TextureBinding | TextureUsage::StorageBinding; uint32_t px = kCells * kCellPx;
    puffA = gpu.texture("fx puff light", px, px, TextureFormat::RGBA8Unorm, use); puffB = gpu.texture("fx puff depth", px, px, TextureFormat::RGBA8Unorm, use); vA = kb::view(puffA); vB = kb::view(puffB); vBlack = {};
    SamplerDescriptor s; s.magFilter = s.minFilter = FilterMode::Linear; lin = gpu.device.CreateSampler(&s);
    for (int i = 0; i < PipeCount; i++) build(i, c, false);
  }
  // Smoke sprites are ray-marched once on the GPU from procedural volumes: 8
  // shapes x 8 ages, with light transmittance stored for six directions.
  void bake(const CommandEncoder& e) {
    baked = true; ShaderModule m = gpu.shader("fx bake", wgsl::fx_bake);
    auto pipeline = [&](const char* n) { ComputePipelineDescriptor d; d.label = n; d.compute.module = m; d.compute.entryPoint = n; return gpu.device.CreateComputePipeline(&d); };
    ComputePipeline a = pipeline("density"), b = pipeline("light"), c = pipeline("march");
    auto use = TextureUsage::TextureBinding | TextureUsage::StorageBinding; auto vol = [&](const char* n, uint32_t k) { return gpu.texture(n, k, k, TextureFormat::RGBA8Unorm, use, 1, 1, k, TextureDimension::e3D); };
    auto V = [](const Texture& t) { return kb::view(t, TextureViewDimension::e3D); };
    TextureView den = V(vol("fx density", kDensity)), l0 = V(vol("fx light 0", kLight)), l1 = V(vol("fx light 1", kLight));
    std::vector<uint8_t> cells(kCells * kCells * 256); for (uint32_t i = 0; i < kCells * kCells; i++) { vec4 v(float(i / kCells), float(i % kCells) / float(kCells - 1), float(i % kCells), float(i / kCells)); memcpy(&cells[i * 256], &v, 16); }
    Buffer cb = gpu.buffer("fx cells", cells.data(), cells.size(), BufferUsage::Uniform); auto l = [](const ComputePipeline& p) { return p.GetBindGroupLayout(0); };
    ComputePassDescriptor pd; pd.label = "fx bake"; auto p = e.BeginComputePass(&pd);
    BindGroup gb = makeGroup("fx light", l(b), {{2, den}, {3, lin}, {4, l0}, {5, l1}});
    for (uint32_t i = 0; i < kCells * kCells; i++) {
      p.SetPipeline(a); p.SetBindGroup(0, makeGroup("fx density", l(a), {{0, cb, 16, i * 256}, {1, den}})); p.DispatchWorkgroups(kDensity / 4, kDensity / 4, kDensity / 4);
      p.SetPipeline(b); p.SetBindGroup(0, gb); p.DispatchWorkgroups(kLight / 4, kLight / 4, kLight / 4);
      p.SetPipeline(c); p.SetBindGroup(0, makeGroup("fx march", l(c), {{0, cb, 16, i * 256}, {2, den}, {3, lin}, {6, l0}, {7, l1}, {8, vA}, {9, vB}})); p.DispatchWorkgroups(kCellPx / 8, kCellPx / 8);
    }
    p.End();
  }
  void compute(const CommandEncoder& e, const FrameContext& c) {
    if (!made) make(c); if (!baked) bake(e);
    TextureView scene = sceneColor(c); warpOk = scene && view.warp > 0;
    if (!group || seen != scene.Get()) {
      if (!vBlack) vBlack = kb::view(gpu.texture("fx no scene", 1, 1, TextureFormat::RGBA8Unorm, TextureUsage::TextureBinding));
      seen = scene.Get(); group = makeGroup("fx", layout, {{0, bursts}, {1, trail}, {2, uniform}, {3, vA}, {4, vB}, {5, scene ? scene : vBlack}});
    }
    // Far to near inside a pipeline; pipelines follow the order of enum Pipe.
    bool small = c.height <= 760; auto depth = [&](const Burst& b) { vec3 p = int(b.kind) == Crescent || int(b.kind) == Trail ? vec3(0) : b.pos; return glm::length(p - c.eye); };
    std::vector<std::pair<uint64_t, uint32_t>> order; order.reserve(live.size());
    for (uint32_t i = 0; i < live.size(); i++) { int p = pipeOf(int(live[i].kind)); if (p == PWarp && !warpOk) continue; order.push_back({uint64_t(p) << 32 | uint32_t(std::max(0.f, 1000 - depth(live[i])) * 4096), i}); }
    std::stable_sort(order.begin(), order.end(), [](auto& a, auto& b) { return a.first < b.first; });
    if (order.size() > kMaxBursts) order.resize(kMaxBursts);
    std::vector<Burst> out; out.reserve(order.size()); runs.clear(); submitted = calls = 0;
    std::vector<Run> mirror;
    for (auto& o : order) {
      Burst b = live[o.second]; int k = int(b.kind), p = pipeOf(k); uint32_t n = uint32_t(b.count);
      if (small && (p == PSpark || p == PPuff || k == Flake) && n > 3) n = std::max(3u, n * 5 / 9);
      uint32_t first = uint32_t(out.size()) << 12; runs.push_back({p, vertices(k), n, first}); submitted += int(n);
      if (p == PSpark && !small && view.gloss > .02f && n > 5) mirror.push_back({PMirror, 4, n, first});
      out.push_back(b);
    }
    runs.insert(runs.end(), mirror.begin(), mirror.end()); std::stable_sort(runs.begin(), runs.end(), [](auto& a, auto& b) { return a.pipe < b.pipe; });
    FxU u{view.time, view.shutter, view.gloss, view.warp, vec4(small, 0, 0, 0)};
    if (!out.empty()) { gpu.write(bursts, 0, out.data(), out.size() * sizeof(Burst)); gpu.write(trail, 0, points, sizeof points); } gpu.write(uniform, 0, &u, sizeof u);
    // Pipelines compile in the background from the first frame on. If one is
    // needed earlier (a deterministic capture), it is built on the spot.
    for (auto& r : runs) if (!pipe[r.pipe]) build(r.pipe, c, true);
  }
  void draw(const RenderPassEncoder& p, const FrameContext& c) {
    if (runs.empty() || !group) return;
    p.SetBindGroup(0, c.scene, 1, &c.sceneOffset); p.SetBindGroup(1, group); p.SetBindGroup(2, c.light); int cur = -1;
    for (auto& r : runs) { if (r.pipe != cur) { p.SetPipeline(pipe[r.pipe]); cur = r.pipe; } gpu.draw(p, 0, r.vertices, r.count, r.first); calls++; }
  }
};
Painter::Painter() : d(std::make_unique<Impl>()) {}
Painter::~Painter() = default;
void Painter::set(const std::vector<Burst>& live, const vec4 (&trail)[kTrails][kTrailPoints], const View& v) { d->live = live; memcpy(d->points, trail, sizeof d->points); d->view = v; }
void Painter::compute(const CommandEncoder& e, const FrameContext& c) { d->compute(e, c); }
void Painter::draw(const RenderPassEncoder& p, const FrameContext& c) { d->draw(p, c); }
int Painter::particles() const { return d->submitted; }
int Painter::draws() const { return d->calls; }
}  // namespace kb::fx
