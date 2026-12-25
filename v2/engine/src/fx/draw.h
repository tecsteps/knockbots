// GPU half of the effects. A Burst is one emission of up to 4095 particles.
// Nothing is simulated step by step: shaders/fx.wgsl computes every particle
// from its burst, its index and the clock, floor bounces included. So a frame
// costs no compute, looks the same at any frame rate, and survives a jump in
// time, a pause and a lost device.
#pragma once
#include "core/math.h"
#include "render/renderer.h"
#include <vector>
namespace kb::fx {
// Same numbers as in shaders/fx.wgsl. The tens digit selects the pipeline.
enum Kind { Spark = 0, Ember = 1, Electric = 2, Puff = 10, Flake = 20, Slab = 21, Orbit = 22, Shard = 23, Spike = 24, Oil = 30, Water = 31, Shade = 32, Soot = 40, Cracks = 41, FrostLane = 42, Scuff = 43, IcePatch = 44,
            Flash = 50, Ring = 51, Bolt = 52, Jet = 53, Crescent = 54, Trail = 55, Gauge = 56, HazeRing = 57, Filament = 58, WarpRing = 60, WarpLens = 61, WarpHaze = 62, WarpCrescent = 63 };
enum Shape { Cone = 0, Fan = 1, FloorRing = 2, ScreenRing = 3, Arc = 4 };   // how directions and start points are spread
struct Burst {
  vec3 pos{0}; float birth = 0;            // seconds on the effect clock
  vec3 dir{0, 1, 0}; float cone = .3f;     // main direction, random share added to it
  float v0 = 0, v1 = 0, drag = 1, grav = 9.8f;       // m/s, 1/s, m/s2 downwards (negative rises)
  float life0 = .3f, life1 = .6f, window = 0, end = 0;   // window: births spread over it; end: hard stop, 0 none
  float s0 = .01f, s1 = .01f, grow = 1, stretch = 1; // metres; stretch: streak length, or drift for puffs
  vec3 color{1}; float gain = 1;           // additive: brightness over display white; puffs: opacity
  vec3 ext{0}; float shape = Cone;         // half size of the start volume; end point for bolts
  float kind = 0, seed = 0, count = 1, param = 0;
};
static_assert(sizeof(Burst) == 128);
constexpr int kTrails = 8, kTrailPoints = 32;        // 2 sides x 4 claws
struct View {
  float time = 0, shutter = 1 / 60.f, gloss = .3f, warp = 1;   // gloss: how clearly the floor mirrors sparks
};
class Painter {
 public:
  Painter(); ~Painter();
  // Bursts in any order; kept until the next call.
  void set(const std::vector<Burst>& live, const vec4 (&trail)[kTrails][kTrailPoints], const View& v);
  void compute(const wgpu::CommandEncoder& e, const FrameContext& c);
  void draw(const wgpu::RenderPassEncoder& p, const FrameContext& c);
  int particles() const;                   // instances submitted last frame
  int draws() const;
 private:
  struct Impl; std::unique_ptr<Impl> d;
};
}  // namespace kb::fx
