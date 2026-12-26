#include "render/renderer.h"
#include "gen/shaders.h"
#include "life/life.h"
#include "render/ltc.h"
#include "render/tonemap.h"
#include "show/show.h"
#include <emscripten/html5.h>
#include <algorithm>
#include <cstring>
#include <unordered_map>

namespace kb {
using namespace wgpu;
using fmt::MaterialFlags;

namespace {
// ----------------------------------------------------- mirrors of WGSL structs
struct ViewU { mat4 viewProj, prevViewProj, invViewProj, view; vec4 eye, size, proj, misc, life, air; };
struct DrawU { vec3 qmin; uint32_t bones; vec3 qscale; uint32_t flags; vec2 uvMin, uvScale; int32_t lightmap, fighter; float mirror, wear; uint32_t chan = 0, tint = 0, _a = 0, _b = 0; };
struct FighterU { struct { vec4 at, dir; } dents[8]; vec4 count, tint, flash, body[16], hit, hitTone, eye, soles[4], stamps[4], own, key, tone, lens, gaze, soot[5]; };
struct RectU { vec3 pos; float w; vec3 right; float h; vec3 up; float soft; vec3 color; float shadow; };
struct ReflU { vec3 pos; float blend; vec3 bmin; float a; vec3 bmax; float luma; };
struct PointU { vec3 pos; float radius; vec3 color; float p; };
constexpr int kMaxLoose = 24;
struct FrameU {
  RectU key, rim; ReflU refl[4]; PointU points[16]; mat4 shadow[3]; vec4 shadowInfo[3];
  vec3 probeMin; float reflCount; vec3 probeInv; float pointCount; vec3 probeDim; float exposure;
  vec3 fogColor; float fogDensity; float fogHeight, fogFalloff, floorY, mirrorOn; vec3 ambient; float screenMask; vec4 flags; vec4 life; vec4 loss[8]; vec4 dim[4]; vec4 dimGain; mat4 sign[2]; vec4 signInfo[2], signPos[2], signShare[4]; vec4 street; vec4 fogSun, floorMap, sunInfo;
  struct { vec3 pos; float reach; vec3 dir; float cosOut; vec3 color; float cosIn, haze, back, spill, own; } lamps[2]; PointU burst, glow[4]; vec4 lampInfo; vec4 show[41]; mat4 looseShadow; vec4 looseInfo, looseCount, loose[kMaxLoose];
};
struct MaterialU { vec4 base; vec3 emissive; float rough; float metal, normalScale, occlusion, cutoff; float coat, coatRough, aniso, anisoAngle; float detailScale, detailStrength, wet, detailLayer; vec4 light; };
struct PostU { vec4 size, out, p, q; };
static_assert(sizeof(ViewU) == 352 && sizeof(DrawU) == 80 && sizeof(RectU) == 64 && sizeof(MaterialU) == 96);

constexpr int kViews = 8, kViewStride = 512, kMaxBones = 4096, kMaxDraws = 4096, kMaxGains = 4096, kBloomMips = 6;
enum { VMain, VShadow0, VShadow1, VShadowRim, VMirror, VSign0, VSign1, VLoose };
enum Pass { PShadow, PPre, PMain, PMirror, PBlend };
enum Key : uint32_t { KMask = 8, KDouble = 16, KFlip = 32, KFighter = 64, KCoat = 128, KAniso = 256, KPlanar = 512, KUnlit = 1024, KShaft = 2048, KWindows = 4096, KDrift = 8192, KLamps = 16384, KLed = 32768, KLeaf = 1 << 17, KLake = 1 << 18, KSky = 1 << 19, KLoose = 1 << 20 };

struct Item { uint32_t key; const Material* mat; const Model* model; uint32_t first, count, draw; float depth; uint32_t n = 1; bool operator<(const Item& o) const { return key != o.key ? key < o.key : mat != o.mat ? mat < o.mat : draw < o.draw; } };
}  // namespace

void Quality::drop(uint32_t f) {
  bool* v[] = {&mask, &coat, &mirror, &bloom, &motionBlur, &rimShadow, &detail};
  for (uint32_t i = 0; i < 7; i++) if (f >> i & 1) *v[i] = false;
}
Quality Quality::of(Tier t) {
  Quality q; q.tier = t;
  switch (t) {
    case Tier::High: q.maxHeight = 2160; q.shadowSize = 4096; q.reflectionDiv = 1; break;
    case Tier::Medium: break;
    case Tier::Low: q.maxHeight = 900; q.shadowSize = 1024; q.motionBlur = false; q.rimShadow = q.signShadow = false; q.mirrorMsaa = 1; q.textureFull = 1024; q.lod = 0; break;
    case Tier::Phone: q.maxHeight = 720; q.shadowSize = 1024; q.mask = q.coat = q.mirror = q.motionBlur = q.rimShadow = q.signShadow = q.detail = false; q.textureFirst = q.textureFull = 512; q.lod = 1; q.shadowLod = 2; break;
  }
  return q;
}

struct Renderer::Impl {
  Quality q; Stats st; EnvPtr env; fmt::Grade grade; RenderHook* hook = nullptr;
  TextureFormat hdrFmt = TextureFormat::RGBA16Float, msFmt = TextureFormat::RGBA16Float;
  BindGroupLayout lScene, lMat, lLight, lPre, lPost;
  PipelineLayout plDepth, plMesh, plPre, plPost, plLight;
  ShaderModule mDepth, mMesh, mAo, mPost;
  std::unordered_map<uint32_t, RenderPipeline> pipes; std::unordered_map<std::string, RenderPipeline> named; int waiting = 0, asked = 0;
  Sampler sMat, sPoint, sLin, sRep, sCmp;
  Buffer bView, bBones, bPrev, bDraws, bFighters, bFrame, bGains;
  BindGroup gScene, gLight, gLightPre;
  Texture tShadow, tSign; TextureView vShadow, vShadowLayer[3], vSign, vSignLayer[3];
  Texture tLut; TextureView vLut; TexturePtr detail, white, normalFlat, wearFlat, black;
  Texture tGrade; TextureView vGrade; bool gradeDirty = true;
  Texture dummyDepth, dummyCube, dummyArr, dummySh; TextureView vDummyDepth, vDummyCube, vDummyArr, vDummySh;
  uint32_t envMask = ~0u; const Environment* envBound = nullptr;

  // Size-dependent
  uint32_t outW = 0, outH = 0, w = 0, h = 0; float scale = 1, forced = 0; bool sized = false, surfaceDirty = true;
  uint32_t cssW = 0, cssH = 0; float dpr = 1;
  struct RT { Texture t; TextureView v; };
  RT depth, nrm, vel, ms, msDepth, resolved, hdr, hdr2, ao, raw, mask, mirrorMs, mirrorDepth, tile, ldr, ldrOut, ghost, calm[2];
  Texture mirror, bloom; TextureView mirrorView; std::vector<TextureView> mirrorMip, bloomMip; int mirrorMips = 1;
  BindGroup gAo, gShadowRaw, gResolve, gHaze; RT haze; BindGroup gHot; bool heatMade = false, lampsMade = false, lampsOn = false; std::vector<Item> lampCast[2];   // robot lights
  struct PostPass { BindGroup g; Buffer b; PostU u; };
  PostPass pUnweight, pTile, pBlur, pTone, pEasu, pSharp, pKeep, pCalm, pEven, pSoft; std::vector<PostPass> pDown, pUp, pMirror;
  float msAvg = 16.7f; bool raised = false; int samples = 0, misses = 0, stable = 0, recovery = 3, late = 0; bool useless = false; int debugView = 0;

  std::vector<float> gains; std::vector<Rows> bones, prev; std::vector<DrawU> draws; std::vector<Item> opaque, blend, casters[3], strewn, mirrored; mat4 lastVP{1}, beforeVP{1}; bool hasLast = false;
  FrameU fu{}; ViewU views[kViews]{};

