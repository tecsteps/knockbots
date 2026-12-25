// Blows that fall short in the rules must fall short in the picture: every strike of every robot from 5, 10 and 20 cm beyond
// its range, how close the metal of the striking limb comes to the body of the other one.   python3 src/anim/test.py miss [-v]
#include "anim/director.h"
#include "anim/rigfile.h"
#include <cstdio>
#include <map>
extern "C" { void* state(); void reset(int, int, int, unsigned); void step(int, int); }
using namespace kb; using namespace kb::anim;
namespace {
const char* const kNames[10] = {"volt", "ronin", "halo", "titan", "viper", "echo", "frost", "anubis", "brass", "onyx"};
struct Move { const char* name; int act, key; float reach; }; const Move kMoves[] = {{"jab", Jab, 16, 1.53f}, {"boot", Boot, 32, 1.89f}, {"throw", Throw, 64, 1.36f}, {"low", Low, 8 | 16, 1.42f}, {"sweep", Sweep, 8 | 32, 1.75f}, {"upper", Upper, 2 | 8 | 16, 1.32f}, {"signature", Signature, 256, 0}};
const float kSig[10] = {1.51f, 0, 1.35f, 0, 1.39f, 1.72f, 0, 0, 1.88f, 1.46f}, kFar[3] = {.05f, .10f, .20f};      // the waves are not blows
}
int main(int argc, char** argv) {
  const std::string dir = argc > 1 ? argv[1] : "assets/fighters"; const bool verbose = argc > 2; auto pack = slurp(dir + "/clips/shared.kba"); std::vector<Bone> bones[10]; std::vector<uint8_t> own[10]; Shell shell[10];
  for (int i = 0; i < 10; i++) { bones[i] = modelBones(dir + "/" + kNames[i] + ".kbm"); if (bones[i].empty()) return 1; own[i] = slurp(dir + "/clips/" + kNames[i] + ".kba"); auto sh = slurp(dir + "/clips/shell_" + kNames[i] + ".bin"); for (auto& [k, s] : shells(sh.data(), sh.size())) shell[i] = std::move(s); }
  int bad[2] = {}, n[2] = {}, touch[2] = {}, hits = 0; float least[2] = {9, 9}; std::string who[2];
  for (int on = 0; on < 2; on++) for (int p = 0; p < 10; p++) for (int c = 0; c < 10; c++) for (auto& M : kMoves) for (float far : kFar) {
    const float reach = M.act == Signature ? kSig[p] : M.reach; if (!reach) continue; Director::misses = on; Director d; d.shared(pack.data(), pack.size()); Rig r[2];
    for (int s = 0; s < 2; s++) { int id = s ? c : p; if (!d.fighter(s, id, bones[id], own[id].empty() ? nullptr : own[id].data(), own[id].size())) return 1; d.shell(s, shell[id]); r[s].set(bones[id]); } d.reset();
    ::reset(p, c, -1, 1); auto* g = static_cast<FightState*>(::state()); g->bot[0].x = -(reach + far) / 2; g->bot[1].x = (reach + far) / 2; Match m; m.step = [&](int k, FightState& s) { ::step(k, 0); memcpy(&s, ::state(), sizeof s); return true; }; FightState s0; memcpy(&s0, ::state(), sizeof s0); m.begin(s0, false);
    float gap = 9, when = 0; bool hit = false, in = false; for (int t = 0; t < 60; t++) {
      m.events.clear(); m.tick(t > 6 && t < 9 ? M.key : 0); d.frame({m, m.alpha(0), 1 / 60.f, m.time, std::span<const FightEvent>(m.events)}); for (auto& e : m.events) hit |= e.type == FightEvent::Hit || e.type == FightEvent::Blocked;
      auto& b = m.now.bot[0]; if (int(b.act) != M.act || m.now.bot[1].x - b.x < reach) continue; const MoveTiming T = moveTiming(M.act, p); if (b.frame < T.startup - 1 || b.frame > T.startup + T.active + 1) continue; in = true;
      auto points = [&](int side, bool limb) { std::vector<vec3> P; auto& W = d.result(side); auto& sh = shell[side ? c : p]; auto& R = r[side]; std::map<int, bool> take; for (int k = 0; k < Roles; k++) { const int q = k >= ClavicleR ? k - kSide : k; const bool arm = q == ForearmL || q == HandL, leg = q == ShinL || q == FootL || q == ToeL; if (limb ? arm || leg : !arm && q != KnuckleL) take[R.id[k]] = true; }
        for (auto& q : sh.low) if (take.count(q.bone)) P.push_back(vec3(W.world[size_t(q.bone)] * glm::inverse(trs(R.restT[size_t(q.bone)], R.restR[size_t(q.bone)])) * vec4(q.p, 1))); return P; };
      auto A = points(0, true), B = points(1, false);
      for (auto& x : A) { for (auto& y : B) if (float l = glm::length(x - y); l < gap) gap = l, when = b.frame; for (auto& G : shell[c].grids) { size_t j = size_t(r[1].id[G.role]); float l = G.at(vec3(trs(r[1].restT[j], r[1].restR[j]) * glm::inverse(d.result(1).world[j]) * vec4(x, 1))); if (l < .24f && l < gap) gap = l, when = b.frame; } }
    }
    if (hit) { hits++; continue; } if (!in) continue; n[on]++; bad[on] += gap < .15f; touch[on] += gap < .03f; const std::string at = std::string(kNames[p]) + " " + M.name + " +" + std::to_string(int(far * 100 + .5f)) + " " + kNames[c]; if (gap < least[on]) least[on] = gap, who[on] = at;
    if (verbose && on && gap < .15f) printf("L %-34s %4.0f mm at %.0f\n", at.c_str(), gap * 1000, when);
  }
  for (int k = 0; k < 2; k++) printf("      %s  %d blows beyond their range: %d touch (under 3 cm), %d stop less than 15 cm away, least %.0f mm (%s)\n", k ? "stopped  " : "as it was", n[k], touch[k], bad[k], least[k] * 1000, who[k].c_str());
  const bool ok = n[1] > 600 && !touch[1] && bad[1] * 20 < n[1]; printf("%s  a blow that misses in the rules misses in the picture (%d landed)\n", ok ? "ok  " : "FAIL", hits); return !ok;
}
