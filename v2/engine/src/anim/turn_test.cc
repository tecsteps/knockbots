// Native numeric tests of turning round (turn.h): hand-made states, no GPU.
//   python3 src/anim/test.py turn        -v prints every case
#include "anim/director.h"
#include "anim/rigfile.h"
#include <cstdio>
#include <cstdlib>
using namespace kb; using namespace kb::anim;
namespace {
int failed = 0;
void check(bool ok, const char* name, const std::string& note = "") { printf("%s  %-52s %s\n", ok ? "ok  " : "FAIL", name, note.c_str()); failed += !ok; }
template <class... A> std::string str(const char* f, A... a) { char b[400]; snprintf(b, sizeof b, f, a...); return b; }
struct Case { const char* name; int act; int at; float vx; bool air; int again; };   // at: ticks from the flip to the action; again: ticks to a second flip
const Case kCases[] = {{"stand", Idle, 0, 0, false, 0}, {"jab", Jab, 1, 0, false, 0}, {"jab at once", Jab, 0, 0, false, 0}, {"boot", Boot, 1, 0, false, 0}, {"roundhouse", Roundhouse, 2, 0, false, 0}, {"upper", Upper, 1, 0, false, 0}, {"signature", Signature, 1, 0, false, 0}, {"sweep", Sweep, 1, 0, false, 0},
  {"walk on", Walk, 0, -.054f, false, 0}, {"walk back", Walk, 0, .051f, false, 0}, {"duck", Duck, 0, 0, false, 0}, {"guard", Block, 2, 0, false, 0}, {"hit", Hit, 2, 0, false, 0}, {"over somebody", Air, 0, .054f, true, 0}, {"back at once", Idle, 0, 0, false, 3}, {"back late", Idle, 0, 0, false, 7}};
}
int main(int argc, char** argv) {
  std::string pack = argv[1], model = argv[2]; bool verbose = argc > 3; auto file = slurp(pack); ClipPack P; if (!P.load(file.data(), file.size())) return 1; auto man = modelBones(model); if (man.empty()) man = packBones(P);
  std::vector<std::vector<Bone>> sizes{man, packBones(P, 1.12f, 1.05f, 1.06f), packBones(P, .92f, .96f, 1.f)}; const char* const kNames[] = {"volt", "ronin", "halo", "titan", "viper", "echo", "frost", "anubis", "brass", "onyx"};
  float slip = 0, pop = 0, step = 0, rest = 0, strike = 0, near_ = 9, fists = 9; std::string sa, pa, ja, ra, ka, na, fa; int turns = 0, wrong = 0, longest = 0, legs = 0, tight = 0;
  const char* only = getenv("TURN");                                    // TURN=walk: only these cases, for Volt, Viper and Frost
  for (int id = 0; id < 10; id++) for (size_t size = 0; size < sizes.size(); size++) for (int dir : {1, -1}) for (auto& c : kCases) for (int phase = 0; phase < (c.act == Walk ? 14 : 1); phase++) { if (only && (!std::string(c.name).starts_with(only) || (id != 0 && id != 4 && id != 6) || dir < 0)) continue;   // a walk may be interrupted at any point
    // The same run twice: turning, and standing the right way round from the start.
    std::vector<std::vector<vec3>> still; for (int turning = 0; turning < 2; turning++) {
      Director d; d.shared(file.data(), file.size()); d.fighter(0, id, sizes[size], nullptr, 0); d.fighter(1, 1, man, nullptr, 0); Match m; FightState s{}; Rig N; N.set(sizes[size]); s.ticks = 5000; m.delay = 0; auto &a = s.bot[0], &b = s.bot[1]; a.hp = b.hp = 150; a.type = float(id); b.type = 1; a.x = 0; const int before = turning ? dir : -dir; a.face = float(before); b.x = 1.6f * float(before); b.face = float(-before); if (c.air) a.y = 1.f, a.vy = .06f, a.act = Air; else if (c.act == Walk) a.act = Walk, a.vx = c.vx * float(dir); s.jabSide[0] = 1;
      m.begin(s, false); m.delay = -100; std::vector<vec3> last; Report old; bool mir = a.face < 0; int row = 0, flip = 10 + 2 * phase, moving = 0; const int total = flip + 36;
      for (int t = 0; t < total; t++) {
        auto& g = m.now; auto &x = g.bot[0], &y = g.bot[1]; if (t) { x.frame++; y.frame++; g.ticks--; }
        if (t == flip) { x.face = float(-dir); y.x = -1.6f * float(dir); y.face = float(dir); } if (c.again && t >= flip + c.again) { x.face = float(dir); y.x = 1.6f * float(dir); y.face = float(-dir); }
        if (t == flip + c.at && c.act != int(x.act)) { x.act = float(c.act); x.frame = 0; x.duration = c.act == Hit ? 20.f : c.act == Block ? 0.f : 0.f; g.kind = Jab; g.ey = 1.4f; if (const MoveTiming mt = moveTiming(c.act, id); mt.duration && x.attacking()) x.duration = float(mt.duration); }
        if (x.attacking() && x.frame >= x.duration) x.act = Idle, x.frame = 0, x.duration = 0;
        if (c.act == Walk) x.x += x.vx; if (c.air) { x.x += c.vx * float(dir); x.y += x.vy; x.vy -= .0085f; if (x.y <= 0) x.y = x.vy = 0, x.act = Idle; }
        for (int h = 0; h < 2; h++, row++) {
          d.frame({m, h * .5f, 1 / 120.f, (float(t) + h * .5f) / 60, {}}); auto& R = d.result(0); auto& r = d.report(0); std::string at = str("%s %s%d size %zu dir %d tick %.1f", kNames[id], c.name, phase, size, dir, t - flip + h * .5f); std::vector<vec3> p; for (auto& w : R.world) { p.push_back(vec3(w[3])); if (!(glm::length(vec3(w[3])) < 20)) wrong++; }
          if (!turning) { still.push_back(p); continue; }
          if (last.empty()) { last = p; old = r; continue; } const bool f = R.mirrored != mir; if (f) turns++; const vec3 root(r.x - old.x, r.y - old.y, 0);
          if (t >= flip && t < flip + 16) {
            for (int j : {Hips, Spine3, Head, ForearmL, ForearmR, HandL, HandR, ShinL, ShinR, FootL, FootR}) { size_t q = size_t(N.id[j]), o = f ? size_t(N.mirror[q]) : q; float e = glm::length(p[q] - last[o] - root) / (N.hipHeight / .9f); if (f && e > pop) pop = e, pa = at + " " + N.bones[q].name; if (!f && e > step && c.act != Roundhouse && c.act != Boot && c.act != Signature && c.act != Sweep) step = e, ja = at + " " + N.bones[q].name; }
            for (int k = 0; k < 2; k++) { size_t q = size_t(N.id[ToeL + k * kSide]), o = f ? size_t(N.mirror[q]) : q; bool was = old.lock[f ? 1 - k : k]; if (r.lock[k] && was && r.drag[k] <= 0 && old.drag[k] <= 0) if (float e = std::hypot(p[q].x - last[o].x, p[q].z - last[o].z); e > slip) slip = e, sa = at; }
            auto seg = [&](int A, int B, int C, int D) { float e = 9; for (int i = 0; i <= 5; i++) for (int j = 0; j <= 5; j++) e = std::min(e, glm::distance(glm::mix(p[size_t(N.id[A])], p[size_t(N.id[B])], i / 5.f), glm::mix(p[size_t(N.id[C])], p[size_t(N.id[D])], j / 5.f))); return e; };
            if (c.act != Sweep && c.act != Roundhouse && c.act != Boot && c.act != Signature) {
              float e = std::min(seg(ShinL, FootL, ShinR, FootR), seg(FootL, ToeL, FootR, ToeR)); legs++; tight += e < .05f; if (e < near_) near_ = e, na = at;
              if (verbose && e < .10f) { auto q = [&](int j) { vec3 v = p[size_t(N.id[j])]; return str(" %.2f,%.2f,%.2f", v.x - r.x, v.y, v.z); }; printf("      %s legs %.0f mm, L%s%s%s%s R%s%s%s%s\n", at.c_str(), e * 1000, q(ThighL).c_str(), q(ShinL).c_str(), q(FootL).c_str(), q(ToeL).c_str(), q(ThighR).c_str(), q(ShinR).c_str(), q(FootR).c_str(), q(ToeR).c_str()); }
            }
            if (c.act <= Block) if (float e = seg(ForearmL, HandL, ForearmR, HandR); e < fists) fists = e, fa = at;
          }
          // Once round, nothing is left of the turn: the same pose as somebody who never turned.
          if (!c.again && !h && (t == total - 1 || (x.attacking() && x.frame == moveTiming(c.act, id).startup))) { bool hit = t < total - 1; float e = 0; if (hit) { int n = 0; for (int j : {HandL, HandR, FootL, FootR, Head}) if (float q = p[size_t(N.id[j])].x * -float(dir); !n++ || q > e) e = q; float w = -9; for (int j : {HandL, HandR, FootL, FootR, Head}) w = std::max(w, still[size_t(row)][size_t(N.id[j])].x * -float(dir)); e = std::fabs(e - w); if (e > strike) strike = e, ka = at; } else if (c.act != Walk) { for (int j : {Hips, Head, HandL, HandR, FootL, FootR}) e = std::max(e, glm::distance(p[size_t(N.id[j])], still[size_t(row)][size_t(N.id[j])])); if (e > rest) rest = e, ra = at; } }
          if (c.act == Idle && !c.again && glm::distance(p[size_t(N.id[HandL])], still[size_t(row)][size_t(N.id[HandL])]) > .03f && t > flip) moving = t - flip; last = p; old = r; mir = R.mirrored;
        }
      }
      if (turning && c.act == Idle && !c.again) { longest = std::max(longest, moving); if (verbose && size == 0 && dir > 0) printf("      %-7s guard is back within 3 cm after %d ticks\n", kNames[id], moving); }
    }
  }
  check((only || turns >= 960) && !wrong, "every robot turns in every situation", str("%d turns", turns)); check(pop < .20f, "nothing moves on the screen when the engine flips", str("%.0f mm per frame, %s", pop * 1000, pa.c_str()));
  check(step < .62f /* a jab that starts within a turn has a longer way from fists at chest height */, "no joint jumps on the way round", str("fastest %.0f mm per frame, %s", step * 1000, ja.c_str())); check(slip < .004f, "standing feet turn on the ball and do not slide", str("%.1f mm per frame, %s", slip * 1000, sa.c_str()));
  check(near_ > .006f && tight < legs * .01f, "legs do not go through each other", str("bones under 50 mm in %d of %d frames, closest %.0f mm, %s", tight, legs, near_ * 1000, na.c_str())); check(fists > .08f, "forearms keep apart", str("%.0f mm bone to bone, %s", fists * 1000, fa.c_str()));
  check(strike < .02f, "a strike lands where it would without the turn", str("%.1f mm, %s", strike * 1000, ka.c_str())); check(rest < .03f, "nothing is left of the turn", str("%.1f mm, %s", rest * 1000, ra.c_str())); check(longest <= 15, "the guard is back in time", str("%d ticks", longest));
  printf(failed ? "%d failed\n" : "all passed\n", failed); return failed != 0;
}
