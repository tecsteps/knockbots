const stages = [
  ['Neon Heights', 0x222849, 0x53eaff, [0.64, 0.34, 1]],
  ['Sunset Shrine', 0x6a3431, 0xffb335, [1, 0.51, 0.23]],
  ['Ironworks', 0x39303a, 0xff610c, [1, 0.33, 0.15]],
  ['Earthrise', 0x3c5171, 0x67bfff, [0.29, 0.58, 1]],
  ['Lost Circuit', 0x29403c, 0x46ffc5, [0.3, 1, 0.75]],
]
function arena(stage, t, p, c) {
  backgroundMotion(stage, t)
  scenery(stage, t)
  gl.uniform4f(floorInfo, p[0], c[0], 0, 0)
  const [, base, light] = stages[stage]
  const deck = (shape, color, w, h, d, x, y, z, rz = 0, glow = 0) =>
    draw(shape, identity, color, w, h, d, x, y, z, rz, 0, 0, glow)
  deck(plate, black, 32, 0.2, 9, 0, -0.116, 1)
  for (let i = -9; i <= 9; i++) {
    const x = i * 1.35
    for (let j = -2; j < 4; j++) deck(plate, base, 1.34, 0.075, 1.18, x, -0.04, j * 1.2)
    for (let z of [-1.83, 1.79]) {
      deck(box, black, 1.33, 0.038, 0.126, x, 0, z)
      deck(box, light, 1.22, 0.04, 0.034, x, 0.003, z, 0, 1.24)
      for (let h = -2; h <= 2; h++) deck(plate, steel, 0.14, 0.012, 0.042, x + h * 0.23, 0.002, z + 0.135)
    }
    deck(box, black, 1.35, 0.27, 0.25, x, 0.05, -2.62)
    deck(box, light, 1.14, 0.044, 0.025, x, 0.106, -2.49, 0, 1.22)
    if (stage === 1) {
      deck(tube, 0x912421, 0.121, 0.81, 0.121, x, 0.4, -2.65)
      deck(box, 0xb02219, 1.37, 0.084, 0.093, x, 0.66, -2.65)
      deck(orb, light, 0.161, 0.161, 0.161, x, 0.835, -2.65)
    } else if (stage === 2) {
      deck(box, base, 0.25, 0.71, 0.3, x, 0.25, -2.65)
      deck(box, light, 0.197, 0.082, 0.32, x, 0.6, -2.65, 0, 1.5)
      for (let j of [-1, 1]) deck(box, base, 0.06, 1.5, 0.081, x, 0.32, -2.7, j * 1.16)
    } else if (stage === 4) {
      deck(box, base, 0.72, 0.44 + sin(i * 4) * 0.26, 0.45, x, 0.06, -2.85)
      for (let j = 0; j < 7; j++)
        deck(
          horn,
          0x258563,
          0.17,
          0.52 + 0.2 * cos(i + j),
          0.13,
          x + 0.085 * j,
          0.31,
          -2.69,
          0.99 * sin(j) + 0.21 * sin(t * 2.7 + x + j / 3),
        )
    } else {
      for (let j = 0; j < 2; j++) deck(tube, steel, 0.032, 1.4, 0.032, x, 0.33 + j * 0.23, -2.6, 1.57)
      deck(box, base, 0.09, 0.63, 0.1, x, 0.28, -2.6)
    }
  }
  for (let i = 0; i < 67; i++) {
    const x = 9 * sin(i * 8.46 + t * 0.09),
      y = (i * 3.67 + t * (0.26 + 0.2 * cos(i))) % 6
    deck(
      stage == 1 ? box : orb,
      light,
      0.028,
      stage == 1 ? 0.047 : 0.018,
      0.014,
      x,
      y,
      -1.7 + sin(i * 32),
      i + t,
      1.42,
    )
  }
  flush()
  gl.enable(gl.BLEND)
  gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE)
  gl.depthMask(false)
  for (let b of [p, c]) {
    for (let j = 0; j < 7; j++)
      deck(tube, 0x030417, 2.1 - 0.18 * j, 0.002, 0.83 - j * 0.064, b[0], 0.014, 0, 0, -0.13 / (1 + b[1]))
  }
  flush()
  gl.depthMask(true)
  gl.disable(gl.BLEND)
}
function burst(x, y, kind, age) {
  if (age < 0 || age > 22) return
  const u = age / 22,
    color = kind === 1 ? 0x49edff : 0xff6913
  for (let i = 0; i < 32; i++) {
    const a = i * 2.399,
      r = (0.08 + Math.sqrt(u) * 1.11) * (0.69 + 0.34 * cos(i * 67))
    const dx = x - r * sin(a),
      dy = y + r * cos(a) - 0.49 * u * u
    draw(
      horn,
      identity,
      i % 3 ? color : white,
      0.039 * (1 - u),
      (0.14 + (0.24 * (i % 4)) / 3) * (1 - u),
      0.031,
      dx,
      dy,
      0.56,
      a,
      0,
      0,
      1.51,
    )
    if (i % 3 == 0) aura(dx, dy, 0.6, color, 0.19, 0.72 * (1 - u))
  }
  aura(x, y, 0.76, color, 1.91, (1 - u) ** 3 * 1.72)
  aura(x, y, 0.79, white, 0.49, (1 - u) ** 3 * 2)
}
// Full travel against a stationary target, including the attacker's movement.
const signatureRange = [2.78, 5.65, 1.78, 4.65, 3.07, 2.43, 5.1, 2.77, 1.88, 2.73]
const styles = [
  ['Circuit Breaker', 'Boxer', 'Rush punch', 'Jabs recharge rush'],
  ['Crimson Arc', 'Samurai', 'Ranged crescent', 'Perfect guard recharges'],
  ['Ascension', 'Aerial', 'Rising launch', 'Steer in midair'],
  ['Aftershock', 'Wrestler', 'Low shockwave', 'Resists knockback'],
  ['Sidewinder', 'Assassin', 'Low slide', 'Slides under highs'],
  ['Rebound', 'Kickboxer', 'Somersault', 'Tap jump twice'],
  ['Cold Snap', 'Sentinel', 'Ice lance + slow', 'Slows movement'],
  ['Gravity Well', 'Mystic', 'Gravity pull', 'Delays enemy recharge'],
  ['Boiler Punch', 'Slugger', 'Piston strike', 'Crushes guard'],
  ['Rift Claw', 'Berserker', 'Lunging launch', 'Heals at low HP'],
]
function sparkLine(m, a, b, color, width = 0.02) {
  const dx = b[0] - a[0],
    dy = b[1] - a[1],
    dz = b[2] - a[2]
  draw(
    box,
    m,
    color,
    width,
    hypot(dx, dy, dz) + width,
    width,
    (a[0] + b[0]) / 2,
    (a[1] + b[1]) / 2,
    (a[2] + b[2]) / 2,
    atan2(-dx, dy),
    0,
    atan2(dz, hypot(dx, dy)),
    1.44,
  )
}
function arc(m, x, y, r, start, end, color, width = 0.041, z = 0.6) {
  for (let i = 0; i < 18; i++) {
    const a = start + ((end - start) * i) / 18,
      b = a + (end - start) / 18
    sparkLine(
      m,
      [x + r * cos(a), y + r * sin(a), z],
      [x + r * cos(b), y + r * sin(b), z],
      color,
      width * (0.12 + sin((PI * i) / 18)),
    )
  }
}
function superFx(root, id, f, d, light, t, connected) {
  const u = min(1, f / d),
    envelope = sin(u * PI)
  const front = game.wavefront(id, f)
  if (front) {
    if (connected) return
    const release = [0, 14, 0, 22, 0, 0, 13][id]
    const power = smooth(f / release) * smooth((d - f) / 12)
    const x = f < release ? 0.39 + 0.96 * smooth(f / release) : front
    const color = id === 1 ? 0xff244d : id === 3 ? 0xff8319 : 0x54dfff
    const h = id === 3 ? 0.21 : 1.24
    const tip = tr(root, x, h, 0.28)
    aura(tip[12], tip[13], tip[14], color, 1.76, power * 1.35)
    if (id === 1) {
      // A traveling crescent with a hot leading edge.
      for (let j = 0; j < 3; j++)
        arc(
          root,
          x - 0.93 - j * 0.095,
          h,
          0.93,
          -1.23 * power,
          1.23 * power,
          [white, 0xff2648, 0xff9d36][j],
          power * [0.049, 0.106, 0.022][j],
          0.37,
        )
      for (let j = 0; j < 9; j++) {
        const a = j * 0.29 - 1.16
        const dx = x - 0.93 + 0.93 * cos(a)
        const y = h + 0.93 * sin(a) * power
        sparkLine(
          root,
          [dx, y, 0.33],
          [dx - (0.24 + 0.19 * sin(j + f * 0.42)) * power, y + 0.03, 0.33],
          color,
          0.017 * power,
        )
      }
    } else if (id === 3) {
      // The ground fractures behind the shock front.
      for (let j = 0; j < 10; j++) {
        const dx = x - j * 0.17
        if (dx < 0) break
        const rise = power * (1 - j / 10)
        draw(
          blade,
          root,
          j % 2 ? 0x723423 : color,
          0.29,
          rise * (0.63 + 0.26 * sin(j * 9)),
          0.34,
          dx,
          0.17 * rise,
          0.28,
          -0.48,
        )
        draw(box, root, 0xffcc54, 0.09, 0.09, 0.09, dx, 0.83 * rise, 0.42, f * 0.24 + j, 0, 0, 1.35)
      }
    } else {
      // A rotating cluster of ice shards, with a crystalline wake.
      for (let j = 0; j < 7; j++) {
        const a = (j * PI) / 3 + f * 0.27
        const r = j === 6 ? 0 : 0.26 * power
        draw(
          blade,
          root,
          j === 6 ? 0xcefaff : j % 2 ? 0x239fff : 0x76ebff,
          0.2 * power,
          (j === 6 ? 0.95 : 0.64) * power,
          0.17 * power,
          x - (j === 6 ? 0.32 : 0.64),
          h + r * sin(a),
          0.25 + r * cos(a),
          -PI / 2,
          0,
          0,
          0,
        )
        draw(
          blade,
          root,
          white,
          0.04 * power,
          0.5 * power,
          0.035 * power,
          x - (j === 6 ? 0.32 : 0.64),
          h + r * sin(a) + 0.045,
          0.32 + r * cos(a),
          -PI / 2,
          0,
          0,
          1.26,
        )
        sparkLine(
          root,
          [x - 0.53, h + r * sin(a), 0.2],
          [x - 0.53 - power * (0.52 + 0.25 * sin(j * 4)), h + r * sin(a - 0.73), 0.2],
          color,
          0.018 * power,
        )
      }
    }
    return
  }
  const r = [1.51, 0, 1.35, 0, 1.39, 1.72, 0, 2.77, 1.88, 1.46][id] * smooth(u * 2.7)
  const v = id === 4 ? 0.27 : 1.26
  const tip = tr(root, r, v, 0.51)
  aura(tip[12], tip[13], tip[14], light, 1.29, envelope)
  if (id === 4) {
    for (let i = 0; i < 3; i++) {
      const plane = tr(root, 0, 0.12 + i * 0.07, 0, 0, 0, PI / 2)
      arc(plane, 0.57, 0, 0.83 + i * 0.09, u * 9 + i, u * 9 + i + 3.1, light, 0.04 * envelope, 0)
    }
  } else if (id === 8) {
    for (let j = 0; j < 4; j++) {
      const size = envelope * (0.55 + j * 0.25)
      draw(
        ring,
        root,
        j % 2 ? 0xffbe55 : 0xff6935,
        size,
        0.046,
        size,
        r - j * 0.19,
        1.24,
        0,
        PI / 2,
        0,
        0,
        1.36,
      )
      smoke(root, 0.24 - j * 0.17, 1.42, 0.34, t, j, envelope * 0.41, 0xeccf9d)
    }
  } else if (id === 5 || id === 9) {
    for (let i = 0; i < (id === 9 ? 3 : 2); i++)
      arc(
        root,
        0.48,
        1 + i * 0.141,
        1.07 - i * 0.065,
        1.85 - u * 4.1,
        0.42 - u * 4.1,
        id === 5 && i === 1 ? 0xff3288 : light,
        0.088 * envelope,
      )
  } else if (id == 7) {
    const center = 0.55 + 1.7 * smooth(u * 3) * smooth((1 - u) * 1.6)
    draw(orb, root, 0x0b0721, 0.62 * envelope, 0.62 * envelope, 0.62 * envelope, center, v, 0.3)
    for (let j = 0; j < 3; j++) {
      const orbit = tr(root, center, v, 0.32, t * 3 + j, 0, 0.4 + j * 0.34)
      arc(
        orbit,
        0,
        0,
        (0.39 + j * 0.12) * envelope,
        t * 6 + j,
        t * 6 + j + 5.4,
        j === 1 ? 0xffbe40 : light,
        0.037 * envelope,
        0,
      )
    }
  } else if (id == 2) {
    for (let i = 0; i < 5; i++)
      draw(
        ring,
        root,
        light,
        1.73 - 0.21 * i,
        0.036,
        1.73 - 0.21 * i,
        0.49,
        (u * 3 + i * 0.3) % 1.72,
        0,
        0,
        0,
        0,
        1.32,
      )
  } else {
    for (let j = 0; j < 4; j++)
      for (let i = 0; i < 10; i++) {
        const point = (k) => [
          (r * k) / 10,
          v + 0.154 * sin(k * 7 + t * 29 + j * 5) * envelope,
          0.56 + j * 0.018,
        ]
        sparkLine(root, point(i), point(i + 1), light, 0.022 * envelope)
      }
  }
}
function damaged(m, arm, hp, t, s) {
  if (hp > 65) return
  const critical = hp <= 35
  if (s === 1 || critical) {
    const mount = tr(arm, 0.021, 0.107, s * 0.183)
    for (let j = 0; j < 4; j++) {
      const x = j * 0.046 - 0.114
      sparkLine(mount, [x, 0.098, 0.005], [x + 0.059, 0.021, 0.012], black, 0.021)
      sparkLine(mount, [x + 0.059, 0.021, 0.012], [x + 0.033, -0.074, 0.039], 0xff6021, 0.012)
    }
    smoke(mount, 0, 0.117, 0, t, s, critical ? 0.97 : 0.58, 0x535360)
    const pulse = 0.5 + 0.5 * cos(t * 32 + s)
    for (let i = 0; i < 6; i++)
      if (pulse > 0.42) {
        const f = (t * 2.8 + i / 6) % 1
        draw(
          horn,
          mount,
          0xffb325,
          0.026,
          0.097,
          0.025,
          -0.327 * f,
          0.41 * f - 0.6 * f * f,
          0.17 * sin(i * 7),
          f * 3,
          0,
          0,
          1.35,
        )
      }
    if (critical && pulse > 0.38) {
      for (let j = 0; j < 8; j++) {
        const pt = (i) => [0.09 * sin(t * 34 + i * 2), -0.08 * i, 0.061 + 0.07 * cos(i * 4)]
        sparkLine(mount, pt(j), pt(j + 1), 0x6afaff, 0.015)
      }
    }
  }
}
// Mid-distance geometry moves in perspective against the panoramic sky.
function scenery(stage, t) {
  const dark = [0x141935, 0x522229, 0x201c23, 0x243048, 0x0d423c][stage]
  for (const s of [-1, 1]) {
    const m = tr(identity, s * 4.82, 0, -5.7, 0, s * 0.27)
    if (stage === 0) {
      for (let j = 0; j < 3; j++) {
        const tower = tr(m, j * 1.126 * s, -0.62, -0.91 * j)
        const h = 2.953 + 1.23 * sin(j * 4 + s)
        draw(plate, tower, dark, 1.14, h + 4, 1.42, 0, h / 2 - 2, 0)
        draw(box, tower, 0x333756, 0.73, 0.291, 0.69, 0, h, 0)
        const neon = j % 2 ? 0x30aaff : 0xff2c94
        const scan = (t * 3.6 + j * 5 + s * 2 + 16) % 16
        for (let i = 0; i < 12; i++) {
          const lit = max(0, 1 - Math.abs(scan - i - 2) / 2)
          draw(
            box,
            tower,
            lit > 0 ? neon : i % 4 ? 0x395284 : 0x856bad,
            0.867,
            0.053,
            0.025,
            0,
            h - 0.19 - i * 0.237,
            0.718,
            0,
            0,
            0,
            lit > 0 ? 1 + lit * 0.49 : 0,
          )
        }
        const lift = tr(tower, -0.533 * s, h - 3.25 + 3.2 * (0.5 + 0.5 * sin(t * 1.33 + j + s)), 0.775)
        aura(lift[12], lift[13], lift[14], neon, 0.94, 1.49)
        draw(box, tower, neon, 0.046, 3.3, 0.043, -0.533 * s, h - 1.65, 0.731, 0, 0, 0, 1.11)
        draw(tube, tower, dark, 0.026, 1.2, 0.026, 0, h + 0.5, 0)
        if (sin(t * 4 + j) > 0.1) aura(tower[12], h + 1.11, tower[14], 0xff2648, 0.51, 1.72)
      }
    } else if (stage === 1) {
      for (let j = 0; j < 3; j++) {
        const post = tr(m, j * 0.99 * s, 0, -j * 1.6)
        draw(tube, post, dark, 0.129, 3.3, 0.129, 0, 1.33, 0)
        draw(box, post, dark, 1.1, 0.12, 0.13, 0, 2.95, 0)
        const lamp = tr(post, -s * 0.408, 2.531, 0, sin(t * 1.6 + j) * 0.134)
        draw(orb, lamp, 0xff6424, 0.361, 0.589, 0.36)
        for (let a of [-1, 1]) draw(tube, lamp, dark, 0.246, 0.063, 0.246, 0, a * 0.256, 0)
        aura(lamp[12], lamp[13], lamp[14] + 0.2, 0xff6611, 1.24, 1.26)
      }
    } else if (stage === 2) {
      for (let j = 0; j < 2; j++) {
        const chain = tr(m, j * 1.019 * s, 4.7, -j, 0.045 * sin(t + j))
        for (let k = 0; k < 15; k++)
          draw(ring, chain, dark, 0.236, 0.087, 0.373, 0, -k * 0.246, 0, 0, (k % 2) * 0.97, PI / 2)
        draw(box, chain, 0x553832, 0.46, 0.41, 0.42, 0, -3.86, 0)
        for (let k = -1; k <= 1; k++)
          draw(box, chain, 0xff9628, 0.061, 0.335, 0.04, k * 0.135, -3.86, 0.206, 0.46)
      }
    } else if (stage === 3) {
      const sat = tr(m, 0.6 * sin(0.36 * t), 1.81 + 0.393 * sin(t * 0.4 + s), -1.4, 0.28 * s + t * 0.04, 0.3)
      draw(tube, sat, steel, 0.47, 1.176, 0.47)
      for (let j of [-1, 1]) {
        draw(box, sat, dark, 1.542, 0.769, 0.064, j, 0, 0)
        for (let k = 0; k < 6; k++)
          draw(box, sat, 0x385298, 0.185, 0.688, 0.022, j * (0.389 + k * 0.24), 0, 0.049)
        draw(tube, sat, 0xf5ebca, 0.496, 0.22, 0.496, 0, 0.486 * j, 0)
      }
    } else {
      for (let j = 0; j < 5; j++) {
        const vine = tr(
          m,
          s * j * 0.748,
          4.41 + (g[2] ? 5.2 * smooth((p[5] - 17) / 70) : 0),
          -j * 0.277,
          0.172 * sin(t * 0.69 + j),
        )
        draw(tube, vine, dark, 0.052, 3 + j * 0.24, 0.052, 0, -1.167, 0)
        for (let k = 0; k < 9; k++)
          draw(
            blade,
            vine,
            k % 2 ? 0x26725c : dark,
            0.414,
            0.846,
            0.136,
            k % 2 ? 0.236 : -0.236,
            -k * 0.302,
            0,
            k % 2 ? -2.41 : 2.41,
          )
      }
    }
  }
}

