// Native numeric tests of the presentation physics on real matches of fight.cpp.
//   python3 src/anim/test.py physics
#include "anim/director.h"
#include "anim/rigfile.h"
#include "physics/pieces.h"
#include "physics/secondary.h"
#include <algorithm>
#include <cstdio>
#include <random>
extern "C" { void* state(); void reset(int, int, int, unsigned); void step(int, int); }
using namespace kb; using namespace kb::phys;
namespace {
int failed = 0;
void check(bool ok, const char* name, const std::string& note = "") { printf("%s  %-52s %s\n", ok ? "ok  " : "FAIL", name, note.c_str()); failed += !ok; }
template <class... A> std::string str(const char* f, A... a) { char b[400]; snprintf(b, sizeof b, f, a...); return b; }
vec3 at(const mat4& m) { return vec3(m[3]); }
// The contract's chains on a bare skeleton: ears, a tail, a scarf, tassets, a cape.
std::vector<anim::Bone> dressed(std::vector<anim::Bone> b) {
  auto find = [&](const std::string& n) { for (size_t i = 0; i < b.size(); i++) if (b[i].name == n) return int(i); return -1; };
  auto chain = [&](std::string name, std::string end, const char* parent, vec3 at, quat r, int n, float len) { int p = find(parent); quat w(1, 0, 0, 0); for (int j = p; j >= 0; j = b[size_t(j)].parent) w = b[size_t(j)].r * w; quat inv = glm::conjugate(w); for (int i = 0; i < n; i++) { std::string s = name + (n > 1 ? "_0" + std::to_string(i + 1) : "") + end; b.push_back({s, p, i ? vec3(0, len, 0) : inv * at, i ? quat(1, 0, 0, 0) : inv * r}); p = int(b.size()) - 1; } };
  auto down = glm::angleAxis(kPi * .97f, vec3(0, 0, 1)), back = glm::angleAxis(kPi * .6f, vec3(0, 0, 1));
  for (int s = 0; s < 2; s++) { float z = s ? 1.f : -1.f; std::string e = s ? "_R" : "_L"; chain("x_ear", e, "head", vec3(0, .2f, .06f * z), quat(1, 0, 0, 0), 3, .07f); chain("x_tasset", e, "hips", vec3(0, .02f, .17f * z), down, 1, .1f); chain("x_cape", e, "spine_03", vec3(-.2f, .15f, .12f * z), down, 5, .16f); }
  chain("x_tail", "", "hips", vec3(-.14f, 0, 0), back, 8, .1f); chain("x_scarf", "", "neck", vec3(-.12f, .03f, 0), down, 8, .11f); return b;
}
}
int main(int argc, char** argv) {
  std::string pack = argc > 1 ? argv[1] : "assets/fighters/clips/shared.kba", model = argc > 2 ? argv[2] : "assets/fighters/mannequin.kbm"; auto file = anim::slurp(pack); anim::Director D; if (!D.shared(file.data(), file.size())) { printf("FAIL  no clip pack\n"); return 1; }
  auto man = anim::modelBones(model); if (man.empty()) man = anim::packBones(D.pack()); std::vector<mat4> bind; for (auto& j : man) { mat4 m = glm::translate(mat4(1), j.t) * glm::mat4_cast(j.r); bind.push_back(j.parent >= 0 ? bind[size_t(j.parent)] * m : m); }

  { // Every part, dropped in many poses: comes to rest on the floor, inside the limits, the same way every time.
    std::mt19937 r(7); auto rnd = [&](float a, float b) { return a + (b - a) * float(r() % 10000) / 9999.f; }; float deep = 0, high = 0, worstTime = 0, spill = 0; int awake = 0, bad = 0, n = 0; double drift = 0; std::string which;
    for (int part = 0; part < Parts; part++) for (int k = 0; k < 40; k++) {
      auto balls = shape(man, bind, bind, part, vec3(1), vec3(0)); if (balls.empty()) { bad++; continue; } vec3 c(0); for (auto& b : balls) c += b.p; c /= float(balls.size()); quat q = glm::normalize(quat(rnd(-1, 1), rnd(-1, 1), rnd(-1, 1), rnd(-1, 1))); vec3 to(rnd(-4, 4), rnd(.8f, 2.4f), rnd(-.2f, .2f)); for (auto& b : balls) b.p = to + q * (b.p - c);
      FightState g{}; g.ticks = float(5000 - k * 37); g.bot[0].x = to.x; g.bot[1].x = to.x + (k & 1 ? 1.f : -1.f); Launch l = launch(g, 0, part, to, vec3(rnd(-8, 8), 0, 0)); const std::vector<Ball> legs{{vec3(to.x + .3f, .1f, -.12f), .13f}, {vec3(to.x - .4f, .1f, .08f), .13f}, {vec3(to.x + .2f, .5f, -.1f), .13f}, {vec3(to.x, .95f, 0), .13f}}; Bodies A, B; A.add(balls, l.v, l.spin); B.add(balls, l.v, l.spin); float t = 0; for (; t < 8 && !A.body(0).asleep; t += 1 / 60.f) { A.step(1 / 60.f, legs); if (!(glm::length(A.body(0).x) < 50)) { bad++; break; } } for (float u = 0; u < 8; u += 1 / 144.f) B.step(1 / 144.f, legs);
      n++; auto& b = A.body(0); awake += !b.asleep; if (t > worstTime) worstTime = t, which = kModule[part]; float low = 1e9f; for (auto& s : b.balls) low = std::min(low, b.x.y + (b.q * s.p).y - s.r); deep = std::max(deep, -low); high = std::max(high, low); spill = std::max({spill, b.x.z - A.limits.front, A.limits.back - b.x.z, std::fabs(b.x.x) - A.limits.x}); drift = std::max(drift, double(glm::distance(b.x, B.body(0).x))); }
    check(!bad && !awake, "torn-off parts come to rest", str("%d drops, slowest %.1f s (%s), still moving %d", n, worstTime, which.c_str(), awake)); check(deep < .006f && high < .004f, "they lie on the floor", str("%.1f mm in it, %.1f mm above it", deep * 1000, high * 1000)); check(spill < .02f, "behind the fight lane, inside the arena", str("%.0f mm outside", spill * 1000)); check(drift < 1e-3, "60 and 144 Hz displays end in the same place", str("%.3f mm", drift * 1000)); }
  { // A full floor stays cheap, a fighter who steps on a part shoves it back and wakes it.
    Bodies B; auto balls = shape(man, bind, bind, ArmL, vec3(1), vec3(0)); for (int i = 0; i < 40; i++) { auto b = balls; for (auto& s : b) s.p += vec3(float(i % 9) - 4, 1, -.9f); B.add(b, vec3(0), vec3(0, 0, float(i))); } auto t0 = std::clock(); for (int i = 0; i < 300; i++) B.step(1 / 60.f, {}); double us = double(std::clock() - t0) / CLOCKS_PER_SEC / 300 * 1e6; check(B.size() == Bodies::kMax, "at most 24 pieces", str("%.0f us per frame while falling and settling (native)", us));
    for (int i = 0; i < 300; i++) B.step(1 / 60.f, {}); vec3 x = B.body(0).x; for (int i = 0; i < 30; i++) B.step(1 / 60.f, {{vec3(x.x, x.y, x.z + .1f), .13f}}); check(B.body(0).x.z < x.z - .02f && B.body(0).x.z > B.limits.back, "a foot shoves a part away", str("%.0f mm", (x.z - B.body(0).x.z) * 1000)); }
  { // Chains on a robot that fights.
    auto bones = dressed(man); size_t n = bones.size(); float stretch = 0, under = 0, skew = 0, flip = 0, still = 0, swing = 0, held = 0; int frames = 0, bad = 0, flips = 0; std::string jit; double cost = 0; std::mt19937 r(3);
    for (int match = 0; match < 12; match++) {
      D.fighter(0, match % 10, bones, nullptr, 0); D.fighter(1, (match + 3) % 10, bones, nullptr, 0); ::reset(match % 10, (match + 3) % 10, 1, unsigned(match) + 1); Match m; int keys = 0; m.step = [&](int k, FightState& s) { ::step(k, -1); memcpy(&s, ::state(), sizeof s); return true; }; FightState s; memcpy(&s, ::state(), sizeof s); m.begin(s, false); D.reset(); Secondary S; S.set(bones); std::vector<vec3> last; bool side = false;
      for (int t = 0; t < 1500 && !m.over; t++) {
        if (t % 9 == 0) { int f = m.now.bot[0].face > 0 ? 2 : 1, q = int(r() % 10); keys = q < 3 ? f : q < 4 ? 4 | f : q < 5 ? 16 : q < 6 ? 32 : q < 7 ? 8 | 32 : q < 8 ? 64 : 0; } m.events.clear(); m.tick(keys); float k = m.freezeKO ? 0 : m.slowmo(); D.frame({m, m.alpha(0), k / 60, m.time, m.events}); auto R = D.result(0); auto before = R.world;
        auto c0 = std::clock(); S.step(R.world, R.mirrored, k / 60 * (m.frozen() ? .25f : 1)); cost += double(std::clock() - c0) / CLOCKS_PER_SEC; frames++; std::vector<vec3> tips; for (int i = 0; i < S.count(); i++) { vec3 h = at(R.world[size_t(S.bone(i))]), p = S.tip(i); tips.push_back(p); stretch = std::max(stretch, std::fabs(glm::distance(h, p) - S.length(i))); if (bones[size_t(S.bone(i))].name.starts_with("x_")) under = std::max(under, -p.y), swing = std::max(swing, glm::distance(p, vec3(before[size_t(S.bone(i))] * vec4(0, S.length(i), 0, 1)))); if (!(glm::length(p) < 50)) bad++; }
        for (size_t j = 0; j < n; j++) for (int q = 0; q < 3; q++) skew = std::max(skew, std::fabs(glm::length(vec3(R.world[j][q])) - 1));
        if (!last.empty() && R.mirrored != side) { flips++; for (int i = 0; i < S.count(); i++) { const std::string& nm = bones[size_t(S.bone(i))].name; if (nm.starts_with("x_scarf") || nm.starts_with("x_tail")) flip = std::max(flip, glm::distance(tips[size_t(i)], last[size_t(i)])); } } last = tips; side = R.mirrored;
        if (t % 100 == 50) { auto a = R.world, b = D.result(0).world; S.step(b, R.mirrored, 0); for (size_t j = 0; j < n; j++) held = std::max(held, glm::distance(vec3(a[j][3]), vec3(b[j][3]))); }
      }
      auto rest = D.result(0); std::vector<vec3> a; for (int t = 0; t < 400; t++) { auto w = rest.world; S.step(w, rest.mirrored, 1 / 60.f); if (t == 398) for (int i = 0; i < S.count(); i++) a.push_back(S.tip(i)); if (t == 399) for (int i = 0; i < S.count(); i++) if (float e = glm::distance(a[size_t(i)], S.tip(i)); e > still) still = e, jit = bones[size_t(S.bone(i))].name; }
    }
    check(!bad && skew < .01f, "chains stay finite and rigid", str("%d frames, basis error %.4f, %.1f us per robot (native)", frames, skew, cost / frames * 1e6)); check(stretch < .0015f, "segments keep their length", str("%.2f mm", stretch * 1000)); check(under < .02f, "nothing hangs through the floor", str("%.1f mm", under * 1000)); check(swing > .05f, "and they do swing", str("%.0f mm from the clip at most", swing * 1000));
    check(flips > 5 && flip < .8f, "a change of sides does not whip them", str("%d flips, %.0f mm in one tick", flips, flip * 1000)); check(still < .001f, "they settle when the robot stands still", str("%.3f mm per frame, %s", still * 1000, jit.c_str())); check(held < 1e-3f, "a pause holds them", str("%.3f mm", held * 1000)); }
  // Viper's tail is keyed: the clip leads, a small soft spring follows.
  if (auto bones = anim::modelBones("assets/fighters/viper.kbm"); !bones.empty()) {
    auto own = anim::slurp("assets/fighters/clips/viper.kba"); float worst = 0, off = 0, under = 0, still = 0; std::mt19937 r(5); size_t tail[8]{}; for (size_t j = 0; j < bones.size(); j++) if (bones[j].name.starts_with("x_tail_0")) tail[bones[j].name[8] - '1'] = j;
    for (int match = 0; match < 6; match++) {
      D.fighter(0, 4, bones, own.data(), own.size()); D.fighter(1, 0, man, nullptr, 0); ::reset(4, 0, 1, unsigned(match) + 1); Match m; int keys = 0; m.step = [&](int k, FightState& s) { ::step(k, -1); memcpy(&s, ::state(), sizeof s); return true; }; FightState s; memcpy(&s, ::state(), sizeof s); m.begin(s, false); D.reset(); Secondary S; S.set(bones, "viper"); std::vector<mat4> w;
      for (int t = 0; t < 1500 && !m.over; t++) {
        if (t % 9 == 0) { int f = m.now.bot[0].face > 0 ? 2 : 1, q = int(r() % 10); keys = q < 3 ? f : q < 4 ? 4 | f : q < 5 ? 16 : q < 6 ? 32 : q < 7 ? 8 | 32 : q < 8 ? 256 : 0; } m.events.clear(); m.tick(keys); float k = m.freezeKO ? 0 : m.slowmo(); D.frame({m, m.alpha(0), k / 60, m.time, m.events}); auto R = D.result(0); w = R.world; S.step(w, R.mirrored, k / 60 * (m.frozen() ? .25f : 1));
        for (size_t j : tail) { vec3 a = glm::normalize(vec3(R.world[j][1])), b = glm::normalize(vec3(w[j][1])); if (at(w[j]).y > .06f && at(w[j]).y + b.y * .13f > .06f) worst = std::max(worst, std::acos(std::min(1.f, glm::dot(a, b)))); if (j != tail[0]) under = std::max(under, -at(w[j]).y); } off = std::max(off, glm::distance(at(R.world[tail[7]]), at(w[tail[7]])));
      }
      auto rest = D.result(0); for (int t = 0; t < 300; t++) { w = rest.world; S.step(w, rest.mirrored, 1 / 60.f); } still = std::max(still, glm::distance(at(rest.world[tail[7]]), at(w[tail[7]])));
    }
    check(worst < .32f, "Viper's tail: a link leaves its clip by 18 degrees at most", str("%.1f degrees, last link %.0f mm from the clip at most", glm::degrees(worst), off * 1000)); check(still < .02f && under < .02f, "and at rest it stands where it was drawn", str("%.1f mm, %.1f mm in the floor", still * 1000, under * 1000));
  }
  { // Losses come exactly when the match says so.
    int events = 0, bits = 0; for (int match = 0; match < 40; match++) { ::reset(match % 10, (match * 3 + 1) % 10, 1, unsigned(match) + 40); Match m; std::mt19937 q(unsigned(match) + 1u); m.step = [&](int k, FightState& s) { ::step(k, -1); memcpy(&s, ::state(), sizeof s); return true; }; FightState s; memcpy(&s, ::state(), sizeof s); m.begin(s, false); uint32_t was[2] = {}; int k = 0; for (int t = 0; t < 4000 && !m.over; t++) { if (t % 11 == 0) { const int K[] = {16, 32, 40, 24, 26, 25, 2, 1, 256, 64}; k = K[q() % 10]; } m.events.clear(); m.tick(k); for (auto& e : m.events) if (e.type == FightEvent::PartLost) events += e.part == 2 ? 2 : 1; for (int i = 0; i < 2; i++) { uint32_t g = lost(m.now, i); uint32_t f = g & ~was[i]; for (int p : {ArmL, ArmR, LegL, LegR, HeadPart, ShinL, ShinR}) bits += f >> p & 1; was[i] = g; } } } check(events == bits && bits > 20, "parts fly exactly when the match reports the loss", str("%d events, %d parts", events, bits)); }
  printf(failed ? "%d failed\n" : "all passed\n", failed); return failed != 0;
}
