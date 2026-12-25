// clipedit PACK.kba OUT.kba [-clip ...] [+clip=OTHER.kba ...]      takes clips out of a cooked pack, or puts the clip of that
// name from another pack in its place, or adds it if there is none (same skeleton). Everything else keeps its values. Built by cook_clips.py.
#include "anim/format.h"
#include "meshoptimizer.h"
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iterator>
#include <string>
#include <vector>
using namespace kb;
struct Pack { kba::Header h; std::vector<kba::Joint> j; std::vector<uint16_t> t; std::vector<kba::Clip> c; std::vector<kba::Span> s; std::vector<kba::Event> e; std::vector<int16_t> rot, hip; };
static bool read(const char* f, Pack& p) {
  std::ifstream i(f, std::ios::binary); std::vector<char> d{std::istreambuf_iterator<char>(i), {}}; if (d.size() < sizeof p.h) return false; const char* at = d.data(); auto take = [&](void* to, size_t n) { memcpy(to, at, n); at += n; }; take(&p.h, sizeof p.h); if (p.h.magic != kba::kMagic || p.h.version != kba::kVersion) return false;
  p.j.resize(p.h.joints); take(p.j.data(), p.j.size() * sizeof(kba::Joint)); p.t.resize(p.h.tracks + (p.h.tracks & 1)); take(p.t.data(), p.t.size() * 2); p.c.resize(p.h.clips); take(p.c.data(), p.c.size() * sizeof(kba::Clip)); p.s.resize(p.h.spans); take(p.s.data(), p.s.size() * sizeof(kba::Span)); p.e.resize(p.h.events); take(p.e.data(), p.e.size() * sizeof(kba::Event));
  p.rot.resize(size_t(p.h.keys) * p.h.tracks * 4); p.hip.resize(size_t(p.h.keys) * 4); auto* b = reinterpret_cast<const unsigned char*>(at); return !meshopt_decodeVertexBuffer(p.rot.data(), size_t(p.h.keys) * p.h.tracks, 8, b, p.h.rotBytes) && !meshopt_decodeVertexBuffer(p.hip.data(), p.h.keys, 8, b + p.h.rotBytes, p.h.hipBytes);
}
// A pack without the own parts of the robot (ears, tail, flaps): they are put in at rest. False: it moves joints this pack has not.
static bool widen(Pack& f, const Pack& p) {
  auto name = [](const Pack& q, size_t t) { return std::string(q.j[q.t[t]].name); }; const size_t A = f.h.tracks, B = p.h.tracks; std::vector<int> from(B, -1); size_t found = 0; for (size_t b = 0; b < B; b++) for (size_t a = 0; a < A; a++) if (name(f, a) == name(p, b)) from[b] = int(a), found++;
  std::vector<int16_t> rot; for (auto& c : f.c) { const size_t len = c.last + 1u; for (size_t b = 0; b < B; b++) for (size_t k = 0; k < len; k++) { const int16_t rest[4] = {0, 0, 0, 8191}; const int16_t* q = from[b] < 0 ? rest : &f.rot[((c.firstKey * A) + size_t(from[b]) * len + k) * 4]; rot.insert(rot.end(), q, q + 4); } }
  f.rot = std::move(rot); f.t = p.t; f.h.tracks = p.h.tracks; return found == A;
}
int main(int n, char** a) {
  if (n < 3) return 1; Pack p; if (!read(a[1], p)) return fprintf(stderr, "cannot read %s\n", a[1]), 1; Pack o; o.h = p.h; o.j = p.j; o.t = p.t; std::vector<Pack> from{size_t(n)}; size_t T = p.h.tracks;
  const size_t had = p.c.size(); for (int i = 3; i < n; i++) if (std::string x = a[i] + 1; a[i][0] == '+') if (size_t e = x.find('='); e != std::string::npos && e < sizeof(kba::Clip::name)) if (x.resize(e); std::none_of(p.c.begin(), p.c.end(), [&](auto& c) { return x == c.name; })) { kba::Clip c{}; memcpy(c.name, x.c_str(), e); p.c.push_back(c); }      // a new one: an empty place, filled below
  for (auto& c : p.c) {
    const Pack* q = &p; kba::Clip k = c; bool out = false; for (int i = 3; i < n; i++) { std::string x = a[i] + 1; if (a[i][0] == '-') out |= x == c.name; else if (size_t e = x.find('='); e != std::string::npos && x.substr(0, e) == c.name) { Pack& f = from[size_t(i)]; if (f.c.empty() && !read(x.c_str() + e + 1, f)) return fprintf(stderr, "cannot read %s\n", x.c_str()), 1; if (f.t != p.t && !widen(f, p)) return fprintf(stderr, "another skeleton: %s\n", x.c_str()), 1; for (auto& y : f.c) if (!strcmp(y.name, c.name)) k = y, q = &f; } }
    if (out) continue; if (!k.spans && !k.last) return fprintf(stderr, "no clip %s\n", k.name), 1; const uint32_t key = k.firstKey, len = k.last + 1u, sp = k.firstSpan, ev = k.firstEvent; k.firstKey = uint32_t(o.hip.size() / 4); k.firstSpan = uint32_t(o.s.size()); k.firstEvent = uint32_t(o.e.size());
    o.rot.insert(o.rot.end(), q->rot.begin() + long(key * T * 4), q->rot.begin() + long((key + len) * T * 4)); o.hip.insert(o.hip.end(), q->hip.begin() + long(key * 4), q->hip.begin() + long((key + len) * 4)); o.s.insert(o.s.end(), q->s.begin() + sp, q->s.begin() + sp + k.spans); o.e.insert(o.e.end(), q->e.begin() + ev, q->e.begin() + ev + k.events); o.c.push_back(k);
  }
  meshopt_encodeVertexVersion(1); auto enc = [](const std::vector<int16_t>& v) { std::vector<unsigned char> b(meshopt_encodeVertexBufferBound(v.size() / 4, 8)); b.resize(meshopt_encodeVertexBuffer(b.data(), b.size(), v.data(), v.size() / 4, 8)); return b; }; auto r = enc(o.rot), h = enc(o.hip);
  o.h.clips = uint32_t(o.c.size()); o.h.spans = uint32_t(o.s.size()); o.h.events = uint32_t(o.e.size()); o.h.keys = uint32_t(o.hip.size() / 4); o.h.rotBytes = uint32_t(r.size()); o.h.hipBytes = uint32_t(h.size());
  std::ofstream f(a[2], std::ios::binary); auto put = [&](const void* d, size_t b) { f.write(static_cast<const char*>(d), long(b)); }; put(&o.h, sizeof o.h); put(o.j.data(), o.j.size() * sizeof(kba::Joint)); put(o.t.data(), o.t.size() * 2); put(o.c.data(), o.c.size() * sizeof(kba::Clip)); put(o.s.data(), o.s.size() * sizeof(kba::Span)); put(o.e.data(), o.e.size() * sizeof(kba::Event)); put(r.data(), r.size()); put(h.data(), h.size());
  printf("%s: %zu -> %zu clips, %zu bytes\n", a[2], had, o.c.size(), size_t(f.tellp())); return 0;
}
