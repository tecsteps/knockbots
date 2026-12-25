// Fixed 60 Hz. World units are metres, fighter height ~2.
#ifndef TABLE
#define TABLE constexpr
#endif
enum Key {
  Left = 1,
  Right = 2,
  Jump = 4,
  Down = 8,
  Punch = 16,
  Kick = 32,
  Grab = 64,
  Guard = 128,
  Special = 256
};
enum Action {
  Idle,
  Walk,
  Air,
  Duck,
  Block,
  Jab,
  Boot,
  Throw,
  Low,
  Sweep,
  Dive,
  Hit,
  Thrown,
  KO,
  Win,
  Upper,
  Signature,
  AirJab = 26,
  Roundhouse,
  Headbutt,
  Backfist,
  Tripped
};
// Attack data and victim reactions are independent. Frame numbers exclude
// hitstop. The trip arcs for 16 ticks, settles for 6, then rises for 14.
enum Reaction { Flinch, Trip };
enum class Height { Mid, High, Low };
struct Move {
  int startup, active, duration, damage, stun;
  float reach, push;
  Height height = Height::Mid;
  Reaction reaction = Flinch;
};
TABLE Move moves[Tripped + 1] = {
    {},
    {},
    {},
    {},
    {},
    {5, 4, 21, 6, 11, 1.53, .111, Height::High},
    {12, 6, 36, 14, 19, 1.89, .38, Height::High},
    {7, 5, 37, 20, 32, 1.36, .55},
    {5, 4, 22, 5, 11, 1.42, .112},
    {13, 5, 37, 12, 36, 1.75, .48, Height::Low, Trip},
    {13, 9, 30, 11, 16, 1.61, .26},
    {},
    {},
    {},
    {},
    {9, 6, 34, 13, 21, 1.32, .27},
    // Volt rush, Ronin draw, Halo ascent, Titan quake, Viper slide
    {10, 6, 36, 9, 22, 1.51, .7},
    {14, 20, 46, 9, 22, 5.65, .46},
    {9, 12, 43, 8, 16, 1.35, .4},
    {17, 18, 50, 9, 19, 4.65, .56, Height::Low},
    {12, 10, 41, 8, 15, 1.39, .38, Height::Low},
    // Echo somersault, Frost lock, Anubis pull, Brass piston, Onyx claw
    {12, 9, 38, 12, 16, 1.72, .45},
    {13, 19, 45, 8, 29, 5.1, .08},
    {14, 5, 39, 19, 24, 2.77, -.32},
    {18, 5, 48, 22, 32, 1.88, .84},
    {11, 8, 42, 12, 18, 1.46, .63},
    {11, 9, 27, 8, 15, 1.41, .18},
    {17, 5, 46, 18, 23, 1.98, .52, Height::High},
    {12, 4, 36, 12, 16, 1.34, .35, Height::High},
    {14, 4, 39, 15, 17, 1.76, .36, Height::High}};
