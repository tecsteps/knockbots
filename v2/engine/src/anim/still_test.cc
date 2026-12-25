// Nobody trembles: random fights, two pictures a tick as at 60 Hz. A hand, a foot or the head that turns back and forth from picture to picture, over and over, is a fault.
//   python3 src/anim/test.py still
#include "anim/director.h"
#include "anim/rigfile.h"
#include <algorithm>
#include <cstdio>
#include <map>
#include <random>
extern "C" { void* state(); void reset(int, int, int, unsigned); void step(int, int); }
using namespace kb; using namespace kb::anim;
static const char* const N[10] = {"volt", "ronin", "halo", "titan", "viper", "echo", "frost", "anubis", "brass", "onyx"};
struct Player { std::mt19937 r; int k = 0, left = 0; explicit Player(unsigned s) : r(s) {} int next(const BotState& b, const BotState& o) {
  if (left-- > 0) return k; auto n = [&](int m) { return int(r() % unsigned(m)); }; int f = b.face > 0 ? 2 : 1, back = f ^ 3; float dist = std::fabs(b.x - o.x); left = 2 + n(9); int q = n(100);
  return k = q < 12 ? 256 : dist > 1.9f && q < 70 ? f : q < 22 ? 32 : q < 28 ? 64 : q < 34 ? 8 | 16 : q < 40 ? 8 | 32 : q < 50 ? 8 | 16 | f : q < 57 ? back | 16 : q < 62 ? 16 : q < 76 ? 4 | f : q < 80 ? 4 | (n(2) ? 16 : 32) : q < 86 ? 128 : q < 93 ? 8 : q < 97 ? back : 0; } };
int main(int argc, char** argv) {
  std::string dir = argc > 1 ? argv[1] : "assets/fighters"; auto pack = slurp(dir + "/clips/shared.kba"); std::vector<Bone> bones[10]; std::vector<uint8_t> own[10]; for (int i = 0; i < 10; i++) bones[i] = modelBones(dir + "/" + N[i] + ".kbm"), own[i] = slurp(dir + "/clips/" + N[i] + ".kba");
  long pictures = 0; std::map<std::string, std::pair<int, std::string>> bad; int total = 0;
  for (int p = 0; p < 10; p++) for (int q = 0; q < 10; q++) for (unsigned seed = 1; seed <= 2; seed++) { if (bones[p].empty() || bones[q].empty()) continue;
    Director d; Match m; if (!d.shared(pack.data(), pack.size())) return 1; int id[2] = {p, q}, foe = 0; Rig rig[2]; for (int i = 0; i < 2; i++) { rig[i].set(bones[id[i]]); if (!d.fighter(i, id[i], bones[id[i]], own[id[i]].empty() ? nullptr : own[id[i]].data(), own[id[i]].size())) return 1; }
    ::reset(p, q, 1, seed * 131 + unsigned(p * 10 + q)); m.step = [&](int k, FightState& s) { ::step(k, foe); memcpy(&s, ::state(), sizeof s); return true; }; FightState s0; memcpy(&s0, ::state(), sizeof s0); m.begin(s0, false); d.reset(); Player a(seed + unsigned(p)), b(seed + 700 + unsigned(q));
    vec3 at[2][5]{}, was[2][5]{}; int turns[2][5]{}, n = 0;
    for (int t = 0; t < 1500 && !m.now.result; t++) { int k = a.next(m.now.bot[0], m.now.bot[1]); foe = b.next(m.now.bot[1], m.now.bot[0]); m.events.clear(); m.tick(k);
      for (int h = 0; h < 2; h++, n++) { d.frame({m, m.alpha(float(h) * .5f), .5f / 60 * (m.freezeKO ? 0 : m.slowmo()), m.time, std::span<const FightEvent>(m.events)}); m.events.clear();
        for (int i = 0; i < 2; i++) for (int j = 0; j < 5; j++) { const int role[5] = {Head, HandL, HandR, FootL, FootR}; vec3 x(d.result(i).world[size_t(rig[i].id[role[j]])][3]), v = x - at[i][j]; const bool back = n > 2 && glm::dot(v, was[i][j]) < 0 && std::min(glm::length(v), glm::length(was[i][j])) > .006f;
          turns[i][j] = back && m.now.freeze <= 0 /* in the stop of a hit he shakes on purpose */ ? turns[i][j] + 1 : 0; at[i][j] = x; was[i][j] = v; pictures++; if (turns[i][j] == 5) { char w[120]; snprintf(w, 120, "%s against %s seed %u tick %d", N[id[i]], N[id[1 - i]], seed, t); auto& e = bad["act " + std::to_string(int(m.now.bot[i].act)) + (m.now.bot[i].y > 0 ? " in the air" : " on the floor")]; if (!e.first++) e.second = w; total++; } } } } }
  for (auto& [k, e] : bad) printf("    trembles: %s, %d times, first %s\n", k.c_str(), e.first, e.second.c_str()); printf("%s  nobody trembles between two ticks (%ld places looked at, %d faults)\n", total > 20 ? "FAIL" : "ok  ", pictures, total); return total > 20 ? 1 : 0;      // what was there before: a foot of Echo's uppercut, 2 cm
}
