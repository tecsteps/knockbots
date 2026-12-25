#include "anim/clips.h"
#include "meshoptimizer.h"
#include <algorithm>
#include <cstring>
namespace kb::anim {
bool ClipPack::load(const uint8_t* p, size_t n) {
  kba::Header h; if (!p || n < sizeof h) return false; memcpy(&h, p, sizeof h); if (h.magic != kba::kMagic || h.version != kba::kVersion) return false;
  const uint8_t *at = p + sizeof h, *end = p + n; bool ok = true;
  auto take = [&](void* d, size_t bytes) { if (size_t(end - at) < bytes) { ok = false; return; } memcpy(d, at, bytes); at += bytes; };
  if (h.joints > 512 || h.tracks > h.joints || h.clips > 4096 || h.keys > 1000000 || h.spans > 100000 || h.events > 100000) return false;
  std::vector<kba::Joint> j(h.joints); take(j.data(), h.joints * sizeof(kba::Joint)); tracks.resize(h.tracks + (h.tracks & 1)); take(tracks.data(), tracks.size() * 2); tracks.resize(h.tracks);
  clips.resize(h.clips); take(clips.data(), h.clips * sizeof(kba::Clip)); spans.resize(h.spans); take(spans.data(), h.spans * sizeof(kba::Span)); events.resize(h.events); take(events.data(), h.events * sizeof(kba::Event));
  if (!ok || size_t(end - at) < size_t(h.rotBytes) + h.hipBytes) return false;
  for (auto t : tracks) if (t >= h.joints) return false;
  for (auto& c : clips) if (c.firstKey + c.last >= h.keys || c.firstSpan + c.spans > h.spans) return false;
  size_t rn = size_t(h.keys) * h.tracks; rot.resize(rn * 4); hip.resize(size_t(h.keys) * 4);
  if (meshopt_decodeVertexBuffer(rot.data(), rn, 8, at, h.rotBytes) || meshopt_decodeVertexBuffer(hip.data(), h.keys, 8, at + h.rotBytes, h.hipBytes)) return false;
  meshopt_decodeFilterQuat(rot.data(), rn, 8);
  ref.clear(); for (auto& k : j) { RefJoint r; r.name = k.name; r.parent = k.parent; r.t = glm::make_vec3(k.t); r.r = quat(k.r[3], k.r[0], k.r[1], k.r[2]); if (r.parent >= int(ref.size())) return false; if (r.parent < 0) { r.worldR = r.r; r.worldT = r.t; } else { auto& q = ref[size_t(r.parent)]; r.worldR = q.worldR * r.r; r.worldT = q.worldT + q.worldR * r.t; } ref.push_back(r); }
  robots = h.robots; return true;
}
int ClipPack::find(std::string_view n) const { for (size_t i = 0; i < clips.size(); i++) if (n == clips[i].name) return int(i); return -1; }
float ClipPack::wrap(int i, float t) const {
  auto& c = clip(i); float L = c.last; if (c.flags & kba::Loop) { t = std::fmod(t, L); return t < 0 ? t + L : t; }
  t = std::clamp(t, 0.f, L); if (c.flip > 0 && t > c.flip - 1 && t < c.flip) t = float(c.flip - 1); return t;
}
quat ClipPack::rotation(int i, int track, float t) const {
  auto& c = clip(i); int f = std::min(int(t), int(c.last)), g = std::min(f + 1, int(c.last)); float u = t - f;
  // The stream runs clip by clip, track by track, key by key.
  size_t base = size_t(c.firstKey) * tracks.size() + size_t(track) * (c.last + 1u); const int16_t *a = &rot[(base + size_t(f)) * 4], *b = &rot[(base + size_t(g)) * 4];
  vec4 p(a[0], a[1], a[2], a[3]), q(b[0], b[1], b[2], b[3]); if (glm::dot(p, q) < 0) q = -q; p = glm::normalize(p + (q - p) * u); return quat(p.w, p.x, p.y, p.z);
}
vec3 ClipPack::hips(int i, float t) const {
  auto& c = clip(i); int f = std::min(int(t), int(c.last)), g = std::min(f + 1, int(c.last)); float u = t - f; const int16_t *a = &hip[(c.firstKey + size_t(f)) * 4], *b = &hip[(c.firstKey + size_t(g)) * 4];
  return glm::mix(vec3(a[0], a[1], a[2]), vec3(b[0], b[1], b[2]), u) * kba::kHipUnit;
}
bool ClipPack::planted(int i, int foot, float t) const {
  auto& c = clip(i); if (!(c.flags & kba::Grounded)) return false; bool any = false;
  for (uint32_t k = 0; k < c.spans; k++) { auto& s = spans[c.firstSpan + k]; any = true; if (s.foot == foot && !s.skid && t >= s.from && t <= s.to) return true; }
  return !any;                                   // no span at all: a stance loop, both feet stay
}
}  // namespace kb::anim
