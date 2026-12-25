#include "anim/director.h"
#include "anim/rigfile.h"
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <map>
extern "C" { void* state(); void reset(int, int, int, unsigned); void step(int, int); }
using namespace kb; using namespace kb::anim;
static const char* const N[10] = {"volt","ronin","halo","titan","viper","echo","frost","anubis","brass","onyx"};
// Played by contacts.sh. Per picture: tick, half, freeze flag, 2x(state x y act frame duration vy), lowest metal of the VICTIM: hips+back, head, handL, handR, kneeL, kneeR, footL, footR, thigh; then turned[8]x2, foot[2][3]x2
int main(int argc, char** argv) {
  std::string dir = "assets/fighters"; auto pack = slurp(dir + "/clips/shared.kba"); std::vector<Bone> bones[10]; std::vector<uint8_t> own[10]; Shell shell[10];
  for (int i = 0; i < 10; i++) { bones[i] = modelBones(dir + "/" + N[i] + ".kbm"); own[i] = slurp(dir + "/clips/" + N[i] + ".kba"); auto sh = slurp(dir + "/clips/shell_" + N[i] + ".bin"); for (auto& [k, s] : shells(sh.data(), sh.size())) shell[i] = std::move(s); }
  struct Case { const char* name; int key, foe; float hp; int ticks; float gap; int lame; } cases[] = {
    {"throw", KeyGrab, 0, 150, 110, 1.2f, 0}, {"trip", KeyDown|KeyKick, 0, 150, 110, 1.4f, 0}, {"upper", KeyDown|KeyRight|KeyPunch, 0, 150, 130, 1.15f, 0}, {"sig", KeySpecial, 0, 150, 150, 1.3f, 0}, {"air", KeyDown|KeyRight|KeyPunch, KeyJump, 150, 130, 1.15f, 0}, {"block", KeyPunch, KeyGuard, 150, 60, 1.3f, 0},
    {"ko_jab", KeyPunch, 0, 1, 130, 1.3f, 0}, {"ko_trip", KeyDown|KeyKick, 0, 1, 130, 1.4f, 0}, {"ko_upper", KeyDown|KeyRight|KeyPunch, 0, 1, 130, 1.15f, 0}, {"ko_throw", KeyGrab, 0, 1, 130, 1.2f, 0}, {"throw_lame", KeyGrab, 0, 150, 110, 1.2f, 1}, {"ko_lame", KeyDown|KeyPunch, 0, 1, 130, 1.3f, 2}, {"jump", 0, KeyJump, 150, 100, 2.6f, 0}, {"jumpf", 0, KeyJump|KeyRight, 150, 100, 3.4f, 0}};
  printf("[");  bool first = true;
  for (auto& c : cases) for (int v = 0; v < 10; v++) {
    const int by = std::string(c.name) == "sig" ? (v == 9 ? 2 : 9) : 0; Director d; d.shared(pack.data(), pack.size()); int id[2] = {by, v}; Rig r[2]; for (int s = 0; s < 2; s++) { r[s].set(bones[id[s]]); if (!d.fighter(s, id[s], bones[id[s]], own[id[s]].empty() ? nullptr : own[id[s]].data(), own[id[s]].size())) return 1; d.shell(s, shell[id[s]]); }
    ::reset(by, v, -1, 1); auto* g = static_cast<FightState*>(::state()); g->bot[0].x = -c.gap / 2; g->bot[1].x = c.gap / 2; g->bot[1].hp = c.hp; if (c.lame) g->parts[1].lead = 40; if (c.lame > 1) g->parts[1].rear = 40;
    int foe = 0; Match m; m.step = [&](int k, FightState& s) { ::step(k, foe); memcpy(&s, ::state(), sizeof s); return true; }; FightState s0; memcpy(&s0, ::state(), sizeof s0); m.begin(s0, false); d.reset();
    float turned[2][8] = {}, foot[2][2][3] = {}; std::vector<quat> was[2]; bool flip[2] = {};
    printf("%s{\"case\":\"%s\",\"who\":\"%s\",\"by\":\"%s\",\"begin\":[", first ? "" : ",\n", c.name, N[v], N[by]); first = false; { float f[75]; memcpy(f, &s0, 300); for (int i = 0; i < 75; i++) printf("%s%.6g", i ? "," : "", f[i]); } printf("],\"p\":["); bool fp = true;
    const bool air = !strcmp(c.name, "air");
    for (int t = 0; t < c.ticks; t++) {
      const int k0 = air ? (t > 9 && t < 12 ? c.key : 0) : t > 14 && t < 17 ? c.key : 0; foe = c.foe == KeyGuard ? (t > 6 && t < 40 ? c.foe : 0) : t > 5 && t < 8 ? c.foe : 0; m.tick(k0);
      for (int h = 0; h < 2; h++) {
        d.frame({m, m.alpha(h * .5f), .5f / 60 * (m.freezeKO ? 0 : m.slowmo()), m.time, std::span<const FightEvent>(m.events)}); m.events.clear();
        for (int i = 0; i < 2; i++) { auto& P = d.result(i); auto& B = bones[id[i]]; size_t n = B.size(); std::vector<quat> now(n); float most[8] = {};
          for (size_t j = 0; j < n; j++) { mat3 q(P.world[j]); if (int p = B[j].parent; p >= 0) q = glm::inverse(mat3(P.world[size_t(p)])) * q; for (int e = 0; e < 3; e++) { float l = glm::length(q[e]); if (l > 1e-6f) q[e] /= l; } now[j] = glm::determinant(q) > 0 ? glm::normalize(glm::quat_cast(q)) : quat(1,0,0,0); if (was[i].size() != n || flip[i] != P.mirrored) continue;
            static constexpr struct { const char* bone; int group; } K[] = {{"upperarm_L",0},{"forearm_L",0},{"upperarm_R",1},{"forearm_R",1},{"thigh_L",2},{"shin_L",2},{"thigh_R",3},{"shin_R",3},{"spine_01",4},{"spine_02",4},{"spine_03",4},{"head",5}}; int G = -1; for (auto& b : K) if (B[j].name == b.bone) G = b.group; if (G < 0) continue; most[G] = std::max(most[G], 2 * std::acos(std::min(1.f, std::fabs(glm::dot(was[i][j], now[j]))))); }
          for (int q = 0; q < 8; q++) turned[i][q] += most[q] > .004f ? most[q] : 0; was[i] = std::move(now); flip[i] = P.mirrored;
          for (int f = 0; f < 2; f++) { size_t a = size_t(r[i].id[f ? FootR : FootL]), b = size_t(r[i].id[f ? ToeR : ToeL]); const auto& p = m.now.parts[i]; foot[i][f][0] = (f ? p.rear : p.lead) >= 32 ? 9 : std::min(P.world[a][3].y - r[i].restT[a].y, P.world[b][3].y - r[i].restT[b].y); foot[i][f][1] = P.world[b][3].x; foot[i][f][2] = P.world[b][3].z; } }
        float low[9]; std::fill(low, low + 9, 9.f); auto& P = d.result(1); auto& R = r[1];
        for (auto& q : shell[v].low) { size_t j = size_t(q.bone); int role = -1; for (int k = 0; k < Roles; k++) if (R.id[k] == q.bone) role = k; vec3 x = vec3(P.world[j] * glm::inverse(trs(R.restT[j], R.restR[j])) * vec4(q.p, 1)); int g = -1; const bool rt = role >= HandL + kSide || (role >= ClavicleL + kSide);
          if (role == Hips || role == Spine1 || role == Spine2 || role == Spine3) g = 0; else if (role == Head || role == Neck || role == Jaw) g = 1; else if (role == HandL || role == KnuckleL || role == HandL + kSide || role == KnuckleL + kSide) g = rt ? 3 : 2; else if (role == ForearmL || role == ForearmL + kSide) g = 8;
          else if (role == ShinL || role == ThighL || role == ShinL + kSide || role == ThighL + kSide) { size_t kn = size_t(R.id[rt ? ShinL + kSide : ShinL]); if (glm::length(q.p - R.restT[kn]) < .17f) g = rt ? 5 : 4; else if (role == ThighL || role == ThighL + kSide) g = 0; } else if (role == FootL || role == ToeL || role == FootL + kSide || role == ToeL + kSide) g = rt ? 7 : 6;
          if (g >= 0) low[g] = std::min(low[g], x.y); }
        printf("%s[%d,%d,%d,%.3f", fp ? "" : ",", t, h, m.frozen(), m.slowmo()); fp = false; for (float x : low) printf(",%.3f", x); for (int i = 0; i < 2; i++) { for (float x : turned[i]) printf(",%.4f", x); for (auto& f : foot[i]) for (float x : f) printf(",%.4f", x); }
        if (!h) { float f[75]; memcpy(f, &m.now, 300); printf(",["); for (int i = 0; i < 75; i++) { int32_t n; memcpy(&n, f + i, 4); bool isint = (i >= 20 && i <= 25) || (i >= 39 && i <= 44); if (isint) printf("%s%d", i ? "," : "", n); else printf("%s%.6g", i ? "," : "", std::isfinite(f[i]) ? f[i] : 0); } printf("]"); }
        printf("]"); } }
    printf("]}"); }
  printf("]\n");
}
