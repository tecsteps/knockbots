// Secondary motion: armour that rattles on its mounts and the robots' own x_ bones
// (antennas, tails, tassets, scarves, capes). Runs after the pose is solved, in world
// space, on top of whatever the clips do with those bones.
#pragma once
#include "anim/rig.h"
namespace kb::phys {
enum class Kind { Keyed, Armour, Spring, Soft, Hinge, Cloth };   // Soft: keyed, with a small spring on top
Kind kindOf(std::string_view bone, std::string_view robot = {});   // the contract's table (section 2), by name; a robot with its own body as its sidecar says
class Secondary {
 public:
  void set(const std::vector<anim::Bone>& bones, std::string_view robot = {});
  void reset() { live_ = false; }
  // world: joint frames of one robot; changed in place. dt in seconds, 0 holds everything.
  void step(std::vector<mat4>& world, bool mirrored, float dt);
  int count() const { return int(sim_.size()); }
  vec3 tip(int i) const { return sim_[size_t(i)].x; }
  int bone(int i) const { return sim_[size_t(i)].bone; }
  float length(int i) const { return glm::length(sim_[size_t(i)].tip); }
 private:
  struct Bone { int bone, parent, partner; Kind kind; vec3 tip; vec3 x{0}, v{0}, goal{0}, dir{0, 1, 0}; float rub = 0; int trunk = -1; vec3 up{0, 1, 0}; float open = 0; float hz, damping, gravity, limit; std::vector<float> r; };
  struct Capsule { int a, b; float r; };
  std::vector<Bone> sim_; std::vector<int> simOf_, parent_; std::vector<char> below_; std::vector<Capsule> body_;
  std::vector<mat4> prev_, local_, now_; bool live_ = false, mirrored_ = false;
};
}  // namespace kb::phys
