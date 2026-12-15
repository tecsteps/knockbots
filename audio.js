// Original scores. Positions are sixteenths, harmonies and motifs in semitones.
const scores = [
  [142, 38, [0, -4, 3, -2, 0, -4, 5, -2], [12, 19, 15, 14, 10, 7, 12, 14, 15, 19, 22, 19, 17, 15, 14, 10]],
  [126, 40, [0, 0, -5, -2, 0, 3, -5, -2], [12, 14, 15, 19, 22, 19, 15, 14, 7, 10, 12, 15, 14, 12, 10, 7]],
  [154, 35, [0, 1, 0, -2, 0, 6, 5, 1], [0, 12, 13, 7, 6, 3, 7, 1, 12, 13, 18, 19, 15, 13, 12, 7]],
  [132, 42, [0, 3, 10, 5, 0, 7, 3, 5], [19, 22, 26, 24, 19, 15, 14, 10, 12, 15, 19, 22, 24, 26, 22, 19]],
  [136, 36, [0, 5, 3, 7, 0, 5, 10, 7], [7, 10, 12, 15, 17, 15, 12, 10, 14, 17, 19, 22, 15, 14, 12, 7]],
  [112, 38, [0, 3, -4, -2], [12, 19, 22, 19, 15, 14, 12, 10, 7, 10, 14, 15, 19, 17, 15, 14]],
]
class ArcadeAudio {
  constructor(context) {
    this.ctx = context
    this.bank = new Map()
    const bus = (output, level) => {
      const n = context.createGain()
      n.gain.value = level
      n.connect(output)
      return n
    }
    const compressor = context.createDynamicsCompressor()
    Object.entries({ threshold: -14, knee: 9, ratio: 5, attack: 0.004, release: 0.17 }).forEach(
      ([k, v]) => (compressor[k].value = v),
    )
    compressor.connect(context.destination)
    this.main = bus(compressor, 0.62)
    this.music = bus(this.main, 0.62)
    this.fx = bus(this.main, 1)
    // Send only the delayed signal back. Routing the send directly to the
    // music bus as well would double up the dry melody against the drums.
    this.send = context.createGain()
    this.send.gain.value = 0.26
    const echo = (this.echo = context.createDelay())
    echo.delayTime.value = 0.313
    const filter = context.createBiquadFilter()
    filter.frequency.value = 3100
    this.send.connect(echo)
    echo.connect(filter)
    const wide = context.createStereoPanner()
    wide.pan.value = -0.68
    filter.connect(wide)
    wide.connect(this.music)
    filter.connect(bus(echo, 0.32))
    // Short stereo room with independent diffuse tails
    const room = context.createConvolver()
    room.buffer = this.make(0.8, (t, noise) => noise * Math.exp(-7 * t) * (t < 0.018 ? 0 : 1), 2)
    this.fx.connect(bus(room, 0.19))
    room.connect(this.main)
    this.kit()
  }
  make(duration, fn, channels = 1) {
    const rate = this.ctx.sampleRate,
      buffer = this.ctx.createBuffer(channels, Math.ceil(duration * rate), rate)
    let seed = 812
    for (let c = 0; c < channels; c++) {
      const data = buffer.getChannelData(c)
      let low = 0,
        previous = 0
      for (let i = 0; i < data.length; i++) {
        seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
        const noise = seed / 2147483648 - 1,
          t = i / rate
        low += 0.1 * (noise - low)
        data[i] = fn(t, noise, low, noise - previous, c) * Math.min(1, (duration - t) * 130)
        previous = noise
      }
    }
    return buffer
  }
  kit() {
    const wave = (n) => Math.sin(2 * Math.PI * n),
      decay = Math.exp
    const add = (name, d, fn) => this.bank.set(name, this.make(d, fn))
    add(
      'kick',
      0.4,
      (t, n) =>
        Math.tanh(1.7 * wave(48 * t + 2.25 * (1 - decay(-79 * t))) + n * 0.35 * decay(-240 * t)) *
        decay(-11 * t),
    )
    add(
      'snare',
      0.29,
      (t, n, l) =>
        ((n - l) * 0.69 + wave(176 * t + 0.58 * (1 - decay(-90 * t))) * decay(-23 * t)) * decay(-16 * t),
    )
    add('hat', 0.14, (t, n, l, h) => h * 0.54 * decay(-43 * t))
    add('open', 0.68, (t, n, l, h) => h * 0.36 * decay(-7 * t))
    add(
      'metal',
      0.62,
      (t, n, l, h) =>
        (wave(761 * t) + 0.64 * wave(1297 * t) + 0.47 * wave(2850 * t) + h * 0.83) * decay(-10 * t) * 0.46,
    )
    add(
      'crush',
      0.47,
      (t, n, l, h) =>
        Math.tanh((3 * l + n * 0.37 + wave(81 * t + 1.6 * (1 - decay(-66 * t)))) * 1.6) * decay(-13 * t),
    )
    add('swish', 0.23, (t, n, l) => l * 2.7 * Math.sin((Math.PI * t) / 0.23) ** 2)
    add('servo', 0.29, (t, n, l) => Math.tanh(wave(490 * t - 640 * t * t) + l * 2) * decay(-14 * t) * 0.56)
    add(
      'bass',
      0.39,
      (t) =>
        (0.7 * wave(55 * t) + 0.29 * wave(110 * t + 2.4 * decay(-14 * t) * wave(55 * t))) *
        decay(-7 * t) *
        Math.min(1, t * 400),
    )
    add(
      'lead',
      0.84,
      (t) =>
        (0.58 * wave(440 * t + 1.74 * decay(-9 * t) * wave(880 * t)) +
          0.29 * wave(441.6 * t) +
          0.13 * wave(1320 * t)) *
        decay(-4.7 * t) *
        Math.min(1, t * 160),
    )
    add(
      'bell',
      1.25,
      (t) => wave(440 * t + 2.1 * decay(-7 * t) * wave(1321 * t)) * decay(-3.9 * t) * Math.min(1, t * 380),
    )
    add(
      'pluck',
      0.94,
      (t, n, l) =>
        ((wave(440 * t + 0.19 * (1 - decay(-145 * t))) + 0.54 * wave(881 * t) + 0.21 * wave(1323 * t)) *
          decay(-6 * t) +
          l * decay(-45 * t)) *
        0.65 *
        Math.min(1, t * 800),
    )
    add(
      'drive',
      0.61,
      (t) =>
        Math.tanh(2.4 * (wave(220 * t) + 0.63 * wave(330 * t) + 0.39 * wave(442 * t + wave(110 * t)))) *
        decay(-6 * t) *
        Math.min(1, t * 330),
    )
    add(
      'tom',
      0.48,
      (t) => wave(99 * t + 0.49 * (1 - decay(-110 * t)) + wave(198 * t) * 0.22) * decay(-9 * t),
    )
    add(
      'choir',
      1.45,
      (t) =>
        (wave(442 * t + 0.14 * wave(5 * t)) + wave(438 * t) + wave(879 * t) * 0.34) *
        0.38 *
        Math.min(1, t * 11) *
        decay(-2.41 * t),
    )
    add(
      'pad',
      2.45,
      (t) =>
        (wave(220 * t) + wave(219.27 * t) + 0.35 * wave(441 * t)) *
        0.33 *
        Math.min(1, t * 6) *
        decay(-1.6 * t),
    )
    // Pre-render resonances once per context. Pitch sweeps use integrated
    // frequency so the low end settles on a stable note after each attack.
    add(
      'sub',
      0.89,
      (t, n, l) => Math.tanh(1.7 * wave(43 * t + 2.35 * (1 - decay(-38 * t))) + 0.31 * l) * decay(-6 * t),
    )
    add(
      'hammer',
      0.39,
      (t, n, l) =>
        (wave(115 * t + 1.6 * (1 - decay(-100 * t))) + 0.46 * wave(247 * t) + l * 2.7) * decay(-23 * t),
    )
    add(
      'plate',
      1.03,
      (t, n, l) =>
        (0.45 * wave(197 * t) +
          0.26 * wave(347 * t) +
          0.21 * wave(493 * t) +
          0.16 * wave(942 * t) +
          0.1 * wave(1528 * t)) *
          decay(-5 * t) +
        l * decay(-32 * t),
    )
    add(
      'snap',
      0.18,
      (t, n, l, h) =>
        (0.35 * h + 0.62 * wave(1020 * t + 1.5 * wave(437 * t))) * decay(-72 * t) +
        0.43 * wave(415 * t) * decay(-31 * t),
    )
    add(
      'hydraulic',
      0.41,
      (t, n, l) =>
        (0.8 * l + 0.12 * n + 0.14 * wave(317 * t + 260 * t * t)) * Math.min(1, t * 95) * decay(-7 * t),
    )
    add('spring', 0.55, (t) => wave(510 * t - 243 * t * t + 1.2 * wave(28 * t)) * 0.69 * decay(-9 * t))
    add(
      'fault',
      0.49,
      (t, n, l, h) =>
        (h * 0.35 + wave(1240 * t + 2.7 * n) * 0.27) *
        Number(wave(17 * t) + wave(31 * t) > 0.68) *
        decay(-5 * t),
    )
    add(
      'shear',
      0.58,
      (t, n, l) =>
        Math.tanh(
          3 * l + 0.6 * wave(417 * t - 197 * t * t + wave(43 * t)) + 0.34 * wave(768 * t - 265 * t * t),
        ) *
        (0.36 + 0.4 * Math.abs(wave(19 * t))) *
        decay(-5 * t),
    )
    add(
      'motor',
      0.77,
      (t, n, l) =>
        (wave(183 * t - 98 * t * t + 0.36 * wave(73 * t)) * 0.43 + wave(366 * t - 196 * t * t) * 0.2 + l) *
        decay(-3.8 * t),
    )
    add(
      'turbine',
      1.55,
      (t, n, l) =>
        (wave(74 * t + 7.5 * (1 - decay(-7 * t))) + 0.24 * wave(147 * t) + l) * decay(-2.8 * t) * 0.64,
    )
    add(
      'air',
      3.8,
      (t, n, l) => (l + wave(45 * t) * 0.21 + wave(89 * t) * 0.11) * Math.sin((Math.PI * t) / 3.8) ** 2,
    )
    add('reed', 1.24, (t) => {
      const ph = 440 * t + 0.054 * wave(5.5 * t) * Math.min(t * 4, 1)
      return (
        Math.tanh(1.3 * wave(ph) + 0.39 * wave(ph * 2) + 0.24 * wave(ph * 3.009) + 0.47 * wave(ph * 0.997)) *
        Math.min(1, t * 30) *
        decay(-3.25 * t)
      )
    })
    add(
      'reese',
      0.63,
      (t) =>
        (0.58 * wave(t * 55) +
          0.35 * Math.tanh(2.4 * (wave(109.4 * t) + 0.6 * wave(110.7 * t) + 0.27 * wave(165 * t)))) *
        Math.min(1, t * 260) *
        decay(-5.4 * t),
    )
    add(
      'clap',
      0.39,
      (t, n, l) => (n * 0.45 + l) * (0.37 + 0.62 * Math.max(0, wave(83 * t))) * decay(-12 * t),
    )
    add(
      'chain',
      0.65,
      (t, n, l) => (l + wave(619 * t) * 0.23 + wave(911 * t) * 0.16 + wave(1497 * t) * 0.09) * decay(-9 * t),
    )
    // Broken optics drop through a sequence of increasingly short tones.
    add('optics', 0.46, (t) => {
      const step = Math.floor(t * 19)
      const phase = t * 19 - step
      return (
        wave(phase * (82 - step * 8) + 0.36 * wave(phase * 11)) *
        Math.sin(Math.PI * phase) ** 2 *
        decay(-5.4 * t)
      )
    })
    // Small metal pieces bouncing on a hard floor. Each rebound gets
    // shorter and brighter. Only one buffer source is needed per cascade.
    add('shards', 0.53, (t, n, l, h) => {
      let out = 0
      for (let j = 0; j < 5; j++) {
        const x = t - 0.4 * (1 - 0.66 ** j)
        if (x < 0) break
        out +=
          (wave((1276 + 91 * j) * x) + 0.54 * wave((2043 + 105 * j) * x) + h * decay(-190 * x)) *
          decay(-42 * x) *
          0.47 *
          0.74 ** j
      }
      return out
    })
  }
  play(name, at, level, rate = 1, pan = 0, bus = this.music, delay = false) {
    const ctx = this.ctx,
      src = ctx.createBufferSource(),
      amp = ctx.createGain(),
      stereo = ctx.createStereoPanner()
    src.buffer = this.bank.get(name)
    src.playbackRate.value = rate
    amp.gain.value = delay ? level * 1.1 : level
    stereo.pan.value = pan
    src.connect(amp)
    amp.connect(stereo)
    stereo.connect(bus)
    if (delay) stereo.connect(this.send)
    src.start(at)
  }
  cue(name, pan = 0, voice = 0, part = -1) {
    const t = this.ctx.currentTime
    const rate =
      [1, 1.05, 1.14, 0.72, 1.18, 1.28, 0.94, 0.85, 0.77, 0.81][voice] * (0.92 + Math.random() * 0.16)
    const sound = (id, vol, pitch = 1, dt = 0, place = pan) =>
      this.play(id, t + dt, vol, pitch * rate, place, this.fx)
    const accent = (vol, dt = 0) => {
      const [id, pitch] = [
        ['hydraulic', 1.25],
        ['chain', 1.48],
        ['choir', 1.34],
        ['plate', 0.64],
        ['swish', 0.57],
        ['spring', 1.26],
        ['bell', 1.84],
        ['choir', 0.52],
        ['hydraulic', 0.53],
        ['motor', 0.65],
      ][voice]
      sound(id, vol, pitch, dt)
      if (voice === 8) sound('tom', vol * 0.58, 0.73, dt + 0.065)
      if (voice === 0) sound('fault', vol * 0.54, 1.21, dt)
    }
    const duck = (amount, hold, release) => {
      // A finishing hit can fire KO, a component break and an attack on
      // the same tick. The last cue must not erase the longer KO envelope.
      if (t < this.duckUntil && amount >= this.duckLevel) return
      this.duckUntil = t + hold
      this.duckLevel = amount
      const gain = this.music.gain
      gain.cancelScheduledValues(t)
      gain.setTargetAtTime(amount, t, 0.009)
      gain.setTargetAtTime(0.62, t + hold, release)
    }
    switch (name) {
      case 'backfist':
        sound('hydraulic', 0.19, 0.81)
        sound('swish', 0.34, 0.74, 0.065)
        sound('chain', 0.13, 1.24, 0.15)
        break
      case 'swing':
        sound('swish', 0.2, 1.39)
        accent(0.105)
        break
      case 'jump':
        sound('hydraulic', 0.26, 0.94)
        sound('swish', 0.19, 0.67)
        break
      case 'land':
        sound('hammer', 0.21, 0.69)
        sound('chain', 0.095, 1.22, 0.04)
        break
      case 'special':
        accent(0.49)
        sound('turbine', 0.28, 1.7)
        sound('drive', 0.21, 2 ** ([0, 5, 12, -5, 3, 7, 10, -2, -7, -9][voice] / 12), 0.065)
        break
      case 'block':
      case 'perfect':
        sound('plate', 0.42, 1.64)
        sound('snap', 0.38, 1.21)
        sound('servo', 0.17, 0.71, 0.027)
        if (name === 'perfect') {
          sound('bell', 0.32, 1.39)
          sound('bell', 0.17, 2.085, 0.06)
        }
        break
      case 'headbutt':
        duck(0.28, 0.11, 0.11)
        sound('hammer', 0.61, 0.78)
        sound('plate', 0.46, 1.18, 0.009)
        sound('sub', 0.39, 0.82)
        break
      case 'jab':
        duck(0.43, 0.045, 0.063)
        sound('hammer', 0.61, 1.38)
        sound('snap', 0.33, 0.81, 0.013)
        sound('hydraulic', 0.18, 1.4, 0.03)
        break
      case 'sweep':
        duck(0.32, 0.08, 0.08)
        sound('shear', 0.36, 0.74)
        sound('hammer', 0.46, 0.87)
        sound('chain', 0.32, 1.36, 0.07)
        break
      case 'slam':
      case 'launcher':
        duck(0.28, 0.11, 0.11)
        sound('hammer', 0.61, 0.91)
        sound('sub', 0.55, 1.09)
        sound('plate', 0.37, 0.86, 0.021)
        sound('crush', 0.26, 0.76, 0.038)
        if (name === 'launcher') sound('spring', 0.28, 0.71, 0.017)
        break
      case 'throw':
        sound('snap', 0.54, 0.6)
        sound('chain', 0.49, 0.89, 0.036)
        sound('servo', 0.26, 0.56, 0.07)
        sound('swish', 0.47, 0.65, 0.16)
        accent(0.24, 0.093)
        break
      case 'floor':
        duck(0.23, 0.14, 0.105)
        // Keep the bass centered and audible even on the heavy fighters.
        this.play('sub', t, 0.67, 0.96 + (rate - 1) * 0.35, 0, this.fx)
        sound('hammer', 0.56, 0.75)
        sound('crush', 0.26, 0.72, 0.015)
        sound('plate', 0.37, 0.82, 0.033)
        sound('tom', 0.28, 0.83, 0.159)
        sound('chain', 0.16, 0.92, 0.22, -pan * 0.42)
        break
      case 'break':
        duck(0.24, 0.19, 0.11)
        sound('shear', 0.31, 1.21, 0.039)
        sound('shards', 0.24, 1.16, 0.148, -pan * 0.45)
        if (part === 3) {
          sound('fault', 0.29, 1.36, 0.065)
          sound('optics', 0.37, 1, 0.113)
        } else if (part >= 4) {
          sound('plate', 0.43, 0.79, 0.087)
          sound('hydraulic', 0.39, 0.63, 0.14)
          sound('hammer', 0.32, 0.9, 0.254)
        } else if (part === 2) {
          sound('spring', 0.19, 0.68, 0.059)
          sound('chain', 0.26, 1.4, 0.083)
        } else {
          sound('fault', 0.31, 0.88, 0.094)
          sound('motor', 0.26, 0.7, 0.13)
        }
        break
      case 'debris':
        sound('chain', 0.24, 1.26)
        sound('plate', 0.17, 1.41, 0.016)
        sound('snap', 0.13, 1.2, 0.162)
        break
      case 'short':
        sound('fault', 0.19, 1.25)
        sound('motor', 0.117, 0.81)
        break
      case 'pick':
        sound('bell', 0.17, 1.47)
        accent(0.17)
        break
      case 'ready':
      case 'fight':
        ;(name === 'ready' ? [0, 7] : [0, 7, 12]).forEach((v, i) =>
          sound('reed', 0.204, 2 ** (v / 12), 0.078 * i),
        )
        sound('open', 0.21, 0.74)
        sound('kick', 0.6, 0.81)
        break
      case 'ko':
        duck(0.06, 0.68, 0.26)
        sound('sub', 0.81, 0.78)
        sound('shear', 0.37, 0.64, 0.04)
        sound('turbine', 0.5, 0.58, 0.09)
        sound('fault', 0.29, 0.57, 0.32)
        sound('plate', 0.32, 0.48, 0.54)
        break
      case 'win':
      case 'loss':
      case 'draw': {
        const win = name === 'win'
        const melody = win ? [0, 7, 12, 16, 19, 24] : name === 'draw' ? [7, 5, 2, 0] : [12, 7, 3, 2, 0, -12]
        const base = win ? 0.668 : 0.5
        for (const [i, n] of melody.entries()) {
          const at = t + i * (win ? 0.139 : 0.202)
          const hz = base * 2 ** (n / 12)
          this.play(win ? 'reed' : 'choir', at, 0.22, hz, 0, this.fx)
          this.play('pad', at, 0.18, hz, i % 2 ? 0.54 : -0.54, this.fx)
          if (i === 0 || i === melody.length - 1) {
            this.play('kick', at, 0.49, 0.89, 0, this.fx)
            this.play('drive', at, 0.16, base, 0, this.fx)
            this.play('choir', at, 0.21, base * (win ? 2 : 1), 0.3, this.fx)
          }
        }
        // Let the result cadence ring across the camera orbit and menu reveal.
        for (const [j, interval] of (win ? [0, 4, 7, 12] : [0, 3, 7, 10]).entries()) {
          this.play('pad', t + 1.21, 0.19, base * 2 ** (interval / 12), j % 2 ? 0.54 : -0.54, this.fx)
          this.play('choir', t + 1.24 + j * 0.042, 0.125, base * 2 ** (interval / 12), 0, this.fx)
        }
        this.play('plate', t + 1.21, 0.17, 0.62, 0, this.fx)
        this.play('tom', t + 1.04, 0.24, 1.3, -0.24, this.fx)
        this.play('tom', t + 1.13, 0.29, 0.94, 0.24, this.fx)
        this.play('sub', t + 1.21, 0.36, 0.95, 0, this.fx)
        accent(0.17, 0.96)
        break
      }
    }
  }
  schedule(track, intense = false) {
    const now = this.ctx.currentTime
    if (track !== this.track || this.next < now - 0.2) {
      this.next = now + 0.01
      this.beat = 0
      if (track >= 0) {
        this.echo.delayTime.setValueAtTime(45 / scores[track][0], now)
        this.duckUntil = 0
        this.music.gain.cancelScheduledValues(now)
        this.music.gain.setTargetAtTime(0.62, now, 0.045)
      }
      this.track = track
    }
    if (track < 0) return
    const [bpm, base, chords, melody] = scores[track]
    while (this.next < now + 0.105) {
      const b = this.beat++,
        i = b % 16,
        bar = Math.floor(b / 16) % 32,
        bridge = bar >= 16 && bar < 20 && !intense,
        chorus = bar >= 24 || intense,
        root = base + (bridge ? [-5, -4, 0, 2][bar - 16] : chords[bar % chords.length])
      const at = this.next + (track === 4 && i % 2 ? 0.014 : 0)
      this.next += 15 / bpm
      const fx = (...args) => this.play(args[0], at, ...args.slice(1))
      const note = (id, midi, v, pan = 0, echo = false) =>
        fx(
          id,
          v,
          2 **
            ((midi -
              { reese: 33, reed: 69, pad: 57, drive: 57, pluck: 69, choir: 69, bass: 33, lead: 69, bell: 69 }[
                id
              ]) /
              12),
          pan,
          this.music,
          echo,
        )
      const beatMap = [
        [0, 6, 8, 11],
        [0, 7, 10],
        [0, 3, 6, 8, 10, 14],
        [0, 4, 8, 12],
        [0, 3, 9, 14],
        [0, 6, 8, 11],
      ]
      // Ambient beds, stage-specific percussion, and a 32-bar A/B arrangement.
      if (track < 5 && i === 0 && bar % 2 === 0) {
        fx('air', [0.105, 0.142, 0.16, 0.124, 0.15][track], [0.89, 1.2, 0.71, 0.52, 1.43][track], 0.28)
        fx(['motor', 'chain', 'plate', 'turbine', 'hydraulic'][track], 0.08, 0.56, -0.63)
      }
      if (bridge) {
        if (i === 0) {
          note('pad', root + 12, 0.28, -0.43)
          note('choir', root + 19, 0.21, 0.53, true)
          fx('tom', 0.26, 0.73)
        }
        if ([3, 7, 12].includes(i)) note('pluck', root + 24 + (i === 7 ? 7 : 0), 0.14, 0.42, true)
        if (bar === 19 && i >= 10) fx('snare', 0.035 * (i - 9), 0.77 + i * 0.014)
        continue
      }
      if (i % 8 === 4) fx('clap', 0.16, 0.93, 0.32)
      if (i === 0 || (i === 10 && chorus)) fx('tom', 0.2, 0.67, -0.31)
      if (bar % 8 === 7 && i > 10) fx('tom', 0.24, 1.86 - (i - 10) * 0.22, (i - 13) * 0.31)
      if (chorus && track !== 2 && track !== 3 && [0, 6, 11].includes(i))
        note('drive', root + 12 + (i === 11 ? 7 : 0), 0.132, i === 6 ? 0.47 : -0.44)
      if (bar % 8 === 0 && i === 0) fx('open', 0.21, 0.53)
      if (beatMap[track].includes(i) || (intense && i % 4 === 0)) fx('kick', 0.54)
      if (track === 1 && [0, 3, 6, 7, 10, 14].includes(i))
        fx('tom', 0.37, i % 2 ? 1.66 : 0.73, i % 2 ? 0.46 : -0.2)
      if (track === 4 && [2, 5, 7, 11, 13, 15].includes(i))
        fx('tom', 0.24, 1.52 + (i % 3) * 0.51, 0.5 * Math.sin(i))
      if (track === 2 && [0, 2, 3, 6, 8, 11, 14].includes(i))
        note('drive', root + 12 + (i === 11 ? 7 : 0), 0.19, 0)
      if (track === 3 && i % 4 === 0) note('choir', root + 24 + [0, 3, 7, 14][i / 4], 0.15, 0.42, true)
      if (i % 8 === 4 || (bar % 4 === 3 && i >= 13))
        fx('snare', i % 8 === 4 ? (track == 1 ? 0.17 : 0.32) : 0.2, track == 2 ? 0.82 : 1)
      if (i % 2 === 0 || intense || bar % 4 === 3)
        fx(i == 14 ? 'open' : 'hat', i % 2 ? 0.055 : 0.115, 1 + i * 0.012, i % 4 ? 0.38 : -0.34)
      if (i == 0) {
        ;[0, bar % 4 == 1 ? 4 : 3, 7, 14].forEach((v, j) =>
          note('pad', root + 12 + v, 0.158, j % 2 ? 0.93 : -0.93),
        )
        if (bar % 4 == 0) fx('open', 0.23, 0.65)
      }
      if ([0, 3, 6, 8, 10, 14].includes(i))
        note(track === 1 || track === 3 ? 'bass' : 'reese', root + (i === 10 ? 12 : i === 14 ? 7 : 0), 0.43)
      const rhythms = [
        [0, 3, 6, 7, 10, 12],
        [0, 2, 7, 8, 10, 14],
        [0, 3, 6, 8, 11, 14],
        [0, 6, 10, 13],
        [1, 4, 6, 9, 12, 15],
        [0, 3, 6, 7, 10, 12],
      ]
      if (bar % 4 !== 2 && rhythms[track].includes(i)) {
        const index = (bar * 5 + Math.floor(i / 2) + (bar >= 8 ? 3 : 0)) % 16
        note(
          ['reed', 'pluck', 'drive', 'choir', 'bell', 'lead'][track],
          base + 12 + melody[index] + (bar >= 20 && bar < 24 ? -5 : 0),
          track === 4 ? 0.102 : 0.143,
          0.33 * Math.sin(b),
          true,
        )
      }
      if (bar % 8 >= 4 && [0, 6, 10, 14].includes(i)) {
        const hook = [
          [0, 7, 10, 7],
          [12, 7, 5, 3],
          [0, 3, 5, 10],
          [7, 10, 14, 12],
          [12, 10, 7, 3],
          [0, 7, 12, 15],
        ][track]
        note(track === 1 ? 'reed' : 'choir', root + 24 + hook[[0, 6, 10, 14].indexOf(i)], 0.147, -0.28, true)
      }
      if (bar % 4 == 2 || intense || track == 3) {
        if (i % 2)
          note(
            'bell',
            root + 24 + [0, 7, 12, 15, 19, 15, 12, 7][i >> 1],
            0.046,
            i % 4 == 1 ? -0.61 : 0.61,
            true,
          )
      }
    }
  }
}