// The furthest tower ends near z = -8.8. Leave clearance for banking and exhaust.
function flyBy(t, i) {
  const dir = i % 2 ? -1 : 1
  const lane = i % 4
  const distance = ((t * (5.1 - lane * 0.53) + i * 17.42 + 19) % 46) - 23
  const bend = distance * 0.14 + i
  const x = dir * distance
  const z = -12.4 - lane * 2.15 + 1.28 * sin(bend)
  const y = 1.75 + ((i * 1.13) % 3.13) + 0.24 * sin(bend + i) + distance * 0.018
  const m = tr(
    identity,
    x,
    y,
    z,
    dir * 0.052 * cos(bend + i),
    (dir < 0 ? PI : 0) - 0.18 * cos(bend) - 0.26,
    0.24 * sin(bend) + 0.12,
  )
  const color = [0x367bce, 0xc03167, 0x8798ba, 0xe08430][lane]
  const engine = dir < 0 ? 0xff4076 : 0x39e9ff
  // Low wedge nose, glass canopy, split fenders and outboard lift pods.
  draw(plate, m, color, 1.46, 0.23, 0.67)
  draw(plate, m, 0x111931, 1.34, 0.13, 0.58, -0.02, -0.117)
  draw(helm, m, 0x15294d, 0.97, 0.36, 0.59, -0.075, 0.135, 0, -0.11)
  draw(plate, m, color, 0.49, 0.063, 0.46, -0.17, 0.294)
  draw(plate, m, 0x16213b, 0.11, 0.1, 0.47, 0.701, -0.025)
  draw(box, m, color, 0.16, 0.048, 0.87, -0.69, 0.236)
  for (const s of [-1, 1]) {
    draw(box, m, black, 0.055, 0.19, 0.05, -0.65, 0.15, s * 0.22, 0.37)
    draw(box, m, color, 0.051, 0.25, 0.048, 0.135, 0.194, s * 0.26, 0.63)
    draw(plate, m, color, 1.16, 0.15, 0.17, -0.09, 0.017, s * 0.326, -0.055)
    draw(box, m, 0xd1fcff, 0.18, 0.064, 0.17, 0.65, 0.038, s * 0.255, 0, 0, 0, 1.56)
    draw(box, m, 0xff2648, 0.09, 0.065, 0.19, -0.719, 0.023, s * 0.23, 0, 0, 0, 1.42)
    for (const j of [-1, 1]) {
      draw(tube, m, 0x101833, 0.305, 0.138, 0.305, j * 0.465, -0.098, s * 0.316)
      draw(tube, m, engine, 0.261, 0.045, 0.261, j * 0.465, -0.17, s * 0.316, 0, 0, 0, 1.45)
    }
    const length = 0.68 + 0.12 * sin(9 * t + i)
    draw(horn, m, engine, 0.054, length, 0.054, -0.48 - length * 0.5, -0.17, s * 0.316, PI / 2, 0, 0, 1.3)
    const jet = tr(m, -0.49, -0.17, s * 0.316)
    aura(jet[12], jet[13], jet[14], engine, 0.65, 1.24)
  }
}

