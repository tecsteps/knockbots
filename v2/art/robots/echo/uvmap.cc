// uvmap IN OUT SIZE : for every texel of an atlas the place and the normal of the model, and how long a texel is. clang++ -O2 -std=c++20 uvmap.cc -o uvmap
// IN = int n, then per triangle 9 pos, 9 nrm, 6 uv, 1 part. OUT = float SIZE x SIZE x 8 : pos, nrm, metres per texel (0: empty), part. The left half of mirrored parts wins.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
struct T { float p[9], n[9], u[6], part; };
int main(int, char** a) {
  FILE* f = fopen(a[1], "rb"); int n; fread(&n, 4, 1, f); std::vector<T> t(n); fread(t.data(), sizeof(T), n, f); fclose(f); const int S = atoi(a[3]); std::vector<float> o(size_t(S) * S * 8, 0);
  std::stable_sort(t.begin(), t.end(), [](const T& x, const T& y) { return (x.p[1] + x.p[4] + x.p[7] > -.003f) > (y.p[1] + y.p[4] + y.p[7] > -.003f); });
  for (auto& q : t) {
    float x[3], y[3]; for (int i = 0; i < 3; i++) x[i] = q.u[i * 2] * S - .5f, y[i] = q.u[i * 2 + 1] * S - .5f; const float A = (x[1] - x[0]) * (y[2] - y[0]) - (y[1] - y[0]) * (x[2] - x[0]); if (std::fabs(A) < 1e-6f) continue;
    float e[3], g[3]; for (int k = 0; k < 3; k++) e[k] = q.p[3 + k] - q.p[k], g[k] = q.p[6 + k] - q.p[k]; const float cx = e[1] * g[2] - e[2] * g[1], cy = e[2] * g[0] - e[0] * g[2], cz = e[0] * g[1] - e[1] * g[0], m = std::sqrt(std::sqrt(cx * cx + cy * cy + cz * cz) / std::fabs(A));
    const int x0 = std::max(0, int(std::floor(std::min({x[0], x[1], x[2]}))) - 1), x1 = std::min(S - 1, int(std::ceil(std::max({x[0], x[1], x[2]}))) + 1), y0 = std::max(0, int(std::floor(std::min({y[0], y[1], y[2]}))) - 1), y1 = std::min(S - 1, int(std::ceil(std::max({y[0], y[1], y[2]}))) + 1);
    for (int j = y0; j <= y1; j++) for (int i = x0; i <= x1; i++) {
      float w[3] = {((x[1] - i) * (y[2] - j) - (y[1] - j) * (x[2] - i)) / A, ((x[2] - i) * (y[0] - j) - (y[2] - j) * (x[0] - i)) / A, 0}; w[2] = 1 - w[0] - w[1]; const bool in = w[0] > -1e-4f && w[1] > -1e-4f && w[2] > -1e-4f;
      if (!in && std::min({w[0], w[1], w[2]}) * std::fabs(A) < -1.6f * std::max({std::hypot(x[1] - x[0], y[1] - y[0]), std::hypot(x[2] - x[0], y[2] - y[0]), std::hypot(x[2] - x[1], y[2] - y[1])})) continue;
      float* r = &o[(size_t(j) * S + i) * 8]; if (r[6] > 0 || (!in && r[6] < 0)) continue;      // below 0: only the margin round a triangle
      for (int k = 0; k < 3; k++) r[k] = q.p[k] * w[0] + q.p[3 + k] * w[1] + q.p[6 + k] * w[2], r[3 + k] = q.n[k] * w[0] + q.n[3 + k] * w[1] + q.n[6 + k] * w[2]; r[6] = in ? m : -m; r[7] = q.part;
    }
  }
  f = fopen(a[2], "wb"); fwrite(o.data(), 4, o.size(), f); fclose(f);
}
