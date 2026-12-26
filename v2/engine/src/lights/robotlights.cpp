#include "lights/robotlights.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
namespace kb {
namespace {
enum Carrier { Core, Head, ArmL, ArmR, PadL, PadR };
struct Part { int robot; char kind; char bone[24]; vec3 pos, dir, color; float power, a, b, track; Carrier carrier; };
vec3 at(const Rows& m, vec3 p) { vec4 q(p, 1); return {glm::dot(m.r[0], q), glm::dot(m.r[1], q), glm::dot(m.r[2], q)}; }
vec3 along(const Rows& m, vec3 d) { return {glm::dot(vec3(m.r[0]), d), glm::dot(vec3(m.r[1]), d), glm::dot(vec3(m.r[2]), d)}; }

constexpr float kFacing = .22f, kTumble = 5.f;      // how far a beam may point at the camera (cosine), and how fast it follows while one of the two flies overhead

struct Lights : RobotLights {
  std::vector<Part> table; bool asked = false, got = false, calm_ = false;
  // Seconds since the last blow a robot took hard, since its beam died, and of the light of a blow.
  float shaken[2] = {9, 9}, dead[2] = {-1, -1}, burstAge = 9, sinceBurst = 9, lit = 0; vec3 burstPos{0}, burstColor{0}, dir[2] = {vec3(1, 0, 0), vec3(-1, 0, 0)}; float force[2] = {}, cover[2] = {}, shine[2] = {1, 1}, alone[2] = {}, won[2]{}, lift[2] = {1, 1}; bool fresh = true;
  bool wasBroken[2] = {};

  void load() override {
    if (asked) return; asked = true;
    static const char* const text =
#include "robotlights.txt"
    ;
    std::string s(text); size_t i = 0;
      while (i < s.size()) {
        size_t e = s.find('\n', i); if (e == std::string::npos) e = s.size(); std::string l = s.substr(i, e - i); i = e + 1; if (l.empty() || l[0] == '#') continue;
        Part p{}; char robot[24] = {}, kind[12] = {}, by[16] = "core"; vec3 &q = p.pos, &v = p.dir, &c = p.color; int used = 0;
        if (sscanf(l.c_str(), "%23s %11s %23s %f %f %f%n", robot, kind, p.bone, &q.x, &q.y, &q.z, &used) < 6) continue;
        const char* r = l.c_str() + used; p.kind = kind[0]; bool ok = false;
        if (p.kind == 'b') ok = sscanf(r, "%f %f %f %f %f %f %f %f %f %f %15s", &v.x, &v.y, &v.z, &c.x, &c.y, &c.z, &p.power, &p.a, &p.b, &p.track, by) == 11;
        if (p.kind == 'g') ok = sscanf(r, "%f %f %f %f %f %f %15s", &c.x, &c.y, &c.z, &p.power, &p.a, &p.b, by) == 7;
        if (p.kind == 'm') { ok = sscanf(r, "%f %f %f", &c.x, &c.y, &c.z) == 3; }      // pos: colour of the beam, color: of the last light
        if (p.kind == 'l') ok = sscanf(r, "%f %f %f %f %f", &c.x, &c.y, &c.z, &p.power, &p.a) == 5;
        p.robot = -1; for (int k = 0; k < 10; k++) if (!strcmp(robot, kFighterNames[k])) p.robot = k;
        static const char* const names[] = {"core", "head", "arm_L", "arm_R", "pauldron_L", "pauldron_R"}; for (int k = 0; k < 6; k++) if (!strcmp(by, names[k])) p.carrier = Carrier(k);
        if (ok && p.robot >= 0) table.push_back(p); else printf("robotlights.txt, not understood: %s\n", l.c_str());
      }
    got = true;
  }
  bool ready() const override { return got; }
  void reset() override { for (int i = 0; i < 2; i++) { shaken[i] = 9; dead[i] = -1; wasBroken[i] = false; shine[i] = 1; alone[i] = won[i] = 0; lift[i] = 1; } burstAge = sinceBurst = 9; lit = 0; burstColor = vec3(0); fresh = true; }
  void calm(bool on) override { calm_ = on; }

