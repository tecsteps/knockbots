// Jumping over the other one: how deep the boots of the jumper go through him, for all pairs, with and without drawing them up.
// python3 src/anim/test.py over
#include "anim/director.h"
#include "anim/rigfile.h"
#include <cstdio>
#include <map>
extern "C" { void* state(); void reset(int, int, int, unsigned); void step(int, int); }
using namespace kb; using namespace kb::anim;
namespace {
const char* const kNames[10] = {"volt", "ronin", "halo", "titan", "viper", "echo", "frost", "anubis", "brass", "onyx"};
}
int main(int argc, char** argv) {
  const std::string dir = argc > 1 ? argv[1] : "assets/fighters"; const bool verbose = argc > 2; auto pack = slurp(dir + "/clips/shared.kba"); std::vector<Bone> bones[10]; std::vector<uint8_t> own[10]; Shell shell[10];
  for (int i = 0; i < 10; i++) { bones[i] = modelBones(dir + "/" + kNames[i] + ".kbm"); if (bones[i].empty()) return 1; own[i] = slurp(dir + "/clips/" + kNames[i] + ".kba"); auto sh = slurp(dir + "/clips/shell_" + kNames[i] + ".bin"); for (auto& [k, s] : shells(sh.data(), sh.size())) shell[i] = std::move(s); }
  double deep[2] = {}; int n[2] = {}, in[2] = {}; float jerk[2] = {};
  for (int on = 0; on < 2; on++) for (int p = 0; p < 10; p++) for (int c = 0; c < 10; c++) for (float apart : {1.0f, 1.4f, 1.9f}) {
    Director::clears = on; Director d; d.shared(pack.data(), pack.size()); Rig r[2]; for (int s = 0; s < 2; s++) { int id = s ? c : p; if (!d.fighter(s, id, bones[id], own[id].empty() ? nullptr : own[id].data(), own[id].size())) return 1; d.shell(s, shell[id]); r[s].set(bones[id]); } d.reset();
    ::reset(p, c, -1, 1); auto* g = static_cast<FightState*>(::state()); g->bot[0].x = -apart / 2; g->bot[1].x = apart / 2; Match m; m.step = [&](int k, FightState& s) { ::step(k, 0); memcpy(&s, ::state(), sizeof s); return true; }; FightState s0; memcpy(&s0, ::state(), sizeof s0); m.begin(s0, false); vec3 last[2], step[2]; int seen = 0;
    for (int t = 0; t < 60; t++) {
      m.events.clear(); m.tick(t > 6 && t < 24 ? 2 | (t < 9 ? 4 : 0) : 0); d.frame({m, m.alpha(0), 1 / 60.f, m.time, std::span<const FightEvent>(m.events)}); if (m.now.bot[0].action() != Air) { seen = 0; continue; } seen++;
      auto &A = d.result(0), &B = d.result(1); n[on]++; float worst = 0; for (auto& q : shell[p].low) { bool foot = false; for (int k : {FootL, FootR, ToeL, ToeR}) foot |= r[0].id[k] == q.bone; if (!foot) continue; const vec3 x(A.world[size_t(q.bone)] * glm::inverse(trs(r[0].restT[size_t(q.bone)], r[0].restR[size_t(q.bone)])) * vec4(q.p, 1)); for (auto& G : shell[c].grids) { size_t j = size_t(r[1].id[G.role]); worst = std::max(worst, -G.at(vec3(trs(r[1].restT[j], r[1].restR[j]) * glm::inverse(B.world[j]) * vec4(x, 1)))); } }
      deep[on] += worst; in[on] += worst > .03f; for (int f = 0; f < 2; f++) { const vec3 x = vec3(A.world[size_t(r[0].id[FootL + f * kSide])][3]); if (seen > 2) jerk[on] = std::max(jerk[on], glm::length(x - last[f] - step[f])); step[f] = x - last[f]; last[f] = x; }
    }
  }
  for (int k = 0; k < 2; k++) printf("      %s  %d of %d frames with a boot more than 3 cm inside the other body, mean depth %.1f mm, sharpest change of a foot's way %.0f mm\n", k ? "drawn up " : "as it was", in[k], n[k], deep[k] / std::max(1, n[k]) * 1000, jerk[k] * 1000);
  const bool ok = in[1] * 2 < in[0]; printf("%s  the boots go over him, not through him\n", ok ? "ok  " : "FAIL"); return !ok;
}
