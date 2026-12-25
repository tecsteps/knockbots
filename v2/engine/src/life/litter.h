// Leaves of an arena: they fall from the crowns, lie on the floor, slide and lift in gusts, fly up under blows and
// landings, and robots walk through them. Simulated in the fixed steps of Life, drawn as instances after the opaque
// picture. Dust motes in the key light come with it. Data: LifeLitter in life/format.h.
#pragma once
#include "life/format.h"
#include "render/renderer.h"
#include <vector>
namespace kb {
struct LeafDraw { vec4 p, x, y, c; };            // place and size; the two axes of the leaf, w: curl, height of the ground light; colour and seed
class Litter {
 public:
  void load(const fmt::LifeLitter* d, uint32_t seed);
  void restart();
  void step(float h, double t, vec3 wind, float gust, float extra);      // extra: gust of an event, 0 none
  void burst(vec3 at, float radius, float speed, bool floor);
  void bodies(const vec4* a, int n, const vec4* b, int m, float dt);
  const std::vector<LeafDraw>& draw(float rem);
  uint32_t motes() const { return on_ ? d_.motes : 0; }
 private:
  struct Leaf { vec3 p{0}, v{0}, spin{0}; glm::quat q{1, 0, 0, 0}; float size, age, life, seed; uint32_t color; bool rest; };
  void spawn(Leaf& l, bool lying); float rnd(); float rnd(float a, float b) { return a + (b - a) * rnd(); }
  fmt::LifeLitter d_{}; bool on_ = false; uint32_t rng_ = 1, seed_ = 1; std::vector<Leaf> leaf_; std::vector<LeafDraw> out_; std::vector<vec4> last_; vec3 wind_{0};
};
struct LitterDraw {
  void draw(const wgpu::RenderPassEncoder& p, const FrameContext& c, const std::vector<LeafDraw>& v, uint32_t motes);
 private:
  wgpu::RenderPipeline pipe[3]; bool made = false; wgpu::Buffer buf; wgpu::BindGroup group; uint32_t room = 0;
};
}  // namespace kb
