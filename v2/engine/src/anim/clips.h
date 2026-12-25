// Clip packs in memory. Sampling is random access: any clip at any fractional frame.
#pragma once
#include "anim/format.h"
#include "core/math.h"
#include <string>
#include <string_view>
#include <vector>
namespace kb::anim {
struct RefJoint { std::string name; int parent; vec3 t; quat r; quat worldR; vec3 worldT; };   // authoring skeleton at rest
class ClipPack {
 public:
  bool load(const uint8_t* p, size_t n);        // false: not a pack or a different version
  int find(std::string_view name) const;        // -1 when missing
  const kba::Clip& clip(int i) const { return clips[size_t(i)]; }
  int size() const { return int(clips.size()); }
  float wrap(int clip, float t) const;          // loop or clamp; holds the last frame before a face flip
  quat rotation(int clip, int track, float t) const;      // t already wrapped
  vec3 hips(int clip, float t) const;           // offset from the rest position, model axes
  bool planted(int clip, int foot, float t) const;
  std::vector<RefJoint> ref;
  std::vector<uint16_t> tracks;                 // track -> ref joint
  uint32_t robots = 0;
 private:
  std::vector<kba::Clip> clips; std::vector<kba::Span> spans; std::vector<kba::Event> events; std::vector<int16_t> rot, hip;
};
}  // namespace kb::anim
