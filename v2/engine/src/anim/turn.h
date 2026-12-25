// Turning round. The engine switches `face` within one tick and the root's reflection turns
// over with it. At that moment the pose is mirrored and turned by half a circle (flipPose),
// so nothing moves on the screen; from there eye and head, chest, hips and then the feet come
// round through the side that faces the camera. A layer on top of the clips: the blend below
// it goes on undisturbed. Same rules and numbers as v2/ui/app/turn.js. Times in engine ticks.
#pragma once
#include "anim/rig.h"
#include <algorithm>
#include <array>
namespace kb::anim {
// time: ticks from side to side. steps: 1 = both feet together, 2 = one after the other, 3 = with a small step in
// between. lift: how high a foot goes. hop: how high the body goes with one step. lead: how far head and chest run
// ahead of the hips. lean: into the turn. dip: the knees give. over: swing past the end and back. drag: how far the
// heavy fists stay behind.
struct TurnStyle { float time; int steps; float lift, hop, lead, lean, dip, over, drag; };
constexpr TurnStyle kTurns[10] = {
  {8.8f, 2, .11f, 0, 1, .16f, .085f, .20f, .8f},          // volt
  {6.5f, 2, .045f, 0, .6f, .03f, .045f, .05f, .25f},   // ronin
  {7.5f, 2, .035f, .03f, 1.1f, .04f, .015f, 0, .5f},   // halo
  {9, 2, .12f, 0, .8f, .18f, .110f, .14f, 1},          // titan
  {7, 2, .022f, 0, 1.3f, .14f, .070f, .06f, .7f},      // viper
  {6, 1, .05f, .13f, 1, .05f, .080f, .18f, .6f},       // echo
  {8.5f, 3, .055f, 0, .35f, .02f, .040f, .02f, .15f},  // frost
  {8.5f, 2, .045f, 0, .9f, .03f, .035f, 0, .4f},       // anubis
  {8.5f, 2, .10f, 0, .7f, -.06f, .095f, .20f, .9f},    // brass
  {7, 2, .08f, 0, 1.2f, .19f, .080f, .14f, .7f}};      // onyx

struct Turn {
  struct Now { float x, y; int face; float dt; bool air; float due; };   // due: ticks until the turn has to be over (a strike or a hit waits), < 0 = none
  struct FootPlan { vec3 p{0}; quat s{1, 0, 0, 0}; float dy = 0, pre = 0, post = 0, a = 0, b = 0, a2 = 0, b2 = 0; vec3 half{0}, q{0}; float y = 0; bool there = false, off = false; };
  bool on = false, has = false, measured = false, hurry = false, air = false; float t = 0, T = 1, rate = 1, calm = 1, big = 1, dy = 0, vy = 0, vx = 0, side = 0, dt0 = 1; int first = 0, order = -1; float wide = 0, since = 0; bool going = false, quick = false;   // quick: legs that would cross in two steps: the second foot is off the floor before the first one is down
  PoseData shown, before; std::vector<vec3> off, vel; vec3 dh{0}; quat s0{1, 0, 0, 0}; std::vector<int> solo; float slot = 0, slot0 = 0;                        // antennas are not alike left and right: they stay where they are seen and slide over behind the back
  FootPlan g[2]; Foot from[2], hang[2]; float hangT = 0, yNow = 0;   // hang: feet in the air, seen from the hips
  bool mine[2] = {}, held[2] = {}; float twist[2] = {};                  // read by Director::feet: this foot is led by the turn, it stands, turn of the knee

