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
    this.main = bus(compressor, 0.77)
    this.music = bus(this.main, 0.67)
    this.fx = bus(this.main, 1)
    this.send = bus(this.music, 0.29)
    const echo = context.createDelay()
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
  }
  play(name, at, level, rate = 1, pan = 0, bus = this.music, delay = false) {
    const ctx = this.ctx,
      src = ctx.createBufferSource(),
      amp = ctx.createGain(),
      stereo = ctx.createStereoPanner()
    src.buffer = this.bank.get(name)
    src.playbackRate.value = rate
    amp.gain.value = level
    stereo.pan.value = pan
    src.connect(amp)
    amp.connect(stereo)
    stereo.connect(bus)
    if (delay) stereo.connect(this.send)
    src.start(at)
  }
  cue(name, pan = 0, voice = 0) {
    const t = this.ctx.currentTime,
      rate = (1.08 - voice * 0.018) * (0.97 + Math.random() * 0.06)
    const sound = (id, vol, pitch = 1, dt = 0) => this.play(id, t + dt, vol, pitch * rate, pan, this.fx)
    if (name == 'special') {
      sound('drive', 0.32, 0.81)
      sound('swish', 0.4, 0.42)
      sound('bell', 0.26, 0.71 + voice * 0.12, 0.07)
    }
    if (name === 'perfect') {
      sound('bell', 0.41, 1.39)
      sound('bell', 0.22, 2.085, 0.06)
    }
    if (name == 'block' || name === 'perfect') {
      sound('metal', 0.42, 1.3)
      sound('servo', 0.26, 0.66)
      sound('snare', 0.2, 0.74)
    }
    if (name == 'jab' || name == 'slam' || name == 'throw') {
      this.music.gain.setTargetAtTime(0.32, t, 0.009)
      this.music.gain.setTargetAtTime(0.67, t + 0.078, 0.085)
      sound('crush', 0.78, name == 'jab' ? 1.32 : 0.81)
      sound('metal', 0.27, 0.64, 0.012)
      sound('snare', 0.34, 0.83)
      sound('kick', 0.52, 0.88)
      if (name == 'throw') sound('swish', 0.5, 0.57, 0.07)
    }
    if (name == 'swing') {
      sound('swish', 0.26, 1.52)
      sound('servo', 0.13, 1.44)
    }
    if (name == 'jump') {
      sound('swish', 0.24, 0.75)
      sound('servo', 0.14, 1.7)
    }
    if (name == 'drop') {
      sound('crush', 0.91, 0.61)
      sound('metal', 0.29, 0.44, 0.02)
      sound('tom', 0.49, 0.62)
    }
    if (name == 'land') {
      sound('crush', 0.29, 0.94)
      sound('metal', 0.1, 0.52)
    }
    if (name == 'pick') {
      sound('bell', 0.23, 1.47)
      sound('servo', 0.115, 1.9)
    }
    if (name == 'fight' || name == 'ko' || name == 'ready') {
      const notes = name == 'ko' ? [7, 3, 0, -12] : name == 'ready' ? [0, 7] : [0, 7, 12]
      notes.forEach((v, i) => sound('lead', 0.29, 2 ** (v / 12), 0.086 * i))
      sound('open', 0.24, 0.71)
      sound('kick', 0.68, 0.74)
    }
  }
  schedule(track, intense = false) {
    const now = this.ctx.currentTime
    if (track !== this.track || this.next < now - 0.2) {
      this.next = now + 0.01
      this.beat = 0
      this.track = track
    }
    if (track < 0) return
    const [bpm, base, chords, melody] = scores[track]
    while (this.next < now + 0.105) {
      const b = this.beat++,
        i = b % 16,
        bar = Math.floor(b / 16) % 16,
        root = base + chords[bar % chords.length]
      const at = this.next + (track === 4 && i % 2 ? 0.014 : 0)
      this.next += 15 / bpm
      const fx = (...args) => this.play(args[0], at, ...args.slice(1))
      const note = (id, midi, v, pan = 0, echo = false) =>
        fx(
          id,
          v,
          2 ** ((midi - { pad: 57, drive: 57, pluck: 69, choir: 69, bass: 33, lead: 69, bell: 69 }[id]) / 12),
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
      if (beatMap[track].includes(i) || (intense && i % 4 === 0)) fx('kick', 0.54)
      if (track === 1 && [0, 3, 6, 7, 10, 14].includes(i))
        fx('tom', 0.37, i % 2 ? 1.66 : 0.73, i % 2 ? 0.46 : -0.2)
      if (track === 4 && [2, 5, 7, 11, 13, 15].includes(i))
        fx('tom', 0.24, 1.52 + (i % 3) * 0.51, 0.5 * Math.sin(i))
      if (track === 2 && [0, 2, 3, 6, 8, 11, 14].includes(i))
        note('drive', root + 12 + (i === 11 ? 7 : 0), 0.21, -0.15)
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
      if ([0, 3, 6, 8, 10, 14].includes(i)) note('bass', root + (i === 10 ? 12 : i === 14 ? 7 : 0), 0.46)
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
          ['lead', 'pluck', 'drive', 'choir', 'bell', 'lead'][track],
          base + 12 + melody[index],
          0.16,
          0.33 * Math.sin(b),
          true,
        )
      }
      if (bar % 4 == 2 || intense || track == 3) {
        if (i % 2)
          note(
            'bell',
            root + 24 + [0, 7, 12, 15, 19, 15, 12, 7][i >> 1],
            0.091,
            i % 4 == 1 ? -0.61 : 0.61,
            true,
          )
      }
    }
  }
}
