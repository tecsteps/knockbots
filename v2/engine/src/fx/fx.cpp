// Turns match events and move frames into bursts. Rules:
// - Nothing is triggered by a guess: hits come from FightEvent, moves from the
//   action and frame of the confirmed state.
// - Every random choice is hashed from a tick or an event, so a replay looks the same.
// - Persistent bursts live in `live`; what is attached to a body is rebuilt
//   every frame in `now_`.
#include "fx/module.h"
#include "fx/draw.h"
#include "life/life.h"
#include "fx/moves.h"
#include "fx/sig.h"
#include <emscripten/emscripten.h>
#include <algorithm>
#include <cstring>
namespace kb {
namespace {
using namespace fx;
struct Options { float flash = 1, warp = 1, density = 1; } options;   // accessibility and quality sliders
float hash(uint32_t a, uint32_t b = 0, uint32_t c = 0) { uint32_t h = a * 0x9E3779B1u ^ (b + 0x7F4A7C15u) * 0x85EBCA6Bu ^ (c + 0x165667B1u) * 0xC2B2AE35u; h ^= h >> 15; h *= 0x2C1B3C6Du; h ^= h >> 12; h *= 0x297A2D39u; h ^= h >> 15; return float(h >> 8) / 16777216.f; }
vec3 srgb(uint32_t c) { auto f = [](uint32_t v) { float x = float(v & 255) / 255; return x <= .04045f ? x / 12.92f : std::pow((x + .055f) / 1.055f, 2.4f); }; return {f(c >> 16), f(c >> 8), f(c)}; }
// Per robot: chips that fly off, colour of its own light, tint of the sparks its blows strike, and the element that heavy blows leave behind.
enum Element { Current, Cinder, Air, Rock, Venom, Sound, Ice, Sand, Steam, Blood };
struct Look { vec3 paint, energy, spark; Element element; };
const Look kLooks[10] = {{srgb(0xE3A008), {.45f, .85f, 1}, {1, 1, 1}, Current}, {srgb(0x7E1016), {1, .5f, .2f}, {1, .82f, .72f}, Cinder}, {srgb(0xDADCDD), {.55f, .85f, 1}, {.92f, 1, 1.18f}, Air}, {srgb(0x4C5530), {1, .6f, .2f}, {1, .92f, .8f}, Rock},
                         {srgb(0x0C6A52), {.75f, 1, .2f}, {.92f, 1.08f, .7f}, Venom}, {srgb(0xB3246C), {.55f, .85f, 1}, {1, .92f, 1.1f}, Sound}, {srgb(0x4F86B8), {.7f, .9f, 1}, {.86f, 1, 1.25f}, Ice}, {srgb(0x1C1712), {.25f, .95f, .85f}, {1, .95f, .8f}, Sand},
                         {srgb(0x93410F), {1, .5f, .15f}, {1, .88f, .7f}, Steam}, {srgb(0x3A0A0E), {1, .35f, .1f}, {1, .74f, .62f}, Blood}};
// The ladder of blows. Every step is larger in every respect, so that each is told at a glance: jab, kick, heavy, special, knockout.
struct Step { int grind; float v0, v1; int chips; float chip; int bolts, water; float shed, haze, warp, light, glow; int puffs; };
const Step kSteps[5] = {{60, 3.0f, 10.f, 8, .026f, 0, 170, .45f, 0, 0, 1.2f, .05f, 0},                // jab: a dry crack, a small tight fan, water jumps off
                        {44, 2.5f, 8.0f, 9, .036f, 1, 520, .8f, .55f, 6, 1.8f, .07f, 7},          // kick: a dull shove, a ring of spray
                        {250, 3.5f, 15.f, 34, .062f, 8, 280, 1.1f, .95f, 10, 3.2f, .10f, 5},       // heavy: plate noise, paint, bolts
                        {60, 3.0f, 11.f, 18, .050f, 4, 300, 1.2f, 1.20f, 14, 2.0f, .14f, 5},       // special: the element of the robot carries it
                        {300, 3.0f, 15.f, 46, .070f, 14, 300, 1.6f, 0, 20, 4.5f, .22f, 9}};       // knockout
constexpr float kHold = .42f;                 // the effect clock in the engine's hit stop: the picture of the contact stands, but it does not die
struct Ground { vec3 dust{.40f, .345f, .275f}, slab{.215f, .20f, .175f}; float amount = 1, gloss = .30f, wet = 0, lit = 1; bool roof = false; float gravity = 0; bool soaked() const { return wet > 0 && !roof; } };      // wet: water on the floor. roof: none falls, the robots stay dry. lit: how much the light of a blow counts here; less where the engine adds its own
Ground ground(const std::string& n) {
  if (n.starts_with("blackout")) return {{.30f, .27f, .23f}, {.10f, .09f, .08f}, .8f, .55f, 1, .35f, true};
  if (n.starts_with("overdrive")) return {{.46f, .46f, .47f}, {.12f, .12f, .125f}, .6f, .50f, 0, .5f};
  if (n.starts_with("neon")) return {{.55f, .58f, .62f}, {.16f, .16f, .17f}, .45f, .85f, 1};
  if (n.starts_with("sunset")) return {{.52f, .43f, .33f}, {.38f, .34f, .29f}, 1.2f, .10f, 0};
  if (n.starts_with("iron")) return {{.17f, .15f, .14f}, {.11f, .10f, .10f}, .9f, .35f, 0};
  if (n.starts_with("earth")) return {{.36f, .355f, .35f}, {.16f, .16f, .165f}, .55f, .40f, 0, 1, false, 1.62f};      // the Moon: no air, dust flies in clean slow arcs
  if (n.starts_with("lost")) return {{.42f, .45f, .40f}, {.17f, .20f, .14f}, .55f, .55f, 1};
  return {};
}
constexpr vec3 kWhite{1}, kSteam{.88f, .90f, .92f}, kSmoke{.10f, .095f, .09f}, kFluid{.020f, .0125f, .0055f}, kFrost{.80f, .88f, .95f};
struct Live { Burst b; float dies; int tag; };          // tag: 1, 2 = ice of side 0, 1
struct Glow { vec3 pos, color; float radius, birth, life; };
struct Wound { vec3 pos{0}, out{0, 1, 0}; int from = -1; bool open = false; };

class Fx : public Effects {
  Painter painter; std::vector<Live> live; std::vector<Burst> now_, all; std::vector<Glow> glows; Ground floor_;
  int id[2]{}, joint[2][16]{}; const Skeleton* skel[2]{}; std::vector<int> body[2]; vec4 trail[kTrails][kTrailPoints];
  float clock = 0; int tick = -1, sigFrame[2]{-1, -1}, koTick = -1, koSide = 0; bool fallen = false; float hp[2]{kMaxHp, kMaxHp}; bool ended[2]{}; vec3 paint_[2]{}; struct Foot { vec3 at{0}, speed{0}; float low = 0; bool down = true; } foot_[2][4]; vec4 stamp_[2][4]{}; int stampAt[2]{}; float lag = 0, bigAt = -9, calm = 1; int oldFreeze = 0; struct { int joint = -1; vec3 local{0}; float radius = .1f, birth = -9, seconds = .1f; vec3 tone{0}; bool guard = false; } marks[2]; struct { int from = -1000, length = 0; vec3 color{1}; float gain = 0; } shock[2]; Wound wound[2][5]; float heat_[2]{}; uint32_t serial = 0;
  struct Hurt { int joint; Dent d; float birth; }; std::vector<Hurt> dents[2];
  enum J { Hips, Chest, Neck, Head, ElbowL, HandL, ElbowR, HandR, HipL, KneeL, FootL, HipR, KneeR, FootR, ArmL, ArmR };

  // ------------------------------------------------------------- emitting
  Burst& add(int kind, vec3 pos, float birth, int count, int tag = 0) {
    static const Burst zero; if (live.size() >= 400) live.erase(std::min_element(live.begin(), live.end(), [](auto& a, auto& b) { return a.b.birth < b.b.birth; }));
    live.push_back({zero, 0, tag}); Burst& b = live.back().b; b.kind = float(kind); b.pos = pos; b.birth = birth; b.count = float(std::clamp(int(float(count) * (count > 4 ? options.density : 1) + .5f), 1, 4095)); b.seed = 1 + float(++serial % 65521) * .37f + birth; return b;
  }
  static void fly(Burst& b, vec3 dir, float cone, float v0, float v1, float drag = 1.2f, float grav = 9.8f) { b.dir = glm::normalize(dir + vec3(0, 1e-5f, 0)); b.cone = cone; b.v0 = v0; b.v1 = v1; b.drag = drag; b.grav = grav; }
  static void last(Burst& b, float a, float z, float window = 0) { b.life0 = a; b.life1 = z; b.window = window; }
  static void size(Burst& b, float a, float z, float grow = 1, float stretch = 1) { b.s0 = a; b.s1 = z; b.grow = grow; b.stretch = stretch; }
  Burst& sparks(vec3 p, float t, int n, vec3 dir, float cone, float v0, float v1, float gain = 26) { Burst& b = add(Spark, p, t - .009f, n); fly(b, dir, cone, v0, v1, 2.6f); last(b, .10f, .62f); size(b, .0022f, .0060f); b.gain = gain; b.color = vec3(1); return b; }
  Burst& electric(vec3 p, float t, int n, vec3 c, float gain = 14) { Burst& b = add(Electric, p, t, n); fly(b, vec3(0, .4f, .4f), 1.6f, 1, 5, 3, 6); last(b, .05f, .28f); size(b, .002f, .004f); b.color = c; b.gain = gain; return b; }
  Burst& puff(vec3 p, float t, int n, vec3 albedo, float opacity, float r0, float r1, float life, vec3 dir, float v0, float v1, float cone = .5f, bool wisp = false) {
    Burst& b = add(Puff, p, t, n); fly(b, dir, cone, v0, v1, 3.2f, -.12f); last(b, life * .55f, life); size(b, r0, r1, 2.4f, 1); b.color = albedo; b.gain = opacity; b.param = wisp; return b;
  }
  Burst& chips(vec3 p, float t, int n, vec3 paint, float bare, vec3 dir, float v0, float v1, float s0 = .010f, float s1 = .034f) { Burst& b = add(Flake, p, t, n); fly(b, dir, .8f, v0, v1, .9f); last(b, 9, 16); size(b, s0, s1); b.color = paint; b.param = bare; return b; }
  Burst& oil(vec3 p, float t, int n, vec3 dir, float cone, float v0, float v1, float window = 0) { Burst& b = add(Oil, p, t, n); fly(b, dir, cone, v0, v1, .35f); last(b, 26, 34, window); size(b, .005f, .017f); b.color = kFluid; b.gain = .92f; return b; }
  Burst& slabs(vec3 p, float t, int n, vec3 dir, float cone, float v0, float v1, float s0, float s1, vec3 spread) {
    Burst& b = add(Slab, p, t, n); fly(b, dir, cone, v0, v1, .35f); last(b, 11, 18); size(b, s0, s1); b.ext = spread; b.color = floor_.slab; if (s1 > .06f) shade(.75f); return live[live.size() - (s1 > .06f ? 2 : 1)].b;
  }
  void shade(float dark) { Live l = live.back(); l.b.kind = Shade; l.b.gain = dark; live.push_back(l); }   // same seed, so it follows the same path
  // Dust pushed out of the floor; on wet ground spray takes its place.
  void dust(vec3 p, float t, float strength, float radius, vec3 along = vec3(0)) {
    if (floor_.gravity > 0) {      // no air: every grain is on its own way, a fan that rises and falls together
      p.y = .02f; for (int k = 0; k < 2; k++) { Burst& g = add(Flake, p, t, int((k ? 50 : 90) * std::min(2.2f, .35f + strength))); fly(g, vec3(along.x * .6f, k ? 1.0f : .42f, along.z * .6f), k ? .5f : .3f, .35f, (k ? 1.1f : 1.5f) * (.6f + .6f * std::min(2.f, strength)), .02f, floor_.gravity); last(g, 5, 8); size(g, .0022f, k ? .007f : .0055f); g.shape = FloorRing; g.ext.x = radius; g.color = floor_.dust; g.param = 0; }
      return;
    }
    p.y = .05f; Burst& b = puff(p, t, 4 + int(strength * 9), floor_.dust, .24f * floor_.amount * std::min(1.2f, .6f + strength * .5f), .06f, .13f + .06f * strength, .55f + .5f * strength, vec3(along.x, .30f, along.z), .5f, .7f + 1.7f * strength); b.shape = FloorRing; b.ext.x = radius; b.grow = 3.1f; b.drag = 4.2f;
    if (floor_.wet > 0) { Burst& w = add(Water, p, t, int(20 + 50 * strength)); fly(w, vec3(along.x, 1.1f, along.z), .4f, .8f, 1.2f + 2.4f * strength, .6f); last(w, .5f, .9f); size(w, .003f, .009f); w.shape = FloorRing; w.ext.x = radius; w.color = vec3(.5f, .55f, .6f); w.gain = .35f; }
    else { Burst& g = chips(p, t, int(3 + 8 * strength), floor_.slab, 0, vec3(along.x, 1, along.z), .4f, 1 + 1.6f * strength, .005f, .013f); g.shape = Cone; g.ext = vec3(radius, 0, radius * .7f); g.cone = 1; last(g, 4, 8); }
  }
  void flash(vec3 p, float t, float radius, vec3 color, float gain, float seconds = .05f) { Burst& b = add(Flash, p, t, 1); b.life1 = seconds; b.s1 = radius; b.color = color; b.gain = gain * options.flash; }
  void light(vec3 p, float t, vec3 color, float power, float radius = 3, float seconds = .10f) { glows.push_back({p, color * power * .62f * options.flash, radius * .85f, t, seconds}); }
  void ring(vec3 p, float t, vec3 axis, float r0, float r1, float width, float seconds, vec3 color, float gain, float warp, bool flat = false) {
    if (gain > 0) { Burst& b = add(Ring, p, t, 1); b.dir = glm::normalize(axis); b.s0 = r0; b.s1 = r1; b.life1 = seconds; b.color = color; b.gain = gain; b.stretch = flat ? 0 : 1; b.ext.x = width; b.s0 = std::max(r0, width); }
    if (warp > 0 && options.warp > 0) { Burst& b = add(WarpRing, p, t, 1); b.dir = glm::normalize(axis); b.s0 = r0; b.s1 = r1 * 1.15f; b.life1 = seconds * 1.15f; b.gain = warp * options.warp; b.stretch = flat ? 0 : 1; }
  }
  void bolt(vec3 a, vec3 z, float t, vec3 color, float gain, int branches = 2, float amp = .30f, float width = .008f, float seconds = 2.4f / 60) { Burst& b = add(Bolt, a, t, 1 + branches); b.ext = z; b.cone = amp; b.life1 = seconds; b.s0 = width; b.color = color; b.gain = gain; b.grav = 0; }      // grav above .5 lays a bolt on the floor (crawl)
  void decal(int kind, vec3 p, float t, vec3 along, float hx, float hz, float gain, float seconds, vec3 color = vec3(.3f)) { Burst& b = add(kind, p, t, 1); b.dir = along; b.ext = vec3(hx, 0, hz); b.gain = gain; b.life1 = seconds; b.color = color; }

