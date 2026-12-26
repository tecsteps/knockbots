// Client shell: owns the match clock, the camera, the modules and the frame loop.
// JavaScript supplies fight.wasm steps, input, and the HUD (web/app.js).
#include "app/hook_example.h"
#include "app/own.h"
#include "fight/camera.h"
#include "fight/placeholder.h"
#include "life/life.h"
#include "life/weather.h"
#include "lights/robotlights.h"
#include "modules.h"
#include "show/show.h"
#if __has_include("anim/module.h")
#include "anim/module.h"      // std::unique_ptr<Animator> makeAnimator();
#define KB_ANIM 1
#endif
#if __has_include("physics/module.h")
#include "physics/module.h"   // std::unique_ptr<Physics> makePhysics();
#define KB_PHYSICS 1
#endif
#if __has_include("fx/module.h")
#include "fx/module.h"        // std::unique_ptr<Effects> makeEffects();
#define KB_FX 1
#endif
#include <emscripten/emscripten.h>
#include <emscripten/html5.h>
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <map>

// Module.fightStep(input, ptr) advances the rules (fight2.wasm) and
// copies the rules::kWords words of its state to ptr. Returns 1 when a confirmed tick was delivered.
EM_JS(int, js_fight_step, (int input, float* out), { return Module['fightStep'](input, out) ? 1 : 0 });
EM_JS(void, js_event, (int type, int side, int act, float x, float y, float strength, int feedback, int part), { if (Module['onFightEvent']) Module['onFightEvent'](type, side, act, x, y, strength, feedback, part) });
EM_JS(void, js_life, (const char* name, int phase, float x, float y, float z), { if (Module['onLifeEvent']) Module['onLifeEvent'](UTF8ToString(name), ['pass', 'stutter', 'out', 'strike', 'on'][phase], x, y, z) });
EM_JS(void, js_status, (const char* s), { if (Module['onStatus']) Module['onStatus'](UTF8ToString(s)) });

namespace kb {
namespace {
struct App {
  Renderer renderer; Match match; FightCamera cam; Fighter fighter[2]; EnvPtr env; std::string arena;
  std::unique_ptr<Animator> anim; std::unique_ptr<Physics> phys; std::unique_ptr<Effects> fx; std::unique_ptr<RenderHook> example, weather, beams; std::unique_ptr<RobotLights> lamps = makeRobotLights(); Camera lampCam; Life life; Show show; bool strobes = false; uint32_t lifeSeed = 1; bool lifeCalm = false, lifeOff = false; double lifeAt = 0;
  Pose pose[2]; std::vector<Rows> palette[2], prevPalette[2]; bool wasMirrored[2] = {}; FrameInput in; std::map<std::string, fmt::Grade> grades;
  FightState predicted{}; bool hasPredicted = false, paused = false, gpuReady = false, gradeSet = false, manual = false, freeCam = false, empty = false;
  Camera cam0; double last = 0; float acc = 0; int input = 0, tap = 0; float speed = kGameSpeed; uint32_t frames = 0; size_t firstBytes = 0; float studio = 0;
  float owed = 0; bool shown = false, fresh = false;       // manual mode: simulated seconds that no picture has shown yet; the picture of this tick exists
  own::Instruments dials[2];
  // For the sound: how far the joints of each group have turned so far (radians), and where both feet are. Read by kb_moves.
  struct Moves { float turned[2][8] = {}, foot[2][2][3] = {}; std::vector<quat> was[2]; bool flip[2] = {}; } moves;
  std::vector<FightEvent> pending; vec4 paint[2] = {vec4(0), vec4(0)};