function orbitalMotion(t) {
  for (let i = 0; i < 2; i++) {
    const phase = ((t * 0.035 + i * 0.5 + 0.43) % 1) * PI
    const m = tr(
      identity,
      -21 * cos(phase),
      1.45 + 2.18 * sin(phase) - i,
      -15 + 3 * sin(phase),
      0.48 * cos(phase) - 0.23,
      t * 0.19 + i,
      0.31 * sin(t * 0.7),
    )
    draw(tube, m, 0xdee4ff, 0.5, 0.79, 0.5)
    draw(tube, m, 0xc38c39, 0.52, 0.32, 0.52)
    draw(helm, m, steel, 0.77, 0.26, 0.77, 0, 0.49)
    draw(box, m, steel, 2.8, 0.075, 0.09)
    for (const s of [-1, 1]) {
      const panel = tr(m, s * 0.99, 0, 0, 0, 0, t * 0.37)
      draw(box, panel, 0x96a6cf, 1.17, 0.57, 0.049)
      for (let k = -2; k <= 2; k++) draw(box, panel, 0x173b87, 0.195, 0.51, 0.062, k * 0.22)
    }
    if (sin(t * 4 + i) > 0.76) aura(m[12], m[13] - 0.44, m[14], 0xff415d, 0.58, 1.6)
  }
  for (let i = 0; i < 34; i++)
    aura(12 * sin(i * 38), 2.65 + 1.51 * cos(i * 24), -14, 0xd9fbff, 0.156, 0.86 + 0.79 * sin(t * 2 + i))
}

