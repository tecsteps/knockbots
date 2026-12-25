// glTF (.glb) to .kbm: welded, quantised, LODed, cache-ordered, meshopt-encoded.
#include "cook.h"
#define CGLTF_IMPLEMENTATION
#include "cgltf.h"
#include "meshoptimizer.h"
#include "mikktspace.h"
#include "json.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <map>
#include <set>
#include <sstream>
using namespace kb::fmt;
namespace fs = std::filesystem;
namespace {
struct V { float p[3], n[3], t[4], uv[2], uv1[2]; uint8_t j[4], w[4], c[4]; };
struct Part { int material, module, lightmap; std::vector<V> v; std::vector<uint32_t> i; float lo[3], hi[3]; std::vector<uint32_t> lods[kLods]; };

void bounds(Part& p) {
  for (int k = 0; k < 3; k++) p.lo[k] = 1e30f, p.hi[k] = -1e30f;
  for (auto& v : p.v) for (int k = 0; k < 3; k++) p.lo[k] = std::min(p.lo[k], v.p[k]), p.hi[k] = std::max(p.hi[k], v.p[k]);
}
template <size_t N> void name(char (&d)[N], const std::string& s) { memset(d, 0, N); strncpy(d, s.c_str(), N - 1); if (s.size() >= N) printf("warning: name truncated: %s\n", s.c_str()); }
Json extras(const cgltf_extras& e) { try { return e.data ? Json::parse(e.data) : Json{}; } catch (...) { return {}; } }
uint64_t fnv(const void* d, size_t n, uint64_t h = 1469598103934665603ull) { auto p = (const uint8_t*)d; while (n--) h = (h ^ *p++) * 1099511628211ull; return h; }
int16_t sn(float v) { return int16_t(std::lround(std::max(-1.f, std::min(1.f, v)) * 32767)); }
uint16_t un(float v) { return uint16_t(std::lround(std::max(0.f, std::min(1.f, v)) * 65535)); }
void oct(const float* n, int16_t* o) {
  float s = std::fabs(n[0]) + std::fabs(n[1]) + std::fabs(n[2]); if (s < 1e-8f) { o[0] = o[1] = 0; return; }
  float x = n[0] / s, y = n[1] / s;
  if (n[2] < 0) { float a = (1 - std::fabs(y)) * (x < 0 ? -1 : 1), b = (1 - std::fabs(x)) * (y < 0 ? -1 : 1); x = a; y = b; }
  o[0] = sn(x); o[1] = sn(y);
}
void tangents(Part& p) {
  std::vector<V> f(p.i.size());
  for (size_t k = 0; k < f.size(); k++) f[k] = p.v[p.i[k]];
  SMikkTSpaceInterface I{};
  I.m_getNumFaces = [](const SMikkTSpaceContext* c) { return int(((std::vector<V>*)c->m_pUserData)->size() / 3); };
  I.m_getNumVerticesOfFace = [](const SMikkTSpaceContext*, int) { return 3; };
  #define AT (*(std::vector<V>*)c->m_pUserData)[f * 3 + v]
  I.m_getPosition = [](const SMikkTSpaceContext* c, float* o, int f, int v) { memcpy(o, AT.p, 12); };
  I.m_getNormal = [](const SMikkTSpaceContext* c, float* o, int f, int v) { memcpy(o, AT.n, 12); };
  I.m_getTexCoord = [](const SMikkTSpaceContext* c, float* o, int f, int v) { o[0] = AT.uv[0]; o[1] = 1 - AT.uv[1]; };
  I.m_setTSpaceBasic = [](const SMikkTSpaceContext* c, const float* t, float s, int f, int v) { memcpy(AT.t, t, 12); AT.t[3] = s; };
  #undef AT
  SMikkTSpaceContext c{&I, &f};
  genTangSpaceDefault(&c);
  std::vector<uint32_t> id(f.size()), remap(f.size());
  for (size_t k = 0; k < id.size(); k++) id[k] = uint32_t(k);
  // Weld in quantised space so float noise does not split vertices.
  for (auto& v : f) for (int k = 0; k < 3; k++) { v.t[k] = std::round(v.t[k] * 2048) / 2048; v.n[k] = std::round(v.n[k] * 8192) / 8192; }
  size_t n = meshopt_generateVertexRemap(remap.data(), nullptr, f.size(), f.data(), f.size(), sizeof(V));
  p.v.resize(n); p.i.resize(f.size());
  meshopt_remapVertexBuffer(p.v.data(), f.data(), f.size(), sizeof(V), remap.data());
  meshopt_remapIndexBuffer(p.i.data(), nullptr, f.size(), remap.data());
}
}  // namespace

