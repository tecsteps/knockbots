// Loads kb.wasm, owns the texture worker and restarts everything after a
// device loss. The rules (fight2.wasm) live outside, so the match survives a restart.
import createKB from '/gen/kb.js'

export class Engine {
  constructor(hooks) { this.hooks = hooks; this.worker = null; this.jobs = new Map(); this.first = new Map(); this.next = 1 }

  // how: options of the fetch, for files that may wait (web/late.js); keep: the rest of this file will be asked for later, by the same worker
  transcode(url, kind, caps, cap, how) {
    if (!this.workers) {
      const n = Math.min(3, Math.max(1, (navigator.hardwareConcurrency || 4) >> 1))
      this.workers = Array.from({ length: n }, () => { const w = new Worker('/basis-worker.js'); w.onmessage = ({ data }) => { const j = this.jobs.get(data.id); this.jobs.delete(data.id); data.error ? j.no(Error(data.error)) : j.yes(data) }; return w })
    }
    const id = this.next++, who = this.first.get(url) ?? id % this.workers.length; how?.keep ? this.first.set(url, who) : this.first.delete(url)
    return new Promise((yes, no) => { this.jobs.set(id, { yes, no }); this.workers[who].postMessage({ id, url: new URL(url, location.origin).href, kind, caps, cap, how }) })
  }

  async start(tier) {
    this.dead = false
    const m = await createKB({
      locateFile: (f) => '/gen/' + f,
      transcode: (...a) => this.transcode(...a),
      fightStep: (input, out) => this.hooks.step(input, m.HEAPF32, out >> 2),
      onFightEvent: (...e) => this.hooks.event?.(...e),
      onLifeEvent: (name, phase, x, y, z) => this.hooks.life?.(name, phase, [x, y, z]),     // train, tube fails, tube burns again: for the sound
      onGpuError: (msg) => { console.error('WebGPU: ' + msg); this.hooks.gpuError?.(msg) },
      onDeviceLost: (reason, msg) => { if (this.dead) return; this.dead = true; this.hooks.lost?.(reason, msg) },
      onStatus: (s) => { this.status?.(s) },
      printErr: (s) => console.error(s),
    })
    // Page, rules and picture engine share one block of memory: parts of two versions would show a broken fight, so they do not start.
    if (m._kb_words?.() !== this.hooks.words) throw Object.assign(Error(`the picture engine knows ${m._kb_words?.() ?? 75} words of the fight, the page ${this.hooks.words ?? 75}`), { name: 'VersionError' })
    this.m = m
    await new Promise((yes, no) => { this.status = (s) => (s === 'gpu' ? yes() : no(Error(s.slice(6)))); m._kb_start(tier) })
    return this
  }
  // The page leaves the fight: the graphics device goes first, then nothing holds the wasm memory any more.
  stop() { this.dead = true; for (const w of this.workers || []) w.terminate(); this.workers = null; this.jobs.clear(); this.first.clear(); try { this.m?._kb_lose() } catch {} this.m = null }
  str(s, f) { const n = this.m.lengthBytesUTF8(s) + 1, p = this.m._malloc(n); this.m.stringToUTF8(s, p, n); try { return f(p) } finally { this.m._free(p) } }
  floats(a, f) { const p = this.m._malloc(a.length * 4); this.m.HEAPF32.set(a, p >> 2); try { return f(p) } finally { this.m._free(p) } }
  fighter(side, id, name, url) { this.str(name, (n) => this.str(url, (u) => this.m._kb_fighter(side, id, n, u))) }
  // A stand-in body in another robot's colour (sRGB hex); '' = as it was painted
  paint(side, hex) { const c = (i) => { const v = parseInt(hex.slice(i, i + 2), 16) / 255; return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4 }; this.m._kb_paint?.(side, ...(hex ? [c(1), c(3), c(5), 1] : [0, 0, 0, 0])) }
  // What the sound needs to know about the picture just drawn
  audio() { return this.m._kb_audio ? this.floats([0, 0, 0, 0, 0, 0, 0, 0, 0], (p) => { this.m._kb_audio(p); const o = [...this.m.HEAPF32.subarray(p >> 2, (p >> 2) + 9)]; return { camera: { eye: o.slice(0, 3), target: o.slice(3, 6), fovy: o[6] }, frozen: !!o[7], slowmo: o[8], ...(this.m._kb_moves && { moves: this.moves() }) } }) : {} }
  // Joints and feet of both bodies: per side 8 sums of radians turned (app.cpp, listen), then height, x, z of the left and the right sole
  moves() { const p = (this.movesAt ??= this.m._malloc(112)); this.m._kb_moves(p); return this.m.HEAPF32.slice(p >> 2, (p >> 2) + 28) }
  arena(name, url) { this.str(name, (n) => this.str(url, (u) => this.m._kb_arena(n, u))) }
  begin(state, intro) { this.floats(state, (p) => this.m._kb_begin(p, intro ? 1 : 0)) }
  resume(state, delay, over) { this.floats(state, (p) => this.m._kb_resume(p, delay, over ? 1 : 0)) }
  // Ambient life of the arena
  lifeAt(t) { this.m._kb_life_at(t) }
  lifeFail(channel, seconds = 5) { this.str(channel, (n) => this.m._kb_life_fail(n, seconds)) }
  grade(name, v) { this.str(name, (n) => this.m._kb_grade(n, v)) }
  progress() { return this.floats([0, 0, 0, 0], (p) => { this.m._kb_progress(p); return [...this.m.HEAPF32.subarray(p >> 2, (p >> 2) + 4)] }) }
  info() { return JSON.parse(this.m.UTF8ToString(this.m._kb_info())) }
  state() { const p = this.m._kb_state() >> 2; return this.m.HEAPF32.subarray(p, p + this.m._kb_words()) }
}
