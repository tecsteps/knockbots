// Runs the engine's own spring solver (engine/src/physics/secondary.cpp, unchanged) over a clip given as text: see tailsim.py.
#include <cstdio>
#include "physics/secondary.h"
using namespace kb;
int main() {
  int n, m; float dt; if (scanf("%d %d %f", &n, &m, &dt) != 3) return 1;
  std::vector<anim::Bone> b(static_cast<size_t>(n)); char s[64];
  for (auto& o : b) { if (scanf("%63s %d %f %f %f %f %f %f %f", s, &o.parent, &o.t.x, &o.t.y, &o.t.z, &o.r.w, &o.r.x, &o.r.y, &o.r.z) != 9) return 2; o.name = s; }
  phys::Secondary q; q.set(b); std::vector<mat4> w(static_cast<size_t>(n));
  for (int f = 0; f < m; f++) {
    for (auto& M : w) for (int c = 0; c < 4; c++) for (int r = 0; r < 4; r++) if (scanf("%f", &M[c][r]) != 1) return 3;
    q.step(w, false, dt);
    for (int i = 0; i < q.count(); i++) if (b[static_cast<size_t>(q.bone(i))].name.starts_with("x_tail")) { vec3 h = w[static_cast<size_t>(q.bone(i))][3], d = w[static_cast<size_t>(q.bone(i))][1]; printf("%f %f %f %f %f %f ", h.x, h.y, h.z, d.x, d.y, d.z); }
    puts("");
  }
}