ModelStats cookModel(const std::string& in, const std::string& out, const ModelOptions& opt) {
  cgltf_options o{}; cgltf_data* g = nullptr;
  if (cgltf_parse_file(&o, in.c_str(), &g) || cgltf_load_buffers(&o, g, in.c_str())) throw std::runtime_error("cannot read " + in);
  std::string stem = fs::path(out).stem().string(), dir = fs::path(out).parent_path().string(); if (dir.empty()) dir = ".";
  ModelHeader H{}; H.magic = kModelMagic; H.version = kVersion;

  // ---------------------------------------------------------------- skeleton
  cgltf_skin* skin = g->skins_count ? &g->skins[0] : nullptr;
  if (g->skins_count > 1) printf("warning: %zu skins, using the joints of the first\n", g->skins_count);
  std::vector<Joint> joints; std::map<const cgltf_node*, int> jointId; std::vector<int> skinToJoint;
  if (skin) {
    H.skinned = 1;
    std::vector<const cgltf_node*> order;
    std::set<const cgltf_node*> in_(skin->joints, skin->joints + skin->joints_count);
    std::function<void(const cgltf_node*)> add = [&](const cgltf_node* n) { if (jointId.count(n)) return; if (n->parent && in_.count(n->parent)) add(n->parent); jointId[n] = int(order.size()); order.push_back(n); };
    for (size_t k = 0; k < skin->joints_count; k++) add(skin->joints[k]);
    if (order.size() > kMaxJoints) throw std::runtime_error("more than 256 joints");
    joints.resize(order.size()); skinToJoint.resize(skin->joints_count);
    for (size_t k = 0; k < skin->joints_count; k++) {
      int id = jointId[skin->joints[k]]; skinToJoint[k] = id; auto* n = skin->joints[k]; Joint& J = joints[id];
      name(J.name, n->name ? n->name : ""); J.parent = n->parent && jointId.count(n->parent) ? jointId[n->parent] : -1;
      float m[16]; cgltf_accessor_read_float(skin->inverse_bind_matrices, k, m, 16);
      for (int r = 0; r < 3; r++) for (int c = 0; c < 4; c++) J.invBind[r * 4 + c] = m[c * 4 + r];
      float t[3] = {0, 0, 0}, q[4] = {0, 0, 0, 1}, s[3] = {1, 1, 1};
      if (n->has_translation) memcpy(t, n->translation, 12); if (n->has_rotation) memcpy(q, n->rotation, 16); if (n->has_scale) memcpy(s, n->scale, 12);
      memcpy(J.t, t, 12); memcpy(J.r, q, 16); memcpy(J.s, s, 12);
    }
  }

  // --------------------------------------------------------------- materials
  std::vector<Texture> textures; std::map<std::string, int> texId;
  auto addTexture = [&](const std::string& key, TexKind kind, auto make) {
    auto it = texId.find(key); if (it != texId.end()) return it->second;
    Texture t{}; name(t.file, stem + "_" + key + ".ktx2"); t.kind = kind;
    std::string path = dir + "/" + t.file;
    if (!fs::exists(path) || opt.force) { printf("  texture %s\n", t.file); fflush(stdout); make(path); }
    textures.push_back(t); return texId[key] = int(textures.size() - 1);
  };
  auto bytes = [&](const cgltf_image* im, std::vector<uint8_t>& b) {
    if (im->buffer_view) { auto p = (const uint8_t*)im->buffer_view->buffer->data + im->buffer_view->offset; b.assign(p, p + im->buffer_view->size); }
    else { std::string f = fs::path(in).parent_path().string() + "/" + im->uri; FILE* h = fopen(f.c_str(), "rb"); if (!h) throw std::runtime_error("missing image " + f); fseek(h, 0, SEEK_END); b.resize(ftell(h)); rewind(h); fread(b.data(), 1, b.size(), h); fclose(h); }
  };
  auto hex = [](uint64_t h) { char s[20]; snprintf(s, 20, "%012llx", (unsigned long long)(h & 0xffffffffffffull)); return std::string(s); };
  std::vector<Material> mats(g->materials_count);
  for (size_t k = 0; k < g->materials_count; k++) {
    auto& m = g->materials[k]; Material& M = mats[k]; M = {}; name(M.name, m.name ? m.name : "");
    auto& r = m.pbr_metallic_roughness; Json e = extras(m.extras);
    memcpy(M.baseColor, r.base_color_factor, 16); M.roughness = r.roughness_factor; M.metallic = r.metallic_factor;
    float es = m.has_emissive_strength ? m.emissive_strength.emissive_strength : 1; for (int c = 0; c < 3; c++) M.emissive[c] = m.emissive_factor[c] * es;
    M.normalScale = m.normal_texture.texture ? m.normal_texture.scale : 0; M.occlusion = m.occlusion_texture.texture ? m.occlusion_texture.scale : 1;
    M.alphaCutoff = m.alpha_mode == cgltf_alpha_mode_mask ? m.alpha_cutoff : 0;
    if (m.has_clearcoat && m.clearcoat.clearcoat_factor > 0) { M.coat = m.clearcoat.clearcoat_factor; M.coatRough = m.clearcoat.clearcoat_roughness_factor; M.flags |= Coat; }
    if (m.has_anisotropy && m.anisotropy.anisotropy_strength > 0) { M.aniso = m.anisotropy.anisotropy_strength; M.anisoAngle = m.anisotropy.anisotropy_rotation; M.flags |= Aniso; }
    if (m.alpha_mode == cgltf_alpha_mode_mask) M.flags |= AlphaMask; if (m.alpha_mode == cgltf_alpha_mode_blend) M.flags |= Blend | NoShadow;
    if (m.double_sided) M.flags |= DoubleSided; if (m.unlit) M.flags |= Unlit;
    auto flag = [&](const char* n, uint32_t f) { if (e[n].n() > 0) M.flags |= f; };
    flag("kb_planar", Planar); flag("kb_unlit", Unlit); flag("kb_no_shadow", NoShadow); flag("kb_shaft", Shaft | Blend | NoShadow | Unlit); flag("kb_windows", Windows); flag("kb_drift", Drift); flag("kb_leaf", Leaf); flag("kb_lake", Lake | Blend | NoShadow); flag("kb_no_mirror", NoMirror); flag("kb_sky", Sky | NoMirror | NoShadow); flag("kb_led", Led);
    M.detailLayer = uint32_t(e["kb_detail_layer"].n(0)); M.detailScale = float(e["kb_detail_scale"].n(0)); M.detailStrength = float(e["kb_detail_strength"].n(0)); M.wetness = float(e["kb_wetness"].n(0)); M.windows = float(e["kb_windows"].n(e["kb_led"].n(e["kb_leaf"].n(0))));
    if (e.has("kb_coat")) { M.coat = float(e["kb_coat"].n()); M.coatRough = float(e["kb_coat_rough"].n(.1)); M.flags |= Coat; }
    if (e.has("kb_aniso")) { M.aniso = float(e["kb_aniso"].n()); M.flags |= Aniso; }
    std::string kind = e["kb_kind"].s(""), mn = M.name;
    if (kind == "glow") {   // the kit drives emission by nodes, so the exporter writes white; its base colour is 20 % of the light's
      M.light = mn.ends_with("_hot") ? Heat : Power;
      if (M.emissive[0] == M.emissive[1] && M.emissive[1] == M.emissive[2] && !m.emissive_texture.texture) for (int c = 0; c < 3; c++) { M.emissive[c] *= std::min(1.f, M.baseColor[c] * 5); M.baseColor[c] = .02f; }
      M.flags |= NoShadow;
    }
    if (kind == "glass") { M.flags |= Blend | NoShadow; M.flags &= ~uint32_t(DoubleSided); M.baseColor[0] = M.baseColor[1] = M.baseColor[2] = .02f; M.baseColor[3] = .06f; M.metallic = 0; M.roughness = std::min(M.roughness, .05f); }
    for (int& t : M.tex) t = -1;
    std::vector<uint8_t> a, b, c;
    int size = int(e["kb_tex"].n(opt.tex.maxSize)); TexOptions to = opt.tex; to.maxSize = std::min(size, opt.tex.maxSize);
    uint64_t salt = fnv(&to.maxSize, 4) ^ fnv(to.mode.data(), to.mode.size()) ^ fnv(&to.rdo, 4) ^ uint64_t(to.fast) ^ uint64_t(to.quality) << 8 ^ 0x510000;
    auto decode = [&](std::vector<uint8_t>& d) { basisu::image i; if (!cook::loadMemory(d.data(), d.size(), i)) throw std::runtime_error("cannot decode an image of material " + std::string(M.name)); return i; };
    {  // damage map written by art/kit/bake.py: extras kb_wear, or <material>_wm.png next to the GLB or in maps/
      std::string root = fs::path(in).parent_path().string(); if (root.empty()) root = ".";
      for (std::string f : {e.has("kb_wear") ? root + "/" + e["kb_wear"].s() : std::string(), root + "/" + M.name + "_wm.png", root + "/maps/" + M.name + "_wm.png", root + "/textures/" + M.name + "_wm.png"})
        if (!f.empty() && fs::is_regular_file(f)) {
          std::ifstream h(f, std::ios::binary); a.assign(std::istreambuf_iterator<char>(h), {});
          M.tex[Wear] = addTexture("w_" + hex(fnv(a.data(), a.size(), salt)), Data, [&](const std::string& p) { cook::writeLdr(p, cook::mipsColor(decode(a), false, to.maxSize / 2), Data, to); });
          break;
        }
    }
    if (r.base_color_texture.texture) { bytes(r.base_color_texture.texture->image, a); float cut = M.alphaCutoff;
      M.tex[Base] = addTexture("c_" + hex(fnv(a.data(), a.size(), salt)), Color, [&](const std::string& p) { cook::writeLdr(p, cook::mipsColor(decode(a), true, to.maxSize, cut), Color, to); }); }
    if (m.emissive_texture.texture) { bytes(m.emissive_texture.texture->image, a);
      M.tex[Emissive] = addTexture("e_" + hex(fnv(a.data(), a.size(), salt)), Color, [&](const std::string& p) { cook::writeLdr(p, cook::mipsColor(decode(a), true, to.maxSize), Color, to); }); }
    auto *nt = m.normal_texture.texture, *mt = r.metallic_roughness_texture.texture, *ot = m.occlusion_texture.texture;
    if (nt || mt || ot) {
      a.clear(); b.clear(); c.clear(); if (nt) bytes(nt->image, a); if (mt) bytes(mt->image, b); if (ot && (!mt || ot->image != mt->image)) bytes(ot->image, c);
      uint64_t h = fnv(c.data(), c.size(), fnv(b.data(), b.size(), fnv(a.data(), a.size(), salt)));
      std::vector<basisu::image> mn, mo; bool made = false;
      auto build = [&] { if (made) return; made = true; basisu::image N, O; if (nt) N = decode(a); if (mt) O = decode(b);
        if (ot && ot->image != (mt ? mt->image : nullptr)) { basisu::image A = decode(c); if (!mt) { O = A; for (uint32_t y = 0; y < O.get_height(); y++) for (uint32_t x = 0; x < O.get_width(); x++) O(x, y).set(A(x, y).r, 255, 255, 255); }
          else for (uint32_t y = 0; y < O.get_height(); y++) for (uint32_t x = 0; x < O.get_width(); x++) O(x, y).r = A(x * A.get_width() / O.get_width(), y * A.get_height() / O.get_height()).r; }
        else if (!ot) for (uint32_t y = 0; y < O.get_height(); y++) for (uint32_t x = 0; x < O.get_width(); x++) O(x, y).r = 255;
        cook::mipsNormalOrm(nt ? &N : nullptr, mt || ot ? &O : nullptr, M.normalScale, M.roughness, to.maxSize, mn, mo); };
      if (nt) M.tex[Normal] = addTexture("n_" + hex(h), NormalMap, [&](const std::string& p) { build(); cook::writeLdr(p, mn, NormalMap, to); });
      if (mt || ot) M.tex[Orm] = addTexture("o_" + hex(h), Data, [&](const std::string& p) { build(); cook::writeLdr(p, mo, Data, to); });
    }
  }
  if (mats.empty()) { Material M{}; name(M.name, "default"); for (float& c : M.baseColor) c = 1; M.roughness = .5f; M.normalScale = 0; M.occlusion = 1; for (int& t : M.tex) t = -1; mats.push_back(M); }

  // ---------------------------------------------------------------- geometry
  std::vector<Module> modules; std::map<std::string, int> modId;
  auto module = [&](const std::string& s) { auto it = modId.find(s); if (it != modId.end()) return it->second; if (modules.size() >= kMaxModules) throw std::runtime_error("more than 64 modules"); Module m; name(m.name, s); modules.push_back(m); return modId[s] = int(modules.size() - 1); };
  std::vector<Part> parts; std::map<std::array<int, 3>, int> merge;
  for (size_t ni = 0; ni < g->nodes_count; ni++) {
    auto& n = g->nodes[ni]; if (!n.mesh) continue;
    Json e = extras(n.extras), em = extras(n.mesh->extras);
    std::string mod = e.has("kb_module") ? e["kb_module"].s() : em["kb_module"].s(skin ? "core" : "static");
    if (e["kb_skip"].n() > 0) continue;
    int lm = int(e["kb_lightmap"].n(-1));
    bool live = e["kb_life"].n() > 0;                        // vertex colour holds the four bytes of ambient life
    float W[16]; cgltf_node_transform_world(&n, W);
    int rigid = -1; if (skin && !n.skin) { auto* p = n.parent; while (p && !jointId.count(p)) p = p->parent; if (p) rigid = jointId[p]; }
    float det = W[0] * (W[5] * W[10] - W[9] * W[6]) - W[4] * (W[1] * W[10] - W[9] * W[2]) + W[8] * (W[1] * W[6] - W[5] * W[2]);
    bool xf = !n.skin;
    for (size_t pi = 0; pi < n.mesh->primitives_count; pi++) {
      auto& pr = n.mesh->primitives[pi]; if (pr.type != cgltf_primitive_type_triangles) continue;
      const cgltf_accessor *P = nullptr, *N = nullptr, *U = nullptr, *U1 = nullptr, *J = nullptr, *Wt = nullptr, *C = nullptr;
      for (size_t a = 0; a < pr.attributes_count; a++) { auto& A = pr.attributes[a]; auto* d = A.data;
        if (A.type == cgltf_attribute_type_position) P = d; else if (A.type == cgltf_attribute_type_normal) N = d; else if (A.type == cgltf_attribute_type_texcoord) (A.index == 0 ? U : U1) = A.index < 2 ? d : U1;
        else if (A.type == cgltf_attribute_type_joints && A.index == 0) J = d; else if (A.type == cgltf_attribute_type_weights && A.index == 0) Wt = d; else if (A.type == cgltf_attribute_type_color && A.index == 0) C = d; }
      if (!P || !N) throw std::runtime_error("primitive without position or normal: " + std::string(n.name ? n.name : "?"));
      int mat = pr.material ? int(pr.material - g->materials) : 0;
      int lmHere = U1 ? lm : -1;
      Part q; q.material = mat; q.module = module(mod); q.lightmap = lmHere; q.v.resize(P->count);
      for (size_t k = 0; k < P->count; k++) {
        V& v = q.v[k]; memset(&v, 0, sizeof v); float p[3], nn[3]; cgltf_accessor_read_float(P, k, p, 3); cgltf_accessor_read_float(N, k, nn, 3);
        if (xf) { for (int r = 0; r < 3; r++) v.p[r] = W[r] * p[0] + W[4 + r] * p[1] + W[8 + r] * p[2] + W[12 + r];
          // cofactor matrix handles non-uniform scale
          for (int r = 0; r < 3; r++) { int a = (r + 1) % 3, b = (r + 2) % 3; for (int c = 0; c < 3; c++) { int c1 = (c + 1) % 3, c2 = (c + 2) % 3; v.n[r] += nn[c] * (W[c1 * 4 + a] * W[c2 * 4 + b] - W[c1 * 4 + b] * W[c2 * 4 + a]) * (det < 0 ? -1 : 1); } } }
        else { memcpy(v.p, p, 12); memcpy(v.n, nn, 12); }
        float l = std::sqrt(v.n[0] * v.n[0] + v.n[1] * v.n[1] + v.n[2] * v.n[2]); if (l > 0) for (float& c : v.n) c /= l;
        if (U) cgltf_accessor_read_float(U, k, v.uv, 2); if (U1) cgltf_accessor_read_float(U1, k, v.uv1, 2);
        float col[4] = {.5f, 1, 1, 1}; if (!skin) col[0] = col[1] = col[2] = col[3] = 0; if (C && (skin || live)) cgltf_accessor_read_float(C, k, col, 4); for (int c = 0; c < 4; c++) v.c[c] = uint8_t(std::lround(std::max(0.f, std::min(1.f, col[c])) * 255));
        if (skin) { if (J && n.skin) { cgltf_uint j[4] = {}; float w[4] = {}; cgltf_accessor_read_uint(J, k, j, 4); cgltf_accessor_read_float(Wt, k, w, 4); int sum = 0, best = 0;
            for (int c = 0; c < 4; c++) { v.j[c] = w[c] > 0 ? uint8_t(skinToJoint[j[c]]) : 0; v.w[c] = uint8_t(std::lround(w[c] * 255)); sum += v.w[c]; if (w[c] > w[best]) best = c; } v.w[best] = uint8_t(v.w[best] + 255 - sum); }
          else { v.j[0] = uint8_t(std::max(0, rigid)); v.w[0] = 255; } }
      }
      size_t ic = pr.indices ? pr.indices->count : P->count; q.i.resize(ic);
      for (size_t k = 0; k < ic; k++) q.i[k] = uint32_t(pr.indices ? cgltf_accessor_read_index(pr.indices, k) : k);
      if (xf && det < 0) for (size_t k = 0; k + 2 < ic; k += 3) std::swap(q.i[k + 1], q.i[k + 2]);
      if (lmHere >= 0) mats[mat].flags |= Lightmapped;
      bounds(q);
      std::array<int, 3> key{mat, q.module, lmHere}; auto it = merge.find(key);
      bool ok = it != merge.end();
      if (ok && !skin) { Part& t = parts[it->second]; float d = 0; for (int k = 0; k < 3; k++) { float e2 = std::max(t.hi[k], q.hi[k]) - std::min(t.lo[k], q.lo[k]); d += e2 * e2; } ok = d < 14 * 14 && t.v.size() + q.v.size() < 80000; }
      if (ok) { Part& t = parts[it->second]; uint32_t base = uint32_t(t.v.size()); t.v.insert(t.v.end(), q.v.begin(), q.v.end()); for (auto i : q.i) t.i.push_back(i + base); bounds(t); }
      else { merge[key] = int(parts.size()); parts.push_back(std::move(q)); }
    }
  }
  cgltf_free(g);
  std::stable_sort(parts.begin(), parts.end(), [](auto& a, auto& b) { return std::pair(a.material, a.module) < std::pair(b.material, b.module); });

  // Skinned parts share one quantisation box so seams between modules match.
  float lo[3] = {1e30f, 1e30f, 1e30f}, hi[3] = {-1e30f, -1e30f, -1e30f};
  for (auto& p : parts) for (int k = 0; k < 3; k++) lo[k] = std::min(lo[k], p.lo[k]), hi[k] = std::max(hi[k], p.hi[k]);
  cook::parallel(int(parts.size()), [&](int pi) {
    Part& p = parts[pi]; tangents(p);
    std::vector<uint32_t> t(p.i.size()); p.lods[0].resize(p.i.size());
    meshopt_optimizeVertexCache(t.data(), p.i.data(), p.i.size(), p.v.size());
    meshopt_optimizeOverdraw(p.lods[0].data(), t.data(), t.size(), p.v[0].p, p.v.size(), sizeof(V), 1.05f);
    const float ratio[kLods] = {1, .4f, .16f}, err[kLods] = {0, .008f, .025f};
    float scale = 0; for (int k = 0; k < 3; k++) scale = std::max(scale, p.hi[k] - p.lo[k]);
    for (int l = 1; l < kLods; l++) {
      // The error is absolute: fighters 2.5 mm for shadows, 8 mm on phones; arenas 8 and 25 mm.
      float e = (skin ? (l == 1 ? .0025f : .008f) : err[l]) / std::max(scale, .01f);
      std::vector<uint32_t>& d = p.lods[l]; d.resize(p.lods[0].size());
      size_t target = size_t(p.lods[0].size() * ratio[l] / 3) * 3;
      // Scenery keeps its UV seams: its atlases and lightmaps break when charts merge.
      const unsigned how = meshopt_SimplifyPrune | (skin ? meshopt_SimplifyPermissive : 0u);
      const bool shape = skin && l == 1;
      size_t n = shape ? meshopt_simplify(d.data(), p.lods[0].data(), p.lods[0].size(), p.v[0].p, p.v.size(), sizeof(V), target, e, how, nullptr) : 0;
      if (!shape) { float w[3] = {.3f, .3f, .3f}; n = meshopt_simplifyWithAttributes(d.data(), p.lods[0].data(), p.lods[0].size(), p.v[0].p, p.v.size(), sizeof(V), p.v[0].n, sizeof(V), w, 3, nullptr, target, e, how, nullptr); }
      d.resize(n); meshopt_optimizeVertexCache(d.data(), d.data(), n, p.v.size());
    }
    std::vector<uint32_t> remap(p.v.size());
    size_t n = meshopt_optimizeVertexFetchRemap(remap.data(), p.lods[0].data(), p.lods[0].size(), p.v.size());
    std::vector<V> v(n); meshopt_remapVertexBuffer(v.data(), p.v.data(), p.v.size(), sizeof(V), remap.data()); p.v.swap(v);
    for (auto& d : p.lods) meshopt_remapIndexBuffer(d.data(), d.data(), d.size(), remap.data());
  });

  std::vector<VertexA> va; std::vector<VertexB> vb; std::vector<uint32_t> idx; std::vector<Prim> prims; ModelStats st;
  std::map<int, std::array<float, 4>> uvBox;   // skinned: one UV box per material, so modules can merge into one draw
  auto uvRange = [](const Part& p, std::array<float, 4>& b) { for (auto& v : p.v) for (int k = 0; k < 2; k++) b[size_t(k)] = std::min(b[size_t(k)], v.uv[k]), b[size_t(2 + k)] = std::max(b[size_t(2 + k)], v.uv[k]); };
  const std::array<float, 4> none{1e30f, 1e30f, -1e30f, -1e30f};
  if (skin) for (auto& p : parts) { auto it = uvBox.try_emplace(p.material, none).first; uvRange(p, it->second); }
  for (auto& p : parts) {
    Prim q{}; q.material = uint32_t(p.material); q.module = uint32_t(p.module); q.lightmap = p.lightmap; q.baseVertex = uint32_t(va.size()); q.vertexCount = uint32_t(p.v.size());
    std::array<float, 4> r = none; if (skin) r = uvBox[p.material]; else uvRange(p, r);
    for (size_t k = 0; k < 2; k++) { q.uvMin[k] = r[k]; q.uvScale[k] = std::max(1e-6f, r[2 + k] - r[k]); }
    for (int k = 0; k < 3; k++) { q.qmin[k] = skin ? lo[k] : p.lo[k]; q.qscale[k] = std::max(1e-6f, (skin ? hi[k] - lo[k] : p.hi[k] - p.lo[k])); q.bmin[k] = p.lo[k]; q.bmax[k] = p.hi[k]; }
    for (auto& v : p.v) { VertexA a{}; VertexB b{};
      for (int k = 0; k < 3; k++) a.p[k] = un((v.p[k] - q.qmin[k]) / q.qscale[k]); a.tsign = v.t[3] < 0 ? 0 : 65535;
      memcpy(a.j, v.j, 4); memcpy(a.w, v.w, 4); if (!skin) { a.w[0] = 255; memcpy(a.j, v.c, 4); }   // scenery: node, channel, sway, kind of sway (src/life/format.h)
      oct(v.n, b.n); oct(v.t, b.t);
      for (int k = 0; k < 2; k++) { b.uv[k] = un((v.uv[k] - q.uvMin[k]) / q.uvScale[k]); b.uv1[k] = un(v.uv1[k]); }
      if (skin) memcpy(b.uv1, v.c, 4); va.push_back(a); vb.push_back(b); }
    prims.push_back(q);
  }
  // Indices are absolute and grouped by LOD: neighbouring visible modules become one draw call.
  for (int l = 0; l < kLods; l++) for (size_t k = 0; k < parts.size(); k++) { auto& d = parts[k].lods[l]; prims[k].lod[l] = {uint32_t(idx.size()), uint32_t(d.size())}; for (uint32_t i : d) idx.push_back(i + prims[k].baseVertex); st.tris[l] += d.size() / 3; }
  H.vertexCount = uint32_t(va.size()); H.indexCount = uint32_t(idx.size()); memcpy(H.bmin, lo, 12); memcpy(H.bmax, hi, 12);
  std::vector<uint8_t> f(sizeof H);
  auto put = [&](Section& s, const void* d, size_t bytes, size_t count, size_t raw) { while (f.size() % 16) f.push_back(0); s = {uint32_t(f.size()), uint32_t(bytes), uint32_t(count), uint32_t(raw)}; f.insert(f.end(), (const uint8_t*)d, (const uint8_t*)d + bytes); };
  auto plain = [&](Section& s, auto& v) { put(s, v.data(), v.size() * sizeof(v[0]), v.size(), v.size() * sizeof(v[0])); };
  plain(H.textures, textures); plain(H.materials, mats); plain(H.modules, modules); plain(H.prims, prims); plain(H.joints, joints);
  auto enc = [&](Section& s, auto& v) { std::vector<uint8_t> b(meshopt_encodeVertexBufferBound(v.size(), 16)); b.resize(meshopt_encodeVertexBufferLevel(b.data(), b.size(), v.data(), v.size(), 16, 3, 1)); put(s, b.data(), b.size(), v.size(), v.size() * 16); };
  enc(H.vertexA, va); enc(H.vertexB, vb);
  std::vector<uint8_t> b(meshopt_encodeIndexBufferBound(idx.size(), va.size())); meshopt_encodeIndexVersion(1); b.resize(meshopt_encodeIndexBuffer(b.data(), b.size(), idx.data(), idx.size())); put(H.indices, b.data(), b.size(), idx.size(), idx.size() * 4);
  memcpy(f.data(), &H, sizeof H);
  FILE* h = fopen(out.c_str(), "wb"); if (!h) throw std::runtime_error("cannot write " + out); fwrite(f.data(), 1, f.size(), h); fclose(h);
  st.vertices = va.size(); st.prims = prims.size(); st.materials = mats.size(); st.textures = textures.size(); st.joints = joints.size(); st.modules = modules.size(); st.bytes = f.size();
  return st;
}
