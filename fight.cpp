// Fixed 60 Hz. World units are metres, fighter height ~2.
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
constexpr Move moves[Tripped + 1] = {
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
    {10, 6, 36, 16, 24, 1.51, .7},
    {14, 20, 46, 15, 19, 5.65, .46},
    {9, 12, 43, 17, 27, 1.35, .4},
    {22, 18, 55, 16, 24, 4.65, .56, Height::Low},
    {8, 10, 37, 14, 23, 1.39, .38, Height::Low},
    // Echo somersault, Frost lock, Anubis pull, Brass piston, Onyx claw
    {12, 9, 38, 17, 21, 1.72, .45},
    {13, 19, 45, 12, 29, 5.1, .08},
    {14, 5, 39, 14, 29, 2.77, -.32},
    {18, 5, 48, 23, 29, 1.88, .84},
    {11, 8, 42, 19, 26, 1.46, .63},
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
};
constexpr Style styles[10] = {
    {1, 1, Jab, 0, 1, 1, 1, 1, 230},                  // Volt
    {1.09, .96, Sweep, 3, 1, .91, 1, 1, 242},         // Ronin
    {.97, 1.16, Dive, 4, 1.14, 1.08, 1.14, 1.09, 218}, // Halo
    {.72, .82, Throw, 4, .82, .81, .78, .85, 245},     // Titan
    {1.22, .93, Low, 3, 1.14, 1.04, 1.18, 1.08, 240}, // Viper
    {1.16, 1.1, Boot, 2, 1.24, .8, 1.17, 1.09, 225}, // Echo
    {.93, 1, Upper, 3, .86, .89, .82, .91, 210},      // Frost
    {1.06, 1.03, Throw, 2, 1.02, 1.07, .94, 1, 216}, // Anubis
    {.84, .89, Jab, 2, .82, 1.11, .83, .81, 225},     // Brass
    {1.04, 1.04, Upper, 4, 1.15, 1.14, 1.08, .95, 235}, // Onyx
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
  void update(int k, const Damage &damage, const Modules &parts, bool chilled) {
    auto style = styles[int(type)];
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
    // After two connected lights, recover before the next cancel. Keep the
    // normal recoil if idle, but let a defensive input take priority.
    const bool escape = act == Hit && combo >= 2 && frame >= 5 &&
                        duration <= 11 && !y && !vy &&
                        ((k & (Guard | Down)) || (k & 3) == away || (buffer & Jump));
    if (escape)
      buffer &= Jump;
    if (escape || (duration && frame >= duration)) {
      start(Idle);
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
          start(Idle, used == 1 ? 6 : 14);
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
      if (type == 4 && frame <= 12)
        vx = face * .105f;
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
int contact(int i) {
  Bot &a = g.b[i], &b = g.b[1 - i];
  if (!a.attacking() || a.used)
    return 0;
  int m = a.act, signature = m == Signature ? int(a.type) : -1;
  auto v = moves[m == Signature ? 16 + signature : m];
  const bool low = v.height == Height::Low;
  float dx = (b.x - a.x) * a.face;
  const float late = clamp((a.frame - v.startup - 2) / 3.f, 0, 1);
  if (m != Signature && m != Throw) v.reach -= .16f * late;
  if (m == Boot && g.parts[i].missing()) v.reach -= .18f;
  if (a.frame < v.startup || a.frame >= v.startup + v.active || dx < 0 ||
      dx > v.reach)
    return 0;
  const float front = wavefront(signature, a.frame);
  if (front && (dx > front || dx < front - .78f))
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
  auto v = moves[m == Signature ? 16 + signature : m];
  const auto &defense = styles[int(b.type)];
  const bool low = v.height == Height::Low;
  const float dx = (b.x - a.x) * a.face;
  if (styles[int(a.type)].best == m)
    v.damage += styles[int(a.type)].bonus;
  if (m == Upper && a.hp <= 52.5f)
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
      (b.act == Block || retreat) && m != Throw && (!low || (b.last & Down));
  const bool perfect = block && b.act == Block && !b.duration && b.frame < 4 &&
                       !g.guardLock[1 - i];
  float &strain = g.strain[1 - i];
  if (perfect || !block)
    strain = 0;
  else
    strain += (v.damage < 9 ? 8 : 12) * defense.guardLoad *
              (signature == Brass ? 2.5f : signature == Titan ? 1.6f : 1.f);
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
    if (signature == Frost) g.chill[1 - i] = 118;
    if (signature == Anubis && b.cooldown > 0)
      b.cooldown = clamp(b.cooldown + 55, 0, 300);
    if (signature == Onyx && a.hp <= 52.5f) a.hp += 5;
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
  b.hp = clamp(b.hp - (block ? 0 : v.damage), 0, 150);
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
  if ((m == Upper || signature == 2 || signature == 9) && !block) {
    b.vy = .113f;
    b.vx = a.face * .064f;
  }
  if (signature == 7 && !block)
    b.vx = -a.face * clamp((dx - .86f) * .16f, 0, .29f);
  // Recoil the attacker on guard. At the wall, transfer the defender's
  // share of knockback too, so corner pressure still has a way out.
  if (block && !a.y && !a.vy && (strain >= 24 || perfect || b.x * a.face > 4.4f)) {
    const float recoil = strain >= 24 ? .084f : perfect ? .047f : .021f;
    a.vx = -a.face * (recoil + (b.x * a.face > 4.4f ? v.push * .15f : 0));
  } else if (m != Throw && b.x * a.face > 4.4f)
    a.vx = -a.face * v.push * .45f;
}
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
  a.update(keys, g.wear[0], g.parts[0], g.chill[0] > 0);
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
  b.update(input, g.wear[1], g.parts[1], g.chill[1] > 0);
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
  if (!inFlight && a.y < .85 && b.y < .85 && absf(a.x - b.x) < 1.14) {
    float mid = clamp((a.x + b.x) * .5f, -4.03f, 4.03f);
    a.x = mid - f * .57f;
    b.x = mid + f * .57f;
  }
  if (!a.duration)
    a.face = f;
  if (!b.duration)
    b.face = -f;
  const int left = contact(0), right = contact(1);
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
  } else if (left > right) strike(0, false);
  else if (right) strike(1, opponent < 0);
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
