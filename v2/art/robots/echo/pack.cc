// UV island packer: exact shapes on a texel grid, four rotations, lowest free place first.
//   pack IN OUT GRID MARGIN      IN: int32 n, then per island int32 t and t*6 floats (triangles, metres)
//   OUT: float32 scale (grid cells per unit), then per island int32 rotation, x, y  (cell of the rotated, scaled box corner)
// Finds the largest scale at which everything fits, by bisection.
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <numeric>
#include <thread>
#include <vector>
using std::vector; typedef uint64_t u64;
struct Tri { float p[6]; };
struct Mask { int w = 0, h = 0, n = 0; vector<u64> b; float x0 = 0, y0 = 0; };      // n words per row, one spare
static void rot(int r, float& x, float& y) { for (; r > 0; r--) { float t = x; x = -y; y = t; } }
static Mask raster(const vector<Tri>& T, float s, int r, int m) {
  vector<Tri> q = T; float lo[2] = {1e9f, 1e9f}, hi[2] = {-1e9f, -1e9f};
  for (auto& t : q) for (int k = 0; k < 3; k++) { float &x = t.p[2 * k], &y = t.p[2 * k + 1]; x *= s; y *= s; rot(r, x, y); lo[0] = std::min(lo[0], x); lo[1] = std::min(lo[1], y); hi[0] = std::max(hi[0], x); hi[1] = std::max(hi[1], y); }
  Mask M; M.x0 = lo[0]; M.y0 = lo[1]; int W = int(std::ceil(hi[0] - lo[0])) + 1, H = int(std::ceil(hi[1] - lo[1])) + 1; M.w = W + m; M.h = H + m; M.n = (M.w + 63) / 64 + 1;
  vector<uint8_t> g(size_t(W) * H);
  for (auto& t : q) {
    float x[3], y[3]; for (int k = 0; k < 3; k++) x[k] = t.p[2 * k] - lo[0], y[k] = t.p[2 * k + 1] - lo[1];
    float ar = (x[1] - x[0]) * (y[2] - y[0]) - (y[1] - y[0]) * (x[2] - x[0]); if (ar < 0) { std::swap(x[1], x[2]); std::swap(y[1], y[2]); }
    int ax = std::max(0, int(std::floor(std::min({x[0], x[1], x[2]})))), bx = std::min(W - 1, int(std::floor(std::max({x[0], x[1], x[2]})))), ay = std::max(0, int(std::floor(std::min({y[0], y[1], y[2]})))), by = std::min(H - 1, int(std::floor(std::max({y[0], y[1], y[2]}))));
    for (int j = ay; j <= by; j++) for (int i = ax; i <= bx; i++) { bool in = true;
      for (int k = 0; k < 3 && in; k++) { int l = (k + 1) % 3; float nx = y[k] - y[l], ny = x[l] - x[k]; float cx = nx > 0 ? i + 1.f : float(i), cy = ny > 0 ? j + 1.f : float(j); in = nx * (cx - x[k]) + ny * (cy - y[k]) >= 0; }
      if (in) g[size_t(j) * W + i] = 1; }
  }
  M.b.assign(size_t(M.n) * M.h, 0);                                 // margin: grow to the upper right only, neighbours do the rest
  for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) if (g[size_t(j) * W + i]) for (int v = 0; v <= m; v++) for (int u = 0; u <= m; u++) { int X = i + u; M.b[size_t(j + v) * M.n + X / 64] |= u64(1) << (X & 63); }
  return M;
}
struct Grid { int G, n; vector<u64> b; };
static inline bool hit(const Grid& g, const Mask& M, int x, int y) {
  int w = x >> 6, s = x & 63;
  for (int j = 0; j < M.h; j++) { const u64* a = &g.b[size_t(y + j) * g.n + w]; const u64* c = &M.b[size_t(j) * M.n]; u64 carry = 0;
    for (int k = 0; k < M.n; k++) { u64 v = s ? (c[k] << s) | carry : c[k]; carry = s ? c[k] >> (64 - s) : 0; if (v & a[k]) return true; } }
  return false;
}
int main(int argc, char** argv) {
  FILE* f = fopen(argv[1], "rb"); int G = atoi(argv[3]), m = atoi(argv[4]), n = 0; fread(&n, 4, 1, f); vector<vector<Tri>> I(n);
  double area = 0; vector<double> A(n), D(n);
  for (int i = 0; i < n; i++) { int t; fread(&t, 4, 1, f); I[i].resize(t); fread(I[i].data(), 24, t, f); float lo[2] = {1e9f, 1e9f}, hi[2] = {-1e9f, -1e9f};
    for (auto& q : I[i]) { A[i] += std::abs((q.p[2] - q.p[0]) * (q.p[5] - q.p[1]) - (q.p[3] - q.p[1]) * (q.p[4] - q.p[0])) / 2; for (int k = 0; k < 6; k++) { lo[k & 1] = std::min(lo[k & 1], q.p[k]); hi[k & 1] = std::max(hi[k & 1], q.p[k]); } }
    area += A[i]; D[i] = std::max(hi[0] - lo[0], hi[1] - lo[1]) * 1.0 + std::min(hi[0] - lo[0], hi[1] - lo[1]) * .6; }
  fclose(f); vector<int> ord(n); std::iota(ord.begin(), ord.end(), 0); std::sort(ord.begin(), ord.end(), [&](int a, int b) { return D[a] > D[b]; });
  vector<int> R(n), X(n), Y(n), R1, X1, Y1;
  auto attempt = [&](float s, int g, int mg) {
    Grid O{g, g / 64 + 40, {}}; O.b.assign(size_t(O.n) * g, 0); vector<int> lowY(2048, 0);                          // no place below this row for a box of that size
    for (int id : ord) {
      Mask M[4]; vector<std::thread> th; for (int r = 0; r < 4; r++) th.emplace_back([&, r] { M[r] = raster(I[id], s, r, mg); }); for (auto& t : th) t.join(); th.clear();
      int bx[4], by[4]; std::atomic<int> best{1 << 30};
      for (int r = 0; r < 4; r++) th.emplace_back([&, r] { bx[r] = -1; by[r] = 0; const Mask& q = M[r]; int small = std::min(q.w, q.h) - mg; int y0 = small < 2048 ? lowY[small] : 0;
        for (int y = y0; y + q.h - mg <= g; y++) { if (y + q.h > g && mg) { if (y + q.h - mg > g) break; } if (y + q.h >= best) return; if (y + q.h > g) return;
          for (int x = 0; x + q.w - mg <= g; x++) if (!hit(O, q, x, y)) { bx[r] = x; by[r] = y; int v = y + q.h, o = best; while (v < o && !best.compare_exchange_weak(o, v)) {} return; } } });
      for (auto& t : th) t.join();
      int k = -1; for (int r = 0; r < 4; r++) if (bx[r] >= 0 && (k < 0 || by[r] + M[r].h < by[k] + M[k].h || (by[r] + M[r].h == by[k] + M[k].h && bx[r] < bx[k]))) k = r;
      if (k < 0) { if (g == G) fprintf(stderr, "no room for island %d: %d x %d cells, scale %.1f\n", id, M[0].w, M[0].h, s); return false; }
      const Mask& q = M[k]; int w = bx[k] >> 6, sh = bx[k] & 63;
      for (int j = 0; j < q.h; j++) for (int i = 0; i < q.n; i++) { u64 v = q.b[size_t(j) * q.n + i]; if (!v) continue; u64* a = &O.b[size_t(by[k] + j) * O.n + w + i]; a[0] |= v << sh; if (sh) a[1] |= v >> (64 - sh); }
      R[id] = k; X[id] = bx[k]; Y[id] = by[k];
    }
    return true;
  };
  double lo = std::sqrt(.40 * double(G) * G / area), hi = std::sqrt(.92 * double(G) * G / area), done = 0; int half = G / 2;
  for (int k = 0; k < 7; k++) { double s = (lo + hi) / 2; bool ok = attempt(float(s / 2), half, std::max(1, m / 2)); (ok ? lo : hi) = s; }
  for (double s = lo * 1.012; s > lo * .45; s *= .985) if (attempt(float(s), G, m)) { done = s; break; }
  f = fopen(argv[2], "wb"); float s = float(done); fwrite(&s, 4, 1, f);
  for (int i = 0; i < n; i++) { int v[3] = {R[i], X[i], Y[i]}; fwrite(v, 4, 3, f); } fclose(f);
  printf("PACK %d islands, fill %.1f %%\n", n, area * done * done / double(G) / G * 100); return done > 0 ? 0 : 1;
}
