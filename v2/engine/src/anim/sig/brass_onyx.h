// Pictures of Boiler Punch and Rift Claw. Interface: sig.h. Clips: art/robots/onyx/strikes.py, art/anim/sigs.py.
#pragma once
namespace kb::anim::sig {
struct BrassMove : None {
  // q.s.charge: gauge 0 to 5 outside the blow; q.s.hold: the pressure in this blow while q.on. The dials themselves turn in app/own.h.
  // memory: 0 gauge as the body shows it, 1 how much of the posture, 2 beat of the heaving, 3 way walked in this blow, 4 his place in the last picture, 5 pressure in this blow, 6 1 = running.
  static void play(const Cue& q, const Blow&, const Stage& o) { const auto& w = q.g.wear[q.side]; o.o.a.mirror = w.right >= 28 && w.left < 28; }
  static void shape(const Cue& q, const Rig& r, PoseData& p) {
    float *m = q.memory; const auto& wear = q.g.wear[q.side]; const Act a = q.me.action(); const bool up = q.me.y <= 0 && q.me.hp > 0 && (a == Idle || a == Walk || a == Block || q.on);
    if (!q.still) {
      const float want = std::clamp(q.s.charge / 5, 0.f, 1.f), way = q.ticks / 9; if (m[6] < 1) m[6] = m[1] = 1, m[0] = want;
      m[0] += std::clamp(want - m[0], -way, way); m[5] = q.on ? std::clamp(q.s.hold / 5, 0.f, 1.f) : 0; m[1] = std::clamp(m[1] + (up ? 1.f : -1.f) * q.ticks / 7, 0.f, 1.f); m[2] = std::fmod(m[2] + q.ticks * (.13f + .16f * m[0]), 2 * kPi);
      if (!q.on || q.frame < 1) m[3] = 0; else m[3] += std::clamp((q.me.x - m[4]) * q.me.face, 0.f, .1f); m[4] = q.me.x;
    }
    const float f = q.frame, rest = m[0] * smooth(m[1]), wind = q.on ? m[5] * ramp(f, 2, 11) * (1 - ramp(f, 12, 18.6f)) : 0, out = q.on ? m[5] * ramp(f, 18, 22) * (1 - ramp(f, 29, 42)) : 0, side = wear.right >= 28 && wear.left < 28 ? -1.f : 1.f;
    if (q.on) {        // the rules let him walk while he winds up: right boot after the left one, before the big stride
      const float s = ramp(m[3], .05f, .14f) * std::sin(kPi * saturate((f - 9.4f) / 4.9f)); const int foot = side > 0 ? 1 : 0; p.foot[foot].ball.y += .15f * s; p.foot[foot].rot = glm::normalize(exp(vec3(0, 0, -.30f * s)) * p.foot[foot].rot); p.hips.y += .012f * s;
    }
    if (rest + wind + out <= .001f) return;
    // Under pressure he swells: chest out, head up, shoulders high, arms off the body, and the whole boiler heaves. The blow is wound up from further back and carries him further through.
    const float heave = std::sin(m[2]) * rest; Solve z; z.begin(r, p); const auto turn = [&](int role, vec3 v) { z.turn(r.id[role], exp(v)); };
    const float lean = rest * .060f + .018f * heave + wind * .070f - out * .060f, yaw = side * (-.10f * wind + .095f * out);
    for (int b : {Spine1, Spine2, Spine3}) turn(b, vec3(0, yaw, lean)); turn(Neck, vec3(0, -2.2f * yaw, -1.7f * lean));
    for (int h = 0; h < 2; h++) { const int o = h * kSide; const float s = h ? -1.f : 1.f, k = rest + .3f * heave + .5f * wind; turn(ClavicleL + o, vec3(s * .10f * k, 0, 0)); turn(UpperarmL + o, vec3(s * .24f * k, 0, 0)); turn(ForearmL + o, vec3(-s * .16f * k, 0, 0)); }
    p.q = z.q; p.hips += vec3(-.06f * wind + .06f * out, .010f * rest + .010f * heave - .075f * wind - .045f * out, 0);
  }
};
struct OnyxMove : None {
  static constexpr const char* clips[3] = {"sig_rift_second", "", ""};
  // First claw up (the clip of the move, it waits with the claw in the air). The second one goes where the other one is: he hangs in the air above, then the free claw rips
  // up after him as well, in the direction in which the rules throw him; he stands behind his guard, then it comes down on him (cSigA). Contact on the frame the rules give (hold).
  // memory[0]: 1 = up.
  static void blow(const Cue& q, Blow& b) { if (q.stage == 2) b = {q.s.hold, float(rules::kSecondActive), q.me.duration, rules::kSecondReach}; }
  static void play(const Cue& q, const Blow& b, const Stage& o) {
    const auto& w = q.g.wear[q.side]; const bool noL = w.left >= 28, noR = w.right >= 28;
    if (q.stage != 2) { const auto& m = rules::kMoves[25]; o.o.a.mirror = noR && !noL; o.o.a.t = o.at(cSignature, {float(m.startup), float(m.active), float(m.duration), 0}, q.frame); return; }      // the arm it still has
    if (!q.still && q.frame < q.from + 1.01f) q.memory[0] = q.foe.y > .05f ? 1.f : 0.f;
    if (q.memory[0] > .5f) {      // the first claw rips through, then the other shoulder dips under him and drives up
      const float su = float(rules::kMoves[25].startup), into = su - 4.5f, dip = q.from + 3.5f; if (q.frame < dip && b.startup > dip + 3) { const auto& m = rules::kMoves[25]; o.o.a.mirror = noR && !noL; o.o.a.t = o.at(cSignature, {float(m.startup), float(m.active), float(m.duration), 0}, q.frame); return; } o.o.a.mirror = !noL; o.o.a.t = q.frame < b.startup ? into + (su - into) * saturate((q.frame - dip) / std::max(1.f, b.startup - dip)) : o.at(cSignature, {b.startup - q.from, b.active, b.duration - q.from, 0}, q.frame - q.from); o.o.blend = 5; return;
    }
    o.o.a.clip = cSigA; o.o.a.mirror = noL && !noR; o.o.a.t = o.at(cSigA, {b.startup - q.from, b.active, b.duration - q.from, 0}, q.frame - q.from); o.o.blend = 5;
  }
};
}  // namespace kb::anim::sig