function backgroundMotion(stage, t) {
  if (stage === 0) {
    for (let i = 0; i < 9; i++) flyBy(t, i)
  } else if (stage === 3) {
    orbitalMotion(t)
  } else if (stage === 2) {
    for (const s of [-1, 1]) {
      const wheel = tr(identity, s * 4.3, 1.66, -7.2, s * t * 0.36)
      draw(ring, wheel, 0x482c30, 2.38, 0.22, 2.38, 0, 0, 0, 0, 0, PI / 2)
      draw(tube, wheel, 0x6a3723, 0.68, 0.41, 0.68, 0, 0, 0, 0, 0, PI / 2)
      for (let j = 0; j < 20; j++) {
        const a = (j * PI) / 10
        draw(box, wheel, 0x563330, 0.213, 0.269, 0.213, -1.23 * sin(a), 1.23 * cos(a), 0, a)
        if (j % 4 === 0) draw(box, wheel, 0x472834, 0.17, 0.84, 0.114, -0.59 * sin(a), 0.59 * cos(a), 0, a)
      }
      const heat = 1 + 0.2 * sin(t * 8.6 + s) + 0.08 * cos(t * 19)
      aura(s * 3.1, 0.4, -6, 0xff5306, 4.2, heat)
      for (let j = 0; j < 39; j++) {
        const f = (t * 0.76 + j * 0.137) % 1
        draw(
          horn,
          identity,
          j % 2 ? 0xff6911 : 0xffcb43,
          0.036,
          0.13,
          0.024,
          s * (3.1 + 0.81 * f * sin(j * 91)),
          0.5 + f * (4.5 + sin(j * 3)) - 4.9 * f * f,
          -5.7,
          s * 0.36 * sin(j * 91),
          0,
          0,
          1.54,
        )
      }
    }
  } else {
    // Passing flock at sunset, or iridescent butterflies above the jungle.
    const birds = stage === 1
    for (let i = 0; i < (birds ? 7 : 13); i++) {
      const x = birds ? ((t * 1.73 + 8) % 28) - 14 - Math.abs(i - 3) * 0.65 : 6 * sin(t * 0.31 + i * 81)
      const y = birds
        ? 3.23 + 0.261 * (i - 3) + 0.19 * sin(t * 1.31 + i)
        : 1.47 + 0.93 * sin(i * 6.8 + t * 1.36) + 0.18 * cos(t * 4 + i)
      const m = tr(identity, x, y, birds ? -11 : -4 - 0.3 * i, 0, birds ? 0.28 : t * 0.45 + i)
      const wing = birds ? 0.395 : 0.118
      for (const s of [-1, 1]) {
        const hinge = tr(m, 0, 0, 0, 0, 0, s * (1.17 + 0.77 * sin(t * (birds ? 5.4 : 12) + i)))
        draw(
          blade,
          hinge,
          birds ? 0x261834 : 0x29eeeb,
          wing * 0.39,
          wing,
          0.034,
          0,
          wing * 0.47,
          0,
          0.33,
          0,
          0,
          birds ? 0 : 1.28,
        )
      }
      if (!birds) aura(x, y, m[14] + 0.04, 0x30ffaa, 0.41, 0.92)
    }
    if (birds)
      for (let i = 0; i < 44; i++) {
        const x = ((t * 1.75 + i * 7.37) % 19) - 9.5
        const y = 4.57 - ((t * (0.53 + 0.15 * cos(i)) + i * 1.83) % 5) + 0.19 * sin(i + t * 2.31)
        draw(
          blade,
          identity,
          i % 2 ? 0xff6123 : 0xf5ae43,
          0.067,
          0.119,
          0.021,
          x,
          y,
          -3.3 + sin(i),
          t * 2 + i,
          i,
          t,
        )
      }
    for (let i = 0; i < 8; i++) {
      const x = 9 * sin(t * 0.116 + i * 6.96)
      draw(
        vapor,
        identity,
        birds ? 0xffbc8e : 0x8cfff9,
        5.1,
        1.25,
        1,
        x,
        0.59 + 0.42 * sin(t * 0.59 + i),
        -5.3,
        0,
        0,
        0,
        -2.31,
      )
    }
  }
}

