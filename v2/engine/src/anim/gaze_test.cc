// How far everybody looks past the opponent's head: random fights of fight.cpp with every robot that is there, no GPU.
//   python3 src/anim/test.py gaze
#include "anim/director.h"
#include "anim/rigfile.h"
#include <algorithm>
#include <cstdio>
#include <map>
#include <random>
extern "C" { void* state(); void reset(int, int, int, unsigned); void step(int, int); }
using namespace kb; using namespace kb::anim;
namespace {
const char* const kNames[10] = {"volt", "ronin", "halo", "titan", "viper", "echo", "frost", "anubis", "brass", "onyx"};
struct Player { std::mt19937 r; int k = 0, left = 0; explicit Player(unsigned s) : r(s) {} int next(const BotState& b, const BotState& o) {
  if (left-- > 0) return k; auto n = [&](int m) { return int(r() % unsigned(m)); }; int f = b.face > 0 ? 2 : 1, back = f ^ 3; float dist = std::fabs(b.x - o.x); left = 2 + n(9); int q = n(100);
  if (q < 10) { left += 14; return k = 8; } if (q < 16) return k = 4 | f; if (q < 20) return k = 4; if (q < 30) { left += 10; return k = 0; } if (q < 36) return k = back;
  return k = dist > 1.6f && q < 75 ? f : q < 48 ? 16 : q < 58 ? 32 : q < 64 ? 64 : q < 70 ? 8 | 32 : q < 76 ? 8 | 16 : q < 86 ? 128 : q < 90 ? 256 : 0; } };
struct Set { std::vector<float> up, all; void add(float p, float a) { up.push_back(p); all.push_back(a); } static float at(std::vector<float> v, float q) { if (v.empty()) return 0; size_t k = size_t(q * float(v.size() - 1)); std::nth_element(v.begin(), v.begin() + long(k), v.end()); return v[k]; } };
}
int main(int argc, char** argv) {
  std::string dir = argc > 1 ? argv[1] : "assets/fighters"; auto pack = slurp(dir + "/clips/shared.kba"); std::vector<int> who; std::vector<Bone> bones[10]; std::vector<uint8_t> own[10];
  for (int i = 0; i < 10; i++) if (bones[i] = modelBones(dir + "/" + kNames[i] + ".kbm"); !bones[i].empty()) who.push_back(i), own[i] = slurp(dir + "/clips/" + kNames[i] + ".kba");
  std::map<int, std::map<std::string, Set>> R; std::map<std::string, Set> A; float fastest = 0, flip = 0; std::string where; int frames = 0; double turned = 0; std::string when; bool bad = false;
  for (int p : who) for (int c : who) for (unsigned seed = 1; seed <= 3; seed++) {
    Director d; Match m; if (!d.shared(pack.data(), pack.size())) return 1; int foe = 0, keys = 0; for (int s = 0; s < 2; s++) { int id = s ? c : p; if (!d.fighter(s, id, bones[id], own[id].empty() ? nullptr : own[id].data(), own[id].size())) return 1; }
    ::reset(p, c, 1, seed * 31 + unsigned(p * 10 + c)); m.step = [&](int k, FightState& s) { ::step(k, foe); memcpy(&s, ::state(), sizeof s); return true; }; FightState s0; memcpy(&s0, ::state(), sizeof s0); m.begin(s0, false); d.reset(); Player a(seed), b(seed + 500); Rig rig[2]; rig[0].set(bones[p]); rig[1].set(bones[c]);
    int since[2] = {}, act[2] = {-1, -1}, face[2] = {}; vec3 last[2]{}; bool had[2] = {}; mat3 neck[2]; int aloft[2] = {};
    for (int t = 0; t < 3600 && !m.over; t++) {
      keys = a.next(m.now.bot[0], m.now.bot[1]); foe = b.next(m.now.bot[1], m.now.bot[0]); m.events.clear(); m.tick(keys); float k = m.freezeKO ? 0 : m.slowmo(); d.frame({m, m.alpha(0), 1 / 60.f * k, m.time, std::span<const FightEvent>(m.events)});
      vec3 joint[2], fwd[2], up[2], skull[2]; for (int i = 0; i < 2; i++) { auto& W = d.result(i).world[size_t(rig[i].id[Head])]; joint[i] = vec3(W[3]); float f = m.now.bot[i].face < 0 ? -1.f : 1.f; mat3 w(W); w[0].x *= f; w[1].x *= f; w[2].x *= f; mat3 D = w * glm::transpose(glm::mat3_cast(rig[i].restR[size_t(rig[i].id[Head])])); fwd[i] = D * vec3(1, 0, 0); up[i] = D * vec3(0, 1, 0); fwd[i].x *= f; up[i].x *= f; float z = rig[i].hipHeight / .92f; skull[i] = joint[i] + up[i] * (.11f * z) + fwd[i] * (.03f * z); }
      for (int i = 0; i < 2; i++) {      // off his feet, up to head over heels: the head stays with the body and never flips round on the neck
        auto& W = d.result(i).world; const mat3 h(W[size_t(rig[i].id[Head])]), n = glm::transpose(mat3(W[size_t(rig[i].id[Spine3])])) * h; auto& me = m.now.bot[i]; aloft[i] = me.y > 0 && int(me.act) == Air && !m.now.result && int(me.face) == face[i] ? aloft[i] + 1 : 0;
        if (aloft[i] > 1) { const mat3 D = n * glm::transpose(neck[i]); const float v = std::acos(std::clamp((D[0][0] + D[1][1] + D[2][2] - 1) / 2, -1.f, 1.f)); if (v > flip) flip = v, where = std::string(kNames[i ? c : p]) + " against " + kNames[i ? p : c] + " seed " + std::to_string(seed) + " tick " + std::to_string(t); } neck[i] = n;
      }
      for (int i = 0; i < 2; i++) {
        auto &me = m.now.bot[i], &o = m.now.bot[1 - i]; int x = int(me.act), y = int(o.act); if (x != act[i] || int(me.face) != face[i]) since[i] = 0; act[i] = x; face[i] = int(me.face); since[i]++; for (float v : {fwd[i].x, fwd[i].y, fwd[i].z}) bad |= !std::isfinite(v);
        if (had[i] && since[i] > 14 && x <= Block) { float v = std::acos(std::clamp(glm::dot(fwd[i], last[i]), -1.f, 1.f)); if (v > fastest) fastest = v, when = std::string(kNames[i ? c : p]) + " tick " + std::to_string(t) + " act " + std::to_string(x) + " foe " + std::to_string(y); } last[i] = fwd[i]; had[i] = true;
        if (m.delay > 0 || m.now.result || !(x == Idle || x == Walk || x == Air || x == Duck || x == Block) || since[i] < 8) continue;
        vec3 to = skull[1 - i] - (joint[i] + up[i] * .11f + fwd[i] * .10f); float yaw = std::atan2(fwd[i].z, std::fabs(fwd[i].x)), pitch = glm::degrees(std::asin(std::clamp(fwd[i].y, -1.f, 1.f)) - std::atan2(to.y, std::hypot(to.x, to.z))), all = glm::degrees(std::acos(std::clamp(glm::dot(fwd[i], glm::normalize(to)), -1.f, 1.f))); (void)yaw;
        std::string how = y == Duck || y == Low || y == Sweep ? "low" : y == Air || y == Dive || y == AirJab ? "jumps" : y == Thrown || y == Tripped || y == KO ? "down" : "stands"; R[i ? c : p][how].add(pitch, all); A[how].add(pitch, all); frames++;
      }
    }
  }
  printf("%d looks. Per robot and what the opponent does: up(+)/down past his head, half of the time; whole angle half of the time and 9 of 10 times (degrees)\n", frames);
  auto line = [&](const char* n, std::map<std::string, Set>& M) { printf("%-7s", n); for (const char* h : {"stands", "low", "jumps", "down"}) { auto& s = M[h]; printf("  %s %+4.0f %3.0f %3.0f (%d)", h, Set::at(s.up, .5f), Set::at(s.all, .5f), Set::at(s.all, .9f), int(s.up.size())); } printf("\n"); };
  for (int i : who) line(kNames[i], R[i]); line("all", A); printf("fastest turn of a head in a calm pose: %.0f degrees per tick, %s\n", glm::degrees(fastest), when.c_str()); (void)turned; printf("fastest turn of a head against the chest in the air: %.0f degrees per tick, %s\n", glm::degrees(flip), where.c_str());
  float low = Set::at(A["low"].all, .5f), stand = Set::at(A["stands"].all, .5f); bool ok = !bad && low < 10 && stand < 8 && flip < glm::radians(45.f) /* the dip before a jump alone turns it by 34 */; printf("%s  everybody looks at the opponent's head\n", ok ? "ok  " : "FAIL"); return ok ? 0 : 1;
}
