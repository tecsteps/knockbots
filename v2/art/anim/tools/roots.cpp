// Runs the shipped fight.cpp natively and prints what the engine does to the
// root (x, y relative to the frame-0 position, in the fighter's own forward
// direction) during every action. Freeze ticks are skipped, so index = clip frame.
#include "../../../../fight.cpp"
#include <cstdio>
#include <vector>
static bool firstOut = true;
static void place(float d) { g.b[0].x = -d / 2; g.b[1].x = d / 2; }
static void out(const char *name, const std::vector<float> &x, const std::vector<float> &y, float dist, int dur) {
  printf("%s\n \"%s\": {\"dist\": %.4f, \"duration\": %d, \"x\": [", firstOut ? "" : ",", name, dist, dur);
  firstOut = false;
  for (size_t i = 0; i < x.size(); i++) printf("%s%.5f", i ? "," : "", x[i]);
  printf("], \"y\": [");
  for (size_t i = 0; i < y.size(); i++) printf("%s%.5f", i ? "," : "", y[i]);
  printf("]}");
}
struct Rec {
  std::vector<float> x, y; float x0 = 0; int act, last = -1; float dist = 0; int dur = 0; bool done = false;
  void see(const Bot &b, const Bot &o, int face0) {
    if (done) return;
    if (int(b.act) != act) { if (last >= 0) done = true; return; }
    int f = int(b.frame);
    if (f == last) return;
    if (last < 0) { x0 = b.x; dist = absf(o.x - b.x); }
    last = f; dur = int(b.duration);
    x.push_back((b.x - x0) * face0); y.push_back(b.y);
  }
};
// attacker holds `pre` for n ticks, then taps `key`
static void run(const char *name, const char *victimName, int type, int act, int key, int hold, float dist, int vact, int jump = 0) {
  reset(type, 0, -1, 1);
  g.b[0].hp = g.b[1].hp = 150;
  if (dist > 0) place(dist);
  Rec a, v; a.act = act; v.act = vact;
  for (int t = 0; t < jump; t++) step(t == 0 ? Jump | hold : hold, 0);
  for (int t = 0; t < 150; t++) {
    step(t == 0 ? key | hold : hold, 0);
    a.see(g.b[0], g.b[1], 1); v.see(g.b[1], g.b[0], -1);
  }
  if (name) out(name, a.x, a.y, a.dist, a.dur);
  if (victimName) out(victimName, v.x, v.y, v.dist, v.dur);
}
int main() {
  printf("{");
  run("jab", 0, 0, Jab, Punch, 0, 3, -1);
  run("boot", 0, 0, Boot, Kick, 0, 3.5, -1);
  run("throw", 0, 0, Throw, Grab, 0, 3, -1);
  run("low", 0, 0, Low, Punch, Down, 3, -1);
  run("sweep", 0, 0, Sweep, Kick, Down, 3.5, -1);
  run("upper", 0, 0, Upper, Punch, Down | Right, 3, -1);
  run("signature", 0, 0, Signature, Special, 0, 4, -1);
  { const char *sig[] = {0, "sig_ronin", "sig_halo", "sig_titan", "sig_viper", "sig_echo", "sig_frost", "sig_anubis", "sig_brass", "sig_onyx"};
    for (int t = 1; t < 10; t++) run(sig[t], 0, t, Signature, Special, 0, 4, -1); }
  run("roundhouse", 0, 0, Roundhouse, Kick, Left, 4, -1);
  run("headbutt", 0, 0, Headbutt, Punch, Left, 3, -1);
  run("backfist", 0, 0, Backfist, Punch, Guard, 3, -1);
  run("dive", 0, 0, Dive, Kick, 0, 3.5, -1, 1);
  run("airjab", 0, 0, AirJab, Punch, 0, 3.5, -1, 1);
  run("dive_late", 0, 0, Dive, Kick, 0, 3.5, -1, 14);
  run("airjab_late", 0, 0, AirJab, Punch, 0, 3.5, -1, 14);
  run("jump", 0, 0, Air, Jump, 0, 3.5, -1);
  run(0, "hit_by_jab", 0, Jab, Punch, 0, 1.5, Hit);
  run(0, "hit_by_low", 0, Low, Punch, Down, 1.4, Hit);
  run(0, "hit_by_boot", 0, Boot, Kick, 0, 1.7, Hit);
  run(0, "hit_by_roundhouse", 0, Roundhouse, Kick, Left, 1.9, Hit);
  run(0, "hit_by_headbutt", 0, Headbutt, Punch, Left, 1.2, Hit);
  run(0, "hit_by_backfist", 0, Backfist, Punch, Guard, 1.6, Hit);
  run(0, "hit_by_upper", 0, Upper, Punch, Down | Right, 1.25, Hit);
  run(0, "hit_by_signature", 0, Signature, Special, 0, 2.2, Hit);
  run(0, "tripped", 0, Sweep, Kick, Down, 1.6, Tripped);
  run("throw_hit", "thrown", 0, Throw, Grab, 0, 1.25, Thrown);
  printf("\n}\n");
}
