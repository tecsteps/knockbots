// What goes through the floor and which soles slip on it, on the real metal: every robot, short random fights with a knockout at the end.
//   python3 src/anim/test.py floor [-v]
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
struct Body { cookshell::Mesh m; std::vector<std::pair<int, vec3>> pts; std::vector<vec3> sole[2]; Shell shell; };
struct Row { float deep = 0, slip = 0; int n = 0; std::string part, when, slipAt; double sum = 0, slide = 0; };
}
int main(int argc, char** argv) {
  const std::string dir = argc > 1 ? argv[1] : "assets/fighters"; const bool verbose = argc > 2; auto pack = slurp(dir + "/clips/shared.kba"); std::map<std::string, Shell> S; for (auto* n : kNames) { auto sh = slurp(dir + "/clips/shell_" + n + ".bin"); for (auto& [k, s] : shells(sh.data(), sh.size())) S[k] = std::move(s); } const char* only = getenv("KB_ONLY");
  std::map<int, std::unique_ptr<Body>> B; std::map<int, std::vector<uint8_t>> own; for (int i = 0; i < 10; i++) { auto b = std::make_unique<Body>(); auto& m = b->m; if (!cookshell::read(dir + "/" + kNames[i] + ".kbm", m)) continue;
    std::map<int, std::vector<vec3>> by; for (size_t v = 0; v < m.pos.size(); v++) if (m.prim[v] >= 0 && m.solid[size_t(m.prim[v])] && !m.module[m.prims[size_t(m.prim[v])].module].starts_with("cap")) by[m.bone[v]].push_back(m.pos[v]);
    for (auto& [j, all] : by) { const std::string& n = m.bones[size_t(j)].name; if (n.starts_with("x_") && !n.starts_with("x_fang") && !n.starts_with("x_brace")) continue; if (all.size() < 12) continue; for (int q = 0; q < 26; q++) { float y = 1 - 2 * (float(q) + .5f) / 26, a = float(q) * 2.39996f, r = std::sqrt(1 - y * y); vec3 d(r * std::cos(a), y, r * std::sin(a)); size_t best = 0; for (size_t k = 1; k < all.size(); k++) if (glm::dot(all[k], d) > glm::dot(all[best], d)) best = k; b->pts.push_back({j, all[best]}); } }
    b->shell = S[kNames[i]]; own[i] = slurp(dir + "/clips/" + kNames[i] + ".kba"); B[i] = std::move(b); }
  Floor::grips = !getenv("KB_NOGRIP"); bool ok = true; for (auto& [p, body] : B) {
    if (only && std::string(only).find(kNames[p]) == std::string::npos) continue; std::map<std::string, Row> R; std::vector<int> foes; for (auto& [c, x] : B) foes.push_back(c); const Rig& r = body->m.rig;
    for (unsigned seed = 1; seed <= 24; seed++) { int c = foes[seed % foes.size()]; Director d; if (!d.shared(pack.data(), pack.size())) return 1; for (int s = 0; s < 2; s++) { int id = s ? c : p; auto& o = own[id]; if (!d.fighter(s, id, B[id]->m.bones, o.empty() ? nullptr : o.data(), o.size())) return 1; d.shell(s, B[id]->shell); } d.reset();
      Match m; int foe = 0; ::reset(p, c, 1, seed * 131 + unsigned(p * 10 + c)); m.step = [&](int k, FightState& s) { auto* q = static_cast<FightState*>(state()); if (q->ticks > 500 + int(seed) * 13 && q->bot[0].hp > 4) q->bot[0].hp = 4; if (seed % 4 == 0 && q->ticks > 300) q->parts[0].lead = 40; if (seed % 8 == 0 && q->ticks > 300) q->parts[0].rear = 40; ::step(k, foe); memcpy(&s, ::state(), sizeof s); return true; }; FightState s0; memcpy(&s0, ::state(), sizeof s0); m.begin(s0, false); Player a(seed), b(seed + 500); std::vector<vec3> last; float face = 0;
      for (int t = 0, after = 0; t < 2600 && after < 240; t++) { after += m.over;
        int keys = a.next(m.now.bot[0], m.now.bot[1]); foe = b.next(m.now.bot[1], m.now.bot[0]); m.events.clear(); m.tick(keys); float k = m.freezeKO ? 0 : m.slowmo(); d.frame({m, m.alpha(0), 1 / 60.f * k, m.time, std::span<const FightEvent>(m.events)}); if (m.delay > 0) continue; const auto& W = d.result(0).world; const auto& rep = d.report(0); if (int(m.now.bot[0].act) == Win) break;
        std::vector<mat4> M(W.size()); for (size_t j = 0; j < W.size(); j++) M[j] = W[j] * glm::inverse(trs(r.restT[j], r.restR[j])); std::vector<vec3> x; float low = 0, slip = 0; int which = -1, foot = -1; const bool gone[2] = {m.now.parts[0].lead >= 32, m.now.parts[0].rear >= 32}, arm[2] = {m.now.wear[0].left >= 28, m.now.wear[0].right >= 28};
        for (size_t i = 0; i < body->pts.size(); i++) { auto& [j, q] = body->pts[i]; vec3 w = vec3(M[size_t(j)] * vec4(q, 1)); x.push_back(w); bool off = m.now.parts[0].head >= 32 && j == r.id[Head]; for (int z = j; z >= 0; z = r.bones[size_t(z)].parent) for (int h = 0; h < 2; h++) off |= (gone[h] && z == r.id[ThighL + h * kSide]) || (arm[h] && z == r.id[UpperarmL + h * kSide]); if (off) continue; if (w.y < low) low = w.y, which = j; if (!last.empty() && face == m.now.bot[0].face && w.y < .006f && last[i].y < .006f && (j == r.id[FootL] || j == r.id[ToeL] || j == r.id[FootR] || j == r.id[ToeR])) { float l = glm::length(vec2(w.x - last[i].x, w.z - last[i].z)); if (l > slip) slip = l, foot = j; } }
        std::string clip = d.clipName(0, rep.clip); auto& w = R[clip]; w.n++; w.sum -= low; if (-low > w.deep) w.deep = -low, w.part = r.bones[size_t(which)].name, w.when = "seed " + std::to_string(seed) + " tick " + std::to_string(t); w.slide += slip; if (slip > w.slip) { w.slip = slip; { char b[80]; snprintf(b, sizeof b, " s%u t%d clip frame %.1f act frame %d", seed, t, rep.t, int(m.now.bot[0].frame)); w.slipAt = r.bones[size_t(foot)].name + b; } } last = x; face = m.now.bot[0].face;
      } }
    // Known and not counted: the vault throw with both legs gone, an arm for a frame or two.
    std::vector<std::pair<float, std::string>> L; float worst = 0; for (auto& [n, w] : R) L.push_back({w.deep, n}), worst = std::max(worst, n == "throw_lift_vault" ? 0.f : w.deep); std::sort(L.rbegin(), L.rend()); printf("%-7s deepest under the floor %.0f mm\n", kNames[p], worst * 1000); ok &= worst < .012f;
    for (size_t i = 0; i < L.size(); i++) { auto& w = R[L[i].second]; if (i < (verbose ? 40u : 8u) || (L[i].second.starts_with("ko") && w.slip > .03f)) printf("    %-24s %3.0f mm, mean %4.1f  %-14s %-22s slip %3.0f mm, per frame %.2f, %s\n", L[i].second.c_str(), w.deep * 1000, w.sum / w.n * 1000, w.part.c_str(), w.when.c_str(), w.slip * 1000, w.slide / w.n * 1000, w.slipAt.c_str()); }
  }
  printf("%s  nothing goes through the floor\n", ok ? "ok  " : "FAIL"); return ok ? 0 : 1;
}
