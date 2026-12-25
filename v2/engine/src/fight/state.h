// Read-only mirror of `struct Game` in the rules of version 2, rules/fight2.cpp (87 words). Words 0 to 74 are those of version 1.
#pragma once
#include "gen/rules.h"
#include <cstdint>
namespace kb {
enum Act { Idle, Walk, Air, Duck, Block, Jab, Boot, Throw, Low, Sweep, Dive, Hit, Thrown, KO, Win, Upper, Signature, AirJab = 26, Roundhouse, Headbutt, Backfist, Tripped };
enum Input { KeyLeft = 1, KeyRight = 2, KeyJump = 4, KeyDown = 8, KeyPunch = 16, KeyKick = 32, KeyGrab = 64, KeyGuard = 128, KeySpecial = 256 };
struct BotState {
  float x, y, face, hp, act, frame, duration, vx, vy, combo, flash, type;
  int32_t last, buffer, ttl, used, airUsed, chain;
  float cooldown;
  Act action() const { return Act(int(act)); }
  bool attacking() const { int a = int(act); return (a >= Jab && a <= Dive) || a == Upper || a == Signature || (a >= AirJab && a <= Backfist); }
};
// The signature of one robot: what the player has decided and what it left behind.
struct Sig {
  float stage;     // 0 nothing yet, 1 touched, the choice is open, 2 the choice has been taken, 3 Echo springs back
  float hold;      // Ronin, Anubis: ticks the pose has been held; below 0 Ronin waits. Volt: 1 = full coil in this rush. Brass: pressure in this blow. Onyx: frame of the second claw. Viper: ticks until he is through
  float charge;    // Volt's coil 0..3, Brass's gauge 0..5
  float ice, melt; // Frost: middle of the patch and ticks left, 0 = no ice
  int32_t lock;
};
struct FightState {
  float ticks, freeze, result, event, ex, ey, kind, attacker;   // result: 0 running, 1 player won, 2 cpu won, 3 draw
  BotState bot[2];
  float feedback;                          // 1 timed guard, 2 punish, 3 anti-air, 4 guard break, 5 counter, 6 clash
  int32_t guardLock[2];
  float throwOrigin, victimOrigin, landing, throwDirection;
  float jabSide[2];
  struct { float left, right, legs; } wear[2];     // arm lost at 28, legs weak at 26
  float strain[2];
  int32_t throwGrace[2];
  float chill[2];
  int32_t wakeProtection[2];
  struct { float head, lead, rear; } parts[2];     // lost at 32
  Sig sig[2];                              // from word 75 on
};
static_assert(sizeof(FightState) == rules::kWords * 4);
constexpr float kMaxHp = 150;
struct MoveTiming { int startup, active, duration; };
// How heavy a blow is for picture and camera, not for the rules: 0 jab, 1 kick, 2 heavy, 3 special. A knockout is one above.
inline int blowStep(int act) { return act == Jab || act == Low || act == AirJab ? 0 : act == Boot || act == Sweep || act == Dive ? 1 : act == Signature ? 3 : 2; }
MoveTiming moveTiming(int act, int fighter);       // rules::kMoves, zeros for non-attacks
inline int moveRow(int act, int fighter) { return act == Signature ? 16 + fighter : act > Signature && act < AirJab ? 0 : act >= 0 && act <= Tripped ? act : 0; }
// Viper on his way through, Echo over the head: the bodies pass each other, the rules turn both round when they have.
inline bool crossing(const FightState& g, int i) { const BotState& b = g.bot[i]; return b.action() == Signature && g.sig[i].stage == 2 && (int(b.type) == 4 || int(b.type) == 5); }
inline bool crossing(const FightState& g) { return crossing(g, 0) || crossing(g, 1); }
extern const char* const kFighterNames[10];
}  // namespace kb
