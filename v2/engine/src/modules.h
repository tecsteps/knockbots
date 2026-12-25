// Contracts between the engine and the anim, physics and fx modules.
// Each module lives in src/<name>/ and is picked up when src/<name>/module.h
// exists; without it the engine runs its placeholder. Order every frame:
//   Match ticks -> Animator::pose -> Physics::step -> palettes -> Effects -> Renderer
#pragma once
#include "anim/breath.h"
#include "fight/match.h"
#include "render/renderer.h"
#include <memory>
#include <span>
#include <string>
#include <vector>
namespace kb {
// What a presentation module may read for one frame. Nothing here is writable
// combat state; `match.now` is the last confirmed tick.
struct FightFrame {
  const Match& match;
  float alpha;                 // 0..1 into the next tick, 0 while frozen
  float dt;                    // presentation seconds since the last frame (slowed after a KO, 0 when paused)
  float time;                  // presentation seconds
  std::span<const FightEvent> events;   // fired since the last frame, already confirmed
  const FightState* predicted; // online only: speculative pose source, never for effects; else null
  float sub = 0;               // 0..1 into the next tick, also while the hit stop holds the pose
  bool repeat = false;         // the same moment is drawn again (a capture waiting for textures): nothing moves on
  const BotState& bot(int side) const { return (predicted ? *predicted : match.now).bot[side]; }
};
struct Fighter {
  int id = 0;                  // roster index 0..9
  std::string name;
  ModelPtr model;
  const Skeleton& skeleton() const { return model->skeleton; }
};
// Joint matrices in world space (no inverse bind). mirrored = determinant < 0.
struct Pose { std::vector<mat4> world; bool mirrored = false; const std::vector<Breath>* air = nullptr; float airTime = -1, fire = 1; vec2 eyes{0}; };      // fire: gain of the robot's own fire. eyes: yaw and pitch from the head to where he looks

class Animator {
 public:
  virtual ~Animator() = default;
  virtual void load(int side, const Fighter& f) = 0;    // fetch clips; called again on rematch
  virtual bool ready() const { return true; }
  virtual void pose(int side, const FightFrame& f, Pose& out) = 0;   // out.world is sized to the skeleton
  virtual bool touch(int side, vec3& at) const { return false; }     // after both poses: where the blow of this side that lands now is drawn, z stays
  virtual void camera(float ratio, struct Camera& c) {}              // after both poses: a victory move brings its own picture
};
class Physics {
 public:
  virtual ~Physics() = default;
  virtual void load(int side, const Fighter& f) = 0;
  virtual void reset() {}
  // May move secondary joints (x_*, armour) and spawn debris from f.events. fighters[i] may be hidden parts.
  virtual void step(const FightFrame& f, Pose poses[2]) = 0;
  // Module bits each fighter must hide or show this frame (torn-off parts).
  virtual uint64_t modules(int side, uint64_t wanted) { return wanted; }
  virtual void draw(FrameInput& out) {}                 // debris; spans must stay valid until the next step
};
class Effects : public RenderHook {
 public:
  virtual void load(const Fighter fighters[2], const std::string& arena) = 0;
  virtual void reset() {}
  virtual void update(const FightFrame& f, const Pose poses[2], FrameInput& io) = 0;   // lights, dents, flash, dim
};
}  // namespace kb
