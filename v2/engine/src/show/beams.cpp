// Draws what the light show leaves in the haze: one storage buffer, four pipelines, additive.
#include "gen/shaders.h"
#include "show/show.h"
#include <algorithm>
namespace kb {
namespace {
using namespace wgpu;
constexpr size_t kMost = 640;
struct Beams : RenderHook {
  RenderHook* inner; RenderPipeline pipe[4]; bool made = false; BindGroup group; Buffer buf;
  explicit Beams(RenderHook* h) : inner(h) {}
  void make(const FrameContext& c) {
    made = true; ShaderModule m = gpu.shaderFrom("beams", wgsl::beams); auto own = makeLayout("beams", {{0, Bind::StorageRead, kVS | kFS}}); buf = gpu.buffer("beams", kMost * sizeof(BeamU), BufferUsage::Storage); group = makeGroup("beams", own, {{0, buf}});
    const char* vs[4] = {"vsBeam", "vsLine", "vsSheet", "vsGlow"}; const char* fs[4] = {"fsBeam", "fsLine", "fsSheet", "fsGlow"};
    for (int i = 0; i < 4; i++) {
      RenderPipelineDescriptor d; d.layout = makePipelineLayout({c.sceneLayout, own, c.lightLayout}); d.vertex.module = m; d.vertex.entryPoint = vs[i]; if (gpu.numbered) { d.vertex.bufferCount = 1; d.vertex.buffers = &gpu.numbers(); } d.primitive.topology = i == 2 ? PrimitiveTopology::TriangleList : PrimitiveTopology::TriangleStrip; d.primitive.cullMode = i == 0 ? CullMode::Back : CullMode::None;
      BlendState b; b.color = {BlendOperation::Add, BlendFactor::One, BlendFactor::One}; b.alpha = {BlendOperation::Add, BlendFactor::Zero, BlendFactor::One};
      ColorTargetState t; t.format = c.hdr; t.blend = &b; FragmentState f; f.module = m; f.entryPoint = fs[i]; f.targetCount = 1; f.targets = &t; d.fragment = &f;
      DepthStencilState z; z.format = c.depth; z.depthWriteEnabled = OptionalBool::False; z.depthCompare = CompareFunction::Always; d.depthStencil = &z;      // the shaders compare depth themselves
      gpu.device.CreateRenderPipelineAsync(&d, CallbackMode::AllowSpontaneous, [this, i](CreatePipelineAsyncStatus s, RenderPipeline p, StringView m2) { if (s == CreatePipelineAsyncStatus::Success) pipe[i] = p; else { gpu.errors++; printf("beams: %.*s\n", int(m2.length), m2.data); } });
    }
  }
  void compute(const CommandEncoder& e, const FrameContext& c) override { if (inner) inner->compute(e, c); }
  void transparent(const RenderPassEncoder& p, const FrameContext& c) override {
    if (inner) inner->transparent(p, c);
    const ShowFrame* s = c.in->show; if (!s) return; if (!made) make(c);
    const std::vector<BeamU>* v[4] = {&s->beams, &s->lines, &s->sheets, &s->glows}; std::vector<BeamU> all; uint32_t first[4], n[4];
    for (int i = 0; i < 4; i++) { first[i] = uint32_t(all.size()); n[i] = uint32_t(std::min(v[i]->size(), kMost - all.size())); all.insert(all.end(), v[i]->begin(), v[i]->begin() + n[i]); }
    gpu.write(buf, 0, all.data(), all.size() * sizeof(BeamU)); p.SetBindGroup(0, c.scene, 1, &c.sceneOffset); p.SetBindGroup(1, group); p.SetBindGroup(2, c.light); const uint32_t verts[4] = {14, 4, 36, 4};
    for (int i = 0; i < 4; i++) if (pipe[i] && n[i]) { p.SetPipeline(pipe[i]); gpu.draw(p, 0, verts[i], n[i], first[i]); }
  }
};
}  // namespace
std::unique_ptr<RenderHook> makeBeams(RenderHook* inner) { return std::make_unique<Beams>(inner); }
}  // namespace kb
