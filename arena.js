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
const styles = [
  ['Circuit Breaker', 'Boxer', 'Rush punch'],
  ['Crimson Arc', 'Samurai', 'Wide crescent strike'],
  ['Ascension', 'Aerial', 'Rising launcher'],
  ['Aftershock', 'Wrestler', 'Ground quake • low'],
  ['Sidewinder', 'Assassin', 'Sliding sweep • low'],
  ['Rebound', 'Kickboxer', 'Somersault kick'],
  ['Cold Snap', 'Sentinel', 'Freezing stun'],
  ['Gravity Well', 'Mystic', 'Pull opponent close'],
  ['Boiler Punch', 'Slugger', 'Heavy piston strike'],
  ['Rift Claw', 'Berserker', 'Leaping launch'],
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
function superFx(root, id, f, d, light, t) {
  const u = f / d,
    envelope = sin(u * PI),
    reach = [1.51, 2.38, 1.35, 2.84, 1.39, 1.72, 2.12, 2.77, 1.88, 1.46][id]
  const r = reach * smooth(u * 2.7),
    v = id == 3 || id == 4 ? 0.27 : 1.26
  const tip = tr(root, r, v, 0.51)
  aura(tip[12], tip[13], tip[14], light, 1.29, envelope)
  if (id == 1 || id == 5 || id == 9) {
    for (let i = 0; i < (id == 9 ? 3 : 1); i++)
      arc(
        root,
        id == 1 ? 1.25 : 0.48,
        1 + i * 0.141,
        1.07,
        1.85 - u * 4.1,
        0.42 - u * 4.1,
        light,
        0.088 * envelope,
      )
  } else if (id == 3 || id == 6) {
    for (let i = 0; i < 12; i++) {
      let x = (i * reach) / 12,
        h = sin(PI * smooth((u - i * 0.021) * 1.32)) * (id == 3 ? 0.6 : 1.43)
      if (h > 0.02)
        draw(blade, root, id == 3 ? 0xff8024 : 0x99ecff, 0.29, h, 0.35, x, h * 0.5, 0.34, -0.32, 0, 0, 1.19)
    }
  } else if (id == 7) {
    for (let j = 0; j < 3; j++)
      arc(root, r * (1 - u), v, 0.39 + j * 0.077, t * 6 + j, t * 6 + j + 4, light, 0.025 * envelope)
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
    const mount = tr(arm, 0.021, 0.167, s * 0.263)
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
    if (critical) {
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
        for (let i = 0; i < 12; i++) {
          draw(
            box,
            tower,
            i % 4 ? 0x395284 : 0x856bad,
            0.867,
            0.053,
            0.025,
            0,
            h - 0.19 - i * 0.237,
            0.718,
            0,
            0,
            0,
            sin(t * 1.6 + i * 7 + j) > 0.9 ? 1.38 : 0,
          )
        }
        const neon = j % 2 ? 0x30aaff : 0xff2c94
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

// Traffic travels in world space so the camera can sweep past it during introductions.
function flyBy(t, i, orbital) {
  const direction = i % 2 ? -1 : 1
  const depth = 7 + (i % 4) * 2.8
  const speed = (orbital ? 2.9 : 4.3) - (i % 4) * 0.49
  const x = direction * (((t * speed + i * 13.42 + 15) % 38) - 19)
  const y = 1.57 + ((i * 1.13) % 3.13) + 0.22 * sin(t * 0.83 + i) + x * 0.019 * direction
  const m = tr(identity, x, y, -depth, direction * 0.046 * cos(t + i), direction < 0 ? PI - 0.22 : -0.22)
  const color = orbital ? 0xb9cdee : [0x38559c, 0xaf426e, 0x596a92, 0xb38a5b][i % 4]
  const engine = orbital ? 0x68bbff : i % 2 ? 0xff4076 : 0x39e9ff
  draw(helm, m, color, 1.34, 0.235, 0.52)
  draw(helm, m, 0x111c3b, 0.753, 0.226, 0.389, -0.079, 0.106, 0)
  draw(box, m, color, 0.458, 0.038, 0.314, -0.125, 0.213, 0)
  draw(box, m, 0x14162c, 1.07, 0.089, 0.42, 0, -0.099, 0)
  if (orbital) draw(blade, m, steel, 0.8, 1.88, 0.085, -0.18, 0.018, 0, 0, 0, PI / 2)
  for (const s of [-1, 1]) {
    draw(box, m, 0xd1fcff, 0.188, 0.052, 0.086, 0.557, 0.02, s * 0.156, 0, 0, 0, 1.3)
    draw(box, m, 0xff2648, 0.105, 0.067, 0.111, -0.584, 0.04, s * 0.183, 0, 0, 0, 1.35)
    draw(box, m, 0x88baff, 0.527, 0.024, 0.021, -0.08, 0.117, s * 0.192, 0, 0, 0, 1.12)
    for (const j of [-1, 1]) {
      draw(tube, m, black, 0.19, 0.076, 0.19, j * 0.397, -0.1, s * 0.197)
      draw(tube, m, engine, 0.134, 0.037, 0.134, j * 0.397, -0.149, s * 0.197, 0, 0, 0, 1.45)
    }
    const length = 0.68 + 0.12 * sin(9 * t + i)
    draw(horn, m, engine, 0.047, length, 0.046, -0.42 - length * 0.5, -0.15, s * 0.194, PI / 2, 0, 0, 1.3)
  }
  aura(x - 0.53 * direction, y - 0.1, -depth + 0.31, engine, 0.73, 1.24)
  aura(x + 0.59 * direction, y + 0.018, -depth + 0.27, 0xd1fcff, 0.43, 1.09)
}

function backgroundMotion(stage, t) {
  if (stage === 0 || stage === 3) {
    for (let i = 0; i < (stage === 0 ? 9 : 3); i++) flyBy(t, i, stage === 3)
    if (stage === 3)
      for (let i = 0; i < 34; i++) {
        aura(12 * sin(i * 38), 2.65 + 1.51 * cos(i * 24), -14, 0xd9fbff, 0.156, 0.86 + 0.79 * sin(t * 2 + i))
      }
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
  const broken = wear.findIndex((v, i) => v >= (i === 2 ? 26 : 28) && oldWear[i] < (i === 2 ? 26 : 28))
  const height = y + (broken === 2 ? 0.49 : broken >= 0 ? 1.39 : g[5] - y)
  const color = roster[id][1]
  const count = finishing ? 52 : broken >= 0 ? 35 : 18
  for (let i = 0; i < count; i++) {
    const chunk = i < (finishing ? 17 : broken >= 0 ? 8 : 0)
    const vx = (0.5 + Math.random() * 2.9) * (i % 4 ? -face : face)
    const vy = 0.3 + Math.random() * (chunk ? 4 : 3)
    const life = (vy + Math.sqrt(vy * vy + 18 * height)) / 9
    spills.push({
      chunk,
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
    const x = d.x + d.vx * dt,
      z = d.z + dt * d.vz,
      r = d.r * (1 - smooth(t - 4))
    const y = d.y + dt * d.vy - 4.5 * dt * dt
    if (d.chunk) {
      const h = landed ? max(0, bounce * (1.9 - bounce * 6)) : y
      const part = tr(identity, x, h + r * 0.41, z, landed ? 0 : dt * d.vx * 5, dt * 7)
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
