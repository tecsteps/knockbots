#include "life/litter.h"
#include "gen/shaders.h"
#include <glm/gtc/quaternion.hpp>
#include <algorithm>
#include <cmath>
namespace kb {
float Litter::rnd() { rng_ ^= rng_ << 13; rng_ ^= rng_ >> 17; rng_ ^= rng_ << 5; return float(rng_ >> 8) * (1.f / 16777216.f); }
void Litter::load(const fmt::LifeLitter* d, uint32_t seed) { on_ = d; if (d) d_ = *d; seed_ = seed * 2654435761u + 977; leaf_.clear(); if (on_) leaf_.resize(std::min(d_.count, 2000u)); restart(); }
void Litter::restart() { rng_ = seed_ ? seed_ : 1; last_.clear(); for (auto& l : leaf_) { spawn(l, rnd() < d_.lying); l.age = rnd(0, l.life * .8f); if (!l.rest) l.p.y *= rnd(.1f, 1); } }
void Litter::spawn(Leaf& l, bool lying) {
  l = {}; l.size = d_.size * rnd(.7f, 1.25f); l.life = rnd(35, 110); l.seed = rnd(); l.color = uint32_t(rnd() * 5.999f); l.rest = lying; l.spin = vec3(rnd(-4, 4), rnd(-3, 3), rnd(-4, 4)); l.q = glm::angleAxis(rnd(0, 6.28f), vec3(0, 1, 0));
  if (lying) {      // more of them towards the edges, few on the lane
    for (int k = 0; k < 12; k++) { l.p = vec3(rnd(d_.area[0], d_.area[2]), .004f, rnd(d_.area[1], d_.area[3])); float lane = std::exp(-l.p.z * l.p.z / 3.2f) * (1 - smooth((std::fabs(l.p.x) - 4) / 3)); if (rnd() > lane * .40f) break; }
    l.q = glm::angleAxis(rnd(-.12f, .12f), vec3(1, 0, 0)) * l.q;
  } else { auto& t = d_.tree[rnd() < .5f && d_.tree[1][3] > 0 ? 1 : 0]; float a = rnd(0, 6.28f), r = t[3] * std::sqrt(rnd()); l.p = vec3(t[0] + r * std::cos(a), t[1] + rnd(-.5f, .8f), t[2] + r * std::sin(a)); }
}
void Litter::step(float h, double time, vec3 wind, float gust, float extra) {
  if (!on_) return; wind_ = wind; float t = float(std::fmod(time, 3600.0)); vec2 w = glm::normalize(vec2(wind.x, wind.z) + vec2(1e-4f, 0));
  for (auto& l : leaf_) {
    l.age += h; float s = glm::dot(vec2(l.p.x, l.p.z), w) * .17f - t * .83f, c = glm::dot(vec2(l.p.x, l.p.z), vec2(-w.y, w.x)) * .11f;      // the same gusts as in _common.wgsl
    float g = std::clamp(.42f + .30f * std::sin(s + c) + .22f * std::sin(s * 2.17f - c * 1.7f + 1.3f) + .14f * std::sin(s * .37f + t * .05f), 0.f, 1.f) * gust + extra;
    if (l.rest) {
      float push = g * (.75f + .5f * l.seed) - .78f;      // only strong gusts move a leaf that lies
      if (push > 0) { l.v = wind * push * (1.4f + l.seed) * d_.windScale; l.p += l.v * h; l.q = glm::normalize(glm::angleAxis(push * h * (6 * l.seed - 3), vec3(0, 1, 0)) * l.q); if (push > .28f && rnd() < push * h * 3) { l.rest = false; l.v += vec3(0, rnd(.5f, 1.5f), 0); l.spin = vec3(rnd(-9, 9), rnd(-5, 5), rnd(-9, 9)); } }
    } else {
      float ph = t * (3.1f + 2 * l.seed) + l.seed * 40, high = .35f + .65f * smooth(l.p.y / 1.4f); vec3 up = l.q * vec3(0, 1, 0);
      vec3 want = wind * (.35f + .95f * g) * high * d_.windScale + vec3(std::sin(ph) * .55f, -.72f - .30f * l.seed + .30f * std::sin(ph * 2), std::cos(ph * .8f) * .45f) + vec3(up.x, 0, up.z) * .35f;
      float drag = glm::length(l.v) > 2 ? 3.4f : 2.1f; l.v += (want - l.v) * std::min(1.f, drag * h); l.p += l.v * h;
      l.spin += (vec3(2.4f * std::sin(ph * .9f), 1.5f * std::cos(ph * .5f), 2.4f * std::cos(ph * 1.1f)) - l.spin) * std::min(1.f, 1.1f * h); float k = glm::length(l.spin); if (k > 1e-3f) l.q = glm::normalize(glm::angleAxis(k * h, l.spin / k) * l.q);
      bool ground = l.p.x > d_.area[0] - 1 && l.p.x < d_.area[2] + 1 && l.p.z > d_.area[1] - .2f && l.p.z < d_.area[3] + 3;
      if (l.p.y < .05f && l.v.y <= 0 && ground) {      // lies down flat, keeps its heading
        vec3 n = l.q * vec3(0, 1, 0); if (n.y < 0) n = -n; vec3 ax = glm::cross(n, vec3(0, 1, 0)); float a = std::acos(std::clamp(n.y, -1.f, 1.f)); if (glm::length(ax) > 1e-4f) l.q = glm::normalize(glm::angleAxis(a * std::min(1.f, h * 14), glm::normalize(ax)) * l.q);
        l.p.y = std::max(.004f, l.p.y); l.v *= 1 - std::min(1.f, 7 * h); if (a < .16f && l.p.y < .012f) { l.rest = true; l.v = vec3(0); l.p.y = .004f + .006f * l.seed; }
      }
      if (l.p.y < -7) l.age = 1e6f;
    }
    bool out = l.p.x < d_.area[0] - 9 || l.p.x > d_.area[2] + 7 || l.p.z < d_.area[1] - 9 || l.p.z > d_.area[3] + 3.5f; if (l.age > l.life || out) spawn(l, false);
  }
}
void Litter::burst(vec3 at, float radius, float speed, bool floor) {
  if (!on_) return;
  for (auto& l : leaf_) {
    vec3 d = l.p - at; if (!floor) d.y *= .35f; float r = glm::length(d); if (r > radius) continue; float k = 1 - r / radius; vec3 o = r > .02f ? d / r : vec3(0, 1, 0);
    l.v += (vec3(o.x, .15f, o.z) * (1.2f + rnd() * .8f) + vec3(rnd(-.4f, .4f), .75f + rnd() * .9f, rnd(-.4f, .4f))) * speed * std::sqrt(k) * (.6f + .7f * rnd()); l.rest = false; l.p.y = std::max(l.p.y, .02f); l.spin = vec3(rnd(-14, 14), rnd(-9, 9), rnd(-14, 14));
  }
}
void Litter::bodies(const vec4* a, int n, const vec4* b, int m, float dt) {
  if (!on_ || dt <= 0) return; std::vector<vec4> now(a, a + n); now.insert(now.end(), b, b + m);
  if (now.size() == last_.size()) for (size_t i = 0; i < now.size(); i++) {
    vec3 p(now[i]), v = (p - vec3(last_[i])) / dt; float s = glm::length(v), R = now[i].w + .20f; if (s < .35f || s > 30 || p.y > 2.6f) continue;
    for (auto& l : leaf_) { vec3 d = l.p - p; if (std::fabs(d.x) > R || std::fabs(d.z) > R || std::fabs(d.y) > R) continue; float r = glm::length(d); if (r > R) continue; float k = 1 - r / R; if (l.rest && s * k < .25f) continue; if (l.rest) { l.spin = vec3(rnd(-8, 8), rnd(-6, 6), rnd(-8, 8)); l.p.y += .01f; } l.rest = false; l.v = glm::mix(l.v, v * .55f + vec3(rnd(-.3f, .3f), .25f + .22f * std::min(s, 4.f), rnd(-.3f, .3f)), std::min(1.f, k * 1.4f)); }
  }
  last_ = std::move(now);
}
const std::vector<LeafDraw>& Litter::draw(float rem) {
  out_.clear(); if (!on_) return out_;
  for (auto& l : leaf_) { float k = smooth(l.age / 1.2f) * (1 - smooth((l.age - l.life + 2.5f) / 2.5f)); if (k <= .01f) continue; vec3 x = l.q * vec3(1, 0, 0), y = l.q * vec3(0, 0, 1), p = l.p + (l.rest ? vec3(0) : l.v * rem); p.y = std::max(p.y, .004f); auto& c = d_.colors[l.color % 6]; out_.push_back({vec4(p, l.size * k), vec4(x, .25f + .5f * l.seed), vec4(y, l.rest ? 1.f : 0.f), vec4(c[0], c[1], c[2], l.seed)}); }
  return out_;
}

void LitterDraw::draw(const wgpu::RenderPassEncoder& p, const FrameContext& c, const std::vector<LeafDraw>& v, uint32_t motes) {
  using namespace wgpu; if (v.empty()) return;
  if (!made) {
    made = true; ShaderModule m = gpu.shader("litter", wgsl::litter); auto own = makeLayout("litter", {{0, Bind::StorageRead, kVS}}); room = 2000; buf = gpu.buffer("leaves", room * sizeof(LeafDraw), BufferUsage::Storage); group = makeGroup("litter", own, {{0, buf}});
    const char* vs[3] = {"vsShade", "vsLeaf", "vsMote"}; const char* fs[3] = {"fsShade", "fsLeaf", "fsMote"};
    for (int i = 0; i < 3; i++) {
      RenderPipelineDescriptor d; d.layout = makePipelineLayout({c.sceneLayout, own, c.lightLayout}); d.vertex.module = m; d.vertex.entryPoint = vs[i]; d.primitive.topology = PrimitiveTopology::TriangleStrip;
      BlendState b; b.color = {BlendOperation::Add, BlendFactor::One, BlendFactor::OneMinusSrcAlpha}; b.alpha = {BlendOperation::Add, BlendFactor::Zero, BlendFactor::One}; ColorTargetState t; t.format = c.hdr; t.blend = &b; FragmentState f; f.module = m; f.entryPoint = fs[i]; f.targetCount = 1; f.targets = &t; d.fragment = &f;
      DepthStencilState z; z.format = c.depth; z.depthWriteEnabled = OptionalBool::False; z.depthCompare = CompareFunction::GreaterEqual; d.depthStencil = &z;
      gpu.device.CreateRenderPipelineAsync(&d, CallbackMode::AllowSpontaneous, [this, i](CreatePipelineAsyncStatus, RenderPipeline q, StringView) { pipe[i] = q; });
    }
  }
  uint32_t n = std::min(uint32_t(v.size()), room); gpu.write(buf, 0, v.data(), n * sizeof(LeafDraw)); p.SetBindGroup(0, c.scene, 1, &c.sceneOffset); p.SetBindGroup(1, group); p.SetBindGroup(2, c.light);
  const uint32_t count[3] = {n, n, motes}; const uint32_t verts[3] = {4, 6, 4}; for (int i = 0; i < 3; i++) if (pipe[i] && count[i]) { p.SetPipeline(pipe[i]); p.Draw(verts[i], count[i]); }
}
}  // namespace kb