// Debris and oil use the simulation clock so frame freeze also stops splashes.
const spills = []
function spill(bot, index, oldWear, finishing) {
  const [x, y, face, , , , , , , , , id] = bot
  const wear = g.subarray(55 + 3 * index, 58 + 3 * index)
  const parts = g.subarray(69+3*index,72+3*index)
  const lost = parts.findIndex((v,i)=>v>=32 && priorWear[6+3*index+i]<32)
  const broken = lost>=0 ? lost+3 : wear.findIndex((v, i) => v >= (i === 2 ? 26 : 28) && oldWear[i] < (i === 2 ? 26 : 28))
  const height = y + (broken === 3 ? 1.72 : broken === 2 || broken>=4 ? 0.49 : broken >= 0 ? 1.39 : g[5] - y)
  const color = roster[id][1]
  const count = finishing ? 52 : broken >= 0 ? 35 : 18
  for (let i = 0; i < count; i++) {
    const chunk = i < (finishing ? 17 : broken >= 0 ? 8 : 0)
    const vx = (0.5 + Math.random() * 2.9) * (i % 4 ? -face : face)
    const vy = 0.3 + Math.random() * (chunk ? 4 : 3)
    const life = (vy + Math.sqrt(vy * vy + 18 * height)) / 9
    spills.push({
      chunk,
      id,
      module: i===0 && broken!==3 && broken!==2 && (broken>=0 || finishing) ? (broken>=4 ? 'leg' : 'arm') : null,
      color: i % 3 ? color : steel,
      at: time,
      x,
      y: height,
      z: 0.16 + Math.random() * 0.32,
      vx,
      vy,
      vz: Math.random() * 1.7 - 0.85,
      life,
      r: chunk ? (i === 0 ? 0.285 : 0.075 + Math.random() * 0.09) : 0.023 + Math.random() * 0.048,
    })
  }
  if (spills.length > 340) spills.splice(0, spills.length - 340)
  return broken
}
function wreckage() {
  for (const d of spills) {
    const t = time - d.at
    if (t > 5) continue
    const landed = t > d.life,
      dt = min(t, d.life),
      bounce = t - d.life
    const slide = d.chunk && landed ? 0.17 * (1 - Math.exp(-bounce * 4)) : 0
    const x = d.x + d.vx * (dt + slide),
      z = d.z + (dt + slide) * d.vz,
      r = d.r * (1 - smooth(t - 4))
    const y = d.y + dt * d.vy - 4.5 * dt * dt
    if (d.chunk) {
      if (landed && d.module && !d.clattered) {
        d.clattered = true
        if (sound && mix && mode === 'fight') mix.cue('debris', Math.tanh((x - focusX) * 0.4), d.id)
      }
      const rebound =
        bounce < 0.32 ? bounce * (0.32 - bounce) * 6 : max(0, (bounce - 0.32) * (0.48 - bounce) * 6)
      const h = landed ? rebound : y
      const roll = dt * d.vx * 5
      const tilt = landed
        ? (roll - PI * Math.round(roll / PI)) * Math.exp(-bounce * 9) * cos(bounce * 28)
        : roll
      const part = tr(identity, x, h + r * 0.46, z, tilt, dt * 7 + slide * 5)
      if (d.module) {
        draw(box, part, roster[d.id][1], r * 0.72, r * 0.78, r * 0.84, r * 0.64, 0, 0)
        draw(tube, part, steel, r * 0.54, r * 0.52, r * 0.54, -r * 0.78, 0, 0, PI / 2)
        draw(tube, part, black, r * 0.36, r * 0.58, r * 0.36, -r * 0.81, 0, 0, PI / 2)
        if (d.module === 'leg') {
          draw(armor,part,roster[d.id][1],r*1.52,r*.83,r*.9,r*1.44,0,0)
          draw(armor,part,roster[d.id][2],r*.95,r*1.54,r,r*2.35,r*.23,0)
          draw(box,part,black,r*.29,r*1.62,r*1.07,r*2.77,r*.23,0)
        }
        if (d.module === 'arm')
          for (let j = 0; j < 4; j++)
            draw(armor, part, black, r * 0.35, r * 0.44, r * 0.18, r * 1.07, 0, (j - 1.5) * r * 0.21)
        draw(box, part, roster[d.id][3], r * 0.63, r * 0.073, r * 1.01, 0, 0, 0, 0, 0, 0, 1.23)
      }
      draw(armor, part, d.color, r * 1.35, r * 0.83, r)
      draw(tube, part, black, r * 0.64, r * 0.91, r * 0.64)
      draw(tube, part, steel, r * 0.36, r * 0.93, r * 0.36)
    } else if (!landed) {
      draw(orb, identity, 0x080512, r, r * 2.35, r, x, y, z, atan2(-d.vx, d.vy - 9 * t))
      draw(orb, identity, 0x787bad, r * 0.32, r * 0.41, r * 0.28, x, y + r * 0.25, z + r * 0.43)
    } else {
      if (bounce > 2.75) continue
      const size = r * (1.72 + smooth(bounce * 10) * 1.45) * (1 - smooth(bounce - 1.75))
      draw(
        tube,
        identity,
        0x08061c,
        size * 0.84,
        0.003,
        size * 0.51,
        x + size * 0.31,
        0.011,
        z + 0.19 * size,
        0,
        d.vz,
        0,
        -0.94,
      )
      draw(
        tube,
        identity,
        0x100b23,
        size * 0.28,
        0.004,
        size * 0.32,
        x - size * 0.54,
        0.011,
        z - 0.31 * size,
        0,
        0,
        0,
        -0.96,
      )
      draw(tube, identity, 0x070613, size, 0.004, size * 0.76, x, 0.013, z, 0, d.vx, 0, -0.96)
      draw(tube, identity, 0x645882, size * 0.41, 0.003, size * 0.089, x, 0.018, z - r * 0.76, 0, 0, 0, -0.61)
    }
  }
}

