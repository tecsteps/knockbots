// .kba clip packs: written by tools/clipcook.cc, read by clips.cpp. Little endian.
// Rotations are pose-basis quaternions (inverse(rest) * key), so a pack fits every
// skeleton with the contract's names and rest pose. Frame k is engine frame k.
#pragma once
#include <cstdint>
namespace kb::kba {
constexpr uint32_t kMagic = 0x3141424B;   // "KBA1"
constexpr uint32_t kVersion = 2;
enum ClipFlags : uint8_t { Loop = 1, Additive = 2, Hold = 4, Grounded = 8 };   // Grounded: planted spans are valid
enum Effector : uint8_t { None, FistL, FistR, SoleL, SoleR, InstepL, InstepR, Brow, BothFists };
struct Header {
  uint32_t magic, version;
  uint32_t joints, tracks, clips, spans, events, keys;   // keys: frames of all clips, both ends included
  uint32_t robots;                                       // bit per roster id that has a pack of its own (shared pack only)
  uint32_t rotBytes, hipBytes, _pad;
};                                                       // then Joint[], uint16 track joints (padded to 4), Clip[], Span[], Event[], rot, hips
struct Joint { char name[24]; int32_t parent; float t[3], r[4]; };       // authoring skeleton, rest, local
struct Clip {
  char name[32];
  uint16_t last;                   // last frame; last + 1 keys. A loop repeats key 0 at the end
  uint8_t flags, effector;
  int16_t startup, active, duration, flip;   // -1 when not given. flip: first frame drawn with the new face
  uint32_t firstKey, firstSpan, spans, firstEvent, events;
  float point[3];                  // contact point from the root, engine axes, on frame `startup`
  float dist;                      // authored distance between the fighters, 0 = none
  float speed;                     // root metres per frame the feet were authored for (loops)
  uint16_t holdTo, _pad;
};
struct Span { uint8_t foot, skid; uint16_t from, to, _pad; };              // foot 0 left, 1 right
struct Event { char name[12]; float frame, strength; };
// rot: per clip, per track, per key int16 x4 (snorm quaternion x y z w), meshoptimizer vertex codec + quat filter
// hips: per clip, per key int16 x4, offset from the rest position in 0.1 mm, model axes; same codec, no filter
constexpr float kHipUnit = 1e-4f;
}  // namespace kb::kba
