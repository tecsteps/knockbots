// Weather of an arena: drizzle, splashes on the slab, vapour over vents. First written for
// Neon Heights by its arena builder; amounts and places now come from the arena file.
// Everything follows from the clock in the vertex shader: no compute, 3 draws.
// The renderer has one hook slot, so this hook wraps the effects module and passes every call on.
#include "life/weather.h"
#include "gen/shaders.h"
#include "life/life.h"
#include "life/litter.h"
#include <algorithm>
namespace kb {
namespace {
using namespace wgpu;
struct VentU { vec4 at, look; };             // place + size; height, seconds per puff, opacity, phase
struct Weather : RenderHook {
  RenderHook* inner; LitterDraw litter; RenderPipeline pipe[3]; bool made = false; BindGroup group; Buffer vents;
  explicit Weather(RenderHook* h) : inner(h) {}
  void make(const FrameContext& c) {
    made = true;
    ShaderModule m = gpu.shader("weather", wgsl::weather);
    auto own = makeLayout("weather", {{0, Bind::Uniform, kVS}}); vents = gpu.buffer("vents", 8 * sizeof(VentU), BufferUsage::Uniform);
    const char* vs[3] = {"vsRing", "vsVapour", "vsRain"}; const char* fs[3] = {"fsRing", "fsVapour", "fsRain"};
    for (int i = 0; i < 3; i++) {
      RenderPipelineDescriptor d; d.layout = makePipelineLayout({c.sceneLayout, own, c.lightLayout}); d.vertex.module = m; d.vertex.entryPoint = vs[i]; d.primitive.topology = PrimitiveTopology::TriangleStrip;
      BlendState b; b.color = {BlendOperation::Add, BlendFactor::One, BlendFactor::OneMinusSrcAlpha}; b.alpha = {BlendOperation::Add, BlendFactor::Zero, BlendFactor::One};
      ColorTargetState t; t.format = c.hdr; t.blend = &b; FragmentState f; f.module = m; f.entryPoint = fs[i]; f.targetCount = 1; f.targets = &t; d.fragment = &f;
      DepthStencilState z; z.format = c.depth; z.depthWriteEnabled = OptionalBool::False; z.depthCompare = CompareFunction::GreaterEqual; d.depthStencil = &z;
      gpu.device.CreateRenderPipelineAsync(&d, CallbackMode::AllowSpontaneous, [this, i](CreatePipelineAsyncStatus, RenderPipeline p, StringView) { pipe[i] = p; });
    }
    group = makeGroup("weather", own, {{0, vents}});
  }
  void compute(const CommandEncoder& e, const FrameContext& c) override { if (inner) inner->compute(e, c); }
  void transparent(const RenderPassEncoder& p, const FrameContext& c) override {
    const LifeFrame* l = c.in->life;
    if (l && (l->rain > 0 || (l->vents && !l->vents->empty()))) {
      if (!made) make(c);
      VentU u[8]{}; uint32_t n = l->vents ? std::min<uint32_t>(8, uint32_t(l->vents->size())) : 0u, puffs = 0; for (uint32_t i = 0; i < n; i++) { auto& v = (*l->vents)[i]; u[i] = {vec4(v.pos[0], v.pos[1], v.pos[2], v.size), vec4(v.height, v.rate, v.opacity, v.phase)}; }
      if (n) { gpu.write(vents, 0, u, sizeof u); puffs = 20 * n; }
      const uint32_t count[3] = {uint32_t(620 * l->rain), puffs, uint32_t(2600 * l->rain)};
      p.SetBindGroup(0, c.scene, 1, &c.sceneOffset); p.SetBindGroup(1, group); p.SetBindGroup(2, c.light);
      for (int i = 0; i < 3; i++) if (pipe[i] && count[i]) { p.SetPipeline(pipe[i]); p.Draw(4, count[i]); }
    }
    if (l && l->leaves) litter.draw(p, c, *l->leaves, l->motes);
    if (inner) inner->transparent(p, c);
  }
};
}  // namespace
std::unique_ptr<RenderHook> makeWeather(RenderHook* inner) { return std::make_unique<Weather>(inner); }
}  // namespace kb