function victoryBurst(m, id, f, light, paint, alt) {
  const u = smooth((f - 24) / 65),
    pulse = sin(PI * u)
  if (u <= 0 || u >= 1) return
  const n = alt ? 14 : 9
  for (let i = 0; i < n; i++) {
    const a = (2 * PI * i) / n + (alt ? -1 : 1) * u * 3.1
    const r = (0.48 + u * 0.88) * (id === 3 ? 1.52 : 1)
    const x = r * cos(a),
      z = r * sin(a)
    const height = 0.18 + (id === 3 ? 0.48 : 2.31) * ((u + i / n) % 1)
    const size = pulse * (0.69 + 0.22 * sin(i * 43))
    switch (id) {
      case 0:
        for (let j = 0; j < 4; j++)
          sparkLine(
            m,
            [x, 0.04 + j * 0.24, z],
            [x + 0.11 * sin(i + f), 0.28 + j * 0.24, z],
            light,
            0.021 * size,
          )
        break
      case 1:
      case 9:
        arc(m, 0, id === 9 ? 0.62 : 1.04, r, a, a + 0.44, id === 9 ? 0xff1649 : paint, 0.052 * size, z * 0.42)
        break
      case 2:
      case 7:
        if (i % 3 === 0)
          draw(
            ring,
            m,
            id === 7 ? 0xffc526 : light,
            r * 1.54 * size,
            0.034 * size,
            r * 1.54 * size,
            0,
            height,
            0,
            0.09,
            0,
            0,
            1.34,
          )
        break
      case 3:
      case 6:
        draw(
          blade,
          m,
          id === 3 ? steel : light,
          0.24 * size,
          size * (id === 3 ? 0.51 : 1.12),
          0.26 * size,
          x,
          height * 0.34,
          z,
          -x * 0.42,
        )
        break
      case 4:
      case 5:
        draw(
          blade,
          m,
          i % 2 ? paint : light,
          0.14 * size,
          0.44 * size,
          0.071 * size,
          x,
          height,
          z,
          a,
          0,
          a,
          1.24,
        )
        break
      case 8:
        if (i % 4 === 0) smoke(m, x, 0.1, z, f / 60, i, size, 0xdfb790)
        break
    }
  }
}

