// Rigid pieces that lie in the arena until the round ends: torn-off limbs and armour.
// Each is a cloud of spheres. Fixed 120 Hz steps, the same input gives the same result.
#pragma once
#include "core/math.h"
#include <vector>
namespace kb::phys {
struct Ball { vec3 p; float r; float m = 0; };           // world space when added; m: weight, 0 = by its size
struct Limits { float x = 5.6f, back = -2.3f, front = -.45f; };   // pieces come to rest behind the fight lane
class Bodies {
 public:
  struct Body {
    std::vector<Ball> balls;                             // relative to the centre of mass
    vec3 x0{0}, x{0}, v{0}, w{0}; quat q{1, 0, 0, 0}; vec3 px{0}; quat pq{1, 0, 0, 0};   // x0: centre when added; px, pq: previous step
    float mass = 1; mat3 invI{1}; int calm = 0, down = 0; bool asleep = false, behind = false; float hit = 0;   // hit: speed of the last impact; down: steps since it first met the floor
  };
  Limits limits;
  void clear() { body_.clear(); acc_ = 0; }
  int add(std::vector<Ball> balls, vec3 velocity, vec3 spin);   // the oldest piece goes when there are too many: returns its index
  void step(float dt, const std::vector<Ball>& pushers);        // pushers: feet, knees, hips; they move only what has left the fight lane
  mat4 motion(int i) const;                              // from the pose the piece was added in to now, between steps
  const Body& body(int i) const { return body_[size_t(i)]; }
  int size() const { return int(body_.size()); }
  static constexpr int kMax = 24;
 private:
  std::vector<Body> body_; float acc_ = 0;
  void tick(Body& b, float h, const std::vector<Ball>& pushers);
};
}  // namespace kb::phys
