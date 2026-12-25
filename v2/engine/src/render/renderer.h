// Forward renderer. The game fills a FrameInput each frame; colleagues' modules
// add bones, draws, lights and transparent passes. Nothing here knows combat.
#pragma once
#include "asset/assets.h"
#include "core/math.h"
#include "gpu/gpu.h"
#include "render/robotlamps.h"
#include <functional>
#include <span>
#include <string>
#include <vector>

namespace kb {
struct LifeFrame;                      // life/life.h
struct ShowFrame;                      // show/show.h

struct Camera { vec3 eye{0, 1.2f, 7}, target{0, 1.1f, 0}; float fovy = .5f, roll = 0, near = .15f; bool cut = false; };   // cut: no motion history

// One submission of a model. The same model may be drawn several times
// (a torn-off arm draws "arm_L" and "cap_arm_L" with its own palette).
struct DrawModel {
  const Model* model = nullptr;
  std::span<const Rows> palette;       // joint * inverse bind, world space; empty = identity
  std::span<const Rows> prevPalette;   // last frame, for motion vectors; empty = palette
  uint64_t modules = ~0ull;            // visible modules
  int fighter = -1;                    // 0, 1: owns a shadow map and gets the rim light; -1 scenery; -2, -3 a part torn off fighter 0, 1: keeps its paint
  bool mirrored = false;               // palette contains a reflection
  bool loose = false;                  // a torn-off part (fighter -2, -3) or its warm-up: drawn with the shader variant LOOSE
  bool castShadow = true, inMirror = true;
  float wear = 0;                      // 0 factory new .. 1 wrecked: bares metal along the wear map
};

struct PointLight { vec3 pos; float radius = 3; vec3 color{0}; };   // color: intensity in scene units (W/sr-like)
struct Dent { vec3 pos; float radius = .1f; vec3 dir; float depth = .02f; };   // bind space

struct FighterLook {
  Dent dents[8]; int dentCount = 0;
  vec4 flash{0};                       // rgb, amount: hit flash through a fresnel ramp
  vec4 paint{0};                       // rgb linear, amount: repaints the yellow paint of a stand-in body, steel and rubber stay (0: off)
  vec4 hit{0, 0, 0, .1f}, hitTone{0};  // the last blow in the world: centre, radius; rgb of the glow, w: 0 hot edge of the dent, 1 light along the edges of the guard
  vec4 eye{0};                         // rgb, amount: another colour for optics and lamps
  vec4 own{1, 0, 1, 0};                // a robot with its own body: x its fire, y how calm water and small edges are, z its rim, w depth of the form shadow
  vec4 key{0}, tone{1};                // key: the colour its paint has (paint changes that one instead of yellow), w: 1 on. tone: rgb on its painted plates
  vec4 lens{0}, gaze{0};               // optics in the rest pose: height, distance from the middle, half height, half width (0: none); where they look: sideways (+ to his right), up
  vec4 soot[5]{};                      // burnt places where a part is gone: rest pose, radius
  vec4 soles[4]{}, stamps[4]{};        // see shaders/_common.wgsl
  float power = 1, heat = 1;           // emission of optics and status lights, and of fracture faces
  vec3 boundsMin{-1, 0, -1}, boundsMax{1, 2, 1};   // world AABB this frame, fits the shadow map
  vec4 body[16]; int bodyCount = 0;    // spheres along trunk and limbs (centre, radius): the soft shade around a robot
};

enum class Tier { Phone, Low, Medium, High };   // Medium is the M1 target
struct Quality {
  Tier tier = Tier::Medium;
  int maxHeight = 1080, shadowSize = 2048, reflectionDiv = 2, msaa = 4, textureFirst = 1024, textureFull = 0, lod = 0, shadowLod = 1;
  bool mask = true, coat = true, mirror = true, bloom = true, motionBlur = true, rimShadow = true, detail = true;
  bool signShadow = true;              // fighters cast shadows in the light of the two sign lights
  int mirrorMsaa = 4;
  bool debug = false;                  // compile the debug views into the forward shader
  void drop(uint32_t features);         // cost experiments (?off=), bit order as in web/app.js OFF
  static Quality of(Tier t);
};

struct FrameContext;
// Transparent and compute work from fx (and physics debris that needs blending).
class RenderHook {
 public:
  virtual ~RenderHook() = default;
  virtual void compute(const wgpu::CommandEncoder&, const FrameContext&) {}      // before any render pass
  virtual void transparent(const wgpu::RenderPassEncoder&, const FrameContext&) {}   // HDR, 1x, depth read-only
};

struct FrameInput {
  Camera camera;
  float time = 0, dt = 1 / 60.f;       // presentation time (slows down in KO)
  std::vector<DrawModel> draws;
  std::vector<PointLight> lights;      // at most 16 with the arena's own
  FighterLook fighters[2];
  std::vector<vec4> loose;             // parts lying around, as balls (centre, radius): fits their own shadow map and shades the floor under them
  float dim = 1;                       // key light multiplier for staging
  float flash = 0;                     // small exposure kick, clamped to limit flashes
  const LifeFrame* life = nullptr;     // ambient life of the arena, null = still
  RobotLamps lamps; float lampClock = 0;   // lights the fighters carry (src/lights); real seconds since the last frame
  bool repeat = false;                 // the moment of the last frame again: keep its motion vectors
  float shutter = 1;                   // length of the motion blur; a capture that steps whole ticks shortens it
  const ShowFrame* show = nullptr;     // light show of the arena, null = none
  float calm = 0;                      // seconds since the last picture while the flash limiter runs without a show, 0 = off
};

// What a hook may use. Group 0 and 2 layouts match shaders/_common.wgsl and _light.wgsl.
struct FrameContext {
  const FrameInput* in;
  wgpu::BindGroupLayout sceneLayout, lightLayout;
  wgpu::BindGroup scene, light;        // set scene with dynamic offset sceneOffset
  uint32_t sceneOffset;
  wgpu::TextureFormat hdr, depth;      // targets of the transparent pass, sample count 1
  wgpu::TextureView depthView;         // reverse-Z prepass depth
  wgpu::TextureView color;             // opaque picture before the transparent pass, tone weighted: c / (1 + max(c))
  uint32_t width, height;
  mat4 viewProj, view; vec3 eye;
};

struct Stats { int draws = 0, triangles = 0, width = 0, height = 0; float scale = 1, cpuMs = 0; };

class Renderer {
 public:
  Renderer(); ~Renderer();
  void init(const Quality& q);         // starts asynchronous pipeline creation
  bool ready() const;                  // pipelines and shared tables exist
  float pipelineProgress() const;
  void resize(uint32_t cssW, uint32_t cssH, float dpr);
  void setEnvironment(EnvPtr e);
  void setGrade(const fmt::Grade& g);
  fmt::Grade grade() const;
  void setHook(RenderHook* h);
  void setScale(float s);              // render scale; <= 0 returns to automatic
  void frameTime(float ms);            // drives dynamic resolution
  void setDebugView(int v);
  void past(const Camera& c);          // the camera of a moment that is not drawn, for the motion vectors of the next one
  void render(const FrameInput& in);
  const Stats& stats() const;
  const Quality& quality() const;
 private:
  struct Impl; std::unique_ptr<Impl> d;
};
}  // namespace kb
