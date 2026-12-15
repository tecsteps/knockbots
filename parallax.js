// Fixed-resolution arcade scenery. Paint once per arena and move whole planes
// between the distant panorama and the 3D props without per-frame rasterization.
let paintedStage = -1,
  activityFrame = -1
const rooftops = []
function paintLayers(id) {
  if (paintedStage === id) return
  paintedStage = id
  rooftops.length = 0
  activityFrame = -1
  for (const [index, canvas] of [horizon, midground].entries()) {
    canvas.width = 1440
    canvas.height = 480
    const c = canvas.getContext('2d')
    let seed = 547 + id * 173 + index * 59
    const random = (n) => {
      seed = (1664525 * seed + 1013904223) >>> 0
      return Math.floor((n * seed) / 4294967296)
    }
    const base = ['#23264b', '#593341', '#382131', '#182444', '#123942'][id]
    const shadow = ['#131633', '#341f31', '#160f22', '#101933', '#0a2931'][id]
    const glow = ['#8afaff', '#ffbb63', '#ff6b23', '#8aefff', '#72ecba'][id]
    const fill = index ? shadow : base
    const box = (x, y, w, h, color = fill) => {
      c.fillStyle = color
      c.fillRect(Math.floor(x), Math.floor(y), w, h)
    }
    const tri = (x, y, w, h, color = fill) => {
      c.fillStyle = color
      c.beginPath()
      c.moveTo(x, y)
      c.lineTo(x - w, y + h)
      c.lineTo(x + w, y + h)
      c.fill()
    }
    canvas.style.opacity = index ? 0.79 : 0.46
    if (id === 0) canvas.style.opacity = index ? 0.95 : 0.76
    const floor = index ? 295 : 259
    for (let x = 0; x < 1440; ) {
      const w = 18 + random(37),
        y = floor - random(index ? 44 : 62)
      if (!index) rooftops.push({ x, y, w })
      if (id === 0) {
        box(x, y, w, 260)
        box(x + 3, y - 5, w / 2, 5)
        box(x, y, 2, 200, '#474475')
        if (random(3) === 0) {
          box(x + 8, y - 28, 1, 25)
          box(x + 8, y - 28, 2, 2, '#ff4979')
          box(x + w - 4, y, 1, 49, '#b34fbc')
        }
        for (let j = 4; j < w - 3; j += 5)
          for (let k = 4; k < 90; k += 6)
            if (random(4) === 0) box(x + j, y + k, 3, 2, random(7) ? '#5869a1' : glow)
      } else if (id === 1) {
        box(x - 1, y + 18, w + 2, 180)
        for (let j = 0; j < w; j += 6) {
          const top = y - 5 + random(29)
          for (let k = 0; k < 4; k++) tri(x + j, top + 6 * k, 5 + k * 2, 15)
        }
        if (random(6) === 0) {
          box(x, y - 38, 19, 68)
          box(x + 9, y - 57, 1, 21)
          for (let k = 0; k < 3; k++) {
            tri(x + 9, y - 46 + k * 14, 18 + k * 3, 11)
            box(x + 3, y - 34 + k * 14, 4, 2, glow)
            box(x + 11, y - 34 + k * 14, 4, 2, glow)
          }
        }
      } else if (id === 2) {
        box(x, y + 21, w, 160)
        for (let j = 0; j < w; j += 13) {
          tri(x + j + 6, y + 11, 8, 11)
          box(x + j + 1, y + 25, 9, 2, glow)
        }
        box(x + 3, y - 26, 9, 47)
        for (let k = 0; k < 4; k++) box(x + 2, y - 26 + k * 11, 11, 2, '#78363b')
        box(x + 4, y - 27, 7, 1, glow)
        box(x, y + 4, w, 3)
      } else if (id === 3) {
        if (!index) {
          for (let j = 0; j < 13; j++) box(x + random(w), random(280), 1, 1, '#e3faff')
        } else {
          box(x, 279, w, 80)
          box(x + 1, y, 9, 75)
          box(x + 2, y + 2, 7, 2, glow)
          box(x, 269, w, 5)
          box(x, 277, w, 1, '#6589bf')
          for (let j = 0; j < w - 6; j += 9) box(x + j, 283, 6, 2, random(3) ? '#486592' : glow)
        }
      } else {
        box(x, y + 14, w, 180)
        if (random(4) === 0) {
          box(x + 1, y - 22, 17, 60)
          box(x - 2, y - 27, 23, 6)
          for (let k = 0; k < 3; k++) box(x + 4, y - 17 + 6 * k, 5, 2, glow)
        }
        for (let j = 0; j < w; j += 3) {
          const top = y + random(22)
          box(x + j, top, 9, 14)
          box(x + j - 3, top + 4, 15, 12)
          box(x + j, top, 5, 1, '#226052')
        }
      }
      x += w
    }
  }
}

