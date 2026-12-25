// clipcook OUT.kba CLIPS.glb [SIDECAR.json] [--robots BITMASK]
// Native tool, built by cook_clips.py. See format.h.
#define CGLTF_IMPLEMENTATION
#include "cgltf.h"
#include "json.h"
#include "meshoptimizer.h"
#include "anim/format.h"
#include "core/math.h"
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <sstream>
using namespace kb;
namespace {
[[noreturn]] void die(const std::string& m) { fprintf(stderr, "clipcook: %s\n", m.c_str()); exit(1); }
template <size_t N> void put(char (&d)[N], const std::string& s) { if (s.size() >= N) die("name too long: " + s); memset(d, 0, N); memcpy(d, s.data(), s.size()); }
template <class T> void raw(std::string& o, const T* p, size_t n) { o.append(reinterpret_cast<const char*>(p), n * sizeof(T)); }
}
int main(int argc, char** argv) {
  std::string out, in, side; uint32_t robots = 0;
  for (int i = 1; i < argc; i++) { std::string a = argv[i]; if (a == "--robots") robots = uint32_t(atoi(argv[++i])); else (out.empty() ? out : in.empty() ? in : side) = a; }
  if (in.empty()) die("usage: clipcook OUT.kba CLIPS.glb [SIDECAR.json] [--robots BITMASK]");
  cgltf_options opt{}; cgltf_data* g = nullptr;
  if (cgltf_parse_file(&opt, in.c_str(), &g) != cgltf_result_success || cgltf_load_buffers(&opt, g, in.c_str()) != cgltf_result_success) die("cannot read " + in);
  Json meta; if (!side.empty()) { std::ifstream f(side); std::stringstream s; s << f.rdbuf(); meta = Json::parse(s.str()); }
  // Skeleton: everything from "root" down, parents first. The armature object above it is folded into the root.
  std::vector<const cgltf_node*> nodes; std::vector<int> par;
  auto walk = [&](auto& self, const cgltf_node* n, int p) -> void { int me = int(nodes.size()); nodes.push_back(n); par.push_back(p); for (size_t i = 0; i < n->children_count; i++) self(self, n->children[i], me); };
  for (size_t i = 0; i < g->nodes_count; i++) if (g->nodes[i].name && !strcmp(g->nodes[i].name, "root")) walk(walk, &g->nodes[i], -1);
  if (nodes.empty()) die("no node called root");
  auto id = [&](const cgltf_node* n) { auto i = std::find(nodes.begin(), nodes.end(), n); return i == nodes.end() ? -1 : int(i - nodes.begin()); };
  std::vector<quat> rest(nodes.size()); std::vector<vec3> restT(nodes.size()); mat4 rootWorld; int hips = -1;
  cgltf_node_transform_world(nodes[0], glm::value_ptr(rootWorld));
  std::string joints;
  for (size_t i = 0; i < nodes.size(); i++) {
    auto* n = nodes[i]; quat q = n->has_rotation ? quat(n->rotation[3], n->rotation[0], n->rotation[1], n->rotation[2]) : quat(1, 0, 0, 0); vec3 t = n->has_translation ? glm::make_vec3(n->translation) : vec3(0);
    rest[i] = glm::normalize(q); restT[i] = t; if (!i) { q = glm::normalize(glm::quat_cast(mat3(rootWorld))); t = vec3(rootWorld[3]); }
    kba::Joint j{}; put(j.name, n->name); j.parent = par[i]; memcpy(j.t, &t, 12); j.r[0] = q.x; j.r[1] = q.y; j.r[2] = q.z; j.r[3] = q.w; raw(joints, &j, 1); if (!strcmp(n->name, "hips")) hips = int(i);
  }
  if (hips < 0) die("no hips");
  // Tracks: joints that any clip rotates.
  std::vector<char> used(nodes.size(), 0);
  for (size_t a = 0; a < g->animations_count; a++) for (size_t c = 0; c < g->animations[a].channels_count; c++) { auto& ch = g->animations[a].channels[c]; int j = id(ch.target_node); if (j >= 0 && ch.target_path == cgltf_animation_path_type_rotation) used[size_t(j)] = 1; }
  auto driven = [](const std::string& n) { return n == "root" || n.starts_with("act_") || n.starts_with("kneecap") || n.starts_with("mch_") || n.find("_twist_") != std::string::npos; };
  std::vector<uint16_t> tracks; for (size_t i = 0; i < nodes.size(); i++) if (used[i] && !driven(nodes[i]->name)) tracks.push_back(uint16_t(i));
  std::vector<kba::Clip> clips; std::vector<kba::Span> spans; std::vector<kba::Event> events; std::vector<float> rot; std::vector<int16_t> hip; uint32_t keys = 0; float worst = 0;
  std::vector<const cgltf_animation*> order; for (size_t a = 0; a < g->animations_count; a++) order.push_back(&g->animations[a]);
  std::sort(order.begin(), order.end(), [](auto* a, auto* b) { return std::string(a->name) < b->name; });
  for (auto* an : order) {
    kba::Clip c{}; put(c.name, an->name); size_t n = 0; for (size_t s = 0; s < an->samplers_count; s++) n = std::max(n, size_t(std::lround(an->samplers[s].input->max[0] * 60)) + 1);
    if (n < 2 || n > 2000) die(std::string("clip length of ") + an->name);
    c.last = uint16_t(n - 1); c.startup = c.active = c.duration = c.flip = -1; c.firstKey = keys; c.firstSpan = uint32_t(spans.size()); c.firstEvent = uint32_t(events.size()); keys += uint32_t(n);
    auto sample = [&](const cgltf_animation_sampler* s, float f, float* o, int k) {   // any key times, linear
      size_t m = s->input->count, i = 0; float t = f / 60, a, b; while (i + 1 < m && (cgltf_accessor_read_float(s->input, i + 1, &b, 1), b <= t + 1e-6f)) i++;
      cgltf_accessor_read_float(s->input, i, &a, 1); float v0[4] = {}, v1[4] = {}; cgltf_accessor_read_float(s->output, i, v0, size_t(k)); size_t j = std::min(i + 1, m - 1); cgltf_accessor_read_float(s->output, j, v1, size_t(k)); cgltf_accessor_read_float(s->input, j, &b, 1);
      float u = b > a ? std::clamp((t - a) / (b - a), 0.f, 1.f) : 0; float d = 0; for (int x = 0; x < k; x++) d += v0[x] * v1[x]; for (int x = 0; x < k; x++) o[x] = v0[x] * (1 - u) + v1[x] * (k == 4 && d < 0 ? -u : u);
    };
    std::vector<const cgltf_animation_sampler*> by(nodes.size(), nullptr); const cgltf_animation_sampler* ht = nullptr;
    for (size_t k = 0; k < an->channels_count; k++) { auto& ch = an->channels[k]; int j = id(ch.target_node); if (j < 0) continue; if (ch.target_path == cgltf_animation_path_type_rotation) by[size_t(j)] = ch.sampler; if (ch.target_path == cgltf_animation_path_type_translation && j == hips) ht = ch.sampler; }
    for (uint16_t t : tracks) { quat last(1, 0, 0, 0); for (size_t f = 0; f < n; f++) { quat b(1, 0, 0, 0); if (by[t]) { float v[4]; sample(by[t], float(f), v, 4); b = glm::normalize(glm::conjugate(rest[t]) * glm::normalize(quat(v[3], v[0], v[1], v[2]))); } if (glm::dot(b, last) < 0) b = -b; last = b; rot.insert(rot.end(), {b.x, b.y, b.z, b.w}); } }
    vec3 rest0 = vec3(rootWorld * vec4(restT[size_t(hips)], 1));
    for (size_t f = 0; f < n; f++) { vec3 d(0); if (ht) { float v[4]; sample(ht, float(f), v, 3); d = vec3(rootWorld * vec4(v[0], v[1], v[2], 1)) - rest0; } for (int k = 0; k < 3; k++) { float q = d[k] / kba::kHipUnit; if (std::fabs(q) > 32000) die("hips leave the range"); hip.push_back(int16_t(std::lround(q))); worst = std::max(worst, std::fabs(q)); } hip.push_back(0); }
    // Timing comes from the sidecar; without one, from the exporter's extras.
    const Json& m = meta["clips"][an->name]; Json ex; if (an->extras.data) try { ex = Json::parse(an->extras.data); } catch (...) {}
    auto num = [&](const char* a, const char* b) { return int16_t(m.has(a) ? m[a].n(-1) : ex[b].n(-1)); };
    c.startup = num("startup", "kb_startup"); c.active = num("active", "kb_active"); c.duration = num("duration", "kb_duration"); c.flip = int16_t(m["face_flip"].n(-1)); c.dist = float(m["authored_distance"].n(0));
    if (m["loop"].n() > 0 || ex["kb_loop"].n() > 0) c.flags |= kba::Loop; if (m["additive"].type == Json::Str) c.flags |= kba::Additive; if (m["hold_last"].n() > 0) c.flags |= kba::Hold;
    if (m["planted"].type == Json::Obj) { c.flags |= kba::Grounded; for (int s = 0; s < 2; s++) for (auto& r : m["planted"][s ? "R" : "L"].arr) spans.push_back({uint8_t(s), 0, uint16_t(r[0].n()), uint16_t(r[1].n()), 0}); }
    for (auto& r : m["skid"].arr) spans.push_back({uint8_t(r["foot"].s() == "R"), 1, uint16_t(r["frames"][0].n()), uint16_t(r["frames"][1].n()), 0});
    for (auto& r : m["events"].arr) { kba::Event e{}; put(e.name, r["name"].s()); e.frame = float(r["frame"].n()); e.strength = float(r["strength"].n(1)); events.push_back(e); }
    if (auto& r = m["contacts"]; r.size()) {
      static const char* names[] = {"", "fistL", "fistR", "soleL", "soleR", "instepL", "instepR", "brow"}; std::string e = r[0]["effector"].s(); for (int k = 1; k < 8; k++) if (e == names[k]) c.effector = uint8_t(k);
      if (!c.effector) printf("warning: %s: unknown effector %s\n", an->name, e.c_str());
      r[0]["point"].vec(c.point, 3); c.holdTo = uint16_t(r[0]["hold_to"].n(r[0]["frame"].n())); if (r.size() > 1 && c.effector == kba::FistL) { c.effector = kba::BothFists; c.point[2] = 0; }
    }
    if (auto& r = m["root"]["x"]; r.size() > 1 && (c.flags & kba::Loop)) c.speed = float((r[int(r.size()) - 1].n() - r[0].n()) / double(r.size() - 1));
    c.spans = uint32_t(spans.size()) - c.firstSpan; c.events = uint32_t(events.size()) - c.firstEvent; clips.push_back(c);
  }
  // Streams
  size_t rn = rot.size() / 4; std::vector<int16_t> rq(rn * 4); meshopt_encodeFilterQuat(rq.data(), rn, 8, 14, rot.data());
  auto enc = [](const void* p, size_t n) { std::vector<unsigned char> b(meshopt_encodeVertexBufferBound(n, 8)); b.resize(meshopt_encodeVertexBuffer(b.data(), b.size(), p, n, 8)); return b; };
  meshopt_encodeVertexVersion(1); auto rb = enc(rq.data(), rn), hb = enc(hip.data(), hip.size() / 4);
  { std::vector<int16_t> t(rn * 4); if (meshopt_decodeVertexBuffer(t.data(), rn, 8, rb.data(), rb.size())) die("codec"); meshopt_decodeFilterQuat(t.data(), rn, 8); double e = 0; for (size_t i = 0; i < rn; i++) { quat a = glm::normalize(quat(t[i * 4 + 3], t[i * 4], t[i * 4 + 1], t[i * 4 + 2])), b(rot[i * 4 + 3], rot[i * 4], rot[i * 4 + 1], rot[i * 4 + 2]); e = std::max(e, 2 * std::acos(std::min(1.0, double(std::fabs(glm::dot(a, b)))))); } printf("largest rotation error %.3f deg\n", e * 57.2958); }
  kba::Header h{kba::kMagic, kba::kVersion, uint32_t(nodes.size()), uint32_t(tracks.size()), uint32_t(clips.size()), uint32_t(spans.size()), uint32_t(events.size()), keys, robots, uint32_t(rb.size()), uint32_t(hb.size()), 0};
  if (tracks.size() & 1) tracks.push_back(0xffff);
  std::string o; raw(o, &h, 1); o += joints; raw(o, tracks.data(), tracks.size()); raw(o, clips.data(), clips.size()); raw(o, spans.data(), spans.size()); raw(o, events.data(), events.size()); raw(o, rb.data(), rb.size()); raw(o, hb.data(), hb.size());
  std::ofstream(out, std::ios::binary) << o;
  printf("%s: %zu clips, %u keys, %u tracks, %zu KB (rotations %zu KB)\n", out.c_str(), clips.size(), keys, h.tracks, o.size() / 1024, rb.size() / 1024);
}
