// What bearing.h and Director::tip promise, on the real bodies. All hundred pairs: an uppercut never lays anybody flat in the air who then lands on his feet, the three acrobats
// go round once and never back, no shin or boot is inside the one who struck, everybody comes down upright. Gravity Well pulls the chest ahead of the boots and pushes it behind them.
// On one leg nobody stands still, and the boot he has does not wander.      python3 src/anim/test.py launch
#include "anim/director.h"
#include "anim/rigfile.h"
#include <cstdio>
#include <string>
extern "C" { void* state(); void reset(int, int, int, unsigned); void step(int, int); }
using namespace kb; using namespace kb::anim;
namespace {
const char* const kNames[10] = {"volt", "ronin", "halo", "titan", "viper", "echo", "frost", "anubis", "brass", "onyx"}; int failed = 0;
void check(bool ok, const char* name, const std::string& note) { printf("%s  %-62s %s\n", ok ? "ok  " : "FAIL", name, note.c_str()); failed += !ok; }
template <class... A> std::string str(const char* f, A... a) { char b[300]; snprintf(b, sizeof b, f, a...); return b; }
std::vector<Bone> bones[10]; std::vector<uint8_t> own[10], pack; Shell shell[10];
struct Bout {
  Director d; Match m; Rig r[2]; int id[2], keys = 0, foe = 0;
  Bout(int p, int c, float apart, int lost = 0) : id{p, c} {
    d.shared(pack.data(), pack.size()); for (int s = 0; s < 2; s++) { d.fighter(s, id[s], bones[id[s]], own[id[s]].empty() ? nullptr : own[id[s]].data(), own[id[s]].size()); d.shell(s, shell[id[s]]); r[s].set(bones[id[s]]); } d.reset();
    ::reset(p, c, -1, 1); auto* g = static_cast<FightState*>(::state()); g->bot[0].x = -apart / 2; g->bot[1].x = apart / 2; if (lost == 1) g->parts[1].lead = 40; if (lost == 2) g->parts[1].rear = 40; FightState s0 = *g; m.step = [this](int k, FightState& s) { ::step(k, foe); s = *static_cast<FightState*>(::state()); return true; }; m.begin(s0, false);
  }
  void tick(int k) { m.events.clear(); m.tick(k); d.frame({m, m.alpha(0), 1 / 60.f, m.time, std::span<const FightEvent>(m.events)}); }
  vec3 at(int s, int role) const { return vec3(d.result(s).world[size_t(r[s].id[role])][3]); }
  float inside() const {      // how deep a shin or a boot of the second one is in the trunk of the first
    float deep = 0; auto &A = d.result(0), &B = d.result(1); for (auto& q : shell[id[1]].low) { bool leg = false; for (int k : {ShinL, ShinR, FootL, FootR, ToeL, ToeR}) leg |= r[1].id[k] == q.bone; if (!leg) continue; const size_t b = size_t(q.bone); const vec3 x(B.world[b] * glm::inverse(trs(r[1].restT[b], r[1].restR[b])) * vec4(q.p, 1));
      for (auto& G : shell[id[0]].grids) { const size_t j = size_t(r[0].id[G.role]); deep = std::max(deep, -G.at(vec3(trs(r[0].restT[j], r[0].restR[j]) * glm::inverse(A.world[j]) * vec4(x, 1)))); } } return deep;
  }
};
}
int main(int argc, char** argv) {
  const std::string dir = argc > 1 ? argv[1] : "assets/fighters"; pack = slurp(dir + "/clips/shared.kba");
  for (int i = 0; i < 10; i++) { bones[i] = modelBones(dir + "/" + kNames[i] + ".kbm"); if (bones[i].empty()) return 1; own[i] = slurp(dir + "/clips/" + kNames[i] + ".kba"); auto sh = slurp(dir + "/clips/shell_" + kNames[i] + ".bin"); for (auto& [k, s] : shells(sh.data(), sh.size())) shell[i] = std::move(s); }
  float flat = 0, back = 0, deep = 0, end = 0, least = 9; std::string flatAt, backAt, deepAt, endAt; int flights = 0;
  for (int p = 0; p < 10; p++) for (int c = 0; c < 10; c++) for (float apart : {1.0f, 1.2f}) {
    Bout b(p, c, apart); const bool acrobat = c == 2 || c == 4 || c == 5; float was = 0, all = 0; bool flew = false; const std::string at = std::string(kNames[p]) + " throws up " + kNames[c];
    for (int t = 0; t < 80; t++) {
      b.tick(t == 3 ? KeyDown | KeyRight | KeyPunch : 0); auto& v = b.m.now.bot[1]; if (v.y <= 0) { if (flew) break; continue; } const vec3 up = b.at(1, Spine3) - b.at(1, Hips); const float a = glm::degrees(std::atan2(-up.x * v.face, up.y)); if (!flew) was = a, all = a, flew = true, flights++; float go = a - was; go -= 360 * std::round(go / 360); all += go; was = a;
      if (acrobat) { if (all > 40 && all < 330 && -go > back) back = -go, backAt = at; } else if (all > flat) flat = all, flatAt = at;
      if (const float x = b.inside(); x > deep) deep = x, deepAt = at + " " + std::to_string(t);
    }
    if (acrobat) least = std::min(least < 9 ? least : 1e9f, all); else if (std::fabs(all) > end) end = std::fabs(all), endAt = at;
  }
  check(flights == 200, "every uppercut takes him off his feet", str("%d flights", flights)); check(flat < 60, "who lands on his feet never lies flat in the air", str("leans %.0f degrees at most, %s", flat, flatAt.c_str()));
  check(least > 300 && back < 3, "an acrobat turns over once and never back", str("%.0f degrees at least, %.1f back %s", least, back, backAt.c_str())); check(end < 40, "he comes down upright", str("%.0f degrees at the last picture, %s", end, endAt.c_str())); check(deep < .03f, "no shin and no boot goes through the one who struck", str("%.0f mm, %s", deep * 1000, deepAt.c_str()));
  float pull = 9, push = -9; for (int c = 0; c < 10; c++) for (int way = 0; way < 2; way++) { Bout b(7, c, 2.4f); float sum = 0; int n = 0; for (int t = 0; t < 60; t++) { b.tick(t == 1 ? KeySpecial : t > 2 && t < 30 && way ? KeyLeft : 0); auto& v = b.m.now.bot[1]; if (v.action() == Hit && v.frame >= 3 && v.frame <= 6) sum += (b.at(1, Spine3).x - .5f * (b.at(1, FootL).x + b.at(1, FootR).x)) * v.face, n++; } if (!n) { check(false, "Gravity Well reaches him", kNames[c]); continue; } if (way) push = std::max(push, sum / float(n)); else pull = std::min(pull, sum / float(n)); }
  check(pull > .05f && push < -.05f, "pulled he hangs over his boots, pushed behind them", str("chest at least %.0f mm ahead, at least %.0f mm behind", pull * 1000, -push * 1000));
  float calm = 9, slip = 0, jump = 0; std::string calmAt, jumpAt; for (int c = 0; c < 10; c++) for (int lost = 1; lost < 3; lost++) { Bout b(0, c, 2.6f, lost); vec3 lo(9), hi(-9), was(0), foot0(0); const int stand = lost == 1 ? FootR : FootL; for (int t = 0; t < 240; t++) { b.tick(0); if (t < 30) { was = b.at(1, Head); foot0 = b.at(1, stand); continue; } const vec3 h = b.at(1, Head), f = b.at(1, stand); lo = glm::min(lo, h); hi = glm::max(hi, h); if (const float j = glm::length(h - was); j > jump) jump = j, jumpAt = kNames[c]; was = h; slip = std::max(slip, std::hypot(f.x - foot0.x, f.z - foot0.z)); } if (const float w = glm::length(hi - lo); w < calm) calm = w, calmAt = kNames[c]; }
  check(calm > .10f, "on one leg nobody stands still", str("the head moves over %.0f mm at least (%s)", calm * 1000, calmAt.c_str())); check(jump < .09f, "nor does he jerk", str("%.0f mm a tick at most (%s)", jump * 1000, jumpAt.c_str())); check(slip < .10f, "the boot he stands on stays where it is", str("%.0f mm", slip * 1000));
  printf(failed ? "%d failed\n" : "all passed\n", failed); return failed != 0;
}