  static bool gone(const FightState& g, int i, Carrier c) {
    switch (c) {
      case Head: return g.parts[i].head >= 32; case ArmL: return g.wear[i].left >= 28; case ArmR: return g.wear[i].right >= 28;
      case PadL: return g.wear[i].left >= 13; case PadR: return g.wear[i].right >= 13; default: return g.bot[i].hp < 24 || (g.result && g.bot[i].hp <= 0);
    }
  }
  // Blue paint swallows a warm lamp. Then the lamp turns whiter and a little stronger, so that he is as easy to see as the other one.
  static vec3 suited(vec3 c, vec4 paint) {
    if (paint.w <= 0) return c; const vec3 Y(.2126f, .7152f, .0722f), P = vec3(paint); auto back = [&](vec3 x) { return glm::dot(x * P, Y) / std::max(glm::dot(x, Y), 1e-3f); };
    c = glm::mix(c, vec3(glm::dot(c, Y)), .55f * smooth((.40f - back(c)) / .30f)); return c * glm::clamp(.36f / std::max(back(c), 1e-3f), 1.f, 1.8f);
  }
  // Two dips after a hard blow, never more: together with the light of the blow itself this stays at three rises a second.
  float flicker(int i) const {
    float t = shaken[i]; if (t > .8f) return 1; if (calm_) return 1 - .35f * smooth(t / .15f) * (1 - smooth((t - .25f) / .5f));
    float k = std::min(1.f, force[i]); auto dip = [&](float a, float b, float c, float depth) { return depth * smooth((t - a) / .03f) * (1 - smooth((t - b) / c)); };
    return 1 - k * std::max(dip(0, .07f, .09f, .88f), dip(.30f, .36f, .22f, .30f));
  }
  void update(const FightFrame& f, const Fighter who[2], const std::vector<Rows> now[2], float strength, vec3 lo, vec3 hi, FrameInput& io) override {
    RobotLamps& L = io.lamps; L = {}; if (strength <= 0 || table.empty()) return; L.on = strength; const vec3 eye = io.camera.eye;
    // Two lamps of nearly the same colour cannot be told apart: then the second fighter gets the other pair of his robot.
    const Part* pair = nullptr; { vec3 c[2] = {vec3(0), vec3(0)}; for (auto& p : table) for (int i = 0; i < 2; i++) if (p.kind == 'b' && p.robot == who[i].id) c[i] = p.color / std::max(p.color.x + p.color.y + p.color.z, .01f);
      if (glm::length(c[0] - c[1]) < .16f) for (auto& p : table) if (p.kind == 'm' && p.robot == who[1].id) pair = &p; }
    const FightState& g = f.match.now; float dt = std::min(io.lampClock, .1f);
    for (int i = 0; i < 2; i++) shaken[i] += dt; burstAge += dt; sinceBurst += dt; lit *= std::exp(-dt / 1.1f);
    for (auto& e : f.events) {
      float s = e.strength;
      if (e.type == FightEvent::Hit || e.type == FightEvent::Slam || e.type == FightEvent::Ko || e.type == FightEvent::PartLost) if (s >= 1 && shaken[e.side] > 1.1f) { shaken[e.side] = 0; force[e.side] = std::min(1.f, .55f + .4f * (s - 1)); }
      if (e.type == FightEvent::Start || e.type == FightEvent::Jump || e.type == FightEvent::Land || e.type == FightEvent::Winner) continue;
      float k = e.type == FightEvent::Blocked ? .45f : e.type == FightEvent::Clash ? .8f : e.type == FightEvent::Slam ? .7f : .35f + .65f * std::min(s, 1.6f);
      if (sinceBurst < .42f && k <= .8f) continue; if (sinceBurst < .3f) continue;        // limits flashes
      k *= 1 - .92f * lit; lit = 1;      // a blow on its own lights the hall as ever, the next ones of the same second less: the wall must not flash with each of them
      sinceBurst = burstAge = 0; burstPos = vec3(e.pos.x, std::max(e.pos.y, .5f), e.pos.z + 1.05f); burstColor = (e.type == FightEvent::Blocked ? vec3(1, .86f, .62f) : e.type == FightEvent::Slam ? vec3(1, .74f, .48f) : vec3(1, .80f, .54f)) * k;
    }
    float life = calm_ ? .5f * std::exp(-burstAge / .30f) : std::exp(-burstAge / .16f) * smooth(burstAge / .012f + .5f);
    L.burst.pos = burstPos; L.burst.color = burstColor * (life > .01f ? 70 * strength * life : 0.f); L.burst.air = .35f;
    int glows = 0;
    for (int i = 0; i < 2; i++) {
      if (now[i].empty()) continue; auto& S = who[i].model->skeleton; const BotState &b = f.bot(i), &o = f.bot(1 - i); Act act = b.action(); float power = io.fighters[i].power, wob = flicker(i); bool beam = false;
      bool down = act == KO || act == Tripped || act == Thrown; vec3 foe(o.x, o.y + 1.3f, 0);      // his real body: he ducks, kneels, jumps, and the beam stays on him
      if (auto& T = who[1 - i].model->skeleton; !now[1 - i].empty()) { int c = T.find("spine_03"), h = T.find("hips"); if (h < 0) h = T.find("pelvis"); auto pos = [&](int j) { return at(now[1 - i][size_t(j)], vec3(T.joints[size_t(j)].bind[3])); }; if (c >= 0) foe = h >= 0 ? glm::mix(pos(h), pos(c), .85f) : pos(c); } const Part* other = i ? pair : nullptr;
      for (auto& p : table) {
        if (p.robot != who[i].id) continue; int j = S.find(p.bone); if (j < 0) j = S.find("spine_03"); if (j < 0) continue; const Rows& m = now[i][size_t(j)]; vec3 q = at(m, p.pos); bool broken = gone(g, i, p.carrier) || (p.kind == 'b' && gone(g, i, Core));
        if (p.kind == 'm') continue;
        if (p.kind == 'b') {
          // The lamp slides along the line of sight towards the camera: on the screen it stays in its glass, but it now shines a little from the front.
          // So it lights the side of the opponent that we see, and his shadow falls back into the hall and not out of the picture.
          vec3 real = q; { vec3 s = glm::normalize(eye - q); float front = std::max(0.f, s.z), gap = std::fabs(o.x - b.x); q += s * (front * front * std::min(2.f, std::max(.9f, .60f * gap)) * (1 - won[i])); }
          vec3 d = glm::normalize(along(m, p.dir)), to = foe - q; to.z -= .22f; to = glm::normalize(to);
          float hold = down ? 0 : p.track * smooth((glm::dot(d, to) + .35f) / .6f); vec3 want = glm::normalize(glm::mix(d, to, hold));
          // Straight into the camera a lamp fills the air of the whole picture: over the shoulder in a throw that was dark, white, dark within a third of a second. It may turn towards us a little and no further.
          { vec3 s = glm::normalize(eye - q); float over = glm::dot(want, s) - kFacing; if (over > 0) { want -= s * over; float n = glm::length(want); want = n > .2f ? want / n : glm::normalize(vec3(o.x >= b.x ? 1.f : -1.f, -.15f, -.1f)); } }
          bool thrown = act == Thrown || f.bot(1 - i).action() == Thrown;
          dir[i] = fresh ? want : glm::normalize(glm::mix(dir[i], want, 1 - std::exp(-dt * (thrown ? kTumble : 16.f)))); d = dir[i];      // the lamp has mass
          if (broken && !wasBroken[i]) dead[i] = 0; wasBroken[i] = broken; won[i] += ((act == Win ? 1.f : 0.f) - won[i]) * (1 - std::exp(-dt * 3)); float k = power * wob * (1 - .5f * won[i]);      // the winner looks down at the loser, softer
          float hide = 0; if (act == Block) for (const char* n : {"hand_L", "hand_R"}) if (int h = S.find(n); h >= 0) { vec3 v = at(now[i][size_t(h)], vec3(S.joints[size_t(h)].bind[3])) - real; hide = std::max(hide, 1 - smooth((glm::length(v) - .30f) / .25f)); }
          cover[i] += (hide - cover[i]) * (1 - std::exp(-dt * 14)); k *= 1 - .62f * cover[i];      // fists before the glass
          if (broken) { dead[i] += dt; float t = dead[i]; k *= calm_ ? 1 - smooth(t / .8f) : t < .10f ? .3f : t < .30f ? .75f * (1 - smooth((t - .10f) / .2f)) : t < .55f ? 0 : .35f * (1 - smooth((t - .55f) / .5f)); }
          beam = !broken; shine[i] = broken ? 0 : 1; auto& l = L.lamp[i]; l.pos = q; l.dir = d; l.color = suited(other ? other->pos : p.color, io.fighters[1 - i].paint) * (p.power * strength * k); // Near the opponent the reflector opens, so that all of him stays in the light.
          float open = hold * glm::degrees(std::atan(1.12f / std::max(.8f, glm::length(foe - q)))), wide = std::min(38.f, std::max(p.b, open)); l.cosInner = std::cos(glm::radians(p.a + (wide - p.b) * .6f)); l.cosOuter = std::cos(glm::radians(wide)); l.color *= std::sqrt(std::max(p.b, 8.f) / wide); l.color *= glm::clamp(.30f + .25f * glm::length(foe - q), .55f, 1.f);      // very near it would burn his chest white
          // Bounced light: where the beam lands, that spot becomes a soft lamp of its own.
          if (k > .02f && io.lights.size() < 10) {
            float t = 30; for (int a = 0; a < 3; a++) if (std::fabs(d[a]) > 1e-3f) { float w = ((d[a] > 0 ? hi[a] : lo[a]) - q[a]) / d[a]; if (w > 0) t = std::min(t, w); }
            vec3 body = foe - q; float s = glm::dot(body, d), off = glm::length(body - d * s); bool robot = s > 0 && s < t && off < .30f + s * .12f; if (robot) t = std::max(.3f, s - .45f); else t = std::max(.5f, t - .7f);
            float omega = 6.283f * (1 - l.cosOuter); io.lights.push_back({q + d * t, robot ? 2.6f : 6.f, l.color * ((robot ? .022f : .016f) * omega * 9.f / ((t + l.back) * (t + l.back)) * (robot ? .55f : 1.f))});
          }
        } else if (p.kind == 'g') {
          float k = broken ? 0 : power * (.35f + .65f * wob); if (k <= 0) continue; vec3 c = p.color * (p.power * strength * k);
          if (io.lights.size() < 12) io.lights.push_back({q, p.a, c}); if (glows < 4) L.glow[glows++] = {q, p.b, c, .5f};
        } else {
          // The emergency light of a robot without lamp. The same small light comes up, weaker and in the colour of his lamp, on one whom no beam
          // reaches because the other lamp is out: nobody may become invisible by being the better one.
          alone[i] += ((shine[1 - i] <= 0 && beam ? 1.f : 0.f) - alone[i]) * (1 - std::exp(-dt * 6));
          float t = float(f.time) * 2.2f + float(i) * 2; float k = (dead[i] < 0 ? 0 : smooth((dead[i] - .12f) / .4f)) * (.78f + .22f * std::sin(t)) * (act == KO ? .5f : 1.f); vec3 c = (other ? other->color : p.color);
          if (beam) { k = .75f * alone[i]; c = other ? other->pos : p.color; for (auto& s : table) if (!other && s.robot == p.robot && s.kind == 'b') c = s.color; }
          c = suited(c, io.fighters[i].paint) * (p.power * strength * k);
          if (k > 0) { vec3 front = q + vec3(o.x > b.x ? .35f : -.35f, -.02f, .55f); io.lights.push_back({front, p.a, c});
            if (io.lights.size() < 13) io.lights.push_back({vec3(front.x, b.y + .55f, .62f), 1.5f, c * .40f});      /* and one for shins and feet */ if (glows < 4) L.glow[glows++] = {q, .07f, c, 1.6f}; }
        }
      }
    }
    // How much of the other lamp falls on his body: whom none reaches (thrown, lying, behind the beam) gets more of the weak neutral light. It comes slowly and never flickers.
    for (int i = 0; i < 2; i++) {
      if (now[i].empty()) continue; auto& S = who[i].model->skeleton; int c = S.find("spine_03"), h = S.find("hips"); if (c < 0) continue; auto& l = L.lamp[1 - i]; float seen = 0;
      for (int j : {c, h < 0 ? c : h}) { vec3 d = at(now[i][size_t(j)], vec3(S.joints[size_t(j)].bind[3])) - l.pos; float r = std::max(glm::length(d), .1f), x = (glm::dot(d / r, l.dir) - l.cosOuter) / std::max(l.cosInner - l.cosOuter, 1e-3f); seen += .5f * smooth(x) * smooth(glm::length(l.color) / 40.f); }
      Act act = f.bot(i).action(); float want = 1 + 1.6f * (1 - seen) + (act == Thrown || act == KO || act == Tripped ? 1.6f : f.bot(1 - i).action() == Thrown ? 1.2f : 0.f); lift[i] = fresh ? want : lift[i] + (want - lift[i]) * (1 - std::exp(-dt * (want > lift[i] ? 5.f : 2.5f))); L.lift[i] = lift[i] * strength;
    }
    fresh = false;
  }
};
}  // namespace
std::unique_ptr<RobotLights> makeRobotLights() { return std::make_unique<Lights>(); }
}  // namespace kb
