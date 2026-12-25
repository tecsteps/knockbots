// Light show of an arena: one clock (the beat of the arena's own track) drives strobes, moving
// heads, lasers, picture wall, lifting trusses, loudspeaker cones and the crowd. It reads the
// fixtures from the nodes and channels of the arena's life block (names: art/arenas/overdrive/hall.py),
// reacts to the fight, and hands everything to the renderer as a LifeFrame and a ShowFrame.
//
// Flash limits (contract, section 17): every sudden light passes Gate. In soft mode, the default,
// Gate lets at most two swells into any second, show and hits together. test/flash.mjs measures it.
#pragma once
#include "life/life.h"
#include "modules.h"
#include <memory>
namespace kb {
struct BeamU { vec4 at, dir, color, look; };   // place + radius at the lens; direction + length; colour + spread (tan of the half angle); own numbers of the kind
struct ShowFrame {
  vec4 u[41];                                   // shaders/_led.wgsl says what is in it
  std::vector<BeamU> beams, lines, sheets, glows;
  struct Lamp { vec3 pos{0}, color{0}; } lamp[2];   // the arena's first two point lights: strobes, with hard shadows of the fighters
  float lampSize = .05f; vec3 sway{0};      // sway: how far the key light has wandered from its place
  vec3 rim{1}, fog{0}; float ghost = 0, shutter = .42f; bool capture = false; float calm = 0;   // calm: seconds since the last picture while soft lights limit flashes, 0 = no limit; ghost: how much of the kept flash picture still stands in the eye
};
class Show {
 public:
  enum Section { In, Groove, Build, Drop, Peak, Break, Build2, Strip, Last, Ko, After, Drop2, Peak2, Sections };
  void load(Life& life, const EnvPtr& env, uint32_t seed);   // inactive when the arena has no fixtures
  bool active() const { return on_; }
  void full(bool on) { full_ = on; }                         // off: without the strobe
  void dim(bool on) { dim_ = on; }                           // Soft: without the strobe, and a quarter darker
  void guests(bool green, bool warm) { green_ = green; warm_ = warm; }      // what the paint of the two robots is like: the show avoids their colours
  void clock(int section, float beat);                       // from the music; without it the show counts by itself
  void reset();
  const float* info() { info_[0] = on_; info_[1] = float(sec_); info_[2] = beat_; info_[3] = float(swells_); info_[4] = lit_; info_[5] = float(mobs_.size()); return info_; }
  // After effects: adds lights, replaces io.life, sets io.show.
  void update(const LifeFrame* base, const FightFrame& f, float dt, FrameInput& io);
 private:
  struct Head { vec3 at; int bar, slot, node, yoke; bool up; vec3 dir{0, -1, 0}; float level = 0; };
  struct Bar { vec3 at; float lo, hi, h; int node; };
  struct Panel { vec3 at, dir; vec2 size; int bar, channel; float level = 0; };
  struct Mob { vec3 at; float yaw, phase, amp, size, hands; int kind, style; uint32_t tint; Rows last[3]; bool fresh = true; };
  struct Burst { double t; float power; int pulses; bool big; };
  void cue(float b, float dt); void flashes(float b, float dt); void rig(float b, float dt, ShowFrame& s); void crowd(float b, float dt); void deck(float b); void wall(float b);
  float rnd() { rng_ ^= rng_ << 13; rng_ ^= rng_ >> 17; rng_ ^= rng_ << 5; return float(rng_ >> 8) / 16777216.f; }
  bool gate(double gap);
  int node(const char* n) const;
  float behind(vec3 p) const;

  float low() const { return dim_ && !full_ ? .75f : 1.f; }
  float info_[6]{}; int swells_ = 0; bool on_ = false, full_ = false, dim_ = false, green_ = false, warm_ = false, driven_ = false; uint32_t rng_ = 1; Life* life_ = nullptr; LifeFrame f_; ShowFrame s_;
  std::vector<Head> heads_; std::vector<Bar> bars_; std::vector<Panel> panels_; std::vector<Mob> mobs_; std::vector<std::pair<int, vec3>> cones_; std::vector<std::pair<vec3, vec3>> lasers_; std::vector<mat4> nodes_; std::vector<Rows> prev_;
  struct Kind { int body = -1, arm = -1; float height = 1, shoulder = 1, weight = 1; uint32_t tintFirst = 0, tintCount = 0; }; std::vector<Kind> kinds_;
  int sec_ = 0, was_ = -1; float beat_ = 0, total_ = 0, sinceClock_ = 9, sinceSection_ = 0; double now_ = 0;
  // what the current cue asks for, and what the lamps really do
  struct Cue { vec3 back{0}, top{0}, side{0}; float key = .72f, rim = 1, energy = .5f, hands = 0, bars = .5f, wave = 0, beams = 0, lasers = 0, sheets = 0, pulse = 1; int look = 0, led = 0, tube = 0; vec3 hue{1}, hue2{1}, beam{1}, ledA{1}, ledB{0}, wash{0}; float ledLevel = 1; } c_;
  vec3 back_{0}, top_{0}, side_{0}; float key_ = .8f, rim_ = 1, energy_ = .4f, hands_ = 0, beamsOn_ = 0, lasersOn_ = 0, sheetsOn_ = 0, ledOn_ = 0, kick_ = 0, lit_ = 0, front_ = 0, held_ = 0, aim_ = 0, pool_ = 0, wide_ = 1, still_ = 1; size_t sticks_ = 0; vec3 hue_{1}, hue2_{1}, ledA_{1}, ledB_{1}, beam_{1}, wash_{0}, eye_{0}; vec3 target_{0, 1, 0}, look_{0};
  std::vector<Burst> bursts_; double asked_[2] = {-9, -9}, caught_ = -9, hitAt_ = -9; float hitPower_ = 0; vec3 hitPos_{0};
};
std::unique_ptr<RenderHook> makeBeams(RenderHook* inner);   // haze: beams, lasers, sheets, lamp glows. Passes every call on to inner
}  // namespace kb
