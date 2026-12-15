const roster = [
  ['VOLT', 0xffb400, 0x243044, 0x27ffff],
  ['RONIN', 0xd41b37, 0x2a1322, 0xffcb43],
  ['HALO', 0xf3faff, 0x445589, 0x28dfff],
  ['TITAN', 0x688034, 0x292d2b, 0xff7020],
  ['VIPER', 0x00b194, 0x032434, 0xdfff38],
  ['ECHO', 0xef419d, 0x371566, 0x82faff],
  ['FROST', 0x4094ff, 0xd5efff, 0x61e3ff],
  ['ANUBIS', 0x292142, 0xffb932, 0x21ffca],
  ['BRASS', 0xb95419, 0xf5b745, 0x69ff80],
  ['ONYX', 0x343546, 0x130c27, 0xff284f],
]
const black = 0x0b1020,
  steel = 0x718198,
  white = 0xe6f4ff
function smooth(x) {
  x = max(0, min(1, x))
  return x * x * (3 - 2 * x)
}
let motion = []
function resetMotion() {
  motion = []
}
function pose(bot, other, t, dt, index, frac) {
  const s = (motion[index] ??= { values: {}, frame: bot[5], clock: t })
  if (
    bot[4] === 14 &&
    s.action !== 14 &&
    g[0] &&
    g[6] !== 7 &&
    ((s.action >= 5 && s.action <= 10) || (s.action >= 15 && s.action <= 29))
  ) {
    s.finisher = bot.slice()
    s.finisher[4] = s.action
    s.finisher[6] = s.duration
    s.contactFrame = s.frame + 1
  }
  s.duration = bot[6]
  if (bot[4] !== s.action || bot[5] < s.frame) {
    if (bot[4] >= 5 && (bot[4] <= 10 || (bot[4] >= 15 && bot[4] <= 29))) {
      s.variant = bot[4] === s.lastStrike && t - s.strikeAt < 1.6 ? (s.variant + 1) % 4 : 0
      s.lastStrike = bot[4]
      s.strikeAt = t
    }
    s.action = bot[4]
  }
  s.jabSide = g[53 + index] || -1
  s.wear = g.subarray(55 + index * 3, 58 + index * 3)
  s.parts = g.subarray(69+index*3,72+index*3)
  s.chill = g[65 + index]
  s.target = other
  if (bot[4] === 11 && bot[5] === 0) s.struckBy = g[6]
  s.intro = delay > 0 ? sin(PI * smooth(((index === 0 ? 112 : 76) - delay) / 48)) : 0
  const frozen = bot[5] === s.frame && g[1] > 0
  if (!frozen) s.clock = t
  s.frame = bot[5]
  s.dt = dt
  s.frac = frozen ? 0 : frac
  s.liftFrame = other[4] === 12 ? other[5] : -1
  s.distance = Math.abs(bot[0] - other[0])
  // Carry the winning strike through contact before settling into the pose.
  if (bot[4] === 14 && bot[5] < 9 && s.finisher) {
    s.finisher[5] = s.contactFrame + bot[5] * 0.72
    robot(s.finisher, s.clock, 0, false, s)
  } else robot(bot, s.clock, 0, false, s)
}
function robot(state, t, preview = 0, alt = false, rig = null) {
  const damp = (name, value, speed = 27) => {
    if (!rig) return value
    const prev = rig.values[name] ?? value
    return (rig.values[name] = value + (prev - value) * Math.exp(-speed * rig.dt))
  }
  let [x, y, face, hp, a, f, d, vx, vy, combo, hit, id] = state
  if (rig) hp *= 100 / 150
  const headless = rig?.parts[0] >= 32
  const leadLost = rig?.parts[1] >= 32
  const rearLost = rig?.parts[2] >= 32
  const grounded = state[1] === 0
  const variant = rig?.variant || 0
  const round = a === 27,
    headbutt = a === 28,
    backfist = a === 29,
    airPunch = a === 26
  const jab = a === 5 || a === 8 || airPunch || backfist
  const striker =
    rig?.wear[0] >= 28 ? 1 : rig?.wear[1] >= 28 ? -1 : backfist ? 1 : jab ? rig?.jabSide || -1 : 1
  const high = a === 6 || round,
    sweep = a === 9,
    dive = a === 10
  if (round) a = 6
  if (airPunch || backfist) a = 5
  const special = a === 16
  if (special) a = [5, 5, 15, 8, 9, 6, 8, 7, 5, 15][id]
  let [, paint, trim, light] = roster[id]
  if (hp <= 65) paint = ((paint >> 1) & 0x7f7f7f) + ((paint >> 2) & 0x3f3f3f)
  if (hp <= 35) {
    light = 0xff481c
    trim = 0x202231
  }
  if (alt) [paint, trim] = [trim, paint]
  if (rig) {
    f += rig.frac
    x = damp('x', x, 60)
    y = damp('y', y, 53)
  }
  const bulk = [1.16, 0.93, 0.69, 1.46, 0.72, 0.74, 1.1, 0.83, 1.14, 1.18][id]
  // Spring-loaded light frames bounce faster than hydraulic heavyweights.
  const pulse = sin(t * [4, 3.5, 2.8, 2.3, 5.2, 6, 3, 2.5, 2.6, 4.7][id] + id),
    stride = a == 1 ? sin(f * 0.24) * (vx * face < 0 ? -1 : 1) : 0
  const ease = (q) => min(1, max(0, q)),
    fall = a == 13 ? smooth((f - 4) / 32) : 0
  const peak = backfist
    ? 14
    : round
      ? 17
      : headbutt
        ? 12
        : airPunch
          ? 11
          : special
            ? [10, 14, 9, 22, 8, 12, 13, 14, 18, 11][id]
            : [0, 0, 0, 0, 0, 5, 12, 8, 5, 13, 13, 0, 0, 0, 0, 9][a]
  const strike = peak ? smooth((f - peak * 0.49) / (peak * 0.48)) * smooth((peak + 10 - f) / 7) : 0
  const chamber = peak ? smooth(f / (peak * 0.59)) * smooth((peak + 15 - f) / 12) : 0
  const extend =
    high || sweep || dive || jab || headbutt
      ? strike
      : peak
        ? min(smooth((f - peak * 0.29) / (peak * 0.71)), smooth((d - f) / (d - peak - 4)))
        : 0
  const windup = peak ? sin(PI * ease(f / (peak * 0.62))) : 0
  // Keep whiffed jabs from stretching all the way to an out-of-range target.
  const limit = backfist ? 1.76 : a === 5 ? 1.53 : a === 8 ? 1.42 : 2.04
  const reach = rig ? max(0.58, min(limit, rig.distance) - 0.23) : 1.51
  const recoil = a == 11 ? 1 - ease(f / d) : 0
  const kick = [6, 9, 10].includes(a) ? extend : 0
  const injury = rig && hp <= 35 ? (1 - hp / 55) * (a <= 4 ? 1 : 0.22) : 0
  const limp = rig?.wear[2] >= 26 ? max(0, stride) : 0
  const sweepHit = [8, 9].includes(rig?.struckBy)
  const liftHit = rig?.struckBy === 15
  const stagger = recoil * (sweepHit ? -0.43 : liftHit ? 0.89 : rig?.struckBy === 5 ? 0.31 : 0.61)
  const flourishIn = rig?.intro || 0
  const drive = jab ? striker * (0.25 * extend - 0.13 * windup) : high || sweep ? -0.34 * chamber : 0
  const follow = peak ? sin(PI * smooth((f - peak - 1) / max(4, d - peak - 2))) : 0
  const duck =
    a == 3 ||
    a == 8 ||
    a == 9 ||
    (a == 4 && state.buffer && new Int32Array(state.buffer, state.byteOffset + 48, 1)[0] & 8)
  // A floor KO keeps the final orientation of the throw, including the
  // side change, instead of entering the standing knockout animation.
  const floorKO = a === 13 && !hp && g[6] === 7
  const lifting = a === 7 && !special && rig && rig.liftFrame >= 0
  const flight = lifting ? rig.liftFrame : a === 12 ? state[5] : -1
  const progress = flight < 0 ? 0 : smooth((flight + rig.frac - 5) / 14)
  const turn = flight < 0 ? 0 : (flight >= 12 ? 1 - progress : progress) * (PI - 0.68)
  const recovery = smooth((f - 30) / 14)
  const landing = a === 12 ? smooth((f - 20) / 4) * (1 - recovery) : 0
  const bounce = a === 12 ? 0.123 * sin(PI * smooth((f - 24) / 7)) : 0
  const thrower = lifting ? id : rig?.target[11]
  const hoist = [0, 3, 8].includes(thrower)
  const vault = [2, 5, 7].includes(thrower)
  const carry = flight < 0 ? 0 : sin(PI * smooth(flight / 24))
  const throwAngle =
    a === 12
      ? (0.41 * sin(PI * min(1, f / 9)) -
          (vault ? -0.5 : 1.5) * PI * smooth((f - (hoist ? 6 : 3)) / (hoist ? 18 : 21)) -
          PI * 0.5 * recovery) *
        (flight >= 12 ? -face : face)
      : 0
  // The win camera follows a short character-specific wind-up and release.
  const finale = a === 14 ? smooth((f - 12) / 54) : 0
  const flourish = sin(PI * finale)
  const victoryRise = flourish * [0.09, 0, 0.26, 0, 0.04, 0.57, 0.07, 0.17, 0.04, 0.28][id]
  const victorySpin = finishStyle && [1, 2, 4, 5, 7, 9].includes(id) ? 2 * PI * finale : 0
  // Swept feet lead the rotation. The pelvis settles on impact, then
  // tucks under the chest as the fighter rises back into guard.
  const trip = a === 30
  const rise = trip ? smooth((f - 22) / 14) : 0
  const roll = trip ? smooth(f / 16) * (1 - rise) : 0
  const tuck = trip ? sin(PI * rise) : 0
  const settle = trip ? .09 * sin(PI * smooth((f - 16) / 6)) : 0
  const root = trip
    ? tr(tr(identity, x, y + 1 - .63 * roll + settle - .17 * tuck, 0,
        face * (roll * PI * .5 - .27 * tuck)), 0, -1)
    : floorKO
    ? tr(tr(identity, x, 0.36 + 0.084 * sin(PI * smooth(f / 13)), 0, -face * PI * 0.5), 0, -1)
    : a == 12
      ? tr(tr(identity, x, y + 1 - 0.64 * landing + bounce, 0, throwAngle), 0, -1)
      : tr(
          identity,
          x - face * 0.72 * fall,
          y +
            victoryRise +
            fall * 0.33 +
            0.56 * sin(PI * fall) +
            0.11 * sin(PI * smooth((f - 36) / 11)) * fall +
            (lifting && vault ? carry * 0.19 : 0),
          0,
          fall * 1.57 * face,
        )
  for (let i = 0; i < 3; i++) root[i] *= face
  if (a === 14) victoryBurst(root, id, f, light, paint, finishStyle)
  if (rig?.chill > 0 && hp > 0) {
    const size = smooth(rig.chill / 22)
    for (let j = 0; j < 9; j++) {
      const phase = t * 3 + j * 2.4
      draw(
        blade,
        root,
        j % 2 ? 0x7ad4ff : white,
        0.07 * size,
        0.19 * size,
        0.05 * size,
        0.57 * cos(phase),
        0.17 + (j % 4) * 0.16,
        0.48 * sin(phase),
        phase,
        0,
        0,
        1.24,
      )
    }
  }
  if (special) superFx(root, id, f, d, light, t, !!state[15])
  const flip =
    special && id === 5 ? -2 * PI * smooth((f - 2) / 18) : id === 5 && !finishStyle ? 2 * PI * finale : 0
  const stanceTurn = special && id === 1 ? 0.96 * windup - 0.76 * extend : 0
  const spin = backfist
    ? striker * (2 * PI * smooth((f - 1) / 13) - 0.42 * windup + 0.53 * follow)
    : round
      ? 2 * PI * smooth((f - 1) / 17)
      : 0
  const salute = a === 14 ? smooth((f - 21) / 49) : 0
  const m = tr(
    tr(root, 0, 1, 0, flip),
    0,
    -1,
    0,
    0,
    -0.34 -
      preview +
      stanceTurn +
      0.21 * flourishIn * sin(id * 2.7) -
      turn +
      spin +
      victorySpin -
      salute * (finishStyle ? 0.31 : 0.09) +
      (high || dive ? 0.23 * kick : 0),
  )
  emit = true
  scuff = min(0.94, (100 - hp) * 0.011)
  flash = hit * 0.046
  const B = (p, c, w, h, d, ...args) => draw(box, p, c, w, h, d, ...args)
  const T = (p, c, w, h, d, ...args) => draw(tube, p, c, w, h, d, ...args)
  const O = (p, c, w, h, d, ...args) => draw(orb, p, c, w, h, d, ...args)
  const L = (p, c, w, h, d, X, Y, Z, r = 0) => draw(box, p, c, w, h, d, X, Y, Z, r, 0, 0, 1.45)
  const spike = (p, c, w, h, X, Y, Z, r = 0, rx = 0) => draw(horn, p, c, w, h, w, X, Y, Z, r, 0, rx)
  const stance = [0.86, 0.79, 1.02, 0.72, 0.68, 0.94, 0.89, 0.98, 0.79, 0.84][id]
  const hover = id == 2 && grounded && a <= 1 ? 0.084 + 0.054 * pulse : 0
  const hipY = damp(
    'height',
    stance - (leadLost && rearLost ? .51 : 0) +
      hover +
      salute * (id === 2 ? 0.36 : id === 3 ? -0.17 : 0.035) -
      (rig?.wear[2] >= 26 ? 0.09 : 0) -
      0.093 * limp -
      0.087 * injury -
      (sweepHit ? 0.27 : 0.052) * recoil -
      0.094 * follow -
      (a === 12 ? 0.32 * sin(PI * recovery) : 0) +
      (sweep ? (0.47 - stance + 0.36) * chamber : high ? 0.12 * chamber : airPunch ? 0.15 * extend : 0) -
      (lifting ? (hoist ? 0.32 : 0.22) * sin(PI * min(1, flight / 11)) : 0) +
      0.033 * pulse -
      (duck ? 0.36 : 0) +
      0.044 * stride * stride -
      0.078 * windup,
    32,
  )
  const hipX = damp(
    'hip',
    (headbutt ? 0.31 : jab ? 0.232 : high ? 0.19 : 0.06) * extend -
      0.145 * recoil -
      0.122 * windup +
      0.03 * pulse +
      0.072 * follow,
  )
  const pelvis = tr(m, hipX, hipY, 0, -0.077 * limp, drive)
  const restLean = [-0.15, -0.34, 0.04, -0.32, -0.48, -0.17, -0.16, 0.04, -0.12, -0.31][id]
  const body = tr(
    pelvis,
    0,
    0,
    0,
    damp(
      'lean',
      restLean -
        0.16 * extend +
        (sweep ? -0.31 : dive ? 0.73 : round ? 0.95 : 0.82) * kick +
        (jab ? -0.27 * extend + 0.19 * windup : 0) +
        (headbutt ? 0.27 * windup - (0.72 + restLean) * extend : 0) +
        (airPunch ? -0.49 * extend : 0) +
        (lifting ? -0.54 * sin(PI * min(1, (flight + 2) / 12)) - 0.66 * smooth((flight - 15) / 7) : 0) +
        stagger -
        injury * (0.19 + 0.085 * sin(t * 9)) +
        0.092 * follow +
        flourishIn * (id % 2 ? 0.15 : -0.14) +
        flourish * [-0.25, -0.61, 0.12, -0.29, -0.48, 0.06, -0.18, 0.12, -0.23, -0.37][id] +
        (a == 15 ? 0.32 * extend : 0) +
        0.11 * windup +
        0.033 * pulse,
      35,
    ),
    damp(
      'torque',
      -0.18 +
        drive * 0.58 +
        extend * (jab ? striker * 0.37 : high || sweep ? -0.26 : 0.41) +
        (lifting ? (hoist ? 0.25 : 0.52) * carry : 0) +
        recoil * (sweepHit ? 0.24 : -0.3),
      45,
    ),
  )
  B(pelvis, trim, 0.39, 0.25, 0.49 * bulk)
  for (let j = 0; j < 3; j++) T(body, j == 1 ? steel : black, 0.34, 0.085, 0.38 * bulk, 0, 0.115 + j * 0.08)
  draw(armor, body, trim, 0.5 * bulk, 0.36, 0.59 * bulk, 0, 0.44, 0)
  draw(armor, body, paint, 0.53 * bulk, 0.31, 0.66 * bulk, 0.038, 0.54, 0, 0.12)
  T(body, black, 0.24, 0.09, 0.24, 0.28 * bulk, 0.5, 0, -1.57)
  T(body, light, 0.165, 0.105, 0.165, 0.31 * bulk, 0.5, 0, -1.57, 0, 0, 1.4)
  T(body, steel, 0.23, 0.22, 0.23, 0, 0.74, 0)
  let head = tr(
    body,
    (id == 3 ? 0.337 : 0.084) + (headbutt ? 0.065 * extend : 0),
    id == 3 ? 0.801 : 0.9,
    0,
    0.09 +
      (headbutt ? 0.25 * extend - 0.23 * windup : 0) +
      stagger * 0.28 -
      injury * 0.11 -
      (high || dive ? 0.49 * kick : 0),
    0.16 + preview * 0.5,
  )
  if (headless) {
    // Keep the entire helmet assembly, including its fighter-specific attachments.
    const launch = rig.launch ??= { t, x:head[12], y:head[13], dir:-face }
    const age = t - launch.t
    const flight = (2.55 + Math.sqrt(6.5025 + 19.6*(launch.y-.27))) / 9.8
    const after = max(0,age-flight)
    const spinTime = min(age,flight) + .21*(1-Math.exp(-after*5))
    const h = age < flight ? launch.y + 2.55*age - 4.9*age*age :
      .27 + .25*Math.abs(sin(after*10))*Math.exp(-after*4)
    head = tr(identity, launch.x + launch.dir*1.52*spinTime, h,
      .43*spinTime, launch.dir*spinTime*8, spinTime*3)
    const neck=tr(body,0,.84,0)
    T(neck,black,.26,.09,.26)
    T(neck,0xff5322,.17,.1,.17,0,.018,0,0,0,0,1.48)
    tornWires(neck,1,t)
    aura(neck[12],neck[13],neck[14]+.14,0xff500c,.49,.5+.28*sin(44*t))
  }
  if (id == 8) {
    T(head, paint, 0.44, 0.38, 0.44)
    O(head, trim, 0.43, 0.22, 0.43, 0, 0.15, 0)
  } else if (id == 2 || id == 5 || id == 4) O(head, paint, 0.47, 0.45, 0.44)
  else draw(helm, head, paint, 0.48, 0.43, 0.445, 0, 0, 0, -0.07)
  B(head, black, 0.19, 0.175, 0.397, 0.151, 0.006, 0, -0.13)
  B(head, trim, 0.23, 0.13, 0.26, 0.115, -0.127, 0, 0.12)
  if ([0, 3, 8].includes(id)) {
    T(head, trim, 0.24, 0.12, 0.24, 0.23, 0.015, 0, -1.57)
    T(head, black, 0.19, 0.13, 0.19, 0.246, 0.015, 0, -1.57)
    T(head, light, 0.131, 0.14, 0.131, 0.255, 0.015, 0, -1.57, 0, 0, 1.65)
  } else L(head, light, 0.037, 0.048, 0.36, 0.25, 0.022, 0, -0.1)
  fittings(m, id, paint, trim, light, body, head, pelvis, t)
  if (id == 1) {
    T(head, black, 0.834, 0.045, 0.834, 0, 0.178, 0, -0.09)
    draw(kasa, head, paint, 0.828, 0.24, 0.828, 0.009, 0.303, 0, -0.09)
    draw(ring, head, 0xffbf55, 0.838, 0.017, 0.838, 0, 0.197, 0, -0.09)
    T(head, trim, 0.106, 0.064, 0.106, 0.018, 0.423, 0)
    T(body, paint, 0.57, 0.147, 0.55, 0, 0.74, 0)
  }
  if (id == 2) draw(ring, head, light, 0.57, 0.034, 0.57, 0, 0.34 + pulse * 0.034, 0, 0.15, 0, 0, 1.5)
  if (id == 3) B(head, trim, 0.58, 0.13, 0.52, 0.025, 0.17, 0)
  if (id == 4) for (let j of [-1, 1]) L(head, light, 0.053, 0.064, 0.186, 0.265, 0.035, j * 0.126, -0.22)
  if (id == 4 || id == 7) B(head, trim, 0.34, 0.135, 0.21, 0.286, -0.086, 0, -0.2)
  if (id == 6)
    for (let i = 0; i < 5; i++)
      spike(head, light, 0.16, 0.34 + i * 0.033, 0.12 - i * 0.084, 0.245, 0, 0.3 + i * 0.16)
  if (id == 9) {
    draw(helm, head, black, 0.38, 0.453, 0.443, 0.131, -0.036, 0, -0.17)
    draw(blade, head, paint, 0.134, 0.417, 0.17, 0.252, 0.038, 0, 0.12)
    for (const s of [-1, 1]) {
      const mask = tr(head, 0.253, 0, s * 0.105, 0, s * 0.43)
      draw(blade, mask, trim, 0.157, 0.298, 0.163, 0.025, -0.103, 0, 2.77)
      draw(armor, mask, paint, 0.139, 0.108, 0.223, 0.022, 0.104, 0, -0.166, 0, s * 0.42)
      L(mask, light, 0.041, 0.039, 0.203, 0.073, 0.031, 0, -0.18)
      for (let j = 0; j < 3; j++) B(mask, black, 0.045, 0.095, 0.019, 0.082, -0.103, j * 0.043 * s, -0.22)
      const fang = tr(body, 0.133, 0.611, s * 0.382, 0, 0, s * 0.52)
      for (let j = 0; j < 3; j++)
        draw(
          blade,
          fang,
          j == 1 ? trim : paint,
          0.281,
          0.48,
          0.134,
          -0.196 + j * 0.159,
          0.052,
          0.109 * s,
          0.52 - j * 0.4,
        )
    }
  }
  for (let s of [-1, 1]) {
    signature(id, t, m, body, head, pelvis, s, paint, trim, light, special ? 1.67 : 1 + extend * 0.44)
    const side = s * 0.208
    T(head, trim, 0.198, 0.067, 0.198, -0.044, 0, side, 0, 0, PI / 2)
    T(head, light, 0.095, 0.075, 0.095, -0.044, 0, side, 0, 0, PI / 2, 1.2)
    if (id == 0) B(head, black, 0.039, 0.273, 0.045, -0.145, 0.199, side, 0.31)
    if (id == 3 || id == 8) {
      T(body, trim, 0.161, 1.02, 0.161, -0.37, 0.67, 0.23 * s, 0.08)
      T(body, black, 0.161, 0.106, 0.161, -0.41, 1.16, 0.23 * s, 0.08)
    }
    if (id == 5) {
      B(
        head,
        id == 7 ? black : paint,
        0.124,
        id == 7 ? 0.46 : 0.62,
        0.109,
        -0.09,
        0.325,
        side,
        0.21 + s * 0.09,
        0,
        s * 0.22,
      )
      L(head, id == 7 ? trim : light, 0.026, 0.29, 0.068, -0.03, 0.346, side * 1.13, 0.21 + s * 0.09)
    }

    for (let j = 0; j < 3; j++)
      B(body, black, 0.031, 0.024, 0.09, 0.27 * bulk, 0.44 + j * 0.057, s * 0.229 * bulk)

    function link(from, to, w, c, leg) {
      const [u, v, z] = from,
        dx = to[0] - u,
        dy = to[1] - v,
        dz = to[2] - z,
        len = hypot(dx, dy, dz)
      const p = tr(m, u + dx / 2, v + dy / 2, z + dz / 2, atan2(-dx, dy), 0, atan2(dz, hypot(dx, dy)))
      T(p, steel, w * 0.66, len, w * 0.66)
      draw(armor, p, c, w * 1.14, len * 0.87, w * 1.04)
      draw(tube, p, black, w * 0.94, len * 0.11, w * 0.94, 0, -len * 0.333, 0)
      for (let j of [-1, 1])
        draw(tube, p, steel, w * 0.128, len * 0.8, w * 0.128, w * 0.36 * j, 0, s * w * 0.31)
      T(p, trim, w * 1.08, len * 0.13, w * 1.08, 0, len * 0.31, 0)
      if (leg) {
        const shellWidth = slim ? 1.31 : 1.17
        draw(skirt, p, paint, w * shellWidth, len * 0.59, w * shellWidth, 0, -len * 0.055, 0, PI)
        draw(blade, p, trim, w * 0.55, len * 0.76, w * 0.27, 0, 0, w * 0.51 * s, PI)
        L(p, light, w * 0.115, len * 0.39, 0.014, 0, 0, w * 0.634 * s)
        for (let edge of [-1, 1])
          T(
            p,
            steel,
            w * 0.136,
            w * 0.043,
            w * 0.136,
            w * 0.306 * edge,
            len * 0.164,
            w * 0.46 * s,
            0,
            0,
            PI / 2,
          )
        // Matching forearm and shin plates come off with the casing.
        if (id === 3) {
          draw(plate, p, paint, w * 1.53, len * 0.74, w * 1.47, 0, 0.018)
          for (let j = -1; j <= 1; j++)
            draw(
              box,
              p,
              j === 0 ? 0xfcb830 : black,
              w * 1.21,
              0.044,
              0.021,
              0,
              j * 0.085,
              s * w * 0.742,
              -0.29,
            )
        } else if (id === 4 || id === 1) {
          for (let j = 0; j < 3; j++) {
            const ridge = tr(p, -w * (0.32 - j * 0.16), len * (0.21 - j * 0.18), s * w * 0.46, 0.23)
            draw(id === 4 ? blade : skirt, ridge, paint, w * 1.22, len * 0.39, w * 0.43)
            draw(box, ridge, id === 4 ? light : 0xf0af45, w * 0.78, 0.018, 0.014, 0, -0.045, s * w * 0.209)
          }
        } else if (id === 8) {
          for (let j of [-1, 1]) {
            draw(tube, p, trim, w * 1.38, 0.067, w * 1.38, 0, j * len * 0.235)
            draw(tube, p, steel, 0.05, len * 0.5, 0.05, j * w * 0.38, 0, s * w * 0.51)
          }
        } else if (id === 2 || id === 5 || id === 9) {
          const fin = tr(p, -w * 0.51, 0.037, s * w * 0.29, id === 9 ? 0.81 : 0.48)
          draw(blade, fin, paint, w * 0.89, len * 0.94, w * 0.51)
          draw(blade, fin, light, w * 0.38, len * 0.75, w * 0.19, 0, 0, s * w * 0.21, 0, 0, 0, 1.2)
        } else if (id === 7) {
          for (let j = 0; j < 3; j++)
            draw(ring, p, trim, w * 1.46, 0.029, w * 1.45, 0, len * (0.18 - j * 0.16))
        }
        if (id === 6)
          for (let j = 0; j < 3; j++) {
            const ice = tr(p, (j - 1) * w * 0.327, -len * 0.17, s * w * 0.42, 2.77 + j * 0.33, 0, -s * 0.55)
            draw(blade, ice, 0x71dfff, 0.148, 0.326, 0.124)
            draw(blade, ice, white, 0.069, 0.245, 0.052, 0, 0.066, 0.049 * s)
          }
      }
    }
    const front = s < 0
    const slim = [2, 4, 5, 7].includes(id),
      heavy = [0, 3, 8].includes(id)
    const strikingLeg = leadLost ? -1 : 1
    const k = s === strikingLeg ? kick : 0
    if (s > 0 ? leadLost : rearLost) {
      const hip = tr(m,hipX,hipY-.08,s*.18)
      T(hip,steel,.24,.14,.24)
      T(hip,black,.19,.16,.19)
      T(hip,0xff6532,.13,.12,.13,0,-.04,0,0,0,0,1.52)
      tornWires(hip,s,t)
      // Emergency stabilizers keep a damaged chassis upright.
      const plume = .18 + .035*sin(t*47+s)
      draw(horn,hip,light,.15,plume*2,.15,0,-.21,0,PI,0,0,1.5)
      aura(hip[12],hip[13]-.26,hip[14],light,.45,.65)
    } else {
    const foot = [
      (s === strikingLeg ? 0.49 + (1 - stance) * 0.57 : -0.45 - (1 - stance) * 0.56) + s * stride * 0.265 + k * 1.02,
      0.13 +
        hover +
        max(0, s * cos(f * 0.24)) * (a == 1 ? 0.17 : 0) +
        k * (a == 9 ? 0.08 : a == 10 ? 0.17 : 1.16) +
        (y > 0.01 && !k ? (front ? 0.36 : 0.18) : 0),
      s * 0.21,
    ]
    if ((leadLost || rearLost) && !k) foot[0] *= .23
    foot[0] += (reach - 0.14 - foot[0]) * k
    foot[1] += 0.32 * windup * (s === strikingLeg && [6, 9, 10].includes(a) ? 1 : 0)
    if (high || sweep || dive || airPunch) {
      const chambered = chamber * (1 - strike)
      if (s === strikingLeg && !airPunch) {
        const height = high
          ? round
            ? 1.77
            : 1.55 + [0.09, -0.08, 0.16, 0.03][variant]
          : sweep
            ? 0.225
            : 0.29
        foot[0] =
          foot[0] * (1 - chamber) + (0.18 + hipX) * chambered + min(round ? 1.71 : 1.59, max(0.96, reach - 0.06)) * strike
        foot[1] = 0.13 * (1 - chamber) + (sweep ? 0.19 : 0.68) * chambered + height * strike
        foot[2] += (sweep ? 0.44 : 0.15) * chambered
      } else {
        foot[0] += chamber * (sweep ? 0.32 : airPunch ? -0.43 : dive ? -0.31 : 0.24)
        if (airPunch || dive) foot[1] += chamber * (s === strikingLeg ? 0.25 : 0.14)
      }
    }
    if (trip) {
      foot[0] *= 1 - .76 * roll
      foot[1] += (.14 + s * .09) * sin(PI * smooth(f / 16)) + .31 * tuck
    }
    if (a === 12) {
      foot[0] *= 1 - 0.57 * smooth(f / 7)
      foot[1] += (s === strikingLeg ? 0.39 : 0.18) * sin(PI * smooth(f / 25))
    }
    for (let i = 0; i < 3; i++) foot[i] = damp('foot' + s + i, foot[i], k ? 89 : 35)
    if (rig && s === strikingLeg && grounded && !k && !trip && a !== 12 && a !== 13) {
      const room = max(0.065, (rig.distance * 0.5 - ([4, 7, 9].includes(id) ? 0.42 : 0.337)) / 0.945)
      rig.values['foot' + s + 0] = foot[0] = min(foot[0], room)
    }
    if (special && id == 5 && s === strikingLeg) foot[0] *= cos(flip)
    const knee = [
      (foot[0] + hipX) * 0.5 + 0.16 + (duck ? 0.16 : 0) + k * 0.08,
      (hipY + foot[1]) * 0.5 + 0.14 * k,
      s * 0.26,
    ]
    if (s === strikingLeg && (high || sweep || dive)) {
      const fold = chamber * (1 - strike)
      knee[0] += 0.37 * fold - (duck ? 0.53 : 0.23) * strike
      knee[1] += (sweep ? 0.08 : 0.48) * fold - 0.11 * strike
    }
    link([hipX, hipY, s * 0.16], knee, 0.227 * bulk, trim)
    if (rig?.wear[2] >= 26) {
      link(knee, foot, 0.135 * bulk, black)
      T(m, 0xff5418, 0.155, 0.069, 0.155, knee[0], knee[1] - 0.12, knee[2], 0, 0, 0, 1.34)
    } else link(knee, foot, 0.26 * bulk, paint, true)
    O(m, black, 0.25, 0.25, 0.26, ...knee)
    const joint = tr(m, ...knee)
    draw(armor, joint, paint, 0.229, 0.286, 0.28, 0.087, 0, 0, -0.18)
    T(joint, trim, 0.189, 0.044, 0.189, 0, 0, s * 0.139, 0, 0, PI / 2)
    T(joint, steel, 0.108, 0.046, 0.108, 0, 0, s * 0.154, 0, 0, PI / 2)
    B(joint, black, 0.069, 0.019, 0.016, 0, 0, s * 0.179, -0.58)
    if (slim) draw(blade, joint, paint, 0.189, 0.417, 0.117, 0.066, 0.122, s * 0.102, 0.34)
    const boot = tr(
      m,
      ...foot,
      k * (dive ? -0.41 : sweep ? 0.04 : round ? 0.3 : 0.48),
      front && (high || sweep) ? -(round ? 1.47 : 1.11) * chamber : jab ? 0.32 * drive : 0,
      -0.52 * k,
    )
    if (s === strikingLeg && k > 0.19 && (high || sweep || dive)) {
      const flick = smooth((f - peak * 0.55) / (peak * 0.45))
      const trail = sin(PI * smooth((f - peak * 0.53) / (peak * 0.92)))
      const tip = tr(m, ...foot)
      aura(tip[12], tip[13], tip[14] + 0.15, light, 0.76, 0.76 * trail)
      for (let j = 0; j < 2; j++) {
        const sweepPlane = sweep ? tr(m, 0, 0.19, 0, 0, 0, 1.57) : m
        const angle = sweep ? -0.21 + flick * 0.43 : atan2(foot[1] - hipY, foot[0] - hipX)
        const rad = hypot(foot[0] - hipX, sweep ? 0 : foot[1] - hipY)
        arc(
          sweepPlane,
          hipX,
          sweep ? 0 : hipY,
          rad + 0.24 - j * 0.1,
          angle - (round ? 1.33 : 0.81) * flick,
          angle,
          light,
          (j ? 0.012 : 0.037) * trail,
          sweep ? 0 : 0.24,
        )
      }
    }
    if (id == 2) {
      draw(blade, boot, paint, 0.15, 0.46, 0.152, 0.025, 0.11, 0, 3.29)
      draw(ring, boot, light, 0.39, 0.014, 0.39, 0, -0.12, 0, 0, 0, 0, 1.5)
    } else {
      B(boot, black, 0.49, 0.103, 0.293, 0.074, -0.077, 0)
      draw(skirt, boot, paint, 0.51, 0.22, 0.31, 0.064, 0.018, 0)
      for (let j = -2; j <= 2; j++) B(boot, trim, 0.066, 0.059, 0.304, 0.075 + j * 0.091, -0.083, 0)
      B(boot, trim, 0.145, 0.118, 0.29, 0.245, -0.019, 0)
      if (id == 5) {
        for (let j = 0; j < 4; j++)
          T(boot, j % 2 ? trim : light, 0.213, 0.033, 0.213, 0, 0.126 + j * 0.053, 0)
        for (let j of [-1, 1])
          T(boot, light, 0.123, 0.032, 0.123, j * 0.148, 0.027, 0.147 * s, 0, 0, PI / 2, 1.32)
      }
      if ([4, 7, 9].includes(id))
        for (let j = -1; j < 2; j++)
          draw(blade, boot, trim, 0.123, 0.218, 0.094, 0.318, -0.038, j * 0.099, -1.89)
      if (id === 9) {
        draw(skirt, boot, paint, 0.47, 0.29, 0.424, 0.012, 0.123, 0, -0.11)
        draw(armor, boot, trim, 0.427, 0.25, 0.371, 0, 0.235, 0)
        draw(armor, boot, 0xb40e37, 0.462, 0.056, 0.391, 0, 0.224, 0)
        for (let j = 0; j < 2; j++)
          draw(
            blade,
            boot,
            paint,
            0.175,
            0.369,
            0.189,
            -0.182,
            0.243 + j * 0.079,
            s * 0.096,
            0.87 + j * 0.339,
          )
        for (let j = -1; j <= 1; j++)
          draw(blade, boot, 0xd0183b, 0.086, 0.237, 0.076, 0.336, -0.031, j * 0.099, -1.89)
        draw(blade, m, trim, 0.247, 0.434, 0.295, knee[0] + 0.127, knee[1] + 0.081, knee[2], -0.29)
        draw(
          blade,
          m,
          light,
          0.049,
          0.297,
          0.078,
          knee[0] + 0.177,
          knee[1] + 0.082,
          knee[2] + s * 0.106,
          -0.29,
        )
      }
      if (id == 6)
        for (let j = 0; j < 4; j++)
          draw(
            blade,
            boot,
            j % 2 ? light : paint,
            0.149,
            0.313,
            0.107,
            -0.137,
            0.144,
            s * 0.075,
            0.51 + j * 0.26,
          )
    }
    }
    const arm = tr(body, id == 3 ? -0.176 : 0, id == 3 ? 0.445 : 0.561, s * 0.392 * bulk)
    const armWear = rig?.wear[s < 0 ? 0 : 1] || 0
    if (armWear >= 28 || (a === 13 && f > 13 && s === 1)) {
      T(arm, black, 0.33, 0.213, 0.33, 0, 0, s * 0.035, 0, 0, PI / 2)
      T(arm, steel, 0.24, 0.221, 0.24, 0, 0, s * 0.049, 0, 0, PI / 2)
      T(arm, 0xff4318, 0.133, 0.226, 0.133, 0, 0, s * 0.056, 0, 0, PI / 2, 1.55)
      tornWires(arm, s, t)
      damaged(m, arm, 18, t, s)
      continue
    }
    const shoulder = [arm[12] - m[12], arm[13] - m[13], arm[14] - m[14]]
    const base = [0, 4, 8].map((i) => shoulder[0] * m[i] + shoulder[1] * m[i + 1] + shoulder[2] * m[i + 2])
    const punch = a == 7 || ((a == 5 || a == 8 || a == 15) && s === striker) ? extend : 0
    const guard = a == 4,
      win = a == 14
    const hand = [
      hipX +
        (guard ? 0.49 : front ? 0.72 : id == 1 ? 0.121 : 0.426) +
        punch * (a == 15 ? 0.02 : front ? 0.57 : 0.78) -
        recoil * 0.53,
      hipY +
        (win ? 1.32 : guard ? 0.87 : front ? 0.555 : id == 1 ? 0.186 : 0.405) +
        pulse * 0.039 +
        punch * (a == 15 ? 0.93 : a == 8 ? -0.22 : 0.016) -
        recoil * 0.36,
      s * (guard ? 0.18 : 0.32) - s * punch * 0.17,
    ]
    if (special && id === 3) {
      hand[1] += windup * 0.813 - extend * 0.596
      hand[0] += 0.17 * extend
    }
    if (special && id === 7) hand[1] += 0.31 * s * extend
    if (special && id === 8) hand[0] += 0.165 * extend
    if (special && id === 1) hand[1] += 0.299 * cos((PI * f) / d) * extend
    if (!guard && !win && !punch) {
      const pose = [
        [0.54, 0.431, 0.556, 0.428],
        [0.866, 0.504, 0.213, 0.257],
        [0.445, 0.164, -0.203, 0.163],
        [0.811, 0.051, 0.251, -0.366],
        [0.839, 0.371, 0.181, 0.002],
        [0.717, 0.802, 0.417, 0.524],
        [0.677, 0.61, 0.486, 0.466],
        [0.775, 0.625, 0.51, 0.315],
        [0.718, 0.372, 0.315, 0.249],
        [0.871, 0.63, 0.269, 0.216],
      ][id]
      hand[0] += (pose[front ? 0 : 2] - (front ? 0.72 : id == 1 ? 0.121 : 0.426)) * (1 - extend)
      hand[1] += (pose[front ? 1 : 3] - (front ? 0.555 : id == 1 ? 0.186 : 0.405)) * (1 - extend)
      hand[2] = s * (id == 3 ? 0.67 : id == 2 ? 0.59 : 0.367)
    }
    hand[0] += (reach - hand[0]) * punch - 0.15 * windup
    hand[1] += 0.042 * sin(t * 5 + s) + 0.04 * stride
    if (id === 7 && !front && !guard && !win) hand[2] += 0.19 * (1 - punch)
    if (jab) {
      const hook = variant === 2 && !backfist
      if (s === striker) {
        hand[0] -= 0.15 * windup
        if (backfist) {
          hand[2] += s * (0.53 * sin(PI * strike) - 0.21 * punch)
          hand[1] += (hipY + 0.58 - hand[1]) * punch
        }
        hand[1] +=
          (backfist ? 0.06 : airPunch ? -0.65 : a === 8 ? -0.05 : [0.18, 0.08, 0.23, 0.28][variant]) * punch
        hand[2] += s * (hook ? 0.32 * sin(PI * strike) : 0.04)
      } else {
        hand[0] += (0.41 - hand[0]) * extend
        hand[1] += (hipY + 0.72 - hand[1]) * extend
        hand[2] = s * (0.35 + 0.09 * extend)
        if (airPunch) hand[0] -= 1.09 * extend
      }
    }
    if (special && id === 6) {
      hand[0] += (0.89 - hand[0]) * extend
      hand[1] += (1.24 - hand[1]) * extend
      hand[2] += (s * 0.2 - hand[2]) * extend
    }
    if (headbutt) {
      // Draw both elbows behind the driving shoulder line.
      hand[0] += (hipX - 0.24 - hand[0]) * extend
      hand[1] += (hipY + 0.24 - hand[1]) * extend
      hand[2] += (s * 0.55 - hand[2]) * extend
    }
    if (high || sweep || dive) {
      hand[0] += ((front ? 0.37 : sweep ? -0.87 : -0.88) - hand[0]) * chamber
      hand[1] += (hipY + (front ? 0.72 : sweep ? 0.1 : 0.34) - hand[1]) * chamber
      hand[2] = s * (0.37 + 0.17 * chamber)
    }
    if (lifting) {
      const grip = 1 - smooth((flight - (hoist ? 16 : 13)) / 7)
      const dx = rig.target[0] - x
      hand[0] = grip * dx * m[0] + (1 - grip) * 0.71 - 0.12 * carry
      hand[1] =
        grip * min(hipY + (hoist ? 1.52 : 1.36), rig.target[1] + (vault ? 0.86 : 1.03)) + (1 - grip) * 0.52
      hand[2] = s * (0.25 + 0.07 * carry) + grip * dx * m[8]
    }
    if (flourishIn) {
      const open = [2, 4, 7, 9].includes(id)
      hand[0] += flourishIn * (open ? 0.43 : s * 0.14)
      hand[1] += flourishIn * (open ? s * 0.32 : 0.22 + 0.19 * sin(id + s))
      hand[2] += s * flourishIn * (open ? 0.56 : 0.13)
    }
    hand[1] -= injury * (0.18 + 0.08 * sin(t * 7 + s))
    if (a === 2) hand[1] += 0.171
    if (airPunch && s === striker) hand[1] -= max(0, y - 0.75) * 0.32 * extend
    if (win) {
      // Individual victory stances, mirrored to favour the remaining arm.
      const lead = rig.wear[0] >= 28 ? true : rig.wear[1] >= 28 ? false : !!finishStyle
      const strong = front === lead
      const [hx, hy, hz] = [
        [
          [0.21, 1.32, 0.42],
          [0.83, 0.72, 0.44],
        ],
        [
          [0.16, 0.83, 0.21],
          [-0.51, 0.19, 0.61],
        ],
        [
          [0.01, 0.92, 0.99],
          [0.44, 1.24, 0.57],
        ],
        [
          [0.73, 1.03, 0.62],
          [0.74, -0.29, 0.69],
        ],
        [
          [0.88, 0.65, 0.31],
          [-0.47, 0.96, 0.53],
        ],
        [
          [0.47, 1.35, 0.33],
          [0.92, 0.56, 0.52],
        ],
        [
          [0.38, 1.29, 0.44],
          [0.21, 0.66, 0.29],
        ],
        [
          [0.93, 0.79, 0.38],
          [0.13, 1.32, 0.58],
        ],
        [
          [0.42, 1.28, 0.55],
          [0.72, 0.76, 0.59],
        ],
        [
          [-0.21, 1.25, 0.61],
          [0.94, 0.76, 0.56],
        ],
      ][id][finishStyle]
      const openBoth = [2, 3, 6, 8].includes(id)
      if (id === 0 || id === 8) {
        hand[0] += flourish * (0.27 + 0.21 * sin(f * 0.31 + s * 1.57))
        hand[1] += 0.31 * flourish
      } else if (id === 3 || id === 6 || id === 9) {
        hand[1] += flourish * (finishStyle ? -0.37 : 0.63)
        hand[2] += s * 0.26 * flourish
      } else {
        hand[0] += 0.21 * flourish * cos(f * 0.13)
        hand[2] += s * 0.45 * flourish
      }
      hand[0] += salute * ((strong || openBoth ? hx : finishStyle ? -0.32 : 0.45) - hand[0])
      hand[1] += salute * (hipY + (strong || openBoth ? hy : 0.16) + 0.055 * pulse - hand[1])
      hand[2] += salute * (s * (strong || openBoth ? hz : 0.53) - hand[2])
    }
    if (grounded) hand[1] = max(hand[1], id == 3 ? 0.319 : 0.214)
    if (rig && !punch && !win && !lifting)
      hand[0] = min(hand[0], rig.distance * 0.5 - ([4, 7, 9].includes(id) ? 0.42 : heavy ? 0.303 : 0.203))
    for (let i = 0; i < 3; i++) hand[i] = damp('hand' + s + i, hand[i], punch ? 112 : guard ? 47 : 26)
    const elbow = [
      (base[0] + hand[0]) / 2 - 0.09 * (1 - punch),
      (base[1] + hand[1]) / 2 - (win ? 0.07 : 0.343) * (1 - punch),
      s * (0.47 - 0.19 * punch),
    ]
    if (jab && s === striker)
      elbow[2] += s * ((variant === 2 ? 0.48 : 0.12) * sin(PI * strike) + 0.08 * strike)
    if (id === 7 && !front) elbow[2] += 0.12 * (1 - punch)
    link(base, elbow, 0.182 * bulk, black)
    link(elbow, hand, 0.25 * bulk, paint, true)
    O(m, steel, 0.212, 0.212, 0.212, ...elbow)
    const fist = tr(
      m,
      ...hand,
      (front ? -0.24 : 0.27) * (1 - punch) + (airPunch ? -0.45 : 0) * punch,
      0,
      s * (backfist ? -1.51 : 0.71) * punch,
    )
    if (backfist && punch > 0.1) {
      const plane = tr(m, 0, hand[1], 0, 0, 0, PI / 2)
      const angle = atan2(hand[2], hand[0])
      const radius = hypot(hand[0], hand[2])
      const trail = punch * smooth((21 - f) / 6)
      arc(plane, 0, 0, radius, angle + s * 1.95, angle, light, 0.046 * trail, 0)
      arc(plane, 0, 0, radius + 0.07, angle + s * 1.37, angle, light, 0.014 * trail, 0.075)
      aura(fist[12], fist[13], fist[14], light, 0.82, trail)
    }
    const size = bulk * (id == 0 || id == 8 ? 0.382 : 0.29)
    if (id == 8) {
      pistonGlove(fist, s, paint, trim, light)
    } else {
      const open = [2, 4, 7, 9].includes(id)
      const closure = damp(
        'grip' + s,
        a === 7
          ? lifting
            ? 0.92 * (1 - smooth((flight - 15) / 6))
            : smooth((f - 5) / 3)
          : guard
            ? 0.47
            : open
              ? 0.12 + 0.83 * punch + 0.055 * pulse + 0.54 * kick
              : 0.91 + 0.055 * pulse,
        42,
      )
      mechanicalHand(fist, s, id, paint, trim, light, size, closure, (1 - closure) * 1.13)
    }
    if (armWear >= 13) damaged(m, arm, 49, t, s)
    if (armWear >= 13) {
      T(arm, black, 0.327, 0.352, 0.327, 0, 0, 0, 0, 0, PI / 2)
      T(arm, steel, 0.26, 0.38, 0.26, 0, 0, 0, 0, 0, PI / 2)
      for (let j = 0; j < 3; j++)
        B(arm, j === 1 ? 0xff6321 : trim, 0.185, 0.029, 0.035, 0.02, -0.067 + j * 0.062, s * 0.196, 0.23)
      continue
    }
    if (id == 3) {
      B(arm, paint, 0.743, 0.683, 0.657, 0.073, 0.064, 0, -0.18)
      B(arm, trim, 0.747, 0.261, 0.665, 0.073, 0.064, 0, -0.18)
      const shield = tr(arm, 0.447, 0.005, 0, -0.18)
      B(shield, black, 0.042, 0.256, 0.637)
      B(shield, paint, 0.053, 0.262, 0.604, 0, 0.202)
      for (let j = -1; j < 2; j++)
        B(shield, 0xffac20, 0.012, 0.201, 0.078, 0.025, 0, j * 0.161, 0, 0, s * 0.535)
      for (let j of [-1, 1])
        for (let q of [-1, 1]) T(shield, steel, 0.056, 0.043, 0.056, 0.024, j * 0.216, q * 0.229, PI / 2)
      B(shield, trim, 0.076, 0.057, 0.654, -0.034, 0.292)
      for (let j = 0; j < 3; j++) B(shield, black, 0.025, 0.02, 0.213, 0.024, 0.153 + 0.035 * j, 0)
      for (let j = -1; j < 2; j++) B(arm, 0xffbc32, 0.111, 0.169, 0.041, j * 0.167, 0.061, 0.335 * s, 0.65)
    } else if (slim) {
      draw(helm, arm, paint, 0.298, 0.318, 0.278)
      draw(blade, arm, paint, 0.191, 0.427, 0.171, -0.101, 0.103, 0.071 * s, 0.741)
    } else {
      draw(helm, arm, trim, 0.51 * bulk, 0.474 * bulk, 0.447 * bulk)
      draw(skirt, arm, paint, 0.544 * bulk, 0.343 * bulk, 0.477 * bulk, 0, 0.123, 0, 0.12)
      for (let j of [-1, 1])
        T(arm, steel, 0.044, 0.036, 0.044, j * 0.148 * bulk, 0.069, 0.214 * s * bulk, 0, 0, PI / 2)
      if (id == 0 || id == 3) {
        for (let j = -1; j < 2; j++)
          B(arm, black, 0.03, 0.105, 0.041, j * 0.067, 0.091, 0.234 * s * bulk, -0.4)
        B(arm, trim, 0.39, 0.064, 0.435, 0, 0.234, 0)
      }
    }
    if (id == 9) {
      draw(helm, arm, trim, 0.731, 0.622, 0.728, 0, 0.072, 0.061 * s)
      draw(helm, arm, 0xc11137, 0.759, 0.42, 0.76, 0, 0.122, 0.061 * s)
      draw(helm, arm, paint, 0.783, 0.391, 0.787, 0, 0.165, 0.062 * s)
      for (let j = 0; j < 3; j++)
        draw(
          blade,
          arm,
          paint,
          0.166,
          0.459,
          0.171,
          -0.221 + j * 0.139,
          -0.143,
          0.224 * s,
          2.52,
          0,
          -s * 0.21,
        )
      T(arm, black, 0.316, 0.122, 0.316, 0.025, 0, s * 0.395, 0, 0, PI / 2)
      T(arm, light, 0.179, 0.137, 0.179, 0.025, 0, s * 0.395, 0, 0, PI / 2, 1.52)
    }
    T(arm, trim, 0.244, 0.09, 0.244, 0, 0, s * 0.219 * bulk, 0, 0, PI / 2)
    T(arm, light, 0.15, 0.1, 0.15, 0, 0, s * 0.229 * bulk, 0, 0, PI / 2, 1.3)
    pauldrons(arm, id, s, paint, trim, light, bulk)
    if (id == 6)
      for (let j = 0; j < 3; j++)
        spike(
          arm,
          id == 9 ? trim : white,
          0.225,
          0.51,
          -0.14 + j * 0.13,
          0.319,
          s * 0.149,
          0.64 - j * 0.31,
          s * 0.46,
        )
  }
  scuff = 0
  emit = false
  flash = 0
}
