#include "anim/module.h"
#include "anim/clock.h"
#include "anim/director.h"
#include "anim/victory_web.h"
#include "anim/victory_camera.h"
#include "fight/placeholder.h"
#include <cstdio>
namespace kb {
namespace {
using namespace anim;
struct Runtime final : Animator {
  Director director; std::unique_ptr<Animator> fallback;    // without a clip pack the engine's placeholder moves the robots
  enum { Idle_, Loading, Loaded, Failed } shared = Idle_; bool own[2] = {}; std::vector<uint8_t> ownPack[2]; int serial[2] = {}; Fighter who[2]; bool set[2] = {}; std::string dir;
  float time = 0, ticks = 0; Clock clock; victory::Table table; victory::Lens lens;
  bool touch(int side, vec3& at) const override { return !fallback && director.touch(side, at); }
  void camera(float ratio, Camera& c) override { if (fallback) return; auto s = director.stage(); if (!s.move) { lens.reset(); return; } lens.frame(c, s.move->shots, s.frame, s.x, s.face, s.low, ratio); }
  Runtime() { director.pick = [this](int i, auto& all, auto& w, bool shared, uint32_t seed) { return victory::pick(who[i].name, all, w, shared, seed); }; }
  // Fetched behind the fight: nobody waits for them, and without them a winner has win_a and win_b.
  void fetchVictory(int i) { auto t = table.find(who[i].name); if (t == table.end()) return; int s = serial[i]; assets::bytes(dir + "victory_" + who[i].name + ".kba", [this, i, s, all = t->second](const uint8_t* p, size_t n) { if (s == serial[i] && p && !fallback) director.victories(i, p, n, all); }); }
  // Thickness of the body: the torso module's bounds around the spine.
  static void depth(const Model& m, float& back, float& front) {
    uint64_t core = m.moduleBit("core"); int j = m.skeleton.find("spine_02"); if (!core || j < 0) return; float x = m.skeleton.joints[size_t(j)].bind[3].x, lo = 1e9f, hi = -1e9f;
    for (auto& p : m.prims) if (core >> p.module & 1 && p.module < 64) lo = std::min(lo, p.bmin[0]), hi = std::max(hi, p.bmax[0]);
    if (hi > lo) back = std::clamp(x - lo, .10f, .32f), front = std::clamp(hi - x, .10f, .32f);
  }
  std::map<std::string, Shell> bodies;   // one small file per robot, fetched behind the fight
  void dressShell(int i) { if (auto b = bodies.find(who[i].name); b != bodies.end()) director.shell(i, b->second); else director.shell(i, {}); }
  void setup(int i) {
    if (bodies.try_emplace(who[i].name).second) assets::bytes(dir + "shell_" + who[i].name + ".bin", [this](const uint8_t* p, size_t n) { if (!p) return; for (auto& [k, s] : shells(p, n)) bodies[k] = std::move(s); for (int k = 0; k < 2; k++) if (set[k]) dressShell(k); });
    set[i] = true; std::vector<Bone> b; for (auto& j : who[i].skeleton().joints) b.push_back({j.name, j.parent, j.t, j.r});
    float back = 0, front = 0; depth(*who[i].model, back, front);
    if (!director.fighter(i, who[i].id, std::move(b), ownPack[i].empty() ? nullptr : ownPack[i].data(), ownPack[i].size(), back, front)) { printf("anim: %s does not have the contract's skeleton, using the placeholder\n", who[i].name.c_str()); fail(); return; }
    auto miss = director.missing(i); if (!miss.empty()) { std::string s; for (auto& m : miss) s += " " + m; printf("anim: stand-ins for %s:%s\n", who[i].name.c_str(), s.c_str()); }
    dressShell(i); director.reset(); if (!table.empty()) fetchVictory(i); else if (i == 1) assets::bytes(dir + "victory.txt", [this](const uint8_t* p, size_t n) { if (!p) return; table = victory::parse(p, n); for (int k = 0; k < 2; k++) if (set[k]) fetchVictory(k); });
  }
  void fail() { if (fallback) return; shared = Failed; fallback = makePlaceholderAnimator(); for (int i = 0; i < 2; i++) if (who[i].model) fallback->load(i, who[i]); }
  void fetchOwn(int i) {
    int s = serial[i]; if (!(director.pack().robots >> who[i].id & 1)) { own[i] = true; return; }
    assets::bytes(dir + who[i].name + ".kba", [this, i, s](const uint8_t* p, size_t n) { if (s != serial[i]) return; if (p) ownPack[i].assign(p, p + n); own[i] = true; });
  }
  void load(int side, const Fighter& f) override {
    who[side] = f; own[side] = set[side] = false; ownPack[side].clear(); serial[side]++; if (fallback) { fallback->load(side, f); return; }
    if (shared == Loaded) { fetchOwn(side); return; } if (shared == Loading) return;
    shared = Loading; dir = f.model->url.substr(0, f.model->url.rfind('/') + 1) + "clips/";
    assets::bytes(dir + "shared.kba", [this](const uint8_t* p, size_t n) { if (!p || !director.shared(p, n)) { printf("anim: no clip pack, using the placeholder\n"); fail(); return; } shared = Loaded; for (int i = 0; i < 2; i++) if (who[i].model) fetchOwn(i); });
  }
  bool ready() const override {
    if (fallback) return fallback->ready(); if (shared != Loaded || !own[0] || !own[1]) return false;
    auto* self = const_cast<Runtime*>(this); for (int i = 0; i < 2; i++) if (!set[i]) self->setup(i); return !fallback || fallback->ready();
  }
  void pose(int side, const FightFrame& f, Pose& out) override {
    if (fallback) return fallback->pose(side, f, out); if (!ready()) return;
    if (side == 0) {                                          // both bodies depend on each other: solve once, hand out twice
      // A new round or a jump in the stream (the round clock runs down): no blending from the old pose.
      if (f.match.time < time || f.match.now.ticks > ticks || f.match.now.ticks < ticks - 30) director.reset(); time = f.match.time; ticks = f.match.now.ticks;
      director.frame({f.match, f.alpha, clock.take(f), f.time, f.events, f.predicted}); for (auto& c : director.cues) victory::cue(who[c.side].name, c); director.cues.clear();
    }
    auto& r = director.result(side); out.world = r.world; out.mirrored = r.mirrored; out.air = nullptr; out.airTime = -1; out.fire = 1; out.eyes = director.eyes(side);
    if (auto st = director.stage(); st.move && st.side == side) {      // what the victory move breathes out, for the effects and the robot's fire
      out.air = &st.move->air; out.airTime = st.frame; auto& q = st.move->fire;
      for (size_t i = 0; i < q.size(); i++) if (st.frame >= q[i].x) out.fire = i + 1 < q.size() ? glm::mix(q[i].y, q[i + 1].y, saturate((st.frame - q[i].x) / std::max(.01f, q[i + 1].x - q[i].x))) : q[i].y;
    }
  }
};
}  // namespace
std::unique_ptr<Animator> makeAnimator() { return std::make_unique<Runtime>(); }
}  // namespace kb
