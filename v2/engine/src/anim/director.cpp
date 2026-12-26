#include "anim/director.h"
#include "anim/give.h"
#include "anim/bearing.h"
#include <algorithm>
#include <cstring>
namespace kb::anim {
namespace {
const char* const kClipNames[Clips] = {"idle", "walk_f", "walk_b", "duck_in", "duck", "block", "block_in", "block_low", "block_hit", "block_low_hit", "block_perfect",
  "jab_L", "jab_R", "jab_hook_L", "jab_hook_R", "jab_over_L", "jab_over_R", "boot_R", "boot_L", "roundhouse", "sweep", "upper", "upper_L", "headbutt", "backfist_R", "backfist_L", "low_L", "low_R",
  "jump", "jump_f", "jump_b", "land", "land_f", "land_b", "land_hard", "dive_R", "dive_L", "airjab_L", "airjab_R", "hit_high", "hit_mid", "hit_low", "hit_heavy", "hit_launch", "guard_break",
  "tripped", "throw", "thrown", "throw_lift", "", "ko", "ko_floor", "win_a", "win_b", "intro", "select", "hurt_add", "limp_add",
  "one_leg_L", "one_leg_L_f", "one_leg_L_b", "one_leg_R", "one_leg_R_f", "one_leg_R_b", "no_legs", "no_legs_f", "no_legs_b", "", "", "", "", ""};
const char* const kSignatures[10] = {"sig_circuit_breaker", "sig_crimson_arc", "sig_ascension", "sig_aftershock", "sig_sidewinder", "sig_rebound", "sig_cold_snap", "sig_gravity_well", "sig_boiler_punch", "sig_rift_claw"};
// Three throw in a way of their own; the thrown one has a clip to go with each. Up to the slam, then he lies and gets up like everybody else.
const char* const kOwnLift[3] = {"throw_lift_halo", "throw_lift_echo", "throw_lift_anubis"}; const char* const kOwnThrown[3] = {"thrown_halo", "thrown_echo", "thrown_anubis"};
const char* const kThrowStyle[3] = {"throw_lift_hoist", "throw_lift_vault", "throw_lift_shoulder"};
// Until a robot's own signature exists, a shared strike is retimed to its frames.
const ClipId kSignatureStandIn[10] = {cOverR, cBackfistR, cUpper, cThrow, cSweep, cDiveR, cThrow, cThrow, cOverR, cUpper};
struct StandIn { ClipId id, use; bool mirror; };
const StandIn kStandIns[] = {{cHookL, cJabL, false}, {cHookR, cJabR, false}, {cOverL, cJabL, false}, {cOverR, cJabR, false}, {cJabL, cJabR, false}, {cJabR, cJabL, false}, {cLowL, cLowR, false}, {cLowR, cLowL, false}, {cAirjabL, cAirjabR, false}, {cAirjabR, cAirjabL, false},
  {cBootL, cBootR, true}, {cDiveL, cDiveR, true}, {cUpperL, cUpper, true}, {cBackfistL, cBackfistR, true}, {cHitLow, cHitMid, false}, {cHitHeavy, cHitMid, false}, {cHitLaunch, cHitHeavy, false}, {cGuardBreak, cHitHeavy, false}, {cHitHigh, cHitMid, false},
  {cBlockIn, cBlock, false}, {cBlockLow, cDuck, false}, {cBlockLowHit, cBlockLow, false}, {cBlockHit, cBlock, false}, {cBlockPerfect, cBlockHit, false}, {cKoFloor, cKo, false}, {cWinB, cWinA, false}, {cOneR, cOneL, true}, {cOneRF, cOneLF, true}, {cOneRB, cOneLB, true}, {cDuckIn, cDuck, false}, {cJumpF, cJump, false}, {cJumpB, cJump, false}, {cLandF, cLand, false}, {cLandB, cLand, false}, {cLandHard, cLand, false}, {cSelect, cIdle, false}};
constexpr float kGravity = .0085f;                       // rules, per tick
constexpr float kDrawn = .16f;                           // how close a boot comes to the hip when the knees are drawn up
constexpr float kStagger = .3f;                          // a push that carries him further than this (metres) takes catching steps
// Jump and landing, the same rules and numbers as v2/ui/app/leap.js. The flight clips hold the dip, the push and the reach for the floor: frame = tick of a standard jump, 37 = touch-down.
constexpr float kFlight = 37, kPushHold = 3.4f, kPushFree = 8, kHop = 26, kSecond = .115f;   // the boots stay where they stood, then come under him; the second one is this high when the first one touches
float floorTicks(float y, float v) { float u = v + kGravity / 2; return std::max(1.f, std::ceil((u + std::sqrt(std::max(0.f, u * u + 2 * kGravity * y))) / kGravity - 1e-3f)); }
// Frame of hit_launch at which a robot of this weight stops tipping: the trunk never leans further than about 55 degrees, the heavy ones 40, because he comes down
// on his feet (rules) and must not stand up in the air. The three acrobats go on over instead: one whole turn backwards, onto their feet.
constexpr float kTip[10] = {4.7f, 4.5f, 4.8f, 3.6f, 4.8f, 4.8f, 3.8f, 4.6f, 3.7f, 4.5f};
bool tumbles(int id) { return id == 2 || id == 4 || id == 5; }
float rise(float f) { f = std::clamp(f, 0.f, kFlight); auto at = [](int n) { return n >= int(kFlight) ? 0.f : float(n) * .15f - kGravity * float(n * (n - 1)) / 2; }; int i = std::min(int(kFlight) - 1, int(f)); return lerp(at(i), at(i + 1), f - float(i)); }
bool pulled(const FightState& g, int i) { return int(g.kind) == Signature && int(g.bot[1 - i].type) == sig::Anubis && g.bot[i].vx * g.bot[i].face > .02f; }      // Gravity Well: towards him, not away
float over(float e, float n) { float u = e / n; return 5 + std::sqrt((kFlight - 10) / n) * n * u * (1 - u) * (1 - 2 * u) + (kFlight - 10) * u * u * (3 - 2 * u); }   // a shorter or longer jump: the push and the reach at their own pace, the way between them stretched
bool tired(const BotState& b) { return b.hp < 52.5f; }
constexpr float kTired[10] = {1, 1, 1, 1.2f, .5f, 1, 1, 1, 1.1f, 0}, kWeary[10] = {0, 0, 0, .6f, .8f, 0, 0, 0, 0, 1};      // how much of the shared layer, and of bearing::weary, a body needs before it shows
int landing(float vx, int still, int f, int b) { return vx > .012f ? f : vx < -.012f ? b : still; }
float decay(float ticks, float half) { return std::exp2(-ticks / half); }
bool hoist(int id) { return id == 0 || id == 3 || id == 8; }
bool vault(int id) { return id == 2 || id == 5 || id == 7; }
int ownWay(int id) { return id == 2 ? 0 : id == 5 ? 1 : id == 7 ? 2 : -1; }
bool wave(int id) { return id == 1 || id == 3 || id == 6 || id == 7; }   // signatures without a striking limb at the victim
// Offset x0 with speed v0 fades to exactly zero after T ticks, without overshoot (Bollo, GDC 2018).
float inertia(float x0, float v0, float T, float t) {
  if (t >= T || std::fabs(x0) < 1e-6f) return 0; float s = x0 < 0 ? -1.f : 1.f; x0 *= s; v0 = std::min(v0 * s, 0.f); if (v0 < 0) T = std::min(T, -5 * x0 / v0); if (t >= T) return 0;
  float a0 = std::max(0.f, (-8 * v0 * T - 20 * x0) / (T * T)), T2 = T * T, A = -(a0 * T2 + 6 * v0 * T + 12 * x0) / (2 * T2 * T2 * T), B = (3 * a0 * T2 + 16 * v0 * T + 30 * x0) / (2 * T2 * T2), C = -(3 * a0 * T2 + 12 * v0 * T + 20 * x0) / (2 * T2 * T);
  return s * (((((A * t + B) * t + C) * t + a0 / 2) * t + v0) * t + x0);
}
vec3 inertia(vec3 x0, vec3 v0, float T, float t) { float l = glm::length(x0); if (l < 1e-6f) return vec3(0); vec3 n = x0 / l; return n * inertia(l, glm::dot(v0, n), T, t); }
vec3 limit(vec3 v, float m) { float l = glm::length(v); return l > m ? v * (m / l) : v; }
void spring(Spring& s, float ticks, float hz, float damping) { float w = 2 * kPi * hz / 60; for (; ticks > 1e-4f;) { float h = std::min(ticks, .5f); s.v += (-w * w * s.x - 2 * damping * w * s.v) * h; s.x += s.v * h; ticks -= h; } }
float arch(int id, float f) { float lift = saturate((f - 2) / (hoist(id) ? 10.f : 11.f)), drop = saturate((f - (hoist(id) ? 15 : 13)) / (hoist(id) ? 9.f : 11.f)); return (hoist(id) ? 2.03f : vault(id) ? 2.14f : 1.89f) * smooth(lift) * (1 - drop * drop); }   // a thrown robot's height
// Positions a fraction of a tick after g, by the engine's own rules.
void predict(const FightState& g, float a, float x[2], float y[2]) {
  for (int i = 0; i < 2; i++) { x[i] = g.bot[i].x; y[i] = g.bot[i].y; }
  if (a <= 0 || g.result || g.freeze > 0) return;
  for (int i = 0; i < 2; i++) {
    auto& v = g.bot[i]; if (v.action() != Thrown || v.frame >= 24) continue;
    int id = int(g.bot[1 - i].type); float f = std::min(24.f, v.frame + a), u = f / 24, k = u * u * (3 - 2 * u), end = g.landing + 1.94f * g.throwDirection; x[1 - i] = g.throwOrigin + k * (end - g.throwOrigin); x[i] = g.victimOrigin + k * (g.landing - g.victimOrigin);
    y[i] = arch(id, f); return;
  }
  const bool cross = crossing(g);
  for (int i = 0; i < 2; i++) if (crossing(g, i)) {      // decide() in the rules: Viper is led past him tick by tick, and both leave him room at the wall
    const BotState& b = g.bot[i]; const int o = 1 - i; const float left = g.sig[i].hold, to = x[o] + b.face * 1.3f, room = std::clamp(to, -4.6f, 4.6f);
    if (int(b.type) == 4 && left > 0) { if (room != to) x[o] -= b.face * .09f * a; x[i] += (room - x[i]) / left * a; } else if (int(b.type) == 5 && b.y > 0 && g.bot[o].x * b.face > 3.3f) x[o] -= b.face * .05f * a;
  }
  for (int i = 0; i < 2; i++) { auto& b = g.bot[i]; x[i] = std::clamp(x[i] + b.vx * a, -4.6f, 4.6f); if (b.y > 0 || b.vy > 0) y[i] = std::max(0.f, b.y + b.vy * a); }
  if (!cross && y[0] < .85f && y[1] < .85f && std::fabs(x[0] - x[1]) < 1.14f) { float f = g.bot[0].x < g.bot[1].x ? 1.f : -1.f, m = std::clamp((x[0] + x[1]) / 2, -4.03f, 4.03f); const float most = .06f; x[0] += std::clamp(m - f * .57f - x[0], -most, most); x[1] += std::clamp(m + f * .57f - x[1], -most, most); }   // a wider push after a jump is spread out by roots()
}
// Engine frame to clip frame. The contract makes them equal; a stand-in keeps its contact on the engine's frames.
float retime(const kba::Clip& c, const sig::Blow& m, float f) {
  if (!m.duration || (c.duration == m.duration && c.startup == m.startup && c.active == m.active)) return f; if (c.startup < 0) return f * c.last / m.duration;
  float s = m.startup, e = s + m.active, d = m.duration, S = c.startup, E = S + c.active, D = c.last; return f < s ? f * S / s : f < e ? S + (f - s) * (E - S) / (e - s) : E + (f - e) * (D - E) / std::max(1.f, d - e);
}
}  // namespace

bool Director::fighter(int side, int id, std::vector<Bone> bones, const uint8_t* own, size_t n, float back, float front) {
  Side& s = f_[side]; s = Side{}; s.id = std::clamp(id, 0, 9); if (!s.rig.set(std::move(bones)) || !pack_.size()) return false;
  s.rig.backDepth = back > 0 ? back : .18f * s.rig.hipHeight / .9f; s.rig.frontDepth = front > 0 ? front : s.rig.backDepth;
  if (!s.shared.set(pack_, s.rig)) return false; bool has = own && s.own.load(own, n) && s.robot.set(s.own, s.rig);
  auto look = [&](std::string_view name) -> Ref { if (has) if (int k = s.own.find(name); k >= 0) return {&s.robot, k}; if (int k = pack_.find(name); k >= 0) return {&s.shared, k}; return {}; };
  for (int c = 0; c < Clips; c++) {
    if (c == cSignature) s.ref[c] = look(kSignatures[s.id]); else if (c >= cSigA) { if (const char* n = sig::clip(s.id, c - cSigA); *n) s.ref[c] = look(n); } else if (c == cThrowLift) { s.way = ownWay(s.id); if (s.way >= 0 && pack_.find(kOwnThrown[s.way]) >= 0) s.ref[c] = look(kOwnLift[s.way]); if (s.ref[c].clip < 0) s.way = -1, s.ref[c] = look(kThrowStyle[hoist(s.id) ? 0 : vault(s.id) ? 1 : 2]); if (s.ref[c].clip < 0) { s.ref[c] = look("throw_lift"); s.ref[c].standIn = !hoist(s.id); } } else s.ref[c] = look(kClipNames[c]);
  }
  if (s.ref[cIdle].clip < 0) return false;
  for (int round = 0; round < 3; round++) for (auto& k : kStandIns) if (s.ref[k.id].clip < 0 && s.ref[k.use].clip >= 0) { s.ref[k.id] = s.ref[k.use]; s.ref[k.id].mirror ^= k.mirror; s.ref[k.id].standIn = true; }
  if (s.ref[cSignature].clip < 0) { s.ref[cSignature] = s.ref[kSignatureStandIn[s.id]]; s.ref[cSignature].standIn = true; }
  for (int c = cSigA; c < Clips; c++) if (s.ref[c].clip < 0) { s.ref[c] = s.ref[cSignature]; s.ref[c].standIn = *sig::clip(s.id, c - cSigA) != 0; }
  for (int c = 0; c < Clips; c++) if (s.ref[c].clip < 0) { s.ref[c] = s.ref[cIdle]; s.ref[c].standIn = true; }
  s.usual = s.ref[cThrown]; for (int k = 0; k < 3; k++) s.by[k] = {&s.shared, pack_.find(kOwnThrown[k])};
  size_t j = s.rig.bones.size(); s.off.assign(j, vec3(0)); s.vel.assign(j, vec3(0)); s.ok = true; return true;
}
std::vector<std::string> Director::missing(int i) const { std::vector<std::string> o; auto& s = f_[i]; for (int c = 0; c < cVictory; c++) if (s.ref[c].standIn) o.push_back(c == cSignature ? kSignatures[s.id] : c == cThrowLift ? kThrowStyle[hoist(s.id) ? 0 : vault(s.id) ? 1 : 2] : kClipNames[c]); for (int c = cSigA; c < Clips; c++) if (s.ref[c].standIn) o.push_back(sig::clip(s.id, c - cSigA)); return o; }
void Director::reset() {
  any_ = false; over_ = 0; oldFreezeKO_ = 0; carry_.on = false;
  for (auto& s : f_) { s.vic = -1; s.vicT = -1; s.vicLids = 0; s.live = false; s.stagger = {}; s.up = 100; s.act = s.clip = -1; s.off.assign(s.rig.bones.size(), vec3(0)); s.vel = s.off; s.hipOff = s.hipVel = vec3(0); s.footOff[0] = s.footOff[1] = quat(1, 0, 0, 0); s.bt = s.bT = 0; s.idle = s.phase = s.jump = s.tilt = s.limp = 0; s.land = s.hold = 100; s.perfect = s.struck = false; s.foot[0] = s.foot[1] = {}; s.pelvis = s.chest = s.head = {}; s.shakeT = 100; s.pin = s.wait = s.rise = s.nod = s.fold[0] = s.fold[1] = s.linger[0] = s.linger[1] = s.swung[0] = s.swung[1] = s.drawn[0] = s.drawn[1] = 0; s.sway = {}; s.guard = s.tall = s.weary = s.caught = 0; s.leave = false; s.flips = s.pulled = false; s.hang[0] = s.hang[1] = s.dangle[0] = s.dangle[1] = 0; s.knocked = false; s.tuck[0] = s.tuck[1] = s.tuckX[0] = s.tuckX[1] = 0; s.fix = s.reach = vec3(0); s.stop = -1; s.last = {}; s.mid = true; s.push = false; s.lift = s.goX = 0; s.landClip = cLand; s.turn.reset(); s.gaze.reset(); s.gazeFace = s.face; s.clear[0] = s.clear[1] = {}; s.floor.reset(); s.clearFace = s.face; }
}
bool Director::planted(const Side& s, const Play& p, int foot) const { if (p.clip < 0) return false; auto& r = s.ref[p.clip]; bool m = r.mirror != p.mirror; return r.bind->pack->planted(r.clip, m ? 1 - foot : foot, r.bind->pack->wrap(r.clip, p.t)); }
void Director::one(const Side& s, const Play& p, float ahead, PoseData& o) const { auto& r = s.ref[p.clip]; r.bind->sample(r.clip, p.t + p.rate * ahead, o); if (r.mirror != p.mirror) mirrorPose(s.rig, o); }
PoseData Director::sample(const Side& s, const Target& t, float ahead) const {
  PoseData o, k; one(s, t.a, ahead, o); if (t.b.clip >= 0 && t.wb > 0) { one(s, t.b, ahead, k); blend(o, k, t.wb); }
  if (t.legs.clip >= 0) {
    one(s, t.legs, ahead, k); size_t h = size_t(s.rig.id[Hips]); quat act = o.q[h]; for (size_t i = 0; i < o.q.size(); i++) if (s.rig.lower[i]) o.q[i] = k.q[i];
    o.q[h] = nlerp(k.q[h], act, .55f); o.hips = vec3(k.hips.x + .4f * o.hips.x, std::min(k.hips.y, .5f * (k.hips.y + o.hips.y)), k.hips.z); o.foot[0] = k.foot[0]; o.foot[1] = k.foot[1];
  }
  if (t.add.clip >= 0) { one(s, t.add, ahead, k); additive(o, k, t.wadd); }
  if (t.fall.clip >= 0) {                                                  // what the landing adds to a stance: it ends in the same one
    PoseData z; one(s, t.fall, ahead, k); one(s, {t.fall.clip, float(info(s, t.fall.clip).last), 0}, 0, z); o.hips += (k.hips - z.hips) * t.wfall.x;
    for (size_t i = 0; i < o.q.size(); i++) if (auto& n = s.rig.bones[i].name; !n.starts_with("x_") && (!s.rig.lower[i] || int(i) == s.rig.id[Hips])) { float w = int(i) == s.rig.id[Hips] || n.starts_with("spine") ? t.wfall.x : n.starts_with("neck") || n.starts_with("head") || n.starts_with("jaw") ? t.wfall.y : t.wfall.z; if (w > .001f) o.q[i] = glm::normalize(o.q[i] * nlerp(quat(1, 0, 0, 0), glm::conjugate(z.q[i]) * k.q[i], w)); }
    if (float late = kSecond * t.wfall.x * (1 - Turn::W(t.fall.t + ahead, .2f, 1.9f)); late > 0) o.foot[t.fall.clip == cLandB ? 0 : 1].ball.y += late;
  }
  if (t.breath > 0) { PoseData z; one(s, {cIdle, 0, 0}, 0, z); one(s, {cIdle, over_, 1}, ahead, k); for (size_t i = 0; i < o.q.size(); i++) if (!s.rig.lower[i]) o.q[i] = glm::normalize(o.q[i] * nlerp(quat(1, 0, 0, 0), glm::conjugate(z.q[i]) * k.q[i], t.breath)); o.hips += (k.hips - z.hips) * t.breath; }
  return o;
}

// A smooth way through keys of x, y and slope.
template <size_t N> float course(const float (&k)[N][3], float x) { if (x <= k[0][0]) return x + k[0][1] - k[0][0]; for (size_t i = 1; i < N; i++) if (x <= k[i][0]) { const float w = k[i][0] - k[i - 1][0], u = (x - k[i - 1][0]) / w, v = 1 - u; return k[i - 1][1] * (1 + 2 * u) * v * v + k[i][1] * (3 - 2 * u) * u * u + w * u * v * (k[i - 1][2] * v - k[i][2] * u); } return k[N - 1][1] + x - k[N - 1][0]; }
// The frame of a walk cycle whose feet are closest to where the feet are now.
// On the back, then up again. Three ways, all of them over at the tick at which he may fight again, only the knees go on straightening for a moment (kRisen).
// He has 20 ticks from the impact, and all of them are used: weight goes onto a hand or a knee first and is carried up slowly, never thrown up.
// The heavy ones stop on one knee and heave themselves up; the light ones roll backwards over the shoulders into a squat and rise out of it.
// Keys: ticks after `at`, frame of the clip after `at`, frames per tick.
void Director::getUp(const Side& s, int, bool thrown, float t, bool lame, float rate, Target& o) const {
  static constexpr int kWay[10] = {1, 1, 2, 0, 2, 2, 0, 1, 0, 1}; const int way = lame ? 1 : kWay[s.id]; const float at = thrown ? 30.f : 22.f, hit = at - 6, lie = thrown ? 18.f : 8.f; float f = t;
  if (s.id == 8 && !lame) { static constexpr float K[][3] = {{-6, -6, 1}, {-3, -1.2f, 1.2f}, {0, 2.4f, .7f}, {5, 5.4f, .6f}, {10, 9, .7f}, {14, 11.6f, .5f}, {20, 14, .1f}}; f = at + course(K, t - at); }      // the barrel rocks forward onto its feet
  else if (s.id == 6 && !lame) { static constexpr float K[][3] = {{-6, -6, 1}, {-4, -3.4f, 1.1f}, {0, 1.4f, .8f}, {4.5f, 4.4f, .6f}, {9, 7.2f, .6f}, {14, 11.4f, .7f}, {20, 14, .1f}}; f = at + course(K, t - at); }
  else if (way == 0) { static constexpr float K[][3] = {{-6, -6, 1}, {-3.5f, -2.8f, 1.2f}, {0, 3.4f, 1.2f}, {3, 6.2f, .7f}, {7.5f, 9.2f, .5f}, {14, 12.3f, .42f}, {20, 14, .1f}}; f = at + course(K, t - at); }
  else if (way == 1) { static constexpr float K[][3] = {{-6, -6, 1.1f}, {-3, -2.3f, 1.2f}, {1, 2.9f, .95f}, {3, 4.6f, .65f}, {8.5f, 7.9f, .62f}, {14, 11.4f, .60f}, {20, 14, .1f}}; f = at + course(K, t - at); }
  else if (const float go = at - 5; t > go) {      // fourteen ticks until he squats on both soles, then the knees push him up out of it
    const float u = t - go; o.ground = false; o.lying = false;
    if (u < 14) o.a = {cDuck, 0, 0}, o.blend = 6, o.rock = u, o.roll = 1 - Turn::W(u, 8.5f, 11); else { static constexpr float K[][3] = {{0, 4.2f, .5f}, {5, 7.7f, .85f}, {11, 14, .8f}}; o.a = {cLandHard, std::min(14.f, course(K, u - 14)), rate}, o.blend = 5; o.ground = true; } return;
  }
  const bool down = thrown && t < 24; f = std::min(f, at + 14); o.a = down ? Play{cThrown, f, rate} : Play{cTripped, f - at + 22, rate}; o.blend = thrown && !down ? 6.f : 4.f;      // from the impact on everybody lies and rises in the same way, thrown or swept
  o.snap = t < lie ? .3f : 0.f; o.lying = t >= lie && f < at + 5; o.ground = f >= at + 5; o.rest = Turn::W(t, hit - 3, hit) * (1 - Turn::W(f, at + .5f, at + 4));
}
// The light ones: knees to the chest, back onto the shoulders for a swing, and with it forward over the seat onto both soles. The head never touches the floor.
void Director::rock(const Side& s, PoseData& P, float u) const {
  static constexpr float kBack[][3] = {{0, 96, 8}, {4, 122, 0}, {9, 58, -19}, {14, -16, -8}}, kHip[][3] = {{0, .07f, -.05f}, {4, -.08f, 0}, {9, -.02f, .02f}, {14, .02f, 0}}, kHigh[][3] = {{8, .19f, .01f}, {11, .27f, .04f}, {14, .42f, .05f}};
  const Rig& r = s.rig; const float k = r.hipHeight / .9f, rest = r.restT[size_t(r.id[Hips])].y; PoseData d, e; one(s, {cDuck, 0, 0}, 0, d); one(s, {cLandHard, 3.4f, 0}, 0, e); const float curl = 1 - Turn::W(u, 8, 14), out = Turn::W(u, 7, 14); P = d; for (size_t i = 0; i < P.q.size(); i++) P.q[i] = nlerp(d.q[i], e.q[i], out);
  P.hips = vec3(course(kHip, u) * k, (u < 8 ? .19f : course(kHigh, u)) * k - rest, glm::mix(d.hips.z, e.hips.z, out));
  Solve z; z.begin(r, P); const vec3 side(0, 0, 1); const vec3 up = z.delta(Hips) * vec3(0, 1, 0); z.turn(r.id[Hips], glm::angleAxis(glm::radians(course(kBack, u)) - std::atan2(-up.x, up.y), side));
  for (int j : {Spine1, Spine2, Spine3}) z.turn(r.id[j], glm::angleAxis(-.20f * curl, side)); for (int j : {Neck, Head}) z.turn(r.id[j], glm::angleAxis(-.16f * curl, side)); for (int j : {ThighL, ThighR}) z.turn(r.id[j], glm::angleAxis(.42f * curl + (j == ThighR ? .55f : 0), side));
  P.q = z.q; for (int f = 0; f < 2; f++) {      // both soles come down in front of the seat; the rear one steps back under him as he rises
    const float w = f ? Turn::W(u, 6, 12) : Turn::W(u, 5.5f, 10.5f); const vec3 at = z.at(ToeL + f * kSide), to((f ? .07f : .27f) * k, r.ballHeight, e.foot[f].ball.z); P.foot[f] = {vec3(glm::mix(at.x, to.x, w), glm::mix(at.y, to.y, w), glm::mix(at.z, to.z, w)), nlerp(z.delta(FootL + f * kSide), e.foot[f].rot, w)}; }
}
// The metal that is furthest ahead (way 1) or behind (-1) between two heights: how far that is, or -9.
constexpr int kHand = 1 << HandL | 1 << KnuckleL | 1 << ForearmL, kFoot = 1 << FootL | 1 << ToeL | 1 << ShinL, kSkull = 1 << Head | 1 << Neck, kBody = kSkull | 1 << Hips | 1 << Spine1 | 1 << Spine2 | 1 << Spine3 | kFoot | kFoot << kSide | 1 << ThighL | 1 << ThighR | 1 << UpperarmL | 1 << UpperarmR; constexpr float kGap = .19f;
float ahead(const Solve& s, const Shell& sh, int roles, float y0, float y1, float way) {
  const Rig& r = *s.rig; float x = -9; int last = -1; bool take = false; quat m(1, 0, 0, 0);
  for (auto& q : sh.low) { const size_t j = size_t(q.bone); if (q.bone != last) { last = q.bone; take = false; for (int k = 0; k < Roles; k++) take = take || ((roles >> k & 1) && r.id[k] == q.bone); if (take) m = s.R[j] * glm::conjugate(r.restR[j]); } if (!take) continue; const vec3 p = s.X[j] + m * (q.p - r.restT[j]); if (p.y >= y0 && p.y <= y1) x = std::max(x, p.x * way); }
  return x;
}
// How high somebody stands between two places in front of and behind him: head, shoulders, trunk.
float above(const Solve& s, const Shell& sh, float x0, float x1) {
  const Rig& r = *s.rig; float y = -9; int last = -1; bool take = false; quat m(1, 0, 0, 0); constexpr int roles = kSkull | 1 << Spine2 | 1 << Spine3 | 1 << UpperarmL | 1 << UpperarmR;
  for (auto& q : sh.low) { const size_t j = size_t(q.bone); if (q.bone != last) { last = q.bone; take = false; for (int k = 0; k < Roles; k++) take = take || ((roles >> k & 1) && r.id[k] == q.bone); if (take) m = s.R[j] * glm::conjugate(r.restR[j]); } if (!take) continue; const vec3 p = s.X[j] + m * (q.p - r.restT[j]); if (p.x >= x0 && p.x <= x1) y = std::max(y, p.y); }
  return y;
}
// Where the knuckles of an uppercut belong: under the front of his chin, outside his chest. World axes; false: no head, or no body known.
bool Director::chin(int foe, const View& v, vec3& to) const {
  const Side& o = f_[foe]; if (v.state().parts[foe].head >= 32 || o.shell.low.empty() || !o.live) return false; const Rig& r = *o.s.rig; const vec3 joint = o.s.at(Head); float low = 9; quat m(1, 0, 0, 0); int last = -1;
  for (auto& q : o.shell.low) { if (q.bone != r.id[Head] && q.bone != r.id[Jaw]) continue; const size_t j = size_t(q.bone); if (q.bone != last) last = q.bone, m = o.s.R[j] * glm::conjugate(r.restR[j]); const vec3 p = o.s.X[j] + m * (q.p - r.restT[j]); if (p.x > joint.x) low = std::min(low, p.y); }
  if (low > 8) return false; const float y = low + .08f, x = std::max(ahead(o.s, o.shell, kSkull | 1 << Jaw, low - .02f, low + .14f, 1) - .06f, ahead(o.s, o.shell, 1 << Spine1 | 1 << Spine2 | 1 << Spine3, y - .14f, y, 1) + .05f); if (x < -1) return false;
  to = vec3(o.x + float(o.face) * x, o.y + y, 0); return true;
}
// How far the trunk leans back at a frame of hit_launch, in degrees, and the frame for an angle: the clip turns 5 degrees in one
// frame and 30 in another, so the way back is timed by the angle.
constexpr float kLean[][2] = {{2.6f, 11}, {3.2f, 15}, {3.86f, 20}, {4.7f, 28}, {5.64f, 41}, {6.47f, 58}, {7.06f, 73}, {7.58f, 90}, {8.03f, 104}, {8.4f, 115}, {8.68f, 123}, {9, 131}};
float leanMap(float x, int from) { constexpr int n = int(std::size(kLean)); if (x <= kLean[0][from]) return kLean[0][1 - from]; for (int i = 1; i < n; i++) if (x <= kLean[i][from]) return glm::mix(kLean[i - 1][1 - from], kLean[i][1 - from], (x - kLean[i - 1][from]) / (kLean[i][from] - kLean[i - 1][from])); return kLean[n - 1][1 - from]; }
// He tips over fast, goes on turning slowly, the heavy ones longer, and comes round evenly to land on knee and hand.
float Director::tip(const Side& s, float y, float vy, float alpha) const {
  if (s.flips && (y > 0 || vy > 0)) { static constexpr float K[][3] = {{0, 0, 26}, {.15f, 3.9f, 20}, {.31f, 7, 23}, {.84f, 24.2f, 26}, {1, 28, 20}} /* up first, then round: his legs have to clear the raised arm */; return course(K, std::clamp(1 - (floorTicks(y, vy) - alpha) / s.knockT, 0.f, 1.f)); }
  if (y <= 0 && vy <= 0) return std::min(s.knockF, 2.6f); const float top = glm::mix(.62f, .46f, saturate((s.knockF - 5) / 3)), u = std::clamp(1 - (floorTicks(y, vy) - alpha) / s.knockT, 0.f, 1.f); if (u < top) return s.knockF * (1 - std::pow(1 - u / top, 2.4f));
  const float w = (u - top) / (1 - top); return s.knockF <= 2.6f ? s.knockF : leanMap(glm::mix(leanMap(s.knockF, 0), 11.f, smooth(w)), 1);
}
float Director::stride(int i, int clip) const {
  auto& s = f_[i]; if (!s.live) return 0; float best = 1e9f, at = 0; PoseData p; for (int f = 0; f < info(s, clip).last; f++) { one(s, {clip, float(f), 1}, 0, p); float e = 0; for (int k = 0; k < 2; k++) { vec3 d = s.foot[k].at - vec3(s.x + float(s.face) * p.foot[k].ball.x, s.y + p.foot[k].ball.y, p.foot[k].ball.z); e += d.x * d.x + d.z * d.z + d.y * d.y; } if (e < best) best = e, at = float(f); } return at;
}
float Director::firstStep(int i, int clip, float face, float v) {
  auto& s = f_[i]; auto& c = info(s, clip); std::vector<std::array<vec3, 2>> w(size_t(std::max(0, int(c.last)))); PoseData p; for (size_t f = 0; f < w.size(); f++) one(s, {clip, float(f), 1}, 0, p), w[f] = {p.foot[0].ball, p.foot[1].ball};
  return s.turn.stride(s.rig, kTurns[s.id], w, s.x, s.y, face, v, std::clamp(pace(s, clip, std::fabs(v)), .3f, 1.8f));
}
// Frames of a walk per tick, so that its feet stay with the ground.
float Director::pace(const Side& s, int clip, float way) const { float v = std::fabs(info(s, clip).speed); return way / ((v > .005f ? v : .05f) * s.rig.hipHeight / pack_.ref[size_t(s.shared.ref[ThighL])].worldT.y); }
sig::Cue Director::cue(int i, const View& v) {
  Side& s = f_[i]; auto& g = v.state(); auto &b = g.bot[i], &foe = g.bot[1 - i]; const Act a = b.action(); const bool added = g.sig[i].stage == 2 && ((a == Upper && int(b.type) == 0) || (a == Dive && int(b.type) == 2)); const float hold = g.sig[i].hold;
  sig::Cue q{g, b, foe, g.sig[i], g.sig[1 - i], i, int(b.type), a == Signature || added, added, v.stands(i), v.at(i), 0, s.stage, s.from, (foe.x - b.x) * b.face, v.match.frozen() ? 0.f : ticks_, false, s.memory};
  if (q.on && q.stands) q.held = (hold < 0 ? float(rules::kRoninDelay - rules::kMoves[17].startup) + s.from + hold : hold) + v.alpha; else if (q.on && a == Signature && hold > 0 && (q.id == 1 || q.id == 7)) q.held = hold; return q;
}
Target Director::resolve(int i, const View& v) {
  Side& s = f_[i]; auto& g = v.state(); auto &b = g.bot[i], &foe = g.bot[1 - i]; const Act a = b.action(); const float t = v.at(i); const bool frozen = v.match.frozen(); const float rate = frozen || v.stands(i) ? 0 : 1; const sig::Cue q = cue(i, v); const sig::Blow out = sig::blow(q);
  const bool fresh = !s.live || int(a) != s.act || b.frame < s.frame - .5f; Target o; o.a.rate = rate;
  const bool noL = g.parts[i].lead >= 32, noR = g.parts[i].rear >= 32, armR = g.wear[i].right >= 28; const int legs = noL && noR ? cNoLegs : noL ? cOneR : noR ? cOneL : -1;
  auto lean = [&](int clip) { if (legs >= 0) o.legs = {clip, clip == legs ? s.idle : s.phase, 1}; };
  auto strike = [&](int clip) { o.a.clip = clip; o.a.t = retime(info(s, clip), out, t); float su = out.startup; o.blend = std::clamp(su - b.frame - .5f, 2.f, 5.f); };
  auto stance = [&] { o.a = {legs >= 0 ? legs : int(cIdle), s.idle, 1}; o.stance = true; if (tired(b) && legs < 0) o.add = {cHurt, s.idle, 1}, o.wadd = kTired[s.id]; };
  const int right = g.jabSide[i] > 0;
  if (v.match.delay > 0 && !g.result) {                                    // walk-on, before the bell
    float sub = std::clamp((v.time - v.match.time) * 60, 0.f, 1.f), at = float((i ? 76 : 112) - v.match.delay) + sub; stance(); if (at >= 0 && at < info(s, cIntro).last && legs < 0) o = {}, o.a = {cIntro, at, 1}; o.blend = 8; return o;
  }
  switch (a) {
    case Walk: {
      float dir = std::fabs(b.vx) > 1e-4f ? b.vx * b.face : (b.last & KeyRight ? 1.f : -1.f) * b.face; bool f = dir > 0; if (s.phase < 0) s.phase = legs >= 0 ? 0.f : stride(i, f ? cWalkF : cWalkB); o.a = {legs >= 0 ? legs + (f ? 1 : 2) : f ? cWalkF : cWalkB, s.phase, 1}; o.blend = 7;
      if (legs < 0 && g.wear[i].legs >= 26) o.add = {cLimp, s.phase, 1}, o.wadd = 1; else if (tired(b) && legs < 0) o.add = {cHurt, s.idle, 1}, o.wadd = kTired[s.id]; break; }
    case Air: {
      if (s.knocked && (s.act == Hit || s.act == Air) && b.vy <= s.climb + .01f) { s.climb = b.vy; o.a = {cHitLaunch, tip(s, b.y, b.vy, v.alpha), 0}; o.blend = 4; o.ground = false; break; }   // still falling from the blow
      s.knocked = false;
      const float n = floorTicks(b.y, b.vy), left = std::max(0.f, n - v.alpha); s.hop = !fresh && b.vy > s.climb + .01f; s.climb = b.vy;
      if (fresh || s.hop) { s.mid = b.y > 0; s.flight = s.mid ? std::max(kFlight, n + 6) : n; s.push = !s.mid; for (int f = 0; f < 2; f++) s.stood[f] = s.foot[f].at, s.pushY[f] = 1e9f; if (!s.mid) s.land = 100; }
      const float e = s.flight - left; const bool low = !s.mid && s.flight < kHop; const float half = s.flight / 2, was = s.flightT; s.flightE = e; s.flightT = e < 5 ? e : left < 5 ? kFlight - left : low ? (e < half ? 5 : 29.5f) + 2.5f * (e < half ? e - 5 : e - half) / std::max(.5f, half - 5) : over(e - 5, std::max(1.f, s.flight - 10)); if (low && !fresh && was < 15 && s.flightT > 15) s.hop = true; if (s.flightT >= kPushFree || !s.live) s.push = false;
      o.a = {landing(b.vx * b.face, cJump, cJumpF, cJumpB), s.flightT, rate}; o.blend = 6; o.ground = false; break; }
    case Duck: { if (fresh) s.duckLow = s.act == Low || s.act == Sweep || s.clip == cBlockLow || s.clip == cBlockLowHit; float n = info(s, cDuckIn).last; if (!s.duckLow && t < n) o.a = {cDuckIn, t, rate}; else o.a = {cDuck, t - (s.duckLow ? 0 : n), rate}; o.stance = true; o.blend = 5; lean(legs); break; }
    case Block: {
      bool low = b.last & KeyDown; if (fresh && b.duration == 2) s.perfect = true, s.hold = 0;
      if (fresh) s.raised = s.act == Hit && s.clip == cGuardBreak;      // his hands are up already: straight back into the guard
      if (b.duration > 2) { if (!fresh) low = s.clip == cBlockLowHit; o.a = {low ? cBlockLowHit : cBlockHit, t, rate}; o.blend = 2; o.snap = .4f; } else if (!low && !s.raised && t < info(s, cBlockIn).last) o.a = {cBlockIn, t, rate}, o.blend = 4; else o.a = {low ? cBlockLow : cBlock, s.idle, 1}, o.blend = s.act == Block ? 5.f : 4.f;   // shut at once, a short stop, then it settles
      o.stance = true; lean(legs); break; }
    case Jab: { int c = std::clamp(b.chain, 0, 2); strike(cJabL + 2 * c + right); lean(legs); break; }
    case Low: strike(right ? cLowR : cLowL); lean(legs); break;
    case Boot: strike(noR ? cBootL : cBootR); if (noL) o.a.clip = cBootL, o.a.mirror = true; break;
    case Dive: strike(noR ? cDiveL : cDiveR); o.ground = false; break;
    case AirJab: strike(right ? cAirjabR : cAirjabL); o.ground = false; break;
    case Sweep: strike(cSweep); break;
    case Roundhouse: strike(cRoundhouse); if (s.act == Boot) o.blend = 6; break;
    case Upper: strike(armR ? cUpperL : cUpper); lean(legs); break;
    case Headbutt: strike(cHeadbutt); lean(legs); break;
    case Backfist: strike(armR ? cBackfistL : cBackfistR); lean(legs); break;
    case Signature: strike(cSignature); o.ground = b.y <= 0; lean(legs); break;
    case Throw:
      if (foe.action() == Thrown) { o.a = {cThrowLift, v.at(1 - i), rate}; o.blend = 4; if ((s.way == 0 || s.way == 1) && v.at(1 - i) < 28) break;      /* in the air or on her back: no leg has to stand */ } else strike(cThrow); lean(legs); break;
    case Hit: {
      if (fresh) {
        int k = int(g.kind); float h = g.ey - b.y;
        s.hitClip = b.y > 0 || b.vy > 0 ? cHitLaunch : g.feedback == 4 ? cGuardBreak : k == Low || (k == Signature && int(foe.type) == sig::Titan && h < .5f) /* the shock wave runs along the floor */ ? cHitLow : k == Jab || k == AirJab || k == Headbutt ? cHitHigh : k == Dive ? cHitMid : k == Boot && h < 1 ? cHitMid : cHitHeavy;
        if (k == Low && b.combo > 1 && int(b.combo) % 2 == 0) s.hitClip = cHitMid;
        s.pulled = pulled(g, i);
      }
      if (s.hitClip == cHitLaunch) {                                        // off his feet: how far he tips over goes by weight and blow, and he comes down hard
        // The added blow of a signature takes him out of the air again, or changes how long he flies: he goes on from where he has tipped to.
        const float fall = floorTicks(b.y, b.vy); const bool more = s.live && s.knocked && g.sig[1 - i].stage == 2 && std::fabs(fall - s.airLeft) > 1.5f && s.airLeft > 0, juggled = more && s.airLeft < s.knockT;
        const bool added = s.live && s.y0 > .05f && g.sig[1 - i].stage == 2;
        const float share = juggled ? std::max(.15f, s.airLeft / s.knockT) : 1; s.airLeft = fall - 1; if (juggled && !fresh) s.knockT = std::max(6.f, fall / share);
        if (fresh && !juggled) s.flips = tumbles(s.id) && legs < 0 && (int(g.kind) == Upper || int(g.kind) == Signature) && fall > 22; if (fresh) s.knocked = true, s.push = false, s.knockT = std::max(6.f, fall / share), s.knockF = juggled ? s.knockF : kTip[s.id] * (int(g.kind) == Upper || int(g.kind) == Signature ? 1.f : int(g.kind) == Jab || int(g.kind) == AirJab || int(g.kind) == Low ? .4f : .7f);
        if (!fresh && !s.knocked && b.y <= 0) {      // down again while the blow still lasts: he lands and gets up, as he would after it
          stance(); if (s.land < landEnd(s) && legs < 0) o.a = {s.landClip, landFrame(s), rate}, o.stance = false, o.add = {}; o.blend = s.land >= 1 ? 5 : 4; break;
        }
        s.climb = b.vy; o.a = {cHitLaunch, tip(s, b.y, b.vy, v.alpha), 0}; o.blend = 4; o.snap = added ? .1f : .35f /* in the air already: the whole body would jump, not only the struck part */; o.ground = false; break;
      }
      if (fresh) s.knocked = false;
      auto& c = info(s, s.hitClip); float r = c.last / std::max(1.f, b.duration); o.a = {s.hitClip, t * r, rate * r}; if (const float most = .9f * c.last; s.hitClip == cGuardBreak && o.a.t > most) o.a.t = most, o.a.rate = 0; /* the end of the clip lets the hands sink; what comes next decides that */ o.blend = 4; o.snap = .35f; o.ground = b.y <= 0; if (b.y <= 0) lean(legs);
      if (s.pulled && s.hitClip == cHitHeavy) { const float n = std::max(12.f, b.duration); o.a = {cIdle, s.idle, 0}; o.b = {cHitHeavy, 13 + (c.last - 13) * Turn::W(t, 5, n), 0}; o.wb = Turn::W(t, 5, 11); o.snap = .1f; }      // dragged off his place, then the stumble that catches him: the second half of the clip, bent over the front boot
      break; }
    case Thrown: case Tripped: getUp(s, i, a == Thrown, t, legs >= 0, rate, o); break;
    case KO: {
      if (fresh) {                                                         // the engine stops here and drops y to 0: finish the fall ourselves
        bool hit = g.ticks > 0; s.koX = 0; s.koY = s.y0; s.koV = hit ? b.vy : 0; s.koVx = hit && s.act != Thrown ? b.vx * .35f : 0;
        s.koStyle = s.act == Thrown ? 1 : hit && (s.act == Tripped || int(g.kind) == Sweep) ? 2 : hit && (s.koY > .45f || b.vy > .045f) ? 3 : legs == cNoLegs ? 4 : 0;
        if (s.koStyle == 2 && s.act != Tripped) s.koV = std::max(s.koV, .061f);
      }
      float land = (s.koV + std::sqrt(s.koV * s.koV + 2 * kGravity * s.koY)) / kGravity; o.blend = g.ticks > 0 ? 4 : 10; o.snap = g.ticks > 0 ? .35f : 0.f;      // out of time: no blow came, he sinks
      if (s.koStyle == 0) { o.a = {cKo, t, rate}; o.lying = t > 14; o.ground = t <= 14; o.rest = Turn::W(t, 18, 30); }
      else if (s.koStyle == 1 || s.koStyle == 4) { o.a = {cKoFloor, t + 1, rate}; o.lying = true; o.ground = false; o.blend = s.koStyle == 1 && s.ref[cThrown].bind != &s.shared ? 4 : 14; o.snap = 0; o.rest = 1; }
      else if (t < land) {
        float u = t / std::max(1.f, land); o.ground = false; o.lying = u > .5f; o.rest = Turn::W(u, .75f, 1);
        if (s.koStyle == 2) o.a = {cTripped, u * 15.5f, rate}; else o.a = {cHitLaunch, std::min(12.f, u * 24), rate}, o.b = {cTripped, 15.5f, 0}, o.wb = smooth((u - .25f) / .65f);
      } else o.a = {cKoFloor, t - land, rate}, o.lying = true, o.ground = false, o.snap = 0, o.rest = 1;
      break; }
    case Win: {
      if (fresh) { s.vic = -1; s.vicT = -1;                                                        // let the last strike finish
        bool swing = s.last.clip >= 0 && s.live && (s.act == Throw || (s.act >= Jab && s.act <= Dive) || s.act == Upper || s.act == Signature || (s.act >= AirJab && s.act <= Backfist)); s.lastEnd = swing ? std::max(9.f, std::min(34.f, info(s, s.last.clip).last - s.last.t - 1)) : 0; s.last.t += 1;
        s.atk = swing ? s.act : -1; s.atkFrame = s.frame + 1; s.koX = 0; s.koY = s.y0; s.koV = g.ticks > 0 ? b.vy : 0; s.koVx = 0; s.fall = s.koY > .02f ? (s.koV + std::sqrt(s.koV * s.koV + 2 * kGravity * s.koY)) / kGravity : 0; s.lastEnd = std::max(s.lastEnd, s.fall); if (!swing) s.last = {cJump, 24, 0};
      }
      if (t < s.lastEnd) { o.a = s.last; o.a.t += t; o.a.rate = rate; o.blend = 2; o.ground = t >= s.fall && s.last.clip != cDiveR && s.last.clip != cDiveL && s.last.clip != cAirjabL && s.last.clip != cAirjabR; if (s.leaned) lean(legs); break; }
      if (celebrate(i, v, t - s.lastEnd + over_, o)) { lean(legs); break; }
      int c = (s.id + v.match.finishStyle) & 1 ? cWinB : cWinA; float w = t - s.lastEnd + over_, end = info(s, c).last; o.a = {c, w, rate}; o.blend = 12; o.breath = smooth((w - end + 20) / 20); lean(legs); break; }
    default: stance(); if (s.up < kRisen && legs < 0) { getUp(s, i, false, 36 + s.up, false, rate, o); o.stance = false; o.add = {}; o.lying = false; o.ground = true; o.rest = 0; break; }
      if (s.land < landEnd(s) && legs < 0) o.a = {s.landClip, landFrame(s), rate}, o.stance = false, o.add = {}, o.blend = s.land >= 1 ? 5.f : s.landClip == cTripped ? 4.f : s.landClip == cSigB ? 3.f : s.landClip == cLandHard ? 9.f : s.act == Air ? 4.f : 7.f; else o.blend = s.act == Block ? 9 : s.act == Duck ? 7 : 6; break;
  }
  if (const float end = landEnd(s); s.land < end && legs < 0 && a != Idle && b.y <= 0) {
    const float su = b.attacking() ? float(moveTiming(int(a), int(b.type)).startup) : 0; vec4 w = a == Walk ? vec4(1, .7f, .35f, 13) : a == Duck ? vec4(.4f, .6f, .5f, 14) : a == Block ? vec4(1, .55f, .12f, 16) : su > 0 ? vec4(.9f, .7f, 0, 0) * (s.landClip == cTripped ? .4f : 1.f) : vec4(0);
    o.wfall = vec3(w) * (1 - (su > 0 ? Turn::W(t, 0, su * .85f) : Turn::W(s.land, 0, w.w))); if (o.wfall.x > .001f) o.fall = {s.landClip, landFrame(s), rate}; else o.wfall = vec3(0);
    if (su <= 0) o.blend = std::max(o.blend, 7.f);   // up from the floor
  }
  if (q.on) sig::play(q, out, {[&](int clip, const sig::Blow& blow, float f) { return retime(info(s, clip), blow, f); }, o});
  if (a != Hit && a != Air) s.knocked = false;
  if (s.perfect && s.hold < info(s, cBlockPerfect).last && (a == Block || a == Idle)) { o.a = {cBlockPerfect, s.hold, rate}; o.add = {}; o.blend = fresh && b.duration == 2 ? 2 : 4; o.snap = 0; } else if (a != Block && a != Idle) s.perfect = false;
  if (a != Win && a != KO) s.leaned = o.legs.clip >= 0, s.last = o.a, s.last.t -= o.a.rate * v.alpha;
  return o;
}

bool Director::victories(int i, const uint8_t* p, size_t n, victory::Cast cast) {
  Side& s = f_[i]; s.vics.clear(); s.vic = -1; if (!s.ok || !s.vicPack.load(p, n) || !s.vicBind.set(s.vicPack, s.rig)) return false;
  s.seat = std::move(cast.seat); for (auto& m : cast.moves) if (s.vicPack.find(m.name) >= 0 && s.vicPack.find(m.name + "_hold") >= 0) s.vics.push_back(std::move(m)); return !s.vics.empty();
}
// w: frames since the last strike came to rest. The move is chosen only then: by now both players have the same confirmed state.
bool Director::celebrate(int i, const View& v, float w, Target& o) {
  Side& s = f_[i]; if (s.vics.empty() || (s.vic < 0 && w > 20)) return false; auto& g = v.state();
  if (s.vic < 0) {
    const uint32_t gone = victory::lost(g, i); auto W = victory::weights(s.vics, gone, victory::won(g, i)); uint32_t seed = victory::seed(g); int k = pick ? pick(i, s.vics, W, v.predicted != nullptr, seed) : victory::draw(W, seed); if (k < 0 || k >= int(s.vics.size())) return false;
    auto& m = s.vics[size_t(k)]; std::string clip = m.name; for (auto& [loss, c] : m.variant) if (loss & gone && s.vicPack.find(c) >= 0 && s.vicPack.find(c + "_hold") >= 0) clip = c;
    s.vic = k; s.vicT = -1; s.armless[0] = gone & victory::ArmL; s.armless[1] = gone & victory::ArmR; s.ref[cVictory] = {&s.vicBind, s.vicPack.find(clip)}; s.ref[cVictoryHold] = {&s.vicBind, s.vicPack.find(clip + "_hold")};
  }
  auto& m = s.vics[size_t(s.vic)]; const float end = info(s, cVictory).last; if (s.vicT < 0) cues.push_back({i, &m, -1, end}); for (size_t k = 0; k < m.beats.size(); k++) if (m.beats[k].frame > s.vicT && m.beats[k].frame <= w) cues.push_back({i, &m, int(k), end}); s.vicT = std::max(s.vicT, w);
  o.a = w < end ? Play{cVictory, w, v.match.frozen() ? 0.f : 1.f} : Play{cVictoryHold, w - end, 1}; o.blend = w < end ? 12 : 6; return true;
}
// Lids, valves and the like: from the table on top of the solved pose, faded in with the move.
void Director::celebrated(int i) {
  Side& s = f_[i]; s.vicLids = s.vic >= 0 && s.vicT >= 0 ? std::min(1.f, s.vicLids + ticks_ / 8) : 0; if (s.vicLids <= 0) return;
  if (s.tg.legs.clip == cNoLegs && !s.seat.empty()) {        // without legs he sits on the pelvis or props himself up on a glove, whichever is lower
    float y = 1e9f, k = s.rig.hipHeight / .9f; for (vec3 p : s.seat) y = std::min(y, (s.s.at(Hips) + s.s.delta(Hips) * p).y);
    for (int h = 0; h < 2; h++) if (!s.armless[h]) y = std::min({y, s.s.fist(h).y - .06f * k, s.s.at(HandL + h * kSide).y - .09f * k});
    for (auto& x : s.s.X) x.y -= y * s.vicLids;
  }
  for (auto& b : s.vics[size_t(s.vic)].bones) if (int j = s.rig.find(b.name); j >= 0 && s.rig.bones[size_t(j)].parent >= 0) { auto k = victory::at(b, s.vicT); size_t J = size_t(j); s.s.X[J] += s.s.R[size_t(s.rig.bones[J].parent)] * (k.move * s.vicLids); s.s.R[J] = s.s.R[J] * quat(glm::radians(k.turn * s.vicLids)); }
}
// Where the blow that lands now is drawn: the point of the fist or foot, and at a head the skin that it meets.
bool Director::touch(int i, vec3& at) const {
  const Side &s = f_[i], &o = f_[1 - i]; if (!(s.rep.contact || s.fixHold > .5f)) return false;
  auto world = [](const Side& q, vec3 m) { return vec3(q.x + float(q.face) * m.x, q.y + m.y, m.z); };
  vec3 p = world(s, s.rep.effector), to = world(o, Gaze::skull(o.s)) - p; float l = glm::length(to); if (l > .01f && l < .45f) p += to * std::min(1.f, .08f / l);
  at.x = p.x; at.y = p.y; return true;
}
Director::Stage Director::stage() const {
  for (auto& s : f_) if (s.vic >= 0 && s.vicT >= 0 && s.act == Win) return {&s.vics[size_t(s.vic)], s.vicT, s.x, float(s.face), s.tg.legs.clip == cNoLegs ? .65f : 0.f, int(&s - f_)}; return {};
}
void Director::events(const View& v) {
  auto& g = v.state();
  for (auto& e : v.events) {
    if (e.type != FightEvent::Hit && e.type != FightEvent::Blocked && e.type != FightEvent::Clash) { if (e.type == FightEvent::Slam) { Side& s = f_[e.side]; s.pelvis.v.y -= .01f; } continue; }
    const bool clash = e.type == FightEvent::Clash, block = e.type == FightEvent::Blocked; int a = int(g.attacker);
    for (int k = 0; k < 2; k++) if (clash || k == a) { Side& s = f_[k]; s.point = e.pos; s.rise = 0; s.shake = .006f + .004f * e.strength; s.shakeT = 0; s.chest.v += vec3(0, 0, clash ? .02f : block ? .012f : -.006f * e.strength); }
    f_[a].stop = block ? 0.f : -1.f; if (clash) continue;
    if (block && g.feedback == 1) { Side& s = f_[a]; s.chest.v += vec3(0, .04f, .055f); s.head.v += vec3(0, 0, .06f); }      // a perfect guard throws the attacker off balance
    Side &s = f_[1 - a], &o = f_[a]; float f = block ? .3f : e.strength; int c = o.clip; bool left = c >= 0 && (kClipNames[c][0] && std::string_view(kClipNames[c]).ends_with("_L"));
    if (vec3 to; !block && e.act == Upper && g.bot[1 - a].y <= .3f && chin(1 - a, v, to)) o.point += vec3(std::clamp(to.x - o.point.x, -.34f, .34f), std::clamp(to.y - o.point.y, -.42f, .15f), 0), o.rise = std::max(0.f, e.pos.y - o.point.y), s.pin = o.wait = .5f * std::max(float(g.freeze), float(v.match.freezeKO));      // the fist goes on to the metal, and the head stays on it for the first half of the stop; then both go up
    s.shake = block ? .008f : .008f + .022f * f; s.shakeT = 0; if (e.act == Throw) { s.shake = .006f; continue; }
    // Impulses in the victim's own axes: +z tips back, +y turns it away from a hit on its left, x sways.
    float side = left ? 1.f : -1.f, h = g.ey - g.bot[1 - a].y; vec3 push(0, .055f * side, h < .5f ? -.05f : h < 1 ? -.035f : .07f); if (e.act == Roundhouse || e.act == Backfist) push = vec3(-.07f * (e.act == Backfist ? -1.f : 1.f), .11f * side, .03f); if (e.act == Upper) push = vec3(0, .02f, .11f); if (e.act == Signature && wave(o.id)) push.y = 0; if (pulled(g, 1 - a)) push = vec3(0, 0, -.05f);
    s.chest.v += push * f; s.head.v += push * f * (h > 1.6f ? 1.5f : -.5f); s.pelvis.v += vec3(-.010f * f, -.004f * f, 0);
  }
}
// A throw begins: both clips are played through once, and the load gets the height at which it touches these two bodies.
void Director::load(const View& v) {
  auto& g = v.state(); int i = g.bot[1].action() == Thrown ? 0 : g.bot[0].action() == Thrown ? 1 : -1;
  for (int k = 0; k < 2; k++) { Side& q = f_[k]; const int w = i == 1 - k && g.bot[k].frame < 24 && !g.result ? f_[i].way : -1; if (w != q.sort) { q.ref[cThrown] = w < 0 ? q.usual : q.by[w]; q.sorted = q.live && w < 0; q.sort = w; } }
  if (i < 0 || g.result) { carry_.on = false; return; } if (carry_.on || !Carry::fits) return;
  const bool gone[2] = {g.parts[i].lead >= 32, g.parts[i].rear >= 32}; const Side *s[2] = {&f_[i], &f_[1 - i]}; if (s[0]->shell.low.empty() || s[1]->shell.low.empty()) return; const int style = hoist(s[0]->id) ? 0 : vault(s[0]->id) ? 1 : 2, clip[2] = {cThrowLift, cThrown};
  auto bits = [](std::initializer_list<int> r) { uint32_t b = 0; for (int x : r) b |= 1u << x; return b; }; const uint32_t trunk = bits({Hips, Spine1, Spine2, Spine3}), hands = style == 0 ? bits({HandL, HandR, ForearmL, ForearmR}) : 0, under = style == 0 || (style == 1 && gone[0] && gone[1]) ? trunk | bits({Neck, Head}) : style == 1 ? bits({FootL, FootR, ToeL, ToeR, ShinL, ShinR}) : trunk | bits({Neck, PauldronL, PauldronR, ClavicleL, ClavicleR});
  float at[Carry::kSlam + 1], arc[Carry::kSlam + 1], deep[Carry::kSlam + 1] = {}; PoseData P; Solve z[2]; const float dir = g.throwDirection, end = g.landing + 1.94f * dir;
  const uint32_t rests = trunk | bits({Neck, Head}) | (gone[0] ? 0 : bits({ThighL, ShinL, FootL, ToeL})) | (gone[1] ? 0 : bits({ThighR, ShinR, FootR, ToeR}));
  auto pose = [&](int q, float f) { const Side& o = *s[q]; const int me = q ? 1 - i : i; const bool l = g.parts[me].lead >= 32, r = g.parts[me].rear >= 32; Target t; t.a = {clip[q], f, 0}; if (!q && (l || r)) if (s[0]->way != 0 && s[0]->way != 1) t.legs = {l && r ? cNoLegs : l ? cOneR : cOneL, 0, 1}; P = sample(o, t, 0); z[q].begin(o.rig, P); };
  if (s[0]->way >= 0 && !(s[0]->way == 1 && gone[0] && gone[1])) {      // the load is where hands, soles or the open palm are, whatever the size of the two
    const int way = s[0]->way, R = way == 0 ? 16 : way == 1 ? 14 : 17; vec3 d[Carry::kSlam + 1]; auto& J = pack_.ref[size_t(s[1]->shared.ref[Spine3])]; carry_.settle(nullptr, false);
    for (int f = 0; f <= Carry::kSlam; f++) {
      const float u = float(f) / Carry::kSlam, k = u * u * (3 - 2 * u), face = f < 12 ? dir : -dir; arc[f] = arch(s[0]->id, float(f)); d[f] = vec3(0); if (f > R) continue; pose(0, float(f)); pose(1, float(f));
      const vec3 a(g.throwOrigin + k * (end - g.throwOrigin), 0, 0), b(g.victimOrigin + k * (g.landing - g.victimOrigin), arc[f], 0), fa(face, 1, 1), fb(-face, 1, 1); auto at = [&](int q, vec3 p) { return q ? b + fb * p : a + fa * p; };
      const vec3 chest = at(1, z[1].at(Spine3)), belly = (chest + at(1, z[1].at(Hips))) * .5f; const uint32_t feet = (gone[0] ? 0 : bits({FootL, ToeL})) | (gone[1] ? 0 : bits({FootR, ToeR}));
      if (way == 0) {      // between her hands, and as far in front of her as his chest is deep
        const vec3 hold = at(1, z[1].at(Spine3) + z[1].delta(Spine3) * (vec3(-J.worldT.x, -.02f, 0) * s[1]->shared.scale)), palms = at(0, (z[0].fist(0) + z[0].fist(1)) * .5f); vec3 n = palms - at(0, z[0].at(Spine3)); n.y = 0; n = glm::normalize(n); d[f] = palms - hold;
        d[f] += n * Carry::apart(z[0], s[0]->shell, trunk | bits({Neck, Head, ThighL, ThighR}), a, fa, z[1], s[1]->shell, trunk | bits({Neck, Head}), b + d[f], fb, n, -.03f, .45f);
      } else if (way == 1) {      // his belly on her soles
        vec3 sole(0); float m = 0; for (int h = 0; h < 2; h++) if (!gone[h]) sole += at(0, z[0].at(ToeL + h * kSide)), m++; sole /= m; vec3 n = glm::normalize(mix(vec3(dir, 0, 0), vec3(0, 1, 0), smooth((float(f) - 3) / 4))); d[f] = sole + n * .10f - belly; d[f].z = 0;
        d[f] += n * Carry::apart(z[0], s[0]->shell, feet, a, fa, z[1], s[1]->shell, 0, b + d[f], fb, n, -.005f, .5f);
      } else if (f > 4) d[f].y = Carry::apart(z[0], s[0]->shell, trunk | bits({Neck, Head, HandL, HandR, ForearmL, ForearmR}), a, fa, z[1], s[1]->shell, trunk, b, fb, vec3(0, 1, 0), .07f, .8f);      // over the palm, never on it
    }
    for (int n = 0; n < 2; n++) { vec3 e[Carry::kSlam + 1]; std::copy(d, d + Carry::kSlam + 1, e); for (int f = 1; f < R; f++) d[f] = .25f * e[f - 1] + .5f * e[f] + .25f * e[f + 1]; }
    const float in = way == 1 ? 6.f : 3.5f, from = way == 1 ? 2.f : 0.f;
    for (int f = 0; f <= Carry::kSlam; f++) { const vec3 e = f <= R ? d[f] * smooth((float(f) - from) / in) : d[R] * (1 - smooth(float(f - R) / float(Carry::kSlam - R))); carry_.dx[f] = e.x; carry_.dz[f] = e.z; pose(1, float(f)); const float deep = -Carry::lowest(z[1], s[1]->shell, trunk | bits({Neck, Head})); carry_.y[f] = f == Carry::kSlam ? 0.f : f < 3 ? arc[f] + e.y : std::max(arc[f] + e.y, deep); }
    carry_.on = true; carry_.leave = float(R); heft_ = 0; return;
  }
  std::fill(carry_.dz, carry_.dz + Carry::kSlam + 1, 0.f);
  if (style == 1) { float low[Carry::kDown]; for (int f = 0; f < Carry::kDown; f++) pose(0, float(f)), low[f] = Carry::lowest(z[0], s[0]->shell, rests); carry_.settle(low, gone[0] && gone[1]); } else carry_.settle(nullptr, false);      // he throws lying on his back: on the floor, whatever the size of the back
  auto root = [&](int q, int f) { const float u = float(f) / Carry::kSlam, k = u * u * (3 - 2 * u), from = q ? g.victimOrigin : g.throwOrigin; return from + k * ((q ? g.landing : end) - from); };
  { float hip[Carry::kSlam + 1]; for (int f = 0; f <= Carry::kSlam; f++) pose(1, float(f)), hip[f] = root(1, f) + (f < 12 ? -dir : dir) * z[1].at(Hips).x; carry_.way(hip); }
  for (int f = 0; f <= Carry::kSlam; f++) {
    const float x[2] = {root(0, f), root(1, f) + carry_.along(float(f))}; arc[f] = arch(s[0]->id, float(f)); at[f] = -1; if (f < Carry::kTop) continue;
    pose(0, float(f)); pose(1, float(f)); deep[f] = -Carry::lowest(z[1], s[1]->shell, trunk | bits({Neck, Head})); for (auto& x : z[0].X) x.y -= carry_.sink(float(f));
    Carry::Outline low, high; low.clear(x[0], -2); high.clear(x[0], 99); const float face = f < 12 ? dir : -dir; Carry::draw(z[0], s[0]->shell, x[0], face, true, under, low); Carry::draw(z[1], s[1]->shell, x[1], -face, false, trunk, high); at[f] = Carry::rest(low, high); if (at[f] > 0 && f <= 16 && !hands) at[f] = Carry::meet(z[0], s[0]->shell, under, {x[0], face}, z[1], s[1]->shell, trunk, {x[1], -face}, at[f]); if (hands) low.clear(x[0], -2), Carry::draw(z[0], s[0]->shell, x[0], face, true, hands, low), at[f] = std::max(at[f], Carry::rest(low, high) - .17f);      // two gloves clasp, they are no table
  }
  carry_.fit(at, arc, deep, 16, gone[0] || gone[1]); heft_ = style == 1 ? 0 : bearing::heft(s[0]->id, s[1]->id); for (int f = 1; f < Carry::kTop; f++) carry_.y[f] *= 1 - .40f * heft_ * bearing::strain(float(f));      // a heavy one leaves the floor late
  if (style == 0) { float want[Carry::kTop + 1] = {}; for (int f = 1; f < Carry::kTop; f++) { pose(0, float(f)); pose(1, float(f)); const float x = root(1, f) + carry_.along(float(f)); want[f] = Carry::into(z[0], s[0]->shell, {root(0, f), dir}, z[1], s[1]->shell, {x, -dir}, carry_.y[f], trunk | bits({Neck, Head})); } carry_.clear(want, dir); }      // body to body: in front of him, not through him
}
void Director::roots(const View& v, float x[2], float y[2]) {
  auto& g = v.state(); predict(g, v.alpha, x, y); bool step = any_ && memcmp(&old_, &g, sizeof g) != 0; float ox[2], oy[2]; if (step) predict(old_, old_.freeze > 0 || old_.result ? 0.f : 1.f, ox, oy);
  for (int i = 0; i < 2; i++) {
    Side& s = f_[i]; int a = int(g.bot[i].act); if (step && a != Throw && a != Thrown && !g.result) { float d = ox[i] - g.bot[i].x; if (std::fabs(d) < .8f) s.jump += d; else for (auto& F : s.foot) F.at.x -= d; } s.jump *= decay(ticks_, .6f + 3 * std::min(.6f, std::fabs(s.jump))); if (std::fabs(s.jump) < 1e-4f) s.jump = 0;
    s.x = x[i] + s.jump; s.y = y[i]; if (carry_.on && a == Thrown && g.bot[i].frame < 24 && !g.result) s.x += carry_.along(v.at(i)), s.y = carry_.height(v.at(i));
  }
  old_ = g; any_ = true;
}

// A hard blow drives him back faster than two boots can stand it. One boot after the other is lifted and put down behind him, long steps first, short ones as he comes
// to a stop. The boot on the far side of the push always goes first and lands wide, the other one follows and never passes it: so he brakes against a stretched leg and
// his legs do not cross. The boot that bears him meanwhile stands, and scrapes only when the leg cannot reach any further. swings: this boot is in the air.
void Director::staggers(int i, const View& v, PoseData& P, bool swings[2]) {
  Side& s = f_[i]; auto& g = v.state(); auto& b = g.bot[i]; const Rig& r = s.rig; auto& G = s.stagger; const float face = float(s.face), k = r.hipHeight / .9f, run = v.match.frozen() ? 0 : ticks_, a = v.match.frozen() ? 0 : v.alpha; swings[0] = swings[1] = false;
  const bool can = b.action() == Hit && b.y <= 0 && b.vy <= 0 && s.tg.ground && s.tg.legs.clip < 0 && !s.pulled && !s.turn.on && !g.result && s.live && g.parts[i].lead < 32 && g.parts[i].rear < 32;
  auto way = [&](float n) { const float n0 = std::min(n, 1 - a), n1 = n - n0; return std::clamp(s.x + b.vx * n0 + .84f * b.vx * (1 - std::pow(.84f, n1)) / .16f, -4.6f, 4.6f); };      // where the push carries him
  const float end = way(60), left = std::fabs(end - s.x);
  if (!can) { if (G.on) { G.on = false; if (G.step >= 0) s.foot[G.step].lock = true; } return; }
  if (b.frame < 1 && left > kStagger) { if (!G.on) G = {}, G.on = true; } if (!G.on) return;
  const bool again = b.frame < G.seen - .5f; G.seen = b.frame; G.late += run; if (again && G.step >= 0) G.t = std::min(G.t, .4f * G.T);      // struck again in the middle of a step: it goes on from where the boot is, further than it was meant to
  const float dir = end > s.x + 1e-4f ? 1.f : end < s.x - 1e-4f ? -1.f : -face, heavy = hoist(s.id) || s.id == 6 ? 1.2f : 1.f; PoseData z; one(s, {cIdle, s.idle, 0}, 0, z); G.age += run; const float low = std::clamp((s.s.at(Hips).y / k - .42f) / .36f, .75f, 1.f);      // deep in the knees a boot passes low
  const int far_ = dir * face * (z.foot[0].ball.x - z.foot[1].ball.x) > 0 ? 0 : 1; const float wide = std::max(.30f * k, .72f * std::fabs(z.foot[0].ball.x - z.foot[1].ball.x));      // the boot that brakes, and how far the other one stays short of it
  float still[2]; for (int f = 0; f < 2; f++) still[f] = dir * (end + face * z.foot[f].ball.x - s.foot[f].at.x);      // how far this boot has to go yet
  if (G.step < 0 && run > 0) {
    const float least = .09f * k; const int near_ = 1 - far_; const float room = dir * (s.foot[far_].at.x - s.foot[near_].at.x) - wide; const bool go = still[far_] > least, come = std::min(still[near_], room) > least; const int f = go && !(come && G.last == far_) ? far_ : come ? near_ : -1;
    if (f >= 0) { G.step = f; G.t = G.count ? G.over : -run; G.T = std::min(6.f, 3.9f + .6f * float(G.count)) * heavy * (1 - .15f * saturate((std::fabs(b.vx) - .15f) / .2f)); G.from = s.foot[f].at; G.err = vec3(0); G.count++; }
  }
  for (int f = 0; f < 2; f++) {
    FootState& F = s.foot[f]; const float hip = s.s.at(ThighL + f * kSide).x * face, most = (f == far_ ? .30f : .52f) * k; F.step = false; F.err = vec3(0); F.t = F.T = 1; F.lift = 0; s.rep.drag[f] = 0; float pitch = 0;
    if (f == G.step) {
      G.t += run; const vec3 was = F.at; const float u = saturate(G.t / G.T), rest = std::max(0.f, G.T - G.t), goal = end + face * z.foot[f].ball.x, reach = f == far_ ? way(rest) + dir * .44f * k : std::min(dir * (way(rest) - dir * .02f * k), dir * s.foot[far_].at.x - wide) * dir, x = dir * std::max(dir * G.from.x, std::min(dir * goal, dir * reach)), far = std::fabs(x - G.from.x);
      F.at = vec3(lerp(G.from.x, x, Turn::S(u)), r.ballHeight + (.08f + .14f * saturate(far / .9f)) * k * low * std::pow(std::sin(kPi * std::pow(u, .9f)), 1.4f), lerp(G.from.z, z.foot[f].ball.z, smooth(u))); if (again) G.err = was - F.at, G.late = 0; F.at += G.err * (1 - smooth(G.late / 3.5f)); if (F.at.y < r.ballHeight) F.at.y = r.ballHeight; pitch = -.18f * std::sin(kPi * u) * saturate(far / .5f); F.lock = false; swings[f] = u < 1;
      if (u >= 1) { F.at.y = r.ballHeight; F.lock = true; G.last = f; G.step = -1; G.over = std::min(G.t - G.T, 1.f); }
    } else {
      F.lock = true; F.at.y += (r.ballHeight - F.at.y) * (1 - decay(ticks_, .6f)); if (const float lag = dir * (s.x + hip - F.at.x); lag > most) F.at.x = s.x + hip - dir * most, s.rep.drag[f] = lag - most;
    }
    P.foot[f].rot = glm::normalize(glm::angleAxis(pitch, vec3(0, 0, 1)) * nlerp(P.foot[f].rot, z.foot[f].rot, saturate(G.age / 3)));
  }
}
void Director::feet(int i, const View& v, PoseData& P, bool change) {
  Side& s = f_[i]; auto& g = v.state(); auto& b = g.bot[i]; const Rig& r = s.rig; const float face = float(s.face), k = r.hipHeight / .9f; Target& t = s.tg; const int act = int(b.act);
  const bool gone[2] = {g.parts[i].lead >= 32, g.parts[i].rear >= 32}, hit = act == Hit || (act == Block && b.duration > 0); const float shift = s.shift, move = v.match.frozen() ? 0 : ticks_;
  const Play& p = t.legs.clip >= 0 ? t.legs : t.a; 
  int striker = -1; if (s.fixHold > 0) { int e = info(s, t.a.clip).effector; if (e >= kba::SoleL && e <= kba::InstepR) striker = ((e - kba::SoleL) & 1) ^ int(s.ref[t.a.clip].mirror != t.a.mirror); }
  vec3 ankle[2]; bool on[2] = {}; auto world = [&](vec3 m) { return vec3(s.x + face * m.x, s.y + m.y, m.z); }; auto model = [&](vec3 w) { return vec3((w.x - s.x) * face, w.y - s.y, w.z); };
  bool swings[2]; staggers(i, v, P, swings);
  // Out of Titan's long stride into his wide stance both boots have far to go: the one in the air goes first, the other bears him until it is almost down and then steps itself.
  if (act != Idle || !t.stance || s.turn.on) s.linger[0] = s.linger[1] = 0;
  else if (change && s.live && s.act == Walk && !gone[0] && !gone[1] && s.y < .01f) {
    float far[2]; for (int f = 0; f < 2; f++) { const vec3 D = world(P.foot[f].ball); far[f] = std::hypot(s.foot[f].at.x - D.x, s.foot[f].at.z - D.z); }
    if (s.id == sig::Titan && std::min(far[0], far[1]) > .45f * k) { const int f = s.foot[0].at.y > s.foot[1].at.y + .03f * k ? 0 : 1; FootState& F = s.foot[f]; F.lock = false; F.step = true; F.err = F.at - world(P.foot[f].ball); F.t = 0; F.T = 6; F.lift = .08f; s.linger[1 - f] = 4; s.linger[f] = 0; }
  }
  for (int f = 0; f < 2; f++) {
    FootState& F = s.foot[f]; Foot& want = P.foot[f]; int o = f * kSide; if (gone[f]) { F.lock = F.step = false; F.at = world(want.ball); continue; }
    if (s.stagger.on) {} else if (s.linger[f] > 0) {
      s.linger[f] -= move; F.at.y += (r.ballHeight - F.at.y) * (1 - decay(move, .8f)); F.lock = true; F.step = false; F.err = vec3(0); F.t = F.T = 1; F.lift = 0; s.rep.drag[f] = 0; swings[f] = false;
      if (s.linger[f] <= 0) { F.at.y = r.ballHeight; F.lock = false; F.step = true; F.err = F.at - world(want.ball); F.err.y = 0; F.t = -s.linger[f]; F.T = 7; F.lift = .10f; }
    } else if (s.push && int(b.act) == Air && !s.turn.on) {                        // pushing off: the boots stay where they stood until the legs are long, then come under him
      vec3 D = world(want.ball); float w = 1 - Turn::W(s.flightT, kPushHold, kPushFree); if (s.pushY[f] > 1e8f) s.pushY[f] = s.stood[f].y - D.y; if (s.flightT < kPushHold) F.err = s.stood[f] - D;
      F.at = D + vec3(F.err.x * w, s.pushY[f] * (1 - Turn::S(s.flightT / 2)), F.err.z * w); F.lock = F.step = false; F.t = F.T = 1; F.lift = 0; s.rep.drag[f] = 0; if (F.at.y < r.ballHeight) F.at.y = r.ballHeight; if (s.flightT + ticks_ >= kPushFree) F.err = vec3(0);
    } else if (t.rock >= 0) {      // rocking up: the soles go where the motion puts them, and once they are down they stay
      F.at = world(want.ball); F.lock = t.rock >= (f ? 12.f : 10.5f); F.step = false; F.err = vec3(0); F.t = F.T = 1; F.lift = 0; s.rep.drag[f] = 0; if (F.at.y < r.ballHeight) F.at.y = r.ballHeight;
    } else if (s.turn.on && s.turn.mine[f]) {                                      // on its way round
      F.at = world(want.ball); F.lock = s.turn.held[f]; F.step = false; F.err = vec3(0); F.t = F.T = 1; F.lift = 0; s.rep.drag[f] = 0; if (!s.turn.air && F.at.y < r.ballHeight) F.at.y = r.ballHeight;
    } else {
    vec3 ball = want.ball; if (shift != 0) ball.x += shift * saturate(ball.x / std::max(.12f, s.body));
    vec3 D = world(ball); bool grounded = t.ground && s.y < .01f, plant = grounded && (s.legs > .99f || !s.live) && s.tilt < .01f && !(f == striker && s.fixHold > .02f) && planted(s, p, f) && !(t.fall.clip >= 0 && want.ball.y > r.ballHeight + .02f * k) && D.y < r.ballHeight + .02f * k;
    if (!s.live) { F = {}; F.at = D; F.lock = plant; }
    vec2 d(F.at.x - D.x, F.at.z - D.z); float len = glm::length(d); s.rep.drag[f] = 0;
    if (F.lock) {
      const float m = hit ? .10f : t.stance ? .6f : !f && t.a.clip == cLandHard && (act == Tripped || act == Thrown) ? .3f /* out of the squat only the rear boot steps back */ : .13f;
      if (!plant || F.at.y > r.ballHeight + .015f * k /* a catching step that was cut short */) { F.lock = F.step = false; F.err = F.at - D; F.t = 0; F.T = 5; F.lift = 0; }
      else if (t.stance && len > .045f * k && !s.foot[1 - f].step && !v.match.frozen() && !hit) { F.lock = false; F.step = true; F.err = F.at - D; F.err.y = 0; F.t = 0; F.T = std::clamp(5 + len * 18, 6.f, 11.f); F.lift = std::min(.10f, .02f + .22f * len); }
      else if ((change && len > m * k) || len > (m + .12f) * k) { F.lock = false; F.step = true; F.err = F.at - D; F.err.y = 0; F.t = 0; F.T = std::max(4.f, t.blend); F.lift = .04f; }
      else { if (len > m * k) { vec2 e = d * (m * k / len); s.rep.drag[f] = len - m * k; F.at.x = D.x + e.x; F.at.z = D.z + e.y; } F.at.y = r.ballHeight; }
    }
    if (!F.lock) {
      F.t += move; float u = saturate(F.t / std::max(1.f, F.T)), e = 1 - u * u * u * (u * (6 * u - 15) + 10); F.at = D + F.err * e; if (s.land < 4 && grounded && F.err.y > 0) { F.at.y = D.y + F.err.y * (1 - smooth(F.t / 2)); if (F.t >= 2) F.err.y = 0; } if (F.step) F.at.y += F.lift * std::sin(kPi * u);
      if (plant && (F.step ? u >= 1 : F.at.y < r.ballHeight + .012f && (u >= 1 || std::hypot(F.err.x, F.err.z) * e < .03f * k))) { F.lock = true; F.step = false; F.at.y = r.ballHeight; }
    }
    }
    s.rep.lock[f] = F.lock; s.rep.ball[f] = F.at;
    // Sole and heel stay above the floor.
    vec3 m = model(F.at), rel = r.restT[size_t(r.id[ToeL + o])] - r.restT[size_t(r.id[FootL + o])]; quat q = want.rot; float floor = -s.y; if (t.ground || !t.lying) { float heel = m.y + (q * vec3(-(rel.x + .075f * k), -r.ballHeight, 0)).y, toe = m.y - r.ballHeight; float low = std::min(heel, toe) - floor; if (low < 0) m.y -= low; }
    ankle[f] = m - q * rel; on[f] = t.ground && s.y < .01f && !swings[f];
  }
  // The strike moves the kicking foot; the pelvis gives when a planted leg is too short.
  if (int e = s.rep.contact || s.fixHold > 0 ? info(s, s.tg.a.clip).effector : 0; e >= kba::SoleL && e <= kba::InstepR) { bool m = s.ref[s.tg.a.clip].mirror != s.tg.a.mirror; int f = ((e - kba::SoleL) & 1) ^ int(m); if (!gone[f]) {
    int o = f * kSide; vec3 rel = r.restT[size_t(r.id[ToeL + o])] - r.restT[size_t(r.id[FootL + o])], tip = e <= kba::SoleR ? vec3(-.03f * k, -r.ballHeight, 0) : vec3(-.06f * k, .035f * k, 0), go = (s.fix - vec3(shift, 0, 0)) * s.fixHold;
    if (s.rep.contact) { vec3 a = s.exact - P.foot[f].rot * (rel + tip); a.z = ankle[f].z; go = a - ankle[f]; if (!s.fixed) s.fix = limit(go + vec3(shift, 0, 0), 1.4f), s.fixed = true; } ankle[f] += go; s.foot[f].at += vec3(face * go.x, go.y, go.z); } }
  float drop = 0; for (int f = 0; f < 2; f++) if (on[f] && !gone[f]) { int o = f * kSide; float L = .996f * (glm::distance(r.restT[size_t(r.id[ThighL + o])], r.restT[size_t(r.id[ShinL + o])]) + glm::distance(r.restT[size_t(r.id[ShinL + o])], r.restT[size_t(r.id[FootL + o])])); vec3 h = s.s.at(ThighL + o), d = h - ankle[f]; float flat = d.x * d.x + d.z * d.z; if (flat < L * L) drop = std::max(drop, d.y - std::sqrt(L * L - flat)); else drop = std::max(drop, d.y); }
  if (drop > 0) { drop = std::min(drop, (s.turn.on ? .18f : s.land < 3 ? .025f : .09f) * k); for (auto& x : s.s.X) x.y -= drop; }
  const float ik = t.ground || !t.lying ? 1.f : 0.f; s.legs = s.live ? s.legs + std::clamp(ik - s.legs, -ticks_ / 5, ticks_ / 5) : ik;
  for (int f = 0; f < 2; f++) if (!gone[f] && s.legs > 0) {
    int o = f * kSide; if (s.legs < 1) { float w = smooth(s.legs); size_t j = size_t(r.id[FootL + o]); ankle[f] = glm::mix(s.s.X[j], ankle[f], w); P.foot[f].rot = nlerp(s.s.delta(FootL + o), P.foot[f].rot, w); } float over = s.s.limb(r.id[ThighL + o], r.id[ShinL + o], r.id[FootL + o], ankle[f]); if (s.turn.on && t.ground) { vec3 leg = glm::normalize(s.s.at(ThighL + o) - s.s.at(FootL + o)); s.s.turn(r.id[ThighL + o], glm::angleAxis(s.turn.twist[f] * smooth(s.legs), leg)); } s.s.place(r.id[FootL + o], P.foot[f].rot * r.restR[size_t(r.id[FootL + o])]);
    if (over > .004f && s.foot[f].lock) { vec3 got = s.s.at(ToeL + o); s.foot[f].at.x = s.x + face * got.x; s.foot[f].at.z = got.z; s.rep.drag[f] += over; }
  }
}

// Off his feet: arms, legs and head hang behind the trunk. Pulled down on the way up, loose at the top, on the way down they search for the floor. One arm and one leg are always a little later.
void Director::trail(int i, const View& v, PoseData& P) {
  Side& s = f_[i]; auto& b = v.state().bot[i]; const bool fly = s.knocked && s.live && b.y > 0 && s.tg.a.clip == cHitLaunch && !v.state().result; const float k = s.rig.hipHeight / .9f, u = fly ? std::clamp(1 - (floorTicks(b.y, b.vy) - v.alpha) / s.knockT, 0.f, 1.f) : 0, most = std::min(1.f, s.knockT / 24), run = v.match.frozen() ? 0 : ticks_;
  auto W = Turn::W; auto pull = [&](float x) { return fly ? most * (W(x, 0, .16f) * (1 - W(x, .16f, .44f)) - .75f * W(x, .3f, .56f) * (1 - W(x, .58f, .76f)) + .8f * W(x, .7f, .94f)) : 0; };
  for (int h = 0; h < 2; h++) { const float late = h ? .07f : 0; auto to = [&](float& x, float want) { x += (want - x) * (1 - decay(run, 1.4f)); }; to(s.hang[h], (h ? 1.f : .8f) * pull(u - late)); to(s.dangle[h], pull(u - .04f - .09f * float(1 - h))); }
  s.nod += ((fly ? -.32f * pull(u - .05f) : 0) - s.nod) * (1 - decay(run, 1.4f));
  if (fly || std::fabs(s.dangle[0]) + std::fabs(s.dangle[1]) > .002f) for (int f = 0; f < 2; f++) { const float a = s.dangle[f]; vec3 d = P.foot[f].ball - P.hips; const float l = glm::length(d); if (l < .1f) continue; d *= a > 0 ? 1 + .10f * a : 1 + .26f * a; d += vec3((f ? -.10f : .06f) * a, -.12f * std::max(a, 0.f), 0) * k; const float now = glm::length(d), far = std::max(l, .93f * s.rig.hipHeight); if (now > far) d *= far / now; P.foot[f].ball = P.hips + d; }
}

// What the clip leaves cold (bearing.h).
void Director::carriage(int i, const View& v, PoseData& P) {
  Side& s = f_[i]; auto& g = v.state(); auto& b = g.bot[i]; const Act a = b.action(); const Rig& r = s.rig; const float run = v.match.frozen() || !s.live ? 0 : ticks_; auto W = Turn::W;
  const bool noL = g.parts[i].lead >= 32, noR = g.parts[i].rear >= 32, noArm[2] = {g.wear[i].left >= 28, g.wear[i].right >= 28}, calm = !g.result && v.match.delay <= 0;
  { const float w = calm && s.landClip == cTripped && s.land < kKneel && b.y <= 0 && !noL && !noR ? (s.tg.a.clip == cTripped ? 1.f : s.tg.fall.clip == cTripped ? s.tg.wfall.x : 0.f) * W(s.land, .5f, 5.5f) * (1 - W(s.land, 7.5f, 18)) : 0;      // whoever walks off or is struck meanwhile leaves the pose, never falls back into it
    if (s.land < 1 && b.y <= 0) s.leave = false; if (w < s.caught - .001f) s.leave = true; if (!s.leave || w < s.caught) s.caught += std::clamp(w - s.caught, -run / 9, run / 5); bearing::caught(r, P, smooth(s.caught), !noArm[1] ? 1 : !noArm[0] ? 0 : -1); }
  { const bool fly = calm && s.knocked && !s.flips && b.y > 0 && s.tg.a.clip == cHitLaunch; const float u = fly ? std::clamp(1 - (floorTicks(b.y, b.vy) - v.alpha) / s.knockT, 0.f, 1.f) : 0; bearing::aloft(r, P, fly ? std::min(1.f, s.knockT / 24) * W(u, 0, .2f) * (1 - W(u, .85f, 1)) : 0, u, s.id & 1 ? 1.f : -1.f); }
  if (calm && a == Hit && s.pulled && s.hitClip == cHitHeavy && b.y <= 0 && !noL && !noR) bearing::dragged(r, P, W(v.at(i), -1.5f, 3) * (1 - W(v.at(i), 7, 12)));
  { const float to = calm && a == Block && !(b.last & KeyDown) && s.tg.a.clip != cBlockLow && s.tg.a.clip != cBlockLowHit ? s.tg.a.clip == cBlockPerfect ? .35f : 1.f : 0; s.guard += std::clamp(to - s.guard, -run / 7, run / 5); bearing::guard(r, P, smooth(s.guard), s.id, !noArm[0], !noArm[1]); }
  if (s.id == sig::Titan) { const float to = calm && b.y <= 0 && !noL && !noR && s.land >= landEnd(s) ? (a == Idle ? 1.f : a == Walk ? .7f : 0.f) * (tired(b) ? .25f : 1.f) : 0.f; if (!s.live) s.tall = to; s.tall += std::clamp(to - s.tall, -run / 5, run / 9); bearing::tall(r, P, smooth(s.tall), a == Idle); }
  { const float to = calm && tired(b) && b.y <= 0 && !noL && !noR && (a == Idle || a == Walk) ? kWeary[s.id] : 0.f; if (!s.live) s.weary = to; s.weary += std::clamp(to - s.weary, -run / 7, run / 8); bearing::weary(r, P, smooth(s.weary)); }
  if (carry_.on && calm && a == Throw && g.bot[1 - i].action() == Thrown && !noL && !noR) bearing::lift(r, P, heft_, v.at(1 - i));
  const bool one = noL != noR && calm && b.y <= 0 && (a == Idle || a == Block) && s.tg.a.clip != cTripped && s.land > 5; s.sway.w = std::clamp(s.sway.w + (one ? 1.f / 12 : -1.f / 6) * run, 0.f, 1.f); if (s.sway.w > 0) s.sway.t += run;
  if (noL != noR) bearing::balance(r, P, {smooth(s.sway.w) * (a == Block ? .55f : 1.f), s.sway.t}, s.id, noL ? 1 : 0, !noArm[0], !noArm[1]);
}

// The next blend starts from the arm as it was drawn, corrections included.
void Director::keepArm(Side& s, int side) { for (int r : {UpperarmL, ForearmL, HandL}) { size_t j = size_t(s.rig.id[r + side * kSide]); s.shown.q[j] = s.s.q[j]; } }
void Director::solve(int i, const View& v) {
  Side& s = f_[i]; auto& g = v.state(); auto &b = g.bot[i], &foe = g.bot[1 - i]; const Rig& r = s.rig; const bool frozen = v.match.frozen(); const int face = b.face < 0 ? -1 : 1; const float k = r.hipHeight / .9f;
  // In a throw both change sides while they are seen from the front (contract 8.3): a short blend. Everywhere else the robot turns round (turn.h).
  const bool lifted = b.action() == Thrown || foe.action() == Thrown, turned = s.live && face != s.face, drawn = turned && b.action() == Signature && s.clip >= cSigA && s.clip < Clips && info(s, s.clip).flip >= 0 /* the clip draws the turn */, flipped = turned && (lifted || drawn);
  if (turned) {                                                            // the reflection turns over: same picture, new names
    if (flipped) flipPose(r, s.shown), flipPose(r, s.before), s.turn.on = false, s.turn.slot = 0; else { s.turn.begin(r, s.s, s.rep.x, s.rep.y, float(s.face), s.x, b.y > 0); if (b.action() == Walk && g.parts[i].lead < 32 && g.parts[i].rear < 32) s.phase = firstStep(i, b.vx * float(face) > 0 ? cWalkF : cWalkB, float(face), b.vx * float(face)); }
    std::swap(s.foot[0], s.foot[1]); auto turn = [](vec3& a) { a = vec3(a.x, -a.y, -a.z); }; for (auto* q : {&s.chest, &s.head}) turn(q->x), turn(q->v); s.pelvis.x.x *= -1; s.pelvis.v.x *= -1; s.fix = vec3(0); s.reach.x *= -1; std::swap(s.tuck[0], s.tuck[1]); for (int f = 0; f < 2; f++) { s.tuckX[f] = 0; if (s.turn.on && b.y > 0) s.tuck[f] = 0; }      // the turn starts from the legs as they are drawn, drawn up as they are: not twice
  }
  if (turned) s.passed = !flipped && crossing(g);
  { const Act a = b.action(); const int now = a == Signature || g.sig[i].stage == 2 ? int(g.sig[i].stage) : 0, was = s.stage; if (now != was || (a == Signature && s.act != Signature)) s.stage = now, s.from = b.frame; sigWas_ = was; }
  const int before = s.act, stage = sigWas_; s.face = face; Target t = resolve(i, v); s.tg = t; const sig::Cue q = cue(i, v); const sig::Blow out = sig::blow(q); const bool again = q.on && s.stage == 2 && stage != 2 && s.act == int(b.act) && b.used == 0 && b.type == 9;      // Onyx: the second claw is a blow of its own
  // Presentation-only root after a knockout: finish the fall and slide out.
  if (g.result && (b.action() == KO || b.action() == Win)) { float n = v.at(i); s.y = std::max(0.f, s.koY + s.koV * n - kGravity / 2 * n * n); s.x = std::clamp(b.x + s.koVx * (1 - std::pow(.84f, n)) / .16f, std::min(b.x, -4.5f), std::max(b.x, 4.5f)); }
  const bool ending = b.action() == Win && s.atk >= 0 && v.at(i) < s.lastEnd; if (b.action() != Win) s.atk = -1;
  const bool loop = t.stance || int(b.act) == Walk || int(b.act) == Air, restart = !loop && s.act == int(b.act) && b.frame < s.frame - .5f, change = s.live && (flipped || turned /* the turn leads over by itself */ || restart || t.a.clip != s.clip || t.a.mirror != s.clipMirror || (int(b.act) != before && !ending) || (int(b.act) == Air && s.hop) || again || s.sorted); s.sorted = false;
    if ((int(b.act) != before && !ending) || restart || again) { s.struck = false; s.stop = -1; s.fixHold = 0; s.rep.contact = false; s.fix = vec3(0); s.entry = b.frame; }
  for (auto& e : v.events) if ((e.type == FightEvent::Hit || e.type == FightEvent::Blocked || e.type == FightEvent::Clash) && (e.type == FightEvent::Clash || i == int(g.attacker))) s.fixed = false, s.clash = e.type == FightEvent::Clash, s.struck = true, s.struckT = ending ? s.atkFrame : b.frame;
  PoseData P = sample(s, t, 0); if (s.pin > 0) s.pin -= ticks_, t.snap = 0; const bool pinned = s.pin > 0;
  if ((b.action() == Dive || b.action() == AirJab) && b.y > 0 && b.vy < 0 && !g.result) if (const float near_ = (1 - smooth((floorTicks(b.y, b.vy) - v.alpha - .3f) / 5)) * (1 - s.fixHold); near_ > 0) {      // coming down out of a blow: the legs reach for the floor before it is there
    PoseData z; one(s, {cLandHard, 0, 0}, 0, z); for (size_t j = 0; j < P.q.size(); j++) if (r.lower[j]) P.q[j] = nlerp(P.q[j], z.q[j], near_); P.hips = glm::mix(P.hips, z.hips, near_); for (int f = 0; f < 2; f++) P.foot[f] = {glm::mix(P.foot[f].ball, z.foot[f].ball, near_), nlerp(P.foot[f].rot, z.foot[f].rot, near_)};
  }
  if (t.rock >= 0) rock(s, P, t.rock);
  trail(i, v, P); carriage(i, v, P); if (v.match.delay <= 0 && !g.result) sig::shape(q, r, P);
  if (change) {
    PoseData n = sample(s, t, 1); if (t.rock >= 0) rock(s, n, t.rock + 1); if (drawn) { sig::Cue w = q; w.still = true; sig::shape(w, r, n); } float keep = 1 - t.snap, dt = std::max(.25f, s.between);
    for (size_t j = 0; j < P.q.size(); j++) { s.off[j] = log(s.shown.q[j] * glm::conjugate(P.q[j])) * keep; s.vel[j] = t.snap > 0 ? vec3(0) : limit(log(s.shown.q[j] * glm::conjugate(s.before.q[j])) / dt - log(n.q[j] * glm::conjugate(P.q[j])), .4f); }
    s.hipOff = (s.shown.hips - P.hips) * keep; s.hipVel = t.snap > 0 ? vec3(0) : limit((s.shown.hips - s.before.hips) / dt - (n.hips - P.hips), .06f);
    for (int f = 0; f < 2; f++) { s.footOff[f] = nlerp(quat(1, 0, 0, 0), s.shown.foot[f].rot * glm::conjugate(P.foot[f].rot), keep); FootState& F = s.foot[f]; if (!F.lock) { vec3 ball = P.foot[f].ball; F.err = (F.at - vec3(s.x + float(face) * ball.x, s.y + ball.y, ball.z)) * keep; F.t = 0; F.T = std::max(3.f, t.blend); float far = std::hypot(F.err.x, F.err.z); F.step = t.ground && s.y < .01f && far > .08f * k && F.at.y < r.ballHeight + .05f * k; F.lift = F.step ? std::min(.09f, .015f + .15f * far) * k : 0; } }
    s.bT = turned && !flipped ? 0 : !flipped ? t.blend : lifted || drawn ? 3 : b.attacking() ? t.blend : std::max(t.blend, 10.f); s.bt = t.snap > 0 || pinned ? 0 : std::min(1.f, ticks_);
  } else if (!pinned) s.bt += ticks_;
  if (s.live && s.bt < s.bT) { for (size_t j = 0; j < P.q.size(); j++) if (vec3 e = inertia(s.off[j], s.vel[j], s.bT, s.bt); e != vec3(0)) P.q[j] = glm::normalize(exp(e) * P.q[j]); P.hips += inertia(s.hipOff, s.hipVel, s.bT, s.bt); float w = 1 - smooth(s.bt / s.bT); for (int f = 0; f < 2; f++) P.foot[f].rot = glm::normalize(nlerp(quat(1, 0, 0, 0), s.footOff[f], w) * P.foot[f].rot); }
  if (!s.live) s.before = P, s.between = 1; else if (ticks_ > 0) s.before = std::move(s.shown), s.between = ticks_;
  s.shown = P;
  if (int(b.act) == Air && !s.mid && !s.knocked) s.lift = (rise(s.flightT) * s.ref[t.a.clip].bind->scale - s.y) * (1 - (s.flight < kHop ? Turn::W(s.flightE, 3.7f, s.flight / 2) : Turn::W(s.flightT, 4.4f, 12))), s.liftFrom = s.lift, s.liftBack = 0; else if (s.lift != 0) s.liftBack += ticks_, s.lift = s.liftFrom * (1 - smooth(s.liftBack / 4.4f));   // a jump that is lower or higher than the standard one; after a strike out of the push back on the root before it lands
  if (carry_.on && b.action() == Throw && lifted) { const float d = carry_.sink(v.at(1 - i)); P.hips.y -= d; for (auto& f : P.foot) f.ball.y -= d; }
  if (carry_.on && b.action() == Thrown && b.frame < 24) { const float d = carry_.aside(v.at(i)); P.hips.z += d; for (auto& f : P.foot) f.ball.z += d; }
  s.rep.lift = s.lift; P.hips.y += s.lift; for (auto& f : P.foot) f.ball.y += s.lift;
  if (s.turn.on) {                                                         // how long the turn may still take: until a strike lands, shorter for somebody who is hit or blocks
    const float at = v.at(i), c = out.startup; const Act a = b.action(); if (b.attacking() ? s.act != int(b.act) : a != Hit && a != Tripped) s.passed = false;
    const float due = s.passed ? -1.f /* they went past each other: nothing waits for the turn */ : b.attacking() && c > 0 ? at < c ? std::max(.05f, c - .35f - at) : .5f : a == Hit || a == Tripped || a == KO ? std::max(.5f, 4 - at) : a == Block ? std::max(.5f, 5 - at) : -1.f;
    s.turn.apply(r, kTurns[s.id], P, {s.x, s.y, face, frozen ? 0 : ticks_, b.y > 0, due}, s.s, s.rep.x, s.rep.y);
  }
  s.turn.keep(P, ticks_);

  // Strike correction: bring the limb from the authored contact point to the real one.
  const int move = ending ? s.atk : int(b.act); const sig::Blow m = ending ? sig::Blow{float(moveTiming(move, int(b.type)).startup), float(moveTiming(move, int(b.type)).active), float(moveTiming(move, int(b.type)).duration), rules::kMoves[moveRow(move, int(b.type))].reach} : out; const auto& c = info(s, t.a.clip); const bool lift = b.action() == Throw && foe.action() == Thrown; float shift = 0; s.rep.contact = false; s.fixHold = 0; vec3 limbFix(0); const float at = v.at(i) + (ending ? s.atkFrame : 0); const bool swing = m.duration && c.effector && !lift && !(move == Signature && wave(int(b.type)) && !(int(b.type) == sig::Titan && t.a.clip != cSignature) /* his fists close to the other one strike */);
  auto effector = [&](const Solve& q, bool flipSide) { int e = c.effector; int f = ((e - 1) & 1) ^ int(flipSide), o = f * kSide; if (e == kba::BothFists) return (q.fist(0) + q.fist(1)) * .5f; if (e <= kba::FistR) return q.fist(f); if (e <= kba::SoleR) return q.at(ToeL + o) + q.delta(FootL + o) * vec3(-.03f * k, -r.ballHeight, 0); if (e <= kba::InstepR) return q.at(ToeL + o) + q.delta(FootL + o) * vec3(-.06f * k, .035f * k, 0); return q.at(Head) + q.delta(Head) * vec3(.12f * k, .165f * k, 0); };
  const bool flipSide = s.ref[t.a.clip].mirror != t.a.mirror; Solve& S = s.s; vec3& exact = s.exact;
  if (swing) {
    Target q = t; q.a.t = c.startup; q.fall = {}; PoseData C = sample(s, q, 0); if (sig::Cue w = cue(i, v); w.on && !g.result) w.frame = m.startup, w.ticks = 0, w.still = true, sig::shape(w, r, C); Solve z; z.begin(r, C); for (int f = 0; f < 2; f++) { int o = f * kSide; vec3 rel = r.restT[size_t(r.id[ToeL + o])] - r.restT[size_t(r.id[FootL + o])]; z.limb(r.id[ThighL + o], r.id[ShinL + o], r.id[FootL + o], C.foot[f].ball - C.foot[f].rot * rel); z.place(r.id[FootL + o], C.foot[f].rot * r.restR[size_t(r.id[FootL + o])]); }
    vec3 E = effector(z, flipSide); s.rep.from = E; s.body = std::max(.12f, C.hips.x); const int a = move; const float fx = f_[1 - i].x, dx = (fx - s.x) * float(face), dist = c.dist > 0 ? c.dist : dx; const bool above_ = (a == Dive || a == AirJab) && s.y > f_[1 - i].y + .4f /* onto him from the air: he may be right under him */, near_ = dx > (above_ ? -.3f : 0.f) && dx < dist + .35f; vec3 want(std::min(std::max(dx, above_ ? -.3f : .6f), dist) - .23f, c.point[1], E.z);
    if (near_ && a != Throw) { bool blind = g.parts[1 - i].head >= 32; float h = a == Sweep ? .26f : a == Low ? .8f : a == Headbutt || a == Roundhouse || a == Upper ? 1.72f : a == AirJab || a == Dive ? 1.28f + s.y - f_[1 - i].y : 1.42f; bool skull = !blind && h >= 1.56f && foe.y <= 0 && foe.action() != Duck; want.y = f_[1 - i].y - s.y + (skull ? 1.73f : std::clamp(h, .22f, 1.42f)); }
    if (vec3 to; near_ && a == Upper && want.y > 1.6f && !s.struck && chin(1 - i, v, to)) want.x = std::clamp((to.x - s.x) * float(face), want.x - .34f, want.x + .34f), want.y = std::clamp(to.y - s.y, want.y - .42f, want.y + .15f);
    if (const float late = std::clamp((at - float(m.startup) - 2) / 3, 0.f, 1.f), over = dx - m.reach + (a == Signature || a == Throw ? 0 : .16f * late); misses && !s.struck && near_ && f_[1 - i].live && over > 0) {      // the rules let this one fall short: then the metal stops short as well, visibly
      const Side& o = f_[1 - i]; const int f = ((c.effector - 1) & 1) ^ int(flipSide), limb = c.effector == kba::Brow ? kSkull : c.effector == kba::BothFists ? kHand | kHand << kSide : (c.effector <= kba::FistR ? kHand : kFoot) << (f * kSide);
      const float tip = ahead(z, s.shell, limb, -9, 9, 1) - E.x, y = want.y + s.y - o.y, wall = dx - ahead(o.s, o.shell, kBody, y - .4f, y + .4f, float(-o.face * face));
      want.x = std::min(want.x, wall - kGap - std::max(0.f, tip));
      const float fists = dx - ahead(o.s, o.shell, kHand | kHand << kSide, y - .2f, y + .2f, float(-o.face * face)); want.x = std::max(want.x - .22f, std::min(want.x, fists - .05f - std::max(0.f, tip)));      // nor on the fists he holds in front of him
    }
    s.wait -= ticks_; if (const float up = s.wait > 0 ? 0 : s.rise * (1 - decay(ticks_, 1.4f)); s.struck && at <= s.struckT + .01f && up > 0) s.point.y += up, s.rise -= up, s.fix.y += up;
    if (s.struck) exact = vec3((s.point.x - s.x) * float(face), s.point.y - s.y, E.z);
    vec3 d = limit(vec3(want.x - E.x, std::clamp(want.y - E.y, -.45f, .45f), 0), above_ ? 1.6f : .85f); if (!s.struck) s.fix = at < s.entry + 2 && s.fix == vec3(0) ? d : s.fix + (d - s.fix) * (1 - decay(ticks_, 1.f));
    const float su = float(m.startup), end = su + float(m.active) - 1, off = s.struck ? s.struckT + .5f : end; float wl = smooth((at - std::max(s.entry, su - 4)) / std::max(1.f, su - std::max(s.entry, su - 4))) * (1 - smooth((at - off) / 5)), wb = smooth((at - s.entry) / std::max(1.f, (su - s.entry) * .7f)) * (1 - smooth((at - off) / 9));
    bool head = c.effector == kba::Brow; float share = std::clamp(s.fix.x * (head ? 1.f : .8f), -(std::max(0.f, C.hips.x) + (head ? .42f : .06f)) * (t.legs.clip >= 0 ? .3f : 1.f), head ? .15f : .06f); if (s.struck && s.fixed) share = s.share; else s.share = share; shift = share * wb; limbFix = (s.fix - vec3(shift, 0, 0)) * wl;
    s.fixHold = wl; s.rep.contact = s.struck && at <= s.struckT + .01f && !(s.clash && head); s.rep.clash = s.clash; if (s.rep.contact && s.stop >= 0) s.stop = std::max(.01f, (f_[1 - i].x - s.x) * float(face) - exact.x);
  }
  P.hips.x += shift; s.shift = shift; s.shown.hips.x += shift; s.rep.shift = shift; s.rep.fix = s.fix;
  // Impact: springs run slowly through the hit stop, the shake dies with it.
  float run = pinned ? 0 : ticks_ * (frozen ? .25f : 1.f); spring(s.chest, run, 2.6f, .42f); spring(s.head, run, 3.4f, .38f); spring(s.pelvis, run, 2.8f, .6f); s.shakeT += ticks_; float q8 = std::max(0.f, 1 - s.shakeT / 8); if (frozen && s.shakeT > .5f) P.hips.x += s.shake * k * q8 * q8 * (int(s.shakeT + .5f) & 1 ? 1.f : -1.f);
  P.hips += limit(s.pelvis.x, .08f) * k; S.begin(r, P);
  if (vec3 x = limit(s.chest.x, .5f); glm::length(x) > 1e-4f) for (int j : {Spine1, Spine2, Spine3}) S.turn(r.id[j], exp(x / 3.f));
  if (vec3 x = limit(s.head.x, .5f); glm::length(x) > 1e-4f) for (int j : {Neck, Head}) S.turn(r.id[j], exp(x / 2.f));
  for (int h = 0; h < 2; h++) if (const float a = s.hang[h]; std::fabs(a) > .002f) for (int j : {UpperarmL, ForearmL}) { const int o = h * kSide; vec3 d = S.at(j == UpperarmL ? ForearmL + o : HandL + o) - S.at(j + o); if (float l = glm::length(d); l > .01f) if (vec3 x = glm::cross(d / l, vec3(0, -1, 0)); glm::length(x) > .05f) S.turn(r.id[j + o], glm::angleAxis((j == UpperarmL ? .6f : .5f) * a * std::min(1.f, 1.6f * glm::length(x)), glm::normalize(x))); }
  if (std::fabs(s.nod) > .002f) for (int j : {Neck, Head}) S.turn(r.id[j], glm::angleAxis(s.nod / 2, vec3(0, 0, 1)));
    if (t.lying) {                                                           // a robot thicker than the authoring rig rests on its shell, not in the floor
    float low = 0; for (int j : {Hips, Spine2, Spine3}) { vec3 p = S.at(j); quat d = S.delta(j); float w = .16f * k; for (float side : {-1.f, 1.f}) { low = std::min(low, p.y + s.y + (d * vec3(-r.backDepth * .92f, 0, side * w)).y); low = std::min(low, p.y + s.y + (d * vec3(r.frontDepth * .92f, 0, side * w)).y); } }
    vec3 p = S.at(Head); low = std::min(low, p.y + s.y + (S.delta(Head) * vec3(0, .1f * k, 0)).y - .10f * k); const bool off[4] = {g.wear[i].left >= 28, g.wear[i].right >= 28, g.parts[i].lead >= 32, g.parts[i].rear >= 32}; const int tips[4] = {HandL, HandR, FootL, FootR}; const bool fly = carry_.on && b.action() == Thrown && b.frame < 23;      // in flight a limb bends at the floor (floor.h), it does not lift the body
    for (int q = 0; q < 4 && !fly; q++) if (int j = tips[q]; !off[q] && (q < 2 || !t.ground)) low = std::min(low, S.at(j).y + s.y - .045f * k); if (low < 0) for (auto& x : S.X) x.y -= low;
  }
  if (t.rest > 0 && !s.shell.low.empty()) if (const float gap = std::min(Carry::lowest(S, s.shell, 1u << Hips | 1u << Spine1 | 1u << Spine2 | 1u << Spine3 | 1u << Neck | 1u << Head), b.action() == KO ? .03f * k + std::max(0.f, Carry::lowest(S, s.shell, 1u << ForearmL | 1u << ForearmR | 1u << HandL | 1u << HandR)) /* he lies on his arm: it carries a little of him */ : 9.f); gap > 0) for (auto& x : S.X) x.y -= gap * t.rest * (1 - smooth((gap - .20f) / .15f));      // a thinner back than the clip was made for: it is on the floor when the rules say so, not above it
  if (t.roll > 0) { uint32_t body = 0; for (int j : {Hips, Spine1, Spine2, Spine3, Neck, Head, ThighL, ThighR, ShinL, ShinR, FootL, FootR, ToeL, ToeR}) body |= 1u << j; float low = Carry::lowest(S, s.shell, body); if (low > 8) for (int j = 0; j < Roles; j++) if (body >> j & 1 && r.id[j] >= 0) low = std::min(low, S.at(j).y - (j == Hips || j == Spine2 || j == Spine3 ? r.backDepth : .07f * k)), low = std::min(low, (S.at(Head) + S.delta(Head) * vec3(0, .2f * k, 0)).y - .05f * k); low += s.y; for (auto& x : S.X) x.y -= low * t.roll; for (auto& f : P.foot) f.ball.y -= low * t.roll; }      // rolling: whatever is lowest runs along the floor
  if (swing && s.fixHold > 0 && c.effector == kba::Brow) {
    vec3 now = effector(S, flipSide), h = S.at(Hips); float dx = s.rep.contact ? exact.x - now.x : limbFix.x, all = 0;
    for (int n = 0; n < 3; n++) { vec3 q = effector(S, flipSide); float a = std::clamp(all - (now.x + dx - q.x) / std::max(.3f, q.y - h.y), -.45f, .45f) - all; all += a; for (int j : {Spine1, Spine2, Spine3}) S.turn(r.id[j], glm::angleAxis(a / 3, vec3(0, 0, 1))); }
    if (s.rep.contact && !s.fixed) s.fix = limit(vec3(dx + shift, 0, 0), .85f), s.fixed = true;
  }
  if (swing && s.fixHold > 0 && c.effector != kba::Brow) {                 // a target beyond the limb's length: the body goes with the blow
    vec3 more(0); float w = s.fixHold;
    if (c.effector <= kba::FistR || c.effector == kba::BothFists) { int o = c.effector == kba::BothFists ? 0 : (((c.effector - 1) & 1) ^ int(flipSide)) * kSide; vec3 d = S.at(HandL + o) + (s.rep.contact ? exact - effector(S, flipSide) : limbFix) - S.at(UpperarmL + o); float L = .985f * (glm::length(r.bones[size_t(r.id[ForearmL + o])].t) + glm::length(r.bones[size_t(r.id[HandL + o])].t)), l = glm::length(d); if (l > L) more = d * ((l - L) / l); }
    else { int f = ((c.effector - 1) & 1) ^ int(flipSide), o = f * kSide; vec3 rel = r.restT[size_t(r.id[ToeL + o])] - r.restT[size_t(r.id[FootL + o])], tip = c.effector <= kba::SoleR ? vec3(-.03f * k, -r.ballHeight, 0) : vec3(-.06f * k, .035f * k, 0), a = s.rep.contact ? exact - P.foot[f].rot * (rel + tip) : P.foot[f].ball - P.foot[f].rot * rel + s.fix * w + vec3(shift * (1 - w), 0, 0), d = a - S.at(ThighL + o); d.z = 0; float L = .985f * (glm::length(r.bones[size_t(r.id[ShinL + o])].t) + glm::length(r.bones[size_t(r.id[FootL + o])].t)), l = glm::length(d); if (l > L) more = d * ((l - L) / l); }
    s.reach += (limit(vec3(more.x, more.y, 0), .22f * k) - s.reach) * (s.rep.contact ? 1.f : 1 - decay(ticks_, 1.5f));
  } else s.reach *= decay(ticks_, 2);
  if (glm::length(s.reach) > 1e-4f) for (auto& x : S.X) x += s.reach;
  // Lying down, the chest shell touches first because it is the thickest part. The body tips over that edge until the hips or a leg rest as well.
  { float want = 0, limp = 0; vec3 chest = S.at(Spine3), hip = S.at(Hips), along(hip.x - chest.x, 0, hip.z - chest.z); float len = glm::length(along); const bool face = (S.delta(Spine3) * vec3(1, 0, 0)).y < 0; const float d = face ? r.frontDepth : r.backDepth;
    if (len > 1e-3f) along /= len; const float flat = smooth((len - .06f * k) / (.16f * k));      // hips under the chest: there is nothing left to tip over
    if (t.lying && len > .15f * k) {
      float near_ = 1 - smooth((chest.y + s.y - d - .02f) / .12f), a = .32f; struct { int role; float r; } rest[] = {{Hips, .105f}, {ShinL, .07f}, {ShinR, .07f}, {FootL, .075f}, {FootR, .075f}, {ToeL, .04f}, {ToeR, .04f}};
      for (auto& q : rest) if (!((q.role == ShinL || q.role == FootL || q.role == ToeL) && g.parts[i].lead >= 32) && !((q.role == ShinR || q.role == FootR || q.role == ToeR) && g.parts[i].rear >= 32)) { vec3 x = S.at(q.role); float far = glm::dot(x - chest, along); if (far > .2f * k) a = std::min(a, std::atan2(std::max(0.f, x.y + s.y - q.r * k), far)); }
      want = a * near_; limp = near_;
    }
    s.tilt = s.live ? s.tilt + (want - s.tilt) * (1 - decay(ticks_, t.lying ? 2.5f : 1.5f)) : want; if (const float tilt = s.tilt * flat; tilt > 1e-3f) { vec3 edge = chest - vec3(0, d, 0); S.turn(r.id[Hips], glm::angleAxis(tilt, glm::cross(along, vec3(0, 1, 0)) * -1.f)); vec3 now = S.at(Spine3); quat q = glm::angleAxis(tilt, glm::cross(along, vec3(0, 1, 0)) * -1.f); vec3 to = edge + q * (chest - edge); for (auto& x : S.X) x += to - now; float low = 0; for (int j : {HandL, HandR, Head, FootL, FootR, ShinL, ShinR, ToeL, ToeR}) if (j == Head || t.rest < .5f || s.shell.low.empty()) low = std::min(low, S.at(j).y + s.y - (j == ToeL || j == ToeR ? .036f : .045f) * k); if (low < 0) for (auto& x : S.X) x.y -= low; }
    s.limp = s.live ? s.limp + (limp - s.limp) * (1 - decay(ticks_, t.lying ? 3.f : 1.5f)) : limp;
    auto sag = [&](int joint, std::initializer_list<std::pair<int, float>> ends, float most) {      // a limb without power sinks until it touches
      float a = most; vec3 o = S.at(joint), dir(0); for (auto& e : ends) { vec3 x = S.at(e.first), h(x.x - o.x, 0, x.z - o.z); float far = glm::length(h); if (far < .05f * k) continue; dir = h / far; a = std::min(a, std::atan2(std::max(0.f, x.y + s.y - e.second * k), far)); }
      if (dir != vec3(0) && a * s.limp > 1e-3f) S.turn(r.id[joint], glm::angleAxis(a * s.limp, glm::cross(vec3(0, 1, 0), dir) ));
    };
    if (s.limp > .001f) { sag(UpperarmL, {{ForearmL, .06f}, {HandL, .055f}}, .6f); sag(UpperarmR, {{ForearmR, .06f}, {HandR, .055f}}, .6f); 
      vec3 o = S.at(Neck), tip = S.at(Head) + S.delta(Head) * vec3(0, .13f * k, 0), dir(tip.x - o.x, 0, tip.z - o.z); float far = glm::length(dir);      // the skull hangs back until it rests, or as far as the neck lets it
      if (far > .03f * k) S.turn(r.id[Neck], glm::angleAxis(std::clamp(std::atan2(tip.y + s.y - .14f * k, far), 0.f, 1.f) * s.limp, glm::cross(vec3(0, 1, 0), dir / far))); }
  }
  feet(i, v, P, change);
  { const Side& o = f_[1 - i]; const bool over = clears && b.action() == Air && b.y > 0 && !s.knocked && o.live && foe.y <= 0 && foe.action() != KO;      // jumping over somebody: he draws up the boot that would go through him
    for (int f = 0; f < 2; f++) {
      const int q = f * kSide; float want = 0, pull = 0; const bool gone = f ? g.parts[i].rear >= 32 : g.parts[i].lead >= 32; const vec3 hip = S.at(ThighL + q), foot = S.at(FootL + q);
      if (over && !gone) { const float x = ((s.x + float(face) * (foot.x + .05f * k)) - o.x) * float(o.face), top = above(o.s, o.shell, x - .26f, x + .26f) + o.y, need = top + .05f - (foot.y + s.y - .13f * k); if (top > 0 && need > 0) want = std::min(need, std::max(0.f, hip.y - foot.y - kDrawn * k)) * (1 - smooth((need - .85f) / .30f));
        if (need - want > .04f) { const float y = foot.y + want + s.y - o.y, wall = (o.x - s.x) * float(face) - ahead(o.s, o.shell, kBody | kHand | kHand << kSide, y - .22f, y + .22f, float(-o.face * face)); if (wall < 8 && wall > hip.x - .15f) pull = std::clamp(foot.x + .24f * k - wall, 0.f, .42f * k); } }      // too low for that: it stays on his side
      s.tuck[f] = s.live ? s.tuck[f] + (want - s.tuck[f]) * (1 - decay(ticks_, want > s.tuck[f] ? s.turn.on ? .7f : 1.2f : 3.f)) : want; if (b.y > 0 && b.vy < 0) s.tuck[f] = std::min(s.tuck[f], .6f * k * smooth((floorTicks(b.y, b.vy) - v.alpha) / 7));      // he needs them for the floor
      if (s.out.mirrored != (s.face < 0)) s.tuckX[f] = 0; s.tuckX[f] = s.live ? s.tuckX[f] + (pull - s.tuckX[f]) * (1 - decay(ticks_, 2.f)) : pull;
      if (s.tuck[f] + s.tuckX[f] > .002f && !gone) { const quat was = S.R[size_t(r.id[FootL + q])]; S.limb(r.id[ThighL + q], r.id[ShinL + q], r.id[FootL + q], foot + vec3(-.12f * s.tuck[f] - s.tuckX[f], s.tuck[f] + .25f * s.tuckX[f], 0)); S.place(r.id[FootL + q], was); }
    } }
  { const Side& o = f_[1 - i]; const bool ko = g.result && b.action() == KO && s.y > .02f, fly = (ko || (s.knocked && b.y > 0 && !g.result)) && s.live && o.live && t.a.clip == cHitLaunch && !o.shell.low.empty(), bend = ko || (fly && s.flips); const float free = ko ? smooth(saturate(t.wb * 2.5f - .25f)) : smooth((t.a.t - 7) / 6), long_ = ko ? smooth((t.wb - .28f) / .5f) : smooth((t.a.t - 13) / 9);      // thrown up by a blow: his legs hang down in front of the other one until there is room for them
    for (int f = 0; f < 2; f++) {
      const int q = f * kSide; if (f ? g.parts[i].rear >= 32 : g.parts[i].lead >= 32) { s.fold[f] = 0; continue; } const vec3 hip = S.at(ThighL + q), foot = S.at(FootL + q), knee = S.at(ShinL + q); float want = 0, back = 0, tight = 0;
      if (fly) { const float y = .5f * (foot.y + knee.y) + s.y - o.y, wall = (o.x - s.x) * float(face) - ahead(o.s, o.shell, bend && !ko ? kBody | kHand | kHand << kSide : kBody, y - .42f, y + .42f, float(-o.face * face)); if (ko) tight = smooth(((1.02f * k) - (wall - hip.x)) / (.25f * k)); if (wall < 8) want = std::clamp(std::max(foot.x + .20f * k, knee.x + .12f * k) + (ko ? .10f : .06f) - wall, 0.f, .85f * k); }
      if (bend) {      // knocked out, or on his way into a somersault: the whole leg stays back round the hip, a pulled foot would throw the knee over on its way up
        const vec3 d = foot - hip; const float l = std::max(.1f, std::hypot(d.x, d.y)), a = std::atan2(d.x, -d.y); if (want > 0 && a > 0) back = std::clamp(a - std::asin(std::clamp((d.x - want) / l, -.35f, 1.f)) + (ko ? .4f : .8f) * s.drawn[f], 0.f, 2.4f) * (1 - free); want = 0;
      }
      s.swung[f] += (back - s.swung[f]) * (s.live ? 1 - decay(ko || !v.match.frozen() ? ticks_ : 0, back > s.swung[f] ? 1.f : 2.5f) : 1.f); if (s.swung[f] > .004f) S.turn(r.id[ThighL + q], exp(vec3(0, 0, -s.swung[f])));
      { const float to = bend && t.a.clip == cHitLaunch && (s.swung[f] > .1f || s.drawn[f] > .1f) ? ko ? std::max(1 - long_, .40f * tight) : (1 - long_) * smooth((t.a.t - 5) / 3) : 0.f; s.drawn[f] += (to - s.drawn[f]) * (s.live ? 1 - decay(ko || !v.match.frozen() ? ticks_ : 0, to > s.drawn[f] ? 2.f : 3.f) : 1.f);      // and comes up bent, close to his body: there is no room yet to swing it over the other one
        if (s.drawn[f] > .004f) { const vec3 h = S.at(ThighL + q), e = S.at(FootL + q); const quat was = S.R[size_t(r.id[FootL + q])]; S.limb(r.id[ThighL + q], r.id[ShinL + q], r.id[FootL + q], h + (e - h) * (1 - .72f * s.drawn[f])); S.place(r.id[FootL + q], was); } }
      s.fold[f] += (want - s.fold[f]) * (s.live ? 1 - decay(v.match.frozen() ? 0 : ticks_, want > s.fold[f] ? .5f : 2.5f) : 1.f); if (s.fold[f] < .002f) continue;
      const vec3 d = foot - hip; const float l = glm::length(d), hang = s.fold[f], x = std::max(d.x - hang, std::min(d.x, -.35f * l)), up = std::sqrt(std::max(.01f, l * l - x * x)); vec3 to = hip + vec3(x, glm::mix(d.y, -up, saturate(hang / (.30f * k))), d.z); to.y = std::max(to.y, r.ankleHeight - s.y);
      const quat was = S.R[size_t(r.id[FootL + q])]; S.limb(r.id[ThighL + q], r.id[ShinL + q], r.id[FootL + q], to); S.place(r.id[FootL + q], exp(vec3(0, 0, -.6f * saturate(hang / (.5f * k)))) * was);
    } }
  if (swing && (s.fixHold > 0 || s.stop > 0) && (c.effector <= kba::FistR || c.effector == kba::BothFists)) {
    vec3 now = effector(S, flipSide), go = s.rep.contact ? exact - now : limbFix; if (s.rep.contact) { go.z = 0; if (!s.fixed) s.fix = limit(go + vec3(shift, 0, 0), 1.4f), s.fixed = true; }
    if (s.stop >= 0) { const float dx = (f_[1 - i].x - s.x) * float(face); if (!s.rep.contact && s.stop > 0) go.x = std::min(go.x, dx - s.stop - now.x); }      // a guard stopped it: the fist gets no further than where it met the forearms, however far the clip follows through
    for (int f = 0; f < 2; f++) if (c.effector == kba::BothFists || f == (((c.effector - 1) & 1) ^ int(flipSide))) { int o = f * kSide; S.limb(r.id[UpperarmL + o], r.id[ForearmL + o], r.id[HandL + o], S.at(HandL + o) + go); if (!s.turn.on) keepArm(s, f); }
  }
  if (swing) s.rep.effector = effector(S, flipSide), s.rep.wanted = s.rep.contact ? exact : s.rep.effector;
  if (s.tg.rock >= 0) { float under = 0; for (float o : {-.12f, .12f}) under = std::max(under, -(S.at(Spine3) + S.delta(Spine3) * (vec3(-.20f, .15f, o) * k)).y - s.y - .005f); if (under > 0) for (auto& x : S.X) x.y += under; }      // rocking on his shoulders, not in the floor
  s.rep.clip = t.a.clip; s.rep.over = t.b.clip; s.rep.t = t.a.t; s.act = int(b.act); s.frame = b.frame; s.clip = t.a.clip; s.clipMirror = t.a.mirror; s.live = true;
}
// The three with a throw of their own. Halo: both palms at his sides. Echo: hands at his shoulders until she lies, then both soles. Anubis holds nothing.
void Director::hold(int i, const View& v, float f) {
  auto& g = v.state(); Side &s = f_[i], &o = f_[1 - i]; if (s.way == 2 || o.shell.grids.empty()) return; auto& J = pack_.ref[size_t(o.shared.ref[Spine3])]; const Clear::Body body(o.shell, o.s); const float in = std::min(1.f, s.bt / std::max(1.f, s.bT)); const bool legs[2] = {g.parts[i].lead < 32, g.parts[i].rear < 32};
  auto mine = [&](vec3 q) { return vec3((o.x + float(o.face) * q.x - s.x) * float(s.face), o.y + q.y - s.y, q.z); }; auto his = [&](vec3 q) { return vec3((s.x + float(s.face) * q.x - o.x) * float(o.face), s.y + q.y - o.y, q.z); };
  const float w = in * (s.way == 0 ? 1 - smooth((f - 15.4f) / 2) : 1 - smooth((f - 5) / 2.6f)), side = s.way == 0 ? smooth(f / 3) : 0;
  if (w > 0) for (int h = 0; h < 2; h++) {
    if (h ? g.wear[i].right >= 28 : g.wear[i].left >= 28) continue; const quat D = o.s.delta(Spine3); const float z = h ? 1.f : -1.f, k = o.shared.scale; const vec3 wide = D * vec3(0, 0, z);
    vec3 a = o.s.at(Spine3) + D * ((vec3(.115f, 1.40f, .185f * z) - J.worldT) * k), b = o.s.at(Spine3) + D * (vec3(-J.worldT.x, -.02f, .50f * z) * k); for (int n = 0; n < 12; n++) { const float e = -body.depth(b) - .030f; if (e < .004f) break; b -= wide * std::min(e, .05f); }
    const vec3 want = mine(glm::mix(a, b, side)); const int q = h * kSide; const vec3 palm = glm::mix(s.s.at(HandL + q), s.s.fist(h), .6f); s.s.limb(s.rig.id[UpperarmL + q], s.rig.id[ForearmL + q], s.rig.id[HandL + q], s.s.at(HandL + q) + (want - palm) * w); keepArm(s, h); s.rep.gripped |= 1 << h; s.rep.grip[h] = glm::distance(glm::mix(s.s.at(HandL + q), s.s.fist(h), .6f), want);
  }
  if (const float u = in * smooth((f - 3.4f) / 1.6f) * (1 - smooth((f - carry_.leave + .4f) / 1.2f)); s.way == 1 && u > 0) for (int h = 0; h < 2; h++) if (legs[h]) {
    const int q = h * kSide; const vec3 toe = his(s.s.at(ToeL + q)), n = glm::normalize(glm::mix(o.s.at(Hips), o.s.at(Spine3), .5f) - toe); vec3 p = toe; for (int k = 0; k < 8; k++) { const float e = -body.depth(p) - .045f; if (std::fabs(e) < .004f) break; p += n * std::clamp(e, -.05f, .05f); }
    s.s.limb(s.rig.id[ThighL + q], s.rig.id[ShinL + q], s.rig.id[FootL + q], s.s.at(FootL + q) + limit(mine(p) - s.s.at(ToeL + q), .30f) * u);
  }
}
void Director::grips(const View& v) {
  auto& g = v.state();
  for (int i = 0; i < 2; i++) {
    Side &s = f_[i], &o = f_[1 - i]; auto& foe = g.bot[1 - i]; s.rep.gripped = 0; if (g.bot[i].action() != Throw || foe.action() != Thrown || g.result) continue;
    float f = v.at(1 - i), release = carry_.on ? carry_.leave - .5f : hoist(s.id) ? 15.f : 13.f, w = std::min(1.f, s.bt / std::max(1.f, s.bT)) * (1 - smooth((f - release + .5f) / 2.5f)); if (w <= 0) continue;
    if (s.way >= 0 && carry_.on) { hold(i, v, f); continue; }
    if (carry_.on && vault(s.id) && f > 8 && f < carry_.leave + 1 && !(g.parts[i].lead >= 32 && g.parts[i].rear >= 32)) {      // the soles stay on him while the legs change sides
      auto low = [&](int side) { return side ? 1u << FootR | 1u << ToeR : 1u << FootL | 1u << ToeL; }; const uint32_t feet = (g.parts[i].lead >= 32 ? 0 : low(0)) | (g.parts[i].rear >= 32 ? 0 : low(1)); const float y = o.y - s.y, up = std::min(y - Carry::meet(s.s, s.shell, feet, {s.x, float(s.face)}, o.s, o.shell, 1u << Hips | 1u << Spine1 | 1u << Spine2 | 1u << Spine3, {o.x, float(o.face)}, y), .30f) * smooth((f - 8) / 2) * (1 - smooth(f - carry_.leave));
      if (up > .004f) for (int h = 0; h < 2; h++) if (!(h ? g.parts[i].rear >= 32 : g.parts[i].lead >= 32)) { const int k = h * kSide; s.s.limb(s.rig.id[ThighL + k], s.rig.id[ShinL + k], s.rig.id[FootL + k], s.s.at(FootL + k) + vec3(0, up, 0)); }
    }
    // The clamp slides from the chest to the top of the shoulders as the load goes up (art/anim/clips.py, _grip).
    float u = smooth((f - 2) / 7); auto& J = pack_.ref[size_t(o.shared.ref[Spine3])];
    for (int h = 0; h < 2; h++) {
      if (h ? g.wear[i].right >= 28 : g.wear[i].left >= 28) continue; float z = h ? 1.f : -1.f; vec3 p = glm::mix(vec3(.115f, 1.40f, .185f * z), vec3(.03f, 1.525f, .200f * z), u), q = o.s.at(Spine3) + o.s.delta(Spine3) * ((p - J.worldT) * o.shared.scale), world(o.x + float(o.face) * q.x, o.y + q.y, q.z), want((world.x - s.x) * float(s.face), world.y - s.y, world.z);
      int k = h * kSide; vec3 now = s.s.fist(h); s.s.limb(s.rig.id[UpperarmL + k], s.rig.id[ForearmL + k], s.rig.id[HandL + k], s.s.at(HandL + k) + (want - now) * w); keepArm(s, h); s.rep.gripped |= 1 << h; s.rep.grip[h] = glm::distance(s.s.fist(h), want);
    }
  }
}
// Everybody looks at the other one's head. Blows, hits, throws and falls keep the head their clip gives them.
void Director::gaze(const View& v) {
  auto& g = v.state(); vec3 head[2]; for (int i = 0; i < 2; i++) { Side& s = f_[i]; head[i] = Gaze::skull(s.s); head[i].x = s.x + float(s.face) * head[i].x; head[i].y += s.y; }
  for (int i = 0; i < 2; i++) {
    Side& s = f_[i]; auto& b = g.bot[i]; const Act a = b.action(); if (s.face != s.gazeFace) s.gaze.flip(), s.gazeFace = s.face;
    const bool free = (a == Idle || a == Walk || a == Air || a == Duck || a == Block || (a == Thrown && b.frame >= 38) || (a == Tripped && b.frame >= 31)) && !s.tg.lying && v.match.delay <= 0 && s.vicLids <= 0;
    const bool awake = free || (a != KO && a != Win && a != Thrown && a != Tripped && v.match.delay <= 0);      // in a blow the head goes with it, the eyes stay on him
    vec3 to((head[1 - i].x - s.x) * float(s.face), head[1 - i].y - s.y, head[1 - i].z); s.gaze.apply(s.s, kNecks[s.id], to, free, awake, v.match.frozen() ? 0.f : ticks_, s.turn.on, false);
  }
}
std::string Director::clipName(int i, int c) const { return c < 0 || c >= Clips ? "-" : c == cSignature ? kSignatures[f_[i].id] : c >= cSigA ? sig::clip(f_[i].id, c - cSigA) : c == cThrowLift ? kThrowStyle[hoist(f_[i].id) ? 0 : vault(f_[i].id) ? 1 : 2] : kClipNames[c]; }
// The last word on the arms: out of the robot's own body. A hand that is on its way to a hit or that holds somebody stays.
void Director::arms(const View& v) {
  auto& g = v.state(); for (int i = 0; i < 2; i++) {
    Side& s = f_[i]; if (plain || s.shell.grids.empty()) continue; if (s.face != s.clearFace) { std::swap(s.clear[0], s.clear[1]); s.clear[0].flip(); s.clear[1].flip(); s.floor.flip(); std::swap(s.elbow[0], s.elbow[1]); for (auto& e : s.elbow) e.x = -e.x; s.clearFace = s.face; }
    const Act a = g.bot[i].action(); const bool on = a != KO && a != Win && !s.tg.lying && s.vicLids <= 0, throws = a == Throw || a == Thrown; auto& c = info(s, s.tg.a.clip); const bool mirrored = s.ref[s.tg.a.clip].mirror != s.tg.a.mirror;
    float keep[2] = {}; bool noArm[2] = {}; for (int h = 0; h < 2; h++) {
      const bool lost = (h ? g.wear[i].right : g.wear[i].left) >= 28, hits = c.effector >= kba::FistL && (c.effector == kba::BothFists || (c.effector <= kba::FistR && h == (((c.effector - 1) & 1) ^ int(mirrored)))); const float hold = (s.rep.gripped >> h & 1) || (hits && s.rep.contact) ? 1.f : hits ? smooth(s.fixHold * 1.5f) : throws ? .5f : 0.f;
      s.clear[h].apply(s.s, s.shell, h, on && !lost, hold, v.match.frozen() ? 0.f : ticks_, !s.live, throws ? .25f : 2 * Clear::kSpan); keep[h] = throws ? 0.f : hold; noArm[h] = lost;
    }
    const bool noLeg[2] = {g.parts[i].lead >= 32, g.parts[i].rear >= 32}; if (s.way == 1 && a == Throw) s.s.driven();      /* on her back, legs drawn up: the rods of the knees have to be where they belong before anything is lifted out of the floor */
    // Letting go of a throw the hand passes over the shoulder: the elbow goes round at the speed of an arm, the hand stays where it is.
    for (int h = 0; h < 2; h++) {
      const int o = h * kSide, U = s.rig.id[UpperarmL + o], H = s.rig.id[HandL + o]; const vec3 S = s.s.at(UpperarmL + o), a1 = s.s.at(HandL + o) - S; const float l = glm::length(a1); vec3 now(0); if (a == Throw && l > .15f) {
        const vec3 x = a1 / l; auto off = [&](vec3 d) { return d - x * glm::dot(d, x); }; now = off(s.s.at(ForearmL + o) - S); const vec3 was = off(s.elbow[h]);
        if (glm::length(was) > .04f && glm::length(now) > .04f) { const float q = std::atan2(glm::dot(glm::cross(was, now), x), glm::dot(was, now)), most = 1.1f * (v.match.frozen() ? 0.f : ticks_); if (std::fabs(q) > most) { const quat keep = s.s.R[size_t(H)]; s.s.turn(U, glm::angleAxis((q > 0 ? most : -most) - q, x)); s.s.place(H, keep); now = off(s.s.at(ForearmL + o) - S); } } }
      s.elbow[h] = now;
    }
    if (a != Win) s.floor.apply(s.s, s.shell, -s.y, noLeg, noArm, keep, a == KO && s.tg.a.clip == cKo, float(s.face) * s.x, v.match.frozen() ? 0.f : ticks_, a == KO || s.tg.lying || s.tg.roll > 0 || g.bot[i].y > 0); else s.floor.reset();
  }
}
void Director::yield(const View& v) {
  auto& g = v.state(); vec3 go[2][2] = {}; bool press[2] = {}; bool on = !v.match.over && !g.result && v.match.delay <= 0 && !crossing(g) && !f_[0].turn.on && !f_[1].turn.on; for (auto& b : g.bot) { Act a = b.action(); on = on && a != Throw && a != Thrown && a != KO && a != Win; }
  if (on && glm::distance(vec2(f_[0].x, f_[0].y), vec2(f_[1].x, f_[1].y)) < 1.8f) {
    auto lost = [&](int i, int h) { return (h ? g.wear[i].right : g.wear[i].left) >= 28; }; give::Solid S[2]; for (int i = 0; i < 2; i++) S[i] = give::solid(f_[i].s, f_[i].x, f_[i].y, float(f_[i].face), std::min(f_[i].rig.backDepth, f_[i].rig.frontDepth) * .85f);
    // Who gives way: a blow keeps its line, a guard and a stance yield. Two alike share it.
    float will[2]; for (int i = 0; i < 2; i++) will[i] = f_[i].fixHold > 0 ? 1 - f_[i].fixHold : 1;
    auto push = [&](int i, int h, vec3 by, float at) { by /= std::max(.45f, at); go[i][h] += by; S[i].arm[h].b += by; };
    for (int i = 0; i < 2; i++) { const Side &s = f_[i], &o = f_[1 - i]; if (o.stop > 0 && g.bot[i].action() == Block && glm::length(o.rep.effector) > .1f) {      // a blow that lies on the guard stays on it: the forearms neither fly off nor come back through it
      const float e = o.x + float(o.face) * o.rep.effector.x, w = 1 - smooth((v.at(1 - i) - o.struckT - 2.5f) / 4), gap = float(s.face) * (e - s.x) - std::max(s.s.at(HandL).x, s.s.at(HandR).x); if (o.rep.contact) f_[i].press = gap; else if (w > 0) { press[i] = true; for (int h = 0; h < 2; h++) if (!lost(i, h)) push(i, h, vec3(float(s.face) * std::clamp(gap - s.press, -.25f, .25f) * w, 0, 0), 1); }
    } }
    for (int it = 0; it < 10; it++) for (int i = 0; i < 2; i++) for (int h = 0; h < 2; h++) if (!lost(i, h)) {
      vec3 n; float u; const vec3 back(-float(f_[i].face), 0, 0);
      if (i == 0) for (int q = 0; q < 2; q++) if (!lost(1, q)) if (float d = give::depth(S[0].arm[h], S[1].arm[q], vec3(0, h == q ? .7f : -.7f, h ? .7f : -.7f), n); d > 0) { vec2 c = give::closest(S[0].arm[h], S[1].arm[q]); float a = will[0], b = will[1]; if (a + b < .05f) continue; push(0, h, n * (d * a / (a + b)), c.x); push(1, q, -n * (d * b / (a + b)), c.y); }
      if (f_[i].rep.contact) continue;                                      // the blow that lands stands on the engine's point
      for (auto* r : {&S[1 - i].trunk, &S[1 - i].head}) if (r == &S[1 - i].trunk || g.parts[1 - i].head < 32) if (float d = give::depth(S[i].arm[h], *r, back, n, &u); d > 0) push(i, h, n * d, u);
    }
  }
  for (int i = 0; i < 2; i++) { Side& s = f_[i]; const float k = s.rig.hipHeight / .92f; if (s.face != s.giveFace) std::swap(s.give[0], s.give[1]), s.give[0].x *= -1, s.give[1].x *= -1, s.giveFace = s.face; for (int h = 0; h < 2; h++) {      // a change of face swaps the names, not the picture
    vec3 want(go[i][h].x * float(s.face), go[i][h].y, go[i][h].z); if (float l = glm::length(want); l > .30f * k) want *= .30f * k / l; s.give[h] = s.live && any_ ? s.give[h] + limit((want - s.give[h]) * (1 - decay(ticks_, .8f)), .09f * k * (press[i] ? 2.4f : 1.f) * std::max(ticks_, .01f)) : want;
    if (glm::length(s.give[h]) < 5e-4f) continue; int o = h * kSide; s.s.limb(s.rig.id[UpperarmL + o], s.rig.id[ForearmL + o], s.rig.id[HandL + o], s.s.at(HandL + o) + s.give[h]); keepArm(s, h);
  } }
}
void Director::finish(int i) {
  Side& s = f_[i]; s.s.driven(); celebrated(i); s.out.mirrored = s.face < 0; s.out.world.resize(s.s.q.size()); float f = float(s.face);
  for (size_t j = 0; j < s.s.q.size(); j++) { mat3 m = glm::mat3_cast(s.s.R[j]); for (int c = 0; c < 3; c++) m[c].x *= f; s.out.world[j] = mat4(m); vec3 x = s.s.X[j] + s.turn.aside(s.rig, s.s, int(j)); s.out.world[j][3] = vec4(s.x + f * x.x, s.y + x.y, x.z, 1); }
  s.rep.x = s.x; s.rep.y = s.y;
}
void Director::frame(const View& now) {
  View v = now; v.alpha = std::min(v.alpha, .9999f);      // rounded up to a whole tick, a clip that changes its axes would do so one picture before the engine turns the robot
  if (!f_[0].ok || !f_[1].ok) return; auto& g = v.state();
  ticks_ = std::clamp(v.dt * 60, 0.f, 6.f); if (v.match.freezeKO < oldFreezeKO_) ticks_ += float(oldFreezeKO_ - v.match.freezeKO); oldFreezeKO_ = v.match.freezeKO; if (v.match.over) over_ += ticks_;
  float x[2], y[2], px[2] = {f_[0].x, f_[1].x}, y0[2] = {f_[0].y, f_[1].y}; const bool frozen = v.match.frozen(), landed[2] = {any_ && old_.bot[0].y > 0 && g.bot[0].y <= 0, any_ && old_.bot[1].y > 0 && g.bot[1].y <= 0}; load(v); roots(v, x, y); events(v);
  for (int i = 0; i < 2; i++) {
    Side& s = f_[i]; auto& b = g.bot[i]; int a = int(b.act); s.y0 = y0[i]; if (s.live && a == Idle && s.act != Idle && s.act != Walk && s.act != Block && s.act != Duck) s.idle = 0; else if (!frozen) s.idle += ticks_; if (!frozen) s.land += ticks_, s.hold += ticks_, s.up += ticks_; if (a != Idle) s.up = 100; if (b.y > 0) s.goX = b.vx * b.face; if (landed[i] && (s.act == Air || s.act == Dive || s.act == AirJab || (s.act == Hit && s.knocked))) s.land = .5f, s.landClip = s.act == Hit || (s.act == Air && s.knocked) ? s.flips || s.id == sig::Titan /* his clip ends over the fists, he falls on his back */ ? cLandHard : cTripped : s.act != Air && a == Idle && b.duration > 6 ? s.act == Dive && s.stage == 2 && !s.ref[cSigB].standIn ? cSigB : cLandHard : landing(s.goX, cLand, cLandF, cLandB), s.knocked = false, s.idle = a == Idle ? s.land - landEnd(s) : s.idle, s.pelvis.v.y -= s.landClip == cTripped ? .022f : 0;   // the stance begins where the landing ends
    if (s.live && a == Idle && (s.act == Tripped || s.act == Thrown)) s.up = v.alpha;      // the end of getting up
    // Steps cover the ground the engine moves the robot over, whatever its speed and size.
    if (a == Walk) { if (s.act != Walk) s.phase = -1; else if (!frozen) { bool f = b.vx * b.face > 0; bool nl = g.parts[i].lead >= 32, nr = g.parts[i].rear >= 32; s.phase += std::clamp(pace(s, nl && nr ? (f ? cNoLegsF : cNoLegsB) : nl ? (f ? cOneRF : cOneRB) : nr ? (f ? cOneLF : cOneLB) : f ? cWalkF : cWalkB, std::fabs(s.x - px[i])), .3f * ticks_, 1.8f * ticks_); } }
  }
  solve(0, v); solve(1, v); gaze(v); grips(v); yield(v); arms(v); finish(0); finish(1);
}
}  // namespace kb::anim
