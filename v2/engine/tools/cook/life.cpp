// life.json (ambient life of an arena) to the binary block at the end of a .kbe.
// Names become indices here, so the runtime never compares strings.
#include "cook.h"
#include "json.h"
#include "../../src/life/format.h"
#include "meshoptimizer.h"
#include <cmath>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <sstream>
using namespace kb::fmt;
namespace {
template <size_t N> void str(char (&d)[N], const std::string& s) { if (s.size() >= N) throw std::runtime_error("life.json: name too long: " + s); memset(d, 0, N); memcpy(d, s.data(), s.size()); }
struct Names {
  const char* what; std::map<std::string, int> id;
  int add(const std::string& n) { if (!id.emplace(n, int(id.size())).second) throw std::runtime_error(std::string("life.json: ") + what + " twice: " + n); return int(id.size()) - 1; }
  int get(const Json& j, int none = -1) const { std::string n = j.s(); if (n.empty()) return none; auto i = id.find(n); if (i == id.end()) throw std::runtime_error(std::string("life.json: no ") + what + " called " + n); return i->second; }
};
int word(const Json& j, std::initializer_list<const char*> w) { int k = 0; for (auto* q : w) { if (j.s() == q) return k; k++; } throw std::runtime_error("life.json: unknown word " + j.s()); }
}  // namespace

