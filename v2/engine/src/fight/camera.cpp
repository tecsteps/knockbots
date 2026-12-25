#include "fight/camera.h"
#include <algorithm>
namespace kb {
Reach reach[2];
namespace {
constexpr float kSide = .895f, kStrip = .70f;      // of the half picture: 5 % stay free at each side, in landscape the upper 15 % belong to the score strip
constexpr float kSlide = .10f, kEdge = .90f;          // metres a tick (1/30 s); the frame opens when somebody is this far out
constexpr float kNear = 6.45f;                     // what reaches up highest may stand half a metre nearer than the lane, 7 m away
// How much v is over the limit, eased in over the last stretch before it, so that the picture never stops with a jerk.
float over(float v, float limit, float ease) { float o = v - (limit - ease); return o <= 0 ? 0 : o - ease * (1 - std::exp(-o / ease)); }
}  // namespace
Camera v1View(float x, float y, float scale, float tilt, float yaw) {
  Camera c; c.target = vec3(x, y, 0); c.eye = vec3(x + 7 * std::sin(yaw), y + 7 * tilt, 7 * std::cos(yaw));
  c.fovy = 2 * std::atan(std::sqrt(1 + tilt * tilt) / scale); return c;
}
Camera FightCamera::update(const Match& m, float ratio, float dt, float sub) {
  auto &g = m.now; auto &p = g.bot[0], &c = g.bot[1];
  bool wide = ratio >= 1.15f, closing = g.result && g.result != 3; auto& winner = g.result == 2 ? c : p; float d = float(m.delay);
  float finish = closing ? smooth((p.frame - 25) / 68) : 0, reveal = finish * smooth((p.frame - 66) / 73), intro = d > 51 ? 1 : 0, sweep = d > 82 ? 0 : 1;  // three quiet shots with cuts: one robot, the other, the fight. No pan across the city.
  int shot = d > 82 ? 1 : d > 51 ? 2 : 0;
  float spotlight = p.x * (1 - sweep) + c.x * sweep;
  const BotState* tossed = p.action() == Thrown ? &p : c.action() == Thrown ? &c : nullptr; const BotState* special = p.action() == Signature ? &p : c.action() == Signature ? &c : nullptr;
  for (int i = 0; i < 2; i++) { const BotState& b = g.bot[i]; if (b.action() != Signature) began[i] = 0; else if (!began[i]) began[i] = b.face; }
  float height = std::max(p.y, c.y), distance = std::fabs(p.x - c.x);
  float want = tossed ? g.throwDirection * .31f * std::sin(kPi * smooth(tossed->frame / 36)) : special ? began[special == &c] * .225f * std::sin(kPi * smooth(saturate(m.frame(special == &c, 0) / special->duration))) : 0;
  orbit += (want - orbit) * (1 - std::exp(-dt * 13));
  if (g.event != seen) seen = g.event, kickWay = g.attacker ? c.face : p.face; else if (g.event == 0) kickWay = p.face;
  float direction = kickWay, age = float(m.age) + sub, slamAge = float(m.slamAge) + sub;
  // The kick of a blow: the picture jumps along with it and swings back, further with every step of the ladder. The slam goes down, a knockout is the largest.
  static constexpr struct { float x, zoom, roll; } kick[5] = {{.012f, 0, 0}, {.034f, .008f, .0010f}, {.066f, .020f, .0026f}, {.082f, .030f, .0034f}, {.110f, .045f, .0045f}};
  const bool hitKO = g.result && g.result != 3 && g.ticks; const auto& K = kick[hitKO ? 4 : g.kind == 1 ? 0 : blowStep(int(g.kind))]; const bool grip = int(g.kind) == Throw && !hitKO; const float fade = grip ? 0 : std::exp(-age / 4.2f) * (1 - smooth((age - 14) / 6)), swing = fade * std::cos(age * 1.15f);
  float force = closing && g.ticks ? 1 - smooth(p.frame / 32) : 0;
  const float last = closing && g.ticks ? smooth((p.frame + sub) / 4) * (1 - smooth((p.frame + sub - 14) / 20)) : 0;      // the blow that ends it: the picture goes in on the two within a few ticks, holds through the slow motion and lets go before it turns to the winner
  float drop = slamAge < 22 ? std::exp(-slamAge / 5.5f) * std::cos(slamAge * 1.35f) * .125f * shakeScale : 0, shake = slamAge < 22 ? 0 : K.x * swing * shakeScale;
  float yaw = intro * (sweep ? -.5f - .0022f * (82 - d) : .5f + .0022f * (112 - d)) + finish * winner.face * (.29f + .48f * std::sin(p.frame * .023f + (m.finishStyle ? .28f : -.24f))) + orbit + .024f * std::sin(m.time * .8f);
  // Both bodies as they reach out, and where a push still carries them: the rules slow a slide by .84 a tick, so 5.25 times its speed is left. A jump is framed for its highest point from the first tick on.
  float l = 9, r = -9, t = 0, mid = 0;
  for (int i = 0; i < 2; i++) { const BotState& b = g.bot[i]; Reach q = reach[i]; if (!q.known) q = {b.x - .9f, b.x + .9f, b.y + 2.2f, true}; const Act a = b.action(); float go = std::clamp(b.vx * (a == Act::Hit || a == Block ? 5.25f : 3.f), -.9f, .9f), rise = b.vy > 0 ? std::min(b.vy * b.vy / .017f, 1.4f) : 0; l = std::min(l, q.left + std::min(0.f, go)); r = std::max(r, q.right + std::max(0.f, go)); t = std::max(t, q.top + rise); mid += .5f * (b.x + go); }
  const bool down = tossed && tossed->frame > 13;      // he comes down: the room above him is free at once
  if (first) left = l, right = r, top = t; auto keep = [&, down](float& v, float to, bool wider) { v += (to - v) * (1 - std::exp(-dt * (wider ? 20 : down ? 34 : 4))); }; keep(left, l, l < left); keep(right, r, r > right); keep(top, t, t > top);
  if (first) focusX = mid, pan = 0; { const float w = 21, off = focusX - mid, e = std::exp(-w * dt), q = (pan + w * off) * dt; pan = (pan - w * q) * e; focusX = mid + (off + q) * e; }      // a heavy head: it gathers speed and comes to rest, it never snaps
  float center = focusX * (1 - intro - finish) + intro * spotlight + finish * winner.x + (wide ? reveal * ratio * .65f : 0) + force * ((g.kind == 7 ? m.slamX : g.ex) - focusX) * .18f;
  float move = intro + finish, tf = tossed ? tossed->frame : 0;
  float airZoom = tossed ? 2.55f + 1.45f * (1 - smooth((tf - 1) / 9) + smooth((tf - 12) / 9)) + .05f * smooth((tf - 14) / 8) * (1 - smooth((tf - 27) / 15)) /* wide only while he hangs overhead: the slam is seen from near, then the picture gives way again */ : std::min(3.92f, 14 / (height + 2.3f));      // no further back than head and floor need
  float framing = std::min({tossed ? 4.f : 3.95f, 14 * ratio / (distance + 2.26f), airZoom, 14 * ratio * kSide / (right - left)}); if (wide && !closing) framing = std::min(framing, kNear * (kStrip + .80f) / top);      // from the soles to the tips of the ears
  if (first) zoom = framing; zoom += (framing - zoom) * (1 - std::exp(-dt * (down ? 30 : tossed ? 18 : 13)));
  float scale = zoom * (1 + force * .085f + last * .19f + std::fabs(orbit) * .085f) + zoom * shakeScale * (K.zoom * fade + (slamAge < 22 ? .035f * std::exp(-slamAge / 5) : 0)) + intro * (std::min(5.3f + .004f * (112 - d), ratio * 5.3f) - zoom) + finish * (std::min(wide ? (winner.type == 2 ? 4.13f : 4.54f) : 3.26f, ratio * 5.15f) - zoom);
  // The last word: whatever kick, orbit and delay do, nobody touches the edges of the picture or goes behind the strip. The two close shots, introduction and winner, have their own frame.
  const float hold = (1 - intro) * (1 - finish), sn = std::sin(yaw), cs = std::cos(yaw); if (hold > 0 && reach[0].known && reach[1].known) {
    float a = std::min(reach[0].left, reach[1].left), b = std::max(reach[0].right, reach[1].right); auto side = [&](float x, float z) { x -= center; return (x * cs - z * sn) * scale / (ratio * (7 - x * sn - z * cs)); }; auto lo = [&] { return std::min(side(a, -.3f), side(a, .3f)); }; auto hi = [&] { return std::max(side(b, -.3f), side(b, .3f)); };
    if (float span = (hi() - lo()) * .5f; span > kSide) scale *= 1 + (kSide / span - 1) * hold;
    for (int k = 0; k < 3; k++) center += (over(hi(), kSide, .07f) - over(-lo(), kSide, .07f)) * ratio * 7 / scale * hold;
    // A picture that jumps sideways flashes: bright signs and robots change places. So it slides at most kSlide a tick, and what would then
    // stick out makes the frame wider for a moment instead.
    if (hold > .999f && !first && shown == shot && seated) { const float most = (wide ? kSlide : .13f) * 30 * dt; center = seat + std::clamp(center - seat, -most, most); if (float far = std::max(hi(), -lo()); far > kEdge) scale *= kEdge / far; scale = std::min(scale, near_ * (1 + (down ? 5.5f : last > 0 ? 7.f : 1.5f) * dt)); }      // out at once, back in slowly: 5 % a tick
    seat = center; near_ = scale; seated = hold > .999f;
  }
  float lift = 1.23f - (ratio < 1 ? 1.95f / scale : 0) + height * (tossed ? .5f : .36f);
  if (reach[0].known && reach[1].known) { float high = std::max(reach[0].top, reach[1].top); lift += over((high - lift) * scale / kNear, wide ? kStrip : .76f, .06f) * kNear / scale * hold; if (wide && std::min(p.y, c.y) < .3f && !tossed) lift = std::min(lift, std::max(1.23f, 6.25f / scale)); if (wide && tossed) lift = std::min(lift, std::max(1.23f, 5.8f / scale)); }      // and who stands keeps his feet in the picture
  float y = lift * (1 - finish) + (wide ? 1.26f : 1.19f - 2.95f / scale) * finish + .131f * intro - .10f * last * (1 - finish) + shake * .22f + drop;
  Camera o = v1View(center + shake * direction, y, scale, std::max((.49f - y) / 7, .15f - .27f * move - .06f * force), yaw);
  o.roll = shakeScale * (last * direction * .014f + (slamAge < 22 ? 0 : -direction * K.roll * swing)); o.cut = first || shot != shown; shown = shot; first = false; return o;
}
}  // namespace kb
