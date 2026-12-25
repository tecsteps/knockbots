// Ambient life of an arena: rigid parts on axes and paths, traffic, sign scripts, windows.
// Data comes from the arena file (life/format.h); nothing here knows a particular arena.
// It runs on its own clock in real time: independent of the fight's half speed, stopped in
// a pause, and the same for the same seed. Fixed steps inside, so any frame rate gives the
// same picture at the same second.
#pragma once
#include "asset/assets.h"
#include "life/format.h"
#include "life/litter.h"
#include <string>
#include <vector>
namespace kb {
struct LifeThing { Rows now, prev; vec3 pos; float lights[4]; uint32_t kind, tint; };   // one car or person; lights: 1, head, tail and brake, 1
struct LifeFrame {
  float sun = 1, moving = -1; vec4 fogSun{0}, floorMap{0}; const std::vector<LeafDraw>* leaves = nullptr; uint32_t motes = 0;
  std::vector<Rows> nodes, prevNodes;
  std::vector<float> gains;                   // emissive channels
  std::vector<LifeThing> things;
  std::vector<uint64_t> kindModule; std::vector<float> kindRadius; uint64_t kindMask = 0;   // modules of the arena model that are only drawn as instances
  float time = 0, prevTime = 0;               // seconds, wrapped after an hour (all shader periods divide it well enough to hide it)
  float windowPeriod = 90, windowLit = 1, skySpeed = 0, rain = 0; vec3 wind{0}; vec4 street{0, 0, 0, -1e9f};
  struct Loss { vec3 color; float gain; vec3 dir; float cosine; int slot[4]; int point; vec3 full; } loss[8]; int losses = 0;   // color: what the baked share of this sign lacks right now
  float shareScale = 0, pointGain[8]; vec3 pointPos[8]; bool pointRides[8]{}; float heat = 0, rim = 1;
  const std::vector<fmt::LifeVent>* vents = nullptr;
};
struct LifeEventOut { int name; int phase; vec3 pos; };   // phase: 0 passes or begins, 1 stutters, 2 goes out, 3 strikes, 4 burns again

class Life {
 public:
  void load(const EnvPtr& e, uint32_t seed, bool calm);    // no life block: everything stays still
  void calm(bool on) { calm_ = on; }
  int without = 0;                            // measuring only: 2 no weather, 4 no traffic and people
  const LifeFrame* still();                   // everything in its baked place at full light, nothing driving, no rain
  void seek(double t);                        // restart and run to t (tests)
  void advance(double dt);
  const LifeFrame* frame();                   // null without life. Call once per drawn frame: it also moves "previous" on
  std::vector<LifeEventOut> events;           // since the last clear by the owner
  const char* eventName(int i) const { return events_[size_t(i)].name; }
  double time() const { return t_; }
  bool active() const { return on_; }
  float gain(int i, bool failing) const { return size_t(i) >= chan_.size() ? -1 : failing && chans_[size_t(i)].script != fmt::ScriptNeon && chans_[size_t(i)].script != fmt::ScriptTube ? -1 : chan_[size_t(i)].gain; }
  int channel(const std::string& name) const; // -1 when missing
  void force(int channel, double darkFor);    // tests and staging: fail now
  void react(uint32_t on, float strength, vec3 at);      // LifeOn: something happened in the fight
  void look(const mat4& viewProj, vec3 eye) { eye_ = eye; vp_ = viewProj; }      // the camera of the last picture, for LifeReact 7
  void forget() { watch_.clear(); }           // a new round: nobody waits any more
  void bodies(const vec4* a, int n, const vec4* b, int m, float dt) { if (!on_) return; balls_.assign(a, a + n); balls_.insert(balls_.end(), b, b + m); litter_.bodies(a, n, b, m, dt); }   // spheres of both fighters: they walk through the leaves
  void stage(LifeFrame& f, const vec3* light, int n);   // light show: the groups give this much light; the baked light holds none of it
 private:
  struct Watch { fmt::LifeReact r; double t; vec2 at{9}; float calm = 0; }; std::vector<Watch> watch_; std::vector<vec4> balls_; mat4 vp_{0}; vec3 eye_{0}; void stepWatch(float h); float posed(size_t i, float a, double t) const;
  std::vector<fmt::LifeTrack> tracks_; std::vector<fmt::LifeKey> keys_; std::vector<int> trackOf_, trackOfChan_; fmt::LifeExt2 x2_{}; double works_ = 0; float pace_ = 1; double holdTo_ = -1e9;      // clock of the timetable: it can be held
  fmt::LifeKey at(const fmt::LifeTrack& k, double t) const; void stepTracks(float h);
  friend class Show;
  struct Chan { int state = 0; float left = 0, gain = 1, target = 1, stutter = 0, outage = 0; int beats = 0; bool counted = false; };
  struct Travel { float s = -1, wait = 0; bool fired = false; };
  struct Thing { float s, v, vmax, a = 0, off, brake = 0, phase; uint32_t kind, tint; Rows last; bool fresh = true; int waiting = -1; };
  struct Lane { std::vector<Thing> q; float next = 0, len = 1; vec3 dir{0}, side{0}; };
  void restart(); void step(float h); void stepLanes(float h); void stepChannels(float h); void light();
  bool token(); float rnd(); float rnd(float a, float b) { return a + (b - a) * rnd(); }
  vec3 along(const fmt::LifePath& p, float s, vec3* dir = nullptr) const; int lampOf(const fmt::LifeSignal& s, uint32_t side) const;   // 0 red, 1 amber, 2 green
  void fire(int name, int phase, vec3 p) { if (name >= 0) events.push_back({name, phase, p}); }

  struct Kick { float amount = 0, tau = 1; double t = -1e9; float from = 0; }; std::vector<Kick> kick_, dip_, hop_, pose_; struct Later { double t; fmt::LifeReact r; vec3 at; }; std::vector<Later> later_; std::vector<fmt::LifeReact> reacts_; fmt::LifeExt x_{}; bool hasExt_ = false; Litter litter_; double gustAt_ = -1e9; float gustK_ = 0, gustLen_ = 1; void doReact(const Later& l); float gustNow(double t) const;
  EnvPtr env_; bool on_ = false, calm_ = false; uint32_t seed_ = 1, rng_ = 1; double t_ = 0, acc_ = 0; fmt::LifeHeader h_{};
  std::vector<fmt::LifeNode> nodes_; std::vector<fmt::LifePath> paths_; std::vector<fmt::LifePoint> points_; std::vector<fmt::LifeChannel> chans_; std::vector<fmt::LifeGroup> groups_; std::vector<fmt::LifeSignal> signals_;
  std::vector<fmt::LifeStop> stops_; std::vector<fmt::LifeLane> laneDef_; std::vector<fmt::LifeKind> kinds_; std::vector<uint32_t> refs_, tints_; std::vector<fmt::LifeVent> vents_; std::vector<fmt::LifeEvent> events_;
  std::vector<float> shBase_, shShare_, pathLen_; std::vector<uint16_t> shOut_; float lit_[8]{};
  std::vector<Chan> chan_; std::vector<Travel> travel_; std::vector<Lane> lanes_; std::vector<int> lamp_; double rises_[3]{}; int bigOut_ = 0; LifeFrame f_, still_; bool first_ = true;
};
}  // namespace kb
