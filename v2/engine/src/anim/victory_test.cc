// Table, damage filter, kinds of win and the shared draw of the victory moves. Built and run by victory_test.sh; needs no browser.
#include "anim/victory.h"
#include <cstdio>
#include <fstream>
#include <iterator>
#include <set>
using namespace kb; using namespace kb::anim;
int bad = 0; void ok(bool b, const char* what) { printf("%s %s\n", b ? "ok  " : "FAIL", what); bad += !b; }
int main(int, char** v) {
  std::ifstream f(v[1], std::ios::binary); std::string s((std::istreambuf_iterator<char>(f)), {}); auto T = victory::parse(reinterpret_cast<const uint8_t*>(s.data()), s.size()); ok(!T.empty(), "table read");
  for (auto& [robot, cast] : T) { auto& all = cast.moves; ok(cast.seat.size() > 3, (robot + ": seat").c_str());
    ClipPack p; std::string dir = std::string(v[1]).substr(0, std::string(v[1]).rfind('/')); std::ifstream k(dir + "/victory_" + robot + ".kba", std::ios::binary); std::string b((std::istreambuf_iterator<char>(k)), {}); ok(p.load(reinterpret_cast<const uint8_t*>(b.data()), b.size()), (robot + ": pack").c_str()); ok(all.size() == 10, (robot + ": ten moves").c_str());
    bool clips = true, len = true, seam = true, cam = true; for (auto& m : all) { int a = p.find(m.name), h = p.find(m.name + "_hold"); clips &= a >= 0 && h >= 0; cam &= !m.shots.empty(); if (a < 0 || h < 0) continue; int n = p.clip(a).last; len &= n >= 60 && n <= 150; seam &= glm::distance(p.hips(a, float(n)), p.hips(h, 0)) < .002f; for (size_t t = 0; t < p.tracks.size(); t++) seam &= std::fabs(glm::dot(p.rotation(a, int(t), float(n)), p.rotation(h, int(t), 0))) > .9993f; for (auto& q : m.beats) len &= q.frame <= n + 480;      // the end pose goes on: its second beats come twice, 240 frames apart
      }
    ok(clips, "move and hold for each"); ok(len, "2 to 5 seconds, beats inside it or the end pose"); ok(seam, "the hold begins where the move ends"); ok(cam, "a camera for each");
    int least = 99; for (uint32_t gone = 0; gone < 32; gone++) { auto w = victory::weights(all, gone, 0); int n = 0; for (float x : w) n += x > 0; auto c = victory::weights(all, gone, victory::Close); int nc = 0; for (float x : c) nc += x > 0; least = std::min(least, std::max(n, nc)); } printf("     fewest moves with any damage: %d\n", least); ok(least >= 3, "three moves with any damage (close win)");
    auto w = victory::weights(all, 0, 0); std::set<int> seen; FightState g{}; g.ticks = 900; bool same = true; for (int i = 0; i < 400; i++) { g.bot[0].hp = 40 + float(i % 100); g.wear[1].left = float(i / 7); g.ticks = float(900 - i); FightState o = g; o.bot[0].frame = 33; o.bot[1].x = 2; int a = victory::draw(w, victory::seed(g)); same &= a == victory::draw(w, victory::seed(o)); seen.insert(a); }
    size_t open = 0; for (float x : w) open += x > 0; ok(same, "both players draw the same"); ok(seen.size() == open, "every open move is drawn, no other");
  }
  return bad;
}
