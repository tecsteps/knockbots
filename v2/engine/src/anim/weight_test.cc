// Weight: getting up, catching steps, soles on the floor, bodies on the floor at the impact, a guard that holds. All ten robots, two pictures a tick as in the game.
//   python3 src/anim/test.py weight [-v]
#include "anim/director.h"
#include "anim/rigfile.h"
#include <algorithm>
#include <cstdio>
#include <functional>
extern "C" { void* state(); void reset(int, int, int, unsigned); void step(int, int); }
using namespace kb; using namespace kb::anim;
namespace {
const char* const N[10] = {"volt", "ronin", "halo", "titan", "viper", "echo", "frost", "anubis", "brass", "onyx"};
std::vector<uint8_t> pack, own[10]; std::vector<Bone> bones[10]; Shell shell[10]; bool verbose = false; int failed = 0;
struct Key { int tick, one, two; };
struct Shot { int clip[2]; FightState s; bool frozen; float low[2], sole[2][2], trunk[2]; vec3 at[2][Roles]; };      // low: hips; sole: lowest point of each boot; trunk: lowest point of trunk and head
std::vector<Shot> film(int a, int b, float apart, int ticks, std::vector<Key> keys, std::vector<std::pair<int, float>> set = {}) {
  const int id[2] = {a, b}; Director D; D.shared(pack.data(), pack.size()); Rig R[2]; for (int i = 0; i < 2; i++) { R[i].set(bones[id[i]]); D.fighter(i, id[i], bones[id[i]], own[id[i]].empty() ? nullptr : own[id[i]].data(), own[id[i]].size()); D.shell(i, shell[id[i]]); } D.reset();
  ::reset(a, b, -1, 7); auto* g = static_cast<FightState*>(::state()); g->bot[0].x = -apart / 2; g->bot[1].x = apart / 2; for (auto& [w, x] : set) reinterpret_cast<float*>(g)[w] = x; int beat = 0; Match m;
  m.step = [&](int, FightState& o) { Key k{0, 0, 0}; for (auto& q : keys) if (q.tick <= beat) k = q; beat++; ::step(k.one, k.two); memcpy(&o, ::state(), sizeof o); return true; }; FightState s0; memcpy(&s0, g, sizeof s0); m.begin(s0, false);
  std::vector<Shot> out; for (int p = 0; p < ticks * 2; p++) {
    m.events.clear(); if (p & 1) m.tick(0); const float acc = p & 1 ? 0 : .5f, k = m.freezeKO ? 0 : m.slowmo(); D.frame({m, m.alpha(acc), k / 120, m.time + (m.frozen() ? 0 : acc / 60), std::span<const FightEvent>(m.events)});
    Shot q; q.s = m.now; q.frozen = m.frozen(); for (int i = 0; i < 2; i++) { q.clip[i] = D.report(i).clip; auto& W = D.result(i).world; for (int r = 0; r < Roles; r++) q.at[i][r] = R[i].id[r] < 0 ? vec3(0) : vec3(W[size_t(R[i].id[r])][3]); q.sole[i][0] = q.sole[i][1] = q.trunk[i] = 9;
      for (auto& x : shell[id[i]].low) { float* to = nullptr; for (int z = x.bone; z >= 0 && !to; z = bones[id[i]][size_t(z)].parent) { if (z == R[i].id[FootL]) to = &q.sole[i][0]; else if (z == R[i].id[FootR]) to = &q.sole[i][1]; else if (z == R[i].id[ThighL] || z == R[i].id[ThighR] || z == R[i].id[ClavicleL] || z == R[i].id[ClavicleR] || z == R[i].id[UpperarmL] || z == R[i].id[UpperarmR]) break; else if (z == R[i].id[Hips]) to = &q.trunk[i]; }
        if (to) { const size_t j = size_t(x.bone); *to = std::min(*to, vec3(W[j] * glm::inverse(trs(R[i].restT[j], R[i].restR[j])) * vec4(x.p, 1)).y); } } }
    out.push_back(q); }
  return out;
}
void check(const char* what, float limit, const char* unit, float scale, const std::function<float(int)>& measure, bool least = false) {
  float worst = least ? 99 : -99; int who = 0; for (int r = 0; r < 10; r++) { const float x = measure(r); if (verbose) printf("        %-7s %6.1f %s\n", N[r], x * scale, unit); if (least ? x < worst : x > worst) worst = x, who = r; }
  const bool ok = least ? worst >= limit : worst <= limit; failed += !ok; printf("%s  %-66s worst %6.1f %s (%s), limit %.1f\n", ok ? "ok  " : "FAIL", what, worst * scale, unit, N[who], limit * scale);
}
}  // namespace
int main(int argc, char** argv) {
  const std::string dir = argc > 1 ? argv[1] : "assets/fighters"; verbose = argc > 2; pack = slurp(dir + "/clips/shared.kba");
  for (int i = 0; i < 10; i++) { bones[i] = modelBones(dir + "/" + N[i] + ".kbm"); if (bones[i].empty()) return 1; own[i] = slurp(dir + "/clips/" + N[i] + ".kba"); auto sh = slurp(dir + "/clips/shell_" + N[i] + ".bin"); for (auto& [k, s] : shells(sh.data(), sh.size())) shell[i] = std::move(s); }
  auto other = [](int r) { return r ? 0 : 1; };
  // Getting up: from the impact until the chest is at 80 % of where it stands, no picture lifts hips or head faster than a body can be lifted.
  auto rise = [&](int r, bool thrown) { auto F = film(r, other(r), thrown ? 1.2f : 1.5f, thrown ? 130 : 100, thrown ? std::vector<Key>{{0, 0, 0}, {30, 0, 64}, {32, 0, 0}} : std::vector<Key>{{0, 0, 0}, {27, 0, 8}, {32, 0, 40}, {35, 0, 8}, {58, 0, 0}});
    const int act = thrown ? Thrown : Tripped, hit = thrown ? 24 : 16; const float full = F[40].at[0][Spine3].y; float low = 9; int from = 0, to = 0; for (int p = 1; p < int(F.size()); p++) { auto& b = F[size_t(p)].s.bot[0]; const float y = F[size_t(p)].at[0][Spine3].y; if (int(b.act) == act && b.frame >= hit) { if (y < low + .03f) low = std::min(low, y), from = p; } if (from && !to && y > .8f * full) to = p; } return to > from && from ? float(to - from) / 60 : 0.f; };
  check("getting up after a sweep takes time (chest, lying to 80 %)", .12f, "s", 1, [&](int r) { return rise(r, false); }, true);
  check("getting up after a throw takes time", .12f, "s", 1, [&](int r) { return rise(r, true); }, true);
  // Driven back: never both boots at once.
  auto slide = [&](int r, std::vector<Key> keys, float apart) { auto F = film(r, other(r), apart, 90, std::move(keys)); float worst = 0; for (size_t p = 10; p < F.size(); p++) { auto& b = F[p].s.bot[0]; if (int(b.act) != Hit || b.y > 0) continue; float both = 0; for (size_t q = p - 9; q <= p; q++) { if (int(F[q].s.bot[0].act) != Hit || F[q].frozen) { both = 0; continue; } float a[2]; for (int f = 0; f < 2; f++) a[f] = F[q].sole[0][f] < .03f && F[q - 1].sole[0][f] < .03f ? std::fabs(F[q].at[0][ToeL + f * kSide].x - F[q - 1].at[0][ToeL + f * kSide].x) : 0; both += std::min(a[0], a[1]); } worst = std::max(worst, both); } return worst; };
  check("a roundhouse drives him back in steps, both boots sliding", .20f, "cm", 100, [&](int r) { return slide(r, {{0, 0, 0}, {30, 0, 34}, {33, 0, 0}}, 1.75f); });
  check("a front kick too", .20f, "cm", 100, [&](int r) { return slide(r, {{0, 0, 0}, {30, 0, 32}, {32, 0, 0}}, 1.6f); });
  // The sweep: one boot always bears him. In Volt's own clip the boot that bears him is 3 to 5 cm up; more than that comes from the engine.
  check("a sweep stays on the floor, lower boot", .07f, "cm", 100, [&](int r) { auto F = film(r, other(r), 1.5f, 70, {{0, 0, 0}, {27, 8, 0}, {32, 40, 0}, {35, 8, 0}, {58, 0, 0}}); float w = 0; for (auto& q : F) if (int(q.s.bot[0].act) == Sweep) w = std::max(w, std::min(q.sole[0][0], q.sole[0][1])); return w; });
  // Over the other one: the picture in which left and right change their names moves no boot further than the ones around it do.
  check("over the other one: a boot in the picture of the turn", .16f, "cm", 100, [&](int r) { auto F = film(r, other(r), 1.2f, 95, {{0, 0, 0}, {30, 6, 0}, {33, 2, 0}, {64, 0, 0}}); float w = 0; for (size_t p = 1; p < F.size(); p++) if (F[p].s.bot[0].face != F[p - 1].s.bot[0].face && F[p].s.bot[0].y > 0) for (int f = 0; f < 2; f++) w = std::max(w, glm::length(F[p].at[0][FootL + f * kSide] - F[p - 1].at[0][FootL + (1 - f) * kSide])); return w; });
  // Down from a blow in the air: on the floor two pictures after the rules put him there.
  for (int kick = 0; kick < 2; kick++) check(kick ? "down from a kick in the air, lower boot after two pictures" : "down from a punch in the air, lower boot after two pictures", .06f, "cm", 100, [&](int r) { auto F = film(r, other(r), kick ? 2.2f : 2.f, 66, {{0, 0, 0}, {28, 6, 0}, {31, 2, 0}, {42, kick ? 34 : 18, 0}, {44, 0, 0}}); float w = 0; for (size_t p = 1; p + 2 < F.size(); p++) if (F[p].s.bot[0].y <= 0 && F[p - 1].s.bot[0].y > 0) w = std::max(w, std::min(F[p + 2].sole[0][0], F[p + 2].sole[0][1])); return w; });
  // The impact shows a body on the floor.
  check("at the slam of a throw the trunk lies, height", .035f, "cm", 100, [&](int r) { auto F = film(r, other(r), 1.2f, 110, {{0, 0, 0}, {30, 0, 64}, {32, 0, 0}}); for (size_t p = 1; p < F.size(); p++) if (int(F[p].s.bot[0].act) == Thrown && F[p].s.bot[0].y <= 0 && F[p - 1].s.bot[0].y > 0 && F[p].s.bot[0].frame > 10) return F[p].trunk[0]; return 9.f; });
  // A guard holds: his fist in front of the wrists, and the wrists stay near the boot that kicked them.
  check("Circuit Breaker ends on the guard, fist past the forearms", .05f, "cm", 100, [&](int r) { if (!r) return -.2f; auto F = film(0, r, 1.5f, 80, {{0, 0, 0}, {24, 0, 128}, {27, 256, 128}, {28, 0, 128}}); float w = -9; for (auto& q : F) if (int(q.s.bot[0].act) == Signature) { const float face = q.s.bot[0].face; float g = -9; for (int k : {HandL, HandR, ForearmL, ForearmR}) g = std::max(g, q.at[1][k].x * face); w = std::max(w, std::max(q.at[0][HandL].x, q.at[0][HandR].x) * face - g); } return w; });
  check("a kick on the guard: how far the wrists fly off the boot", .40f, "cm", 100, [&](int r) { auto F = film(r, other(r), 1.35f, 130, {{0, 0, 0}, {32, 128, 0}, {54, 128, 16}, {57, 128, 0}, {86, 128, 32}, {89, 128, 0}, {126, 0, 0}}); float w = 0; for (size_t p = 1; p < F.size(); p++) if (F[p].frozen && !F[p - 1].frozen && int(F[p].s.bot[1].act) == Boot) { auto gap = [&](const Shot& q) { const float f = q.s.bot[1].face; return std::min(q.at[0][HandL].x * f, q.at[0][HandR].x * f) - std::max(q.at[1][ToeL].x * f, q.at[1][ToeR].x * f); }; const float at = gap(F[p]); for (size_t q = p; q < F.size() && int(F[q].s.bot[1].act) == Boot && F[q].s.bot[1].frame <= F[p].s.bot[1].frame + 5; q++) w = std::max(w, gap(F[q]) - at); } return w; });
  // The light ones rock up onto their feet: while they do, the head is never the lowest part with the hips above it.
  check("getting up: hips above the head", .25f, "cm", 100, [&](int r) { auto F = film(r, other(r), 1.5f, 100, {{0, 0, 0}, {27, 0, 8}, {32, 0, 40}, {35, 0, 8}, {58, 0, 0}}); float w = -9; for (auto& q : F) if (int(q.s.bot[0].act) == Tripped && q.s.bot[0].frame >= 21) w = std::max(w, q.at[0][Hips].y - q.at[0][Head].y); return w; });
  // Struck again in the middle of a catching step: the boot goes on from where it is.
  check("three jabs: a boot in one picture", .20f, "cm", 100, [&](int r) { auto F = film(other(r), r, 1.3f, 100, {{0, 0, 0}, {30, 16, 0}, {32, 0, 0}, {40, 16, 0}, {42, 0, 0}, {50, 16, 0}, {52, 0, 0}, {60, 16, 0}, {62, 0, 0}}); float w = 0; for (size_t p = 1; p < F.size(); p++) if (int(F[p].s.bot[1].act) == Hit && F[p].s.bot[1].y <= 0 && F[p].s.bot[1].face == F[p - 1].s.bot[1].face) for (int k : {ToeL, ToeR}) w = std::max(w, glm::length(F[p].at[1][k] - F[p - 1].at[1][k])); return w; });
  // Onto somebody from right above him: the boot is on its way down to him, it does not jump there.
  check("a kick from the air: the boot in the picture of the contact", .30f, "cm", 100, [&](int r) { auto F = film(r, other(r), 2.2f, 66, {{0, 0, 0}, {28, 6, 0}, {31, 2, 0}, {42, 34, 0}, {44, 0, 0}}); float w = 0; for (size_t p = 1; p < F.size(); p++) if (F[p].frozen && !F[p - 1].frozen && int(F[p].s.bot[0].act) == Dive) w = std::max({w, glm::length(F[p].at[0][FootR] - F[p - 1].at[0][FootR]), glm::length(F[p].at[0][FootL] - F[p - 1].at[0][FootL])}); return w; });
  // Tired: the head stays as low in the walk as the wound says. Anubis is too proud, he stiffens instead.
  check("tired in the walk too: the head is lower or further ahead", .03f, "cm", 100, [&](int r) { if (r == 7) return 9.f; const std::vector<Key> K{{0, 0, 0}, {30, 2, 0}}; auto A = film(r, other(r), 4.f, 60, K), B = film(r, other(r), 4.f, 60, K, {{11, 22.f}}); float a = 0, b = 0; for (size_t p = 90; p < A.size(); p++) a += A[p].at[0][Head].y - A[p].at[0][Head].x + A[p].s.bot[0].x, b += B[p].at[0][Head].y - B[p].at[0][Head].x + B[p].s.bot[0].x; return (a - b) / float(A.size() - 90); }, true);
  // Out of time: nobody struck him, nothing jumps.
  check("losing on time: chest or head in one picture", .12f, "cm", 100, [&](int r) { auto F = film(r, other(r), 2.6f, 80, {{0, 0, 0}}, {{0, 54.f}, {11, 40.f}, {30, 120.f}}); float w = 0; for (size_t p = 1; p < F.size(); p++) for (int k : {Spine3, Head, HandL, HandR}) if (int(F[p].s.bot[0].act) == KO) w = std::max(w, glm::length(F[p].at[0][k] - F[p - 1].at[0][k]) * (k == Spine3 || k == Head ? 1.f : .5f)); return w; });
  // After a broken guard the hands go straight back up.
  check("after a broken guard: how far the hands sink on their way up", .05f, "cm", 100, [&](int r) { auto F = film(r, other(r), 1.5f, 110, {{0, 128, 0}, {60, 128, 32}, {63, 128, 0}}, {{61, 70.f}}); float w = 0, top = -9; for (auto& q : F) { auto& b = q.s.bot[0]; if ((int(b.act) == Hit && b.frame > 15) || (top > -9 && int(b.act) == Block)) { const float y = std::min(q.at[0][HandL].y, q.at[0][HandR].y); top = std::max(top, y); if (int(b.act) == Block || b.frame > 22) w = std::max(w, top - y); } } return top < -8 ? 9.f : w; });
  // Titan's wave runs along the floor: it takes his feet, it does not hit his chest.
  check("the shock wave: the head comes down with the knees", -.10f, "cm", 100, [&](int r) { if (r == 3) return -9.f; auto F = film(3, r, 3.f, 90, {{0, 0, 0}, {27, 256, 0}, {28, 0, 0}}); float w = 9, stood = F[40].at[1][Head].y; for (auto& q : F) if (int(q.s.bot[1].act) == Hit && q.clip[1] == cHitLow) w = std::min(w, q.at[1][Head].y - stood); return w; });
  // Knocked out by an uppercut: the legs hang back and come up bent, no knee flips over.
  check("out by an uppercut: a knee in one picture", .28f, "cm", 100, [&](int r) { auto F = film(r, other(r), 1.15f, 150, {{0, 0, 0}, {28, 0, 9}, {30, 0, 25}, {33, 0, 0}}, {{11, 5.f}}); float w = 0; bool out = false; for (size_t p = 1; p < F.size(); p++) if (int(F[p].s.bot[0].act) == KO && F[p].s.bot[0].frame > 1) { out = true; for (int k : {ShinL, ShinR}) w = std::max(w, glm::length(F[p].at[0][k] - F[p - 1].at[0][k])); } return out ? w : 9.f; });
  check("out by a kick, lying: a knee in one picture", .20f, "cm", 100, [&](int r) { auto F = film(r, other(r), 1.6f, 150, {{0, 0, 0}, {30, 0, 32}, {32, 0, 0}}, {{11, 5.f}}); float w = 0; bool out = false; for (size_t p = 1; p < F.size(); p++) if (int(F[p].s.bot[0].act) == KO && F[p].s.bot[0].frame > 18) { out = true; for (int k : {ShinL, ShinR}) w = std::max(w, glm::length(F[p].at[0][k] - F[p - 1].at[0][k])); } return out ? w : 9.f; });
  check("throwing: an elbow in one picture", .42f, "cm", 100, [&](int r) { auto F = film(r, other(r), 1.2f, 80, {{0, 0, 0}, {30, 64, 0}, {32, 0, 0}}); float w = 0; bool threw = false; for (size_t p = 1; p < F.size(); p++) if (int(F[p].s.bot[0].act) == Throw && F[p].s.bot[0].face == F[p - 1].s.bot[0].face) { threw = true; for (int k : {ForearmL, ForearmR}) w = std::max(w, glm::length(F[p].at[0][k] - F[p - 1].at[0][k])); } return threw ? w : 9.f; });
  printf(failed ? "%d failed\n" : "all passed\n", failed); return failed;
}