// Broken harnesses swing with the shoulder. Oil falls vertically from the
// moving connector rather than rotating around the joint.
function tornWires(arm, s, t) {
  for (let j = -1; j <= 1; j++) {
    let a = [j * 0.06, 0, s * 0.19]
    for (let i = 1; i <= 5; i++) {
      const q = i * 0.2
      const b = [
        j * 0.06 + q * (sin(t * 6 + j + q * 2) * 0.054 + j * 0.045),
        -q * (0.24 + j * 0.057),
        s * (0.19 + q * 0.047),
      ]
      sparkLine(arm, a, b, i === 5 ? 0xff8626 : j === 0 ? 0x632122 : 0x161624, i === 5 ? 0.012 : 0.022)
      a = b
    }
    const tip = tr(arm, ...a)
    if (j === 0) {
      const phase = (t * 1.72 + (s + 1) * 0.19) % 1
      const y = tip[13] - phase * phase * 1.62
      if (y > 0.035) {
        draw(orb, identity, 0x0b081a, 0.033, 0.048 + 0.064 * phase, 0.033, tip[12], y, tip[14])
        draw(orb, identity, 0x98a2ca, 0.011, 0.015, 0.013, tip[12], y + 0.012, tip[14] + 0.015)
      }
    }
    if (sin(18 * t + j * 4) + sin(43 * t + s) > 1.21) {
      aura(tip[12], tip[13], tip[14] + 0.03, 0x46caff, 0.54, 1.58)
      sparkLine(arm, a, [a[0] + 0.06, a[1] + 0.09, a[2]], 0x93faff, 0.014)
    }
  }
}

