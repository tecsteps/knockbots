#include "fight/camera.h"
#include <algorithm>
namespace kb {
Reach reach[2];
namespace {
constexpr float kSide = .895f, kEdge = .90f;       // of the half picture: 5 % stay free at each side; the frame opens when somebody is this far out
constexpr float kSlide = .10f;                     // metres a tick (1/30 s)
constexpr float kNear = 6.45f;                     // what reaches up highest may stand half a metre nearer than the lane, 7 m away
constexpr float kSole = .12f, kFloor = .94f;       // the front boots stand this far below the lane, and this low in the picture at most
constexpr float kDeep = .985f, kApart = .06f;      // for fingers: down to the lower edge, and hardly wider with room between the two
constexpr float kHorn[10] = {.06f, .13f, 0, .12f, 0, .25f, 0, .14f, .05f, .19f};      // for fingers: antenna, feather, dish, ears and horns over the crown of the head (volt .. onyx) may go behind the strip
// On the floor as large as the screen allows; in a flight and in an overhead throw a calmer frame with air above, as for a screen without thumbs: kLoft is its largest size (phone, tablet, desktop).
constexpr float kLoft[3] = {5.6f, 4.9f, 4.65f}, kOpen = 20, kBack = 4.f;      // the pace of opening for a flight, from the take-off on, and of coming back in without haste
constexpr float kThumbs = .8f, kRoom = .84f, kLie = .40f;      // for fingers: how far the pair moves over to the middle between joystick and buttons (.9 large buttons right of it in ring/phone.css), room after a heavy blow, and for the one who lies there
constexpr float kGravity = .0085f, kLag = 7;       // of the rules; ticks the crane is behind its mark, so it aims that far ahead
// How much v is over the limit, eased in over the last stretch before it, so that the picture never stops with a jerk.
float over(float v, float limit, float ease) { float o = v - (limit - ease); return o <= 0 ? 0 : o - ease * (1 - std::exp(-o / ease)); }
}  // namespace
Camera v1View(float x, float y, float scale, float tilt, float yaw) {
  Camera c; c.target = vec3(x, y, 0); c.eye = vec3(x + 7 * std::sin(yaw), y + 7 * tilt, 7 * std::cos(yaw));
  c.fovy = 2 * std::atan(std::sqrt(1 + tilt * tilt) / scale); return c;
}
void FightCamera::view(float w, float h, bool touch) {
  const bool wide = w >= 1.15f * h, phone = wide && touch && h < 600; const float strip = phone ? 44.f : wide ? (h < 480 ? 56.f : 110.f) : .11f * h;      // the lower edge of the score strip: ui/app/style.css, ring/phone.css
  roof = std::clamp(1 - 2 * strip / h, .45f, .82f); most = !wide ? 6.f : phone ? 7.f : touch ? 5.6f : 4.95f; loft = !wide ? most : kLoft[phone ? 0 : touch ? 1 : 2];
  thumbs = wide && touch ? .9f * kThumbs * std::clamp(std::min((h - 74) / 2.12f, (w - 64) / 5), 58.f, 92.f) / w : 0;      // in half pictures
}
Camera FightCamera::update(const Match& m, float ratio, float dt, float sub) {
  auto &g = m.now; auto &p = g.bot[0], &c = g.bot[1];
  bool wide = ratio >= 1.15f, closing = g.result && g.result != 3; auto& winner = g.result == 2 ? c : p; float d = float(m.delay);
  float finish = closing ? smooth((p.frame - 25) / 68) : 0, reveal = finish * smooth((p.frame - 66) / 73), intro = d > 51 ? 1 : 0, sweep = d > 82 ? 0 : 1;  // three quiet shots with cuts: one robot, the other, the fight. No pan across the city.
  int shot = d > 82 ? 1 : d > 51 ? 2 : 0;
  float spotlight = p.x * (1 - sweep) + c.x * sweep;
  const BotState* tossed = p.action() == Thrown ? &p : c.action() == Thrown ? &c : nullptr; const BotState* special = p.action() == Signature ? &p : c.action() == Signature ? &c : nullptr;
  for (int i = 0; i < 2; i++) { const BotState& b = g.bot[i]; if (b.action() != Signature) began[i] = 0; else if (!began[i]) began[i] = b.face; }
  const float tf = tossed ? tossed->frame + sub * !m.frozen() : 0; const bool down = tossed && tf > 13;      // he comes down: the room above him is free at once
  const bool aloft = tossed || p.y > 0 || p.vy > 0 || c.y > 0 || c.vy > 0;
  const float mild = calm ? 0 : shakeScale;

  // ---- What the two are about to do. Whoever flies does so by the rules' own parabola, so the highest point and the landing place are known from the first tick on.
  float l = 9, r = -9, mid = 0, apex = 0, soon = 0, low = 9, under = 9, air = 0, way = 0, stoop = 0; int fly = 0; bool shove = false; Reach seenAt[2];
  for (int i = 0; i < 2; i++) {
    const BotState &b = g.bot[i], &o = g.bot[1 - i]; Reach& q = seenAt[i]; q = reach[i]; if (!q.known) q = {b.x - .9f, b.x + .9f, b.y + 2.f, true}; if (thumbs > 0 && !aloft) q.top -= kHorn[int(b.type) % 10]; const Act a = b.action();
    if (first) stand[i] = q.top - b.y; else if (b.y <= 0 && (a == Idle || a == Walk || a == Block)) stand[i] += (q.top - stand[i]) * (1 - std::exp(-dt * (q.top > stand[i] ? 9 : 3)));      // how tall he is: raised fists do not count, horns and ears do
    // where a push still carries him: the rules slow a slide by .84 a tick, so 5.25 times its speed is left
    // A heavy blow sends him metres away: the picture opens during the hit stop, not when he is at its edge.
    const bool shoved = a == Act::Hit || a == Block; const float push = std::clamp(b.x + b.vx * (shoved ? 5.25f : 3.f), -4.6f, 4.6f) - b.x, go = std::clamp(push, -.9f, .9f), out = shoved ? std::clamp(push, -3.f, 3.f) : go;
    l = std::min(l, q.left + std::min(0.f, out)); r = std::max(r, q.right + std::max(0.f, out)); mid += .5f * (b.x + (shoved ? out : go));
    q.top = std::min(q.top, b.y + stand[i] + .5f);      // nobody reaches higher than half a metre over his ears: a chain that whips for a tick does not move the picture
    shove |= shoved && std::fabs(push) > 1; float then = b.y, high = b.y;
    if (b.y > 0 || b.vy > 0) {
      const float v0 = std::sqrt(b.vy * b.vy + 2 * kGravity * b.y), rest = (b.vy + v0) / kGravity, all = 2 * v0 / kGravity, h = v0 * v0 / (2 * kGravity); const bool leap = a != Hit && a != Tripped && a != KO && b.action() != Thrown;
      const float t = std::min(kLag, rest); if (&b != tossed) { then = std::max(0.f, b.y + b.vy * t - .5f * kGravity * t * t); high = b.vy > 0 ? h : b.y; fly++; }      // from the top on the picture closes in with him
      const float arc = std::sin(kPi * saturate(1 - rest / all)) * saturate(h / .9f); air = std::max(air, arc);
      if (leap && !tossed) {
        const float land = std::clamp(b.x + b.vx * rest, -4.7f, 4.7f); l = std::min(l, land - .5f); r = std::max(r, land + .5f);      // the place where he comes down is in the picture before he is there
        const bool across = o.y <= .05f && (land - o.x) * (b.x - b.vx * (all - rest) - o.x) < 0;
        const float go2 = std::clamp(b.vx / .05f, -1.f, 1.f); way += arc * go2 * (across ? 1.f : a == Dive || a == AirJab ? .55f : .35f);
        stoop = std::max(stoop, 1 - saturate((all - rest) / 6));      // the knees bend before he is off: so does the camera
      }
      up[i] = leap && h > .3f;
    } else { if (up[i] && !first) landed = 0; up[i] = false; }
    if (b.y <= .05f && &b != tossed) under = std::min(under, q.top); const float own = b.y > .05f ? std::min(stand[i], 2.2f) : stand[i];      // up there his head counts: tips of wings may go behind the strip
    apex = std::max(apex, high + own); soon = std::max(soon, (&b == tossed ? q.top + std::clamp((b.y - m.prev.bot[i].y) * 5, -.9f, .7f) : then + own)); low = std::min(low, std::max(0.f, std::min(b.y, then)));
  }
  if (tossed) mid = lerp(mid, .5f * ((tossed == &p ? c.x : p.x) + g.landing), smooth(tf / 5) * (1 - smooth((tf - 30) / 6))) - g.throwDirection * (thumbs > 0 ? kLie : .16f) * smooth((tf - 14) / 8) * (1 - smooth((tf - 34) / 16));      // the camera is on its way to the place of the slam from the grip on, and gives the one who lies there more room than the one who stands
  if (fly == 2) way = 0; if (special) way *= .4f;      // a signature move turns the picture itself
  landed += dt * 60; if (first) left = l, right = r; auto keep = [&](float& v, float to, bool wider) { v += (to - v) * (1 - std::exp(-dt * (wider ? 20 : 4))); }; keep(left, l, l < left); keep(right, r, r > right);

  // ---- Blows
  if (g.event != seen) seen = g.event, kickWay = g.attacker ? c.face : p.face; else if (g.event == 0) kickWay = p.face;
  const float soft = first ? 1 : std::min(1.f, .4f + .6f * 3.92f / zoom.x);      // metres look larger from near: slides
  const float level = first ? 1 : std::min(1.f, 3.92f / zoom.x);      // and kicks: on the screen no larger than from afar, the slam under red trees counted as red flashes
  float direction = kickWay, age = float(m.age) + sub, slamAge = float(m.slamAge) + sub;
  // The kick of a blow: the picture jumps along with it and swings back, further with every step of the ladder. The slam goes down, a knockout is the largest.
  static constexpr struct { float x, zoom, roll; } kick[5] = {{.012f, 0, 0}, {.034f, .008f, .0010f}, {.066f, .020f, .0026f}, {.082f, .030f, .0034f}, {.110f, .045f, .0045f}};
  const bool hitKO = g.result && g.result != 3 && g.ticks; const auto& K = kick[hitKO ? 4 : g.kind == 1 ? 0 : blowStep(int(g.kind))]; const bool grip = int(g.kind) == Throw && !hitKO; const float fade = grip ? 0 : std::exp(-age / 4.2f) * (1 - smooth((age - 14) / 6)), swing = fade * std::cos(age * 1.15f);
  float force = closing && g.ticks ? 1 - smooth(p.frame / 32) : 0;
  const float last = closing && g.ticks ? smooth((p.frame + sub) / 4) * (1 - smooth((p.frame + sub - 14) / 20)) : 0;      // the blow that ends it: the picture goes in on the two within a few ticks, holds through the slow motion and lets go before it turns to the winner
  float drop = slamAge < 22 ? std::exp(-slamAge / 5.5f) * std::cos(slamAge * 1.35f) * .055f * level * shakeScale : 0, shake = slamAge < 22 ? 0 : K.x * level * swing * shakeScale;
  const float mid_air = !closing && !tossed && g.kind != 1 && age < 16 && std::max(p.y, c.y) > .35f ? 1 - smooth((age - 9) / 7) : 0;      // a hit in the air: nearer

  // ---- Size. Both from the soles to the tips of the ears, but no nearer than this screen wants it; with more room between them it gives way a little, long before they need it.
  const float gap = std::fabs(p.x - c.x), tall = std::max(stand[0], stand[1]); auto fit = [&](float from, float to, float bottom) { return kNear * (roof + bottom) / std::max(.8f, to - from); };
  float size = std::min(most, fit(-kSole, tall, thumbs > 0 ? kDeep : kFloor) * 1.07f /* standing, nobody's ears are half a metre nearer */) * (1 - (!wide ? 0.f : thumbs > 0 ? kApart : .14f) * smooth((gap - 1.3f) / 3.2f)); const float calmer = std::min(size, std::min(loft, fit(-kSole, tall, kFloor) * 1.07f) * (1 - (wide ? .14f : 0.f) * smooth((gap - 1.3f) / 3.2f)));
  // In a flight the camera does not run away: the feet of the one on the floor stay at the lower edge (only under the very tall ones they give way), so distance and landing place can be read, and the picture climbs with the other one.
  const float knee = fly == 2 ? low + .25f : std::min(-.04f + .55f * saturate((apex - 3.35f) / .8f), std::max(.2f, under - .95f)) /* who ducks or stoops is small: his head and chest count, not his size */; if (wide && fly && !tossed) size = std::min(fly == 2 ? calmer : size, std::max(fit(knee, apex, .97f), .62f * calmer));
  if (tossed) size = std::min(size, lerp(fit(0, 3.2f, .97f), tf > 11 ? calmer * .93f : size, 1 - smooth((tf - 1) / 9) + smooth((tf - 12) / 9)));      // wide only while he hangs overhead: the slam is seen from near
  size *= 1 + .055f * mid_air + (fly == 2 && !tossed ? .04f * air : 0); const float aim = seated ? seat + std::clamp(mid - seat, -.5f, .5f) : .5f * (left + right); size = std::min(size, 14 * ratio * kSide * (shove && wide ? (thumbs > 0 ? kRoom : .88f) : 1.f) /* a heavy blow gets room, thumbs lie at the sides */ / std::max(right - left, wide ? 1.9f * std::max((right - aim) / (1 + thumbs / kSide), (aim - left) / (1 - thumbs / kSide)) : 0.f));      // the middle slides slowly: as wide as it has to be from where the camera can be in time
  if (first) zoom.set(size); zoom.go(size, tossed ? (down ? 18 : 20) : size < zoom.x ? (shove ? 28 : fly ? kOpen : 17) : mid_air > 0 ? 18 : kBack /* back in without haste: two jumps in a row are one movement */, dt);

  // ---- Arm and angle
  const float turn = std::min(1.f, 4.1f / most);      // the nearer, the less it circles: the background sweeps by at the same pace
  const float bow = tossed ? g.throwDirection * .20f * turn * std::sin(kPi * smooth(tossed->frame / 36)) : special ? began[special == &c] * .225f * turn * std::sin(kPi * smooth(saturate(m.frame(special == &c, 0) / special->duration))) : 0;
  orbit.go(bow + (calm ? 0 : way * .15f), 24, dt); lean.go(way * .016f * mild, 18, dt); tilt.go(closing ? 0 : -(calm ? .04f : .08f) * air * (tossed ? 0 : 1), 14, dt);
  float yaw = intro * (sweep ? -.5f - .0022f * (82 - d) : .5f + .0022f * (112 - d)) + finish * winner.face * (.29f + .48f * std::sin(p.frame * .023f + (m.finishStyle ? .28f : -.24f))) + orbit.x + .024f * std::sin(m.time * .8f);
  if (first) focus.set(mid); focus.go(mid, 21, dt);
  float center = focus.x * (1 - intro - finish) + intro * spotlight + finish * winner.x + (wide ? reveal * ratio * .65f : 0) + force * ((g.kind == 7 ? m.slamX : g.ex) - focus.x) * .18f;
  float move = intro + finish; center += thumbs * ratio * 7 / std::max(zoom.x, .1f) * (1 - move);
  float scale = zoom.x * (1 + force * .085f + last * std::min(.19f, std::max(.05f, 5.9f / zoom.x - 1)) + std::fabs(bow == 0 ? 0 : orbit.x) * .085f) + zoom.x * shakeScale * (K.zoom * fade + (slamAge < 22 ? .035f * std::exp(-slamAge / 5) : 0)) + intro * (std::min(5.3f + .004f * (112 - d), ratio * 5.3f) - zoom.x) + finish * (std::min(wide ? (winner.type == 2 ? 4.13f : 4.54f) : 3.26f, ratio * 5.15f) - zoom.x);
  // The last word: whatever kick, orbit and delay do, nobody touches the edges of the picture or goes behind the strip. The two close shots, introduction and winner, have their own frame.
  const float hold = (1 - intro) * (1 - finish), sn = std::sin(yaw), cs = std::cos(yaw); const bool known = reach[0].known && reach[1].known; if (hold > 0 && known) {
    float a = std::min(reach[0].left, reach[1].left), b = std::max(reach[0].right, reach[1].right); auto side = [&](float x, float z) { x -= center; return (x * cs - z * sn) * scale / (ratio * (7 - x * sn - z * cs)); }; auto lo = [&] { return std::min(side(a, -.3f), side(a, .3f)); }; auto hi = [&] { return std::max(side(b, -.3f), side(b, .3f)); };
    if (float span = (hi() - lo()) * .5f; span > kSide) scale *= 1 + (kSide / span - 1) * hold;
    for (int k = 0; k < 3; k++) center += (over(hi(), kSide, .07f) - over(-lo(), kSide, .07f)) * ratio * 7 / scale * hold;
    // A picture that jumps sideways flashes: bright signs and robots change places. So it slides at most kSlide a tick, and what would then
    // stick out makes the frame wider for a moment instead.
    if (hold > .999f && !first && shown == shot && seated) { const float far_ = (wide ? kSlide * soft * (tossed ? 1.05f : shove ? 1.25f : 1.f) : .13f) * 30 * dt; center = seat + std::clamp(center - seat, -far_, far_); if (float far = std::max(hi(), -lo()); far > kEdge) scale *= kEdge / far; scale = std::min(scale, near_ * (1 + (down ? 3.f : last > 0 ? 7.f : 1.5f) * dt)); }      // out at once, back in slowly: 5 % a tick
    seat = center; near_ = scale; seated = hold > .999f;
  }
  // ---- Crane. It climbs as far as the highest one needs it and no further, so the floor stays in the picture as long as it can and is back before he lands.
  const float half = 7 / std::max(zoom.x, .1f), reachUp = ((wide ? roof : .76f) - (thumbs > 0 && !aloft ? .04f : .08f)) * kNear / 7 * half;
  const float rest = !wide ? 1.23f - 1.95f / std::max(zoom.x, .1f) : thumbs > 0 ? std::clamp(tall - reachUp, aloft ? .9f : 1.f, 1.23f) /* thumbs lie on the lower corners: as high as the strip allows */ : std::min(1.23f, kFloor * half - kSole), need = std::max(rest, soon - reachUp);
  const float ceiling = low + (fly == 2 ? .4f : tossed ? .6f : knee) + .97f * half; if (first) crane.set(need); crane.go(wide ? std::max(rest, std::min(need, ceiling)) : need, tossed ? (down ? 30 : 20) : 2 * 60 / kLag, dt);
  const float dip = mild * (landed < 14 ? -.050f * std::sin(kPi * smooth(landed / 14)) : 0) - mild * .035f * stoop * std::sin(kPi * stoop);
  float lift = crane.x; if (known) { float high = 0; for (int i = 0; i < 2; i++) high = std::max(high, &g.bot[i] == tossed && tf > 11 ? std::min(seenAt[i].top, g.bot[i].y + lerp(2.5f, 1.f, smooth((tf - 11) / 6))) /* he falls with his feet up: they may go behind the strip, the slam counts */ : seenAt[i].top); float more = over((high - lift) * scale / kNear, (wide ? roof : .76f) + .02f, .04f) * kNear / scale; if (wide && fly && !tossed && under < 9) more = std::min(more, std::max(0.f, std::min(knee, under - .95f) + .97f * half - lift));      // but never so far that the one on the floor loses his chest: wing tips may go behind the strip
    if (first) duck.set(more); lift += duck.go(more, 48, dt) * hold; }      // fists thrown up: the camera gives way, it does not hop
  float y = lift * (1 - finish) + (wide ? 1.26f : 1.19f - 2.95f / scale) * finish + .131f * intro - .10f * last * (1 - finish) + shake * .22f + drop + dip * hold;
  Camera o = v1View(center + shake * direction, y, scale, std::max((.49f - y) / 7, .15f + tilt.x * (1 - move) - .27f * move - .06f * force), yaw);
  o.roll = shakeScale * (last * direction * .014f + (slamAge < 22 ? 0 : -direction * K.roll * swing)) + lean.x * hold; o.cut = first || shot != shown; shown = shot; first = false; return o;
}
}  // namespace kb
