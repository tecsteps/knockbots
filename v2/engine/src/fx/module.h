// Combat effects: sparks, dust, steam, debris chips, fluid, impact light and
// the ten signature effects. Reads the match, never writes to it.
#pragma once
#include "modules.h"
namespace kb { std::unique_ptr<Effects> makeEffects(); }
