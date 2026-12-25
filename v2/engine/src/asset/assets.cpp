#include "asset/assets.h"
#include "life/format.h"
#include "meshoptimizer.h"
#include <emscripten/emscripten.h>
#include <cstdio>
#include <cstring>
#include <map>
#include <unordered_map>

EM_JS_DEPS(kb_assets, "$WebGPU,$UTF8ToString,emwgpuCreateTexture");
// Assets may be stored gzip-compressed; the magic decides, not the header.
EM_JS(void, js_fetch, (int id, const char* u), {
  const url = UTF8ToString(u);
  (async () => {
    const r = await fetch(url);
    if (!r.ok) throw Error(String(r.status));
    let b = new Uint8Array(await r.arrayBuffer());
    const wire = b.length;
    if (b[0] === 0x1f && b[1] === 0x8b) b = new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
    const p = _malloc(b.length);
    HEAPU8.set(b, p);
    _kb_bytes(id, p, b.length, wire);
    _free(p);
  })().catch((e) => { console.error('asset ' + url + ': ' + e.message); _kb_bytes(id, 0, 0, 0); });
});
// Module.transcode is provided by the page (web/app.js) and answers from a worker.
EM_JS(void, js_texture, (int id, const char* u, int kind, int caps, int cap, int more, int device), {
  const url = UTF8ToString(u);
  Module['transcode'](url, kind, caps, cap, { 'keep': !!more }).then((t) => {
    const dev = WebGPU.getJsObject(device);
    const tex = dev['createTexture']({ 'label': url.split('/').pop(), 'size': [t['w'], t['h'], t['layers']], 'format': t['format'], 'mipLevelCount': t['mips'].length, 'usage': 7 });     // also a source of copies: the small levels move into a late map
    t['mips'].forEach((m, l) => {
      const e = t['edge'];
      dev['queue']['writeTexture']({ 'texture': tex, 'mipLevel': l }, m['data'], { 'bytesPerRow': m['row'], 'rowsPerImage': m['rows'] }, [Math.ceil(m['w'] / e) * e, Math.ceil(m['h'] / e) * e, t['layers']]);
    });
    _kb_texture(id, WebGPU.importJsTexture(tex), t['w'], t['h'], t['layers'], t['mips'].length, t['size'], t['full']);
  }).catch((e) => { console.error('texture ' + url + ': ' + (e.message || e)); _kb_texture(id, 0, 0, 0, 0, 0, 0, 0); });
});

// Late maps (web/late.js): hands the page the texture in use, and takes the finer one it has filled.
EM_JS(void, js_late_base, (int tex, int device), { Module['late'] = { 'base': WebGPU.getJsObject(tex), 'device': WebGPU.getJsObject(device) } });
EM_JS(WGPUTexture, js_late_take, (), { return WebGPU.importJsTexture(Module['late']['next']) });