  // ------------------------------------------------------------- pipelines
  void compile(RenderPipelineDescriptor& d, std::function<void(RenderPipeline)> set) {
    waiting++; asked++;
    auto* f = new std::function<void(RenderPipeline)>(std::move(set));
    gpu.device.CreateRenderPipelineAsync(&d, CallbackMode::AllowSpontaneous, [this, f](CreatePipelineAsyncStatus s, RenderPipeline p, StringView m) {
      waiting--; if (s == CreatePipelineAsyncStatus::Success) (*f)(p); else { gpu.errors++; emscripten_console_error(("pipeline: " + std::string(std::string_view(m))).c_str()); } delete f;
    });
  }
  const RenderPipeline* mesh(Pass pass, uint32_t k) {
    uint32_t key = uint32_t(pass) | k; auto it = pipes.find(key); if (it != pipes.end()) return it->second ? &it->second : nullptr;
    pipes[key] = nullptr;
    bool shadow = pass == PShadow, pre = pass == PPre, mir = pass == PMirror, bl = pass == PBlend, masked = k & KMask;
    static const VertexAttribute a[] = {{.format = VertexFormat::Unorm16x4, .offset = 0, .shaderLocation = 0}, {.format = VertexFormat::Uint8x4, .offset = 8, .shaderLocation = 1}, {.format = VertexFormat::Unorm8x4, .offset = 12, .shaderLocation = 2}};
    static const VertexAttribute b[] = {{.format = VertexFormat::Snorm16x4, .offset = 0, .shaderLocation = 3}, {.format = VertexFormat::Unorm16x2, .offset = 8, .shaderLocation = 4}, {.format = VertexFormat::Uint32, .offset = 12, .shaderLocation = 5}};
    const VertexBufferLayout vb[] = {{.stepMode = VertexStepMode::Vertex, .arrayStride = 16, .attributeCount = 3, .attributes = a}, {.stepMode = VertexStepMode::Vertex, .arrayStride = 16, .attributeCount = 3, .attributes = b}, gpu.numbers()}, short_[] = {vb[0], vb[2]};
    RenderPipelineDescriptor d; bool posOnly = shadow && !masked;
    d.layout = shadow || pre ? plDepth : plMesh; d.vertex.module = shadow || pre ? mDepth : mMesh; d.vertex.bufferCount = (posOnly ? 1u : 2u) + gpu.numbered; d.vertex.buffers = posOnly ? short_ : vb;
    d.vertex.entryPoint = shadow ? (masked ? "vs_shadow_mask" : "vs_shadow") : pre ? "vs_pre" : "vs";
    d.primitive.topology = PrimitiveTopology::TriangleList; d.primitive.cullMode = (k & KDouble) ? CullMode::None : CullMode::Back;
    // A reflected palette and the mirror view each flip the winding.
    d.primitive.frontFace = (bool(k & KFlip) != mir) ? FrontFace::CW : FrontFace::CCW;
    DepthStencilState z; z.format = TextureFormat::Depth32Float; z.depthWriteEnabled = bl ? OptionalBool::False : OptionalBool::True; z.depthCompare = shadow ? CompareFunction::Less : CompareFunction::GreaterEqual;
    if (shadow) { z.depthBias = 1; z.depthBiasSlopeScale = 1.6f; z.depthBiasClamp = .002f; }
    d.depthStencil = &z; d.multisample.count = uint32_t(pass == PMain ? q.msaa : mir ? q.mirrorMsaa : 1);
    std::vector<ConstantEntry> c; auto on = [&](const char* n, double v) { c.push_back({.key = n, .value = v}); };
    FragmentState f; ColorTargetState t[2]; BlendState bs;
    if (!posOnly) {
      d.fragment = &f; f.module = d.vertex.module; f.targets = t;
      if (shadow) { f.entryPoint = "fs_shadow_mask"; f.targetCount = 0; }
      else if (pre) { f.entryPoint = masked ? "fs_pre_mask" : "fs_pre"; f.targetCount = 2; t[0].format = TextureFormat::RGB10A2Unorm; t[1].format = TextureFormat::RG16Float; }
      else {
        f.entryPoint = pass == PMain && masked && (k & KLeaf) && q.msaa == 4 ? "fs_cover" : "fs"; f.targetCount = 1; t[0].format = pass == PMain ? msFmt : hdrFmt;
        on("FIGHTER", !!(k & KFighter)); on("COAT", (k & KCoat) && !mir); on("ANISO", !!(k & KAniso)); on("MASKED", masked); on("PLANAR", !!(k & KPlanar)); on("UNLIT", !!(k & KUnlit)); on("SHAFT", !!(k & KShaft)); on("WINDOWS", !!(k & KWindows)); on("DRIFT", !!(k & KDrift)); on("LEAF", !!(k & KLeaf)); on("LAKE", !!(k & KLake)); on("SKY", !!(k & KSky));
        on("MIRROR", mir); on("WEIGHTED", pass == PMain); on("BLEND", bl); on("MASK_TEX", q.mask && !mir); on("DEBUG", q.debug); on("LED", !!(k & KLed)); on("LAMPS", !!(k & KLamps)); on("LOOSE", !!(k & KLoose));
        if (bl) { bs.color = {BlendOperation::Add, BlendFactor::One, BlendFactor::OneMinusSrcAlpha}; bs.alpha = {BlendOperation::Add, BlendFactor::Zero, BlendFactor::One}; t[0].blend = &bs; }
        f.constantCount = c.size(); f.constants = c.data();
      }
    }
    compile(d, [this, key](RenderPipeline p) { pipes[key] = p; });
    return nullptr;
  }
  void full(const char* name, const PipelineLayout& l, const ShaderModule& m, const char* fs, TextureFormat fmt, std::vector<ConstantEntry> c = {}, bool blendUp = false) {
    RenderPipelineDescriptor d; d.layout = l; d.vertex.module = m; d.vertex.entryPoint = "vs_full"; d.primitive.topology = PrimitiveTopology::TriangleList;
    FragmentState f; ColorTargetState t; BlendState b; b.color = {BlendOperation::Add, BlendFactor::SrcAlpha, BlendFactor::OneMinusSrcAlpha}; b.alpha = {BlendOperation::Add, BlendFactor::Zero, BlendFactor::One}; if (blendUp) t.blend = &b;
    t.format = fmt; f.module = m; f.entryPoint = fs; f.targetCount = 1; f.targets = &t; f.constantCount = c.size(); f.constants = c.data(); d.fragment = &f;
    DepthStencilState z;
    if (!strncmp(name, "unweight", 8)) { z.format = TextureFormat::Depth32Float; z.depthWriteEnabled = OptionalBool::False; z.depthCompare = CompareFunction::Always; d.depthStencil = &z; }
    std::string n = name; named[n] = nullptr; compile(d, [this, n](RenderPipeline p) { named[n] = p; });
  }