float absf(float x) { return x < 0 ? -x : x; }
float clamp(float x, float l, float h) { return x < l ? l : x > h ? h : x; }
enum Fighter { Volt, Ronin, Halo, Titan, Viper, Echo, Frost, Anubis, Brass, Onyx };
// Shared by collision detection and rendering. The traveling front ends
// on contact or interruption. Jumping over it leaves the space behind safe.
extern "C" float wavefront(int id, float frame) {
  if (id != Ronin && id != Titan && id != Frost) return 0;
  const auto &v = moves[16 + id];
  return 1.35f + (v.reach - 1.35f) *
         clamp((frame - v.startup) / (v.active - 1), 0, 1);
}
struct Style {
  float speed, jump;
  int best, bonus;
  // Lower wear protects limb assemblies. Guard load and recoil are independent.
  float armWear, legWear, guardLoad, recoil;
  int recharge;
  // Version 2: what a blow costs. tough: taken; light: jabs; heavy: kicks and big punches; grip: throws. 1 = as in the tables.
  float tough = 1, light = 1, heavy = 1, grip = 1;
};
TABLE Style styles[10] = {
    // speed, jump, best move, bonus, arm and leg wear, guard load, recoil, recharge; then tough, light, heavy, grip
    {1, 1, Jab, 0, 1, 1, 1, 1, 181, 1.07f, 1.15f, 1.27f, 0.88f}, // Volt
    {1.09, .96, Sweep, 1, 1, .91, 1, 1, 345, 0.86f, 0.99f, 0.97f, 1.28f}, // Ronin
    {.97, 1.16, Dive, 1, 1.14, 1.08, 1.14, 0.71f, 308, 1.03f, 1.32f, 1, 1.32f}, // Halo
    {0.81f, .82, Throw, 6, .82, .81, .78, .85, 345, 1.08f, 0.91f, 1.32f, 1.32f}, // Titan
    {1.22, .93, Low, 2, 1.14, 1.04, 1.18, 1.29f, 334, 1, 0.72f, 1.32f, 1.22f}, // Viper
    {1.16, 1.1, Boot, 1, 1.24, .8, 1.17, 1.09, 150, 1.08f, 1.32f, 1.21f, 0.72f}, // Echo
    {.93, 1, Upper, 1, .86, .89, .82, .91, 330, 1.08f, 0.98f, 1.31f, 1.31f}, // Frost
    {1.06, 1.03, Throw, 6, 1.02, 1.07, .94, 1, 345, 0.9f, 1.01f, 0.95f, 1.08f}, // Anubis
    {0.89f, .89, Jab, 1, .82, 1.11, .83, .81, 160, 0.78f, 0.72f, 0.88f, 1.32f}, // Brass
    {1.04, 1.04, Upper, 2, 1.15, 1.14, 1.08, .95, 187, 1.11f, 0.78f, 1.32f, 0.72f}, // Onyx
};
// The ten signatures of version 2: a plain press gives the whole move, and there is one decision while it runs.
// again: damage of the added blow. A direction counts only if it is pressed after the button (Sig.lock).
struct Extras {
  int voltFinale, voltPose, haloEncore, titanFist, onyxSecond;
  int roninHold, roninDelay, anubisHold, anubisPush;
  int brassCold, brassStep, echoDizzy;
  float frostIce;
  int frostChill, frostMelt;
};
TABLE Extras extra = {4, 12, 8, 19, 4, 23, 18, 24, 17, 15, 2, 12, .6f, 84, 102};
struct Sig {
  // stage 1: the first blow has touched, 2: the decision has been taken. hold: ticks the pose has been held (Ronin, Anubis),
  // below 0: still to wait; for Brass the pressure in this blow, for Onyx the frame of the second rake.
  // charge: Volt's coil 0 to 3, Brass' gauge 0 to 5. ice, melt: middle of Frost's patch and ticks left.
  float stage, hold, charge, ice, melt;
  int lock;
};
struct Damage {
  float left, right, legs;
  bool disarmed() const { return left >= 28 && right >= 28; }
  bool weakLegs() const { return legs >= 26; }
  bool signatureLocked(int id) const {
    return (id == 4 || id == 5) ? weakLegs() : disarmed();
  }
};
struct Modules {
  float head, lead, rear;
  bool blind() const { return head >= 32; }
  int missing() const { return (lead >= 32) + (rear >= 32); }
};
struct Bot {
  float x, y, face, hp, act, frame, duration, vx, vy, combo, flash, type;
  int last, buffer, ttl, used, airUsed, chain;
  float cooldown;
  void start(int a, int d = 0) {
    act = a;
    frame = 0;
    duration = d ? d : moves[a == Signature ? 16 + int(type) : a].duration;
    used = 0;
  }
  bool aerial() const { return act == Dive || act == AirJab; }
  bool attacking() const {
    return (act >= Jab && act <= Dive) || act == Upper || act == Signature ||
           (act >= AirJab && act <= Backfist);
  }
  Move move() const {
    return moves[act == Signature ? 16 + int(type) : int(act)];
  }
  bool recovering() const {
    if (!attacking())
      return false;
    const auto v = move();
    return frame >= v.startup + v.active;
  }
  // Store relative intent through impact freezes and recovery, even if the
  // direction is released before the attack can start.
  static constexpr int backIntent = 512;
  void queue(int k, int window) {
    const int tap = k & ~last;
    last = k;
    const int away = face > 0 ? Left : Right;
    // A fresh retreat while stunned replaces a previously queued attack.
    // Process simultaneous attacks afterwards so back + J/K still work.
    if ((tap & Guard) || ((act == Hit || act == Block) && (tap & away)))
      buffer = 0;
    constexpr int actions = Jump | Punch | Kick | Grab | Special;
    if (tap & actions) {
      buffer = (tap & actions) | (k & Guard);
      ttl = window;
    }
    if ((buffer & (Kick | Punch)) && (k & 3) == away && !(k & Down))
      buffer |= backIntent;
  }
  void update(int k, const Damage &damage, const Modules &parts, bool chilled, bool iced, Sig &sig) {
    auto style = styles[int(type)];
    if (iced && !chilled) style.speed *= .62f; // the patch slows feet, not jumps or blows
    sig.lock &= k;
    if (chilled) {
      style.speed *= .62f;
      style.jump *= .81f;
    }
    if (cooldown > 0)
      cooldown--;
    // Roll K into Back during the first three startup frames without
    // delaying normal kicks or restarting the animation.
    const int away = face > 0 ? Left : Right;
    if (act == Boot && frame < 3 && (k & ~last & away) &&
        (k & 3) == away && !(k & Down) && !damage.weakLegs()) {
      act = Roundhouse;
      duration = moves[Roundhouse].duration;
    }
    queue(k, 8);
    if (ttl > 0)
      --ttl;
    else
      buffer = 0;
    if (flash > 0)
      --flash;
    frame++;
    if (act == Signature && sig.hold < 0) { ++sig.hold; --frame; }                 // Ronin has turned a blow aside and waits
    else if (act == Signature && frame == 11 && (k & Special) && (!sig.stage || type == Anubis) && !used &&
             sig.hold < (type == Ronin ? extra.roninHold : type == Anubis ? extra.anubisHold : 0)) {
      ++sig.hold; --frame;                                                         // the pose is held as long as the button is
    }
    // After two connected lights, recover before the next cancel. Keep the
    // normal recoil if idle, but let a defensive input take priority.
    const bool escape = act == Hit && combo >= 2 && frame >= 5 &&
                        duration <= 11 && !y && !vy &&
                        ((k & (Guard | Down)) || (k & 3) == away || (buffer & Jump));
    if (escape)
      buffer &= Jump;
    if (escape || (duration && frame >= duration)) {
      start(Idle);
      sig.stage = 0;
      combo = 0;
      chain = 0;
    }
    if (y > 0 || vy > 0) {
      y += vy;
      vy -= .0085f;
      if (y <= 0) {
        y = vy = 0;
        airUsed = 0;
        if (aerial())
          start(Idle, sig.stage == 2 ? 24 : used == 1 ? 6 : 14);
      }
    }
    if (parts.blind()) buffer &= ~Special;
    if (parts.missing() == 2) buffer &= ~(Jump | Kick);
    if (parts.missing()) {
      style.speed *= parts.missing() == 2 ? .46f : .83f;
      style.jump *= .72f;
      if ((k & Down) && (buffer & Kick)) buffer &= ~Kick;
    }
    const bool headbutt = (buffer & Punch) && (buffer & backIntent) &&
                          !(buffer & (Guard | Jump)) && !(k & Down) && !y && !vy;
    if (parts.blind() && headbutt) buffer &= ~Punch;
    if (damage.disarmed() && !headbutt)
      buffer &= ~Punch;
    if (damage.left >= 28 || damage.right >= 28)
      buffer &= ~Grab;
    if (damage.signatureLocked(int(type)))
      buffer &= ~Special;
    bool cancel = (act == Jab || act == Low) && used == 1 && frame >= 8 &&
                  chain < 2 && (buffer & 48);
    // Each fighter can cancel a confirmed opener into a signature.
    // The branch costs the normal cooldown and never works on guard.
    const int opener[] = {Jab, Low, Jab, Boot, Low, Jab, Upper, Low, Jab, Upper};
    const bool link = act == opener[int(type)] && used == 1 && !y && !vy &&
                      (buffer & Special) && !cooldown && frame >= move().startup + 3;
    if (!duration || cancel || link) {
      int dir = !!(k & Right) - !!(k & Left);
      bool down = k & Down;
      // Halo steers an empty jump. Echo can reverse direction on a second takeoff.
      if (y && !airUsed && type == Halo && dir)
        vx = .72f * vx + .028f * dir;
      if (y && !airUsed && type == Echo && (buffer & Jump) && !damage.weakLegs()) {
        vy = y > 1.1f ? .095f : .103f;
        vx = dir * .075f;
        buffer &= ~Jump;
        airUsed = 3;
      }
      if (!y && !cancel) {
        vx = dir * (dir == face ? .054f : .051f) * style.speed *
             (hp <= 52.5f ? .81f : 1.f) * (damage.weakLegs() ? .70f : 1.f);
        // Preserve the ability to retreat even when both mobility penalties stack.
        if (dir == -face && absf(vx) < .041f)
          vx = dir * .041f;
        if (buffer & Jump) {
          vy = .15f * style.jump * (hp <= 97.5f ? .85f : 1.f) *
               (damage.weakLegs() ? .76f : 1.f);
          buffer &= ~Jump;
        } else if (down || k & Guard)
          vx = 0;
      }
      int a = y || vy     ? Air
              : k & Guard ? Block
              : down      ? Duck
              : dir       ? Walk
                          : Idle;
      if ((buffer & Special) && !cooldown && !y && !vy) {
        a = Signature;
        buffer = 0;
        cooldown = style.recharge;
        vx = 0;
        sig.stage = 0;
        sig.lock = k & 3;
        sig.hold = 0;
        if (type == Brass) sig.hold = sig.charge;
        if (type == Volt) sig.hold = sig.charge >= 3;
        if (type == Brass || sig.hold) sig.charge = 0;
      } else if ((buffer & 112) && (!airUsed || airUsed == 3)) {
        if (a == Air) {
          a = buffer & Punch ? AirJab : Dive;
          if (!dir && !vx)
            vx = face * .039f;
          if (y > .72f && vy > -.023f)
            vy = -.023f;
          airUsed = y > .19f ? 2 : 1;
        } else if (buffer & Grab)
          a = Throw;
        else if (buffer & Kick)
          a = down                                            ? Sweep
              : (buffer & backIntent) && !damage.weakLegs() ? Roundhouse
                                                              : Boot;
        else
          a = down                      ? (dir == face ? Upper : Low)
              : (buffer & Guard) && !cancel ? Backfist
              : headbutt ? Headbutt
                                        : Jab;
        if (cancel)
          chain++;
        if (!y && !vy) {
          // A confirmed follow-up steps into the previous hit's pushback.
          // Blocked or missed punches never grant this extra movement.
          bool follow = cancel && (a == Jab || a == Low);
          vx = face * (follow ? .079f : a == Throw ? .049f : a == Boot ? .021f : .019f);
        }
        buffer = 0;
      }
      if (a != act || cancel) {
        start(a);
        // Attacks begun in the air already have the takeoff behind them.
        if (aerial() && airUsed == 2)
          frame = a == AirJab ? 7 : 8;
      }
    }
    if (aerial() && frame > 8 && vy > -.063f && y > .93f)
      vy = -.063f;
    // Commit the pivot step late. No extra reach on startup and no slide
    // after contact. The step moves the model and collision origin together.
    if (act == Roundhouse && frame >= 10 && frame <= 17)
      vx = face * .044f;
    if (act == Roundhouse && frame == 18)
      vx = 0;
    if (act == Headbutt) {
      if (frame < 5)
        vx = -face * .027f;
      else if (frame < 7)
        vx = 0;
      else if (frame < 12)
        vx = face * .098f;
      else
        vx = 0;
    }
    if (act == Signature) {
      if (type == 0 && frame >= 4 && frame <= 10)
        vx = face * .127f;
      if (type == 2 && frame == 6) {
        vy = .123f;
        vx = face * .034f;
      }
      if (type == 4 && frame <= 12 && !used)
        vx = face * .105f;
      const int fresh = k & 3 & ~sig.lock, front = face > 0 ? Right : Left;
      if (type == Titan && frame >= 5 && frame <= moves[19].startup - 4 && fresh == front) vx = face * .56f / (moves[19].startup - 8); // steps into it: the fists instead of the wave
      if (type == Brass && frame >= 3 && frame <= 16 && fresh == front) vx = face * .01f * extra.brassStep;
      if (type == Halo && used == 1 && y > 0) vx = clamp(vx + .007f * ((fresh & Right ? 1 : 0) - (fresh & Left ? 1 : 0)), -.075f, .075f);
      if (type == 5 && frame == 3) {
        vy = .097f;
        vx = face * .047f;
      }
      if (type == 9 && frame == 7)
        vx = face * .233f;
    }
    x += vx;
    if (!y && duration)
      vx *= .84f;
    x = clamp(x, -4.6, 4.6);
  }
};
struct Game {
  float ticks, freeze, result, event, ex, ey, kind, attacker;
  Bot b[2];
  float feedback; // 1 timed guard, 2 recovery punish, 3 anti-air
  int guardLock[2];
  float throwOrigin, victimOrigin, landing, throwDirection;
  float jabSide[2];
  Damage wear[2];
  float strain[2];
  int throwGrace[2];
  float chill[2];
  int wakeProtection[2];
  Modules parts[2];
  Sig sig[2]; // from word 75 on; the 75 words before are those of version 1
};
Game g;
unsigned seed;
int level, think, plan, pressure, rest;
int randn(int n);
struct Reads {
  int last, repeats, expires, response, kicks, aerials;
  void observe(const Bot &p) {
    if (expires > 0 && --expires == 0)
      repeats = 0;
    // Commit to one response after seeing the attack develop. No input
    // inspection.
    if (!p.attacking() ||
        p.frame !=
            (p.aerial() && p.airUsed == 2 ? (p.act == AirJab ? 7 : 8) : 3))
      return;
    aerials = p.aerial() ? (expires ? aerials + 1 : 1) : 0;
    kicks = p.act == Sweep || p.act == Boot ? (expires ? kicks + 1 : 1) : 0;
    repeats = p.act == last ? repeats + 1 : 1;
    last = int(p.act);
    expires = 126;
    response = randn(100);
  }
} reads;
int randn(int n) {
  seed = 1664525 * seed + 1013904223;
  return (seed >> 8) % n;
}
// Values relative to Volt for the fighter selection screen.
extern "C" int rating(int id, int field) {
  const Style &s = styles[id];
  float value = field == 0 ? s.speed : field == 1 ? 2.f / (s.armWear + s.legWear)
                                                   : 1.f / s.guardLoad;
  return int(value * 100 + .5f);
}
extern "C" Game *state() { return &g; }
extern "C" void reset(int p, int c, int l, unsigned s) {
  g = Game{};
  level = l;
  seed = s;
  reads = {};
  rest = pressure = think = plan = 0;
  g.ticks = 90 * 60;
  for (int i = 0; i < 2; i++) {
    Bot &b = g.b[i];
    b.face = i ? -1 : 1;
    b.x = -1.52f * b.face;
    b.hp = 150;
    b.type = i ? c : p;
  }
}
int cpu() {
  if (level == -1) // Training dummy still receives normal damage and knockback.
    return 0;
  Bot &p = g.b[0], &c = g.b[1];
  float d = absf(p.x - c.x);
  int f = c.face > 0 ? Right : Left, r = f ^ 3;
  reads.observe(p);
  // Repeated fast pressure calls for a defensive response. Two jabs or
  // kicks in a row are a normal part of learning a string.
  const bool repeated = level >= 1 && reads.expires &&
      (reads.kicks >= 4 || reads.aerials >= 2 || reads.repeats >= 3);
  // Drop the previous plan when caught. Back out of sustained pressure.
  if (c.act == Tripped) {
    think = plan = rest = 0;
    return level && c.duration - c.frame <= 3 ? Guard | (p.act == Sweep ? Down : 0) : 0;
  }
  if (c.act == Hit && c.combo >= 2 && reads.response < 28 + level * 24) {
    think = plan = rest = 0;
    return r;
  }
  // Give learners a clear turn after an attack. Count only actionable frames.
  if (!repeated && c.attacking()) {
    rest = level == 0 ? 12 : level == 2 ? 17 : 28;
    think = plan = 0;
    return 0;
  }
  if (rest && !c.duration && !c.y && !repeated) {
    --rest;
    return 0;
  }
  if (c.act == Thrown) {
    think = plan = 0;
    if (level && c.frame == c.duration - 1 && reads.last == Throw &&
        reads.repeats >= 2 && randn(100) < 40 * level)
      return Kick;
    return 0;
  }
  const bool grounded = !c.duration && !c.y;
  const bool familiar = (level ? repeated : reads.repeats >= 2) && reads.last == p.act;
  const int reaction = level ? 9 : 12;
  const bool ready = p.frame >= reaction && grounded && (level == 2 || familiar);
  if (grounded && level && p.act == Signature && !p.used &&
      wavefront(int(p.type), p.frame) > 0 && p.frame >= 12 &&
      !p.recovering() && d > 2.1f && reads.response < 15 + level * 16)
    return Guard | (p.type == Titan ? Down : 0);
  // A repeated high gets ducked. Mid/low attacks and throws beat this choice.
  if (grounded && familiar && p.act == Jab && p.frame >= 3 && d < 1.87f &&
      reads.response < (level == 1 ? 40 : 26 * level)) {
    if (!p.used && !p.recovering())
      return Down;
    if (p.recovering() && p.frame <= 16) {
      think = 7;
      plan = 0;
      return d < 1.45f ? Down | Punch : Kick;
    }
  }
  if (grounded && familiar && p.act == Throw && p.frame >= reaction - 3 &&
      !p.used && !p.recovering() && d < 1.6f && reads.response < 35 * level)
    return Jump | r;
  if (ready && p.act == Sweep && d < 1.98f &&
      reads.response < (familiar ? level ? 85 : 13 : 3 + 10 * level)) {
    if (!p.recovering())
      return Guard | Down;
    if (p.frame < 23)
      return d < 1.42 ? Punch : Kick;
  }
  if (ready && (p.act == Boot || p.act == Backfist || p.act == Roundhouse) && d < (p.act == Roundhouse ? 2.45 : 2.19) &&
      reads.response < (familiar ? (repeated ? 59 : 17 + 36 * level) : 4 + 11 * level)) {
    // A close jab can beat the spin even after a visible wind-up.
    if (p.act == Roundhouse && level && p.frame < 11 && d < 1.48f &&
        reads.response < 7 * level)
      return Punch;
    if (!p.recovering())
      return Down;
    if (p.frame < 24) {
      think = 7;
      plan = 0;
      if (d < 1.38)
        return Down | Punch;
      if (d < 1.84)
        return Kick;
      return f;
    }
  }
  // Once a jump-in has been seen, cover the approach. An empty jump
  // into a throw can bait this response.
  if (grounded && repeated && reads.aerials >= 2 && p.aerial() && d < 2.2f) {
    if (p.used == 2) return Kick;
    if (!p.used && !p.recovering() && p.frame >= 6 && reads.response < 88)
      return Guard;
  }
  if (grounded && level && reads.expires &&
      (reads.last == Dive || reads.last == AirJab) &&
      reads.response < 28 + level * 24 && d < 2.22f &&
      ((p.act == Air && p.frame >= reaction) ||
       (p.aerial() && p.airUsed == 2 && familiar && !p.used &&
        !p.recovering() && p.frame >= 12)))
    return Guard;
  if (grounded && familiar && p.aerial() && p.airUsed == 1 &&
      p.frame >= reaction - 2 && d < 2.34 && !p.used &&
      reads.response < (repeated ? 48 : 29 * level))
    return Guard;
  if (grounded && p.aerial() && d < 2.1 &&
      p.frame >= reaction + (p.airUsed == 2 ? 8 : 0) &&
      reads.response < (familiar ? 23 + 51 * level : 9 + 24 * level)) {
    if (!p.used && !p.recovering())
      return Guard;
    if (p.used == 2 && d < 1.95) {
      think = 8;
      plan = 0;
      return d < 1.36 ? Punch : Kick;
    }
  }
  if (grounded && p.act == Air && p.frame >= reaction && d < 1.56 &&
      p.y > .45 && randn(100) < 9 * level)
    return f | Down | Punch;
  // Punish unsafe strings during recovery, after seeing repeated fast attacks.
  if (level > 0 && pressure >= (level == 2 ? 3 : 4) && d < 1.53 &&
      !c.duration && !c.y) {
    if (p.act == Jab && p.frame < 9)
      return Down;
    if ((p.act == Jab || p.act == Low) && p.frame >= 9 && p.frame <= 16) {
      pressure = 0;
      if (randn(100) < level * 35)
        return Down | Punch;
    }
  }
  if (--think <= 0) {
    struct Tactics {
      int decisionFrames, punish, guard, idle, retreat;
    };
    constexpr Tactics easy{19, 0, 0, 29, 39};
    constexpr Tactics normal{18, 8, 11, 28, 38};
    constexpr Tactics counter{16, 13, 16, 23, 33};
    constexpr Tactics hard{13, 26, 29, 15, 30};
    const auto tactics = level == 0 ? easy : level == 2 ? hard
                                  : repeated ? counter : normal;
    think = tactics.decisionFrames + randn(6);
    int n = randn(100);
    if (level == 0 && n < 5)
      plan = 0;
    else if (p.recovering() && grounded && d < 1.94 && n < tactics.punish)
      plan = d < 1.42 ? Punch : Kick;
    else if (p.attacking() && !p.recovering() && !p.used && d < 2 &&
             n < tactics.guard && (level != 2 || p.frame >= reaction))
      plan = p.act == Throw ? Jump | r : Guard | (p.act == Sweep ? Down : 0);
    else if (level > 0 && p.act == Block && p.frame > 10 && n < level * 6 + 62)
      plan = d > 1.18 ? f : Grab;
    else if (!c.cooldown && !c.y &&
             d < (wavefront(int(c.type), 60) ? moves[16 + int(c.type)].reach : 2.1f)
             && n < 10 + level * 9)
      plan = Special;
    else if (d > 1.68)
      plan = n < 12 ? r : n < 21 ? f | Jump : f;
    else if (n < tactics.idle)
      plan = 0;
    else if (n < tactics.retreat)
      plan = r;
    else if (p.y > .15 && d < 1.3)
      plan = Down | f | Punch;
    else if (c.y)
      plan = Kick;
    else if (d < 1.25 && (p.act == Block || n > 81))
      plan = Grab;
    else if (d < 1.36 && n < 72)
      plan = Punch | (n < 48 ? Down : 0);
    else
      plan = Kick | (n > (level == 1 ? 77 : 69) && d < 1.74 ? Down : 0);
    return plan;
  }
  return plan & 139;
}
// Resolve contact against the same pre-impact pose for both fighters.
// The last active frames retract the attacking limb. The defender's
// collision box drops with a sweep and with the loss of both legs.
// The signature blow that is out at this moment.
Move blow(int i) {
  const Bot &a = g.b[i];
  const Sig &s = g.sig[i];
  Move v = a.move();
  if (a.act == Upper && s.stage == 2) { v.damage = extra.voltFinale; return v; }
  if (a.act == Dive && s.stage == 2) { v.damage = extra.haloEncore; return v; }
  if (a.act != Signature) return v;
  const int t = int(a.type);
  if (t == Titan && a.frame < v.startup + 4 && absf(g.b[1 - i].x - a.x) <= 1.5f) {
    v.damage = extra.titanFist; v.reach = 1.5f; v.active = 4; v.stun = 22; v.height = Height::Mid;
  }
  if (t == Anubis && s.stage == 2) { v.damage = extra.anubisPush; v.push = .62f; }
  if (t == Brass) v.damage = extra.brassCold + 2 * int(s.hold);
  if (t == Onyx && s.stage == 2) { v.startup = int(s.hold); v.active = 5; v.damage = extra.onyxSecond; v.reach = 1.75f; }
  return v;
}
bool fists(const Bot &a, const Move &v) { return a.act == Signature && a.type == Titan && v.height == Height::Mid; }
// What the one decision does, after both have moved.
void decide(int i, int k) {
  Bot &a = g.b[i], &b = g.b[1 - i];
  Sig &s = g.sig[i];
  if (s.melt > 0) --s.melt;
  const int t = int(a.type);
  if (a.act != Signature) {
    if (!(s.stage == 2 && (a.act == Upper || a.act == Dive))) s.stage = 0;
    return;
  }
  const int fresh = k & 3 & ~s.lock, front = a.face > 0 ? Right : Left;
  if (a.used == 1 && t == Volt && s.hold && (a.buffer & Special) && !s.stage) { // the finale: only with a full coil
    s.stage = 2; a.buffer = 0; a.start(Upper); a.duration += extra.voltPose; a.vx = a.face * .10f; b.vx = a.face * .06f;
  } else if (a.used == 1 && t == Halo && !s.stage && a.y > .5f && (a.buffer & Kick)) { // one encore from above
    s.stage = 2; a.buffer = 0; a.start(Dive); a.frame = 5; a.airUsed = 1; a.vy = a.vy > .03f ? .03f : a.vy; a.vx = clamp((b.x - a.x) * .06f, -.06f, .06f);
  } else if (a.used && t == Onyx && !s.stage && a.frame < 25 && (a.buffer & Special)) { // up, then down
    s.stage = 2; a.buffer = 0; s.hold = a.frame + (a.used == 1 ? 9 : 15); a.used = 0; a.duration = s.hold + 25; a.vx = a.face * .05f;
    if (b.act == Hit) { b.vx = a.face * .05f; if (b.vy > .05f) b.vy = .05f; }
  } else if (t == Anubis && !a.used && a.frame <= 14) {
    s.stage = fresh && fresh != front ? 2 : 0;
    const float dx = (b.x - a.x) * a.face;
    if (s.hold > 0 && a.frame == 10 && dx > 1.3f && dx < 3.4f && !b.y && !b.duration) b.x -= a.face * .014f; // the palm already draws
  } else if (t == Frost && a.frame == 14) {
    s.ice = clamp(a.x + a.face * (fresh && fresh != front ? 1.7f : 3.6f), -4.3f, 4.3f); s.melt = extra.frostMelt;
  } else if (t == Viper && a.used == 1 && s.stage == 1) { // through under him, up behind him
    // 14 ticks through and 9 to get up, also after a late choice: he never turns round on the way
    if (fresh == front) { s.stage = 2; s.hold = 14; b.vx = 0; if (a.duration < a.frame + 23) a.duration = a.frame + 23; } else if (a.frame > moves[20].startup + 13) s.stage = 0;
  } else if (t == Echo && a.used && s.stage == 1) {
    if (a.used == 1 && fresh == front) { s.stage = 2; a.vy = .118f; a.vx = a.face * .094f; b.vx *= .2f; b.duration += extra.echoDizzy; if (a.duration < a.frame + 33) a.duration = a.frame + 33; }
    else s.stage = 3;
  }
  if (t == Echo && s.stage == 2 && a.y > 0 && b.x * a.face > 3.3f) { b.x -= a.face * .05f; b.vx = 0; } // room to land behind him at the wall
  if (t == Viper && s.stage == 2 && s.hold > 0) {
    --s.hold; const float to = b.x + a.face * 1.3f, room = clamp(to, -4.6f, 4.6f);
    if (room != to) b.x -= a.face * .09f;
    a.vx = 0; a.x += (room - a.x) / (s.hold + 1);
  }
}
// Both look at each other again before either of them can act: walking, guarding back and queued blows are right from the first free tick.
bool crossing(int i) { const Bot &a = g.b[i]; const Sig &s = g.sig[i]; return a.act == Signature && s.stage == 2 && (a.type == Viper || a.type == Echo); }
// Ronin turns aside one normal high or middle blow from the ground while his hand is on the hilt. Low blows, throws, jumps and signatures go through.
bool turned(int i) {
  Bot &a = g.b[i], &b = g.b[1 - i];
  Sig &s = g.sig[1 - i];
  if (b.act != Signature || b.type != Ronin || s.stage || b.frame < 5 || b.frame > 12 || s.hold > 3 || a.y > 0) return false;
  if (a.act != Jab && a.act != Boot && a.act != Upper && a.act != Roundhouse && a.act != Headbutt && a.act != Backfist) return false;
  s.stage = 2; s.hold = -float(extra.roninDelay - (14 - int(b.frame)));
  a.used = 2; a.vx = -a.face * .047f; a.chain = 0;
  g.event++; g.ex = b.x - .26f * a.face; g.ey = b.y + 1.42f; g.kind = 1; g.attacker = i; g.feedback = 1; g.freeze = 6;
  return true;
}
int contact(int i) {
  Bot &a = g.b[i], &b = g.b[1 - i];
  if (!a.attacking() || a.used)
    return 0;
  int m = a.act, signature = m == Signature ? int(a.type) : -1;
  auto v = blow(i);
  const bool low = v.height == Height::Low;
  float dx = (b.x - a.x) * a.face;
  const float late = clamp((a.frame - v.startup - 2) / 3.f, 0, 1);
  if (m != Signature && m != Throw) v.reach -= .16f * late;
  if (m == Boot && g.parts[i].missing()) v.reach -= .18f;
  if (a.frame < v.startup || a.frame >= v.startup + v.active || dx < 0 ||
      dx > v.reach)
    return 0;
  const float front = wavefront(signature, a.frame);
  if (front && !fists(a, v) && (dx > front || dx < front - .78f))
    return 0;
  if (b.act == Thrown || b.act == Tripped || g.wakeProtection[1 - i] ||
      b.y - a.y > (m == Upper || signature == 2 ? 1.8f
                   : low                        ? .13f
                   : m == Low                   ? .38f
                                                : .86f) ||
      a.y - b.y > (m == AirJab ? 1.32 : 1.1))
    return 0;
  if (v.reaction == Trip && (b.y || b.vy)) return 0;
  if (m == Throw && (b.y || b.vy || b.act == Hit || g.throwGrace[1 - i]))
    return 0;

  const bool sliding = b.type == Viper && b.act == Signature && b.frame >= 3 && b.frame <= 12;
  // The head drops below high strikes only after the leg is chambered.
  // A jab can still catch startup and the standing recovery.
  const bool tucked = b.act == Sweep && b.frame >= 8 && b.frame < 18;
  if ((b.act == Duck || sliding || tucked || g.parts[1-i].missing() == 2) && v.height == Height::High)
    return 0;
  if (m == Throw) return 1;
  if (m == Upper && b.y > 0) return 5;
  if (m == Signature || m == Roundhouse) return 4;
  return m == Jab || m == Low ? 2 : 3;
}

