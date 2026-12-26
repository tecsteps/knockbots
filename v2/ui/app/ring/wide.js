// Fights on phones and tablets: full screen, the long way round, a screen that stays lit, and the sign that asks to turn the phone.
// A browser gives full screen only for a tap and the turn only in full screen, so every tap in a running fight asks for what is still missing.
// iPhone: Safari has no full screen for pages (up to Safari 27.4) and cannot hold a direction: there the sign asks, and the fight waits.
// iPad: its full screen ends with every swipe down and puts a button into the picture, so it is not used by itself.
// The picture is never turned by 90 degrees in CSS: the system's edges, bars and swipes stay where they are and would lie under the thumbs, and pause and pages would still stand upright.
const root = globalThis.document?.documentElement
export const coarse = globalThis.matchMedia?.('(pointer: coarse)') || { matches: false } // the tests without a browser have no window
export const small = () => coarse.matches && Math.min(screen.width, screen.height) < 600 // a phone, also a folded one
const ipad = /Mac/.test(navigator.platform) && navigator.maxTouchPoints > 1, full = () => document.fullscreenElement
const can = () => coarse.matches && !ipad && !!document.fullscreenEnabled && !!root.requestFullscreen
const soon = (p, ms) => Promise.race([p, new Promise((_, no) => setTimeout(() => no(Error('no answer')), ms))])

export const sign = (r, upright, leave) => `<section class="turn" hidden aria-label="Turn your phone"><div class="scene" aria-hidden="true"><div class="phone"><img alt="" src="/assets/stills/${r.p1.id}_l.webp"></div></div>
    <div class="words"><h2>Turn your phone</h2><p>${r.p1.name} cannot fight lying down.</p><button class="btn" data-turn>Turn it for me</button><p class="load" role="status"></p></div>
    <nav><a data-nav href="${leave}">Leave</a><a data-nav href="${upright}">Play upright</a></nav></section>
    <button class="tapin" hidden><b>Tap to fight</b><span>Full screen</span></button>`

export class Wide {
  constructor(o) { // o: route(), fight(), pause(): the page of the pause
    Object.assign(this, o); this.mine = this.locked = this.busy = this.fixed = false; this.fails = 0; this.lamp = null
    const tap = e => { if (!e.target.closest?.('.turn nav, .pauseBtn') && !(this.trains() && e.target.closest?.('a[href="/"]'))) this.enter() }; addEventListener('pointerup', e => { if (e.pointerType !== 'mouse') tap(e) }); addEventListener('click', tap)
    document.addEventListener('fullscreenchange', () => { if (full()) return; const was = this.mine; this.mine = this.locked = false; if (was && this.running()) this.pause(); if (was && this.trains()) this.left = true; /* he wanted out: it is not forced on him again before he comes back */ this.sync() }) // the system's own way out, such as the back gesture: the fight waits
    document.addEventListener('visibilitychange', () => this.sync()); screen.orientation?.addEventListener?.('change', () => this.sync())
  }
  playing() { const r = this.route(), f = this.fight(); return r?.name === 'fight' && !r.sub && !!f && /card|fight|ko/.test(f.phase) } // loading counts, a pause does not
  trains() { return this.route()?.name === 'moves' && small() } // the practice room on a phone: the same big picture, but nothing waits for it
  running() { return this.playing() && this.fight().phase === 'fight' }
  shows() { const r = this.route(); return this.playing() || this.trains() || r?.name === 'result' && this.fight()?.phase === 'end' } // the result in the arena is still the same picture
  async enter() {
    const turn = small() && !this.fixed && !this.route()?.q.get('upright'); if (this.busy || !this.playing() && !(this.trains() && !this.left) || !can() || this.fails > 2 || full() && (this.locked || !turn)) return; this.busy = true; this.sync()
    try { if (!full()) { await soon(root.requestFullscreen({ navigationUI: 'hide' }), 1500); this.mine = true }
      if (turn) { await soon(screen.orientation.lock('landscape'), 1500).catch(e => { this.fixed = true; throw e }) // this browser will not turn it, no use asking again
        this.locked = true; for (let i = 0; i < 30 && innerHeight > innerWidth; i++) await new Promise(ok => setTimeout(ok, 40)) }
    } catch (e) { console.info('full screen:', e.message); if (full()) this.mine = true; else this.fails++ }
    this.busy = false; this.sync()
  }
  leave() { if (this.locked) try { screen.orientation.unlock() } catch {} this.locked = false; if (this.mine && full()) { this.mine = false; document.exitFullscreen().catch(() => {}) } this.mine = false }
  // after every change of address, phase, size or direction. A tap a moment ago still counts, so Start fight, Resume and Rematch lead straight into full screen
  sync() {
    if (!coarse.matches) return; if (!this.trains()) this.left = false; root.style.setProperty('--fw', innerWidth + 'px'); root.style.setProperty('--fh', innerHeight + 'px')
    if (!this.busy && (this.mine || this.locked) && !this.shows()) this.leave(); const f = this.fight(), r = this.route(), on = this.playing(), ask = on && f.phase !== 'ko' && small() && innerHeight > innerWidth && !r.q.get('upright') && !this.busy
    const e = document.querySelector('.turn'); if (e) { e.hidden = !ask; e.classList.toggle('can', can() && !this.fixed && !!screen.orientation?.lock) }
    // without a tap no browser gives full screen: a fight opened by its address waits for one. If full screen was refused once, the fight goes on without it
    const tap = on && f.phase === 'fight' && !ask && !this.busy && small() && can() && !full() && !this.fails, t = document.querySelector('.tapin'); if (t) t.hidden = !tap
    clearTimeout(this.wait); if (ask || tap || on && this.busy) f.hold(true); else if (f?.held) this.wait = setTimeout(() => f.hold(false), 450) // the hands find the glass first
    if ((on || this.trains() && !this.left) && !this.busy && navigator.userActivation?.isActive) this.enter()
    const lit = (on || this.trains()) && !document.hidden; if (lit && !this.lamp && navigator.wakeLock) { const l = this.lamp = navigator.wakeLock.request('screen'); l.then(s => { if (this.lamp !== l) return s.release(); s.addEventListener('release', () => { if (this.lamp === l) this.lamp = null }) }, () => { if (this.lamp === l) this.lamp = null }) }
    else if (!lit && this.lamp) { const l = this.lamp; this.lamp = null; l.then(s => s.release(), () => {}) }
  }
}
