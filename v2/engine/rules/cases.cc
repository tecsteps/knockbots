// The rules and the 36 cases for native tests: link this instead of fight2.cpp. See src/anim/sig_test.cc.
#include "fight2.cpp"
#include "cases.h"
static Player* player = nullptr;
extern "C" int case_count() { return kCases; }
extern "C" const char* case_name(int i) { return cases[i].slug; }
extern "C" int case_robot(int i) { return cases[i].id; }
// Behind the 36: Viper's way through, chosen later and later (rules: up to frame startup + 13).
static const int late[] = {4, 8, 11, 12, 13}; constexpr int kLate = sizeof late / sizeof *late;
static int through() { for (int i = 0; i < kCases; i++) if (cases[i].id == 4 && cases[i].keys == 'a') return i; return 0; }
extern "C" int late_count() { return kLate; }
extern "C" int late_frame(int i) { return moves[20].startup + late[i]; }
extern "C" int late_case() { return through(); }
extern "C" void case_begin(int i, int side, int wall) { lateFrom = i < kCases ? 0 : late_frame(i - kCases); if (i >= kCases) i = through(); delete player; player = new Player(cases[i], side, wall); }
extern "C" void case_step(int t) { player->step(t); }
