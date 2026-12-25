// shellcook OUT MODEL.kbm ...   body shapes of the named robots into one file, see arms.h
#include "anim/shellcook.h"
#include <cstdio>
using namespace kb; using namespace kb::anim;
int main(int argc, char** argv) {
  std::vector<uint8_t> out; auto put = [&](const void* p, size_t n) { auto* b = static_cast<const uint8_t*>(p); out.insert(out.end(), b, b + n); }; ShellHeader h{{'K', 'B', 'S', '2'}, uint32_t(argc - 2)}; put(&h, sizeof h);
  for (int i = 2; i < argc; i++) {
    std::string f = argv[i], n = f.substr(f.rfind('/') + 1); n = n.substr(0, n.find('.')); cookshell::Mesh m; if (!cookshell::read(f, m)) { printf("%s: cannot read\n", f.c_str()); return 1; }
    ShellEntry e{}; strncpy(e.name, n.c_str(), 15); std::vector<vec3> v[4]; for (int s = 0; s < 2; s++) v[s] = cookshell::metal(m, s, false, 120), v[2 + s] = cookshell::metal(m, s, true, 56); for (int s = 0; s < 2; s++) e.fore[s] = uint32_t(v[s].size()), e.hand[s] = uint32_t(v[2 + s].size());
    auto low = cookshell::ends(m); e.low = uint32_t(low.size());
    std::vector<std::pair<int, cookshell::Field>> F; for (int r : {Spine3, Spine2, Hips}) if (auto q = cookshell::field(m, r); !q.d.empty()) F.push_back({r, std::move(q)}); e.grids = uint32_t(F.size()); put(&e, sizeof e); printf("%-8s", n.c_str());
    for (auto& [role, q] : F) { ShellGrid g{role, {q.min.x, q.min.y, q.min.z}, .024f, {}}; for (int a = 0; a < 3; a++) g.n[a] = int(float(q.n[a] - 1) * q.h / g.step) + 1; put(&g, sizeof g); size_t in = 0; for (int z = 0; z < g.n[2]; z++) for (int y = 0; y < g.n[1]; y++) for (int x = 0; x < g.n[0]; x++) { float d = q.at(q.min + vec3(x, y, z) * g.step + 1e-5f); in += d < 0; out.push_back(uint8_t(int8_t(std::clamp(std::lround(d / .002f), -127l, 127l)))); } printf("  %s %dx%dx%d, %.1f l", m.bones[size_t(m.rig.id[role])].name.c_str(), g.n[0], g.n[1], g.n[2], double(in) * std::pow(g.step, 3) * 1000); }
    auto small = [](float x) { return int16_t(std::clamp(std::lround(x * 1e4f), -32767l, 32767l)); };
    for (auto& x : v) for (auto& p : x) { SmallPoint q{{small(p.x), small(p.y), small(p.z)}}; put(&q, sizeof q); } for (auto& l : low) { SmallLow q{int16_t(l.bone), {small(l.p.x), small(l.p.y), small(l.p.z)}}; put(&q, sizeof q); } printf("  points %zu %zu %zu %zu, %zu ends\n", v[0].size(), v[1].size(), v[2].size(), v[3].size(), low.size());
  }
  FILE* o = fopen(argv[1], "wb"); if (!o || fwrite(out.data(), 1, out.size(), o) != out.size()) return 1; fclose(o); printf("%s %zu KB\n", argv[1], out.size() / 1024); return 0;
}