void strike(int i, bool cpuAttack) {
  Bot &a = g.b[i], &b = g.b[1 - i];
  int m = a.act, signature = m == Signature ? int(a.type) : -1;
  auto v = blow(i);
  Sig &mine = g.sig[i];
  const bool added = mine.stage == 2 && (m == Upper || m == Dive || signature == Onyx), overhead = fists(a, v);
  const auto &defense = styles[int(b.type)];
  const bool low = v.height == Height::Low;
  const float dx = (b.x - a.x) * a.face;
  if (styles[int(a.type)].best == m && !added)
    v.damage += styles[int(a.type)].bonus;
  if (m == Upper && a.hp <= 52.5f && !added)
    v.damage += 6;
  // Keep the three-hit string finite and leave space to counter.
  if ((m == Jab || m == Low) && a.chain) {
    v.damage -= a.chain;
    if (a.chain == 2) {
      v.push = .24f;
      v.stun = 8;
    }
  }
  if (m == Boot && g.parts[i].missing()) v.damage = v.damage * 2 / 3;
  const bool retreat = !b.duration && !b.y && !b.vy &&
                       (b.last & 3) == (b.face > 0 ? Left : Right);
  bool block =
      (b.act == Block || retreat) && m != Throw && (!low || (b.last & Down) || (signature == Titan && dx < 1.7f)) &&
               !(overhead && dx < 1.3f && (b.last & Down)); // between fists and wave either guard will do
  const bool perfect = block && b.act == Block && !b.duration && b.frame < 4 &&
                       !g.guardLock[1 - i];
  float &strain = g.strain[1 - i];
  if (perfect || !block)
    strain = 0;
  else
    strain += (v.damage < 9 ? 8 : 12) * defense.guardLoad *
              (signature == Brass ? 1.5f + .2f * mine.hold : signature == Titan ? 1.6f :
               signature == Ronin || signature == Anubis ? 1 + (mine.hold > 0 ? mine.hold / 14 : 0) : 1.f); // a blow held back weighs more on a guard
  const bool broken = strain >= 48;
  if (broken) {
    block = false;
    strain = 0;
    if (v.reaction != Trip) v.stun = 28;
  }
  const bool punish = !block && b.recovering();
  const bool antiAir = !block && m == Upper && b.y > 0;
  const bool counter = !block && b.attacking() && b.frame < b.move().startup;
  if (counter) v.damage += 2;
  if (punish)
    v.damage += 5;
  // Distinct rewards for parries, confirmed strikes and signature hits.
  if (perfect && b.type == Ronin)
    b.cooldown = clamp(b.cooldown - 90, 0, 245);
  if (!block) {
    if (a.type == Volt && (m == Jab || m == Low))
      a.cooldown = clamp(a.cooldown - 26, 0, 245);
    if (a.type == Volt && (m == Jab || m == Low)) mine.charge = clamp(mine.charge + 1, 0, 3);
    if (signature == Frost) g.chill[1 - i] = extra.frostChill;
    if (signature == Anubis && b.cooldown > 0)
      b.cooldown = clamp(b.cooldown + 55, 0, 300);
    if (signature == Onyx && added && a.hp <= 52.5f) a.hp += 5;
  }
  for (int s = 0; s < 2; ++s) // Brass' gauge: blows given, taken and guarded
    if (g.b[s].type == Brass && !(signature == Brass && s == i)) g.sig[s].charge = clamp(g.sig[s].charge + 1, 0, 5);
  if (signature == Viper) { if (block) { a.duration += 8; a.vx = 0; } else mine.stage = 1; }
  if (signature == Echo) { // she springs off him: back by herself, over his head if she wants to and it was a clean hit
    mine.stage = 1; a.vy = .092f; a.vx = -a.face * (block ? .006f : .05f); if (a.duration < a.frame + (block ? 40 : 29)) a.duration = a.frame + (block ? 40 : 29);
  }
  g.feedback = broken ? 4 : perfect ? 1 : punish ? 2 : antiAir ? 3 : counter ? 5 : 0;
  if (i == 0)
    pressure = (m == Jab || m == Low) ? pressure + 1 : 0;
  a.used = block ? 2 : 1;
  g.event++;
  g.ex = b.x - .26f * a.face;
  auto &parts = g.parts[1-i];
  const float height = low ? .26f : m == Low ? .8f :
    m == Headbutt || m == Roundhouse || m == Upper ? 1.72f :
    m == AirJab || m == Dive ? 1.28f + a.y - b.y : 1.42f;
  const bool skull = !parts.blind() && height >= 1.56f && !b.y && b.act != Duck;
  g.ey = b.y + (skull ? 1.73f : clamp(height, .22f, 1.42f));
  g.kind = block ? 1 : m;
  g.attacker = i;
  g.freeze = perfect ? 6 : block ? 3 : m == Jab ? 4 : 7;
  b.combo = block ? 0 : b.combo + 1;
  if (cpuAttack && level == 2)
    v.damage = (v.damage * 7 + 4) / 8;
  if (cpuAttack && level == 1)
    v.damage = (v.damage * 64 + 50) / 100;
  if (cpuAttack && level == 0)
    v.damage = (v.damage * 61 + 50) / 100;
  if (!block) {
    auto &wear = g.wear[1 - i];
    if (skull) {
      parts.head += v.damage * (.85f + defense.armWear * .15f);
    } else if (low || m == Low || m == Throw) {
      bool rearLeg = m == Low || m == Throw || signature == Titan;
      if (parts.lead >= 32) rearLeg = true;
      if (parts.rear >= 32) rearLeg = false;
      (rearLeg ? parts.rear : parts.lead) += v.damage * defense.legWear;
      wear.legs += v.damage * defense.legWear;
    } else {
      // Straight attacks strike the leading arm. Arcing blows catch the rear.
      bool rear = m == Boot || m == Backfist || m == Roundhouse || m == Dive || m == Upper;
      if (wear.left >= 28)
        rear = true;
      if (wear.right >= 28)
        rear = false;
      (rear ? wear.right : wear.left) += v.damage * defense.armWear;
    }
  }
  const auto &hand = styles[int(a.type)];
  const float weight = (m == Jab || m == Low || m == AirJab ? hand.light : m == Throw ? hand.grip : m == Signature || added ? 1 : hand.heavy) * defense.tough;
  b.hp = clamp(b.hp - (block ? 0 : v.damage * weight), 0, 150);
  if (b.hp < .5f) b.hp = 0;
  if (parts.blind() && parts.missing() == 2 && g.wear[1-i].disarmed()) b.hp = 0;
  b.start(block        ? Block
          : v.reaction == Trip ? Tripped
          : m == Throw ? Thrown
                       : Hit,
          block ? (perfect ? 2 : 8) : v.stun);
  // A queued attack from before impact must not override a new defensive input.
  if (!block) b.buffer = b.ttl = 0;
  b.chain = 0;
  b.flash = block ? 0 : 5;
  b.vx = a.face * v.push * (perfect ? 0.f : block ? .15f : .62f);
  if (m != Jab && m != Low && m != Throw) b.vx *= defense.recoil;
  if (b.act == Tripped) {
    b.vy = .061f;
    b.vx = a.face * .049f * defense.recoil;
    b.airUsed = 0;
  }
  if (m == Throw) {
    // Reserve room behind the pivot, stepping forward only if cornered.
    // A longer grounded recovery, then 20 actionable ticks safe from grabs.
    b.duration = 44;
    a.duration = a.frame + 41;
    g.throwGrace[1 - i] = 20;
    g.throwOrigin = a.x;
    g.victimOrigin = b.x;
    g.throwDirection = a.face;
    g.landing = clamp(a.x - a.face * 1.94f, -4.6f, 4.6f);
    a.vx = b.vx = b.vy = 0;
  }
  if ((m == Upper || signature == 2 || signature == 9) && !block && !(added && m == Dive)) {
    b.vy = .113f;
    b.vx = a.face * .064f;
  }
  if (signature == 7 && !block && mine.stage != 2)
    b.vx = -a.face * clamp((dx - .86f) * .16f, 0, .29f);
  // Recoil the attacker on guard. At the wall, transfer the defender's
  // share of knockback too, so corner pressure still has a way out.
  if (block && !a.y && !a.vy && (strain >= 24 || perfect || b.x * a.face > 4.4f)) {
    const float recoil = strain >= 24 ? .084f : perfect ? .047f : .021f;
    a.vx = -a.face * (recoil + (b.x * a.face > 4.4f ? v.push * .15f : 0));
  } else if (m != Throw && b.x * a.face > 4.4f)
    a.vx = -a.face * v.push * .45f;
}
// Version 2: which sides are the computer although their keys come from outside (bit 0 left, bit 1 right): their blows are softened
// as those of cpu(). Set it right before step() and back to 0 after it; it is no part of the state.
static int softened = 0;
extern "C" void soft(int sides) { softened = sides; }
extern "C" void step(int keys, int opponent) {
  if (g.result) {
    for (auto &b : g.b) {
      b.frame++;
      if (b.flash > 0)
        b.flash--;
    }
    return;
  }
  if (g.freeze > 0) {
    g.freeze--;
    for (int i = 0; i < 2; i++) {
      int k = i ? opponent : keys;
      if (k < 0)
        continue;
      g.b[i].queue(k, 10);
    }
    return;
  }
  auto &a = g.b[0], &b = g.b[1];
  // Wake-up protection starts with the first controllable tick. Guard,
  // movement and buffered attacks are available before a second sweep.
  for (int i = 0; i < 2; ++i) {
    const auto &bot = g.b[i];
    if (g.wakeProtection[i]) --g.wakeProtection[i];
    if (bot.act == Tripped && bot.frame + 1 >= bot.duration) {
      g.wakeProtection[i] = 3;
      g.throwGrace[i] = 12;
    }
  }
  // Repeated guard taps do not refresh the precision window.
  bool guarded[] = {a.act == Block, b.act == Block};
  auto iced = [](int i) { const Sig &s = g.sig[1 - i]; return s.melt > 0 && !g.b[i].y && absf(g.b[i].x - s.ice) < extra.frostIce; };
  a.update(keys, g.wear[0], g.parts[0], g.chill[0] > 0, iced(0), g.sig[0]);
  int input = opponent < 0 ? cpu() : opponent;
  if (opponent < 0) {
    auto &damage = g.wear[1];
    if ((g.parts[1].blind() && (input & Special)) ||
        (g.parts[1].missing() && (input & Kick)))
      input = damage.disarmed() ? Kick : Punch | (input & Down);
    if ((damage.disarmed() && (input & Punch)) ||
        ((damage.left >= 28 || damage.right >= 28) && (input & Grab)) ||
        (damage.signatureLocked(int(b.type)) && (input & Special)))
      input = Kick | (input & Down);
  }
  b.update(input, g.wear[1], g.parts[1], g.chill[1] > 0, iced(1), g.sig[1]);
  decide(0, keys);
  decide(1, input);
  for (auto &timer : g.chill) if (timer > 0) --timer;
  for (int i = 0; i < 2; ++i) {
    const Bot &bot = g.b[i];
    if (bot.act != Block && !(bot.last & (bot.face > 0 ? Left : Right)))
      g.strain[i] = clamp(g.strain[i] - .4f, 0, 48);
    if ((bot.act == Jab || bot.act == Low || bot.act == AirJab) &&
        bot.frame == 0)
      g.jabSide[i] = g.jabSide[i] < 0 ? 1 : -1;
    if (g.wear[i].left >= 28)
      g.jabSide[i] = 1;
    if (g.wear[i].right >= 28)
      g.jabSide[i] = -1;
    if (guarded[i] && (g.b[i].act != Block || g.b[i].duration ||
                       g.b[i].frame >= 4 || !g.b[i].frame))
      g.guardLock[i] = 12;
    else if (g.b[i].act != Block && g.guardLock[i] > 0)
      --g.guardLock[i];
  }
  // Both bodies share one arc, so wall clamping and pushboxes cannot
  // separate the pair before the victim has cleared the thrower.
  bool inFlight = false;
  for (int i = 0; i < 2; ++i) {
    auto &victim = g.b[i], &pivot = g.b[1 - i];
    if (victim.act != Thrown || victim.frame > 24)
      continue;
    const float u = victim.frame / 24.f;
    const float blend = u * u * (3 - 2 * u);
    const float end = g.landing + 1.94f * g.throwDirection;
    pivot.x = g.throwOrigin + blend * (end - g.throwOrigin);
    victim.x = g.victimOrigin + blend * (g.landing - g.victimOrigin);
    // Pull the target over the shoulder, then drive it down.
    // Heavy lifters hold the apex. Agile fighters carry through a flatter roll.
    const int style = int(pivot.type);
    const bool heavy = style == 0 || style == 3 || style == 8;
    const bool vault = style == 2 || style == 5 || style == 7;
    const float lift = clamp((victim.frame - 2) / (heavy ? 10.f : 11.f), 0, 1);
    const float drop = clamp((victim.frame - (heavy ? 15 : 13)) / (heavy ? 9.f : 11.f), 0, 1);
    victim.y = (heavy ? 2.03f : vault ? 2.14f : 1.89f) * lift * lift * (3 - 2 * lift) * (1 - drop * drop);
    if (victim.frame == 24)
      g.freeze = 5;
    victim.vy = 0;
    inFlight = victim.frame < 24;
    if (victim.frame >= 12) {
      pivot.face = -g.throwDirection;
      victim.face = g.throwDirection;
    }
  }
  int f = a.x < b.x ? 1 : -1;
  const bool cross = crossing(0) || crossing(1);
  if (!inFlight && !cross && a.y < .85 && b.y < .85 && absf(a.x - b.x) < 1.14) {
    float mid = clamp((a.x + b.x) * .5f, -4.03f, 4.03f);
    a.x = mid - f * .57f;
    b.x = mid + f * .57f;
  }
  if (!a.duration)
    a.face = f;
  if (!b.duration)
    b.face = -f;
  // After a change of side both look at each other again before either of them is free.
  if (cross && absf(a.x - b.x) > .6f) {
    if (a.act != Signature || a.duration - a.frame < 9 || a.y > 0) a.face = f;
    if (b.act != Signature || b.duration - b.frame < 9 || b.y > 0) b.face = -f;
  }
  int left = contact(0), right = contact(1);
  if (left && !right && turned(0)) left = 0;
  else if (right && !left && turned(1)) right = 0;
  if (left && left == right) {
    // Equal priorities clash. Neither side gets a free hit from tick parity.
    a.used = b.used = 2;
    a.vx = -f * .075f;
    b.vx = f * .075f;
    g.ex = (a.x + b.x) * .5f;
    g.ey = (a.y + b.y) * .5f + 1.18f;
    g.kind = 1;
    g.feedback = 6;
    g.freeze = 5;
    g.event++;
  } else if (left > right) strike(0, softened & 1);
  else if (right) strike(1, opponent < 0 || softened & 2);
  for (int i = 0; i < 2; ++i)
    if (g.throwGrace[i] && g.b[i].act != Thrown) --g.throwGrace[i];
  if (g.ticks > 0)
    --g.ticks;
  if (inFlight || (g.freeze && g.kind == Throw))
    return;
  if (!g.ticks || !a.hp || !b.hp) {
    g.result = a.hp == b.hp ? 3 : a.hp > b.hp ? 1 : 2;
    for (auto &x : g.b) {
      x.start(x.hp >= a.hp && x.hp >= b.hp ? Win : KO);
      x.y = 0;
    }
  }
}
