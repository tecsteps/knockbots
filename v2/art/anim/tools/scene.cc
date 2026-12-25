// Plays the exported clips the way the game does: the shipped fight.cpp for the rules and
// v2/engine's own animation runtime (src/anim, src/fight) for the poses, both native.
//   scene PACK.kba OUT.bin < script
// script: "scene NAME P1 P2 DIST HP1 HP2 TICKS SKEL1 SKEL2", lines "TICK KEYS1 KEYS2", "end". SKEL: "-" for the
// pack's own rig or bones_NAME.txt next to NAME.kba, the robot's own clips: "back front" depth, then "name parent t(3) q(xyzw)" per joint.
#include "anim/director.h"
#include "anim/rigfile.h"
#include <cstdio>
#include <iostream>
#include <map>
#include <sstream>
extern "C" { void* state(); void reset(int, int, int, unsigned); void step(int, int); }
using namespace kb; using namespace kb::anim;
struct Skel { std::vector<Bone> b; float back = 0, front = 0; std::vector<uint8_t> own; };
static Skel skel(const std::string& f, const ClipPack& p) { Skel s; if (f == "-") { s.b = packBones(p); return s; } std::ifstream i(f); i >> s.back >> s.front; auto o = slurp((f.substr(0, f.rfind('/') + 1) + f.substr(f.rfind('_') + 1, f.rfind('.') - f.rfind('_') - 1) + ".kba").c_str()); s.own.assign(o.begin(), o.end()); Bone b; while (i >> b.name >> b.parent >> b.t.x >> b.t.y >> b.t.z >> b.r.x >> b.r.y >> b.r.z >> b.r.w) s.b.push_back(b); return s; }
int main(int argc, char** argv) {
  auto pack = slurp(argv[1]); FILE* o = fopen(argv[2], "wb"); Director d; if (!d.shared(pack.data(), pack.size())) return fprintf(stderr, "pack\n"), 1;
  std::string line;
  while (std::getline(std::cin, line)) {
    std::istringstream h(line); std::string w, name; int p, c, ticks; float dist, h1, h2; std::string k1, k2; if (!(h >> w) || w != "scene") continue; h >> name >> p >> c >> dist >> h1 >> h2 >> ticks >> k1 >> k2;
    std::map<int, std::pair<int, int>> keys; while (std::getline(std::cin, line) && line != "end") { int t, a, b; std::istringstream(line) >> t >> a >> b; keys[t] = {a, b}; }
    Skel sk[2] = {skel(k1, d.pack()), skel(k2, d.pack())};
    for (int i = 0; i < 2; i++) if (!d.fighter(i, i ? c : p, sk[i].b, sk[i].own.empty() ? nullptr : sk[i].own.data(), sk[i].own.size(), sk[i].back, sk[i].front)) return fprintf(stderr, "fighter\n"), 1;
    ::reset(p, c, -1, 1); auto* g = static_cast<FightState*>(::state()); g->bot[0].x = -dist / 2; g->bot[1].x = dist / 2; g->bot[0].hp = h1; g->bot[1].hp = h2;
    Match m; std::pair<int, int> k{0, 0}; m.step = [&](int, FightState& s) { ::step(k.first, k.second); memcpy(&s, ::state(), sizeof s); return true; }; FightState s; memcpy(&s, ::state(), sizeof s); m.begin(s, false); d.reset();
    char nm[32] = {}; snprintf(nm, sizeof nm, "%s", name.c_str()); fwrite("SCEN", 1, 4, o); fwrite(nm, 1, 32, o); int32_t T = ticks; fwrite(&T, 4, 1, o);
    for (auto& q : sk) { std::string n; for (auto& b : q.b) n += b.name + "\n"; int32_t v[2] = {int32_t(q.b.size()), int32_t(n.size())}; fwrite(v, 4, 2, o); fwrite(n.data(), 1, n.size(), o); }
    for (int t = 0; t < ticks; t++) {
      if (auto it = keys.find(t); it != keys.end()) k = it->second;
      m.events.clear(); m.tick(0); float z = m.freezeKO ? 0 : m.slowmo(); d.frame({m, m.alpha(0), z / 60, m.time, std::span<const FightEvent>(m.events)});
      float head[2] = {m.now.freeze, m.now.event}; fwrite(head, 4, 2, o);
      for (int i = 0; i < 2; i++) {
        auto& b = m.now.bot[i]; auto& R = d.result(i); auto& r = d.report(i); float v[12] = {b.act, b.frame, b.duration, r.x, r.y, R.mirrored ? -1.f : 1.f, r.t, r.contact ? 1.f : 0.f, r.contact ? glm::distance(vec2(r.effector), vec2(r.wanted)) : 0.f, float(r.lock[0]), float(r.lock[1]), b.hp}; fwrite(v, 4, 12, o);
        for (auto& M : R.world) { float q[12]; for (int col = 0; col < 4; col++) for (int row = 0; row < 3; row++) q[col * 3 + row] = M[col][row]; fwrite(q, 4, 12, o); }
      }
    }
  }
  fclose(o); return 0;
}