  static float S(float x) { x = saturate(x); return x * x * x * (x * (6 * x - 15) + 10); }
  static float W(float t, float a, float b) { return S((t - a) / std::max(.01f, b - a)); }
  static float way(float t, float a, float b) { return W(t, a + .2f * (b - a), b - .04f * (b - a)); }   // a foot is lifted before it leaves and is there before it stands
  static float bump(float t, float a, float b) { float s = std::sin(kPi * saturate((t - a) / std::max(.01f, b - a))); return s * s; }
  static float fade(float t, float T) { float k = 1 - t / T; return t < T ? t * k * k * k : 0; }
  static float soft(float x, float m) { return m * std::tanh(x / m); }
  static float wrap(float a) { return a - 2 * kPi * std::round(a / (2 * kPi)); }
  static float back(float d) { d = wrap(d); return d > .35f * kPi ? d - 2 * kPi : d; }   // the long way if need be: always past the camera
  static float yaw(quat q) { return wrap(2 * std::atan2(q.y, q.w)); }
  static quat ry(float a) { return glm::angleAxis(a, vec3(0, 1, 0)); }
  static vec3 most(vec3 v, float m) { float l = glm::length(v); return l > m ? v * (m / l) : v; }
  static vec2 part(const std::string& n) {                                // part of the time in which a joint goes from the old stance to the new one
    auto is = [&](std::initializer_list<const char*> l) { for (auto s : l) if (n.starts_with(s)) return true; return false; };
    return is({"neck", "head", "jaw", "x_"}) ? vec2(0, .62f) : is({"spine", "clavicle", "pauldron"}) ? vec2(.04f, .78f) : is({"upperarm", "forearm"}) ? vec2(.2f, 1.12f) : is({"thigh", "shin", "foot", "toe", "kneecap", "hips"}) ? vec2(.05f, .9f) : vec2(.25f, 1.15f);
  }
  static quat axes(const Rig& r, quat q) { quat h = r.restR[size_t(r.id[Hips])]; return glm::normalize(h * q * glm::conjugate(h)); }   // hips joint to model axes
  void reset() { on = has = false; slot = 0; mine[0] = mine[1] = false; }
  // The pose as drawn, turn included; the next flip starts from it.
  void keep(const PoseData& P, float ticks) { before = has ? std::move(shown) : P; shown = P; has = true; if (ticks > 0) dt0 = ticks; }
  static Foot drawn(const Solve& s, int f, float x, float y, float face) { vec3 p = s.at(ToeL + f * kSide); return {{x + face * p.x, y + p.y, p.z}, s.delta(FootL + f * kSide)}; }

  void hangFrom(vec3 hips, float y, const Foot f[2], float at) { for (int i = 0; i < 2; i++) hang[i] = {ry(-y) * (f[i].ball - hips), ry(-y) * f[i].rot}; hangT = at; }

