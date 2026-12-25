// Forearms in the robot's own body: every robot, random fights of fight.cpp, two directors on the same match, one of them without the layers for arms and floor.
// Measured on the real metal: 8 mm distance field of trunk and hips, 400 points per arm.   python3 src/anim/test.py arms [-v]
#include "anim/director.h"
#include "anim/shellcook.h"
#include <cstdio>
#include <map>
#include <memory>
#include <random>
#include <cstdlib>
extern "C" { void* state(); void reset(int, int, int, unsigned); void step(int, int); }
using namespace kb; using namespace kb::anim;
namespace {
const char* const kNames[10] = {"volt", "ronin", "halo", "titan", "viper", "echo", "frost", "anubis", "brass", "onyx"};
struct Player { std::mt19937 r; int k = 0, left = 0; explicit Player(unsigned s) : r(s) {} int next(const BotState& b, const BotState& o) {
  if (left-- > 0) return k; auto n = [&](int m) { return int(r() % unsigned(m)); }; int f = b.face > 0 ? 2 : 1, back = f ^ 3; float dist = std::fabs(b.x - o.x); left = 2 + n(9); int q = n(100);
  return k = dist > 1.7f && q < 70 ? f : q < 14 ? 16 : q < 24 ? 32 : q < 33 ? 64 : q < 39 ? 8 | 16 : q < 45 ? 8 | 32 : q < 53 ? 8 | 16 | f : q < 58 ? back | 32 : q < 64 ? back | 16 : q < 69 ? 128 | 16 : q < 75 ? 256 : q < 79 ? 4 : q < 83 ? 4 | f : q < 92 ? 128 : 0; } };
struct Body { cookshell::Mesh m; std::vector<std::pair<int, cookshell::Field>> f; std::vector<vec3> fore[2], hand[2]; Shell shell; };
struct Row { float before = 0, after = 0, handB = 0, handA = 0, moved = 0; int n = 0, contacts = 0; double sum0 = 0, sum1 = 0, turned = 0; std::string when; };
}
int main(int argc, char** argv) {
  const std::string dir = argc > 1 ? argv[1] : "assets/fighters"; const bool verbose = argc > 2; auto pack = slurp(dir + "/clips/shared.kba"); std::map<std::string, Shell> S; for (auto* n : kNames) { auto sh = slurp(dir + "/clips/shell_" + n + ".bin"); for (auto& [k, s] : shells(sh.data(), sh.size())) S[k] = std::move(s); } const char* only = getenv("KB_ONLY"); const int seeds = getenv("KB_SEEDS") ? atoi(getenv("KB_SEEDS")) : 4;
  std::map<int, std::unique_ptr<Body>> B; std::map<int, std::vector<uint8_t>> own; for (int i = 0; i < 10; i++) { auto b = std::make_unique<Body>(); if (!cookshell::read(dir + "/" + kNames[i] + ".kbm", b->m)) continue; for (int r : {Spine3, Spine2, Hips}) if (auto f = cookshell::field(b->m, r); !f.d.empty()) b->f.push_back({r, std::move(f)}); for (int s = 0; s < 2; s++) b->fore[s] = cookshell::metal(b->m, s, false, 260), b->hand[s] = cookshell::metal(b->m, s, true, 140); b->shell = S[kNames[i]]; own[i] = slurp(dir + "/clips/" + kNames[i] + ".kba"); B[i] = std::move(b); }
  bool ok = true; float worstMove = 0, worstBone = 0, fast0 = 0, fast1 = 0; std::string fastAt; double all0 = 0, all1 = 0; int frames = 0; std::clock_t cost = 0;
  for (auto& [p, body] : B) {
    if (only && std::string(only).find(kNames[p]) == std::string::npos) continue; std::map<std::string, Row> R; std::vector<int> foes; for (auto& [c, x] : B) foes.push_back(c);
    for (int seed = 1; seed <= seeds; seed++) for (int c : {foes[size_t(seed) % foes.size()], foes[size_t(seed * 3 + p) % foes.size()]}) {
      Director d[2]; for (int q = 0; q < 2; q++) { if (!d[q].shared(pack.data(), pack.size())) return 1; for (int s = 0; s < 2; s++) { int id = s ? c : p; auto& o = own[id]; if (!d[q].fighter(s, id, B[id]->m.bones, o.empty() ? nullptr : o.data(), o.size())) return 1; d[q].shell(s, B[id]->shell); } d[q].plain = !q; d[q].reset(); }
      Match m; int foe = 0; ::reset(p, c, 1, unsigned(seed * 131 + p * 10 + c)); m.step = [&](int k, FightState& s) { ::step(k, foe); memcpy(&s, ::state(), sizeof s); return true; }; FightState s0; memcpy(&s0, ::state(), sizeof s0); m.begin(s0, false); Player a{unsigned(seed)}, b{unsigned(seed) + 500u}; const Rig& r = body->m.rig; vec3 last[2][2]{}; int quiet = 0; float face = 0;
      for (int t = 0; t < 3000 && !m.over; t++) {
        m.now.bot[0].hp = std::max(m.now.bot[0].hp, 60.f); int keys = a.next(m.now.bot[0], m.now.bot[1]); foe = b.next(m.now.bot[1], m.now.bot[0]); m.events.clear(); m.tick(keys); float k = m.freezeKO ? 0 : m.slowmo(); View v{m, m.alpha(0), 1 / 60.f * k, m.time, std::span<const FightEvent>(m.events)}; d[0].frame(v); auto c0 = std::clock(); d[1].frame(v); cost += std::clock() - c0; auto& me = m.now.bot[0]; const int act = int(me.act); if (act == KO || act == Win || m.delay > 0) continue; frames++;
        if (me.face != face) quiet = 0; face = me.face; quiet++; const auto& rep = d[1].report(0); const bool mirrored = false; (void)mirrored;
        for (int h = 0; h < 2; h++) {
          if ((h ? m.now.wear[0].right : m.now.wear[0].left) >= 28) continue; const int o = h * kSide; float fore[2], hand[2]; vec3 elbow[2], wrist[2];
          for (int q = 0; q < 2; q++) { auto& W = d[q].result(0).world; auto depth = [&](const std::vector<vec3>& pts, int bone) { float deep = 0; const size_t j = size_t(r.id[bone]); const mat4 A = W[j] * glm::inverse(trs(r.restT[j], r.restR[j])); for (auto& [role, f] : body->f) { const size_t g = size_t(r.id[role]); const mat4 T = trs(r.restT[g], r.restR[g]) * glm::inverse(W[g]) * A; for (vec3 x : pts) deep = std::max(deep, -f.at(vec3(T * vec4(x, 1)))); } return deep; }; fore[q] = depth(body->fore[h], ForearmL + o); hand[q] = depth(body->hand[h], HandL + o); elbow[q] = vec3(W[size_t(r.id[ForearmL + o])][3]); wrist[q] = vec3(W[size_t(r.id[HandL + o])][3]); }
          std::string clip = d[1].clipName(0, rep.clip) + (h ? " R" : " L"); auto& w = R[clip]; w.n++; if (fore[1] > w.after) { auto& W = d[1].result(0).world; const size_t j = size_t(r.id[ForearmL + o]); const mat4 A = W[j] * glm::inverse(trs(r.restT[j], r.restR[j])); auto coarse = [&](const std::vector<vec3>& pts) { float deep = 0; for (auto& G : body->shell.grids) { const size_t g = size_t(r.id[G.role]); const mat4 T = trs(r.restT[g], r.restR[g]) * glm::inverse(W[g]) * A; for (vec3 x : pts) deep = std::max(deep, -G.at(vec3(T * vec4(x, 1)))); } return deep; }; auto& C = d[1].clearing(0, h); char b[200]; snprintf(b, sizeof b, "s%d c%d t%d f%.2f act%d: before %.0f, coarse44 %.0f coarse260 %.0f, swing %.2f push %.0f hold %.2f saw %.0f", seed, c, t, rep.t, act, fore[0] * 1000, coarse(body->shell.fore[h]) * 1000, coarse(body->fore[h]) * 1000, C.swing, glm::length(C.push) * 1000, C.held, C.saw * 1000); w.when = b; } w.before = std::max(w.before, fore[0]); w.after = std::max(w.after, fore[1]); w.handB = std::max(w.handB, hand[0]); w.handA = std::max(w.handA, hand[1]); w.sum0 += fore[0]; w.sum1 += fore[1]; w.turned += std::fabs(d[1].clearing(0, h).swing); all0 += fore[0]; all1 += fore[1];
          if (rep.contact) { float e = glm::distance(vec3(rep.effector.x, rep.effector.y, rep.effector.z), d[0].report(0).effector); w.contacts++; worstMove = std::max(worstMove, e); const size_t hip = size_t(r.id[Hips]); float x = glm::distance(wrist[0] - vec3(d[0].result(0).world[hip][3]), wrist[1] - vec3(d[1].result(0).world[hip][3]));  // against the hips: the floor layer may lift the whole body
            vec3 tip(rep.x + me.face * rep.effector.x, rep.y + rep.effector.y, rep.effector.z); if (glm::distance(tip, wrist[1]) < .24f * r.hipHeight / .92f) w.moved = std::max(w.moved, x); }
          for (int q = 0; q < 2; q++) { if (quiet > 1 && t > 0 && rep.clip >= 0) { float s = glm::distance(elbow[q], last[q][h]); float& f = q ? fast1 : fast0; if (s > f) { f = s; if (q) fastAt = std::string(kNames[p]) + " " + clip + " tick " + std::to_string(t); } } last[q][h] = elbow[q]; }
          worstBone = std::max(worstBone, std::fabs(glm::distance(elbow[1], wrist[1]) - glm::distance(elbow[0], wrist[0])));
        }
      }
    }
    float b0 = 0, b1 = 0; std::string at; for (auto& [n, w] : R) { b0 = std::max(b0, w.before); if (w.after > b1) b1 = w.after, at = n; ok &= w.moved < .003f; } printf("%-7s forearm in the body: worst %3.0f -> %3.0f mm (%s)\n", kNames[p], b0 * 1000, b1 * 1000, at.c_str());
    std::vector<std::pair<float, std::string>> L; for (auto& [n, w] : R) L.push_back({w.before, n}); std::sort(L.rbegin(), L.rend()); for (size_t i = 0; i < L.size() && i < (verbose ? 60 : 12); i++) { auto& w = R[L[i].second]; if (w.before < .012f && w.after < .02f) continue; printf("    %-26s forearm %3.0f -> %3.0f mm, mean %4.1f -> %4.1f   hand %3.0f -> %3.0f   contacts %d, hitting hand moved %.1f mm, elbow turned %.0f deg\n", L[i].second.c_str(), w.before * 1000, w.after * 1000, w.sum0 / w.n * 1000, w.sum1 / w.n * 1000, w.handB * 1000, w.handA * 1000, w.contacts, w.moved * 1000, w.turned / w.n * 57.3); if (verbose) printf("        %s\n", w.when.c_str()); }
  }
  printf("%d frames, mean depth %.1f -> %.1f mm; report at contact differs %.2f mm; forearm length differs %.3f mm; fastest elbow %.0f -> %.0f mm per tick (%s); %.0f us per picture for both robots\n", frames, all0 / frames * 500, all1 / frames * 500, worstMove * 1000, worstBone * 1000, fast0 * 1000, fast1 * 1000, fastAt.c_str(), double(cost) / CLOCKS_PER_SEC / std::max(1, frames) * 1e6);
  ok &= worstMove < .001f; printf("%s  arms stay out of the body, hitting hands stay where they were\n", ok ? "ok  " : "FAIL"); return ok ? 0 : 1;
}