namespace kb {
using namespace fmt;
int Skeleton::find(std::string_view n) const { for (int i = 0; i < size(); i++) if (joints[size_t(i)].name == n) return i; return -1; }
uint64_t Model::moduleBit(std::string_view n) const { for (size_t i = 0; i < modules.size(); i++) if (modules[i] == n) return 1ull << i; return 0; }
uint64_t Model::modulesWith(std::string_view p) const { uint64_t m = 0; for (size_t i = 0; i < modules.size(); i++) if (modules[i].starts_with(p)) m |= 1ull << i; return m; }

vec3 Environment::irradiance(vec3 p, vec3 n) const {
  if (shCpu.empty()) return vec3(.1f);
  vec3 lo = glm::make_vec3(head.probeMin), hi = glm::make_vec3(head.probeMax), d(float(head.dimX), float(head.dimY), float(head.dimZ));
  vec3 q = glm::clamp((p - lo) / (hi - lo), vec3(0), vec3(1)) * (d - 1.f), f = glm::fract(q); glm::ivec3 b(q), m = glm::ivec3(d) - 1;
  float c[12]{};
  for (int k = 0; k < 8; k++) { glm::ivec3 o(k & 1, k >> 1 & 1, k >> 2), a = glm::min(b + o, m); float w = (o.x ? f.x : 1 - f.x) * (o.y ? f.y : 1 - f.y) * (o.z ? f.z : 1 - f.z); const float* s = &shCpu[size_t((a.z * int(head.dimY) + a.y) * int(head.dimX) + a.x) * 12]; for (int i = 0; i < 12; i++) c[i] += s[i] * w; }
  vec3 r; for (int i = 0; i < 3; i++) { vec3 g(c[3 + i], c[6 + i], c[9 + i]); float l = glm::length(g), t = std::min(l / std::max(c[i], 1e-5f), .98f), u = .5f + .5f * glm::dot(g, n) / std::max(l, 1e-6f), e = 1 + 2 * t, a = (1 - t) / (1 + t); r[i] = c[i] * (a + (1 - a) * (e + 1) * std::pow(std::max(u, 0.f), e)); }
  return r;
}

namespace assets {
namespace {
struct Req { std::function<void(const uint8_t*, size_t)> bytes; TexturePtr tex; wgpu::TextureViewDimension dim; };
std::unordered_map<int, Req> reqs; int nextId = 1, total = 0; size_t wire = 0; int capFirst = 0, capFull = 0;
std::map<std::string, std::weak_ptr<Model>> models; std::map<std::string, std::weak_ptr<Environment>> envs; std::map<std::string, std::weak_ptr<TextureRes>> texs;
std::string folder(const std::string& u) { return u.substr(0, u.rfind('/') + 1); }
template <class T> std::vector<T> read(const uint8_t* d, const Section& s) { std::vector<T> v(s.count); if (s.count) memcpy(v.data(), d + s.offset, s.count * sizeof(T)); return v; }

bool parse(Model& m, const uint8_t* d, size_t n) {
  if (n < sizeof(ModelHeader)) return false;
  memcpy(&m.head, d, sizeof(ModelHeader)); auto& h = m.head;
  if (h.magic != kModelMagic || h.version != kVersion) { printf("%s: format version %u, engine needs %u; cook it again\n", m.url.c_str(), h.version, kVersion); return false; }
  auto tex = read<fmt::Texture>(d, h.textures); auto mats = read<fmt::Material>(d, h.materials); m.prims = read<Prim>(d, h.prims);
  for (auto& x : read<Module>(d, h.modules)) m.modules.push_back(x.name);
  for (auto& j : read<fmt::Joint>(d, h.joints)) {
    Skeleton::Joint o; o.name = j.name; o.parent = j.parent; mat4 i(1); for (int r = 0; r < 3; r++) for (int c = 0; c < 4; c++) i[c][r] = j.invBind[r * 4 + c];
    o.invBind = i; o.bind = glm::inverse(i); o.t = glm::make_vec3(j.t); o.r = quat(j.r[3], j.r[0], j.r[1], j.r[2]); o.s = glm::make_vec3(j.s); m.skeleton.joints.push_back(o);
  }
  std::vector<VertexA> a(h.vertexCount); std::vector<VertexB> b(h.vertexCount); std::vector<uint32_t> ix(h.indexCount);
  if (meshopt_decodeVertexBuffer(a.data(), a.size(), 16, d + h.vertexA.offset, h.vertexA.bytes) || meshopt_decodeVertexBuffer(b.data(), b.size(), 16, d + h.vertexB.offset, h.vertexB.bytes) ||
      meshopt_decodeIndexBuffer(ix.data(), ix.size(), 4, d + h.indices.offset, h.indices.bytes)) { printf("%s: damaged geometry\n", m.url.c_str()); return false; }
  using U = wgpu::BufferUsage;
  m.vertexA = gpu.buffer("vertex a", a.data(), a.size() * 16, U::Vertex); m.vertexB = gpu.buffer("vertex b", b.data(), b.size() * 16, U::Vertex); m.indices = gpu.buffer("index", ix.data(), ix.size() * 4, U::Index);
  std::string dir = folder(m.url);
  for (auto& k : mats) { kb::Material x; x.data = k; if (std::string_view(k.name).ends_with("_light2")) x.data.light = Fire; for (int s = 0; s < TexSlots; s++) if (k.tex[s] >= 0) x.tex[s] = texture(dir + tex[size_t(k.tex[s])].file, TexKind(tex[size_t(k.tex[s])].kind)); m.materials.push_back(std::move(x)); }
  return true;
}
}  // namespace

void init(int first, int full) { capFirst = first; capFull = full; }
static void request(const TexturePtr& t, int cap) {
  int id = nextId++; total++; reqs[id] = {nullptr, t, t->dim};
  js_texture(id, t->url.c_str(), int(t->kind), (gpu.bc ? 1 : 0) | (gpu.astc ? 2 : 0), t->dim == wgpu::TextureViewDimension::e2D ? cap : 0, cap != capFull, int(uintptr_t(gpu.device.Get())));
}
// The size the worker would deliver at the final cap: whole mips only (2040 -> 1020 at 1024).
static int finalSize(const TextureRes& t) { int s = int(t.full); while (capFull && s > capFull) s >>= 1; return s; }
static bool small(const TextureRes& t) { return t.ready && !t.refining && t.dim == wgpu::TextureViewDimension::e2D && int(std::max(t.w, t.h)) < finalSize(t); }
bool complete() { for (auto& [u, w] : texs) if (auto t = w.lock(); t && small(*t)) return false; return reqs.empty(); }
void refine() {
  if (!reqs.empty()) return;
  int n = 0; for (auto& [u, w] : texs) if (auto t = w.lock(); t && small(*t)) { t->refining = true; request(t, capFull); if (++n == 2) return; }
}
int pending() { return int(reqs.size()); }
int requested() { return total; }
size_t downloaded() { return wire; }

void bytes(const std::string& url, std::function<void(const uint8_t*, size_t)> done) { int id = nextId++; total++; reqs[id] = {std::move(done), nullptr, {}}; js_fetch(id, url.c_str()); }

TexturePtr texture(const std::string& url, TexKind kind, wgpu::TextureViewDimension dim) {
  if (auto t = texs[url].lock()) return t;
  auto t = std::make_shared<TextureRes>(); texs[url] = t; t->url = url; t->kind = kind; t->dim = dim; request(t, capFirst); return t;
}
bool offered() { for (auto& [u, w] : texs) if (auto t = w.lock(); t && t->next) return true; return false; }
void exchange() {
  for (auto& [u, w] : texs) if (auto t = w.lock(); t && t->next) {
    t->tex.Destroy();                    // the last picture with it is on its way already; WebGPU keeps it that long
    t->tex = std::move(t->next); t->next = nullptr; t->sharp = true; t->w *= 2; t->h *= 2; t->mips++; t->full = std::max(t->w, t->h); t->version++; t->view = view(t->tex, t->dim);
  }
}
TexturePtr solid(uint8_t r, uint8_t g, uint8_t b, uint8_t a) {
  auto t = std::make_shared<TextureRes>(); uint8_t c[4] = {r, g, b, a};
  t->tex = gpu.texture("solid", 1, 1, wgpu::TextureFormat::RGBA8Unorm, wgpu::TextureUsage::TextureBinding | wgpu::TextureUsage::CopyDst); gpu.writeTexture(t->tex, c, 4, 4, 1, {1, 1, 1}); t->view = view(t->tex); t->ready = true; return t;
}
ModelPtr model(const std::string& url) {
  if (auto m = models[url].lock()) return m;
  auto m = std::make_shared<Model>(); m->url = url; models[url] = m;
  bytes(url, [m](const uint8_t* d, size_t n) { if (d && parse(*m, d, n)) m->ready = true; else m->failed = true; });
  return m;
}
EnvPtr environment(const std::string& url) {
  if (auto e = envs[url].lock()) return e;
  auto e = std::make_shared<Environment>(); e->url = url; envs[url] = e;
  bytes(url, [e](const uint8_t* d, size_t n) {
    auto& h = e->head; if (!d || n < sizeof h) { e->failed = true; return; }
    memcpy(&h, d, sizeof h); if (h.magic != kEnvMagic || h.version != kVersion) { printf("%s: cook it again (format %u)\n", e->url.c_str(), h.version); e->failed = true; return; }
    std::string dir = folder(e->url); if (h.model[0]) e->model = model(dir + h.model);
    using V = wgpu::TextureViewDimension;
    if (h.reflProbes) e->reflections = texture(dir + h.reflFile, Hdr, V::CubeArray);
    if (h.lightmaps) e->lightmaps = texture(dir + h.lightmapFile, Hdr, V::e2DArray);
    if (h.keymasks) e->keymask = texture(dir + h.keymaskFile, Data);
    e->sh = gpu.texture("probes", h.dimX, h.dimY, wgpu::TextureFormat::RGBA16Float, wgpu::TextureUsage::TextureBinding | wgpu::TextureUsage::CopyDst, 1, 1, h.dimZ * 3, wgpu::TextureDimension::e3D);
    gpu.writeTexture(e->sh, d + h.sh.offset, h.sh.bytes, h.dimX * 8, h.dimY, {h.dimX, h.dimY, h.dimZ * 3}); e->shView = view(e->sh);
    size_t cells = h.sh.count; auto half = (const uint16_t*)(d + h.sh.offset); e->shCpu.resize(cells * 12);
    for (size_t c = 0; c < cells; c++) for (size_t k = 0; k < 4; k++) for (size_t ch = 0; ch < 3; ch++) e->shCpu[c * 12 + k * 3 + ch] = meshopt_dequantizeHalf(half[(cells * ch + c) * 4 + k]);
    if (h._p2 && h._p2 + sizeof(LifeHeader) <= n) { e->life.assign(d + h._p2, d + n); LifeHeader l; memcpy(&l, d + h._p2, sizeof l); if (l.magic == kLifeMagic && l.shareFile[0]) e->share = texture(dir + l.shareFile, Data); }
    e->ready = true;
  });
  return e;
}
}  // namespace assets
}  // namespace kb

