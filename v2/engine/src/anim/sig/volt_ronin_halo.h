// Pictures of Circuit Breaker, Crimson Arc and Ascension. Interface: sig.h. Added clips: art/anim/sigs_a.py.
#pragma once
namespace kb::anim::sig {
struct Bend {                                                      // small turns of a finished clip pose
  Solve s; PoseData& p; const Rig& r; float k;
  Bend(const Rig& rig, PoseData& pose) : p(pose), r(rig), k(rig.hipHeight / .9f) { s.begin(rig, pose); }
  ~Bend() { p.q = s.q; }
  void turn(int role, vec3 axis, float deg) { s.turn(r.id[role], glm::angleAxis(glm::radians(deg), axis)); }
  // Wrist to a point, elbow towards a direction; w: how far from where the clip has them.
  void arm(int side, vec3 wrist, vec3 elbow, float w) {
    if (w <= 0) return; const int o = side * kSide, a = r.id[UpperarmL + o], b = r.id[ForearmL + o], c = r.id[HandL + o]; const vec3 A = s.X[size_t(a)], was = s.X[size_t(b)] - A;
    const vec3 to = glm::mix(s.X[size_t(c)], wrist, w); s.limb(a, b, c, to, false); const vec3 n = glm::normalize(s.X[size_t(c)] - A); auto flat = [&](vec3 v) { return v - n * glm::dot(v, n); };
    const vec3 have = flat(s.X[size_t(b)] - A), want = glm::mix(flat(glm::normalize(was)), flat(glm::normalize(elbow)), w); if (glm::length(have) < 1e-3f || glm::length(want) < 1e-3f) return;
    const vec3 h = glm::normalize(have), g = glm::normalize(want); s.turn(a, glm::angleAxis(std::atan2(glm::dot(glm::cross(h, g), n), glm::dot(h, g)), n));
  }
  vec3 shoulder(int side) const { return s.at(UpperarmL + side * kSide); }
};
constexpr vec3 kUp{0, 1, 0}, kAcross{0, 0, 1};
inline void follow(float& x, float to, float ticks, float slow) { x += (to - x) * (1 - std::exp(-ticks / slow)); }

struct VoltMove : None {
  static constexpr const char* clips[3] = {"sig_finale", "sig_finale_R", ""};
  static bool gone(const Cue& q, int side) { return (side ? q.g.wear[q.side].right : q.g.wear[q.side].left) >= 28; }
  static void play(const Cue& q, const Blow& b, const Stage& o) {
    auto& a = o.o.a;
    if (q.added) a.clip = gone(q, 0) ? cSigB : cSigA, a.t = o.at(a.clip, b, q.frame), a.mirror = false, o.o.blend = 5;      // the finale; one-armed out of the right hip
    else if (gone(q, 1) && !gone(q, 0)) a.mirror = true;                                                                     // the right arm is on the floor: the same rush with the left one
  }
  // The coil: every clean jab winds him up one step. 1: the right glove waits at the ribs. 2: the shoulder goes back behind it.
  // 3: racked beside the head, elbow high, the left glove measures the distance. memory: 0 step shown, 1 its speed, 2 how much of it.
  static void shape(const Cue& q, const Rig& r, PoseData& p) {
    float* m = q.memory; const Act a = q.me.action(); const bool calm = q.me.y <= 0 && (a == Idle || a == Walk || a == Duck);
    if (!q.still) { const float h = std::min(q.ticks, 3.f); m[1] += ((q.s.charge - m[0]) * .055f - m[1] * .40f) * h; m[0] = std::clamp(m[0] + m[1] * h, 0.f, 3.1f); follow(m[2], calm ? 1.f : 0.f, q.ticks, calm ? 4.5f : 1.8f); }
    const float w = m[2] * (a == Duck ? .7f : 1.f), one = smooth(saturate(m[0])) * w, two = smooth(saturate(m[0] - 1)) * w, full = smooth(saturate(m[0] - 2)) * w;
    const float load = q.on && !q.added && q.s.hold > 0 ? ramp(q.frame, 3, 9) * (1 - ramp(q.frame, 22, 31)) : 0;
    if (one < .002f && load < .002f) return;
    const int R = gone(q, 1) ? 0 : 1, L = 1 - R; const float z = R ? 1.f : -1.f; Bend b(r, p);
    if (one > .002f) {
      p.hips.y -= (.008f * one + .012f * two + .025f * full) * b.k; p.hips.x -= (.010f * two + .020f * full) * b.k; b.s.begin(r, p);
      b.turn(Spine2, kUp, -z * (4 * one + 7 * two + 6 * full)); b.turn(Spine3, kUp, -z * (3 * one + 6 * two + 6 * full)); b.turn(Head, kUp, z * (6 * one + 11 * two + 10 * full)); b.turn(Head, kAcross, 4 * full);
      const vec3 S = b.shoulder(R); vec3 at = S + vec3(.00f, -.33f, z * .10f) * b.k, el(-1, -.25f, z * .35f);
      at = glm::mix(at, S + vec3(-.05f, -.13f, z * .20f) * b.k, two / std::max(.002f, w)); el = glm::mix(el, vec3(-1, .1f, z * .6f), two / std::max(.002f, w));
      at = glm::mix(at, S + vec3(.03f, .13f, z * .21f) * b.k, full / std::max(.002f, w)); el = glm::mix(el, vec3(-1, .45f, z * .5f), full / std::max(.002f, w));
      if (!gone(q, R)) b.arm(R, at, el, one);
      if (!gone(q, L)) b.arm(L, b.shoulder(L) + vec3(.46f, .00f, z * .06f) * b.k, vec3(0, -1, -z * .3f), .85f * full);
    }
    if (load > .002f && !gone(q, 0) && !gone(q, 1)) {                // this rush has a second half: you can see where it is
      if (!q.still) p.hips.y -= .022f * load * b.k, b.s.begin(r, p);
      b.arm(0, b.shoulder(0) + vec3(-.24f, -.40f, -.10f) * b.k, vec3(-1, .35f, -.4f), load);
    }
  }
};

struct RoninMove : None {
  static constexpr const char* clips[3] = {"sig_turned", "", ""};
  // After a blow was turned aside the rules count kRoninDelay ticks up to the cut; `turned` runs through them without a stop.
  static constexpr float kTurned = 14;                               // length of sig_turned; its last pose is the one of the plain clip that many ticks into the wait
  static float lead() { return float(rules::kRoninDelay - rules::kMoves[17].startup); }
  static void play(const Cue& q, const Blow& b, const Stage& o) {
    auto& a = o.o.a; const bool other = q.g.wear[q.side].right >= 28 && q.g.wear[q.side].left < 28; a.mirror = other;
    if (q.stage != 2 || q.me.used == 1) return; const float at = q.s.hold < 0 ? (q.stands ? q.held : lead() + q.from + q.s.hold /* the hit stop */) : lead() + (q.stands ? q.from + q.held : q.frame);
    if (at < kTurned) a.clip = cSigA, a.t = std::max(0.f, at), a.rate = q.stands && q.ticks <= 0 ? 0.f : 1.f, o.o.blend = 3, o.o.snap = at < 1 ? .3f : 0; else if (q.frame < b.startup) o.o.blend = 4;
  }
  static void shape(const Cue& q, const Rig& r, PoseData& p) {
    if (!q.on || q.stage == 2 || q.held <= 0) return;
    const float full = smooth(saturate(q.held / float(rules::kRoninHold))), breath = full * (1 - ramp(q.frame, 10.2f, 13)), drawn = smooth(saturate(q.held / float(rules::kRoninHold) * 1.35f - .35f)) * (1 - ramp(q.frame, 10.2f, 13)), cut = full * ramp(q.frame, 14, 19) * (1 - ramp(q.frame, 27, 40)); if (breath + cut < .002f) return;
    const float z = q.g.wear[q.side].right >= 28 && q.g.wear[q.side].left < 28 ? -1.f : 1.f, k = r.hipHeight / .9f;
    p.hips.y -= (.125f * breath + .045f * cut) * k; p.hips.x -= .060f * breath * k; Bend b(r, p);      // the longer he waits, the deeper and the further round behind the hip
    const float shiver = .7f * drawn * std::sin(q.held * 2.3f);                                                    // the strips begin to sing on their cords
    b.turn(Spine2, kUp, z * (-15 * breath + 7 * cut + shiver)); b.turn(Spine3, kUp, z * (-15 * breath + 8 * cut)); b.turn(Spine2, kAcross, -4 * breath - 5 * cut); b.turn(Spine3, kAcross, 3 * breath); b.turn(Neck, kAcross, -7 * breath); b.turn(Head, kUp, z * (27 * breath - 12 * cut)); b.turn(Head, kAcross, -9 * drawn);      // brim down until only the slit is left
    { const quat H = b.s.delta(Hips); auto lift = [&](const char* n, vec3 ax, float deg) { if (const int i = r.find(n); i >= 0) b.s.turn(i, glm::angleAxis(glm::radians(deg), H * ax)); };      // skirt and scarf rise as if the air were drawn to the blade
      const float s = drawn * (1 + .12f * std::sin(q.held * 1.1f)); lift("x_tasset_F", kAcross, 13 * s); lift("x_tasset_B", kAcross, -24 * s); lift("x_tasset_L", vec3(1, 0, 0), 20 * s); lift("x_tasset_R", vec3(1, 0, 0), -20 * s);
      lift("x_scarf_01", kAcross, -26 * s); lift("x_scarf_03", kAcross, -16 * s); lift("x_scarf_05", kAcross, -14 * s * std::sin(q.held * .8f)); }
    if (const int e = r.find("x_fang_blade_R"); e >= 0) {            // a hand's width of steel out of the sheath
      const vec3 F = glm::normalize(r.restT[size_t(r.id[HandR])] - r.restT[size_t(r.id[ForearmR])]), back = -glm::normalize(vec3(1, 0, 0) - F * F.x), ax = glm::normalize(glm::cross(-F, back)); const quat R = r.restR[size_t(e)];
      b.s.q[size_t(e)] = glm::normalize(b.s.q[size_t(e)] * (glm::conjugate(R) * glm::angleAxis(glm::radians(20 * breath + 26 * drawn), ax) * R));
    }
  }
};

struct HaloMove : None {
  static constexpr const char* clips[3] = {"sig_encore", "sig_encore_land", ""};
  static void play(const Cue& q, const Blow& b, const Stage& o) { if (q.added) o.o.a.clip = cSigA, o.o.a.t = o.at(cSigA, b, q.frame), o.o.a.mirror = q.g.parts[q.side].rear >= 32, o.o.blend = 3.5f; else if (q.g.wear[q.side].right >= 28 && q.g.wear[q.side].left < 28) o.o.a.mirror = true; }
  // Steering: she lies back into the glide and puts the feet forward, or leans over him with trailing legs. memory 0: -1 back … 1 forward.
  static void shape(const Cue& q, const Rig& r, PoseData& p) {
    float* m = q.memory; const bool fly = q.on && !q.added && q.me.used == 1 && q.me.y > 0;
    if (!q.still) follow(m[0], fly ? std::clamp((q.me.vx * q.me.face - .029f) / .070f, -1.f, 1.f) : 0.f, q.ticks, fly ? 3.f : 2.5f);
    const float s = m[0], back = std::max(0.f, -s), on = std::max(0.f, s); if (back + on < .004f) return; const float k = r.hipHeight / .9f, tilt = 17 * back - 19 * on, air = saturate(q.me.y / .25f);
    const quat T = glm::angleAxis(glm::radians(tilt * air), kAcross); for (int f = 0; f < 2; f++) { auto& F = p.foot[f]; F.ball = p.hips + T * (F.ball - p.hips) + vec3(.07f * back - .14f * on, on * (f ? .27f : .17f) /* knees up: his legs pass below */, 0) * k * air; F.rot = T * F.rot; }
    Bend b(r, p); b.turn(Hips, kAcross, tilt * air); b.turn(Spine2, kAcross, 6 * back - 8 * on); b.turn(Head, kAcross, -16 * back + 16 * on);
    for (int h = 0; h < 2; h++) b.turn(UpperarmL + h * kSide, kAcross, 30 * back - 34 * on), b.turn(UpperarmL + h * kSide, vec3(1, 0, 0), (h ? -1.f : 1.f) * 12 * back);
  }
};
}  // namespace kb::anim::sig
