// Turns fight.wasm's state into poses. Reads the state and the match clock, never
// writes them, and knows nothing about the GPU: test/ runs it natively.
#pragma once
#include "anim/rig.h"
#include "anim/turn.h"
#include "anim/gaze.h"
#include "anim/arms.h"
#include "anim/floor.h"
#include "anim/carry.h"
#include "anim/bearing.h"
#include "anim/victory.h"
#include "fight/match.h"
#include <span>
namespace kb::anim {
enum ClipId { cIdle, cWalkF, cWalkB, cDuckIn, cDuck, cBlock, cBlockIn, cBlockLow, cBlockHit, cBlockLowHit, cBlockPerfect,
  cJabL, cJabR, cHookL, cHookR, cOverL, cOverR, cBootR, cBootL, cRoundhouse, cSweep, cUpper, cUpperL, cHeadbutt, cBackfistR, cBackfistL, cLowL, cLowR,
  cJump, cJumpF, cJumpB, cLand, cLandF, cLandB, cLandHard, cDiveR, cDiveL, cAirjabL, cAirjabR, cHitHigh, cHitMid, cHitLow, cHitHeavy, cHitLaunch, cGuardBreak,
  cTripped, cThrow, cThrown, cThrowLift, cSignature, cKo, cKoFloor, cWinA, cWinB, cIntro, cSelect, cHurt, cLimp,
  cOneL, cOneLF, cOneLB, cOneR, cOneRF, cOneRB, cNoLegs, cNoLegsF, cNoLegsB, cVictory, cVictoryHold, cSigA, cSigB, cSigC /* further clips of the own signature: `clips` in sig/ */, Clips };
struct View {                          // the fields of FightFrame
  const Match& match; float alpha, dt, time; std::span<const FightEvent> events; const FightState* predicted = nullptr;
  const FightState& state() const { return predicted ? *predicted : match.now; }
  float at(int i) const { return predicted ? predicted->bot[i].frame + alpha : match.frame(i, alpha); }      // frame of the action as it is drawn
  bool stands(int i) const { return !predicted && match.stands(i); }
};
struct Play { int clip = -1; float t = 0, rate = 1; bool mirror = false; };   // t in clip frames, rate in clip frames per tick
struct Target {
  Play a, b; float wb = 0;             // b over a
  Play legs;                           // replaces hips and legs (lost legs)
  Play add; float wadd = 0;
  Play fall; vec3 wfall{0};             // the landing, over a walk, a guard, the first ticks of a strike: how much of it in hips and trunk, neck, arms
  float blend = 6, snap = 0;           // ticks to reach the target; part of the way covered at once
  bool stance = false, ground = true, lying = false;   // feet may step into place; feet work against the floor; body on the floor
  float roll = 0;                      // how much the lowest point of the shell is held on the floor
  float rest = 0, rock = -1;           // how much the back is held on it while he lies; ticks since he began to rock up onto his feet, or -1
  float breath = 0;                    // idle motion on top of a held pose
};
}  // namespace kb::anim
#include "anim/sig/sig.h"
namespace kb::anim {
struct FootState { vec3 at{0}, err{0}; float t = 0, T = 1, lift = 0; bool lock = false, step = false; };
struct Spring { vec3 x{0}, v{0}; };
struct Result { std::vector<mat4> world; bool mirrored = false; };
// What the last frame did, for tests and debugging.
struct Report { int clip = -1, over = -1; float t = 0; bool contact = false, clash = false; vec3 effector{0}, wanted{0}; bool lock[2]{}; vec3 ball[2]{}; float drag[2]{}; int root = 0; float x = 0, y = 0, lift = 0; int gripped = 0; float grip[2]{}; vec3 fix{0}, from{0}; float shift = 0; };

class Director {
 public:
  bool shared(const uint8_t* p, size_t n) { return pack_.load(p, n); }
  const ClipPack& pack() const { return pack_; }
  // own: this robot's clip pack or null. back, front: torso thickness, 0 = unknown.
  bool fighter(int side, int id, std::vector<Bone> skeleton, const uint8_t* own, size_t n, float back = 0, float front = 0);
  // This robot's victory moves; until they are here it has win_a and win_b. pick: chance and memory of the player, null: drawn from the match.
  bool victories(int side, const uint8_t* p, size_t n, victory::Cast cast);
  std::function<int(int side, const std::vector<victory::Move>&, const std::vector<float>& weights, bool shared, uint32_t seed)> pick; std::vector<victory::Cue> cues;
  struct Stage { const victory::Move* move = nullptr; float frame = 0, x = 0, face = 1, low = 0; int side = -1; }; Stage stage() const;   // for the camera
  void reset();                        // the next frame starts without history
  void frame(const View& v);           // solves both fighters
  const Result& result(int side) const { return f_[side].out; }
  const Clear& clearing(int i, int h) const { return f_[i].clear[h]; }      // for the tests
  std::string clipName(int side, int role) const;
  void shell(int side, Shell s) { f_[side].shell = std::move(s); }   // the body the arms stay out of; none: they go where the clip has them
  vec2 eyes(int side) const { return f_[side].gaze.eyes; }   // yaw and pitch from the head's direction to where he looks, radians
  const Report& report(int side) const { return f_[side].rep; }
  bool touch(int side, vec3& at) const;      // the drawn point of the blow that lands, in the world
  std::vector<std::string> missing(int side) const;   // clips that fall back to a stand-in
 private:
  struct Ref { const Binding* bind = nullptr; int clip = -1; bool mirror = false, standIn = false; };
  struct Side {
    Rig rig; ClipPack own; Binding shared, robot; Ref ref[Clips]; int id = 0; bool ok = false;
    int way = -1, sort = -1; bool sorted = false; Ref usual, by[3];                    // his own throw (Halo, Echo, Anubis), and whose throw he hangs in
    bool live = false; int act = -1, face = 1, clip = -1; float frame = 0, clipT = 0; bool clipMirror = false;
    PoseData shown, before; float between = 1;          // the last two poses before IK, and the ticks from one to the other
    std::vector<vec3> off, vel; vec3 hipOff{0}, hipVel{0}; quat footOff[2]; float bt = 0, bT = 0;   // inertialisation
    float idle = 0, phase = 0, land = 100, hold = 100, x = 0, y = 0, jump = 0, tilt = 0, limp = 0; // clocks in ticks, root
    bool perfect = false, duckLow = false, raised = false, leaned = false, clash = false, hop = false; float climb = 0; float y0 = 0; int atk = -1; float atkFrame = 0, entry = 0; int hitClip = cHitMid; float koX = 0, koY = 0, koV = 0, koVx = 0; int koStyle = 0; Play last; float lastEnd = 0, fall = 0;
    struct Stagger { bool on = false; int step = -1, last = -1, count = 0; float t = 0, T = 4, age = 0, over = 0, seen = 0, late = 0; vec3 from{0}, err{0}; } stagger; float up = 100;   // thrown back by a blow: catching steps; ticks since he may fight again after lying down
    FootState foot[2]; Spring pelvis, chest, head; float shake = 0, shakeT = 100;
    float pin = 0, wait = 0, rise = 0, hang[2] = {}, dangle[2] = {}, nod = 0;     // ticks a struck head stays at the fist, and the fist there, and how far it goes up after that; arms, legs and head behind the trunk while he flies
    vec3 fix{0}, reach{0}; float body = 0, fixHold = 0; bool struck = false, fixed = false; float share = 0, legs = 1; float struckT = 0, stop = -1, press = 0;   // strike correction; stop: a guard held the blow this far in front of its owner
    float flight = 37, flightT = 0, flightE = 0, lift = 0, liftFrom = 0, liftBack = 0, goX = 0; bool mid = true, push = false; vec3 stood[2]{}; float pushY[2] = {}; int landClip = cLand; bool knocked = false; float tuck[2] = {}, tuckX[2] = {}; float knockT = 26, knockF = 6, airLeft = 0; /* off his feet: ticks to the floor, how far he tips */ float fold[2] = {}, linger[2] = {}, swung[2] = {}, drawn[2] = {}; vec3 elbow[2]{}; bool flips = false, pulled = false; float caught = 0; bool leave = false; bearing::Balance sway; float guard = 0, tall = 0, weary = 0;   // legs kept off the one who threw him up, in metres; a whole turn; dragged towards the other one   // jump: its length in ticks, frame of the flight clip, picture above the root, where the boots push off
    Turn turn; bool passed = false;                     // coming round after a change of face; passed: because they went past each other
    int stage = 0; float from = 0, memory[16] = {};     // the signature: present stage, the frame at which it began, notes of its picture (sig/)
    ClipPack vicPack; Binding vicBind; std::vector<victory::Move> vics; std::vector<vec3> seat; int vic = -1; float vicT = -1, vicLids = 0; bool armless[2] = {}; vec3 give[2] = {}; int giveFace = 1; Gaze gaze; int gazeFace = 1; Shell shell; Clear clear[2]; Floor floor; int clearFace = 1;   // victory move, its clock in frames
    Solve s; Result out; Report rep; Target tg; vec3 point{0}, exact{0}; float shift = 0;
  };
  Side f_[2]; ClipPack pack_; FightState old_{}; int oldFreezeKO_ = 0; bool any_ = false; float ticks_ = 0; float over_ = 0;
  int sigWas_ = 0; Carry carry_; float heft_ = 0;                        // the throw that is going on
  void load(const View& v); void hold(int i, const View& v, float f);
public:
  bool plain = false;      // for the test of the arms: without the last two layers, arms and floor, all others as in the game
  static inline bool misses = true, clears = true;     // for the tests: off, a blow out of reach ends where the clip has it, a jumper does not draw up his boots
private:
  void getUp(const Side& s, int i, bool thrown, float t, bool lame, float rate, Target& o) const;
  float tip(const Side& s, float y, float vy, float alpha) const;
  float landEnd(const Side& s) const { return s.landClip == cTripped ? kKneel : info(s, s.landClip).last; }      // ticks until he stands again
  float landFrame(const Side& s) const { return s.landClip == cTripped ? 29.4f - 1.4f * Turn::W(s.land, 0, 3.5f) + 8 * Turn::W(s.land, 3, kKneel) : s.flips && s.landClip == cLandHard ? s.land - 1.3f * Turn::W(s.land, 0, 3) * (1 - Turn::W(s.land, 6, landEnd(s))) : s.land; }      // out of the flip: the knees take it softer
  static constexpr float kRisen = 6;     // the last straightening of a get-up runs on for so long after he may fight again
  static constexpr float kKneel = 17;    // a hard landing on knee and hand: the end of the get-up
  Target resolve(int i, const View& v);
  sig::Cue cue(int i, const View& v);
  bool celebrate(int i, const View& v, float w, Target& o);
  void celebrated(int i);
  float stride(int i, int clip) const;
  float firstStep(int i, int clip, float face, float v);
  float pace(const Side& s, int clip, float way) const;
  PoseData sample(const Side& s, const Target& t, float ahead) const;
  void one(const Side& s, const Play& p, float ahead, PoseData& o) const;
  void roots(const View& v, float x[2], float y[2]);
  void solve(int i, const View& v);
  void feet(int i, const View& v, PoseData& p, bool change);
  void staggers(int i, const View& v, PoseData& p, bool swings[2]);
  void rock(const Side& s, PoseData& p, float u) const;
  void trail(int i, const View& v, PoseData& p);
  void carriage(int i, const View& v, PoseData& p);
  bool chin(int foe, const View& v, vec3& to) const;
  void grips(const View& v);
  void gaze(const View& v);
  void arms(const View& v);
  void yield(const View& v);           // arms give way where they would sink into the other robot
  static void keepArm(Side& s, int side);
  void finish(int i);
  void events(const View& v);
  const kba::Clip& info(const Side& s, int clip) const { auto& r = s.ref[clip]; return r.bind->pack->clip(r.clip); }
  bool planted(const Side& s, const Play& p, int foot) const;
};
}  // namespace kb::anim