  // ----------------------------------------------------------------- body
  vec3 at(const Pose* P, int side, int j) const { int i = joint[side][j]; return i >= 0 && size_t(i) < P[side].world.size() ? vec3(P[side].world[size_t(i)][3]) : vec3(0, 1, 0); }
  bool mirrored(const Pose* P, int side) const { return P[side].mirrored; }
  int hand(const Match& m, int side) const { return m.now.wear[side].right >= 28 ? HandL : HandR; }

  // --------------------------------------------------------------- events
  // Large light on floor and robots at most three times a second of real time; what comes sooner stays small (photosensitive players).
  float spare(float t) { const float gap = .36f * kGameSpeed; if (t - bigAt < gap && t >= bigAt) return .22f; bigAt = t; return 1; }
  void haze(vec3 p, float t, vec3 axis, float r1, float seconds, float gain, bool flat = false) { Burst& b = add(HazeRing, p, t, 1); b.dir = glm::normalize(axis); b.s0 = r1 * .16f; b.s1 = r1; b.life1 = seconds; b.gain = gain; b.ext.x = .15f; b.stretch = flat ? 0 : 1; b.color = floor_.soaked() ? vec3(1) : floor_.dust * 1.5f; }
  Burst& water(vec3 p, float t, int n, vec3 dir, float cone, float v0, float v1, float s1 = .013f) { Burst& w = add(Water, p, t, n); fly(w, dir, cone, v0, v1, 1.5f, 17); last(w, .25f, .75f); size(w, .0022f, s1 * .72f, 1, 1); w.color = vec3(.62f, .68f, .74f); w.gain = .32f; return w; }
  // The shock goes through the whole machine: what clings to the armour, water or dust, stays behind in the air.
  void shed(const Pose* P, int v, float t, vec3 way, float amount) {
    static const int from[] = {Head, ArmL, ArmR, Chest, ElbowL, ElbowR, Hips, KneeL, KneeR}; if (amount <= 0) return;
    for (int j : from) {
      if (joint[v][j] < 0) continue; vec3 p = at(P, v, j) + vec3(0, .06f, .05f); vec3 out = glm::normalize(way * .8f + vec3(0, .55f, .15f));
      if (floor_.soaked()) { Burst& w = water(p, t - .02f, int(8 + 40 * amount), out, .85f, .5f, 1.4f + 2.6f * amount, .015f); w.gain = .7f; w.ext = vec3(.12f, .11f, .12f); }
      else if (amount > .5f && j != KneeL && j != KneeR) puff(p, t, 1, floor_.dust, .12f * floor_.amount * std::min(1.f, amount), .05f, .10f, .5f, out, .3f, 1.2f, .5f, true);
    }
    if (floor_.soaked()) for (int j : {Head, ArmL, ArmR, Chest}) if (joint[v][j] >= 0) { Burst& m = puff(at(P, v, j) + vec3(0, .08f, 0), t, 1 + int(2 * amount), vec3(.62f, .66f, .72f), .11f * std::min(1.2f, .4f + amount), .06f, .12f, .32f + .2f * amount, way + vec3(0, .6f, 0), .4f, 1 + 1.4f * amount, .6f, true); m.drag = 4.5f; }
  }
  void element(int a, vec3 p, float t, vec3 way, float k, const Pose* P, int v) {
    const Look& L = kLooks[id[a]]; switch (L.element) {
      case Current: electric(p, t, int(26 * k), L.energy, 14); for (int i = 0; i < 2; i++) bolt(p, at(P, v, i ? Chest : Head) + vec3(0, 0, .16f), t + .012f * float(i), L.energy, .9f * k, 1, .4f, .005f, .05f); break;
      case Cinder: case Blood: { Burst& b = add(Ember, p, t, int(44 * k)); fly(b, way, .8f, .8f, 5, 2.4f, 2.4f); last(b, .3f, .9f); size(b, .0022f, .005f); b.gain = 14; break; }
      case Air: { Burst& b = puff(p, t, int(4 * k), kSteam, .20f, .05f, .10f, .4f, way, 1.5f, 4, .5f, true); b.drag = 5; break; }
      case Rock: slabs(p, t, int(9 * k), way, .8f, 1.5f, 4.5f, .012f, .035f, vec3(.05f)); break;
      case Venom: { Burst& b = oil(p, t, int(14 * k), way, .8f, 1, 4); b.color = vec3(.10f, .20f, .03f); break; }
      case Sound: ring(p, t, way, .04f, .7f * k, .02f, .18f, kWhite, 0, 9 * k); ring(p, t + .035f, way, .04f, .45f * k, .02f, .16f, kWhite, 0, 7 * k); break;
      case Ice: shards(p, t, int(14 * k), way, 1, 4.6f, .010f, .032f); break;
      case Sand: { Burst& b = puff(p, t, int(5 * k), vec3(.44f, .36f, .22f), .28f, .04f, .09f, .7f, way, .8f, 3, .5f); b.grav = 1.4f; break; }
      case Steam: { Burst& b = puff(p, t, int(6 * k), kSteam, .32f, .05f, .10f, .6f, way, 1.2f, 4, .6f); b.drag = 4.5f; break; }
    }
  }
  int nearest(int v, vec3 p, const Pose* P, float d = .55f) const { int best = -1; for (int j : body[v]) { float q = glm::length(vec3(P[v].world[size_t(j)][3]) - p); if (q < d) { d = q; best = j; } } return best; }
  // The place of the last blow keeps to the limb it struck: a glowing rim on armour, a cold edge on a guard.
  void mark(int v, vec3 p, float radius, vec3 tone, float seconds, bool guard, float t, const Pose* P) { auto& m = marks[v]; m = {nearest(v, p, P, .8f), p, radius, t, seconds, tone * options.flash, guard}; if (m.joint >= 0) m.local = vec3(glm::inverse(P[v].world[size_t(m.joint)]) * vec4(p, 1)); }
  // Steel that grinds: hair-thin sparks of very different length and brightness, slowed by the air, bent by gravity, back up from the floor.
  void grind(vec3 p, float t, int n, vec3 way, float v0, float v1, vec3 tint, float wide = 1) { const float gain = n > 150 ? 19 : 28;
    t -= .020f; vec3 along = glm::normalize(vec3(way.x * .5f, way.y + .8f, way.z)), under = glm::normalize(vec3(way.x * .6f, way.y - .9f, way.z));
    struct { float share, cone, speed, a, z; vec3 dir; } part[4] = {{.44f, .42f, 1, .10f, .42f, way}, {.22f, .30f, .75f, .08f, .34f, along}, {.16f, .30f, .7f, .08f, .32f, under}, {.18f, 1, .45f, .30f, .95f, way + vec3(0, .5f, .2f)}};
    for (auto& q : part) { Burst& b = sparks(p, t, std::max(2, int(float(n) * q.share)), q.dir, q.cone * wide, v0 * q.speed, v1 * q.speed, gain); size(b, .0018f, .0058f, 1, 1.05f); last(b, q.a, q.z); b.drag = 3.4f; b.grav = 15; b.color = tint; b.ext = vec3(.02f, .06f, .05f); }
  }
  // Water pushed out sideways by the blow: a flat ring of drops around its axis.
  void sprayRing(vec3 p, float t, int n, vec3 axis, float speed) { Burst& w = water(p, t - .055f, n, axis, .16f, speed * .6f, speed, .022f); w.shape = ScreenRing; w.drag = 3.6f; w.grav = 7; w.gain = .6f; last(w, .28f, .75f); w.ext = vec3(.03f, .05f, .05f); }
  // Everything that shows one blow at armour. s: step of the ladder, k: fine tuning by the damage dealt.
  // Nothing here may hide the contact: the light of the blow is no larger than a fist and is gone after two frames.
  void strike(int s, float k, vec3 p, vec3 way, float t, int a, int v, const FightFrame& f, const Pose* P) {
    const Step& S = kSteps[s]; const Look& L = kLooks[id[a]]; const float face = f.match.now.bot[a].face; const bool ground = f.match.now.bot[v].y < .05f, wet = floor_.soaked(); const float lamp = s >= 2 ? spare(t) : 1; const vec3 warm = vec3(1, .74f, .42f) * L.spark, mid = p; way = glm::normalize(way);
    mark(v, mid, s == 4 ? .13f : .085f + .020f * float(s), vec3(1, .40f, .10f) * (s == 0 ? 6.f : s == 1 ? 6.f : 14.f), .10f + .035f * float(s), false, t, P); p += vec3(0, .02f, .16f);
    flash(p + vec3(0, 0, .12f), t, .075f + .008f * float(s), vec3(1, .84f, .58f), .30f, .016f); grind(p, t, int(float(S.grind) * k * (!wet && s < 2 ? 2.4f : 1.f)), way, S.v0, S.v1, L.spark, s == 4 ? 1.6f : 1.f);
    { Burst& r = sparks(p, t - .01f, 5 + 3 * s, vec3(-face * .8f, .4f, .4f), .8f, 1, 3.2f, 13); size(r, .0013f, .0034f, 1, .8f); last(r, .08f, .4f); r.drag = 4; r.grav = 14; r.color = L.spark; }
    chips(p, t - .01f, int(float(S.chips) * k), paint_[v], .30f, way * .8f + vec3(0, .55f, .25f), 1, 2.4f + .8f * float(s), .008f, S.chip);
    if (S.bolts) { Burst& q = chips(p, t - .01f, S.bolts, vec3(.05f), 1, way * .7f + vec3(0, .9f, .35f), 1.6f, 4.6f, .016f, .034f); q.cone = 1; q.drag = .3f; }                       // sheared bolts, bare steel, in a high arc
    light(mid + vec3(-face * .10f, .05f, .55f), t, warm, S.light * lamp * floor_.lit, 2 + .4f * float(s), S.glow);
    if (wet) { if (s == 1) sprayRing(p, t, int(float(S.water) * k), vec3(face, 0, 0), 6.5f); else { Burst& w = water(p, t - .03f, int(float(S.water) * k), way * .7f + vec3(0, .5f, .1f), .95f, 1, 5 + .8f * float(s), .020f); w.ext = vec3(.05f, .12f, .08f); w.gain = .9f; } }
    else if (s == 1) { Burst& w = puff(p, t, 14, floor_.dust, .20f, .03f, .06f, .4f, vec3(face, 0, 0), 2.2f, 3, .1f, true); w.shape = ScreenRing; w.drag = 5; }
    shed(P, v, t, way, S.shed * k); if (S.haze > 0) haze(p, t, vec3(face, .1f, 0), S.haze * k, .11f + .03f * float(s), .16f + .05f * float(s)); if (S.warp > 0) ring(p, t, vec3(face, 0, 0), .05f, std::max(.5f, S.haze), .02f, .13f + .03f * float(s), kWhite, 0, S.warp * k);
    if (S.puffs) puff(p, t, S.puffs, s == 1 ? floor_.dust * .7f : kSmoke * 2.2f, .15f + .02f * float(s), .05f, .08f + .02f * float(s), .45f + .1f * float(s), way, .5f, 1.2f + .5f * float(s), .7f); if (ground && s) dust(vec3(f.match.now.bot[v].x, 0, 0), t, .3f + .22f * float(s), .22f + .03f * float(s), vec3(face * .8f, 0, 0));
    if (s >= 2) oil(p, t, 3 * s, way, .7f, 1, 3.6f); if (s == 2 && L.element != Current) element(a, p, t, way, 1, P, v);
  }
  void contact(const FightEvent& e, const FightFrame& f, const Pose* P, float t) {
    const auto& g = f.match.now; int v = e.side, a = 1 - v; float face = g.bot[a].face; vec3 p = e.pos + vec3(0, 0, .11f); int act = e.act; auto feet = vec3(g.bot[v].x, 0, 0); bool ground = g.bot[v].y < .05f;
    if (e.type == FightEvent::Clash) {          // two flat fans, one per side
      for (float s : {-1.f, 1.f}) { Burst& b = sparks(p, t, 60, vec3(s * .6f, .5f, .1f), .8f, 2, 8, 15); b.shape = Fan; size(b, .0014f, .0042f, 1, .9f); b.drag = 4; b.grav = 14; last(b, .1f, .5f); }
      grind(p, t, 60, vec3(0, 1, .1f), 2, 8, vec3(1), 2); for (int s = 0; s < 2; s++) mark(s, p, .05f, vec3(1, .4f, .1f) * 3.f, .15f, false, t, P); light(p + vec3(0, 0, .35f), t, vec3(1, .75f, .45f), 4 * spare(t)); ring(p, t, vec3(1, 0, 0), .05f, .8f, .02f, .16f, kWhite, 0, 9); haze(p, t, vec3(1, 0, 0), .7f, .18f, .3f); return;
    }
    if (e.type == FightEvent::Blocked) {
      if (e.feedback == 1) {                    // perfect guard: nothing gives. A cold light runs along the edges of the guarding arms, all the water leaves them in one flat ring towards the attacker
        for (int j : {ElbowL, ElbowR}) if (joint[v][j] >= 0 && glm::length(at(P, v, j) - p) < 1) break; mark(v, p, .62f, vec3(.55f, .85f, 1.25f) * 4.5f, .22f, true, t, P); vec3 q = p + vec3(0, .02f, .16f);
        if (floor_.soaked()) { sprayRing(q, t, 360, vec3(face, 0, 0), 6.5f); Burst& w = water(q, t, 130, vec3(-face, .35f, .1f), .6f, 2, 6.5f, .014f); w.gain = .55f; } else { Burst& b = puff(q, t, 22, floor_.dust, .24f, .03f, .06f, .4f, vec3(face, 0, 0), 2.8f, 3.6f, .1f, true); b.shape = ScreenRing; b.drag = 5; Burst& s = sparks(q, t, 40, vec3(-face, .3f, .1f), .5f, 2, 6, 13); s.color = vec3(.6f, .85f, 1.3f); size(s, .0013f, .0036f, 1, .8f); }
        shed(P, a, t, vec3(-face, .3f, 0), .9f); ring(q, t, vec3(face, 0, 0), .06f, .9f, .01f, .20f, kWhite, 0, 13); light(p + vec3(0, 0, .5f), t, vec3(.55f, .8f, 1), 2.2f * spare(t), 2.2f, .10f); vec3 af(g.bot[a].x, 0, 0); if (g.bot[a].y < .05f) dust(af, t, .7f, .24f, vec3(-face, 0, 0)); return;
      }
      p += vec3(-face * .12f, 0, .32f); Act by = g.bot[a].action(); const int s = blowStep(by); const float k = 1 + .28f * float(s), soft = .45f + .55f * options.flash;                            // the guard holds: a short flat fan of cold sparks back to the attacker, a small ring with a dark edge, a line of dust behind the rear foot. Less than any hit, far less than the perfect guard
      for (int i = 0; i < 2; i++) { Burst& b = sparks(p, t - .022f, (i ? 20 : 26) + 8 * s, vec3(-face * .8f, i ? .75f : .05f, .12f), i ? .7f : .8f, 1.4f, 8.5f * k, 11.f * soft); b.shape = Fan; size(b, .0018f, .0070f, .8f, 1.8f); last(b, .05f, .27f); b.drag = 6.5f; b.grav = 9; b.color = vec3(.80f, .92f, 1.10f); b.param = .75f; }
      { Burst& r = add(Ring, p, t - .018f, 1); r.dir = vec3(face, 0, 0); r.s0 = .05f; r.s1 = .17f * k; r.life1 = .12f; r.ext.x = .024f; r.stretch = 1; r.color = vec3(.80f, .92f, 1.10f); r.gain = 1.7f * soft; r.param = .55f; } mark(v, p, .13f + .02f * float(s), vec3(.70f, .88f, 1.15f) * 1.5f, .12f, true, t, P);
      puff(p, t - .02f, 4 + s, floor_.dust * .7f, .30f, .05f, .10f, .45f, vec3(-face * .3f, .3f, .2f), .3f, 1.3f, .9f); if (floor_.soaked()) { Burst& d = water(p, t, 26 + 22 * s, vec3(-face * .2f, .2f, .2f), 1, .5f, 2, .010f); d.ext = vec3(.05f, .16f, .10f); }
      if (ground) {      // the push goes into the floor through the rear foot
        vec3 l = at(P, v, FootL), r = at(P, v, FootR), q = (l.x - r.x) * face > 0 ? l : r; dust(vec3(q.x, 0, q.z), t, .16f + .10f * float(s), .10f, vec3(face, 0, 0));
        if (floor_.gravity <= 0) { Burst& d = puff(vec3(q.x + face * .10f, .04f, q.z), t, 5 + 2 * s, floor_.dust * 1.15f, .46f * std::max(.7f, floor_.amount), .045f, .095f, .65f, vec3(face, .16f, 0), .5f, 1.5f + .5f * float(s), .16f); d.ext = vec3(.10f, .01f, .03f); d.drag = 4; } }
      if (by == Signature) signatureHit(a, v, p, t, f, P, true); return;
    }
    if (act == Throw) { Burst& b = sparks(p, t, 9, vec3(0, .6f, .6f), 1, 1, 3, 16); last(b, .06f, .2f); return; }   // the grip; the weight comes with the slam
    const int s = blowStep(act); float dealt = hp[v] - g.bot[v].hp, k = std::clamp(.86f + (dealt > .5f && dealt < 40 ? dealt / 110 : .08f), .86f, 1.15f); if (e.feedback == 5 || e.feedback == 2) k *= 1.10f;
    vec3 way = act == Upper || (act == Signature && (id[a] == 2 || id[a] == 9)) ? vec3(face * .30f, 1, .12f) : act == Sweep || act == Low ? vec3(face, .22f, .15f) : act == Dive || act == AirJab ? vec3(face, -.30f, .2f) : act == Roundhouse || act == Backfist ? vec3(face, .10f, .25f) : vec3(face, .20f, .15f);
    if (!g.result) strike(s, k, p, way, t, a, v, f, P);                      // the last blow is shown as the knockout
    if (e.feedback == 4) { Burst& b = chips(p, t, 22, paint_[v], .5f, vec3(face, .7f, .3f), 1.5f, 5, .02f, .06f); b.cone = 1.2f; ring(p, t, vec3(face, 0, 0), .08f, 1.2f, .02f, .2f, kWhite, 0, 10); }
    if (act == Signature) signatureHit(a, v, p, t, f, P, false);
    dent(v, p, face, s ? std::clamp(dealt > .5f && dealt < 32 ? dealt / 15 : 1, .4f, 1.35f) : .3f, act, P);
  }
  // A dent sits on the joint nearest to the contact, on its side towards the blow and the camera.
  void dent(int v, vec3 p, float face, float k, int act, const Pose* P) {
    if (k < .4f || !skel[v]) return; int best = nearest(v, p, P); if (best < 0) return;
    const auto& name = skel[v]->joints[size_t(best)].name; float r = name.starts_with("spine") || name == "hips" ? .17f : name == "head" ? .11f : .065f; mat4 back = skel[v]->joints[size_t(best)].bind * glm::inverse(P[v].world[size_t(best)]);
    vec3 n = glm::normalize(vec3(-face, .1f, .75f)), c = vec3(P[v].world[size_t(best)][3]) + n * r; c.y = std::clamp(p.y, c.y - .10f, c.y + .16f); Dent x; x.pos = vec3(back * vec4(c, 1)); x.dir = glm::normalize(vec3(back * vec4(-n, 0))); x.radius = .055f + .050f * std::min(k, 1.2f); x.depth = .007f + .011f * std::min(k, 1.2f);
    if (dents[v].size() == 8) dents[v].erase(dents[v].begin()); dents[v].push_back({best, x, clock});
  }
  void slam(int side, float x, float t, const FightFrame& f, const Pose* P) {      // tons on concrete: the floor gives, water and dust stand up as a wall, the ring rolls away
    vec3 p(x, 0, .05f); float heavy = id[side] == 3 || id[side] == 8 ? 1.2f : 1; const float lamp = spare(t);
    dust(p, t, 1.7f * heavy, .42f); Burst& b = puff(p, t + .03f, 12, floor_.dust, .26f * std::max(.6f, floor_.amount), .16f, .30f, 1.5f, vec3(0, 1, 0), .5f, 1.7f, 1.1f); b.ext = vec3(.6f, .05f, .3f);
    Burst& roll = puff(p, t, 20, floor_.dust, .24f * std::max(.7f, floor_.amount), .10f, .20f, .85f, vec3(0, .12f, 0), 3.2f * heavy, 5.2f * heavy); roll.shape = FloorRing; roll.ext.x = .5f; roll.grow = 3.2f; roll.drag = 3.4f;
    if (floor_.wet > 0) {
      Burst& c = water(p, t, 700, vec3(0, 1.25f, 0), .28f, 2.4f, 5.2f * heavy, .024f); c.gain = .6f; c.stretch = 1.6f; last(c, .5f, 1.1f); c.shape = FloorRing; c.ext.x = .55f; Burst& u = water(p + vec3(0, .05f, 0), t, 260, vec3(0, 1, .1f), .45f, 2.5f, 6.4f * heavy, .021f); u.gain = .5f; u.ext = vec3(.55f, .02f, .28f); last(u, .6f, 1.2f); Burst& low = water(p, t, 320, vec3(0, .25f, 0), .1f, 4, 8.5f, .015f); low.shape = FloorRing; low.ext.x = .5f; low.drag = 2.4f;
      Burst& wall = puff(p, t, 26, vec3(.60f, .65f, .72f), .20f, .07f, .16f, .55f, vec3(0, .95f, 0), 2.6f, 4.4f * heavy, 2.4f); wall.shape = FloorRing; wall.ext.x = .5f; wall.drag = 4.2f; wall.grav = 2.5f;      // spray torn off the crown
    }
    decal(Cracks, p, t, vec3(1, 0, .2f), .86f * heavy, .58f * heavy, floor_.wet > 0 ? .75f : .9f, 40, floor_.dust); slabs(p + vec3(0, .03f, 0), t, 22, vec3(0, 1, .15f), .8f, 1.4f, 4.4f, .018f, .075f, vec3(.5f, 0, .3f));
    Burst& m = sparks(p + vec3(0, .06f, 0), t, floor_.wet > 0 ? 34 : 90, vec3(0, .32f, 0), .1f, 2, 8.5f, 22); m.shape = FloorRing; m.ext.x = .3f; size(m, .0022f, .007f, 1, 1.8f); chips(p + vec3(0, .2f, 0), t, 18, paint_[side], .35f, vec3(0, 1, .2f), 1.2f, 4.2f, .010f, .045f);
    ring(p, t, vec3(0, 1, 0), .25f, 2.5f, .02f, .28f, kWhite, 0, 12, true); haze(p + vec3(0, .05f, 0), t, vec3(0, 1, 0), 2.2f, .30f, .34f, true); shed(P, side, t, vec3(0, .8f, 0), .9f);
    light(p + vec3(0, .35f, .5f), t, vec3(1, .74f, .46f), 3.4f * lamp, 3, .10f);
  }
  void lost(const FightEvent& e, const Pose* P, float t) {
    static const int from[5] = {ArmL, ArmR, KneeL, Neck, HipL}; int part = e.part; int v = e.side; 
    if (part == 2) { for (int j : {KneeL, KneeR}) { vec3 p = at(P, v, j) + vec3(0, -.12f, .06f); sparks(p, t, 26, vec3(0, .5f, .6f), 1, 2, 6, 20); chips(p, t, 12, paint_[v], .4f, vec3(0, .6f, .5f), 1, 3.4f, .015f, .05f); } return; }
    int w = part == 5 ? 2 : part; int j = part == 5 ? HipR : from[part]; vec3 p = at(P, v, j), c = at(P, v, part >= 4 ? Hips : Chest); vec3 out = part == 3 ? vec3(0, 1, .15f) : glm::normalize(p - c + vec3(0, part >= 4 ? -.3f : .1f, .12f));
    wound[v][w] = {p, out, int(e.tick), true}; wound[v][w].pos = vec3(float(j)); heat_[v] = t + 1e-3f;
    sparks(p, t, 120, out, .9f, 2, 11, 26); sparks(p, t + .05f, 40, vec3(0, .8f, .4f), 1.1f, 1, 5, 20); chips(p, t, 16, paint_[v], .45f, out + vec3(0, .5f, .3f), 1, 4.6f, .012f, .05f); oil(p, t, 46, out, .55f, .8f, 4.2f, .12f);
    flash(p, t, .34f, vec3(1, .8f, .52f), 1, .06f); light(p + vec3(0, 0, .35f), t, vec3(1, .7f, .4f), 4.4f, 2.8f, .11f); puff(p, t, 7, kSmoke, .34f, .06f, .12f, 1, out, .5f, 1.6f, .8f);
    for (int i = 0; i < 3; i++) bolt(p, p + (out + vec3(hash(uint32_t(e.tick), uint32_t(i)) - .5f, hash(uint32_t(e.tick), uint32_t(i), 1) - .5f, .3f)) * .22f, t + float(i) * .035f, vec3(.55f, .8f, 1), 1.2f, 1, .5f, .005f);
  }
  // Open joints: spark bursts that become rare, fluid that loses pressure, thin smoke.
  // Brass under steam (his sidecar, "emitters"): the chimneys smoke with the fire, a burst main blows off where the limb was.
  bool steam[2] = {}, own_[2] = {}, sand_[2] = {}, fire_[2] = {}; const Model* model_[2] = {};
  vec3 on(const Pose* P, int s, const char* bone, vec3 rest, vec3* dir = nullptr) const { int i = skel[s]->find(bone); if (i < 0) return at(P, s, Chest); mat4 M = P[s].world[size_t(i)] * skel[s]->joints[size_t(i)].invBind; if (dir) *dir = glm::normalize(vec3(M * vec4(*dir, 0))); return vec3(M * vec4(rest, 1)); }
  void chimneys(int s, int k, float t, float fire, const Pose* P) {
    if (k % (fire > .8f ? 9 : 15)) return; bool left = k / 9 % 2; vec3 d(-.10f, .98f, left ? -.2f : .12f), p = left ? on(P, s, "x_stack_L", {-.252f, 1.95f, -.281f}, &d) : on(P, s, "x_stack_R", {-.262f, 2.054f, .205f}, &d);
    puff(p, t, 1, fire > .3f ? kSteam * .7f : kSmoke, .07f + .10f * fire, .035f, .055f, 1.1f, d, .35f, .8f, .2f, true);
  }
  // Titan's diesel (his sidecar, "emitters"): the stacks smoke, darker under load; his lids blow steam when he is badly hurt.
  int blown_[2] = {-999, -999};
  void exhaust(int s, int k, float t, bool load, bool hurt, const Pose* P) {
    if (k % (load ? 6 : 15) == 0) { float z = k / 3 % 2 ? -.135f : .135f; vec3 d(-.24f, .97f, 0), p = on(P, s, z < 0 ? "x_exhaust_L" : "x_exhaust_R", {-.255f, 2.106f, z * 1.12f}, &d); puff(p, t, 1, kSmoke, load ? .20f : .10f, .03f, .05f, load ? 1.4f : 1.0f, d, load ? .9f : .4f, load ? 1.5f : .8f, .2f, true); }
    // The rain flap over the pipe: when it flies open after two missed beats, the soot of those beats comes out at once.
    if (float z = -.135f; !load && k - blown_[s] > 60) { vec3 a(0, 1, 0), b(0, 1, 0), p = on(P, s, "x_exhaust_L", {-.255f, 2.106f, z * 1.12f}, &a); on(P, s, "x_flap_L", {-.255f, 2.106f, z * 1.12f}, &b);
      if (glm::dot(a, b) < .72f) { blown_[s] = k; for (float y : {z, -z}) { vec3 d(-.24f, .97f, 0), q = on(P, s, y < 0 ? "x_exhaust_L" : "x_exhaust_R", {-.255f, 2.106f, y * 1.12f}, &d); puff(q, t, 9, kSmoke * .35f, .85f, .045f, .10f, 1.7f, d, .8f, 2.6f, .22f, false); } } }
    if (hurt && k % 24 < 9) { float z = k / 24 % 2 ? -.074f : .074f; vec3 d(0, 1, 0), p = on(P, s, "spine_03", {-.140f, 1.826f, z * 1.12f}, &d); puff(p, t, 1, kSteam * .8f, .14f, .03f, .05f, .8f, d, .8f, 1.7f, .25f, true); }
  }
  // He coughs: a dark puff between the teeth when he is hit, and one now and then. The spades at his heels throw up dust when they bite.
  // Every step is 900 kg: the plates of the sole push the dust out to both sides, and a few crumbs of rust fall off the crate above that leg.
  int cough_[2] = {-999, -999}; bool dug_[2][2] = {}; float high_[2][2] = {};
  void tread(int s, float t, const BotState& b, const Pose* P) {
    for (int f = 0; f < 2; f++) {
      const int a = skel[s]->find(f ? "foot_R" : "foot_L"), c = skel[s]->find(f ? "toe_R" : "toe_L"); if (a < 0 || c < 0) continue;
      const vec3 A(P[s].world[size_t(a)][3]), C(P[s].world[size_t(c)][3]); const float up = std::min(A.y - skel[s]->joints[size_t(a)].bind[3].y, C.y - skel[s]->joints[size_t(c)].bind[3].y); high_[s][f] = std::max(high_[s][f], up);
      if (up > .014f || high_[s][f] < .035f) continue; const float k = std::min(1.f, high_[s][f] / .11f); high_[s][f] = 0; if (b.action() > Block && b.action() != Hit && b.action() != Boot && b.action() != Roundhouse) continue;
      dust(vec3(C.x, 0, C.z), t, .30f + .42f * k, .12f, vec3(b.face * .8f, 0, 0)); dust(vec3(A.x, 0, A.z), t, .20f + .28f * k, .10f, vec3(-b.face * .8f, 0, 0));
      if (const int q = skel[s]->find(f ? "pauldron_R" : "pauldron_L"); q >= 0) { Burst& r = chips(vec3(P[s].world[size_t(q)][3]) + vec3(0, -.18f, f ? .14f : -.14f), t, 1 + int(3 * k), vec3(.13f, .040f, .012f), 0, vec3(0, -1, .1f), .1f, .5f, .0025f, .0075f); last(r, 4, 7); }
    }
  }
  void grumble(int s, int k, float t, const BotState& b, bool head, const Pose* P) {
    const bool hit = b.action() == Hit && b.frame < 4; if (head && (hit ? k - cough_[s] > 40 : b.action() <= Block && k - cough_[s] > 300 && hash(uint32_t(k / 30), uint32_t(s) + 21) < .12f)) {
      cough_[s] = k; vec3 d(.995f, -.10f, 0), p = on(P, s, "jaw", {.286f, 1.809f, 0}, &d); puff(p, t, hit ? 5 : 3, kSmoke, hit ? .30f : .22f, .035f, .07f, hit ? 1.2f : 1.5f, d, hit ? .9f : .4f, hit ? 2.2f : 1.0f, .35f, !hit); }
    for (int f = 0; f < 2; f++) {
      const char *spade = f ? "x_brace_R" : "x_brace_L", *foot = f ? "foot_R" : "foot_L"; const float z = f ? .293f : -.293f; vec3 a(-1, 0, 0), up(0, 1, 0); on(P, s, spade, {-.297f, .078f, z}, &a); vec3 p = on(P, s, foot, {-.263f, .011f, z}, &up); const bool down = glm::dot(a, up) < -.75f && p.y < .06f;
      if (down && !dug_[s][f]) { dust(vec3(p.x, 0, p.z), t, .55f, .09f, vec3(-b.face * .9f, 0, 0)); } dug_[s][f] = down; }
  }
  // Anubis weighs sand (his sidecar, "emitters": palm_sand): while the upper palm is tipped over the other hand a thin stream runs over its rim.
  void sand(int s, float t, const Pose* P) {
    vec3 n(0, -.5299f, -.8480f), p = on(P, s, "hand_R", {0, .9988f, .5605f}, &n), q = at(P, s, HandL); if (p.y - q.y < .10f || glm::length(vec2(p.x - q.x, p.z - q.z)) > .24f || n.y > .82f || n.y < -.45f) return;
    vec3 rim = p + glm::normalize(vec3(0, -1, 0) + n * n.y) * .048f, to = on(P, s, "hand_L", {0, .9988f, -.5605f}); vec2 side(to.x - rim.x, to.z - rim.z); rim += vec3(side.x, 0, side.y) * .45f;      // it leaves over the fingers and lands in the other palm
    float fall = std::sqrt(std::max(rim.y - to.y, .02f) / 4.9f); vec3 v = vec3(side.x, 0, side.y) * (.55f / fall) + vec3(0, -.12f, 0); Burst& g = oil(rim, t, 14, v, .13f, glm::length(v) * .9f, glm::length(v) * 1.1f, .03f); last(g, fall * .85f, fall, .03f); size(g, .0022f, .0058f); g.color = vec3(1.6f, 1.12f, .52f); g.gain = 1; g.drag = .2f;     // grains: drops keep at least a pixel, puffs of this size vanish
  }
  // Frost (his sidecar, "emitters", kind cold): the vapour falls, it never rises.
  bool cold(int s) const { return id[s] == 6 && skel[s] && skel[s]->find("x_crest_01") >= 0; }
  void coldFall(vec3 p, float t, vec3 d, float k) { Burst& b = puff(p, t, 1, kFrost, .15f * k, .022f, .055f, 1.1f, d, .08f, .34f * k, .35f, true); b.grav = .30f; }
  void valves(int s, int k, float t, const Pose* P) { if (k % 9) return; bool left = k / 9 % 2; vec3 d(0, -1, left ? -.4f : .4f), p = on(P, s, left ? "pauldron_L" : "pauldron_R", left ? vec3{0.0520f, 1.6540f, -0.4344f} : vec3{0.0520f, 1.6540f, 0.4344f}, &d); coldFall(p, t, vec3(0, -1, .15f), .8f); }
  // Onyx (his sidecar, "emitters", claws_R): where the middle claw runs down the plate of the front thigh, in the thigh's rest pose; frames 70 to 76 of the stance.
  void scrape(int s, float t, const Pose* P) {
    int i = skel[s]->find("thigh_L"); if (i < 0) return; vec3 p = on(P, s, "middle_03_R", {.0223f, .6803f, .8335f}), q = vec3(glm::inverse(P[s].world[size_t(i)] * skel[s]->joints[size_t(i)].invBind) * vec4(p, 1));
    if (q.z > -.035f || q.z < -.085f || q.x < .035f || q.x > .105f || q.y < .585f || q.y > .670f) return;
    Burst& b = sparks(p, t, 3, vec3(0, -.8f, .5f), .55f, .4f, 1.7f, 11); size(b, .0011f, .0028f, 1, .8f); last(b, .08f, .34f); b.drag = 3; b.grav = 12;
  }
  // Echo is made of springs: every jump and every landing leaves a thin ring under her soles, no brighter than her visor.
  float height_[2] = {};
  void spring(int s, float y, float t, const Pose* P) {
    bool off = height_[s] <= .02f && y > .02f, down = height_[s] > .02f && y <= .02f; height_[s] = y; if (!off && !down) return;
    vec3 a = at(P, s, FootL), b = at(P, s, FootR), p((a.x + b.x) * .5f, .03f, (a.z + b.z) * .5f); ring(p, t, vec3(0, 1, 0), .06f, down ? .55f : .38f, .010f, .26f, kLooks[id[s]].energy, .8f, down ? 5.f : 3.f, true);
  }
  // Steam and dust of a victory move, from its table: a jet out of a stack, a cloud round him, one puff with every laugh.
  void breathe(int s, int k, float t, const Pose* P) {
    const Pose& p = P[s]; if (!p.air) return;
    for (auto& a : *p.air) {
      float f = p.airTime; if (f < a.from) continue; if (a.again > 0) f = a.from + std::fmod(f - a.from, a.again); if (f >= a.to) continue;
      const float age = f - a.from, u = age / std::max(1.f, a.to - a.from), q = a.strength * (1 - .45f * u); vec3 d = glm::normalize(a.dir), o = on(P, s, a.bone.c_str(), a.at, &d);
      if (a.kind == "jet") {      // a hard white core, and behind it the cloud it blows itself up to
        Burst& b = puff(o, t, 6, kSteam, .42f * std::min(1.f, .5f + .5f * q), .022f, .05f, .60f + .35f * q, d, 3.4f * q, 7.0f * q, .06f); b.drag = 3.0f;
        puff(o + d * .45f * q, t, 1, kSteam, .24f * q, .09f, .17f, 1.4f, d, .9f, 2.2f, .35f, true);
      }
      else if (a.kind == "puff") { if (age < 3) puff(o, t, 4, kSteam, .34f * q, .05f, .10f, 1.1f, d, .7f * q, 1.9f * q, .25f, true); }
      else if (a.kind == "cloud") { if (int(age) % 2 == 0) { Burst& b = puff(o, t, age < 3 ? 14 : 3, kSteam, .26f * q, .10f, .24f, 1.9f, d, .4f * q, 1.6f * q, 1.3f, age > 5); b.ext = vec3(.35f, .05f, .30f); b.drag = 2.6f; } }
      else if (a.kind == "smoke") { if (age < 3) puff(o, t, 2, kSmoke, .26f * q, .04f, .08f, 1.3f, d, .7f * q, 1.7f * q, .25f, true); }
      else if (a.kind == "leak") { if (hash(uint32_t(k), 61) < .5f) puff(o, t, 1, kSteam, .20f * q, .02f, .04f, .7f, d, .8f * q, 1.8f * q, .2f, true); }
      else if (a.kind == "cold") { Burst& b = puff(o, t, 1, kFrost, .15f * q, .030f, .075f, 1.0f, d, .15f, .75f * q, .28f, true); b.grav = .55f; }      // it falls, and is gone after a second
      else if (a.kind == "sand") { Burst& b = oil(o, t, 10, vec3(0, -1, 0), .05f, .10f, .35f, .03f); last(b, .26f, .42f, .03f); size(b, .0025f, .0050f); b.color = vec3(.95f, .62f, .24f); b.gain = 1; b.drag = 0; }
      else if (a.kind == "thread") { Burst& b = puff(o, t, 2, kSteam, .15f * q, .026f, .038f, 1.7f, vec3(0, 1, 0), .64f, .66f, .004f, true); b.drag = .22f; b.grow = 1.5f; }      // one straight line of breath
      else if (a.kind == "stamp") { if (age < 1) dust(vec3(o.x, 0, o.z), t, a.strength, .16f); }
      else if (a.kind == "rivet") { if (age < 1) { chips(o, t, 1, vec3(.45f, .25f, .10f), 1, d, 4.4f, 4.6f, .028f, .030f).cone = .02f; sparks(o, t, 14, d, .5f, 1, 5, 20); } }
    }
  }
  void blowOff(int v, int w, int age, float t, const Pose* P) {
    vec3 d(0, 1, 0), p; const float z = w % 2 ? 1.f : -1.f; if (age > 420) return; float q = age < 40 ? 1 : age < 150 ? .55f : .22f; if (age % (age < 40 ? 2 : age < 150 ? 4 : 12)) return;
    if (w == 4) p = on(P, v, "spine_03", {-.006f, 1.67f, 0}, &d); else { d = vec3(-.318f, .272f, .908f * z); p = on(P, v, z > 0 ? "clavicle_R" : "clavicle_L", {-.045f, 1.475f, .405f * z}, &d); }
    Burst& b = puff(p, t, age < 40 ? 2 : 1, kSteam, .16f + .22f * q, .03f, .06f, .5f + .3f * q, d, 1.4f * q, 4.2f * q, .16f); b.drag = 3.5f;
  }
  void bleed(int v, int w, int age, float t, int tk, const Pose* P) {
    if (int j = int(wound[v][w].pos.x); steam[v] && (j == Neck || j == Head || j == ArmL || j == ArmR || j == ElbowL || j == ElbowR)) { blowOff(v, j == Neck || j == Head ? 4 : j == ArmL || j == ElbowL ? 0 : 1, age, t, P); if (age > 12) return; }
    Wound& W = wound[v][w]; vec3 p = at(P, v, int(W.pos.x)); vec3 out = W.out; if (cold(v) && age % (age < 200 ? 3 : 7) == 0) coldFall(p, t, vec3(out.x * .5f, -.6f, .2f), age < 200 ? 1.6f : 1.f); uint32_t h = uint32_t(tk), s = uint32_t(v * 8 + w);
    float chance = age < 24 ? .30f : age < 150 ? .07f : age < 600 ? .018f : .006f;
    if (hash(h, s) < chance) { int n = 5 + int(16 * hash(h, s, 1)); Burst& b = sparks(p, t, n, out + vec3(0, .15f, .25f), .75f, .8f, 3.8f, 20); last(b, .10f, .5f); vec3 q = p + vec3(hash(h, s, 2) - .5f, hash(h, s, 3) - .5f, .4f) * .13f; bolt(p, q, t, vec3(.55f, .8f, 1), .8f, 0, .6f, .004f); light(p + vec3(0, 0, .2f), t, vec3(.65f, .82f, 1), .7f, 1.2f, .05f); }
    if (age < 80 && age % 3 == 0) { float pressure = (1 - float(age) / 90) * (.65f + .35f * std::sin(float(age) * .5f)); oil(p, t, 3 + int(5 * pressure), out + vec3(0, .25f * pressure, 0), .22f, .3f, .5f + 2.6f * pressure, .05f); } else if (age < 900 && age % 27 == 0) oil(p, t, 1, vec3(out.x * .2f, -1, 0), .1f, .05f, .2f);
    if (age < 170 && age % 6 == 0) puff(p, t, 1, kSmoke, .22f * (1 - float(age) / 200), .035f, .05f, 1.3f, vec3(0, 1, 0), .25f, .6f, .3f, true);
  }

