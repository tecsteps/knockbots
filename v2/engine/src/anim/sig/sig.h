// The pictures of the ten signature moves: what the player decided, shown in the body.
// This file is the common interface and belongs to nobody alone; the moves are in one file per group:
//   volt_ronin_halo.h   titan_viper_echo.h   frost_anubis.h   brass_onyx.h
// Each robot has a struct with up to three functions (all optional, see `None`):
//   blow   the frames in which the metal is out, if they differ from the table of the rules
//   play   which clip at which moment. Runs while the signature or its added blow runs, after the usual choice,
//          so doing nothing keeps the plain clip of the move
//   shape  turns joints of the finished clip pose. Runs in EVERY fight picture for this robot, also outside the move
//          (coil, gauge, steam, ice under the feet): fade in and out by yourself, never start with a jump
// Contract facts (words, stages, kinds): v2/engine/rules/CONTRACT.md. Numbers of the rules: gen/rules.h, never copy them.
#pragma once
#include "anim/clips.h"
#include "anim/rig.h"
#include "fight/match.h"
#include <algorithm>
#include <functional>
namespace kb::anim::sig {
enum Robot { Volt, Ronin, Halo, Titan, Viper, Echo, Frost, Anubis, Brass, Onyx };
struct Blow { float startup = 0, active = 0, duration = 0, reach = 0; };
// All one robot may know. Everything is read from the confirmed state; nothing is guessed.
struct Cue {
  const FightState& g; const BotState &me, &foe;
  const kb::Sig &s, &t;       // s: stage, hold, charge, ice, melt of this robot; t: of the other one (his ice may lie under my feet)
  int side = 0, id = 0;
  bool on = false;            // the signature runs, or the blow it added
  bool added = false;         // Volt's finale (Upper) or Halo's encore (Dive)
  bool stands = false;        // the pose is held, or Ronin waits: the frame does not run
  float frame = 0;            // frame of the action as the picture shows it. Never use me.frame for a picture
  float held = 0;             // ticks the pose has been held so far, running smoothly; for Ronin's waiting: ticks waited
  int stage = 0; float from = 0;   // the present stage and the frame at which it began
  float gap = 0;              // metres to the other one, along my face; negative: he is behind me
  float ticks = 0;            // ticks since the last picture, 0 in the hit stop: for things that follow slowly
  bool still = false;         // only asked for the pose at the contact (Director looks where the metal will be): change nothing in `memory`
  float* memory = nullptr;    // 16 floats of this robot, kept over the whole round, zero at its start
};
// A clip at a moment: `at` puts the contact of the clip on the contact of the blow and stretches the way back.
struct Stage { const std::function<float(int clip, const Blow& b, float frame)>& at; Target& o; };
struct None {
  static constexpr const char* clips[3] = {"", "", ""};      // further clips in this robot's own set, played as cSigA, cSigB, cSigC. One that turns him round itself says so (`flip`)
  static void blow(const Cue&, Blow&) {}
  static void play(const Cue&, const Blow&, const Stage&) {}
  static void shape(const Cue&, const Rig&, PoseData&) {}
};
inline float ramp(float x, float a, float b) { return smooth(saturate((x - a) / std::max(1e-3f, b - a))); }
}  // namespace kb::anim::sig
#include "anim/sig/volt_ronin_halo.h"
#include "anim/sig/titan_viper_echo.h"
#include "anim/sig/frost_anubis.h"
#include "anim/sig/brass_onyx.h"
namespace kb::anim::sig {
template <class F> void each(int id, F&& f) { switch (id) { case Volt: f(VoltMove{}); break; case Ronin: f(RoninMove{}); break; case Halo: f(HaloMove{}); break; case Titan: f(TitanMove{}); break; case Viper: f(ViperMove{}); break; case Echo: f(EchoMove{}); break; case Frost: f(FrostMove{}); break; case Anubis: f(AnubisMove{}); break; case Brass: f(BrassMove{}); break; case Onyx: f(OnyxMove{}); break; } }
// The blow that is out now. The duration follows the state: the rules make a move longer (Volt's pose, a guarded slide, Echo's flight).
inline Blow blow(const Cue& q) {
  const int act = int(q.me.act), row = moveRow(act, q.id); const auto& m = rules::kMoves[row]; Blow b{float(m.startup), float(m.active), float(m.duration), row ? m.reach : 9.f};
  if (q.on) { if (q.me.duration > b.duration) b.duration = q.me.duration; each(q.id, [&](auto r) { r.blow(q, b); }); } return b;
}
inline void play(const Cue& q, const Blow& b, const Stage& o) { if (q.on) each(q.id, [&](auto r) { r.play(q, b, o); }); }
inline void shape(const Cue& q, const Rig& r, PoseData& p) { each(q.id, [&](auto m) { m.shape(q, r, p); }); if (int(q.foe.type) == Viper && int(q.foe.act) == Signature) ViperMove::over(q, r, p); }
inline const char* clip(int id, int k) { const char* n = ""; each(id, [&](auto m) { n = m.clips[k]; }); return n; }
}  // namespace kb::anim::sig
