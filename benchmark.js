// Press B from selection or open the game with ?benchmark.
async function benchmark() {
  if (mode !== 'menu') return
  const previous = [stage, ...picks, diff]
  function restoreSelection() {
    keys = 0
    ;[stage, picks[0], picks[1], diff] = previous
    back()
  }
  diff = 1
  const results = []
  const renderer = gl.getExtension('WEBGL_debug_renderer_info')
  const gpu = renderer ? gl.getParameter(renderer.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER)
  for (let i = 0; i < 5; i++) {
    stage = i
    picks[0] = i * 2
    picks[1] = i * 2 + 1
    refresh()
    start(false)
    delay = 0
    let contacts = 0
    const frames = []
    const sizes = new Set()
    while (frames.length < 22 || frames.at(-1) - frames[20] < 5000) {
      if (mode === 'freeze' || mode === 'pause' || mode === 'menu' || document.hidden) {
        restoreSelection()
        return
      }
      // At low frame rates a knockout can arrive during the sample.
      if (g[2]) {
        contacts += g[3]
        start(false)
        delay = 0
      }
      // Keep attack inputs long enough for a simulation tick on 120 Hz displays.
      const n = Math.floor(((frames.at(-1) || 0) - (frames[0] || 0)) * .06)
      keys = (p[2] == 1 ? 2 : 1) | (n >= 40 && n < 43 ? 256 : n % 23 < 3 ? 32 : n % 19 < 3 ? 16 : 0)
      frames.push(await new Promise(requestAnimationFrame))
      sizes.add(screen3d.width + '×' + screen3d.height)
    }
    const times = frames
      .slice(21)
      .map((v, n) => v - frames[n + 20])
      .sort((a, b) => a - b)
    results.push(
      [
        stages[i][0],
        (times.length * 1000 / (frames.at(-1) - frames[20])).toFixed(2) + ' fps',
        times[Math.ceil(times.length * .95)-1].toFixed(2) + ' ms p95',
        times.filter((t) => t > 20).length + ' over 20 ms',
        contacts + g[3] + ' contacts',
        [...sizes].join(' / '),
      ].join('   '),
    )
  }
  restoreSelection()
  const build = window.knockbotsBuild ? ' · ' + window.knockbotsBuild : ''
  const report = [gpu + build, ...results].join('\n')
  stats.dataset.report = 'true'
  stats.textContent = report
  stats.hidden = false
  stats.onclick = () => {
    delete stats.dataset.report
    stats.hidden = true
  }
  console.table(results)
  return report
}
if (new URLSearchParams(location.search).has('benchmark')) {
  const btn = document.querySelector('.options .fight')
  btn.textContent = 'Benchmark'
  btn.onclick = benchmark
}
