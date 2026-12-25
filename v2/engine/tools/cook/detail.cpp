// Procedural tiling micro-surfaces. RG normal, B roughness offset (.5 = none),
// A albedo/cavity multiplier (.5 = none). Layer order is fixed by DESIGN.md.
#include "cook.h"
#include <cmath>
#include <cstdint>
namespace {
constexpr int S = 512;
uint32_t h(uint32_t x) { x ^= x >> 16; x *= 0x7feb352d; x ^= x >> 15; x *= 0x846ca68b; x ^= x >> 16; return x; }
float rnd(int x, int y, int s) { return h(uint32_t(x) * 73856093u ^ uint32_t(y) * 19349663u ^ uint32_t(s) * 83492791u) / 4294967295.f; }
float fade(float t) { return t * t * t * (t * (t * 6 - 15) + 10); }
float noise(float x, float y, int px, int py, int s) {  // period px, py
  int ix = int(std::floor(x)), iy = int(std::floor(y)); float fx = fade(x - ix), fy = fade(y - iy);
  auto v = [&](int i, int j) { return rnd(((ix + i) % px + px) % px, ((iy + j) % py + py) % py, s); };
  return (v(0, 0) * (1 - fx) + v(1, 0) * fx) * (1 - fy) + (v(0, 1) * (1 - fx) + v(1, 1) * fx) * fy;
}
float fbm(float u, float v, int p, int oct, int s) { float a = .5f, r = 0, n = 0; for (int i = 0; i < oct; i++) { r += a * noise(u * p, v * p, p, p, s + i); n += a; a *= .5f; p *= 2; } return r / n; }
struct Layer { std::vector<float> height, rough, alb; float bump; };
float sm(float a, float b, float x) { x = std::min(1.f, std::max(0.f, (x - a) / (b - a))); return x * x * (3 - 2 * x); }
Layer make(int id) {
  Layer L; L.height.assign(S * S, 0); L.rough.assign(S * S, .5f); L.alb.assign(S * S, .5f); L.bump = 1;
  auto each = [&](auto f) { for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) f(x, y, (x + .5f) / S, (y + .5f) / S, y * S + x); };
  // n thin strokes with toroidal wrap
  auto strokes = [&](int n, int seed, float len, float ang, float spread, float width, float depth, float rough, float alb) {
    for (int k = 0; k < n; k++) { float x0 = rnd(k, 1, seed) * S, y0 = rnd(k, 2, seed) * S, a = ang + (rnd(k, 3, seed) - .5f) * spread, l = len * S * (.25f + rnd(k, 4, seed)), w = width * (.5f + rnd(k, 5, seed)), d = depth * (.3f + .7f * rnd(k, 6, seed)), bend = (rnd(k, 7, seed) - .5f) * .25f;
      for (float t = 0; t < l; t += .5f) { float q = t / l, aa = a + bend * q, e = std::sin(q * 3.14159f); float cx = x0 + std::cos(aa) * t, cy = y0 + std::sin(aa) * t;
        for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) { int X = int(std::floor(cx)) + i, Y = int(std::floor(cy)) + j; float dx = X + .5f - cx, dy = Y + .5f - cy, c = std::exp(-(dx * dx + dy * dy) / (w * w)) * e; int id2 = ((Y % S + S) % S) * S + (X % S + S) % S; L.height[id2] = std::min(L.height[id2], -d * c); L.rough[id2] = std::max(L.rough[id2], .5f + rough * c); L.alb[id2] = std::max(L.alb[id2], .5f + alb * c); } } } };
  switch (id) {
    case 0: each([&](int, int, float u, float v, int i) { float n = fbm(u, v, 48, 4, 1), p = fbm(u, v, 14, 3, 9); L.height[i] = n * .9f - sm(.62f, .8f, p) * .5f; L.rough[i] = .5f + (n - .5f) * .35f; L.alb[i] = .5f + (n - .5f) * .16f; }); L.bump = 1.5f; break;           // sand cast
    case 1: each([&](int, int, float u, float v, int i) { float n = noise(u * 6, v * 256, 6, 256, 3) * .55f + noise(u * 14, v * 512, 14, 512, 4) * .45f, w = fbm(u, v, 5, 3, 7); L.height[i] = n * .35f; L.rough[i] = .5f + (n - .5f) * .4f + (w - .5f) * .25f; L.alb[i] = .5f + (n - .5f) * .12f; }); L.bump = .8f; break;  // brushed
    case 2: each([&](int, int, float u, float v, int i) { float n = fbm(u, v, 9, 5, 5), s = fbm(u, v, 3, 4, 8); L.rough[i] = .5f + (n - .5f) * .34f + (s - .5f) * .3f; L.height[i] = (fbm(u, v, 24, 2, 31) - .5f) * .10f; }); strokes(260, 11, .16f, 0, 6.28f, .55f, .55f, .16f, .05f); strokes(26, 13, .3f, .7f, .6f, .8f, .9f, .22f, .09f); L.bump = .8f; break;  // handled paint
    case 3: each([&](int x, int y, float u, float v, int i) { int n = 64; float a = u * n, b = v * n; int ia = int(a), ib = int(b); float fa = a - ia - .5f, fb = b - ib - .5f; bool over = ((ia + ib) & 1); float t = over ? std::cos(fa * 3.14f) * (1 - fb * fb * 2.4f) : std::cos(fb * 3.14f) * (1 - fa * fa * 2.4f); float fib = noise(over ? a * 1 : a * 6, over ? b * 6 : b * 1, over ? n : n * 6, over ? n * 6 : n, 3); L.height[i] = t * 1.2f + fib * .25f; L.alb[i] = .32f + t * .22f; }); L.bump = 1.6f; break;   // weave
    case 4: each([&](int, int, float u, float v, int i) { float n = fbm(u, v, 6, 7, 21), g = fbm(u, v, 90, 2, 22), p = sm(.70f, .78f, fbm(u, v, 40, 2, 23)); L.height[i] = n * .8f + g * .28f - p * .8f; L.rough[i] = .5f + (n - .5f) * .45f + p * .1f; L.alb[i] = .5f + (n - .5f) * .34f - p * .16f; }); L.bump = 1.6f; break;  // concrete
    case 5: { each([&](int, int, float u, float v, int i) { int n = 56; float a = u * n, b = v * n; int ia = int(a), ib = int(b); float d1 = 9, d2 = 9, id2 = 0; for (int j = -1; j <= 1; j++) for (int k = -1; k <= 1; k++) { int cx = ia + k, cy = ib + j, wx = (cx + n) % n, wy = (cy + n) % n; float dx = cx + rnd(wx, wy, 1) - a, dy = cy + rnd(wx, wy, 2) - b, d = std::sqrt(dx * dx + dy * dy); if (d < d1) { d2 = d1; d1 = d; id2 = rnd(wx, wy, 3); } else if (d < d2) d2 = d; } float e = sm(0, .38f, d2 - d1), n1 = fbm(u, v, 80, 2, 5); L.height[i] = e * (.45f + .55f * id2) + n1 * .22f; L.rough[i] = .5f + (id2 - .5f) * .25f - (1 - e) * .1f; L.alb[i] = .30f + e * (.12f + id2 * .24f); }); L.bump = 2.2f; break; }  // asphalt
    case 6: each([&](int, int, float u, float v, int i) { float n = fbm(u, v, 110, 2, 41); L.height[i] = n * .6f; L.rough[i] = .5f + (n - .5f) * .2f; }); L.bump = .8f; break;                       // moulded polymer, rubber
    default: each([&](int, int, float u, float v, int i) { L.height[i] = fbm(u, v, 22, 2, 51) * .30f; L.rough[i] = .5f + (fbm(u, v, 5, 4, 52) - .5f) * .16f; }); L.bump = .6f; break;               // sprayed gloss coat
  }
  return L;
}
}  // namespace
void cookDetail(const std::string&, const std::string& out, const ModelOptions& o) {
  using basisu::image;
  basisu::basis_compressor_params dummy; (void)dummy;
  std::vector<std::vector<image>> layers(8);
  cook::parallel(8, [&](int l) {
    Layer L = make(l); image im(S, S);
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
      auto H = [&](int i, int j) { return L.height[((y + j + S) % S) * S + (x + i + S) % S]; };
      float dx = (H(-1, 0) - H(1, 0)) * L.bump * 1.6f, dy = (H(0, -1) - H(0, 1)) * L.bump * 1.6f, z = 1 / std::sqrt(dx * dx + dy * dy + 1);
      auto u = [](float v) { return uint8_t(std::min(255.f, std::max(0.f, v * 255 + .5f))); };
      // glTF normal maps are +Y up while rows run down, so flip dy.
      im(x, y).set(u(dx * z * .5f + .5f), u(-dy * z * .5f + .5f), u(L.rough[y * S + x]), u(L.alb[y * S + x]));
    }
    layers[l] = cook::mipsColor(im, false, S);
  });
  cook::writeLdrArray(out, layers, o.tex);
  printf("detail %s: 8 layers\n", out.c_str());
}
