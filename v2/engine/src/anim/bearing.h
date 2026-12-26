// How a body carries itself where the clips leave it cold: caught by the floor after a launch, dragged by a pull, balancing on
// one leg, under a heavy load, in a guard or a stance that has to read from far away. Code on the finished clip pose, no clip
// data. Everything fades in and out with its weight w, sizes grow with the robot. Model axes: +X ahead, +Y up, +Z his right;
// a turn about +Z tips back, about -Z forward. Picture only.
#pragma once
#include "anim/rig.h"
#include <algorithm>
namespace kb::anim::bearing {
inline float size(const Rig& r) { return r.hipHeight / .9f; }
inline float ease(float x, float a, float b) { return smooth(saturate((x - a) / std::max(1e-3f, b - a))); }
inline void trunk(Solve& z, vec3 turn, float neck) {                       // over three links; neck: how much of it the head takes back
  const Rig& r = *z.rig; for (int b : {Spine1, Spine2, Spine3}) z.turn(r.id[b], exp(turn / 3.f)); z.turn(r.id[Neck], exp(-turn * neck * .5f)); z.turn(r.id[Head], exp(-turn * neck * .5f));
}
inline void hand(Solve& z, int side, vec3 to, float w) { const Rig& r = *z.rig; const int o = side * kSide; if (w > 0) z.limb(r.id[UpperarmL + o], r.id[ForearmL + o], r.id[HandL + o], glm::mix(z.at(HandL + o), to, w)); }
// He comes down backwards out of the air: the knees go deep, the trunk follows over them, and one hand slams on the floor.
inline void caught(const Rig& r, PoseData& p, float w, int arm) {
  if (w <= .001f) return; const float k = size(r); p.hips += vec3(-.10f, -.06f, 0) * (k * w); Solve z; z.begin(r, p); z.turn(r.id[Hips], exp(vec3(0, 0, -.42f * w))); trunk(z, vec3(0, arm ? .24f : -.24f, -.80f) * w, .8f);
  if (arm >= 0) { const float s = arm ? 1.f : -1.f; const vec3 a = z.at(UpperarmL + arm * kSide); hand(z, arm, vec3(a.x + .16f * k, .09f * k, a.z + .06f * k * s), w); const vec3 b = z.at(UpperarmL + (1 - arm) * kSide); hand(z, 1 - arm, b + vec3(-.12f, -.22f, -.34f * s) * k, .6f * w); }
  p.q = z.q;
}
// In the air after a blow, u: 0 thrown up, 1 down again. The blow turns him a little about his own length, the legs tread one after the other, nothing stands still.
inline void aloft(const Rig& r, PoseData& p, float w, float u, float way) {
  if (w <= .001f) return; const float k = size(r), a = std::sin(2 * kPi * u * 1.15f), b = std::sin(kPi * u); for (int f = 0; f < 2; f++) { const float s = f ? -1.f : 1.f; p.foot[f].ball += vec3(s * .17f * a, .07f * std::fabs(a) * (s * a > 0 ? 1.f : 0.f), s * -.04f * b) * (k * w); p.foot[f].rot = glm::normalize(exp(vec3(0, 0, (-.30f * b + s * .25f * a) * w)) * p.foot[f].rot); }
  Solve z; z.begin(r, p); z.turn(r.id[Hips], exp(vec3(.10f * b, -.14f * b, 0) * (way * w))); trunk(z, vec3(.16f * b, .34f * b, .10f * a) * vec3(way, way, 1) * w, .3f); p.q = z.q;
}
// Pulled off his place by the chest: hips and chest run ahead, arms and head hang behind, the boots scrape after him.
inline void dragged(const Rig& r, PoseData& p, float w) {
  if (w <= .001f) return; const float k = size(r); p.hips += vec3(.15f, -.10f, 0) * (k * w);
  for (int f = 0; f < 2; f++) p.foot[f].ball += vec3(f ? -.26f : -.10f, 0, 0) * (k * w), p.foot[f].rot = glm::normalize(exp(vec3(0, 0, (f ? -.55f : .22f) * w)) * p.foot[f].rot);
  p.foot[0].ball.y += .03f * k * w;
  Solve z; z.begin(r, p); z.turn(r.id[Hips], exp(vec3(0, 0, -.42f * w))); z.turn(r.id[Spine2], exp(vec3(0, 0, .10f * w))); z.turn(r.id[Spine3], exp(vec3(0, 0, .22f * w))); z.turn(r.id[Neck], exp(vec3(0, 0, .26f * w))); z.turn(r.id[Head], exp(vec3(0, 0, .16f * w)));
  for (int h = 0; h < 2; h++) { const vec3 a = z.at(UpperarmL + h * kSide); hand(z, h, a + vec3(h ? -.46f : -.34f, h ? -.14f : -.30f, h ? .24f : -.24f) * k, w); }
  p.q = z.q;
}
// One leg left: never at rest. The pelvis sits over the boot, trunk and arms sway against each other, the ankle works, and
// every few seconds he loses it, throws his arms and saves himself with a small hop. t: ticks he has stood like this.
struct Balance { float w = 0, t = 0; };
inline void balance(const Rig& r, PoseData& p, const Balance& b, int id, int stand, bool armL, bool armR) {      // stand: the leg he has, 0 left
  if (b.w <= .001f) return; const float k = size(r), w = b.w; constexpr float kSway[10] = {1, .85f, 1.05f, .8f, 1.1f, 1.2f, .75f, .9f, .85f, 1}, kPace[10] = {1.05f, .95f, 1.2f, .72f, 1.15f, 1.3f, .78f, .9f, .76f, 1};
  const float s = kSway[id], t = b.t * kPace[id], cycle = 104, at = std::fmod(t + 34 + 7 * float(id), cycle), lose = ease(at, 72, 92) * (1 - ease(at, 92, 103)), hop = at > 90 && at < 98 ? std::sin(kPi * (at - 90) / 8) : 0, land = ease(at, 96, 98.5f) * (1 - ease(at, 98.5f, 104));
  const float pitch = s * (.115f * std::sin(t * .131f) + .075f * std::sin(t * .083f + 1.7f) + .030f * std::sin(t * .29f) + .010f * std::sin(t * .52f)) * (1 + .6f * lose) + .15f * s * lose * (int((t + 34 + 7 * float(id)) / cycle) & 1 ? -1.f : 1.f);
  const float roll = s * (.115f * std::sin(t * .109f + .6f) + .075f * std::sin(t * .067f + 2.4f) + .028f * std::sin(t * .25f + 1) + .010f * std::sin(t * .47f)) * (1 + .6f * lose) + .14f * s * lose;
  Foot& f = p.foot[stand]; const float side = stand ? 1.f : -1.f;
  p.hips.x += w * (.7f * (f.ball.x - .05f * k - p.hips.x) - .30f * k * pitch * -1.f); p.hips.z += w * (.65f * (f.ball.z - p.hips.z) - .26f * k * roll * side);
  p.hips.y += w * k * (.070f * hop - .045f * land - .012f * lose - .010f * (1 + std::sin(t * .19f))); f.ball.y += w * k * .062f * hop; f.rot = glm::normalize(exp(vec3(.35f * roll * side, 0, -.10f * pitch + .25f * hop * -1.f) * w) * f.rot);
  Solve z; z.begin(r, p); z.turn(r.id[Hips], exp(vec3(.35f * roll * side, 0, .35f * pitch) * w)); trunk(z, vec3(roll * side, -.5f * roll, pitch) * w, .8f);
  const bool have[2] = {armL, armR}; const float much = armL && armR ? 1.f : 1.45f; for (int h = 0; h < 2; h++) if (have[h]) {      // out to the sides, one up when the other goes down
    const float m = h ? 1.f : -1.f, up = much * (.10f + .9f * -roll * side * m + .55f * lose + .30f * hop) + .04f * std::sin(t * .21f + float(h) * 2); const vec3 a = z.at(UpperarmL + h * kSide), now = z.at(HandL + h * kSide) - a; const float l = glm::length(now);
    vec3 to = now + vec3(-.5f * pitch * much, up, m * (.16f + .35f * lose)) * k; if (const float n = glm::length(to); n > 1e-3f) to *= std::max(l, .8f * n) / n; hand(z, h, a + to, w); }
  p.q = z.q;
}
// Lifting somebody heavier: he goes into his knees with wide boots, hangs back against the load and only then gets under it. f: frame of the one he lifts; over when the load is up (Carry::kTop).
inline float heft(int thrower, int load) { constexpr float kMass[10] = {1, .85f, .65f, 1.6f, .7f, .75f, 1.25f, .95f, 1.45f, 1}; return saturate((kMass[load] / kMass[thrower] - 1) / .6f); }
inline float strain(float f) { return ease(f, .5f, 4) * (1 - ease(f, 6.5f, 11)); }
inline void lift(const Rig& r, PoseData& p, float e, float f) {
  const float w = e * strain(f), wide = e * ease(f, 0, 3) * (1 - ease(f, 13, 18)); if (w + wide <= .001f) return; const float k = size(r);
  for (int q = 0; q < 2; q++) { const float s = q ? 1.f : -1.f; p.foot[q].ball.z += s * .06f * k * wide; } p.hips += vec3(-.05f, -.17f + .008f * std::sin(f * 2.1f), 0) * (k * w); Solve z; z.begin(r, p); trunk(z, vec3(.03f * std::sin(f * 1.7f), 0, .16f) * w, .4f); p.q = z.q;
}
// Stances and guards that have to read from far away. Titan stands wide and upright, arms off the body: the largest in the ring. In the guard Frost shuts both forearms
// in front of his face and sinks behind them, Brass claps both fists together in front of his face; belly and knees stay open.
inline void tall(const Rig& r, PoseData& p, float w, bool feet) {
  if (w <= .001f) return; const float k = size(r); if (feet) for (int q = 0; q < 2; q++) p.foot[q].ball += vec3(q ? -.05f : .06f, 0, q ? .10f : -.10f) * (k * w);
  p.hips.y += .035f * k * w; Solve z; z.begin(r, p); trunk(z, vec3(0, 0, .26f) * w, .55f); for (int h = 0; h < 2; h++) { const float s = h ? -1.f : 1.f; const int o = h * kSide; z.turn(r.id[ClavicleL + o], exp(vec3(s * .10f * w, 0, 0))); z.turn(r.id[UpperarmL + o], exp(vec3(s * .26f * w, 0, 0))); z.turn(r.id[ForearmL + o], exp(vec3(-s * .12f * w, 0, 0))); } p.q = z.q;
}
// Tired, for those whose own stance swallows the shared layer: knees soften, the trunk hangs, the hands sink.
inline void weary(const Rig& r, PoseData& p, float w) {
  if (w <= .001f) return; const float k = size(r); p.hips += vec3(-.01f, -.045f, 0) * (k * w); Solve z; z.begin(r, p); trunk(z, vec3(0, 0, -.26f) * w, .15f); for (int h = 0; h < 2; h++) hand(z, h, z.at(HandL + h * kSide) + vec3(-.05f, -.14f, 0) * k, w); p.q = z.q;
}
inline void guard(const Rig& r, PoseData& p, float w, int id, bool armL, bool armR) {
  if (w <= .001f || (id != 6 && id != 8)) return; const float k = size(r); const bool frost = id == 6, have[2] = {armL, armR}; p.hips += vec3(-.03f, frost ? -.10f : -.09f, 0) * (k * w);
  Solve z; z.begin(r, p); trunk(z, frost ? vec3(0, -.26f, -.14f) * w : vec3(0, -.08f, -.14f) * w, .7f); const vec3 face = z.at(Head) + vec3(.33f, .02f, 0) * k, high = z.at(Head) + vec3(.40f, -.03f, 0) * k;
  for (int h = 0; h < 2; h++) if (have[h]) { const float s = h ? 1.f : -1.f; hand(z, h, frost ? face + vec3(h ? 0.f : .06f, h ? -.02f : .03f, s * .085f) * k : high + vec3(h ? .03f : 0.f, h ? .02f : -.02f, s * .125f) * k, w); } p.q = z.q;
}
}  // namespace kb::anim::bearing
