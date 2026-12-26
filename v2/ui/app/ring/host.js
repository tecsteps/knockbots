// Owns the fight engine (kb.wasm, WebGPU) for the page: loads it while the player is still choosing, says how far it is,
// brings it back after a lost graphics device, and gives all of it back when the player leaves the fights.
// A robot is data: manifest.fighters[id] is its own body; without one it fights in Volt's body in its own colour.
import { rival } from '../data.js'
const adapter = () => navigator.gpu.requestAdapter().catch(() => null)
const TIER = { phone: 0, low: 1, medium: 2, high: 3 }
export class Host {
  constructor(o) { Object.assign(this, o); this.state = 'off'; this.key = ''; this.turn = 0; this.shown = 0 } // o: prefs, calm(), step(), sample(cast): a first state, on(name, data)
  get supported() { return !!navigator.gpu && new URLSearchParams(location.search).get('gpu') !== 'off' }
  async list() { return this.manifest ??= await fetch('/assets/manifest.json').then(r => { if (!r.ok) throw Error('manifest ' + r.status); return r.json() }) }
  tier() { const q = new URLSearchParams(location.search).get('tier'); return TIER[q] ?? TIER[this.prefs.quality] ?? (matchMedia('(pointer: coarse)').matches ? 0 : 2) }
  body(f) { const own = this.manifest.fighters[f.id]; return { id: f.n, name: own ? f.id : 'volt', url: '/assets/' + (own || this.manifest.fighters.volt), own: !!own } }

  // The files only, while somebody looks at the home screen: they land in the browser's cache. Nothing is unpacked, no graphics memory.
  async fetchAhead(arena) {
    if (this.ahead || !this.supported || matchMedia('(pointer: coarse)').matches || navigator.connection?.saveData) return; this.ahead = true
    try { const m = await this.list(), l = ['/gen/fight2.wasm', '/gen/kb.js', '/gen/kb.wasm', '/gen/basis.js', '/gen/basis.wasm', '/assets/detail.ktx2', ...(m.files?.volt || []).concat(m.files?.[arena] || []).map(([u]) => '/assets/' + u)]
      const one = async () => { while (l.length && !this.key) await fetch(l.shift(), { priority: 'low' }).then(r => r.arrayBuffer()) }; await Promise.all([one(), one()]) } catch (e) { console.warn('ahead:', e.message) }
  }

