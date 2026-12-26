// Secondary motion: armour that rattles on its mounts and the robots' own x_ bones
// (antennas, tails, tassets, scarves, capes). Runs after the pose is solved, in world
// space, on top of whatever the clips do with those bones.
#pragma once
#include "anim/rig.h"
#include "physics/chain.h"
namespace kb::phys {
enum class Kind { Keyed, Armour, Spring, Soft, Hinge, Cloth, Chain };   // Soft: keyed, with a small spring on top. Chain: hangs by its hook alone, see chain.h
Kind kindOf(std::string_view bone, std::string_view robot = {});   // the contract's table (section 2), by name; a robot with its own body as its sidecar says
class Secondary {
 public:
  void set(const std::vector<anim::Bone>& bones, std::string_view robot = {});
  void reset() { live_ = false; }
  // world: joint frames of one robot; changed in place. dt in seconds, 0 holds everything.
  void step(std::vector<mat4>& world, bool mirrored, float dt);
  const phys::Chain& rope(int i) const { return ropes_[size_t(i)].c; }                      // for the tests
  int ropes() const { return int(ropes_.size()); }
  const std::vector<Capsule>& solid() const { return solid_; }
  int count() const { return int(sim_.size()); }
  vec3 tip(int i) const { return sim_[size_t(i)].x; }
  int bone(int i) const { return sim_[size_t(i)].bone; }
  float length(int i) const { return glm::length(sim_[size_t(i)].tip); }
 private:
  struct Bone { int bone, parent, partner; Kind kind; vec3 tip; vec3 x{0}, v{0}, goal{0}, dir{0, 1, 0}; float rub = 0; int trunk = -1; vec3 up{0, 1, 0}; float open = 0; float hz, damping, gravity, limit; std::vector<float> r; };
  struct Limb { int a, b; float r; };
  struct Rope { int bone; std::vector<int> sim; phys::Chain c; };    // its first bone, its links in sim_
  struct Lies { int bone; vec3 a, b; float ra, rb; };                // where a chain lies on its body, in the bone's space
  void ropes(float dt, bool fresh, bool turned, vec3 gone);
  std::vector<Bone> sim_; std::vector<int> simOf_, parent_; std::vector<char> below_; std::vector<Limb> body_;
  std::vector<Rope> ropes_; std::vector<Lies> lies_; std::vector<vec3> at_, was_; std::vector<Capsule> solid_; float left_ = 0;
  std::vector<mat4> prev_, local_, now_; bool live_ = false, mirrored_ = false;
};
}  // namespace kb::phys