  // ----------------------------------------------------------- signatures
  void signatureHit(int a, int v, vec3 p, float t, const FightFrame& f, const Pose* P, bool guarded) {
    const Look& L = kLooks[id[a]]; float face = f.match.now.bot[a].face, k = guarded ? .5f : 1;
    switch (id[a]) {
      case 0: {                                 // Circuit Breaker: the coil empties through the target
        const int to[6] = {Chest, Head, ElbowL, ElbowR, Hips, KneeR}; for (int i = 0; i < (guarded ? 3 : 6); i++) { vec3 q = at(P, v, to[i % 6]) + vec3(0, 0, .13f); bolt(p, q, t + float(i) * .007f, L.energy, 1.9f, 3, .34f, .010f, .030f); }      // short: the body has left before a longer one is gone
        electric(p, t, int(90 * k), L.energy, 18); light(p + vec3(0, 0, .4f), t, vec3(.34f, .68f, 1), 2.4f * k, 3.2f, .24f); if (!guarded) shock[v] = {int(f.match.time * 60 + .5f), 34, L.energy, 1}; break; }
      case 1: { Burst& b = add(Ember, p, t, int(120 * k)); fly(b, vec3(face, .35f, .2f), .9f, .8f, 6, 2.4f, 2.4f); last(b, .3f, 1.1f); size(b, .0022f, .0055f); b.gain = 14; break; }
      case 2: { Burst& b = add(Electric, p, t, int(36 * k)); fly(b, vec3(face * .2f, 1, .2f), .5f, 2, 8, 2, 4); last(b, .1f, .4f); size(b, .002f, .004f); b.color = L.energy; b.gain = 12; break; }
      case 3: { if (guarded && p.y > .5f) break;      // the fists stopped on his guard, nothing reached the floor
        slabs(vec3(p.x, .05f, .05f), t, int(11 * k), vec3(face * .4f, 1, .2f), .6f, 1.4f, 4, .03f, .10f, vec3(.2f, 0, .3f)); dust(vec3(p.x, 0, 0), t, 1.1f, .2f, vec3(face * .5f, 0, 0)); break; }
      case 4: { puff(p, t, int(9 * k), vec3(.26f, .42f, .10f), .26f, .05f, .11f, 1.2f, vec3(face, .6f, .3f), .5f, 1.7f, .8f, true); break; }
      case 5: { ring(p, t, vec3(face, .25f, 0), .05f, .85f, .018f, .20f, vec3(.8f, .9f, 1), .04f * k, 14 * k); break; }
      case 6: { shards(p, t, int(34 * k), vec3(face * .7f, .7f, .3f), 1, 4.6f, .012f, .055f); Burst& b = puff(p, t, 7, kFrost, .20f, .08f, .16f, .9f, vec3(face * .4f, .1f, .2f), .3f, 1.2f, 1); b.grav = .55f; break; }
      case 7: { const float to = f.match.now.sig[a].stage == 2 ? face : -face; Burst& b = chips(p, t, int(22 * k), paint_[v], .5f, vec3(to, .1f, .1f), 2, 5.5f, .008f, .022f); b.grav = 1.2f; b.drag = 1.6f; b.cone = .35f; last(b, .35f, .7f); ring(p, t, vec3(face, 0, 0), to == face ? .06f : .5f, to == face ? .75f : .06f, .02f, .18f, kWhite, 0, 9); break; }
      case 8: { Burst& b = puff(p, t, int(20 * k), kSteam, .42f, .07f, .16f, .95f, vec3(face * .5f, .15f, .2f), 1.5f, 5.5f, 1.1f); b.drag = 4.5f; sparks(p, t, int(60 * k), vec3(face, .3f, .3f), .7f, 4, 12, 24); ring(p, t, vec3(face, 0, 0), .08f, .95f, .02f, .18f, kWhite, 0, 9 * k); break; }
      case 9: { Burst& b = add(Ember, p, t, int(90 * k)); fly(b, vec3(face * .5f, .9f, .2f), .7f, 1, 6.5f, 2, 3); last(b, .3f, 1); size(b, .0025f, .006f); b.gain = 15; break; }
    }
  }
  Burst& shards(vec3 p, float t, int n, vec3 dir, float v0, float v1, float s0, float s1) { Burst& b = add(Shard, p, t, n); fly(b, dir, .8f, v0, v1, .5f); last(b, 1.6f, 4.5f); size(b, s0, s1); b.color = vec3(.86f, .94f, 1); return b; }
  // Once per move frame, `t` is when that frame began.
  void signatureTick(int s, int fr, float t, const FightFrame& f, const Pose* P) {
    const BotState& b = f.match.now.bot[s]; const Look& L = kLooks[id[s]]; float face = b.face; uint32_t h = uint32_t(fr), q = uint32_t(s + 40); bool open = !b.used; vec3 fist = at(P, s, hand(f.match, s)), fl = at(P, s, FootL), fR = at(P, s, FootR); vec3 rear = (fl.x - fR.x) * face < 0 ? fl : fR; float front = moves::front(f.match.now, s, float(fr)); vec3 lead(b.x + face * front, 0, .02f);
    const int from = rules::kMoves[16 + id[s]].startup; const bool two = f.match.now.sig[s].stage == 2;
    switch (id[s]) {
      case 0:
        if (fr >= 1 && fr <= 16 && hash(h, q) < (open ? .85f : .35f)) { bool l = hand(f.match, s) == HandL; vec3 e = at(P, s, l ? ElbowL : ElbowR), d = fist - e, off = vec3(hash(h, q, 1) - .5f, hash(h, q, 2) - .5f, .7f) * .16f; float r = hash(h, q, 3) * .45f; bolt(e + d * r + off, fist + d * .25f + off * .4f, t, L.energy, fr < 5 ? .7f : 1.25f, 1, .42f, .005f, 1.3f / 60); if (fr > 3) electric(fist, t, 4, L.energy, 11); light(fist + vec3(0, 0, .25f), t, vec3(.5f, .8f, 1), fr < 5 ? .7f : 1.7f, 1.8f, .05f); }
        if (fr == 4) { dust(vec3(rear.x, 0, rear.z), t, .7f, .12f, vec3(-face * 1.2f, 0, 0)); decal(Scuff, rear + vec3(face * .4f, 0, 0), t, vec3(1, 0, 0), .55f, .06f, .55f, 30); } if (fr >= 5 && fr <= 10) dust(vec3(rear.x, 0, rear.z), t, .15f, .05f, vec3(-face, 0, 0));
        if (fr == 20) puff(fist - vec3(face * .2f, 0, 0), t, 5, kSteam, .20f, .03f, .06f, .7f, vec3(-face * .4f, 1, .3f), .8f, 1.8f, .3f, true);
        break;
      case 1:
        if (fr >= 5 && fr < 14) { Burst& e = add(Ember, fist, t, 7); fly(e, vec3(-face * .4f, .3f, .2f), .8f, .3f, 1.6f, 2, 1); last(e, .15f, .5f); size(e, .002f, .004f); e.gain = 12; }
        if (front > 0 && fr >= 14 && fr < 34 && open) { vec3 c(lead.x, 1.02f, .03f); Burst& e = add(Ember, c, t, 34); e.shape = Arc; e.param = .92f; e.dir = vec3(face, .25f, 0); e.cone = .55f; e.v0 = .2f; e.v1 = 2.4f; e.drag = 2.2f; e.grav = 1.6f; e.ext = vec3(.14f, .03f, .08f); last(e, .16f, .85f); size(e, .0022f, .0062f); e.gain = 15; if (fr % 3 == 0) { Burst& m = puff(c, t, 2, kSmoke, .13f, .10f, .18f, .9f, vec3(0, .6f, 0), .1f, .5f, .8f, true); m.ext = vec3(.1f, .6f, .1f); } if (fr % 4 == 0) dust(vec3(lead.x, 0, .1f), t, .12f, .1f, vec3(face, 0, 0)); }
        if (fr == 34 && open) { vec3 c(lead.x ? lead.x : b.x + face * 5.65f, 1.02f, .03f); Burst& e = add(Ember, c, t, 110); e.shape = Arc; e.param = .92f; e.dir = vec3(face, .3f, 0); e.cone = .5f; e.v0 = .4f; e.v1 = 2.2f; e.drag = 1.6f; e.grav = 1; e.ext = vec3(.3f, .05f, .1f); last(e, .3f, 1.2f); size(e, .002f, .005f); e.gain = 12; }
        break;
      case 2:
        if (fr == 6) { vec3 p(b.x, 0, 0); dust(p, t, 1.15f, .20f); ring(p + vec3(0, .02f, 0), t, vec3(0, 1, 0), .15f, 1.25f, .02f, .2f, kWhite, 0, 6, true); }
        if (fr >= 5 && fr <= 20) { for (vec3 p : {fl, fR}) if (fr % 2 == (p.x > b.x)) { Burst& c = puff(p - vec3(0, .25f, 0), t, 1, kSteam, .10f, .05f, .08f, .5f, vec3(0, -1, 0), 1.5f, 3, .25f, true); c.grav = -.3f; } Burst& e = add(Electric, at(P, s, Chest) + vec3(-face * .12f, .1f, .05f), t, 4); fly(e, vec3(-face * .5f, -.6f, .2f), .7f, 1, 3.5f, 2.5f, 1); last(e, .08f, .3f); size(e, .0016f, .003f); e.color = L.energy; e.gain = 8; }
        break;
      case 3:
        if (fr == from - 8) { Burst& d = puff(at(P, s, Chest), t, 6, floor_.dust, .14f, .05f, .10f, .8f, vec3(0, -1, 0), .1f, .5f, .8f, true); d.grav = 1.2f; }
        if (fr == from && std::fabs(f.match.now.bot[1 - s].x - b.x) > rules::kFistReach) { const float big = front > 0 ? 1.f : .72f; vec3 p(b.x + face * .95f, 0, .05f); dust(p, t, 1.5f * big, .28f, vec3(face * .3f, 0, 0)); decal(Cracks, p, t, vec3(1, 0, .1f), .85f * big, .62f * big, .95f, 45, floor_.dust); sparks(p + vec3(0, .08f, 0), t, 40, vec3(face * .4f, .7f, .2f), .9f, 2, 7, 20); ring(p, t, vec3(0, 1, 0), .2f, 1.7f, .02f, .24f, kWhite, 0, 7, true); light(p + vec3(0, .3f, .4f), t, vec3(1, .75f, .5f), 1.8f, 2.4f, .08f); }
        if (front > 0 && fr >= from && fr < from + rules::kMoves[19].active && open) {  // plates jump as the front passes under them, dust follows
          slabs(lead + vec3(0, .02f, .05f), t, 2, vec3(face * .25f, 1, .05f), .30f, 1.1f, 2.6f, .10f, .24f, vec3(.10f, 0, .30f)); slabs(lead + vec3(0, .03f, .05f), t, 10, vec3(face * .3f, 1, .1f), .6f, 1.2f, 4.2f, .012f, .055f, vec3(.1f, 0, .4f));
          Burst& d = puff(lead + vec3(0, .10f, 0), t, 5, floor_.dust, .34f * std::max(.6f, floor_.amount), .12f, .24f, 1.25f, vec3(face * .35f, 1, .05f), .6f, 2.6f, .45f); d.ext = vec3(.10f, .05f, .34f); d.grav = .25f; if (floor_.wet > 0) dust(lead, t, .4f, .15f); if (fr % 3 == 1) decal(Cracks, lead, t, vec3(1, 0, .3f * (hash(h, q) - .5f)), .42f, .40f, .85f, 45, floor_.dust); }
        break;
      case 4:
        if (fr >= 2 && (fr <= from + 7 || (two && f.match.now.sig[s].hold > 0))) { vec3 p = at(P, s, Hips); p = vec3(p.x - face * .1f, .035f, p.z + .12f); const bool runs = at(P, s, Hips).y > .75f; if (runs) p = vec3(rear.x, .035f, rear.z); Burst& c = sparks(p, t, runs ? 4 : 13, vec3(-face, .28f, .12f), .34f, 2, 7.5f, 22); c.ext = vec3(.10f, .01f, .06f); last(c, .08f, .42f); light(p + vec3(0, .12f, .2f), t, vec3(1, .68f, .36f), (runs ? .25f : 1.f) * (.55f + .4f * hash(h, q)), 1.3f, .05f); if (fr % 2 == 0) { Burst& m = puff(at(P, s, Chest), t, 1, vec3(.22f, .38f, .08f), .15f, .06f, .10f, 1.3f, vec3(-face, .1f, 0), .1f, .6f, .5f, true); m.grav = .10f; } if (fr % 5 == 0) dust(p, t, .2f, .08f, vec3(-face, 0, 0)); }
        if (fr == from + 4) decal(Scuff, vec3(b.x - face * .55f, 0, .1f), t, vec3(1, 0, 0), .8f, .11f, .7f, 35);
        break;
      case 5:
        if (fr == 3) { vec3 p(rear.x, 0, rear.z); dust(p, t, 1.0f, .24f); ring(p + vec3(0, .04f, 0), t, vec3(0, 1, 0), .08f, 1.05f, .02f, .24f, vec3(.8f, .92f, 1), 0, 16, true); }
        if (fr == 12) { vec3 p = fl.y > fR.y ? fl : fR; ring(p, t, vec3(face, .5f, 0), .04f, .55f, .014f, .16f, vec3(.8f, .92f, 1), 0, 12); }
        break;
      case 6:
        if (fr >= 4 && fr < 16 && fr % 2 == 0) { Burst& c = puff(fist, t, 2, kFrost, .22f, .05f, .09f, 1, vec3(face * .3f, -.6f, .1f), .2f, .8f, .5f); c.grav = .8f; }
        if (fr == 13) { decal(FrostLane, vec3(b.x + face * (.55f + 5.1f) * .5f, 0, .04f), t, vec3(face, 0, 0), (5.1f - .55f) * .5f, .42f, .9f, 1.15f); live.back().tag = 3 + s; }      // gone in good time: what lies on after it is the patch that slows (sig.cpp)
        if (front > 0 && open) for (auto& l : live) if (l.tag == 3 + s) l.b.param = front - .40f;
        if (front > 0 && fr >= 13 && fr < 32 && open) { Burst& c = add(Spike, vec3(lead.x - face * .12f, 0, .02f), t, 4, 1 + s); c.dir = vec3(face, 0, 0); last(c, 6, 6); size(c, .16f, .30f + .26f * (fr % 3 == 0)); c.ext = vec3(.13f, 0, .24f); c.color = vec3(.80f, .91f, 1); c.grav = 0; c.v0 = c.v1 = 0; shade(.55f); Burst& m = puff(lead + vec3(0, .08f, 0), t, 2, kFrost, .22f, .10f, .18f, 1.5f, vec3(face * .4f, .05f, 0), .1f, .7f, .8f); m.grav = .35f; m.ext = vec3(.08f, .04f, .28f); if (fr % 2) shards(lead + vec3(0, .06f, 0), t, 3, vec3(face * .4f, 1, .2f), .6f, 2.2f, .006f, .018f); }
        break;
      case 7:
        // The palm, pull, push and hold: sig.cpp.
        break;
      case 8:
        if (fr >= 2 && fr <= 17) { vec3 k = at(P, s, Neck) + vec3(-face * .16f, .05f, .03f); Burst& c = puff(k, t, 2, kSteam, .26f + .012f * float(fr), .035f, .06f, .8f, vec3(-face * .35f, 1, .05f), 1.6f, 3.4f, .14f); c.drag = 2.6f; c.grow = 3.2f; if (fr % 2) { vec3 e = at(P, s, hand(f.match, s) == HandL ? ElbowL : ElbowR); puff(e, t, 1, kSteam, .24f, .02f, .04f, .4f, vec3(-face * .6f, -.4f, .6f), 1.5f, 3, .2f); } }
        if (fr == 17) { vec3 e = at(P, s, hand(f.match, s) == HandL ? ElbowL : ElbowR); Burst& c = puff(e, t, 16, kSteam, .46f, .06f, .12f, 1, vec3(-face, .12f, .15f), 2, 7, .30f); c.drag = 4.2f; c.grow = 3.4f; light(e, t, vec3(1, .55f, .2f), 1.4f, 1.8f, .10f); dust(vec3(b.x, 0, 0), t, .5f, .25f, vec3(-face * .5f, 0, 0)); }
        if (fr > 18 && fr < 34 && fr % 3 == 0) puff(at(P, s, Neck) + vec3(-face * .16f, .05f, 0), t, 1, kSteam, .16f, .04f, .06f, .9f, vec3(-face * .2f, 1, 0), .7f, 1.4f, .2f, true);
        break;
      case 9:
        if (fr >= 4 && fr <= 20) { Burst& e = add(Ember, fist, t, fr < 10 ? 5 : 14); fly(e, vec3(-face * .5f, .3f, .1f), .8f, .2f, 1.8f, 2.2f, 1.4f); last(e, .15f, .8f); size(e, .002f, .0052f); e.gain = 13; e.ext = vec3(.05f); light(fist + vec3(0, 0, .2f), t, vec3(1, .42f, .14f), fr < 10 ? .25f : .5f, 1.5f, .05f); }
        if (fr == 7) dust(vec3(rear.x, 0, rear.z), t, .7f, .14f, vec3(-face, 0, 0));
        break;
    }
  }
  void shatter(int s, float t) {               // the ice breaks along the lane, nearest first
    for (size_t i = 0, n = live.size(); i < n; i++) if (live[i].tag == 1 + s && live[i].b.end == 0) {
      float d = std::fabs(live[i].b.pos.x - iceFrom[s]) * .028f; vec3 p = live[i].b.pos; float dir = live[i].b.dir.x; live[i].b.end = t + d; live[i].dies = t + d;
      Burst& b = shards(p + vec3(0, .16f, 0), t + d, 15, vec3(dir * .25f, 1, .1f), .4f, 2.4f, .015f, .085f); b.ext = vec3(.10f, .13f, .22f); last(b, .7f, 1.3f); if (i % 3 == 0) { Burst& m = puff(p + vec3(0, .12f, 0), t + d, 2, kFrost, .20f, .09f, .15f, 1.1f, vec3(0, .4f, 0), .1f, .6f, 1); m.grav = .5f; }
    }
  }
  float iceFrom[2]{}; struct { float cut = -1, at = 0; } arc_[2];      // cut: when the arc struck, at: how far it had come
  // What is attached to a body during a signature, for this frame only.
  void signatureNow(int s, const FightFrame& f, const Pose* P, FrameInput& io) {
    const BotState& b = f.match.now.bot[s]; float fr = f.match.frame(s, f.alpha), face = b.face; const Look& L = kLooks[id[s]]; vec3 fist = at(P, s, hand(f.match, s)); float begun = clock - fr / 60;
    auto put = [&](int kind, vec3 p) -> Burst& { now_.push_back({}); Burst& x = now_.back(); x.kind = float(kind); x.pos = p; x.birth = begun; x.life0 = x.life1 = 10; x.seed = float(s) * 3.1f + 2; return x; };
    if (id[s] == 1) {      // drawn from the blade while the arm comes round, then on its way; where it has struck it stands for a moment and falls apart
      auto& A = arc_[s]; const float w = moves::wavefront(1, fr); if (fr < 12) A = {}; if (b.used && A.cut < 0) A = {clock, w}; const float gone = A.cut < 0 ? 0 : (clock - A.cut) * 60 / 7, k = smooth((fr - 11.5f) / 4) * (A.cut < 0 ? smooth((35 - fr) / 4) : 1 - smooth(gone));
      if (fr >= 12 && fr < 46 && k > .004f && (A.cut >= 0 || fr < 35)) {
        const float soft = .55f + .45f * options.flash, size = .55f + .45f * smooth((fr - 11.5f) / 4) + .10f * std::min(gone, 1.f); vec3 c(b.x + face * ((A.cut < 0 ? w : A.at) + .12f * std::min(gone, 1.f)), 1.02f, .03f); Burst& x = put(Crescent, c); x.dir = vec3(face, 0, 0); x.param = .98f * size; x.s0 = .90f * size; x.s1 = std::min(gone, 1.f); x.gain = 3.6f * k * soft; x.color = vec3(1, .90f, .85f); Burst& y = put(WarpCrescent, c); y.dir = x.dir; y.param = .98f * size; y.gain = 7 * k * options.warp;
        io.lights.push_back({c + vec3(-face * .1f, 0, .40f), 3.4f, vec3(1, .25f, .07f) * 4.2f * k * options.flash}); io.lights.push_back({vec3(c.x, .30f, .30f), 2.2f, vec3(1, .22f, .06f) * 1.5f * k * options.flash}); } }
    if (id[s] == 2 && fr >= 5 && fr < 21) { float k = smooth((fr - 5) / 2) * smooth((21 - fr) / 6); for (int j : {FootL, FootR}) { vec3 p = at(P, s, j), knee = at(P, s, j == FootL ? KneeL : KneeR); vec3 d = glm::normalize(glm::normalize(p - knee) + vec3(-face * .15f, -1.2f, 0)); p += d * .05f; Burst& x = put(Jet, p); x.dir = d; x.s0 = .050f; x.s1 = .30f + .32f * k; x.color = vec3(.30f, .55f, 1); x.gain = 5 * k; Burst& y = put(WarpHaze, p); y.dir = d; y.s0 = .13f; y.s1 = 1; y.gain = 5 * k * options.warp; }
      vec3 p = (at(P, s, FootL) + at(P, s, FootR)) * .5f; io.lights.push_back({p + vec3(0, -.15f, .15f), 2.6f, vec3(.45f, .68f, 1) * 2.6f * k * options.flash}); }
    if (id[s] == 8 && fr >= 4 && fr < 26) { float k = smooth((fr - 4) / 12) * smooth((26 - fr) / 8); io.lights.push_back({at(P, s, Chest) + vec3(face * .2f, -.1f, .25f), 1.3f, vec3(1, .45f, .12f) * .9f * k * options.flash}); }
  }
  // What sig.cpp may use of all this.
  struct Lend final : fx::sig::Kit {
    Fx& x; const Pose* P; FrameInput& io; int side; float begun;
    Lend(Fx& x, const Pose* P, FrameInput& io, int side, float begun) : x(x), P(P), io(io), side(side), begun(begun) {}
    Burst& add(int kind, vec3 p, float t, int n) override { return x.add(kind, p, t, n); }
    Burst& put(int kind, vec3 p) override { x.now_.push_back({}); Burst& b = x.now_.back(); b.kind = float(kind); b.pos = p; b.birth = begun; b.life0 = b.life1 = 10; b.seed = float(side) * 3.1f + 2; return b; }
    void light(vec3 p, float t, vec3 color, float power, float radius, float seconds) override { x.light(p, t, color, power, radius, seconds); }
    void lamp(vec3 p, float radius, vec3 color) override { io.lights.push_back({p, radius, color * options.flash}); }
    void bolt(vec3 a, vec3 z, float t, vec3 color, float gain) override { x.bolt(a, z, t, color, gain, 1, .30f, .005f, 1.6f / 60); }
    Burst& puff(vec3 p, float t, int n, vec3 color, float opacity, float size, float seconds, vec3 dir, float speed) override { return x.puff(p, t, n, color, opacity, size * .6f, size, seconds, dir, speed * .4f, speed); }
    vec3 on(int s, const char* n, vec3 rest, vec3* dir) const override { return x.skel[s] ? x.on(P, s, n, rest, dir) : vec3(0, 1, 0); }
    void dust(vec3 p, float t, float strength, float radius, vec3 along) override { x.dust(p, t, strength, radius, along); }
    vec3 soil() const override { return x.floor_.dust; }
    vec3 slab() const override { return x.floor_.slab; }
    vec3 at(int s, const char* n) const override { const int i = x.skel[s] ? x.skel[s]->find(n) : -1; return i >= 0 && size_t(i) < P[s].world.size() ? vec3(P[s].world[size_t(i)][3]) : vec3(0, 1, 0); }
    FighterLook& look(int s) override { return io.fighters[s]; }
    vec3 energy(int s) const override { return kLooks[x.id[s]].energy; }
    bool wet() const override { return x.floor_.wet > 0; }
  };
  float notes_[2][16]{}; bool second_[2]{};
  // Rain on the robots, once per tick: fine spray where drops burst on head and shoulders, water thrown off by fast fists and feet, rings and spray where a foot comes down.
  void rainOn(int s, int k, float t, float rain, const Pose* P, const FightFrame& f) {
    static const int limb[4] = {HandL, HandR, FootL, FootR}; const bool wet = floor_.soaked() && rain > 0;
    if (wet && k % 2 == s) {
      static const int top[5] = {Head, ArmL, ArmR, ArmL, Head}; uint32_t h = uint32_t(k); int j = top[int(hash(h, 21, uint32_t(s)) * 4.99f)];
      if (joint[s][j] >= 0) { vec3 p = at(P, s, j) + vec3((hash(h, 22) - .5f) * .24f, j == Head ? .16f : .13f, (hash(h, 23) - .3f) * .20f); Burst& w = water(p, t, 5, vec3(0, 1, .1f), .9f, .5f, 1.5f, .0055f); w.ext = vec3(.05f, .01f, .05f); w.gain = .5f * std::min(1.f, rain * 1.6f); last(w, .10f, .28f); }
    }
    for (int i = 0; i < 4; i++) {
      if (joint[s][limb[i]] < 0) continue; auto& F = foot_[s][i]; vec3 p = at(P, s, limb[i]), v = F.at == vec3(0) ? vec3(0) : (p - F.at) * 60.f; float speed = glm::length(v), turn = glm::length(v - F.speed); if (speed > 40) speed = 0, v = vec3(0);
      if (wet && speed > 5.5f && turn > 1.2f && f.match.now.freeze <= 0) { Burst& w = water(p, t, int(std::min(26.f, speed * 1.8f)), v * .8f + vec3(0, .8f, .2f), .45f, speed * .25f, speed * .62f, .011f); w.ext = vec3(.07f, .07f, .07f); w.gain = .5f; w.window = 1 / 60.f; last(w, .2f, .6f); }
      if (i >= 2) {
        F.low = F.low == 0 ? p.y : std::min(F.low + .0004f, p.y); bool down = p.y < F.low + .035f; float fall = std::max(0.f, -F.speed.y);
        if (down && !F.down && f.match.now.bot[s].y < .3f) { float power = std::clamp(.25f + fall * .28f + std::fabs(F.speed.x) * .05f, .25f, 1.f); stamp_[s][stampAt[s]++ & 3] = vec4(p.x, p.z, t, power);
          if (floor_.wet > 0) { Burst& w = water(vec3(p.x, .03f, p.z), t, int(18 + 60 * power), vec3(v.x * .10f, .55f, 0), .25f, .6f, 1.2f + 2.2f * power, .009f); w.shape = FloorRing; w.ext.x = .11f; w.gain = .5f; last(w, .2f, .55f); } }
        F.down = down ? true : p.y < F.low + .07f && F.down;
      }
      F.at = p; F.speed = v;
    }
  }
  // Current that has entered a robot: it runs along the limbs from joint to joint, leaves through the soles and spreads in the film of water.
  void crawl(int s, int now, const Pose* P, FrameInput& io) {
    auto& C = shock[s]; int age = now - C.from; if (age < 0 || age >= C.length) return; float left = 1 - float(age) / float(C.length), power = C.gain * std::min(1.f, left * 1.6f); int slot = now / 2;
    static const int way[14][2] = {{Head, Chest}, {Chest, ArmL}, {Chest, ArmR}, {ArmL, ElbowL}, {ArmR, ElbowR}, {ElbowL, HandL}, {ElbowR, HandR}, {Chest, Hips}, {Hips, KneeL}, {Hips, KneeR}, {KneeL, FootL}, {KneeR, FootR}, {ArmL, Hips}, {Head, ArmR}};
    auto arc = [&](vec3 a, vec3 z, float gain, int branches, float amp, float width, bool flat, uint32_t k) { Burst b; b.kind = Bolt; b.pos = a; b.ext = z; b.birth = clock - 1e-3f; b.life1 = .05f; b.count = float(1 + branches); b.cone = amp; b.s0 = width; b.color = C.color; b.gain = gain * power; b.grav = flat ? 1.f : 0.f; b.seed = hash(uint32_t(slot), k, uint32_t(s)) * 60 + 1; now_.push_back(b); };
    for (uint32_t k = 0; k < 14; k++) if (hash(uint32_t(slot), k, 91) < .35f + .4f * left) { auto off = [&](uint32_t q) { return vec3(hash(uint32_t(slot), k, q) - .5f, hash(uint32_t(slot), k, q + 1) - .5f, 0) * .20f + vec3(0, 0, .15f); }; if (joint[s][way[k][0]] < 0 || joint[s][way[k][1]] < 0) continue; arc(at(P, s, way[k][0]) + off(5), at(P, s, way[k][1]) + off(8), 1.25f, 1, .42f, .0065f, false, k); }
    if (floor_.wet > 0) for (uint32_t k = 0; k < 6; k++) { int j = k & 1 ? FootL : FootR; vec3 a = at(P, s, j); if (a.y > .35f) continue; float g = hash(uint32_t(slot), k, 71) * 2 * kPi, l = (.35f + .95f * hash(uint32_t(slot), k, 72)) * std::min(1.f, float(age) / 6 + .4f); a.y = .02f; arc(a, a + vec3(std::cos(g) * l, 0, std::sin(g) * l * .75f), 1.0f, 2, .36f, .006f, true, k + 40); }
    vec3 c = at(P, s, Chest); float beat = .75f + .25f * hash(uint32_t(slot / 2), 73); io.lights.push_back({c + vec3(0, 0, .45f), 2.2f, vec3(.30f, .62f, 1) * 1.5f * power * beat * options.flash}); if (floor_.wet > 0) io.lights.push_back({vec3(c.x, .16f, .25f), 1.7f, vec3(.25f, .58f, 1) * .8f * power * beat * options.flash}); io.fighters[s].flash = vec4(C.color, .5f * power * beat * options.flash);
  }
  // The claw path is sampled once per tick while the cut is live, then cools.
  void claw(int s, const FightFrame& f, const Pose* P, float t) {
    const BotState& b = f.match.now.bot[s]; const auto& q9 = f.match.now.sig[s]; const bool two = q9.stage == 2 && b.action() == Signature, on = id[s] == 9 && b.action() == Signature && (two ? b.frame >= q9.hold - 1 && b.frame <= q9.hold + float(rules::kSecondActive) + 3 : b.frame >= 10 && b.frame <= 19); if (!on) { if (!two) second_[s] = false; return; }
    if (two && !second_[s]) clear(s), second_[s] = true; const int h = two && f.match.now.wear[s].left < 28 ? int(HandL) : hand(f.match, s);      // the second claw is the other hand (anim/sig/brass_onyx.h)
    int j = joint[s][h]; if (j < 0) return; const mat4& M = P[s].world[size_t(j)]; vec3 tip = vec3(M[3]) + glm::normalize(vec3(M[1])) * .16f, across = glm::normalize(vec3(M[0]) + vec3(0, .001f, 0));
    if (std::fabs(across.y) + std::fabs(across.x) < .5f) across = glm::normalize(vec3(across.x, 1, across.z));
    static const char* const claws[4] = {"index_03_", "middle_03_", "ring_03_", "pinky_03_"}; const char* side = h == HandL ? "L" : "R";
    for (int k = 0; k < 4; k++) { vec4* q = trail[s * 4 + k]; vec3 p = tip + across * ((float(k) - 1.5f) * .040f); if (int c = skel[s]->find(std::string(claws[k]) + side); c >= 0) { const mat4& C = P[s].world[size_t(c)]; p = vec3(C[3]) + glm::normalize(vec3(C[1])) * .085f; } int n = 0; while (n < kTrailPoints && q[n].w >= 0) n++; if (n && glm::length(vec3(q[n - 1]) - p) < .004f) continue; if (n && t - q[0].w > 1.2f) n = 0, clear(s); if (n == kTrailPoints) { memmove(q, q + 1, sizeof(vec4) * (kTrailPoints - 1)); n--; } q[n] = vec4(p, t); }
  }
  void clear(int s) { for (int k = 0; k < 4; k++) for (auto& p : trail[s * 4 + k]) p = vec4(0, 0, 0, -1); }

