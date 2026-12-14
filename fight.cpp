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
  SlipCross
};
struct Move {
  int startup, active, duration, damage, stun;
  float reach, push;
};
constexpr Move moves[29] = {
    {},
    {},
    {},
    {},
    {},
    {5, 4, 21, 6, 11, 1.53, .111},
    {12, 6, 36, 14, 19, 1.89, .38},
    {7, 5, 37, 20, 32, 1.36, .55},
    {5, 4, 22, 5, 11, 1.42, .112},
    {13, 5, 37, 12, 25, 1.75, .48},
    {13, 9, 30, 11, 16, 1.61, .26},
    {},
    {},
    {},
    {},
    {9, 6, 34, 13, 21, 1.32, .27},
    // Volt rush, Ronin draw, Halo ascent, Titan quake, Viper slide
    {10, 6, 36, 16, 24, 1.51, .7},
    {14, 4, 42, 19, 21, 2.38, .46},
    {9, 12, 43, 16, 27, 1.35, .4},
    {21, 6, 51, 21, 32, 2.84, .56},
    {8, 10, 37, 14, 23, 1.39, .38},
    // Echo somersault, Frost lock, Anubis pull, Brass piston, Onyx claw
    {12, 9, 38, 17, 21, 1.72, .45},
    {16, 7, 43, 11, 45, 2.12, .08},
    {14, 5, 39, 12, 29, 2.77, -.32},
    {18, 5, 48, 23, 29, 1.88, .84},
    {11, 8, 42, 18, 26, 1.46, .63},
    {11, 9, 27, 8, 15, 1.41, .18},
    {17, 5, 46, 18, 23, 1.98, .52},
    {12, 4, 36, 12, 16, 1.56, .31}};
float absf(float x) { return x < 0 ? -x : x; }
float clamp(float x, float l, float h) { return x < l ? l : x > h ? h : x; }
struct Style {
  float speed, jump;
  int best, bonus;
};
constexpr Style styles[10] = {{1, 1, Jab, 0},       {1.08, .97, Sweep, 3},
                              {.98, 1.13, Dive, 4}, {.76, .86, Throw, 5},
                              {1.22, .93, Low, 2},  {1.15, 1.12, Boot, 2},
                              {.91, 1, Upper, 3},   {1.06, 1.02, Throw, 2},
                              {.82, .91, Jab, 3},   {1.04, 1.04, Upper, 4}};
