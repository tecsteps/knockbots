#pragma once
#include "texture.h"
#include <functional>
#include <stdexcept>
#include <string>
#include <vector>
using cook::TexOptions;
struct ModelOptions { TexOptions tex; bool force = false; };
struct ModelStats { size_t tris[kb::fmt::kLods]{}, vertices = 0, prims = 0, materials = 0, textures = 0, joints = 0, modules = 0, bytes = 0; };
ModelStats cookModel(const std::string& in, const std::string& out, const ModelOptions& o);
std::vector<uint8_t> cookLife(const std::string& json, const std::string& outStem, const std::string& outDir, const ModelOptions& o);   // src/life/format.h
void cookEnv(const std::string& json, const std::string& out, const ModelOptions& o);
void cookDetail(const std::string& listJson, const std::string& out, const ModelOptions& o);
