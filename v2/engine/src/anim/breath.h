#pragma once
#include "core/math.h"
#include <string>
namespace kb {
// Steam and dust a victory move breathes out: kind jet, puff, smoke, thread, cold, sand, cloud, leak, stamp or rivet, from .. to in frames, repeated every `again` frames, out of a point of a bone (model space at rest).
struct Breath { std::string kind, bone; float from = 0, to = 0, again = 0, strength = 1; vec3 at{0}, dir{0, 1, 0}; };
}  // namespace kb
