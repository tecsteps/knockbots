#include "physics/secondary.h"
#include <algorithm>
namespace kb::phys {
namespace {
struct Named { const char* stem; Kind kind; };
const Named kKinds[] = {{"antenna", Kind::Spring}, {"recoil", Kind::Keyed}, {"shutter", Kind::Keyed}, {"scarf", Kind::Cloth}, {"tasset", Kind::Hinge}, {"sode", Kind::Hinge}, {"rope", Kind::Spring}, {"ring", Kind::Spring}, {"wing", Kind::Keyed}, {"feather", Kind::Keyed}, {"flap", Kind::Keyed},
  {"hatch", Kind::Keyed}, {"brace", Kind::Keyed}, {"exhaust", Kind::Spring}, {"hood", Kind::Keyed}, {"tail", Kind::Spring}, {"fang", Kind::Keyed}, {"ear", Kind::Spring}, {"damper", Kind::Keyed}, {"heel", Kind::Keyed}, {"crest", Kind::Keyed}, {"valve", Kind::Keyed}, {"cape", Kind::Cloth}, {"loin", Kind::Cloth}, {"collar", Kind::Hinge},
  {"gauge", Kind::Keyed}, {"flywheel", Kind::Keyed}, {"crosshead", Kind::Keyed}, {"lid", Kind::Spring}, {"mane", Kind::Spring}, {"shoulder", Kind::Hinge}, {"vent", Kind::Keyed}};
vec3 pos(const mat4& m) { return vec3(m[3]); }
vec3 apply(const mat4& m, vec3 p) { return vec3(m * vec4(p, 1)); }
// Robots with a body of their own say in their sidecar (v2/art/robots/<name>/export/<name>.json, "secondary") how each
// bone moves; only what differs from the table above stands here. physics/test/kinds.py compares the two.
// A soft link inside its limit around the drawn direction; the floor is stronger than the limit.
vec3 held(vec3 d, vec3 dir, vec3 head, float len, float limit) {
  if (float c = glm::dot(d, dir), m = std::cos(limit); c < m) { vec3 side = d - dir * c; float l = glm::length(side); d = l > 1e-5f ? dir * m + side * (std::sin(limit) / l) : dir; }
  if (float y = std::clamp((.015f - head.y) / len, -1.f, .7f); d.y < y) { float flat = std::hypot(d.x, d.z); if (flat > 1e-4f) d = vec3(d.x, 0, d.z) * (std::sqrt(1 - y * y) / flat) + vec3(0, y, 0); }
  return d;
}
// Anubis's cape: heavy plates on hinges. While he stands they hang, whatever the clip or a sudden turn of the trunk says: beyond 30 degrees off the plumb line every further degree
// costs more, and no link gets past `most` (the lower ones less, so the strip bends instead of standing out like a board). Lying or bowed double it drapes over him as drawn.
vec3 hung(vec3 d, float stand, float most) {
  const float out = std::acos(std::clamp(-d.y, -1.f, 1.f)), from = .52f, flat = std::hypot(d.x, d.z); if (stand <= 0 || out <= from || flat < 1e-4f) return d;
  const float a = glm::mix(out, from + (most - from) * (1 - std::exp(-(out - from) / (most - from))), stand), k = std::sin(a) / flat; return vec3(d.x * k, -std::cos(a), d.z * k);
}
struct Said { const char *robot, *stem; Kind kind; };
const Said kSaid[] = {{"frost", "crest", Kind::Keyed}, {"frost", "valve", Kind::Keyed}, {"frost", "shutter", Kind::Keyed}, {"anubis", "ear", Kind::Soft}, {"anubis", "collar", Kind::Soft}, {"anubis", "loin", Kind::Soft}, {"anubis", "cape", Kind::Soft}, {"anubis", "eye", Kind::Keyed} /* turned in app/own.h */, {"viper", "tail", Kind::Soft}, {"halo", "ring", Kind::Keyed}, {"brass", "stack", Kind::Keyed}, {"echo", "ear", Kind::Soft}, {"ronin", "scarf", Kind::Soft}, {"titan", "hook", Kind::Keyed} /* he takes it off its bar: art/anim/victory/titan.py */};
}  // namespace
Kind kindOf(std::string_view n, std::string_view robot) {
  if (n.starts_with("x_")) { std::string_view m = n.substr(2); m = m.substr(0, m.find('_')); for (auto& k : kSaid) if (robot == k.robot && m == k.stem) return k.kind; }
  if (n.starts_with("pauldron_")) return Kind::Armour; if (!n.starts_with("x_")) return Kind::Keyed;
  n.remove_prefix(2); n = n.substr(0, n.find('_')); for (auto& k : kKinds) if (n == k.stem) return k.kind; return Kind::Spring;
}
void Secondary::set(const std::vector<anim::Bone>& b, std::string_view robot) {
  sim_.clear(); body_.clear(); live_ = false; size_t n = b.size(); simOf_.assign(n, -1); below_.assign(n, 0); parent_.resize(n); std::vector<mat4> rest(n);
  auto find = [&](std::string_view s) { for (size_t i = 0; i < n; i++) if (b[i].name == s) return int(i); return -1; };
  for (size_t i = 0; i < n; i++) { parent_[i] = b[i].parent; mat4 m = glm::translate(mat4(1), b[i].t) * glm::mat4_cast(b[i].r); rest[i] = b[i].parent >= 0 ? rest[size_t(b[i].parent)] * m : m; }
  int hip = find("thigh_L"); float k = hip >= 0 ? pos(rest[size_t(hip)]).y / .9f : 1;
  auto capsule = [&](const char* p, const char* q, float r) { int x = find(p), y = find(q); if (x >= 0 && y >= 0) body_.push_back({x, y, r * k}); };
  capsule("hips", "spine_02", .15f); capsule("spine_02", "neck", .16f); capsule("neck", "head", .10f);
  for (const char* s : {"_L", "_R"}) { std::string e = s; capsule(("thigh" + e).c_str(), ("shin" + e).c_str(), .10f); capsule(("shin" + e).c_str(), ("foot" + e).c_str(), .08f); capsule(("upperarm" + e).c_str(), ("forearm" + e).c_str(), .07f); }
  for (size_t i = 0; i < n; i++) {
    bool chain = b[i].parent >= 0 && simOf_[size_t(b[i].parent)] >= 0; Kind kind = kindOf(b[i].name, robot); if (b[i].parent >= 0 && (chain || below_[size_t(b[i].parent)])) below_[i] = 1; if (kind == Kind::Keyed || b[i].parent < 0) continue;
    Bone s{}; s.bone = int(i); s.parent = b[i].parent; s.kind = kind; s.partner = -1; s.tip = vec3(0, kind == Kind::Armour ? .12f * k : std::max(.05f, chain ? glm::length(b[i].t) : .10f * k), 0);
    for (size_t c = i + 1; c < n; c++) if (b[c].parent == int(i) && b[c].name.starts_with("x_") && glm::length(b[c].t) > .01f) { s.tip = b[c].t; break; }
    switch (kind) {
      case Kind::Armour: s.hz = 8; s.damping = .30f; s.gravity = 0; s.limit = .065f; break;
      case Kind::Soft: s.hz = 5.0f; s.damping = .6f; s.gravity = 0; s.limit = .314f; break;      // the clip leads, the link follows a little late: 18 degrees at most
      case Kind::Hinge: s.hz = 2.4f; s.damping = .28f; s.gravity = 5; s.limit = .95f; break;
      case Kind::Cloth: s.hz = 1.1f; s.damping = .45f; s.gravity = 18; s.limit = 1.7f; break;
      default: s.hz = b[i].name.starts_with("x_tail") || b[i].name.starts_with("x_rope") || b[i].name.starts_with("x_mane") ? 2.6f : 5; s.damping = s.hz < 3 ? .5f : .16f; s.gravity = s.hz < 3 ? 6.f : 0.f; s.limit = s.hz < 3 ? .7f : .40f; break;
    }
    if (chain) s.damping = std::max(s.damping, .4f);                       // links pass their swing on: light damping would grow along the chain
    if (robot == "ronin" && b[i].name.starts_with("x_sode")) { s.hz = 3.3f; s.damping = .42f; s.limit = chain ? .22f : .46f; }      // three laced strips: they clap against the arm, they do not fly like flags
    if (b[i].name.starts_with("x_cape") && robot == "anubis") {      // a softer hinge from link to link: the swing runs down the strip and dies there
      const int last = chain ? simOf_[size_t(b[i].parent)] : -1; const float link = last < 0 ? 0 : sim_[size_t(last)].open + 1; s.trunk = last < 0 ? b[i].parent : sim_[size_t(last)].trunk;
      s.open = link; s.hz = 2.9f - .28f * link; s.damping = .40f; s.limit = .46f + .07f * link; s.up = glm::transpose(mat3(rest[size_t(s.trunk)])) * vec3(0, 1, 0);
    }
    if (robot == "titan") {      // crates of fifty kilos rock late and long, and the tow chain on the rear one hangs by its weight alone
      if (kind == Kind::Armour) { s.hz = 4.6f; s.damping = .24f; s.limit = .085f; }
      if (b[i].name.starts_with("x_chain")) { s.hz = 1.5f; s.damping = chain ? .50f : .46f; s.gravity = 15; s.limit = 1.3f; }
    }
    simOf_[i] = int(sim_.size()); sim_.push_back(std::move(s));
  }
  for (auto& s : sim_) {
    std::string m = b[size_t(s.bone)].name; if (m.size() > 2 && !m.starts_with("x_antenna_") /* stay where they are seen: anim/turn.h */ && (m.ends_with("_L") || m.ends_with("_R"))) { m.back() = m.back() == 'L' ? 'R' : 'L'; int j = find(m); if (j >= 0) s.partner = simOf_[size_t(j)]; }
    // Parts are built onto the body: no capsule may push them out of their rest place.
    vec3 p = apply(rest[size_t(s.bone)], s.tip); for (auto& c : body_) { vec3 a = pos(rest[size_t(c.a)]), d = pos(rest[size_t(c.b)]) - a; float u = saturate(glm::dot(p - a, d) / std::max(1e-6f, glm::dot(d, d))); s.r.push_back(std::min(c.r, .94f * glm::distance(p, a + d * u))); }
  }
}
void Secondary::step(std::vector<mat4>& world, bool mirrored, float dt) {
  if (sim_.empty() || world.size() != parent_.size()) return; const size_t n = world.size();
  if (live_ && mirrored != mirrored_) { for (size_t i = 0; i < sim_.size(); i++) { int p = sim_[i].partner; if (p > int(i)) { std::swap(sim_[i].x, sim_[size_t(p)].x); std::swap(sim_[i].v, sim_[size_t(p)].v); std::swap(sim_[i].goal, sim_[size_t(p)].goal); std::swap(sim_[i].dir, sim_[size_t(p)].dir); } } prev_ = world; }   // the bones changed names, the parts stayed where they are
  mirrored_ = mirrored; local_.resize(n); now_ = world;
  for (size_t j = 0; j < n; j++) if (simOf_[j] >= 0 || below_[j]) local_[j] = glm::inverse(world[size_t(parent_[j])]) * world[j];
  if (!live_ || prev_.size() != n) { prev_ = world; for (auto& s : sim_) { s.x = s.goal = apply(world[size_t(s.bone)], s.tip); s.v = vec3(0); s.dir = glm::normalize(s.x - pos(world[size_t(s.bone)])); } live_ = true; dt = std::max(dt, 1e-3f); }
  if (vec3 d = pos(world[0]) - pos(prev_[0]); glm::length(d) > .7f) { for (auto& s : sim_) s.x += d, s.goal += d; for (auto& m : prev_) m[3] += vec4(d, 0); }   // placed anew, not moved
  dt = std::min(dt, 1 / 15.f); const int steps = dt > 0 ? std::max(1, int(std::ceil(dt * 120 - .01f))) : 0; const float h = steps ? dt / float(steps) : 0;
  bool moving = false; for (auto& c : body_) moving |= dt > 0 && glm::distance(pos(world[size_t(c.b)]), pos(prev_[size_t(c.b)])) > .4f * dt;
  for (int q = 1; q <= steps; q++) {
    const float u = float(q) / float(steps); auto body = [&](int j) { return prev_[size_t(j)] * (1 - u) + world[size_t(j)] * u; };
    for (size_t j = 0; j < n; j++) {
      const int si = simOf_[j]; if (si < 0 && !below_[j]) continue; int p = parent_[j]; mat4 M = (simOf_[size_t(p)] >= 0 || below_[size_t(p)] ? now_[size_t(p)] : body(p)) * local_[j];
      if (si >= 0) {
        // A soft link turns towards the direction its clip gives it in the world, not towards its parent's: the lag of eight links must not add up to a whip.
        if (sim_[size_t(si)].kind == Kind::Soft) { mat4 K = body(int(j)); K[3] = M[3]; M = K; }
        Bone& s = sim_[size_t(si)]; vec3 head = pos(M), goal = apply(M, s.tip), vg = (goal - s.goal) / h, dir = goal - head; float len = glm::length(dir), w = 2 * kPi * s.hz; s.goal = goal; if (len < 1e-5f) { now_[j] = M; continue; } dir /= len;
        if (s.kind == Kind::Soft) {      // a spring on the direction alone; the way of the link before it does not feed this one
          float stand = 0; const float most = 1.02f - .10f * s.open; if (s.trunk >= 0) stand = smooth((glm::normalize(mat3(body(s.trunk)) * s.up).y - .35f) / .40f);
          const vec3 drawn = dir; if (stand > 0) dir = hung(dir, stand, most);
          vec3 was = s.dir; s.v += (w * w * (dir - was) - 2 * s.damping * w * s.v) * h; vec3 d = held(glm::normalize(was + s.v * h), dir, head, len, s.limit);
          if (stand > 0) {      // never into his back or a leg
            vec3 x = head + hung(d, stand, most) * len; for (size_t c = 0; c < body_.size(); c++) { vec3 A = pos(body(body_[c].a)), D = pos(body(body_[c].b)) - A, o = x - (A + D * saturate(glm::dot(x - A, D) / std::max(1e-6f, glm::dot(D, D)))); float l = glm::length(o); if (l < s.r[c] && l > 1e-5f) x += o * ((s.r[c] - l) / l * stand); }
            if (vec3 e = x - head; glm::length(e) > 1e-5f) d = glm::normalize(e);
          }
          s.v = (d - was) / h; s.dir = d; s.x = head + d * len; mat3 R = glm::mat3_cast(anim::between(drawn, d)); for (int k = 0; k < 3; k++) M[k] = vec4(R * vec3(M[k]), 0); now_[j] = M; continue;
        }
        vec3 from = s.x; vec3 a = w * w * (goal - s.x) - 2 * s.damping * w * (s.v - vg) - vec3(0, s.gravity, 0); if (s.gravity > 0) a -= (s.kind == Kind::Cloth ? 1.6f : .8f) * s.v; s.v += a * h; vec3 x = s.x + s.v * h, free = x; const float most = std::max(glm::length(s.v), glm::length(vg));
        if (s.kind >= Kind::Hinge) for (size_t c = 0; c < body_.size(); c++) { vec3 A = pos(body(body_[c].a)), D = pos(body(body_[c].b)) - A; float t = saturate(glm::dot(x - A, D) / std::max(1e-6f, glm::dot(D, D))); vec3 o = x - (A + D * t); float l = glm::length(o); if (l < s.r[c] && l > 1e-5f) x += o * ((s.r[c] - l) / l); }
        vec3 d = x - head; float l = glm::length(d); d = l > 1e-5f ? d / l : dir; float c = glm::dot(d, dir), lim = std::cos(s.limit); if (c < lim) { vec3 side = d - dir * c; float sl = glm::length(side); d = sl > 1e-5f ? dir * lim + side * (std::sin(s.limit) / sl) : dir; }
        // Contacts on several sides must not chatter: the longer a still robot's part rubs, the smaller its steps.
        if (glm::distance(free, head + d * len) > .002f || (s.kind != Kind::Armour && head.y + d.y * len < .015f)) { s.rub = moving ? 0 : std::min(s.rub + 1, 400.f); if (vec3 e = glm::mix(s.dir, d, 1 / (1 + .12f * s.rub)); s.rub > 0 && glm::length(e) > .1f) d = glm::normalize(e); } else s.rub = std::max(0.f, s.rub - .5f);
        if (float y = (.015f - head.y) / len; s.kind != Kind::Armour && d.y < y) { y = std::min(y, 0.f); float flat = std::hypot(d.x, d.z), k = flat > 1e-4f ? std::sqrt(1 - y * y) / flat : 0; d = k > 0 ? vec3(d.x * k, y, d.z * k) : vec3(std::sqrt(1 - y * y), y, 0); }   // the floor is stronger than the joint's stop
        s.dir = d; s.x = head + d * len; s.v = (s.x - from) / h; if (glm::distance(free, s.x) > .002f) s.v *= .92f; if (float v = glm::length(s.v), top = std::min(25.f, most); v > top) s.v *= top / v;   // corrections may turn the speed, not add to it
        mat3 R = glm::mat3_cast(anim::between(dir, d)); mat4 O = M; for (int k = 0; k < 3; k++) O[k] = vec4(R * vec3(M[k]), 0); M = O;
      }
      now_[j] = M;
    }
  }
  if (!steps) for (size_t j = 0; j < n; j++) {                               // no time passes, but the pose may still change: keep the directions
    const int si = simOf_[j]; if (si < 0 && !below_[j]) continue; mat4 M = now_[size_t(parent_[j])] * local_[j]; if (si >= 0 && sim_[size_t(si)].kind == Kind::Soft) { mat4 K = world[j]; K[3] = M[3]; M = K; }
    if (si >= 0) { Bone& s = sim_[size_t(si)]; vec3 head = pos(M); s.goal = apply(M, s.tip); vec3 a = s.goal - head; float len = glm::length(a); if (len > 1e-5f) { if (s.kind == Kind::Soft) { vec3 want = a / len; if (s.trunk >= 0) want = hung(want, smooth((glm::normalize(mat3(world[size_t(s.trunk)]) * s.up).y - .35f) / .40f), 1.02f - .10f * s.open); s.dir = held(s.dir, want, head, len, s.limit); } mat3 R = glm::mat3_cast(anim::between(a / len, s.dir)); for (int k = 0; k < 3; k++) M[k] = vec4(R * vec3(M[k]), 0); s.x = head + s.dir * len; } }
    now_[j] = M;
  }
  prev_ = world;
  for (size_t j = 0; j < n; j++) if (simOf_[j] >= 0 || below_[j]) world[j] = now_[j];
}
}  // namespace kb::phys
