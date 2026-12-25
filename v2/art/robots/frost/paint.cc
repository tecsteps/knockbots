// FROST's surface: gives every texel of an atlas its paint, wear, frost and ice from what the bake knows about it (place on
// the body, normal, part, shade) and from where the cold comes from (valves, plates, pipes, roots of the ice).
// No image is used and no random stain:
//   enamel splinters at plate rims and corners in shell-shaped chips, dark ground coat first, steel in the middle
//   frost grows only round a cold spot, needles outwards, thinner with the distance; melt water runs down from it
//   ice is white and full of air at its root, clear and deep towards the tip, with straight fracture planes
//   steel is only bright where it strikes or slides
//     clang++ -O3 -std=c++20 -ffast-math paint.cc -o paint && ./paint IN OUT
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <thread>
#include <unordered_map>
#include <vector>
using std::vector;
struct V { float x, y, z; };
static V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static V operator*(V a, float k) { return {a.x * k, a.y * k, a.z * k}; }
static V operator*(V a, V b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
static float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static float len(V a) { return std::sqrt(dot(a, a)); }
static V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static V norm(V a) { float l = len(a); return l > 1e-9f ? a * (1 / l) : V{0, 0, 1}; }
static float sat(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
static float st(float x, float a, float b) { float t = sat((x - a) / (b - a)); return t * t * (3 - 2 * t); }
static float mix(float a, float b, float t) { return a + (b - a) * t; }
static V mix(V a, V b, float t) { return a + (b - a) * t; }
static uint32_t h3(int x, int y, int z) { uint32_t h = x * 374761393u + y * 668265263u + z * 2147483647u; h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16; h *= 2246822519u; return h ^ (h >> 13); }
static float r01(uint32_t h) { return (h & 0xffffff) / 16777216.f; }
static float noise(V p) {
  int x = (int)std::floor(p.x), y = (int)std::floor(p.y), z = (int)std::floor(p.z); float a = p.x - x, b = p.y - y, c = p.z - z;
  auto g = [&](int i, int j, int k) { uint32_t h = h3(x + i, y + j, z + k); float u = r01(h) * 2 - 1, v = r01(h * 2654435761u) * 2 - 1, w = r01(h * 1597334677u + 77) * 2 - 1; return u * (a - i) + v * (b - j) + w * (c - k); };
  auto f = [](float t) { return t * t * t * (t * (t * 6 - 15) + 10); }; float u = f(a), v = f(b), w = f(c);
  return mix(mix(mix(g(0, 0, 0), g(1, 0, 0), u), mix(g(0, 1, 0), g(1, 1, 0), u), v), mix(mix(g(0, 0, 1), g(1, 0, 1), u), mix(g(0, 1, 1), g(1, 1, 1), u), v), w);
}
// about 0..1, mean .5
static float fbm(V p, int oct, float gain = .55f) { float s = 0, a = 1, n = 0; for (int i = 0; i < oct; i++) { s += noise(p) * a; n += a * a; a *= gain; p = {p.y * 2.03f + 11.3f, p.z * 2.01f - 4.7f, p.x * 1.99f + 7.1f}; } return .5f + s / std::sqrt(n) * .95f; }
struct Cell { float d1, d2; uint32_t id; };
static Cell cell(V p) {
  int x = (int)std::floor(p.x), y = (int)std::floor(p.y), z = (int)std::floor(p.z); Cell c{9, 9, 0};
  for (int i = -1; i < 2; i++) for (int j = -1; j < 2; j++) for (int k = -1; k < 2; k++) {
    uint32_t h = h3(x + i, y + j, z + k); V q{x + i + r01(h) - p.x, y + j + r01(h * 2654435761u) - p.y, z + k + r01(h * 1597334677u + 77) - p.z}; float d = len(q);
    if (d < c.d1) { c.d2 = c.d1; c.d1 = d; c.id = h; } else if (d < c.d2) c.d2 = d; }
  return c;
}
enum Kind { enamel, navy, quilt, alu, strike, steel, chrome, cast, frame, dark, rubber, pipe, ice, rime, slate, red, tag, black, torn, cable, copper, decal, bolt, strap, glassy, decalb };
struct Part { int kind, group; V down; float seed, keep; V root, tip; };      // root, tip: of a piece of ice; for the slate root is the direction he writes in
static float seg(float x, float y, float ax, float ay, float bx, float by) { float dx = bx - ax, dy = by - ay, t = sat(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)); return std::hypot(x - ax - dx * t, y - ay - dy * t); }
struct Grid {                                       // points hashed by cell; key also holds the owner (part or bone group)
  float s; std::unordered_map<uint64_t, vector<int>> m; const vector<V>* p;
  uint64_t key(int o, int x, int y, int z) const { return ((uint64_t)(o & 0xffff) << 48) | ((uint64_t)((x + 2048) & 0xffff) << 32) | ((uint64_t)((y + 2048) & 0xffff) << 16) | (uint64_t)((z + 2048) & 0xffff); }
  void add(int o, int i) { V q = (*p)[i]; m[key(o, (int)std::floor(q.x / s), (int)std::floor(q.y / s), (int)std::floor(q.z / s))].push_back(i); }
  template <class F> void near(int o, V q, F f) const { int x = (int)std::floor(q.x / s), y = (int)std::floor(q.y / s), z = (int)std::floor(q.z / s);
    for (int i = -1; i < 2; i++) for (int j = -1; j < 2; j++) for (int k = -1; k < 2; k++) { auto it = m.find(key(o, x + i, y + j, z + k)); if (it != m.end()) for (int e : it->second) f(e); } }
};
static FILE* in; template <class T> static vector<T> rd(size_t n) { vector<T> v(n); if (fread(v.data(), sizeof(T), n, in) != n) { puts("short"); exit(1); } return v; }

int main(int c_, char** a_) {
  in = fopen(a_[1], "rb"); auto H = rd<int>(8); const int N = H[0], NP = H[1], NB = H[2], NS = H[3]; const float px = 1.f / rd<float>(1)[0];
  auto parts = rd<Part>(NP); auto bp = rd<V>(NB); auto bo = rd<int>(NB); auto sp = rd<V>(NS); auto so = rd<int>(NS); auto ss = rd<float>(NS);
  const size_t T = (size_t)N * N; auto pos = rd<V>(T), nrm = rd<V>(T), nmp = rd<V>(T), con = rd<V>(T); auto ids = rd<int>(T); auto cur = rd<float>(T), aow = rd<float>(T); fclose(in);
  Grid B{.030f}, S{.075f}, D{.050f}; B.p = &bp; S.p = &sp; vector<V> flat(NS); D.p = &flat;
  for (int i = 0; i < NB; i++) B.add(bo[i], i);
  // sources a second time with their height taken out, so that a texel finds everything that drips on it
  vector<V> gdown(4096, V{0, 0, -1}); for (auto& p : parts) gdown[p.group & 4095] = p.down;
  for (int i = 0; i < NS; i++) { S.add(so[i], i); V g = gdown[so[i] & 4095]; flat[i] = sp[i] - g * dot(sp[i], g); D.add(so[i], i); }
  vector<V> bc(T), orm(T), wm(T), nn(T); vector<float> hgt(T, 0.f);
  auto work = [&](int y0, int y1) {
    for (int y = y0; y < y1; y++) for (int x = 0; x < N; x++) {
      size_t i = (size_t)y * N + x; int id = ids[i]; if (id < 0 || id >= NP) { wm[i] = {0, 0, 0}; nn[i] = {0, 0, 1}; continue; }
      const Part& q = parts[id]; V p = pos[i], n = norm(nrm[i]), g = q.down; int k = q.kind; float up = -dot(n, g);
      // --- where am I: distance to the rim of the plate, to the next cold spot, below which spot
      float dr = .06f; B.near(id, p, [&](int e) { dr = std::min(dr, len(bp[e] - p)); });
      float dw = .15f; S.near(q.group, p, [&](int e) { dw = std::min(dw, len(sp[e] - p) + (1 - ss[e]) * .05f); });
      float open = sat(con[i].x), near = sat(con[i].y), shut = 1 - st(near, .30f, .88f), cv = cur[i];
      float broad = fbm(p * 4.3f + V{3, 1, 7}, 2), mid = fbm(p * 44.f, 4, .58f), fine = fbm(p * 210.f, 3, .6f), grit = fbm(p * 620.f, 2, .6f);
      V side = norm(cross(g, n)), f0 = p - g * dot(p, g); float run = 0; float wob = noise({dot(p, g) * 30, p.x * 9, p.y * 9}) * .0035f;
      if (up < .75f) D.near(q.group, f0, [&](int e) {
        float r = r01(h3(e, 7, so[e])), r2 = r01(h3(e, 91, 3)); if (r > .55f) return; float along = dot(p - sp[e], g), L = .06f + .16f * r2; if (along < 0 || along > L) return;
        V d = flat[e] - f0; if (std::fabs(dot(d, n)) > .035f) return; float lat = std::fabs(dot(d, side) + wob), t = along / L, w = .0024f + .0050f * r; run = std::max(run, (1 - st(lat, w * .4f, w)) * (1 - st(t, .5f, 1))); });
      // --- frost: feathered needles, dense at the source, single stars at the front
      // hoarfrost grows as crystals: six arms with side branches from a seed on the plate, big and close together near the cold
      // spot, single and small at the front; right at the source they close into a granular crust
      V t1 = norm(cross(std::fabs(n.z) < .8f ? V{0, 0, 1} : V{1, 0, 0}, n)), t2 = cross(n, t1);
      auto frost = [&](float R, float push) {
        float reach = 1 - dw / R + push; if (reach < -.10f) return 0.f; float best = 0;
        for (int m = 0; m < 2; m++) { float s = m ? 62.f : 30.f; V u = p * s + V{m * 5.3f, 0, 0}; int X = (int)std::floor(u.x), Y = (int)std::floor(u.y), Z = (int)std::floor(u.z);
          for (int a = -1; a < 2; a++) for (int b = -1; b < 2; b++) for (int d = -1; d < 2; d++) { uint32_t hh = h3(X + a, Y + b, Z + d + m * 91); float dens = sat(reach * 1.5f + .10f) * (m ? .75f : .95f); if (r01(hh * 1597334677u + 5) > dens) continue;
            V o = (u - V{X + a + r01(hh), Y + b + r01(hh * 2654435761u), Z + d + r01(hh * 40503u + 9)}) * (1 / s); if (std::fabs(dot(o, n)) > .55f / s) continue;
            float x_ = dot(o, t1), y_ = dot(o, t2), rad = std::hypot(x_, y_), RR = (.45f + .75f * r01(hh * 97u)) / s * (.55f + .75f * sat(reach * 1.3f)); if (rad > RR) continue;
            float an = (std::atan2(y_, x_) + r01(hh * 13u) * 6.283f) / 1.0472f; int arm = (int)std::floor(an + .5f); an = (an - arm) * 1.0472f; float al = rad * std::cos(an), la = std::fabs(rad * std::sin(an)), la_ = r01(h3(arm, hh, 5)), RA = RR * (.55f + .45f * la_); if (al > RA) continue;
            float w0 = .00085f * (1 - .5f * al / RA), arm_ = 1 - st(la, w0 * .5f, w0 * 1.25f);
            float sp_ = .0036f, q_ = al - la * .577f, f_ = q_ / sp_ - std::floor(q_ / sp_) - .5f, bl = (RA - al) * .62f * (.6f + .4f * r01(h3((int)std::floor(q_ / sp_), hh, 8))), br = la < bl && q_ > .001f ? 1 - st(std::fabs(f_) * sp_, w0 * .35f, w0 * .95f) : 0;
            best = std::max(best, std::max(arm_, br * .85f) * (.65f + .35f * r01(hh * 7u))); } }
        float film = st(reach, .12f, .75f) * .34f, crust = st(reach + (fine - .5f) * .55f + (grit - .5f) * .25f, .52f, .80f); return sat(std::max(best * st(reach, -.10f, .22f), crust) + film * (1 - best)); };
      V hoar = mix(V{.515f, .585f, .630f}, V{.655f, .710f, .740f}, st(fine * .35f + grit * .65f, .34f, .66f)) * (.95f + .10f * st(broad, .35f, .65f));
      V c{.1f, .1f, .1f}; float ro = .6f, me = 0, h = 0, wear = 0, cov = 0, fr = 0;
      float line = 1 - st(std::fabs(noise({dot(p, side) * 26 + mid * .6f, dot(p, g) * 2.2f, q.seed * 40})), .004f, .013f);              // long single scratches along the limb
      if (k == enamel || k == navy || k == decal || k == red || k == decalb) {
        V co = k == navy ? V{.0125f, .032f, .072f} : k == red ? V{.36f, .020f, .014f} : V{.074f, .252f, .418f};
        co = co * (.955f + .09f * st(broad, .35f, .65f)); co = mix(co, co * .55f, shut * .75f);
        if (k == decal) co = mix(co, V{.58f, .62f, .635f}, st(fbm(p * 120.f, 3) + .1f, .30f, .40f)); if (k == decalb) co = V{.020f, .045f, .090f};
        co = mix(co, co * 1.16f + V{.006f, .007f, .008f}, (1 - st(dr, .0008f, .0035f)) * .35f);                                                          // thin at the rim, the ground coat shines through
        float fall = st(p.z, .36f, .04f), wk = k == red ? .10f : 0;
        float edgy = std::max(std::exp(-dr / .014f), st(cv, .08f, .35f));      // enamel lets go where it is bent or struck: rims, corners, folds. A flat stays whole
        float shell = cell(p * 85.f + V{mid * 1.2f, 0, 0}).d1, v = .285f * std::exp(-dr / .0040f) + .10f * std::exp(-dr / .016f) + .22f * st(cv, .10f, .50f) + (mid - .5f) * (.22f + .80f * edgy) + (broad - .5f) * (.12f + .43f * edgy) - shell * .16f + fall * .06f + wk + q.keep - .275f;
        float gone = st(v, 0, .010f), ground = st(v, -.022f, -.014f) * (1 - gone), core = st(v, .020f, .055f);
        V coat{.018f, .021f, .027f}, met{.33f, .345f, .36f}; c = mix(mix(co, coat, ground), mix(coat * 1.3f, met, core), gone); me = gone * core * .95f; ro = k == navy ? .46f : .33f; ro += (fine - .5f) * .05f + shut * .20f + (st(broad + (mid - .5f) * .5f, .48f, .62f)) * .07f;
        ro = mix(ro, .52f, std::max(ground, gone)); h = (1 - gone) * .00022f + (1 - gone) * (1 - ground) * .00008f + (fbm(p * 160.f, 2) - .5f) * .00003f;
        // wiped down after every fight: long flat arcs of the cloth, some dull, some polished
        { V u = p * 5.1f; int X = (int)std::floor(u.x), Y = (int)std::floor(u.y), Z = (int)std::floor(u.z); float wipe = 0;
          for (int a = -1; a < 2; a++) for (int b = -1; b < 2; b++) for (int d = -1; d < 2; d++) { uint32_t hh = h3(X + a, Y + b, Z + d + 40); if (r01(hh * 1597334677u + 5) > .55f) continue;
            V o = p - V{(X + a + r01(hh)) / 5.1f, (Y + b + r01(hh * 2654435761u)) / 5.1f, (Z + d + r01(hh * 40503u + 9)) / 5.1f}; float x_ = dot(o, side), y_ = dot(o, g), R_ = .10f + .10f * r01(hh * 97u), yc = y_ + R_, rr = std::hypot(x_, yc) - R_, aa = std::fabs(std::atan2(x_, yc)) * R_;
            float m_ = (1 - st(std::fabs(rr), .016f, .026f)) * (1 - st(aa, .035f, .085f)); float str = .6f + .8f * (noise({rr * 900, aa * 6, hh % 97 * 1.f}) + .3f); wipe += m_ * str * (r01(hh * 5u) < .5f ? 1.f : -.55f); }
          ro += .085f * std::clamp(wipe, -1.f, 1.2f) * (1 - gone); c = c * (1 + .05f * std::clamp(wipe, 0.f, 1.f)); }
        float sc = line * st(broad, .52f, .60f) * (1 - gone) * (1 - shut); ro += sc * .20f; c = mix(c, c * 1.35f + V{.012f, .014f, .016f}, sc * .55f);
        c = mix(c, c * .86f + V{.040f, .047f, .050f}, run * .75f * (1 - gone)); ro = mix(ro, .62f, run * .6f);                            // lime left by melt water
        fr = k == decal || k == decalb ? 0 : frost(k == red ? .030f : .078f, up > .6f ? .12f : -.04f); cov = (1 - gone) * (1 - fr * .6f);
        // blows: a spot of its own for each, shell-shaped, near rims first; it grows from its middle with the damage
        { V u = p * 7.0f; int X = (int)std::floor(u.x), Y = (int)std::floor(u.y), Z = (int)std::floor(u.z); float best = 0;
          for (int a = -1; a < 2; a++) for (int b = -1; b < 2; b++) for (int d = -1; d < 2; d++) { uint32_t hh = h3(X + a, Y + b, Z + d); if (r01(hh * 1597334677u + 5) > .82f) continue;
            V o = p - V{(X + a + r01(hh)) / 7.0f, (Y + b + r01(hh * 2654435761u)) / 7.0f, (Z + d + r01(hh * 40503u + 9)) / 7.0f}; float an = (r01(hh * 13u) - .5f) * 1.6f, ca = std::cos(an), sa = std::sin(an), al = dot(o, side) * ca + dot(o, g) * sa, la = dot(o, g) * ca - dot(o, side) * sa; if (std::fabs(dot(o, n)) > .03f) continue;
            float sz = .6f + .8f * r01(hh * 97u), when = .48f + .52f * r01(hh * 29u), chip = 1 - std::hypot(al * .70f, la) / (.0205f * sz) - (shell - .35f) * .8f - (mid - .5f) * 1.1f; best = std::max(best, st(chip, 0, .55f) * when);             // where the edge hit
            for (int m = 0; m < 6; m++) { float r = r01(h3(hh, m, 3)), r2 = r01(h3(hh, m, 4)), y0 = (r - .5f) * .034f * sz, L = (.030f + .085f * r2) * sz, x0 = (r2 - .4f) * .014f, t_ = (al - x0) / L; if (t_ < 0 || t_ > 1) continue; float w = (.0010f + .0026f * r * r2) * (1 - t_ * .8f); best = std::max(best, (1 - st(std::fabs(la - y0 - t_ * t_ * .004f), w * .6f, w * 1.4f)) * (1.f - .40f * t_) * when); } }
          float corner = st(cv, .10f, .40f) * st(broad + (mid - .5f) * .4f, .42f, .58f), rim = std::exp(-dr / .0085f) * (.35f + .65f * st(fbm(p * 13.f + V{2, 0, 0}, 2), .42f, .60f)) * (1.25f - .7f * shell);
          wear = std::max(sat(.06f + std::max(.88f * sat(best), std::max(.78f * rim, .74f * corner))) * (1 - gone), .05f); }
      } else switch (k) {
        case quilt: {                                 // coated glass cloth, flat fields: stitched seams hold the dirt, straps bleed under it
          float seam = st(-cv, .015f, .22f), crown = st(cv, .02f, .20f), fold = fbm({dot(p, side) * 22, dot(p, g) * 60, q.seed * 9}, 3); c = V{.352f, .360f, .352f} * (.93f + .10f * fine + .06f * fold); c = mix(c, V{.115f, .120f, .122f}, sat(seam * .30f + shut * .55f));
          float soil = st(p.z, .75f, .10f) * .40f + run * .30f; c = mix(c, V{.180f, .172f, .155f}, sat(soil * st(mid, .30f, .70f) + crown * .10f * st(broad, .45f, .60f)));
          float groove = 1 - st(dr, .0022f, .0060f), thread = 1 - st(dr, .0011f, .0019f); c = mix(c, c * .52f, groove * .75f * (1 - thread)); c = mix(c, V{.50f, .51f, .50f}, thread * .85f);                 // the thread and the pull around it
          ro = .84f - crown * .08f + (fold - .5f) * .10f; h = std::sin(dot(p, side) * 3300) * std::sin(dot(p, g) * 3300) * .00003f + (fine - .5f) * .00010f - groove * .00045f + thread * .00040f; fr = frost(.060f, 0) * .8f; cov = .85f;
          { V u = p * 6.3f; int X = (int)std::floor(u.x), Y = (int)std::floor(u.y), Z = (int)std::floor(u.z); float best = 0;                                  // torn by a hit: a slit with frayed lips
            for (int a = -1; a < 2; a++) for (int b = -1; b < 2; b++) for (int d = -1; d < 2; d++) { uint32_t hh = h3(X + a, Y + b, Z + d); if (r01(hh * 1597334677u + 5) > .36f) continue;
              V m{(X + a + r01(hh)) / 6.3f, (Y + b + r01(hh * 2654435761u)) / 6.3f, (Z + d + r01(hh * 40503u + 9)) / 6.3f}; V o = p - m; float an = (r01(hh * 5u) - .5f) * 2.f, al = dot(o, side) * std::cos(an) + dot(o, g) * std::sin(an), la = dot(o, g) * std::cos(an) - dot(o, side) * std::sin(an); best = std::max(best, 1 - std::hypot(al / .042f, (la + (mid - .5f) * .012f) / .0065f) + (fine - .5f) * .35f); } wear = .56f * sat(best * 1.8f); }
          break; }
        case alu: { float rub = st(cv + (mid - .5f) * .3f, .10f, .40f) + .6f * (1 - st(dr, .001f, .005f)); float br = fbm({dot(p, side) * 520, dot(p, g) * 24, q.seed * 30}, 2); c = mix(V{.335f, .355f, .378f}, V{.56f, .575f, .59f}, sat(rub * .8f)) * (.93f + .14f * br); me = 1; ro = mix(.47f, .30f, sat(rub)) + (br - .5f) * .10f + st(broad + (mid - .5f) * .6f, .50f, .64f) * .10f;
          float ding = line * st(broad, .42f, .56f); ro += ding * .10f; c = c * (1 - ding * .22f); fr = frost(.075f, up > .6f ? .15f : .02f); break; }
        case strike: { float lo = st(-cv, .02f, .20f), hi = st(cv, .06f, .35f); float a1 = 1 - st(std::fabs(noise({(p.x + p.y) * 150, (p.z - p.y) * 18, q.seed * 9})), .010f, .05f); c = mix(V{.37f, .38f, .39f}, V{.60f, .605f, .61f}, hi) * (1 - .55f * lo) * (.90f + .20f * mid); me = 1; ro = .34f - .12f * hi + .16f * lo + a1 * .12f + (fine - .5f) * .10f; h = -a1 * .00005f; break; }
        case steel: case torn: { float hi = st(cv, .06f, .35f); c = mix(V{.34f, .345f, .35f}, V{.54f, .54f, .54f}, hi) * (.88f + .24f * mid); if (k == torn) { float heat = st(mid + broad * .4f, .55f, .85f); c = mix(c, V{.085f, .075f, .085f}, heat * .75f); } me = 1; ro = .28f + .22f * mid; fr = k == torn ? 0 : frost(.05f, 0); break; }
        case bolt: { float hi = st(cv + (mid - .5f) * .3f, .08f, .40f); c = mix(V{.20f, .21f, .225f}, V{.47f, .48f, .49f}, hi); me = 1; ro = .42f - .10f * hi; fr = frost(.05f, 0) * .8f; break; }
        case chrome: c = V{.66f, .67f, .68f}; me = 1; ro = .10f + .06f * fine + .20f * st(mid, .60f, .75f); break;
        case cast: { float hi = st(cv + (mid - .5f) * .4f, .12f, .45f); c = mix(V{.108f, .118f, .132f}, V{.36f, .37f, .38f}, hi * .8f) * (.86f + .28f * fine); me = .9f; ro = .56f - .16f * hi + (grit - .5f) * .10f; h = (fbm(p * 420.f, 2) - .5f) * .00022f; fr = frost(.055f, 0); break; }
        case frame: case dark: { float hi = st(cv + (mid - .5f) * .5f, .18f, .5f); c = mix(V{.022f, .026f, .032f}, V{.16f, .17f, .18f}, hi * .7f); me = hi * .7f; ro = .50f + .12f * fine; fr = frost(.05f, 0); break; }
        case rubber: { c = V{.017f, .018f, .020f} * (.8f + .4f * mid); c = mix(c, V{.050f, .050f, .050f}, st(cv, .1f, .4f) * .5f); ro = .72f + .12f * fine; fr = frost(.040f, -.10f) * .7f; break; }
        case strap: c = V{.10f, .105f, .11f}; ro = .85f; break;
        case pipe: { c = V{.40f, .42f, .44f}; me = 1; ro = .36f; float top_ = st(up, -.35f, .45f); float cover = top_ * .62f + .34f + (mid - .5f) * .55f + (fine - .5f) * .22f + (grit - .5f) * .20f; fr = .34f * st(cover, .02f, .30f) + .66f * st(cover, .22f, .52f); h = (fbm(p * 95.f, 3) - .5f) * .0011f * fr; break; }
        case copper: { c = mix(V{.42f, .205f, .115f}, V{.20f, .095f, .060f}, st(mid, .42f, .66f)); me = 1; ro = .34f + .20f * mid; break; }
        case ice: {                                   // root: where it froze first, milky; dr: how far the next clear edge is, that is how thick the ice stands behind this spot
          V ax = q.tip - q.root; float L = std::max(len(ax), .01f), t = sat(dot(p - q.root, ax) / (L * L)); bool drip = L < .085f && q.tip.z < q.root.z && std::fabs(q.tip.x - q.root.x) < .012f; V a = ax * (1 / L);
          float body_ = drip ? .4f : st(dr, .0030f, .0160f), low = 1 - t; V w = norm(cross(a, V{.3f, .8f, .5f})), z = cross(a, w); V f{dot(p, a), dot(p, w), dot(p, z)};
          float cloud = fbm({f.x * 26, f.y * 70, f.z * 70}, 3), core = sat(st(low * .85f + (cloud - .5f) * .75f, .50f, .92f) * (.25f + .75f * body_));                                  // white column of trapped air, drawn out along the growth
          V deep = mix(V{.165f, .310f, .385f}, V{.052f, .148f, .215f}, body_ * (.55f + .45f * low)); float edge_ = (1 - st(dr, .0004f, .0022f)) * .75f + .25f * (1 - st(dr, .001f, .006f)); if (!drip) deep = mix(deep, V{.46f, .585f, .630f}, edge_ * .85f); else deep = mix(deep, V{.36f, .50f, .56f}, st(cv, .02f, .22f) * .7f);
          float plane = 0, shade_ = 0; if (!drip) for (int m = 0; m < 3; m++) { float r = r01(h3(id, m, 5)), r2 = r01(h3(id, m, 9)); V d = norm(a * (.95f - .45f * m) + w * (r - .5f) * 2.4f + z * (r2 - .5f) * 2.4f);        // two or three breaks inside: a sheet with an uneven front, bright at its lip, fading behind
            float u = dot(p - q.root, d) - L * (.22f + .26f * m + .12f * r) + (noise(p * 38.f + V{m * 3.f, 0, 0}) * .012f + noise(p * 120.f) * .003f); float front = st(noise(p * 17.f + V{m * 9.f, r * 5, 0}), -.16f, .10f); if (u > 0 && u < .030f) { plane = std::max(plane, std::pow(1 - u / .030f, 3.f) * front * (.55f + .45f * noise({u * 700, f.y * 20, f.z * 20}) )); shade_ = std::max(shade_, front * .3f); } }
          Cell bu = cell({f.x * 95, f.y * 300, f.z * 300}); float bub = (r01(bu.id) < .30f ? 1 - st(bu.d1, .16f, .30f) : 0) * st(low + (cloud - .5f) * .6f, .25f, .65f) * (1 - edge_);                               // strings of bubbles
          c = mix(deep, deep * .72f, shade_); c = mix(c, V{.43f, .555f, .605f}, sat(plane) * .85f); c = mix(c, V{.50f, .580f, .610f}, core * .85f); c = mix(c, V{.62f, .68f, .70f}, bub * .75f);
          float sk = low + (mid - .5f) * .30f + (fine - .5f) * .10f + (grit - .5f) * .12f, skin = drip ? st(sk, .80f, .97f) : .40f * st(sk, .66f, .90f) + .55f * st(sk, .84f, 1.0f); c = mix(c, hoar * .95f, skin * (drip ? .7f : 1));                                                                         // rime only at the foot
          ro = mix(.075f + .05f * st(mid, .55f, .70f) + bub * .08f, .52f, skin); h = (fbm(p * 60.f, 2) - .5f) * .00022f + skin * (fine - .5f) * .0006f; break; }
        case rime: c = hoar * .98f; c = mix(c, V{.26f, .38f, .48f}, shut * .6f); ro = .90f; h = (fine * .6f + grit * .4f) * .0009f; break;
        case slate: {                                 // a cold plate white with hoarfrost: his notes are scraped into it
          V dir = norm(q.root - n * dot(q.root, n)), ac = cross(n, dir); float X = dot(p, dir), Y = dot(p, ac);                                                                            // the writing itself is a decal (arms.py), so that it can be read from both sides
          float old = 0; for (int m = 0; m < 4; m++) { float r = r01(h3(id, m, 61)), r2 = r01(h3(id, m, 62)); float y0 = std::floor(Y / .034f) * .034f + r * .034f, w_ = .0045f + .0035f * r2, s_ = std::fabs(Y - y0 - .004f * std::sin(X * 40 + r * 6)); old = std::max(old, (1 - st(s_, w_ * .6f, w_)) * st(noise({X * 13, y0 * 90, r * 7}), -.02f, .16f)); }      // yesterday's notes, wiped with two fingers
          float grain = st(fine * .6f + grit * .4f, .34f, .66f); c = mix(V{.36f, .435f, .485f}, V{.575f, .635f, .665f}, grain) * (.94f + .12f * broad); c = mix(c, V{.200f, .262f, .305f}, old * .55f); float rime_ = 1 - st(dr + (mid - .5f) * .010f, .002f, .015f); c = mix(c, hoar * 1.05f, rime_ * .85f);
          ro = mix(.84f, .50f, old * .6f); h = fine * .00035f + rime_ * grit * .0006f - old * .00015f; break; }
        case tag: { float r = dot(p, V{0, .3f, 1}) / .0085f; float ln = std::fabs(r - std::floor(r) - .5f); c = mix(V{.56f, .45f, .16f}, V{.05f, .05f, .05f}, (1 - st(ln, .06f, .14f)) * .6f); c = mix(c, c * .6f, st(mid, .55f, .7f) * .4f); ro = .66f; break; }
        case glassy: { float sm = st(fbm(p * 26.f, 3), .52f, .68f); c = V{.0055f, .0080f, .0105f}; ro = .055f + sm * .10f; fr = frost(.030f, -.05f) * .8f; break; }
        case cable: c = mix(V{.022f, .032f, .058f}, V{.045f, .050f, .056f}, mid); ro = .58f; break;
        default: c = {.0060f, .0064f, .0072f}; ro = .90f;
      }
      // --- frost over it, then what the floor leaves on the boots
      fr = sat(fr) * (k == ice || k == rime ? 0 : 1); c = mix(c, hoar, fr * .94f); ro = mix(ro, .88f, fr); me *= 1 - fr; h += fr * (.00025f + (fine * .6f + grit * .4f) * .00045f);
      if (k != ice && k != rime && k != slate) { float cr = sat(shut * 1.1f + (mid - .5f) * .3f) * st(shut, .25f, .65f) * (1 - fr); c = mix(c, V{.010f, .0115f, .014f}, cr * (k == quilt || k == alu || k == strike || k == steel ? .22f : .62f)); me *= 1 - cr * .7f; ro = mix(ro, .82f, cr * .6f);
        float dust = st(p.z + (mid - .5f) * .05f, .070f, .012f) * .55f; c = mix(c, V{.080f, .078f, .074f}, dust); me *= 1 - dust; ro = mix(ro, .92f, dust); }
      bc[i] = c; orm[i] = {sat(std::pow(open, .75f) * (.35f + .65f * sat(aow[i]))), sat(ro), sat(me)}; wm[i] = {sat(wear), sat(shut), sat(cov)}; hgt[i] = h;
    }
  };
  auto par = [&](auto f) { int m = std::min(8u, std::max(2u, std::thread::hardware_concurrency())); vector<std::thread> t; for (int k = 0; k < m; k++) t.emplace_back([&, k] { for (int y = k * 16; y < N; y += m * 16) f(y, std::min(N, y + 16)); }); for (auto& x : t) x.join(); };
  par(work);
  par([&](int y0, int y1) { for (int y = y0; y < y1; y++) for (int x = 0; x < N; x++) { size_t i = (size_t)y * N + x; if (ids[i] < 0) continue;
    auto at = [&](int X, int Y) { X = std::clamp(X, 0, N - 1); Y = std::clamp(Y, 0, N - 1); size_t j = (size_t)Y * N + X; return ids[j] == ids[i] && len(pos[j] - pos[i]) < px * 4 ? hgt[j] : hgt[i]; };
    float dx = (at(x + 1, y) - at(x - 1, y)) * .5f / px, dy = (at(x, y + 1) - at(x, y - 1)) * .5f / px; V m = nmp[i]; float z = std::max(m.z, .2f); m = norm({m.x / z - dx, m.y / z - dy, 1}); nn[i] = m; } });
  FILE* o = fopen(a_[2], "wb"); for (auto* a : {&bc, &orm, &wm, &nn}) fwrite(a->data(), sizeof(V), T, o); fclose(o);
}
