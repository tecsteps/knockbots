#include "fight2.cpp"
#include <cstdio>
#include <cstdlib>
int main(int, char** v) { const int N = atoi(v[1]); auto* q = (const unsigned*)state(); unsigned h = 2166136261u; static_assert(sizeof(Game) == 87 * 4);
  for (int i = 0; i < N; i++) { unsigned s = unsigned(i) * 77 + 5; auto rnd = [&] { s = s * 1664525u + 1013904223u; return s >> 8; }; reset(i % 10, i / 10 % 10, i % 4 - 1, unsigned(i)); int a = 0, b = 0; for (int t = 0; t < 1500; t++) { if (rnd() % 5 == 0) a = int(rnd() % 512); if (rnd() % 5 == 0) b = int(rnd() % 512); step(a, i % 3 ? b : -1); for (int k = 0; k < 87; k++) h = (h ^ q[k]) * 16777619u; } } printf("%u\n", h); }
