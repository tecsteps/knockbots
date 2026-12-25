// Small z-buffer renderer for animation previews (not a deliverable): rigid and
// two-bone skinning, one key light, sky light, rim, planar floor shadow, grid.
//   preview MESH.bin JOB.bin OUT.rgb
// JOB: int32 cells, w, h; per cell: int32 bodies; float cam[12] = eye3 pitch
// f(ndc scale) cu cv zoom(px per ndc) pad4; per body: float tint[4], M[nb][12].
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <thread>
#include <vector>
struct V { float x, y, z; };
static V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static V operator*(V a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V norm(V a) { float l = std::sqrt(dot(a, a)); return l > 0 ? a * (1 / l) : a; }
static std::vector<char> slurp(const char *p) {
  FILE *f = fopen(p, "rb"); if (!f) { perror(p); exit(1); }
  fseek(f, 0, SEEK_END); long n = ftell(f); rewind(f);
  std::vector<char> b(n); if (fread(b.data(), 1, n, f) != size_t(n)) exit(1); fclose(f); return b;
}
int main(int c, char **a) {
  auto mb = slurp(a[1]), jb = slurp(a[2]);
  const int nt = *(int *)mb.data(), nb = *(int *)(mb.data() + 4);
  const float *P = (float *)(mb.data() + 8), *N = P + nt * 9, *W = N + nt * 9;
  const int *B = (int *)(W + nt * 6); const float *C = (float *)(B + nt * 6);
  const char *j = jb.data(); const int cells = ((int *)j)[0], w = ((int *)j)[1], h = ((int *)j)[2]; j += 12;
  struct Cell { const float *cam; std::vector<const float *> bodies; };
  std::vector<Cell> L(cells);
  for (auto &q : L) { int n = *(int *)j; j += 4; q.cam = (float *)j; j += 48;
    for (int i = 0; i < n; i++) { q.bodies.push_back((float *)j); j += 4 * (4 + nb * 12); } }
  const int S = 2, sw = w * S, sh = h * S;
  std::vector<unsigned char> img(size_t(cells) * w * h * 3);
  const V key = norm({-.45f, -.75f, .95f}), rim = norm({.5f, .8f, .45f});
  auto work = [&](int first, int step) {
    std::vector<float> z(sw * sh), col(sw * sh * 3), shade(sw * sh); std::vector<V> wp(nt * 3), wn(nt * 3);
    for (int q = first; q < cells; q += step) {
      const float *m = L[q].cam; V eye{m[0], m[1], m[2]}; float cp = cos(m[3]), sp = sin(m[3]), f = m[4];
      auto proj = [&](V p, float &x, float &y, float &d) {
        V r = p - eye; float fw = r.y * cp - r.z * sp, up = r.z * cp + r.y * sp; d = fw;
        x = (r.x * f / fw - m[5]) * m[7] * S + sw * .5f; y = sh * .5f - (up * f / fw - m[6]) * m[7] * S; };
      std::fill(z.begin(), z.end(), 1e9f); std::fill(shade.begin(), shade.end(), 1.f);
      auto tri = [&](V p0, V p1, V p2, auto &&put) {
        float x[3], y[3], d[3]; proj(p0, x[0], y[0], d[0]); proj(p1, x[1], y[1], d[1]); proj(p2, x[2], y[2], d[2]);
        if (d[0] < .1 || d[1] < .1 || d[2] < .1) return;
        float A = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]); if (std::fabs(A) < 1e-9f) return;
        int x0 = std::max(0, int(std::min({x[0], x[1], x[2]}))), x1 = std::min(sw - 1, int(std::max({x[0], x[1], x[2]})) + 1);
        int y0 = std::max(0, int(std::min({y[0], y[1], y[2]}))), y1 = std::min(sh - 1, int(std::max({y[0], y[1], y[2]})) + 1);
        for (int v = y0; v <= y1; v++) for (int u = x0; u <= x1; u++) {
          float px = u + .5f, py = v + .5f;
          float b1 = ((px - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (py - y[0])) / A;
          float b2 = ((x[1] - x[0]) * (py - y[0]) - (px - x[0]) * (y[1] - y[0])) / A, b0 = 1 - b1 - b2;
          if (b0 < 0 || b1 < 0 || b2 < 0) continue;
          put(v * sw + u, b0 * d[0] + b1 * d[1] + b2 * d[2], b0, b1, b2); } };
      for (auto b : L[q].bodies) {
        const float *M = b + 4;
        for (int i = 0; i < nt * 3; i++) {
          V p{P[i * 3], P[i * 3 + 1], P[i * 3 + 2]}, n{N[i * 3], N[i * 3 + 1], N[i * 3 + 2]}, o{0, 0, 0}, k{0, 0, 0};
          for (int e = 0; e < 2; e++) { float g = W[i * 2 + e]; if (g <= 0) continue; const float *t = M + B[i * 2 + e] * 12;
            o = o + V{t[0] * p.x + t[1] * p.y + t[2] * p.z + t[3], t[4] * p.x + t[5] * p.y + t[6] * p.z + t[7], t[8] * p.x + t[9] * p.y + t[10] * p.z + t[11]} * g;
            k = k + V{t[0] * n.x + t[1] * n.y + t[2] * n.z, t[4] * n.x + t[5] * n.y + t[6] * n.z, t[8] * n.x + t[9] * n.y + t[10] * n.z} * g; }
          wp[i] = o; wn[i] = k; }
        for (int i = 0; i < nt; i++) {
          V s[3]; for (int e = 0; e < 3; e++) { V p = wp[i * 3 + e]; float t = std::max(0.f, p.z) / key.z; s[e] = {p.x - key.x * t, p.y - key.y * t, 0}; }
          tri(s[0], s[1], s[2], [&](int o, float, float, float, float) { shade[o] = .34f; });
          tri(wp[i * 3], wp[i * 3 + 1], wp[i * 3 + 2], [&](int o, float d, float b0, float b1, float b2) {
            if (d >= z[o]) return; z[o] = d;
            V n = norm(wn[i * 3] * b0 + wn[i * 3 + 1] * b1 + wn[i * 3 + 2] * b2), p = wp[i * 3] * b0 + wp[i * 3 + 1] * b1 + wp[i * 3 + 2] * b2, v = norm(eye - p);
            if (dot(n, v) < 0) n = n * -1.f;
            float df = std::max(0.f, dot(n, key)), am = .30f + .22f * n.z, rm = std::pow(std::max(0.f, dot(n, rim)), 2.f) * .55f;
            float sp2 = std::pow(std::max(0.f, dot(n, norm(v + key))), 40.f) * .5f;
            for (int e = 0; e < 3; e++) col[o * 3 + e] = C[i * 3 + e] * b[e] * (df * 1.15f + am) + rm * (e == 0 ? .5f : e == 1 ? .7f : 1.f) * .5f + sp2; }); } }
      unsigned char *out = &img[size_t(q) * w * h * 3];
      for (int v = 0; v < h; v++) for (int u = 0; u < w; u++) {
        float s[3] = {0, 0, 0};
        for (int e = 0; e < S * S; e++) {
          int X = u * S + e % S, Y = v * S + e / S, o = Y * sw + X;
          if (z[o] < 1e8f) { for (int k = 0; k < 3; k++) s[k] += col[o * 3 + k]; continue; }
          float rx = ((X + .5f - sw * .5f) / (m[7] * S) + m[5]) / f, ry = ((sh * .5f - Y - .5f) / (m[7] * S) + m[6]) / f;
          V d{rx, cp + ry * sp, ry * cp - sp}; float g = .17f + .10f * std::max(0.f, 1 - d.z * 4);
          if (d.z < -1e-4f) { float t = -eye.z / d.z; V p = eye + d * t; g = .26f * std::max(.35f, 1 - std::fabs(p.y) * .09f);
            float lw = .006f + t * .0004f, gx = std::fabs(p.x * 2 - std::round(p.x * 2)) * .5f, gy = std::fabs(p.y * 2 - std::round(p.y * 2)) * .5f;
            if (t < 25 && (gx < lw || gy < lw)) g *= 1.7f; g *= shade[o]; }
          s[0] += g * .9f; s[1] += g; s[2] += g * 1.15f; }
        for (int k = 0; k < 3; k++) out[(v * w + u) * 3 + k] = (unsigned char)(255 * std::min(1.f, std::pow(std::max(0.f, s[k] / (S * S)), 1 / 2.2f))); } } };
  int T = std::max(1, std::min(8, int(std::thread::hardware_concurrency()) - 2)); std::vector<std::thread> th;
  for (int i = 0; i < T; i++) th.emplace_back(work, i, T); for (auto &t : th) t.join();
  FILE *f = fopen(a[3], "wb"); fwrite(img.data(), 1, img.size(), f); fclose(f);
}
