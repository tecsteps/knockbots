// v1's gameplay framing (game.js frame() and render.js) as a perspective camera.
#pragma once
#include "fight/match.h"
#include "render/renderer.h"
namespace kb {
// How far each body reaches in this picture: fists, ears, hat, horns, chimneys, wings. physics/module.cpp measures it on the finished pose, before the camera moves.
struct Reach { float left = 0, right = 0, top = 0; bool known = false; };
extern Reach reach[2];
class FightCamera {
 public:
  void reset() { focusX = pan = orbit = 0; seated = false; zoom = 3.92f; first = true; seen = -1; began[0] = began[1] = 0; }
  // aspect = width / height, dt in presentation seconds.
  Camera update(const Match& m, float aspect, float dt, float sub = 0);   // sub: 0..1 into the next tick
  float shakeScale = 1;                     // accessibility slider
 private:
  float focusX = 0, pan = 0, zoom = 3.92f, orbit = 0; float seat = 0, near_ = 0; bool seated = false, first = true; int shown = 0;
  float seen = -1, kickWay = 1, began[2] = {};      // direction of the last blow and of the signatures that run: a change of side in the middle of them does not turn the picture over
  float left = 0, right = 0, top = 0;       // what has to fit into the picture: taken in quickly, given back slowly
};
// v1 view: centre (x, y) at 7 m, scale = cot(fov / 2), tilt = tangent of the pitch.
Camera v1View(float x, float y, float scale, float tilt, float yaw);
}  // namespace kb