  void init() {
    lScene = makeLayout("scene", {{0, Bind::UniformDynamic, kVS | kFS | kCS, sizeof(ViewU)}, {1, Bind::StorageRead, kVS}, {2, Bind::StorageRead, kVS}, {3, Bind::StorageRead, kVS}, {4, Bind::Uniform, kVS | kFS}, {5, Bind::StorageRead, kVS}});
    lMat = makeLayout("material", {{0, Bind::Uniform, kFS}, {1, Bind::Tex, kFS}, {2, Bind::Tex, kFS}, {3, Bind::Tex, kFS}, {4, Bind::Tex, kFS}, {5, Bind::Sampler, kFS}, {6, Bind::Tex, kFS}});
    auto any = kFS | kCS;
    lLight = makeLayout("light", {{0, Bind::Uniform, any | kVS, sizeof(FrameU)}, {1, Bind::DepthArray, any | kVS}, {2, Bind::SamplerCmp, any | kVS}, {3, Bind::Tex, kFS}, {4, Bind::Tex3D, any | kVS}, {5, Bind::CubeArray, kFS | kVS}, {6, Bind::TexArray, kFS}, {7, Bind::TexArray, kFS},
                                  {8, Bind::Tex, kFS}, {9, Bind::TexArray, kFS}, {10, Bind::Tex, kFS}, {11, Bind::Sampler, any | kVS}, {12, Bind::Sampler, kFS}, {13, Bind::Depth, kFS}, {14, Bind::Tex, kFS}});
    lPre = makeLayout("prepass inputs", {{0, Bind::Depth, kFS}, {1, Bind::Tex, kFS}, {2, Bind::Tex, kFS}, {3, Bind::Tex, kFS}, {4, Bind::SamplerPoint, kFS}, {5, Bind::DepthArray, kFS}});
    lPost = makeLayout("post", {{0, Bind::Uniform, kFS}, {1, Bind::Tex, kFS}, {2, Bind::Tex, kFS}, {3, Bind::Tex3D, kFS}, {4, Bind::Sampler, kFS}, {5, Bind::Tex, kFS}});
    plDepth = makePipelineLayout({lScene, lMat}); plMesh = makePipelineLayout({lScene, lMat, lLight}); plPre = makePipelineLayout({lScene, lPre, lLight}); plPost = makePipelineLayout({lScene, lPost});
    mDepth = gpu.shaderFrom("depth", wgsl::depth); mMesh = gpu.shaderFrom("mesh", wgsl::mesh); mAo = gpu.shader("ao", wgsl::ao); mPost = gpu.shader("post", wgsl::post);
    if (q.tier <= Tier::Low && gpu.rg11) msFmt = TextureFormat::RG11B10Ufloat;

    { SamplerDescriptor q; sPoint = gpu.device.CreateSampler(&q); }
    SamplerDescriptor s; s.magFilter = s.minFilter = FilterMode::Linear; s.mipmapFilter = MipmapFilterMode::Linear; sLin = gpu.device.CreateSampler(&s);
    s.addressModeU = s.addressModeV = AddressMode::Repeat; s.maxAnisotropy = q.tier == Tier::Phone ? 2 : q.tier == Tier::Low ? 8 : 16; sRep = gpu.device.CreateSampler(&s); sMat = sRep;
    SamplerDescriptor c; c.magFilter = c.minFilter = FilterMode::Linear; c.compare = CompareFunction::LessEqual; sCmp = gpu.device.CreateSampler(&c);
    using U = BufferUsage;
    bView = gpu.buffer("views", kViews * kViewStride, U::Uniform); bBones = gpu.buffer("bones", kMaxBones * sizeof(Rows), U::Storage); bPrev = gpu.buffer("bones prev", kMaxBones * sizeof(Rows), U::Storage);
    bDraws = gpu.buffer("draws", kMaxDraws * sizeof(DrawU), U::Storage); bFighters = gpu.buffer("fighters", 2 * sizeof(FighterU), U::Uniform); bFrame = gpu.buffer("frame", sizeof(FrameU), U::Uniform); bGains = gpu.buffer("gains", kMaxGains * 4, U::Storage);
    gScene = makeGroup("scene", lScene, {{0, bView, sizeof(ViewU)}, {1, bBones}, {2, bPrev}, {3, bDraws}, {4, bFighters}, {5, bGains}});

    auto TB = TextureUsage::TextureBinding, CD = TextureUsage::CopyDst, RA = TextureUsage::RenderAttachment;
    tShadow = gpu.texture("shadow", uint32_t(q.shadowSize), uint32_t(q.shadowSize), TextureFormat::Depth32Float, TB | RA, 1, 1, 3); vShadow = view(tShadow, TextureViewDimension::e2DArray);
    for (uint32_t i = 0; i < 3; i++) vShadowLayer[i] = view(tShadow, TextureViewDimension::e2D, 0, 1, i, 1);
    { uint32_t n = !q.mask ? 1u : q.signShadow ? 1024u : 512u; tSign = gpu.texture("shadow of the signs", n, n, TextureFormat::Depth32Float, TB | RA, 1, 1, 3); vSign = view(tSign, TextureViewDimension::e2DArray); for (uint32_t i = 0; i < 3; i++) vSignLayer[i] = view(tSign, TextureViewDimension::e2D, 0, 1, i, 1); }
    tLut = gpu.texture("ltc", 64, 64, TextureFormat::RGBA16Float, TB | CD, 1, 1, 2); for (uint32_t i = 0; i < 2; i++) gpu.writeTexture(tLut, i ? kLtc2 : kLtc1, 64 * 64 * 8, 64 * 8, 64, {64, 64, 1}, 0, i);
    vLut = view(tLut, TextureViewDimension::e2DArray);
    tGrade = gpu.texture("grade", kLutSize, kLutSize, TextureFormat::RGBA16Float, TB | CD, 1, 1, kLutSize, TextureDimension::e3D); vGrade = view(tGrade);
    white = assets::solid(255, 255, 255, 255); normalFlat = assets::solid(128, 128, 128, 128); wearFlat = assets::solid(0, 255, 255, 255); black = assets::solid(0, 0, 0, 0);
    detail = assets::texture("/assets/detail.ktx2", fmt::Data, TextureViewDimension::e2DArray);
    dummyDepth = gpu.texture("no depth", 1, 1, TextureFormat::Depth32Float, TB | RA); vDummyDepth = view(dummyDepth);
    dummyCube = gpu.texture("no cube", 1, 1, TextureFormat::RGBA8Unorm, TB | CD, 1, 1, 6); vDummyCube = view(dummyCube, TextureViewDimension::CubeArray);
    dummyArr = gpu.texture("no array", 1, 1, TextureFormat::RGBA8Unorm, TB | CD); vDummyArr = view(dummyArr, TextureViewDimension::e2DArray);
    uint8_t mid[4] = {128, 128, 128, 128}; gpu.writeTexture(dummyArr, mid, 4, 4, 1, {1, 1, 1}); for (uint32_t i = 0; i < 6; i++) gpu.writeTexture(dummyCube, mid, 4, 4, 1, {1, 1, 1}, 0, i);
    dummySh = gpu.texture("no probes", 1, 1, TextureFormat::RGBA16Float, TB | CD, 1, 1, 3, TextureDimension::e3D); vDummySh = view(dummySh);

    if (q.mask) {
      bool hi = q.tier == Tier::High, lo = q.tier == Tier::Low;
      full("ao", plPre, mAo, "fs_ao", TextureFormat::R8Unorm, {{.key = "STEPS", .value = hi ? 6. : lo ? 3. : 4.}});
      full("shadow", plPre, mAo, "fs_shadow", TextureFormat::RGBA8Unorm, {{.key = "SIGNS", .value = q.signShadow ? 1. : 0.}, {.key = "BLOCKERS", .value = hi ? 12. : 8.}, {.key = "TAPS", .value = hi ? 16. : lo ? 6. : 10.}});
      full("resolve", plPre, mAo, "fs_resolve", TextureFormat::RGBA8Unorm);
    }
    full("unweight", plPost, mPost, "fs_unweight", hdrFmt);
    full("down", plPost, mPost, "fs_down", hdrFmt); if (q.bloom) { full("up", plPost, mPost, "fs_up", hdrFmt, {}, true); }
    if (q.mirror) full("mirrorDown", plPost, mPost, "fs_mirror", hdrFmt);
    if (q.motionBlur) { full("tile", plPost, mPost, "fs_tile", TextureFormat::RG16Float); full("blur", plPost, mPost, "fs_blur", hdrFmt); }
    full("tone", plPost, mPost, "fs_tone", TextureFormat::RGBA8Unorm); full("easu", plPost, mPost, "fs_easu", TextureFormat::RGBA8Unorm); full("sharpen", plPost, mPost, "fs_sharpen", gpu.canvasFormat); full("calm", plPost, mPost, "fs_calm", TextureFormat::RGBA16Float); full("even", plPost, mPost, "fs_even", TextureFormat::RGBA16Float);
  }

  // Hot air: takes the place of the plain un-weighting in arenas with fires, so it costs no pass.
  void makeHeat() { heatMade = true; full("unweight hot", plPre, gpu.shader("haze", wgsl::haze), "fs_hot", hdrFmt); }
  // Pipelines of the robot lights, made when an arena asks for them.
  void makeLamps() {
    lampsMade = true; auto taps = [&](double hi, double mid, double lo) { return q.tier == Tier::High ? hi : q.tier == Tier::Medium ? mid : lo; };
    if (q.mask) full("shadow lamps", plPre, mAo, "fs_shadow", TextureFormat::RGBA8Unorm, {{.key = "SIGNS", .value = 0.}, {.key = "LAMPS", .value = 1.}, {.key = "BLOCKERS", .value = taps(12, 8, 6)}, {.key = "TAPS", .value = taps(16, 10, 6)}});
    ShaderModule m = gpu.shader("haze", wgsl::haze); full("haze", plPre, m, "fs_haze", hdrFmt, {{.key = "STEPS", .value = q.tier == Tier::Phone ? 6. : taps(24, 16, 9)}});
    const char* n[3] = {"haze mix", "dust", "drip"}; const char* vs[3] = {"vs_full", "vs_dust", "vs_drip"};
    for (int i = 0; i < 3; i++) {
      RenderPipelineDescriptor d; d.layout = plPre; d.vertex.module = m; d.vertex.entryPoint = vs[i]; d.primitive.topology = i ? PrimitiveTopology::TriangleStrip : PrimitiveTopology::TriangleList;
      BlendState b; b.color = {BlendOperation::Add, BlendFactor::One, BlendFactor::One}; b.alpha = {BlendOperation::Add, BlendFactor::Zero, BlendFactor::One}; ColorTargetState t; t.format = hdrFmt; t.blend = &b;
      FragmentState f; f.module = m; f.entryPoint = i ? "fs_dot" : "fs_mix"; f.targetCount = 1; f.targets = &t; d.fragment = &f;
      DepthStencilState z; z.format = TextureFormat::Depth32Float; z.depthWriteEnabled = OptionalBool::False; z.depthCompare = i ? CompareFunction::GreaterEqual : CompareFunction::Always; d.depthStencil = &z;
      std::string name = n[i]; named[name] = nullptr; compile(d, [this, name](RenderPipeline p) { named[name] = p; });
    }
  }
  // The lamps of the fighters: uniforms, and their shadow views in the maps that key and rim use elsewhere.
  void setLamps(const FrameInput& in) {
    auto& L = in.lamps; fu.lampInfo = vec4(L.on, .026f * L.density, L.lift[0], L.lift[1]); if (!lampsMade) makeLamps();
    auto view = [&](int k, vec3 eye, vec3 dir, float t, float near, float far, float light) { mat4 v = glm::lookAtRH(eye, eye + dir, std::fabs(dir.y) > .98f ? vec3(1, 0, 0) : vec3(0, 1, 0)), p = glm::perspectiveRH_ZO(2 * std::atan(t), 1.f, near, far); Shot s{p * v, vec4(near, far, t, light), eye}; fu.shadow[k] = s.vp; fu.shadowInfo[k] = s.info; look(VShadow0 + k, s); };
    for (int k = 0; k < 2; k++) {
      auto& l = L.lamp[k]; fu.lamps[k] = {l.pos, l.reach, l.dir, l.cosOuter, l.color, l.cosInner, l.haze, l.back, l.spill, l.own};
      view(k, l.pos, l.dir, std::tan(std::acos(l.cosOuter)) * 1.04f, .10f, l.reach, .045f);
    }
    bool lit = L.burst.color.x + L.burst.color.z > .01f; fu.burst = {L.burst.pos, L.burst.radius, L.burst.color, L.burst.air};
    view(2, L.burst.pos, glm::normalize(vec3(0, -.02f, -1)), 2.4f, .12f, L.burst.radius, lit ? .10f : 0.f);
    for (int k = 0; k < 4; k++) fu.glow[k] = {L.glow[k].pos, L.glow[k].size, L.glow[k].color, glm::length(L.glow[k].color) > 0 ? L.glow[k].air : 0.f};
  }

