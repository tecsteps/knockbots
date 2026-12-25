// Stand-in animator: two-bone IK stances and strikes on the kit skeleton
// (hips, spine_*, upperarm_L ...), only until src/anim takes over.
#include "fight/placeholder.h"
#include <algorithm>
#include <cstring>
namespace kb {
namespace {
struct Rig {
  const Skeleton* s = nullptr; std::vector<int> id;
  enum B { Hips, Sp1, Sp2, Sp3, Neck, Head, ClL, UaL, FaL, HaL, ThL, ShL, FoL, ToL, ClR, UaR, FaR, HaR, ThR, ShR, FoR, ToR, N };
  static constexpr const char* names[N] = {"hips", "spine_01", "spine_02", "spine_03", "neck", "head", "clavicle_L", "upperarm_L", "forearm_L", "hand_L", "thigh_L", "shin_L", "foot_L", "toe_L", "clavicle_R", "upperarm_R", "forearm_R", "hand_R", "thigh_R", "shin_R", "foot_R", "toe_R"};
  bool good = false; std::vector<float> curl; std::vector<int> thumb;   // fists: finger flexion about local Z, thumb folded across
  void set(const Skeleton& k) { s = &k; id.assign(N, -1); good = true; for (int i = 0; i < N; i++) { id[size_t(i)] = k.find(names[i]); if (id[size_t(i)] < 0) good = false; }
    curl.assign(k.joints.size(), 0); thumb.assign(k.joints.size(), 0);
    for (size_t i = 0; i < k.joints.size(); i++) { auto& n = k.joints[i].name; float g = n.ends_with("_L") ? -1.f : 1.f; for (auto f : {"index_0", "middle_0", "ring_0", "pinky_0"}) if (n.starts_with(f)) { int q = n[strlen(f)] - '1'; curl[i] = g * glm::radians(q == 0 ? 80.f : q == 1 ? 100.f : 66.f); } if (n.starts_with("thumb_0")) thumb[i] = (n[7] - '0') * (g < 0 ? 1 : -1); } }
  vec3 at(int b) const { return vec3(s->joints[size_t(id[size_t(b)])].bind[3]); }
};
class Placeholder : public Animator {
  struct Side { Rig rig; float hipsY = -1, lean = 0, yaw = 0; vec3 hand[2], foot[2]; bool live = false; } sd[2];
  static mat4 basis(vec3 p, vec3 y, vec3 z) { y = glm::normalize(y); z = z - y * glm::dot(y, z); z = glm::normalize(glm::length(z) < 1e-4f ? vec3(0, 0, 1) : z); vec3 x = glm::cross(y, z); return mat4(vec4(x, 0), vec4(y, 0), vec4(z, 0), vec4(p, 1)); }
  static void ik(vec3 a, vec3& t, vec3 pole, float l1, float l2, vec3& mid) {
    vec3 d = t - a; float L = std::clamp(glm::length(d), std::fabs(l1 - l2) + .001f, (l1 + l2) * .998f); vec3 u = glm::normalize(d); t = a + u * L;
    vec3 q = pole - u * glm::dot(pole, u); q = glm::normalize(glm::length(q) < 1e-4f ? vec3(0, 1, 0) : q); float c = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L); mid = a + (u * c + q * std::sqrt(std::max(0.f, 1 - c * c))) * l1;
  }
 public:
  void load(int side, const Fighter& f) override { sd[side] = {}; sd[side].rig.set(f.skeleton()); }
  void pose(int side, const FightFrame& f, Pose& out) override {
    Side& S = sd[side]; auto& J = S.rig.s->joints; auto& b = f.bot(side); auto& foe = f.bot(1 - side); size_t n = J.size();
    float t = b.frame + f.alpha; int act = int(b.act), type = int(b.type); MoveTiming mt = moveTiming(act, type);
    float st = float(mt.startup), wind = 0, ext = 0; if (mt.duration) { wind = std::sin(kPi * saturate(t / (st * .8f))); ext = std::min(smooth((t - st * .35f) / (st * .65f)), smooth((mt.duration - t) / std::max(4.f, mt.duration - st - mt.active))); }
    float dist = std::fabs(b.x - foe.x), pulse = std::sin(f.match.time * 3.6f + side * 1.7f), stride = act == Walk ? std::sin(t * .24f) * (b.vx * b.face < 0 ? -1.f : 1.f) : 0, recoil = act == Hit ? 1 - saturate(t / std::max(1.f, b.duration)) : 0;
    bool low = act == Duck || act == Low || act == Sweep || (act == Block && b.last & KeyDown), kick = act == Boot || act == Sweep || act == Dive || act == Roundhouse, punch = act == Jab || act == Low || act == Upper || act == AirJab || act == Backfist || act == Signature, jabR = act == Upper || act == Signature || f.match.now.jabSide[side] > 0;
    float fall = act == KO ? smooth((t - 4) / 32) : act == Tripped ? smooth(t / 16) * (1 - smooth((t - 22) / 14)) : act == Thrown ? std::sin(kPi * smooth(t / 36)) : 0, victory = act == Win ? smooth((t - 12) / 40) : 0, intro = f.match.delay > 0 ? std::sin(kPi * smooth(((side ? 76 : 112) - f.match.delay) / 48.f)) : 0;
    vec3 hip0 = S.rig.at(Rig::Hips); float leg = hip0.y, k = leg / .95f;
    float hy = leg - .10f * k + .008f * pulse - (low ? .30f : 0) - .05f * recoil - .05f * wind + .03f * stride * stride + .05f * victory, hx = .10f * ext + .02f * pulse * .4f - .10f * recoil - .05f * wind;
    float lean = .13f - .30f * recoil + (kick ? -.55f * ext : .16f * ext) + (low ? .2f : 0) - .10f * victory + .02f * pulse, yaw = -.55f + (punch ? (jabR ? .95f : -.35f) * ext : 0) + (act == Roundhouse ? 1.3f * ext : 0) + .4f * victory;
    if (!S.live || f.match.age < 2) { S.hipsY = hy; S.lean = lean; S.yaw = yaw; }
    float bl = 1 - std::exp(-24 * std::max(f.dt, 0.f)); S.hipsY += (hy - S.hipsY) * bl; S.lean += (lean - S.lean) * bl; S.yaw += (yaw - S.yaw) * bl;
    std::vector<mat4>& W = out.world; std::vector<char> done(n, 0); auto put = [&](int r, const mat4& m) { size_t i = size_t(S.rig.id[size_t(r)]); W[i] = m; done[i] = 1; };
    // Children follow their parent's bind offset unless posed.
    auto follow = [&](size_t upto) { for (size_t i = 0; i <= upto; i++) if (!done[i]) { int p = J[i].parent; W[i] = p < 0 ? J[i].bind : W[size_t(p)] * glm::inverse(J[size_t(p)].bind) * J[i].bind; if (float c = S.rig.curl[i]; c != 0) W[i] = glm::rotate(W[i], c, vec3(0, 0, 1)); if (int th = S.rig.thumb[i]) { mat4& h = W[size_t(S.rig.id[size_t(th > 0 ? Rig::HaL : Rig::HaR)])]; float g = th > 0 ? 1.f : -1.f; int k = std::abs(th) - 1; static const vec3 D[3] = {{.30f, .72f, .62f}, {-.62f, .52f, .58f}, {-.97f, .02f, .25f}}, Q[3] = {{-.7f, .5f, -.2f}, {-.5f, -.8f, .1f}, {-.1f, -1, 0}}; auto ax = [&](vec3 v) { return vec3(h[2]) * v.x + vec3(h[0]) * (v.y * g) + vec3(h[1]) * v.z; }; W[i] = basis(vec3(W[i][3]), ax(D[k]), ax(Q[k])); } done[i] = 1; } };
    auto turned = [&](int r, vec3 pos, float yw, float ln) { mat4 m = J[size_t(S.rig.id[size_t(r)])].bind; m[3] = vec4(0, 0, 0, 1); m = glm::rotate(mat4(1), yw, vec3(0, 1, 0)) * m; m = glm::rotate(mat4(1), -ln, vec3(0, 0, 1)) * m; m[3] = vec4(pos, 1); return m; };
    vec3 hp(hx, S.hipsY, 0), pos = hp; put(Rig::Hips, turned(Rig::Hips, hp, S.yaw * .55f, S.lean * .3f));
    const int sp[5] = {Rig::Sp1, Rig::Sp2, Rig::Sp3, Rig::Neck, Rig::Head}; const float ky[5] = {.7f, .85f, 1, .45f, .12f}, kl[5] = {.6f, .8f, 1, .7f, .25f}; int prev = Rig::Hips;
    for (int i = 0; i < 5; i++) { mat4 pw = W[size_t(S.rig.id[size_t(prev)])] * glm::inverse(J[size_t(S.rig.id[size_t(prev)])].bind); pos = vec3(pw * vec4(S.rig.at(sp[i]), 1)); put(sp[i], turned(sp[i], pos, S.yaw * ky[i], S.lean * kl[i])); prev = sp[i]; }
    for (int s = 0; s < 2; s++) {   // 0 left (far side), 1 right (near the camera)
      int o = s ? Rig::ClR - Rig::ClL : 0; float z = s ? 1.f : -1.f; bool front = !s;
      mat4 pw = W[size_t(S.rig.id[Rig::Sp3])] * glm::inverse(J[size_t(S.rig.id[Rig::Sp3])].bind); put(Rig::ClL + o, pw * J[size_t(S.rig.id[size_t(Rig::ClL + o)])].bind); vec3 sh = vec3(pw * vec4(S.rig.at(Rig::UaL + o), 1));
      float mine = punch && jabR == bool(s) ? ext : 0;
      vec3 h = front ? vec3(hx + .47f, S.hipsY + .56f, -.13f) : vec3(hx + .30f, S.hipsY + .50f, .15f); h += vec3(.012f * pulse, .018f * std::sin(f.match.time * 3.6f + side * 1.7f + s), 0);
      if (act == Block) h = vec3(hx + .36f, S.hipsY + (low ? .38f : .58f), z * .10f); if (act == Throw) h = glm::mix(h, vec3(std::min(.9f, dist - .1f), S.hipsY + .35f, z * .17f), ext);
      vec3 hit(std::clamp(dist - .22f, .5f, 1.25f), act == Upper ? 1.62f * k : act == Low ? .95f * k : act == AirJab ? .8f : 1.42f * k, z * .03f);
      h = glm::mix(h, hit, mine); h.x -= .12f * wind * (punch && jabR == bool(s)); h -= vec3(.32f, .12f, 0) * recoil; h = glm::mix(h, vec3(hx + .1f, S.hipsY + (s ? 1.05f : .3f), z * .42f), std::max(victory, intro * .8f)); h.z += z * .25f * fall;
      if (!S.live) S.hand[s] = h; S.hand[s] += (h - S.hand[s]) * (1 - std::exp(-(mine > 0 ? 60.f : 26.f) * std::max(f.dt, 0.f))); vec3 tip = S.hand[s], mid;
      float l1 = glm::distance(S.rig.at(Rig::UaL + o), S.rig.at(Rig::FaL + o)), l2 = glm::distance(S.rig.at(Rig::FaL + o), S.rig.at(Rig::HaL + o)); ik(sh, tip, vec3(-.35f, -.9f, z * .55f), l1, l2, mid);
      vec3 bend = -glm::normalize(mid - (sh + tip) * .5f + vec3(0, -1e-3f, 0)); put(Rig::UaL + o, basis(sh, mid - sh, bend)); put(Rig::FaL + o, basis(mid, tip - mid, bend)); vec3 fd = glm::normalize(tip - mid); put(Rig::HaL + o, basis(tip, glm::normalize(fd * .85f + vec3(.35f, .05f, 0)), glm::mix(bend, vec3(0, 1, 0), .8f)));
      mat4 hw = W[size_t(S.rig.id[Rig::Hips])] * glm::inverse(J[size_t(S.rig.id[Rig::Hips])].bind); vec3 th = vec3(hw * vec4(S.rig.at(Rig::ThL + o), 1)); float ankle = S.rig.at(Rig::FoL + o).y;
      bool striking = kick && s == 1; vec3 ft = front ? vec3(.30f * k, ankle, -.13f) : vec3(-.32f * k, ankle + .035f, .15f); ft.x += (front ? 1.f : -1.f) * stride * .15f; ft.y += act == Walk ? std::max(0.f, z * std::cos(t * .24f)) * .09f : 0;
      if (b.y > .01f) { ft.y += front ? .32f : .16f; ft.x *= .5f; } if (striking) { vec3 cham(.25f, .75f * k, .22f), end(std::clamp(dist - .1f, .7f, 1.1f), act == Sweep ? .2f : act == Dive ? .35f : 1.35f * k, .05f); ft = glm::mix(ft, cham, wind * (1 - ext)); ft = glm::mix(ft, end, ext); }
      if (!S.live) S.foot[s] = ft; S.foot[s] += (ft - S.foot[s]) * (1 - std::exp(-(striking ? 70.f : 28.f) * std::max(f.dt, 0.f))); vec3 an = S.foot[s], kn; l1 = glm::distance(S.rig.at(Rig::ThL + o), S.rig.at(Rig::ShL + o)); l2 = glm::distance(S.rig.at(Rig::ShL + o), S.rig.at(Rig::FoL + o));
      ik(th, an, vec3(1, .1f, z * (front ? .25f : .55f)), l1, l2, kn); vec3 kf = glm::normalize(kn - (th + an) * .5f + vec3(1e-3f, 0, 0)); put(Rig::ThL + o, basis(th, kn - th, kf)); put(Rig::ShL + o, basis(kn, an - kn, kf));
      float fy = front ? -.14f : -.85f; vec3 fwd(std::cos(fy), 0, -std::sin(fy) * 1.f), off = S.rig.at(Rig::ToL + o) - S.rig.at(Rig::FoL + o); float flat = std::hypot(off.x, off.z), lift = striking ? ext : 0; vec3 dir = glm::mix(fwd * flat + vec3(0, off.y + (front ? 0 : -.035f), 0), vec3(.25f, 1, 0) * flat, lift * .8f);
      put(Rig::FoL + o, basis(an, dir, vec3(0, 1, 0))); put(Rig::ToL + o, basis(an + dir, glm::mix(fwd, vec3(.2f, 1, 0), lift * .8f), vec3(0, 1, 0)));
    }
    S.live = true; follow(n - 1);
    // Actuator halves aim at each other so pistons stay closed.
    for (size_t i = 0; i < n; i++) if (J[i].name.starts_with("act_") && J[i].name.ends_with("_a")) { int o = S.rig.s->find(J[i].name.substr(0, J[i].name.size() - 1) + "b"); if (o < 0) continue; vec3 a(W[i][3]), c(W[size_t(o)][3]); if (glm::distance(a, c) < 1e-4f) continue; vec3 za(W[i][2]), zb(W[size_t(o)][2]); W[i] = basis(a, c - a, za); W[size_t(o)] = basis(c, a - c, zb); }
    mat4 R(1); float air = act == Thrown ? 0 : b.y; vec3 root(b.x, b.y, 0); (void)air;
    R = glm::translate(R, root); R = glm::scale(R, vec3(b.face, 1, 1));
    if (fall > 0) { R = glm::translate(R, vec3(0, .14f * fall + .4f * std::sin(kPi * fall) * (act == KO), 0)); R = glm::rotate(R, fall * kPi * .5f * (act == Thrown ? 1.8f : 1.f), vec3(0, 0, 1)); }
    for (auto& m : W) m = R * m; out.mirrored = b.face < 0;
  }
};
}  // namespace
std::unique_ptr<Animator> makePlaceholderAnimator() { return std::make_unique<Placeholder>(); }
}  // namespace kb
