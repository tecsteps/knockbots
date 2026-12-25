// The browser's half of the victory moves: chance, what this player saw lately, ?victory=<move>, and the
// window event kb-victory {side, robot, move, mood, at: 'start'|'beat', beat, strength, seconds, beats}.
#pragma once
#include "anim/victory.h"
#include <emscripten.h>
namespace kb::anim::victory {
// list: "move:weight ..."; seed >= 0: the draw is given (online, screenshots) and memory plays no part. Same idea as ui/app/alive/brain.js.
// Closure renames plain property names, so everything that leaves this file has quoted ones.
EM_JS(int, js_victory_pick, (const char* robot, const char* list, int drawn), {
  const all = UTF8ToString(list).trim().split(' ').map((s) => s.split(':')).map((p) => [p[0], +p[1]]), q = new URLSearchParams(location.search), want = Module['victory'] || q.get('victory');
  const f = all.findIndex((p) => p[0] === want); if (f >= 0) return f; if (drawn >= 0 || q.has('shot')) return drawn;
  const key = 'knockbots2.victory', r = UTF8ToString(robot); let mem = {}; try { mem = JSON.parse(globalThis['localStorage'].getItem(key)) || {}; } catch (e) {}
  const m = mem[r] = mem[r] || { 'seen': {}, 'last': '' }, n = (k) => m['seen'][k] || 0, low = Math.min(...all.map((p) => n(p[0]))), open = all.filter((p) => p[1] > 0).length;
  const w = all.map((p) => (p[0] === m['last'] && open > 1 ? 0 : p[1] / Math.pow(1 + n(p[0]) - low, 2.6))); let x = Math.random() * w.reduce((a, b) => a + b, 0), i = -1;
  for (let k = 0; k < w.length; k++) if (w[k] > 0) { i = k; if ((x -= w[k]) < 0) break; }
  if (i < 0) return -1;
  m['last'] = all[i][0]; m['seen'][m['last']] = n(m['last']) + 1; try { globalThis['localStorage'].setItem(key, JSON.stringify(mem)); } catch (e) {} return i;
});
EM_JS(void, js_victory_cue, (int side, const char* robot, const char* move, const char* mood, int at, const char* beats, double seconds), {
  const all = UTF8ToString(beats).trim().split(' ').filter(Boolean).map((s) => s.split(':')).map((p) => ({ 'name': p[0], 'at': p[1] / 30, 'strength': +p[2] })), b = all[at];
  globalThis['dispatchEvent'](new CustomEvent('kb-victory', { 'detail': { 'side': side, 'robot': UTF8ToString(robot), 'move': UTF8ToString(move), 'mood': UTF8ToString(mood), 'at': b ? 'beat' : 'start', 'beat': b ? b['name'] : '', 'strength': b ? b['strength'] : 1, 'seconds': seconds, 'beats': all } }));
});
inline int pick(const std::string& robot, const std::vector<Move>& all, const std::vector<float>& w, bool shared, uint32_t seed) {
  std::string l; for (size_t i = 0; i < all.size(); i++) l += all[i].name + ":" + std::to_string(w[i]) + " "; return js_victory_pick(robot.c_str(), l.c_str(), shared ? draw(w, seed) : -1);
}
inline void cue(const std::string& robot, const Cue& c) { std::string l; for (auto& b : c.move->beats) l += b.name + ":" + std::to_string(b.frame) + ":" + std::to_string(b.strength) + " "; js_victory_cue(c.side, robot.c_str(), c.move->name.c_str(), c.move->mood.c_str(), c.beat, l.c_str(), double(c.length) / 30); }
}  // namespace kb::anim::victory
