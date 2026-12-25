// The 36 cases of the contract as data: which robot, how far apart, which keys. One source for the test
// (src/anim/sig_test.cc), for the pictures (web/gen/cases.json: /fight/.../?case=NAME) and for the list of ticks.
// Include after fight2.cpp. keys: x plain, h button held, s button again after the contact, k kick after the hit,
// a forward / B back after the hit, f forward / b back from tick 3 on, g gauge full.
// guard of the other one: 0 none, 1 or 3 guards (low against Viper and the far wave), 2 jabs at tick 5.
#pragma once
struct Case { int id; const char *slug, *name; float d; char keys; int guard; };
static const Case cases[] = {
  {0, "volt-plain", "plain, coil empty", 1.5f, 'x', 0}, {0, "volt-finale", "coil full, second press after the hit", 1.5f, 's', 0}, {0, "volt-guarded", "guarded", 1.5f, 'x', 1},
  {1, "ronin-plain", "plain, from afar", 3.5f, 'x', 0}, {1, "ronin-held", "button held as long as possible", 3.5f, 'h', 0}, {1, "ronin-turned", "a jab meets the sword", 1.4f, 'x', 2}, {1, "ronin-guarded", "guarded", 1.5f, 'x', 1},
  {2, "halo-plain", "plain", 1.4f, 'x', 0}, {2, "halo-encore", "Kick after the hit: encore", 1.4f, 'k', 0}, {2, "halo-back", "steered back after the hit", 1.4f, 'B', 0}, {2, "halo-forward", "steered forward after the hit", 1.4f, 'a', 0}, {2, "halo-guarded", "guarded", 1.4f, 'x', 1},
  {3, "titan-close", "close: fists", 1.4f, 'x', 0}, {3, "titan-far", "far: wave", 3, 'x', 0}, {3, "titan-step", "forward held: steps in", 2.2f, 'f', 0}, {3, "titan-guarded", "close, guarded", 1.4f, 'x', 1},
  {4, "viper-plain", "plain", 1.8f, 'x', 0}, {4, "viper-through", "forward after the hit: through", 1.8f, 'a', 0}, {4, "viper-guarded", "guarded", 1.8f, 'x', 3},
  {5, "echo-plain", "plain: springs back", 1.6f, 'x', 0}, {5, "echo-over", "forward after the hit: over the head", 1.6f, 'a', 0}, {5, "echo-guarded", "guarded", 1.6f, 'x', 1},
  {6, "frost-plain", "plain: ice far", 3.5f, 'x', 0}, {6, "frost-back", "back: ice near", 3.5f, 'b', 0}, {6, "frost-guarded", "guarded", 1.6f, 'x', 1},
  {7, "anubis-plain", "plain: pull", 2.4f, 'x', 0}, {7, "anubis-back", "back: push", 2.4f, 'b', 0}, {7, "anubis-held", "button held", 2.6f, 'h', 0}, {7, "anubis-guarded", "guarded", 2.4f, 'x', 1},
  {8, "brass-plain", "plain, gauge empty", 1.7f, 'x', 0}, {8, "brass-full", "gauge full", 1.7f, 'g', 0}, {8, "brass-forward", "forward: walks while winding up", 2.0f, 'f', 0}, {8, "brass-guarded", "guarded, gauge full", 1.7f, 'g', 1},
  {9, "onyx-plain", "plain", 1.4f, 'x', 0}, {9, "onyx-second", "second press after the hit", 1.4f, 's', 0}, {9, "onyx-guarded", "second press after a guard", 1.4f, 's', 1}};
constexpr int kCases = sizeof cases / sizeof *cases;
// Plays one case. me: the side of the robot (0 left, 1 right). wall: the other one stands at the edge of the stage.
static int lateFrom = 0;      // for sig_test.cc only: 'a' waits for this frame. The latest choice of Viper is another picture than the earliest
struct Player {
  const Case& c; int me; bool hit = false; int event = 0;
  Player(const Case& c, int me, bool wall) : c(c), me(me) {
    const int other = c.id == 6 ? 0 : 6; reset(me ? other : c.id, me ? c.id : other, -1, 7);
    const float f = me ? -1.f : 1.f, mid = wall ? f * (4.6f - c.d / 2) : 0; g.b[me].x = mid - f * c.d / 2; g.b[1 - me].x = mid + f * c.d / 2;
    if (c.keys == 's' && c.id == 0) g.sig[me].charge = 3; if (c.keys == 'g') g.sig[me].charge = 5;
  }
  // Keys of tick t for the robot and the other one.
  void keys(int t, int& k, int& o) const {
    const Bot& a = g.b[me]; const bool on = a.act == Signature; const int front = a.face > 0 ? Right : Left, back = front ^ 3; const char q = c.keys; k = t == 1 ? Special : 0;
    if (q == 'h' && t >= 1 && t < 60) k = Special; if (t >= 3 && on && (q == 'f' || q == 'b')) k = q == 'f' ? front : back;
    if (hit && on && a.frame >= lateFrom) { if (q == 'a' || q == 'B') k = (q == 'a') == (me == 0) ? Right : Left; if (q == 'k') k = t & 1 ? Kick : 0; if (q == 's') k = t & 1 ? Special : 0; }
    const bool low = on && (c.id == 4 || (c.id == 3 && c.d > 1.6f)); o = c.guard == 1 || c.guard == 3 ? low ? Guard | Down : Guard : c.guard == 2 && t == 5 ? Punch : 0;
  }
  void step(int t) { int k, o; keys(t, k, o); ::step(me ? o : k, me ? k : o); see(); }      // what the engine asks for: left keys, right keys
  void see() { if (int(g.event) != event) { event = int(g.event); if (g.kind != 1 || c.keys == 's') hit = true; } }
};
