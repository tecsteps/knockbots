#include "show/show.h"
#include <algorithm>
#include <cstring>
namespace kb {
using namespace fmt;
namespace {
constexpr float kBeats = 132 / 60.f, kTau = 6.2831853f;
const vec3 kWhite(1, 1, 1), kCold(.86f, .95f, 1), kAcid(.10f, 1, .17f), kUv(.34f, .07f, 1), kBlood(1, .29f, .04f), kAmber(1, .46f, .10f), kDeep(.05f, .24f, 1), kRose(1, .13f, .62f), kIce(.03f, .52f, 1), kPetrol(.015f, .27f, .46f), kNight(.10f, .09f, .62f), kViolet(.50f, .15f, 1);
vec3 v3(const float* p) { return {p[0], p[1], p[2]}; }
float fr(float x) { return x - std::floor(x); }
float hash(float x) { return fr(std::sin(x * 127.1f + 11.7f) * 43758.5453f); }
float follow(float a, float b, float rate, float dt) { return a + (b - a) * (1 - std::exp(-rate * dt)); }
vec3 follow(vec3 a, vec3 b, float rate, float dt) { return a + (b - a) * (1 - std::exp(-rate * dt)); }
mat4 about(vec3 p, vec3 axis, float a) { return glm::translate(mat4(1), p) * glm::rotate(mat4(1), a, axis) * glm::translate(mat4(1), -p); }
// One flash of a xenon tube, s seconds after it fired: at least one whole picture at 60 Hz, then out.
float xenon(float s) { return s < 0 ? 0 : s < .021f ? 1 : std::exp(-(s - .021f) / .017f); }
// A soft swell: rises in a tenth of a second, breathes out in half a second.
float swell(float s) { return s < 0 ? 0 : smooth(s / .12f) * std::exp(-std::max(0.f, s - .12f) / .30f); }
float len(int s) { static const float l[] = {16, 16, 16, 32, 32, 32, 32, 32, 16, 16, 32, 32, 32}; return l[s]; }
int next(int s) { static const int n[] = {Show::Groove, Show::Build, Show::Drop, Show::Peak, Show::Break, Show::Build2, Show::Drop2, Show::Build, Show::Last, Show::After, Show::After, Show::Peak2, Show::Strip}; return n[s]; }
}  // namespace

int Show::node(const char* n) const { for (size_t i = 0; i < life_->nodes_.size(); i++) if (!strcmp(life_->nodes_[i].name, n)) return int(i); return -1; }
void Show::load(Life& life, const EnvPtr& env, uint32_t seed) {
  *this = Show{}; life_ = &life; if (!life.active() || node("head_0") < 0) return;
  on_ = true; rng_ = seed * 2654435761u ^ 0x51f15eedu; if (!rng_) rng_ = 1; char b[32]; auto& N = life.nodes_;
  for (int k = 0;; k++) { snprintf(b, sizeof b, "bar_%d", k); int i = node(b); if (i < 0) break; auto& n = N[size_t(i)]; bars_.push_back({v3(n.pivot), n.axis[1], n.amp, n.axis[1] + (n.amp - n.axis[1]) * .4f, i}); }
  for (int k = 0;; k++) { snprintf(b, sizeof b, "head_%d", k); int i = node(b); if (i < 0) break; auto& n = N[size_t(i)]; snprintf(b, sizeof b, "yoke_%d", k); int bar = -1; for (size_t q = 0; q < bars_.size(); q++) if (bars_[q].node == n.parent) bar = int(q); int slot = 0; for (auto& h : heads_) slot += h.bar == bar && h.up == (n.amp > 0); heads_.push_back({v3(n.pivot), bar, slot, i, node(b), n.amp > 0}); heads_.back().dir = vec3(0, n.amp > 0 ? 1 : -1, 0); }
  for (int k = 0;; k++) { snprintf(b, sizeof b, "cone_%d", k); int i = node(b); if (i < 0) break; auto& n = N[size_t(i)]; cones_.push_back({i, v3(n.axis) * n.amp}); }
  for (int k = 0;; k++) { snprintf(b, sizeof b, "laser_%d", k); int i = node(b); if (i < 0) break; auto& n = N[size_t(i)]; lasers_.push_back({v3(n.pivot), glm::normalize(v3(n.axis))}); }
  // panels: the channel holds the lamp, a fixed node of the same name its place (axis = direction, amp and phase = size)
  for (int k = 0;; k++) { snprintf(b, sizeof b, "strobe_%d", k); int c = life.channel(b), i = node(b); if (c < 0 || i < 0) break; auto& n = N[size_t(i)]; int bar = -1; for (size_t q = 0; q < bars_.size(); q++) if (bars_[q].node == n.parent) bar = int(q); panels_.push_back({v3(n.pivot), v3(n.axis), vec2(n.amp, n.phase), bar, c}); }
  for (size_t i = 0; i < life.kinds_.size(); i++) { auto& k = life.kinds_[i]; if (k.lights) { if (!kinds_.empty()) kinds_.back().arm = int(i); } else { Kind q; q.body = int(i); q.height = k.length; q.shoulder = k.speed; q.weight = k.weight; q.tintFirst = k.tintFirst; q.tintCount = k.tintCount; kinds_.push_back(q); } }
  float sum = 0, sumFront = 0; for (auto& k : kinds_) (k.weight < 0 ? sumFront : sum) += std::fabs(k.weight);      // below 0: built for a close look, only for the first rows
  for (int k = 0; !kinds_.empty(); k++) {
    snprintf(b, sizeof b, "crowd_%d", k); int i = node(b); if (i < 0) break; auto& n = N[size_t(i)]; vec3 c = v3(n.pivot), h = v3(n.axis); float step = n.amp;
    for (float z = -h.z; z <= h.z; z += step) for (float x = -h.x - rnd() * step; x <= h.x; x += step * 1.02f) {
      Mob m{}; m.at = c + vec3(x + (rnd() - .5f) * step * .5f, 0, z + (rnd() - .5f) * step * .45f); float need = .5f * (7 - m.at.z) * 1.02f + 1.2f; if (std::fabs(m.at.x) > need && h.x > 3) continue;
      bool front = h.x > 3 && m.at.z > c.z + h.z - 2.1f && sumFront > 0; float r = rnd() * (front ? sumFront : sum); size_t q = 0; for (size_t i = 0; i < kinds_.size(); i++) if ((kinds_[i].weight < 0) == front) { q = i; if ((r -= std::fabs(kinds_[i].weight)) <= 0) break; } if (kinds_[q].height > 2.1f && m.at.z > c.z + h.z * .55f) q = 0;       // no giants in the first rows: they would stand in the picture of the fight
      if (rnd() < (h.x > 3 && !front ? .15f : .06f)) continue; m.kind = int(q); m.size = front ? .86f + .26f * rnd() : kinds_[q].height > 2.1f ? .85f + .35f * rnd() : .72f + .58f * rnd() * rnd() * 1.4f; m.phase = (rnd() - .5f) * .16f; m.amp = .6f + .7f * rnd(); m.style = kinds_[q].height > 2.1f ? 3 : int(rnd() * 6); if (m.style == 3 && kinds_[q].height <= 2.1f) m.style = 6; m.hands = rnd();
      m.yaw = (rnd() < n.phase ? 0 : kPi) + (rnd() - .5f) * .9f; if (h.x < 3) m.yaw = (c.x < 0 ? 1.f : -1.f) * (.9f + .4f * rnd()); auto& K = kinds_[q]; m.tint = K.tintCount ? life.tints_[K.tintFirst + uint32_t(rnd() * float(K.tintCount)) % K.tintCount] : ~0u; mobs_.push_back(m);
    }
  }
  (void)env; reset();
}
void Show::reset() { sec_ = In; was_ = -1; beat_ = 0; total_ = 0; sinceSection_ = 0; bursts_.clear(); hitAt_ = caught_ = now_ - 9; driven_ = false; }      // the gate keeps its memory: a new round is no reason for one more flash
void Show::clock(int s, float b) { driven_ = true; sinceClock_ = 0; if (s != sec_) total_ += beat_; sec_ = std::clamp(s, 0, int(Sections) - 1); beat_ = std::max(0.f, b); }

// Soft lights: never more than two swells in a second, and never two closer than gap. Three would be allowed (WCAG 2.3.1).
bool Show::gate(double gap) { if (full_) return true; if (now_ - asked_[0] < gap || now_ - asked_[1] < 1.05) return false; asked_[1] = asked_[0]; asked_[0] = now_; swells_++; return true; }

// ------------------------------------------------------------------- the score
void Show::cue(float b, float dt) {
  // Every part has two colours: hue from the back and from above, on the wall and in the lasers, and a second one from the sides, on the crowd and on the edges of the robots,
  // so that nobody drowns in the colour of the wall. The hall changes on the drop. No saturated red: blood orange stays below R / (R + G + B) = .8, soft lights use amber.
  Cue c; float bar = std::floor(b / 4), q = b / len(sec_); int four = int(bar) % 4, odd = int(bar) & 1; const vec3 blood = full_ ? kBlood : kAmber; float dark = full_ ? 1.f : 0.f;
  auto in = [&](vec3 hue, vec3 hue2, float back, float top, float side) { c.hue = hue; c.hue2 = hue2; c.back = hue * back; c.top = hue * top; c.side = hue2 * side; c.ledA = mix(kWhite, hue2, .35f); c.ledB = hue; c.beam = hue; };
  const vec3 acid = green_ ? kIce : kAcid;      // a green robot in the ring: the green of the house turns blue, or he would melt into it. Behind yellow, gold or rust the crowd stands in rose, violet or blue, not in amber
  const vec3 warm = warm_ ? kRose : kAmber;
  c.key = glm::mix(.76f, .64f, dark); c.rim = glm::mix(1.f, 1.5f, dark);
  switch (sec_) {
    case In: in(kCold, kDeep, .26f, .20f, .30f); c.wash = kDeep; c.energy = .25f + .35f * q; c.bars = .15f; c.beams = .5f * smooth(b / 4); c.look = 5; c.led = 7; c.ledLevel = .5f; c.tube = 1; c.key = .72f; break;
    case Groove: in(acid, warm, .36f, .22f, .34f); c.energy = .62f; c.bars = .35f; c.wave = .25f; c.beams = .5f; c.look = 1; c.led = 1; c.ledLevel = .7f; c.tube = 1; c.beam = four < 2 ? kCold : acid; c.wash = green_ ? kNight : kPetrol; c.lasers = .22f + .2f * q; break;
    case Build: case Build2: {
      float from = sec_ == Build ? 0 : 16, end = len(sec_) - (sec_ == Build ? 4 : 2), k = saturate((b - from) / (end - from)); bool gap = b >= end;
      in(sec_ == Build ? acid : kUv, sec_ == Build ? warm : kIce, .24f + .10f * k, .16f + .10f * k, .20f + .10f * k); if (sec_ == Build2 && b < 16) { c.back *= 2.2f; c.side *= 1.6f; }
      c.energy = .35f + .3f * k; c.hands = smooth(k * 1.3f); c.bars = .3f + .7f * k; c.beams = .25f + .30f * k; c.wash = sec_ == Build ? mix(green_ ? kNight : kPetrol, acid, .25f * k) : kUv; c.look = 2; c.led = 6; c.ledLevel = .25f + .4f * k; c.tube = 2; c.beam = kWhite; c.lasers = .3f * k;
      if (gap) { vec3 h = c.wash, h2 = c.hue2; c = {}; c.wash = h; c.back = h * .16f; c.hue = kCold; c.hue2 = h2; c.key = full_ ? .36f : .55f; c.rim = full_ ? .8f : .55f; c.energy = 0; c.hands = 1; c.bars = 1; c.led = 0; c.ledLevel = 0; c.look = 2; c.pulse = 0; }      // silence and darkness: everybody holds still
      break; }
    case Drop: in(green_ ? kRose : kAcid, green_ ? kIce : kRose, .50f, .36f, .62f); c.energy = 1; c.hands = b < 12 ? 1.f : four == 3 ? .7f : .25f; c.bars = four & 1 ? .32f : 0; c.wave = .35f; c.beams = 1; c.look = b < 8 ? 3 : four & 1 ? 4 : 3; c.led = b < 16 ? 2 : 3; c.lasers = b < 8 ? .7f : 1; c.tube = 3; c.beam = odd ? kWhite : c.hue; c.wash = green_ ? (four < 2 ? kNight : kRose * .45f) : four < 2 ? kAcid * .5f : kPetrol; break;
    case Peak: in(kIce, warm_ ? kViolet : kAmber, .62f, .45f, .62f); c.energy = 1.1f; c.hands = odd ? .8f : .3f; c.bars = .18f + .3f * float(odd); c.wave = .6f; c.beams = 1; c.look = four < 2 ? 6 : 4; c.led = four < 2 ? 9 : 4; if (odd) std::swap(c.ledA, c.ledB); c.lasers = 1; c.sheets = b >= 8 && b < 24 ? 1.f : 0.f; c.tube = 3; c.beam = odd ? kWhite : kIce; break;
    case Break: in(kUv, kIce, 1.1f, .55f, .50f); c.energy = .12f; c.hands = .1f; c.bars = .75f; c.wave = .15f; c.beams = .7f; c.look = 0; c.led = 5; c.ledA = kUv * 1.6f; c.ledLevel = .85f; c.tube = 4; c.sheets = b > 8 ? .7f : 0.f; c.pulse = 0; c.key = .62f; break;
    case Drop2: {          // the answer: first only the dark hall, lasers and single lamps, then everything at once
      bool all = b >= 16; in(blood, kDeep, all ? .60f : .22f, all ? .50f : .16f, all ? .75f : .24f); c.energy = 1; c.hands = all ? 1.f : .15f; c.bars = all ? .1f : .7f; c.wave = all ? .5f : .1f; c.beams = all ? 1.f : .3f; c.look = all ? (four & 1 ? 6 : 3) : 5; c.led = all ? 9 : 1; c.ledLevel = all ? 1.f : .5f; c.lasers = all ? 1.f : .8f; c.sheets = all ? 0.f : .8f; c.tube = 3; c.beam = all && odd ? kWhite : blood; break; }
    case Peak2: in(blood, kIce, .62f, .45f, .55f); c.energy = 1.1f; c.hands = .8f; c.bars = .2f + .4f * float(odd); c.wave = .6f; c.beams = 1; c.look = four < 2 ? 4 : 7; c.led = four < 2 ? 2 : 6; if (four == 1 || four == 2) std::swap(c.ledA, c.ledB); c.lasers = 1; c.sheets = b >= 16 ? 1.f : 0.f; c.tube = 3; c.beam = odd ? blood : kWhite; break;
    case Strip: in(kUv, warm_ && green_ ? kIce : green_ ? kAmber : kAcid, .60f, .60f, .34f); c.energy = .7f; c.bars = .1f; c.wave = .5f; c.beams = .8f; c.look = 5; c.led = 4; c.ledA = kCold; c.ledLevel = .8f; c.tube = 1; c.lasers = .7f; c.beam = four < 2 ? kUv * 1.6f : kCold; break;
    case Last: in(blood, kUv, .60f, .30f, 1.f); c.energy = 1; c.hands = .8f; c.bars = 0; c.beams = 1; c.look = 7; c.led = 8; c.ledA = blood; c.ledB = kWhite; c.lasers = .8f; c.tube = 5; c.beam = int(b) & 1 ? blood : kWhite; break;
    case Ko: c = {}; c.hue = kCold; c.hue2 = kDeep; c.wash = kDeep; c.back = mix(kDeep, kCold, .3f) * (.14f + .10f * q); c.key = .8f; c.rim = .9f; c.energy = b < 5 ? 0 : .3f; c.hands = b < 5 ? 0 : 1; c.bars = .2f + .5f * q; c.look = 8; c.beams = .9f; c.led = 7; c.ledLevel = .6f * smooth((b - 4) / 6); c.pulse = 0; break;
    default: in(kUv, kAmber, .7f, .45f, .45f); c.energy = .8f; c.hands = .8f; c.bars = .5f; c.wave = .3f; c.beams = .8f; c.look = 1; c.led = 2; c.ledLevel = .8f; c.tube = 4; c.beam = mix(kUv, kWhite, .4f); c.pulse = .5f; c.lasers = .5f; c.key = .72f;
  }
  if (c.wash == vec3(0)) c.wash = c.hue;
  c.back = c.back * .5f + c.wash * (.5f * glm::length(c.back) / std::max(.01f, glm::length(c.wash)));      // what the wall throws into the hall has the colour of the wall
  bool jump = full_ && (sec_ == Drop || sec_ == Drop2 || sec_ == Ko || c.led == 0); float r = jump ? 30.f : 2.4f; c_ = c;
  back_ = follow(back_, c.back, r, dt); top_ = follow(top_, c.top, r, dt); side_ = follow(side_, c.side, r, dt); key_ = follow(key_, c.key, jump ? 22.f : 4.f, dt); wash_ = follow(wash_, c.wash, 1.6f, dt); rim_ = follow(rim_, c.rim, jump ? 22.f : 4.f, dt); beam_ = follow(beam_, c.beam, full_ ? 14.f : 3.f, dt); hue_ = follow(hue_, c.hue, full_ ? 14.f : 3.f, dt); hue2_ = follow(hue2_, c.hue2, full_ ? 6.f : 2.4f, dt); ledA_ = follow(ledA_, c.ledA, full_ ? 14.f : 3.f, dt); ledB_ = follow(ledB_, c.ledB, full_ ? 14.f : 3.f, dt);
  energy_ = follow(energy_, c.energy, c.energy < .05f ? 14.f : 4.f, dt); hands_ = follow(hands_, c.hands, 2.5f, dt); beamsOn_ = follow(beamsOn_, c.beams, full_ ? 16.f : 3.f, dt); lasersOn_ = follow(lasersOn_, c.lasers, full_ ? 20.f : 3.f, dt); sheetsOn_ = follow(sheetsOn_, c.sheets, 3.f, dt); ledOn_ = follow(ledOn_, c.ledLevel, full_ ? 25.f : 3.5f, dt);
}

// ------------------------------------------------------------------- strobes
void Show::flashes(float b, float dt) {
  float every = 0, level = 0, from = 0; int how = 0, bar = int(b / 4); float in = b - float(bar) * 4;    // every: flashes per beat; how: 0 all, 1 left and right in turn, 2 running, 3 single ones by chance
  auto set = [&](int h, float e, float l) { how = h; every = e; level = l; };
  switch (sec_) {
    case In: if (b >= 8) set(3, 2, .5f); break;
    case Groove: if (bar == 3 && in >= 3) set(1, 4, .8f); else set(3, 2, .6f); break;
    case Build: case Build2: { float f = sec_ == Build ? 0 : 16, k = (b - f) / (len(sec_) - (sec_ == Build ? 4 : 2) - f); if (k >= 0 && k < 1) set(0, k < .3f ? 1 : k < .62f ? 2 : k < .92f ? 4 : 6, .35f + .5f * k); break; }
    case Drop: if (b < 4) set(0, 4, 1); else if (bar % 4 == 3 && in >= 2) set(0, 4, 1); else if (bar % 2) set(1, 2, .9f); else set(2, 4, .85f); break;
    case Peak: if (bar == 7 && in >= 3) set(0, 6, 1); else if (bar % 2 == 0 && in < 2) set(0, 4, 1); else if (bar % 4 == 1) set(3, 4, .9f); else set(1, 4, .85f); break;
    case Drop2: if (b < 16) set(3, 2, .9f); else if (b < 20) set(0, 4, 1); else if (bar % 4 == 3 && in >= 2) set(0, 6, 1); else set(1, 4, .9f); break;
    case Peak2: if (bar % 2 == 0 && in < 2) set(0, 4, 1); else set(bar % 4 == 3 ? 1 : 2, 4, .9f); break;
    case Strip: if (bar % 2) set(2, 2, .6f); break;
    case Last: set(b < 8 ? 1 : 0, b < 8 ? 2 : 4, .75f); break;
    case After: if (b >= 4) set(3, 1, .4f); break;
    default: break;
  }
  (void)from; size_t n = panels_.size(); float s = every > 0 ? fr(b * every) / every / kBeats : 9; int shot = every > 0 ? int(b * every) : 0; float x = full_ ? xenon(s) * level : 0;
  std::vector<float> want(n, 0.f);
  for (size_t i = 0; i < n; i++) { float k = how == 0 ? 1.f : how == 1 ? float((panels_[i].at.x < 0) == (shot & 1)) : how == 2 ? float(int(i) % 6 == shot % 6) : float(hash(float(shot) * 7.3f + float(i)) < .16f); want[i] = x * k; }
  // Soft: the same score, told by one swell on the great moments.
  if (!full_) { bool one = was_ != sec_ && (sec_ == Drop || sec_ == Peak || sec_ == Drop2 || sec_ == Peak2 || sec_ == Last || sec_ == After); if (sec_ == Drop2 && b >= 16 && b - dt * kBeats < 16) one = true; if (one && gate(.5)) bursts_.push_back({now_, .8f, 1, false}); }
  float hit = 0, front = 0;
  for (auto& q : bursts_) { float t = float(now_ - q.t); if (full_) for (int p = 0; p < q.pulses; p++) { float v = q.power * xenon(t - .083f * float(p)); hit = std::max(hit, v * (p & 1 ? .55f : 1.f)); front = std::max(front, v); } else { hit = std::max(hit, q.power * swell(t)); if (q.big) front = std::max(front, q.power * swell(t)); } }
  bursts_.erase(std::remove_if(bursts_.begin(), bursts_.end(), [&](auto& q) { return now_ - q.t > 2; }), bursts_.end());
  float sum = 0; for (size_t i = 0; i < n; i++) { float v = std::max(want[i], hit * (full_ ? 1.f : .30f)); if (!full_ && !hit) v = std::max(v, .0f); panels_[i].level = v; sum += v; } float now = n ? sum / float(n) : 0;
  s_.capture = false; if (full_ ? (now > .45f && lit_ < .25f) : (c_.pulse > .5f && energy_ > .8f && fr(b) < fr(b - dt * kBeats))) { s_.capture = true; caught_ = now_; }
  lit_ = now; front_ = front; float since = float(now_ - caught_); s_.ghost = full_ ? .22f * std::exp(-since / .11f) : 0.f; if (s_.ghost < .012f) s_.ghost = 0; s_.shutter = full_ && now > .4f ? .04f : .42f;
}

// ------------------------------------------------- trusses, heads, lasers, haze
void Show::rig(float b, float dt, ShowFrame& s) {
  bool still = c_.pulse == 0 && c_.energy == 0;
  for (size_t k = 0; k < bars_.size(); k++) {
    auto& B = bars_[k]; float w = c_.bars + c_.wave * (.5f + .5f * std::sin(b * kTau / 16 + float(k) * 1.57f)); w = saturate(w); float want = B.lo + (B.hi - B.lo) * w, rate = (sec_ == Drop || sec_ == Drop2) && b < 2 ? 5.f : 1.7f, d = std::clamp((want - B.h) * rate, -5.5f, 2.6f); B.h += d * dt;
    nodes_[size_t(B.node)] = glm::translate(mat4(1), vec3(0, B.h, 0));
  }
  target_ = follow(target_, hitPos_, 20, dt); float toHit = float(now_ - hitAt_) < .75f && hitPower_ >= 1 ? 1.f : 0.f; aim_ = follow(aim_, toHit, toHit > aim_ ? 26.f : 5.f, dt);
  s.beams.clear(); s.glows.clear(); s.lines.clear(); s.sheets.clear(); int row = 0; float bar = std::floor(b / 4); for (int k = 8; k < 40; k++) s.u[k] = vec4(0);
  float best[8] = {}; auto land = [&](int k, vec3 p, vec3 d, float r, vec3 c) { float h = std::sqrt(d.x * d.x + d.z * d.z); s.u[k * 2 + 8] = vec4(p.x, p.z, r, std::min(2.6f, 1 / std::max(.2f, -d.y))); s.u[k * 2 + 9] = vec4(c, h > .01f ? std::atan2(d.z, d.x) : 0); };
  for (auto& h : heads_) {
    int i = row++; float x = h.up && h.bar < 0 && h.slot > 7 ? (h.at.x < 0 ? -1.f : 1.f) : (float(h.slot % 8) - 3.5f) / 3.5f, k = float(h.bar < 0 ? 4 : h.bar), side = h.slot & 1 ? 1.f : -1.f, pan = 0, tilt = .25f, on = 1;     // pan: lean to the side, tilt: towards the camera; radians from straight down (or up)
    switch (c_.look) {
      case 0: pan = x * .35f + .12f * std::sin(b * kTau / 32 + k); tilt = .30f + .22f * std::sin(b * kTau / 24 + x * 2); on = std::max(0.f, std::sin(b * kTau / 16 + float(i) * 2.4f)); break;                       // slow breathing
      case 1: pan = .55f * std::sin(b * kTau / 16 + k * .8f) + x * .25f; tilt = .15f + .30f * std::cos(b * kTau / 16 + k); on = float((int(b) + h.slot + h.bar) % 4 < 2); break;                                    // parallel sweeps
      case 2: { float w = 1 - saturate(b / len(sec_)); pan = x * (.10f + .9f * w); tilt = .55f - .5f * w; break; }                                                                                                       // the fan closes while the tension grows
      case 3: pan = side * (.35f + .25f * std::sin(b * kTau / 8)) + x * .2f; tilt = .1f + .35f * float(int(b) + h.bar & 1); on = float((int(b * 2) + h.slot) % 2 == 0 || b < 4); break;                              // crossing, on and off in turn
      case 4: { float t = std::floor(b * .5f); pan = (hash(t * 3.1f + float(i)) - .5f) * 1.7f; tilt = -.2f + hash(t * 5.7f + float(i) * 1.9f) * .9f; on = float(hash(std::floor(b * 2) + float(i) * 3.3f) < .6f); break; }   // every two beats a new place
      case 5: pan = 0; tilt = 0; on = float((int(b * 2) + h.slot * 3 + h.bar * 2) % 8 < 3); break;                                                                                                                      // columns
      case 6: { float a = b * kTau / 8 + float(h.slot) * kTau / 8 + k * .8f; pan = .55f * std::cos(a) + x * .1f; tilt = .2f + .45f * std::sin(a); break; }                                                             // circles
      case 7: pan = -x * .75f; tilt = .30f + .1f * std::sin(b * kTau / 2); on = float((int(b * 2) + h.bar) % 2 == 0); break;                                                                                            // cage
      default: on = 0;                                                                                                                                                                                                   // KO: one lamp for the one on the floor
    }
    if (h.bar == 0 && c_.look != 8 && !h.up) tilt += .42f + .10f * std::sin(b * kTau / 16 + x * 3);      // the front truss paints the floor between the fighters and the crowd
    float sx = std::sin(pan), cx = std::cos(pan); vec3 d = h.up ? vec3(sx, cx * std::cos(tilt), cx * std::sin(tilt) * .9f) : vec3(sx, -cx * std::cos(tilt), cx * std::sin(tilt)); vec3 at = h.at; if (h.bar >= 0) at.y += bars_[size_t(h.bar)].h;
    if (h.bar < 0 && h.slot > 7) { d = glm::normalize(vec3(-x * (.45f + .3f * std::sin(b * kTau / 16)), .85f, -.5f)); }
    vec3 to = glm::normalize(target_ - at); if (c_.look == 8) { on = h.bar == 0 && (h.slot == 3 || h.slot == 4) ? 1.f : 0.f; d = to; } else if (aim_ > .01f && !still) d = glm::normalize(mix(d, to, aim_));
    float turn = 1 - std::exp(-(aim_ > .3f ? 20.f : 9.f) * dt); if (!still || h.dir.y == 0) h.dir = glm::normalize(h.dir + (d - h.dir) * turn);
    if (aim_ > .3f) on = 1; if (!full_) on = .25f + .75f * on; float want = beamsOn_ * on * (1 + .35f * c_.pulse * kick_); h.level = follow(h.level, want, full_ ? 40.f : 3.2f, dt);
    // yaw of the yoke, then pitch of the lens unit
    float yaw = std::atan2(h.dir.x, h.dir.z), pitch = std::acos(std::clamp(-h.dir.y, -1.f, 1.f)); mat4 up = h.bar >= 0 ? nodes_[size_t(bars_[size_t(h.bar)].node)] : mat4(1), Y = up * about(h.at, vec3(0, 1, 0), yaw);
    if (h.yoke >= 0) nodes_[size_t(h.yoke)] = Y; nodes_[size_t(h.node)] = Y * about(h.at, vec3(1, 0, 0), -pitch);
    if (h.level < .01f) continue; vec3 lens = at + h.dir * .19f, col = (h.slot % 3 == 1 ? mix(beam_, kCold, .5f) : beam_) * h.level;
    s.beams.push_back({vec4(lens, .085f), vec4(h.dir, h.up ? 13.f : 12.f), vec4(col * (c_.look == 8 ? 3.4f : full_ ? 4.2f : 2.0f), c_.look == 0 ? .060f : .030f), vec4(hash(float(i)), 0, 0, 0)});
    if (h.dir.y < -.3f) { float t = -lens.y / h.dir.y; vec3 p = lens + h.dir * t; float w = h.level * (1 - smooth((t - 6) / 7)); if (p.z > -3.55f && p.z < 5 && std::fabs(p.x) < 9 && w > .02f) { int k = 0; for (int q = 1; q < 8; q++) if (best[q] < best[k]) k = q; if (w > best[k]) { best[k] = w; float r = .30f + t * (c_.look == 0 ? .080f : .052f); land(k, p, h.dir, r, col * ((full_ ? 1.5f : .85f) * w / h.level / (1 + r))); } } }      // where it meets the floor of the fight
    s.glows.push_back({vec4(lens, .32f), vec4(h.dir, 0), vec4(col * 5.f, 0), vec4(0)});
  }
  // cold smoke: eight jets from the edge of the stage on the first beat of a drop, and for the winner
  { float t = float(sec_ == Drop || sec_ == Drop2 || sec_ == Peak || sec_ == Peak2 ? b : sec_ == Ko ? b - 9 : 99) / kBeats; if (sec_ == Drop2 && b >= 16) t = (b - 16) / kBeats; float on = t < 0 ? 0 : smooth(t / (full_ ? .05f : .5f)) * std::exp(-std::max(0.f, t - .55f) / .45f); if (on > .01f && t < 4) for (int k = 0; k < 8; k++) { float x = (float(k) - 3.5f) * 2.7f; s.beams.push_back({vec4(x, .55f, -16.2f, .10f), vec4(glm::normalize(vec3(.04f * std::sin(float(k) * 2.f + t * 9), 1, .10f)), 1.5f + 5.5f * smooth(t / .45f)), vec4(kCold * (on * (full_ ? 6.5f : 2.2f)), .085f), vec4(1, 0, 0, 0)}); } }
  // lasers: a fan of lines, and sheets that cut the haze
  // 0: over the desk, 1 2: beside the stage, 3 4: on the pillars, their fans lie flat over the crowd between the fighters and the wall
  if (lasersOn_ > .02f) for (size_t l = 0; l < lasers_.size(); l++) {
    auto& L = lasers_[l]; bool flat = l > 2; const vec3 tint = flat ? hue2_ : hue_; float side = l & 1 ? 1.f : -1.f; int n = l == 0 ? 13 : flat ? 7 : 7; float spread = l == 0 ? .85f : flat ? .34f : .42f, a = l == 0 ? .16f * std::sin(b * kTau / 16) : flat ? -.05f + .13f * std::sin(b * kTau / 16 + float(l) * 1.6f) : 0.f, roll = l == 0 ? .35f * std::sin(b * kTau / 32) : flat ? .10f * side * std::sin(b * kTau / 12) : b * kTau / 32 * side;
    vec3 f = L.second, r = glm::normalize(glm::cross(vec3(0, 1, 0), f)), up = glm::cross(f, r), u = r * std::cos(roll) + up * std::sin(roll), v = glm::cross(f, u); if (flat) u = glm::normalize(u + f * (.25f * std::sin(b * kTau / 8 + float(l))));
    for (int k = 0; k < n; k++) {
      float x = (float(k) / float(n - 1) - .5f) * 2, on = !full_ || l ? 1.f : float((k + int(b * 4)) % 4 != 0); if (full_ && flat) on = float((k + int(b * 2)) % 3 != 0) * .8f + .2f; vec3 d = glm::normalize(f + u * (x * spread) + v * (a + (l == 0 ? .10f : flat ? .03f : .22f) * std::sin(b * kTau / 8 + x * 3)));
      float far = 42; const vec3 lo(-18, -1.1f, -23.9f), hi(18, 12.4f, 11.9f); for (int q = 0; q < 3; q++) if (std::fabs(d[q]) > 1e-4f) far = std::min(far, ((d[q] > 0 ? hi[q] : lo[q]) - L.first[q]) / d[q]);
      vec3 end = L.first + d * far; s.lines.push_back({vec4(L.first, .014f), vec4(d, far), vec4(tint * ((full_ ? 9.f : 3.2f) * lasersOn_ * on), 0), vec4(0)}); if (end.z < 1 && k % 2 == 0) s.glows.push_back({vec4(end - d * .1f, .30f), vec4(glm::normalize(vec3(0, 2, 8) - end), 1), vec4(tint * (3.f * lasersOn_ * on), 0), vec4(0)});
    }
    if (flat) for (int k = 0; k < 2; k++) {      // two rays of each pillar draw dots on the floor behind the fighters
      vec3 to(-side * (3.7f - 4.6f * float(k)) + 1.1f * std::sin(b * kTau / 24 + float(k) * .8f), 0, -2.55f + .75f * std::sin(b * kTau / 16 + float(k) * .9f + float(l))), d = to - L.first; float far = glm::length(d); d /= far;
      s.lines.push_back({vec4(L.first, .009f), vec4(d, far), vec4(tint * ((full_ ? 4.5f : 3.f) * lasersOn_), 0), vec4(0)}); land(8 + int(l - 3) * 4 + k, to, d, .055f, tint * ((full_ ? 26.f : 12.f * still_) * lasersOn_)); s.glows.push_back({vec4(to + vec3(0, .02f, 0), .22f), vec4(glm::normalize(vec3(-to.x * .3f, 1.2f, 6)), 1), vec4(tint * (3.2f * lasersOn_), 0), vec4(0)});
    }
    s.glows.push_back({vec4(L.first + f * .22f, .5f), vec4(f, 1), vec4(tint * 7.f * lasersOn_, 0), vec4(0)});
  }
  if (sheetsOn_ > .02f && !lasers_.empty()) for (int k = 0; k < 2; k++) { auto& L = lasers_[0]; float t = (k ? -.05f : .10f) + .10f * std::sin(b * kTau / 32 + float(k) * 2); vec3 d = glm::normalize(vec3(0, t - .10f, 1)); s.sheets.push_back({vec4(L.first, 34), vec4(d, .72f), vec4(hue_ * ((full_ ? 1.3f : .55f) * sheetsOn_), 0), vec4(std::sin(b * kTau / 24 + float(k)) * .25f, float(k), 0, 0)}); }
  sticks_ = s.lines.size();
  if (!full_) { for (auto& q : s.beams) q.color = vec4(vec3(q.color) * (.46f * low() * still_), q.color.w); for (auto& q : s.lines) q.color = vec4(vec3(q.color) * (.30f * low() * still_), q.color.w); for (auto& q : s.sheets) q.color = vec4(vec3(q.color) * (.6f * low()), q.color.w); for (auto& q : s.glows) q.color = vec4(vec3(q.color) * (.35f * low() * still_), q.color.w); }
  for (auto& p : panels_) if (p.level > .01f) { vec3 at = p.at; if (p.bar >= 0) at.y += bars_[size_t(p.bar)].h; s.glows.push_back({vec4(at + p.dir * .1f, .55f + .55f * std::max(p.size.x, p.size.y)), vec4(p.dir, 2), vec4(kCold * ((full_ ? 5.5f : 3.2f) * p.level), 0), vec4(0)}); }
}

// --------------------------------------------------------------------- crowd
// 1 for a place that the camera sees right behind the two fighters, 0 well beside them.
float Show::behind(vec3 p) const { float t = eye_.z > 1 && p.z < -1 ? eye_.z / (eye_.z - p.z) : 0, x = eye_.x + (p.x - eye_.x) * t; return t > 0 ? 1 - smooth((std::fabs(x - pool_) - wide_ - .9f) / 1.2f) : 0; }
void Show::crowd(float b, float dt) {
  float since = float(now_ - hitAt_); f_.things.clear(); auto put = [&](int kind, const mat4& m, Rows& last, bool fresh, const Mob& o) { LifeThing t{}; t.now = rows(m); t.prev = fresh ? t.now : last; last = t.now; t.pos = vec3(m[3]); t.kind = uint32_t(kind); t.tint = o.tint; t.lights[0] = 1; t.lights[1] = (kinds_[size_t(o.kind)].weight < 0 ? .62f : 1.f) * (.055f + .06f * energy_ + .06f * kick_) * (.75f - .45f * behind(o.at)); if (!full_) t.lights[1] *= .5f * still_; t.lights[2] = t.lights[3] = 1; f_.things.push_back(t); };
  for (auto& m : mobs_) {
    auto& K = kinds_[size_t(m.kind)]; float x = b + m.phase, h = 0, pitch = 0, roll = 0, twist = 0, e = energy_ * m.amp;
    if (m.style == 0) { float q = fr(x); h = .30f * e * 4 * q * (1 - q); pitch = -.08f * e * std::sin(q * kTau); }                          // jumps, lands on the beat
    else if (m.style == 1) { float q = std::cos(x * kTau); h = .045f * e * (1 - q); pitch = .13f * e * q; }                                // nods with the whole body
    else if (m.style == 2) { float q = std::sin(x * kPi); roll = .16f * e * q; h = .05f * e * std::fabs(q); }                              // from foot to foot
    else if (m.style == 4) { float q = std::sin(x * kPi * .5f); twist = .55f * e * q; h = .05f * e * std::fabs(std::cos(x * kPi)); roll = .05f * e * std::cos(x * kPi * .5f); }      // turns the hips, one swing in four beats
    else if (m.style == 5) { float q = std::floor(x), k = smooth(fr(x) / .22f); auto to = [&](float i) { return hash(i * 1.7f + m.hands * 91) - .5f; }; twist = e * .8f * glm::mix(to(q - 1), to(q), k); roll = e * .20f * glm::mix(to(q + 40), to(q + 41), k); h = -.05f * e * (1 - k); }      // the robot dance: snaps into a new pose on the beat and freezes
    else if (m.style == 6) { float q = fr(x * 2); h = .11f * e * 4 * q * (1 - q); roll = .09f * e * std::sin(x * kPi); pitch = .05f * e * std::sin(x * kPi * .25f); }                 // small quick hops, two to a beat
    else { float q = std::sin(x * kPi * .5f); pitch = .06f * e * std::cos(x * kTau * .5f); roll = .05f * e * q; }                          // the heavy ones take their time
    pitch += .03f * std::sin(float(now_) * .7f + m.phase * 40);                                                                            // nobody is ever quite still
    if (hitPower_ >= 1) { float ring = since * 15 - glm::distance(m.at, vec3(hitPos_.x, m.at.y, 0)); if (ring > 0 && ring < 7) pitch -= .30f * std::exp(-ring * .55f) * smooth(ring * 2) * std::min(1.2f, hitPower_) * std::cos(m.yaw); }     // a heavy blow runs through them as a wave
    mat4 M = glm::translate(mat4(1), m.at + vec3(0, h, 0)) * glm::rotate(mat4(1), m.yaw + twist, vec3(0, 1, 0)) * glm::rotate(mat4(1), pitch, vec3(1, 0, 0)) * glm::rotate(mat4(1), roll, vec3(0, 0, 1)) * glm::scale(mat4(1), vec3(m.size));
    put(K.body, M, m.last[0], m.fresh, m);
    if (K.arm >= 0) { bool stick = m.hands > .93f && m.style < 3; float up = stick ? .75f + .25f * saturate(energy_) : saturate((hands_ - m.hands * .85f) * 5), pump = std::sin((x - .12f) * kTau) * energy_; float a = -.35f * energy_ - (kPi - .45f) * up + (.22f + .20f * up) * pump * std::min(1.f, m.amp); mat4 A = M * glm::translate(mat4(1), vec3(0, K.shoulder, 0)) * glm::rotate(mat4(1), .16f * energy_ * std::sin(x * (m.style & 1 ? kPi : kPi * .5f) + m.hands * 9), vec3(0, 0, 1)) * glm::rotate(mat4(1), a, vec3(1, 0, 0)) * glm::rotate(mat4(1), kPi, vec3(1, 0, 0)); put(K.arm, A, m.last[1], m.fresh, m);
      if (stick && m.at.z < -4.2f) { vec3 p = vec3(A * vec4(.32f, .62f * K.shoulder, .1f, 1)), d = glm::normalize(vec3(A * vec4(.25f * std::sin(b * kPi * .5f + m.phase * 60), 1, .15f, 0))); s_.lines.push_back({vec4(p, .022f), vec4(d, .62f * m.size), vec4(mix(hue2_, kWhite, .25f) * (full_ ? 5.f : 1.5f * still_), 0), vec4(1, 0, 0, 0)}); } }
    m.fresh = false;
  }
  (void)dt;
}
// The machine behind the desk, and the cones.
void Show::deck(float b) {
  auto at = [&](const char* n) { return node(n); }; int t = at("dj_torso"); auto& N = life_->nodes_; auto piv = [&](int i) { return v3(N[size_t(i)].pivot); };
  for (size_t k = 0; k < cones_.size(); k++) { bool side = k > 1; float q = k & 1 && !side ? .35f * std::sin(float(now_) * 170) * energy_ * (.4f + .6f * (1 - kick_)) : 0; nodes_[size_t(cones_[k].first)] = glm::translate(mat4(1), cones_[k].second * (kick_ + q * .25f - (side ? .35f * kick_ * std::sin(fr(b) * kPi) + .22f * energy_ * fr(b) * fr(b) : 0))); }
  if (t < 0) return; float e = energy_, s2 = std::sin(b * kPi), nod = std::cos(b * kTau); nodes_[size_t(t)] = about(piv(t), vec3(1, 0, 0), .05f + .06f * e * nod) * about(piv(t), vec3(0, 1, 0), .16f * std::sin(b * kTau / 16) + .05f * s2);
  if (int h = at("dj_head"); h >= 0) nodes_[size_t(h)] = nodes_[size_t(t)] * about(piv(h), vec3(1, 0, 0), .10f + .20f * e * nod) * about(piv(h), vec3(0, 1, 0), .5f * std::sin(b * kTau / 32));
  static const char* a[4] = {"dj_a", "dj_b", "dj_c", "dj_d"};
  for (int k = 0; k < 4; k++) { char n[12]; snprintf(n, sizeof n, "%s1", a[k]); int i = at(n); snprintf(n, sizeof n, "%s2", a[k]); int j = at(n); if (i < 0 || j < 0) continue; float side = k & 1 ? 1.f : -1.f, w = b * kTau / (k < 2 ? 4 : 2) + float(k) * 1.9f, up = k == 0 || (k == 1 && hands_ > .55f) ? saturate(hands_ * 1.6f - .2f) : 0;
    mat4 A = nodes_[size_t(t)] * about(piv(i), vec3(1, 0, 0), .14f * std::sin(w) - 2.0f * up + .12f * up * nod) * about(piv(i), vec3(0, 1, 0), side * .14f * std::cos(w * .5f)); nodes_[size_t(i)] = A; nodes_[size_t(j)] = A * about(piv(j), vec3(1, 0, 0), .16f * std::sin(w * 2 + 1) - .5f * up) * about(piv(j), vec3(0, 1, 0), side * .22f * std::sin(w)); }
}
void Show::wall(float b) {
  float since = float(now_ - hitAt_), soft = full_ ? 0.f : 1.f;
  s_.u[0] = vec4(b, float(sec_), energy_, kick_ * (full_ ? 1.f : .25f)); s_.u[1] = vec4(float(c_.led), ledOn_ * (full_ ? 1.f : .30f * low() * still_), soft, b / len(sec_)); s_.u[2] = vec4(ledA_, 0); s_.u[3] = vec4(ledB_, 0);
  s_.u[4] = vec4(hitPos_.x, hitPos_.y, since, dim_ && !full_ ? 0.f : hitPower_ >= 1 ? hitPower_ : hitPower_ * .4f); s_.u[5] = vec4(float(c_.tube), full_ ? 1.f : .8f, lit_, float(now_)); { auto six = [](float x) { return std::round(63 * std::sqrt(saturate(x))); }; vec3 e = hue2_ * (full_ ? .95f : low()); s_.u[6] = vec4(six(e.x) * 4096 + six(e.y) * 64 + six(e.z), full_ ? 1.85f : 1.75f * low(), pool_, wide_); s_.sway = vec3(.8f * std::sin((total_ + b) * kTau / 24), 0, .35f * std::sin((total_ + b) * kTau / 40)); } // light from the wall behind the crowd, and the laser that wanders over the armour
  float back = 0; for (auto& p : panels_) back += p.level; back /= std::max(1.f, float(panels_.size())); s_.u[7] = vec4(hue2_ * ((full_ ? .25f + 1.1f * kick_ : .30f * low()) * std::min(1.f, energy_ + .3f)) + kCold * (back * (full_ ? 5.f : .8f * low())), 1.25f + .95f * std::sin(b * kTau / 12)); s_.u[2].w = .22f * std::sin(b * kTau / 20); s_.u[40] = vec4(wash_, full_ ? .22f : .17f * (.5f + .5f * still_)); s_.u[3].w = lasersOn_ * (full_ ? 1.f : .22f * still_);
}

void Show::update(const LifeFrame* base, const FightFrame& f, float dt, FrameInput& io) {
  if (!on_ || !base) return; dt = std::min(dt, .1f); now_ += double(dt); sinceClock_ += dt; sinceSection_ += dt;
  if (!driven_ || sinceClock_ > .25f) { beat_ += dt * kBeats; while (beat_ >= len(sec_)) { total_ += len(sec_); beat_ -= len(sec_); sec_ = next(sec_); } }        // nobody plays music: count
  for (auto& e : f.events) {
    if (e.type != FightEvent::Hit && e.type != FightEvent::Slam && e.type != FightEvent::Ko && e.type != FightEvent::Clash) continue; bool ko = e.type == FightEvent::Ko, sig = e.type == FightEvent::Hit && e.act == Signature, heavy = e.strength >= 1;
    if (heavy || now_ - hitAt_ > .5) { hitAt_ = now_; hitPower_ = sig ? 1.6f : e.strength; hitPos_ = e.pos; if (ko) hitPos_ = vec3(f.bot(e.side).x, .5f, 0); }
    if (heavy && (now_ - (bursts_.empty() ? -9 : bursts_.back().t) > .12 || ko) && gate(.5)) bursts_.push_back({now_, ko ? 1.f : sig ? 1.f : .85f, sig ? 3 : 1, true});
  }
  { float a = f.bot(0).x, c = f.bot(1).x; pool_ = follow(pool_, (a + c) * .5f, 6, dt); wide_ = follow(wide_, std::fabs(a - c) * .5f, 6, dt); }
  // Soft lights: when the camera swings round, bright lines rush through the picture and flicker as well. They step back until it rests.
  { vec3 l = glm::normalize(io.camera.target - io.camera.eye); float w = dt > 0 && glm::length(look_) > .5f && !io.camera.cut ? glm::length(l - look_) / dt : 0; look_ = l; float want = 1 / (1 + w * w * 14); still_ = follow(still_, want, want < still_ ? 30.f : 2.5f, dt); }
  float b = beat_; bool changed = was_ != sec_; if (changed) sinceSection_ = 0;
  eye_ = io.camera.eye; f_ = *base; nodes_.assign(life_->nodes_.size(), mat4(1));
  cue(b, dt); kick_ = c_.pulse > 0 ? c_.pulse * std::exp(-fr(b) * 3.6f) : 0; flashes(b, dt); was_ = sec_; rig(b, dt, s_); crowd(b, dt); deck(b); wall(b);
  // parts hang on their truss: panels too
  for (size_t i = 0; i < nodes_.size(); i++) if (int p = life_->nodes_[i].parent; p >= 0 && !strncmp(life_->nodes_[i].name, "strobe_", 7)) nodes_[i] = nodes_[size_t(p)];
  f_.nodes.resize(nodes_.size() + 1); f_.nodes[0] = rows(mat4(1)); for (size_t i = 0; i < nodes_.size(); i++) f_.nodes[i + 1] = rows(nodes_[i]); f_.prevNodes = prev_.size() == f_.nodes.size() ? prev_ : f_.nodes; prev_ = f_.nodes;
  for (auto& p : panels_) f_.gains[size_t(p.channel)] = p.level; if (int e = life_->channel("dj_eye"); e > 0) f_.gains[size_t(e)] = .10f + .12f * kick_ + .5f * lit_;
  // ---- light of the hall: four groups (back wall, trusses, left, right)
  float back = 0, top = 0, l = 0, r = 0; int nb = 0, nt = 0; for (auto& p : panels_) { if (p.bar >= 0) { top += p.level; nt++; } else { back += p.level; nb++; } (p.at.x < 0 ? l : r) += p.level; } float n = std::max(1.f, float(panels_.size()) * .5f); back /= float(std::max(1, nb)); top /= float(std::max(1, nt)); l /= n; r /= n;
  float pulse = 1 + c_.pulse * kick_ * (full_ ? .9f : .10f), hall = full_ ? .32f : .23f * low(); if (full_ && c_.pulse > 0) pulse = .06f + 1.25f * c_.pulse * kick_; pulse *= .24f; vec3 g[4] = {back_ * pulse + kCold * (hall * back), top_ * pulse + kCold * (hall * top), side_ * pulse + kCold * (hall * .5f * l), side_ * pulse + kCold * (hall * .5f * r)};
  life_->stage(f_, g, 4);
  // ---- strobes as real lamps with hard shadows: from behind, and for a blow from the front
  int shot = int(b * 2); static const vec3 from[4] = {{-6.5f, 5.0f, -8.f}, {6.5f, 5.0f, -8.f}, {-2.5f, 6.4f, -8.5f}, {3.f, 6.4f, -8.5f}}; float amount = full_ ? 1.f : .5f * low();
  s_.lamp[0] = {from[l > r * 1.5f ? 0 : r > l * 1.5f ? 1 : shot & 3], kCold * ((full_ ? 2800.f : 1500.f) * amount * std::max(top, back))}; s_.lamp[1] = {vec3(hitPos_.x < 0 ? 4.4f : -4.4f, 5.6f, 5.4f), kWhite * (125 * amount * front_ + (full_ ? 110.f * std::max(0.f, lit_ - .4f) : 0.f))};
  s_.rim = (kCold * .5f + (back_ + top_) * .7f + vec3(full_ ? .25f : .45f) + hue2_ * (full_ ? .9f : .25f)) * rim_; s_.fog = vec3(.0006f, .0007f, .0009f) + (g[0] + g[1]) * (full_ ? .007f : .012f) + g[2] * .010f + wash_ * .0016f; io.dim *= key_;
  if (!full_) { float open = 0; for (auto& q : bursts_) if (q.big) open = std::max(open, swell(float(now_ - q.t))); for (auto& q : io.lights) { q.color *= .04f + .30f * open; float m = std::max({q.color.x, q.color.y, q.color.z}); if (m > 9) q.color *= 9 / m; } }      // sparks and flames of the blow itself: only together with a swell that the gate let through
  for (float x : {-1.f, 1.f}) io.lights.push_back({vec3(x * 9.2f, 3.6f, -15.6f), 8.f, hue2_ * (energy_ * (full_ ? 14.f + 60.f * kick_ : 12.f))});
  s_.calm = full_ ? 0.f : std::max(dt, 1e-4f); io.flash = 0; io.life = &f_; io.show = &s_;
}
}  // namespace kb