  // ---------------------------------------------------------- render targets
  RT rt(const char* n, uint32_t W, uint32_t H, TextureFormat f, uint32_t samples = 1) {
    RT r; r.t = gpu.texture(n, W, H, f, samples > 1 ? TextureUsage::RenderAttachment : TextureUsage::RenderAttachment | TextureUsage::TextureBinding, 1, samples); r.v = view(r.t); return r;
  }
  PostPass post(const TextureView& a, uint32_t aw, uint32_t ah, uint32_t ow, uint32_t oh, const TextureView* b = nullptr, const TextureView* v = nullptr) {
    PostPass p; p.u = {vec4(aw, ah, 1.f / aw, 1.f / ah), vec4(ow, oh, 1.f / ow, 1.f / oh), vec4(0), vec4(0)}; p.b = gpu.buffer("post", sizeof(PostU), BufferUsage::Uniform);
    p.g = makeGroup("post", lPost, {{0, p.b}, {1, a}, {2, b ? *b : black->view}, {3, vGrade}, {4, sLin}, {5, v ? *v : black->view}}); return p;
  }
  float crisp() const { return w != outW || h != outH ? .45f : 1.f; }      // a picture that was scaled up: sharpening would turn its thin bright edges into beads
  void push(PostPass& p) { gpu.write(p.b, 0, &p.u, sizeof(PostU)); }
  void targets() {
    float s = forced > 0 ? forced : scale;
    float r = std::min(dpr, float(q.maxHeight) / float(std::max(1u, cssH))); uint32_t ow = std::max(16u, uint32_t(cssW * r + .5f)), oh = std::max(16u, uint32_t(cssH * r + .5f));
    if (ow != outW || oh != outH) surfaceDirty = true;
    outW = ow; outH = oh; w = std::max(16u, uint32_t(ow * s + .5f) & ~1u); h = std::max(16u, uint32_t(oh * s + .5f) & ~1u);
    if (s >= .999f) { w = ow; h = oh; }
    if (surfaceDirty) {
      emscripten_set_canvas_element_size("#view", int(ow), int(oh));
      SurfaceConfiguration c; c.device = gpu.device; c.format = gpu.canvasFormat; c.width = ow; c.height = oh; c.alphaMode = CompositeAlphaMode::Opaque; c.usage = TextureUsage::RenderAttachment; gpu.surface.Configure(&c); surfaceDirty = false;
    }
    depth = rt("depth", w, h, TextureFormat::Depth32Float); nrm = rt("normal", w, h, TextureFormat::RGB10A2Unorm); vel = rt("velocity", w, h, TextureFormat::RG16Float);
    ms = rt("msaa color", w, h, msFmt, uint32_t(q.msaa)); msDepth = rt("msaa depth", w, h, TextureFormat::Depth32Float, uint32_t(q.msaa)); resolved = rt("resolved", w, h, msFmt);
    hdr = rt("hdr", w, h, hdrFmt); ldr = rt("ldr", w, h, TextureFormat::RGBA8Unorm);
    if (q.mask) { ao = rt("ao", (w + 1) / 2, (h + 1) / 2, TextureFormat::R8Unorm); raw = rt("shadow raw", w, h, TextureFormat::RGBA8Unorm); mask = rt("mask", w, h, TextureFormat::RGBA8Unorm);
      auto& W = white->view; gAo = makeGroup("ao", lPre, {{0, depth.v}, {1, nrm.v}, {2, W}, {3, W}, {4, sPoint}, {5, vSign}}); gShadowRaw = gAo; gResolve = makeGroup("resolve", lPre, {{0, depth.v}, {1, nrm.v}, {2, ao.v}, {3, raw.v}, {4, sPoint}, {5, vSign}}); }
    haze = {}; gHaze = nullptr; gHot = nullptr;
    pUnweight = post(resolved.v, w, h, w, h); push(pUnweight);
    const TextureView* scene = &hdr.v;
    if (q.motionBlur) { hdr2 = rt("hdr blurred", w, h, hdrFmt); uint32_t tw = (w + 15) / 16, th = (h + 15) / 16; tile = rt("velocity tiles", tw, th, TextureFormat::RG16Float); pTile = post(vel.v, w, h, tw, th); push(pTile); pBlur = post(hdr.v, w, h, w, h, &tile.v, &vel.v); scene = &hdr2.v; }
    pDown.clear(); pUp.clear(); bloomMip.clear();
    if (q.bloom) {
      uint32_t bw = std::max(1u, w / 2), bh = std::max(1u, h / 2); int n = 1; while (n < kBloomMips && std::min(bw, bh) >> n >= 4) n++;
      bloom = gpu.texture("bloom", bw, bh, hdrFmt, TextureUsage::RenderAttachment | TextureUsage::TextureBinding, uint32_t(n)); for (int i = 0; i < n; i++) bloomMip.push_back(view(bloom, TextureViewDimension::e2D, uint32_t(i), 1));
      auto sz = [&](int i) { return std::pair(std::max(1u, bw >> i), std::max(1u, bh >> i)); };
      for (int i = 0; i < n; i++) { auto [ow2, oh2] = sz(i); PostPass p = i ? post(bloomMip[size_t(i - 1)], sz(i - 1).first, sz(i - 1).second, ow2, oh2) : post(*scene, w, h, ow2, oh2); p.u.q.x = i ? 0.f : 1.f; push(p); pDown.push_back(p); }
      for (int i = n - 2; i >= 0; i--) pUp.push_back(post(bloomMip[size_t(i + 1)], sz(i + 1).first, sz(i + 1).second, sz(i).first, sz(i).second));
    }
    pMirror.clear(); mirrorMip.clear();
    if (q.mirror) {
      uint32_t mw = std::max(8u, w / uint32_t(q.reflectionDiv) / (q.reflectionDiv == 1 ? 1u : 1u)), mh = std::max(8u, h / uint32_t(q.reflectionDiv)); mirrorMips = 7;
      mirror = gpu.texture("mirror", mw, mh, hdrFmt, TextureUsage::RenderAttachment | TextureUsage::TextureBinding, uint32_t(mirrorMips)); mirrorView = view(mirror); mirrorDepth = rt("mirror depth", mw, mh, TextureFormat::Depth32Float, uint32_t(q.mirrorMsaa)); if (q.mirrorMsaa > 1) mirrorMs = rt("mirror msaa", mw, mh, hdrFmt, uint32_t(q.mirrorMsaa));
      for (int i = 0; i < mirrorMips; i++) mirrorMip.push_back(view(mirror, TextureViewDimension::e2D, uint32_t(i), 1));
      for (int i = 1; i < mirrorMips; i++) { pMirror.push_back(post(mirrorMip[size_t(i - 1)], mw >> (i - 1), mh >> (i - 1), mw >> i, mh >> i)); push(pMirror.back()); }
    }
    ghost = rt("flash in the eye", showing ? (w + 1) / 2 : 1, showing ? (h + 1) / 2 : 1, hdrFmt); pKeep = post(*scene, w, h, (w + 1) / 2, (h + 1) / 2); push(pKeep);
    pTone = post(*scene, w, h, w, h, q.bloom ? &bloomMip[0] : &black->view, &ghost.v);
    if (w != outW || h != outH) { ldrOut = rt("ldr upscaled", outW, outH, TextureFormat::RGBA8Unorm); pEasu = post(ldr.v, w, h, outW, outH); push(pEasu); pSharp = post(ldrOut.v, outW, outH, outW, outH); }
    else pSharp = post(ldr.v, w, h, outW, outH);
    if (showing || limiting) { if (!calm[0].t || !calm[1].t) for (auto& c : calm) c = rt("soft lights", 64, 72, TextureFormat::RGBA16Float); const TextureView& a = w != outW || h != outH ? ldrOut.v : ldr.v; pCalm = post(a, outW, outH, 64, 72, &calm[1].v); pEven = post(a, outW, outH, 64, 72, &calm[0].v); pSoft = post(a, outW, outH, outW, outH, nullptr, &calm[1].v); }
    sized = true; envMask = ~0u; hasLast = false; gradeDirty = true;
  }
  void groups() {
    uint32_t m = (env && env->ready ? 1 : 0) | (env && env->reflections && env->reflections->ready ? 2 : 0) | (env && env->lightmaps && env->lightmaps->ready ? 4 : 0) | (env && env->keymask && env->keymask->ready ? 8 : 0) | (detail->ready ? 16 : 0) | (env && env->share && env->share->ready ? 32 | env->share->version << 20 : 0) | (env && env->keymask ? env->keymask->version << 8 : 0);
    if (m == envMask && envBound == env.get()) return;
    envMask = m; envBound = env.get();
    auto make = [&](const char* n, const TextureView& mask_, const TextureView& mir, const TextureView& dep) {
      return makeGroup(n, lLight, {{0, bFrame}, {1, vShadow}, {2, sCmp}, {3, mask_}, {4, m & 1 ? env->shView : vDummySh}, {5, m & 2 ? env->reflections->view : vDummyCube}, {6, vLut}, {7, m & 16 ? detail->view : vDummyArr}, {8, mir},
                                   {9, m & 4 ? env->lightmaps->view : vDummyArr}, {10, m & 8 ? env->keymask->view : white->view}, {11, sLin}, {12, sRep}, {13, dep}, {14, m & 32 ? env->share->view : black->view}});
    };
    gLight = make("light", q.mask ? mask.v : white->view, q.mirror ? mirrorView : black->view, depth.v);
    gLightPre = make("light, before the mask", white->view, black->view, vDummyDepth);
  }
  void bindMaterial(Material& m) {
    uint32_t r = 0; for (int i = 0; i < fmt::TexSlots; i++) if (m.tex[i] && m.tex[i]->ready) r |= 1u << i | std::min(m.tex[i]->version, 3u) << (8 + 2 * i);
    if (m.group && r == m.readyMask) return;
    m.readyMask = r;
    if (!m.uniform) {
      auto& d = m.data; MaterialU u{glm::make_vec4(d.baseColor), glm::make_vec3(d.emissive), d.roughness, d.metallic, d.normalScale, d.tex[fmt::Orm] >= 0 ? d.occlusion : 0, d.alphaCutoff, d.coat, d.coatRough, d.aniso, d.anisoAngle, d.detailScale, d.detailStrength, d.wetness, float(d.detailLayer), vec4(float(d.light), d.windows, 0, 0)};
      m.uniform = gpu.buffer(d.name, &u, sizeof u, BufferUsage::Uniform);
    }
    auto t = [&](int s, const TexturePtr& def) -> const TextureView& { return r >> s & 1 ? m.tex[s]->view : def->view; };
    m.group = makeGroup(m.data.name, lMat, {{0, m.uniform}, {1, t(fmt::Base, white)}, {2, t(fmt::Normal, normalFlat)}, {3, t(fmt::Orm, white)}, {4, t(fmt::Emissive, white)}, {5, sMat}, {6, t(fmt::Wear, wearFlat)}});
  }