  void init(int tier) {
    Quality q = Quality::of(Tier(std::clamp(tier & 255, 0, 3))); q.drop(uint32_t(tier) >> 8 & 255); q.debug = tier >> 16 & 1; assets::init(q.textureFirst, q.textureFull); renderer.init(q);
#ifdef KB_ANIM
    anim = makeAnimator();
#else
    anim = makePlaceholderAnimator();
#endif
#ifdef KB_PHYSICS
    phys = makePhysics();
#endif
#ifdef KB_FX
    fx = makeEffects(); renderer.setHook(fx.get());
#endif
    weather = makeWeather(fx.get()); beams = makeBeams(weather.get()); renderer.setHook(beams.get());
    match.step = [](int i, FightState& s) { return js_fight_step(i, reinterpret_cast<float*>(&s)) != 0; };
    gpuReady = true;
  }
  vec4 coat(int i) const { return i && fighter[0].id == fighter[1].id && paint[i].w <= 0 ? (fighter[i].name == "frost" ? kSecondFrost : kSecond) : paint[i]; }
  static constexpr vec4 kSecondFrost{.270f, .028f, .023f, 1};      // oxide red
  static constexpr vec4 kSecond{.60f, .64f, .68f, 1};      // two equal robots and nobody chose a colour: the second one is white
  bool attached[2] = {false, false}, fxLoaded = false;
  void load(int side, int id, const std::string& name, const std::string& url) { fighter[side].id = id; fighter[side].name = name; fighter[side].model = assets::model(url); attached[side] = false; fxLoaded = false; pose[side].world.clear(); prevPalette[side].clear(); }
  void loadArena(const std::string& name, const std::string& url) { arena = name; env = assets::environment(url); renderer.setEnvironment(env); gradeSet = false; fxLoaded = false; }
  bool loaded() {
    for (int i = 0; i < 2; i++) { if (!fighter[i].model || !fighter[i].model->ready) return false; if (!attached[i]) { anim->load(i, fighter[i]); if (phys) phys->load(i, fighter[i]); attached[i] = true; } }
    if (!env || !env->ready || (env->model && !env->model->ready)) return false;
    if (!gradeSet) { renderer.setGrade(env->head.grade); gradeSet = true; if (env->head.grade.robotLights > 0) lamps->load(); lamps->calm(lifeCalm); life.load(env, lifeSeed, lifeCalm); life.seek(lifeAt); show.load(life, env, lifeSeed); show.full(strobes); if (!show.active()) cam.shakeScale = 1; }
    if (fx && !fxLoaded) { fx->load(fighter, arena); fxLoaded = true; }
    return anim->ready() && (env->head.grade.robotLights <= 0 || lamps->ready());
  }
  // Room of the arena: the box its first reflection capture stands in, else its probes.
  void robotLights(const FightFrame& f, FrameInput& io, float clock) {
    auto& H = env->head; bool r = H.reflProbes > 0; io.lampClock = clock; lamps->update(f, fighter, palette, H.grade.robotLights, glm::make_vec3(r ? H.refl[0].bmin : H.probeMin), glm::make_vec3(r ? H.refl[0].bmax : H.probeMax), io);
  }
  // What the arena feels of the fight: events (bells, birds, gusts, leaves) and the bodies that walk through the leaves.
  void feel(const glm::vec4* a, int n, const glm::vec4* b, int m, float dt) {
    if (lifeOff || empty) return; using E = FightEvent;
    for (auto& e : pending) { int on = e.type == E::Hit ? fmt::OnHit : e.type == E::Slam ? fmt::OnSlam : e.type == E::Land ? fmt::OnLand : e.type == E::Ko ? fmt::OnKo : e.type == E::Winner ? fmt::OnVictory : -1; if (on >= 0) life.react(uint32_t(on), e.strength, on == fmt::OnLand || on == fmt::OnSlam ? vec3(e.pos.x, 0, 0) : e.pos); }
    if (n && m) life.bodies(a, n, b, m, dt);
  }
  void begin(const FightState& s, bool intro) { match.begin(s, intro); life.forget(); cam.reset(); acc = owed = 0; shown = fresh = false; for (auto& p : pose) p.world.clear(); for (auto& p : prevPalette) p.clear(); if (phys) phys->reset(); if (fx) fx->reset(); lamps->reset(); show.reset(); pending.clear(); }
  void tick() { int k = input | tap; if (match.delay > 5) tap = 0; int before = match.delay; match.tick(k); if (before <= 1) tap = 0; for (auto& e : match.events) { pending.push_back(e); js_event(e.type, e.side, e.act, e.pos.x, e.pos.y, e.strength, e.feedback, e.part); } match.events.clear(); }

  float beat() const { return (match.over ? 1 : match.freezeKO ? 0 : match.slowmo()) / 60; }   // presentation seconds of the last tick