std::vector<uint8_t> cookLife(const std::string& file, const std::string& outStem, const std::string& outDir, const ModelOptions& opt) {
  std::ifstream i(file); std::stringstream ss; ss << i.rdbuf(); Json j = Json::parse(ss.str()); std::string in = std::filesystem::path(file).parent_path().string() + "/";
  LifeHeader H{}; H.magic = kLifeMagic; H.seed = uint32_t(j["seed"].n(1)); auto f = [](const Json& o, const char* k, double d = 0) { return float(o[k].n(d)); };
  j["wind"].vec(H.wind, 3); H.rain = f(j, "rain"); H.windowPeriod = f(j["windows"], "period", 90); H.windowLit = f(j["windows"], "lit", .8); H.skySpeed = f(j, "sky"); H.prewarm = f(j, "prewarm", 60); H.streetBelow = f(j["street"], "below", -1e9); j["street"]["color"].vec(H.street, 3);
  std::vector<LifeNode> nodes; std::vector<LifePath> paths; std::vector<LifePoint> points; std::vector<LifeChannel> chans; std::vector<LifeGroup> groups; std::vector<LifeSignal> signals;
  std::vector<LifeStop> stops; std::vector<LifeLane> lanes; std::vector<LifeKind> kinds; std::vector<uint32_t> refs, tints; std::vector<LifeVent> vents; std::vector<LifeEvent> events;
  Names nn{"node", {}}, pn{"path", {}}, cn{"channel", {}}, sn{"signal", {}}, kn{"kind", {}}, en{"event", {}};
  auto event = [&](const Json& q) { std::string n = q.s(); if (n.empty()) return -1; if (auto k = en.id.find(n); k != en.id.end()) return k->second; LifeEvent e; str(e.name, n); events.push_back(e); return en.add(n); };
  for (auto& q : j["paths"].arr) { pn.add(q["name"].s()); LifePath p{uint32_t(points.size()), uint32_t(q["points"].size()), f(q, "speed", 5), uint32_t(q["face"].n(0))}; for (auto& v : q["points"].arr) { LifePoint o; v.vec(o.p, 3); points.push_back(o); } paths.push_back(p); }
  for (auto& q : j["nodes"].arr) {
    LifeNode n{}; str(n.name, q["name"].s()); n.parent = nn.get(q["parent"]); nn.add(q["name"].s()); n.kind = uint32_t(word(q["kind"], {"fixed", "spin", "level", "swing", "travel", "track"}));
    q["pivot"].vec(n.pivot, 3); n.axis[1] = 1; q["axis"].vec(n.axis, 3); n.period = f(q, "period", 1); n.amp = f(q, "amp"); n.phase = f(q, "phase"); n.path = pn.get(q["path"]); if (q["gap"].size() == 2) { n.gapMin = float(q["gap"][0].n()); n.gapMax = float(q["gap"][1].n()); }
    n.event = event(q["event"]); n.eventAt = f(q, "eventAt"); if (n.kind == NodeTravel && n.path < 0) throw std::runtime_error("life.json: travel node without path"); nodes.push_back(n);
  }
  if (nodes.size() > 255) throw std::runtime_error("life.json: more than 255 nodes");
  for (auto& q : j["channels"].arr) {
    LifeChannel c{}; str(c.name, q["name"].s()); c.parent = cn.get(q["parent"]); cn.add(q["name"].s()); c.script = uint32_t(word(q["script"], {"steady", "hum", "neon", "tube", "blink", "chase", "write", "screen", "track"}));
    c.level = f(q, "level", 1); c.hum = f(q, "hum"); c.humHz = f(q, "humHz", .4); c.phase = f(q, "phase"); c.every = f(q, "every"); c.dark = f(q, "dark", 5); c.stutter = f(q, "stutter"); c.period = f(q, "period", 1); c.duty = f(q, "duty", .5);
    c.index = uint32_t(q["index"].n(0)); c.count = uint32_t(q["count"].n(1)); c.flags = q["big"].n(0) > 0; c.event = event(q["event"]); q["pos"].vec(c.pos, 3); chans.push_back(c);
  }
  if (chans.empty() || chans[0].script != ScriptSteady || chans.size() > 255) throw std::runtime_error("life.json: 1 to 255 channels, the first one steady");
  for (auto& q : j["groups"].arr) {
    LifeGroup g{}; str(g.name, q["name"].s()); g.channel = cn.get(q["channel"]); g.point = int(q["point"].n(-1)); q["color"].vec(g.color, 3); g.scale = f(q, "scale", 1); q["dir"].vec(g.dir, 3); g.cosine = q.has("angle") ? std::cos(f(q, "angle") * .01745329f) : 2;
    for (int k = 0; k < 4; k++) g.slot[k] = q["slot"].size() > size_t(k) ? int(q["slot"][k].n(-1)) : -1; groups.push_back(g);
  }
  if (groups.size() > 8) throw std::runtime_error("life.json: at most 8 light groups");
  for (auto& q : j["signals"].arr) { sn.add(q["name"].s()); signals.push_back({f(q, "cycle", 30), f(q, "offset"), f(q, "green", 14), f(q, "amber", 2.5), event(q["event"]), uint32_t(cn.get(q["main"], 0)), uint32_t(cn.get(q["side"], 0)), 0}); }
  for (auto& q : j["kinds"].arr) {
    LifeKind k{}; kn.add(q["name"].s()); str(k.module, q["module"].s()); k.length = f(q, "length", 4); k.radius = f(q, "radius", 3); k.speed = f(q, "speed", 1); k.weight = f(q, "weight", 1); k.lights = uint32_t(q["lights"].n(0)); k.tintFirst = uint32_t(tints.size()); k.tintCount = uint32_t(q["tints"].size());
    for (auto& t : q["tints"].arr) { float c[3] = {1, 1, 1}; t.vec(c, 3); uint32_t w = 0xff000000u; for (int b = 0; b < 3; b++) w |= uint32_t(std::lround(std::min(1.f, std::max(0.f, c[b])) * 255)) << (8 * b); tints.push_back(w); } kinds.push_back(k);
  }
  for (auto& q : j["lanes"].arr) {
    LifeLane l{}; q["from"].vec(l.a, 3); q["to"].vec(l.b, 3); l.speed = f(q, "speed", 10); l.gap = f(q, "gap", 12); l.wander = f(q, "wander"); l.spread = f(q, "spread", .1); l.walk = uint32_t(q["walk"].n(0)); l.fade = f(q, "fade", 10);
    l.kindFirst = uint32_t(refs.size()); for (auto& k : q["kinds"].arr) refs.push_back(uint32_t(kn.get(k))); l.kindCount = uint32_t(refs.size()) - l.kindFirst; if (!l.kindCount) throw std::runtime_error("life.json: lane without kinds");
    l.stopFirst = uint32_t(stops.size()); for (auto& s : q["stops"].arr) stops.push_back({f(s, "at"), sn.get(s["signal"]), uint32_t(s["side"].n(0)), 0}); l.stopCount = uint32_t(stops.size()) - l.stopFirst; lanes.push_back(l);
  }
  for (auto& q : j["vents"].arr) { LifeVent v{}; q["pos"].vec(v.pos, 3); v.size = f(q, "size", 1); v.height = f(q, "height", 2.4); v.rate = f(q, "rate", 22); v.opacity = f(q, "opacity", .16); v.phase = f(q, "phase"); vents.push_back(v); }
  if (vents.size() > 8) throw std::runtime_error("life.json: at most 8 vents");

  std::vector<uint16_t> sh; auto& S = j["shares"]; H.shareScale = f(S, "scale");
  if (S.has("map")) { basisu::image e; if (!cook::load(in + S["map"].s(), e)) throw std::runtime_error("cannot read " + S["map"].s()); str(H.shareFile, outStem + "_share.ktx2"); cook::writeLdr(outDir + H.shareFile, cook::mipsColor(e, false, 4096), Data, opt.tex); }
  if (S.has("probes")) { std::ifstream b(in + S["probes"].s(), std::ios::binary); std::vector<char> raw((std::istreambuf_iterator<char>(b)), {}); if (raw.empty()) throw std::runtime_error("cannot read " + S["probes"].s()); auto* v = (const float*)raw.data(); sh.resize(raw.size() / 4); for (size_t k = 0; k < sh.size(); k++) sh[k] = meshopt_quantizeHalf(v[k]); }   // [group][z][y][x][1, x, y, z]

  std::vector<LifeTrack> tracks; std::vector<LifeKey> keys;      // "tracks": [{node | channel, period, phase, keys: [[t, x, y, z, angle, ease, event]]}]; a channel has keys [t, gain, ease, event]
  for (auto& q : j["tracks"].arr) {
    LifeTrack k{}; k.channel = q.has("channel"); k.target = k.channel ? cn.get(q["channel"]) : nn.get(q["node"]); k.first = uint32_t(keys.size()); k.count = uint32_t(q["keys"].size()); k.period = f(q, "period", 1); k.phase = f(q, "phase"); if (!k.count) throw std::runtime_error("life.json: track without keys");
    if (k.channel ? chans[size_t(k.target)].script != ScriptTrack : nodes[size_t(k.target)].kind != NodeTrack) throw std::runtime_error("life.json: a track needs a node or channel of kind track");
    for (auto& v : q["keys"].arr) { auto g = [&](size_t c, double d) { return v.size() > c ? float(v[c].n(d)) : float(d); }; LifeKey e{}; size_t x = k.channel ? 2 : 5; e.t = g(0, 0); e.p[0] = g(1, 0); if (!k.channel) { e.p[1] = g(2, 0); e.p[2] = g(3, 0); e.a = g(4, 0); } e.ease = uint32_t(g(x, 1)); e.event = v.size() > x + 1 ? event(v[x + 1]) : -1; if (keys.size() > k.first && e.t < keys.back().t) throw std::runtime_error("life.json: keys out of order"); keys.push_back(e); }
    tracks.push_back(k);
  }
  std::vector<uint8_t> o(sizeof H);
  auto put = [&](LifeSection& s, auto& v) { while (o.size() % 16) o.push_back(0); s = {uint32_t(o.size()), uint32_t(v.size())}; auto* p = (const uint8_t*)v.data(); o.insert(o.end(), p, p + v.size() * sizeof(v[0])); };
  for (auto& q : j["reacts"].arr) event(q["event"]);      // named before the table is written
  put(H.nodes, nodes); put(H.paths, paths); put(H.points, points); put(H.channels, chans); put(H.groups, groups); put(H.signals, signals); put(H.stops, stops); put(H.lanes, lanes); put(H.kinds, kinds); put(H.kindRefs, refs); put(H.tints, tints); put(H.vents, vents); put(H.events, events); put(H.shareSh, sh);
  if (j.has("reacts") || j.has("litter") || j.has("sun") || j.has("fogSun")) {      // later additions, see LifeExt
    LifeExt X{}; std::vector<LifeReact> re; std::vector<LifeLitter> li; X.sunChannel = cn.get(j["sun"]); X.gust = f(j, "gust", .5); X.moving = f(j, "moving", -1); X.fogSunPower = f(j, "fogSunPower", 8); j["fogSun"].vec(X.fogSun, 3); j["floorMap"].vec(X.floorMap, 4);
    for (auto& q : j["reacts"].arr) { LifeReact r{}; r.on = uint32_t(word(q["on"], {"hit", "slam", "land", "ko", "start", "victory", "seen", "seen2"})); r.what = uint32_t(word(q["what"], {"swing", "go", "dip", "gust", "hold", "hop", "pose", "watch"})); r.target = r.what < 2 || r.what >= 5 ? nn.get(q["target"]) : r.what == 2 ? cn.get(q["target"]) : 0; r.least = f(q, "least"); r.amount = f(q, "amount", 1); r.seconds = f(q, "seconds", 3); r.chance = f(q, "chance", 1); if (r.what == 7) if (int e = event(q["event"]); e >= 0) r.chance = float(2 + e); r.delay = f(q, "delay"); re.push_back(r); }
    if (j.has("litter")) { auto& q = j["litter"]; LifeLitter l{}; l.count = uint32_t(q["count"].n(300)); l.motes = uint32_t(q["motes"].n(0)); q["area"].vec(l.area, 4); for (size_t k = 0; k < 2 && k < q["trees"].size(); k++) q["trees"][k].vec(l.tree[k], 4); l.size = f(q, "size", .045); l.windScale = f(q, "wind", 1); l.lying = f(q, "lying", .8); for (size_t k = 0; k < 6 && q["colors"].size(); k++) q["colors"][k % q["colors"].size()].vec(l.colors[k], 3); li.push_back(l); }
    put(X.reacts, re); put(X.litter, li); while (o.size() % 16) o.push_back(0); uint32_t tail[2] = {kLifeExt, uint32_t(o.size())}; o.insert(o.end(), (const uint8_t*)&X, (const uint8_t*)&X + sizeof X); o.insert(o.end(), (const uint8_t*)tail, (const uint8_t*)tail + 8);
  }
  if (!tracks.empty() || j.has("ride")) {
    LifeExt2 X{}; bool one = o.size() > 8 && *(const uint32_t*)&o[o.size() - 8] == kLifeExt; X.ext = one ? *(const uint32_t*)&o[o.size() - 4] : 0; for (size_t k = 0; k < 8; k++) X.ride[k] = j["ride"].size() > k && j["ride"][k].s() != "" ? nn.get(j["ride"][k]) : -1; X.heat = f(j, "heat"); X.rimChannel = cn.get(j["rimChannel"], 0); X.rimBase = f(j, "rimBase", 1);
    put(X.tracks, tracks); put(X.keys, keys); while (o.size() % 16) o.push_back(0); uint32_t tail[2] = {kLifeExt2, uint32_t(o.size())}; o.insert(o.end(), (const uint8_t*)&X, (const uint8_t*)&X + sizeof X); o.insert(o.end(), (const uint8_t*)tail, (const uint8_t*)tail + 8);
  }
  H.bytes = uint32_t(o.size()); memcpy(o.data(), &H, sizeof H);
  printf("life: %zu nodes, %zu channels, %zu light groups, %zu lanes, %zu kinds, %zu events, %.1f KB\n", nodes.size(), chans.size(), groups.size(), lanes.size(), kinds.size(), events.size(), double(o.size()) / 1024);
  return o;
}
