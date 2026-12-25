#include "fight/match.h"
namespace kb {
const char* const kFighterNames[10] = {"volt", "ronin", "halo", "titan", "viper", "echo", "frost", "anubis", "brass", "onyx"};
MoveTiming moveTiming(int a, int id) { const auto& m = rules::kMoves[moveRow(a, id)]; return {m.startup, m.active, m.duration}; }
void Match::begin(const FightState& s, bool intro) {
  now = prev = s; events.clear(); time = 0; delay = intro ? 112 : 1; age = slamAge = 100; slamX = 0; freezeKO = 0; endBeat = 0; running = true; over = false; stand_[0] = stand_[1] = {};
}
float Match::slowmo() const { float f = now.bot[0].frame; if (!now.result || !now.ticks || f >= 32) return 1; float force = 1 - smooth(f / 32); return .42f + .58f * (1 - force); }
float Match::alpha(float acc) const { if (delay > 0) return 0; if (now.result && now.ticks) { if (freezeKO) return 0; if (now.bot[0].frame < 22) return endBeat; } return frozen() ? 0 : acc; }
// The rules let the frame of a signature stand still while its pose is held (Ronin, Anubis) and while Ronin waits
// after turning a blow aside. The picture has then already reached the end of that frame and stays there; when the
// frame goes on, one tick leads over. Without this a held pose trembles between two frames.
float Match::frame(int i, float a) const { const Stand& s = stand_[i]; const float f = now.bot[i].frame; return s.on ? s.at : s.leaves ? s.at + (f + 1 - s.at) * a : f + a; }
void Match::stand() {
  for (int i = 0; i < 2; i++) {
    auto &b = now.bot[i], &o = prev.bot[i]; Stand& s = stand_[i]; if (prev.freeze > 0 && !prev.result) { if (b.act != o.act) s = {}; continue; }      // the hit stop holds everything
    const bool on = b.action() == Signature && o.action() == Signature && b.frame == o.frame && now.sig[i].hold != prev.sig[i].hold;
    if (on) { if (!s.on) s.at = o.frame + 1; s.on = true; s.leaves = false; } else { s.leaves = s.on && b.action() == Signature && b.frame > o.frame; s.on = false; }
  }
}
void Match::tick(int input) {
  if (!running || over) return;
  if (now.result) {
    if (freezeKO > 0) { freezeKO--; return; }
    if (now.bot[0].frame < 22 && now.ticks) { endBeat += .42f; if (endBeat < 1) return; endBeat--; }
  }
  time += 1 / 60.f;
  if (delay > 1) { delay--; prev = now; return; }
  FightState n = now;
  if (!step || !step(input, n)) return;
  if (delay > -100000) delay--;
  prev = now; now = n; age++; slamAge++; stand();
  auto fire = [&](FightEvent e) { e.tick = int(time * 60 + .5f); events.push_back(e); };
  for (int i = 0; i < 2; i++) {
    auto &b = now.bot[i], &o = prev.bot[i]; auto at = vec3(b.x, b.y, 0);
    if (b.act != o.act || (b.attacking() && b.frame < o.frame)) {
      fire({FightEvent::Start, i, int(b.act), at}); if (b.action() == Air && !o.y) fire({FightEvent::Jump, i, 0, vec3(b.x, 0, 0)});
    }
    if (!b.y && o.y > 0) {
      bool slam = o.action() == Thrown || o.action() == Tripped; if (slam) { slamAge = 0; slamX = b.x; }
      fire({slam ? FightEvent::Slam : FightEvent::Land, i, int(o.act), vec3(b.x, 0, 0), slam ? 1.4f : .3f});
    }
    const float* w = &now.wear[i].left; const float* v = &prev.wear[i].left; const float* p = &now.parts[i].head; const float* q = &prev.parts[i].head;
    for (int k = 0; k < 3; k++) { float lim = k == 2 ? 26 : 28; if (w[k] >= lim && v[k] < lim) fire({FightEvent::PartLost, i, 0, vec3(b.x, b.y + (k == 2 ? .49f : 1.39f), 0), 1.2f, 0, k}); if (p[k] >= 32 && q[k] < 32) fire({FightEvent::PartLost, i, 0, vec3(b.x, b.y + (k ? .49f : 1.72f), 0), 1.4f, 0, 3 + k}); }
  }
  if (now.event != prev.event) {
    int kind = int(now.kind), victim = 1 - int(now.attacker); bool light = kind == Jab || kind == Low || kind == AirJab; age = 0;
    fire({now.feedback == 6 ? FightEvent::Clash : kind == 1 ? FightEvent::Blocked : FightEvent::Hit, victim, kind, vec3(now.ex, now.ey, 0), kind == 1 ? .35f : light ? .4f : 1.f, int(now.feedback)});
  }
  if (now.result && !prev.result) { finishStyle = 1 - finishStyle; freezeKO = now.ticks ? 7 : 0; if (now.result < 3) fire({FightEvent::Ko, now.result == 1 ? 1 : 0, int(now.kind), vec3(now.ex, now.ey, 0), now.ticks ? 1.8f : 0.f}); }
  if (now.result && now.bot[0].frame == 25) fire({FightEvent::Winner, now.result == 2 ? 1 : 0});
  if (now.result && now.bot[0].frame > 146) over = true;
}
}  // namespace kb
