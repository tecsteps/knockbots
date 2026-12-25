// Review renderer: the robot's own GLB mesh with its own base colour, normal and occlusion/roughness/metal
// maps, skinned with the exported poses. GGX key light with a shadow map, hemisphere and studio reflections,
// screen space occlusion, filmic tone curve. Nothing is drawn over the picture.
//   look TEX.bin JOB.bin OUT.rgb
// TEX: int32 sets; per set int32 size, then bc, nm, orm as size*size*3 bytes.
// JOB: int32 meshes, cells, w, h; meshes: int32 path length, path. Cells: int32 bodies; float cam[12] = eye3
// pitch f cu cv zoom pad4; per body: int32 mesh; float tint[4] (w 1 = repaint the yellow), lostL, lostR; M[nb][12].
// MESH: int32 nt, nb; P, N, T(4), UV per corner; W, B two per corner; mat, vis per triangle; float flat[16][8] rgb metal rough emissive3.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <thread>
#include <atomic>
#include <vector>
struct V { float x, y, z; };
static V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static V operator*(V a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static V operator*(V a, V b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
static float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static V norm(V a) { float l = std::sqrt(dot(a, a)); return l > 1e-12f ? a * (1 / l) : V{0, 0, 1}; }
static float sat(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
static float step(float a, float b, float x) { x = sat((x - a) / (b - a)); return x * x * (3 - 2 * x); }
static std::vector<char> slurp(const char *p) { FILE *f = fopen(p, "rb"); if (!f) { perror(p); exit(1); } fseek(f, 0, SEEK_END); long n = ftell(f); rewind(f); std::vector<char> b(n); if (fread(b.data(), 1, n, f) != size_t(n)) exit(1); fclose(f); return b; }
struct Map { std::vector<std::vector<float>> mip; int size = 0;                                // three floats per texel
  void build(const unsigned char *p, int n, bool srgb) { size = n; mip.emplace_back(size_t(n) * n * 3); for (size_t i = 0; i < mip[0].size(); i++) { float v = p[i] / 255.f; mip[0][i] = srgb ? std::pow(v, 2.2f) : v; }
    for (int m = n / 2; m >= 4; m /= 2) { auto &a = mip.back(); std::vector<float> b(size_t(m) * m * 3); int w = m * 2; for (int y = 0; y < m; y++) for (int x = 0; x < m; x++) for (int k = 0; k < 3; k++) b[(y * m + x) * 3 + k] = .25f * (a[((y * 2) * w + x * 2) * 3 + k] + a[((y * 2) * w + x * 2 + 1) * 3 + k] + a[((y * 2 + 1) * w + x * 2) * 3 + k] + a[((y * 2 + 1) * w + x * 2 + 1) * 3 + k]); mip.push_back(std::move(b)); } }
  V at(float u, float v, int l) const { l = std::clamp(l, 0, int(mip.size()) - 1); int n = size >> l; float x = (u - std::floor(u)) * n - .5f, y = (v - std::floor(v)) * n - .5f; int x0 = int(std::floor(x)), y0 = int(std::floor(y)); float a = x - x0, b = y - y0; auto g = [&](int i, int j) { const float *q = &mip[l][(((j % n + n) % n) * n + (i % n + n) % n) * 3]; return V{q[0], q[1], q[2]}; }; return (g(x0, y0) * (1 - a) + g(x0 + 1, y0) * a) * (1 - b) + (g(x0, y0 + 1) * (1 - a) + g(x0 + 1, y0 + 1) * a) * b; } };
struct Mesh { std::vector<char> d; int nt, nb; const float *P, *N, *T, *UV, *W; const int *B, *mat, *vis; const float *flat;
  void load(const char *p) { d = slurp(p); const char *q = d.data(); nt = ((int *)q)[0]; nb = ((int *)q)[1]; q += 8; auto f = [&](int k) { const float *r = (const float *)q; q += size_t(nt) * k * 4; return r; }; P = f(9); N = f(9); T = f(12); UV = f(6); W = f(6); B = (const int *)f(6); mat = (const int *)f(1); vis = (const int *)f(1); flat = (const float *)q; } };
static const V KEY = norm({-.42f, -.78f, .95f}), FILL = norm({.75f, -.75f, .35f}), RIM = norm({.35f, .85f, .55f});
static V env(V d, float r) {                                                                   // a dark hall with two soft boxes and a rim strip
  float k = .06f + r * .55f; V c = V{.055f, .06f, .07f} * 1.f + V{.16f, .18f, .21f} * step(-.35f - r * .4f, .8f + r * .4f, d.z);
  c = c + V{2.6f, 2.45f, 2.2f} * (step(.90f - k * 1.2f, .99f, dot(d, KEY)) / (1 + r * 9)) + V{.55f, .7f, .95f} * (step(.86f - k * 1.2f, .98f, dot(d, FILL)) / (1 + r * 7)) + V{1.2f, 1.5f, 1.9f} * (step(.84f - k, .98f, dot(d, RIM)) / (1 + r * 7)); return c; }
int main(int, char **a) {
  auto tb = slurp(a[1]), jb = slurp(a[2]); const char *t = tb.data(); int ns = *(int *)t; t += 4; std::vector<Map> bc(ns), nm(ns), orm(ns);
  for (int s = 0; s < ns; s++) { int n = *(int *)t; t += 4; auto *u = (const unsigned char *)t; size_t z = size_t(n) * n * 3; std::thread q([&] { bc[s].build(u, n, true); }), r([&] { nm[s].build(u + z, n, false); }); orm[s].build(u + 2 * z, n, false); q.join(); r.join(); t += 3 * z; }
  const char *j = jb.data(); int nm_ = ((int *)j)[0], cells = ((int *)j)[1], w = ((int *)j)[2], h = ((int *)j)[3]; j += 16; std::vector<Mesh> ms(nm_);
  for (auto &m : ms) { int l = *(int *)j; j += 4; m.load(std::string(j, l).c_str()); j += l; }
  struct Body { int mesh; const float *tint, *M; }; struct Cell { const float *cam; std::vector<Body> b; }; std::vector<Cell> L(cells);
  for (auto &q : L) { int n = 0; __builtin_memcpy(&n, j, 4); j += 4; q.cam = (const float *)j; j += 48; for (int i = 0; i < n; i++) { Body b; __builtin_memcpy(&b.mesh, j, 4); b.tint = (const float *)(j + 4); b.M = b.tint + 6; j += 28 + ms[b.mesh].nb * 48; q.b.push_back(b); } }
  const int S = 2, sw = w * S, sh = h * S, SM = 1536; std::vector<unsigned char> img(size_t(cells) * w * h * 3); std::atomic<int> next{0};
  auto work = [&] {
    std::vector<float> z(sw * sh), sm(SM * SM), ao(sw * sh); std::vector<V> col(sw * sh), amb(sw * sh), nn(sw * sh);
    std::vector<std::vector<V>> WP, WN, WT, WB;
    for (int q; (q = next++) < cells;) {
      const float *m = L[q].cam; V eye{m[0], m[1], m[2]}; const float cp = std::cos(m[3]), sp = std::sin(m[3]), f = m[4], zoom = m[7] * S;
      auto proj = [&](V p, float &x, float &y, float &d) { V r = p - eye; float fw = r.y * cp - r.z * sp, up = r.z * cp + r.y * sp; d = fw; x = (r.x * f / fw - m[5]) * zoom + sw * .5f; y = sh * .5f - (up * f / fw - m[6]) * zoom; };
      std::fill(z.begin(), z.end(), 1e9f); std::fill(sm.begin(), sm.end(), -1e9f); int B_ = int(L[q].b.size()); WP.resize(B_); WN.resize(B_); WT.resize(B_); WB.resize(B_);
      V lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}; V lx = norm(cross({0, 0, 1}, KEY)), ly = cross(KEY, lx);
      auto shown = [&](const Body &b, int i) { int v = ms[b.mesh].vis[i]; return v == 0 || (v == 1 && b.tint[4] < .5f) || (v == 2 && b.tint[5] < .5f) || (v == 3 && b.tint[4] > .5f) || (v == 4 && b.tint[5] > .5f); };
      for (int k = 0; k < B_; k++) { auto &b = L[q].b[k]; auto &g = ms[b.mesh]; int n = g.nt * 3; WP[k].resize(n); WN[k].resize(n); WT[k].resize(n); WB[k].resize(n);
        for (int i = 0; i < n; i++) { V p{g.P[i * 3], g.P[i * 3 + 1], g.P[i * 3 + 2]}, no{g.N[i * 3], g.N[i * 3 + 1], g.N[i * 3 + 2]}, ta{g.T[i * 4], g.T[i * 4 + 1], g.T[i * 4 + 2]}, bi = cross(no, ta) * g.T[i * 4 + 3], o{0, 0, 0}, u = o, v = o, x = o;
          for (int e = 0; e < 2; e++) { float s = g.W[i * 2 + e]; if (s <= 0) continue; const float *R = b.M + g.B[i * 2 + e] * 12; auto r3 = [&](V c) { return V{R[0] * c.x + R[1] * c.y + R[2] * c.z, R[4] * c.x + R[5] * c.y + R[6] * c.z, R[8] * c.x + R[9] * c.y + R[10] * c.z}; }; o = o + (r3(p) + V{R[3], R[7], R[11]}) * s; u = u + r3(no) * s; v = v + r3(ta) * s; x = x + r3(bi) * s; }
          WP[k][i] = o; WN[k][i] = u; WT[k][i] = v; WB[k][i] = x; if (shown(b, i / 3)) { V l{dot(o, lx), dot(o, ly), dot(o, KEY)}; lo = {std::min(lo.x, l.x), std::min(lo.y, l.y), std::min(lo.z, l.z)}; hi = {std::max(hi.x, l.x), std::max(hi.y, l.y), std::max(hi.z, l.z)}; } } }
      const float ss = (SM - 8) / std::max(hi.x - lo.x, hi.y - lo.y);
      auto raster = [](int W_, int H_, const float *x, const float *y, auto &&put) { float A = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]); if (std::fabs(A) < 1e-9f) return; A = 1 / A;
        int x0 = std::max(0, int(std::floor(std::min({x[0], x[1], x[2]})))), x1 = std::min(W_ - 1, int(std::max({x[0], x[1], x[2]})) + 1), y0 = std::max(0, int(std::floor(std::min({y[0], y[1], y[2]})))), y1 = std::min(H_ - 1, int(std::max({y[0], y[1], y[2]})) + 1);
        for (int v = y0; v <= y1; v++) for (int u = x0; u <= x1; u++) { float px = u + .5f, py = v + .5f, b1 = ((px - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (py - y[0])) * A, b2 = ((x[1] - x[0]) * (py - y[0]) - (px - x[0]) * (y[1] - y[0])) * A, b0 = 1 - b1 - b2; if (b0 >= 0 && b1 >= 0 && b2 >= 0) put(v * W_ + u, b0, b1, b2); } };
      for (int k = 0; k < B_; k++) { auto &b = L[q].b[k]; for (int i = 0; i < ms[b.mesh].nt; i++) if (shown(b, i) && ms[b.mesh].mat[i] != 15) { float x[3], y[3], d[3]; for (int e = 0; e < 3; e++) { V p = WP[k][i * 3 + e]; x[e] = (dot(p, lx) - lo.x) * ss + 4; y[e] = (dot(p, ly) - lo.y) * ss + 4; d[e] = dot(p, KEY); } raster(SM, SM, x, y, [&](int o, float b0, float b1, float b2) { sm[o] = std::max(sm[o], b0 * d[0] + b1 * d[1] + b2 * d[2]); }); } }
      auto lit = [&](V p, float bias) { float x = (dot(p, lx) - lo.x) * ss + 4, y = (dot(p, ly) - lo.y) * ss + 4, d = dot(p, KEY) + bias, s = 0; int r = 2; for (int v = -r; v <= r; v++) for (int u = -r; u <= r; u++) { int X = int(x + u * 1.4f), Y = int(y + v * 1.4f); s += X < 0 || Y < 0 || X >= SM || Y >= SM || sm[Y * SM + X] < d ? 1 : 0; } return s / 25; };
      auto shade = [&](V p, V n, V base, float metal, float rough, float occ, V &direct, V &ambient) { V v = norm(eye - p); float nv = std::max(.04f, dot(n, v)), al = std::max(.02f, rough * rough), a2 = al * al; V f0 = V{.04f, .04f, .04f} * (1 - metal) + base * metal, df = base * (1 - metal); direct = {0, 0, 0};
        auto light = [&](V l, V c) { float nl = dot(n, l); if (nl <= 0) return; V hh = norm(l + v); float nh = std::max(0.f, dot(n, hh)), vh = std::max(0.f, dot(v, hh)), d = a2 / (3.1416f * std::pow(nh * nh * (a2 - 1) + 1, 2.f)), g = .5f / (nl * std::sqrt(nv * nv * (1 - a2) + a2) + nv * std::sqrt(nl * nl * (1 - a2) + a2)), fr = std::pow(1 - vh, 5.f); V F = f0 + (V{1, 1, 1} - f0) * fr; direct = direct + (df * .3183f + F * std::min(6.f, d * g)) * c * nl; };
        light(KEY, V{5.2f, 4.9f, 4.4f} * lit(p, .012f)); light(FILL, {.75f, .95f, 1.3f}); light(RIM, {1.7f, 2.1f, 2.7f});
        V r = n * (2 * dot(n, v)) - v; float c1 = 1 - rough, b1 = std::min(c1 * c1, std::exp2(-9.28f * nv)) * c1 + (.0425f - .0275f * rough), A = -1.04f * b1 + (1.04f - .572f * rough), C = 1.04f * b1 + (.022f * rough - .04f);
        ambient = (df * V{.20f + .16f * n.z, .22f + .17f * n.z, .26f + .18f * n.z} + env(r, rough) * (f0 * A + V{C, C, C})) * occ; };
      for (int pass = 0; pass < 2; pass++) for (int k = 0; k < B_; k++) { auto &b = L[q].b[k]; auto &g = ms[b.mesh];
        for (int i = 0; i < g.nt; i++) { int mt = g.mat[i]; if ((mt == 15) != (pass == 1) || !shown(b, i)) continue; const V *P = &WP[k][i * 3], *N = &WN[k][i * 3], *T = &WT[k][i * 3], *B = &WB[k][i * 3]; float x[3], y[3], d[3]; for (int e = 0; e < 3; e++) proj(P[e], x[e], y[e], d[e]); if (d[0] < .1f || d[1] < .1f || d[2] < .1f) continue;
          const float *uv = g.UV + i * 6; int lod = 0; if (mt < ns) { float ua = std::fabs((uv[2] - uv[0]) * (uv[5] - uv[1]) - (uv[4] - uv[0]) * (uv[3] - uv[1])) * bc[mt].size * bc[mt].size, pa = std::fabs((x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])); lod = int(std::floor(.5f * std::log2(std::max(1.f, ua / std::max(pa, .01f))))); }
          raster(sw, sh, x, y, [&](int o, float b0, float b1, float b2) { float de = b0 * d[0] + b1 * d[1] + b2 * d[2]; if (de >= z[o]) return; V p = P[0] * b0 + P[1] * b1 + P[2] * b2, n = norm(N[0] * b0 + N[1] * b1 + N[2] * b2), v = norm(eye - p); if (dot(n, v) < 0) n = n * -1.f;
            if (pass) { V di, am; shade(p, n, {0, 0, 0}, 0, .05f, 1, di, am); col[o] = col[o] * .9f + di * .5f; amb[o] = amb[o] * .9f + am; return; }
            z[o] = de; V base, em{0, 0, 0}; float metal, rough, occ = 1;
            if (mt < ns) { float u = b0 * uv[0] + b1 * uv[2] + b2 * uv[4], w_ = b0 * uv[1] + b1 * uv[3] + b2 * uv[5]; base = bc[mt].at(u, w_, lod); V r = orm[mt].at(u, w_, lod), s = nm[mt].at(u, w_, lod) * 2.f - V{1, 1, 1}; occ = r.x; rough = r.y; metal = r.z; n = norm(norm(T[0] * b0 + T[1] * b1 + T[2] * b2) * s.x + norm(B[0] * b0 + B[1] * b1 + B[2] * b2) * s.y + n * std::max(.2f, s.z)); }
            else { const float *q_ = g.flat + mt * 8; base = {q_[0], q_[1], q_[2]}; metal = q_[3]; rough = q_[4]; em = {q_[5], q_[6], q_[7]}; }
            if (b.tint[3] > .5f && base.x > 1.8f * base.z) { float y_ = .2126f * base.x + .7152f * base.y + .0722f * base.z; base = V{b.tint[0], b.tint[1], b.tint[2]} * (y_ * 2.1f); }
            shade(p, n, base, metal, rough, occ, col[o], amb[o]); col[o] = col[o] + em; nn[o] = n; }); } }
      for (int Y = 0; Y < sh; Y++) for (int X = 0; X < sw; X++) { int o = Y * sw + X; if (z[o] < 1e8f) continue;    // hall floor with a half-metre grid
          float rx = ((X + .5f - sw * .5f) / zoom + m[5]) / f, ry = ((sh * .5f - Y - .5f) / zoom + m[6]) / f; V d{rx, cp + ry * sp, ry * cp - sp}; amb[o] = {0, 0, 0}; nn[o] = {0, 0, 1};
          V back = V{.030f, .034f, .042f} + V{.035f, .038f, .043f} * std::max(0.f, 1 - std::fabs(d.z) * 5); col[o] = back; if (d.z >= -1e-4f) continue; float t_ = -eye.z / d.z; V p = eye + d * t_; float px = t_ / (f * zoom), fade = std::exp(-std::max(0.f, p.y - 1) * .16f);
          auto ln = [&](float c, float per, float wd) { float e = std::fabs(c / per - std::round(c / per)) * per; return sat((wd - e) / (px * 2 / std::max(.05f, -d.z)) + .5f); }; float g = std::max(ln(p.x, .5f, .006f), ln(p.y, .5f, .006f)); V base = V{.070f, .073f, .080f} * (1 - .45f * g), di, am; if (fade < .02f) continue; shade(p, {0, 0, 1}, base, 0, .55f, 1, di, am); col[o] = back * (1 - fade) + di * fade * .55f; amb[o] = am * fade; z[o] = t_ * (d.y * cp - d.z * sp); }
      const int K = 14; for (int Y = 0; Y < sh; Y++) for (int X = 0; X < sw; X++) { int o = Y * sw + X; ao[o] = 1; if (z[o] > 1e8f) continue; float R = .16f * f * zoom / z[o], s = 0; int id = (X & 1) * 2 + (Y & 1); for (int k = 0; k < K; k++) { float an = 2.39996f * (k + id * .25f * K) , r = std::sqrt((k + .5f) / K) * R; int U = X + int(std::cos(an) * r), W_ = Y + int(std::sin(an) * r); if (U < 0 || W_ < 0 || U >= sw || W_ >= sh) continue; float dz = z[o] - z[W_ * sw + U]; s += dz > .010f ? 1 / (1 + std::pow(dz / .22f, 2.f)) : 0; } ao[o] = 1 - .85f * sat(s / K * 1.25f); }
      unsigned char *out = &img[size_t(q) * w * h * 3];
      for (int v = 0; v < h; v++) for (int u = 0; u < w; u++) { V s{0, 0, 0}; for (int e = 0; e < S * S; e++) { int o = (v * S + e / S) * sw + u * S + e % S; V c = (col[o] * (.55f + .45f * ao[o]) + amb[o] * ao[o]) * 1.05f; auto tm = [](float x) { return sat(x * (2.51f * x + .03f) / (x * (2.43f * x + .59f) + .14f)); }; s = s + V{tm(c.x), tm(c.y), tm(c.z)}; }
        float k[3] = {s.x, s.y, s.z}; for (int e = 0; e < 3; e++) out[(v * w + u) * 3 + e] = (unsigned char)(255 * std::pow(k[e] / (S * S), 1 / 2.2f) + .5f); } } };
  int T = std::max(1, std::min(8, int(std::thread::hardware_concurrency()) - 2)); std::vector<std::thread> th; for (int i = 0; i < T; i++) th.emplace_back(work); for (auto &x : th) x.join();
  FILE *f = fopen(a[3], "wb"); fwrite(img.data(), 1, img.size(), f); fclose(f);
}