function scrollLayers(center, yaw, move, jump, t) {
  const pan = center + 1.9 * yaw
  const screen = Math.min(innerWidth, innerHeight * 1.78)
  sky.style.transform =
    'translate(' + -pan * 0.56 + '%,' + (move * 3 - jump * 0.75) + '%) scale(' + (1.025 + move * 0.2) + ')'
  for (const [i, layer] of [horizon, midground].entries()) {
    const x = screen * (-pan * (i ? 0.039 : 0.017) + 0.006 * sin(t * 0.23 + i))
    const y = move * (i ? 13 : 9) - jump * (i ? 2.45 : 1.55)
    layer.style.transform =
      'translate3d(calc(-50% + ' + x + 'px),' + y + '%,0) scale(' + (1 + move * (i ? 0.31 : 0.24)) + ')'
  }
  activity.style.transform = horizon.style.transform
  if (activityFrame !== Math.floor(t * 60)) {
    activityFrame = Math.floor(t * 60)
    animateSkyline(paintedStage, t)
  }
}

// Cache layered, wind-sheared cloud banks. Only their positions change per frame.
const cloudBanks = new Map()
function driftClouds(c, t, sunset) {
  for (let lane = 0; lane < 2; lane++) {
    const key = Number(sunset) * 2 + lane
    if (!cloudBanks.has(key)) {
      const strip = document.createElement('canvas')
      strip.width = 960
      strip.height = 124
      const brush = strip.getContext('2d')
      const noise = (n) => {
        const value = 43758.5453 * sin(n * 12.9898 + key * 78.233)
        return value - Math.floor(value)
      }
      for (let j = 0; j < 5; j++) {
        const base = 60 + 35 * noise(j + 22)
        for (let k = 0; k < 72; k++) {
          const u = noise(j * 72 + k)
          const r = (3 + 14 * noise(k + 28)) * sin(PI * u)
          const x = 25 + j * 184 + 156 * u
          const y = base - r * noise(k + j) - 11 * u - 11 * sin(PI * u) ** 2
          const grad = brush.createLinearGradient(x, y - r, x, y + r)
          grad.addColorStop(0, sunset ? '#ffdf95' : '#bf89fa')
          grad.addColorStop(0.27, sunset ? '#ef9372' : '#735adc')
          grad.addColorStop(1, sunset ? '#9a567a' : '#26266a')
          brush.fillStyle = grad
          brush.beginPath()
          brush.ellipse(x, y, 4 + r * 1.37, 1 + r * 0.76, -0.1, 0, PI * 2)
          brush.fill()
        }
      }
      cloudBanks.set(key, strip)
    }
    const bank = cloudBanks.get(key)
    const offset = (t * (lane ? 14 : 6)) % bank.width
    c.globalAlpha = lane ? 0.21 : 0.27
    for (let x = offset - bank.width; x < 1440; x += bank.width) c.drawImage(bank, x, lane ? 59 : -12)
    c.globalAlpha = 1
  }
}

