// The match clock around the rules (rules/fight2.cpp), ported from v1 game.js tick(). It decides
// when a tick runs, keeps the post-KO slow motion, and turns state changes
// into events. It never writes to the combat state.
#pragma once
#include "core/math.h"
#include "fight/state.h"
#include <functional>
#include <vector>
namespace kb {
// Real-time speed of the fight. The user chose half speed: 30 engine ticks per second, drawn
// interpolated at the display rate. The rules and all frame data know nothing of it.
inline constexpr float kGameSpeed = .5f;
struct FightEvent {
  enum Type { Hit, Blocked, Clash, Slam, Land, Jump, Start, PartLost, Ko, Winner } type;
  int side = 0;            // who it happens to: victim, faller, or the one who acts
  int act = 0;             // attack kind for Hit/Blocked, action for Start
  vec3 pos{0};             // contact point in the world, z = 0 plane
  float strength = 1;      // 0.4 jab .. 1 heavy, 1.4 slam, 1.8 KO
  int feedback = 0;        // see FightState::feedback
  int part = -1;           // PartLost: 0 left arm, 1 right arm, 2 shin armour (both), 3 head, 4 lead leg = leg_L, 5 rear leg = leg_R
  int tick = 0;            // presentation tick it fired on
};
class Match {
 public:
  using Step = std::function<bool(int input, FightState& out)>;   // false: no confirmed frame yet (online)
  Step step;
  FightState now{}, prev{};                 // confirmed state after and before the last tick
  std::vector<FightEvent> events;           // since the last clearEvents()
  float time = 0;                           // presentation seconds at 60 Hz
  int delay = 0;                            // > 0: intro countdown (112..1), <= 0: ticks since "fight"
  int age = 100, slamAge = 100; float slamX = 0;   // ticks since last contact / slam
  int freezeKO = 0; float endBeat = 0; int finishStyle = 0;
  bool running = false, over = false;
  void begin(const FightState& s, bool intro = true);
  void tick(int input);
  // Render-time fraction between ticks; 0 while hit stop holds the pose.
  float alpha(float acc) const;
  // Frame of the action as the picture shows it, `a` = alpha(): use this and never bot[side].frame + alpha.
  float frame(int side, float a) const;
  bool stands(int side) const { return stand_[side].on; }      // a held pose, or Ronin waiting: the frame does not run
  bool frozen() const { return freezeKO > 0 || (now.freeze > 0 && !now.result); }
  float slowmo() const;                     // 1, or .42.. after a KO
 private:
  struct Stand { bool on = false, leaves = false; float at = 0; } stand_[2];
  void stand();
};
}  // namespace kb
