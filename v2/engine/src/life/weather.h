#pragma once
#include "render/renderer.h"
#include <memory>
namespace kb { std::unique_ptr<RenderHook> makeWeather(RenderHook* inner); }      // drizzle, rings on the wet floor and vapour from FrameInput::life; inner: the effects module, drawn after it
