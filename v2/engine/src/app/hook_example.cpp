// Smallest complete RenderHook, and the template for src/fx: a compute pass
// moves particles, the transparent pass draws them lit by the probes, soft
// against the scene depth. Enabled by ?hook=1; test/run.mjs draws it.
#include "app/hook_example.h"
#include "gen/shaders.h"
namespace kb {
namespace {
using namespace wgpu;
constexpr uint32_t kCount = 512;
struct Example : RenderHook {
  Buffer particles; BindGroup write, read; ComputePipeline sim; RenderPipeline draw; bool made = false;
  void make(const FrameContext& c) {
    made = true;
    particles = gpu.buffer("example particles", kCount * 32, BufferUsage::Storage);
    auto lw = makeLayout("example sim", {{0, Bind::StorageRW, ShaderStage::Compute}}), lr = makeLayout("example draw", {{0, Bind::StorageRead, ShaderStage::Vertex}});
    write = makeGroup("example sim", lw, {{0, particles}}); read = makeGroup("example draw", lr, {{0, particles}});
    ShaderModule m = gpu.shader("example", wgsl::hook_example);
    // Group 0 is always the scene, group 2 the light, group 1 is yours.
    ComputePipelineDescriptor cd; cd.layout = makePipelineLayout({c.sceneLayout, lw}); cd.compute.module = m; cd.compute.entryPoint = "cs";
    gpu.device.CreateComputePipelineAsync(&cd, CallbackMode::AllowSpontaneous, [this](CreatePipelineAsyncStatus, ComputePipeline p, StringView) { sim = p; });
    RenderPipelineDescriptor d; d.layout = makePipelineLayout({c.sceneLayout, lr, c.lightLayout}); d.vertex.module = m; d.vertex.entryPoint = "vs"; d.primitive.topology = PrimitiveTopology::TriangleStrip;
    BlendState b; b.color = {BlendOperation::Add, BlendFactor::One, BlendFactor::OneMinusSrcAlpha}; b.alpha = {BlendOperation::Add, BlendFactor::Zero, BlendFactor::One};   // premultiplied
    ColorTargetState t; t.format = c.hdr; t.blend = &b; FragmentState f; f.module = m; f.entryPoint = "fs"; f.targetCount = 1; f.targets = &t; d.fragment = &f;
    DepthStencilState z; z.format = c.depth; z.depthWriteEnabled = OptionalBool::False; z.depthCompare = CompareFunction::GreaterEqual; d.depthStencil = &z;   // reverse Z
    gpu.device.CreateRenderPipelineAsync(&d, CallbackMode::AllowSpontaneous, [this](CreatePipelineAsyncStatus, RenderPipeline p, StringView) { draw = p; });
  }
  void compute(const CommandEncoder& e, const FrameContext& c) override {
    if (!made) make(c); if (!sim) return;
    ComputePassDescriptor d; d.label = "example sim"; d.timestampWrites = gpuTimer.scope("fx compute");
    auto p = e.BeginComputePass(&d); p.SetPipeline(sim); p.SetBindGroup(0, c.scene, 1, &c.sceneOffset); p.SetBindGroup(1, write); p.DispatchWorkgroups(kCount / 64); p.End();
  }
  void transparent(const RenderPassEncoder& p, const FrameContext& c) override {
    if (!draw) return;
    p.SetPipeline(draw); p.SetBindGroup(0, c.scene, 1, &c.sceneOffset); p.SetBindGroup(1, read); p.SetBindGroup(2, c.light); p.Draw(4, kCount);
  }
};
}  // namespace
std::unique_ptr<RenderHook> makeHookExample() { return std::make_unique<Example>(); }
}  // namespace kb