  // Parts that are visible for the current damage. Module names: v2/art contract.
  static uint64_t visible(const Model& m, const FightState& g, int i, bool mirrored) {
    uint64_t v = ~0ull & ~m.modulesWith("wound_") & ~m.modulesWith("cap_") & ~m.modulesWith(mirrored ? "decal@" : "decal_flip@");
    auto lose = [&](std::string part, bool wound = true) { std::string side = part.substr(part.size() - 1), stem = part.substr(0, part.size() - 2); std::vector<std::string> gone{part}; if (stem == "arm") gone.push_back("pauldron_" + side); if (stem == "leg") gone.push_back("shin_" + side);
      for (auto& p : gone) v &= ~(m.moduleBit(p) | m.moduleBit("decal@" + p) | m.moduleBit("decal_flip@" + p)); if (wound) v |= m.moduleBit("wound_" + part); };
    auto& w = g.wear[i]; auto& p = g.parts[i];
    if (w.left >= 28) lose("arm_L"); if (w.right >= 28) lose("arm_R"); if (w.legs >= 26) { lose("shin_L", false); lose("shin_R", false); } if (p.lead >= 32) lose("leg_L"); if (p.rear >= 32) lose("leg_R");
    for (int s = 0; s < 2; s++) if ((s ? w.right : w.left) >= 13) { std::string n = s ? "pauldron_R" : "pauldron_L"; v &= ~(m.moduleBit(n) | m.moduleBit("decal@" + n) | m.moduleBit("decal_flip@" + n)); }
    if (p.head >= 32) { v &= ~(m.moduleBit("head") | m.moduleBit("decal@head") | m.moduleBit("decal_flip@head")); v |= m.moduleBit("wound_head"); }
    return v;
  }
  // Shared bones every robot has (contract, section 3). Halfway points fill the long limbs.
  static void body(const Skeleton& s, const Pose& p, FighterLook& L) {
    struct Ball { const char *a, *b; float r; }; static constexpr Ball k[] = {{"hips", nullptr, .19f}, {"spine_03", nullptr, .25f}, {"head", nullptr, .15f}, {"hand_L", nullptr, .12f}, {"hand_R", nullptr, .12f}, {"thigh_L", "shin_L", .13f}, {"thigh_R", "shin_R", .13f}, {"shin_L", nullptr, .10f}, {"shin_R", nullptr, .10f}, {"shin_L", "foot_L", .12f}, {"shin_R", "foot_R", .12f}, {"foot_L", nullptr, .11f}, {"foot_R", nullptr, .11f}, {"toe_L", nullptr, .09f}, {"toe_R", nullptr, .09f}};
    for (auto& b : k) { int i = s.find(b.a), j = b.b ? s.find(b.b) : i; if (i >= 0 && j >= 0) L.body[L.bodyCount++] = vec4((vec3(p.world[size_t(i)][3]) + vec3(p.world[size_t(j)][3])) * .5f, b.r); }
  }
  // Height in the wear order above which about an eighth of the paint lies (measured on the wear maps): bare at half health.
  static float wornAt(const std::string& n) { static constexpr struct { const char* n; float t; } k[] = {{"volt", .18f}, {"ronin", .19f}, {"halo", .38f}, {"titan", .14f}, {"viper", .23f}, {"echo", .35f}, {"frost", .18f}, {"anubis", .16f}, {"brass", .19f}, {"onyx", .20f}}; for (auto& x : k) if (n == x.n) return x.t; return .30f; }
  static void burnt(const Skeleton& s, const FightState& g, int side, FighterLook& L) {
    auto& w = g.wear[side]; auto& p = g.parts[side]; const struct { const char* bone; float r; } k[5] = {{"head", p.head >= 32 ? .24f : 0.f}, {"upperarm_L", w.left >= 28 ? .28f : w.left >= 13 ? .17f : 0.f}, {"upperarm_R", w.right >= 28 ? .28f : w.right >= 13 ? .17f : 0.f}, {"thigh_L", p.lead >= 32 ? .28f : 0.f}, {"thigh_R", p.rear >= 32 ? .28f : 0.f}};
    for (int j = 0; j < 5; j++) if (int i = s.find(k[j].bone); i >= 0) L.soot[j] = vec4(vec3(s.joints[size_t(i)].bind[3]), k[j].r);
  }
  // Where the soles are over the floor, for the shade right under them. A lost foot has none.
  static void soles(const Skeleton& s, const Pose& p, const FightState& g, int side, FighterLook& L) {
    for (int k = 0; k < 2; k++) {
      int a = s.find(k ? "foot_R" : "foot_L"), b = s.find(k ? "toe_R" : "toe_L"); L.soles[k * 2 + 1] = vec4(9, 0, 0, 0); if (a < 0 || b < 0 || g.wear[side].legs >= 26 || (k ? g.parts[side].rear : g.parts[side].lead) >= 32) continue;
      vec3 A(p.world[size_t(a)][3]), B(p.world[size_t(b)][3]); vec2 d(B.x - A.x, B.z - A.z); float l = glm::length(d); d = l > 1e-3f ? d / l : vec2(1, 0);
      float h = std::max(0.f, std::min(A.y - s.joints[size_t(a)].bind[3].y, B.y - s.joints[size_t(b)].bind[3].y)); L.soles[k * 2] = vec4(A.x - d.x * .07f, A.z - d.y * .07f, B.x + d.x * .06f, B.z + d.y * .06f); L.soles[k * 2 + 1] = vec4(h, .075f, 0, 0);
    }
  }
  // Balls along every part that lies around, from the joints it still has: where its shadow falls.
  static void strewn(FrameInput& io) {
    static constexpr struct { const char *part; const char* bone[4]; float r; } k[] = {{"arm_L", {"upperarm_L", "forearm_L", "hand_L"}, .10f}, {"arm_R", {"upperarm_R", "forearm_R", "hand_R"}, .10f}, {"leg_L", {"thigh_L", "shin_L", "foot_L"}, .11f}, {"leg_R", {"thigh_R", "shin_R", "foot_R"}, .11f}, {"head", {"head"}, 0}, {"pauldron_L", {"pauldron_L"}, 0}, {"pauldron_R", {"pauldron_R"}, 0}, {"shin_L", {"shin_L"}, 0}, {"shin_R", {"shin_R"}, 0}};
    io.loose.clear();
    for (auto& d : io.draws) for (auto& b : k) {
      const Model& M = *d.model; const uint64_t bit = d.fighter < -1 ? M.moduleBit(b.part) & d.modules : 0; if (!bit) continue;
      auto put = [&](int j, vec3 p, float r) { const Rows& m = d.palette[size_t(j)]; vec4 q(p, 1); io.loose.push_back({glm::dot(m.r[0], q), glm::dot(m.r[1], q), glm::dot(m.r[2], q), r}); };
      if (b.r > 0) { vec4 last(0); for (int i = 0; i < 3; i++) if (int j = M.skeleton.find(b.bone[i]); j >= 0) { put(j, vec3(M.skeleton.joints[size_t(j)].bind[3]), b.r); vec4 now = io.loose.back(); if (last.w > 0) io.loose.push_back((last + now) * .5f); last = now; } break; }      // a shell that flew off on its limb is part of it
      vec3 lo(1e9f), hi(-1e9f); for (auto& p : M.prims) if (bit >> p.module & 1) lo = glm::min(lo, glm::make_vec3(p.bmin)), hi = glm::max(hi, glm::make_vec3(p.bmax)); const int j = M.skeleton.find(b.bone[0]); if (j < 0 || lo.x > hi.x) continue;
      const vec3 h = (hi - lo) * .5f; const int a = h.x > h.y && h.x > h.z ? 0 : h.y > h.z ? 1 : 2; const float r = (h.x + h.y + h.z - h[a]) * .5f; for (float g : {-1.f, 1.f}) { vec3 p = (hi + lo) * .5f; p[a] += g * std::max(0.f, h[a] - r); put(j, p, r); }
    }
  }
  // Groups: arm L R, leg L R, torso, head, what opens and shuts (lids, hood, jaw, valves), what hangs on (tail, wings, horns). Dials and antennas make no sound.
  void listen(int i) {
    static constexpr struct { const char* bone; int group; } k[] = {{"upperarm_L", 0}, {"forearm_L", 0}, {"upperarm_R", 1}, {"forearm_R", 1}, {"thigh_L", 2}, {"shin_L", 2}, {"thigh_R", 3}, {"shin_R", 3}, {"spine_01", 4}, {"spine_02", 4}, {"spine_03", 4}, {"head", 5}};
    auto& s = fighter[i].model->skeleton; auto& P = pose[i]; auto& was = moves.was[i]; const size_t n = s.joints.size(); std::vector<quat> now(n); float most[8] = {};
    for (size_t j = 0; j < n; j++) {
      mat3 m(P.world[j]); if (int p = s.joints[j].parent; p >= 0) m = glm::inverse(mat3(P.world[size_t(p)])) * m; for (int c = 0; c < 3; c++) { float l = glm::length(m[c]); if (l > 1e-6f) m[c] /= l; }
      now[j] = glm::determinant(m) > 0 ? glm::normalize(glm::quat_cast(m)) : quat(1, 0, 0, 0); if (was.size() != n || moves.flip[i] != P.mirrored) continue;
      int g = -1; for (auto& b : k) if (s.joints[j].name == b.bone) g = b.group; const bool own = g < 0 && s.joints[j].name.starts_with("x_") && s.joints[j].name != "x_flywheel"; if (own) { auto has = [&](std::initializer_list<const char*> l) { for (auto w : l) if (s.joints[j].name.find(w) != std::string::npos) return true; return false; }; g = has({"lid", "shutter", "hatch", "eye", "hood", "fang", "jaw", "valve", "door", "visor", "grate", "mask", "hat", "brace_L", "brace_R", "vent_"}) ? 6 : has({"tail", "wing", "feather", "ring", "flap", "horn", "chain", "ear_", "damper", "heel", "tasset", "sode", "hook", "mane", "crest", "collar", "x_shoulder", "gauge"}) ? 7 : -1; } if (g < 0) continue;
      most[g] = std::max(most[g], 2 * std::acos(std::min(1.f, std::fabs(glm::dot(was[j], now[j])))));
    }
    for (int g = 0; g < 8; g++) moves.turned[i][g] += most[g] > .004f ? most[g] : 0; was = std::move(now); moves.flip[i] = P.mirrored;
    for (int f = 0; f < 2; f++) { int a = s.find(f ? "foot_R" : "foot_L"), b = s.find(f ? "toe_R" : "toe_L"); if (a < 0 || b < 0) { moves.foot[i][f][0] = 9; continue; } vec3 A(P.world[size_t(a)][3]), B(P.world[size_t(b)][3]); const auto& p = match.now.parts[i];
      moves.foot[i][f][0] = (f ? p.rear : p.lead) >= 32 ? 9 : std::min(A.y - s.joints[size_t(a)].bind[3].y, B.y - s.joints[size_t(b)].bind[3].y); moves.foot[i][f][1] = B.x; moves.foot[i][f][2] = B.z; }
  }
  // Pixels a metre of the nearest robot or torn-off part fills (parts wear the maps of their robot). From about 410 on the finest level of his maps is seen (820 texels a metre), below nobody can tell when it arrives.
  float closeUp(const Camera& c) const { float d = 1e9f; for (auto& f : in.fighters) d = std::min(d, glm::length(glm::max(glm::max(f.boundsMin - c.eye, c.eye - f.boundsMax), vec3(0)))); for (auto& b : in.loose) d = std::min(d, glm::length(vec3(b) - c.eye) - b.w); return float(renderer.stats().height) / (2 * std::tan(c.fovy * .5f) * std::max(d, .1f)); }
  bool lateNow = false;
  void draw(float dt) {
    if (!loaded() || !renderer.ready()) return;
    if (!match.running) return;
    // Deterministic mode: a picture shows the ticks since the last one, however often it is drawn.
    const bool repeat = manual && shown; float k = paused ? 0 : match.freezeKO ? 0 : match.slowmo(), pdt = manual ? (repeat ? 0 : owed) : dt * k * speed; FightFrame f{match, match.alpha(acc), pdt, match.time + (match.frozen() ? 0 : acc / 60), pending, hasPredicted ? &predicted : nullptr, acc, repeat}; if (manual) owed = 0, shown = true, fresh = false;
    in.draws.clear(); in.lights.clear(); in.time = f.time; in.dt = pdt; in.dim = 1; in.flash = 0; in.repeat = repeat; in.shutter = manual ? speed : 1;
    feel(in.fighters[0].body, in.fighters[0].bodyCount, in.fighters[1].body, in.fighters[1].bodyCount, paused ? 0 : dt);
    in.life = lifeOff ? life.still() : life.frame(); for (auto& e : life.events) js_life(life.eventName(e.name), e.phase, e.pos.x, e.pos.y, e.pos.z); life.events.clear();
    for (int i = 0; i < 2; i++) { pose[i].world.resize(size_t(fighter[i].model->skeleton.size()), mat4(1)); anim->pose(i, f, pose[i]); }
    if (phys) phys->step(f, pose); for (int i = 0; i < 2; i++) { own::drive(fighter[i], f.bot(i), f.dt, dials[i], pose[i], i, !strobes, match.now.sig[i].charge / 5); own::cover(fighter[i], match.now.parts[i].head >= 32, f.dt, dials[i], pose[i]); } for (int i = 0; i < 2; i++) listen(i);
    for (int i = 0; i < 2; i++) {
      auto& M = *fighter[i].model; auto& J = M.skeleton.joints; std::vector<Rows> now(J.size()); vec3 lo(1e9f), hi(-1e9f);
      for (size_t j = 0; j < J.size(); j++) { now[j] = rows(pose[i].world[j] * J[j].invBind); vec3 p(pose[i].world[j][3]); lo = glm::min(lo, p); hi = glm::max(hi, p); }
      if (!repeat || prevPalette[i].size() != now.size()) prevPalette[i] = palette[i].size() == now.size() && !prevPalette[i].empty() && wasMirrored[i] == pose[i].mirrored ? palette[i] : now; palette[i] = std::move(now); wasMirrored[i] = pose[i].mirrored; /* at a flip left and right change names: nothing moved */ if (prevPalette[i].empty()) prevPalette[i] = palette[i];
      FighterLook& L = in.fighters[i]; L = {}; L.paint = coat(i); L.boundsMin = lo - .24f; L.boundsMax = hi + .24f; body(M.skeleton, pose[i], L); soles(M.skeleton, pose[i], match.now, i, L); burnt(M.skeleton, match.now, i, L); const BotState& b = f.bot(i); L.flash = vec4(1, .9f, .75f, b.flash * .02f);
      DrawModel d; d.model = &M; d.palette = palette[i]; d.prevPalette = prevPalette[i]; d.fighter = i; d.mirrored = pose[i].mirrored; d.wear = saturate(1 - b.hp / kMaxHp); d.modules = visible(M, match.now, i, pose[i].mirrored); if (phys) d.modules = phys->modules(i, d.modules); if (!empty) in.draws.push_back(d);
    }
    if (phys) phys->draw(in); strewn(in);
    // The rules hit at one height for all robots. Where the drawn fist or foot is clearly somewhere else, sparks, flash and dent go there. Picture only.
    for (auto& e : pending) if (e.type == FightEvent::Hit || e.type == FightEvent::Blocked || e.type == FightEvent::Ko) { vec3 at = e.pos; if (anim->touch(1 - e.side, at)) { float off = glm::length(at - e.pos); if (off > .10f && off < .8f) e.pos = at; } }
    if (fx) fx->update(f, pose, in); for (int i = 0; i < 2; i++) own::look(fighter[i], f.bot(i), f.time, in.fighters[i], pose[i].fire, pose[i].eyes, dials[i].lamp), in.fighters[i].tone.w = wornAt(fighter[i].name);
    in.calm = limiter && !paused ? std::max(dt, 1e-4f) : 0; in.show = nullptr; if (!lifeOff && show.active()) { auto in_ = [&](const char* n) { return fighter[0].name == n || fighter[1].name == n; }; show.guests(in_("viper") || in_("titan"), in_("titan") || in_("volt") || in_("brass") || in_("anubis")); show.update(in.life, f, paused ? 0 : dt, in); }
    float aspect = std::max(.3f, aspectRatio()); Camera c = cam.update(match, aspect, pdt, acc); anim->camera(aspect, c); if (freeCam) { bool cut = c.cut; c = cam0; c.cut = cut; } in.camera = c; if (assets::offered() && (c.cut || lateNow || closeUp(c) < 400)) { assets::exchange(); lateNow = false; } life.look(perspectiveRev(c.fovy, aspect, c.near) * glm::lookAtRH(c.eye, c.target, vec3(0, 1, 0)), c.eye); robotLights(f, in, manual ? (repeat ? 0 : 1 / 30.f) : paused ? 0 : dt);
    renderer.render(in); pending.clear(); frames++;
    if (!firstBytes) firstBytes = assets::downloaded(); assets::refine();
  }
  // Runs pose and camera smoothing without drawing, so N ticks look the same in one jump or live.
  void simOnly() {
    if (!loaded()) return; const float dt = beat(); FightFrame f{match, match.alpha(0), dt, match.time, pending, nullptr};
    for (int i = 0; i < 2; i++) { pose[i].world.resize(size_t(fighter[i].model->skeleton.size()), mat4(1)); anim->pose(i, f, pose[i]); }
    if (phys) phys->step(f, pose); for (int i = 0; i < 2; i++) { own::drive(fighter[i], f.bot(i), f.dt, dials[i], pose[i], i, !strobes, match.now.sig[i].charge / 5); own::cover(fighter[i], match.now.parts[i].head >= 32, f.dt, dials[i], pose[i]); }
    if (fx) { FrameInput scratch; for (int i = 0; i < 2; i++) scratch.fighters[i].paint = coat(i); fx->update(f, pose, scratch); }
    { float aspect = std::max(.3f, aspectRatio()); Camera c = cam.update(match, aspect, dt); anim->camera(aspect, c); lampCam = c; renderer.past(freeCam ? cam0 : c); }
    for (int i = 0; i < 2; i++) { auto& J = fighter[i].model->skeleton.joints; palette[i].resize(J.size()); for (size_t j = 0; j < J.size(); j++) palette[i][j] = rows(pose[i].world[j] * J[j].invBind); prevPalette[i] = palette[i]; }
    if (env->head.grade.robotLights > 0) { FrameInput scratch; scratch.camera = lampCam; robotLights(f, scratch, 1 / 30.f); }
    pending.clear();
  }
  float aspectRatio() const { auto& s = renderer.stats(); return s.height ? float(s.width) / float(s.height) : css; }
  float css = 16 / 9.f; bool limiter = false;
  void frame(double now) {
    float ms = last ? float(std::min(100.0, now - last)) : 16.7f; last = now; if (!gpuReady || gpu.lost) return;
    if (manual) return;
    if (match.running && !paused && loaded() && renderer.ready()) { acc += ms * .06f * speed; while (acc >= 1) { tick(); acc -= 1; } }
    if (!paused && match.running) life.advance(double(ms) / 1000);          // the world keeps real time while the fight runs at half speed
    draw(ms / 1000); renderer.frameTime(ms);
  }
} *app;
}  // namespace
}  // namespace kb
using namespace kb;
#define API extern "C" EMSCRIPTEN_KEEPALIVE
API void kb_start(int tier) {   // bits 0-7 tier, 8-15 features to drop, 16 debug views, 17-18 tests only: pretend that this graphics card draws wrongly (gpu.h, initGpu)
  app = new App;
  static int t; t = tier;
  initGpu("#view", tier >> 17 & 3, [](bool ok, const char* m) { if (!ok) return js_status((std::string("error:") + m).c_str()); app->init(t); js_status("gpu"); });
}
API void kb_frame(double now) { if (app) app->frame(now); }
EM_JS(int, js_fingers, (), { return globalThis['matchMedia']('(pointer: coarse)')['matches'] ? 1 : 0 });
API void kb_resize(int w, int h, float dpr) { app->css = float(w) / float(std::max(1, h)); app->cam.view(float(w), float(std::max(1, h)), js_fingers()); app->renderer.resize(uint32_t(w), uint32_t(h), dpr); }
API void kb_fighter(int side, int id, const char* name, const char* url) { app->load(side, id, name, url); }
// A robot without its own body yet wears Volt's in its own colour: linear rgb and amount, 0 = as it was painted.
API void kb_paint(int side, float r, float g, float b, float amount) { app->paint[side & 1] = vec4(r, g, b, amount); }
API void kb_arena(const char* name, const char* url) { app->loadArena(name, url); }
API int kb_loaded() { return app && app->gpuReady && app->loaded() && app->renderer.ready() && assets::complete(); }
API int kb_playable() { return app && app->gpuReady && app->loaded() && app->renderer.ready() && !assets::pending(); }
API void kb_progress(float* out) { out[0] = float(assets::requested() - assets::pending()); out[1] = float(assets::requested()); out[2] = float(assets::downloaded()); out[3] = app ? app->renderer.pipelineProgress() : 0; }
API void kb_begin(const float* state, int intro) { FightState s; memcpy(&s, state, sizeof s); app->begin(s, intro); }
// Continue after a device loss: no intro, clock restored by the page.
API void kb_resume(const float* state, int delay, int over) { FightState s; memcpy(&s, state, sizeof s); app->begin(s, false); app->match.delay = delay; app->match.over = over; }
API void kb_input(int held, int tap) { app->input = held; app->tap |= tap; }
API void kb_pause(int p) { app->paused = p; }
API int kb_clock(int what) { auto& m = app->match; switch (what) { case 0: return m.delay; case 1: return m.over; case 2: return m.age; case 3: return int(m.time * 60 + .5f); case 4: return int(app->frames); case 5: return app->paused; default: return 0; } }
// For the sound, once per picture: eye, target, fovy of the camera just used, frozen, slow motion (0 while the K.O. stands still)
API void kb_audio(float* o) { auto& c = app->in.camera; auto& m = app->match; o[0] = c.eye.x; o[1] = c.eye.y; o[2] = c.eye.z; o[3] = c.target.x; o[4] = c.target.y; o[5] = c.target.z; o[6] = c.fovy; o[7] = m.frozen(); o[8] = m.freezeKO ? 0 : m.slowmo(); }
// For the sound, once per picture, per side: 8 sums of joint turns in radians (App::listen), then for the left and the right foot: height of the sole over its rest, x, z
API void kb_moves(float* o) { for (int i = 0; i < 2; i++) { for (float v : app->moves.turned[i]) *o++ = v; for (auto& f : app->moves.foot[i]) for (float v : f) *o++ = v; } }
API void kb_late_now() { app->lateNow = true; }      // put the next offered maps in without waiting for a moment when nobody sees it
API float kb_close_up() { return app->closeUp(app->in.camera); }
API int kb_late_waiting() { return assets::offered(); }
API int kb_words() { return rules::kWords; }      // the page refuses rules or a picture engine of another version
API const float* kb_state() { return reinterpret_cast<const float*>(&app->match.now); }
API void kb_predict(const float* s) { app->hasPredicted = s; if (s) memcpy(&app->predicted, s, sizeof(FightState)); }
// Deterministic mode for tests: ticks run only here, then one frame is drawn.
API void kb_manual(int on) { app->manual = on; }
API void kb_speed(float s) { app->speed = std::clamp(s, .1f, 2.f); }
API void kb_advance(int ticks, int input) { app->acc = 0; app->input = input; for (int i = 0; i < ticks; i++) { if (app->fresh) app->simOnly(); /* a tick that no picture showed still moves bodies, debris, effects and camera */ app->tick(); app->owed = app->beat(); app->shown = false; app->fresh = true; } }
API void kb_draw(float dt) { app->draw(dt); }
API void kb_camera(int on, float ex, float ey, float ez, float tx, float ty, float tz, float fovDeg) { app->freeCam = on; app->cam0.eye = vec3(ex, ey, ez); app->cam0.target = vec3(tx, ty, tz); app->cam0.fovy = glm::radians(fovDeg); }
API void kb_debug(int v) { app->renderer.setDebugView(v); }
API void kb_empty(int on) { app->empty = on; }      // arena only, for comparisons with the path tracer
API void kb_hook_example() { app->example = makeHookExample(); app->renderer.setHook(app->example.get()); }
// Ambient life: seed and reduced motion before the arena loads, then its own clock. off: draw the arena as it was baked.
API void kb_life(int seed, int calm, int off) { app->lifeSeed = uint32_t(seed); app->lifeCalm = calm; app->cam.calm = calm; app->life.calm(calm); app->lamps->calm(calm); app->lifeOff = off & 1; app->life.without = off; }
API void kb_life_at(double t) { app->lifeAt = t; app->life.seek(t); }
API void kb_life_step(double dt) { app->life.advance(dt); app->lifeAt = app->life.time(); }
API float kb_life_gain(int i, int target) { return app->life.gain(i, target); }      // -1 past the last channel; target: 1 only for signs that can fail
API double kb_life_time() { return app->life.time(); }
API void kb_life_fail(const char* channel, double dark) { app->life.force(app->life.channel(channel), dark); }
// Light show: place in the music (section, beat), and how hard the lamps may flash (0 soft, the default; 1 full strobe).
API void kb_show(int section, float beat) { app->show.clock(section, beat); }
API void kb_show_dim(int on) { app->show.dim(on); }      // the show of Overdrive under Soft
API void kb_lights(int full) { app->strobes = full; app->show.full(full); app->cam.shakeScale = full ? 1.f : .3f; }
API void kb_soft(int on) { app->limiter = on; }      // the flash limiter of the soft lights in an arena without a show
API void kb_test_event(int type, int side, int act, float strength, float x) { FightEvent e{}; e.type = decltype(e.type)(type); e.side = side; e.act = decltype(e.act)(act); e.strength = strength; e.pos = vec3(x, 1.3f, 0); e.tick = int(app->match.time * 60 + .5f); app->pending.push_back(e); }      // test/flash.mjs: blows at the worst moments
API void kb_between(float ticks) { app->acc = ticks; }      // deterministic mode: draw between two ticks, as the live game does
API const float* kb_show_info() { return app->show.info(); }
API void kb_scale(float s) { app->renderer.setScale(s); }
API int kb_errors() { return int(gpu.errors); }
API void kb_timer(int on) { gpuTimer.enabled = on; gpuTimer.reset(); }
// Test hook: a real device loss, handled like any other.
API void kb_lose() { gpu.device.Destroy(); }
API const char* kb_info() {
  static std::string s; auto& t = app->renderer.stats(); char b[400];
  snprintf(b, sizeof b, "{\"draws\":%d,\"triangles\":%d,\"width\":%d,\"height\":%d,\"scale\":%.3f,\"cpuMs\":%.2f,\"gpuSpanMs\":%.3f,\"errors\":%u,\"timestamps\":%d,\"bc\":%d,\"astc\":%d,\"tier\":%d,\"downloadedAtStart\":%zu,\"downloaded\":%zu,\"passes\":", t.draws, t.triangles, t.width, t.height, double(t.scale), double(t.cpuMs), double(gpuTimer.total()), gpu.errors, gpu.timestamps, gpu.bc, gpu.astc, int(app->renderer.quality().tier), app->firstBytes, assets::downloaded());
  s = std::string(b) + gpuTimer.json() + "}"; return s.c_str();
}
// Live tuning: exposure, contrast, saturation, temperature, tint, vignette, bloom, bloomRadius, sharpen, gain, gamma, lift.
API void kb_grade(const char* name, float v) {
  auto g = app->renderer.grade(); std::string n = name; struct { const char* n; float* p; } f[] = {{"exposure", &g.exposure}, {"contrast", &g.contrast}, {"saturation", &g.saturation}, {"temperature", &g.temperature}, {"tint", &g.tint}, {"vignette", &g.vignette}, {"bloom", &g.bloom}, {"bloomRadius", &g.bloomRadius}, {"sharpen", &g.sharpen}};
  for (auto& x : f) if (n == x.n) *x.p = v; if (n == "gain") for (float& x : g.gain) x = v; if (n == "gamma") for (float& x : g.gamma) x = v; if (n == "lift") for (float& x : g.lift) x = v; app->renderer.setGrade(g);
}
