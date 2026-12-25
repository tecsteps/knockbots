// The contract's skeleton: roles, forward and inverse kinematics, driven bones.
// Everything works in model space: root on the floor at the origin, front +X,
// up +Y, robot's left -Z. Joint rotations are pose-basis quaternions.
#pragma once
#include "anim/clips.h"
#include "core/math.h"
#include <string>
#include <vector>
namespace kb::anim {
struct Bone { std::string name; int parent; vec3 t; quat r; };     // rest, local; parents first
enum Role { Root, Hips, Spine1, Spine2, Spine3, Neck, Head, Jaw,
  ClavicleL, PauldronL, UpperarmL, ForearmL, HandL, KnuckleL, ThighL, ShinL, FootL, ToeL,
  ClavicleR, PauldronR, UpperarmR, ForearmR, HandR, KnuckleR, ThighR, ShinR, FootR, ToeR, Roles };
constexpr int kSide = ClavicleR - ClavicleL;                        // add for the right side

struct Foot { vec3 ball{0}; quat rot{1, 0, 0, 0}; };                // toe joint position; foot rotation relative to rest, model axes
struct PoseData { std::vector<quat> q; vec3 hips{0}; Foot foot[2]; };

struct Rig {
  std::vector<Bone> bones; std::vector<quat> restR; std::vector<vec3> restT;   // rest, model space
  std::vector<int> mirror; std::vector<char> lower;                 // partner across the body; hips and legs
  std::vector<std::pair<int, int>> twists, kneecaps, actuators;     // driven bone and its source; barrel and rod
  int id[Roles]; bool ok = false;
  float hipHeight = 1, ankleHeight = .1f, ballHeight = .035f, fist = .15f;    // fist: wrist to the front of the knuckles
  float backDepth = .18f, frontDepth = .18f;                        // torso thickness, for lying on the floor
  bool set(std::vector<Bone> b);
  int find(std::string_view n) const;
  int role(int r) const { return id[r]; }
};
// A pose being solved: model-space joint frames.
struct Solve {
  const Rig* rig = nullptr; std::vector<quat> q, R; std::vector<vec3> X;
  void begin(const Rig& r, const PoseData& p);                      // copies the pose and runs forward kinematics
  void update(int from);                                            // recompute `from` and everything below it
  void turn(int bone, quat world);                                  // rotate a bone about its head, model axes
  void place(int bone, quat world);                                 // set a bone's model rotation
  // Two bones to a target; keeps the bend plane, and the end bone's model rotation when `keep`.
  // Returns the distance that could not be reached.
  float limb(int a, int b, int c, vec3 target, bool keep = true);
  vec3 at(int role) const { return X[size_t(rig->id[role])]; }
  quat rot(int role) const { return R[size_t(rig->id[role])]; }
  quat delta(int role) const { size_t i = size_t(rig->id[role]); return R[i] * glm::conjugate(rig->restR[i]); }
  vec3 fist(int side) const { size_t h = size_t(rig->id[HandL + side * kSide]); return X[h] + R[h] * vec3(0, rig->fist, 0); }
  void driven();                                                    // twist, kneecap and actuator bones
};
// Maps one pack's joints to a rig and samples clips as poses in the rig's own size.
struct Binding {
  const ClipPack* pack = nullptr; const Rig* rig = nullptr;
  std::vector<int> joint;                                           // track -> rig joint
  int ref[Roles]; int track[Roles]; float scale = 1, lateral = 1;   // hip height and foot spacing, rig / pack
  bool set(const ClipPack& p, const Rig& r);
  void sample(int clip, float t, PoseData& out) const;              // t in frames, any value
};
quat between(vec3 a, vec3 b);                                       // shortest rotation, unit vectors
vec3 log(quat q);                                                   // rotation vector, shortest way
quat exp(vec3 v);
inline quat nlerp(quat a, quat b, float u) { if (glm::dot(a, b) < 0) b = -b; return glm::normalize(quat(a.w + (b.w - a.w) * u, a.x + (b.x - a.x) * u, a.y + (b.y - a.y) * u, a.z + (b.z - a.z) * u)); }
void blend(PoseData& a, const PoseData& b, float u);                // a towards b
void additive(PoseData& a, const PoseData& layer, float w);
void mirrorPose(const Rig& r, PoseData& p);                         // left and right change roles
// The same picture after the engine flips `face`: the root's reflection turns over, so
// the pose is mirrored and turned by half a circle, and nothing moves on the screen.
void flipPose(const Rig& r, PoseData& p);
}  // namespace kb::anim
