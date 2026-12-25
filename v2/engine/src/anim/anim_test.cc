// Native numeric tests of the animation runtime: real matches of fight.cpp, no GPU.
//   python3 src/anim/test.py
#include "anim/director.h"
#include "anim/rigfile.h"
#include <algorithm>
#include <cstdio>
#include <map>
#include <set>
#include <random>
extern "C" { void* state(); void reset(int, int, int, unsigned); void step(int, int); }
using namespace kb; using namespace kb::anim;
namespace {
int failed = 0;
void check(bool ok, const char* name, const std::string& note = "") { printf("%s  %-52s %s\n", ok ? "ok  " : "FAIL", name, note.c_str()); failed += !ok; }
template <class... A> std::string str(const char* f, A... a) { char b[400]; snprintf(b, sizeof b, f, a...); return b; }
struct World {
  Director d; Match m; std::vector<uint8_t> pack; int keys = 0, foe = -1; std::vector<Bone> bones[2];
  bool load(const std::string& f, std::vector<Bone> a, std::vector<Bone> b, int p, int c) { pack = slurp(f); if (!d.shared(pack.data(), pack.size())) return false; bones[0] = a; bones[1] = b; return start(p, c, 2, 1, false); }
  bool start(int p, int c, int level, unsigned seed, bool intro) {
    if (!d.fighter(0, p, bones[0], nullptr, 0) || !d.fighter(1, c, bones[1], nullptr, 0)) return false; ::reset(p, c, level, seed); m.step = [this](int k, FightState& s) { ::step(k, foe); memcpy(&s, ::state(), sizeof s); return true; };
    FightState s; memcpy(&s, ::state(), sizeof s); m.begin(s, intro); d.reset(); return true;
  }
  void tick() { m.events.clear(); m.tick(keys); }
  void show(float alpha = 0, float dt = 1 / 60.f, std::span<const FightEvent> ev = {}) { float k = m.freezeKO ? 0 : m.slowmo(); d.frame({m, m.alpha(alpha), dt * k, m.time + (m.frozen() ? 0 : alpha / 60), ev.data() ? ev : std::span<const FightEvent>(m.events)}); }
};
struct Player { std::mt19937 r; int k = 0, left = 0; explicit Player(unsigned s) : r(s) {} int next(const BotState& b, const BotState& o) {
  if (left-- > 0) return k; auto n = [&](int m) { return int(r() % unsigned(m)); }; int f = b.face > 0 ? 2 : 1, back = f ^ 3; float dist = std::fabs(b.x - o.x); left = 2 + n(9); int q = n(100);
  k = dist > 1.9f && q < 70 ? f : q < 12 ? 16 : q < 22 ? 32 : q < 28 ? 64 : q < 34 ? 8 | 16 : q < 40 ? 8 | 32 : q < 46 ? 8 | 16 | f : q < 52 ? back | 32 : q < 57 ? back | 16 : q < 62 ? 128 | 16 : q < 68 ? 256 : q < 72 ? 4 : q < 76 ? 4 | f : q < 80 ? 4 | (n(2) ? 16 : 32) : q < 86 ? 128 : q < 90 ? 128 | 8 : q < 93 ? 8 : q < 97 ? back : 0; return k; } };
const char* const kActs[31] = {"Idle", "Walk", "Air", "Duck", "Block", "Jab", "Boot", "Throw", "Low", "Sweep", "Dive", "Hit", "Thrown", "KO", "Win", "Upper", "Sig", "", "", "", "", "", "", "", "", "", "AirJab", "Roundhouse", "Headbutt", "Backfist", "Tripped"};
}
int main(int argc, char** argv) {
  std::string pack = argc > 1 ? argv[1] : "assets/fighters/clips/shared.kba", model = argc > 2 ? argv[2] : "assets/fighters/mannequin.kbm"; bool verbose = argc > 3;
  auto file = slurp(pack); ClipPack P; check(P.load(file.data(), file.size()), "clip pack loads", pack); if (failed) return 1;
  check(!P.load(file.data(), file.size() / 2) && !P.load(nullptr, 0), "damaged packs are refused"); P.load(file.data(), file.size());
  auto man = modelBones(model); if (man.empty()) { printf("note: no cooked mannequin, using the authoring rig\n"); man = packBones(P); }
  { // Clips on their own skeleton: legs solved by IK must land where forward kinematics puts them.
    Rig r; r.set(packBones(P)); Binding b; b.set(P, r); float worst = 0; std::string at; for (int c = 0; c < P.size(); c++) { if (P.clip(c).flags & kba::Additive) continue; for (int f = 0; f <= P.clip(c).last; f++) { PoseData p; b.sample(c, float(f), p); Solve s; s.begin(r, p); for (int k = 0; k < 2; k++) { float e = glm::distance(s.at(ToeL + k * kSide), p.foot[k].ball); if (e > worst) worst = e, at = str("%s frame %d", P.clip(c).name, f); } } } check(worst < .001f, "retargeting onto the authoring rig changes nothing", str("%.2f mm, %s", worst * 1000, at.c_str())); }
  { // Mirror twice and flip twice are identities; a flip leaves the picture in place.
    Rig r; r.set(man); Binding b; b.set(P, r); PoseData p, q; b.sample(P.find("jab_L"), 4, p); q = p; mirrorPose(r, q); mirrorPose(r, q); float e = 0; for (size_t i = 0; i < p.q.size(); i++) e = std::max(e, glm::length(log(p.q[i] * glm::conjugate(q.q[i])))); check(e < 1e-3f, "mirroring twice is the identity", str("%.5f rad", e));
    q = p; flipPose(r, q); Solve s, z; s.begin(r, p); z.begin(r, q); e = 0; int wi = 0; for (size_t i = 0; i < r.bones.size(); i++) { vec3 a = s.X[i], c = z.X[size_t(r.mirror[i])]; float d = glm::distance(a, vec3(-c.x, c.y, c.z)); if (d > e) e = d, wi = int(i); } check(e < 1e-3f, "a facing flip keeps every joint in place", str("%.3f mm (%s)", e * 1000, r.bones[size_t(wi)].name.c_str())); }

  // Whole matches on three body sizes.
  struct Stat { float worst = 0; double sum = 0; int n = 0; std::string at; void add(float v, const std::string& w) { sum += v; n++; if (v > worst) worst = v, at = w; } };
  std::map<std::string, Stat> contact, pops, drags; Stat slip, foot, torso, grip, flip, hover; std::set<int> seen; std::map<int, int> acts; int frames = 0, bad = 0, kos = 0, contacts = 0; std::vector<std::pair<float, std::string>> list;
  std::vector<std::vector<Bone>> sizes{man, packBones(P), packBones(P, 1.12f, 1.05f, 1.06f), packBones(P, .92f, .96f, 1.f)}; auto t0 = std::clock(); double solveTime = 0; (void)t0;
  for (int match = 0; match < 60; match++) {
    int p = match % 10, c = (match * 7 + 3) % 10; World w; if (!w.load(pack, sizes[size_t(match) % 4], sizes[size_t(match / 2) % 4], p, c)) { check(false, "fighters load"); return 1; } w.start(p, c, 1 + match % 3 - 1, unsigned(match * 77 + 5), match % 5 == 0);
    Player a(unsigned(match) + 1), b(unsigned(match) + 1000); std::vector<vec3> last[2], vel[2], acc[2]; Report old[2]; int oldAct[2] = {-1, -1}; float oldFace[2] = {1, -1}; bool lastMirror[2] = {false, true}; int quiet = 0; bool ko = false; Rig names; names.set(w.bones[0]); Rig names1; names1.set(w.bones[1]); int since[2] = {0, 0};
    for (int t = 0; t < 7200 && !w.m.over; t++) {
      w.keys = a.next(w.m.now.bot[0], w.m.now.bot[1]); w.foe = match % 3 == 0 ? -1 : b.next(w.m.now.bot[1], w.m.now.bot[0]); if (w.foe >= 0 || match % 3 == 0) w.tick();
      auto c0 = std::clock(); FightState before = w.m.now; w.show(); solveTime += double(std::clock() - c0) / CLOCKS_PER_SEC; if (memcmp(&before, &w.m.now, sizeof before)) bad++; frames++; bool impact = false; for (auto& e : w.m.events) impact |= e.type <= FightEvent::Clash || e.type == FightEvent::Ko; quiet = impact ? 0 : quiet + 1; if (w.m.now.result) ko = true;
      for (int i = 0; i < 2; i++) {
        auto& R = w.d.result(i); auto& r = w.d.report(i); const Rig& N = i ? names1 : names; auto& st = w.m.now.bot[i]; int act = int(st.act); acts[act]++; seen.insert(r.clip); seen.insert(r.over); std::string where = str("match %d tick %d side %d %s<-%s f%.0f", match, t, i, kActs[act], oldAct[i] < 0 ? "-" : kActs[oldAct[i]], st.frame);
        std::vector<vec3> x; for (auto& m : R.world) { x.push_back(vec3(m[3])); for (int k = 0; k < 4; k++) if (!(std::fabs(m[3][k & 3]) < 50) || !(std::fabs(glm::length(vec3(m[k % 3])) - 1) < .01f)) bad++; }
        const float k = N.hipHeight / .9f; bool gone[2] = {w.m.now.parts[i].lead >= 32, w.m.now.parts[i].rear >= 32};
        if (r.contact && w.d.report(1 - i).y < .3f && r.y < .5f) { contact[str("%s%s %d", r.clash ? "~" : "", kActs[act == Win ? (oldAct[i] == Win ? 14 : oldAct[i]) : act], act == Signature ? int(st.type) : 0)].add(r.clip == cHeadbutt ? std::fabs(r.effector.x - r.wanted.x) : glm::distance(vec2(r.effector), vec2(r.wanted)), where); contacts++; }
        for (int f = 0; f < 2; f++) { int j = N.id[ToeL + f * kSide]; if (gone[f]) continue; if (r.lock[f] && old[i].lock[f] && R.mirrored == lastMirror[i] && !last[i].empty()) { float d = glm::length(vec2(x[size_t(j)].x - last[i][size_t(j)].x, x[size_t(j)].z - last[i][size_t(j)].z)); drags[kActs[act]].add(r.drag[f], where); if (r.drag[f] <= 0 && old[i].drag[f] <= 0) slip.add(d, where); } foot.add(std::max(0.f, N.ballHeight - x[size_t(j)].y), where); }
        torso.add(std::max(0.f, .06f * k - x[size_t(N.id[Spine2])].y), where);
        if (act == KO && st.frame > 70) { float h = x[size_t(N.id[Hips])].y / k - .105f; for (int j : {FootL, FootR, ShinL, ShinR}) h = std::min(h, x[size_t(N.id[j])].y / k - .075f); hover.add(std::max(0.f, h), where); }
        if (r.gripped && w.m.now.bot[1 - i].frame <= 12) for (int h = 0; h < 2; h++) if (r.gripped >> h & 1) grip.add(r.grip[h], where);
        bool flipped = R.mirrored != lastMirror[i]; since[i]++;
        if (!last[i].empty()) { // movement of the core and limbs from one tick to the next, without the root's own step
          float dx = r.x - old[i].x, dy = r.y + r.lift - old[i].y - old[i].lift; std::vector<vec3> v(x.size()); for (size_t j = 0; j < x.size(); j++) { size_t q = flipped ? size_t(N.mirror[j]) : j; v[j] = x[j] - last[i][q] - vec3(dx, dy, 0); }
          if (flipped) { float e = 0; std::string wj; for (int z : {Hips, Spine3, Head, HandL, HandR}) { float l = glm::length(v[size_t(N.id[z])] + vec3(dx, dy, 0)); if (l > e) e = l, wj = N.bones[size_t(N.id[z])].name; } flip.add(e, where + " " + wj); }
          else if (!vel[i].empty() && quiet > 1) for (int z : {Hips, Spine3, Head, HandL, HandR, FootL, FootR}) { size_t j = size_t(N.id[z]); auto calm = [](int a) { return a <= Block || a == Win || a == KO; }; if (z != Hips && z != Spine3 && (!calm(act) || !calm(oldAct[i]))) continue; if ((z == FootL && gone[0]) || (z == FootR && gone[1])) continue; vec3 now = v[j] - vel[i][j]; if (acc[i].size() != v.size()) acc[i].assign(v.size(), vec3(0)); vec3 was = acc[i][j]; acc[i][j] = now; float jump = glm::dot(now, was) < 0 ? std::min(glm::length(now), glm::length(was)) : 0;   // out and back: one frame stands apart from its neighbours
            std::string key = str("%s<-%s", kActs[act], oldAct[i] < 0 ? "-" : kActs[oldAct[i]]); pops[key].add(jump, where + " " + N.bones[j].name); if (jump > (z == Hips || z == Spine3 || z == Head ? (calm(act) && calm(oldAct[i]) && !(act == Air && st.frame <= 3) /* the quick dip before a jump */ ? .185f : .24f) : act == Air && st.frame <= 3 ? .33f : .26f)) list.push_back({jump, where + " " + N.bones[j].name}); }
          if (flipped || quiet <= 1) acc[i].clear(); if (flipped) vel[i].clear(); else vel[i] = v;
        }
        if (static const char* dbg = getenv("KB_TRACE"); dbg) { int M, T, S; if (sscanf(dbg, "%d,%d,%d", &M, &T, &S) == 3 && M == match && S == i && std::abs(t - T) < 6) { auto p = [&](int z) { vec3 q = x[size_t(N.id[z])]; return str("(%.2f %.2f %.2f)", (q.x - r.x) * st.face, q.y, q.z); }; printf("%s x %.3f y %.3f clip %d t %.1f lock %d%d drag %.3f %.3f ball %.2f %.2f gone %d%d | hips %s head %s handL %s handR %s footL %s footR %s | eff (%.2f %.2f) want (%.2f %.2f) dist %.2f fix %.2f %.2f E %.2f %.2f shift %.2f\n", where.c_str(), r.x, r.y, r.clip, r.t, r.lock[0], r.lock[1], r.drag[0], r.drag[1], (r.ball[0].x - r.x) * st.face, (r.ball[1].x - r.x) * st.face, gone[0], gone[1], p(Hips).c_str(), p(Head).c_str(), p(HandL).c_str(), p(HandR).c_str(), p(FootL).c_str(), p(FootR).c_str(), r.effector.x, r.effector.y, r.wanted.x, r.wanted.y, std::fabs(w.m.now.bot[0].x - w.m.now.bot[1].x), r.fix.x, r.fix.y, r.from.x, r.from.y, r.shift); } }
        last[i] = x; old[i] = r; lastMirror[i] = R.mirrored; if (act != oldAct[i]) since[i] = 0; oldAct[i] = act; oldFace[i] = st.face;
      }
    }
    kos += ko;
  }
  printf("      %d frames in 60 matches, %d ended by result, %.1f us per frame for both fighters (native)\n", frames, kos, solveTime / frames * 1e6);
  check(!bad, "finite unit joint frames, state untouched"); 
  float cw = 0; std::string ca; for (auto& [k, s] : contact) { if (verbose) printf("      contact %-14s n %4d  mean %5.1f mm  worst %5.1f mm  %s\n", k.c_str(), s.n, s.sum / s.n * 1000, s.worst * 1000, s.at.c_str()); if (k[0] != '~' && s.worst > cw) cw = s.worst, ca = s.at; }
  double total = 0; int nn = 0; for (auto& [k, s] : contact) if (k[0] != '~') total += s.sum, nn += s.n; check(cw < .09f && total / nn < .005 && contacts > 500, "strikes meet (ex, ey) on the contact tick", str("%d frames, mean %.1f mm, worst %.1f mm, %s", contacts, total / nn * 1000, cw * 1000, ca.c_str()));
  check(slip.worst < .01f, "locked feet do not slide", str("n %d, worst %.2f mm per tick, %s", slip.n, slip.worst * 1000, slip.at.c_str()));
  if (verbose) for (auto& [k, s] : drags) printf("      drag    %-14s n %6d  mean %5.2f mm  worst %6.1f mm  %s\n", k.c_str(), s.n, s.sum / s.n * 1000, s.worst * 1000, s.at.c_str());
  check(foot.worst < .012f, "toe joints stay above the floor", str("deepest %.1f mm, %s", foot.worst * 1000, foot.at.c_str())); check(torso.worst < .02f, "bodies lie on the floor, not in it", str("%.1f mm, %s", torso.worst * 1000, torso.at.c_str()));
  check(hover.n > 100 && hover.worst < .03f, "and rest on more than the chest", str("n %d, %.1f mm, %s", hover.n, hover.worst * 1000, hover.at.c_str()));
  check(grip.n > 50 && grip.sum / std::max(1, grip.n) < .04, "thrower holds the victim", str("n %d, mean gap %.1f mm, worst %.1f mm, %s", grip.n, grip.sum / std::max(1, grip.n) * 1000, grip.worst * 1000, grip.at.c_str()));
  check(flip.n > 20 && flip.worst < .30f /* the fists follow a body that is on its way up */, "side changes do not jump", str("n %d, mean %.0f mm, worst %.0f mm, %s", flip.n, flip.sum / std::max(1, flip.n) * 1000, flip.worst * 1000, flip.at.c_str()));
  std::sort(list.rbegin(), list.rend()); if (verbose) { for (auto& [k, s] : pops) if (s.worst > .10f) printf("      jerk    %-24s worst %5.0f mm  %s\n", k.c_str(), s.worst * 1000, s.at.c_str()); }
  if (getenv("KB_LIST")) for (auto& l : list) printf("L %.0f %s\n", l.first * 1000, l.second.c_str()); check(list.size() < 60 && (list.empty() || list[0].first < .42f) /* with the backward roll onto the feet (11 frames of 25 cm) and a strike in the tick of a hard landing */ /* the arms swing back in two ticks for a jump, and a strike in its first two ticks has to undo the dip at once; a boot steps 37 cm when its robot is shoved while turning */, "no single-frame spike beyond a hit's own snap", str("%zu, worst %s", list.size(), list.empty() ? "-" : (str("%.0f mm ", list[0].first * 1000) + list[0].second).c_str()));
  { // Every action in every state of repair, frame by frame, from hand-made states.
    World w; w.load(pack, man, man, 0, 1); const FightState base = w.m.now; w.m.delay = 0; Rig N; N.set(man); int n = 0, wrong = 0; float low = 0, held = 0; std::string at, hat; const int acts2[] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 15, 16, 26, 27, 28, 29, 30};
    for (int hurt = 0; hurt < 6; hurt++) for (int a : acts2) for (int var = 0; var < 4; var++) {
      w.m.now = base; auto& g = w.m.now; auto& b = g.bot[0]; w.d.reset(); g.parts[0].lead = hurt == 1 || hurt == 3 ? 32.f : 0.f; g.parts[0].rear = hurt == 2 || hurt == 3 ? 32.f : 0.f; g.parts[0].head = hurt == 4 ? 32.f : 0.f; g.wear[0].left = g.wear[0].right = hurt == 5 ? 28.f : 0.f; g.wear[0].legs = hurt == 5 ? 26.f : 0.f; b.hp = hurt == 5 ? 20.f : 100.f; g.ticks = 100; if (a == KO || a == Win) g.result = a == KO ? 2.f : 1.f, w.m.freezeKO = 0;
      b.act = Idle; b.frame = 0; w.show(); b.act = float(a); b.type = float(var * 3 + hurt % 3); b.duration = a == Hit ? 22.f : a == Block ? (var & 1 ? 14.f : 2.f) : 0.f; b.last = var & 2 ? 8.f : 0.f; b.vx = a == Walk ? (var & 1 ? -.05f : .05f) * b.face : 0; g.feedback = var == 1 ? 4.f : 0.f; g.kind = float(var == 0 ? Low : var == 2 ? Boot : Jab); g.ey = 1.2f; b.chain = var % 3; g.jabSide[0] = var & 1 ? 1.f : -1.f; if (a == Air || a == AirJab || a == Dive) b.y = 1;
      std::vector<vec3> still; for (int f = 0; f < 40; f++) { b.frame = float(f); g.freeze = f == 10 && a != KO && a != Win ? 5.f : 0.f; int rep = g.freeze > 0 ? 12 : 1; for (int q = 0; q < rep; q++) { w.show(); n++; auto& R = w.d.result(0); for (auto& m : R.world) if (!(glm::length(vec3(m[3])) < 20) || !(std::fabs(glm::determinant(mat3(m))) > .97f)) wrong++; if (q == 10) { still.clear(); for (auto& m : R.world) still.push_back(vec3(m[3])); } if (q == 11) for (size_t j = 0; j < still.size(); j++) if (float e = glm::distance(still[j], vec3(R.world[j][3])); e > held) held = e, hat = str("act %d hurt %d var %d joint %zu", a, hurt, var, j);
        for (int f2 = 0; f2 < 2; f2++) if (!(f2 ? g.parts[0].rear : g.parts[0].lead)) { float y = N.ballHeight - R.world[size_t(N.id[ToeL + f2 * kSide])][3].y; if (y > low) low = y, at = str("act %d hurt %d var %d f %d", a, hurt, var, f); } if (getenv("KB_S") && f == 3 && (a == 1 || a == 11)) printf("S act %d hurt %d var %d clip %d over %d x %.2f\n", a, hurt, var, w.d.report(0).clip, w.d.report(0).over, w.d.report(0).x); seen.insert(w.d.report(0).clip); seen.insert(w.d.report(0).over); } } }
    check(!wrong && low < .02f, "every action in every state of repair", str("%d poses, toe %.1f mm under, %s", n, low * 1000, at.c_str())); check(held < .006f, "hit stop holds the pose", str("%.2f mm per frame after 10 ticks, %s", held * 1000, hat.c_str())); }
  std::string miss; for (int k = 0; k < cVictory; k++) if (!seen.count(k) && k != cSelect && k != cHurt && k != cLimp) miss += str(" %d", k); check(miss.empty(), "every clip role was played", miss.empty() ? str("%zu roles", seen.size()) : "never:" + miss);
  std::string nact; for (int k : {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 26, 27, 28, 29, 30}) if (!acts[k]) nact += std::string(" ") + kActs[k]; check(nact.empty(), "every action of the engine occurred", nact);

  { // The same fight at another display rate gives the same poses on the ticks.
    float worst = 0; std::string at; World a, b; a.load(pack, man, man, 0, 1); b.load(pack, man, man, 0, 1); auto run = [&](World& w, int per, std::vector<std::vector<vec3>>& o) { w.start(0, 1, 2, 9, false); Player p(4); for (int t = 0; t < 900; t++) { w.keys = p.next(w.m.now.bot[0], w.m.now.bot[1]); w.foe = -1; w.tick(); auto ev = w.m.events; for (int k = 0; k < per; k++) { w.show(float(k) / float(per), 1 / 60.f / float(per), k ? std::span<const FightEvent>(ev.data(), size_t(0)) : std::span<const FightEvent>(ev)); if (!k) { std::vector<vec3> x; for (int z : {Hips, Head, HandL, HandR, FootL, FootR}) { Rig r; if (o.empty()) r.set(man); static Rig R; if (!R.ok) R.set(man); x.push_back(vec3(w.d.result(0).world[size_t(R.id[z])][3])); } o.push_back(x); } } } };
    std::vector<std::vector<vec3>> x, y; run(a, 1, x); run(b, 4, y); double sum = 0; int n = 0; for (size_t t = 0; t < std::min(x.size(), y.size()); t++) for (size_t j = 0; j < x[t].size(); j++) { float e = glm::distance(x[t][j], y[t][j]); sum += e; n++; if (e > worst) worst = e, at = str("tick %zu joint %zu", t, j); if (getenv("KB_RATE") && j == 0) printf("%zu %.3f\n", t, e);  } check(sum / n < .02, "60 Hz and 240 Hz displays agree on the ticks", str("mean %.1f mm, worst %.0f mm, %s", sum / n * 1000, worst * 1000, at.c_str())); }
  World m; m.load(pack, man, man, 1, 4); std::string l; for (auto& s : m.d.missing(0)) l += " " + s; printf("stand-ins for ronin:%s\n", l.c_str());
  printf(failed ? "%d failed\n" : "all passed\n", failed); return failed != 0;
}
