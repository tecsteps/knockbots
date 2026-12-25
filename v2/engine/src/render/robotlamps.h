// Lights the fighters carry, as the renderer sees them. Which robot has which lamp is data
// (src/lights/robotlights.txt), what they do in a fight is in src/lights. An arena switches them on with
// "robotLights" in the grade block of its arena.json; everywhere else nothing of this is compiled or drawn.
#pragma once
#include "core/math.h"
namespace kb {
// A headlamp: hot centre, soft edge, a little spill beside the cone. Falls off with (distance + back)^2, because the
// reflector behind the glass makes the light come from a point further back.
struct RobotLamp { vec3 pos{0}; float reach = 40; vec3 dir{1, 0, 0}; float cosOuter = .9f; vec3 color{0}; float cosInner = .97f; float haze = 1, back = 2.4f, spill = .003f, own = .05f; };
struct RobotLamps {
  float on = 0;                        // 0: arena without robot lights
  RobotLamp lamp[2];                   // one per fighter, casts shadows of the other one, of debris and of the scenery
  struct { vec3 pos{0}; float radius = 30; vec3 color{0}; float air = .5f; } burst;   // light of the last blow, casts shadows of both
  struct { vec3 pos{0}; float size = .05f; vec3 color{0}; float air = .4f; } glow[4];  // eyes and small lamps: a halo in the air
  float dust = 1, density = 1, lift[2] = {1, 1};   // lift: weak light of its own on each robot, more while no lamp reaches him
};
}  // namespace kb
