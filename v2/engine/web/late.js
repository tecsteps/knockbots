// The full-size maps of the robots (2040; tools/sharp.py). A fight starts with maps of 1020; these come afterwards, one file at a time, behind sound
// and arena, and take their place when nobody can see it. Whatever goes wrong here, the small maps simply stay.
//   const late = new Late(manifest.late); late.start(engine, ['volt', 'ronin'], { cached, busy, now })
// The way of one map: worker (web/basis-worker.js) -> a new texture of double size, filled a few rows per picture -> its lower levels copied on the
// graphics card from the map in use -> kb_late_offer. The engine exchanges it between two pictures (app.cpp, closeUp).
const SLICE = 262144, WAIT = 250, frame = () => new Promise(requestAnimationFrame), sleep = ms => new Promise(ok => setTimeout(ok, ms))

// Not on phones and weak machines, not on slow or metered lines. tier: 0 phone, 1 low, 2 medium, 3 high
export function allowed(tier, nav = navigator, touch = matchMedia('(pointer: coarse)').matches) {
  const c = nav.connection
  return tier >= 2 && !touch && !c?.saveData && !/2g|3g/.test(c?.effectiveType || '') && !(nav.deviceMemory <= 4)
}

export class Late {
  constructor(list) { this.list = list || {}; this.turn = 0; this.had = new Set(); this.log = [] }        // log: what became of every file, for the tests
  stop() { this.turn++ }
  // cached: only what this visit has fetched before and the browser still keeps, nothing from the net. busy(): something more important is loading. now: tests, no pauses
  async start(E, robots, { cached = false, busy = () => false, now = false } = {}) {
    const turn = ++this.turn, m = E.m, here = () => turn === this.turn && E.m === m && !E.dead
    const free = async () => { while (here() && !now && (document.hidden || busy() || !m._kb_loaded())) await sleep(WAIT); return here() }
    let full = false
    for (const robot of new Set(robots)) {
      const done = []
      for (const [small, late, size] of this.list[robot] || []) {
        if (cached && !this.had.has(late)) continue
        if (!await free()) break
        const url = '/assets/' + small, base = this.base(E, url); if (!base) continue        // already in, or this device keeps smaller maps
        try { const t = await this.load(E, base, '/assets/' + late, cached, now, here, free); if (t) { done.push([url, t, size]); this.had.add(late) } }
        catch (e) { if (!cached) this.log.push([late, 'failed']), console.warn('late map: ' + late + ': ' + e.message); if (full = !!e.memory || cached) break }
      }
      // all maps of one robot in the same picture
      for (const [url, t, size] of done) { if (here() && this.base(E, url)) { m.late.next = t; if (E.str(url, p => m._kb_late_offer(p, t.width, cached ? 0 : size))) { this.log.push([url.split('/').slice(-2).join('/'), 'offered']); continue } } t.destroy() }
      if (!here() || full && !cached) return
    }
  }
  base(E, url) { return E.str(url, p => E.m._kb_late_base(p)) ? { tex: E.m.late.base, device: E.m.late.device } : null }

  async load(E, { tex, device }, late, cached, now, here, free) {
    const caps = tex.format.startsWith('astc') ? 2 : tex.format.startsWith('bc') ? 1 : 0; if (!caps) return null           // unpacked it would be 17 MB for each map
    const t = await E.transcode(late, tex.format.endsWith('-srgb') ? 0 : 2, caps, 0, cached ? { cache: 'only-if-cached', mode: 'same-origin' } : { priority: 'low' })
    if (!await free()) return null
    if (t.format !== tex.format || t.w !== tex.width * 2 || t.h !== tex.height * 2) throw Error('does not fit on the small map')
    device.pushErrorScope('validation'); device.pushErrorScope('out-of-memory')
    const big = device.createTexture({ label: late.split('/').pop(), size: [t.w, t.h], format: t.format, mipLevelCount: tex.mipLevelCount + 1, usage: 7 })
    const [lack, wrong] = await Promise.all([device.popErrorScope(), device.popErrorScope()]); if (lack || wrong) { big.destroy(); throw Object.assign(Error((lack || wrong).message || 'no memory'), { memory: true }) }
    const { data, row, rows } = t.mips[0], edge = t.edge, step = now ? rows : Math.max(1, Math.floor(SLICE / row))
    for (let y = 0; y < rows; y += step) {
      if (!now) await frame(); if (!here()) { big.destroy(); return null }
      const n = Math.min(step, rows - y); device.queue.writeTexture({ texture: big, origin: [0, y * edge] }, data, { offset: y * row, bytesPerRow: row, rowsPerImage: n }, [t.w, n * edge])
    }
    const e = device.createCommandEncoder(), whole = v => Math.ceil(v / edge) * edge
    for (let l = 0; l < tex.mipLevelCount; l++) e.copyTextureToTexture({ texture: tex, mipLevel: l }, { texture: big, mipLevel: l + 1 }, [whole(Math.max(1, tex.width >> l)), whole(Math.max(1, tex.height >> l))])
    device.queue.submit([e.finish()]); return big
  }
}