// These props live on the horizon plane, behind the closer skyline.
function animateSkyline(id, t) {
  const c = activity.getContext('2d')
  c.clearRect(0, 0, 1440, 480)
  const rect = (x, y, w, h, color) => {
    c.fillStyle = color
    c.fillRect(x | 0, y | 0, w, h)
  }
  function halo(x, y, r, color) {
    const glow = c.createRadialGradient(x, y, 0, x, y, r)
    glow.addColorStop(0, color)
    glow.addColorStop(1, color.slice(0, 7) + '00')
    c.fillStyle = glow
    c.fillRect(x - r, y - r, 2 * r, 2 * r)
  }
  function beam(x, y, dx, dy, w, color) {
    const grad = c.createLinearGradient(x, y, x + dx, y + dy)
    grad.addColorStop(0, color)
    grad.addColorStop(1, color.slice(0, 7) + '00')
    c.fillStyle = grad
    c.beginPath()
    c.moveTo(x - 1, y)
    c.lineTo(x + dx - w, y + dy)
    c.lineTo(x + dx + w, y + dy)
    c.lineTo(x + 1, y)
    c.fill()
  }
  if (id === 0 || id === 1) driftClouds(c, t, id === 1)
  if (id === 0) {
    for (const { x, y, w } of rooftops) {
      for (let j = 0; j < 4; j++) {
        const a = x + 4 + 5 * ((x + j * 7) % Math.floor((w - 6) / 5)),
          b = y + 4 + j * 6
        if (sin(t * (0.7 + j * 0.24) + x * 9 + j * 41) > 0.17) rect(a, b, 3, 2, j % 2 ? '#ffcd85' : '#88d7ff')
      }
      if (w > 41) {
        const power = sin(t * 3 + x) > 0.56
        rect(x + 7, y - 14, 1, 11, '#161b39')
        rect(x + 6, y - 15, 3, 2, power ? '#ff5b83' : '#842751')
        if (power) halo(x + 7, y - 14, 10, '#ff175fc0')
      }
    }
    for (let i = 0; i < 6; i++) {
      const x = 175 + i * 213
      beam(x, 259, 155 * sin(t * 0.71 + i * 4), -235, 44, i % 2 ? '#61eaff50' : '#fb67e643')
      halo(x, 257, 17, '#7bbfffad')
    }
    // Two distant airways with flowing headlights below the hero hovercars.
    for (let i = 0; i < 46; i++) {
      const side = i % 2 ? 1 : -1,
        x = 720 + side * (((i * 317 + t * (57 + 13 * (i % 4))) % 1490) - 745)
      const y = 170 + side * 15 + sin(x * 0.006) * 15 + (i % 3) * 3
      rect(x, y, 7, 2, '#30365a')
      rect(x + (side > 0 ? 6 : 0), y, 2, 1, side > 0 ? '#9cfaff' : '#ff699f')
      rect(x - side * 7, y, 7, 1, side > 0 ? '#54caff70' : '#ff448875')
    }
    for (let x = 10; x < 1440; x += 85) {
      rect(x, 263, 7, 85, '#191a33')
      rect(x - 5, 262, 17, 5, '#343558')
      rect(x + 1, 264, 1, 42, '#535580')
    }
    rect(0, 257, 1440, 6, '#151931')
    rect(0, 258, 1440, 1, '#858bdd')
    for (let x = 0; x < 1440; x += 29) rect(x, 261, 8, 1, '#34cde5')
    const train = ((t * 204 + 810) % 1900) - 65
    for (let j = 0; j < 7; j++) {
      const x = train - j * 58
      rect(x - 56, 243, 56, 14, '#171a3d')
      rect(x - 55, 243, 54, 2, '#a5a3d1')
      rect(x - 55, 253, 55, 2, '#ef397f')
      rect(x - 52, 246, 47, 5, '#356494')
      for (let i = 0; i < 7; i++) rect(x - 51 + i * 7, 247, 5, 3, i % 3 ? '#7fd2e0' : '#ffce87')
      rect(x - 4, 252, 4, 2, '#ffcae2')
      if (!j) {
        for (let i = 0; i < 12; i++) rect(x + i, 244 + i, 1, 13 - i, '#484e8e')
        rect(x + 4, 253, 7, 2, '#ffffff')
        halo(x + 10, 253, 22, '#76edffff')
      }
    }
  } else if (id === 1) {
    // Distant festival firework with a rising ember and falling gold stars.
    const cycle = t / 5.7
    const u = (cycle % 1) * 2.4
    const x0 = 720 + 275 * sin(Math.floor(cycle) * 13 + 1)
    if (u < 0.35) halo(x0, 255 - 145 * (u / 0.35), 7, '#fff0baff')
    else if (u < 1.35) {
      const a = u - 0.35
      const r = 65 * (1 - (1 - a) ** 3)
      c.globalAlpha = (1 - a) ** 2
      halo(x0, 110, 75, '#ffbe5688')
      for (let j = 0; j < 48; j++) {
        const angle = j * 2.4
        const reach = r * (0.65 + 0.35 * sin(j * 17))
        const x = x0 + reach * cos(angle)
        const y = 110 + reach * sin(angle) + 52 * a * a
        halo(x, y, 5, '#ffc05bee')
        rect(x, y, 2, 2, '#fffecd')
      }
      c.globalAlpha = 1
    }
    for (let i = 0; i < 28; i++) {
      const u = (t * (0.045 + 0.004 * (i % 5)) + i * 0.376) % 1
      const x = (i * 173 + 55 * u + 8 * sin(i + t)) % 1440,
        y = 296 - 290 * u
      const r = 3 + (i % 4)
      c.globalAlpha = min(1, (1 - u) * 7, u * 9)
      halo(x, y, 4 * r, '#ff661fa8')
      rect(x - r / 2, y - r, r, 2 * r, '#fa6331')
      rect(x - r / 2 + 1, y - r + 2, r - 2, r, '#ffd583')
      rect(x - 1, y + r, 2, 1, '#ffe780')
    }
  } else if (id === 2) {
    for (const { x, y } of rooftops) {
      const u = (t * 0.42 + x * 0.231) % 1
      const heat = sin(PI * u) ** 4
      if (x % 3 === 0) {
        const flow = 0.5 + 0.5 * sin(t * 1.7 + x)
        rect(x + 3, y, 8, 118, '#ff450d96')
        rect(x + 5, y, 2 + flow * 3, 118, '#ffb537de')
        halo(x + 7, y + ((t * 124 + x) % 106), 23, '#ff9035db')
      }
      halo(x + 7, y - 27, 10 + heat * 54, '#ff4c11bb')
      for (let i = 0; i < 5; i++) {
        const h = heat * (17 + 22 * sin(t * 12 + x + i) ** 2)
        beam(x + 6 + i, y - 26, 5 * sin(t * 4 + i), -h - 1, 4, '#ffaf33be')
      }
      for (let j = 0; j < 4; j++) {
        const v = (u + j * 0.25) % 1
        halo(x + 9 + v * 33, y - 28 - 76 * v, 12 + 21 * v, '#37233745')
      }
    }
  } else if (id === 3) {
    for (let i = 0; i < 7; i++) {
      const u = (t * 0.36 + i * 0.311) % 1
      const x = ((i * 649 + Math.floor(t * 0.36 + i * 0.311) * 307) % 1440) - 160 + u * 350,
        y = 19 + u * 179
      c.globalAlpha = sin(PI * u) ** 3
      beam(x, y, -103, -53, 4, '#86ccffcf')
      halo(x, y, 9, '#94dfffff')
      rect(x, y, 3, 2, '#efffff')
    }
    for (let i = 0; i < 96; i++) {
      const x = i * 15
      rect(x, 274, 8, 2, sin(t * 6 - i * 0.39) > 0.45 ? '#9bfcff' : '#4357a5')
    }
  } else {
    for (let k = 0; k < 32; k++) {
      const x = 720 + 469 * sin(k * 73 + t * 0.053)
      const y = 203 + 79 * cos(k * 29 + t * 0.42)
      halo(x, y, 5 + 3 * sin(k + t * 2), '#c1ff69ce')
    }
    for (let j = 0; j < 7; j++) {
      const x = 180 + j * 183
      beam(x, 0, -94 + 21 * sin(t * 0.51 + j), 294, 49, '#b1fff257')
      for (let i = 0; i < 16; i++) {
        const u = (i * 0.417 + t * (0.49 + 0.12 * (i % 4))) % 1
        const a = x + sin(i * 7 + t * 0.9) * 8 + u * 4,
          b = 214 + u * 89
        c.globalAlpha = 0.5 * sin(u * PI)
        rect(a, b, 2, 8 + u * 8, '#9bfbff')
      }
      c.globalAlpha = 1
      halo(x, 287, 38 + sin(t * 3 + j) * 6, '#70ffff65')
    }
  }
  c.globalAlpha = 1
}
