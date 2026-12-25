// Effects of the ten signature moves of version 2: what the decision of the player adds to picture and light.
// fx.cpp calls picture() once per robot and picture, during the whole fight, and lends its tools (Kit). The effects are
// in sig.cpp, one function each, empty until somebody draws them; the usual effects of the moves stay in fx.cpp.
// Rules: only from the confirmed state, never guessed. The same tick gives the same picture (hash from tick and side, no clock of your own).
// Flash safety: new light rises over at least a quarter second (15 ticks of Cue::now) and stays local. Test: engine/test/flash.mjs.
#pragma once
#include "fx/draw.h"
#include "modules.h"
namespace kb::fx::sig {
struct Cue {
  const FightFrame& f; const FightState& g; const BotState &me, &foe; const kb::Sig &s, &t;      // s: this robot, t: the other one
  int side, id;               // roster index 0 volt .. 9 onyx
  bool on, added, stands;     // the signature or its added blow runs; the added blow (Volt's finale, Halo's encore); the pose is held
  float frame;                // frame of the action as it is drawn, never me.frame
  int now, passed;            // tick of the picture (60 a second of match time), ticks since the last picture: 0 = the same tick again
  float clock;                // effect clock in seconds, for Burst::birth
  float flash;                // 1 normal, near 0 in the soft setting: factor for everything that shines on its own
  float* memory;              // 16 floats of this robot, zero at the start of a round
};
struct Kit {
  virtual ~Kit() = default;
  virtual Burst& add(int kind, vec3 pos, float birth, int count) = 0;      // lives on by itself: particles, decals (draw.h, enum Kind)
  virtual Burst& put(int kind, vec3 pos) = 0;                              // only for this picture: what sticks to a body
  virtual void light(vec3 pos, float birth, vec3 color, float power, float radius, float seconds) = 0;      // a glow that fades out by itself
  virtual void lamp(vec3 pos, float radius, vec3 color) = 0;               // a light for this picture only
  virtual void bolt(vec3 a, vec3 z, float birth, vec3 color, float gain) = 0;
  virtual Burst& puff(vec3 pos, float birth, int count, vec3 color, float opacity, float size, float seconds, vec3 dir, float speed) = 0;
  virtual vec3 on(int side, const char* joint, vec3 rest, vec3* dir = nullptr) const = 0;      // a point of the model in its rest pose, carried along by a joint; dir is turned in place
  virtual void dust(vec3 pos, float birth, float strength, float radius, vec3 along) = 0;      // out of the floor, as every step and landing makes it
  virtual vec3 soil() const = 0;                                           // colour of the dust here
  virtual vec3 slab() const = 0;                                           // colour of broken floor
  virtual vec3 at(int side, const char* joint) const = 0;                  // "hand_R", "forearm_L", ...: contract names; (0, 1, 0) if missing
  virtual FighterLook& look(int side) = 0;                                 // eyes, heat, power of a robot for this picture
  virtual vec3 energy(int side) const = 0;                                 // colour of his own light
  virtual bool wet() const = 0;                                            // water on the floor
};
void picture(const Cue& c, Kit& k);
}  // namespace kb::fx::sig