function knockoutFX(bot, frame) {
  const u = smooth(frame / 32)
  const [, paint, , core] = roster[bot[11]]
  const origin = tr(identity, bot[0] - 0.53 * bot[2] * u, g[6] === 7 ? 0.41 : bot[1] + 1.23 - 0.45 * u, 0.19)
  aura(origin[12], origin[13], 0.05, core, 3.8, 1.28 * (1 - u))
  for (let i = 0; i < 13; i++) {
    const angle = i * 2.4
    const radius = (0.25 + 1.58 * u) * (0.73 + 0.24 * sin(i * 8))
    const dx = cos(angle) * radius,
      dy = sin(angle) * radius
    const tip = [dx, dy, 0.31]
    if (frame > 5 && frame < 27) {
      const elbow = [dx * 0.58 + 0.08 * sin(frame * 1.46 + i), dy * 0.52 + 0.058 * cos(i + frame), 0.26]
      sparkLine(origin, [dx * 0.27, dy * 0.27, 0.17], elbow, core, 0.011)
      sparkLine(origin, elbow, tip, i % 3 ? core : white, 0.008)
    }
    draw(
      horn,
      origin,
      i % 3 ? paint : steel,
      0.082 * (1 - u),
      0.23 * (1 - u),
      0.062,
      dx,
      dy - u * u * 0.62,
      i * 0.039,
      angle + u * 7,
    )
  }
}
