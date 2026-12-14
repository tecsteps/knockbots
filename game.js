const game = new WebAssembly.Instance(
  new WebAssembly.Module(Uint8Array.from(atob(binary), (c) => c.charCodeAt(0))),
).exports
const g = new Float32Array(game.memory.buffer, game.state(), 63),
  p = g.subarray(8, 27),
  cpu = g.subarray(27, 46)
const picks = [0, 1],
  names = ['Training', 'Easy', 'Normal', 'Hard']
let side = 0,
  stage = 0,
  diff = 1,
  mode = 'menu',
  keys = 0,
  tap = 0,
  slamAge = 100,
  slamX = 0,
  age = 100,
  eventId = 0,
  delay = 0,
  time = 0,
  worldTime = 0,
  acc = 0,
  last = 0,
  zoom = 4,
  focusX = 0
let brokenPart = -1,
  finishStyle = 0
const priorWear = new Float32Array(6)
let sound = true,
  ctx,
  mix
function cue(name, bot) {
  if (sound && mix) mix.cue(name, bot ? Math.tanh((bot[0] - focusX) * 0.35) : 0, bot?.[11] || 0)
}
function enable() {
  if (sound && window.AudioContext) {
    ctx ??= new AudioContext()
    if (ctx.state != 'running') ctx.resume()
    mix ??= new ArcadeAudio(ctx)
  }
}
function audioToggle() {
  sound = !sound
  audioBtn.textContent = sound ? '♪ ON' : '♪ OFF'
  if (sound) {
    enable()
    cue('pick')
  } else ctx?.suspend()
}
document.addEventListener('pointerdown', enable, { once: true })
function refresh() {
  ;[one, two].forEach((el, i) => {
    el.querySelector('i').textContent = styles[picks[i]].slice(0, 2).reverse().join('  /  ')
    el.classList.toggle('active', side === i)
    picker.children[i].setAttribute('aria-pressed', String(side === i))
    el.querySelector('span').textContent = roster[picks[i]][0]
  })
  ;[...grid.children].forEach((el, i) => {
    el.className = i === picks[0] ? 'selected' : i === picks[1] ? 'cpu' : ''
    el.lastChild.hidden = !el.className
    el.lastChild.textContent = i === picks[0] ? '1P' : 'CPU'
  })
  paintLayers(stage)
  const panorama = window.knockbotsArt?.[stage] ?? `art/${stage}.png`
  sky.style.backgroundImage = `url("${panorama}")`
  place.textContent = stages[stage][0]
  level.textContent = names[diff + 1]
  cue('pick')
}
function selectSide(i) {
  side = i
  refresh()
}
function pick(i) {
  if (picks[1 - side] === i) picks.reverse()
  else picks[side] = i
  refresh()
}
function cycleStage(step) {
  stage = (stage + 5 + step) % 5
  refresh()
}
function difficulty() {
  // Engine levels run from -1 (Training) through 2 (Hard).
  diff = ((diff + 2) % names.length) - 1
  refresh()
}
function back() {
  fightLog.save()
  mode = 'menu'
  menu.hidden = false
  hud.hidden = dialog.hidden = true
  document.body.className = 'selecting'
  sky.style.transform = ''
  refresh()
}
const moveHints = document.querySelectorAll('[data-need]')
let priorLocks = -1
function updateLocks(left, right, legs, signature) {
  const locks = { hands: left && right, both: left || right, legs, signature }
  const mask = Number(left) + 2 * right + 4 * legs + 8 * signature
  if (mask === priorLocks) return
  priorLocks = mask
  for (const el of moveHints) {
    const off = locks[el.dataset.need]
    el.classList.toggle('lost', off)
    if (el.tagName === 'BUTTON') el.disabled = off
  }
}
function start(recordFight = true) {
  if (stats.dataset.report) stats.click()
  enable()
  document.activeElement.blur()
  const seed = crypto.getRandomValues(new Uint32Array(1))[0]
  game.reset(...picks, diff, seed)
  if (recordFight) fightLog.begin(seed)
  mode = 'fight'
  menu.hidden = dialog.hidden = true
  hud.hidden = false
  document.body.className = ''
  resetMotion()
  spills.length = 0
  brokenPart = -1
  touches.clear()
  touchKeys = 0
  for (const btn of touch.querySelectorAll('button')) btn.classList.remove('pressed')
  delay = 112
  eventId = keys = tap = focusX = 0
  age = slamAge = 100
  zoom = 3.92
  name1.textContent = '1P　' + roster[picks[0]][0]
  name2.textContent = roster[picks[1]][0] + '　CPU'
  cue('ready')
}
function freezeFrame() {
  if (mode === 'freeze') {
    mode = 'fight'
    last = performance.now()
    enable()
  } else if (mode === 'fight') {
    mode = 'freeze'
    ctx?.suspend()
    tap = keys = touchKeys = 0
    touches.clear()
  }
}
function pause() {
  if (mode === 'freeze') freezeFrame()
  if (mode != 'fight' || g[2]) return
  mode = 'pause'
  touchKeys = keys = tap = 0
  touches.clear()
  dialog.hidden = false
  guide.hidden = false
  upperKeys.textContent = p[2] === 1 ? 'S + D + J' : 'S + A + J'
  const away = p[2] === 1 ? '←' : '→'
  roundKeys.textContent = away + ' + K'
  crossKeys.textContent = away + ' + J'
  signatureTip.textContent = styles[p[11]][0] + ' / ' + styles[p[11]][2]
  message.textContent = 'Paused'
  again.textContent = 'Resume　↵'
}
function resume() {
  if (mode == 'pause') {
    mode = 'fight'
    dialog.hidden = true
  } else start()
}
const codes = {
  ArrowLeft: 1,
  ArrowRight: 2,
  ArrowUp: 4,
  ArrowDown: 8,
  KeyA: 1,
  KeyD: 2,
  KeyW: 4,
  KeyS: 8,
  KeyJ: 16,
  KeyK: 32,
  KeyL: 64,
  KeyI: 256,
  Space: 128,
}
const legalDialog = document.getElementById('legal')
function legalPage() {
  const page = location.hash.slice(1)
  if (!['imprint', 'privacy', 'terms'].includes(page)) {
    legalDialog.close()
    return
  }
  if (mode === 'fight') pause()
  for (const article of legalDialog.querySelectorAll('article')) article.hidden = article.id !== page
  if (!legalDialog.open) legalDialog.showModal()
  legalDialog.scrollTop = 0
}
legalDialog.addEventListener('close', () => {
  if (['#imprint', '#privacy', '#terms'].includes(location.hash))
    history.replaceState(null, '', location.href.split('#')[0])
})
window.addEventListener('hashchange', legalPage)
legalPage()
onkeydown = (e) => {
  if (legalDialog.open) return
  if (mode === 'menu' && e.code === 'F1') {
    e.preventDefault()
    location.hash = 'imprint'
    return
  }
  let k = e.code
  if (e.metaKey || e.ctrlKey || e.altKey) return
  if (codes[k] || ['Tab', 'Enter', 'Backspace'].includes(k)) e.preventDefault()
  if (e.repeat) return
  if (k === 'KeyP' && (mode === 'fight' || mode === 'freeze')) return freezeFrame()
  if (mode === 'freeze') {
    if (k === 'Escape') pause()
    return
  }
  enable()
  if (k == 'KeyM') audioToggle()
  if (k == 'KeyF') fullscreen()
  if (k == 'Backquote') stats.hidden = !stats.hidden
  if (mode == 'menu') {
    if (k == 'Tab') selectSide(1 - side)
    if (k == 'ArrowRight' || k == 'ArrowLeft') pick((picks[side] + (k == 'ArrowRight' ? 1 : 9)) % 10)
    if (k == 'KeyQ' || k == 'KeyE') cycleStage(k == 'KeyE' ? 1 : -1)
    if (k == 'KeyD') difficulty()
    if (k == 'Enter') start()
    if (k == 'KeyB') benchmark()
  } else if (mode == 'fight') {
    if (k == 'Escape') pause()
    if (codes[k]) {
      keys |= codes[k]
      tap |= codes[k]
    }
  } else if (k == 'Backspace') back()
  else if (k == 'Enter' || (k == 'Escape' && mode == 'pause')) resume()
}
onkeyup = (e) => (keys &= ~codes[e.code])
onblur = () => {
  if (mode === 'fight') pause()
}
function tick() {
  if (mode == 'pause' || mode == 'end') return
  time += 1 / 60
  if (mode == 'menu') return
  if (--delay === 0) cue('fight')
  if (delay > 5) tap = 0
  if (delay > 0) return
  age++
  slamAge++
  let prev = p[4],
    prevC = cpu[4],
    py = p[1],
    cy = cpu[1]
  priorWear.set(g.subarray(55, 61))
  const input = keys | touchKeys | tap
  game.step(input, -1)
  fightLog.record(input)
  tap = 0
  for (const bot of [p, cpu]) {
    if (bot[4] != (bot === p ? prev : prevC) || ((bot[4] === 5 || bot[4] === 8) && !bot[5] && !g[1])) {
      if ((bot[4] >= 5 && bot[4] <= 10) || bot[4] == 15 || bot[4] >= 26) cue('swing', bot)
      if (bot[4] == 2 && !(bot === p ? py : cy)) cue('jump', bot)
    }
    if (!bot[1] && (bot === p ? py : cy) > 0 && (bot === p ? prev : prevC) === 12) {
      slamAge = 0
      slamX = bot[0]
      cue('slam', bot)
    }
    if (!bot[1] && (bot === p ? py : cy) > 0) cue((bot === p ? prev : prevC) === 12 ? 'drop' : 'land', bot)
  }
  if (p[4] === 16 && prev !== 16) cue('special', p)
  if (cpu[4] === 16 && prevC !== 16) cue('special', cpu)
  if (g[2] && p[5] === 0) {
    finishStyle = 1 - finishStyle
    cue('ko')
  }
  if (eventId != g[3]) {
    eventId = g[3]
    const victim = 1 - g[7]
    brokenPart =
      g[6] === 1
        ? -1
        : spill(victim ? cpu : p, victim, priorWear.subarray(3 * victim), !(victim ? cpu : p)[3])
    if (brokenPart >= 0) cue('drop', victim ? cpu : p)
    age = 0
    cue(
      g[46] === 1
        ? 'perfect'
        : g[6] == 1
          ? 'block'
          : g[6] == 7
            ? 'throw'
            : g[6] == 5 || g[6] === 26
              ? 'jab'
              : 'slam',
      g[7] ? cpu : p,
    )
  }
  if (g[2] && p[5] > 146) {
    mode = 'end'
    guide.hidden = true
    dialog.hidden = false
    message.textContent = ['', 'Victory', 'Defeat', 'Draw'][g[2]]
    again.textContent = 'Rematch　↵'
  }
}
function frame(now) {
  if (mode === 'freeze') {
    last = now
    requestAnimationFrame(frame)
    return
  }
  if (sound && mix)
    mix.schedule(mode == 'menu' ? 5 : mode == 'fight' && !g[2] ? stage : -1, min(p[3], cpu[3]) < 31)
  const elapsed = now - last
  last = now
  worldTime += min(100, elapsed) / 1000
  if (mode === 'fight' && !document.hidden) renderBudget.sample(elapsed)
  acc += min(100, elapsed) * 0.06
  while (acc >= 1) {
    tick()
    acc--
  }
  const ratio = innerWidth / innerHeight,
    rim = stages[stage][3]
  if (mode == 'menu') {
    const scale = min(4.76, ratio * 3.4)
    begin(0, ratio < 1 ? 1.25 - 2.85 / scale : 0.98, scale, -0.054, rim)
    scrollLayers(0.55 * sin(worldTime * 0.27), 0, 0, 0, worldTime)
    backgroundMotion(stage, worldTime)
    for (let i = 0; i < 2; i++) {
      const dir = i ? -1 : 1
      const offset = [0, 0.025, -0.235, 0.117, 0.037, -0.194, -0.068, -0.15, 0.011, -0.102][picks[i]]
      robot(
        [(-dir * ratio * 3.52) / scale, offset, dir, 100, 0, 0, 0, 0, 0, 0, 0, picks[i]],
        time,
        0.42 + 0.09 * sin(time),
      )
    }
  } else {
    const shake =
      slamAge < 14
        ? 0.073 * (1 - slamAge / 14) * cos(slamAge * 2.7)
        : age < 7
          ? 0.029 * (1 - age / 7) * sin(age * 4)
          : 0
    const intro = smooth(delay / 112),
      finish = g[2] && g[2] != 3 ? smooth((p[5] - 17) / 76) : 0
    const winner = g[2] == 2 ? cpu : p
    const yaw =
      intro * 0.94 +
      finish * winner[2] * (0.52 + (finishStyle ? 0.22 : -0.13) * sin(p[5] * 0.026)) +
      0.024 * sin(time * 0.8)
    const wide = ratio >= 1.15
    const reveal = finish * smooth((p[5] - 66) / 73)
    const center =
      focusX * (1 - intro - finish) + intro * p[0] + finish * winner[0] + (wide ? reveal * ratio * 0.65 : 0)
    const move = intro + finish
    const dt = min(0.05, elapsed * 0.001)
    focusX += ((p[0] + cpu[0]) / 2 - focusX) * (1 - Math.exp(-dt * 12))
    const tossing = p[4] === 12 || cpu[4] === 12
    const height = max(p[1], cpu[1])
    const airZoom = tossing ? 2.25 + 0.76 * smooth(1 - height) : 3.92 - height * 1.04
    zoom +=
      (min(3.95, (14 * ratio) / (Math.abs(p[0] - cpu[0]) + 2.26), airZoom) - zoom) * (1 - Math.exp(-dt * 13))
    const scale =
      zoom +
      intro * (min(5.5, ratio * 5.3) - zoom) +
      finish * (min(wide ? (winner[11] === 2 ? 4.13 : 4.54) : 3.26, ratio * 5.15) - zoom)
    const lift = 1.23 - (ratio < 1 ? 1.95 / scale : 0) + height * 0.44
    const cameraY = lift * (1 - finish) + (wide ? 1.26 : 1.19 - 2.95 / scale) * finish + 0.131 * intro + shake
    // Keep the eye above the deck when portrait framing raises the action.
    begin(center + shake, cameraY, scale, max((0.49 - cameraY) / 7, 0.15 - 0.27 * move), rim, yaw)
    scrollLayers(center, yaw, move, max(p[1], cpu[1]), worldTime)
    gl.uniform4f(impact, g[4], g[5], 0.47, max(0, 1 - age / 11) * 1.17)
    arena(stage, worldTime, p, cpu)
    wreckage()
    const stepTime = mode == 'pause' ? 0 : dt
    pose(p, cpu, time, stepTime, 0, acc)
    pose(cpu, p, time, stepTime, 1, acc)
    if (slamAge < 22) {
      burst(slamX, 0.12, 7, slamAge)
      const u = slamAge / 22
      for (let j = 0; j < 2; j++)
        draw(
          ring,
          identity,
          j ? 0xffbe66 : 0xffffff,
          0.64 + u * (3 + j),
          0.016,
          0.64 + u * (3 + j),
          slamX,
          0.028,
          0,
          0,
          0,
          0,
          -0.7 * (1 - u),
        )
    }
    burst(g[4], g[5], g[6], age)
    hp1.style.transform = 'scaleX(' + p[3] / 100 + ')'
    hp2.style.transform = 'scaleX(' + cpu[3] / 100 + ')'
    for (const bot of [p, cpu]) {
      const label = bot === p ? move1 : move2
      const j = bot === p ? 55 : 58
      const left = g[j] >= 28,
        right = g[j + 1] >= 28,
        legs = g[j + 2] >= 26
      const lock = [4, 5].includes(bot[11]) ? legs : left && right
      if (bot === p) updateLocks(left, right, legs, lock)
      const fault = [
        left && right ? 'NO ARMS' : left ? 'L ARM LOST' : right ? 'R ARM LOST' : '',
        legs ? 'LEGS DAMAGED' : '',
      ]
        .filter(Boolean)
        .join(' + ')
      label.textContent = fault
        ? '⚠ ' + fault + (lock ? ' · SPECIAL OFF' : bot[18] ? ' · ' + Math.ceil(bot[18] / 60) + 's' : ' · ◆')
        : (bot[3] <= 35 ? '⚠ CRITICAL  ·  ' : bot[3] <= 65 ? '⚠ SERVOS  ·  ' : '') +
          styles[bot[11]][0] +
          (bot[18] ? '  ' + Math.ceil(bot[18] / 60) + 's' : '  ◆')
      if (g[bot === p ? 61 : 62] >= 32) label.textContent = '⚠ GUARD LOW'
      label.style.color =
        fault || g[bot === p ? 61 : 62] >= 32
          ? '#ffa36e'
          : bot[4] == 16
            ? '#ffcd19'
            : bot[18]
              ? '#d2d3e2'
              : '#85ffff'
    }
    timer.textContent = String(Math.ceil(g[0] / 60)).padStart(2, '0')
    call.textContent = g[2]
      ? p[5] > 49
        ? ''
        : g[0]
          ? 'K.O.'
          : 'TIME'
      : delay > 51
        ? ''
        : delay > 14
          ? 'READY'
          : delay > -18
            ? 'FIGHT'
            : ''
    const result =
      (brokenPart >= 0 ? ['LEFT ARM OFF', 'RIGHT ARM OFF', 'LEG BREAK'][brokenPart] : '') ||
      ['', 'PERFECT GUARD', 'PUNISH +3', 'ANTI-AIR', 'GUARD BREAK'][g[46]] ||
      (g[6] === 1 ? 'BLOCK' : g[6] === 7 ? 'THROW' : '')
    const byPlayer = g[6] === 1 || brokenPart >= 0 || g[46] === 4 ? g[7] === 1 : !g[7]
    chain.style.left = tossing && ratio > 1 ? (byPlayer ? '24%' : '76%') : '50%'
    chain.style.color = byPlayer ? '#ffdc23' : '#ff6991'
    chain.textContent =
      age < 29 && result
        ? (byPlayer ? '1P  ' : 'CPU  ') + result
        : max(p[9], cpu[9]) > 1 && age < 35
          ? max(p[9], cpu[9]) + ' HITS'
          : ''
  }
  flush()
  highlights()
  if (!stats.hidden && !stats.dataset.report)
    stats.textContent = Math.round(1000 / elapsed) + ' FPS · ' + screen3d.width + ' × ' + screen3d.height
  requestAnimationFrame(frame)
}
roster.forEach(([name, color], id) => {
  const btn = document.createElement('button')
  btn.style.setProperty('--c', '#' + color.toString(16).padStart(6, '0'))
  btn.innerHTML = '<img><b>' + name + '</b><em></em>'
  btn.onclick = () => {
    enable()
    pick(id)
  }
  grid.append(btn)
  begin(0, [1.66, 1.58, 1.87, 1.32, 1.32, 1.8, 1.71, 1.82, 1.6, 1.63][id], 10.7, 0, [0.4, 0.62, 1], 0, 256)
  robot([id == 3 || id == 4 ? -0.48 : -0.19, 0, 1, 100, 0, 0, 0, 0, 0, 0, 0, id], 0, 0.6)
  flush()
  highlights()
  const thumb = document.createElement('canvas')
  thumb.width = thumb.height = 200
  thumb
    .getContext('2d')
    .drawImage(
      screen3d,
      (screen3d.width - screen3d.height) / 2,
      0,
      screen3d.height,
      screen3d.height,
      0,
      0,
      200,
      200,
    )
  btn.firstChild.src = thumb.toDataURL()
})
back()
requestAnimationFrame(frame)

