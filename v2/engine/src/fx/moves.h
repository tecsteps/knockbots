// The travelling front of Crimson Arc, Aftershock and Cold Snap: the same
// formula as wavefront() in rules/fight2.cpp. test/moves.mjs compares both.
#pragma once
#include "fight/state.h"
#include <algorithm>
#include <cmath>
namespace kb::fx::moves {
inline float wavefront(int id, float frame) {
  if (id != 1 && id != 3 && id != 6) return 0; const auto& v = rules::kMoves[16 + id];
  return 1.35f + (v.reach - 1.35f) * std::clamp((frame - float(v.startup)) / float(v.active - 1), 0.f, 1.f);
}
// The front that is really on its way: Titan's fists, close up, send none.
inline float front(const FightState& g, int side, float frame) {
  const BotState& b = g.bot[side]; const int id = int(b.type); const float late = frame - float(rules::kMoves[16 + id].startup);
  return id == 3 && late < float(rules::kFistFrames) && std::fabs(g.bot[1 - side].x - b.x) <= rules::kFistReach ? 0 : wavefront(id, frame);
}
}  // namespace kb::fx::moves
