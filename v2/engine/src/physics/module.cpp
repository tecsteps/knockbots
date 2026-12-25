#include "physics/module.h"
#include "anim/clock.h"
#include "fight/camera.h"
#include "physics/pieces.h"
#include "physics/secondary.h"
#include <algorithm>
namespace kb {
namespace {
using namespace phys;
struct Piece { ModelPtr model; uint64_t modules = 0; std::vector<mat4> pose; std::vector<Rows> palette, prev; bool mirrored = false; int side = 0; float wear = 0; int body = -1; };
struct Runtime final : Physics {
  struct Tip { int joint, part; vec3 p; float r; };                           // a point of the outline, in the space of its joint
  struct Side { std::vector<Tip> tips; Fighter who; std::vector<anim::Bone> bones; std::vector<mat4> bind; Secondary soft; std::vector<int> pushers; uint32_t gone = 0; vec3 root{0}, speed{0}; };
  Side s[2]; Bodies bodies; std::vector<Piece> pieces; bool live = false; float time = 0; int warm = 0; anim::Clock clock; std::vector<Rows> nothing;
  static int robotOf(const std::string& name) { for (int r = 0; r < 10; r++) if (name == kFighterNames[r]) return r; return -1; }
  void load(int side, const Fighter& f) override {
    Side& S = s[side]; S = Side{}; S.who = f; for (auto& j : f.skeleton().joints) S.bones.push_back({j.name, j.parent, j.t, j.r}), S.bind.push_back(j.bind);
    S.soft.set(S.bones, f.name); for (const char* n : {"foot_L", "foot_R", "shin_L", "shin_R", "hips"}) S.pushers.push_back(f.skeleton().find(n)); warm = 90; reset();
    // The outline of head, limbs and shells is in the hull table; trunk, chimneys and wings have a few points of their own, tails are followed at their joints.
    auto& J = f.skeleton().joints; std::vector<int> part(J.size(), -1); for (size_t j = 0; j < J.size(); j++) { if (J[j].parent >= 0) part[j] = part[size_t(J[j].parent)]; for (int p = 0; p < Parts; p++) if (J[j].name == kBone[p]) part[j] = p; S.tips.push_back({int(j), part[j], vec3(0), J[j].name == "root" ? 0.f : .08f}); }
    const int robot = robotOf(f.name); if (robot >= 0) for (int p = 0; p < Parts; p++) { vec3 lo, hi; bounds(*f.model, f.model->moduleBit(kModule[p]), lo, hi); if (lo.x > hi.x) continue; for (auto& b : outline(robot, p, lo, hi)) if (int j = f.skeleton().find(b.bone); j >= 0) S.tips.push_back({j, p, vec3(J[size_t(j)].invBind * vec4(b.p, 1)), 0}); }
    for (auto& [bone, d] : farPoints(robot)) if (int j = f.skeleton().find(bone); j >= 0) S.tips.push_back({j, part[size_t(j)], vec3(J[size_t(j)].invBind * vec4(vec3(J[size_t(j)].bind[3]) + d, 1)), 0});
  }
  static void measure(const Side& S, const Pose& P, Reach& o) {
    o = {1e9f, -1e9f, 0, true}; for (auto& t : S.tips) { if (t.r <= 0 && t.p == vec3(0)) continue; if (t.part >= 0 && (S.gone >> t.part & 1)) continue; const vec3 v(P.world[size_t(t.joint)] * vec4(t.p, 1)); o.left = std::min(o.left, v.x - t.r); o.right = std::max(o.right, v.x + t.r); o.top = std::max(o.top, v.y + t.r); }
  }
  void reset() override { live = false; bodies.clear(); pieces.clear(); for (auto& S : s) S.soft.reset(); }
  static void bounds(const Model& m, uint64_t bits, vec3& lo, vec3& hi) { lo = vec3(1e9f); hi = vec3(-1e9f); for (auto& p : m.prims) if (p.module < 64 && bits >> p.module & 1) lo = glm::min(lo, glm::make_vec3(p.bmin)), hi = glm::max(hi, glm::make_vec3(p.bmax)); }
  void tear(int i, int part, uint32_t before, const FightFrame& f, const Pose& pose) {
    Side& S = s[i]; const Model& m = *S.who.model; const std::string name = kModule[part]; auto bits = [&](const std::string& n) { return m.moduleBit(n) | m.moduleBit((pose.mirrored ? "decal_flip@" : "decal@") + n); };
    Piece p; p.modules = bits(name); if (!p.modules) return; vec3 lo, hi; bounds(m, m.moduleBit(name), lo, hi); p.modules |= m.moduleBit("cap_" + name);
    int rider = part == ArmL ? PauldronL : part == ArmR ? PauldronR : part == LegL ? ShinL : part == LegR ? ShinR : -1; if (rider >= 0 && !(before >> rider & 1)) p.modules |= bits(kModule[rider]);
    const int robot = robotOf(S.who.name); auto balls = shape(S.bones, S.bind, pose.world, part, lo, hi, robot); if (balls.empty()) return;
    if (robot >= 0 && rider >= 0 && !(before >> rider & 1)) { bounds(m, m.moduleBit(kModule[rider]), lo, hi); if (lo.x < hi.x) for (auto& b : shape(S.bones, S.bind, pose.world, rider, lo, hi, robot)) balls.push_back(b); }      // it rests on the shell it still wears
    vec3 c(0); for (auto& b : balls) c += b.p; c /= float(balls.size());
    Launch l = launch(f.match.now, i, part, c, S.speed); int at = bodies.add(std::move(balls), l.v, l.spin); if (at < 0) return;
    p.model = S.who.model; p.pose = pose.world; p.mirrored = pose.mirrored; p.side = i; p.wear = saturate(1 - f.match.now.bot[i].hp / kMaxHp); p.body = at; std::erase_if(pieces, [&](auto& o) { return o.body == at; }); pieces.push_back(std::move(p));
  }
  void step(const FightFrame& f, Pose poses[2]) override {
    if (f.match.time < time) reset(); time = f.match.time; const float now = clock.take(f), dt = now * (f.match.frozen() ? .25f : 1.f);   // almost still in the hit stop, like everything else
    std::vector<Ball> push; for (int i = 0; i < 2; i++) {
      Side& S = s[i]; auto& P = poses[i]; if (!S.who.model || P.world.size() != S.bones.size()) return; S.soft.step(P.world, P.mirrored, dt); measure(S, P, kb::reach[i]);
      vec3 r = P.world[0][3]; if (now <= 1e-4f && live) {} else if (live) S.speed += ((r - S.root) / now - S.speed) * .5f; else S.speed = vec3(0); if (now > 1e-4f || !live) S.root = r; const float k = S.pushers[2] >= 0 ? S.bind[size_t(S.pushers[2])][3].y / .48f : 1; for (int j : S.pushers) if (j >= 0) push.push_back({vec3(P.world[size_t(j)][3]), .13f * k});
    }
    for (int i = 0; i < 2; i++) { uint32_t g = lost(f.match.now, i), fresh = live ? g & ~s[i].gone : 0; for (int p = 0; p < Parts; p++) if (fresh >> p & 1) { int host = p == PauldronL ? ArmL : p == PauldronR ? ArmR : p == ShinL ? LegL : p == ShinR ? LegR : -1; if (host >= 0 && (g >> host & 1)) continue; tear(i, p, s[i].gone, f, poses[i]); } s[i].gone = g; }   // armour that goes with its limb flies on it
    live = true; bodies.step(dt, push);
    if (!f.repeat) for (auto& p : pieces) { mat4 M = bodies.motion(p.body); auto& J = p.model->skeleton.joints; bool first = p.palette.empty(); if (first || !bodies.body(p.body).asleep || p.prev.empty()) { std::vector<Rows> now(J.size()); for (size_t j = 0; j < J.size(); j++) now[j] = rows(M * p.pose[j] * J[j].invBind); p.prev = first ? now : std::move(p.palette); p.palette = std::move(now); } else p.prev = p.palette; }
  }
  void draw(FrameInput& out) override {
    // The renderer builds a pipeline when it first meets a draw. Loose parts are not fighters, so without
    // this the first torn-off arm would be missing pieces for a moment: show it all parts at size zero.
    if (warm > 0) { warm--; for (auto& S : s) if (S.who.model) { nothing.resize(std::max(nothing.size(), S.bones.size()), Rows{}); } for (auto& S : s) if (S.who.model) for (bool flip : {false, true}) { DrawModel d; d.model = S.who.model.get(); d.palette = {nothing.data(), S.bones.size()}; d.mirrored = flip; d.loose = true; out.draws.push_back(d); } }
    for (auto& p : pieces) { DrawModel d; d.model = p.model.get(); d.palette = p.palette; d.prevPalette = p.prev; d.modules = p.modules; d.mirrored = p.mirrored; d.fighter = -2 - p.side; d.loose = true; d.wear = p.wear; out.draws.push_back(d); }
  }
};
}  // namespace
std::unique_ptr<Physics> makePhysics() { return std::make_unique<Runtime>(); }
}  // namespace kb
