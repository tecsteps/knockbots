// The 36 cases of the ten signature moves, and Viper's way through chosen late, each on both sides, in the middle and at the wall: the picture does not tremble while a pose is held,
// no joint and no body jumps, everybody looks where the rules say, and after a change of side both face each other again.
//   python3 src/anim/test.py sig        -v prints every case
#include "anim/director.h"
#include "anim/rigfile.h"
#include <cstdio>
#include <cstdlib>
extern "C" { void* state(); int case_count(); const char* case_name(int); int case_robot(int); void case_begin(int i, int side, int wall); void case_step(int t); int late_count(); int late_frame(int); int late_case(); }
using namespace kb; using namespace kb::anim;
namespace {
int failed = 0; const char* const kNames[10] = {"volt", "ronin", "halo", "titan", "viper", "echo", "frost", "anubis", "brass", "onyx"};
void check(bool ok, const char* name, const std::string& note) { printf("%s  %-62s %s\n", ok ? "ok  " : "FAIL", name, note.c_str()); failed += !ok; }
template <class... A> std::string str(const char* f, A... a) { char b[400]; snprintf(b, sizeof b, f, a...); return b; }
struct Worst { float v = 0; std::string where; void see(float x, const std::string& w) { if (x > v) v = x, where = w; } };
}
int main(int argc, char** argv) {
  const std::string dir = argc > 1 ? argv[1] : "assets/fighters"; const bool verbose = argc > 2; auto pack = slurp(dir + "/clips/shared.kba"); std::vector<Bone> bones[10]; std::vector<uint8_t> own[10]; Shell shell[10];
  for (int i = 0; i < 10; i++) { bones[i] = modelBones(dir + "/" + kNames[i] + ".kbm"); if (bones[i].empty()) return 1; own[i] = slurp(dir + "/clips/" + kNames[i] + ".kba"); auto sh = slurp(dir + "/clips/shell_" + kNames[i] + ".bin"); for (auto& [k, s] : shells(sh.data(), sh.size())) shell[i] = std::move(s); }
  constexpr int kSub = 4;      // pictures a tick
  Worst shaky, joint, body, frame, frameAll, more; float plain = 0, viperPlain = 0; int held = 0, wrong = 0, sides = 0, missed = 0, runs = 0, away = 0; std::string wrongAt, awayAt; const char* only = getenv("CASE");
  for (int c = 0; c < case_count() + late_count(); c++) for (int me = 0; me < 2; me++) for (int wall = 0; wall < 2; wall++) {
    const bool later = c >= case_count(); const std::string slug = later ? str("%s, chosen at frame %d", case_name(late_case()), late_frame(c - case_count())) : case_name(c);
    if (only && slug.find(only) == std::string::npos) continue; case_begin(c, me, wall); runs++;
    FightState s0; memcpy(&s0, ::state(), sizeof s0); const std::string run = str("%s %s%s", slug.c_str(), me ? "right" : "left", wall ? " wall" : ""); const int ids[2] = {int(s0.bot[0].type), int(s0.bot[1].type)};
    Director d; d.shared(pack.data(), pack.size()); Rig r[2]; for (int s = 0; s < 2; s++) { const int id = ids[s]; if (!d.fighter(s, id, bones[id], own[id].empty() ? nullptr : own[id].data(), own[id].size())) return 1; d.shell(s, shell[id]); r[s].set(bones[id]); } d.reset();
    int t = 0; Match m; m.step = [&](int, FightState& s) { case_step(t); memcpy(&s, ::state(), sizeof s); return true; }; m.begin(s0, false); m.delay = 0;
    std::vector<vec3> last[2], move[2]; float chest0[2] = {}; const auto chest = [&](int s) { const size_t q = size_t(r[s].id[Spine3]); return glm::normalize(mat3(d.result(s).world[q]) * (glm::conjugate(r[s].restR[q]) * vec3(1, 0, 0))).x; }; float x[2] = {}, was[2] = {-1, -1}; int act[2] = {-1, -1}, still[2] = {}; bool mirrored[2] = {}, crossed = false; Worst j1, b1; const bool left0 = s0.bot[0].x < s0.bot[1].x;
    for (; t < 130; t++) {
      m.events.clear(); m.tick(0); auto& g = m.now; crossed |= (g.bot[0].x < g.bot[1].x) != left0; const bool frozen = m.frozen();
      for (int h = 0; h < kSub; h++) {
        const float a = m.alpha(float(h) / kSub); d.frame({m, a, 1 / 60.f / kSub, m.time + float(h) / kSub / 60, h ? std::span<const FightEvent>() : std::span<const FightEvent>(m.events)});
        for (int s = 0; s < 2; s++) {
          if (!t && !h) chest0[s] = std::fabs(chest(s)); auto& R = d.result(s); auto& rep = d.report(s); const BotState& b = g.bot[s]; const std::string at = str("%s, %s, tick %d.%d act %d frame %d", run.c_str(), kNames[ids[s]], t, h, int(b.act), int(b.frame));
          if (R.mirrored != (b.face < 0)) wrong++, wrongAt = at;
          // The frame that is drawn only goes forward, never by more than a frame and a bit, and stands still while the pose is held.
          const float f = m.frame(s, a); if (int(b.act) == act[s] && b.attacking() && was[s] >= 0) { const float df = f - was[s]; frame.see(-df, at); if (!frozen) frameAll.see(df, at); if (m.stands(s) && h) frame.see(std::fabs(df), at); } was[s] = f;
          std::vector<vec3> p; for (auto& w : R.world) p.push_back(vec3(w[3]) - vec3(rep.x, rep.y, 0));
          const bool flip = R.mirrored != mirrored[s]; if (!last[s].empty() && !flip) {
            std::vector<vec3> v(p.size()); for (size_t q = 0; q < p.size(); q++) v[q] = p[q] - last[s][q];
            for (int k : {Hips, Spine3, Head, ForearmL, ForearmR, HandL, HandR, ShinL, ShinR, FootL, FootR}) { const size_t q = size_t(r[s].id[k]); const float e = glm::length(v[q]); j1.see(e, at + " " + r[s].bones[q].name); }
            still[s] = m.stands(s) ? still[s] + 1 : 0; if (still[s] > 4 * kSub && !move[s].empty()) { held++; for (int k : {Hips, Head, HandL, HandR, FootL, FootR}) { const size_t q = size_t(r[s].id[k]); if (glm::dot(v[q], move[s][q]) < 0) shaky.see(std::min(glm::length(v[q]), glm::length(move[s][q])), at + " " + r[s].bones[q].name); } }
            b1.see(std::fabs(rep.x - x[s]), at); move[s] = std::move(v);
          } else move[s].clear();
          last[s] = std::move(p); x[s] = rep.x; act[s] = int(b.act); mirrored[s] = R.mirrored;
        }
      }
      const bool free = t > 20 && !g.bot[0].duration && !g.bot[1].duration && !g.bot[0].y && !g.bot[1].y; if (free && t > 100) break;
    }
    // At the end both look at each other: the face of the rules and the chest in the picture.
    for (int s = 0; s < 2; s++) { auto& g = m.now; const float to = g.bot[1 - s].x > g.bot[s].x ? 1.f : -1.f; const float now = chest(s) * to; if (g.bot[s].face * to < 0 || now < chest0[s] - .15f) away++, awayAt = str("%s, %s: face %d, chest %.2f, at the start %.2f", run.c_str(), kNames[ids[s]], int(g.bot[s].face), now, chest0[s]); }
    const bool should = later || slug == "viper-through" || slug == "echo-over"; if (should != crossed) missed++; sides += crossed;
    if (later && !me && !wall) plain = viperPlain; if (slug.ends_with("-plain") || slug == "titan-close") plain = std::max(plain * float(me || wall), j1.v); if (slug == "viper-plain") viperPlain = plain; more.see(j1.v - std::max(plain, .30f), j1.where); joint.see(j1.v, j1.where); body.see(b1.v, b1.where); if (verbose) printf("      %-26s joint %.0f mm (%s), body %.0f mm (%s)%s\n", run.c_str(), j1.v * 1000, j1.where.c_str(), b1.v * 1000, b1.where.c_str(), crossed ? ", sides changed" : "");
  }
  check(runs == (only ? runs : (case_count() + late_count()) * 4), "all cases and late choices, both sides, middle and wall", str("%d runs", runs));
  check(!missed && (only || sides == 8 + 4 * late_count()), "sides change where they should and nowhere else", str("%d runs with a change of side", sides));
  check(frame.v < 1e-3f, "the drawn frame never goes back and stands while a pose is held", str("%.3f frames, %s", frame.v, frame.where.c_str()));
  check(frameAll.v < 1.3f, "the drawn frame never leaps", str("largest step %.2f frames, %s", frameAll.v, frameAll.where.c_str()));
  check((only || held > 500) && shaky.v < .0015f, "a held pose does not tremble", str("%d pictures, back and forth %.2f mm, %s", held, shaky.v * 1000, shaky.where.c_str()));
  check(!wrong, "the picture looks where the rules look", str("%d pictures wrong %s", wrong, wrongAt.c_str())); check(!away, "at the end both face each other", str("%d wrong %s", away, awayAt.c_str()));
  check(joint.v < .52f, "no joint jumps", str("fastest %.0f mm in a quarter tick, %s", joint.v * 1000, joint.where.c_str()));      // Brass's piston, as authored
  check(more.v < .03f, "no decision is more abrupt than the plain move (or 300 mm)", str("%.0f mm more, %s", more.v * 1000, more.where.c_str())); check(body.v < .12f, "no body jumps", str("fastest %.0f mm in a quarter tick, %s", body.v * 1000, body.where.c_str()));
  printf(failed ? "%d failed\n" : "all passed\n", failed); return failed != 0;
}