// The map as it is in use, for web/late.js: 1 when it can take a finer level. Then kb_late_offer with the finished texture.
extern "C" EMSCRIPTEN_KEEPALIVE int kb_late_base(const char* url) {
  using namespace kb::assets; auto i = texs.find(url); auto t = i == texs.end() ? nullptr : i->second.lock(); if (!t || !t->ready || t->next || t->sharp || t->refining || t->w < t->full || kb::gpu.lost) return 0;
  js_late_base(int(uintptr_t(t->tex.Get())), int(uintptr_t(kb::gpu.device.Get()))); return 1;
}
extern "C" EMSCRIPTEN_KEEPALIVE int kb_late_offer(const char* url, uint32_t w, uint32_t bytes) {
  using namespace kb::assets; auto i = texs.find(url); auto t = i == texs.end() ? nullptr : i->second.lock(); if (!t || !t->ready || t->next || t->w * 2 != w) return 0;
  t->next = wgpu::Texture::Acquire(js_late_take()); t->bytes += bytes; kb::assets::wire += bytes; return 1;
}
extern "C" EMSCRIPTEN_KEEPALIVE int kb_map_width(const char* url) { using namespace kb::assets; auto i = texs.find(url); auto t = i == texs.end() ? nullptr : i->second.lock(); return t && t->ready ? int(t->w) : 0; }      // of the map in use, for the tests
extern "C" EMSCRIPTEN_KEEPALIVE void kb_bytes(int id, const uint8_t* d, size_t n, size_t wire) {
  using namespace kb::assets; auto i = reqs.find(id); if (i == reqs.end()) return; auto f = std::move(i->second.bytes); reqs.erase(i); kb::assets::wire += wire; f(d, n);
}
extern "C" EMSCRIPTEN_KEEPALIVE void kb_texture(int id, WGPUTexture t, uint32_t w, uint32_t h, uint32_t layers, uint32_t mips, uint32_t bytes, uint32_t full) {
  using namespace kb::assets; auto i = reqs.find(id); if (i == reqs.end()) return; auto r = i->second; reqs.erase(i);
  if (!t) { r.tex->failed = !r.tex->ready; return; }   // a failed refinement keeps the small version
  r.tex->tex = wgpu::Texture::Acquire(t); r.tex->w = w; r.tex->h = h; r.tex->layers = layers; r.tex->mips = mips; r.tex->bytes = bytes; r.tex->full = full; r.tex->refining = r.tex->sharp = false; r.tex->version++; kb::assets::wire += bytes; r.tex->view = kb::view(r.tex->tex, r.dim); r.tex->ready = true;
}