  // ------------------------------------------------------------------ draws
  uint32_t keyOf(const Material& m, const DrawModel& d) const {
    uint32_t f = m.data.flags, k = lampsOn && !(f & fmt::Unlit) ? KLamps : 0;
    if (f & fmt::AlphaMask) k |= KMask; if (f & fmt::DoubleSided) k |= KDouble; if (d.mirrored) k |= KFlip; if (d.fighter >= 0) k |= KFighter; if (d.loose) k |= KLoose; if (f & fmt::Coat) k |= KCoat; if (f & fmt::Aniso) k |= KAniso;
    if (f & fmt::Planar) k |= KPlanar; if (f & fmt::Unlit) k |= KUnlit; if (f & fmt::Shaft) k |= KShaft; if (f & fmt::Windows) k |= KWindows; if (f & fmt::Drift) k |= KDrift; if (f & fmt::Leaf) k |= KLeaf; if (f & fmt::Lake) k |= KLake; if (f & fmt::Sky) k |= KSky; if (f & fmt::Led) k |= KLed; return k;
  }
  static bool visible(const vec4* pl, const float* lo, const float* hi) { for (int i = 0; i < 5; i++) { vec3 p(pl[i].x > 0 ? hi[0] : lo[0], pl[i].y > 0 ? hi[1] : lo[1], pl[i].z > 0 ? hi[2] : lo[2]); if (glm::dot(vec3(pl[i]), p) + pl[i].w < 0) return false; } return true; }
  static bool near(const vec4* pl, vec3 p, float r) { for (int i = 0; i < 5; i++) if (glm::dot(vec3(pl[i]), p) + pl[i].w < -r * glm::length(vec3(pl[i]))) return false; return true; }
  // Cars, people: every kind is one module of the arena model, drawn once per material with all visible instances.
  void things(Model& m, const LifeFrame& L, const vec4* planes) {
    for (size_t k = 0; k < L.kindModule.size(); k++) {
      if (!L.kindModule[k]) continue; std::vector<std::pair<uint32_t, uint32_t>> at; std::vector<uint32_t> tint; float r = L.kindRadius[k], nearest = 1e9f;
      for (auto& t : L.things) {
        if (t.kind != k || bones.size() >= kMaxBones || gains.size() + 4 > kMaxGains) continue; vec3 low = t.pos; low.y = 2 * fu.floorY - low.y; if (!near(planes, t.pos, r) && !(q.mirror && near(planes, low, r))) continue;
        at.push_back({uint32_t(bones.size()) * 3, uint32_t(gains.size())}); tint.push_back(t.tint); bones.push_back(t.now); prev.push_back(t.prev); gains.insert(gains.end(), t.lights, t.lights + 4); nearest = std::min(nearest, glm::distance(t.pos, vec3(views[VMain].eye)));
      }
      if (at.empty()) continue;
      for (auto& p : m.prims) {
        if (!(L.kindModule[k] >> p.module & 1) || draws.size() + at.size() > kMaxDraws) continue;
        Material& mat = m.materials[p.material]; bindMaterial(mat); DrawModel d; uint32_t key = keyOf(mat, d), id = uint32_t(draws.size()), fl = mat.data.flags; int l = std::min(q.lod, fmt::kLods - 1), ml = std::max(1, q.shadowLod);
        for (size_t i = 0; i < at.size(); i++) draws.push_back({glm::make_vec3(p.qmin), at[i].first, glm::make_vec3(p.qscale), 4, glm::make_vec2(p.uvMin), glm::make_vec2(p.uvScale), -1, -1, 1, 0, at[i].second, tint[i]});
        auto item = [&](int lod, uint32_t kk) { return Item{kk, &mat, &m, p.lod[lod].first, p.lod[lod].count, id, nearest, uint32_t(at.size())}; };
        if (fl & fmt::Blend) { blend.push_back(item(l, key)); continue; }
        opaque.push_back(item(l, key)); if (q.mirror && !(fl & fmt::NoMirror)) mirrored.push_back(item(ml, key & ~(KPlanar | KCoat)));
      }
    }
  }
  void collect(const DrawModel& d, const vec4* planes, bool cull, const LifeFrame* life = nullptr) {
    Model& m = const_cast<Model&>(*d.model); if (!m.ready || draws.size() + m.prims.size() > kMaxDraws) return;
    uint32_t base = 0;
    if (!d.palette.empty()) {
      if (bones.size() + d.palette.size() > kMaxBones) return;
      base = uint32_t(bones.size()); bones.insert(bones.end(), d.palette.begin(), d.palette.end()); auto pv = d.prevPalette.size() == d.palette.size() ? d.prevPalette : d.palette; prev.insert(prev.end(), pv.begin(), pv.end());
    }
    uint64_t alone = 0, moving = 0;                       // ambient life: palette of rigid nodes, node 0 stands still
    if (life && bones.size() + life->nodes.size() <= kMaxBones) { base = uint32_t(bones.size()); bones.insert(bones.end(), life->nodes.begin(), life->nodes.end()); prev.insert(prev.end(), life->prevNodes.begin(), life->prevNodes.end()); alone = life->kindMask; moving = m.modulesWith("move_"); }
    for (size_t i = 0; i < m.prims.size();) {
      auto& p = m.prims[i]; size_t j = i + 1; auto on = [&](const fmt::Prim& x) { return (d.modules & ~alone) >> x.module & 1; };
      bool seen = true, inMirror = q.mirror && d.inMirror;
      if (cull && !(moving >> p.module & 1)) {   // the mirror sees the scene upside down: test the reflected box
        float lo[3] = {p.bmin[0], 2 * fu.floorY - p.bmax[1], p.bmin[2]}, hi[3] = {p.bmax[0], 2 * fu.floorY - p.bmin[1], p.bmax[2]};
        seen = visible(planes, p.bmin, p.bmax); inMirror = inMirror && !(m.materials[p.material].data.flags & (fmt::Planar | fmt::Blend | fmt::NoMirror)) && visible(planes, lo, hi);
      }
      uint32_t lit = 0;                                    // scenery that a robot's lamp shines on casts its shadow, in view or not
      if (lampsOn && cull && q.tier >= Tier::Medium && !(m.materials[p.material].data.flags & (fmt::NoShadow | fmt::Unlit | fmt::Blend | fmt::Planar))) for (int k = 0; k < 2; k++) if (fu.lamps[k].color.x + fu.lamps[k].color.z > .01f) {
        mat4 T = glm::transpose(fu.shadow[k]); vec4 pk[5] = {T[3] + T[0], T[3] - T[0], T[3] + T[1], T[3] - T[1], T[3] - T[2]}; if (visible(pk, p.bmin, p.bmax)) lit |= 1u << k; }
      if (!on(p) || (!seen && !inMirror && !lit)) { i++; continue; }
      uint32_t count[fmt::kLods]; for (int l = 0; l < fmt::kLods; l++) count[l] = p.lod[l].count;
      if (m.head.skinned) while (j < m.prims.size() && m.prims[j].material == p.material && on(m.prims[j])) { for (int l = 0; l < fmt::kLods; l++) count[l] += m.prims[j].lod[l].count; j++; }
      i = j;
      Material& mat = m.materials[p.material]; bindMaterial(mat); uint32_t k = keyOf(mat, d), id = uint32_t(draws.size()), fl = mat.data.flags;
      draws.push_back({glm::make_vec3(p.qmin), base * 3, glm::make_vec3(p.qscale), uint32_t(!d.palette.empty() ? 1 : 0) | (p.lightmap >= 0 ? 2 : 0) | (life ? 4 : 0), glm::make_vec2(p.uvMin), glm::make_vec2(p.uvScale), p.lightmap, d.fighter, d.mirrored ? -1.f : 1.f, d.wear});
      int L = std::min(q.lod, fmt::kLods - 1), SL = q.shadowLod;
      auto item = [&](int l, uint32_t key) { return Item{key, &mat, &m, p.lod[l].first, count[l], id, 0}; };
      if ((fl & fmt::Blend) && d.fighter >= 0) mesh(PBlend, k ^ KFlip);          // his glass for the other side too: asked for only when he turned, it held the first turn of a fight
      if (fl & fmt::Blend) { if (!seen) continue; vec3 c = (glm::make_vec3(p.bmin) + glm::make_vec3(p.bmax)) * .5f; if (!d.palette.empty()) { const Rows& r = d.palette[0]; c = vec3(r.r[0].w, 1.2f, r.r[2].w); } Item it = item(L, k); it.depth = glm::length(c - vec3(views[VMain].eye)); blend.push_back(it); continue; }
      if (seen) opaque.push_back(item(L, k));
      for (uint32_t c = 0; c < 2; c++) if (lit >> c & 1) lampCast[c].push_back(item(std::max(1, SL), k & (KMask | KDouble | KFlip)));
      if (d.castShadow && !(fl & (fmt::NoShadow | fmt::Unlit)) && !d.palette.empty()) {
        uint32_t sk = k & (KMask | KDouble | KFlip); Item s = item(SL, sk);
        if (d.fighter != 1) casters[0].push_back(s); if (d.fighter != 0) casters[1].push_back(s); if (q.rimShadow || q.signShadow || (lampsOn && q.mask)) casters[2].push_back(s);
        if (d.fighter < -1) strewn.push_back(s);
      }
      if (inMirror) mirrored.push_back(item(std::max(1, SL), k & ~(KPlanar | KCoat)));
    }
  }
  void run(const RenderPassEncoder& e, std::vector<Item>& v, Pass pass, uint32_t only = ~0u, bool useMat = true) {
    const RenderPipeline* cur = nullptr; const Material* mat = nullptr; const Model* mod = nullptr; bool posOnly = false;
    for (auto& i : v) {
      uint32_t k = i.key & only; auto* p = mesh(pass, k); if (!p) continue;
      if (p != cur) { e.SetPipeline(*p); cur = p; bool po = pass == PShadow && !(k & KMask); if (po != posOnly) mod = nullptr; posOnly = po; }
      if (useMat && i.mat != mat) { e.SetBindGroup(1, i.mat->group); mat = i.mat; }
      if (i.model != mod) { e.SetVertexBuffer(0, i.model->vertexA); if (!posOnly) e.SetVertexBuffer(1, i.model->vertexB); e.SetIndexBuffer(i.model->indices, IndexFormat::Uint32); mod = i.model; }
      gpu.drawIndexed(e, posOnly ? 1 : 2, i.count, i.n, i.first, i.draw); st.draws++; st.triangles += int(i.count / 3 * i.n);
    }
  }