  // last: the body as solved for the last picture, which stood at x, y and looked to `face`.
  void begin(const Rig& r, const Solve& last, float x, float y, float face, float nowX, bool inAir) {
    PoseData L = before; flipPose(r, shown); flipPose(r, L); float dt = std::max(.2f, dt0); size_t n = shown.q.size(), h = size_t(r.id[Hips]); vel.assign(n, vec3(0)); off.assign(n, vec3(0));
    for (size_t i = 0; i < n; i++) if (i != h) vel[i] = most(log(shown.q[i] * glm::conjugate(L.q[i])) / dt, .25f);
    solo.clear(); for (size_t i = 0; i < n; i++) if (r.bones[i].name.starts_with("x_antenna_") && r.mirror[i] != int(i)) solo.push_back(int(i)), vel[i] = vec3(0);
    slot0 = slot = 1 - slot; vy = std::clamp(wrap(yaw(axes(r, shown.q[h])) - yaw(axes(r, L.q[h]))) / dt, -.5f, .5f); vx = std::clamp((nowX - x) / dt, -.2f, .2f);
    const quat half(0, 0, 1, 0); for (int f = 0; f < 2; f++) { from[f] = drawn(last, 1 - f, x, y, face); quat q = from[f].rot; from[f].rot = half * quat(q.w, -q.x, -q.y, q.z); }
    { vec3 hp = last.at(Hips); Foot m[2]; for (int f = 0; f < 2; f++) { vec3 q = last.at(ToeL + (1 - f) * kSide); m[f] = {{-q.x, q.y, q.z}, from[f].rot}; } hangFrom({-hp.x, hp.y, hp.z}, yaw(axes(r, shown.q[h])), m, 0); }
    on = true; order = -1; wide = 0; going = quick = false; measured = hurry = false; t = 0; rate = calm = 1; side = 0; air = inAir;
  }
  // A foot on its way, in model axes from below the hips: round them in the direction of the turn, on its own side, and out to its new place.
  static vec3 round(int f, vec3 from, float y0, vec3 to, float y1, float c, float wide) { return ry(lerp(y0, y1, c)) * (glm::mix(ry(-y0) * from, ry(-y1) * to, c) + vec3(0, 0, (f ? 1.f : -1.f) * wide * bump(c, 0, 1))); }
  static float apart(vec3 a, vec3 b, vec3 c, vec3 d) { float e = 9; for (int i = 0; i <= 4; i++) for (int j = 0; j <= 4; j++) e = std::min(e, glm::distance(glm::mix(a, b, float(i) / 4), glm::mix(c, d, float(j) / 4))); return e; }
  // The walk after a turn may go on at any frame, with either foot first and more or less wide a step. Tried out on two stick legs: the way
  // on which they keep clear of each other. walk: the balls of the feet in every frame; v: way ahead per tick; pace: frames per tick. After begin().
  float stride(const Rig& r, const TurnStyle& k, const std::vector<std::array<vec3, 2>>& walk, float x, float y, float face, float v, float pace) {
    const int n = int(walk.size()); const float size = r.hipHeight / .9f, T = k.time, room = .24f * size; float best = -1e9f, at = 0; if (!n) return 0; going = true;
    vec3 now[2]; for (int f = 0; f < 2; f++) now[f] = {(from[f].ball.x - x) * face, from[f].ball.y - y, from[f].ball.z};
    auto yawAt = [&](float q) { return -kPi * (1 - W(q / T, .06f + .05f * k.lead, 1)); };
    for (int one = 0; one < 2; one++) for (int f = 0; f < n; f++) for (float w : {0.f, .16f, .32f}) for (int fast = 0; fast < (k.steps == 1 ? 1 : 2); fast++) {
      const float times[2][2] = {{(k.steps == 1 ? .14f : fast ? .06f : .04f) * T, (k.steps == 1 ? .86f : fast ? .64f : .54f) * T}, {(k.steps == 1 ? .18f : fast ? .22f : .46f) * T, (k.steps == 1 ? .92f : fast ? .84f : .98f) * T}};
      float close = 9, air = 0, dist = 0; for (float q = .5f; q < T + 1; q += .5f) {
        vec3 foot[2], heel[2], knee[2]; const float yq = yawAt(q); auto& z = walk[size_t(f + int(q * pace + .5f)) % size_t(n)];
        for (int i = 0; i < 2; i++) {
          const float *g = times[i == one ? 0 : 1], c = way(q, g[0], g[1]); vec3 a = now[i] - vec3(v * std::min(q, g[0]), 0, 0); a.y = lerp(a.y, std::min(a.y, r.ballHeight), W(q, 0, .22f * T)); foot[i] = c > 0 ? round(i, a, yawAt(g[0]), z[size_t(i)], 0, c, w * size) : a; foot[i].y += k.lift * size * bump(q, g[0], g[1]);
          if (q >= g[1] && q < g[1] + .5f) air += std::max(0.f, z[size_t(i)].y - r.ballHeight), dist += glm::distance(a, z[size_t(i)]);
          vec3 hip = ry(yq) * vec3(0, 0, (i ? .1f : -.1f) * size); hip.y = r.hipHeight * .92f; const float turned = -kPi * (1 - W(q, g[0] - g[0] * (i == one ? 1.f : .5f), g[1])); heel[i] = foot[i] + ry(turned) * (r.restT[size_t(r.id[FootL + i * kSide])] - r.restT[size_t(r.id[ToeL + i * kSide])]);
          knee[i] = glm::mix(hip, heel[i], .5f) + ry(lerp(yq, turned, .5f)) * vec3(.2f * size, 0, 0);
        }
        close = std::min(close, std::min({apart(knee[0], heel[0], knee[1], heel[1]), apart(foot[0], heel[0], foot[1], heel[1]), apart(knee[0], heel[0], foot[1], heel[1]), apart(foot[0], heel[0], knee[1], heel[1])}));
      }
      if (float s = 4 * std::min(close, room) - 2 * air - .1f * dist - .2f * w * size - .25f * size * float(fast); s > best) best = s, quick = fast, at = float(f), order = one, wide = w * size;
    }
    return at;
  }
  void plan(const Rig& r, const TurnStyle& k, const PoseData& Z, const Now& o, float at) {   // when each foot goes, from where it is drawn now
    since = at; const float L = std::max(T - at, 2.5f), size = r.hipHeight / .9f; auto set = [&](FootPlan& p, float a, float b) { p.a = at + a * L; p.b = p.b2 = at + b * L; p.a2 = 1e9f; };
    if (k.steps == 1) set(g[0], .14f, .86f), set(g[1], .18f, .92f); else if (quick) set(g[0], .06f, .64f), set(g[1], .22f, .84f); else if (k.steps == 3 && !going) {   // no time for the small one in between on the move
      set(g[0], .02f, .38f); g[0].a2 = at + .66f * L; g[0].b2 = at + .98f * L; set(g[1], .32f, .72f); } else if (going) set(g[0], .04f, .54f), set(g[1], .46f, .98f); else set(g[0], .10f, .56f), set(g[1], .50f, .98f);   // from a stand: the first foot waits until the weight has left it
    // The front foot opens the turn, unless it would come down on the other one, as in a walk backwards: then the rear foot goes first.
    vec3 to[2]; float go = std::clamp(vx * L * .5f, -.4f, .4f); for (int f = 0; f < 2; f++) to[f] = world(o, Z.foot[f].ball); auto apart = [&](int f) { return std::hypot(to[f].x + go - from[1 - f].ball.x, to[f].z - from[1 - f].ball.z); };
    first = apart(0) < .32f * size && apart(1) > apart(0) ? 1 : 0; if (order >= 0) first = order; order = -1; if (first) std::swap(g[0], g[1]);
    for (int f = 0; f < 2; f++) { FootPlan& p = g[f]; float y = yaw(from[f].rot); p.p = from[f].ball; p.s = ry(-y) * from[f].rot; p.dy = back(y - yaw(Z.foot[f].rot)); p.pre = (p.a - at) * (f == first ? 1.f : .5f); p.post = f == first ? .1f * L : .2f; p.there = p.off = false; }
  }
  static vec3 world(const Now& o, vec3 m) { return {o.x + float(o.face) * m.x, o.y + m.y, m.z}; }

