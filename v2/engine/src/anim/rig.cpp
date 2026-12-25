#include "anim/rig.h"
#include <algorithm>
#include <cstring>
namespace kb::anim {
namespace {
const char* const kNames[Roles] = {"root", "hips", "spine_01", "spine_02", "spine_03", "neck", "head", "jaw",
  "clavicle_L", "pauldron_L", "upperarm_L", "forearm_L", "hand_L", "middle_01_L", "thigh_L", "shin_L", "foot_L", "toe_L",
  "clavicle_R", "pauldron_R", "upperarm_R", "forearm_R", "hand_R", "middle_01_R", "thigh_R", "shin_R", "foot_R", "toe_R"};
quat mirrorLocal(quat q) { return quat(q.w, q.x, -q.y, -q.z); }     // bone axes: Y along, Z front, so X turns over
quat mirrorModel(quat q) { return quat(q.w, -q.x, -q.y, q.z); }     // reflection across the plane z = 0
std::string partner(const std::string& n) {
  std::string o = n; size_t k = n.size();
  if (k > 2 && n[k - 2] == '_' && (n[k - 1] == 'L' || n[k - 1] == 'R')) o[k - 1] = n[k - 1] == 'L' ? 'R' : 'L';
  else for (size_t i = 0; i + 2 < k; i++) if (n[i] == '_' && n[i + 2] == '_' && (n[i + 1] == 'L' || n[i + 1] == 'R')) o[i + 1] = n[i + 1] == 'L' ? 'R' : 'L';
  return o;
}
}  // namespace
quat between(vec3 a, vec3 b) { float d = glm::dot(a, b); if (d < -.99999f) { vec3 x = std::fabs(a.x) < .7f ? vec3(1, 0, 0) : vec3(0, 1, 0); x = glm::normalize(glm::cross(a, x)); return quat(0, x.x, x.y, x.z); } vec3 c = glm::cross(a, b); return glm::normalize(quat(1 + d, c.x, c.y, c.z)); }
vec3 log(quat q) { if (q.w < 0) q = -q; vec3 v(q.x, q.y, q.z); float s = glm::length(v); return s < 1e-7f ? v * 2.f : v * (2 * std::atan2(s, q.w) / s); }
quat exp(vec3 v) { float a = glm::length(v); if (a < 1e-7f) return glm::normalize(quat(1, v.x / 2, v.y / 2, v.z / 2)); v *= std::sin(a / 2) / a; return quat(std::cos(a / 2), v.x, v.y, v.z); }

int Rig::find(std::string_view n) const { for (size_t i = 0; i < bones.size(); i++) if (bones[i].name == n) return int(i); return -1; }
bool Rig::set(std::vector<Bone> b) {
  bones = std::move(b); size_t n = bones.size(); restR.resize(n); restT.resize(n); mirror.resize(n); lower.assign(n, 0); ok = true;
  for (size_t i = 0; i < n; i++) { auto& k = bones[i]; if (k.parent < 0) { restR[i] = k.r; restT[i] = k.t; } else { size_t p = size_t(k.parent); restR[i] = glm::normalize(restR[p] * k.r); restT[i] = restT[p] + restR[p] * k.t; } }
  for (int r = 0; r < Roles; r++) { id[r] = find(kNames[r]); if (id[r] < 0) ok = false; }
  for (size_t i = 0; i < n; i++) { int m = find(partner(bones[i].name)); mirror[i] = m < 0 ? int(i) : m; }
  if (!ok) return false;
  for (size_t i = 0; i < n; i++) { int p = bones[i].parent; auto& s = bones[i].name; lower[i] = int(i) == id[Hips] || s.starts_with("thigh_") || (p >= 0 && lower[size_t(p)] && p != id[Hips]); }
  twists.clear(); kneecaps.clear(); actuators.clear();
  for (size_t i = 0; i < n; i++) {
    auto& s = bones[i].name; size_t t = s.find("_twist_"); int c = -1;
    if (t != std::string::npos) { std::string stem = s.substr(0, t), child = stem == "upperarm" ? "forearm" : stem == "forearm" ? "hand" : stem == "thigh" ? "shin" : "foot"; if ((c = find(child + s.substr(t + 6))) >= 0) twists.push_back({int(i), c}); }
    else if (s.starts_with("kneecap_")) { if ((c = find("shin_" + s.substr(8))) >= 0) kneecaps.push_back({int(i), c}); }
    else if (s.starts_with("act_") && s.ends_with("_a")) { if ((c = find(s.substr(0, s.size() - 1) + "b")) >= 0) actuators.push_back({int(i), c}); }
  }
  auto y = [&](int r) { return restT[size_t(id[r])].y; };
  hipHeight = y(ThighL); ankleHeight = y(FootL); ballHeight = std::max(.005f, y(ToeL));
  // The mannequin's closed fist reaches 1.25 palm lengths past the wrist.
  fist = 1.25f * glm::distance(restT[size_t(id[HandL])], restT[size_t(id[KnuckleL])]);
  return true;
}
void Solve::begin(const Rig& r, const PoseData& p) {
  rig = &r; q = p.q; R.resize(q.size()); X.resize(q.size());
  for (size_t i = 0; i < q.size(); i++) { auto& b = r.bones[i]; if (b.parent < 0) { R[i] = b.r * q[i]; X[i] = b.t; } else { size_t k = size_t(b.parent); R[i] = glm::normalize(R[k] * b.r * q[i]); X[i] = X[k] + R[k] * b.t; } if (int(i) == r.id[Hips]) X[i] = r.restT[i] + p.hips; }
}
void Solve::update(int from) {
  static thread_local std::vector<char> hit; hit.assign(q.size(), 0); hit[size_t(from)] = 1;
  for (size_t i = size_t(from) + 1; i < q.size(); i++) { auto& b = rig->bones[i]; if (b.parent < 0 || !hit[size_t(b.parent)]) continue; hit[i] = 1; size_t k = size_t(b.parent); R[i] = glm::normalize(R[k] * b.r * q[i]); X[i] = X[k] + R[k] * b.t; }
}
void Solve::place(int i, quat w) { size_t k = size_t(i); int p = rig->bones[k].parent; w = glm::normalize(w); q[k] = glm::normalize(glm::conjugate((p < 0 ? quat(1, 0, 0, 0) : R[size_t(p)]) * rig->bones[k].r) * w); R[k] = w; update(i); }
void Solve::turn(int i, quat w) { place(i, w * R[size_t(i)]); }
float Solve::limb(int a, int b, int c, vec3 target, bool keep) {
  size_t A = size_t(a), B = size_t(b), C = size_t(c); quat end = R[C]; vec3 pa = X[A], ab = X[B] - pa, bc = X[C] - X[B]; float l1 = glm::length(ab), l2 = glm::length(bc);
  vec3 d = target - pa; float want = glm::length(d), len = std::clamp(want, std::fabs(l1 - l2) * 1.02f + .01f, (l1 + l2) * .9985f); if (want < 1e-5f) return 0;
  // Bend: change the inner angle about the current plane's normal, or the hinge axis when the limb is straight.
  vec3 u = ab / l1, v = bc / l2, n = glm::cross(u, v); float s = glm::length(n); vec3 hinge = R[B] * vec3(1, 0, 0) * (b == rig->id[ShinL] || b == rig->id[ShinR] ? -1.f : 1.f);
  n = s > .05f ? n / s : glm::normalize(hinge); float now = std::atan2(glm::dot(glm::cross(u, v), n), glm::dot(u, v)), need = std::acos(std::clamp((len * len - l1 * l1 - l2 * l2) / (2 * l1 * l2), -1.f, 1.f));
  turn(b, glm::angleAxis(need - now, n)); turn(a, between(glm::normalize(X[C] - pa), d / want)); if (keep) place(c, end); return want - len;
}
void Solve::driven() {
  for (auto [i, c] : rig->twists) { quat k = q[size_t(c)]; if (k.w < 0) k = -k; if (std::hypot(k.w, k.y) < 1e-4f) continue; float half = .5f * std::atan2(k.y, k.w); q[size_t(i)] = quat(std::cos(half), 0, std::sin(half), 0); update(i); }
  for (auto [i, c] : rig->kneecaps) { q[size_t(i)] = nlerp(quat(1, 0, 0, 0), q[size_t(c)], .5f); update(i); }
  for (auto [a, b] : rig->actuators) {
    vec3 d = X[size_t(b)] - X[size_t(a)]; float l = glm::length(d); if (l < 1e-4f) continue; d /= l;
    auto aim = [&](int k, vec3 to) { auto& bone = rig->bones[size_t(k)]; quat w = R[size_t(bone.parent)] * bone.r; place(k, between(w * vec3(0, 1, 0), to) * w); };
    aim(a, d); aim(b, -d);
  }
}
bool Binding::set(const ClipPack& p, const Rig& r) {
  pack = &p; rig = &r; joint.clear(); auto find = [&](std::string_view n) { for (size_t i = 0; i < p.ref.size(); i++) if (p.ref[i].name == n) return int(i); return -1; };
  for (auto t : p.tracks) joint.push_back(r.find(p.ref[t].name));
  for (int k = 0; k < Roles; k++) { ref[k] = find(kNames[k]); track[k] = -1; if (ref[k] < 0) return false; for (size_t t = 0; t < p.tracks.size(); t++) if (p.tracks[t] == ref[k]) track[k] = int(t); }
  scale = r.hipHeight / p.ref[size_t(ref[ThighL])].worldT.y; lateral = r.restT[size_t(r.id[FootL])].z / p.ref[size_t(ref[FootL])].worldT.z; return r.ok;
}
void Binding::sample(int clip, float t, PoseData& o) const {
  t = pack->wrap(clip, t); o.q.assign(rig->bones.size(), quat(1, 0, 0, 0)); std::vector<quat>& q = o.q; quat rq[Roles]; for (auto& x : rq) x = quat(1, 0, 0, 0);
  for (size_t k = 0; k < joint.size(); k++) if (joint[k] >= 0) q[size_t(joint[k])] = pack->rotation(clip, int(k), t);
  vec3 h = pack->hips(clip, t); o.hips = h * scale;
  for (int k : {Hips, ThighL, ShinL, FootL, ThighR, ShinR, FootR}) if (track[k] >= 0) rq[k] = pack->rotation(clip, track[k], t);
  // Feet as the author placed them, on the authoring skeleton, then in this robot's size.
  auto& J = pack->ref; auto rest = [&](int k) -> const RefJoint& { return J[size_t(ref[k])]; };
  for (int s = 0; s < 2; s++) {
    int o2 = s * kSide; quat R = rest(Hips).worldR * rq[Hips]; vec3 X = rest(Hips).worldT + h; for (int k : {ThighL, ShinL, FootL}) { X += R * rest(k + o2).t; R = R * rest(k + o2).r * rq[k + o2]; } X += R * rest(ToeL + o2).t;
    float bh = rest(ToeL + o2).worldT.y; o.foot[s].ball = vec3(X.x * scale, rig->ballHeight + (X.y - bh) * scale, X.z * lateral); o.foot[s].rot = glm::normalize(R * glm::conjugate(rest(FootL + o2).worldR));
  }
}
void blend(PoseData& a, const PoseData& b, float u) { if (u <= 0) return; if (u >= 1) { a = b; return; } for (size_t i = 0; i < a.q.size(); i++) a.q[i] = nlerp(a.q[i], b.q[i], u); a.hips += (b.hips - a.hips) * u; for (int s = 0; s < 2; s++) { a.foot[s].ball += (b.foot[s].ball - a.foot[s].ball) * u; a.foot[s].rot = nlerp(a.foot[s].rot, b.foot[s].rot, u); } }
void additive(PoseData& a, const PoseData& l, float w) { for (size_t i = 0; i < a.q.size(); i++) a.q[i] = glm::normalize(a.q[i] * nlerp(quat(1, 0, 0, 0), l.q[i], w)); a.hips += l.hips * w; }
void mirrorPose(const Rig& r, PoseData& p) {
  std::vector<quat> q(p.q.size()); for (size_t i = 0; i < q.size(); i++) q[i] = mirrorLocal(p.q[size_t(r.mirror[i])]); p.q = std::move(q); p.hips.z = -p.hips.z; std::swap(p.foot[0], p.foot[1]); for (auto& f : p.foot) { f.ball.z = -f.ball.z; f.rot = mirrorModel(f.rot); }
}
void flipPose(const Rig& r, PoseData& p) {
  mirrorPose(r, p); const quat half(0, 0, 1, 0); size_t h = size_t(r.id[Hips]); quat rest = r.restR[h];
  p.q[h] = glm::normalize(glm::conjugate(rest) * half * rest * p.q[h]); vec3 at = r.restT[h] + p.hips; p.hips = half * at - r.restT[h];
  for (auto& f : p.foot) { f.ball = half * f.ball; f.rot = half * f.rot; }
}
}  // namespace kb::anim