struct Damage {
  float left, right, legs;
  bool disarmed() const { return left >= 28 && right >= 28; }
  bool weakLegs() const { return legs >= 26; }
  bool signatureLocked(int id) const {
    return (id == 4 || id == 5) ? weakLegs() : disarmed();
  }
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
           act >= AirJab;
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
  void update(int k, const Damage &damage) {
    auto style = styles[int(type)];
    if (cooldown > 0)
      cooldown--;
    int tap = k & ~last;
    last = k;
    if (tap & Guard)
      buffer = 0;
    if (tap & 372) {
      buffer = tap & 372;
      ttl = 8;
    }
    if (ttl > 0)
      --ttl;
    else
      buffer = 0;
    if (flash > 0)
      --flash;
    frame++;
    if (duration && frame >= duration) {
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
    if (damage.disarmed())
      buffer &= ~Punch;
    if (damage.left >= 28 || damage.right >= 28)
      buffer &= ~Grab;
    if (damage.signatureLocked(int(type)))
      buffer &= ~Special;
    bool cancel = (act == Jab || act == Low) && used == 1 && frame >= 8 &&
                  chain < 2 && (buffer & 48);
    if (!duration || cancel) {
      int dir = !!(k & Right) - !!(k & Left);
      bool down = k & Down;
      if (!y && !cancel) {
        vx = dir * (dir == face ? .054f : .051f) * style.speed *
             (hp <= 35 ? .81f : 1.f) * (damage.weakLegs() ? .70f : 1.f);
        if (buffer & Jump) {
          vy = .15f * style.jump * (hp <= 65 ? .85f : 1.f) *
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
        cooldown = 245;
        vx = 0;
      } else if ((buffer & 112) && !airUsed) {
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
              : dir == -face && !cancel && !damage.weakLegs() ? Roundhouse
                                                              : Boot;
        else
          a = down                      ? (dir == face ? Upper : Low)
              : dir == -face && !cancel ? SlipCross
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
    if (act == SlipCross) {
      if (frame < 5)
        vx = -face * .081f;
      else if (frame < 7)
        vx = 0;
      else if (frame < 12)
        vx = face * .116f;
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
extern "C" Game *state() { return &g; }
extern "C" void reset(int p, int c, int l, unsigned s) {
  g = Game{};
  level = l;
  seed = s;
  reads = {};
  rest = pressure = think = plan = 0;
  g.ticks = 60 * 60;
  for (int i = 0; i < 2; i++) {
    Bot &b = g.b[i];
    b.face = i ? -1 : 1;
    b.x = -1.52f * b.face;
    b.hp = 100;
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
  const bool repeated = level == 1 && reads.expires &&
      (reads.kicks >= 4 || reads.aerials >= 2 || reads.repeats >= 3);
  // Give learners a clear turn after an attack. Count only actionable frames.
  if (level < 2 && !repeated && c.attacking()) {
    rest = level == 0 ? 12 : 23;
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
  const bool familiar = (level == 1 ? repeated : reads.repeats >= 2) && reads.last == p.act;
  const int reaction = level == 2 ? 6 : level == 1 ? 9 : 12;
  const bool ready = p.frame >= reaction && grounded && (level == 2 || familiar);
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
  if (ready && (p.act == Boot || p.act == Roundhouse) && d < 2.19 &&
      reads.response < (familiar ? (repeated ? 59 : 17 + 36 * level) : 4 + 11 * level)) {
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
  if (level > 0 && pressure >= (level == 2 ? 2 : 4) && d < 1.53 &&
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
    constexpr Tactics normal{17, 10, 13, 25, 36};
    constexpr Tactics counter{12, 18, 21, 18, 30};
    constexpr Tactics hard{5, 79, 82, 7, 21};
    const auto tactics = level == 0 ? easy : level == 2 ? hard
                                  : repeated ? counter : normal;
    think = tactics.decisionFrames + randn(6);
    int n = randn(100);
    if (level == 0 && n < 5)
      plan = 0;
    else if (p.recovering() && grounded && d < 1.94 && n < tactics.punish)
      plan = d < 1.42 ? Punch : Kick;
    else if (p.attacking() && !p.recovering() && !p.used && d < 2 &&
             n < tactics.guard)
      plan = p.act == Throw ? Jump | r : Guard | (p.act == Sweep ? Down : 0);
    else if (level > 0 && p.act == Block && p.frame > 10 && n < 40 + level * 28)
      plan = d > 1.18 ? f : Grab;
    else if (!c.cooldown && !c.y && d < 2.1 && n < 10 + level * 9)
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
      plan = Kick | (n > 69 && d < 1.74 ? Down : 0);
    return plan;
  }
  return plan & 139;
}
void strike(int i, bool cpuAttack) {
  Bot &a = g.b[i], &b = g.b[1 - i];
  if (!a.attacking() || a.used)
    return;
  int m = a.act, signature = m == Signature ? int(a.type) : -1;
  auto v = moves[m == Signature ? 16 + signature : m];
  if (styles[int(a.type)].best == m)
    v.damage += styles[int(a.type)].bonus;
  if (m == Upper && a.hp <= 35)
    v.damage += 6;
  // Keep the three-hit string finite and leave space to counter.
  if ((m == Jab || m == Low) && a.chain) {
    v.damage -= a.chain;
    if (a.chain == 2) {
      v.push = .24f;
      v.stun = 8;
    }
  }
  bool low = m == Sweep || signature == 3 || signature == 4;
  float dx = (b.x - a.x) * a.face;
  if (a.frame < v.startup || a.frame >= v.startup + v.active || dx < 0 ||
      dx > v.reach)
    return;
  if (b.act == Thrown ||
      b.y - a.y > (m == Upper || signature == 2 ? 1.8f
                   : low                        ? .13f
                   : m == Low                   ? .38f
                                                : .86f) ||
      a.y - b.y > (m == AirJab ? 1.32 : 1.1))
    return;
  if (m == Throw && (b.y || b.vy || b.act == Hit))
    return;
  if (b.act == Duck && (m == Jab || m == Boot || m == Roundhouse))
    return;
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
    strain += v.damage < 9 ? 8 : 12;
  const bool broken = strain >= 48;
  if (broken) {
    block = false;
    strain = 0;
    v.stun = 28;
  }
  const bool punish = !block && b.recovering();
  const bool antiAir = !block && m == Upper && b.y > 0;
  if (punish)
    v.damage += 3;
  g.feedback = broken ? 4 : perfect ? 1 : punish ? 2 : antiAir ? 3 : 0;
  if (i == 0)
    pressure = (m == Jab || m == Low) ? pressure + 1 : 0;
  a.used = block ? 2 : 1;
  g.event++;
  g.ex = b.x - .26f * a.face;
  g.ey = b.y + (low ? .26f : m == Low ? .8f : 1.42f);
  g.kind = block ? 1 : m;
  g.attacker = i;
  g.freeze = perfect ? 6 : block ? 3 : m == Jab ? 4 : 7;
  b.combo = block ? 0 : b.combo + 1;
  if (cpuAttack && level == 1)
    v.damage = (v.damage * 3 + 2) / 4;
  if (cpuAttack && level == 0)
    v.damage = (v.damage * 2 + 1) / 3;
  if (!block) {
    auto &wear = g.wear[1 - i];
    if (low || m == Low || m == Throw) {
      wear.legs += v.damage;
    } else {
      // Straight attacks strike the leading arm. Arcing blows catch the rear.
      bool rear = m == Boot || m == Roundhouse || m == Dive || m == Upper;
      if (wear.left >= 28)
        rear = true;
      if (wear.right >= 28)
        rear = false;
      (rear ? wear.right : wear.left) += v.damage;
    }
  }
  b.hp = clamp(b.hp - (block ? 0 : v.damage), 0, 100);
  b.start(block        ? Block
          : m == Throw ? Thrown
                       : Hit,
          block ? (perfect ? 2 : 8) : v.stun);
  b.chain = 0;
  b.flash = block ? 0 : 5;
  b.vx = a.face * v.push * (perfect ? 0.f : block ? .15f : .62f);
  if (m == Throw) {
    // Reserve room behind the pivot, stepping forward only if cornered.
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
  if (m != Throw && absf(b.x) > 4.4)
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
      Bot &b = g.b[i];
      if (k & ~b.last & Guard)
        b.buffer = 0;
      if (k & ~b.last & 372) {
        b.buffer = k & ~b.last & 372;
        b.ttl = 10;
      }
      b.last = k;
    }
    return;
  }
  auto &a = g.b[0], &b = g.b[1];
  // Repeated guard taps do not refresh the precision window.
  bool guarded[] = {a.act == Block, b.act == Block};
  a.update(keys, g.wear[0]);
  int input = opponent < 0 ? cpu() : opponent;
  if (opponent < 0) {
    auto &damage = g.wear[1];
    if ((damage.disarmed() && (input & Punch)) ||
        ((damage.left >= 28 || damage.right >= 28) && (input & Grab)) ||
        (damage.signatureLocked(int(b.type)) && (input & Special)))
      input = Kick | (input & Down);
  }
  b.update(input, g.wear[1]);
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
    const float lift = clamp((victim.frame - 2) / 11.f, 0, 1);
    const float drop = clamp((victim.frame - 13) / 11.f, 0, 1);
    victim.y = 1.94f * lift * lift * (3 - 2 * lift) * (1 - drop * drop);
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
  int first = int(g.ticks) & 1;
  strike(first, opponent < 0 && first == 1);
  strike(1 - first, opponent < 0 && first == 0);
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
