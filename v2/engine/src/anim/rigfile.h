// Test skeletons: a cooked model's joints, or the clip pack's authoring rig in other proportions.
#pragma once
#include "anim/rig.h"
#include "asset/format.h"
#include <cstring>
#include <fstream>
#include <iterator>
namespace kb::anim {
inline std::vector<uint8_t> slurp(const std::string& f) { std::ifstream i(f, std::ios::binary); return {std::istreambuf_iterator<char>(i), {}}; }
inline std::vector<Bone> modelBones(const std::string& file) {
  auto d = slurp(file); std::vector<Bone> o; if (d.size() < sizeof(fmt::ModelHeader)) return o; fmt::ModelHeader h; memcpy(&h, d.data(), sizeof h); if (h.magic != fmt::kModelMagic || h.version != fmt::kVersion) return o;
  for (uint32_t i = 0; i < h.joints.count; i++) { fmt::Joint j; memcpy(&j, d.data() + h.joints.offset + i * sizeof j, sizeof j); o.push_back({j.name, j.parent, glm::make_vec3(j.t), quat(j.r[3], j.r[0], j.r[1], j.r[2])}); }
  return o;
}
inline std::vector<Bone> packBones(const ClipPack& p, float scale = 1, float legs = 1, float arms = 1) {
  std::vector<Bone> o; for (auto& r : p.ref) { float k = scale; if (r.name.starts_with("shin_") || r.name.starts_with("foot_") || (r.name == "hips")) k *= legs; if (r.name.starts_with("forearm_") || r.name.starts_with("hand_")) k *= arms; o.push_back({r.name, r.parent, r.t * k, r.r}); }
  Rig a; a.set(o); for (auto& b : o) if (b.name == "hips") b.t.y += p.ref[size_t(p.find("idle") < 0 ? 0 : a.id[ToeL])].worldT.y * scale - a.ballHeight; return o;   // soles back on the floor
}
}  // namespace kb::anim
