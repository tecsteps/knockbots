// The lamps the robots carry: reads the table, follows the bones, flickers, breaks and lights the hall at a blow.
// Picture only. Runs after Physics and Effects, before the renderer.
#pragma once
#include "modules.h"
#include <memory>
namespace kb {
class RobotLights {
 public:
  virtual ~RobotLights() = default;
  virtual void load() = 0;                     // fetches the table once
  virtual bool ready() const = 0;
  virtual void reset() = 0;
  virtual void calm(bool on) = 0;              // reduced motion: no flicker, soft bursts
  // now[i]: joint * inverse bind of this frame. strength: robotLights of the arena, 0 = off. room: box the bounced light stays in.
  virtual void update(const FightFrame& f, const Fighter fighters[2], const std::vector<Rows> now[2], float strength, vec3 roomMin, vec3 roomMax, FrameInput& io) = 0;
};
std::unique_ptr<RobotLights> makeRobotLights();
}  // namespace kb
