function fittings(m, id, paint, trim, light, body, head, hip, t) {
  const suit = id == 1 || id == 7,
    heavy = [0, 3, 8].includes(id)
  const brass = 0xedab45
  const pad = (m, c, w, h, d, ...args) => draw(armor, m, c, w, h, d, ...args)
  const B = (m, c, w, h, d, ...args) => draw(box, m, c, w, h, d, ...args)
  const bolt = (m, x, y, z, s, size = 0.04) => draw(tube, m, steel, size, 0.021, size, x, y, z, 0, 0, PI / 2)
  const lens = (m, c, size, x, y, z, glow = 0) =>
    draw(tube, m, c, size, 0.028, size, x, y, z, -PI / 2, 0, 0, glow)
  for (let s of [-1, 1]) {
    const panel = tr(body, 0.189, 0.554, s * 0.182, 0.12, -s * 0.34)
    pad(panel, paint, 0.225, 0.293, 0.311)
    B(panel, trim, 0.241, 0.046, 0.289, 0, -0.076, 0)
    for (let i = 0; i < 3; i++)
      B(panel, black, 0.026, 0.031, 0.062, 0.107, 0.068, 0.025 + s * (i - 1) * 0.08, 0.14)
    const side = tr(hip, 0, -0.01, 0.26 * s, 0.25, 0, -s * 0.34)
    pad(side, paint, 0.365, 0.249, 0.169)
    if (suit)
      for (let i = 0; i < 4; i++) {
        B(side, i == 3 ? brass : paint, 0.35 + i * 0.023, 0.094, 0.069, 0, -0.093 * i, 0.072 * s)
        for (let j of [-1, 1]) bolt(side, j * 0.124, -0.093 * i, 0.111 * s, s, 0.028)
      }
    for (let i = 0; i < 3; i++)
      B(
        body,
        i == 0 ? trim : black,
        0.31,
        0.053,
        0.085,
        -0.067,
        0.219 + i * 0.074,
        s * (0.168 + i * 0.019),
        -0.2,
      )
    if (heavy) {
      B(head, trim, 0.285, 0.15, 0.062, 0.029, -0.076, s * 0.188, 0.18)
      for (let i = 0; i < 3; i++)
        B(head, black, 0.021, 0.085, 0.014, 0.028 + 0.045 * i, -0.076, 0.221 * s, -0.23)
      bolt(head, -0.095, -0.102, 0.22 * s, s)
    } else {
      pad(head, trim, 0.17, 0.23, 0.09, 0.091, -0.071, s * 0.169, -0.45)
      B(head, black, 0.112, 0.034, 0.051, 0.157, -0.099, s * 0.165, -0.54)
      bolt(head, 0.071, -0.056, s * 0.223, s, 0.047)
    }
    if (id == 1) {
      for (let i = 0; i < 7; i++) {
        const u = (i + 0.5) / 7,
          dy = (0.62 * u) / 7,
          dz = 0.326 / 7
        draw(
          tube,
          head,
          brass,
          0.095 - 0.084 * u,
          hypot(dy, dz) * 1.34,
          0.095 - 0.084 * u,
          0.1,
          0.187 + 0.31 * u * u,
          s * (0.134 + 0.326 * u),
          0,
          0,
          s * atan2(dz, dy),
        )
      }
      for (let i = 0; i < 4; i++)
        B(head, paint, 0.27, 0.078, 0.073, -0.122, 0.016 - 0.069 * i, s * (0.19 + i * 0.012), 0.25)
      for (let i = 0; i < 10; i++)
        draw(
          orb,
          hip,
          brass,
          0.06,
          0.062,
          0.069,
          0.224 + 0.045 * sin(i * 0.36),
          -0.04 * i,
          s * (0.05 + 0.088 * sin(i * 0.31 + t)),
        )
    }
  }
  if (heavy) {
    for (let i = 0; i < 10; i++) {
      const r = (i * PI) / 5
      lens(head, steel, 0.021, 0.294, 0.015 + cos(r) * 0.104, sin(r) * 0.104)
    }
    lens(head, 0x0288a8, 0.124, 0.325, 0.015, 0)
    lens(head, light, 0.094, 0.342, 0.015, 0, 1.3)
    lens(head, white, 0.043, 0.353, 0.034, 0.016, 1.4)
  }
  lens(body, black, 0.255, 0.33, 0.495, 0)
  lens(body, steel, 0.21, 0.349, 0.495, 0)
  lens(body, trim, 0.177, 0.366, 0.495, 0)
  lens(body, light, 0.135, 0.38, 0.495, 0, 1.55)
  lens(body, white, 0.064, 0.392, 0.495, 0, 1.2)
}
const blade = shell(
  [
    [-0.5, 0, 0],
    [-0.44, 0.27, 0.39],
    [-0.18, 0.54, 0.5],
    [0.21, 0.34, 0.32, -0.05],
    [0.5, 0, 0, -0.28],
  ],
  6,
)
const brow = shell(
  [
    [-0.5, 0, 0],
    [-0.44, 0.56, 0.4],
    [0.22, 0.44, 0.47],
    [0.5, 0, 0, -0.33],
  ],
  6,
)
function signature(id, t, m, body, head, hip, s, paint, trim, light, exhaust) {
  const gold = 0xffbc39
  const part = (type, p, c, w, h, d, ...args) => draw(type, p, c, w, h, d, ...args)
  const disk = (p, c, d, x, y, z) => draw(tube, p, c, d, 0.034, d, x, y, z, -PI / 2)
  if (id == 1) {
    for (let i = 0; i < 11; i++) {
      const a = t * 5 - i * 0.43 + s
      part(
        box,
        body,
        paint,
        0.165,
        0.144 - i * 0.006,
        0.041,
        -0.305 - i * 0.109,
        0.744 + 0.069 * sin(a) + i * 0.014,
        s * (0.16 + 0.021 * i),
        0.27 * cos(a) - 0.11,
        0.16 * s,
        0.14,
      )
    }
    part(brow, head, trim, 0.17, 0.13, 0.159, 0.23, 0.093, 0.132 * s, 0.07, -s * 0.16, s * 0.24)
  }
  if ([2, 4, 5, 7].includes(id)) {
    const breast = tr(body, 0.189, 0.558, s * 0.172, 0.19, -s * 0.41)
    part(helm, breast, trim, 0.217, 0.314, 0.297)
    part(helm, breast, paint, 0.218, 0.268, 0.322, 0.027, 0.039)
    part(
      blade,
      breast,
      id === 7 ? gold : light,
      0.024,
      0.166,
      0.046,
      0.124,
      0.026,
      s * 0.034,
      -0.14,
      0,
      s * 0.63,
    )
    for (let i = 0; i < 3; i++)
      part(
        armor,
        body,
        i === 0 ? paint : trim,
        0.183,
        0.09,
        0.16,
        0.103,
        0.19 + i * 0.078,
        s * 0.105,
        -0.18,
        -s * 0.3,
      )
    part(blade, hip, paint, 0.181, 0.446, 0.14, -0.047, -0.021, s * 0.222, 2.63, 0, -s * 0.41)
    part(blade, head, trim, 0.21, 0.241, 0.077, 0.079, -0.096, s * 0.201, -0.49)
    part(blade, head, paint, 0.158, 0.207, 0.061, 0.084, -0.068, s * 0.223, -0.49)
  }
  if (id == 2) {
    const wing = tr(body, -0.19, 0.71, s * 0.27, 0.49 + sin(t * 3) * 0.06, 0, s * 0.71)
    part(orb, wing, trim, 0.21, 0.23, 0.24)
    for (let i = 0; i < 4; i++) {
      const fin = tr(wing, 0, 0, 0, 0.52 * i - 0.23, 0, 0.17 * s * i)
      const len = 1.09 - 0.106 * i
      part(blade, fin, paint, 0.243, len, 0.119, 0, len * 0.5, 0)
      part(blade, fin, light, 0.122, len * 0.86, 0.062, 0.047, len * 0.55, 0.038 * s)
      part(armor, fin, trim, 0.135, 0.29, 0.145, 0, 0.16, 0)
    }
    part(blade, hip, white, 0.21, 0.561, 0.154, -0.128, -0.163, s * 0.217, 2.63, 0, s * 0.26)
  }
  if (id == 3) {
    part(box, body, trim, 0.595, 0.63, 0.424, -0.154, 0.527, 0.245 * s)
    part(box, body, paint, 0.417, 0.44, 0.386, 0.216, 0.513, 0.217 * s, 0.15, -s * 0.31)
    for (let j = 0; j < 4; j++)
      part(box, body, black, 0.36, 0.027, 0.189, 0.257, 0.398 + j * 0.068, 0.25 * s, 0, -s * 0.31)
    part(armor, head, paint, 0.31, 0.48, 0.18, -0.099, -0.078, s * 0.202, 0.36)
  }
  if (id == 4) {
    const hood = tr(head, -0.148, -0.067, 0, 0.41)
    for (let j = 0; j < 8; j++) {
      let a = j * 0.342,
        u = sin(a) * 0.475 + 0.026,
        v = 0.318 * cos(a)
      part(armor, hood, trim, 0.181, 0.235, 0.213, 0, v, u * s, 0, 0, -a * s)
      part(armor, hood, paint, 0.159, 0.186, 0.198, 0.049, v, u * s, 0, 0, -a * s)
      part(blade, hood, light, 0.041, 0.19, 0.05, 0.15, v * 0.94, u * s * 0.84, 0, 0, -a * s)
    }
    part(blade, head, white, 0.052, 0.214, 0.045, 0.36, -0.17, s * 0.087, 3.04)
    part(brow, head, paint, 0.387, 0.165, 0.264, 0.113, 0.155, s * 0.116, 0.1, 0.26 * s, s * 0.22)
    for (let j = 0; j < 10; j++)
      part(
        helm,
        hip,
        j % 3 ? paint : trim,
        0.183 - j * 0.013,
        0.158 - j * 0.011,
        0.171 - j * 0.012,
        -0.175 - 0.085 * j,
        0.084 * sin(t * 4 - j * 0.51) + 0.018 * j,
        s * 0.131,
      )
  }
  if (id == 5) {
    part(orb, head, paint, 0.218, 0.36, 0.131, -0.127, 0.442, s * 0.272, 0.325, 0, s * 0.212)
    part(orb, head, light, 0.205, 0.286, 0.113, -0.103, 0.438, s * 0.293, 0.326, 0, s * 0.212)
    part(helm, body, trim, 0.251, 0.421, 0.164, -0.237, 0.49, s * 0.167)
  }
  if (id == 6) {
    for (let i = 0; i < 4; i++)
      part(
        blade,
        body,
        i % 2 ? light : paint,
        0.187,
        0.496,
        0.16,
        -0.285,
        0.631,
        0.217 * s,
        0.47 + i * 0.26,
        0,
        s * 0.31,
      )
  }
  if (id == 7) {
    part(blade, head, black, 0.24, 0.53, 0.129, -0.088, 0.279, 0.185 * s, 0.28, 0, 0.224 * s)
    part(blade, head, gold, 0.225, 0.407, 0.088, -0.058, 0.257, 0.19 * s, 0.28, 0, 0.224 * s)
    part(brow, head, paint, 0.46, 0.212, 0.232, 0.249, -0.044, 0.025 * s, -0.17)
    part(armor, head, black, 0.115, 0.118, 0.141, 0.466, -0.106, 0)
    part(blade, head, gold, 0.118, 0.43, 0.09, -0.158, -0.124, s * 0.178, -2.62)
    for (let i = 0; i < 6; i++)
      part(
        skirt,
        body,
        i % 2 ? gold : paint,
        0.069,
        0.083,
        0.324,
        0.117 + 0.027 * i,
        0.757 - 0.031 * i,
        s * 0.159,
        0.12,
      )
    for (let i = 0; i < 6; i++) {
      const angle = i * 0.242
      part(
        skirt,
        hip,
        i == 5 ? gold : paint,
        0.185,
        0.876,
        0.341,
        -0.299 - 0.092 * i,
        -0.279 + 0.048 * i,
        s * (0.177 + angle * 0.181),
        2.74 - 0.083 * i + sin(t * 3) * 0.04,
      )
    }
    part(skirt, hip, paint, 0.113, 0.73, 0.265, 0.255, -0.305, 0, 0.141)
    part(box, hip, gold, 0.034, 0.45, 0.037, 0.34, -0.258, 0, 0.13)
    part(box, hip, gold, 0.034, 0.034, 0.181, 0.336, -0.197, 0, 0.13)
  }
  if (id == 8) {
    part(orb, body, paint, 0.822, 0.873, 0.957, 0, 0.38, 0)
    for (let j = 0; j < 3; j++)
      part(tube, body, trim, 0.872 - 0.05 * j, 0.043, 0.943 - 0.045 * j, 0, 0.342 + j * 0.155, 0)
    const gauge = tr(body, 0.363, 0.497, s * 0.186, 0, -s * 0.39)
    disk(gauge, black, 0.277, 0, 0, 0)
    disk(gauge, gold, 0.233, 0.021, 0, 0)
    disk(gauge, 0xffe6bc, 0.195, 0.04, 0, 0)
    part(box, gauge, black, 0.023, 0.134, 0.015, 0.062, 0, 0, 0.0, 0, 0.75 * s + sin(t * 4) * 0.2)
    part(ring, body, trim, 0.202, 0.045, 0.202, -0.41, 1.214, 0.23 * s, 0.08)
    smoke(body, -0.41, 1.231, s * 0.23, t, s, exhaust)
  }
  if (id == 9) {
    for (let j = 0; j < 9; j++) {
      const u = (j + 0.5) / 9,
        a = u * 1.91 - 0.63
      part(
        tube,
        head,
        j < 2 ? trim : 0xea153f,
        0.169 - 0.149 * u,
        0.091,
        0.169 - 0.149 * u,
        0.044 + 0.236 * (cos(a) - 0.81),
        0.119 + 0.26 * (sin(a) + 0.59),
        s * (0.158 + 0.287 * u),
        a,
        0,
        s * 0.51,
      )
    }
    part(blade, head, paint, 0.202, 0.456, 0.144, 0.063, 0.029, s * 0.165, 0.52, 0, s * 0.36)
    part(blade, body, trim, 0.218, 0.551, 0.211, -0.186, 0.622, 0.324 * s, 0.74, 0, s * 0.43)
    part(blade, hip, paint, 0.176, 0.542, 0.173, -0.174, -0.086, s * 0.282, 2.32, 0, s * 0.71)
  }
}
// Local X is the finger axis. Z points out through the back of the hand.
const palmShell = shell(
  [
    [-0.5, 0, 0],
    [-0.49, 0.31, 0.32],
    [-0.25, 0.47, 0.45],
    [0.19, 0.51, 0.5],
    [0.45, 0.46, 0.39],
    [0.5, 0.28, 0.27],
    [0.5, 0, 0],
  ],
  12,
)
const fingerShell = shell(
  [
    [-0.5, 0, 0],
    [-0.48, 0.33, 0.31],
    [-0.34, 0.51, 0.51],
    [0.3, 0.46, 0.45],
    [0.49, 0.31, 0.33],
    [0.5, 0, 0],
  ],
  8,
)
function mechanicalHand(frame, s, id, paint, trim, light, size, closure, spread) {
  const claw = [4, 7, 9].includes(id),
    plated = [0, 3, 6, 8].includes(id)
  const metal = id === 7 || id === 1 ? 0xd89843 : 0x505568
  const scale = size * (claw ? 1.13 : plated ? 1.16 : 1.04)
  const hand = tr(frame, -0.046, 0, 0, 0.13, s * (0.22 - closure * 0.85), s * 0.21)
  for (let i = 0; i < 12; i++) hand[i] *= scale
  const axial = (shape, p, c, w, h, d, x, y, z) => draw(shape, p, c, w, h, d, x, y, z, -PI / 2)
  axial(tube, hand, black, 0.66, 0.42, 0.67, -0.255, 0, 0)
  axial(tube, hand, metal, 0.705, 0.092, 0.717, -0.297, 0, 0)
  axial(palmShell, hand, black, 0.877, 0.69, 0.55, 0.051, 0, 0)
  axial(armor, hand, paint, 0.897, 0.599, 0.336, 0.045, 0.009, s * 0.18)
  axial(armor, hand, trim, 0.56, 0.424, 0.137, -0.009, 0, s * 0.312)
  for (let j = -1; j < 2; j++)
    draw(
      box,
      hand,
      j ? metal : light,
      0.235,
      0.047,
      0.033,
      -0.023,
      j * 0.115,
      s * 0.381,
      -0.2,
      0,
      0,
      j ? 0 : 1.34,
    )
  for (let side of [-1, 1])
    draw(tube, hand, metal, 0.092, 0.041, 0.092, -0.115, 0.319 * side, s * 0.275, 0, 0, PI / 2)
  // Four metacarpals fan independently. Joint rotations accumulate down the chain.
  for (let digit = 0; digit < 4; digit++) {
    const length = [0.95, 1, 0.919, 0.758][digit],
      y = 0.113 * (3 - 2 * digit)
    const width = plated ? 0.224 : 0.192
    let link = tr(
      hand,
      0.284 - 0.021 * (digit - 1) ** 2,
      y,
      0.042 * s,
      y * spread,
      s * (closure * 1.14 - 0.19 + 0.066 * digit),
    )
    for (let k = 0; k < 3; k++) {
      const len = length * [0.316, 0.234, 0.195][k],
        w = width * (1 - 0.09 * k)
      draw(tube, link, black, w * 1.06, w * 0.914, w * 1.06)
      draw(tube, link, metal, w * 0.67, w * 0.964, w * 0.67)
      axial(fingerShell, link, k == 0 && plated ? paint : trim, w, len + 0.055, w * 1.08, len * 0.48, 0, 0)
      if (k === 0) {
        axial(armor, link, paint, w * 1.015, len * 0.81, w * 0.473, len * 0.43, 0, s * w * 0.377)
        draw(box, link, metal, 0.042, w * 0.754, 0.031, 0.039, 0, w * 0.583 * s)
      }
      if (k == 2 && claw) {
        {
          const nail = tr(link, len * 0.81, 0, 0.025 * s, 0, -s * 0.49)
          draw(
            blade,
            nail,
            id == 9 ? 0xfa1438 : light,
            0.168,
            id == 9 ? 0.465 : 0.283,
            0.133,
            id == 9 ? 0.183 : 0.116,
            0,
            0,
            -PI / 2,
          )
          if (id === 9)
            draw(blade, nail, 0xff4567, 0.063, 0.335, 0.072, 0.219, 0, 0.042 * s, -PI / 2, 0, 0, 1.15)
        }
      }
      link = tr(link, len, 0, 0, 0, s * (closure * (k ? 1.22 : 1.45) + (1 - closure) * (k ? 0.48 : 0.29)))
    }
  }
  const thumb = tr(hand, -0.068, 0.307, -0.107 * s, 0.89 - 0.44 * closure, s * 1.01)
  draw(helm, thumb, paint, 0.348, 0.291, 0.32)
  axial(fingerShell, thumb, trim, 0.234, 0.371, 0.262, 0.152, 0, 0)
  const tip = tr(thumb, 0.323, 0, 0, -0.624 - closure * 0.924, s * (0.37 + closure * 0.41))
  draw(tube, tip, metal, 0.207, 0.19, 0.207)
  axial(fingerShell, tip, paint, 0.211, 0.289, 0.218, 0.14, 0, 0)
}