  struct Shot { mat4 vp; vec4 info; vec3 eye; };
  static Shot aim(vec3 from, vec3 lo, vec3 hi, float light) {
    vec3 c = (lo + hi) * .5f; float r = std::ceil(glm::length(hi - lo) * .5f * 10 + .5f) / 10, dist = std::max(r * 1.3f, glm::length(from - c)); vec3 f = glm::normalize(c - from), eye = c - f * dist;
    float near = dist - r, far = dist + r, t = r / std::sqrt(dist * dist - r * r); mat4 v = glm::lookAtRH(eye, c, std::fabs(f.y) > .98f ? vec3(1, 0, 0) : vec3(0, 1, 0)), p = glm::perspectiveRH_ZO(2 * std::atan(t), 1.f, near, far);
    return {p * v, vec4(near, far, t, light), eye};
  }
  void look(int slot, const Shot& s) { ViewU& u = views[slot]; u = {}; u.viewProj = s.vp; u.eye = vec4(s.eye, 1); }
  void shadowView(int slot, vec3 from, vec3 lo, vec3 hi, float light) { Shot s = aim(from, lo, hi, light); fu.shadow[slot] = s.vp; fu.shadowInfo[slot] = s.info; look(VShadow0 + slot, s); }

  static mat4 viewOf(const Camera& c) { vec3 f = glm::normalize(c.target - c.eye), up(std::sin(c.roll), std::cos(c.roll), 0); return glm::lookAtRH(c.eye, c.target, std::fabs(f.y) > .99f ? vec3(0, 0, -1) : up); }
  void past(const Camera& c) { if (!sized) return; lastVP = perspectiveRev(c.fovy, float(w) / float(h), c.near) * viewOf(c); hasLast = true; }
  void render(const FrameInput& in) {
    double t0 = emscripten_get_now(); const ShowFrame* show = in.show; if (bool(show) != showing) { showing = show; sized = false; } const float calmed = show ? show->calm : in.calm; if (calmed > 0 && !limiting) { limiting = true; sized = false; }
    if (!sized) targets();
    groups();
    st = Stats{}; st.width = int(w); st.height = int(h); st.scale = float(h) / float(outH);
    // ---- camera
    auto& c = in.camera; mat4 V = viewOf(c), P = perspectiveRev(c.fovy, float(w) / float(h), c.near), VP = P * V;
    ViewU& m = views[VMain]; if (!in.repeat || !hasLast) beforeVP = hasLast && !c.cut ? lastVP : VP; m = {VP, beforeVP, glm::inverse(VP), V, vec4(c.eye, in.time), vec4(w, h, 1.f / w, 1.f / h), vec4(P[0][0], P[1][1], c.near, 0), vec4(0, fu.floorY, float(q.tier), float(debugView)), vec4(in.time, in.time, 0, 1), vec4(0)};
    const LifeFrame* life = env && env->ready && env->life.size() ? in.life : nullptr; if (life) { m.life = vec4(life->time, life->prevTime, life->windowPeriod, life->windowLit); m.air = vec4(life->wind, life->skySpeed); }
    lastVP = VP; hasLast = true;
    mat4 T = glm::transpose(VP); vec4 pl[5] = {T[3] + T[0], T[3] - T[0], T[3] + T[1], T[3] - T[1], T[3] - T[2]};
    // ---- light
    bool e = env && env->ready; fmt::EnvHeader fallback{}; const auto& H = e ? env->head : fallback;
    auto rect = [](const fmt::RectLight& r) { return RectU{glm::make_vec3(r.pos), r.w, glm::make_vec3(r.right), r.h, glm::make_vec3(r.up), r.softness, glm::make_vec3(r.color), r.shadow}; };
    fu.key = rect(H.key); fu.rim = rect(H.rim); fu.reflCount = e && env->reflections && env->reflections->ready ? float(H.reflProbes) : 0;
    if (!e) { fu.key = {vec3(-3, 5, 4), 1, vec3(.8f, 0, .6f), 1, vec3(-.36f, .8f, .48f), 1, vec3(60), 1}; }
    for (uint32_t i = 0; i < H.reflProbes; i++) { auto& r = H.refl[i]; fu.refl[i] = {glm::make_vec3(r.pos), r.blend, glm::make_vec3(r.bmin), 0, glm::make_vec3(r.bmax), r.luma}; }
    int n = 0; auto add = [&](vec3 p, float r, vec3 col) { if (n < 16) fu.points[n++] = {p, r, col, 0}; };
    for (auto& l : in.lights) add(l.pos, l.radius, l.color); for (uint32_t i = 0; i < H.pointLights; i++) add(show && i < 2 ? show->lamp[i].pos : life && life->pointRides[i] ? life->pointPos[i] : glm::make_vec3(H.points[i].pos), H.points[i].radius, show && i < 2 ? show->lamp[i].color : glm::make_vec3(H.points[i].color) * (life ? life->pointGain[i] : 1.f));
    fu.pointCount = float(n); fu.probeMin = glm::make_vec3(H.probeMin); vec3 ext = glm::make_vec3(H.probeMax) - fu.probeMin; fu.probeInv = 1.f / glm::max(ext, vec3(.01f)); fu.probeDim = glm::max(vec3(float(H.dimX), float(H.dimY), float(H.dimZ)), vec3(1));
    fu.exposure = grade.exposure; fu.fogColor = glm::make_vec3(H.fogColor); fu.fogDensity = H.fogDensity; fu.fogHeight = H.fogHeight; fu.fogFalloff = std::max(H.fogFalloff, .01f); fu.floorY = H.floorY; fu.mirrorOn = q.mirror; fu.ambient = e ? vec3(0) : vec3(.12f);
    for (int i = 0; i < 41; i++) fu.show[i] = show ? show->u[i] : vec4(0); if (life) fu.rim.color *= life->rim; if (show) { fu.rim.color *= show->rim; fu.fogColor = show->fog; fu.key.pos += show->sway; }
    fu.screenMask = in.dim; fu.flags = vec4(q.coat, 1, q.detail, e ? H.lightmapScale : 1);
    fu.fogSun = life ? life->fogSun : vec4(0, 0, 0, 1); fu.floorMap = life ? life->floorMap : vec4(0); fu.sunInfo = vec4(life ? life->moving : -1.f, 0, 0, 0); if (life) fu.key.color *= life->sun;
    fu.life = vec4(0); fu.street = life ? life->street : vec4(0, 0, 0, -1e9f); fu.dimGain = vec4(1); for (auto& x : fu.loss) x = vec4(0); int cut = 0;
    if (life) for (int i = 0; i < life->losses; i++) { auto& x = life->loss[i]; if (std::fabs(x.gain - 1) < .012f) continue; if (life->shareScale > 0) for (int k = 0; k < 2; k++) if (x.slot[k] >= 0) { fu.loss[k * 4 + x.slot[k]] = vec4(x.color * life->shareScale, 0); fu.life.x = 1; } if (x.cosine < 1.5f && cut < 4) { fu.dimGain[cut] = x.gain; fu.dim[cut++] = vec4(x.dir, x.cosine); } }
    fu.life.y = float(cut); fu.life.z = life ? life->rain : 0;
    for (int i = 0; i < 2; i++) shadowView(i, fu.key.pos, in.fighters[i].boundsMin, in.fighters[i].boundsMax, .5f * std::sqrt(fu.key.w * fu.key.h) * 2 * std::max(.05f, fu.key.soft));
    shadowView(2, fu.rim.pos, glm::min(in.fighters[0].boundsMin, in.fighters[1].boundsMin), glm::max(in.fighters[0].boundsMax, in.fighters[1].boundsMax), std::sqrt(std::max(.01f, fu.rim.w * fu.rim.h)) * std::max(.05f, fu.rim.soft));
    lampsOn = in.lamps.on > 0; if (lampsOn) setLamps(in); else fu.lampInfo = vec4(0);
    // Parts lying around: a shadow map of their own in the key light. The maps of the fighters stay as tight as they are.
    fu.looseInfo = vec4(0); int balls = std::min(kMaxLoose, int(in.loose.size())); fu.looseCount = vec4(float(balls), 0, 0, 0); for (int i = 0; i < balls; i++) fu.loose[i] = in.loose[size_t(i)];
    if (balls && q.mask && !lampsOn) { vec3 lo(1e9f), hi(-1e9f); for (auto& b : in.loose) lo = glm::min(lo, vec3(b) - b.w), hi = glm::max(hi, vec3(b) + b.w); Shot s = aim(fu.key.pos, lo - .12f, hi + .12f, fu.shadowInfo[0].w); fu.looseShadow = s.vp; fu.looseInfo = s.info; look(VLoose, s); }
    // Sign lights: the first two lamps of the arena. What they give the lightmap is known as a share, so their shadow can take it away.
    for (int k = 0; k < 2; k++) {
      fu.signInfo[k] = vec4(0); fu.signPos[k] = vec4(0, 0, 0, -1); fu.signShare[k * 2] = fu.signShare[k * 2 + 1] = vec4(0, 0, 0, -1); int at = int(in.lights.size()) + k; if (!q.signShadow || lampsOn || k >= int(H.pointLights) || at >= n) continue;
      vec3 p = fu.points[at].pos, lo = glm::min(in.fighters[0].boundsMin, in.fighters[1].boundsMin), hi = glm::max(in.fighters[0].boundsMax, in.fighters[1].boundsMax); Shot s = aim(p, lo, hi, show ? show->lampSize : .42f); fu.sign[k] = s.vp; fu.signInfo[k] = s.info; fu.signPos[k] = vec4(p, float(at)); look(VSign0 + k, s);
      if (life && life->shareScale > 0) for (int j = 0; j < life->losses; j++) if (auto& x = life->loss[j]; x.point == k) for (int l = 0; l < 2; l++) if (x.slot[l] >= 0) fu.signShare[k * 2 + l] = vec4(x.full * life->shareScale, float(x.slot[l]));
    }
    mat4 refl(1); refl[1][1] = -1; refl[3][1] = 2 * fu.floorY; ViewU& mv = views[VMirror]; mv = m; mv.viewProj = VP * refl; mv.eye.y = 2 * fu.floorY - mv.eye.y; mv.eye = m.eye; mv.misc.x = 1;
    // ---- draw lists
    bones.assign(1, Rows{{vec4(1, 0, 0, 0), vec4(0, 1, 0, 0), vec4(0, 0, 1, 0)}}); prev = bones; gains.assign(1, 1.f); if (life) gains = life->gains; draws.clear(); opaque.clear(); blend.clear(); mirrored.clear(); for (auto& x : casters) x.clear(); strewn.clear(); for (auto& x : lampCast) x.clear();
    if (e && env->model && env->model->ready) { DrawModel a; a.model = env->model.get(); collect(a, pl, true, life); if (life) things(*env->model, *life, pl); }
    for (auto& d : in.draws) if (d.model) collect(d, pl, false);
    std::sort(opaque.begin(), opaque.end(), [](auto& a, auto& b) { bool fa = a.key & KFighter, fb = b.key & KFighter; return fa != fb ? fa : a < b; });   // fighters first: they hide the most
    if (lampsOn) { std::swap(casters[0], casters[1]); for (int k = 0; k < 2; k++) casters[k].insert(casters[k].end(), lampCast[k].begin(), lampCast[k].end()); if (fu.shadowInfo[2].w <= 0) casters[2].clear(); }   // a lamp does not see its own robot
    for (auto& x : casters) std::sort(x.begin(), x.end()); std::sort(strewn.begin(), strewn.end()); std::sort(mirrored.begin(), mirrored.end()); std::stable_sort(blend.begin(), blend.end(), [](auto& a, auto& b) { return a.depth > b.depth; });
    FighterU fg[2]{}; for (int i = 0; i < 2; i++) { auto& f = in.fighters[i]; int k = std::min(8, f.dentCount); for (int j = 0; j < k; j++) { auto& x = f.dents[j]; fg[i].dents[j].at = vec4(x.pos, x.radius); fg[i].dents[j].dir = vec4(x.dir, x.depth); } fg[i].count = vec4(float(k), float(f.bodyCount), f.paint.x, f.paint.y); for (int j = 0; j < f.bodyCount; j++) fg[i].body[j] = f.body[j]; fg[i].flash = f.flash; fg[i].hit = f.hit; fg[i].hitTone = f.hitTone; fg[i].eye = f.eye; fg[i].own = f.own; fg[i].key = f.key; fg[i].tone = f.tone; fg[i].lens = f.lens; fg[i].gaze = f.gaze; for (int j = 0; j < 5; j++) fg[i].soot[j] = f.soot[j]; for (int j = 0; j < 4; j++) fg[i].soles[j] = f.soles[j], fg[i].stamps[j] = f.stamps[j]; fg[i].tint = vec4(f.power, f.heat, f.paint.z, f.paint.w); }
    if (gradeDirty) {
      auto lut = gradeLut(grade); gpu.writeTexture(tGrade, lut.data(), lut.size(), kLutSize * 8, kLutSize, {kLutSize, kLutSize, kLutSize});
      const bool rawView = (debugView >= 1 && debugView <= 6) || debugView == 11;   // 0..1 values, no tone curve
      pTone.u.p = vec4(q.bloom ? grade.bloom : 0, grade.vignette, rawView ? 1 : 0, 0); push(pTone); pSharp.u.p.z = grade.sharpen * crisp(); push(pSharp); for (auto& p : pUp) { p.u.q.y = grade.bloomRadius; push(p); } gradeDirty = false;
    }
    if (float k = std::clamp(in.flash, 0.f, .35f); k != pTone.u.p.w) { pTone.u.p.w = k; push(pTone); }
    if (float k = show ? show->ghost : 0; k != pTone.u.q.x) { pTone.u.q.x = k; push(pTone); }
    const bool soft = calmed > 0; if (soft) { pCalm.u.q.x = pEven.u.q.x = calmed; pCalm.u.q.y = show ? 0 : 1; push(pCalm); push(pEven); pSoft.u.p.z = grade.sharpen * crisp(); pSoft.u.q.x = 1; push(pSoft); }
    if (q.motionBlur) { pBlur.u.q.z = (show ? show->shutter : .25f) * in.shutter; push(pBlur); }
    uint8_t vb[kViews * kViewStride]; for (int i = 0; i < kViews; i++) memcpy(vb + i * kViewStride, &views[i], sizeof(ViewU));
    gpu.write(bView, 0, vb, sizeof vb); gpu.write(bBones, 0, bones.data(), bones.size() * sizeof(Rows)); gpu.write(bPrev, 0, prev.data(), prev.size() * sizeof(Rows)); gpu.write(bDraws, 0, draws.data(), draws.size() * sizeof(DrawU)); gpu.write(bGains, 0, gains.data(), gains.size() * 4); gpu.write(bFighters, 0, fg, sizeof fg); gpu.write(bFrame, 0, &fu, sizeof fu);

    // ----------------------------------------------------------- frame graph
    CommandEncoder enc = gpu.device.CreateCommandEncoder();
    auto scene = [&](const RenderPassEncoder& p, int v) { uint32_t o = uint32_t(v * kViewStride); p.SetBindGroup(0, gScene, 1, &o); };
    FrameContext fc{&in, lScene, lLight, gScene, gLight, 0, hdrFmt, TextureFormat::Depth32Float, depth.v, resolved.v, w, h, VP, V, c.eye};
    if (hook) hook->compute(enc, fc);
    auto begin = [&](const char* name, std::initializer_list<RenderPassColorAttachment> col, const RenderPassDepthStencilAttachment* z) { RenderPassDescriptor d; d.label = name; d.colorAttachmentCount = col.size(); d.colorAttachments = col.begin(); d.depthStencilAttachment = z; d.timestampWrites = gpuTimer.scope(name); return enc.BeginRenderPass(&d); };
    auto depthAtt = [](const TextureView& v, float clear, bool store = true) { RenderPassDepthStencilAttachment z; z.view = v; z.depthLoadOp = LoadOp::Clear; z.depthStoreOp = store ? StoreOp::Store : StoreOp::Discard; z.depthClearValue = clear; return z; };
    auto color = [](const TextureView& v, LoadOp l = LoadOp::Clear, Color cl = {0, 0, 0, 0}) { RenderPassColorAttachment a; a.view = v; a.loadOp = l; a.storeOp = StoreOp::Store; a.clearValue = cl; return a; };
    const char* sn[3] = {"shadow 0", "shadow 1", "shadow rim"};
    for (int i = 0; i < 3; i++) { if (i == 2 && !q.rimShadow && hasRimClear && !(lampsOn && fu.shadowInfo[2].w > 0)) break; auto z = depthAtt(vShadowLayer[i], 1); auto p = begin(sn[i], {}, &z); scene(p, VShadow0 + i); run(p, casters[i], PShadow); p.End(); if (i == 2) hasRimClear = true; }
    if (q.mask && q.signShadow) for (int i = 0; i < 2; i++) { if (fu.signInfo[i].w <= 0 && signClear[i]) continue; auto z = depthAtt(vSignLayer[i], 1); auto p = begin("sign shadows", {}, &z); scene(p, VSign0 + i); if (fu.signInfo[i].w > 0) { run(p, casters[2], PShadow); } p.End(); signClear[i] = fu.signInfo[i].w <= 0; }
    if (fu.looseInfo.w > 0) { auto z = depthAtt(vSignLayer[2], 1); auto p = begin("loose shadows", {}, &z); scene(p, VLoose); run(p, strewn, PShadow); p.End(); }
    { auto z = depthAtt(depth.v, 0); auto p = begin("prepass", {color(nrm.v), color(vel.v)}, &z); scene(p, VMain); run(p, opaque, PPre, KMask | KDouble | KFlip); p.End(); }
    auto fs = [&](const char* name, const char* pipe, const TextureView& out, const BindGroup& g, bool light, LoadOp l = LoadOp::Clear) {
      auto& pl2 = named[pipe]; auto p = begin(name, {color(out, l)}, nullptr); if (pl2) { p.SetPipeline(pl2); scene(p, VMain); p.SetBindGroup(1, g); if (light) p.SetBindGroup(2, gLightPre); p.Draw(3); } p.End(); };
    if (q.mask) { fs("ao", "ao", ao.v, gAo, true); fs("soft shadows", lampsOn ? "shadow lamps" : "shadow", raw.v, gShadowRaw, true); fs("mask resolve", "resolve", mask.v, gResolve, true); }
    if (q.mirror) {
      auto z = depthAtt(mirrorDepth.v, 0, false); auto a = color(q.mirrorMsaa > 1 ? mirrorMs.v : mirrorMip[0]); if (q.mirrorMsaa > 1) { a.storeOp = StoreOp::Discard; a.resolveTarget = mirrorMip[0]; } auto p = begin("mirror", {a}, &z); scene(p, VMirror); p.SetBindGroup(2, gLightPre); run(p, mirrored, PMirror); p.End();
      for (int i = 1; i < mirrorMips; i++) fs(i == 1 ? "mirror blur" : "mirror blur+", "mirrorDown", mirrorMip[size_t(i)], pMirror[size_t(i - 1)].g, false);
    }
    if (lampsOn) {
      if (!haze.t) { haze = rt("haze", (w + 1) / 2, (h + 1) / 2, hdrFmt); auto& W = white->view; gHaze = makeGroup("haze", lPre, {{0, depth.v}, {1, nrm.v}, {2, haze.v}, {3, W}, {4, sPoint}, {5, vSign}}); gHazeIn = makeGroup("haze in", lPre, {{0, depth.v}, {1, nrm.v}, {2, W}, {3, W}, {4, sPoint}, {5, vSign}}); }
      fs("haze", "haze", haze.v, gHazeIn, true);
    }
    { auto a = color(ms.v); a.storeOp = StoreOp::Discard; a.resolveTarget = resolved.v; auto z = depthAtt(msDepth.v, 0, false); auto p = begin("forward", {a}, &z); scene(p, VMain); p.SetBindGroup(2, gLight); run(p, opaque, PMain); p.End(); }
    { RenderPassDepthStencilAttachment z; z.view = depth.v; z.depthReadOnly = true; z.depthClearValue = 0; auto p = begin("transparent", {color(hdr.v)}, &z); scene(p, VMain);
      bool hot = in.life && in.life->heat > 0 && q.tier >= Tier::Medium; if (hot && !heatMade) makeHeat();
      if (hot && !gHot) gHot = makeGroup("hot air", lPre, {{0, depth.v}, {1, nrm.v}, {2, resolved.v}, {3, white->view}, {4, sPoint}, {5, vSign}});
      if (hot && named["unweight hot"]) { p.SetPipeline(named["unweight hot"]); p.SetBindGroup(1, gHot); p.SetBindGroup(2, gLightPre); p.Draw(3); }
      else if (named["unweight"]) { p.SetPipeline(named["unweight"]); p.SetBindGroup(1, pUnweight.g); p.Draw(3); }
      if (lampsOn && named["haze mix"] && named["dust"] && named["drip"]) {
        p.SetBindGroup(1, gHaze); p.SetBindGroup(2, gLightPre); p.SetPipeline(named["haze mix"]); p.Draw(3);
        uint32_t n = uint32_t((q.tier >= Tier::Medium ? 1500 : 500) * in.lamps.dust); if (n) { p.SetPipeline(named["dust"]); p.Draw(4, n); p.SetPipeline(named["drip"]); p.Draw(4, 26); }
      }
      p.SetBindGroup(2, gLight); run(p, blend, PBlend); if (hook) hook->transparent(p, fc); p.End(); }
    if (q.motionBlur) { fs("velocity tiles", "tile", tile.v, pTile.g, false); fs("motion blur", "blur", hdr2.v, pBlur.g, false); }
    if (q.bloom) { size_t k = bloomMip.size(); for (size_t i = 0; i < k; i++) fs(i ? "bloom+" : "bloom", "down", bloomMip[i], pDown[i].g, false); for (size_t i = 0; i < pUp.size(); i++) fs("bloom+", "up", bloomMip[k - 2 - i], pUp[i].g, false, LoadOp::Load); }
    if (show && show->capture) fs("flash in the eye", "down", ghost.v, pKeep.g, false);
    fs("tone map", "tone", ldr.v, pTone.g, false); if (w != outW || h != outH) fs("upscale", "easu", ldrOut.v, pEasu.g, false);
    if (soft) { fs("soft lights", "calm", calm[0].v, pCalm.g, false); fs("soft lights+", "even", calm[1].v, pEven.g, false); }
    SurfaceTexture out; gpu.surface.GetCurrentTexture(&out); if (out.texture) fs("sharpen", "sharpen", out.texture.CreateView(), soft ? pSoft.g : pSharp.g, false);
    gpuTimer.resolve(enc); CommandBuffer cb = enc.Finish(); gpu.queue.Submit(1, &cb); gpuTimer.collect(); st.cpuMs = float(emscripten_get_now() - t0);
  }
  BindGroup gHazeIn; bool hasRimClear = false, signClear[2] = {}, showing = false, limiting = false;
};

Renderer::Renderer() : d(std::make_unique<Impl>()) {}
Renderer::~Renderer() = default;
void Renderer::init(const Quality& q) { d->q = q; d->init(); }
bool Renderer::ready() const { return d->waiting == 0 && d->detail && (d->detail->ready || d->detail->failed); }
float Renderer::pipelineProgress() const { return d->asked ? 1 - float(d->waiting) / float(d->asked) : 0; }
void Renderer::resize(uint32_t w, uint32_t h, float dpr) { if (w == d->cssW && h == d->cssH && dpr == d->dpr) return; d->cssW = w; d->cssH = h; d->dpr = dpr; d->sized = false; }
void Renderer::setEnvironment(EnvPtr e) { d->env = std::move(e); }
void Renderer::setGrade(const fmt::Grade& g) { d->grade = g; d->gradeDirty = true; }
fmt::Grade Renderer::grade() const { return d->grade; }
void Renderer::setHook(RenderHook* h) { d->hook = h; }
void Renderer::setScale(float s) { d->forced = s; d->sized = false; }
void Renderer::setDebugView(int v) { d->debugView = v; d->gradeDirty = true; }
const Stats& Renderer::stats() const { return d->st; }
const Quality& Renderer::quality() const { return d->q; }
void Renderer::past(const Camera& c) { d->past(c); }
void Renderer::render(const FrameInput& in) { d->render(in); }
// Same policy as v1: react only to sustained misses, probe upwards slowly.
// Below .75 thin trim breaks into beads, so on a desktop that is the floor. Only when half the pictures or more stay late there for about three seconds
// it tries .6; if that does not help either, the pixels were not the reason and it goes back to .75 for good.
void Renderer::frameTime(float ms) {
  auto& x = *d; if (x.forced > 0 || ms <= 0 || ms > 150) return;
  x.samples++; if (ms > 20) x.misses++;
  if (x.samples < 45) return;
  const bool desk = x.q.tier >= Tier::Medium; const float low = .6f, floor = desk ? .75f : low; auto go = [&](float s) { if (s != x.scale) { x.scale = s; x.sized = false; } };
  if (desk && x.scale < floor) { if (x.misses < 23) x.late = 0; else if (++x.late >= 3) { x.useless = true; x.late = 0; x.stable = 0; go(floor); x.samples = x.misses = 0; return; } }
  else if (desk && x.scale == floor && !x.useless) { if (x.misses < 23) x.late = 0; else if (++x.late >= 4) { x.late = 0; go(low); x.samples = x.misses = 0; return; } }
  if (desk && x.scale < floor) { if (x.misses <= 3) { if (++x.stable >= 60) { x.stable = 0; go(floor); } } else x.stable = 0; x.samples = x.misses = 0; return; }   // it helps: stay, and look again after a while
  // One late frame in fifteen is the machine, not the picture: still good enough to try a sharper one.
  if (x.misses >= 5) { if (x.raised) x.recovery = std::min(12, x.recovery * 2); x.raised = false; if (x.scale > floor) go(std::max(floor, x.scale - .1f)); x.stable = 0; }
  else if (x.misses <= 3) { if (++x.stable >= x.recovery && x.scale < 1) { go(std::min(1.f, x.scale + .1f)); x.raised = true; x.stable = 0; if (x.scale == 1) x.recovery = 3; } }
  else x.stable = 0;
  x.samples = x.misses = 0;
}
}  // namespace kb
