// TITAN's surface: ages every texel of an atlas from what the bake knows about it (place on the body, normal,
// part, shade) and from where water comes from (plate borders, welds, bolts). No image is used, no random stain:
//   paint fails from the rim of its plate, at welds and bolts and where water stands, never in the middle of a dry plate
//   the coat breaks in flakes: chalky olive, a lifted edge, red oxide primer, orange bloom, old dark scale with pits
//   rust water runs from bolts, beads and from every flaked spot, along the gravity that part knows while he stands
//   steel is only bare where parts rub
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
enum Kind { olive, teal, redox, tread, cast, scale, steelw, chrome, weld, bolt, rubber, canvas, rope, track, pipew, soil, moss, leaf, petal, amber, black, torn, cable, copper, frame, steel, dark, zinc, hand, decal, strap };
struct Part { int kind, group; V down; float seed, keep; };        // keep: how much better (-) or worse (+) the coat of this limb has lasted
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
  Grid B{.030f}, S{.040f}, D{.050f}; B.p = &bp; S.p = &sp; vector<V> flat(NS); D.p = &flat;
  for (int i = 0; i < NB; i++) B.add(bo[i], i);
  // sources a second time with their height taken out, so that a texel finds everything that drips on it
  vector<V> gdown(4096, V{0, 0, -1}); for (auto& p : parts) gdown[p.group & 4095] = p.down;
  for (int i = 0; i < NS; i++) { S.add(so[i], i); V g = gdown[so[i] & 4095]; flat[i] = sp[i] - g * dot(sp[i], g); D.add(so[i], i); }
  vector<V> bc(T), orm(T), wm(T), nn(T); vector<float> hgt(T, 0.f);
  // how far the coat is gone at a point: > 0 rust, slightly below: primer
  struct Loss { float v, rust; };
  auto field = [&](V p, const Part& q, int oct) {
    V w = {p.x + (noise(p * 31.f) * .010f), p.y + (noise(p * 31.f + V{9, 0, 0}) * .010f), p.z + (noise(p * 31.f + V{0, 9, 0}) * .010f)};
    V s = p + V{q.seed * 3, q.seed * 5, q.seed * 7}; (void)s;
    float b = fbm(w * 3.6f, 2), m = fbm(w * 24.f, oct, .60f); return .52f * b + .40f * m + .04f;
  };
  auto work = [&](int y0, int y1) {
    for (int y = y0; y < y1; y++) for (int x = 0; x < N; x++) {
      size_t i = (size_t)y * N + x; int id = ids[i]; if (id < 0 || id >= NP) { wm[i] = {0, 0, 0}; nn[i] = {0, 0, 1}; continue; }
      const Part& q = parts[id]; V p = pos[i], n = norm(nrm[i]), g = q.down; int k = q.kind; float up = -dot(n, g);
      // --- where am I
      float dr = .06f, dd = .06f; B.near(id, p, [&](int e) { V d = bp[e] - p; float l = len(d), a = dot(d, g); dr = std::min(dr, l); if (a > 0 && l * l - a * a < .00012f) dd = std::min(dd, a); });     // dd: down to the lower rim, where water hangs
      float dw = .06f; S.near(q.group, p, [&](int e) { dw = std::min(dw, len(sp[e] - p) - ss[e] * .0f); });
      float open = sat(con[i].x), near = sat(con[i].y), shut = 1 - st(near, .30f, .88f);
      float wob = noise({dot(p, g) * 34, p.x * 9, p.y * 9}) * .0045f + noise({dot(p, g) * 110, p.x * 20, p.y * 20}) * .0013f;
      V f0 = p - g * dot(p, g); float run = 0, wet = 0; V side = norm(cross(g, n));
      if (up < .80f) D.near(q.group, f0, [&](int e) {
        float r = r01(h3(e, 7, so[e])), r2 = r01(h3(e, 91, 3)); if (r > (ss[e] > .8f ? .92f : .62f)) return; float along = dot(p - sp[e], g), L = (.060f + .150f * r2) * (.55f + .55f * ss[e]); if (along < -.004f || along > L) return;
        V d = flat[e] - f0; float dn = std::fabs(dot(d, n)); if (dn > .035f) return; float lat = std::fabs(dot(d, side) + wob); float t = along / L, w = (.0026f + .0056f * r) * (1 + .8f * t);
        float a = (1 - st(lat, w * .35f, w)) * (1 - st(t, .45f, 1)) * (.55f + .45f * r2); run = std::max(run, a); wet = std::max(wet, (1 - st(lat, w * 1.2f, w * 3.6f)) * (1 - st(t, .3f, 1)) * .7f); });
      float broad = fbm(p * 4.3f + V{3, 1, 7}, 3), mid = fbm(p * 44.f, 5, .62f), fine = fbm(p * 210.f, 3, .6f), grit = fbm(p * 620.f, 2, .6f);
      float low = st(p.z, .34f, .02f);                // legs stand in wet grass
      V rustDark{.027f, .0128f, .0088f}, rustMid{.088f, .0330f, .0140f}, rustHot{.245f, .0660f, .0125f}, rustPale{.290f, .125f, .045f};
      // --- rust body, used by everything ferrous
      float seam = std::exp(-dw / .0075f), rim_ = std::exp(-dd / .013f), stand = up > .6f ? st(up, .6f, .95f) * st(broad + (mid - .5f) * .3f, .46f, .62f) : 0;
      float stay = .22f + .78f * st(fbm(p * 8.5f + V{1, 6, 2}, 3), .40f, .60f);                       // not every edge rusts alike: some hold the wet, most have dried to scale
      float water = sat(std::max(std::max(seam * .8f, rim_) * stay, stand));                                                     // where it stays wet for weeks
      float age = fbm(p * 7.f + V{5, 5, 5}, 3, .5f); Cell pit = cell(p * 125.f + V{mid * 2, 0, 0}); float pr = .15f + .30f * r01(pit.id * 31u), has = r01(pit.id * 17u) < .75f * st(water, .22f, .80f) ? 1.f : 0.f; float hole = has * (1 - st(pit.d1, pr * .55f, pr));
      float ring = has * st(pit.d1, pr * .7f, pr) * (1 - st(pit.d1, pr, pr * 1.8f));
      auto rust = [&](float fresh) {                  // fresh 0: decades, 1: this winter. The old scale is calm and dark; orange has a cause: a running drop, a seam, a lower rim, a fresh break
        V c = mix(rustDark, rustMid, sat(.23f + (age - .5f) * .80f + (mid - .5f) * .34f + (fresh - .5f) * .35f)); c = c * (.80f + .40f * fine);
        float hot = sat(std::max(run * (.72f + .45f * (fine - .3f)), wet * .30f) + water * st(mid + (fine - .5f) * .4f + water * .25f, .50f, .78f) * .75f);
        c = mix(c, rustHot, hot * .88f); c = mix(c, rustPale, st(hot * (.55f + .9f * (fine - .2f)), .62f, .95f) * .45f); c = mix(c, rustHot * .9f, ring * .35f); c = mix(c, rustDark * .5f, hole * .85f); return c; };
      V c; float ro, me = 0, h = 0, wear = 0, cov = 0;
      float rough0 = .87f + .11f * fine;
      float scaleH = (.55f * mid + .45f * fine) * .00055f - hole * .00055f + ring * .00008f;
      auto flash = [&](V met, float amount, float r0) {   // rubbed bright on a rusty body
        float e = st(cur[i] + (mid - .5f) * .55f, .10f, .38f), rim = 1 - st(dr + (mid - .5f) * .010f, .0015f, .0075f); float pol = sat(std::max(e, rim) * .95f + st(broad + (mid - .5f) * .9f + amount - .5f, .52f, .74f)) * (1 - shut * .8f) * (amount > 0 ? 1 : 0);
        V r = rust(.35f); c = mix(r, met * (.82f + .36f * fine), pol); me = pol * .92f; ro = mix(rough0, r0 + .16f * mid, pol); h = scaleH * (1 - pol * .85f); };
      bool painted = k == olive || k == teal || k == redox || k == decal || k == tread;
      if (painted) {
        float F = field(p, q, 6); Cell fl = cell(p * 95.f + V{mid * 1.5f, mid, 0}); Cell fs = cell(p * 260.f);
        float bias = (r01(h3(id, 5, 9)) - .5f) * .050f;
        float base = k == teal ? -.115f : k == redox ? -.135f : k == tread ? .06f : -.105f; base += q.keep;
        float edge = .245f * std::exp(-dr / .0068f) + .085f * std::exp(-dr / .026f) + .070f * std::exp(-dd / .022f);
        float at = .150f * std::exp(-dw / .0090f);
        float pool = up > .55f ? .060f * st(up, .55f, .95f) * st(broad, .40f, .62f) : 0;
        float v = (F - .5f) * 1.02f + base + bias + edge + at + pool + .085f * run + .045f * wet + .050f * shut + .055f * low + (r01(fl.id) - .5f) * .055f + (r01(fs.id) - .5f) * .022f + (fine - .5f) * .030f;
        // streaks below every flaked spot further up
        float drip = 0; if (up < .75f) { V gt = norm(g - n * dot(g, n)); float wx = noise({dot(p, side) * 330 + wob * 200, 3, q.seed * 9}) * .5f + .5f; for (int j = 1; j <= 5; j++) { V u = p - gt * (.0075f * j * (1 + .25f * j)); u = u + side * (wob * .5f); float w = (field(u, q, 3) - .5f) * 1.02f + base + bias; drip = std::max(drip, st(w, .010f, .055f) * (1 - j / 6.5f) * st(wx, .30f, .62f)); } }
        float a1 = .0075f; float gone = st(v, 0, a1), prim = st(v, -.0165f, -.0165f + a1) * (1 - gone), lift = st(v, -.042f, -.018f) * (1 - gone) * (1 - prim);
        V co; float chalk = sat(.35f + .65f * st(broad + (mid - .5f) * .5f + up * .06f, .36f, .72f));
        if (k == teal) co = mix(V{.070f, .185f, .170f}, V{.205f, .370f, .335f}, chalk); else if (k == redox) co = mix(V{.150f, .040f, .024f}, V{.245f, .088f, .056f}, chalk); else if (k == tread) co = mix(V{.050f, .050f, .040f}, V{.10f, .095f, .075f}, chalk); else co = mix(V{.043f, .050f, .016f}, V{.092f, .103f, .035f}, chalk);
        co = co * (.90f + .20f * fine);
        if (k != redox) { float bl = 1 - st(std::fabs(fbm(p * 17.f + V{0, 8, 0}, 3) - .5f), .004f, .022f); co = mix(co, co * .80f, bl * .35f); }                       // brush laps
        float crack = 1 - st(fl.d2 - fl.d1, .012f, .055f); co = mix(co, co * .55f, crack * st(v, -.085f, -.030f) * .8f);              // the coat alligators before it goes
        co = mix(co, co * .62f + V{.010f, .007f, .003f}, sat(wet * .55f + shut * .55f + st(fbm({f0.x * 70, f0.y * 70, dot(p, g) * 4}, 3), .55f, .72f) * (up < .7f ? .30f : 0)));   // grey dirt runs
        co = mix(co, mix(rustMid, rustHot, .45f) * 1.05f, sat(drip * .62f + run * .86f)); if (k == decal) { float ink = st(fbm(p * 90.f, 4) + (chalk - .5f) * .1f, .30f, .40f); co = mix(co, V{.40f, .385f, .270f}, .78f * ink); }
        co = mix(co, co * 1.12f + V{.012f, .012f, .010f}, lift);
        float fresh = .5f + .5f * (1 - st(v, .010f, .085f)); V r = rust(fresh); r = mix(r, rustHot * 1.05f, (1 - st(v, .002f, .022f)) * .55f);
        V red = mix(V{.150f, .034f, .019f}, V{.095f, .026f, .016f}, mid);
        c = mix(mix(co, red, prim), r, gone); ro = mix(mix(.84f + .10f * chalk + .05f * fine, .88f, prim), rough0, gone);
        
        float under = 1 - st(v, 0, .010f) ; h = .00030f * (1 - gone) + .00016f * (1 - st(v, -.0165f, -.009f)) + .00016f * lift + gone * (scaleH * 1.15f - .00022f * st(v, .015f, .10f)) - crack * st(v, -.085f, -.03f) * .00010f * (1 - gone); (void)under;
        h += (1 - gone) * grit * .00003f; cov = 1 - gone; // blows knock the coat off where it stands proud: worn corners first, then plate rims, then single chips in the open field
        // each blow is a spot of its own, near a rim more often than in the open field; with the damage it grows from its middle. Nothing smaller than a fingernail.
        { float tear = fbm(p * 52.f + V{0, 0, 3}, 2, .5f) - .5f, best = 0; V u = p * 8.2f; int X = (int)std::floor(u.x), Y = (int)std::floor(u.y), Z = (int)std::floor(u.z);
          for (int a = -1; a < 2; a++) for (int b = -1; b < 2; b++) for (int c = -1; c < 2; c++) { uint32_t hh = h3(X + a, Y + b, Z + c); if (r01(hh * 1597334677u + 5) > .40f) continue;
            V m{(X + a + r01(hh)) / 8.2f, (Y + b + r01(hh * 2654435761u)) / 8.2f, (Z + c + r01(hh * 40503u + 9)) / 8.2f}; V o = p - m; float R = .030f + .036f * r01(hh * 97u); V ax = norm(cross(n, V{r01(hh * 7u) - .5f, r01(hh * 11u) - .5f, .4f})); float al = dot(o, ax); o = o - ax * (al * .45f); best = std::max(best, 1 - len(o) / R + tear * 1.15f); }
          float scrape = std::exp(-dr / .0055f) * st(fbm(p * 13.f + V{2, 0, 0}, 2), .50f, .66f), corner = st(cur[i], .10f, .40f) * st(fbm(p * 13.f + V{2, 0, 0}, 2), .42f, .58f);
          wear = .06f + std::max(.80f * sat(best * 1.1f), std::max(.62f * scrape, .60f * corner)); } wear = std::max(sat(wear) * (1 - gone), .05f);
        if (dr < .0030f && k != teal && r01(h3((int)(p.x * 60), (int)(p.y * 60), (int)(p.z * 60))) < .45f) { float b = 1 - st(dr + (fine - .5f) * .002f, .0006f, .0024f); b *= st(cur[i], .02f, .2f) * gone * .55f; c = mix(c, V{.24f, .20f, .17f}, b); me = b * .8f; ro = mix(ro, .42f, b); }
      } else switch (k) {
        case steelw: flash({.250f, .222f, .195f}, .42f, .36f); break;
        case hand: flash({.225f, .198f, .172f}, .50f, .38f); break;
        case steel: case torn: flash({.36f, .335f, .30f}, k == torn ? .74f : .60f, .30f); break;
        case chrome: { float s = st(mid * .6f + age * .4f, .58f, .66f); c = mix(V{.50f, .48f, .45f}, rust(.8f), s); me = 1 - s; ro = mix(.17f + .10f * fine, .8f, s); h = scaleH * s; float o = st(fbm(p * 14.f, 3), .45f, .7f) * .4f; c = c * (1 - o * .5f); ro += o * .15f; break; }
        case zinc: { Cell z = cell(p * 60.f); c = V{.40f, .415f, .42f} * (.80f + .30f * r01(z.id)); me = .95f; ro = .34f + .16f * r01(z.id * 7u); float d = sat(shut * .9f + st(mid, .62f, .75f) * .5f); c = mix(c, V{.03f, .022f, .016f}, d); me *= 1 - d; ro = mix(ro, .7f, d); break; }
        case weld: { c = rust(.45f); float crest = st(cur[i], .04f, .30f), vale = st(-cur[i], .02f, .20f); c = mix(c, V{.125f, .070f, .043f}, crest * .45f); c = c * (1 - .55f * vale); ro = .74f + .15f * fine; h = scaleH * .3f; break; }
        case bolt: { c = rust(.40f); float e = st(cur[i] + (mid - .5f) * .4f, .12f, .45f) * .55f * (r01(h3(id, 1, 1)) < .5f ? 1 : .25f); c = mix(c, V{.20f, .17f, .145f}, e); me = e * .9f; ro = mix(rough0, .42f, e); h = scaleH * .6f; if (r01(h3(id, 2, 1)) < .30f) { float o = st(mid, .38f, .50f) * (1 - st(cur[i], .1f, .3f)); c = mix(c, V{.080f, .088f, .042f}, o); me *= 1 - o; } break; }
        case cast: case frame: case dark: { V r = rust(k == cast ? .30f : .22f); c = k == cast ? r : r * .70f; float e = st(cur[i] + (mid - .5f) * .5f, .16f, .5f) * st(broad, .42f, .62f) * .5f; c = mix(c, V{.17f, .14f, .12f}, e); me = e * .85f; ro = mix(rough0, .45f, e); h = scaleH * 1.2f + (fbm(p * 420.f, 2) - .5f) * .00022f; break; }
        case scale: case pipew: { V r = rust(k == pipew ? .48f : .26f); c = r; if (k == pipew) c = mix(c, V{.016f, .013f, .012f}, st(p.z + (mid - .5f) * .10f, 1.74f, 1.87f) * .8f); ro = rough0; h = scaleH * 1.4f; break; }
        case track: { flash({.20f, .175f, .15f}, .20f, .44f); float e = st(p.z, .035f, .010f); c = mix(c, V{.21f, .185f, .16f}, e * .5f * st(mid, .3f, .6f)); break; }
        case rope: { c = rust(.45f) * .85f; float gr = st(broad, .45f, .65f); c = mix(c, V{.018f, .014f, .011f}, gr * .6f); ro = mix(.72f, .42f, gr * .6f); break; }
        case rubber: { c = mix(V{.020f, .019f, .018f}, V{.060f, .054f, .046f}, st(broad + (mid - .5f) * .6f + up * .15f, .4f, .75f)); Cell z = cell(p * V{240, 240, 90}); float e = 1 - st(z.d2 - z.d1, .01f, .07f); c = c * (1 - .5f * e); h = -e * .00018f; ro = .74f + .14f * fine; break; }
        case canvas: { float f = st(cur[i] + (mid - .5f) * .3f, -.05f, .25f); c = mix(V{.040f, .032f, .020f}, V{.155f, .122f, .070f}, f * .8f + .2f * mid); c = mix(c, V{.020f, .015f, .011f}, sat(shut * .8f + st(fbm(p * 13.f, 4), .56f, .70f) * .55f)); c = mix(c, rustMid, wet * .4f); float w = std::sin(p.z * 2600) * std::sin(std::atan2(p.y, p.x) * 420); h = w * .00004f; ro = .92f; break; }
        case strap: { float w = std::sin(p.x * 2600) * std::sin((p.y + p.z) * 2600); c = mix(V{.105f, .066f, .032f}, V{.235f, .165f, .092f}, st(broad + (mid - .5f) * .5f, .35f, .7f)) * (.85f + .15f * w); c = mix(c, V{.030f, .022f, .015f}, sat(shut * .7f + st(mid, .60f, .72f) * .5f)); h = w * .00005f; ro = .86f; break; }
        case soil: c = mix(V{.012f, .008f, .005f}, V{.040f, .026f, .016f}, fine); h = fine * .0010f; ro = .95f; break;
        case moss: c = mix(V{.016f, .030f, .006f}, V{.095f, .135f, .022f}, st(fine * .6f + mid * .4f + up * .12f, .42f, .72f)); h = fine * .0012f; ro = .95f; break;
        case leaf: c = mix(V{.028f, .085f, .012f}, V{.080f, .190f, .030f}, mid); ro = .50f; break;
        case petal: c = V{.70f, .67f, .55f} * (.9f + .1f * mid); ro = .6f; break;
        case amber: c = mix(V{.46f, .125f, .008f}, V{.20f, .050f, .006f}, st(mid + shut * .5f, .55f, .8f)); ro = .20f + .25f * mid; break;
        case cable: c = mix(V{.030f, .017f, .011f}, V{.075f, .033f, .017f}, mid); ro = .7f; break;
        case copper: c = mix(V{.45f, .19f, .10f}, V{.09f, .055f, .035f}, st(mid, .4f, .65f)); me = .8f; ro = .45f; break;
        default: c = {.0065f, .0058f, .0052f}; ro = .92f;
      }
      // --- soot, oil, earth: dirt from outside, last
      bool green = k == moss || k == leaf || k == petal || k == amber || k == zinc;
      if (!green) {
        float cr = sat(shut * 1.05f + (mid - .5f) * .35f) * st(shut, .15f, .5f); c = mix(c, V{.0105f, .0072f, .0055f}, cr * .80f); me *= 1 - cr * .8f; ro = mix(ro, .88f, cr * .7f);
        float mud = st(p.z + (fbm(p * 24.f, 4) - .5f) * .16f, .125f, .030f) * (k == track ? .75f : .62f); c = mix(c, mix(V{.046f, .033f, .021f}, V{.105f, .080f, .054f}, st(fine * .5f + mid * .5f, .35f, .65f)), mud * .85f); me *= 1 - mud; ro = mix(ro, .93f, mud); cov *= 1 - st(mud, .3f, .6f) * .7f;
        float dust = st(up, .62f, .97f) * st(mid, .34f, .62f) * .34f * (open > .3f ? 1 : .4f); c = mix(c, V{.110f, .090f, .066f}, dust * .5f); ro = mix(ro, .9f, dust); me *= 1 - dust * .6f;
      }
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
