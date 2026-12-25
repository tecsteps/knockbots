// Animation runtime: clip packs, inertialised blending, foot and strike IK,
// hit springs. Reads the match, never writes to it.
#pragma once
#include "modules.h"
namespace kb { std::unique_ptr<Animator> makeAnimator(); }
