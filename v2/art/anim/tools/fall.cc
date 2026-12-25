// Falling body for the fight clips: 14 rigid parts, ball and hinge joints with limits,
// muscles that pull towards a keyed pose with a strength per frame, armour hulls on a
// floor with friction. Extended position based dynamics (Mueller et al. 2020), one
// iteration per substep. Units: metres and engine ticks.   fall IN OUT
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <algorithm>
struct V { double x = 0, y = 0, z = 0; };
static V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static V operator*(V a, double s) { return {a.x * s, a.y * s, a.z * s}; }
static double dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static double len(V a) { return std::sqrt(dot(a, a)); }
struct Q { double w = 1, x = 0, y = 0, z = 0; };
static Q mul(Q a, Q b) { return {a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z, a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y, a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x, a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w}; }
static Q conj(Q a) { return {a.w, -a.x, -a.y, -a.z}; }
static Q norm(Q a) { double n = 1 / std::sqrt(a.w * a.w + a.x * a.x + a.y * a.y + a.z * a.z); return {a.w * n, a.x * n, a.y * n, a.z * n}; }
static V rot(Q q, V v) { V u{q.x, q.y, q.z}; V t = cross(u, v) * 2; return v + t * q.w + cross(u, t); }
static V unrot(Q q, V v) { return rot(conj(q), v); }
static V rotvec(Q q) { if (q.w < 0) q = {-q.w, -q.x, -q.y, -q.z}; double s = std::sqrt(q.x * q.x + q.y * q.y + q.z * q.z); if (s < 1e-9) return {}; double a = 2 * std::atan2(s, q.w) / s; return {q.x * a, q.y * a, q.z * a}; }
struct Body { double im, im0; V ii, ii0; V p, v, w, pp; Q q, qq; std::vector<V> h; };
struct Joint { int a, b, type; V ra, rb, ha, hb, ya, yb; double lo, hi, k, damp; Q c; };
struct Cap { int a, b; V a0, a1, b0, b1; double r; };
static std::vector<Body> B;
static V invI(const Body& b, V t) { V l = unrot(b.q, t); return rot(b.q, V{l.x * b.ii.x, l.y * b.ii.y, l.z * b.ii.z}); }
static double wpos(const Body& b, V r, V n) { V c = cross(r, n); return b.im + dot(c, invI(b, c)); }
static double wang(const Body& b, V n) { return dot(n, invI(b, n)); }
static void turn(Body& b, V d) { Q q{0, d.x, d.y, d.z}; Q e = mul(q, b.q); b.q = norm({b.q.w + .5 * e.w, b.q.x + .5 * e.x, b.q.y + .5 * e.y, b.q.z + .5 * e.z}); }
static void pushP(Body& b, V r, V p, double s) { b.p = b.p + p * (s * b.im); turn(b, invI(b, cross(r, p)) * s); }
static double solveP(int a, int b, V ra, V rb, V d, double alpha, double h) {
  double c = len(d); if (c < 1e-9) return 0; V n = d * (1 / c);
  double w = wpos(B[a], ra, n) + (b >= 0 ? wpos(B[b], rb, n) : 0); if (w < 1e-12) return 0; double l = c / (w + alpha / (h * h));
  pushP(B[a], ra, n * l, 1); if (b >= 0) pushP(B[b], rb, n * l, -1); return l;
}
static void solveA(int a, int b, V d, double alpha, double h) {   // rotate a by +d, b by -d (shared)
  double c = len(d); if (c < 1e-9) return; V n = d * (1 / c); double w = wang(B[a], n) + wang(B[b], n); if (w < 1e-12) return; double l = c / (w + alpha / (h * h));
  turn(B[a], invI(B[a], n) * l); turn(B[b], invI(B[b], n) * -l);
}
static void seg(V p1, V q1, V p2, V q2, V& c1, V& c2) {
  V d1 = q1 - p1, d2 = q2 - p2, r = p1 - p2; double a = dot(d1, d1), e = dot(d2, d2), f = dot(d2, r), c = dot(d1, r), b = dot(d1, d2), den = a * e - b * b;
  double s = den > 1e-9 ? std::clamp((b * f - c * e) / den, 0., 1.) : 0, t = (b * s + f) / e;
  if (t < 0) { t = 0; s = std::clamp(-c / a, 0., 1.); } else if (t > 1) { t = 1; s = std::clamp((b - c) / a, 0., 1.); }
  c1 = p1 + d1 * s; c2 = p2 + d2 * t;
}
int main(int, char** v) {
  FILE* f = fopen(v[1], "r"); int nb, nj, nc, nf, ni; double g, mu, rest; int sub;
  auto D = [&] { double x; if (fscanf(f, "%lf", &x) != 1) { fprintf(stderr, "fall: short input\n"); exit(1); } return x; };
  auto I = [&] { return (int)D(); }; auto R3 = [&] { V a; a.x = D(); a.y = D(); a.z = D(); return a; }; auto R4 = [&] { Q q; q.w = D(); q.x = D(); q.y = D(); q.z = D(); return q; };
  nb = I(); nj = I(); nc = I(); nf = I(); ni = I(); g = D(); mu = D(); rest = D(); sub = I();
  B.resize(nb);
  for (auto& b : B) { b.im = 1 / D(); b.ii = R3(); b.p = R3(); b.q = R4(); b.v = R3(); b.w = R3(); int n = I(); while (n--) b.h.push_back(R3()); }
  std::vector<Joint> J(nj);
  for (auto& j : J) { j.a = I(); j.b = I(); j.type = I(); j.ra = R3(); j.rb = R3(); j.ha = R3(); j.hb = R3(); j.ya = R3(); j.yb = R3(); j.lo = D(); j.hi = D(); j.k = D(); j.damp = D(); j.c = R4(); }
  std::vector<Cap> K(nc); for (auto& k : K) { k.a = I(); k.b = I(); k.a0 = R3(); k.a1 = R3(); k.b0 = R3(); k.b1 = R3(); k.r = D(); }
  // per frame: strength per joint, target relative rotation per joint, horizontal guide (x, y, strength)
  std::vector<double> S(nf * nj), G(nf * 3); std::vector<Q> T(nf * nj);
  for (int k = 0; k < nf; k++) { for (int j = 0; j < nj; j++) { S[k * nj + j] = D(); T[k * nj + j] = R4(); } for (int c = 0; c < 3; c++) G[k * 3 + c] = D(); }
  struct Imp { double t; int b; V v, at; }; std::vector<Imp> P(ni); for (auto& i : P) { i.t = D(); i.b = I(); i.v = R3(); i.at = R3(); }
  // carried parts: the first three (pelvis, belly, chest) follow given poses for nk frames
  int nk = I(); struct Pose { V p; Q q; }; std::vector<Pose> C3; if (nk > 0) for (int k = 0; k <= nk; k++) for (int b = 0; b < 3; b++) { Pose o; o.p = R3(); o.q = R4(); C3.push_back(o); }
  for (auto& b : B) { b.im0 = b.im; b.ii0 = b.ii; }
  fclose(f); f = fopen(v[2], "w");
  auto dump = [&] { for (auto& b : B) fprintf(f, "%.7g %.7g %.7g %.9g %.9g %.9g %.9g ", b.p.x, b.p.y, b.p.z, b.q.w, b.q.x, b.q.y, b.q.z); fprintf(f, "\n"); };
  dump(); double h = 1.0 / sub;
  // a limit that the keyed start pose already breaks would throw the body: start from there
  for (auto& q : J) {
    Body &a = B[q.a], &b = B[q.b];
    if (q.type == 1) { V x = rot(a.q, q.ha), ya = rot(a.q, q.ya), yb = rot(b.q, q.yb); double an = std::atan2(dot(cross(ya, yb), x), dot(ya, yb)); q.lo = std::min(q.lo, an); q.hi = std::max(q.hi, an); }
    else q.hi = std::max(q.hi, len(rotvec(mul(b.q, conj(mul(a.q, q.c))))) + .01);
  }
  for (auto& c : K) { Body &a = B[c.a], &b = B[c.b]; V x, y; seg(a.p + rot(a.q, c.a0), a.p + rot(a.q, c.a1), b.p + rot(b.q, c.b0), b.p + rot(b.q, c.b1), x, y); c.r = std::min(c.r, len(x - y)); }
  double deep = 0; for (auto& b : B) for (auto& r : b.h) deep = std::min(deep, b.p.z + rot(b.q, r).z);
  if (!nk) for (auto& b : B) b.p.z -= deep;
  struct Con { int b; V r; double l, vn; }; std::vector<Con> C;
  for (int k = 0; k + 1 < nf; k++) {
    for (auto& i : P) if (i.t >= k && i.t < k + 1) { Body& b = B[i.b]; V r = rot(b.q, i.at); b.v = b.v + i.v * b.im; b.w = b.w + invI(b, cross(r, i.v)); }
    if (nk && k == nk) { double z = 0; for (auto& b : B) for (auto& r : b.h) z = std::min(z, b.p.z + rot(b.q, r).z); for (auto& b : B) b.p.z -= z; }
    for (int b = 0; b < 3; b++) { bool c = k < nk; if (!c && B[b].im == 0) { auto &x = C3[(nk - 1) * 3 + b], &y = C3[nk * 3 + b]; B[b].v = y.p - x.p; B[b].w = rotvec(mul(y.q, conj(x.q))); } B[b].im = c ? 0 : B[b].im0; B[b].ii = c ? V{} : B[b].ii0; }
    for (int s = 0; s < sub; s++) {
      double u = (s + 1) * h;
      for (auto& b : B) {
        b.pp = b.p; b.qq = b.q;
        if (b.im == 0) { int i = int(&b - &B[0]); auto &x = C3[k * 3 + i], &y = C3[(k + 1) * 3 + i]; b.p = x.p + (y.p - x.p) * u; V r = rotvec(mul(y.q, conj(x.q))) * u; double n = len(r); Q d; if (n > 1e-9) d = {std::cos(n / 2), r.x / n * std::sin(n / 2), r.y / n * std::sin(n / 2), r.z / n * std::sin(n / 2)}; b.q = norm(mul(d, x.q)); continue; }
        b.v.z -= g * h; b.p = b.p + b.v * h; V a = b.w * h; double m = len(a); if (m > .5) a = a * (.5 / m); turn(b, a);
      }
      double gs = G[k * 3 + 2]; if (gs > 0) { V d{G[k * 3] - B[0].p.x, G[k * 3 + 1] - B[0].p.y, 0}; for (auto& b : B) { b.v.x += d.x * gs * h; b.v.y += d.y * gs * h; } }
      for (int j = 0; j < nj; j++) {
        Joint& q = J[j]; Body &a = B[q.a], &b = B[q.b];
        // muscle
        double st = S[k * nj + j] * (1 - u) + S[(k + 1) * nj + j] * u;
        if (st > 1e-6) {
          Q t0 = T[k * nj + j], t1 = T[(k + 1) * nj + j]; if (t0.w * t1.w + t0.x * t1.x + t0.y * t1.y + t0.z * t1.z < 0) t1 = {-t1.w, -t1.x, -t1.y, -t1.z};
          Q t = norm({t0.w + (t1.w - t0.w) * u, t0.x + (t1.x - t0.x) * u, t0.y + (t1.y - t0.y) * u, t0.z + (t1.z - t0.z) * u});
          V e = rotvec(mul(b.q, conj(mul(a.q, t)))); solveA(q.a, q.b, e, 1 / (q.k * st), h);
        }
        if (q.type == 1) {                                            // hinge about ha / hb
          V x = rot(a.q, q.ha), y = rot(b.q, q.hb); solveA(q.a, q.b, cross(x, y), 0, h);
          x = rot(a.q, q.ha); V ya = rot(a.q, q.ya), yb = rot(b.q, q.yb); double an = std::atan2(dot(cross(ya, yb), x), dot(ya, yb));
          double o = an < q.lo ? an - q.lo : an > q.hi ? an - q.hi : 0; if (o) solveA(q.a, q.b, x * o, 0, h);
        } else {                                                      // cone about the centre
          V e = rotvec(mul(b.q, conj(mul(a.q, q.c)))); double an = len(e); if (an > q.hi) solveA(q.a, q.b, e * ((an - q.hi) / an), 0, h);
        }
        V ra = rot(a.q, q.ra), rb = rot(b.q, q.rb); solveP(q.a, q.b, ra, rb, (b.p + rb) - (a.p + ra), 0, h);
      }
      for (auto& c : K) {
        Body &a = B[c.a], &b = B[c.b]; V x, y; seg(a.p + rot(a.q, c.a0), a.p + rot(a.q, c.a1), b.p + rot(b.q, c.b0), b.p + rot(b.q, c.b1), x, y);
        V d = x - y; double l = len(d); if (l < c.r && l > 1e-6) solveP(c.a, c.b, x - a.p, y - b.p, d * ((c.r - l) / l), .02 * h * h, h);
      }
      C.clear();
      for (int i = 0; i < nb; i++) for (auto& r0 : B[i].h) {
        Body& b = B[i]; V r = rot(b.q, r0); double z = b.p.z + r.z; if (z >= 0 || b.im == 0) continue;
        V old = b.pp + rot(b.qq, r0); V v0 = b.v + cross(b.w, r); double l = solveP(i, -1, r, {}, V{0, 0, -z}, 0, h);
        r = rot(b.q, r0); V dp = b.p + r - old; dp.z = 0; double t = len(dp);
        if (t > 1e-9) { V n = dp * (-1 / t); double w = wpos(b, r, n), lt = std::min(t / w, mu * l); pushP(b, r, n * lt, 1); }
        C.push_back({i, r0, l, v0.z});
      }
      for (auto& b : B) {
        b.v = (b.p - b.pp) * (1 / h); Q d = mul(b.q, conj(b.qq)); V w = V{d.x, d.y, d.z} * (2 / h); b.w = d.w >= 0 ? w : w * -1;
        b.v = b.v * (1 - .004 * h); b.w = b.w * (1 - .02 * h);
      }
      for (auto& c : C) { Body& b = B[c.b]; V r = rot(b.q, c.r), v0 = b.v + cross(b.w, r); double want = c.vn < -.02 ? -rest * c.vn : 0; if (v0.z < want) { V n{0, 0, 1}; double dv = (want - v0.z) / wpos(b, r, n); b.v = b.v + n * (dv * b.im); b.w = b.w + invI(b, cross(r, n * dv)); } }
      for (auto& q : J) { Body &a = B[q.a], &b = B[q.b]; V d = (b.w - a.w) * std::min(1., (nk && k >= nk ? q.damp * .2 : q.damp) * h); double l = len(d); if (l < 1e-9) continue; V n = d * (1 / l); double ww = wang(a, n) + wang(b, n); if (ww < 1e-12) continue; double p = l / ww; a.w = a.w + invI(a, n) * p; b.w = b.w - invI(b, n) * p; }
    }
    dump();
  }
  fclose(f);
}
