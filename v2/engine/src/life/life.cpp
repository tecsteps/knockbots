#include "life/life.h"
#include "meshoptimizer.h"
#include <algorithm>
#include <cstring>
namespace kb {
using namespace fmt;
namespace {
constexpr float kStep = 1 / 60.f, kTau = 6.2831853f;
enum { On, Stutter, Dark, Strike, Warm };
vec3 v3(const float* p) { return {p[0], p[1], p[2]}; }
template <class T> void take(std::vector<T>& v, const uint8_t* d, const LifeSection& s) { v.resize(s.count); if (s.count) memcpy(v.data(), d + s.offset, s.count * sizeof(T)); }
float turn(double t, float period, float phase) { double x = t / double(period) + double(phase); return float(x - std::floor(x)) * kTau; }
mat4 about(vec3 p, vec3 axis, float a) { return glm::translate(mat4(1), p) * glm::rotate(mat4(1), a, glm::normalize(axis)) * glm::translate(mat4(1), -p); }
}  // namespace

float Life::rnd() { rng_ ^= rng_ << 13; rng_ ^= rng_ >> 17; rng_ ^= rng_ << 5; return float(rng_ >> 8) * (1.f / 16777216.f); }
int Life::channel(const std::string& n) const { for (size_t i = 0; i < chans_.size(); i++) if (n == chans_[i].name) return int(i); return -1; }

void Life::load(const EnvPtr& e, uint32_t seed, bool calm) {
  env_ = e; on_ = false; calm_ = calm; seed_ = seed; events.clear();
  if (!e || e->life.size() < sizeof h_) return;
  const uint8_t* d = e->life.data(); memcpy(&h_, d, sizeof h_); if (h_.magic != kLifeMagic || h_.bytes > e->life.size()) { printf("%s: ambient life has another format, cook it again\n", e->url.c_str()); return; }
  take(nodes_, d, h_.nodes); take(paths_, d, h_.paths); take(points_, d, h_.points); take(chans_, d, h_.channels); take(groups_, d, h_.groups); take(signals_, d, h_.signals); take(stops_, d, h_.stops); take(laneDef_, d, h_.lanes);
  take(kinds_, d, h_.kinds); take(refs_, d, h_.kindRefs); take(tints_, d, h_.tints); take(vents_, d, h_.vents); take(events_, d, h_.events);
  hasExt_ = false; x_ = {}; x_.sunChannel = -1; x_.moving = -1; reacts_.clear(); std::vector<LifeLitter> lit; if (uint32_t tail[2]; h_.bytes >= sizeof h_ + 8) { memcpy(tail, d + h_.bytes - 8, 8); tracks_.clear(); keys_.clear(); x2_ = {}; for (int& r : x2_.ride) r = -1; if (tail[0] == kLifeExt2 && tail[1] + sizeof x2_ <= h_.bytes) { memcpy(&x2_, d + tail[1], sizeof x2_); take(tracks_, d, x2_.tracks); take(keys_, d, x2_.keys); tail[0] = x2_.ext ? kLifeExt : 0; tail[1] = x2_.ext; }
    if (tail[0] == kLifeExt && tail[1] + sizeof x_ <= h_.bytes) { memcpy(&x_, d + tail[1], sizeof x_); hasExt_ = true; take(reacts_, d, x_.reacts); take(lit, d, x_.litter); } }
  litter_.load(lit.empty() ? nullptr : &lit[0], h_.seed ^ seed);
  trackOf_.assign(nodes_.size(), -1); trackOfChan_.assign(chans_.size(), -1); for (size_t i = 0; i < tracks_.size(); i++) (tracks_[i].channel ? trackOfChan_ : trackOf_)[size_t(tracks_[i].target)] = int(i);
  pathLen_.clear(); for (auto& p : paths_) { float l = 0; for (uint32_t i = 1; i < p.count; i++) l += glm::distance(v3(points_[p.first + i].p), v3(points_[p.first + i - 1].p)); pathLen_.push_back(l); }
  std::vector<uint16_t> half; take(half, d, h_.shareSh); size_t cells = e->shCpu.size() / 12; bool ok = cells && half.size() == cells * 4 * groups_.size();
  shBase_ = ok ? e->shCpu : std::vector<float>{}; shShare_.resize(ok ? half.size() : 0); for (size_t i = 0; i < shShare_.size(); i++) shShare_[i] = meshopt_dequantizeHalf(half[i]); shOut_.resize(cells * 12);
  f_ = {}; f_.vents = &vents_; f_.windowPeriod = h_.windowPeriod; f_.windowLit = h_.windowLit; f_.skySpeed = h_.skySpeed; f_.rain = h_.rain; f_.wind = v3(h_.wind); f_.street = vec4(v3(h_.street), h_.streetBelow); f_.shareScale = e->share ? h_.shareScale : 0;
  for (auto& k : kinds_) { uint64_t bit = e->model ? e->model->moduleBit(k.module) : 0; f_.kindModule.push_back(bit); f_.kindMask |= bit; f_.kindRadius.push_back(k.radius); }
  for (auto& x : lit_) x = 1;
  on_ = true; restart();
}
void Life::restart() {
  rng_ = (seed_ * 2654435761u) ^ h_.seed ^ 0x9e3779b9u; if (!rng_) rng_ = 1; t_ = acc_ = 0; works_ = 0; pace_ = 1; holdTo_ = -1e9; bigOut_ = 0; first_ = true; for (auto& r : rises_) r = -10;
  chan_.assign(chans_.size(), {}); for (size_t i = 0; i < chans_.size(); i++) { auto& d = chans_[i]; chan_[i].gain = chan_[i].target = d.script == ScriptNeon || d.script == ScriptTube || d.script == ScriptHum ? 1 : d.level; chan_[i].stutter = d.stutter * rnd(.2f, 1.2f); chan_[i].outage = d.every * rnd(.15f, 1.1f); }
  travel_.assign(nodes_.size(), {}); for (size_t i = 0; i < nodes_.size(); i++) if (nodes_[i].kind == NodeTravel) { auto& n = nodes_[i]; bool loop = n.gapMax <= 0; travel_[i].s = loop ? n.phase * pathLen_[size_t(n.path)] : -1; travel_[i].wait = loop ? 0 : n.phase >= 0 ? n.phase : rnd(0, n.gapMax); }
  lanes_.assign(laneDef_.size(), {});
  for (size_t i = 0; i < lanes_.size(); i++) { auto& L = lanes_[i]; vec3 d = v3(laneDef_[i].b) - v3(laneDef_[i].a); L.len = glm::length(d); L.dir = d / std::max(L.len, .01f); L.side = glm::normalize(glm::cross(L.dir, vec3(0, 1, 0))); }
  lamp_.assign(signals_.size(), -1);
  for (float t = 0; t < h_.prewarm; t += 1 / 15.f) { t_ = double(t) - double(h_.prewarm); stepLanes(1 / 15.f); }
  t_ = 0; events.clear(); kick_.assign(nodes_.size(), {}); dip_.assign(chans_.size(), {}); hop_.assign(nodes_.size(), {}); pose_.assign(nodes_.size(), {}); watch_.clear(); later_.clear(); gustAt_ = -1e9; litter_.restart();
}
// What the world does when the fight gets loud: bells swing, birds leave, lanterns duck, a gust goes through the leaves.
void Life::react(uint32_t on, float strength, vec3 at) {
  if (!on_) return;
  for (auto& r : reacts_) if (r.on == on && strength >= r.least && rnd() <= r.chance) later_.push_back({t_ + double(r.delay), r, at});
  if (on == OnHit || on == OnSlam || on == OnLand || on == OnKo) litter_.burst(at, on == OnHit ? 1.2f : on == OnLand ? 1.7f : on == OnSlam ? 3.0f : 4.5f, on == OnHit ? 1.2f * strength : on == OnLand ? 2.0f : on == OnSlam ? 3.4f : 4.2f, on != OnHit);
}
void Life::doReact(const Later& l) {
  auto& r = l.r; size_t i = size_t(std::max(0, r.target)); float k = calm_ && r.what == 2 ? .5f : 1.f;
  if (r.what == 0 && i < kick_.size()) kick_[i] = {r.amount * (rnd() < .5f ? -1.f : 1.f), std::max(.1f, r.seconds), t_};
  else if (r.what == 1 && i < travel_.size()) { if (travel_[i].s < 0) travel_[i].wait = 0; }
  else if (r.what == 2 && i < dip_.size()) dip_[i] = {r.amount * k, std::max(.3f, r.seconds), t_};
  else if (r.what == 5 && i < hop_.size()) { if (t_ - hop_[i].t > double(hop_[i].tau)) hop_[i] = {r.amount * (.8f + .4f * rnd()), std::max(.2f, r.seconds) * (.9f + .2f * rnd()), t_}; }
  else if (r.what == 6 && i < pose_.size()) { int k = trackOf_[i]; float a = k < 0 ? 0 : posed(i, at(tracks_[size_t(k)], works_).a, t_); pose_[i] = {r.amount, std::max(2.f, r.seconds), t_, a}; }
  else if (r.what == 7 && i < nodes_.size()) watch_.push_back({r, t_});
  else if (r.what == 4) holdTo_ = t_ + double(r.seconds);
  else if (r.what == 3) { gustAt_ = t_; gustK_ = r.amount; gustLen_ = std::max(.5f, r.seconds); }
}
// A pose starts from where the node is now, also in the middle of another pose, and ends in the timetable.
float Life::posed(size_t i, float a, double t) const { auto& j = pose_[i]; float u = float(t - j.t); if (u <= 0 || u >= j.tau) return a; return u < .9f ? glm::mix(j.from, j.amount, glm::smoothstep(0.f, .9f, u)) : glm::mix(a, j.amount, glm::smoothstep(0.f, .9f, j.tau - u)); }
void Life::stepWatch(float h) {
  for (size_t k = 0; k < watch_.size(); k++) {
    auto& w = watch_[k]; vec3 p = v3(nodes_[size_t(w.r.target)].pivot); vec4 c = vp_ * vec4(p, 1); vec2 q = c.w > .1f ? vec2(c) / c.w : vec2(9); float v = glm::distance(q, w.at) / h; w.at = q; bool free = std::fabs(q.x) < .86f && q.y > -.80f && q.y < .62f;
    vec3 d = p - eye_; float len = glm::length(d), age = float(t_ - w.t); d /= std::max(len, .01f); if (age < w.r.seconds) for (auto& b : balls_) { vec3 o = vec3(b) - eye_; float s = glm::dot(o, d); if (s > 0 && s < len && glm::length(o - d * s) < b.w + .14f) free = false; }
    w.calm = free && (v < .10f || age > w.r.seconds) ? w.calm + h : 0; if (age > 3 * w.r.seconds) { watch_.erase(watch_.begin() + long(k--)); continue; }
    if (w.calm > .4f) { uint32_t on = w.r.amount > .5f ? OnSeen2 : OnSeen; if (w.r.chance >= 2) fire(int(w.r.chance) - 2, 0, p); watch_.clear(); react(on, 1, p); return; }
  }
}
float Life::gustNow(double t) const { float a = float(t - gustAt_) / gustLen_; return a < 0 || a > 1 ? 0 : gustK_ * smooth(a / .16f) * (1 - smooth((a - .3f) / .7f)); }
void Life::seek(double t) { if (!on_) return; restart(); while (t_ + double(kStep) <= t) { step(kStep); t_ += double(kStep); } acc_ = t - t_; events.clear(); }
void Life::advance(double dt) { if (!on_) return; acc_ += std::min(dt, .25); while (acc_ >= double(kStep)) { step(kStep); t_ += double(kStep); acc_ -= double(kStep); } }
void Life::step(float h) {
  stepLanes(h); stepTracks(h); stepChannels(h);
  for (size_t i = 0; i < later_.size();) if (later_[i].t <= t_) { doReact(later_[i]); later_.erase(later_.begin() + long(i)); } else i++;
  stepWatch(h);
  if (hasExt_) litter_.step(h, t_, v3(h_.wind), x_.gust, gustNow(t_));
  for (size_t i = 0; i < nodes_.size(); i++) {
    auto& n = nodes_[i]; auto& s = travel_[i]; if (n.kind != NodeTravel) continue; auto& p = paths_[size_t(n.path)]; float len = pathLen_[size_t(n.path)];
    if (s.s < 0) { if ((s.wait -= h) > 0) continue; s.s = 0; s.fired = false; }
    s.s += p.speed * h; if (!s.fired && s.s >= n.eventAt) { s.fired = true; fire(n.event, 0, along(p, s.s)); }
    if (s.s >= len) { if (n.gapMax > 0) { s.s = -1; s.wait = rnd(n.gapMin, n.gapMax); } else { s.s -= len; s.fired = false; } }
  }
}
// The timetable. It slows down and starts again softly when the works are held.
LifeKey Life::at(const LifeTrack& k, double t) const {
  double x = t / double(k.period) + double(k.phase); float u = float(x - std::floor(x)) * k.period; const LifeKey* K = &keys_[k.first]; uint32_t lo = 0, hi = k.count;
  while (hi - lo > 1) { uint32_t m = (lo + hi) / 2; if (K[m].t <= u) lo = m; else hi = m; }
  LifeKey o = K[lo]; const LifeKey& b = K[lo + 1 < k.count ? lo + 1 : 0]; float end = lo + 1 < k.count ? b.t : b.t + k.period, w = std::clamp((u - o.t) / std::max(end - o.t, 1e-4f), 0.f, 1.f);
  if (o.ease == 3 || o.p[1] < -900 || b.p[1] < -900) return o; w = o.ease == 1 ? w * w * (3 - 2 * w) : o.ease == 2 ? w * w : w;
  for (int c = 0; c < 3; c++) o.p[c] += (b.p[c] - o.p[c]) * w; o.a += (b.a - o.a) * w; return o;
}
void Life::stepTracks(float h) {
  if (tracks_.empty()) return;
  pace_ += ((t_ < holdTo_ ? 0.f : 1.f) - pace_) * std::min(1.f, h * 2.2f); double from = works_; works_ += double(h * pace_);
  for (auto& k : tracks_) for (uint32_t i = 0; i < k.count; i++) { auto& q = keys_[k.first + i]; if (q.event < 0) continue; double T = double(k.period), o = double(q.t) - double(k.phase) * T; if (std::floor((works_ - o) / T) > std::floor((from - o) / T)) fire(q.event, 0, k.channel ? v3(chans_[size_t(k.target)].pos) : v3(nodes_[size_t(k.target)].pivot) + v3(q.p)); }
}
vec3 Life::along(const LifePath& p, float s, vec3* dir) const {
  for (uint32_t i = 1; i < p.count; i++) { vec3 a = v3(points_[p.first + i - 1].p), b = v3(points_[p.first + i].p); float l = glm::distance(a, b); if (s <= l || i + 1 == p.count) { if (dir) *dir = (b - a) / std::max(l, .001f); return a + (b - a) * (s / std::max(l, .001f)); } s -= l; }
  return v3(points_[p.first].p);
}

// ------------------------------------------------------------------- traffic
int Life::lampOf(const LifeSignal& s, uint32_t side) const {   // main green, amber, all red, side green, all red
  float t = float(std::fmod(t_ + double(s.offset) + 3600.0, double(s.cycle))); float end = s.green + s.amber;
  if (!side) return t < s.green ? 2 : t < end ? 1 : 0;
  return t > end + 2 && t < s.cycle - 5 ? 2 : 0;                // people clear the road before the cars start
}
void Life::stepLanes(float h) {
  for (size_t li = 0; li < lanes_.size(); li++) {
    auto& L = lanes_[li]; auto& D = laneDef_[li]; bool walk = D.walk;
    // the first one is furthest along; everyone follows the one in front (intelligent driver model)
    for (size_t i = 0; i < L.q.size(); i++) {
      auto& c = L.q[i]; const LifeKind& K = kinds_[c.kind]; float gap = 1e6f, dv = 0;
      if (i && !walk) { auto& o = L.q[i - 1]; gap = o.s - kinds_[o.kind].length * .5f - c.s - K.length * .5f; dv = c.v - o.v; }
      for (uint32_t k = 0; k < D.stopCount; k++) {
        auto& S = stops_[D.stopFirst + k]; if (S.signal < 0) continue; float d = S.at - c.s - (walk ? 0 : K.length * .5f); int lamp = lampOf(signals_[size_t(S.signal)], S.side);
        if (d < -.5f || lamp == 2 || (lamp == 1 && d < c.v * c.v / 5)) continue;     // too late to stop at amber
        if (d < 60 && d < gap) { gap = std::max(d, .01f); dv = c.v; }
      }
      if (walk) { float want = gap < .6f ? 0 : c.vmax; c.a = (want - c.v) * 4; }
      else { float s0 = 2.0f, T = 1.3f, A = 1.7f, B = 2.4f, ss = s0 + std::max(0.f, c.v * T + c.v * dv / (2 * std::sqrt(A * B))), r = c.v / c.vmax; c.a = std::clamp(A * (1 - r * r * r * r - (ss / std::max(gap, .3f)) * (ss / std::max(gap, .3f))), -7.f, A); }
      c.v = std::max(0.f, c.v + c.a * h); if (c.v < .02f && c.a < 0) c.v = 0; c.s += c.v * h;
      float b = c.a < -.45f || c.v < .3f ? 1.f : 0.f; c.brake += (b - c.brake) * std::min(1.f, h * 14);
    }
    while (!L.q.empty() && L.q.front().s > L.len) L.q.erase(L.q.begin());
    // a new one enters when the last has left room
    float back = L.q.empty() ? 1e6f : walk ? 1e6f : L.q.back().s - kinds_[L.q.back().kind].length * .5f; L.next -= h * D.speed;
    if (L.next <= 0 && back > 9) {
      float sum = 0; for (uint32_t k = 0; k < D.kindCount; k++) sum += kinds_[refs_[D.kindFirst + k]].weight; float r = rnd() * sum; uint32_t kind = refs_[D.kindFirst]; for (uint32_t k = 0; k < D.kindCount; k++) { kind = refs_[D.kindFirst + k]; r -= kinds_[kind].weight; if (r <= 0) break; }
      const LifeKind& K = kinds_[kind]; Thing c{}; c.kind = kind; c.vmax = D.speed * K.speed * (1 + D.spread * rnd(-1, 1)); c.v = L.q.empty() || walk ? c.vmax : std::min(c.vmax, L.q.back().v + 1); c.s = 0; c.off = D.wander * rnd(-1, 1); c.phase = rnd();
      c.tint = K.tintCount ? tints_[K.tintFirst + uint32_t(rnd() * float(K.tintCount)) % K.tintCount] : 0xffffffffu; L.q.push_back(c); L.next = K.length + D.gap * -std::log(std::max(1 - rnd() * .98f, .02f)) + 1;
    }
  }
}

// --------------------------------------------------------------------- signs
bool Life::token() {   // at most three flashes in any second over the whole arena
  if (t_ - rises_[2] < 1.1) return false; rises_[2] = rises_[1]; rises_[1] = rises_[0]; rises_[0] = t_; return true;
}
void Life::force(int i, double dark) { if (i < 0 || size_t(i) >= chan_.size()) return; auto& c = chan_[size_t(i)]; c.state = Dark; c.left = float(dark); c.target = 0; if (!c.counted && (chans_[size_t(i)].flags & 1)) { c.counted = true; bigOut_++; } fire(chans_[size_t(i)].event, 2, v3(chans_[size_t(i)].pos)); }
void Life::stepChannels(float h) {
  for (size_t i = 0; i < signals_.size(); i++) {
    auto& S = signals_[i]; int m = lampOf(S, 0), s = lampOf(S, 1); if (m != lamp_[i]) { if (lamp_[i] >= 0) fire(S.event, m, vec3(0)); lamp_[i] = m; }
    for (int k = 0; k < 3; k++) { if (S.chanMain) chan_[S.chanMain + size_t(k)].target = m == k; if (S.chanSide) chan_[S.chanSide + size_t(k)].target = s == k; }
  }
  for (size_t i = 0; i < chans_.size(); i++) {
    auto& d = chans_[i]; auto& c = chan_[i]; float rise = 90, fall = 45;      // how fast a tube follows, 1/s
    switch (d.script) {
      case ScriptBlink: { float x = turn(t_, d.period, d.phase) / kTau, e = std::min(.25f / d.period, .2f); c.target = d.level * smooth(x / e) * (1 - smooth((x - d.duty) / e)); break; }
      case ScriptChase: { float x = turn(t_, calm_ ? d.period * 3 : d.period, d.phase + 1 - float(d.index) / float(d.count)) / kTau, w = std::max(d.duty, .01f), y = std::min(x, 1 - x) / w; c.target = d.level * (d.dark + (1 - d.dark) * (1 - smooth(y))); break; }
      case ScriptWrite: { float x = turn(t_, d.period, d.phase) / kTau; bool on = calm_ || (x > .04f + .5f * float(d.index) / float(d.count) && x < .97f); c.target = on ? d.level : 0; rise = 9; fall = 7; break; }
      case ScriptScreen: c.target = d.level * (1 + d.hum * std::sin(turn(t_, 1 / d.humHz, d.phase)) * std::sin(turn(t_, 2.7f / d.humHz, d.phase * 3))); break;
      case ScriptNeon: case ScriptTube: {
        c.left -= h;
        if (c.state == On) {
          c.target = 1; c.stutter -= h; c.outage -= h;
          if (d.every > 0 && c.outage <= 0) {
            if ((d.flags & 1) && bigOut_ > 0) c.outage = rnd(2, 6);       // only one large sign at a time
            else { if (d.flags & 1) { bigOut_++; c.counted = true; } c.state = Stutter; c.beats = calm_ ? 0 : 1 + int(rnd() * 2.2f); c.left = 0; c.outage = -1; }
          } else if (d.stutter > 0 && c.stutter <= 0) { c.stutter = d.stutter * rnd(.5f, 1.5f); if (!calm_) { c.state = Stutter; c.beats = 1 + int(rnd() * 2); c.left = 0; c.outage = std::max(c.outage, 1.f); fire(d.event, 1, v3(d.pos)); } }
        } else if (c.state == Stutter) {                                  // beats: short dips; an outage follows when outage < 0
          if (c.left <= 0) {
            if (c.target < 1) { if (token()) { c.target = 1; c.left = rnd(.30f, .62f); c.beats--; } }
            else if (c.beats > 0) { c.target = rnd(.18f, .45f); c.left = rnd(.05f, .09f); }
            else if (c.outage < 0) { c.state = Dark; c.target = 0; c.left = d.dark * rnd(.6f, 1.5f); fire(d.event, 2, v3(d.pos)); }
            else c.state = On;
          }
        } else if (c.state == Dark) { if (c.left <= 0) { c.beats = calm_ ? 0 : 2 + int(rnd() * 1.9f); c.state = Strike; c.left = 0; c.target = 0; fire(d.event, 3, v3(d.pos)); } }
        else if (c.state == Strike) {                                     // tries to light, falls back, burns
          if (c.left <= 0) {
            if (c.target > 0) { c.target = 0; c.left = rnd(.28f, .72f); c.beats--; }
            else if (c.beats > 0) { if (token()) { c.target = rnd(.35f, .62f); c.left = rnd(.07f, .13f); } }
            else if (token()) { c.state = Warm; c.left = 1.6f; fire(d.event, 4, v3(d.pos)); }
          }
        } else { float k = 1 - c.left / 1.6f; c.target = .62f + .38f * smooth(k) + (calm_ ? 0 : .035f * (1 - k) * std::sin(float(t_) * 61)); if (c.left <= 0) { c.state = On; c.outage = d.every * rnd(.6f, 1.4f); if (c.counted) { c.counted = false; bigOut_--; } } }
        if (calm_) rise = fall = 1.6f; break;
      }
      case ScriptTrack: if (int k = trackOfChan_[i]; k >= 0) c.gain = c.target = d.level * at(tracks_[size_t(k)], works_).p[0]; break;
      default: break;                                                     // steady, or set by a traffic light above
    }
    c.gain += (c.target - c.gain) * (1 - std::exp(-h * (c.target > c.gain ? rise : fall)));
  }
}
void Life::light() {   // the probe volume loses what a dark sign no longer gives; robots read it
  f_.losses = int(groups_.size()); bool change = false; for (float& p : f_.pointGain) p = 1;
  for (size_t g = 0; g < groups_.size(); g++) {
    // the hum of a healthy tube stays out of the baked light: that path then costs nothing
    auto& G = groups_[g]; float live = G.channel >= 0 ? f_.gains[size_t(G.channel)] : 1, k = std::min(1.f, live / .94f); auto& L = f_.loss[g]; L.gain = k; L.color = v3(G.color) * (G.scale * (1 - k)); L.full = v3(G.color) * (G.scale * k); L.point = G.point; L.dir = v3(G.dir); L.cosine = G.cosine; memcpy(L.slot, G.slot, sizeof L.slot);
    if (G.point >= 0 && G.point < 8) f_.pointGain[G.point] *= live; change |= std::fabs(k - lit_[g]) > .012f;
  }
  if (!change || shBase_.empty()) return;
  size_t cells = shBase_.size() / 12; auto& S = env_->shCpu; std::copy(shBase_.begin(), shBase_.end(), S.begin());
  for (size_t g = 0; g < groups_.size(); g++) {
    lit_[g] = f_.loss[g].gain; vec3 q = f_.loss[g].color; const float* s = &shShare_[g * cells * 4]; if (glm::length(q) < 1e-5f) continue;
    for (size_t c = 0; c < cells; c++) for (size_t k = 0; k < 4; k++) for (size_t ch = 0; ch < 3; ch++) S[c * 12 + k * 3 + ch] -= s[c * 4 + k] * q[int(ch)];
  }
  for (size_t c = 0; c < cells; c++) for (size_t ch = 0; ch < 3; ch++) {   // never below 6 % of the full light: the share is measured, not exact
    float base = shBase_[c * 12 + ch], lo = base * .06f, v = std::max(S[c * 12 + ch], lo), r = S[c * 12 + ch] < lo ? .1f : 1; S[c * 12 + ch] = v; uint16_t* o = &shOut_[(cells * ch + c) * 4]; o[0] = meshopt_quantizeHalf(v);
    for (size_t k = 1; k < 4; k++) { float& x = S[c * 12 + k * 3 + ch]; x *= r; o[k] = meshopt_quantizeHalf(x); }
  }
  auto& H = env_->head; gpu.writeTexture(env_->sh, shOut_.data(), shOut_.size() * 2, H.dimX * 8, H.dimY, {H.dimX, H.dimY, H.dimZ * 3});
}

void Life::stage(LifeFrame& f, const vec3* g, int n) {
  n = std::min({n, int(groups_.size()), 8}); f.losses = n; for (int i = 0; i < n; i++) { auto& L = f.loss[i]; L = {}; L.gain = 0; L.color = -g[i]; L.cosine = 2; L.point = -1; memcpy(L.slot, groups_[size_t(i)].slot, sizeof L.slot); }
  if (shBase_.empty()) return; size_t cells = shBase_.size() / 12; auto& S = env_->shCpu; std::copy(shBase_.begin(), shBase_.end(), S.begin());
  for (int i = 0; i < n; i++) { const float* s = &shShare_[size_t(i) * cells * 4]; for (size_t c = 0; c < cells; c++) for (size_t k = 0; k < 4; k++) for (size_t ch = 0; ch < 3; ch++) S[c * 12 + k * 3 + ch] += s[c * 4 + k] * g[i][int(ch)]; }
  for (size_t c = 0; c < cells; c++) for (size_t ch = 0; ch < 3; ch++) for (size_t k = 0; k < 4; k++) shOut_[(cells * ch + c) * 4 + k] = meshopt_quantizeHalf(S[c * 12 + k * 3 + ch]);
  auto& H = env_->head; gpu.writeTexture(env_->sh, shOut_.data(), shOut_.size() * 2, H.dimX * 8, H.dimY, {H.dimX, H.dimY, H.dimZ * 3});
}
const LifeFrame* Life::still() {
  if (!on_) return nullptr;
  still_.nodes.assign(nodes_.size() + 1, rows(mat4(1))); for (size_t i = 0; i < nodes_.size(); i++) if (nodes_[i].kind == NodeTravel) still_.nodes[i + 1] = rows(mat4(0)); still_.prevNodes = still_.nodes; still_.gains.assign(chans_.size(), 1.f); still_.kindMask = f_.kindMask; still_.windowLit = 2; still_.vents = &vents_; still_.moving = hasExt_ ? x_.moving : -1; still_.fogSun = vec4(x_.fogSun[0], x_.fogSun[1], x_.fogSun[2], x_.fogSunPower); still_.floorMap = glm::make_vec4(x_.floorMap); for (float& p : still_.pointGain) p = 1;
  return &still_;
}
const LifeFrame* Life::frame() {
  if (!on_) return nullptr;
  double t = t_ + acc_, tw = works_ + acc_ * double(pace_); float rem = float(acc_);
  f_.prevTime = f_.time; f_.time = float(std::fmod(t, 3600.0)); if (first_ || f_.time < f_.prevTime) f_.prevTime = f_.time;
  f_.prevNodes = f_.nodes; f_.nodes.resize(nodes_.size() + 1); f_.nodes[0] = rows(mat4(1)); std::vector<mat4> m(nodes_.size());
  for (size_t i = 0; i < nodes_.size(); i++) {
    auto& n = nodes_[i]; vec3 p = v3(n.pivot), ax = v3(n.axis); mat4 up = n.parent >= 0 ? m[size_t(n.parent)] : mat4(1);
    switch (n.kind) {
      case NodeSpin: m[i] = up * about(p, ax, turn(t, std::fabs(n.period), n.phase) * (n.period < 0 ? -1.f : 1.f)); break;
      case NodeSwing: { float a = n.amp * (.75f * std::sin(turn(t, n.period, n.phase)) + .25f * std::sin(turn(t, n.period * .618f, n.phase * 2))); if (auto& k = kick_[i]; k.amount != 0) { float s = float(t - k.t); if (s > k.tau * 6) k.amount = 0; else a += k.amount * std::exp(-s / k.tau) * std::sin(s / n.period * kTau); } m[i] = up * about(p, ax, a); break; }
      case NodeLevel: { vec3 q = vec3(up * vec4(p, 1)); m[i] = glm::translate(mat4(1), q) * glm::rotate(mat4(1), n.amp * std::sin(turn(t, n.period, n.phase)), glm::normalize(ax)) * glm::translate(mat4(1), -p); break; }
      case NodeTravel: { auto& P = paths_[size_t(n.path)]; float s = travel_[i].s; if (s < 0) { m[i] = mat4(0); break; } vec3 d; vec3 q = along(P, s + P.speed * rem, &d); mat4 r(1); if (P.face) { vec3 d0; along(P, 0, &d0); r = glm::rotate(mat4(1), std::atan2(d.x, d.z) - std::atan2(d0.x, d0.z), vec3(0, 1, 0)); } m[i] = up * glm::translate(mat4(1), q) * r * glm::translate(mat4(1), -p); break; }
      case NodeTrack: { int k = trackOf_[i]; if (k < 0) { m[i] = up; break; } LifeKey q = at(tracks_[size_t(k)], tw); if (q.p[1] < -900) { m[i] = mat4(0); break; } q.a = posed(i, q.a, t);
        float a = q.a; if (auto& j = kick_[i]; j.amount != 0) { float s = float(t - j.t); if (s > j.tau * 6) j.amount = 0; else a += j.amount * std::exp(-s / j.tau) * std::sin(s * 5.2f); }
        m[i] = up * glm::translate(mat4(1), v3(q.p)) * about(p, ax, a); break; }
      default: m[i] = up;
    }
    if (auto& j = hop_[i]; j.amount != 0) { float u = float(t - j.t) / j.tau; if (u >= 1) j.amount = 0; else if (u > 0) m[i] = glm::translate(mat4(1), vec3(0, j.amount * 4 * u * (1 - u), 0)) * m[i]; }
    f_.nodes[i + 1] = rows(m[i]);
  }
  if (first_ || f_.prevNodes.size() != f_.nodes.size()) f_.prevNodes = f_.nodes;
  for (size_t i = 0; i < nodes_.size(); i++) if (nodes_[i].kind == NodeTravel) { vec4 a = f_.nodes[i + 1].r[0], b = f_.prevNodes[i + 1].r[0]; if (std::fabs(a.w - b.w) > 20 || (a.x == 0) != (b.x == 0)) f_.prevNodes[i + 1] = f_.nodes[i + 1]; }
  for (size_t i = 0; i < nodes_.size(); i++) if (nodes_[i].kind == NodeTrack) { auto &A = f_.nodes[i + 1], &B = f_.prevNodes[i + 1]; vec3 d = vec3(A.r[0].w - B.r[0].w, A.r[1].w - B.r[1].w, A.r[2].w - B.r[2].w); if ((A.r[1].y == 0 && A.r[1].x == 0) != (B.r[1].y == 0 && B.r[1].x == 0) || glm::length(d) > 6) B = A; }
  for (int i = 0; i < 8; i++) { int r = x2_.ride[i]; f_.pointRides[i] = r >= 0; if (r >= 0) f_.pointPos[i] = m[size_t(r)][3][3] == 0 ? vec3(0, -1e4f, 0) : vec3(m[size_t(r)] * vec4(v3(nodes_[size_t(r)].pivot), 1)); }
  f_.heat = x2_.heat; f_.rim = x2_.rimChannel > 0 && x2_.rimChannel < int(chan_.size()) ? x2_.rimBase + (1 - x2_.rimBase) * chan_[size_t(x2_.rimChannel)].gain : 1;
  f_.gains.resize(chan_.size());
  for (size_t i = 0; i < chan_.size(); i++) {
    auto& d = chans_[i]; float g = chan_[i].gain; if (d.script == ScriptNeon || d.script == ScriptTube || d.script == ScriptHum) { float w = .6f * std::sin(turn(t, 1 / d.humHz, d.phase)) + .4f * std::sin(turn(t, .37f / d.humHz, d.phase * 1.7f)); g *= d.level * (1 + d.hum * w); }
    if (auto& k = dip_[i]; k.amount != 0) { float s = float(t - k.t); if (s > k.tau * 5) k.amount = 0; else g *= std::max(0.f, 1 - k.amount * std::exp(-s / k.tau) * smooth(s / .12f)); }
    f_.gains[i] = std::max(0.f, d.parent >= 0 ? g * f_.gains[size_t(d.parent)] : g);
  }
  f_.things.clear();
  for (size_t li = 0; li < lanes_.size(); li++) for (auto& c : lanes_[li].q) {
    auto& L = lanes_[li]; auto& D = laneDef_[li]; auto& K = kinds_[c.kind]; float s = c.s + c.v * rem; vec3 p = v3(D.a) + L.dir * s + L.side * c.off; float pitch = 0;
    if (D.walk) p.y += .025f * std::fabs(std::sin(s * 4.2f + c.phase * 6)); else pitch = std::clamp(-c.a * .006f, -.012f, .035f);   // people bob, cars nod when they brake
    vec3 z = glm::normalize(L.dir - vec3(0, pitch, 0)), x = glm::normalize(glm::cross(vec3(0, 1, 0), z)), y = glm::cross(z, x); LifeThing o{}; o.now = {{vec4(x.x, y.x, z.x, p.x), vec4(x.y, y.y, z.y, p.y), vec4(x.z, y.z, z.z, p.z)}};
    o.prev = c.fresh || first_ ? o.now : c.last; c.last = o.now; c.fresh = false; o.pos = p; o.kind = c.kind; o.tint = c.tint; float in = saturate(std::min(s, L.len - s) / std::max(D.fade, .1f)); (void)K;
    o.lights[0] = in; o.lights[1] = in * 2.2f; o.lights[2] = in * (.8f + 1.8f * c.brake); o.lights[3] = in; f_.things.push_back(o);
  }
  light(); first_ = false;
  f_.wind = v3(h_.wind) * (1 + gustNow(t)); f_.sun = hasExt_ && x_.sunChannel >= 0 && size_t(x_.sunChannel) < f_.gains.size() ? f_.gains[size_t(x_.sunChannel)] : 1; f_.moving = hasExt_ ? x_.moving : -1; f_.fogSun = vec4(x_.fogSun[0], x_.fogSun[1], x_.fogSun[2], x_.fogSunPower) * vec4(vec3(.5f + .5f * f_.sun), 1); f_.floorMap = glm::make_vec4(x_.floorMap); f_.leaves = hasExt_ ? &litter_.draw(rem) : nullptr; f_.motes = hasExt_ ? litter_.motes() : 0;
  f_.rain = without & 2 ? 0 : h_.rain; f_.vents = without & 2 ? nullptr : &vents_; if (without & 4) f_.things.clear();
  return &f_;
}
}  // namespace kb