// Layered guards around the shoulder bearings. All hardware follows the upper body.
function pauldrons(arm, id, s, paint, trim, light, bulk) {
  const panel = tr(
    arm,
    0,
    0,
    s * (id === 9 ? 0.459 : id === 3 ? 0.345 : id === 1 || id === 7 ? 0.337 : 0.23 * bulk),
  )
  const disk = (r, z, c, x = 0, y = 0, h = 0.024) => draw(tube, panel, c, r, h, r, x, y, z * s, 0, 0, PI / 2)
  const stud = (x, y, z) => {
    disk(0.039, z, steel, x, y)
    disk(0.018, z + 0.011, black, x, y, 0.007)
  }
  if (id === 1 || id === 7) {
    const gold = id === 1 ? 0xffbe55 : trim
    for (let i = 0; i < 3; i++) {
      const row = tr(arm, 0, 0.19 - i * 0.107, (0.17 + i * 0.037) * s, 0, 0, s * 0.22)
      draw(armor, row, black, 0.594, 0.156, 0.397)
      draw(armor, row, paint, 0.608, 0.134, 0.41, 0, 0.024)
      draw(armor, row, gold, 0.611, 0.023, 0.416, 0, -0.024)
      for (let j of [-1, 1])
        draw(tube, row, gold, 0.035, 0.064, 0.035, j * 0.17, 0.035, s * 0.147, 0, 0, PI / 2)
    }
    const crest = tr(arm, 0, 0.184, s * 0.396)
    draw(tube, crest, gold, 0.171, 0.035, 0.171, 0, 0, 0, 0, 0, PI / 2)
    draw(tube, crest, trim, 0.149, 0.046, 0.149, 0, 0, 0, 0, 0, PI / 2)
    for (let j = -1; j < 2; j++)
      draw(box, crest, gold, 0.025, 0.104 - Math.abs(j) * 0.04, 0.013, j * 0.038, 0, 0.025 * s, -0.42)
  } else if (id === 9 || id === 0 || id === 8 || id === 3) {
    const radius = id === 9 ? 0.38 : id === 3 ? 0.34 : 0.29
    disk(radius, 0, black, 0, 0, 0.084)
    disk(radius * 0.87, 0.046, id === 8 ? trim : steel)
    disk(radius * 0.79, 0.058, trim)
    disk(radius * 0.63, 0.075, black)
    disk(radius * 0.47, 0.081, light)
    draw(orb, panel, light, radius * 0.395, radius * 0.395, 0.065, 0, 0, 0.098 * s, 0, 0, 0, 1.42)
    draw(orb, panel, white, 0.041, 0.041, 0.015, 0.021, 0.029, 0.127 * s, 0, 0, 0, 1.18)
    for (let j = 0; j < 6; j++)
      stud(radius * 0.421 * sin((j * PI) / 3), radius * 0.421 * cos((j * PI) / 3), 0.062)
    if (id === 9)
      for (let j = -1; j <= 1; j++) {
        const thorn = tr(arm, j * 0.19, 0.321, 0.196 * s, -j * 0.49 + 0.37, 0, 0.49 * s)
        draw(tube, thorn, black, 0.19, 0.139, 0.19)
        draw(tube, thorn, 0xb0193d, 0.173, 0.042, 0.173, 0, 0.072)
        draw(blade, thorn, paint, 0.152, 0.337, 0.141, 0, 0.195)
        draw(blade, thorn, 0xed224b, 0.079, 0.153, 0.071, 0, 0.318)
      }
    if (id === 8) for (let i = 0; i < 2; i++) draw(ring, arm, trim, 0.583, 0.034, 0.544, 0, 0.08 + i * 0.086)
  } else {
    disk(0.182, 0.011, black)
    disk(0.146, 0.026, steel)
    disk(0.126, 0.04, trim)
    for (let j = -1; j <= 1; j++)
      draw(
        box,
        panel,
        light,
        0.017,
        0.089 - 0.033 * Math.abs(j),
        0.014,
        j * 0.031,
        0,
        0.056 * s,
        -0.35,
        0,
        0,
        1.15,
      )
  }
}
function pistonGlove(fist, s, paint, trim, light) {
  const axle = (r, h, x, c) => draw(tube, fist, c, r, h, r, x, 0, 0, PI / 2)
  axle(0.48, 0.367, -0.036, black)
  axle(0.553, 0.219, -0.083, paint)
  axle(0.564, 0.033, -0.18, trim)
  axle(0.592, 0.076, 0.044, trim)
  axle(0.49, 0.073, 0.102, 0x542217)
  for (let i = 0; i < 10; i++) {
    const a = (PI * i) / 5
    draw(tube, fist, black, 0.039, 0.037, 0.039, 0.074, 0.266 * sin(a), 0.266 * cos(a), PI / 2)
  }
  for (let j = 0; j < 4; j++) {
    const finger = tr(fist, 0.182, 0.163 - j * 0.108, 0, 0.2 - j * 0.13)
    draw(armor, finger, paint, 0.22, 0.123, 0.36)
    draw(box, finger, 0x66271c, 0.089, 0.092, 0.271, 0.075)
    for (let z of [-1, 1]) draw(tube, finger, black, 0.044, 0.026, 0.044, 0.119, 0, z * 0.081, PI / 2)
    draw(tube, finger, trim, 0.058, 0.033, 0.058, 0, 0, s * 0.16, 0, 0, PI / 2)
  }
  draw(helm, fist, paint, 0.18, 0.29, 0.145, 0.151, 0.093, -s * 0.174, -0.52)
  draw(tube, fist, black, 0.15, 0.078, 0.15, -0.065, 0, s * 0.265, 0, 0, PI / 2)
  draw(tube, fist, light, 0.105, 0.08, 0.105, -0.065, 0, s * 0.274, 0, 0, PI / 2, 1.33)
}