 public:
  void load(const Fighter fighters[2], const std::string& arena) override {
    static const char* const names[16] = {"hips", "spine_03", "neck", "head", "forearm_L", "hand_L", "forearm_R", "hand_R", "thigh_L", "shin_L", "foot_L", "thigh_R", "shin_R", "foot_R", "upperarm_L", "upperarm_R"};
    for (int s = 0; s < 2; s++) { id[s] = std::clamp(fighters[s].id, 0, 9); steam[s] = fighters[s].name == "brass"; fire_[s] = fighters[s].name == "onyx" && fighters[s].skeleton().find("x_vent_L") >= 0; sand_[s] = fighters[s].name == "anubis" && fighters[s].skeleton().find("x_collar_01_L") >= 0; own_[s] = fighters[s].skeleton().find(id[s] == 3 ? "x_exhaust_L" : "x_ear_01_L") >= 0; skel[s] = &fighters[s].skeleton(); body[s].clear(); for (int i = 0; i < 16; i++) { joint[s][i] = skel[s]->find(names[i]); if (joint[s][i] >= 0 && i != HandL && i != HandR && i != FootL && i != FootR) body[s].push_back(joint[s][i]); } if (int m = skel[s]->find("spine_02"); m >= 0) body[s].push_back(m); }
    floor_ = ground(arena); reset();
  }
  void reset() override {
    live.clear(); now_.clear(); glows.clear(); tick = -1; memset(notes_, 0, sizeof notes_); second_[0] = second_[1] = false; cough_[0] = cough_[1] = -999; koTick = -1; fallen = false; serial = 0; for (auto& q : arc_) q = {}; clock = lag = 0; bigAt = -9; calm = 1; oldFreeze = 0; for (auto& c : shock) c = {}; for (auto& q : marks) q = {}; for (int s = 0; s < 2; s++) { stampAt[s] = 0; for (auto& q : stamp_[s]) q = vec4(0, 0, -9, 0); for (auto& q : foot_[s]) q = {}; } for (int s = 0; s < 2; s++) { sigFrame[s] = -1; hp[s] = kMaxHp; ended[s] = false; heat_[s] = 0; dents[s].clear(); clear(s); for (auto& w : wound[s]) w = {}; }
  }
  void update(const FightFrame& f, const Pose poses[2], FrameInput& io) override {
    const Match& m = f.match; const auto& g = m.now; int now = int(m.time * 60 + .5f); if (now < tick) reset();
    // Effect clock: match time, with a crawl through the frozen KO contact.
    // In the hit stop it runs at kHold, so that the contact stands for as long as the engine holds the pose.
    if (!g.result && now > std::max(tick, 0)) { int n = now - std::max(tick, 0), held = std::min(oldFreeze, n); for (auto& e : f.events) if (g.freeze > 0 && (e.type == FightEvent::Hit || e.type == FightEvent::Blocked || e.type == FightEvent::Clash)) held = std::max(held, now - e.tick); lag += float(held) * (1 - kHold) / 60; } oldFreeze = g.result ? 0 : int(g.freeze);
    clock = m.time - lag + (m.frozen() && !g.result ? f.sub * kHold : f.alpha) / 60 + (g.result && g.ticks ? float(7 - m.freezeKO) * .25f / 60 : 0); now_.clear();
    for (int s = 0; s < 2; s++) paint_[s] = io.fighters[s].paint.w > 0 ? vec3(io.fighters[s].paint) : kLooks[id[s]].paint;
    float slow = m.slowmo();
    for (auto& e : f.events) {
      float t = std::min(clock, float(e.tick) / 60 - lag);
      switch (e.type) {
        case FightEvent::Hit: case FightEvent::Blocked: case FightEvent::Clash: contact(e, f, poses, t); hp[e.side] = g.bot[e.side].hp; break;
        case FightEvent::Slam: if (e.act == Thrown) slam(e.side, e.pos.x, t, f, poses); else { dust(e.pos, t, .8f, .3f); sparks(e.pos + vec3(0, .05f, .1f), t, 18, vec3(0, .4f, .3f), 1, 1, 4, 18); } break;
        case FightEvent::Land: dust(e.pos, t, id[e.side] == 3 || id[e.side] == 8 ? .55f : .32f, .2f); break;
        case FightEvent::Jump: dust(e.pos, t, .28f, .16f); break;
        case FightEvent::PartLost: lost(e, poses, t); break;
        case FightEvent::Ko: if (e.strength > 0) {
          koTick = e.tick; koSide = e.side; fallen = e.act == Throw; bool thrown = e.act == Throw; vec3 p = thrown ? vec3(g.bot[e.side].x, .25f, .15f) : e.pos + vec3(0, 0, .12f); float face = g.bot[1 - e.side].face; vec3 way = thrown ? vec3(0, 1, .2f) : vec3(face, .38f, .22f);
          strike(4, 1, p, way, t, 1 - e.side, e.side, f, poses);
          // No larger flash: a moment. All the water on both robots stands in the air and catches the lights of the arena, the armour opens where it was hit.
          { Burst& c = chips(p, t - .02f, 12, paint_[e.side], .45f, way * .6f + vec3(0, .6f, .35f), 1.2f, 4.5f, .05f, .15f); c.cone = 1; Burst& d = chips(p, t - .02f, 8, vec3(.06f), 1, way + vec3(0, .4f, .4f), 1, 4, .04f, .10f); d.cone = 1; } oil(p, t, 26, vec3(face, .5f, .3f), .7f, 1, 4.8f);
          for (int s = 0; s < 2; s++) for (int j : {Head, Chest, ArmL, ArmR, ElbowL, ElbowR, Hips, KneeL, KneeR}) if (joint[s][j] >= 0 && !((j == ElbowL && g.wear[s].left >= 28) || (j == ElbowR && g.wear[s].right >= 28) || ((j == KneeL || j == KneeR) && std::max(g.parts[s].lead, g.parts[s].rear) >= 32))) {
            vec3 q = at(poses, s, j); if (floor_.soaked()) { Burst& w = water(q, t - .02f, s == e.side ? 170 : 80, vec3(s == e.side ? face * .7f : 0, .75f, .2f), 1, .4f, s == e.side ? 3.4f : 1.6f, .027f); w.ext = vec3(.16f, .16f, .18f); w.drag = 2.6f; w.grav = 3.2f; w.gain = 1.2f; last(w, .7f, 1.5f); } else if (s == e.side) { Burst& m = puff(q, t, 2, floor_.dust, .15f, .08f, .16f, 1.2f, vec3(face * .5f, .6f, .1f), .3f, 1.4f, .8f, true); m.drag = 3; } }
          vec3 feet(g.bot[e.side].x, 0, .02f); ring(feet, t, vec3(0, 1, 0), .2f, 2.6f, .02f, .34f, kWhite, 0, 12, true);
          if (thrown) slam(e.side, g.bot[e.side].x, t, f, poses); } break;
        default: break;
      }
    }
    int from = tick < 0 ? std::max(0, now - 1) : tick;   // ticks that passed since the last call
    for (int s = 0; s < 2; s++) {
      const BotState& b = g.bot[s]; bool sig = b.action() == Signature && !g.result; int fr = int(b.frame);
      if (sig) {
        if (fr < sigFrame[s]) sigFrame[s] = -1; if (sigFrame[s] < 0) { ended[s] = false; iceFrom[s] = b.x; if (id[s] == 9) clear(s); }
        for (int k = sigFrame[s] + 1; k <= fr; k++) signatureTick(s, k, clock - (m.frame(s, f.alpha) - float(k)) / 60, f, poses); sigFrame[s] = fr;
      }
      if (id[s] == 6 && !ended[s] && sigFrame[s] >= 0 && (!sig || b.used || fr >= 35)) { shatter(s, clock); ended[s] = true; } if (!sig) sigFrame[s] = -1;
      if (sig) signatureNow(s, f, poses, io);
      if (m.delay <= 0 && !g.result) { const Act a = b.action(); const bool more = g.sig[s].stage == 2 && ((a == Upper && id[s] == 0) || (a == Dive && id[s] == 2)); const float fr2 = m.frame(s, f.alpha); Lend lend(*this, poses, io, s, clock - fr2 / 60); fx::sig::picture({f, g, b, g.bot[1 - s], g.sig[s], g.sig[1 - s], s, id[s], a == Signature || more, more, m.stands(s), fr2, now, now - from, clock, options.flash, notes_[s]}, lend); }
      crawl(s, now, poses, io);
      for (int k = std::max(from + 1, now - 240); k <= now; k++) {
        float t = std::min(clock, float(k) / 60 - lag);
        for (int w = 0; w < 5; w++) if (wound[s][w].from >= 0 && k > wound[s][w].from) bleed(s, w, k - wound[s][w].from, t, k, poses);
        if (now - k > 90) continue;
        if (b.action() == Hit && b.y < .02f && std::fabs(b.vx) > .035f && k % 3 == 0) { vec3 p = at(poses, s, k % 2 ? FootL : FootR); dust(vec3(p.x, 0, p.z), t, .10f, .05f, vec3(b.vx > 0 ? 1 : -1, 0, 0)); Burst& q = sparks(vec3(p.x, .02f, p.z + .05f), t, 4, vec3(b.vx > 0 ? -.3f : .3f, .5f, .4f), .8f, .6f, 2.6f, 14); last(q, .08f, .25f); }   // skid
        if (g.chill[s] > 0 && k % 5 == 0) { Burst& c = puff(at(poses, s, int(hash(uint32_t(k), 9) * 13.9f)), t, 1, kFrost, .15f, .06f, .10f, 1.1f, vec3(0, -1, .1f), .05f, .3f, .5f, true); c.grav = .5f; }
        bool dead = koTick >= 0 && s == koSide; int since = k - koTick;
        if (dead && !fallen && at(poses, s, Hips).y < .42f) { fallen = true; slam(s, at(poses, s, Hips).x, t, f, poses); }      // the floor answers
        if (dead && since > 8 && since % (since < 80 ? 4 : 9) == 0) { puff(at(poses, s, Chest) + vec3(0, .05f, .02f), t, 1, kSmoke, .26f, .06f, .10f, 2, vec3(.1f, 1, 0), .3f, .8f, .25f, true); if (hash(uint32_t(k), 77) < .22f) sparks(at(poses, s, hash(uint32_t(k), 78) < .5f ? Neck : Chest) + vec3(0, 0, .1f), t, 8, vec3(0, .8f, .4f), .8f, .6f, 3, 18); }
        else if (!g.result && b.hp < kMaxHp * .28f && k % 11 == 0) { puff(at(poses, s, Chest) + vec3(-b.face * .10f, .05f, 0), t, 1, kSmoke, .16f, .04f, .06f, 1.5f, vec3(-b.face * .2f, 1, 0), .3f, .7f, .2f, true); if (hash(uint32_t(k), 5, uint32_t(s)) < .10f) sparks(at(poses, s, Chest) + vec3(0, -.1f, .14f), t, 6, vec3(0, .3f, .7f), .8f, .6f, 2.4f, 16); }
      }
      if (steam[s] && now != tick && now % 3 == 0) chimneys(s, now, float(now) / 60 - lag, g.result && b.hp <= 0 ? .1f : (1 - saturate(b.cooldown / 225.f)) * (.3f + .7f * b.hp / kMaxHp), poses);
      if (id[s] == 3 && own_[s] && now != tick && now % 3 == 0 && b.hp > 0) { Act a = b.action(); exhaust(s, now, float(now) / 60 - lag, a != Idle && a != Block && a != Duck, b.hp < kMaxHp * .28f, poses); }
      if (id[s] == 3 && own_[s] && now != tick && b.hp > 0) grumble(s, now, float(now) / 60 - lag, b, g.parts[s].head < 32, poses); if (id[s] == 3 && own_[s] && now != tick && b.hp > 0 && b.y < .01f) tread(s, float(now) / 60 - lag, b, poses);
      if (sand_[s] && now != tick && b.hp > 0) sand(s, clock, poses);
      if (now != tick && now % 3 == 0 && b.hp > 0 && cold(s)) valves(s, now, float(now) / 60 - lag, poses);
      if (now != tick && now % 2 == 0 && b.hp > 0 && fire_[s]) scrape(s, float(now) / 60 - lag, poses);
      if (id[s] == 5 && own_[s] && now != tick) spring(s, b.y, float(now) / 60 - lag, poses);
      if (now != tick) breathe(s, now, float(now) / 60 - lag, poses);
      if (now != tick) rainOn(s, now, float(now) / 60 - lag, io.life ? io.life->rain : floor_.wet, poses, f);
      if (now != tick) claw(s, f, poses, float(now) / 60 - lag);
      if (id[s] == 9) for (int k = 0; k < 4; k++) if (trail[s * 4 + k][1].w >= 0) { Burst x; x.kind = Trail; x.param = float(s * 4 + k); x.s0 = k == 3 ? .005f : .0075f; x.life1 = .20f; x.gain = 3.2f; x.seed = float(k) * 5.3f + 1; now_.push_back(x); }
      // Fracture faces cool in four seconds, a beaten robot loses power.
      FighterLook& look = io.fighters[s]; float hot = heat_[s] > 0 ? std::exp(-(clock - heat_[s]) * .85f) : 0; look.heat = .02f + .98f * hot; look.dentCount = 0; for (int q = 0; q < 4; q++) { float age = clock - stamp_[s][q].z; look.stamps[q] = vec4(stamp_[s][q].x, stamp_[s][q].y, age, age >= 0 && age < 1.2f && floor_.wet > 0 ? stamp_[s][q].w : 0.f); }
      if (id[0] == id[1] && s) look.eye = vec4(1, .22f, .06f, 1); else if (look.paint.w > 0) look.eye = vec4(kLooks[id[s]].energy, 1);      // the second of two equal robots looks out of other eyes
       for (auto& d : dents[s]) { Dent x = d.d; float q = clock - d.birth; x.depth *= 1 + 1.6f * std::exp(-q * 16) * std::cos(q * 46); x.radius *= 1 + .5f * std::exp(-q * 16); look.dents[look.dentCount++] = x; }      // the plate gives further than it stays and springs back
      if (auto& q = marks[s]; q.joint >= 0) { float y = (clock - q.birth) / q.seconds; if (y >= 0 && y < 1) { look.hit = vec4(vec3(poses[s].world[size_t(q.joint)] * vec4(q.local, 1)), q.radius); look.hitTone = vec4(q.tone * (1 - y) * (1 - y), q.guard ? 1.f : 0.f); } }
      if (koTick >= 0 && s == koSide) { float a = float(now - koTick); look.power = a < 70 ? (hash(uint32_t(now / 3), 31) < a / 70 ? .12f : 1.f) * (1 - .4f * a / 70) : a < 78 ? .5f : .0f; } else if (b.hp < kMaxHp * .28f && hash(uint32_t(now / 4), uint32_t(s) + 60) < .06f) look.power = .35f;
      hp[s] = b.hp;
    }
    // The arena steps back for the knockout: the key light sinks and returns, once.
    if (g.result && koTick >= 0) io.dim *= 1 - .45f * smooth((clock - (float(koTick) / 60 - lag)) / .02f) * (1 - smooth((clock - (float(koTick) / 60 - lag) - .16f) / .45f));
    if (g.freeze > 0 || m.frozen()) calm = .25f; else calm += (1 - calm) * (1 - std::exp(-float(std::max(0, now - from)) / 16)); io.shutter *= calm;      // short exposure at the contact, so that the pose reads
    tick = now;
    std::erase_if(live, [&](const Live& l) { float end = l.dies > 0 ? l.dies : l.b.birth + l.b.window + l.b.life1; return clock > end; });
    std::erase_if(glows, [&](const Glow& l) { return clock > l.birth + l.life; }); std::stable_sort(glows.begin(), glows.end(), [](auto& a, auto& b) { return a.birth > b.birth; });
    for (auto& l : glows) { if (io.lights.size() >= 8) break; float x = std::max(0.f, clock - l.birth) / l.life; io.lights.push_back({l.pos, l.radius, l.color * (1 - x) * (1 - x)}); }
    all.clear(); for (auto& l : live) { all.push_back(l.b); auto& b = all.back(); if (floor_.gravity > 0) { if (b.kind == float(Flake) || b.kind == float(Slab) || b.kind == float(Shade)) { b.grav = std::min(b.grav, floor_.gravity); b.drag = std::min(b.drag, .05f); } else if (b.kind == float(Puff) && b.color == floor_.dust) b.gain *= .35f; } } all.insert(all.end(), now_.begin(), now_.end());
    painter.set(all, trail, {clock, 1 / 60.f * (.35f + .65f * slow), floor_.gloss, options.warp});
  }
  void compute(const wgpu::CommandEncoder& e, const FrameContext& c) override { painter.compute(e, c); }
  void transparent(const wgpu::RenderPassEncoder& p, const FrameContext& c) override { painter.draw(p, c); }
  int count(int what) const { return what == 0 ? painter.particles() : what == 1 ? painter.draws() : int(live.size()); }
} *current;
}  // namespace
std::unique_ptr<Effects> makeEffects() { auto p = std::make_unique<Fx>(); current = p.get(); return p; }
}  // namespace kb
// Settings page: 0..1 each. Flash also scales the lights of impacts, warp the refraction.
extern "C" EMSCRIPTEN_KEEPALIVE void kb_fx_options(float flash, float warp, float density) { kb::options = {glm::clamp(flash, 0.f, 1.f), glm::clamp(warp, 0.f, 1.f), glm::clamp(density, .1f, 1.f)}; }
extern "C" EMSCRIPTEN_KEEPALIVE int kb_fx_count(int what) { return kb::current ? kb::current->count(what) : 0; }   // 0 particles, 1 draws, 2 bursts
