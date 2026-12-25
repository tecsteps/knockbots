// Pictures of Aftershock, Sidewinder and Rebound. Interface: sig.h. The clips: v2/art/anim/sigs_b.py.
#pragma once
namespace kb::anim::sig {
// Titan. Up to the top of the wind-up all versions are one picture; then the fists go to his shoulders (near, no wave) or into the
// floor (the wave). Forward: one heavy step under the raised fists. On a guard the fists jump back up.
struct TitanMove : None {
  static constexpr const char* clips[3] = {"sig_aftershock_fists", "sig_aftershock_step", "sig_aftershock_bounce"};
  static constexpr float kDown = 13;        // the frame on which the fists start down
  // memory: 0 he steps in, 1 fists instead of the wave
  static void play(const Cue& q, const Blow& b, const Stage& o) {
    float* m = q.memory; const auto& r = rules::kMoves[16 + Titan]; const float ahead = q.me.vx * q.me.face;
    if (q.me.frame < 3) m[0] = m[1] = 0; if (q.me.frame < b.startup - 3 && ahead > .03f) m[0] = 1;
    if (!q.me.used && q.me.frame < b.startup + 1) { const float n = std::max(0.f, b.startup - q.me.frame), way = .84f * (1 - std::pow(.84f, n)) / .16f; m[1] = q.gap - way * (ahead - q.foe.vx * q.me.face) <= rules::kFistReach; }      // where they will stand when it lands
    if (m[0] > 0 && q.frame < kDown) o.o.a.clip = cSigB, o.o.a.t = q.frame;
    else if (m[1] > 0 && q.me.used == 2 && q.frame > b.startup) o.o.a.clip = cSigC, o.o.a.t = (q.frame - b.startup) * float(r.duration - r.startup) / (b.duration - b.startup);
    else if (m[1] > 0) o.o.a.clip = cSigA, o.o.a.t = o.at(cSigA, {b.startup, float(r.active), b.duration, 0}, q.frame);
  }
};
// A clip in which the robot turns round himself is drawn with the new face from frame `cut` on. Do the rules turn him earlier or
// later (Echo at the wall), the same picture gets the other names. m: the face at the choice.
inline void names(const Cue& q, float& m, bool after, const Rig& r, PoseData& p) { if (m == 0 || q.me.frame <= q.from) m = q.me.face; if (after != (q.me.face != m)) flipPose(r, p); }
// Viper. Hit, and then forward: flat under him and up behind him, looking at him all the time.
struct ViperMove : None {
  static constexpr const char* clips[3] = {"sig_sidewinder_through", "", ""};
  static constexpr float kTurn = 8;         // so many ticks before the end the rules have turned him
  static bool legs(const FightState& g, int i) { return g.parts[i].lead < 32 || g.parts[i].rear < 32; }
  static constexpr float kCut = 20, kEnd = 28;      // the clip: frame of the change of face, last frame
  static void play(const Cue& q, const Blow& b, const Stage& o) {
    if (q.stage != 2) return; const float turn = b.duration - kTurn, e = q.frame; o.o.a.clip = cSigA; o.o.blend = 3;
    o.o.a.t = q.me.frame < turn ? std::min(kCut - .01f, kCut * (e - q.from) / (turn - q.from)) : kCut + (e - turn) * (kEnd - kCut) / kTurn;
  }
  // Who has no legs to slide between lies in the way: past him, on the side of the camera.
  static void shape(const Cue& q, const Rig& r, PoseData& p) {
    if (!q.on || q.stage != 2) return; names(q, q.memory[0], q.me.frame >= q.me.duration - kTurn, r, p); if (legs(q.g, 1 - q.side)) return; const float e = q.frame - q.from, z = .52f * r.hipHeight * ramp(e, 0, 5) * (1 - ramp(e, 11, 18)); p.hips.z += z; for (auto& f : p.foot) f.ball.z += z;
  }
  // The other one, while she goes through: a startled little jump with the legs wide apart.
  static void over(const Cue& q, const Rig& r, PoseData& p) {
    if (q.t.stage != 2 || q.me.y > 0 || int(q.me.act) == KO || int(q.me.act) == Win || !q.me.duration /* free: he turns after her, and the steps of the turn have his feet */ || !legs(q.g, q.side)) return;
    const float e = float(rules::kThrough) - q.t.hold + saturate(q.frame - q.me.frame), k = r.hipHeight / .9f, L = std::min(14.f, e + float(q.me.duration) - q.frame) /* down again before he is free */, w = ramp(e, 0, std::min(5.f, L / 2)) * (1 - ramp(e, L * .68f, L)), u = saturate(e / std::max(1.f, L)), up = 4 * u * (1 - u) * L * L / 196; if (L < 4 || w <= 0) return;
    p.hips.y += .24f * k * up; for (int f = 0; f < 2; f++) { auto& B = p.foot[f].ball; B.y = std::max(B.y, r.ballHeight) + .30f * k * up; B.z = lerp(B.z, (f ? 1.f : -1.f) * .46f * k, w); B.x = lerp(B.x, p.hips.x * .5f + (f ? -.05f : .05f), .7f * w); }
  }
};
// Echo. The sole on his chest is a spring: back in one long backflip, off a guard in a hasty ball with a bad landing, or, forward, on over his head.
struct EchoMove : None {
  static constexpr const char* clips[3] = {"sig_rebound_back", "sig_rebound_short", "sig_rebound_over"};
  static constexpr float kCut = 26, kEnd = 34;      // the clip over his head: frame from which it is drawn with the new face, last frame
  static float turn(const Cue& q, float duration) { return (q.frame - q.from) * kEnd / std::max(1.f, duration - q.from); }
  static void shape(const Cue& q, const Rig& r, PoseData& p) { if (q.on && q.stage == 2) names(q, q.memory[0], turn(q, q.me.duration) >= kCut, r, p); }
  static void play(const Cue& q, const Blow& b, const Stage& o) {
    if (q.stage < 2) return; o.o.blend = 3;
    if (q.stage == 2) o.o.a.clip = cSigC, o.o.a.t = turn(q, b.duration); else { const bool guarded = q.me.used == 2; const float n = guarded ? 39 : 28; o.o.a.clip = guarded ? cSigB : cSigA; o.o.a.t = (q.frame - q.from) * n / std::max(n, b.duration - q.from); }
  }
};
}  // namespace kb::anim::sig
