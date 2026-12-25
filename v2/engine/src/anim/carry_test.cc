// Throws of all hundred pairs, on the real bodies: how much air is between thrower and load while he carries it, where it
// comes down and when, and whether a thrower who lies on his back lies on the floor.   python3 src/anim/test.py carry [-v]
#include "anim/director.h"
#include "anim/rigfile.h"
#include <cstdio>
#include <ctime>
#include <map>
extern "C" { void* state(); void reset(int, int, int, unsigned); void step(int, int); }
using namespace kb; using namespace kb::anim;
namespace {
const char* const kNames[10] = {"volt", "ronin", "halo", "titan", "viper", "echo", "frost", "anubis", "brass", "onyx"};
struct Sum { float air = 0, deep = 0, off = 0, back = 0, jerk = 0; double all = 0; int n = 0; std::string airAt, offAt, jerkAt; };
}
int main(int argc, char** argv) {
  const std::string dir = argc > 1 ? argv[1] : "assets/fighters"; const bool verbose = argc > 2; auto pack = slurp(dir + "/clips/shared.kba"); std::vector<Bone> bones[10]; std::vector<uint8_t> own[10]; Shell shell[10];
  for (int i = 0; i < 10; i++) { bones[i] = modelBones(dir + "/" + kNames[i] + ".kbm"); if (bones[i].empty()) { printf("no %s\n", kNames[i]); return 1; } own[i] = slurp(dir + "/clips/" + kNames[i] + ".kba"); auto sh = slurp(dir + "/clips/shell_" + kNames[i] + ".bin"); for (auto& [k, s] : shells(sh.data(), sh.size())) shell[i] = std::move(s); }
  Sum all[2]; int throws = 0; double cost = 0;
  for (int hurt = 0; hurt < 2; hurt++) for (int fits = 0; fits < 2; fits++) for (int p = 0; p < 10; p++) for (int c = 0; c < 10; c++) for (int side = 0; side < 2; side++) {
    Carry::fits = fits; Director d; d.shared(pack.data(), pack.size()); for (int s = 0; s < 2; s++) { int id = s ? c : p; if (!d.fighter(s, id, bones[id], own[id].empty() ? nullptr : own[id].data(), own[id].size())) return 1; d.shell(s, shell[id]); } d.reset(); Rig r[2]; r[0].set(bones[p]); r[1].set(bones[c]);
    ::reset(p, c, -1, 1); auto* g = static_cast<FightState*>(::state()); g->bot[0].x = -.6f; g->bot[1].x = .6f; if (hurt) g->parts[side].lead = g->parts[side].rear = 40; Match m; int foe = 0; m.step = [&](int k, FightState& s) { ::step(k, foe); memcpy(&s, ::state(), sizeof s); return true; }; FightState s0; memcpy(&s0, ::state(), sizeof s0); m.begin(s0, false);
    const int T = side, V = 1 - side, who = side ? c : p; const bool echo = who == 5 && !hurt;      // Halo holds him upright, Echo kicks him off at 14, Anubis never touches him
    Sum& w = all[fits]; Sum mine; vec3 last(0), step(0); int seen = 0;
    for (int t = 0; t < 70; t++) {
      const int k = t > 6 && t < 9 ? KeyGrab : 0; foe = side ? k : 0; m.events.clear(); m.tick(side ? 0 : k); auto t0 = std::clock(); d.frame({m, m.alpha(0), 1 / 60.f, m.time, std::span<const FightEvent>(m.events)}); if (fits) cost = std::max(cost, double(std::clock() - t0) / CLOCKS_PER_SEC); auto& b = m.now.bot[V]; if (b.action() != Thrown || m.now.freeze > 0) continue; const int f = int(b.frame); auto &A = d.result(T), &B = d.result(V); seen++;
      const vec3 hips = vec3(B.world[size_t(r[V].id[Hips])][3]); if (f > 1 && f <= 24) { vec3 v = hips - last; if (f > 2) if (float j = glm::length(v - step); j > mine.jerk) mine.jerk = j, mine.jerkAt = std::to_string(f); step = v; } last = hips;
      if (f == 24) mine.off = std::max(mine.off, std::fabs(d.report(V).x - m.now.bot[V].x) + std::fabs(d.report(V).y - m.now.bot[V].y));
      const Shell &sa = shell[side ? c : p], &sb = shell[side ? p : c]; float low = 9;
      auto world = [&](const Solve*, const Rig& R, const Result& W, int bone, vec3 q) { return vec3(W.world[size_t(bone)] * glm::inverse(trs(R.restT[size_t(bone)], R.restR[size_t(bone)])) * vec4(q, 1)); };
      if (f >= 9 && f <= (echo ? 13 : 15)) { float air = .25f; for (auto& q : sa.low) { vec3 x = world(nullptr, r[T], A, q.bone, q.p); if (f <= 13) low = std::min(low, x.y); for (auto& G : sb.grids) { size_t j = size_t(r[V].id[G.role]); air = std::min(air, G.at(vec3(trs(r[V].restT[j], r[V].restR[j]) * glm::inverse(B.world[j]) * vec4(x, 1)))); } }
        for (int h = 0; h < 2; h++) for (vec3 q : sa.hand[h]) { vec3 x = world(nullptr, r[T], A, r[T].id[HandL + h * kSide], q); for (auto& G : sb.grids) { size_t j = size_t(r[V].id[G.role]); air = std::min(air, G.at(vec3(trs(r[V].restT[j], r[V].restR[j]) * glm::inverse(B.world[j]) * vec4(x, 1)))); } }
        if (who != 7) mine.all += std::max(0.f, air); if (who != 7) mine.n++; if (who != 7 && air > mine.air) mine.air = air, mine.airAt = std::to_string(f); mine.deep = std::max(mine.deep, -air); if (f <= (echo ? 10 : 13) && f >= 9) mine.back = std::max(mine.back, std::fabs(low)); }
    }
    if (!seen) { printf("no throw: %s %s\n", kNames[p], kNames[c]); continue; } throws++; const std::string at = std::string(kNames[side ? c : p]) + " throws " + kNames[side ? p : c] + (hurt ? " without legs" : "");
    if (verbose && fits) printf("      %-34s air %3.0f mm at %-2s  deep %3.0f  above the floor %3.0f  turn %3.0f mm at %s\n", at.c_str(), mine.air * 1000, mine.airAt.c_str(), mine.deep * 1000, mine.back * 1000, mine.jerk * 1000, mine.jerkAt.c_str());
    w.all += mine.all; w.n += mine.n; if (mine.air > w.air) w.air = mine.air, w.airAt = at; w.deep = std::max(w.deep, mine.deep); if (mine.off > w.off) w.off = mine.off, w.offAt = at; if (const int id = side ? c : p; !hurt && id == 5) w.back = std::max(w.back, mine.back); if (mine.jerk > w.jerk) w.jerk = mine.jerk, w.jerkAt = at + " f" + mine.jerkAt;
  }
  for (int k = 0; k < 2; k++) printf("      %s  air %.0f mm at most (%s), mean %.1f; deepest %.0f; %.0f mm off at the slam; lies %.0f mm off the floor; sharpest change of way %.0f mm (%s)\n", k ? "fitted   " : "as it was", all[k].air * 1000, all[k].airAt.c_str(), all[k].all / std::max(1, all[k].n) * 1000, all[k].deep * 1000, all[k].off * 1000, all[k].back * 1000, all[k].jerk * 1000, all[k].jerkAt.c_str());
  const bool ok = throws == 800 && all[1].air < .11f && all[1].all / all[1].n < .01 && all[1].back < .02f && all[1].off < .003f; printf("%s  the load rests on the thrower and lands where and when it always did (%d throws, slowest frame %.2f ms native)\n", ok ? "ok  " : "FAIL", throws, cost * 1000); return !ok;
}