async function fullscreen() {
  try {
    if (document.fullscreenElement) await document.exitFullscreen()
    else if (document.documentElement.requestFullscreen) await document.documentElement.requestFullscreen()
    else document.documentElement.webkitRequestFullscreen()
  } catch {
    full.hidden = true
  }
}
if (!document.fullscreenEnabled && !document.webkitFullscreenEnabled) full.hidden = true
const touches = new Map()
let touchKeys = 0
function pointer(e) {
  if (mode != 'fight' || (e.type != 'pointerdown' && !touches.has(e.pointerId))) return
  e.preventDefault()
  if (e.type === 'pointerdown') {
    enable()
    touch.setPointerCapture(e.pointerId)
  }
  if (e.type === 'pointerup' || e.type === 'pointercancel' || e.type === 'lostpointercapture')
    touches.delete(e.pointerId)
  else {
    const target = document.elementFromPoint(e.clientX, e.clientY)
    let bits = target?.disabled ? 0 : Number(target?.dataset.key) || 0
    if (target?.closest('.pad')) {
      const r = touch.firstElementChild.getBoundingClientRect()
      const dx = (e.clientX - r.left) / r.width - 0.5,
        dy = (e.clientY - r.top) / r.height - 0.5
      bits = (dx < -0.13 ? 1 : dx > 0.13 ? 2 : 0) | (dy < -0.13 ? 4 : dy > 0.13 ? 8 : 0)
    }
    touches.set(e.pointerId, bits)
  }
  const prev = touchKeys
  touchKeys = 0
  for (const bits of touches.values()) touchKeys |= bits
  tap |= touchKeys & ~prev
  for (const btn of touch.querySelectorAll('button'))
    btn.classList.toggle('pressed', !!(touchKeys & btn.dataset.key))
}
for (const type of ['pointerdown', 'pointermove', 'pointerup', 'pointercancel', 'lostpointercapture'])
  touch.addEventListener(type, pointer)