  // Everything one fight needs, on the graphics card. Resolves when the first picture can be drawn; the latest wish wins.
  want(cast) {
    const key = [cast.p1.id, cast.p2.id, cast.arena, this.tier()].join(); if (key === this.key && this.state !== 'failed') return this.promise
    const was = this.key; this.key = key; this.state = 'loading'; if (!was) this.shown = 0; const turn = ++this.turn; this.cast = cast
    this.promise = this.make(cast, turn, +key.split(',')[3]).then(() => { if (turn === this.turn) { this.state = 'ready'; this.shown = 1; this.sharpen(false) } }, e => { if (turn === this.turn) { this.state = 'failed'; this.why = e; this.drop() } throw e }); this.promise.catch(() => {}); return this.promise
  }
  // The full-size maps of the robots come behind everything else (engine/web/late.js). all: from the net too; else only what the browser kept from an earlier fight of this visit, then even the first picture has it.
  async sharpen(all) {
    const E = this.E, call = this.call = {}; this.all = all; if (!E || !this.manifest?.late) return; const { allowed, Late } = await import('/late.js').catch(() => ({})); if (!Late || call !== this.call || E !== this.E || !allowed(this.tierNow)) return // two imports may end in any order: only the last call counts
    this.late ??= new Late(this.manifest.late); this.late.start(E, [this.cast.p1, this.cast.p2].map(f => this.body(f).name), { cached: !all, busy: () => this.state !== 'ready' || !!this.busy?.() || E.info().scale < .7 }) }
  ready(cast) { return this.state === 'ready' && this.key === [cast.p1.id, cast.p2.id, cast.arena, this.tier()].join() }
  async make(cast, turn, tier) {
    if (!this.supported) throw Object.assign(Error('no WebGPU'), { gpu: true })
    await this.list(); if (turn !== this.turn) return
    if (this.E && this.tierNow !== tier) this.drop()
    // a start that was called off still has to run out before the next one: it holds the canvas
    for (let i = 0; !this.E; i++) { if (i > 3) throw Error('the engine did not start'); this.starting ??= this.start(tier).finally(() => { this.starting = null }); await this.starting; if (turn !== this.turn) return }
    await this.show(cast.arena); if (turn !== this.turn) return; this.fill(cast); await this.playable(turn); await this.rehearse(turn)
  }
  // The first pictures ask for shaders and textures of their own: draw them unseen, until nothing is missing. Otherwise the fight opens black.
  async rehearse(turn) { for (let i = 0; i < 3 && turn === this.turn && this.E?.m && !this.drawn; i++) { if (!i) this.E.begin(this.sample(this.cast), true); this.E.m._kb_draw(0); await this.playable(turn); if (i === 2 && turn === this.turn) this.drawn = true } }
  // An arena with a light show brings its own music: it is the clock of the lamps (engine/web/show.js)
  async show(arena) {
    const file = this.manifest.shows?.[arena], url = file && '/assets/' + file; if (this.track?.url === url) return; this.track?.close(); this.track = null
    if (url) { const { Track } = await import('/show.js'), t = new Track(url); await t.load(); this.track = t }
  }
  async start(tier) {
    const { Engine } = await import('/engine.js').catch(e => { throw Object.assign(e, { reload: true }) }), old = document.getElementById('view'), c = document.createElement('canvas'); c.id = 'view'; c.setAttribute('aria-label', 'Fight'); c.hidden = true; old ? old.replaceWith(c) : document.getElementById('scene').after(c)
    const gone = this.gone = {}, E = new Engine({ words: this.words, step: (input, heap, at) => this.step(input, heap, at), event: (...e) => this.on('event', e), life: (name, phase, at) => this.on('life', { name, phase, at }), gpuError: m => this.on('gpuError', m), lost: (why, m) => this.lost(E, m) }); this.now = {}; this.drawn = false
    try { await E.start(tier | Math.max(0, ['', 'numbers', 'nothing'].indexOf(new URLSearchParams(location.search).get('pretend') || '')) << 17) } catch (e) { const ran = !!E.m; E.stop(); if (this.gone !== gone) { c.remove(); return } if (e.name === 'VersionError') throw e; throw Object.assign(e, { gpu: ran || !await adapter() }) } // the program runs and gets no graphics device, or there is none; otherwise its files did not arrive
    if (this.gone !== gone) { E.stop(); c.remove(); return } // left again while it was starting
    this.E = E; this.tierNow = tier; this.size()
  }
  fill({ p1, p2, arena }) { // only what changed
    const { E, now } = this; [p1, p2].forEach((f, i) => { const b = this.body(f), k = b.name + b.id; if (now[i] !== k) { now[i] = k; E.fighter(i, b.id, b.name, b.url) } E.paint(i, i && p1.id === p2.id ? rival(p1, p2).paint : b.own ? '' : f.paint) }) // a mirror fight: the other one in blue
    if (now.arena !== arena) { now.arena = arena; E.m._kb_life(Math.random() * 65535 | 0, this.calm() ? 1 : 0, 0); E.arena(arena, '/assets/' + this.manifest.arenas[arena]) }
  }
  playable(turn) { return new Promise((yes, no) => { let last = -1, since = performance.now(); const poll = () => {
    const m = this.E?.m; if (turn !== this.turn || !m) return yes(); if (m._kb_playable()) return yes()
    const p = this.E.progress(), sum = p[0] + p[2] + p[3]; if (sum !== last) { last = sum; since = performance.now() } if (performance.now() - since > 45000) return no(Error('loading stopped'))
    setTimeout(poll, 40) }; poll() }) }
  // Counted in files that have arrived and shaders that are built, against what the manifest says will be needed
  progress() {
    if (this.state === 'ready') return 1; if (!this.E?.m) return this.shown = Math.max(this.shown, this.state === 'loading' ? .02 : 0)
    const [done, total, , pipes] = this.E.progress(), f = this.manifest.files || {}, need = Math.max(total, (f[this.cast.arena]?.length || 0) + (f.volt?.length || 0)); return this.shown = Math.max(this.shown, Math.min(.99, .05 + .7 * done / Math.max(1, need) + .25 * pipes))
  }
  size() { this.E?.m?._kb_resize(innerWidth, innerHeight, devicePixelRatio || 1) }
  async lost(E, message) { // the match lives outside the engine and goes on where it was
    if (E !== this.E) return; console.warn('graphics device lost: ' + message); const clock = [E.m._kb_clock(0), E.m._kb_clock(1)], turn = ++this.turn; this.state = 'loading'; this.on('lost')
    for (const w of E.workers || []) w.terminate(); this.E = null; this.gone = null
    this.promise = (async () => { await this.start(this.tierNow); if (turn !== this.turn || !this.E) return; this.fill(this.cast); await this.playable(turn) })()
    try { await this.promise; if (turn === this.turn && this.E) { this.state = 'ready'; this.on('back', clock); this.sharpen(this.all) } } catch (e) { if (turn === this.turn) { this.state = 'failed'; this.drop(); this.on('failed', e) } }
  }
  // Another quality was chosen while a fight waits: the engine starts again with it, the match goes on where it was (as after a lost device)
  retier() { const E = this.E; if (this.state !== 'ready' || !E?.m || this.tier() === this.tierNow) return; const clock = [E.m._kb_clock(0), E.m._kb_clock(1)], turn = ++this.turn, tier = this.tier(); this.key = [this.cast.p1.id, this.cast.p2.id, this.cast.arena, tier].join(); this.state = 'loading'; this.on('lost', 'tier'); this.drop()
    this.promise = (async () => { await this.start(tier); if (turn !== this.turn || !this.E) return; this.fill(this.cast); await this.playable(turn); if (turn === this.turn) { this.state = 'ready'; this.on('back', clock) } })(); this.promise.catch(e => { if (turn === this.turn) { this.state = 'failed'; this.why = e; this.drop(); this.on('failed', e) } }) }
  drop() { this.gone = null; this.E?.stop(); this.E = null; if (this.starting) return; const c = document.getElementById('view'); if (c) { c.width = c.height = 1; c.remove() } }
  release() { if (this.state === 'off') return; this.late?.stop(); this.track?.close(); this.track = null; this.turn++; this.key = ''; this.shown = 0; this.state = 'off'; this.drop() }
}
