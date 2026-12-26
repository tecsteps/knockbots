// The gameplay camera: v1's view (game.js frame() and render.js) as a perspective camera, led by a crane. DESIGN.md, section 4k.
#pragma once
#include "fight/match.h"
#include "render/renderer.h"
namespace kb {
// How far each body reaches in this picture: fists, ears, hat, horns, chimneys, wings. physics/module.cpp measures it on the finished pose, before the camera moves.
struct Reach { float left = 0, right = 0, top = 0; bool known = false; };
extern Reach reach[2];
// A heavy head: it gathers speed and comes to rest, it never snaps and never swings past its mark. w: 2 / w seconds behind a mark that moves.
struct Glide { float x = 0, v = 0; void set(float to) { x = to; v = 0; } float go(float to, float w, float dt) { const float o = x - to, e = std::exp(-w * dt), q = (v + w * o) * dt; v = (v - w * q) * e; x = to + (o + q) * e; return x; } };
class FightCamera {
 public:
  void reset() { focus = {}; zoom = crane = tilt = orbit = lean = duck = {}; seated = false; first = true; seen = -1; began[0] = began[1] = 0; landed = 99; }
  // The window in CSS pixels, and whether fingers play. A phone lying on its side is a small picture: there the robots fill it.
  void view(float width, float height, bool touch);
  // aspect = width / height, dt in presentation seconds.
  Camera update(const Match& m, float aspect, float dt, float sub = 0);   // sub: 0..1 into the next tick
  float shakeScale = 1;                     // accessibility slider
  bool calm = false;                        // reduced motion: the camera follows, but does not circle, lean or dip
 private:
  Glide focus, zoom, crane, tilt, orbit, lean, duck; float roof = .78f, most = 4.65f, stand[2] = {2, 2}, landed = 99, seat = 0, near_ = 0, thumbs = 0, loft = 5; bool seated = false, first = true, up[2] = {}; int shown = 0;
  float seen = -1, kickWay = 1, began[2] = {};      // direction of the last blow and of the signatures that run: a change of side in the middle of them does not turn the picture over
  float left = 0, right = 0;                // what has to fit into the picture: taken in quickly, given back slowly
};
// v1 view: centre (x, y) at 7 m, scale = cot(fov / 2), tilt = tangent of the pitch.
Camera v1View(float x, float y, float scale, float tilt, float yaw);
}  // namespace kb
