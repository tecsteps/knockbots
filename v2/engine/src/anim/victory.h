// Victory moves: which of a robot's own moves plays after a win, its beats for sound and voice, and
// the small bones a clip pack does not hold (lens lids, valves, hoods). All data, no robot in the code:
//   clips/victory.txt          one block per robot, written by v2/art/anim/victory/cook.py
//   clips/victory_<robot>.kba  its clips: <move> and the endless <move>_hold
#pragma once
#include "anim/breath.h"
#include "anim/clips.h"
#include "fight/match.h"
#include <algorithm>
#include <cstring>
#include <functional>
#include <map>
#include <sstream>
namespace kb::anim::victory {
enum Loss : uint32_t { ArmL = 1, ArmR = 2, LegL = 4, LegR = 8, Head = 16 };
enum Kind : uint32_t { Perfect = 1, Close = 2, Time = 4, ByThrow = 8 };
struct Beat { float frame, strength; std::string name; };
struct Key { float frame; vec3 move, turn; };                // offset from rest in the parent's axes, metres; then turned about its own, degrees
struct Bone { std::string name; std::vector<Key> keys; };
struct Shot { float frame, yaw, dist, height, eye, aside; };    // the camera: degrees round him (+ from the loser's side), metres
struct Move {
  std::string name, mood; float weight = 1; uint32_t without = 0, only = 0;   // without: losses that rule it out; only: 0 or the kinds of win it needs
  std::map<uint32_t, float> more;                            // kind of win -> times as likely
  std::map<uint32_t, std::string> variant;                   // loss -> clip that plays instead
  std::vector<Beat> beats; std::vector<Bone> bones; std::vector<Shot> shots;
  std::vector<Breath> air; std::vector<vec2> fire;              // fire: frame, gain of the robot's own fire
};
struct Cast { std::vector<vec3> seat; std::vector<Move> moves; };   // seat: the underside of the pelvis from the hip joint, for a winner without legs
using Table = std::map<std::string, Cast>;                  // by robot
inline uint32_t flags(const std::string& s, const char* letters) { uint32_t o = 0; for (char c : s) if (auto* p = strchr(letters, c); p && c) o |= 1u << (p - letters); return o; }
inline uint32_t losses(const std::string& s) { return flags(s, "abcdh"); }   // a, b: left and right arm. c, d: left and right leg. h: head
inline uint32_t kinds(const std::string& s) { return flags(s, "pctw"); }     // perfect, close, time, throw
inline Table parse(const uint8_t* p, size_t n) {
  Table t; Cast* c = nullptr; std::istringstream in(std::string(reinterpret_cast<const char*>(p), n)); std::string line;
  while (std::getline(in, line)) {
    std::istringstream l(line); std::string k, s; if (!(l >> k) || k[0] == '#') continue; if (k == "robot") { l >> s; c = &t[s]; continue; } if (!c) continue; auto* r = &c->moves;
    if (k == "seat") { vec3 p; l >> p.x >> p.y >> p.z; c->seat.push_back(p); continue; }
    if (k == "move") { Move m; l >> m.name >> m.mood >> m.weight; r->push_back(m); continue; } if (r->empty()) continue; Move& m = r->back();
    if (k == "without") l >> s, m.without = losses(s); else if (k == "only") l >> s, m.only = kinds(s); else if (k == "more") { float f = 1; l >> s >> f; m.more[kinds(s)] = f; }
    else if (k == "variant") { std::string v; l >> s >> v; m.variant[losses(s)] = v; } else if (k == "beat") { Beat b{}; l >> b.frame >> b.name >> b.strength; m.beats.push_back(b); }
    else if (k == "cam") { Shot q{}; l >> q.frame >> q.yaw >> q.dist >> q.height >> q.eye >> q.aside; m.shots.push_back(q); }
    else if (k == "air") { Breath a{}; l >> a.kind >> a.from >> a.to >> a.again >> a.strength >> a.bone >> a.at.x >> a.at.y >> a.at.z >> a.dir.x >> a.dir.y >> a.dir.z; m.air.push_back(a); }
    else if (k == "fire") { vec2 q{}; l >> q.x >> q.y; m.fire.push_back(q); }
    else if (k == "bone") { Key q{}; l >> s >> q.frame >> q.move.x >> q.move.y >> q.move.z >> q.turn.x >> q.turn.y >> q.turn.z; if (m.bones.empty() || m.bones.back().name != s) m.bones.push_back({s, {}}); m.bones.back().keys.push_back(q); }
  }
  return t;
}
inline uint32_t lost(const FightState& g, int i) { return (g.wear[i].left >= 28 ? ArmL : 0u) | (g.wear[i].right >= 28 ? ArmR : 0u) | (g.parts[i].lead >= 32 ? LegL : 0u) | (g.parts[i].rear >= 32 ? LegR : 0u) | (g.parts[i].head >= 32 ? Head : 0u); }
inline uint32_t won(const FightState& g, int i) { float hp = g.bot[i].hp; return (hp >= 149.9f ? Perfect : 0u) | (hp < 33 ? Close : 0u) | (g.ticks <= 0 ? Time : 0u) | (g.ticks > 0 && int(g.kind) == Throw ? ByThrow : 0u); }
inline std::vector<float> weights(const std::vector<Move>& all, uint32_t gone, uint32_t kind) {
  std::vector<float> w; for (auto& m : all) { float x = (m.without & gone) || (m.only && !(m.only & kind)) ? 0 : m.weight; for (auto& [k, f] : m.more) if (k & kind) x *= f; w.push_back(x); } return w;
}
// The same number for both players: only fields that stand still once the match is decided.
inline uint32_t seed(const FightState& g) { uint32_t h = 2166136261u; auto add = [&](float f) { uint32_t b; memcpy(&b, &f, 4); for (int i = 0; i < 4; i++) h = (h ^ (b >> 8 * i & 255)) * 16777619u; }; add(float(g.ticks)); for (int i = 0; i < 2; i++) { add(float(g.bot[i].hp)); add(float(g.wear[i].left)); add(float(g.wear[i].right)); add(float(g.wear[i].legs)); add(float(g.parts[i].head)); } h ^= h >> 15; h *= 0x2c1b3c6du; return h ^ h >> 12; }
inline int draw(const std::vector<float>& w, uint32_t seed) { float n = 0; for (float x : w) n += x; if (n <= 0) return -1; float r = float(seed % 65521) / 65521.f * n; int last = -1; for (size_t i = 0; i < w.size(); i++) if (w[i] > 0) { last = int(i); if ((r -= w[i]) < 0) break; } return last; }
inline Key at(const Bone& b, float f) { size_t i = 0; while (i < b.keys.size() && b.keys[i].frame <= f) i++; if (!i) return b.keys[0]; if (i == b.keys.size()) return b.keys.back(); auto &p = b.keys[i - 1], &q = b.keys[i]; float u = (f - p.frame) / std::max(.01f, q.frame - p.frame); u = u * u * (3 - 2 * u); return {f, glm::mix(p.move, q.move, u), glm::mix(p.turn, q.turn, u)}; }
inline Shot at(const std::vector<Shot>& k, float f) {
  size_t i = 0; while (i < k.size() && k[i].frame <= f) i++; if (!i) return k[0]; if (i == k.size()) return k.back(); auto &p = k[i - 1], &q = k[i]; float u = (f - p.frame) / std::max(1.f, q.frame - p.frame); u = u * u * u * (10 + u * (6 * u - 15)); auto m = [&](float a, float b) { return a + (b - a) * u; };
  return {f, m(p.yaw, q.yaw), m(p.dist, q.dist), m(p.height, q.height), m(p.eye, q.eye), m(p.aside, q.aside)};
}
struct Cue { int side; const Move* move; int beat; float length; };   // beat -1: it begins; length in frames
}  // namespace kb::anim::victory