  // P: the new stance as the clips have it; comes back as it is to be drawn. last: as in begin(), of the picture before this one.
  void apply(const Rig& r, const TurnStyle& k, PoseData& P, const Now& o, const Solve& last, float lastX, float lastY) {
    mine[0] = mine[1] = false; if (!on) return; const size_t h = size_t(r.id[Hips]); const PoseData Z = P; const float size = r.hipHeight / .9f; const quat RT = axes(r, Z.q[h]); const float yT = yaw(RT);
    if (!measured) {
      measured = true; quat A = axes(r, shown.q[h]); float y0 = yaw(A); dy = back(y0 - yT); s0 = ry(-y0) * A; dh = shown.hips - Z.hips; for (size_t i = 0; i < off.size(); i++) if (i != h) off[i] = log(shown.q[i] * glm::conjugate(Z.q[i]));
      for (int i : solo) off[size_t(i)] = vec3(0);
      big = std::clamp(std::fabs(dy) / 2, 0.f, 1.f); T = k.time * lerp(.45f, 1, big); plan(r, k, Z, o, 0);
    }
    const float left = T - t; if (o.due >= 0 && left > 0) rate = std::max({1.f, rate, left / std::max(.25f, o.due)}), hurry = true; if (hurry) calm = std::max(0.f, calm - o.dt * .6f);
    t += o.dt * (left > 0 ? rate : 1); if (t >= T + 6) { on = false; slot = 0; air = o.air; return; }
    const float u = t / T; slot = slot0 * (1 - W(u, .15f, .85f)); for (size_t i = 0; i < P.q.size(); i++) if (i != h) { vec2 w = part(r.bones[i].name); float z = 1 - W(u, w.x, lerp(std::min(w.y, 1.f), w.y, calm)); if (vec3 v = off[i] * z + vel[i] * fade(t, 4 / rate); v != vec3(0)) P.q[i] = glm::normalize(exp(v) * Z.q[i]); }
    // Hips: turn and tilt apart from each other.
    const float own = going || k.steps == 1 ? 0 : calm /* time for the parts to go one after the other; none on the move or when a strike waits */, pH = W(u, .06f + .05f * k.lead + own * (.03f + .05f * k.lead), 1), pC = W(u, .05f, 1 - (.17f + .05f * own) * k.lead), pN = W(u, 0, 1 - (.36f + .05f * own) * k.lead), late = bump(t, T * .78f, T + 3.8f) * calm * big * k.over, after = bump(t, T * .86f, T + 5.6f) * calm * big * k.over;   // the hips brake first, the chest swings past them and comes back last
    const float extra = dy * (1 - pH) + vy * fade(t, 4 / rate) + late * .6f, yH = yT + extra, mid = bump(u, 0, 1) * big, end = std::max(g[0].b2, g[1].b2), near = std::min(g[0].b2, g[1].b2);
    const quat tilt = glm::slerp(ry(-yT) * RT, glm::dot(ry(-yT) * RT, s0) < 0 ? -s0 : s0, 1 - W(u, .05f, .9f)); float sway = 0, down = 0;
    if (!air) {
      auto onto = [&](const FootPlan& p) { float n = p.b - p.a, s = std::max(since, p.a - .22f * n); return bump(t, s, p.b - .16f * n); };   // onto the foot that stands, before the other one leaves
      if (k.steps > 1) sway = (onto(g[1]) - onto(g[0])) * (going ? .125f : .185f) * big;
      down = k.dip * big * (bump(t, -.12f * T, .5f * T) * (t < .19f * T ? W(t, 0, .19f * T) : 1) + .45f * mid + calm * ((k.steps > 1 ? .6f * bump(t, near - .6f, near + 1.5f) : 0) + 2.1f * bump(t, end - 1.7f, end + 1.7f) - .15f * bump(t, end + 1.6f, end + 4))) - k.hop * bump(t, g[0].a, g[0].b) * big;
    }
    P.hips = Z.hips + dh * (1 - W(u, .05f, .95f)) + vec3(sway, -down, 0) * size;
    { quat rest = r.restR[h], w = glm::angleAxis(-k.lean * .5f * mid, ry(yH) * vec3(0, 0, 1)) * ry(yH) * tilt; P.q[h] = glm::normalize(glm::conjugate(rest) * w * rest); }
    Solve s; s.begin(r, P); const float cE = soft(-dy * (pC - pH), .62f + .10f * own) + after * 1.5f, nE = soft(-dy * (pN - pC), .80f) - after * 1.3f;
    for (int j : {Spine1, Spine2, Spine3}) s.turn(r.id[j], ry(cE / 3) * glm::angleAxis(-k.lean * .3f * mid, ry(yH + cE) * vec3(0, 0, 1)));
    s.turn(r.id[Neck], ry(nE * .4f)); s.turn(r.id[Head], ry(nE * .6f));
    if (float slow = soft(dy * (pC - W(u - 1.4f / T, .05f, 1 - (.17f + .05f * own) * k.lead)) * k.drag, .5f) * calm; std::fabs(slow) > .001f) for (int j : {UpperarmL, UpperarmR}) s.turn(r.id[j], ry(slow));
    cross(r, s, size, W(u, 0, .3f) * (1 - W(u, .8f, 1))); P.q = s.q;
    // Feet: they stand, turn on the ball, step.
    if (air != o.air) { if (!o.air) { for (int f = 0; f < 2; f++) from[f] = drawn(last, f, lastX, lastY, float(o.face)); plan(r, k, Z, o, t); } else { Foot m[2]; for (int f = 0; f < 2; f++) m[f] = {last.at(ToeL + f * kSide), last.delta(FootL + f * kSide)}; hangFrom(last.at(Hips), yNow, m, t); } air = o.air; }
    yNow = yH;
    if (air) {                                                             // the feet hang from the hips and come round with them, knees clear of each other
      vec3 hz = r.restT[h] + Z.hips, hp = r.restT[h] + P.hips; float c = W(t, hangT + .05f * T, std::max(hangT + 2.f, .95f * T)); for (int f = 0; f < 2; f++) { Foot want{ry(-yT) * (Z.foot[f].ball - hz), ry(-yT) * Z.foot[f].rot}; vec3 q = glm::mix(hang[f].ball, want.ball, c); q.z += (f ? .11f : -.11f) * size * bump(c, 0, 1) * big;
        P.foot[f] = {hp + ry(yH) * q, glm::normalize(ry(yH) * nlerp(hang[f].rot, want.rot, c))}; twist[f] = 0; mine[f] = t < T; held[f] = false; }
      return;
    }
    float up[2], e[2]; vec3 p[2]; const vec3 hip = r.restT[h] + P.hips;
    for (int f = 0; f < 2; f++) {
      FootPlan& G = g[f]; const bool more = G.a2 < 1e8f; vec3 wT = world(o, Z.foot[f].ball); if (more && t >= G.b && !G.there) G.there = true, G.half = glm::mix(G.p, wT, .6f); float c = more ? .6f * way(t, G.a, G.b) + .4f * way(t, G.a2, G.b2) : way(t, G.a, G.b), far = saturate(glm::distance(G.p, wT) / .25f + std::fabs(G.dy) / 2);
      p[f] = G.there ? glm::mix(G.half, wT, way(t, G.a2, G.b2)) : glm::mix(G.p, wT, c); const float floor = o.y + Z.foot[f].ball.y;
      if (!G.off) p[f].y = G.p.y + (std::min(G.p.y, floor) - G.p.y) * W(t, 0, .22f * T);   // caught in the air: down first, then round
      if (c > 0 && !G.there) {                                          // round the hips in the direction of the turn, on its own side, from where it left the floor to its new place
        if (!G.off) G.off = true, G.y = yH, G.q = vec3((G.p.x - o.x) * float(o.face), p[f].y - o.y, G.p.z) - hip; vec3 to = vec3((wT.x - o.x) * float(o.face), wT.y - o.y, wT.z) - hip; p[f] = world(o, hip + round(f, G.q, G.y, to, yT, c, wide)); }
      up[f] = (bump(t, G.a, G.b) + (more ? .6f * bump(t, G.a2, G.b2) : 0)) * far; p[f].y += (k.lift + k.hop * .9f) * up[f] * size; float yF = yaw(Z.foot[f].rot); e[f] = G.dy * (1 - W(t, G.a - G.pre, G.b2 + G.post)); quat q = ry(-yF) * Z.foot[f].rot;
      P.foot[f].rot = glm::normalize(ry(yF + e[f]) * glm::angleAxis(-.34f * bump(t, G.a - G.pre - .4f, G.b + .2f) * far, vec3(0, 0, 1)) * glm::slerp(q, glm::dot(q, G.s) < 0 ? -G.s : G.s, 1 - c)); mine[f] = t < G.b2; held[f] = t <= G.a || (t >= G.b && t <= G.a2); up[f] = std::min(1.f, up[f] * 2); twist[f] = .5f * (e[f] - extra) + (going ? (f ? -.3f : .3f) * mid : 0);
    }
    for (int f = 0; f < 2; f++) if (mine[f]) P.foot[f].ball = vec3((p[f].x - o.x) * float(o.face), p[f].y - o.y, p[f].z);
  }
  // How far antenna i (or a part on it) is away from its own place, in model axes.
  vec3 aside(const Rig& r, const Solve& s, int i) const {
    if (slot > 0) for (int d = 0; i >= 0 && d < 6; d++, i = r.bones[size_t(i)].parent) for (int a : solo) if (a == i) return glm::mat3_cast(s.R[size_t(r.bones[size_t(i)].parent)]) * (r.bones[size_t(r.mirror[size_t(i)])].t - r.bones[size_t(i)].t) * slot;
    return vec3(0);
  }
  void cross(const Rig& r, Solve& s, float size, float w0) {               // forearms that would run into each other: one goes over, one under
    if (w0 <= 0) return; vec3 L = s.at(HandL), R = s.at(HandR), l = s.at(ForearmL), q = s.at(ForearmR); float d = 9; for (int a = 0; a <= 4; a++) for (int b = 0; b <= 4; b++) { vec3 x = glm::mix(l, L, float(a) / 4) - glm::mix(q, R, float(b) / 4); d = std::min(d, std::hypot(x.x, x.z)); }
    float w = 1 - S((d / size - .12f) / .26f); if (w <= 0) { side = 0; return; } float v = (R.y + q.y - L.y - l.y) / 2; if (side == 0) side = v < 0 ? -1.f : 1.f; float h = std::max(0.f, .27f * size * w - v * side) / 2 * w0; if (h < .001f) return;
    for (int f = 0; f < 2; f++) { vec3 a = s.at(HandL + f * kSide) - s.at(UpperarmL + f * kSide); float flat = std::hypot(a.x, a.z); if (flat < 1e-3f) continue; s.turn(r.id[UpperarmL + f * kSide], glm::angleAxis((f ? side : -side) * std::min(.7f, h / std::max(.25f, flat)), glm::normalize(glm::cross(a, vec3(0, 1, 0))))); }
  }
};
}  // namespace kb::anim
