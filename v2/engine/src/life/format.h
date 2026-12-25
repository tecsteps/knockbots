// Ambient life of an arena on disk: written by the cooker from life.json, appended to
// the .kbe file (EnvHeader::_p2 = its offset, 0 = none). Schema: art side in life/README.md.
#pragma once
#include <cstdint>
namespace kb::fmt {
constexpr uint32_t kLifeMagic = 0x3345464C;   // "LFE3"

// A static arena mesh carries four bytes per vertex (VertexA::j, from COLOR_0):
//   [0] rigid node   [1] emissive channel, 0 = steady   [2] sway amount, or seed of a window   [3] LifeSway
enum LifeSway : uint32_t { SwayNone, SwayCable, SwayCloth, SwayDrift, SwayTint, SwayLeaf, SwayWave, SwayBanner, SwaySpark, SwayFlow, SwayGrain };   // SwayTint: this vertex takes the paint of its instance. Leaf, Banner: move in the gusts. Wave: mirrored scenery under a lake

enum LifeNodeKind : uint32_t { NodeFixed, NodeSpin, NodeLevel, NodeSwing, NodeTravel, NodeTrack };
struct LifeNode {
  char name[24]; int32_t parent; uint32_t kind;
  float pivot[3], period;         // Spin: seconds per turn, negative turns back. Level: keeps upright on a spinning parent
  float axis[3], amp;             // Swing: radians
  float phase; int32_t path;      // Travel: along a path
  float gapMin, gapMax;           // seconds between two journeys; 0, 0: drives round and round
  int32_t event;                  // name fired when a journey starts, -1 none
  float eventAt;                  // metres along the path where it fires
};
struct LifePath { uint32_t first, count; float speed; uint32_t face; };       // face 1: turns with the path
struct LifePoint { float p[3]; };

enum LifeScript : uint32_t { ScriptSteady, ScriptHum, ScriptNeon, ScriptTube, ScriptBlink, ScriptChase, ScriptWrite, ScriptScreen, ScriptTrack };
struct LifeChannel {
  char name[24]; int32_t parent; uint32_t script;   // parent: this gain is multiplied by the parent's (letter in a sign)
  float level, hum, humHz, phase;
  float every, dark;              // Neon, Tube: mean seconds between outages and their mean length; every 0 = never
  float stutter, period;          // mean seconds between short stutters; period of Blink, Chase, Write
  float duty; uint32_t index, count, flags;   // place in a Chase or Write sequence; flags 1: counts as a big light (one outage at a time)
  int32_t event; float pos[3];
};
struct LifeGroup {                // light of a sign that is not in its own geometry
  char name[24]; int32_t channel; int32_t point;      // arena point light it drives, -1 none
  float color[3], scale;          // colour of the baked share
  float dir[3], cosine;           // direction and half angle seen from the stage, for the reflection captures; cosine 2 = none
  int32_t slot[4];                // share map channel per lightmap layer, -1 none
};
struct LifeSignal { float cycle, offset, green, amber; int32_t event; uint32_t chanMain, chanSide; float _p; };   // main: green for stops with side 0. Channels: red, amber, green
struct LifeStop { float at; int32_t signal; uint32_t side, _p; };
struct LifeLane {
  float a[3], speed, b[3], gap;   // from a to b, metres per second, mean free gap in metres
  uint32_t kindFirst, kindCount, stopFirst, stopCount;
  float wander, spread;           // sideways offset per traveller, spread of speeds
  uint32_t walk; float fade;      // 1: people. Metres at both ends over which lights fade in
};
struct LifeKind { char module[32]; float length, radius, speed, weight; uint32_t tintFirst, tintCount, lights, _p; };   // lights 1: channels 1 head, 2 tail and brake, 3 steady
struct LifeTint { uint32_t rgb; };
struct LifeVent { float pos[3], size, height, rate, opacity, phase; };
struct LifeEvent { char name[24]; };
struct LifeSection { uint32_t offset, count; };
// Later additions stand behind everything else; the last eight bytes of the block are kLifeExt and the offset of this. Older files have none.
constexpr uint32_t kLifeExt = 0x3154584C;     // "LXT1"
enum LifeOn : uint32_t { OnHit, OnSlam, OnLand, OnKo, OnStart, OnVictory, OnSeen, OnSeen2 };
struct LifeReact { uint32_t on, what; float least; int32_t target; float amount, seconds, chance, delay; };   // what 0 swing node, 1 let a travel node start, 2 channel dips (amount below 0: flares), 3 gust of wind, 4 hold the timetable, 5 a node hops: amount metres high, seconds in the air, 6 a track node leaves its timetable and turns to `amount` radians, for `seconds`, 7 waits until the pivot of a node is free in a calm picture, then OnSeen (amount 0) or OnSeen2 (amount 1) happens; after `seconds` a moving picture or a fighter in front will do, after three times that nobody waits any more. The first of several wins; a chance of 2 + n fires event n with it
struct LifeLitter { uint32_t count, motes; float area[4], tree[2][4], size, windScale, lying, _p; float colors[6][4]; };   // leaves: area x0 z0 x1 z1, crowns x y z radius
struct LifeExt {
  LifeSection reacts, litter; int32_t sunChannel; float gust, fogSunPower, moving;   // channel that dims the key light; strength of gusts; channel of the key mask that sways, -1 none
  float fogSun[4]; float floorMap[4];        // haze towards the key light; u = x + y * worldX, v = z + w * worldZ in the lightmap of the floor (0 0 0 0: fighters do not read the key mask)
};
// A timetable: a node or a channel that follows keys and repeats after `period` seconds. All of them read one clock, so a crane, its ladle,
// the light of the pour and the sparks stay together. Stands behind LifeExt; then the last eight bytes are kLifeExt2 and the offset of LifeExt2.
constexpr uint32_t kLifeExt2 = 0x3254584C;    // "LXT2"
struct LifeTrack { uint32_t channel; int32_t target; uint32_t first, count; float period, phase; uint32_t _p[2]; };   // channel 0: target is a node, 1: a channel
struct LifeKey { float t, p[3], a; uint32_t ease; int32_t event; float _p; };   // p: offset in metres (channel: p[0] = gain), a: angle about the axis of the node. ease from this key to the next: 0 even, 1 soft, 2 falls, 3 stays. p[1] below -900: not there
struct LifeExt2 { LifeSection tracks, keys; int32_t ride[8]; uint32_t ext; float heat; int32_t rimChannel; float rimBase; };   // ride: node that carries point light i, -1 none; ext: offset of LifeExt, 0 none; heat: air trembles over the point lights; rimChannel: 0 none, else the rim light of the fighters is base .. 1 with that channel
struct LifeHeader {
  uint32_t magic, bytes, seed, _p;
  LifeSection nodes, paths, points, channels, groups, signals, stops, lanes, kinds, kindRefs, tints, vents, events;   // offsets from the header
  LifeSection shareSh;            // half4 volumes per group, like the arena's probes
  char shareFile[60]; float shareScale;
  float wind[3], rain;            // rain 0..1
  float windowPeriod, windowLit, skySpeed, prewarm;
  float street[3], streetBelow;   // lamp light on moving things below this height, where no probe was baked
};
}  // namespace kb::fmt
