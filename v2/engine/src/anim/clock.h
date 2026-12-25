// Presentation time for blends, springs and debris. It follows FightFrame::dt but never
// runs ahead of the match by more than two ticks, so drawing the same moment again (a
// capture waiting for its textures) changes nothing.
#pragma once
#include "modules.h"
#include <algorithm>
namespace kb::anim {
class Clock {
 public:
  float take(const FightFrame& f) {
    float d = f.match.time - time_; time_ = f.match.time; if (f.match.over) return f.dt;      // no more ticks: the victory pose lives on dt alone
    budget_ = d < 0 || d > .5f ? 1 / 30.f : std::min(budget_, 1 / 30.f) + d; float r = std::min(f.dt, budget_); budget_ -= r; return r;
  }
 private:
  float time_ = -1, budget_ = 0;
};
}  // namespace kb::anim
