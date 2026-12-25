// Pictures of Cold Snap and Gravity Well, and of whoever walks on Frost's ice. Interface: sig.h.
#pragma once
namespace kb::anim::sig {
inline bool backwards(const Cue& q) { const int back = q.me.face > 0 ? KeyLeft : KeyRight; return q.me.last & back & ~q.s.lock; }      // the same question as in decide() of the rules
struct FrostMove : None {
  static constexpr const char* clips[3] = {"sig_cold_near", "", ""};
  // Near: he kneels and sets both palms on the floor in front of him. Shown from the moment he holds back, settled by the rules at frame 14 when the ice comes.
  // memory[0]: how much of it. memory[1]: once the ice has come 1 near, 2 far.
  static void play(const Cue& q, const Blow& b, const Stage& o) {
    float &w = q.memory[0], &set = q.memory[1]; if (q.me.frame < 1) w = set = 0;
    if (q.me.frame >= 14 && !set) { const auto at = [&](float m) { return std::fabs(q.s.ice - std::clamp(q.me.x + q.me.face * m, -4.3f, 4.3f)); }; const float n = at(1.7f), f = at(3.6f); set = std::fabs(n - f) < .05f ? (w > .5f ? 1.f : 2.f) : n < f ? 1.f : 2.f; }      // at the wall both can lie on the same spot
    const bool near = set ? set < 1.5f : backwards(q);
    if (!q.still) w = std::clamp(w + (near ? 1.f : -1.f) * q.ticks / 5, 0.f, 1.f);
    if (w > 0) o.o.b = {cSigA, o.at(cSigA, b, q.frame), o.o.a.rate}, o.o.wb = smooth(w);
  }
};
struct AnubisMove : None {
  static constexpr const char* clips[3] = {"sig_gravity_push", "sig_gravity_hold", ""};
  // The palm turned over (push); while the button is down the arm and the pillar lean back against the weight (cSigB, one frame a tick). memory[0]: how much push.
  // Pushing and holding: the coil winds up further (shape).
  static void play(const Cue& q, const Blow& b, const Stage& o) {
    const auto& g = q.g.wear[q.side]; if (g.right >= 28 && g.left < 28) o.o.a.mirror = true;      // the other palm opens in its place
    float& w = q.memory[0]; if (q.me.frame < 1) w = 0; if (!q.still) w = std::clamp(w + (q.stage == 2 ? 1.f : -1.f) * q.ticks / 4, 0.f, 1.f);
    if (w > 0) o.o.b = {cSigA, o.at(cSigA, b, q.frame), o.o.a.rate, o.o.a.mirror}, o.o.wb = smooth(w);
    if (q.stands) o.o.a.clip = cSigB, o.o.a.t = std::min(q.held, float(rules::kAnubisHold)), o.o.a.rate = 0, o.o.blend = 9;
  }
  static void shape(const Cue& q, const Rig& r, PoseData& p) {
    const float w = q.on ? smooth(q.memory[0]) * ramp(q.held, 0, 22) * (1 - ramp(q.frame, 11, 14)) : 0; if (w <= 0) return; Solve z; z.begin(r, p); const float side = q.g.wear[q.side].right >= 28 && q.g.wear[q.side].left < 28 ? -1.f : 1.f;
    for (int b : {Spine1, Spine2, Spine3}) z.turn(r.id[b], exp(vec3(0, -.075f * side, .035f) * w)); z.turn(r.id[Neck], exp(vec3(0, .16f * side, -.08f) * w)); p.q = z.q; p.hips += vec3(-.05f, -.04f, 0) * w;
  }
};}  // namespace kb::anim::sig
